"""BA Air Spread: one Cannon-class source, three conditional native phases.

The initial flight must enter the native burst before rows1/2 exist. Subsequent
burst substates progress independently of accepted contacts. Shared Cannon hooks
dispatch by captured action; the phase header is never an ordinary Cannon row.
"""
UPDATE_POINTER = 0x0217d4c8
UPDATE = 0x0213ef40


def air_spread_source():
    source=f'''.global source_air_spread_wrapper,source_air_spread_phase_update
.global source_air_spread_profile_ready
.thumb_func
source_air_spread_wrapper:
 push {{r3-r7,lr}}
 adds r4,r0,#0
 ldr r3,=0x02138EA1
 blx r3
 push {{r0-r3}}
 adds r0,r4,#0
 bl capture_phase_find_record
 cmp r0,#0
 beq source_air_spread_setup_done
 ldrb r1,[r0,#8]
 cmp r1,#14
 beq source_air_spread_setup_air
 adds r0,r4,#0
 bl source_cannon_wrapper
 b source_air_spread_setup_done
source_air_spread_setup_air:
 adds r0,r4,#0
 bl capture_air_spread_record
 cmp r0,#0
 beq source_air_spread_setup_done
 adds r5,r0,#0
 adds r1,r0,#0
 adds r0,r4,#0
 movs r2,#1
 bl capture_phase_snapshot
 adds r0,r4,#0
 adds r1,r5,#0
 bl capture_air_spread_apply
source_air_spread_setup_done:
 pop {{r0-r3}}
 pop {{r3-r7,pc}}
.align 2
.ltorg
.thumb_func
capture_air_spread_record:
 push {{r4,lr}}
 adds r4,r0,#0
 ldr r1,[r4]
 ldr r2,=0x0217D464
 cmp r1,r2
 bne capture_air_spread_none
 movs r1,#0x49
 lsls r1,r1,#2
 ldrh r1,[r4,r1]
 cmp r1,#3
 bne capture_air_spread_none
 movs r1,#0x43
 lsls r1,r1,#2
 ldr r1,[r4,r1]
 cmp r1,#0
 beq capture_air_spread_none
 bl capture_phase_find_record
 cmp r0,#0
 beq capture_air_spread_record_done
 ldrb r1,[r0,#8]
 cmp r1,#14
 beq capture_air_spread_record_done
capture_air_spread_none:
 movs r0,#0
capture_air_spread_record_done:
 pop {{r4,pc}}
.align 2
.ltorg
.thumb_func
source_air_spread_phase_update:
 push {{r3-r7,lr}}
 adds r4,r0,#0
 bl capture_air_spread_record
 cmp r0,#0
 beq source_air_spread_native_update
 adds r1,r0,#0
 adds r0,r4,#0
 bl capture_phase_restore
source_air_spread_native_update:
 adds r0,r4,#0
 ldr r3,={UPDATE|1}
 blx r3
 push {{r0-r3}}
 adds r0,r4,#0
 bl capture_air_spread_record
 cmp r0,#0
 beq source_air_spread_update_done
 adds r5,r0,#0
 bl capture_phase_valid_address
 ldrb r0,[r0]
 movs r1,#0x80
 tst r0,r1
 beq source_air_spread_update_done
 adds r0,r4,#0
 adds r1,r5,#0
 movs r2,#0
 bl capture_phase_snapshot
 adds r0,r4,#0
 adds r1,r5,#0
 bl capture_air_spread_apply
source_air_spread_update_done:
 pop {{r0-r3}}
 pop {{r3-r7,pc}}
.align 2
.ltorg
.thumb_func
capture_air_spread_apply:
 push {{r4-r7,lr}}
 sub sp,#4
 adds r4,r0,#0
 adds r5,r1,#0
 ldrb r0,[r4,#0x1c]
 movs r6,#0
 cmp r0,#0
 beq capture_air_spread_selected
 cmp r0,#1
 bne capture_air_spread_apply_done
 ldrb r6,[r4,#0x1d]
 cmp r6,#4
 bhi capture_air_spread_apply_done
 lsrs r6,r6,#1
capture_air_spread_selected:
 adds r6,#1
 adds r0,r5,#0
 bl capture_phase_valid_address
 ldrb r1,[r0]
 movs r2,#0x7f
 ands r1,r2
 movs r7,#0
 cmp r1,r6
 beq capture_air_spread_same_phase
 movs r7,#1
capture_air_spread_same_phase:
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
 cmp r7,#0
 beq capture_air_spread_apply_done
 adds r0,r4,#0
source_air_spread_profile_ready:
 nop
capture_air_spread_apply_done:
 add sp,#4
 pop {{r4-r7,pc}}
.align 2
.ltorg
'''
    return source,dict(address=UPDATE_POINTER,original=UPDATE,
        symbol='source_air_spread_phase_update',encoding='thumb_pointer')
