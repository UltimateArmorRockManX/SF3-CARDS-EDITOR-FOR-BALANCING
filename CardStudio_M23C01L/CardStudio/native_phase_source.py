"""Mini Grenade phase rows with native baseline restoration around its update.

This family reuses one collision block. Remaining5..0 selects six native phases
independently of accepted contacts. Only explicitly owned fields are restored
before native update, then the evolved native profile is captured before a row
is applied. Missing/null therefore does not inherit a previous custom row.
"""
UPDATE_POINTER = 0x0217e2f8
UPDATE = 0x0214f404
MINI_GRENADE_KINDS={8:0,275:10,232:2,233:3,234:4,214:1,215:1,216:1,314:1}


def baseline_helpers():
    return '''.global source_capture_baselines,source_capture_baselines_end
.global source_capture_baseline_valid,source_capture_baseline_valid_end
.thumb_func
capture_phase_baseline_address:
 ldr r1,=source_capture_records
 subs r1,r0,r1
 lsrs r1,r1,#4
 movs r2,#28
 muls r1,r2,r1
 ldr r0,=source_capture_baselines
 adds r0,r0,r1
 bx lr
.thumb_func
capture_phase_valid_address:
 ldr r1,=source_capture_records
 subs r1,r0,r1
 lsrs r1,r1,#4
 ldr r0,=source_capture_baseline_valid
 adds r0,r0,r1
 bx lr
.thumb_func
capture_phase_find_record:
 ldr r1,=source_capture_records
 movs r2,#32
capture_phase_find_record_loop:
 ldr r3,[r1]
 cmp r3,r0
 beq capture_phase_find_record_found
 adds r1,#16
 subs r2,#1
 bne capture_phase_find_record_loop
 movs r0,#0
 bx lr
capture_phase_find_record_found:
 ldr r2,[r1,#4]
 ldr r3,=0x021C18AC
 cmp r2,r3
 bne capture_phase_find_record_none
 ldr r2,[r1,#12]
 cmp r2,#0
 beq capture_phase_find_record_none
 adds r0,r1,#0
 bx lr
capture_phase_find_record_none:
 movs r0,#0
 bx lr
.align 2
.ltorg
.thumb_func
capture_phase_clear_slot:
 push {r0-r5,lr}
 sub sp,#4
 adds r4,r0,#0
 bl capture_phase_valid_address
 movs r1,#0
 strb r1,[r0]
 adds r0,r4,#0
 bl capture_phase_baseline_address
 movs r1,#0
 movs r2,#7
capture_phase_clear_slot_loop:
 str r1,[r0]
 adds r0,#4
 subs r2,#1
 bne capture_phase_clear_slot_loop
 add sp,#4
 pop {r0-r5}
 pop {r3}
 mov lr,r3
 bx lr
.thumb_func
capture_phase_snapshot:
 push {r4-r7,lr}
 sub sp,#4
 adds r4,r0,#0
 adds r5,r1,#0
 adds r6,r2,#0
 movs r0,#0x43
 lsls r0,r0,#2
 ldr r7,[r4,r0]
 cmp r7,#0
 beq capture_phase_snapshot_done
 adds r0,r5,#0
 bl capture_phase_baseline_address
 adds r7,#4
 movs r2,#7
capture_phase_snapshot_loop:
 ldr r1,[r7]
 str r1,[r0]
 adds r0,#4
 adds r7,#4
 subs r2,#1
 bne capture_phase_snapshot_loop
 cmp r6,#0
 beq capture_phase_snapshot_done
 adds r0,r5,#0
 bl capture_phase_valid_address
 movs r1,#0x80
 strb r1,[r0]
capture_phase_snapshot_done:
 add sp,#4
 pop {r4-r7,pc}
.thumb_func
capture_phase_restore:
 push {r4-r7,lr}
 sub sp,#4
 adds r4,r0,#0
 adds r5,r1,#0
 adds r0,r5,#0
 bl capture_phase_valid_address
 ldrb r0,[r0]
 movs r1,#0x80
 tst r0,r1
 beq capture_phase_restore_done
 movs r0,#0x43
 lsls r0,r0,#2
 ldr r6,[r4,r0]
 cmp r6,#0
 beq capture_phase_restore_done
 ldr r7,[r5,#12]
 adds r0,r5,#0
 bl capture_phase_baseline_address
 adds r5,r0,#0
 ldrh r0,[r7,#4]
 cmp r0,#0
 beq capture_phase_restore_flags
 ldrh r0,[r5]
 strh r0,[r6,#4]
capture_phase_restore_flags:
 ldr r0,[r6,#8]
 ldr r1,[r7]
 bics r0,r1
 ldr r2,[r5,#4]
 ands r2,r1
 orrs r0,r2
 str r0,[r6,#8]
 ldrh r3,[r7,#6]
 adds r5,#12
 adds r6,#16
 movs r2,#8
capture_phase_restore_effects:
 lsrs r3,r3,#1
 bcc capture_phase_restore_next
 ldrh r0,[r5]
 strh r0,[r6]
capture_phase_restore_next:
 adds r5,#2
 adds r6,#2
 subs r2,#1
 bne capture_phase_restore_effects
capture_phase_restore_done:
 add sp,#4
 pop {r4-r7,pc}
.thumb_func
capture_phase_apply:
 push {r4-r7,lr}
 sub sp,#4
 adds r7,r1,#0
 movs r1,#0x43
 lsls r1,r1,#2
 ldr r4,[r0,r1]
 ldrh r0,[r7,#8]
 ldr r1,=65535
 cmp r0,r1
 beq capture_phase_apply_flags
 strh r0,[r4,#4]
capture_phase_apply_flags:
 ldr r0,[r4,#8]
 ldr r1,[r7]
 bics r0,r1
 ldr r1,[r7,#4]
 orrs r0,r1
 str r0,[r4,#8]
 ldrh r5,[r7,#10]
 adds r6,r7,#0
 adds r6,#12
 adds r4,#16
 movs r2,#8
capture_phase_apply_effects:
 lsrs r5,r5,#1
 bcc capture_phase_apply_next
 ldrh r0,[r6]
 strh r0,[r4]
capture_phase_apply_next:
 adds r4,#2
 adds r6,#2
 subs r2,#1
 bne capture_phase_apply_effects
 add sp,#4
 pop {r4-r7,pc}
.align 2
.ltorg
.align 2
source_capture_baselines: .space 896
source_capture_baselines_end:
source_capture_baseline_valid: .space 32
source_capture_baseline_valid_end:
'''


