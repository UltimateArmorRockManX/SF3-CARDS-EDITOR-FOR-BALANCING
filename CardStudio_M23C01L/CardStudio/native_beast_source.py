"""Typed Beast controller lineage with scoped recovery for native null paths.

The native constructor stores an explicit owner at controller+F4. Its leaf
allocator receives the controller in a native stack argument. Both are checked;
actor+8 remains a mutable list link. A failed configured root clears its native
owner busy byte122. A failed configured leaf returns through the guarded native
emitter epilogue instead of calling its constructor with NULL.
"""
CONTROLLER_ALLOC=0x0216c962
SOURCE_ALLOC=0x021505ba
CONTROLLER_VTABLE=0x0217e46c
CONTROLLER_DESTRUCTORS=(0x02150608,0x02150614)
CONTROLLER_RELEASE=0x02136fb4
SOURCE_FAILURE_EPILOGUE=0x021505fa


def context_guards():
    values=[(0x0216c944,'0221a1771c4901226254cff73bf9'),
        (0x0216c9bc,'220100006ce41702'),
        (0x021502b4,'10b5041cf43001602831201c097828300170'),
        (0x021503f0,'18b581b0041c211cf4310a684a49515c002903d10168096988478ae0'),
        (0x02150528,'22010000'),(0x02150558,'201cf4300168054800220a54201c'),
        (0x02150574,'22010000'),(0x02150578,'38b588b0051c0a21'),(0x021505fa,'08b038bd')]
    return [dict(address=a,bytes_hex=b,kind='beast_native_owner_controller_or_failure_frame') for a,b in values]


