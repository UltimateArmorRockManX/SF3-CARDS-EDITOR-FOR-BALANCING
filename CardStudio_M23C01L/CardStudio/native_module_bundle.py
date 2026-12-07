"""One native overlay for source, utility, authored and selection programmes.

Each existing generator links its section at a separate page-aligned origin.
Its instructions, constructor and mutable data are preserved verbatim. A single
deferred installer covers the native hook table; overlapping hooks fail closed.
"""
from copy import deepcopy
import hashlib,json,struct
from legacy.nds import NDS
from native_composite import M13_BA,CAVE,CAVE_SIZE,overlay8
from native_module import ARENA_HI,ARENA_HI_LITERAL,OV8_CTOR_SLOT,compile_source,append_reserved_image,inspect_module as inspect_child
from native_source_program import hook_bytes,CACHE_R3_PRESERVE_ADDRESS,CACHE_R3_PRESERVE_BYTES,CACHE_I_ADDRESS,CACHE_I_BYTES
from native_source_installer import installer_source,fill_table,bootstrap_source

MODE='m23_native_module_bundle'
RESERVE=0x8000
STYLES=('source','utility','authored')


def align_page(value):return (value+0xfff)&~0xfff

def compose_creator_hook(hooks):
    """Run Stone capture before the source callback, sharing one native call."""
    selected=[h for h in hooks if h['address']==0x21381e0]
    if len(selected)<2:return hooks
    names={h['symbol'] for h in selected}
    valid_names=({'source__type95_context_initializer','utility__double_stone_base_initializer'},
        {'source__type95_context_initializer','utility__field_object_base_initializer'})
    if len(selected)!=2 or names not in valid_names or any(h['original']!=0x2136ee4 or h.get('encoding') for h in selected):
        raise ValueError('Unmapped shared native creator hook')
    result=[]
    for h in hooks:
        if h['address']!=0x21381e0:result.append(h)
        elif not any(r['address']==0x21381e0 for r in result):result.append(dict(address=0x21381e0,original=0x2136ee4,symbol='bundle_stone_creator_dispatch'))
    return result

def creator_dispatch_source(hooks,symbols):
    if not any(h['symbol']=='bundle_stone_creator_dispatch' for h in hooks):return ''
    captures=''
    if 'utility__field_object_clear_reused' in symbols:
        captures+=f''' ldr r0,[sp,#4]
 ldr r3,={symbols['utility__field_object_clear_reused']|1}
 blx r3
'''
    if 'utility__double_stone_capture_actor' in symbols:
        captures+=f''' ldr r0,[sp,#4]
 ldr r1,[sp,#44]
 ldr r2,[sp,#28]
 ldr r3,={symbols['utility__double_stone_capture_actor']|1}
 blx r3
'''
    return f'''.global bundle_stone_creator_dispatch
.thumb_func
bundle_stone_creator_dispatch:
 push {{r0-r7,lr}}
 sub sp,#4
{captures}\
 add sp,#4
 ldr r3,[sp,#32]
 mov lr,r3
 ldr r3,={symbols['source__type95_context_initializer']|1}
 str r3,[sp,#32]
 pop {{r0-r7,pc}}
.align 2
.ltorg
'''


def _build_child(baseline,prepared,style,programs,reserve):
    if style=='source':
        from native_source_program import build_source_module as build
    elif style=='utility':
        from native_utility_program import build_module as build
    else:
        from native_authored_action import build_module as build
    raw,_=build(baseline,prepared,programs,reserve=reserve);meta=inspect_child(raw);fs=NDS(raw)
    b,_,o=overlay8(raw)
    return dict(style=style,meta=meta,payload=fs.get_file('mod/sf3_module.bin'),
        cave_hex=raw[o+CAVE-b:o+CAVE-b+CAVE_SIZE].hex(),standalone_rom_sha256=hashlib.sha256(raw).hexdigest())


