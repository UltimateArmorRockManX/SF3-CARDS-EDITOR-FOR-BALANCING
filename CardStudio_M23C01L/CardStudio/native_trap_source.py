"""Native trap counter sources, separate from placement and trigger handling.

Capture the typed PLAYER saved by the original constructors, not actor+8.
Action97 subtype variants and action98 animation roles keep separate rows.
"""
import hashlib
import struct

DONORS={139:('trap_counter',97,1),141:('trap_counter',97,1),143:('trap_counter',97,1),
        140:('anti_sword_counter',98,2)}
BANKS={57:'52c6d15566e02b02dec4a5d21fa71b375df88e6ba7d9cc1feabaf1b5adde9a36',
       60:'45246bb5c2469d8901dcfa0ec12d33010d8d4de4a2707877bf47da42d37d1787'}


def validate_banks(raw,programs):
    if not any(p['family'] in ('trap_counter','anti_sword_counter') for p in programs):return
    from legacy.nds import NDS
    fs=NDS(raw);table,size=struct.unpack_from('<II',raw,0x50)
    for bank,digest in BANKS.items():
        row=next((struct.unpack_from('<8I',raw,p) for p in range(table,table+size,32) if struct.unpack_from('<I',raw,p)[0]==bank),None)
        if row is None or row[1]!=0x219b0a0 or row[3] or row[7]:raise ValueError('Native trap counter bank layout changed')
        lo,hi=fs.fat[row[6]]
        if hi-lo!=row[2] or hashlib.sha256(raw[lo:hi]).hexdigest()!=digest:raise ValueError('Native trap counter bank changed')


def context_guards(programs):
    if not any(p['family'] in ('trap_counter','anti_sword_counter') for p in programs):return []
    # These full original constructor bodies establish saved-parent/return
    # offsets and the precise original calls replaced by the wrappers.
    return [dict(address=a,bytes_hex=b,kind='native_trap_counter_constructor_parent_frame') for a,b in (
        (0x214deac,'38b50c1c2178051c28300170281c6189543001804e206188800029526078002801d0012100e000214f2080002954217a2438042300912178e288e35e2818ebf7f7fe617a0a482954011c1d31695a002902d101211d3029524e2189006a5a881c0931ea84aa842a520020685438bdc0461b010000'),
        (0x214df20,'10b50a78041c28300270201c0a89543002804e204a88800022524878002801d0012000e000204f229200a0544868243aa1182022aaf644ea4e208000215a002901d1012121524e218900625a881c0931e284a28422520020605410bd'),
        (0x217d234,'bdb01302bdb11302'))]


