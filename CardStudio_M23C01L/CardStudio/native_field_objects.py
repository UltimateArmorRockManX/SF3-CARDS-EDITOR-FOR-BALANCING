"""Native Mega Crusher/Mirror objects with bounded relative placement.

Optional HP/lifetime inputs apply after native initialization; native legality,
occupancy, collision and destruction remain in control.
Mirror drain damage is stored per object; its native cadence and HP floor remain.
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
    required={'op','kind','column_offset','forward_tiles'}
    if not isinstance(op,dict) or not required<=set(op) or set(op)-required-{'hp','duration_ticks','dot_damage'} or op['op']!='field_object':
        raise ValueError('Field object requires kind, column_offset and forward_tiles')
    if not isinstance(op['kind'],str) or op['kind'] not in KINDS:raise ValueError('Field object kind is not mapped')
    if 'dot_damage' in op and (op['kind']!='doppel_mirror' or type(op['dot_damage']) is not int or not 0<=op['dot_damage']<=32767):
        raise ValueError('Mirror DOT damage must be an integer from0to32767')
    for key,limit in [('column_offset',2),('forward_tiles',4)]:
        if type(op[key]) is not int or not -limit<=op[key]<=limit:raise ValueError(key+' outside mapped board range')
    for key,limit in [('hp',32767),('duration_ticks',65535)]:
        if key in op and (type(op[key]) is not int or not 1<=op[key]<=limit):
            raise ValueError(key+' must be an integer from1to'+str(limit))
    return deepcopy(op)

def native_values(data,donor):
    from editor_core import verify_rom,offsets
    from native_composite import overlay8
    code=verify_rom(data)
    if code not in ('CRBJ','CRRJ'):raise ValueError('Field object parameters are not mapped for this ROM')
    kind=next((k for k,v in KINDS.items() if v['card_id']==donor),None)
    if kind is None:raise ValueError('Native field object is not mapped')
    _,e=offsets(code,donor)
    if data[e:e+8]!=bytes.fromhex({124:'0200005000000000',205:'0400005400000000'}[donor]):raise ValueError('Native field object descriptor changed')
    if code=='CRRJ':
        from native_rj_module import require_engine
        require_engine(data)
        return dict(op='field_object',kind=kind,column_offset=0,forward_tiles=1)
    # Exact code guards are checked by the compiler. Current-value readers
    # additionally compare against the published native ABI signatures.
    data=_abi_view(data)
    b,_,o=overlay8(data)
    for address,size,digest in SIGNATURES+COMMON_DESTRUCTION_GUARDS:
        if hashlib.sha256(data[o+address-b:o+address-b+size]).hexdigest()!=digest:raise ValueError('Native field object ABI changed')
    return dict(op='field_object',kind=kind,column_offset=0,forward_tiles=1)


def current_values(data,card_id,entry):
    """Read declared field-object values from a validated edited ROM."""
    advanced=entry.get('advanced') or {}
    operations=advanced.get('operations',[])
    if advanced.get('status')=='EXPERIMENTAL_NATIVE_UTILITY_PROGRAM' and len(operations)==1 and operations[0].get('op')=='field_object':return validate(operations[0])
    from native_module import inspect_module
    meta=inspect_module(data)
    if meta:
        rows=meta.get('programme_groups',{}).get('utility',[]) if meta.get('mode')=='m23_native_module_bundle' else meta.get('programs',[])
        for programme in rows:
            if programme.get('card_id')!=card_id:continue
            operations=programme.get('operations',[])
            if len(operations)==1 and operations[0].get('op')=='field_object':return validate(operations[0])
    return native_values(data,entry.get('effect_donor',card_id))

def guard_native_code(baseline,prepared,programs):
    operations=[op for p in programs for op in p.get('operations',[]) or [op for s in p.get('steps',[]) for op in s['operations']]]
    if not any(op['op']=='field_object' for op in operations):return
    from native_composite import overlay8
    b,_,o=overlay8(baseline);pb,_,po=overlay8(prepared)
    for address,size,digest in SIGNATURES+COMMON_DESTRUCTION_GUARDS:
        original=baseline[o+address-b:o+address-b+size]
        if hashlib.sha256(original).hexdigest()!=digest or original!=prepared[po+address-pb:po+address-pb+size]:
            raise ValueError('Native field object producer/consumer ABI changed')
    if any(op.get('kind')=='mega_crusher' for op in operations if op['op']=='field_object'):
        for address,code in MEGA_CLASS_GUARDS:
            if baseline[o+address-b:o+address-b+len(code)]!=code or prepared[po+address-pb:po+address-pb+len(code)]!=code:
                raise ValueError('Native Mega Crusher class filter changed')

def mirror_conditions(data):
    from editor_core import verify_rom
    from native_composite import overlay8
    rj=verify_rom(data)=='CRRJ'
    if rj:
        from native_rj_module import require_engine
        require_engine(data)
    else:
        data=_abi_view(data);b,_,o=overlay8(data)
        required=[g for g in SIGNATURES if g[0] in (0x21757f4,0x2182ca8)]+list(COMMON_DESTRUCTION_GUARDS)
        for address,size,digest in required:
            if hashlib.sha256(data[o+address-b:o+address-b+size]).hexdigest()!=digest:raise ValueError('Native Mirror condition/destruction ABI changed')
    result=dict(column='same',row='Nonnegative target-minus-Mirror row times signed Mirror facing',damage_input=1,
        direction_and_high_HP_runtime_accepted=True,low_HP_branches_static_only=False,destructible_native=True,
        low_HP_floor=10,HP_thresholds=dict(kind_below30=100,other_kinds=300),slow_period_native_updates=6,
        low_HP_runtime_scope=dict(native_target_kind=140,initial_target_HP_fixture=True,
            kind_below30='consumer_register_fixture_only',PvP_accepted=False),
        damage_editable=True,damage_range=[0,32767],authored_drain_respects_floor=True)
    if rj:result.update(direction_and_high_HP_runtime_accepted=False,low_HP_branches_static_only=True,BA_reference_runtime_scope=result.pop('low_HP_runtime_scope'),RJ_scope='Reviewed equivalent native engine; scoped original Rogue drain control, not the BA target matrix')
    return result


def crusher_conditions(data):
    """Describe the guarded native class filter separately from object HP."""
    from editor_core import verify_rom
    from native_composite import overlay8
    rj=verify_rom(data)=='CRRJ'
    if rj:
        from native_rj_module import require_engine
        require_engine(data)
    else:
        data=_abi_view(data);base,_,offset=overlay8(data)
        for address,code in MEGA_CLASS_GUARDS:
            if data[offset+address-base:offset+address-base+len(code)]!=code:
                raise ValueError('Native Mega Crusher class filter changed')
    return dict(blocked_native_class='mega',blocked_side='opposite',white_flag_is_independent=True,
        queued_descriptor_action=102,already_rewritten_cards_remain_rewritten_after_expiry=True,
        active_native_card_predicates_checked=0 if rj else 395,natural_Custom_or_PvP_accepted=False,
        **(dict(BA_reference_card_predicates_checked=395,RJ_scope='Reviewed equivalent native class filter; no repeated395-card runtime sweep') if rj else {}))

def assembly(op,label):
    validate(op);v=KINDS[op['kind']]
    register=(f''' adds r0,r5,#0
 ldr r1,={v['vtable']}
 ldr r2,={op.get('hp',0)}
 ldr r3,={op.get('duration_ticks',0)}
 bl field_object_register
''' if any(k in op for k in ('hp','duration_ticks')) else '')
    damage=(f''' adds r0,r5,#0
 ldr r1,={op['dot_damage']}
 bl mirror_dot_register
''' if 'dot_damage' in op else '')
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
{register}{damage}\
{label}_done:
 add sp,#16
'''


def parameter_kinds(programs):
    return sorted({op['kind'] for p in programs for op in p.get('operations',[])
        if op.get('op')=='field_object' and any(k in op for k in ('hp','duration_ticks','dot_damage'))})


def parameter_hooks(programs):
    kinds=parameter_kinds(programs)
    if not kinds:return []
    from native_double_stone import native_program
    hooks=[] if any(native_program(p) for p in programs) else [dict(address=0x21381e0,original=0x2136ee4,symbol='field_object_base_initializer')]
    for kind in kinds:
        hooks.append(dict(address=KINDS[kind]['vtable']+0x50,
            original=0x2172894 if kind=='mega_crusher' else 0x2175804,
            symbol='field_object_init_'+kind,encoding='thumb_pointer'))
    from native_mirror_damage import hooks as damage_hooks
    return hooks+damage_hooks(programs)


def parameter_regions(symbols,origin,programs):
    if not parameter_kinds(programs):return []
    from native_mirror_damage import regions as damage_regions
    return [dict(symbol='field_object_pending',offset=symbols['field_object_pending']-origin,bytes=512)]+damage_regions(symbols,origin,programs)


def parameter_source(programs):
    kinds=parameter_kinds(programs)
    if not kinds:return ''
    source='''.global field_object_clear_reused,field_object_register,field_object_base_initializer
.thumb_func
field_object_clear_reused:
 push {r0-r3,lr}
 ldr r1,=field_object_pending
 movs r2,#32
field_object_clear_scan:
 ldr r3,[r1]
 cmp r3,r0
 bne field_object_clear_next
 movs r3,#0
 str r3,[r1]
 str r3,[r1,#4]
 str r3,[r1,#8]
 str r3,[r1,#12]
field_object_clear_next:
 adds r1,#16
 subs r2,#1
 bne field_object_clear_scan
 pop {r0-r3,pc}
.align 2
.ltorg
.thumb_func
field_object_base_initializer:
 push {r0-r7,lr}
 sub sp,#4
 bl field_object_clear_reused
 add sp,#4
 ldr r3,[sp,#32]
 mov lr,r3
 ldr r3,=0x02136ee5
 str r3,[sp,#32]
 pop {r0-r7,pc}
.align 2
.ltorg
.thumb_func
field_object_register:
 push {r0-r7,lr}
 sub sp,#4
 ldr r4,=field_object_pending
 movs r5,#32
field_object_register_scan:
 ldr r6,[r4]
 cmp r6,#0
 beq field_object_register_found
 adds r4,#16
 subs r5,#1
 bne field_object_register_scan
 b field_object_register_done
field_object_register_found:
 str r0,[r4]
 str r1,[r4,#4]
 str r2,[r4,#8]
 str r3,[r4,#12]
.global field_object_record_ready
field_object_record_ready:
 nop
field_object_register_done:
 add sp,#4
 pop {r0-r7,pc}
.align 2
.ltorg
'''
    for kind in kinds:
        original=0x2172895 if kind=='mega_crusher' else 0x2175805
        source+=f'''.global field_object_init_{kind}
.thumb_func
field_object_init_{kind}:
 push {{r0-r7,lr}}
 sub sp,#4
 ldr r7,={original}
 blx r7
 push {{r0-r3}}
 ldr r4,[sp,#20]
 ldr r7,=field_object_pending
 movs r3,#32
field_object_init_{kind}_scan:
 ldr r0,[r7]
 cmp r0,r4
 beq field_object_init_{kind}_found
 adds r7,#16
 subs r3,#1
 bne field_object_init_{kind}_scan
 b field_object_init_{kind}_done
field_object_init_{kind}_found:
 ldr r5,[r7,#4]
 ldr r6,[r7,#8]
 ldr r2,[r7,#12]
 movs r0,#0
 str r0,[r7]
 str r0,[r7,#4]
 str r0,[r7,#8]
 str r0,[r7,#12]
 ldr r0,[r4]
 cmp r0,r5
 bne field_object_init_{kind}_done
 ldr r0,[r4,#0x20]
 movs r1,#1
 tst r0,r1
 beq field_object_init_{kind}_done
 movs r0,#0x43
 lsls r0,r0,#2
 ldr r0,[r4,r0]
 cmp r0,#0
 beq field_object_init_{kind}_done
 cmp r6,#0
 beq field_object_init_{kind}_duration
 movs r0,#0xf4
 strh r6,[r4,r0]
 adds r0,#2
 strh r6,[r4,r0]
field_object_init_{kind}_duration:
 cmp r2,#0
 beq field_object_init_{kind}_done
 strh r2,[r4,#0x24]
.global field_object_parameters_written_{kind}
field_object_parameters_written_{kind}:
 nop
field_object_init_{kind}_done:
 pop {{r0-r3}}
 str r0,[sp,#4]
 str r1,[sp,#8]
 str r2,[sp,#12]
 str r3,[sp,#16]
 add sp,#4
 pop {{r0-r7,pc}}
.align 2
.ltorg
'''
    from native_mirror_damage import source as damage_source
    return damage_source(programs,source+'.global field_object_pending\n.align 2\nfield_object_pending: .space 512\n')

SIGNATURES=((34948732, 284, 'dafdf8a918d7ab3e02437320c170e4c71248cc1eaf3bc3c50e1a46171b330539'), (34832860, 40, '6ae0d2aee1a9653adebcf6c1720f5780bebe89301155d497ecbf923734225f6c'), (35072132, 860, '86216196d7800bcd05df87a6eff040eb2435ff0b8d2985290173fbea59163040'), (35084276, 1104, '5a28b3937eae53b22d269b0dde979788b03e329d2f1a5753f2c110f82d920f61'), (35136912, 128, '2bfefcbf0f8261b842e7d92e9f5551006f9941fccec5438b0cc9bcf8a57f7485'), (35138728, 128, '99436f8ec35fccd53bbad4ad2249fb1c0bf06947e6c170ce892f32f63357aa18'))


def _abi_view(data):
    """Recognize validated module-owned hook words without trusting other edits."""
    from native_composite import overlay8
    base,_,offset=overlay8(data)
    guards=SIGNATURES+COMMON_DESTRUCTION_GUARDS
    def matches(view):
        return all(hashlib.sha256(view[offset+a-base:offset+a-base+n]).hexdigest()==digest for a,n,digest in guards)
    if matches(data):return data
    from native_module import inspect_module
    from native_source_program import hook_bytes
    meta=inspect_module(data)
    if not meta:raise ValueError('Native field object ABI changed without a recognized module')
    view=bytearray(data)
    for hook in meta.get('hooks',[]):
        address=hook['address']
        if any(a<=address and address+4<=a+n for a,n,_ in guards):
            view[offset+address-base:offset+address-base+4]=hook_bytes(hook,hook['original'])
    if not matches(view):raise ValueError('Native field object producer/consumer ABI changed')
    return bytes(view)

MEGA_CLASS_GUARDS=(
    (0x21309c8,bytes.fromhex('70b5141c22890d1c1049061c8a420ed10421f9f711f8002807d00d48a900405800210bf0c7fd002801d1012070bd2189301c00f049fd002805d00648405d002801d0012070bd002070bdc0460e010000a4f71802f8f8180210b50c1c662060700448f8f761f8002801d0012000e00020207010bd98f718029b229200')),
    (0x2131490,bytes.fromhex('08b50a48814204d32630814201d8002008bd0748f0f69eff00780006400f012801d1012008bd002008bdc04611050000842b1002')),
)
