"""Mu Rejection's owner timer and native activation; no per-hit status alias."""
import hashlib,struct
from copy import deepcopy
GUARDS=((0x216dee4,56,'bf0e5b536c3f0fa487105afa77e1aa1e3adac0f7ce8ddc63aa78951ae2915606'),
        (0x2171998,112,'93c5e558ca272b5bb9ab2aecbee51059ebaeccd00c288cdcbd2ff89dc1ba9035'),
        (0x213944c,148,'506400e4e5663ea9f417b44f00c8a55d685c2d9abe4a888b5f8010802e10043d'))
BANK_SHA='4e35c85916fba7448fecfd416ac542ec275783cc287d3e01edadde3a2276c916'
CONSUMPTION_GUARDS=((0x2171a24,68,'1a685ad4d6fb3628685ccd6e10b456ad0620147fe417c9acb9569a849e0ad3b8'),
                    (0x213b51a,24,'2ce44401979da218b70358b9c25c9f9354b241bd5ad23f659b6835be063b8134'))
BREAK_GUARDS=((0x2135f6a,54,'99123bb6546a2a2ce92e4f7f7b4d443e33d9f3aed3d0db7d2f7926d65972ab52'),)

def validate(op):
    if not isinstance(op,dict) or set(op)!={'op','duration_ticks'} or op['op']!='mu_rejection':raise ValueError('Mu Rejection requires duration_ticks')
    if type(op['duration_ticks']) is not int or not 0<=op['duration_ticks']<=65535:raise ValueError('Mu Rejection duration outside native range0..65535')
    return deepcopy(op)

def native_values(data,donor):
    from editor_core import verify_rom,offsets
    from native_composite import overlay8
    from legacy.nds import NDS
    if verify_rom(data)!='CRBJ' or donor!=200:raise ValueError('Mu Rejection values are mapped for BA200 only')
    _,e=offsets('CRBJ',donor)
    if data[e:e+8]!=bytes.fromhex('0400005b00000000'):raise ValueError('Native Mu Rejection descriptor changed')
    at,size=struct.unpack_from('<II',data,0x50)
    row=next((r for p in range(at,at+size,32) if (r:=struct.unpack_from('<8I',data,p))[0]==94),None)
    if row is None or row[1:4]!=(0x219b0a0,576,0) or row[7]:raise ValueError('Native Mu Rejection bank changed')
    fs=NDS(data);a,b=fs.fat[row[6]]
    if hashlib.sha256(data[a:b]).hexdigest()!=BANK_SHA:raise ValueError('Native Mu Rejection bank changed')
    base,_,offset=overlay8(data)
    for address,size,digest in GUARDS+CONSUMPTION_GUARDS+BREAK_GUARDS:
        if hashlib.sha256(data[offset+address-base:offset+address-base+size]).hexdigest()!=digest:raise ValueError('Native Mu Rejection activation/consumer ABI changed')
    return dict(op='mu_rejection',duration_ticks=900)

def guard_native_code(baseline,prepared,programs):
    operations=[op for p in programs for op in p.get('operations',[]) or [op for s in p.get('steps',[]) for op in s['operations']]]
    if not any(op['op']=='mu_rejection' for op in operations):return
    native_values(baseline,200)
    from native_composite import overlay8
    from legacy.nds import NDS
    b,_,o=overlay8(baseline);pb,_,po=overlay8(prepared)
    for address,size,digest in GUARDS+CONSUMPTION_GUARDS+BREAK_GUARDS:
        blob=prepared[po+address-pb:po+address-pb+size]
        if blob!=baseline[o+address-b:o+address-b+size]:raise ValueError('Native Mu Rejection consumer ABI changed')
    a,z=NDS(prepared).fat[94]
    if hashlib.sha256(prepared[a:z]).hexdigest()!=BANK_SHA:raise ValueError('Native Mu Rejection bank changed')

def assembly(op,label):
    validate(op)
    text=f''' ldr r0,=0x16c
 ldr r0,[r4,r0]
 cmp r0,#0
 beq {label}_done
 ldr r1,={op['duration_ticks']}
 strh r1,[r0,#4]
 movs r1,#0
 strb r1,[r0,#6]
'''
    if op['duration_ticks']:
        text+=''' ldr r3,=0x021719e5
 blx r3
'''
    return text+label+'_done:\n'