def beast_source(programs,phase_baselines=False,shared_slash_owned=False):
    from native_captured_source import allocation_wrapper,source_wrapper,release_wrapper,ALLOCATOR,RELEASE
    from native_source_program import FAMILIES,ORIGINAL
    if any(p['family']!='beast_swing' or p['action_type']!=39 or p['source_rows']!=1 for p in programs):
        raise ValueError('Only mapped single-source Beast controllers are supported')
    source=allocation_wrapper('beast_swing',programs,phase_baselines,controller=True,failed_callback='capture_beast_root_failed')
    root_choices=''.join(f''' ldr r1,={p['card_id']}
 cmp r6,r1
 beq capture_beast_root_failed_matched
''' for p in programs)
    source+=f'''.global capture_beast_root_failed,capture_beast_root_flag_released
.thumb_func
capture_beast_root_failed:
 push {{r3,lr}}
 ldr r0,=0x021C18AC
 cmp r5,r0
 bne capture_beast_root_failed_done
 cmp r7,#39
 bne capture_beast_root_failed_done
{root_choices} b capture_beast_root_failed_done
capture_beast_root_failed_matched:
 ldr r1,=0x122
 ldrb r2,[r0,r1]
 cmp r2,#1
 bne capture_beast_root_failed_done
 movs r2,#0
 strb r2,[r0,r1]
capture_beast_root_flag_released:
 nop
capture_beast_root_failed_done:
 pop {{r3,pc}}
.align 2
.ltorg
'''
    def native_if(condition,label):
        if len(programs)<=4:return f' {condition} capture_beast_source_native'
        inverse={'beq':'bne','bne':'beq'}[condition]
        return f' {inverse} {label}_continue\n b capture_beast_source_native\n{label}_continue:'
    choices=''
    for index,p in enumerate(programs):
        label=f'capture_beast_source_program{index}'
        choices+=f''' ldr r0,={p['card_id']}
 cmp r7,r0
 bne {label}_next
 ldr r0,[r6,#12]
 ldr r1,=capture_beast_swing_program{index}_rows
 cmp r0,r1
{native_if('bne',label+'_row')}
 b capture_beast_source_matched
{label}_next:
'''
    clear=' bl capture_phase_clear_slot\n' if phase_baselines else ''
    source+=f'''.global capture_beast_source_allocation,capture_beast_source_allocate,capture_beast_source_failed
.thumb_func
capture_beast_source_allocation:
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
{native_if('beq','capture_beast_nonzero')}
 ldr r6,=source_capture_records
 movs r1,#32
capture_beast_source_find_parent:
 ldr r0,[r6]
 cmp r0,r5
 beq capture_beast_source_parent
 adds r6,#16
 subs r1,#1
 bne capture_beast_source_find_parent
 b capture_beast_source_native
capture_beast_source_parent:
 ldr r0,[r5]
 ldr r1,={CONTROLLER_VTABLE}
 cmp r0,r1
{native_if('bne','capture_beast_vtable')}
 ldr r0,[r6,#4]
 ldr r1,=0x021C18AC
 cmp r0,r1
{native_if('bne','capture_beast_anchor')}
 adds r0,r5,#0
 adds r0,#0xf4
 ldr r0,[r0]
 cmp r0,r1
{native_if('bne','capture_beast_native_owner')}
 ldrb r0,[r6,#8]
 cmp r0,#39
{native_if('bne','capture_beast_action')}
 ldrh r7,[r6,#10]
{choices} b capture_beast_source_native
capture_beast_source_matched:
 str r0,[sp,#16]
 ldr r0,[r6,#4]
 str r0,[sp,#8]
 ldr r0,[r6,#8]
 str r0,[sp,#12]
capture_beast_source_native:
 ldr r0,[sp,#20]
 ldr r1,[sp,#24]
 ldr r2,[sp,#28]
 ldr r3,[sp,#32]
 ldr r4,={ALLOCATOR|1}
capture_beast_source_allocate:
 blx r4
 push {{r0-r3}}
 cmp r0,#0
 bne capture_beast_source_nonnull
 ldr r1,[sp,#32]
 cmp r1,#0
 beq capture_beast_source_return
capture_beast_source_failed:
 ldr r1,={SOURCE_FAILURE_EPILOGUE|1}
 str r1,[sp,#68]
 b capture_beast_source_return
capture_beast_source_nonnull:
 ldr r1,[sp,#32]
 cmp r1,#0
 beq capture_beast_source_return
 adds r4,r0,#0
 ldr r0,=source_capture_records
 movs r1,#32
 movs r2,#0
capture_beast_source_find_slot:
 ldr r3,[r0]
 cmp r3,r4
 beq capture_beast_source_slot
 cmp r3,#0
 bne capture_beast_source_next_slot
 cmp r2,#0
 bne capture_beast_source_next_slot
 adds r2,r0,#0
capture_beast_source_next_slot:
 adds r0,#16
 subs r1,#1
 bne capture_beast_source_find_slot
 cmp r2,#0
 beq capture_beast_source_return
 adds r0,r2,#0
capture_beast_source_slot:
 str r4,[r0]
{clear} ldr r1,[sp,#24]
 str r1,[r0,#4]
 ldr r1,[sp,#28]
 str r1,[r0,#8]
 ldr r1,[sp,#32]
 str r1,[r0,#12]
capture_beast_source_return:
 pop {{r0-r3}}
 add sp,#20
 add sp,#16
 pop {{r4-r7,pc}}
.align 2
.ltorg
'''
    cleanup=release_wrapper(phase_baselines)
    assert cleanup.count(f'={RELEASE|1}')==1
    source+=cleanup.replace('source_capture_release','source_capture_beast_controller_release').replace(f'={RELEASE|1}',f'={CONTROLLER_RELEASE|1}')
    hooks=[dict(address=CONTROLLER_ALLOC,original=ALLOCATOR,symbol='capture_beast_swing_allocation'),
        dict(address=SOURCE_ALLOC,original=ALLOCATOR,symbol='capture_beast_source_allocation')]
    hooks.extend(dict(address=a,original=CONTROLLER_RELEASE,symbol='source_capture_beast_controller_release') for a in CONTROLLER_DESTRUCTORS)
    if not shared_slash_owned:
        source+=source_wrapper('slash')
        hooks.append(dict(address=FAMILIES['slash']['hook'],original=ORIGINAL,symbol='source_slash_wrapper'))
        hooks.extend(dict(address=a,original=RELEASE,symbol='source_capture_release') for a in [0x0214e160,0x0214e16c])
    return source,hooks
