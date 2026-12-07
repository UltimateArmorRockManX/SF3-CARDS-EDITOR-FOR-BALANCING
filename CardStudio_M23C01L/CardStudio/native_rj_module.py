"""RJ installation of the existing source and utility plans.

This module changes native addresses and allocation only. Generators retain
their per-hit/context/variant selection and native lifecycle behavior.
"""
from copy import deepcopy
import hashlib,json,struct
from native_variant import layout_for_baseline,NativeLayout
from native_module import compile_source,append_reserved_image,ARENA_HI,ARENA_HI_LITERAL,OV8_CTOR_SLOT,DEFAULT_RESERVE
from native_composite import CAVE,CAVE_SIZE
from native_source_program import hook_bytes,loader_source
from legacy.nds import NDS
from functools import lru_cache

def source_plan(programs):
    import native_source_program as source
    from native_captured_source import captured_source
    from native_shared_terrain_source import render_programs,required,render
    from native_scene_source import render as scene_render
    captured=programs[0].get('source_identity')=='captured_factory'
    if captured:text,hooks=captured_source(render_programs(programs))
    else:
        text=source.module_source(programs)
        hooks=[dict(address=source.FAMILIES[f]['hook'],original=source.ORIGINAL,symbol='source_'+f+'_wrapper')
               for f in source.FAMILIES if any(p['family']==f for p in programs)]
    text=scene_render(text,programs)
    if any(h.get('elements') is not None for p in programs for h in p['hits']):
        from hit_elements import patch_source_assembly
        text=patch_source_assembly(text)
    from native_terrain_source import DONORS as CLASSIC,render as classic_render
    terrain={p['card_id']:p['hits'][0]['terrain'] for p in programs if p['donor_id'] in CLASSIC and p['hits'][0].get('terrain') is not None}
    if terrain:text,hooks=classic_render(text,hooks,programs,terrain)
    if required(programs):text,hooks=render(text,hooks,programs)
    deferred=source.deferred_hooks_required(programs)
    if deferred:
        from native_source_installer import installer_source
        needle='module_init_count: .word 0\n.word 0\n'
        if text.count(needle)!=1:raise ValueError('Source module header changed')
        text=text.replace(needle,needle+'module_config_tag: .word 0\n',1)+installer_source(len(hooks))
    return text,hooks,deferred

def utility_plan(programs):
    from native_utility_program import module_source,program_hooks
    return module_source(programs),program_hooks(programs),False

def programme_plan(style,programs,raw=None):
    if style=='source':return source_plan(programs)
    if style=='utility':return utility_plan(programs)
    if style=='authored':
        from native_authored_action import action_source,HOOKS
        return action_source(programs,raw),deepcopy(HOOKS),True
    if style=='selected':
        from native_selected_modifier import assembly,HOOKS
        return assembly(programs),deepcopy(HOOKS),True
    raise ValueError('Native programme style is not mapped')

def mutable_regions(style,programs,symbols,origin):
    if style=='selected':return []
    if style=='authored':
        from native_authored_source import has_sources
        return [dict(symbol='authored_context',offset=symbols['authored_context']-origin,bytes=48 if has_sources(programs) else 16,kind='immutable_origin_and_native_update_cursor')]
    if style=='utility':
        from native_double_stone import mutable_regions as stone
        from native_field_objects import parameter_regions
        return stone(symbols,origin,programs)+parameter_regions(symbols,origin,programs)
    regions=[]
    if programs[0].get('source_identity')=='captured_factory':
        for name,kind in [('source_capture_records','native_factory_source_lifetime_records'),
          ('source_capture_baselines','native_source_phase_baseline'),('source_capture_baseline_valid','native_source_phase_baseline')]:
            if name in symbols:regions.append(dict(symbol=name,offset=symbols[name]-origin,bytes=symbols[name+'_end']-symbols[name],kind=kind))
        if 'shared_terrain_rows' in symbols:regions.append(dict(symbol='shared_terrain_rows',offset=symbols['shared_terrain_rows']-origin,bytes=512,kind='native_terrain_source_row_and_painted_cells'))
        from native_trap_origin import regions as origins
        regions.extend(origins(symbols,origin,programs))
    return regions

