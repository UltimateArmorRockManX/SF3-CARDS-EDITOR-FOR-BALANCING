"""Kogarashi's one persistent collision block has six native reset epochs.

Index = 5 - actor.remaining_resets, not accepted-contact or update-call count.
Restore only authored fields before native update, capture native evolution,
then apply the current epoch. Missing fields never inherit a prior custom row.
"""
UPDATE=0x0216ec9c
UPDATE_POINTER=0x02181ce4
INIT=0x0216ec44
INIT_POINTER=0x02181cd0
VTABLE=0x02181c80


def phase_source():
    source=f'''.global source_kogarashi_wrapper,source_kogarashi_baseline_ready
.global source_kogarashi_phase_init,source_kogarashi_phase_update,source_kogarashi_epoch_ready,source_kogarashi_profile_ready
.thumb_func
source_kogarashi_wrapper:
 push {{r3-r7,lr}}
 adds r4,r0,#0
 ldr r3,=0x02138ea1
 blx r3
 push {{r0-r3}}
 ldr r0,[r4]
 ldr r1,={VTABLE}
 cmp r0,r1
 bne source_kogarashi_setup_done
 adds r0,r4,#0
 bl capture_phase_find_record
 cmp r0,#0
 beq source_kogarashi_setup_done
 adds r1,r0,#0
 adds r0,r4,#0
 movs r2,#1
 bl capture_phase_snapshot
 adds r0,r4,#0
source_kogarashi_baseline_ready:
 nop
source_kogarashi_setup_done:
 pop {{r0-r3}}
 pop {{r3-r7,pc}}
.align 2
.ltorg
.thumb_func
source_kogarashi_phase_init:
 push {{r3-r7,lr}}
 sub sp,#8
 adds r4,r0,#0
 ldr r3,={INIT|1}
 blx r3
 b source_kogarashi_after_native
.thumb_func
source_kogarashi_phase_update:
 push {{r3-r7,lr}}
 sub sp,#8
 adds r4,r0,#0
 ldr r0,[r4]
 ldr r1,={VTABLE}
 cmp r0,r1
 bne source_kogarashi_update_native
 adds r0,r4,#0
 bl capture_phase_find_record
 cmp r0,#0
 beq source_kogarashi_update_native
 adds r1,r0,#0
 adds r0,r4,#0
 bl capture_phase_restore
source_kogarashi_update_native:
 adds r0,r4,#0
 ldr r3,={UPDATE|1}
 blx r3
source_kogarashi_after_native:
 push {{r0-r3}}
 adds r0,r4,#0
 bl capture_phase_find_record
 cmp r0,#0
 beq source_kogarashi_update_done
 adds r5,r0,#0
 ldr r0,[r4]
 ldr r1,={VTABLE}
 cmp r0,r1
 bne source_kogarashi_update_done
 movs r0,#0x43
 lsls r0,r0,#2
 ldr r0,[r4,r0]
 cmp r0,#0
 beq source_kogarashi_update_done
 adds r0,r5,#0
 bl capture_phase_valid_address
 ldrb r1,[r0]
 movs r2,#0x80
 tst r1,r2
 beq source_kogarashi_update_done
 adds r0,r4,#0
 adds r1,r5,#0
 movs r2,#0
 bl capture_phase_snapshot
 ldrh r0,[r4,#0x24]
 cmp r0,#1
 blo source_kogarashi_update_done
 cmp r0,#30
 bhi source_kogarashi_update_done
 movs r0,#0x46
 lsls r0,r0,#2
 ldr r1,[r4,r0]
source_kogarashi_epoch_ready:
 cmp r1,#5
 bhi source_kogarashi_update_done
 movs r6,#5
 subs r6,r6,r1
 adds r6,#1
 adds r0,r5,#0
 bl capture_phase_valid_address
 ldrb r1,[r0]
 movs r2,#0x7f
 ands r1,r2
 movs r2,#0
 cmp r1,r6
 beq source_kogarashi_same_epoch
 movs r2,#1
source_kogarashi_same_epoch:
 str r2,[sp,#20]
 movs r1,#0x80
 orrs r1,r6
 strb r1,[r0]
 subs r6,#1
 movs r0,#28
 muls r6,r0,r6
 ldr r1,[r5,#12]
 adds r1,#8
 adds r1,r1,r6
 adds r0,r4,#0
 bl capture_phase_apply
 ldr r0,[sp,#20]
 cmp r0,#0
 beq source_kogarashi_update_done
 adds r0,r4,#0
source_kogarashi_profile_ready:
 nop
source_kogarashi_update_done:
 pop {{r0-r3}}
 add sp,#8
 pop {{r3-r7,pc}}
.align 2
.ltorg
'''
    return source,[dict(address=INIT_POINTER,original=INIT,symbol='source_kogarashi_phase_init',encoding='thumb_pointer'),
        dict(address=UPDATE_POINTER,original=UPDATE,symbol='source_kogarashi_phase_update',encoding='thumb_pointer')]
