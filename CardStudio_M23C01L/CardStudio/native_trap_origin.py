"""Native trap placement provenance, keyed to actual board cells.

Keep current and pending origins separate while native panels transition.
Counter ID rewrites must not erase the authored card that placed the trap.
"""
import hashlib
import struct


def required(programs):
    return any(p['family'] in ('trap_counter','anti_sword_counter') and p['card_id']!=p['donor_id'] for p in programs)


def validate_bank(raw,programs):
    if not required(programs):return
    from legacy.nds import NDS
    table,size=struct.unpack_from('<II',raw,0x50)
    row=next((struct.unpack_from('<8I',raw,p) for p in range(table,table+size,32) if struct.unpack_from('<I',raw,p)[0]==58),None)
    if row is None or row[1:4]!=(0x219b0a0,384,0) or row[7]:raise ValueError('Native trap placement bank layout changed')
    lo,hi=NDS(raw).fat[row[6]]
    if hi-lo!=384 or hashlib.sha256(raw[lo:hi]).hexdigest()!=BANK_SHA:raise ValueError('Native trap placement bank changed')


def context_guards(programs):
    return [dict(address=a,bytes_hex=b,kind='native_trap_cell_origin') for a,b in GUARD_BYTES] if required(programs) else []


def regions(symbols,origin,programs):
    if not required(programs):return []
    return [dict(symbol=name,offset=symbols[name]-origin,bytes=size,kind=kind) for name,size,kind in (
        ('trap_origin_cells',480,'native_trap_current_and_pending_cell_origins'),
        ('trap_origin_context',16,'native_trap_synchronous_paint_context'),
        ('trap_origin_actions',32,'native_trap_retaliation_owner_origins'))]


def counter_lookup():
    return ''' push {r2,r3}
 ldr r0,=trap_origin_actions
 ldr r1,[r0]
 cmp r1,r5
 beq trap_origin_counter_owner
 adds r0,#16
 ldr r1,[r0]
 cmp r1,r5
 bne trap_origin_counter_done
trap_origin_counter_owner:
 ldr r1,[r0,#8]
 cmp r1,r6
 bne trap_origin_counter_done
 ldr r1,[r0,#12]
 cmp r1,#14
 bne trap_origin_counter_burst
 ldrb r1,[r2,#1]
 cmp r1,#98
 bne trap_origin_counter_done
 b trap_origin_counter_admit
trap_origin_counter_burst:
 ldrb r1,[r2,#1]
 cmp r1,#97
 bne trap_origin_counter_done
trap_origin_counter_admit:
 ldr r6,[r0,#4]
trap_origin_counter_done:
 pop {r2,r3}
'''


