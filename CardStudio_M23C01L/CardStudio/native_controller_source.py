"""Bounded Drill Arm controller -> source factory provenance and attempt rows.

Capture the native controller's explicit PLAYER anchor once. Its source
allocator uses that controller as an explicit argument. Propagate the captured
card/action/anchor, and advance an allocation-attempt ordinal independently of
accepted contacts, native address reuse or the later selected descriptor.
"""
CONTROLLER_ALLOC=0x021413a6
SOURCE_ALLOC=0x02174da8
CONTROLLER_VTABLE=0x02182b70
CONTROLLER_DESTRUCTORS=(0x02174dd0,0x02174ddc)
CONTROLLER_RELEASE=0x021369a8


def controller_source(programs,phase_baselines=False,has_slash=False):
    from native_captured_source import allocation_wrapper,source_wrapper,release_wrapper,ALLOCATOR,RELEASE
    from native_source_program import FAMILIES,ORIGINAL
    if any(p['family']!='drill_arm' or p['action_type']!=0x53 or p['source_rows']!=3 for p in programs):
        raise ValueError('Only mapped three-attempt Drill Arm controllers are supported')
    source=allocation_wrapper('drill_arm',programs,phase_baselines,controller=True)
    def native_if(condition,label):
        if len(programs)<=4:return f' {condition} capture_drill_source_native'
        inverse={'beq':'bne','bne':'beq','bhs':'blo'}[condition]
        return f' {inverse} {label}_continue\n b capture_drill_source_native\n{label}_continue:'
    choices=''
    for index,program in enumerate(programs):
        label=f'capture_drill_source_program{index}'
        choices+=f''' ldr r0,={program['card_id']}
 cmp r7,r0
 bne {label}_next
 ldr r0,[r6,#12]
 ldr r1,=capture_drill_arm_program{index}_rows
 cmp r0,r1
{native_if('bne',label+'_row')}
 b capture_drill_source_matched
{label}_next:
'''
    clear=' bl capture_phase_clear_slot\n' if phase_baselines else ''
    source+=f'''.global capture_drill_source_allocation
.thumb_func
capture_drill_source_allocation:
 push {{r0-r7,lr}}
 sub sp,#20
 ldr r4,[sp,#56]
 str r4,[sp]
 ldr r5,[sp,#60]
 str r5,[sp,#4]
 movs r0,#0
 str r0,[sp,#8]
 str r0,[sp,#12]
 str r0,[sp,#16]
 cmp r5,#0
{native_if('beq','capture_drill_nonzero')}
 ldr r6,=source_capture_records
 movs r1,#32
capture_drill_source_find_parent:
 ldr r0,[r6]
 cmp r0,r5
 beq capture_drill_source_parent
 adds r6,#16
 subs r1,#1
 bne capture_drill_source_find_parent
 b capture_drill_source_native
capture_drill_source_parent:
 ldr r0,[r5]
 ldr r1,={CONTROLLER_VTABLE}
 cmp r0,r1
{native_if('bne','capture_drill_vtable')}
 ldr r0,[r6,#4]
 ldr r1,=0x021C18AC
 cmp r0,r1
{native_if('bne','capture_drill_anchor')}
 ldrb r0,[r6,#8]
 cmp r0,#0x53
{native_if('bne','capture_drill_action')}
 ldrh r7,[r6,#10]
{choices} b capture_drill_source_native
capture_drill_source_matched:
 ldrb r1,[r6,#9]
 cmp r1,#3
 bhs capture_drill_source_native
 movs r2,#28
 muls r2,r1,r2
 adds r0,r0,r2
 str r0,[sp,#16]
 ldr r0,[r6,#4]
 str r0,[sp,#8]
 ldr r0,[r6,#8]
 str r0,[sp,#12]
 adds r1,#1
 strb r1,[r6,#9]
capture_drill_source_native:
 ldr r0,[sp,#20]
 ldr r1,[sp,#24]
 ldr r2,[sp,#28]
 ldr r3,[sp,#32]
 ldr r4,={ALLOCATOR|1}
 blx r4
 push {{r0-r3}}
 cmp r0,#0
 beq capture_drill_source_return
 ldr r1,[sp,#32]
 cmp r1,#0
 beq capture_drill_source_return
 adds r4,r0,#0
 ldr r0,=source_capture_records
 movs r1,#32
 movs r2,#0
capture_drill_source_find_slot:
 ldr r3,[r0]
 cmp r3,r4
 beq capture_drill_source_slot
 cmp r3,#0
 bne capture_drill_source_next_slot
 cmp r2,#0
 bne capture_drill_source_next_slot
 adds r2,r0,#0
capture_drill_source_next_slot:
 adds r0,#16
 subs r1,#1
 bne capture_drill_source_find_slot
 cmp r2,#0
 beq capture_drill_source_return
 adds r0,r2,#0
capture_drill_source_slot:
 str r4,[r0]
{clear} ldr r1,[sp,#24]
 str r1,[r0,#4]
 ldr r1,[sp,#28]
 str r1,[r0,#8]
 ldr r1,[sp,#32]
 str r1,[r0,#12]
capture_drill_source_return:
 pop {{r0-r3}}
 add sp,#20
 add sp,#16
 pop {{r4-r7,pc}}
.align 2
.ltorg
'''
    cleanup=release_wrapper(phase_baselines)
    assert cleanup.count(f'={RELEASE|1}')==1
    source+=cleanup.replace('source_capture_release','source_capture_controller_release').replace(f'={RELEASE|1}',f'={CONTROLLER_RELEASE|1}')
    hooks=[dict(address=CONTROLLER_ALLOC,original=ALLOCATOR,symbol='capture_drill_arm_allocation'),
        dict(address=SOURCE_ALLOC,original=ALLOCATOR,symbol='capture_drill_source_allocation')]
    hooks.extend(dict(address=a,original=CONTROLLER_RELEASE,symbol='source_capture_controller_release') for a in CONTROLLER_DESTRUCTORS)
    if not has_slash:
        source+=source_wrapper('slash')
        hooks.append(dict(address=FAMILIES['slash']['hook'],original=ORIGINAL,symbol='source_slash_wrapper'))
        hooks.extend(dict(address=a,original=RELEASE,symbol='source_capture_release') for a in [0x0214e160,0x0214e16c])
    return source,hooks
