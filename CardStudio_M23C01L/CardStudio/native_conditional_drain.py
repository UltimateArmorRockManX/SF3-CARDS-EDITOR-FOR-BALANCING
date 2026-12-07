"""Experimental private BA conditional HP consumer for authored actions.

This graphics/controller pair has no source-hit profile. Its parameters belong
to each allocated instance, and its eligibility is the native mode-zero filter.
"""
from copy import deepcopy
import hashlib
import struct
from native_composite import overlay8
from native_drain_relocations import EXTERNAL_BRANCHES,INTERNAL_POINTERS

OP='conditional_drain'
BASE=0x0219b0a0
SIZE=1184
BANK_SHA='d980559cfde6a386f10525af72f1e566fa2de8503d75f79923cadde0094669ed'


def validate_operation(op):
    if not isinstance(op,dict) or set(op)!={'op','threshold_hp','hp_per_update'} or op['op']!=OP:
        raise ValueError('Conditional drain requires op/threshold_hp/hp_per_update')
    for key,low,high in [('threshold_hp',0,1000),('hp_per_update',1,1000)]:
        if type(op[key]) is not int or not low<=op[key]<=high:
            raise ValueError('Conditional drain '+key+' outside declared range')
    return deepcopy(op)


def has_drains(programs):
    return any(op['op']==OP for p in programs for step in p['steps'] for op in step['operations'])


def native_bank(raw):
    if raw[12:16]==b'CRRJ':
        from native_variant import NativeLayout
        layout=NativeLayout('RJ');base,size,offset=layout.overlay(raw,43);bank=raw[offset:offset+size]
        if base!=layout.address(BASE) or size!=SIZE or hashlib.sha256(bank).hexdigest()!=layout.profile['engine_overlay_sha256']['43']:
            raise ValueError('RJ native drain component changed')
        return bank
    table,length=struct.unpack_from('<II',raw,0x50)
    rows=[struct.unpack_from('<8I',raw,at) for at in range(table,table+length,32)]
    row=next(row for row in rows if row[0]==43)
    if row[1:4]!=(BASE,SIZE,0) or row[7]!=0:raise ValueError('Native drain overlay interface changed')
    fat,fat_size=struct.unpack_from('<II',raw,0x48)
    if (row[6]+1)*8>fat_size:raise ValueError('Invalid drain overlay FAT entry')
    start,end=struct.unpack_from('<II',raw,fat+row[6]*8);bank=raw[start:end]
    if len(bank)!=SIZE or hashlib.sha256(bank).hexdigest()!=BANK_SHA:
        raise ValueError('Native drain component signature changed')
    return bank


def branch(address,target,blx=False):
    diff=target-(((address+4)&~3) if blx else address+4)
    if diff%2 or not -0x400000<=diff<0x400000 or blx and target%4:
        raise ValueError('Drain relocation branch outside native instruction range')
    return struct.pack('<HH',0xf000|((diff>>12)&0x7ff),
        (0xe800 if blx else 0xf800)|((diff>>1)&(0x7fe if blx else 0x7ff)))


