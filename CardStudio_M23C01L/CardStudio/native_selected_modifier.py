"""Private selected-card modifier backend, before any attack is cast.

Native eligibility is preserved. Supported fields modify only the previous
queued descriptor; explicit zero changes an upcoming request, never an active
target timer. Public registry/editor admission is separate from compilation.
"""
from copy import deepcopy
import hashlib,json,struct
from native_composite import M13_BA,CAVE,CAVE_SIZE,overlay8
from native_module import ARENA_HI,ARENA_HI_LITERAL,OV8_CTOR_SLOT,compile_source,append_reserved_image
from native_source_program import module_source,hook_bytes,CACHE_R3_PRESERVE_ADDRESS,CACHE_R3_PRESERVE_BYTES,CACHE_I_ADDRESS,CACHE_I_BYTES
from native_source_installer import installer_source,fill_table,bootstrap_source

MODE='m23_selected_modifier_programs'
HOOKS=[dict(address=0x021302e0,original=0x2e952500,symbol='selected_modifier_entry',encoding='thumb_inline')]
FIELDS=('power_bonus','paralysis_ticks','gravity_ticks')
ELEMENT_CONDITIONS={'fire':1,'aqua':2,'elec':3,'wood':4}

def current_values(raw,card_id,entry):
    if 'selected_modifier' in entry:return deepcopy(entry['selected_modifier'])
    from native_module import inspect_module
    module=inspect_module(raw)
    if not module:return None
    rows=module.get('programs',[]) if module.get('mode')==MODE else module.get('selected_modifiers',[])
    p=next((p for p in rows if p['card_id']==card_id),None)
    return {k:deepcopy(v) for k,v in p.items() if k!='card_id'} if p else None

def validate_fields(values):
    if not isinstance(values,dict) or set(values) not in (set(FIELDS),set(FIELDS)|{'element_condition'}):
        raise ValueError('Selected modifier requires three nullable fields and optional element_condition')
    condition=values.get('element_condition')
    if 'element_condition' in values and (not isinstance(condition,str) or condition not in ELEMENT_CONDITIONS):
        raise ValueError('Element condition must be fire, aqua, elec or wood')


def project_spec(project):
    programs=[]
    for key,entry in project.get('cards',{}).items():
        if not isinstance(entry,dict) or 'selected_modifier' not in entry:continue
        values=entry['selected_modifier']
        validate_fields(values)
        card=int(key)
        if str(card)!=key:raise ValueError('Canonical modifier card ID required')
        programs.append(dict(card_id=card,**deepcopy(values)))
    if not programs:return []
    if project.get('native_composite') is not None or project.get('action_plan') is not None:
        raise ValueError('Selected modifiers cannot share the old fixed pipeline allocation')
    if any(e.get('advanced',{}).get('status')=='EXPERIMENTAL_NATIVE_VULCAN_PER_HIT' for e in project['cards'].values() if isinstance(e,dict) and isinstance(e.get('advanced',{}),dict)):
        raise ValueError('Use a registered source programme instead of the old fixed Vulcan module with modifiers')
    return validate_programs(programs)


def validate_programs(programs):
    if not isinstance(programs,list) or not 1<=len(programs)<=16:raise ValueError('Selected modifiers require1..16 programmes')
    seen=set();result=[]
    for p in programs:
        if not isinstance(p,dict) or 'card_id' not in p:raise ValueError('Selected modifier requires explicit card identity')
        validate_fields({k:v for k,v in p.items() if k!='card_id'})
        card=p['card_id']
        if type(card) is not int or card not in {*range(1,398),399} or card in seen:raise ValueError('Unique supported BA card ID required')
        if all(p[k] is None for k in FIELDS):raise ValueError('Atleast one selected field required')
        for key in FIELDS:
            value=p[key];maximum=1000 if key=='power_bonus' else 3600
            if value is not None and (type(value) is not int or not 0<=value<=maximum):raise ValueError(key+' outside boundedrange')
        seen.add(card);result.append(deepcopy(p))
    return sorted(result,key=lambda p:p['card_id'])