def validate_programs(style,programs):
    if not isinstance(programs,list) or not programs:raise ValueError('Nonempty native programmes required')
    if style in ('authored','selected'):
        if style=='authored':from native_authored_action import validate_programs as validate
        else:from native_selected_modifier import validate_programs as validate
        if validate(programs)!=programs:raise ValueError('Canonical native programmes required')
        return
    if style=='utility':
        from native_utility_program import project_spec,_program_entry
        cards={str(p['card_id']):_program_entry(p) for p in programs}
    elif style=='source':
        from native_source_program import project_spec,STATUS,row_policy
        cards={}
        for p in programs:
            advanced=dict(status=STATUS,family=p['family'],multi_hit=dict(hit_policy=row_policy(p['family']),hits=deepcopy(p['hits'])))
            for key in ['source_identity','owner_scope']:
                if key in p:advanced[key]=p[key]
            cards[str(p['card_id'])]=dict(effect_donor=p['donor_id'],advanced=advanced)
    else:raise ValueError('Native programme style is not mapped')
    if project_spec(dict(cards=cards))!=programs:raise ValueError('Validated native programme records required')

def build_module(baseline,prepared,programs,*,style,reserve=DEFAULT_RESERVE):
    layout=layout_for_baseline(baseline)
    if layout.variant!='RJ':raise ValueError('RJ native allocator requires an RJ baseline')
    validate_programs(style,programs);layout.guard_prepared(baseline,prepared)
    if type(reserve) is not int or reserve%0x1000 or not 0x1000<=reserve<=0x10000:raise ValueError('Invalid native reservation')
    origin=ARENA_HI-reserve
    logical_source,logical_hooks,deferred=programme_plan(style,programs,prepared)
    if style=='authored':prepared=mark_authored(prepared,programs)
    hooks=[layout.hook(h) for h in logical_hooks]
    base,size,offset=layout.overlay(prepared);position=lambda a:offset+a-base
    arm9,_,arm_base,_=struct.unpack_from('<4I',prepared,0x20);arena=arm9+layout.address(ARENA_HI_LITERAL)-arm_base
    if struct.unpack_from('<I',prepared,arena)[0]!=ARENA_HI:raise ValueError('Native arena is already reserved')
    cave=layout.address(CAVE);slot=layout.address(OV8_CTOR_SLOT)
    if prepared[position(cave):position(cave)+CAVE_SIZE]!=bytes(CAVE_SIZE) or prepared[position(slot):position(slot)+4]!=bytes(4):raise ValueError('Native loader allocation is occupied')
    ovt,length=struct.unpack_from('<II',prepared,0x50);module_id=length//32
    if length%32 or module_id!=158:raise ValueError('Unexpected native overlay count')
    for p in range(ovt,ovt+length,32):
        row=struct.unpack_from('<8I',prepared,p)
        if row[1]<ARENA_HI and row[1]+row[2]+row[3]>origin:raise ValueError('Native reservation overlaps an overlay')
    for h in hooks:
        if prepared[position(h['address']):position(h['address'])+4]!=hook_bytes(h,h['original']):raise ValueError('Native hook signature changed')
    text=layout.assembly(logical_source);payload,symbols=compile_source(text,origin)
    if len(payload)>reserve:
        expanded=(len(payload)+0xfff)&~0xfff
        if reserve==DEFAULT_RESERVE and expanded<=0x10000:return build_module(baseline,prepared,programs,style=style,reserve=expanded)
        raise ValueError('Native programmes exceed reserved space')
    payload=bytearray(payload);struct.pack_into('<I',payload,symbols['module_ctor_table']-origin,symbols['module_ctor']|1)
    payload=relocate_private_bank(style,programs,prepared,payload,symbols,origin)
    tag=None
    if deferred:
        from native_source_installer import fill_table,bootstrap_source
        tag=int.from_bytes(hashlib.sha256(text.encode()+json.dumps(programs,sort_keys=True).encode()+struct.pack('<II',origin,reserve)).digest()[:4],'little')
        struct.pack_into('<II',payload,12,symbols['source_install_hooks']|1,tag)
        payload=fill_table(payload,origin,symbols,hooks,hook_bytes)
        loader_text=layout.assembly(bootstrap_source(module_id,origin,symbols['source_install_hooks'],'RJ_CONFIG_TAG'))
        loader_text+=f'\n.equ RJ_CONFIG_TAG,{tag}\n'
    else:
        loader_text=loader_source(module_id,logical_hooks)
        # Packed recovery opcodes are instructions, not addresses. Re-encode
        # them from the relocated hook before relocating the address operands.
        recovery=[]
        for index,(old,new) in enumerate(zip(logical_hooks,hooks)):
            a=struct.unpack('<I',hook_bytes(old,old['original']))[0];b=struct.unpack('<I',hook_bytes(new,new['original']))[0]
            name=f'RJ_RECOVERY_WORD_{index}'
            line=f'.word {old["address"]},{a}'
            if loader_text.count(line)!=1:raise ValueError('Native recovery table changed')
            loader_text=loader_text.replace(line,f'.word {old["address"]},{name}',1)
            recovery.append(f'.equ {name},{b}')
        loader_text=layout.assembly(loader_text)
        # Recovery values are already encoded for RJ, including native data
        # pointers. Add them after relocation so a pointer is never moved twice.
        loader_text+='\n'+'\n'.join(recovery)+'\n'
    loader,loader_symbols=compile_source(loader_text,cave)
    if len(loader)>CAVE_SIZE:raise ValueError('Native loader exceeds its guarded cave')
    staged=bytearray(prepared);staged[position(cave):position(cave)+len(loader)]=loader
    struct.pack_into('<I',staged,position(slot),cave|1);struct.pack_into('<I',staged,arena,origin)
    if not deferred:
        for h in hooks:staged[position(h['address']):position(h['address'])+4]=hook_bytes(h,symbols[h['symbol']])
    payload=bytes(payload);regions=mutable_regions(style,programs,symbols,origin)
    mode=programme_mode(style)
    meta=dict(schema='sf3-native-module-v1',mode=mode,variant='RJ',layout_profile_sha256=layout.profile_sha256,
      module_id=module_id,ram_address=origin,reserve_bytes=reserve,payload_bytes=len(payload),payload_sha256=hashlib.sha256(payload).hexdigest(),
      loader_bytes=len(loader),loader_sha256=hashlib.sha256(loader).hexdigest(),symbols=symbols,programs=programs,hooks=hooks,
      source_sha256=hashlib.sha256(text.encode()).hexdigest())
    if regions:meta['mutable_regions']=regions
    if style=='source' and programs[0].get('source_identity')=='captured_factory':meta['source_identity']='captured_factory'
    if deferred:meta.update(hook_installation='deferred_preflighted_native',config_tag=tag)
    else:meta['loader_recovery_offset']=loader_symbols['source_restore_table']-cave
    raw,file_id=append_reserved_image(prepared,staged,payload,meta,symbols,module_id,origin)
    return raw,dict(status='EXPERIMENTAL_ALLOCATED_NATIVE_'+style.upper()+'_PROGRAMS',mode=mode,variant='RJ',native_gameplay_accepted=False,
      module_id=module_id,file_id=file_id,ram_address=hex(origin),reserve_bytes=reserve,payload_bytes=len(payload),payload_sha256=meta['payload_sha256'],loader_bytes=len(loader),
      module_symbols={k:hex(v) for k,v in symbols.items()},programs=programs,
      hooks=[dict(address=hex(h['address']),original=hex(h['original']),symbol=h['symbol'],**({'encoding':h['encoding']} if 'encoding' in h else {})) for h in hooks],
      **({'mutable_regions':regions} if regions else {}),**({'hook_installation':'deferred_preflighted_native','config_tag':tag} if deferred else {}),
      source_sha256=meta['source_sha256'],layout_profile_sha256=layout.profile_sha256)