ASM='''.global trap_origin_paint
.thumb_func
trap_origin_paint:
 push {r0-r7,lr}
 sub sp,#28
 ldr r0,[sp,#64]
 str r0,[sp]
 ldr r4,=trap_origin_context
 ldr r0,[r4]
 str r0,[sp,#4]
 ldr r0,[r4,#4]
 str r0,[sp,#8]
 ldr r0,[r4,#8]
 str r0,[sp,#12]
 ldr r0,[r4,#12]
 str r0,[sp,#16]
 movs r0,#0
 str r0,[r4]
 ldr r7,[sp,#68]
 ldr r0,=0x0219b1b5
.global trap_origin_paint_caller_ready
trap_origin_paint_caller_ready:
 cmp r7,r0
 bne origin_paint_call
 ldr r5,[sp,#44]
 bl trap_parent_valid
 cmp r0,#0
 beq origin_paint_call
 ldr r0,=0x134
 ldr r6,[r5,r0]
 ldr r0,=0x02000000
 cmp r6,r0
 blo origin_paint_call
 ldr r0,=0x02400000-44
 cmp r6,r0
 bhi origin_paint_call
 ldrb r0,[r6,#1]
 cmp r0,#94
 bne origin_paint_call
 ldrb r7,[r6,#2]
 cmp r7,#5
 blo origin_paint_call
 cmp r7,#9
 bhi origin_paint_call
 adds r7,#8
 ldr r0,[sp]
 lsls r1,r0,#16
 lsrs r1,r1,#16
 cmp r1,r7
 bne origin_paint_call
 lsrs r0,r0,#16
 movs r1,#0x28
 ldrb r1,[r5,r1]
 cmp r0,r1
 bne origin_paint_call
 str r5,[r4]
 ldrh r1,[r6,#8]
 str r1,[r4,#4]
 str r7,[r4,#8]
 str r0,[r4,#12]
 adds r0,r4,#0
.global trap_origin_paint_ready
trap_origin_paint_ready:
 nop
origin_paint_call:
 ldr r0,[sp,#28]
 ldr r1,[sp,#32]
 ldr r2,[sp,#36]
 ldr r3,[sp,#40]
 ldr r4,=0x01ffc644
 blx r4
 str r0,[sp,#28]
 str r1,[sp,#32]
 str r2,[sp,#36]
 str r3,[sp,#40]
 ldr r4,=trap_origin_context
 ldr r0,[sp,#4]
 str r0,[r4]
 ldr r0,[sp,#8]
 str r0,[r4,#4]
 ldr r0,[sp,#12]
 str r0,[r4,#8]
 ldr r0,[sp,#16]
 str r0,[r4,#12]
 add sp,#28
 pop {r0-r7,pc}
.align 2
.ltorg
.thumb_func
origin_cell_slot:
 push {r1-r4,lr}
 adds r4,r0,#0
 @ Native board update temporarily detaches the cell from the grid. Resolve
 @ previously bound actors first; only new bindings need the live grid slot.
 ldr r2,=trap_origin_cells
 movs r3,#15
origin_cell_existing:
 ldr r0,[r2]
 cmp r0,r4
 beq origin_cell_return
 adds r2,#32
 subs r3,#1
 bne origin_cell_existing
 ldr r1,=0x02188a28
 ldr r2,=trap_origin_cells
 movs r3,#15
origin_cell_scan:
 ldr r0,[r1]
 cmp r0,r4
 beq origin_cell_found
 adds r1,#8
 adds r2,#32
 subs r3,#1
 bne origin_cell_scan
 movs r0,#0
 pop {r1-r4,pc}
origin_cell_found:
 ldr r0,[r2]
 cmp r0,r4
 beq origin_cell_return
 adds r1,r2,#0
 movs r0,#0
 movs r3,#8
origin_cell_clear:
 str r0,[r1]
 adds r1,#4
 subs r3,#1
 bne origin_cell_clear
 str r4,[r2]
origin_cell_return:
 adds r0,r2,#0
 pop {r1-r4,pc}
.align 2
.ltorg
.thumb_func
origin_promote_pending:
 ldr r1,[r0,#16]
 str r1,[r0,#4]
 ldr r1,[r0,#20]
 str r1,[r0,#8]
 ldr r1,[r0,#24]
 str r1,[r0,#12]
 movs r1,#0
 str r1,[r0,#28]
 bx lr
.global trap_origin_request
.thumb_func
trap_origin_request:
 push {r0-r7,lr}
 sub sp,#4
 adds r4,r0,#0
 adds r6,r1,#0
 adds r7,r2,#0
 ldrh r5,[r4,#0x2a]
 ldr r3,=0x02138105
 blx r3
 str r0,[sp,#4]
 str r1,[sp,#8]
 str r2,[sp,#12]
 str r3,[sp,#16]
 cmp r6,#255
 beq origin_request_done
 cmp r5,#18
 beq origin_request_done
 adds r0,r4,#0
 bl origin_cell_slot
 cmp r0,#0
 beq origin_request_done
 adds r4,r0,#0
 movs r1,#0
 str r1,[r4,#16]
 str r1,[r4,#20]
 str r6,[r4,#24]
 movs r1,#1
 str r1,[r4,#28]
 ldr r0,=trap_origin_context
 ldr r1,[r0]
 cmp r1,#0
 beq origin_request_unbound
 ldr r2,[r0,#8]
 cmp r2,r6
 bne origin_request_unbound
 ldr r2,[r0,#12]
 cmp r2,r7
 bne origin_request_unbound
 str r1,[r4,#16]
 ldr r1,[r0,#4]
 str r1,[r4,#20]
origin_request_unbound:
 cmp r5,r6
 bne origin_request_ready
 adds r0,r4,#0
 bl origin_promote_pending
origin_request_ready:
 adds r0,r4,#0
.global trap_origin_request_ready
trap_origin_request_ready:
 nop
origin_request_done:
 add sp,#4
 pop {r0-r7,pc}
.align 2
.ltorg
.global trap_origin_applied
.thumb_func
trap_origin_applied:
 push {r0-r7,lr}
 sub sp,#4
 adds r4,r0,#0
 bl origin_cell_slot
 cmp r0,#0
 beq origin_apply_call
 adds r6,r0,#0
 ldr r0,[sp,#44]
 ldr r1,=0x0213809b
.global trap_origin_apply_caller_ready
trap_origin_apply_caller_ready:
 cmp r0,r1
 bne origin_apply_clear
 ldr r0,[r6,#28]
 cmp r0,#1
 bne origin_apply_clear
 ldr r0,[r6,#24]
 ldrh r1,[r4,#0x2a]
 cmp r0,r1
 bne origin_apply_clear
 adds r0,r6,#0
 bl origin_promote_pending
 b origin_apply_ready
origin_apply_clear:
 adds r0,r6,#4
 movs r1,#0
 movs r2,#7
origin_apply_clear_loop:
 str r1,[r0]
 adds r0,#4
 subs r2,#1
 bne origin_apply_clear_loop
origin_apply_ready:
 adds r0,r6,#0
.global trap_origin_applied_ready
trap_origin_applied_ready:
 nop
origin_apply_call:
 ldr r0,[sp,#4]
 ldr r1,[sp,#8]
 ldr r2,[sp,#12]
 ldr r3,[sp,#16]
 ldr r4,=0x02137e35
 blx r4
 str r0,[sp,#4]
 str r1,[sp,#8]
 str r2,[sp,#12]
 str r3,[sp,#16]
 add sp,#4
 pop {r0-r7,pc}
.align 2
.ltorg
.global trap_origin_retaliation
.thumb_func
trap_origin_retaliation:
 push {r0-r7,lr}
 sub sp,#4
 adds r5,r0,#0
 bl trap_parent_valid
 cmp r0,#0
 beq origin_retaliation_call
 ldr r0,=0x0218f7a4
 ldr r1,[r0]
 ldr r7,=trap_origin_actions
 cmp r5,r1
 beq origin_retaliation_slot
 adds r7,#16
origin_retaliation_slot:
 movs r0,#0
 str r0,[r7]
 str r0,[r7,#4]
 str r0,[r7,#8]
 str r0,[r7,#12]
 ldr r4,[sp,#20]
 cmp r4,r5
 beq origin_retaliation_call
 ldr r0,=0x0218f7a4
 ldr r1,[r0]
 cmp r4,r1
 beq origin_attacker_main
 ldr r1,[r0,#4]
 cmp r4,r1
 bne origin_retaliation_call
origin_attacker_main:
 ldr r0,[r4]
 ldr r1,=0x0217d234
 cmp r0,r1
 bne origin_retaliation_call
 ldr r0,=0x02188a08
 adds r1,r4,#0
 adds r1,#0x54
 ldr r3,=0x02137c29
 blx r3
 cmp r0,#0
 beq origin_retaliation_call
 adds r4,r0,#0
 bl origin_cell_slot
 cmp r0,#0
 beq origin_retaliation_call
 ldr r1,[r0,#4]
 cmp r1,r5
 bne origin_retaliation_call
 ldr r2,[r0,#12]
 cmp r2,#13
 blo origin_retaliation_call
 cmp r2,#17
 bhi origin_retaliation_call
 ldrh r1,[r4,#0x2a]
 cmp r1,r2
 bne origin_retaliation_call
 ldr r1,[r0,#8]
 cmp r1,#0
 beq origin_retaliation_call
 str r5,[r7]
 str r1,[r7,#4]
 adds r1,r2,#0
 adds r1,#126
 str r1,[r7,#8]
 str r2,[r7,#12]
 adds r0,r7,#0
.global trap_origin_retaliation_ready
trap_origin_retaliation_ready:
 nop
origin_retaliation_call:
 ldr r0,[sp,#4]
 ldr r1,[sp,#8]
 ldr r2,[sp,#12]
 ldr r3,[sp,#16]
 ldr r4,=0x0213c1dd
 blx r4
 str r0,[sp,#4]
 str r1,[sp,#8]
 str r2,[sp,#12]
 str r3,[sp,#16]
 add sp,#4
 pop {r0-r7,pc}
.align 2
.ltorg
.global trap_origin_cells,trap_origin_context,trap_origin_actions
trap_origin_cells: .space 480
trap_origin_context: .space 16
trap_origin_actions: .space 32
'''


