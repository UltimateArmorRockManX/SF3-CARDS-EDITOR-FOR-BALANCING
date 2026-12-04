"""Native Mega Crusher/Mirror objects with bounded relative placement.

Native initializers retain HP, lifetime, occupancy, collision and destruction.
The utility action does not reproduce the donor card's camera/action effects.
"""
from copy import deepcopy
import hashlib

KINDS={
    'mega_crusher':dict(card_id=124,size=0x118,vtable=0x2182590,constructor=0x2172884,hp=180,duration_ticks=900),
    'doppel_mirror':dict(card_id=205,size=0x120,vtable=0x2182ca8,constructor=0x21757f4,hp=500,duration_ticks=900),
}
GUARD_RANGES=((0x215467c,0x11c),(0x21381dc,0x28),(0x2172884,0x35c),(0x21757f4,0x450),
              (0x2182590,0x80),(0x2182ca8,0x80))
COMMON_DESTRUCTION_GUARDS=((0x2139774,50,'184a18b7e5db6ccae86ea8ab4351430d26d93656f3cc7bfb9add0b7ece31a177'),)

def validate(op):
    if not isinstance(op,dict) or set(op)!={'op','kind','column_offset','forward_tiles'} or op['op']!='field_object':
        raise ValueError('Field object requires kind, column_offset and forward_tiles')
    if not isinstance(op['kind'],str) or op['kind'] not in KINDS:raise ValueError('Field object kind is not mapped')
    for key,limit in [('column_offset',2),('forward_tiles',4)]:
        if type(op[key]) is not int or not -limit<=op[key]<=limit:raise ValueError(key+' outside mapped board range')
    return deepcopy(op)

def native_values(data,donor):
    from editor_core import verify_rom,offsets
    from native_composite import overlay8
    if verify_rom(data)!='CRBJ':raise ValueError('Field object parameters are mapped for BA only')
    kind=next((k for k,v in KINDS.items() if v['card_id']==donor),None)
    if kind is None:raise ValueError('Native field object is not mapped')
    _,e=offsets('CRBJ',donor)
    if data[e:e+8]!=bytes.fromhex({124:'0200005000000000',205:'0400005400000000'}[donor]):raise ValueError('Native field object descriptor changed')
    # Exact code guards are checked by the compiler. Current-value readers
    # additionally compare against the published native ABI signatures.
    b,_,o=overlay8(data)
    for address,size,digest in SIGNATURES+COMMON_DESTRUCTION_GUARDS:
        if hashlib.sha256(data[o+address-b:o+address-b+size]).hexdigest()!=digest:raise ValueError('Native field object ABI changed')
    return dict(op='field_object',kind=kind,column_offset=0,forward_tiles=1)

def guard_native_code(baseline,prepared,programs):
    operations=[op for p in programs for op in p.get('operations',[]) or [op for s in p.get('steps',[]) for op in s['operations']]]
    if not any(op['op']=='field_object' for op in operations):return
    from native_composite import overlay8
    b,_,o=overlay8(baseline);pb,_,po=overlay8(prepared)
    for address,size,digest in SIGNATURES+COMMON_DESTRUCTION_GUARDS:
        original=baseline[o+address-b:o+address-b+size]
        if hashlib.sha256(original).hexdigest()!=digest or original!=prepared[po+address-pb:po+address-pb+size]:
            raise ValueError('Native field object producer/consumer ABI changed')

def mirror_conditions(data):
    from editor_core import verify_rom
    from native_composite import overlay8
    if verify_rom(data)!='CRBJ':raise ValueError('Mirror conditions are mapped for BA only')
    b,_,o=overlay8(data)
    required=[g for g in SIGNATURES if g[0] in (0x21757f4,0x2182ca8)]+list(COMMON_DESTRUCTION_GUARDS)
    for address,size,digest in required:
        if hashlib.sha256(data[o+address-b:o+address-b+size]).hexdigest()!=digest:raise ValueError('Native Mirror condition/destruction ABI changed')
    return dict(column='same',row='Nonnegative target-minus-Mirror row times signed Mirror facing',damage_input=1,
        direction_and_high_HP_runtime_accepted=True,low_HP_branches_static_only=True,destructible_native=True,
        damage_editable=False)

def assembly(op,label):
    validate(op);v=KINDS[op['kind']]
    return f''' sub sp,#16
 movs r0,#0x54
 ldrsb r1,[r4,r0]
 ldr r0,={op['column_offset'] & 0xffffffff}
 adds r1,r1,r0
 cmp r1,#0
 blt {label}_done
 cmp r1,#2
 bgt {label}_done
 add r2,sp,#8
 strb r1,[r2]
 movs r0,#0x2e
 ldrsb r1,[r4,r0]
 ldr r0,={op['forward_tiles'] & 0xffffffff}
 muls r1,r0,r1
 movs r0,#0x55
 ldrsb r0,[r4,r0]
 adds r1,r1,r0
 cmp r1,#0
 blt {label}_done
 cmp r1,#4
 bgt {label}_done
 strb r1,[r2,#1]
 movs r0,#3
 str r0,[sp]
 str r4,[sp,#4]
 ldr r0,[r4,#4]
 movs r1,#1
 movs r2,#0x41
 ldr r3,={v['size']}
 ldr r5,=0x02009ed9
 blx r5
 adds r5,r0,#0
 cmp r5,#0
 beq {label}_done
 ldr r3,=0x021381dd
 blx r3
 ldr r0,={v['vtable']}
 str r0,[r5]
 adds r0,r5,#0
 adds r1,r4,#0
 adds r1,#0x28
 ldrb r1,[r1]
 add r2,sp,#8
 ldr r3,={v['constructor']|1}
 blx r3
{label}_done:
 add sp,#16
'''

SIGNATURES=((34948732, 284, 'dafdf8a918d7ab3e02437320c170e4c71248cc1eaf3bc3c50e1a46171b330539'), (34832860, 40, '6ae0d2aee1a9653adebcf6c1720f5780bebe89301155d497ecbf923734225f6c'), (35072132, 860, '86216196d7800bcd05df87a6eff040eb2435ff0b8d2985290173fbea59163040'), (35084276, 1104, '5a28b3937eae53b22d269b0dde979788b03e329d2f1a5753f2c110f82d920f61'), (35136912, 128, '2bfefcbf0f8261b842e7d92e9f5551006f9941fccec5438b0cc9bcf8a57f7485'), (35138728, 128, '99436f8ec35fccd53bbad4ad2249fb1c0bf06947e6c170ce892f32f63357aa18'))
