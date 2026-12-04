"""Bubble Hook typed controller phases become immutable leaf emission rows.

The root factory receives PLAYER explicitly. Its native relation-slot query
confirms that live context. Root state/timer pairs select emission0/1/2; no new
attempt counter or list-link ownership inference is used. Leaves outlive roots.
"""
ROOT_ALLOC=0x02140748
ROOT_VTABLE=0x0217fa5c
LEAF_ALLOC=0x02157938
SETUP=0x0215777e
RELATION_QUERY=0x02136d00


def context_guards():
    from native_composite import thumb_bl
    return [dict(address=a,bytes_hex=b.hex(),kind='native_bubble_hook_controller_phase_and_relation') for a,b in [
        (0x02140724,bytes.fromhex('38b582b03c22051c101cf830285805218284f832a8584122c1730321009101956868a423c9f6c6fb041c03d0f6f7a8f806482060002c07d04d229200aa58201c291c0c3217f05ef802b038bd5cfa1702')),
        (0x02140768,thumb_bl(0x02140768,0x02157828)),
        (0x02157952,thumb_bl(0x02157952,0x02157708)),
        (0x0215790c,bytes.fromhex('10b584b0011c2831097802aa1170011c543109885180011c843103910321009141220190131c40680121fb33b2f6cefa041c03d0e0f74cfc05482060002c04d0201c02a90022fff7d9fe04b010bdc046')),
        (0x02157828,bytes.fromhex('70b50c1c051c201c28300178281c28300170201c0168161c89698847291c54310880281c211c0022dff7aef98435301c291c2022a0f6c0ed70bd')),
        (0x02157708,bytes.fromhex('10b50c78031c28300470181c4c88543004804624a4001a514868211d59182022a0f65aee10bd')),
        (0x0215795c,bytes.fromhex('b4f91702')),
        (0x02157864,bytes.fromhex('02218184542142562f214156')),
        (0x021578b2,bytes.fromhex('a08c401ea084a08c002824d10220a08401202077542021562f202056091a201c54300170201c00f018f810bda08c401ea084a08c00280ed1542021562f202056091a201c54300170201c00f006f8201c016809698847')),
        (RELATION_QUERY,bytes.fromhex('401874300078c100014840587047c046fcf81802'))]]


def bubble_hook_source(programs,phase_baselines=False):
    from native_captured_source import allocation_wrapper,source_wrapper,ALLOCATOR
    from native_source_program import ORIGINAL
    if any(p['family']!='bubble_hook' or p['action_type']!=27 or p['source_rows']!=3 for p in programs):
        raise ValueError('Only mapped three-emission Bubble Hook controllers are supported')
    source=allocation_wrapper('bubble_hook',programs,phase_baselines,controller=True)
    def native_if(condition,label):
        inverse={'beq':'bne','bne':'beq'}[condition]
        return f' {inverse} {label}_continue\n b capture_bubble_source_native\n{label}_continue:'
    choices=''
    for index,p in enumerate(programs):
        label=f'capture_bubble_source_program{index}'
        choices+=f''' ldr r0,={p['card_id']}
 cmp r7,r0
 bne {label}_next
 ldr r0,[r6,#12]
 ldr r1,=capture_bubble_hook_program{index}_rows
 cmp r0,r1
{native_if('bne',label+'_row')}
 b capture_bubble_source_matched
{label}_next:
'''
    clear=' bl capture_phase_clear_slot\n' if phase_baselines else ''
    source+=f'''.global capture_bubble_source_allocation,capture_bubble_source_owner_ready,capture_bubble_source_phase_ready
.thumb_func
capture_bubble_source_allocation:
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
{native_if('beq','capture_bubble_nonzero')}
 ldr r6,=source_capture_records
 movs r1,#32
capture_bubble_source_find_parent:
 ldr r0,[r6]
 cmp r0,r5
 beq capture_bubble_source_parent
 adds r6,#16
 subs r1,#1
 bne capture_bubble_source_find_parent
 b capture_bubble_source_native
capture_bubble_source_parent:
 ldr r0,[r5]
 ldr r1,={ROOT_VTABLE}
 cmp r0,r1
{native_if('bne','capture_bubble_vtable')}
 ldr r0,[r6,#4]
 ldr r1,=0x021C18AC
 cmp r0,r1
{native_if('bne','capture_bubble_anchor')}
 adds r0,r5,#0
 movs r1,#0
 ldr r3,={RELATION_QUERY|1}
 blx r3
capture_bubble_source_owner_ready:
 ldr r1,=0x021C18AC
 cmp r0,r1
{native_if('bne','capture_bubble_live_owner')}
 ldrb r0,[r6,#8]
 cmp r0,#27
{native_if('bne','capture_bubble_action')}
 ldrh r7,[r6,#10]
{choices} b capture_bubble_source_native
capture_bubble_source_matched:
 ldrb r1,[r5,#0x1c]
 ldrh r2,[r5,#0x24]
 cmp r1,#0
 bne capture_bubble_source_later
 cmp r2,#2
{native_if('bne','capture_bubble_first_timer')}
 b capture_bubble_source_phase_ready
capture_bubble_source_later:
 cmp r1,#1
{native_if('bne','capture_bubble_later_state')}
 cmp r2,#2
 beq capture_bubble_source_phase_ready
 cmp r2,#0
{native_if('bne','capture_bubble_last_timer')}
 movs r1,#2
capture_bubble_source_phase_ready:
 movs r2,#28
 muls r2,r1,r2
 adds r0,r0,r2
 str r0,[sp,#16]
 ldr r0,[r6,#4]
 str r0,[sp,#8]
 ldr r0,[r6,#8]
 lsls r1,r1,#8
 orrs r0,r1
 str r0,[sp,#12]
capture_bubble_source_native:
 ldr r0,[sp,#20]
 ldr r1,[sp,#24]
 ldr r2,[sp,#28]
 ldr r3,[sp,#32]
 ldr r4,={ALLOCATOR|1}
 blx r4
 push {{r0-r3}}
 cmp r0,#0
 beq capture_bubble_source_return
 ldr r1,[sp,#32]
 cmp r1,#0
 beq capture_bubble_source_return
 adds r4,r0,#0
 ldr r0,=source_capture_records
 movs r1,#32
 movs r2,#0
capture_bubble_source_find_slot:
 ldr r3,[r0]
 cmp r3,r4
 beq capture_bubble_source_slot
 cmp r3,#0
 bne capture_bubble_source_next_slot
 cmp r2,#0
 bne capture_bubble_source_next_slot
 adds r2,r0,#0
capture_bubble_source_next_slot:
 adds r0,#16
 subs r1,#1
 bne capture_bubble_source_find_slot
 cmp r2,#0
 beq capture_bubble_source_return
 adds r0,r2,#0
capture_bubble_source_slot:
 str r4,[r0]
{clear} ldr r1,[sp,#24]
 str r1,[r0,#4]
 ldr r1,[sp,#28]
 str r1,[r0,#8]
 ldr r1,[sp,#32]
 str r1,[r0,#12]
capture_bubble_source_return:
 pop {{r0-r3}}
 add sp,#20
 add sp,#16
 pop {{r4-r7,pc}}
.align 2
.ltorg
'''
    source+=source_wrapper('bubble_hook')
    return source,[dict(address=ROOT_ALLOC,original=ALLOCATOR,symbol='capture_bubble_hook_allocation'),
        dict(address=LEAF_ALLOC,original=ALLOCATOR,symbol='capture_bubble_source_allocation'),
        dict(address=SETUP,original=ORIGINAL,symbol='source_bubble_hook_wrapper')]