def function_source(programs):
    s='''.global selected_modifier_entry
.thumb_func
selected_modifier_entry:
 push {r0-r7,lr}
 sub sp,#4
'''
    for i,p in enumerate(programs):
        label=f'selected_modifier_{i}'
        s+=f''' ldr r0,={p['card_id']}
 cmp r6,r0
 bne {label}_next
 ldrb r0,[r4,#1]
 cmp r0,#0
 bne {label}_previous
 b selected_modifier_native
{label}_previous:
 subs r0,#1
 adds r1,r4,#0
 adds r1,#0x4e
 ldrb r1,[r1,r0]
 movs r2,#1
 tst r1,r2
 bne {label}_damage
 b selected_modifier_native
{label}_damage:
 movs r2,#8
 tst r1,r2
 beq {label}_eligible
 b selected_modifier_native
{label}_eligible:
'''
        if p.get('element_condition'):
            # Reuse the native Element+30 predicate: look up the previous
            # original card's current visual metadata, before per-hit changes.
            s+=f''' push {{r0,r1}}
 lsls r1,r0,#1
 adds r1,r4,r1
 ldrh r1,[r1,#6]
 ldr r0,=0x02102b84
 ldr r2,=0x020223e5
 blx r2
 ldrb r0,[r0]
 lsls r0,r0,#27
 lsrs r0,r0,#29
 cmp r0,#{ELEMENT_CONDITIONS[p['element_condition']]}
 pop {{r0,r1}}
 beq {label}_element_match
 b selected_modifier_condition_failed
{label}_element_match:
'''
        s+=''' movs r1,#44
 muls r1,r0,r1
 adds r5,r4,r1
 adds r5,#0x5c
'''
        if p['power_bonus'] is not None:
            for field in ('profile','display'):
                if field=='profile':s+=' adds r1,r5,#0\n adds r1,#16\n'
                else:s+=' lsls r1,r0,#1\n adds r1,r4,r1\n adds r1,#0x36\n'
                s+=f''' ldrh r2,[r1]
 ldr r3,={p['power_bonus']}
 adds r2,r2,r3
 ldr r3,=1000
 cmp r2,r3
 bls {label}_{field}_bounded
 adds r2,r3,#0
{label}_{field}_bounded:
 strh r2,[r1]
'''
        for key,offset in [('paralysis_ticks',0x1c),('gravity_ticks',0x26)]:
            if p[key] is not None:s+=f' ldr r1,={p[key]}\n strh r1,[r5,#{offset}]\n'
        s+=f''' adds r0,r5,#0
{label}_applied:
 add sp,#4
 pop {{r0-r7}}
 add sp,#4
 add sp,#8
 pop {{r3-r7,pc}}
{label}_next:
 b {label}_pool_end
.align 2
.ltorg
{label}_pool_end:
'''
    s+='''selected_modifier_native:
 add sp,#4
 pop {r0-r7}
 movs r5,#0
 cmp r6,#149
 pop {pc}
.align 2
.ltorg
'''
    if any(p.get('element_condition') for p in programs):
        s+='''selected_modifier_condition_failed:
 add sp,#4
 pop {r0-r7}
 movs r5,#0
 pop {r3}
 ldr r3,=0x021303a7
 bx r3
.align 2
.ltorg
'''
    # Long tail calls use the saved entry LR on stack; the temporary BL LR is
    # discarded by the native fallback epilogue. Small images stay byte-exact.
    if len(programs)>8:s=s.replace(' b selected_modifier_native\n',' bl selected_modifier_native\n').replace(' b selected_modifier_condition_failed\n',' bl selected_modifier_condition_failed\n')
    return s


def assembly(programs):
    prefix=module_source([]).replace('module_init_count: .word 0\n.word 0\n','module_init_count: .word 0\n.word 0\nmodule_config_tag: .word 0\n',1)
    return prefix+function_source(programs)+installer_source(len(HOOKS))


