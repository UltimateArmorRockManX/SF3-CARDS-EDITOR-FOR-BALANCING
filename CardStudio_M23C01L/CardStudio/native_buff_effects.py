"""Native owner-buff grants; each operation retains the native consumers.

Warrior booleans select grants, never remove unrelated pre-existing abilities.
Timers count native consumer updates, which stop during some game states.
"""
from copy import deepcopy
import hashlib,struct
OPS=('buster_max','warrior_blood','warlock_boost')
WARRIOR_FIELDS=('super_armor','buster_boost','hp_bug')
BANK_SHA='1c15bae46dc040c2ca8f82410f9f852bd3f254e9660ad9c95d108a24e41a408b'
WARLOCK_CONTEXT_GUARDS=((0x213dd54,26,'340b085f8a7e1a0fe7e3d422d26373f410426567dcd8a4793bd0675f7bc2d03b'),
    (0x2174c54,64,'397c9e45bafb2a5ea1fb71d28323fcd5f544a15d40b05e5ac042f335e3372e23'),
    (0x2139704,26,'73e598b27383bc43aab62fce97b12224c6527556fbf091ab2b0f2356404b769b'))

def native_values(data,donor):
    from editor_core import verify_rom,offsets
    code=verify_rom(data)
    if code not in ('CRBJ','CRRJ') or donor not in (203,250,271):raise ValueError('Native buff values require a mapped ROM and donor')
    _,effect=offsets(code,donor)
    if data[effect+3]!=0x58 or data[effect]>>4!={203:1,250:0,271:2}[donor]:raise ValueError('Native buff descriptor mode/type changed')
    _guard_native_buff_code(data,donor)
    if donor==250:return dict(op='warrior_blood',**dict.fromkeys(WARRIOR_FIELDS,True))
    return dict(op='buster_max' if donor==203 else 'warlock_boost',duration_ticks=900 if donor==203 else 360)

def validate(op):
    if not isinstance(op,dict) or op.get('op') not in OPS:raise ValueError('Unknown native owner buff')
    if op['op']=='warrior_blood':
        if set(op)!={'op',*WARRIOR_FIELDS} or any(type(op[k]) is not bool for k in WARRIOR_FIELDS):
            raise ValueError('Warrior Blood requires three boolean grant choices')
    else:
        high=32767 if op['op']=='buster_max' else 65535
        if set(op)!={'op','duration_ticks'} or type(op['duration_ticks']) is not int or not 0<=op['duration_ticks']<=high:
            raise ValueError(op['op']+' duration outside native consumer range0..'+str(high))
    return deepcopy(op)


def current_values(data,card_id,entry):
    """Read a native buff form from validated ROM metadata or its draft."""
    advanced=entry.get('advanced',{})
    if advanced:
        from native_utility_program import STATUS
        if advanced.get('status')!=STATUS or len(advanced.get('operations',[]))!=1:
            raise ValueError('Card does not use one native owner buff')
        return dict(operation=validate(advanced['operations'][0]),delay_ticks=advanced['delay_ticks'])
    from native_module import inspect_module
    try:meta=inspect_module(data) or {}
    except (AssertionError,IndexError,TypeError,struct.error) as exc:
        raise ValueError('Stored owner-buff metadata is inconsistent') from exc
    programs=meta.get('programme_groups',{}).get('utility',[]) if meta.get('mode')=='m23_native_module_bundle' else meta.get('programs',[])
    for program in programs:
        if program.get('card_id')!=card_id:continue
        operations=program.get('operations',[])
        if len(operations)==1 and operations[0].get('op') in OPS:
            _guard_native_buff_code(data,{'buster_max':203,'warrior_blood':250,'warlock_boost':271}[operations[0]['op']])
            return dict(operation=validate(operations[0]),delay_ticks=program['delay_ticks'])
        raise ValueError('Stored card does not use one native owner buff')
    return dict(operation=native_values(data,entry.get('effect_donor',card_id)),delay_ticks=2)

def assembly(op,label):
    validate(op);kind=op['op'];done=label+'_done'
    if kind=='buster_max':
        return f''' ldr r0,=0x150
 ldr r0,[r4,r0]
 cmp r0,#0
 beq {done}
 ldr r1,={op['duration_ticks']}
 strh r1,[r0,#0x12]
 movs r1,#{int(op['duration_ticks']>0)}
 strb r1,[r0,#0x11]
{done}:
'''
    if kind=='warlock_boost':
        text=f''' ldr r0,=0x170
 ldr r0,[r4,r0]
 cmp r0,#0
 beq {done}
 ldr r1,={op['duration_ticks']}
 strh r1,[r0,#4]
'''
        if op['duration_ticks']==0:text+=' movs r1,#0\n strb r1,[r0,#6]\n'
        return text+done+':\n'
    text=''
    if op['buster_boost']:
        text+=f''' ldr r0,=0x150
 ldr r0,[r4,r0]
 cmp r0,#0
 beq {label}_buster_done
 movs r1,#0x81
 strb r1,[r0,#0x10]
{label}_buster_done:
'''
    if op['super_armor']:
        text+=f''' ldr r0,=0x10c
 ldr r0,[r4,r0]
 cmp r0,#0
 beq {label}_armor_done
 ldr r1,[r0,#0x20]
 movs r2,#1
 orrs r1,r2
 str r1,[r0,#0x20]
{label}_armor_done:
'''
    if op['hp_bug']:
        text+=f''' ldr r0,=0x12a
 movs r1,#1
 strb r1,[r4,r0]
 ldr r0,=0x10c
 ldr r0,[r4,r0]
 cmp r0,#0
 beq {label}_bug_done
 movs r1,#6
 movs r2,#4
 ldr r3,=0x021366a5
 blx r3
{label}_bug_done:
'''
    return text or ' nop\n'


def _guard_native_buff_code(data,donor):
    """Code/bank identity independent of an edited card descriptor."""
    from editor_core import verify_rom
    from native_composite import overlay8
    from legacy.nds import NDS
    if verify_rom(data)=='CRRJ':
        from native_rj_module import require_engine
        require_engine(data);return
    if verify_rom(data)!='CRBJ':raise ValueError('Native buffs are not mapped for this ROM')
    at,size=struct.unpack_from('<II',data,0x50)
    row=next((r for p in range(at,at+size,32) if (r:=struct.unpack_from('<8I',data,p))[0]==88),None)
    fat=NDS(data).fat
    if row is None or row[6]>=len(fat):raise ValueError('Native buff overlay88 missing')
    a,b=fat[row[6]]
    if row[1:4]!=(0x219b0a0,1312,0) or row[7] or hashlib.sha256(data[a:b]).hexdigest()!=BANK_SHA:
        raise ValueError('Native buff overlay88 changed')
    base,_,offset=overlay8(data)
    signatures={0x216d8d4:'10b5041ca17f002902d0012908d010bd0121a177cef72cf9064858219bf65cf9201c2df0d3fb002802d0201cd0f7c4f910bdc046',
        0x213ebf2:'607c01280bd11220205e002801dd401e60821220205e002801d10020607410bd',
        0x2174c54:'8188002902d0491e81807047002181717047'}
    for address,hexdata in signatures.items():
        expected=bytes.fromhex(hexdata);pos=offset+address-base
        if data[pos:pos+len(expected)]!=expected:raise ValueError('Native buff factory/consumer ABI changed')
    if donor==271:
        for address,size,digest in WARLOCK_CONTEXT_GUARDS:
            pos=offset+address-base
            if hashlib.sha256(data[pos:pos+size]).hexdigest()!=digest:raise ValueError('Native Warlock activation/protection/source consumer changed')