def programme_mode(style):
    return {'source':'m23_source_programs','utility':'m23_utility_programs','authored':'m23_authored_action_programs','selected':'m23_selected_modifier_programs'}[style]

def mark_authored(raw,programs):
    from editor_core import offsets
    raw=bytearray(raw)
    for p in programs:raw[offsets('CRRJ',p['card_id'])[1]+3]=254
    return bytes(raw)

def relocate_private_bank(style,programs,raw,payload,symbols,origin):
    if style=='authored':
        from native_conditional_drain import has_drains,relocated_bank,SIZE
        if has_drains(programs):
            at=symbols['drain_bank']-origin;payload[at:at+SIZE]=relocated_bank(raw,symbols)
    return payload

def _expected_image(style,programs,reserve,origin,module_id,raw=None):
    """Rebuild owned-module bytes for inspection without an original BA ROM."""
    validate_programs(style,programs);layout=NativeLayout('RJ')
    logical,hooks,deferred=programme_plan(style,programs,raw)
    actual=[layout.hook(h) for h in hooks];text=layout.assembly(logical)
    payload,symbols=compile_source(text,origin);payload=bytearray(payload)
    struct.pack_into('<I',payload,symbols['module_ctor_table']-origin,symbols['module_ctor']|1)
    payload=relocate_private_bank(style,programs,raw,payload,symbols,origin)
    tag=None
    if deferred:
        from native_source_installer import fill_table,bootstrap_source
        tag=int.from_bytes(hashlib.sha256(text.encode()+json.dumps(programs,sort_keys=True).encode()+struct.pack('<II',origin,reserve)).digest()[:4],'little')
        struct.pack_into('<II',payload,12,symbols['source_install_hooks']|1,tag)
        payload=fill_table(payload,origin,symbols,actual,hook_bytes)
        loader_text=layout.assembly(bootstrap_source(module_id,origin,symbols['source_install_hooks'],'RJ_CONFIG_TAG'))+f'\n.equ RJ_CONFIG_TAG,{tag}\n'
    else:
        loader_text=loader_source(module_id,hooks);definitions=[]
        for index,(old,new) in enumerate(zip(hooks,actual)):
            a=struct.unpack('<I',hook_bytes(old,old['original']))[0];b=struct.unpack('<I',hook_bytes(new,new['original']))[0]
            name=f'RJ_RECOVERY_WORD_{index}'
            loader_text=loader_text.replace(f'.word {old["address"]},{a}',f'.word {old["address"]},{name}',1)
            definitions.append(f'.equ {name},{b}')
        loader_text=layout.assembly(loader_text)+'\n'+'\n'.join(definitions)+'\n'
    loader,ls=compile_source(loader_text,layout.address(CAVE))
    return dict(payload=bytes(payload),symbols=symbols,hooks=actual,deferred=deferred,tag=tag,loader=loader,
      regions=mutable_regions(style,programs,symbols,origin),source_sha256=hashlib.sha256(text.encode()).hexdigest(),loader_symbols=ls)

