"""Three distinct captured roots -> explicit profile+84 -> shared native leaf.

Dynamic overlays stay unmodified. Capture their static PLAYER allocator calls;
bind the leaf at its common constructor using the original caller and profile.
"""
DEFINITIONS={
    'radar_missile':dict(donor=235,action=57,rows=3,root_allocation=0x21543c2,root_vtable=0x2181ab8,
        child_caller=0x216c893,overlay=None,index_stack_offset=108),
    'destroy_missile':dict(donor=202,action=70,rows=12,root_allocation=0x215444a,root_vtable=0x219b3a8,
        child_caller=0x219b35d,overlay=86,index_offset=0xb0),
    'extinction_meteor':dict(donor=252,action=62,rows=21,root_allocation=0x2154402,root_vtable=0x219b2a8,
        child_caller=0x219b171,overlay=81,index_offset=0xa4),
}
DONORS={d['donor']:(name,d['action'],d['rows']) for name,d in DEFINITIONS.items()}
CHILD_HOOK=0x2156f90
CHILD_ORIGINAL=0x2136f6c
SETUP=0x2156fc4


def context_guards(programs):
    if not any(p['family'] in DEFINITIONS for p in programs):return []
    return [dict(address=a,bytes_hex=b,kind='native_typed_missile_root_and_constructor_frame') for a,b in [
        (0x21543b0,'38b582b00321051c0091019568684122bc23b5f689fd041c03d0e2f76bfa07482060002c07d04d229200aa58201c291c0c3218f0c7f802b038bdc046b81a180238b582b00321051c0091019568684122a823b5f669fd041c03d0e2f74bfa09482060002c0bd0291c4d2328319b00eb582a1c0978201c54320c3346f039fe02b038bdc046a8b2190238b582b00321051c0091019568684122b423b5f645fd041c03d0e2f727fa08482060002c09d0291c4d2228319200aa580978201c0c3246f017fe02b038bdc046a8b31902'),
        (0x2156f88,'38b5051cac300c1cdff7ecff46208000211c28180c31dff7e5ff281ca169dc3001604920a18b800000222950a07fa884281ce17f28300170216a281ce1f76cff'),
        (0x216c78c,'f8b5051c01202e1c0f1c00900024a4360ce0a1006818a630'),
        (0x216c7c8,'38b58cb00c1c0022a156051c02a80170291c2831'),
    ]]


def render(programs,phase_baselines=False,setup_owned=False):
    from native_captured_source import allocation_wrapper,source_wrapper,ALLOCATOR
    selected=[p for p in programs if p['family'] in DEFINITIONS]
    if not selected:return '',[]
    source='';hooks=[];choices=''
    for family in DEFINITIONS:
        own=[p for p in selected if p['family']==family]
        if not own:continue
        d=DEFINITIONS[family]
        source+=allocation_wrapper(family,own,phase_baselines,controller=True)
        hooks.append(dict(address=d['root_allocation'],original=ALLOCATOR,symbol='capture_'+family+'_allocation'))
        for n,p in enumerate(own):
            label=f'missile_{family}_program{n}';table=f'capture_{family}_program{n}_rows'
            ordinal=(f" ldr r1,[sp,#{d['index_stack_offset']}]\n" if 'index_stack_offset' in d else
                f" movs r0,#{d['index_offset']}\n ldr r1,[r5,r0]\n")
            choices+=f''' ldr r0,[r5]
 ldr r1,={d['root_vtable']}
 cmp r0,r1
 bne {label}_next
 ldr r7,[r6,#12]
 ldr r0,={table}
 cmp r7,r0
 bne {label}_next
 ldr r0,[sp,#52]
.global {label}_caller_ready
{label}_caller_ready:
 ldr r1,={d['child_caller']}
 cmp r0,r1
 bne {label}_next
{ordinal}.global {label}_index_ready
{label}_index_ready:
 cmp r1,#{d['rows']}
 blo {label}_valid
 b missile_child_native
{label}_valid:
 str r1,[sp]
 movs r0,#28
 muls r1,r0,r1
 adds r7,r7,r1
 b missile_child_matched
{label}_next:
 b {label}_pool_end
.align 2
.ltorg
{label}_pool_end:
'''
    clear=' bl capture_phase_clear_slot\n' if phase_baselines else ''
    source+=f'''.global missile_child_wrapper,missile_child_matched,missile_child_record_ready
.thumb_func
missile_child_wrapper:
 push {{r0-r7,lr}}
 sub sp,#4
 ldr r4,[sp,#24]
 ldr r0,[r4]
 ldr r1,=0x0217f900
 cmp r0,r1
 beq missile_child_vtable
 b missile_child_native
missile_child_vtable:
 ldr r5,[sp,#20]
 ldr r5,[r5,#0x20]
 subs r5,#0x84
.global missile_child_parent_ready
missile_child_parent_ready:
 ldr r6,=source_capture_records
 movs r2,#32
missile_child_find_root:
 ldr r0,[r6]
 cmp r0,r5
 beq missile_child_root
 adds r6,#16
 subs r2,#1
 bne missile_child_find_root
 b missile_child_native
missile_child_root:
 ldr r0,[r6,#4]
 ldr r1,=0x021c18ac
 cmp r0,r1
 beq missile_child_anchor
 b missile_child_native
missile_child_anchor:
{choices} b missile_child_native
missile_child_matched:
 ldr r0,=source_capture_records
 movs r1,#32
 movs r2,#0
missile_child_find_slot:
 ldr r3,[r0]
 cmp r3,r4
 beq missile_child_slot
 cmp r3,#0
 bne missile_child_slot_next
 cmp r2,#0
 bne missile_child_slot_next
 adds r2,r0,#0
missile_child_slot_next:
 adds r0,#16
 subs r1,#1
 bne missile_child_find_slot
 adds r0,r2,#0
 cmp r0,#0
 beq missile_child_native
missile_child_slot:
 str r4,[r0]
 ldr r1,[r6,#4]
 str r1,[r0,#4]
 ldr r1,[r6,#8]
 ldr r2,[sp]
 lsls r2,r2,#8
 orrs r1,r2
 str r1,[r0,#8]
 str r7,[r0,#12]
{clear}missile_child_record_ready:
 nop
missile_child_native:
 add sp,#4
 pop {{r0-r7}}
 pop {{r3}}
 mov lr,r3
 ldr r3,={CHILD_ORIGINAL|1}
 bx r3
.align 2
.ltorg
'''
    hooks.append(dict(address=CHILD_HOOK,original=CHILD_ORIGINAL,symbol='missile_child_wrapper'))
    if not setup_owned:
        source+=source_wrapper('missile',vtable=0x217f900)
        hooks.append(dict(address=SETUP,original=0x2138ea0,symbol='source_missile_wrapper'))
    return source,hooks
