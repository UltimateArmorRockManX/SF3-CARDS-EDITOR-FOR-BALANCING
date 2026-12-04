"""Vulcan rows captured from explicit native constructor arguments.

PLAYER+26 is the allocation-attempt ordinal before the caller increments it.
Parameter byteD is only the column remainder. Neither list adjacency nor the
number of accepted collisions selects the row. Original constructor runs first.
"""
CONSTRUCTOR=0x0216f4ec
CONSTRUCTOR_CALL=0x0216d882
VTABLE=0x02181dd0


def context_guards():
    return [dict(address=a,bytes_hex=b,kind='native_vulcan_constructor_arguments_and_ordinal') for a,b in [
        (CONSTRUCTOR,'38b50c1c051c206828300178281c28300170a0680188281c54300180607b03213df7f6ed281c29300170281c54300188462080002952207b0022a8846168281cc9f7b8fc38bd0000'),
        (0x0216d838,'4d2002948000205803210c300390201c54300490e08c3ff756ec02a84173052101730320009001944122131c60680121db339cf635fb051c03d0caf7b3fc15482860002d03d0281c02a901f033fee08c401ce084e08c0928')]]


def vulcan_source(programs,phase_baselines=False):
    from native_source_program import row_source
    from native_captured_source import source_wrapper
    choices='';rows=''
    for i,p in enumerate(programs):
        if p['family']!='vulcan_seed' or p['action_type']!=66 or p['source_rows']!=9:
            raise ValueError('Vulcan requires mapped action66 and9 constructor rows')
        label=f'capture_vulcan_program{i}'
        choices+=f''' ldr r0,={p['card_id']}
 cmp r1,r0
 bne {label}_next
 ldr r0,={label}_rows
 str r0,[sp,#8]
 b capture_vulcan_selected
{label}_next:
'''
        rows+='.align 2\n'+label+'_rows:\n'+''.join(row_source(h) for h in p['hits'])
    clear=' adds r0,r6,#0\n bl capture_phase_clear_slot\n' if phase_baselines else ''
    asm=f'''.global capture_vulcan_constructor,capture_vulcan_before_native,capture_vulcan_record_ready
.thumb_func
capture_vulcan_constructor:
 push {{r0-r7,lr}}
 sub sp,#12
 adds r4,r0,#0
 adds r5,r1,#0
 movs r0,#0
 str r0,[sp]
 str r0,[sp,#4]
 str r0,[sp,#8]
 ldr r6,[r5]
 ldr r0,=0x021C18AC
 cmp r6,r0
 beq capture_vulcan_PLAYER
 b capture_vulcan_native
capture_vulcan_PLAYER:
 ldr r0,=0x134
 ldr r0,[r6,r0]
 ldr r1,=0x0221D7A8
 cmp r0,r1
 beq capture_vulcan_descriptor
 b capture_vulcan_native
capture_vulcan_descriptor:
 ldrb r2,[r0,#1]
 cmp r2,#66
 beq capture_vulcan_action
 b capture_vulcan_native
capture_vulcan_action:
 ldrh r7,[r6,#0x26]
 cmp r7,#9
 blo capture_vulcan_ordinal
 b capture_vulcan_native
capture_vulcan_ordinal:
 ldrh r1,[r0,#8]
{choices} b capture_vulcan_native
capture_vulcan_selected:
 str r6,[sp]
 lsls r1,r1,#16
 lsls r0,r7,#8
 orrs r1,r0
 orrs r1,r2
 str r1,[sp,#4]
 movs r0,#28
 muls r7,r0,r7
 ldr r0,[sp,#8]
 adds r0,r0,r7
 str r0,[sp,#8]
capture_vulcan_native:
 ldr r0,[sp,#12]
 ldr r1,[sp,#16]
 ldr r3,={CONSTRUCTOR|1}
capture_vulcan_before_native:
 blx r3
 push {{r0-r3}}
 ldr r0,=source_capture_records
 movs r1,#32
 movs r2,#0
capture_vulcan_find:
 ldr r3,[r0]
 cmp r3,r4
 beq capture_vulcan_slot
 cmp r3,#0
 bne capture_vulcan_next
 cmp r2,#0
 bne capture_vulcan_next
 adds r2,r0,#0
capture_vulcan_next:
 adds r0,#16
 subs r1,#1
 bne capture_vulcan_find
 cmp r2,#0
 bne capture_vulcan_free
 b capture_vulcan_done
capture_vulcan_free:
 adds r0,r2,#0
capture_vulcan_slot:
 adds r6,r0,#0
{clear} str r4,[r6]
 ldr r0,[sp,#16]
 str r0,[r6,#4]
 ldr r0,[sp,#20]
 str r0,[r6,#8]
 ldr r0,[sp,#24]
 str r0,[r6,#12]
capture_vulcan_record_ready:
 adds r0,r4,#0
 bl source_vulcan_seed_wrapper
capture_vulcan_done:
 pop {{r0-r3}}
 add sp,#28
 pop {{r4-r7,pc}}
.align 2
.ltorg
{rows}
'''
    return asm+source_wrapper('vulcan_seed',call_original=False),[
        dict(address=CONSTRUCTOR_CALL,original=CONSTRUCTOR,symbol='capture_vulcan_constructor')]
