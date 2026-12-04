"""Rolling Nuts Up detonation:explicit parent allocation toimmutable child row.

The parent collision profile remains the native constructor input for the child.
An independent row overrides only mapped fields after that native copy.
"""


def related_source(programs,shared_slash,phase_baselines=False):
    selected=[p for p in programs if p['family']=='rolling_nuts']
    if not selected or any(p['source_rows']!=2 or p['action_type']!=85 for p in selected):raise ValueError('Rolling source requires root/child roles')
    choices=''
    for i,p in enumerate(selected):
        choices+=f''' ldr r1,=capture_rolling_nuts_program{i}_rows
 cmp r0,r1
 beq rolling_child_parent_valid
'''
    clear=' bl capture_phase_clear_slot\n' if phase_baselines else ''
    source=f'''.global capture_rolling_nuts_child_allocation,rolling_child_parent_valid,rolling_child_record_ready
.thumb_func
capture_rolling_nuts_child_allocation:
 push {{r0-r7,lr}}
 sub sp,#12
 ldr r4,[sp,#48]
 str r4,[sp]
 ldr r5,[sp,#52]
 str r5,[sp,#4]
 movs r6,#0
 movs r7,#0
 ldr r4,=source_capture_records
 movs r1,#32
rolling_child_parent_find:
 ldr r0,[r4]
 cmp r0,r5
 beq rolling_child_parent_found
 adds r4,#16
 subs r1,#1
 bne rolling_child_parent_find
 b rolling_child_native
rolling_child_parent_found:
 ldr r0,[r5]
 ldr r1,=0x0218244C
 cmp r0,r1
 bne rolling_child_native
 ldr r0,[r4,#4]
 ldr r1,=0x021C18AC
 cmp r0,r1
 bne rolling_child_native
 ldrb r0,[r4,#8]
 cmp r0,#85
 bne rolling_child_native
 ldr r0,[r4,#12]
{choices} b rolling_child_native
rolling_child_parent_valid:
 ldr r6,[r4,#8]
 movs r1,#1
 lsls r1,r1,#8
 orrs r6,r1
 adds r7,r0,#0
 adds r7,#28
rolling_child_native:
 ldr r0,[sp,#12]
 ldr r1,[sp,#16]
 ldr r2,[sp,#20]
 ldr r3,[sp,#24]
 ldr r4,=0x02009ED9
 blx r4
 push {{r0-r3}}
 cmp r0,#0
 beq rolling_child_done
 cmp r7,#0
 beq rolling_child_done
 adds r4,r0,#0
 ldr r0,=source_capture_records
 movs r1,#32
 movs r2,#0
rolling_child_find_slot:
 ldr r3,[r0]
 cmp r3,r4
 beq rolling_child_slot
 cmp r3,#0
 bne rolling_child_next_slot
 cmp r2,#0
 bne rolling_child_next_slot
 adds r2,r0,#0
rolling_child_next_slot:
 adds r0,#16
 subs r1,#1
 bne rolling_child_find_slot
 cmp r2,#0
 beq rolling_child_done
 adds r0,r2,#0
rolling_child_slot:
{clear} str r4,[r0]
 ldr r1,=0x021C18AC
 str r1,[r0,#4]
 str r6,[r0,#8]
 str r7,[r0,#12]
rolling_child_record_ready:
 nop
rolling_child_done:
 pop {{r0-r3}}
 add sp,#12
 add sp,#16
 pop {{r4-r7,pc}}
.align 2
.ltorg
'''
    hooks=[dict(address=0x0217224e,original=0x02009ed8,symbol='capture_rolling_nuts_child_allocation')]
    if not shared_slash:
        from native_captured_source import source_wrapper
        source+=source_wrapper('slash');hooks.append(dict(address=0x0214dff0,original=0x02138ea0,symbol='source_slash_wrapper'))
    return source,hooks