def render(programs,source,hooks):
    if not required(programs):return source,hooks
    import re
    inverse={'beq':'bne','bne':'beq','blo':'bhs','bhi':'bls'};serial=[0]
    def relax(match):
        serial[0]+=1;label='origin_continue_'+str(serial[0])
        return f' {inverse[match[1]]} {label}\n b {match[2]}\n{label}:\n'
    asm=re.sub(r'^ (beq|bne|blo|bhi) (origin_paint_call|origin_retaliation_call)\n',relax,ASM,flags=re.M)
    hooks.extend([dict(address=0x2139eb8,original=PAINT_WORD,encoding='thumb_inline',symbol='trap_origin_paint'),
        dict(address=0x2137c98,original=0x2138104,symbol='trap_origin_request'),
        dict(address=0x2137e28,original=0x2137e34,symbol='trap_origin_applied'),
        dict(address=0x213c4c0,original=0x213c1dc,symbol='trap_origin_retaliation')])
    return source+asm,hooks

BANK_SHA='acde9630088d1c431657e383c3e2a4c140c7d6f109eb9cc162ce99adf882510c'
PAINT_WORD=0xebc4f6c2
GUARD_BYTES=[(34840236, '08b50090081c111c1a1c024bc2f6c4eb08bdc046c59e1302'),
 (34831448,
  '70b514680e1c1d1c002c09d0211c321c002300f019f8011c201c2a1c00f0bef870bd000070b514680e1c1d1c002c09d0211c321c002300f007f8011c201c2a1c00f034fa70bd0000'),
 (34832644,
  '10b5041cff2918d0608d122815d0201cfc300170201cfb300270201c1e21fa3001700648f0f7e2fc002803d00120ff34207010bd0020ff34207010bd'),
 (34831860,
  '10b5438d8b4217d0122b15d0ff2913d00b061b0e4385031c28331a7014230c1c5c43064b1c59031cf4331c60031c0024fa331c7000f004f810bdc046e8761702'),
 (34832520, '211c221cfc31fb3209781278201cfff7adfe201cfc34217800f080f8'),
 (34849628,
  '38b5041c542155226156a2566e48fbf743fc0d38042800d985e000187844c088000400148744080048007c00ba00c6004d208000215800202c228d7b53f7bcee4d208000215801228d7321580a70215861224a70215800224a8121588b220a8120580321017059483921ccf6f1fb5ae04d218900615800202c2253f79eee4d208000215801220a70215862224a7021588c220a812058032101704c483c21ccf6d7fb40e04d208000215800202c224d8953f782ee4d208000215801230d82215861220b7021584a7021588d224b8121580a812058032101703c483921ccf6b8fb21e04d2080002058042101701be04d218900615800202c2253f75eee4d208000215801220a70215861224a70215802224a8121588f220a812058032101702b483921ccf695fb201c28300078012148400006820d26488558286a08432862281c00f016fa281c0168803109688847281c00f09ef94d218900605869582c22bbf692ef281cfff78cfe1a48ecf735fc221c283213780122201c5a4012060221120e1223fcf7c9fe1448144900227f23def653fc201c0121fff70dfd216a012081432162283422780121074851400906090efbf7fefb07480021ecf7befb05480121ecf7bafb38bdc046088a180214360e02a4f7180298f71802bc081002'),
 (34831400,
  '38b5051c0c1c002001212056615602f023f8002801d1002038bd0020215628204843291801202056c0000818006a38bd'),
 (34947034, '1e483a21b4f6e5fd201c47f05cf810bd')]
