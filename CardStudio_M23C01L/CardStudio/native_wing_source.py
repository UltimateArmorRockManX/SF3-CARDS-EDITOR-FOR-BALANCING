"""Wing's native conditional Cannon emissions and their explicit descendants.

Bind at the Cannon constructor's ARM-copy tail pointer, retaining its original
return LR and arguments. Native root timer14,12,..0 selects eight emissions;
kind15 descendants follow the native parent row rather than taking new rows.
"""
COPY_POINTER=0x0213ef00
COPY_ORIGINAL=0x01ff83e0
ECHO_CALL=0x0213f342
ECHO_ORIGINAL=0x0213ee94

def render(programs,phase_baselines=False,setup_owned=False):
    from native_type95_source import DEFINITIONS
    from native_captured_source import source_wrapper
    typed=[p for p in programs if p['family'] in DEFINITIONS]
    labels=[f'type95_program{n}_rows' for n,p in enumerate(typed) if p['family']=='wing_blade']
    choices='';echo_choices=''
    for n,label in enumerate(labels):
        choices+=f' ldr r0,={label}\n cmp r7,r0\n beq wing_root_selected\n'
        echo_choices+=f''' ldr r0,={label}+56
 movs r1,#8
wing_echo_table{n}:
 cmp r7,r0
 beq wing_echo_selected
 adds r0,#28
 subs r1,#1
 bne wing_echo_table{n}
'''
    clear=' bl capture_phase_clear_slot\n' if phase_baselines else ''
    source=f'''.global wing_cannon_copy,wing_cannon_row_ready,wing_cannon_record_ready
.thumb_func
wing_cannon_copy:
 push {{r4-r7,lr}}
 sub sp,#20
 str r0,[sp]
 str r1,[sp,#4]
 str r2,[sp,#8]
 str r3,[sp,#12]
 ldr r0,[sp,#36]
.global wing_cannon_caller_ready
wing_cannon_caller_ready:
 ldr r1,=0x0219b7b3
 cmp r0,r1
 bne wing_copy_native
 ldr r0,[sp,#8]
 cmp r0,#32
 bne wing_copy_native
 ldr r4,[sp,#4]
 subs r4,#0xff
 subs r4,#0x19
 ldr r0,[r4]
 ldr r1,=0x0217d464
 cmp r0,r1
 bne wing_copy_native
 ldr r5,[sp,#20]
 ldr r6,=source_capture_records
 movs r2,#32
wing_root_find:
 ldr r0,[r6]
 cmp r0,r5
 beq wing_root_found
 adds r6,#16
 subs r2,#1
 bne wing_root_find
 b wing_copy_native
wing_root_found:
 ldr r0,[r5]
.global wing_cannon_parent_class_ready
wing_cannon_parent_class_ready:
 ldr r1,=0x0219c188
 cmp r0,r1
 bne wing_copy_native
 ldr r0,[r6,#4]
 ldr r1,=0x021c18ac
 cmp r0,r1
 bne wing_copy_native
 ldrb r0,[r6,#8]
 cmp r0,#95
 bne wing_copy_native
 ldr r7,[r6,#12]
{choices} b wing_copy_native
wing_root_selected:
 ldrb r0,[r5,#0x1d]
 cmp r0,#2
 bne wing_copy_native
 ldrh r1,[r5,#0x24]
.global wing_cannon_timer_ready
wing_cannon_timer_ready:
 cmp r1,#14
 bhi wing_copy_native
 movs r0,#1
 tst r1,r0
 bne wing_copy_native
 movs r0,#14
 subs r1,r0,r1
 lsrs r1,r1,#1
 adds r1,#2
wing_cannon_row_ready:
 str r1,[sp,#16]
 movs r0,#28
 muls r1,r0,r1
 adds r7,r7,r1
 bl type95_find_slot
 cmp r0,#0
 beq wing_copy_native
 str r4,[r0]
 ldr r1,[r6,#4]
 str r1,[r0,#4]
 ldr r1,[r6,#8]
 ldr r2,[sp,#16]
 lsls r2,r2,#8
 orrs r1,r2
 str r1,[r0,#8]
 str r7,[r0,#12]
{clear}wing_cannon_record_ready:
 nop
wing_copy_native:
 ldr r0,[sp]
 ldr r1,[sp,#4]
 ldr r2,[sp,#8]
 ldr r3,={COPY_ORIGINAL}
 blx r3
 add sp,#20
 pop {{r4-r7,pc}}
.align 2
.ltorg

.global wing_cannon_echo,wing_echo_parent_ready,wing_echo_record_ready
.thumb_func
wing_cannon_echo:
 push {{r4-r7,lr}}
 sub sp,#20
 str r0,[sp]
 str r1,[sp,#4]
 str r2,[sp,#8]
 str r3,[sp,#12]
 adds r4,r0,#0
 adds r5,r1,#0
wing_echo_parent_ready:
 ldr r0,[r5]
.global wing_echo_parent_class_ready
wing_echo_parent_class_ready:
 ldr r1,=0x0217d464
 cmp r0,r1
 bne wing_echo_native
 ldr r6,=source_capture_records
 movs r2,#32
wing_echo_find:
 ldr r0,[r6]
 cmp r0,r5
 beq wing_echo_found
 adds r6,#16
 subs r2,#1
 bne wing_echo_find
 b wing_echo_native
wing_echo_found:
 ldr r0,[r6,#4]
 ldr r1,=0x021c18ac
 cmp r0,r1
 bne wing_echo_native
 ldrb r0,[r6,#8]
 cmp r0,#95
 bne wing_echo_native
 ldr r7,[r6,#12]
{echo_choices} b wing_echo_native
wing_echo_selected:
 bl type95_find_slot
 cmp r0,#0
 beq wing_echo_native
 str r4,[r0]
 ldr r1,[r6,#4]
 str r1,[r0,#4]
 ldr r1,[r6,#8]
 str r1,[r0,#8]
 str r7,[r0,#12]
{clear}wing_echo_record_ready:
 nop
wing_echo_native:
 ldr r0,[sp]
 ldr r1,[sp,#4]
 ldr r2,[sp,#8]
 ldr r3,[sp,#12]
 ldr r4,={ECHO_ORIGINAL|1}
 blx r4
 add sp,#20
 pop {{r4-r7,pc}}
.align 2
.ltorg
'''
    # Conditional branches to common fallbacks remain local at16 programmes.
    lines=[];serial=0
    for line in source.splitlines():
        parts=line.split()
        if len(parts)==2 and parts[0] in ('beq','bne','bhi') and parts[1] in ('wing_copy_native','wing_echo_native','wing_root_selected','wing_echo_selected'):
            label=f'wing_long_exit{serial}';serial+=1
            inverse={'beq':'bne','bne':'beq','bhi':'bls'}[parts[0]]
            lines.extend([f' {inverse} {label}',f' b {parts[1]}',label+':'])
        else:lines.append(line)
    source='\n'.join(lines)+'\n'
    hooks=[dict(address=COPY_POINTER,original=COPY_ORIGINAL,symbol='wing_cannon_copy',encoding='thumb_pointer_from_arm'),
           dict(address=ECHO_CALL,original=ECHO_ORIGINAL,symbol='wing_cannon_echo')]
    if not setup_owned:
        source+=source_wrapper('wing_cannon',vtable=0x0217d464)
        hooks.append(dict(address=0x0213ef2c,original=0x02138ea0,symbol='source_wing_cannon_wrapper'))
    return source,hooks