def _expected_bundle(groups,origin,reserve,raw,selected=None):
    from native_module_bundle import align_page,compose_creator_hook,creator_dispatch_source
    from native_source_installer import installer_source,fill_table,bootstrap_source
    from native_selected_modifier import validate_programs as validate_selected,function_source,HOOKS as SELECTED_HOOKS
    selected=validate_selected(selected) if selected else []
    if set(groups)!={'source','utility','authored'}:raise ValueError('Native bundle groups changed')
    layout=NativeLayout('RJ');payload=bytearray();symbols={};names={};logical_hooks=[];regions=[];sections=[];initializers=[]
    cards=[p['card_id'] for g in groups.values() for p in g]
    if len(cards)!=len(set(cards)):raise ValueError('One card cannot own two native action styles')
    for style in ['source','utility','authored']:
        if not groups.get(style):continue
        offset=align_page(len(payload));remaining=reserve-offset
        if remaining<0x1000:raise ValueError('No native page remains for '+style)
        child=_expected_image(style,groups[style],remaining,origin+offset,158,raw)
        if len(child['payload'])>remaining:raise ValueError('Native child exceeds shared reservation')
        payload.extend(bytes(offset-len(payload)));payload.extend(child['payload'])
        sections.append(dict(style=style,offset=offset,bytes=len(child['payload']),payload_sha256=hashlib.sha256(child['payload']).hexdigest()))
        for key,value in child['symbols'].items():symbols[style+'__'+key]=value;names.setdefault(key,[]).append(value)
        _,logical,_=programme_plan(style,groups[style],raw)
        logical_hooks.extend(dict(h,symbol=style+'__'+h['symbol']) for h in logical)
        regions.extend(dict(r,symbol=style+'__'+r['symbol'],offset=offset+r['offset']) for r in child['regions'])
        initializers.append(offset+child['symbols']['module_init_count']-(origin+offset))
    if not sections or len(sections)==1 and not selected:raise ValueError('Native bundle requires multiple action styles or selected modifiers')
    logical_hooks=compose_creator_hook(logical_hooks)
    if selected:logical_hooks.extend(deepcopy(SELECTED_HOOKS))
    if len({h['address'] for h in logical_hooks})!=len(logical_hooks):raise ValueError('Overlapping native hooks need an explicit dispatcher')
    symbols.update({k:v[0] for k,v in names.items() if len(v)==1})
    offset=(len(payload)+3)&~3;payload.extend(bytes(offset-len(payload)))
    ctors=[symbols[s['style']+'__module_ctor']|1 for s in sections]
    extension_source='''.syntax unified
.cpu arm9e
.thumb
.section .text,"ax",%progbits
.global bundle_header,bundle_ctor_table
bundle_header:
.ascii "SF3M"
.word 1,0,0,0
'''+creator_dispatch_source(logical_hooks,symbols)+(function_source(selected) if selected else '')+installer_source(len(logical_hooks)).replace('source_install','bundle_install')+'''.align 2
bundle_ctor_table:
'''+''.join(f'.word {a}\n' for a in ctors)
    extension_source=layout.assembly(extension_source)
    extension,extra=compile_source(extension_source,origin+offset)
    if set(extra)&set(symbols):raise ValueError('Native bundle extension symbol collision')
    symbols.update(extra);payload.extend(extension)
    if len(payload)>reserve:raise ValueError('Native bundle exceeds shared reservation')
    symbols['module_ctor']=symbols[sections[0]['style']+'__module_ctor'];symbols['module_init_count']=origin+initializers[0];symbols['module_ctor_table']=symbols['bundle_ctor_table']
    hooks=[layout.hook(h) for h in logical_hooks]
    tag=int.from_bytes(hashlib.sha256(payload+json.dumps(selected,sort_keys=True).encode()).digest()[:4],'little')
    struct.pack_into('<II',payload,offset+12,symbols['bundle_install_hooks']|1,tag)
    payload=bytes(fill_table(payload,origin,{**symbols,'source_install_table':symbols['bundle_install_table']},hooks,hook_bytes))
    loader_text=layout.assembly(bootstrap_source(158,origin+offset,symbols['bundle_install_hooks'],'RJ_CONFIG_TAG'))+f'\n.equ RJ_CONFIG_TAG,{tag}\n'
    loader,ls=compile_source(loader_text,layout.address(CAVE))
    return dict(payload=payload,symbols=symbols,hooks=hooks,deferred=True,tag=tag,loader=loader,regions=regions,
      source_sha256=hashlib.sha256(extension_source.encode()).hexdigest(),loader_symbols=ls,sections=sections,
      constructor_count=len(sections),init_count_offsets=initializers,extension_offset=offset,selected_modifiers=selected)

