"""Deferred, preflighted native hooks in a reserved source module.

The ROM retains original instructions. Every overlay bootstrap validates the
loaded module identity and invokes its idempotent installer. Native load failure
therefore cannot leave branches pointing into an absent module. BA only.
"""
import struct
from native_module import FS_LOAD_OVERLAY

FINALIZER_HOOK=0x021369aa
FINALIZER_ORIGINAL=0x480b1c04


def context_guards():
    return [dict(address=a,bytes_hex=b,kind='native_actual_finalizer_frame') for a,b in [
        (0x021369a8,'38b5041c0b48211c20600b48fff708f8'),
        (0x021369dc,'e0cc1702')]]


def finalizer_source(phase_baselines=False):
    clear=' adds r0,r1,#0\n bl capture_phase_clear_slot\n' if phase_baselines else ''
    return f'''.global source_capture_actual_finalizer
.thumb_func
source_capture_actual_finalizer:
 push {{r0-r7}}
 ldr r1,=source_capture_records
 movs r2,#32
source_capture_actual_finalizer_find:
 ldr r3,[r1]
 cmp r3,r0
 beq source_capture_actual_finalizer_found
 adds r1,#16
 subs r2,#1
 bne source_capture_actual_finalizer_find
 b source_capture_actual_finalizer_done
source_capture_actual_finalizer_found:
{clear} movs r2,#0
 str r2,[r1]
 str r2,[r1,#4]
 str r2,[r1,#8]
 str r2,[r1,#12]
source_capture_actual_finalizer_done:
 pop {{r0-r7}}
 adds r4,r0,#0
 ldr r0,=0x0217CCE0
 push {{r3}}
 ldr r3,=0x021369AF
 mov ip,r3
 pop {{r3}}
 bx ip
.align 2
.ltorg
'''


def installer_source(count):
    if not 1<=count<=255:raise ValueError('Runtime installer supports1..255 guarded hooks')
    return f'''.global source_install_hooks,source_install_success,source_install_conflict,source_install_table
.thumb_func
source_install_hooks:
 push {{r3-r7,lr}}
 ldr r4,=source_install_table
 movs r5,#{count}
source_install_preflight:
 ldmia r4!,{{r0-r2}}
 ldrh r3,[r0]
 ldrh r6,[r0,#2]
 lsls r6,r6,#16
 orrs r3,r6
 cmp r3,r1
 beq source_install_preflight_next
 cmp r3,r2
 bne source_install_conflict
source_install_preflight_next:
 subs r5,#1
 bne source_install_preflight
 ldr r4,=source_install_table
 movs r5,#{count}
source_install_write:
 ldmia r4!,{{r0-r2}}
 strh r2,[r0]
 lsrs r2,r2,#16
 strh r2,[r0,#2]
 adds r6,r0,#0
 movs r1,#4
 ldr r3,=0x0208E6A0
 blx r3
 adds r0,r6,#0
 movs r1,#4
 ldr r3,=0x0208E6DC
 blx r3
 subs r5,#1
 bne source_install_write
source_install_success:
 movs r0,#1
 pop {{r3-r7,pc}}
source_install_conflict:
 movs r0,#0
 pop {{r3-r7,pc}}
.align 2
.ltorg
source_install_table: .space {12*count}
'''


def fill_table(payload,origin,symbols,hooks,hook_bytes):
    data=bytearray(payload)
    for i,h in enumerate(hooks):
        original=struct.unpack('<I',hook_bytes(h,h['original']))[0]
        patched=struct.unpack('<I',hook_bytes(h,symbols[h['symbol']]))[0]
        struct.pack_into('<III',data,symbols['source_install_table']-origin+12*i,h['address'],original,patched)
    return data


def bootstrap_source(module_id,origin,installer,tag):
    return f'''.syntax unified
.cpu arm9e
.thumb
.section .text,"ax",%progbits
.global module_ctor
.thumb_func
module_ctor:
 push {{r3-r7,lr}}
 movs r0,#0
 movs r1,#{module_id}
 ldr r3,={FS_LOAD_OVERLAY}
 blx r3
 cmp r0,#0
 beq source_bootstrap_done
 ldr r4,={origin}
 ldr r0,[r4]
 ldr r1,=0x4D334653
 cmp r0,r1
 bne source_bootstrap_done
 ldr r0,[r4,#4]
 cmp r0,#1
 bne source_bootstrap_done
 ldr r0,[r4,#16]
 ldr r1,={tag}
 cmp r0,r1
 bne source_bootstrap_done
 ldr r3,[r4,#12]
 ldr r1,={installer|1}
 cmp r3,r1
 bne source_bootstrap_done
 blx r3
source_bootstrap_done:
 pop {{r3-r7,pc}}
.align 2
.ltorg
'''
