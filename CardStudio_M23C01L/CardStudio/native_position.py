"""Optional BA two-phase lock-on anchor preservation, not general movement."""
RETURN_HOOK=0x0213c930
RETURN_ORIGINAL=0x021374b4
POSITION_POLICIES=('native','keep_lockon_anchor')


def assembly():
    return '''
.align 2
.global position_return_wrapper,position_return_skips
.thumb_func
position_return_wrapper:
 push {r0-r4,lr}
 ldr r2,=0x021C18AC
 cmp r0,r2
 bne position_native
 ldr r2,=scheduler_phase_flag
 ldrb r2,[r2]
 cmp r2,#1
 bne position_native
 ldr r2,=0x0221D7A8
 ldrh r3,[r2,#8]
 ldr r4,=399
 cmp r3,r4
 bne position_native
 ldrb r3,[r2,#1]
 cmp r3,#0x42
 bne position_native
 @ Keep the attack cell and retire the saved native return bookmark.
 adds r2,r0,#0
 adds r2,#0x5a
 ldr r4,=0xFF80
 strh r4,[r2]
 ldr r2,=position_return_skips
 ldr r3,[r2]
 adds r3,#1
 str r3,[r2]
 pop {r0-r4,pc}
position_native:
 ldr r3,=0x021374B5
 blx r3
 str r0,[sp]
 pop {r0-r4,pc}
.align 2
.ltorg
position_return_skips: .word 0
'''