def render(programs,existing_source,hooks,phase_baselines=False):
    from native_source_program import row_source
    from native_captured_source import source_wrapper
    selected=[p for p in programs if p['family'] in ('trap_counter','anti_sword_counter')]
    from native_trap_origin import required as origin_required,counter_lookup,render as render_origins
    origins=origin_required(programs)
    choices='';tables='';admitted=[]
    for n,p in enumerate(selected):
        label=f'trap_counter_program{n}';tables+='\n.align 2\n'+label+'_rows:\n'+''.join(row_source(h) for h in p['hits'])
        admitted.extend(f'{label}_rows'+(f'+{28*i}' if i else '') for i in range(p['source_rows']))
        choices+=f''' ldr r0,={p['card_id']}
 cmp r6,r0
 bne {label}_next
 ldrb r0,[r2,#1]
 cmp r0,#{p['action_type']}
 bne trap_bind_done
 ldrh r0,[r2,#10]
 cmp r0,#{ {139:0,141:1,143:2,140:0}[p['donor_id']] }
 bne trap_bind_done
'''
        if p['family']=='anti_sword_counter':
            choices+=f''' cmp r7,#9
 beq {label}_first
 cmp r7,#8
 bne trap_bind_done
 ldr r7,={label}_rows+28
 ldr r6,={(p['card_id']<<16)|(1<<8)|98}
 b trap_bind_store
{label}_first:
'''
        choices+=f''' ldr r7,={label}_rows
 ldr r6,={(p['card_id']<<16)|p['action_type']}
 b trap_bind_store
{label}_next:
 b {label}_pool_end
.align 2
.ltorg
{label}_pool_end:
'''
    source=''
    # At generated-profile setup the native constructor's stack still holds
    # its incoming R5 PLAYER at+8 and its caller at+12. Forward the fifth arg.
    source+='''.global trap_generated_profile,trap_copied_profile
.thumb_func
trap_generated_profile:
 push {r0-r7,lr}
 sub sp,#4
 ldr r0,[sp,#40]
 str r0,[sp]
 ldr r0,[sp,#4]
 ldr r4,=0x02139cdd
 blx r4
 str r0,[sp,#4]
 str r1,[sp,#8]
 str r2,[sp,#12]
 str r3,[sp,#16]
 ldr r4,[sp,#24]
 ldr r5,[sp,#48]
 ldr r7,[sp,#52]
.global trap_generated_caller_ready
trap_generated_caller_ready:
 nop
 ldr r0,=0x0219b24d
 cmp r7,r0
 bne trap_generated_done
 movs r7,#0
 bl trap_bind
trap_generated_done:
 add sp,#4
 pop {r0-r7,pc}
.align 2
.ltorg
.thumb_func
trap_copied_profile:
 push {r0-r7,lr}
 sub sp,#4
 str r0,[sp]
 ldr r4,=0x01ff83e0
 blx r4
.global trap_copied_after_copy
trap_copied_after_copy:
 str r0,[sp,#4]
 str r1,[sp,#8]
 str r2,[sp,#12]
 str r3,[sp,#16]
 ldr r4,[sp,#20]
 ldr r5,[sp,#24]
 ldr r7,[sp,#44]
.global trap_copied_caller_ready
trap_copied_caller_ready:
 nop
 ldr r0,=0x0219b269
 cmp r7,r0
 bne trap_copied_done
 bl trap_parent_valid
 cmp r0,#0
 beq trap_copied_done
 ldr r0,=0x134
 ldr r0,[r5,r0]
 adds r0,#12
 ldr r1,[sp]
 cmp r0,r1
 bne trap_copied_done
 ldr r7,[sp,#28]
.global trap_copied_role_ready
trap_copied_role_ready:
 nop
 bl trap_bind
trap_copied_done:
 add sp,#4
 pop {r0-r7,pc}
.align 2
.ltorg
.thumb_func
trap_parent_valid:
.global trap_parent_ready
trap_parent_ready:
 nop
 cmp r5,#0
 beq trap_parent_bad
 ldr r0,=0x0218f7a4
 ldr r1,[r0]
 cmp r5,r1
 beq trap_parent_member
 ldr r1,[r0,#4]
 cmp r5,r1
 bne trap_parent_bad
trap_parent_member:
 ldr r0,[r5]
 ldr r1,=0x0217d234
 cmp r0,r1
 bne trap_parent_bad
 movs r0,#1
 bx lr
trap_parent_bad:
 movs r0,#0
 bx lr
.align 2
.ltorg
.thumb_func
trap_bind:
 push {lr}
 bl trap_parent_valid
 cmp r0,#0
 beq trap_bind_done
 ldr r0,[r4]
 ldr r1,=0x0217e09c
 cmp r0,r1
 bne trap_bind_done
 ldr r0,=0x134
 ldr r2,[r5,r0]
 ldr r0,=0x02000000
 cmp r2,r0
 blo trap_bind_done
 ldr r0,=0x02400000-44
 cmp r2,r0
 bhi trap_bind_done
 ldrh r6,[r2,#8]
'''+(counter_lookup() if origins else '')+choices+''' b trap_bind_done
trap_bind_store:
 ldr r0,=source_capture_records
 movs r1,#32
 movs r2,#0
trap_bind_find:
 ldr r3,[r0]
 cmp r3,r4
 beq trap_bind_slot
 cmp r3,#0
 bne trap_bind_next
 cmp r2,#0
 bne trap_bind_next
 adds r2,r0,#0
trap_bind_next:
 adds r0,#16
 subs r1,#1
 bne trap_bind_find
 cmp r2,#0
 beq trap_bind_done
 adds r0,r2,#0
trap_bind_slot:
 str r4,[r0]
 str r5,[r0,#4]
 str r6,[r0,#8]
 str r7,[r0,#12]
'''+(' bl capture_phase_clear_slot\n' if phase_baselines else '')+'''.global trap_source_record_ready
trap_source_record_ready:
 nop
trap_bind_done:
 pop {pc}
.align 2
.ltorg
'''+tables
    if not any(p['family']=='bomblyzer' for p in programs):
        source=source.replace('.global trap_copied_after_copy\ntrap_copied_after_copy:\n','',1)
    owned=next((h for h in hooks if h['address']==0x214dff0),None)
    wrapper=source_wrapper('trap_counter',call_original=owned is None,vtable=0x217e09c)
    if owned:
        wrapper=wrapper.replace(' adds r4,r0,#0\n',' adds r4,r0,#0\n bl '+owned['symbol']+'\n',1)
        hooks=[h for h in hooks if h is not owned]
    old=''' ldr r2,=0x021C18AC
 cmp r1,r2
 beq source_trap_counter_anchor
 b source_trap_counter_done
'''
    replacement=''' ldr r2,=0x0218f7a4
 ldr r3,[r2]
 cmp r1,r3
 beq source_trap_counter_owner
 ldr r3,[r2,#4]
 cmp r1,r3
 bne source_trap_counter_done
source_trap_counter_owner:
 ldr r2,[r1]
 ldr r3,=0x0217d234
 cmp r2,r3
 beq source_trap_counter_anchor
 b source_trap_counter_done
'''
    assert old in wrapper;wrapper=wrapper.replace(old,replacement,1)
    validate=''.join(f' ldr r1,={label}\n cmp r7,r1\n beq trap_row_valid\n' for label in admitted)
    wrapper=wrapper.replace('source_trap_counter_row:\n','source_trap_counter_row:\n'+validate+' b source_trap_counter_done\ntrap_row_valid:\n',1)
    if len(admitted)>16:
        wrapper=wrapper.replace(' bne source_trap_counter_done\n',
            ' beq trap_counter_main_owner_valid\n b source_trap_counter_done\ntrap_counter_main_owner_valid:\n',1)
    source+=wrapper
    member=''.join(f' ldr r1,={label}\n cmp r0,r1\n beq trap_counter_row_member_yes\n' for label in admitted)
    source+='''.global trap_counter_row_member
.thumb_func
trap_counter_row_member:
 push {r1,lr}
'''+member+''' movs r0,#0
 pop {r1,pc}
trap_counter_row_member_yes:
 movs r0,#1
 pop {r1,pc}
.align 2
.ltorg
'''
    hooks.extend([dict(address=0x214deea,original=0x2139cdc,symbol='trap_generated_profile'),
                  dict(address=0x214df54,original=0xea44f6aa,encoding='thumb_inline',symbol='trap_copied_profile'),
                  dict(address=0x214dff0,original=0x2138ea0,symbol='source_trap_counter_wrapper')])
    # Thumb conditional branches span only256 bytes; programme lists may be
    # longer. Keep the local condition and use a full unconditional branch.
    import re
    inverse={'beq':'bne','bne':'beq','blo':'bhs','bhi':'bls'}
    counter=[0]
    def relax(match):
        counter[0]+=1;label='trap_bind_continue_'+str(counter[0])
        return f' {inverse[match[1]]} {label}\n b trap_bind_done\n{label}:\n'
    source=re.sub(r'^ (beq|bne|blo|bhi) trap_bind_done\n',relax,source,flags=re.M)
    return render_origins(programs,existing_source+source,hooks)
