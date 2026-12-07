"""Per-object Mirror DOT damage, preserving native geometry, cadence and HP floor."""


def required(programs):
    return any(op.get('op')=='field_object' and 'dot_damage' in op
        for p in programs for op in p.get('operations',[]))


def hooks(programs):
    if not required(programs):return []
    return [dict(address=0x2175bbc,original=0x2138f0c,symbol='mirror_dot_damage'),
        dict(address=0x2175bc8,original=0x213826c,symbol='mirror_dot_retire'),
        dict(address=0x2175bd4,original=0x213826c,symbol='mirror_dot_retire')]


def regions(symbols,origin,programs):
    if not required(programs):return []
    return [dict(symbol='mirror_dot_records',offset=symbols['mirror_dot_records']-origin,bytes=512)]


def source(programs,text):
    if not required(programs):return text
    marker='field_object_clear_reused:\n push {r0-r3,lr}\n'
    assert text.count(marker)==1
    text=text.replace(marker,marker+' bl mirror_dot_clear\n',1)
    return text+ASM


ASM='''.global mirror_dot_records,mirror_dot_register,mirror_dot_clear
.thumb_func
mirror_dot_clear:
 push {r0-r3,lr}
 ldr r1,=mirror_dot_records
 movs r2,#32
mirror_dot_clear_scan:
 ldr r3,[r1]
 cmp r3,r0
 bne mirror_dot_clear_next
 movs r3,#0
 str r3,[r1]
 str r3,[r1,#4]
 str r3,[r1,#8]
 str r3,[r1,#12]
mirror_dot_clear_next:
 adds r1,#16
 subs r2,#1
 bne mirror_dot_clear_scan
 pop {r0-r3,pc}
.align 2
.ltorg
.thumb_func
mirror_dot_register:
 push {r0-r4,lr}
 bl mirror_dot_clear
 ldr r3,=mirror_dot_records
 movs r4,#32
mirror_dot_register_scan:
 ldr r2,[r3]
 cmp r2,#0
 beq mirror_dot_register_slot
 adds r3,#16
 subs r4,#1
 bne mirror_dot_register_scan
 b mirror_dot_register_done
mirror_dot_register_slot:
 str r0,[r3]
 str r1,[r3,#4]
.global mirror_dot_registered
mirror_dot_registered:
 nop
mirror_dot_register_done:
 pop {r0-r4,pc}
.align 2
.ltorg
.global mirror_dot_damage
.thumb_func
mirror_dot_damage:
 push {r0-r7,lr}
 sub sp,#4
 ldr r4,[sp,#48]
 ldr r0,[sp,#52]
 ldr r1,=0x02175b2d
 .global mirror_dot_caller_ready
mirror_dot_caller_ready:
 cmp r0,r1
 bne mirror_dot_native
 ldr r0,[r4]
 ldr r1,=0x02182ca8
 cmp r0,r1
 bne mirror_dot_native
 ldr r0,[r4,#0x20]
 movs r1,#1
 tst r0,r1
 beq mirror_dot_native
 ldr r6,=mirror_dot_records
 movs r7,#32
mirror_dot_find:
 ldr r0,[r6]
 cmp r0,r4
 beq mirror_dot_found
 adds r6,#16
 subs r7,#1
 bne mirror_dot_find
 b mirror_dot_native
mirror_dot_found:
 ldr r1,[r6,#4]
 ldr r0,[sp,#4]
 movs r2,#0xf4
 ldrsh r2,[r0,r2]
 subs r2,#10
 cmp r2,#0
 ble mirror_dot_zero
 cmp r1,r2
 bls mirror_dot_limit_ready
 adds r1,r2,#0
mirror_dot_limit_ready:
 str r1,[sp,#8]
 b mirror_dot_ready
mirror_dot_zero:
 movs r1,#0
 str r1,[sp,#8]
.global mirror_dot_ready
mirror_dot_ready:
 nop
mirror_dot_native:
 ldr r0,[sp,#4]
 ldr r1,[sp,#8]
 ldr r2,[sp,#12]
 ldr r3,[sp,#16]
 cmp r1,#0
 beq mirror_dot_done
 ldr r4,=0x02138f0d
 blx r4
 str r0,[sp,#4]
 str r1,[sp,#8]
 str r2,[sp,#12]
 str r3,[sp,#16]
mirror_dot_done:
 add sp,#4
 pop {r0-r7,pc}
.align 2
.ltorg
.global mirror_dot_retire
.thumb_func
mirror_dot_retire:
 push {r0-r7,lr}
 sub sp,#4
 bl mirror_dot_clear
 add sp,#4
 ldr r3,[sp,#32]
 mov lr,r3
 ldr r3,=0x0213826d
 str r3,[sp,#32]
 pop {r0-r7,pc}
.align 2
.ltorg
mirror_dot_records: .space 512
'''