def build_module(baseline,prepared,programs,reserve=0x4000):
    if baseline[12:16]==b'CRRJ':
        from native_rj_module import build_module as build_rj
        return build_rj(baseline,prepared,programs,style='selected',reserve=reserve)
    if hashlib.sha256(baseline).hexdigest()!=M13_BA:raise ValueError('Exact owned BA M13 required;RJ unmapped')
    programs=validate_programs(programs)
    if reserve!=0x4000:raise ValueError('Selected modifier requires bounded16K reservation')
    origin=ARENA_HI-reserve;base,_,offset=overlay8(prepared);pos=lambda a:offset+a-base
    original_base,_,original_offset=overlay8(baseline)
    if prepared[pos(0x021302cc):pos(0x02130478)]!=baseline[original_offset+0x021302cc-original_base:original_offset+0x02130478-original_base]:raise ValueError('Native selected builder/eligibility ABI changed')
    arm9,_,arm9_base,_=struct.unpack_from('<4I',prepared,0x20);arena_pos=arm9+ARENA_HI_LITERAL-arm9_base
    if struct.unpack_from('<I',prepared,arena_pos)[0]!=ARENA_HI:raise ValueError('Occupied arena reservation')
    if prepared[pos(CAVE):pos(CAVE)+CAVE_SIZE]!=bytes(CAVE_SIZE) or prepared[pos(OV8_CTOR_SLOT):pos(OV8_CTOR_SLOT)+4]!=bytes(4):raise ValueError('Native allocation alreadyoccupied')
    ovt,size=struct.unpack_from('<II',prepared,0x50);module_id=size//32
    if size%32 or module_id!=158:raise ValueError('Unexpected BA overlay count')
    for at in range(ovt,ovt+size,32):
        row=struct.unpack_from('<8I',prepared,at)
        if row[1]<ARENA_HI and row[1]+row[2]+row[3]>origin:raise ValueError('Overlay overlap')
    for addr,value in [(CACHE_R3_PRESERVE_ADDRESS,CACHE_R3_PRESERVE_BYTES),(CACHE_I_ADDRESS,CACHE_I_BYTES)]:
        if prepared[arm9+addr-arm9_base:arm9+addr-arm9_base+len(value)]!=value:raise ValueError('Native cache ABI changed')
    source=assembly(programs);payload,symbols=compile_source(source,origin)
    if len(payload)>reserve:raise ValueError('Selected modifiers exceed allocation')
    payload=bytearray(payload);struct.pack_into('<I',payload,symbols['module_ctor_table']-origin,symbols['module_ctor']|1)
    tag=int.from_bytes(hashlib.sha256(source.encode()+json.dumps(programs,sort_keys=True).encode()).digest()[:4],'little')
    struct.pack_into('<II',payload,12,symbols['source_install_hooks']|1,tag)
    payload=bytes(fill_table(payload,origin,symbols,HOOKS,hook_bytes))
    loader,_=compile_source(bootstrap_source(module_id,origin,symbols['source_install_hooks'],tag),CAVE)
    if len(loader)>CAVE_SIZE:raise ValueError('Selected modifier loader exceeds cave')
    staged=bytearray(prepared);staged[pos(CAVE):pos(CAVE)+len(loader)]=loader
    struct.pack_into('<I',staged,pos(OV8_CTOR_SLOT),CAVE|1);struct.pack_into('<I',staged,arena_pos,origin)
    meta=dict(schema='sf3-native-module-v1',mode=MODE,module_id=module_id,ram_address=origin,reserve_bytes=reserve,
        payload_bytes=len(payload),payload_sha256=hashlib.sha256(payload).hexdigest(),loader_bytes=len(loader),loader_sha256=hashlib.sha256(loader).hexdigest(),
        symbols=symbols,programs=programs,hooks=deepcopy(HOOKS),hook_installation='deferred_preflighted_native',config_tag=tag,mutable_regions=[])
    raw,fid=append_reserved_image(prepared,staged,payload,meta,symbols,module_id,origin)
    return raw,dict(status='PRIVATE_SELECTED_MODIFIER_PROTOTYPE',mode=MODE,module_id=module_id,file_id=fid,ram_address=hex(origin),
        reserve_bytes=reserve,payload_bytes=len(payload),payload_sha256=meta['payload_sha256'],loader_bytes=len(loader),
        module_symbols={k:hex(v) for k,v in symbols.items()},programs=programs,config_tag=tag,hook_installation='deferred_preflighted_native',
        hooks=[dict(address=hex(h['address']),original=hex(h['original']),symbol=h['symbol'],encoding=h['encoding']) for h in HOOKS],
        mutable_regions=[],source_sha256=hashlib.sha256(source.encode()).hexdigest(),publicly_registered=False,
        power_semantics='Independent positive bonus capped1000 inprofile anddisplay;null keepsfield',
        timer_semantics='Assignment ofupcoming request;not active target state',new_ROM_files=0,new_state_files=0)


def inspect_module(raw,fs,meta):
    assert meta['mode']==MODE and validate_programs(meta['programs'])==meta['programs'] and meta['hooks']==HOOKS
    payload=fs.get_file('mod/sf3_module.bin');assert len(payload)==meta['payload_bytes'] and hashlib.sha256(payload).hexdigest()==meta['payload_sha256']
    origin=meta['ram_address'];symbols=meta['symbols'];b,_,o=overlay8(raw);pos=lambda a:o+a-b
    assert payload[:8]==b'SF3M\x01\x00\x00\x00' and meta['reserve_bytes']==0x4000
    assert meta['mutable_regions']==[] and struct.unpack_from('<II',payload,12)==(symbols['source_install_hooks']|1,meta['config_tag'])
    assert struct.unpack_from('<I',payload,symbols['module_ctor_table']-origin)[0]==symbols['module_ctor']|1
    for i,h in enumerate(HOOKS):
        assert raw[pos(h['address']):pos(h['address'])+4]==hook_bytes(h,h['original'])
        assert struct.unpack_from('<III',payload,symbols['source_install_table']-origin+12*i)==(h['address'],h['original'],int.from_bytes(hook_bytes(h,symbols[h['symbol']]),'little'))
    assert hashlib.sha256(raw[pos(CAVE):pos(CAVE)+meta['loader_bytes']]).hexdigest()==meta['loader_sha256']
    arm9,_,arm_base,_=struct.unpack_from('<4I',raw,0x20);assert struct.unpack_from('<I',raw,arm9+ARENA_HI_LITERAL-arm_base)[0]==origin==ARENA_HI-meta['reserve_bytes']
    assert struct.unpack_from('<I',raw,pos(OV8_CTOR_SLOT))[0]==CAVE|1
    table,length=struct.unpack_from('<II',raw,0x50)
    assert (meta['module_id']+1)*32<=length
    assert struct.unpack_from('<8I',raw,table+meta['module_id']*32)==(meta['module_id'],origin,len(payload),0,
        symbols['module_ctor_table'],symbols['module_ctor_table']+4,fs.files['mod/sf3_module.bin'],0)
    return meta
