"""Piranha cell-pair rows survive native neighbor-list randomization.

All hooks are in permanent overlay8. The common hitbox tail keeps its native
frame, including when it is already owned by a type95 family. No overlay83 code
or target selection is replaced.
"""
PAIRS=[((x,y),(sx,sy)) for y in range(5) for x in range(3)
       for sy in range(max(0,y-1),min(5,y+2))
       for sx in range(max(0,x-1),min(3,x+2)) if (sx,sy)!=(x,y)]
assert len(PAIRS)==76
ROOT_ALLOC=0x02141142
TAIL=0x02138eec
NATIVE=0x021397f0
def context_guards():
    return [dict(address=0x02141108,bytes_hex='10b586b0041c15485321c7f64bfd4d20800021580522ca7302942158bc238a7802a90a73205803210c300390201c243004900091019460684122c8f6c9fe041c03d0f5f7abfb06482060002c03d0201c02a95af0f1f806b010bdc04614360e029cb61902',kind='native_piranha_controller_factory'),
        dict(address=0x02138ea0,bytes_hex='70b5051c4320800028580c1c161c',kind='native_piranha_profile_tail_frame'),
        dict(address=0x02138ee4,bytes_hex='311cfdf72bf9281c00f080fc70bd',kind='native_piranha_profile_tail_frame')]

