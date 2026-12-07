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


def native_program(program):return program.get('donor_id')==200 and program.get('action_type')==91


def native_hooks(programs):
    if not any(native_program(p) for p in programs):return []
    # The original push{r4,lr} remains. Replace only addsR4,R0 / ldrhR0,[R4,4].
    return [dict(address=0x21719e6,original=0x88a01c04,encoding='thumb_inline',symbol='native_mu_duration')]


def native_source(programs):
    selected=[p for p in programs if native_program(p)]
    if not selected:return ''
    choices=''
    for i,p in enumerate(selected):
        duration=validate(p['operations'][0])['duration_ticks']
        choices+=f''' ldr r0,={p['card_id']}
 cmp r7,r0
 bne native_mu_program{i}_next
 ldr r0,={duration}
 strh r0,[r6,#4]
 adds r0,r6,#0
 b native_mu_duration_ready
native_mu_program{i}_next:
 b native_mu_pool{i}_end
.align 2
.ltorg
native_mu_pool{i}_end:
'''
    source='''.global native_mu_duration
.thumb_func
native_mu_duration:
 push {r0-r7,lr}
 sub sp,#4
 ldr r6,[sp,#4]
 ldr r7,[sp,#44]
.global native_mu_caller_ready
native_mu_caller_ready:
 nop
 ldr r0,=0x0219b1d5
 cmp r7,r0
 bne native_mu_done
 ldr r0,=0x02000000
 cmp r6,r0
 blo native_mu_done
 ldr r0,=0x02400000-8
 cmp r6,r0
 bhi native_mu_done
 ldr r5,[r6]
.global native_mu_parent_ready
native_mu_parent_ready:
 nop
 cmp r5,#0
 beq native_mu_done
 ldr r0,=0x0218f7a4
 ldr r1,[r0]
 cmp r5,r1
 beq native_mu_main_player
 ldr r1,[r0,#4]
 cmp r5,r1
 bne native_mu_done
native_mu_main_player:
 ldr r0,[r5]
 ldr r1,=0x0217d234
 cmp r0,r1
 bne native_mu_done
 ldr r0,=0x16c
 ldr r0,[r5,r0]
 cmp r0,r6
 bne native_mu_done
 ldr r0,=0x134
 ldr r4,[r5,r0]
 ldr r0,=0x02000000
 cmp r4,r0
 blo native_mu_done
 ldr r0,=0x02400000-44
 cmp r4,r0
 bhi native_mu_done
 ldrb r0,[r4,#1]
 cmp r0,#91
 bne native_mu_done
 ldrh r7,[r4,#8]
'''+choices+''' b native_mu_done
.global native_mu_duration_ready
native_mu_duration_ready:
 nop
native_mu_done:
 add sp,#4
 pop {r0-r7}
 adds r4,r0,#0
 ldrh r0,[r4,#4]
 pop {pc}
.align 2
.ltorg
'''
    # Multiple configured cards can exceed the Thumb conditional-branch range.
    import re
    inverse={'beq':'bne','bne':'beq','blo':'bhs','bhi':'bls'};serial=[0]
    def relax(match):
        serial[0]+=1;label='native_mu_continue_'+str(serial[0])
        return f' {inverse[match[1]]} {label}\n b native_mu_done\n{label}:\n'
    return re.sub(r'^ (beq|bne|blo|bhi) native_mu_done\n',relax,source,flags=re.M)

def validate(op):
    if not isinstance(op,dict) or set(op)!={'op','duration_ticks'} or op['op']!='mu_rejection':raise ValueError('Mu Rejection requires duration_ticks')
    if type(op['duration_ticks']) is not int or not 0<=op['duration_ticks']<=65535:raise ValueError('Mu Rejection duration outside native range0..65535')
    return deepcopy(op)

def native_values(data,donor):
    from editor_core import verify_rom
    layout_code=verify_rom(data)
    if layout_code=='CRRJ':
        if donor!=200:raise ValueError('Mu Rejection requires native donor200')
        from editor_core import offsets
        from native_rj_module import require_engine
        _,at=offsets(layout_code,donor)
        if data[at:at+8]!=bytes.fromhex('0400005b00000000'):raise ValueError('Native Mu Rejection descriptor changed')
        require_engine(data);return dict(op='mu_rejection',duration_ticks=900)
    try:return _native_values(data,donor)
    except ValueError:
        # A recognized previous module may own the activation hook. Restore
        # only that declared original word in a temporary inspection view.
        from native_module import inspect_module
        from native_composite import overlay8
        from native_source_program import hook_bytes
        meta=inspect_module(data)
        if not meta:raise ValueError('Mu Rejection ABI changed without a recognized module')
        base,_,offset=overlay8(data);view=bytearray(data);restored=False
        for h in meta.get('hooks',[]):
            if h['address']==0x21719e6 and h['original']==0x88a01c04 and h.get('encoding')=='thumb_inline':
                at=offset+h['address']-base;view[at:at+4]=hook_bytes(h,h['original']);restored=True
        if not restored:raise ValueError('No recognized native Mu activation hook')
        from rom_layout import LayoutROM
        return _native_values(LayoutROM(bytes(view),layout_code,dict(method='VALIDATED_MODULE_MU_HOOK_INSPECTION')),donor)


def _native_values(data,donor):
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


def current_values(data,card,entry):
    donor=entry.get('effect_donor',card);native_values(data,donor)
    advanced=entry.get('advanced',{})
    if advanced:
        from native_utility_program import STATUS
        if advanced.get('status')!=STATUS or len(advanced.get('operations',[]))!=1:
            raise ValueError('Card does not use native Mu Rejection parameters')
        return validate(advanced['operations'][0])
    from native_module import inspect_module
    meta=inspect_module(data) or {}
    rows=meta.get('programme_groups',{}).get('utility',[]) if meta.get('mode')=='m23_native_module_bundle' else meta.get('programs',[])
    for program in rows:
        if program['card_id']==card and native_program(program):return validate(program['operations'][0])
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
