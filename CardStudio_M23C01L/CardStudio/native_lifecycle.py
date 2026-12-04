"""Bounded BA allocated-chain cancellation through the native cleanup path."""
CANCEL_HOOK = 0x0213bf5c
CANCEL_ORIGINAL = 0x0213bcd4
CANCELLATION_POLICY = 'discard_pending_chain_on_native_cancel'
DEATH_HOOK = 0x02139000
DEATH_ORIGINAL = 0x02139218
DEATH_POLICY = 'discard_pending_chain_on_native_lethal_damage'


def assembly():
    return _wrapper('cancel', CANCEL_ORIGINAL)+_wrapper('death', DEATH_ORIGINAL)


def _wrapper(kind, original):
    return f'''.syntax unified
.cpu arm9e
.thumb
.section .text,"ax",%progbits
.global lifecycle_{kind}_wrapper
.thumb_func
lifecycle_{kind}_wrapper:
 push {{r4,lr}}
 adds r4,r0,#0
 ldr r3,={original|1}
 blx r3
 push {{r0-r3}}
 ldr r0,=0x021C18AC
 cmp r4,r0
 bne lifecycle_{kind}_done
 ldr r0,=scheduler_phase_flag
 movs r1,#0
 strb r1,[r0]
lifecycle_{kind}_done:
 pop {{r0-r3}}
 pop {{r4,pc}}
.align 2
.ltorg
'''