def render(programs,source,hooks,phase_baselines=False):
    from native_captured_source import allocation_wrapper,source_wrapper
    selected=[p for p in programs if p['family']=='piranha']
    assert selected
    source+=allocation_wrapper('piranha',selected,phase_baselines,controller=True)
    previous=next((h for h in hooks if h['address']==TAIL),None)
    if previous:
        assert previous['symbol']=='type95_profile_tail' and previous['original']==NATIVE
        native='type95_tail_native';done='type95_tail_return'
        old=next(p+'type95_tail_matched:' for p in (' b type95_tail_native\n',' ldr r3,=type95_tail_native+1\n bx r3\n') if p+'type95_tail_matched:' in source)
        assert source.count(old)==1
        source=source.replace(old,' ldr r3,=piranha_tail_try\n bx r3\ntype95_tail_matched:',1)
        old=' ldr r0,[sp]\n cmp r0,#0\n beq type95_tail_return\n'
        assert source.count(old)==1
        source=source.replace(old,old+''' ldr r0,[sp,#24]
 ldr r1,[r0]
 ldr r2,=0x0219b5f4
 cmp r1,r2
 bne piranha_tail_other_family
 bl source_piranha_wrapper
 b type95_tail_return
piranha_tail_other_family:
''',1)
        # Indexed type95 tails use an absolute trampoline for their final exit.
        # Keep exactly the same entry frame when sharing their existing hook.
    else:
        native='piranha_tail_native';done='piranha_tail_return'
        source+=f'''.global piranha_profile_tail
.thumb_func
piranha_profile_tail:
 push {{r0-r7,lr}}
 sub sp,#4
 movs r0,#0
 str r0,[sp]
 b piranha_tail_try
{native}:
 ldr r0,[sp,#4]
 ldr r1,[sp,#8]
 ldr r2,[sp,#12]
 ldr r3,[sp,#16]
 ldr r7,={NATIVE|1}
 blx r7
 str r0,[sp,#4]
 str r1,[sp,#8]
 str r2,[sp,#12]
 str r3,[sp,#16]
 ldr r0,[sp]
 cmp r0,#0
 beq {done}
 ldr r0,[sp,#24]
 bl source_piranha_wrapper
{done}:
 add sp,#4
 pop {{r0-r7,pc}}
.align 2
.ltorg
'''
        hooks.append(dict(address=TAIL,original=NATIVE,symbol='piranha_profile_tail'))
    choices=''
    for n,p in enumerate(selected):
        choices+=f''' ldr r0,=capture_piranha_program{n}_rows
 cmp r7,r0
 beq piranha_tail_program_known
'''
    source+=f'''.global piranha_tail_record_ready,piranha_tail_caller_ready,piranha_tail_parent_ready,piranha_tail_cells_ready,piranha_tail_row_ready
.thumb_func
piranha_tail_try:
 ldr r4,[sp,#24]
 ldr r0,[sp,#4]
 cmp r0,r4
 bne piranha_tail_fallback
 ldr r0,[sp,#28]
 cmp r0,#0
 bne piranha_tail_fallback
 ldr r0,[r4]
 ldr r1,=0x0219b5f4
 cmp r0,r1
 bne piranha_tail_fallback
 ldr r0,[sp,#52]
piranha_tail_caller_ready:
 ldr r1,=0x0219b0df
 cmp r0,r1
 bne piranha_tail_fallback
 ldr r5,[sp,#20]
 subs r5,#0x84
 ldr r6,=source_capture_records
 movs r2,#32
piranha_tail_find_root:
 ldr r0,[r6]
 cmp r0,r5
 beq piranha_tail_root_found
 adds r6,#16
 subs r2,#1
 bne piranha_tail_find_root
 b piranha_tail_fallback
piranha_tail_root_found:
 ldr r0,[r5]
piranha_tail_parent_ready:
 ldr r1,=0x0219b69c
 cmp r0,r1
 bne piranha_tail_fallback
 ldr r0,[r6,#4]
 ldr r1,=0x021c18ac
 cmp r0,r1
 bne piranha_tail_fallback
 ldrb r0,[r6,#8]
 cmp r0,#69
 bne piranha_tail_fallback
 ldr r7,[r6,#12]
{choices} b piranha_tail_fallback
piranha_tail_program_known:
 movs r0,#0x54
 ldrh r0,[r5,r0]
 ldr r1,=0x118
 ldrh r1,[r4,r1]
piranha_tail_cells_ready:
 cmp r0,r1
 bne piranha_tail_fallback
 lsrs r1,r0,#8
 cmp r1,#4
 bhi piranha_tail_fallback
 lsls r0,r0,#24
 lsrs r0,r0,#24
 cmp r0,#2
 bhi piranha_tail_fallback
 movs r2,#3
 muls r1,r2,r1
 adds r0,r0,r1
 movs r1,#15
 muls r0,r1,r0
 movs r1,#0x54
 ldrh r1,[r4,r1]
 lsrs r2,r1,#8
 cmp r2,#4
 bhi piranha_tail_fallback
 lsls r1,r1,#24
 lsrs r1,r1,#24
 cmp r1,#2
 bhi piranha_tail_fallback
 movs r3,#3
 muls r2,r3,r2
 adds r1,r1,r2
 adds r0,r0,r1
 ldr r1,=piranha_cell_pair_rows
 ldrb r2,[r1,r0]
piranha_tail_row_ready:
 cmp r2,#76
 bhs piranha_tail_fallback
 str r2,[sp]
 movs r0,#28
 muls r2,r0,r2
 adds r7,r7,r2
 bl piranha_find_slot
 cmp r0,#0
 beq piranha_tail_fallback
 str r4,[r0]
 ldr r1,[r6,#4]
 str r1,[r0,#4]
 ldr r1,[r6,#8]
 ldr r2,[sp]
 lsls r2,r2,#8
 orrs r1,r2
 str r1,[r0,#8]
 str r7,[r0,#12]
{' bl capture_phase_clear_slot' if phase_baselines else ''}
piranha_tail_record_ready:
 nop
 movs r0,#1
 str r0,[sp]
 b piranha_tail_native_jump
piranha_tail_fallback:
 movs r0,#0
 str r0,[sp]
piranha_tail_native_jump:
 ldr r3,={native}+1
 bx r3
.align 2
.ltorg
.thumb_func
piranha_find_slot:
 ldr r0,=source_capture_records
 movs r1,#32
 movs r2,#0
piranha_slot_scan:
 ldr r3,[r0]
 cmp r3,r4
 beq piranha_slot_return
 cmp r3,#0
 bne piranha_slot_next
 cmp r2,#0
 bne piranha_slot_next
 adds r2,r0,#0
piranha_slot_next:
 adds r0,#16
 subs r1,#1
 bne piranha_slot_scan
 adds r0,r2,#0
piranha_slot_return:
 bx lr
.align 2
.ltorg
'''
    # Keep common conditional fallbacks in range when programme choices grow.
    lines=[];serial=0
    for line in source.splitlines():
        p=line.split()
        if len(p)==2 and p[0] in ('beq','bne','bhi','bhs') and p[1]=='piranha_tail_fallback':
            label=f'piranha_exit{serial}';serial+=1
            inverse={'beq':'bne','bne':'beq','bhi':'bls','bhs':'blo'}[p[0]]
            lines.extend([f' {inverse} {label}',f' b {p[1]}',label+':'])
        else:lines.append(line)
    source='\n'.join(lines)+'\n'
    source+=source_wrapper('piranha',call_original=False,vtable=0x0219b5f4)
    lookup=[255]*225
    for n,(target,spawn) in enumerate(PAIRS):lookup[(target[1]*3+target[0])*15+spawn[1]*3+spawn[0]]=n
    source+='.align 2\npiranha_cell_pair_rows:\n.byte '+','.join(map(str,lookup))+'\n.align 2\n'
    hooks.append(dict(address=ROOT_ALLOC,original=0x02009ed8,symbol='capture_piranha_allocation'))
    return source,hooks