def build_module(baseline,prepared,source_programs,utility_programs,authored_programs,selected_modifiers=None):
    if baseline[12:16]==b'CRRJ':
        from native_rj_module import build_bundle
        return build_bundle(baseline,prepared,source_programs,utility_programs,authored_programs,selected_modifiers)
    if hashlib.sha256(baseline).hexdigest()!=M13_BA:raise ValueError('Native bundle requires exact owned BA baseline;RJ unmapped')
    groups=dict(source=source_programs,utility=utility_programs,authored=authored_programs)
    if sum(bool(p) for p in groups.values())<2:raise ValueError('Bundle requires at least two programme styles')
    cards=[p['card_id'] for programs in groups.values() for p in programs]
    if len(cards)!=len(set(cards)):raise ValueError('One card cannot own two action styles')
    from editor_core import offsets
    staged_metadata=bytearray(prepared)
    for p in authored_programs:staged_metadata[offsets('CRBJ',p['card_id'])[1]+3]=254
    prepared=bytes(staged_metadata);origin=ARENA_HI-RESERVE
    b,_,o=overlay8(prepared);pos=lambda address:o+address-b
    arm9,_,arm_base,_=struct.unpack_from('<4I',prepared,0x20)
    if struct.unpack_from('<I',prepared,arm9+ARENA_HI_LITERAL-arm_base)[0]!=ARENA_HI:raise ValueError('Bundle arena already occupied')
    if prepared[pos(CAVE):pos(CAVE)+CAVE_SIZE]!=bytes(CAVE_SIZE) or prepared[pos(OV8_CTOR_SLOT):pos(OV8_CTOR_SLOT)+4]!=bytes(4):raise ValueError('Bundle loader/constructor already occupied')
    for address,value in [(CACHE_R3_PRESERVE_ADDRESS,CACHE_R3_PRESERVE_BYTES),(CACHE_I_ADDRESS,CACHE_I_BYTES)]:
        if prepared[arm9+address-arm_base:arm9+address-arm_base+len(value)]!=value:raise ValueError('Bundle cache ABI changed')
    sections=[];payload=bytearray();symbols={};all_names={};hooks=[];regions=[];initializers=[]
    for style in STYLES:
        if not groups[style]:continue
        offset=align_page(len(payload));remaining=RESERVE-offset
        if remaining<0x1000:raise ValueError('No page remains for '+style+' programmes')
        child=_build_child(baseline,prepared,style,groups[style],remaining);meta=child.pop('meta');part=child.pop('payload')
        assert meta['ram_address']==origin+offset
        payload.extend(bytes(offset-len(payload)));payload.extend(part)
        if len(payload)>RESERVE:raise ValueError('Child exceeds shared reservation')
        sections.append(dict(**child,offset=offset,bytes=len(part),meta=meta))
        for name,address in meta['symbols'].items():
            symbols[style+'__'+name]=address;all_names.setdefault(name,[]).append(address)
        for h in meta['hooks']:hooks.append(dict(h,symbol=style+'__'+h['symbol']))
        for r in meta.get('mutable_regions',[]):regions.append(dict(r,symbol=style+'__'+r['symbol'],offset=offset+r['offset']))
        initializers.append(offset+meta['symbols']['module_init_count']-meta['ram_address'])
    hooks=compose_creator_hook(hooks)
    if len({h['address'] for h in hooks})!=len(hooks):raise ValueError('Overlapping parent native hooks require an explicit dispatcher')
    # Canonical names remain available when unique, while colliding names are
    # always addressable through their style prefix.
    symbols.update({name:values[0] for name,values in all_names.items() if len(values)==1})
    selected=[];modifier_code=''
    if selected_modifiers:
        from native_selected_modifier import validate_programs,function_source,HOOKS
        selected=validate_programs(selected_modifiers);modifier_code=function_source(selected);hooks.extend(deepcopy(HOOKS))
        bb,_,bo=overlay8(baseline)
        if prepared[pos(0x021302cc):pos(0x02130478)]!=baseline[bo+0x021302cc-bb:bo+0x02130478-bb]:raise ValueError('Selected builder ABI changed')
    if len({h['address'] for h in hooks})!=len(hooks):raise ValueError('Overlapping selection/parent hooks')
    offset=(len(payload)+3)&~3;payload.extend(bytes(offset-len(payload)))
    ctors=[s['meta']['symbols']['module_ctor']|1 for s in sections]
    extension_source='''.syntax unified
.cpu arm9e
.thumb
.section .text,"ax",%progbits
.global bundle_header,bundle_ctor_table
bundle_header:
.ascii "SF3M"
.word 1,0,0,0
'''+creator_dispatch_source(hooks,symbols)+modifier_code+installer_source(len(hooks)).replace('source_install','bundle_install')+'''.align 2
bundle_ctor_table:
'''+''.join(f'.word {address}\n' for address in ctors)
    extension,ext_symbols=compile_source(extension_source,origin+offset)
    if set(ext_symbols)&set(symbols):raise ValueError('Bundle extension symbol collision')
    symbols.update(ext_symbols);payload.extend(extension)
    if len(payload)>RESERVE:raise ValueError('Bundle programmes exceed32K reserved allocation')
    symbols['module_ctor']=sections[0]['meta']['symbols']['module_ctor']
    symbols['module_init_count']=origin+initializers[0];symbols['module_ctor_table']=symbols['bundle_ctor_table']
    tag=int.from_bytes(hashlib.sha256(payload+json.dumps(selected,sort_keys=True).encode()).digest()[:4],'little')
    struct.pack_into('<II',payload,offset+12,symbols['bundle_install_hooks']|1,tag)
    payload=bytes(fill_table(payload,origin,{**symbols,'source_install_table':symbols['bundle_install_table']},hooks,hook_bytes))
    for section in sections:
        assert hashlib.sha256(payload[section['offset']:section['offset']+section['bytes']]).hexdigest()==section['meta']['payload_sha256']
    loader,_=compile_source(bootstrap_source(158,origin+offset,symbols['bundle_install_hooks'],tag),CAVE)
    if len(loader)>CAVE_SIZE:raise ValueError('Bundle bootstrap exceeds cave')
    staged=bytearray(prepared);staged[pos(CAVE):pos(CAVE)+CAVE_SIZE]=loader+bytes(CAVE_SIZE-len(loader))
    struct.pack_into('<I',staged,pos(OV8_CTOR_SLOT),CAVE|1);struct.pack_into('<I',staged,arm9+ARENA_HI_LITERAL-arm_base,origin)
    for h in hooks:
        if prepared[pos(h['address']):pos(h['address'])+4]!=hook_bytes(h,h['original']):raise ValueError('Bundle native hook signature changed')
    meta=dict(schema='sf3-native-module-v1',mode=MODE,module_id=158,ram_address=origin,reserve_bytes=RESERVE,
        payload_bytes=len(payload),payload_sha256=hashlib.sha256(payload).hexdigest(),loader_bytes=len(loader),loader_sha256=hashlib.sha256(loader).hexdigest(),
        symbols=symbols,programs=[],programme_groups=deepcopy(groups),selected_modifiers=selected,sections=sections,hooks=hooks,
        hook_installation='deferred_preflighted_native',config_tag=tag,extension_offset=offset,mutable_regions=regions,
        constructor_count=len(ctors),init_count_offsets=initializers)
    raw,fid=append_reserved_image(prepared,staged,payload,meta,symbols,158,origin,ctor_count=len(ctors))
    inspect_module(raw,NDS(raw),meta)
    return raw,dict(status='EXPERIMENTAL_SHARED_NATIVE_MODULE_BUNDLE',mode=MODE,module_id=158,file_id=fid,
        ram_address=hex(origin),reserve_bytes=RESERVE,payload_bytes=len(payload),payload_sha256=meta['payload_sha256'],loader_bytes=len(loader),
        module_symbols={k:hex(v) for k,v in symbols.items()},programs=[],programme_groups=groups,selected_modifiers=selected,
        constructor_count=len(ctors),init_count_offsets=initializers,mutable_regions=regions,config_tag=tag,
        hooks=[dict(address=hex(h['address']),original=hex(h['original']),symbol=h['symbol'],**({'encoding':h['encoding']} if 'encoding' in h else {})) for h in hooks],
        hook_installation=meta['hook_installation'],child_payloads_preserved=True,
        sections=[dict(style=s['style'],offset=s['offset'],bytes=s['bytes'],payload_sha256=s['meta']['payload_sha256'],
            standalone_rom_sha256=s['standalone_rom_sha256']) for s in sections],native_gameplay_accepted=False,new_ROM_files=0,new_state_files=0)