def phase_source(programs=None):
    source=f'''.global source_mini_grenade_wrapper,source_mini_grenade_baseline_ready
.global source_mini_grenade_phase_update,source_mini_grenade_profile_ready
.thumb_func
source_mini_grenade_wrapper:
 push {{r3-r7,lr}}
 adds r4,r0,#0
 ldr r3,=0x02138EA1
 blx r3
 push {{r0-r3}}
 ldr r0,[r4]
 ldr r1,=0x0217E294
 cmp r0,r1
 bne source_mini_grenade_setup_done
 ldrh r0,[r4,#0x2a]
 cmp r0,#0
 bne source_mini_grenade_setup_done
 adds r0,r4,#0
 bl capture_phase_find_record
 cmp r0,#0
 beq source_mini_grenade_setup_done
 adds r1,r0,#0
 adds r0,r4,#0
 movs r2,#1
 bl capture_phase_snapshot
 adds r0,r4,#0
source_mini_grenade_baseline_ready:
 nop
source_mini_grenade_setup_done:
 pop {{r0-r3}}
 pop {{r3-r7,pc}}
.align 2
.ltorg
.thumb_func
source_mini_grenade_phase_update:
 push {{r3-r7,lr}}
 sub sp,#8
 adds r4,r0,#0
 bl capture_phase_find_record
 cmp r0,#0
 beq source_mini_grenade_update_native
 adds r1,r0,#0
 adds r0,r4,#0
 bl capture_phase_restore
source_mini_grenade_update_native:
 adds r0,r4,#0
 ldr r3,={UPDATE|1}
 blx r3
 push {{r0-r3}}
 adds r0,r4,#0
 bl capture_phase_find_record
 cmp r0,#0
 bne source_mini_grenade_update_record
 b source_mini_grenade_update_done
source_mini_grenade_update_record:
 adds r5,r0,#0
 ldr r0,[r4]
 ldr r1,=0x0217E294
 cmp r0,r1
 beq source_mini_grenade_update_vtable
 b source_mini_grenade_update_done
source_mini_grenade_update_vtable:
 movs r0,#0x43
 lsls r0,r0,#2
 ldr r0,[r4,r0]
 cmp r0,#0
 bne source_mini_grenade_update_block
 b source_mini_grenade_update_done
source_mini_grenade_update_block:
 adds r0,r5,#0
 bl capture_phase_valid_address
 ldrb r1,[r0]
 movs r2,#0x80
 tst r1,r2
 bne source_mini_grenade_update_valid
 b source_mini_grenade_update_done
source_mini_grenade_update_valid:
 adds r0,r4,#0
 adds r1,r5,#0
 movs r2,#0
 bl capture_phase_snapshot
 ldrb r0,[r4,#0x1c]
 ldrh r1,[r4,#0x26]
 cmp r0,#3
 bne source_mini_grenade_check_final
 cmp r1,#1
 blo source_mini_grenade_update_done
 cmp r1,#5
 bhi source_mini_grenade_update_done
 b source_mini_grenade_select_phase
source_mini_grenade_check_final:
 cmp r0,#2
 bne source_mini_grenade_update_done
 cmp r1,#0
 bne source_mini_grenade_update_done
source_mini_grenade_select_phase:
 movs r6,#6
 subs r6,r6,r1
 adds r0,r5,#0
 bl capture_phase_valid_address
 ldrb r1,[r0]
 movs r2,#0x7f
 ands r1,r2
 movs r2,#0
 cmp r1,r6
 beq source_mini_grenade_same_phase
 movs r2,#1
source_mini_grenade_same_phase:
 str r2,[sp,#20]
 movs r1,#0x80
 orrs r1,r6
 strb r1,[r0]
 subs r6,#1
 movs r0,#28
 muls r6,r0,r6
 ldr r1,[r5,#12]
 adds r1,#8
 adds r1,r1,r6
 adds r0,r4,#0
 bl capture_phase_apply
 ldr r0,[sp,#20]
 cmp r0,#0
 beq source_mini_grenade_update_done
 adds r0,r4,#0
source_mini_grenade_profile_ready:
 nop
source_mini_grenade_update_done:
 pop {{r0-r3}}
 add sp,#8
 pop {{r3-r7,pc}}
.align 2
.ltorg
'''
    if any(MINI_GRENADE_KINDS.get(p['donor_id'],0)!=0 for p in programs or []):
        # Match kind to its immutable captured programme. Big Grenade starts
        # at remaining2; elemental grenades expose only native phase index5.
        kinds=MINI_GRENADE_KINDS
        source=source.replace(' ldrh r0,[r4,#0x2a]\n cmp r0,#0\n bne source_mini_grenade_setup_done\n','')
        source=source.replace(' bl capture_phase_find_record\n',' bl capture_mini_grenade_kind_record\n')
        source+='''.global capture_mini_grenade_kind_record,capture_mini_grenade_kind_value_ready
.thumb_func
capture_mini_grenade_kind_record:
 push {r4,r5,lr}
 sub sp,#4
 adds r4,r0,#0
 bl capture_phase_find_record
 cmp r0,#0
 beq capture_mini_grenade_kind_done
 adds r5,r0,#0
 ldrh r1,[r4,#0x2a]
capture_mini_grenade_kind_value_ready:
 ldr r2,[r5,#12]
'''
        for index,p in enumerate(programs):
            if p['donor_id'] not in kinds:raise ValueError('Unmapped Mini Grenade native kind')
            source+=f''' ldr r3,=capture_mini_grenade_program{index}_rows
 cmp r2,r3
 bne capture_mini_grenade_kind_next{index}
 cmp r1,#{kinds[p['donor_id']]}
 bne capture_mini_grenade_kind_none
 adds r0,r5,#0
 b capture_mini_grenade_kind_done
capture_mini_grenade_kind_next{index}:
'''
        source+='''capture_mini_grenade_kind_none:
 movs r0,#0
capture_mini_grenade_kind_done:
 add sp,#4
 pop {r4,r5,pc}
.align 2
.ltorg
'''
    if any(MINI_GRENADE_KINDS.get(p['donor_id'])==1 for p in programs or []):
        # Bobo's block is a live damage receiver while waiting. Restoring a
        # previous source baseline there could undo its native receiver state.
        # Only restore authored fields once native state2 is an active attack.
        before=' adds r1,r0,#0\n adds r0,r4,#0\n bl capture_phase_restore\n'
        if source.count(before)!=1:raise ValueError('Bobo receiver restore guard signature changed')
        source=source.replace(before,''' ldrh r1,[r4,#0x2a]
 cmp r1,#1
 bne source_mini_grenade_bobo_restore_allowed
 ldrb r1,[r4,#0x1c]
 cmp r1,#2
 bne source_mini_grenade_update_native
source_mini_grenade_bobo_restore_allowed:
 adds r1,r0,#0
 adds r0,r4,#0
 bl capture_phase_restore
''',1)
    return source,dict(address=UPDATE_POINTER,original=UPDATE,symbol='source_mini_grenade_phase_update',encoding='thumb_pointer')