def build_bundle(baseline,prepared,source_programs,utility_programs,authored_programs,selected_modifiers=None):
    layout=layout_for_baseline(baseline);layout.guard_prepared(baseline,prepared)
    groups=dict(source=source_programs,utility=utility_programs,authored=authored_programs)
    prepared=mark_authored(prepared,authored_programs)
    reserve=0x8000;origin=ARENA_HI-reserve;image=_expected_bundle(groups,origin,reserve,prepared,selected_modifiers)
    payload=image['payload'];symbols=image['symbols'];loader=image['loader']
    if len(loader)>CAVE_SIZE:raise ValueError('Native bundle loader exceeds cave')
    table,length=struct.unpack_from('<II',prepared,0x50)
    if length!=158*32:raise ValueError('Unexpected native overlay count')
    for p in range(table,table+length,32):
        row=struct.unpack_from('<8I',prepared,p)
        if row[1]<ARENA_HI and row[1]+row[2]+row[3]>origin:raise ValueError('Native bundle overlaps an overlay')
    staged=bytearray(prepared);pos=lambda a:layout.position(prepared,a)
    if prepared[pos(CAVE):pos(CAVE)+CAVE_SIZE]!=bytes(CAVE_SIZE) or prepared[pos(OV8_CTOR_SLOT):pos(OV8_CTOR_SLOT)+4]!=bytes(4):raise ValueError('Native bundle cave is occupied')
    staged[pos(CAVE):pos(CAVE)+CAVE_SIZE]=loader+bytes(CAVE_SIZE-len(loader));struct.pack_into('<I',staged,pos(OV8_CTOR_SLOT),layout.address(CAVE)|1)
    arm9,_,base,_=struct.unpack_from('<4I',prepared,0x20);arena=arm9+layout.address(ARENA_HI_LITERAL)-base
    if struct.unpack_from('<I',prepared,arena)[0]!=ARENA_HI:raise ValueError('Native arena is occupied')
    struct.pack_into('<I',staged,arena,origin)
    for h in image['hooks']:
        at=layout.position(prepared,CAVE)+(h['address']-layout.address(CAVE))
        if prepared[at:at+4]!=hook_bytes(h,h['original']):raise ValueError('Native bundle hook changed')
    meta=dict(schema='sf3-native-module-v1',mode='m23_native_module_bundle',variant='RJ',layout_profile_sha256=layout.profile_sha256,
      module_id=158,ram_address=origin,reserve_bytes=reserve,payload_bytes=len(payload),payload_sha256=hashlib.sha256(payload).hexdigest(),
      loader_bytes=len(loader),loader_sha256=hashlib.sha256(loader).hexdigest(),symbols=symbols,programs=[],programme_groups=groups,
      hooks=image['hooks'],mutable_regions=image['regions'],hook_installation='deferred_preflighted_native',config_tag=image['tag'],
      source_sha256=image['source_sha256'],sections=image['sections'],constructor_count=image['constructor_count'],init_count_offsets=image['init_count_offsets'],extension_offset=image['extension_offset'],selected_modifiers=image['selected_modifiers'])
    raw,fid=append_reserved_image(prepared,staged,payload,meta,symbols,158,origin,ctor_count=image['constructor_count'])
    return raw,dict(status='EXPERIMENTAL_SHARED_NATIVE_MODULE_BUNDLE',mode=meta['mode'],variant='RJ',module_id=158,file_id=fid,
      ram_address=hex(origin),reserve_bytes=reserve,payload_bytes=len(payload),payload_sha256=meta['payload_sha256'],loader_bytes=len(loader),
      module_symbols={k:hex(v) for k,v in symbols.items()},programs=[],programme_groups=groups,
      hooks=[dict(address=hex(h['address']),original=hex(h['original']),symbol=h['symbol'],**({'encoding':h['encoding']} if 'encoding' in h else {})) for h in image['hooks']],
      mutable_regions=image['regions'],hook_installation='deferred_preflighted_native',config_tag=image['tag'],constructor_count=image['constructor_count'],init_count_offsets=image['init_count_offsets'],selected_modifiers=image['selected_modifiers'],native_gameplay_accepted=False)