def inspect_module(raw,fs,meta):
    assert meta['mode']==MODE and meta['reserve_bytes']==RESERVE and meta['module_id']==158
    payload=fs.get_file('mod/sf3_module.bin');origin=meta['ram_address'];symbols=meta['symbols'];sections=meta['sections']
    assert len(payload)==meta['payload_bytes']<=RESERVE and hashlib.sha256(payload).hexdigest()==meta['payload_sha256']
    styles=[s['style'] for s in sections];assert 2<=len(styles)<=3 and len(set(styles))==len(styles) and all(s in STYLES for s in styles)
    assert meta['constructor_count']==len(sections)
    b,_,o=overlay8(raw);pos=lambda address:o+address-b
    arm9,_,arm_base,_=struct.unpack_from('<4I',raw,0x20);arena_pos=arm9+ARENA_HI_LITERAL-arm_base
    assert struct.unpack_from('<I',raw,arena_pos)[0]==origin==ARENA_HI-RESERVE
    assert struct.unpack_from('<I',raw,pos(OV8_CTOR_SLOT))[0]==CAVE|1
    assert hashlib.sha256(raw[pos(CAVE):pos(CAVE)+meta['loader_bytes']]).hexdigest()==meta['loader_sha256']
    offset=meta['extension_offset'];assert symbols['bundle_header']==origin+offset and payload[offset:offset+8]==b'SF3M\x01\0\0\0'
    assert struct.unpack_from('<II',payload,offset+12)==(symbols['bundle_install_hooks']|1,meta['config_tag'])
    assert len({h['address'] for h in meta['hooks']})==len(meta['hooks'])
    for i,h in enumerate(meta['hooks']):
        assert raw[pos(h['address']):pos(h['address'])+4]==hook_bytes(h,h['original'])
        assert struct.unpack_from('<III',payload,symbols['bundle_install_table']-origin+12*i)==(
            h['address'],int.from_bytes(hook_bytes(h,h['original']),'little'),int.from_bytes(hook_bytes(h,symbols[h['symbol']]),'little'))
    table,size=struct.unpack_from('<II',raw,0x50);assert size==159*32
    assert struct.unpack_from('<8I',raw,table+158*32)==(158,origin,len(payload),0,symbols['module_ctor_table'],
        symbols['module_ctor_table']+4*len(sections),fs.files['mod/sf3_module.bin'],0)
    expected_hooks=[];expected_regions=[];expected_init=[];cursor=0
    for i,section in enumerate(sections):
        child=section['meta'];style=section['style'];lo=section['offset'];hi=lo+section['bytes']
        assert lo==align_page(cursor) and cursor<=lo<hi<=offset and payload[cursor:lo]==bytes(lo-cursor)
        assert child['ram_address']==origin+lo and child['reserve_bytes']==RESERVE-lo
        part=payload[lo:hi];assert len(part)==child['payload_bytes'] and hashlib.sha256(part).hexdigest()==child['payload_sha256']
        assert child['programs']==meta['programme_groups'][style]
        assert all(symbols[style+'__'+k]==v for k,v in child['symbols'].items())
        assert struct.unpack_from('<I',payload,symbols['bundle_ctor_table']-origin+4*i)[0]==child['symbols']['module_ctor']|1
        expected_init.append(lo+child['symbols']['module_init_count']-child['ram_address'])
        expected_hooks.extend(dict(h,symbol=style+'__'+h['symbol']) for h in child['hooks'])
        for r in child.get('mutable_regions',[]):
            assert 0<=r['offset']<r['offset']+r['bytes']<=len(part)
            expected_regions.append(dict(r,symbol=style+'__'+r['symbol'],offset=lo+r['offset']))
        staged=bytearray(raw);cave=bytes.fromhex(section['cave_hex']);assert len(cave)==CAVE_SIZE
        staged[pos(CAVE):pos(CAVE)+CAVE_SIZE]=cave;struct.pack_into('<I',staged,arena_pos,child['ram_address'])
        for h in child['hooks']:
            target=h['original'] if child.get('hook_installation')=='deferred_preflighted_native' else child['symbols'][h['symbol']]
            staged[pos(h['address']):pos(h['address'])+4]=hook_bytes(h,target)
        struct.pack_into('<8I',staged,table+158*32,158,child['ram_address'],len(part),0,
            child['symbols']['module_ctor_table'],child['symbols']['module_ctor_table']+4,fs.files['mod/sf3_module.bin'],0)
        class ChildFS:
            files=fs.files
            def get_file(self,name):return part if name=='mod/sf3_module.bin' else fs.get_file(name)
        if style=='source':
            from native_source_program import inspect_source_module as check
        elif style=='utility':
            from native_utility_program import inspect_module as check
        else:
            from native_authored_action import inspect_module as check
        check(bytes(staged),ChildFS(),child);cursor=hi
    if meta['selected_modifiers']:
        from native_selected_modifier import validate_programs,HOOKS
        assert validate_programs(meta['selected_modifiers'])==meta['selected_modifiers'];expected_hooks.extend(HOOKS)
    assert meta['hooks']==compose_creator_hook(expected_hooks) and meta['mutable_regions']==expected_regions and meta['init_count_offsets']==expected_init
    return meta
