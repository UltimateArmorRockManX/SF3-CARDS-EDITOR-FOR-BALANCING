.syntax unified
.cpu arm9e
.thumb
.section .text,"ax",%progbits
.global _start
.thumb_func
_start:
 push {r0-r7,lr}
 ldr r4,[sp,#0]
 ldr r5,=0x021C19C4
 cmp r4,r5
 bne done
 ldr r5,=phase_flag
 ldrb r7,[r5]
 cmp r7,#1
 beq pending
 @ Phase 2 was dispatched through the original prepare/permission/init path.
 @ Clear the latch; the active type is now Wide, so it cannot re-arm Vulcan.
 movs r7,#0
 strb r7,[r5]
 ldr r4,=0x0221D7A8
 ldrh r6,[r4,#8]
 ldr r3,=399
 cmp r6,r3
 bne done
 ldrb r6,[r4,#1]
 cmp r6,#0x42
 bne done
 ldr r4,=0x021C18AC
 ldr r6,[r4,#0x1c]
 cmp r6,#0
 beq done
 movs r6,#1
 strb r6,[r5]
 b done
pending:
 ldr r4,=0x021C18AC
 ldr r6,[r4,#0x1c]
 cmp r6,#0
 bne done
 ldr r4,=0x0218F2C0
 ldrb r6,[r4]
 cmp r6,#0
 beq reset
 ldrb r7,[r4,#1]
 cmp r7,#12
 bhi reset
 cmp r6,r7
 bhi reset
 @ Re-use the ALREADY CONSUMED slot, not the next selected card's slot.
 subs r6,#1
 lsls r7,r6,#1
 adds r7,r7,r4
 ldrh r7,[r7,#6]
 ldr r3,=399
 cmp r7,r3
 bne reset
 ldr r1,=0x0218F31C
 movs r7,#44
 muls r7,r6,r7
 adds r1,r1,r7
 ldr r0,=wide_action
 movs r2,#11
copy_descriptor:
 ldr r3,[r0]
 str r3,[r1]
 adds r0,#4
 adds r1,#4
 subs r2,#1
 bne copy_descriptor
 strb r6,[r4]
 movs r6,#2
 strb r6,[r5]
 movs r0,#1
 str r0,[sp,#0]
 pop {r0-r7,pc}
reset:
 movs r6,#0
 strb r6,[r5]
done:
 ldr r0,[sp,#0]
 ldr r1,[sp,#4]
 ldr r3,=0x0213B9DD
 blx r3
 str r0,[sp,#0]
 pop {r0-r7,pc}
.align 2
wide_action:
.byte 0,26,0,4,4,8,6,0,143,1,0,0,0,4,2,0,91,0,0,0,1,1,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
.align 2
phase_flag: .byte 0
.align 2