@lru_cache(maxsize=2)
def _inspect_cached(raw):
    fs=NDS(raw)
    if 'mod/sf3_module.bin' not in fs.files:return None
    meta=json.loads(fs.get_file('mod/sf3_module.json'));layout=NativeLayout('RJ')
    if meta.get('variant')!='RJ' or meta.get('schema')!='sf3-native-module-v1':raise ValueError('Unrecognized RJ native module')
    mode=meta.get('mode');style={programme_mode(s):s for s in ('source','utility','authored','selected')}.get(mode)
    bundle=mode=='m23_native_module_bundle'
    if style is None and not bundle:raise ValueError('RJ module style is not supported by this inspector')
    origin=meta['ram_address'];reserve=meta['reserve_bytes'];module_id=meta['module_id']
    if type(reserve) is not int or reserve%0x1000 or not 0x1000<=reserve<=0x10000 or origin!=ARENA_HI-reserve or module_id!=158:raise ValueError('RJ native allocation changed')
    expected=_expected_bundle(meta['programme_groups'],origin,reserve,raw,meta.get('selected_modifiers')) if bundle else _expected_image(style,meta['programs'],reserve,origin,module_id,raw)
    if meta.get('layout_profile_sha256')!=layout.profile_sha256:raise ValueError('RJ native layout profile changed')
    if bundle and any(meta.get(k)!=expected[k] for k in ('sections','constructor_count','init_count_offsets','extension_offset')):raise ValueError('RJ native bundle layout changed')
    payload=fs.get_file('mod/sf3_module.bin')
    if payload!=expected['payload'] or hashlib.sha256(payload).hexdigest()!=meta['payload_sha256'] or len(payload)!=meta['payload_bytes']:raise ValueError('RJ native module payload differs from its programmes')
    if meta['symbols']!=expected['symbols'] or meta['hooks']!=expected['hooks'] or meta.get('mutable_regions',[])!=expected['regions']:raise ValueError('RJ native module bindings changed')
    if meta.get('source_sha256')!=expected['source_sha256']:raise ValueError('RJ native source hash changed')
    authored=meta['programme_groups']['authored'] if bundle else meta['programs'] if style=='authored' else []
    if authored and mark_authored(raw,authored)!=raw:raise ValueError('RJ authored action marker changed')
    if expected['deferred']:
        if meta.get('hook_installation')!='deferred_preflighted_native' or meta.get('config_tag')!=expected['tag']:raise ValueError('RJ native installer changed')
    base,size,offset=layout.overlay(raw);pos=lambda a:offset+a-base
    cave=layout.address(CAVE);slot=layout.address(OV8_CTOR_SLOT);loader=expected['loader']
    if raw[pos(cave):pos(cave)+CAVE_SIZE]!=loader+bytes(CAVE_SIZE-len(loader)) or raw[pos(slot):pos(slot)+4]!=struct.pack('<I',cave|1):raise ValueError('RJ native loader changed')
    view=bytearray(raw[offset:offset+size])
    for h in meta['hooks']:
        original=hook_bytes(h,h['original']);patched=hook_bytes(h,meta['symbols'][h['symbol']])
        if raw[pos(h['address']):pos(h['address'])+4]!=(original if expected['deferred'] else patched):raise ValueError('RJ native hook changed')
        view[h['address']-base:h['address']-base+4]=original
    view[cave-base:cave-base+CAVE_SIZE]=bytes(CAVE_SIZE);view[slot-base:slot-base+4]=bytes(4)
    if hashlib.sha256(view).hexdigest()!=layout.profile['engine_overlay_sha256']['8']:raise ValueError('RJ native battle engine changed')
    for bank in range(39,107):
        _,n,o=layout.overlay(raw,bank)
        if hashlib.sha256(raw[o:o+n]).hexdigest()!=layout.profile['engine_overlay_sha256'][str(bank)]:raise ValueError('RJ native action bank changed')
    arm9,_,arm_base,_=struct.unpack_from('<4I',raw,0x20)
    if struct.unpack_from('<I',raw,arm9+layout.address(ARENA_HI_LITERAL)-arm_base)[0]!=origin:raise ValueError('RJ native arena changed')
    for g in layout.profile['SDK_guards']:
        at=arm9+g['address']-arm_base
        if hashlib.sha256(raw[at:at+g['bytes']]).hexdigest()!=g['sha256']:raise ValueError('RJ native loader or allocator ABI changed')
    table,length=struct.unpack_from('<II',raw,0x50)
    if length!=159*32:raise ValueError('RJ native overlay count changed')
    row=struct.unpack_from('<8I',raw,table+158*32)
    if row!=(158,origin,len(payload),0,meta['symbols']['module_ctor_table'],meta['symbols']['module_ctor_table']+4*expected.get('constructor_count',1),fs.files['mod/sf3_module.bin'],0):raise ValueError('RJ native overlay registration changed')
    return meta