def relocated_bank(raw,symbols):
    original=native_bank(raw);bank=bytearray(original);base=symbols['drain_bank']
    layout=None
    if raw[12:16]==b'CRRJ':
        from native_variant import NativeLayout
        layout=NativeLayout('RJ')
    if base%4 or symbols['drain_bank_end']-base!=SIZE:raise ValueError('Drain bank alignment or extent changed')
    for offset,target,blx,code in EXTERNAL_BRANCHES:
        expected=branch(layout.address(BASE)+offset,layout.address(target),blx) if layout else bytes.fromhex(code)
        if original[offset:offset+4]!=expected or branch(BASE+offset,target,blx).hex()!=code:
            raise ValueError('Drain external call signature changed')
        bank[offset:offset+4]=branch(base+offset,layout.address(target) if layout else target,blx)
    for offset,value in INTERNAL_POINTERS:
        if struct.unpack_from('<I',original,offset)[0]!=(layout.address(value) if layout else value):raise ValueError('Drain internal pointer signature changed')
        struct.pack_into('<I',bank,offset,base+value-BASE)
    # A private instance owns its rate; native damage mode2 remains unchanged.
    for offset,name in [(0x144,'drain_apply'),(0x272,'drain_child_allocate'),(0x292,'drain_child_construct')]:
        bank[offset:offset+4]=branch(base+offset,symbols[name])
    # Native scan counts a live target even when its FX allocation fails. The
    # private class skips both the ref and count, so failed children cannot wait.
    if original[0x284:0x286]!=bytes.fromhex('07d0'):raise ValueError('Drain OOM branch signature changed')
    bank[0x284:0x286]=struct.pack('<H',0xd000|((0x2aa-(0x284+4))//2))
    # Detached effects must leave the native action34 PLAYER busy flag alone.
    struct.pack_into('<I',bank,0x440,symbols['drain_retire']|1)
    struct.pack_into('<I',bank,0x494,symbols['drain_controller_update']|1)
    return bytes(bank)


def native_read(raw,address,size):
    base,length,offset=overlay8(raw)
    if base<=address<=address+size<=base+length:return raw[offset+address-base:offset+address-base+size]
    off,_,base,length=struct.unpack_from('<4I',raw,0x20)
    if base<=address<=address+size<=base+length:return raw[off+address-base:off+address-base+size]
    raise ValueError('Drain interface address outside declared native code')


def preflight(baseline,prepared):
    bank=native_bank(baseline)
    if native_bank(prepared)!=bank:raise ValueError('Native drain bank changed')
    targets={t for _,t,_,_ in EXTERNAL_BRANCHES}
    targets.update(struct.unpack_from('<I',bank,at)[0]&~1 for at in range(0x3a8,SIZE,4)
        if struct.unpack_from('<I',bank,at)[0] and not BASE<=struct.unpack_from('<I',bank,at)[0]&~1<BASE+SIZE)
    targets.update([0x021368a4,0x02136b98])
    for address in targets:
        if native_read(baseline,address,12)!=native_read(prepared,address,12):
            raise ValueError('Native drain dependency signature changed')


def inspect_drain_class(raw,payload,symbols,origin,programs):
    expected=relocated_bank(raw,symbols);offset=symbols['drain_bank']-origin
    assert 0<=offset<=len(payload)-SIZE and payload[offset:offset+SIZE]==expected
    index=0
    for p in programs:
        for step in p['steps']:
            for n,op in enumerate(step['operations']):
                if op['op']!=OP:continue
                validate_operation(op);at=symbols[f'drain_spec_{index}_{n}']-origin
                assert 0<=at<=len(payload)-8
                assert struct.unpack_from('<II',payload,at)==(op['threshold_hp'],op['hp_per_update'])
            index+=1


def assembly():
    return '''.global drain_spawn,drain_allocated,drain_instance_ready
.global drain_child_allocate,drain_child_construct,drain_child_ready
.global drain_apply,drain_retire,drain_controller_update,drain_bank,drain_bank_end
.thumb_func
drain_spawn:
 push {r4-r7,lr}
 sub sp,#12
 adds r4,r0,#0
 adds r5,r1,#0
 ldr r0,=0x021C18AC
 cmp r4,r0
 bne drain_spawn_done
 movs r0,#3
 str r0,[sp]
 str r4,[sp,#4]
 ldr r0,[r4,#4]
 movs r1,#3
 movs r2,#0x41
 movs r3,#0x9c
 ldr r6,=0x02009ED9
 blx r6
 adds r6,r0,#0
 beq drain_spawn_done
drain_allocated:
 ldr r3,=0x021368A5
 blx r3
 ldr r0,=drain_bank+0x430
 str r0,[r6]
 adds r0,r6,#0
 adds r1,r4,#0
 movs r2,#0
 ldr r3,[r5]
 ldr r7,=drain_bank+0x184+1
 blx r7
 movs r0,#0x94
 ldr r1,[r5,#4]
 str r1,[r6,r0]
 adds r0,#4
 ldr r1,=authored_context
 ldr r1,[r1,#4]
 str r1,[r6,r0]
 adds r0,r6,#0
drain_instance_ready:
 nop
drain_spawn_done:
 add sp,#12
 pop {r4-r7,pc}
.align 2
.ltorg
.thumb_func
drain_child_allocate:
 push {r4,lr}
 sub sp,#8
 ldr r4,[sp,#16]
 str r4,[sp]
 ldr r4,[sp,#20]
 str r4,[sp,#4]
 ldr r3,=0x104
 ldr r4,=0x02009ED9
 blx r4
 add sp,#8
 pop {r4,pc}
.align 2
.ltorg
.thumb_func
drain_child_construct:
 push {r4-r6,lr}
 adds r4,r0,#0
 adds r5,r1,#0
 ldr r6,=drain_bank+1
 blx r6
 movs r0,#0x94
 ldr r1,[r5,r0]
 movs r0,#0xfc
 str r1,[r4,r0]
 movs r0,#0x98
 ldr r1,[r5,r0]
 ldr r0,=0x100
 str r1,[r4,r0]
 adds r0,r4,#0
drain_child_ready:
 nop
 pop {r4-r6,pc}
.align 2
.ltorg
.thumb_func
drain_apply:
 movs r1,#0xfc
 ldr r1,[r4,r1]
 movs r2,#2
 ldr r3,=0x02138F0D
 bx r3
.align 2
.ltorg
.thumb_func
drain_retire:
 ldr r3,=0x02136B99
 bx r3
.align 2
.ltorg
.thumb_func
drain_controller_update:
 movs r1,#0x90
 ldr r1,[r0,r1]
 movs r2,#0xf4
 ldrsh r1,[r1,r2]
 cmp r1,#0
 ble drain_retire
 ldr r3,=drain_bank+0x1d0+1
 bx r3
.align 2
.ltorg
.align 4
drain_bank: .space 1184
drain_bank_end:
'''
