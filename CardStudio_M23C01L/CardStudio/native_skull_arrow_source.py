"""Three native factory attempts and independent optional grounded children."""


def child_source(programmes,phase_baselines=False):
    selected=[p for p in programmes if p['family']=='skull_arrow']
    if not selected or any(p['source_rows']!=6 or p['action_type']!=50 for p in selected):raise ValueError('Skull Arrow requires three root/child role pairs')
    choices=''
    for i,_ in enumerate(selected):
        choices+=f''' ldr r1,=capture_skull_arrow_program{i}_rows
 adds r1,r1,r2
 cmp r0,r1
 beq skull_child_parent_valid
'''
    clear=' bl capture_phase_clear_slot\n' if phase_baselines else ''
    source=f'''.global capture_skull_arrow_child_allocation,skull_child_parent_valid,skull_child_record_ready
.thumb_func
capture_skull_arrow_child_allocation:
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
skull_child_parent_find:
 ldr r0,[r4]
 cmp r0,r5
 beq skull_child_parent_found
 adds r4,#16
 subs r1,#1
 bne skull_child_parent_find
 b skull_child_native
skull_child_parent_found:
 ldr r0,[r5]
 ldr r1,=0x0217fc04
 cmp r0,r1
 bne skull_child_native
 ldr r0,[r4,#4]
 ldr r1,=0x021c18ac
 cmp r0,r1
 bne skull_child_native
 ldrb r0,[r4,#8]
 cmp r0,#50
 bne skull_child_native
 ldrb r2,[r4,#9]
 cmp r2,#3
 bhs skull_child_native
 movs r0,#28
 muls r2,r0,r2
 ldr r0,[r4,#12]
{choices} b skull_child_native
skull_child_parent_valid:
 ldr r6,[r4,#8]
 movs r1,#3
 lsls r1,r1,#8
 adds r6,r6,r1
 adds r7,r0,#0
 adds r7,#84
skull_child_native:
 ldr r0,[sp,#12]
 ldr r1,[sp,#16]
 ldr r2,[sp,#20]
 ldr r3,[sp,#24]
 ldr r4,=0x02009ed9
 blx r4
 push {{r0-r3}}
 cmp r0,#0
 beq skull_child_done
 cmp r7,#0
 beq skull_child_done
 adds r4,r0,#0
 ldr r0,=source_capture_records
 movs r1,#32
 movs r2,#0
skull_child_find_slot:
 ldr r3,[r0]
 cmp r3,r4
 beq skull_child_slot
 cmp r3,#0
 bne skull_child_next_slot
 cmp r2,#0
 bne skull_child_next_slot
 adds r2,r0,#0
skull_child_next_slot:
 adds r0,#16
 subs r1,#1
 bne skull_child_find_slot
 cmp r2,#0
 beq skull_child_done
 adds r0,r2,#0
skull_child_slot:
{clear} str r4,[r0]
 ldr r1,=0x021c18ac
 str r1,[r0,#4]
 str r6,[r0,#8]
 str r7,[r0,#12]
skull_child_record_ready:
 nop
skull_child_done:
 pop {{r0-r3}}
 add sp,#12
 add sp,#16
 pop {{r4-r7,pc}}
.align 2
.ltorg
'''
    from native_captured_source import source_wrapper
    source+=source_wrapper('skull_arrow_child',vtable=0x0217fd54,native_original=0x02139218)
    return source,[dict(address=0x021587fe,original=0x02009ed8,symbol='capture_skull_arrow_child_allocation'),
        dict(address=0x02158c0c,original=0x02139218,symbol='source_skull_arrow_child_wrapper')]
