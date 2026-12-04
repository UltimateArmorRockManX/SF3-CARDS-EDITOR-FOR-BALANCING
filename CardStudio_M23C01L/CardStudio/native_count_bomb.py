"""Typed Count Bomb parent to blast; waiting receiver is never authored.

Native kind1/action33 andkind2/action61 retain their separate caller andnative
side effects. Only the Slash blast inherits an immutable source row.
"""
ROOT_ALLOC=0x02156e1c
CHILD_CALLS={33:0x02152a3e,61:0x02152af6}

def context_guards():
    return [dict(address=a,bytes_hex=b,kind='native_count_bomb_parent_blast_contract') for a,b in [
        (0x02156dd0,'70b586b0051c0c1c00f03ef802a948814a89194882422dd04d239b00e85840224669324342610295e8584122408988801248005d887114200881e85801210c30059003200090019568681033b3f65cf8041c03d0e1f7daf909482060002c03d0201c02a9fbf774fb'),
        (0x02152520,'38b50c1c0422051c291ca35ef4310b80291ca25ef6316b460a804721228989001b1f6a52628921681a801a68a37900f009f849218900e06869182022a5f640ef'),
        (0x02152a0e,'211c28310a780ba90a7000224a70022102aad184011c0c3161180c91e93090854548211c0322edf7b0fb002802d00ba9fbf76ffa'),
        (0x02152aca,'201c2830007802a90873002048730120c881501e20180690dc328a821748211c0322edf754fb002802d005a9fbf713fa201c2830')]]

def render(programs,phase_baselines=False,setup_owned=False):
    from native_captured_source import allocation_wrapper,source_wrapper,ALLOCATOR
    source=allocation_wrapper('count_bomb',programs,phase_baselines,controller=True)
    choices=''
    for n,p in enumerate(programs):
        action=p['action_type'];assert action in CHILD_CALLS
        choices+=f''' ldr r0,=capture_count_bomb_program{n}_rows
 cmp r7,r0
 bne count_blast_program{n}_next
 ldrb r0,[r6,#8]
 cmp r0,#{action}
 bne count_blast_native
 ldr r0,=0x118
 ldrb r1,[r5,r0]
.global count_blast_program{n}_kind_ready
count_blast_program{n}_kind_ready:
 cmp r1,#{1 if action==33 else 2}
 bne count_blast_native
 ldr r0,[sp,#36]
 ldr r1,={CHILD_CALLS[action]+5}
 cmp r0,r1
 beq count_blast_selected
 b count_blast_native
count_blast_program{n}_next:
'''
    source+=f'''.global count_blast_wrapper,count_blast_record_ready
.thumb_func
count_blast_wrapper:
 push {{r4-r7,lr}}
 sub sp,#20
 str r0,[sp]
 str r1,[sp,#4]
 str r2,[sp,#8]
 str r3,[sp,#12]
 movs r0,#0
 str r0,[sp,#16]
 ldr r4,[sp]
 ldr r0,[r4]
 ldr r1,=0x0217e09c
 cmp r0,r1
 bne count_blast_native
 ldr r5,[sp,#4]
 ldr r5,[r5,#4]
 ldr r0,=0x124
 subs r5,r5,r0
 ldr r0,[r5]
.global count_blast_parent_class_ready
count_blast_parent_class_ready:
 ldr r1,=0x0217efe8
 cmp r0,r1
 bne count_blast_native
 ldr r6,=source_capture_records
 movs r2,#32
count_blast_find:
 ldr r0,[r6]
 cmp r0,r5
 beq count_blast_found
 adds r6,#16
 subs r2,#1
 bne count_blast_find
 b count_blast_native
count_blast_found:
 ldr r0,[r6,#4]
 ldr r1,=0x021c18ac
 cmp r0,r1
 bne count_blast_native
 ldr r7,[r6,#12]
{choices} b count_blast_native
count_blast_selected:
 movs r0,#1
 str r0,[sp,#16]
count_blast_native:
 push {{r4-r7}}
 ldr r0,[sp,#16]
 ldr r1,[sp,#20]
 ldr r2,[sp,#24]
 ldr r3,[sp,#28]
 ldr r4,=0x0214df21
 blx r4
 pop {{r4-r7}}
 push {{r0-r3}}
 ldr r0,[sp,#32]
 cmp r0,#0
 beq count_blast_return
 bl type95_find_slot_count
 cmp r0,#0
 beq count_blast_return
 str r4,[r0]
 ldr r1,[r6,#4]
 str r1,[r0,#4]
 ldr r1,[r6,#8]
 str r1,[r0,#8]
 str r7,[r0,#12]
{' bl capture_phase_clear_slot' if phase_baselines else ''}
count_blast_record_ready:
 nop
count_blast_return:
 pop {{r0-r3}}
 add sp,#20
 pop {{r4-r7,pc}}
.align 2
.ltorg
.thumb_func
type95_find_slot_count:
 ldr r0,=source_capture_records
 movs r1,#32
 movs r2,#0
count_blast_slot_scan:
 ldr r3,[r0]
 cmp r3,r4
 beq count_blast_slot_return
 cmp r3,#0
 bne count_blast_slot_next
 cmp r2,#0
 bne count_blast_slot_next
 adds r2,r0,#0
count_blast_slot_next:
 adds r0,#16
 subs r1,#1
 bne count_blast_slot_scan
 adds r0,r2,#0
count_blast_slot_return:
 bx lr
.align 2
.ltorg
'''
    # Local exits retain Thumb branch range at16 programmes.
    lines=[];serial=0
    for line in source.splitlines():
        p=line.split()
        if len(p)==2 and p[0] in ('beq','bne') and p[1] in ('count_blast_native','count_blast_selected'):
            label=f'count_blast_exit{serial}';serial+=1
            lines.extend([f" {'bne' if p[0]=='beq' else 'beq'} {label}",f' b {p[1]}',label+':'])
        else:lines.append(line)
    source='\n'.join(lines)+'\n'
    hooks=[dict(address=ROOT_ALLOC,original=ALLOCATOR,symbol='capture_count_bomb_allocation')]
    hooks +=[dict(address=a,original=0x0214df20,symbol='count_blast_wrapper') for a in CHILD_CALLS.values()]
    if not setup_owned:
        source+=source_wrapper('count_bomb_slash',vtable=0x0217e09c)
        hooks.append(dict(address=0x0214dff0,original=0x02138ea0,symbol='source_count_bomb_slash_wrapper'))
    return source,hooks