def inspect_module(raw,fs=None,meta=None):
    return deepcopy(_inspect_cached(raw))

@lru_cache(maxsize=4)
def native_engine_matches(raw):
    """Allow inherited BA contracts only for the reviewed equivalent RJ engine."""
    try:
        layout=NativeLayout('RJ');fs=NDS(raw)
        if 'mod/sf3_module.bin' in fs.files:return _inspect_cached(raw) is not None
        for bank,digest in layout.profile['engine_overlay_sha256'].items():
            _,n,o=layout.overlay(raw,int(bank))
            if hashlib.sha256(raw[o:o+n]).hexdigest()!=digest:return False
        arm9,_,base,_=struct.unpack_from('<4I',raw,0x20)
        for g in layout.profile['SDK_guards']:
            at=arm9+g['address']-base
            if hashlib.sha256(raw[at:at+g['bytes']]).hexdigest()!=g['sha256']:return False
        return struct.unpack_from('<I',raw,arm9+layout.address(ARENA_HI_LITERAL)-base)[0]==ARENA_HI
    except (ValueError,KeyError,IndexError,TypeError,struct.error):return False

def row_usage_guards_match(raw,guards):
    if not native_engine_matches(raw):return False
    layout=NativeLayout('RJ');base,size,offset=layout.overlay(raw)
    module=_inspect_cached(raw);hooks=module.get('hooks',[]) if module else []
    for guard in guards:
        logical=int(guard['address'],16)
        expected=next((g for g in layout.profile['row_usage_guards'] if g['logical_address']==logical and g['bytes']==guard['size'] and g['BA_sha256']==guard['sha256']),None)
        if expected is None:return False
        address=expected['address'];length=expected['bytes'];view=bytearray(raw[offset+address-base:offset+address-base+length])
        for h in hooks:
            if address<=h['address'] and h['address']+4<=address+length:view[h['address']-address:h['address']-address+4]=hook_bytes(h,h['original'])
        if hashlib.sha256(view).hexdigest()!=expected['RJ_sha256']:return False
    return bool(guards)

def require_engine(raw):
    if not native_engine_matches(raw):raise ValueError('RJ native engine or module ABI changed')
