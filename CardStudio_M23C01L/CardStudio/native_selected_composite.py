"""Compose selected modifiers with an existing native module without relocation.

The parent payload remains byte-identical at its verified addresses. An appended
header and shared deferred installer cover both parent and modifier hooks. Old
direct hooks are restored in ROM, so failed FS loading leaves native code intact.
"""
from copy import deepcopy
import hashlib,json,struct
from legacy.nds import NDS
from native_composite import M13_BA,CAVE,CAVE_SIZE,overlay8
from native_module import compile_source,inspect_module as inspect_parent,OV8_CTOR_SLOT,ARENA_HI,ARENA_HI_LITERAL
from native_selected_modifier import validate_programs,function_source,HOOKS
from native_source_program import hook_bytes,CACHE_R3_PRESERVE_ADDRESS,CACHE_R3_PRESERVE_BYTES,CACHE_I_ADDRESS,CACHE_I_BYTES
from native_source_installer import installer_source,fill_table,bootstrap_source

MODE='m23_selected_modifier_composite'
PARENTS={'m23_source_programs','m23_utility_programs','m23_authored_action_programs'}


def build_module(baseline,parent_raw,programs):
    if hashlib.sha256(baseline).hexdigest()!=M13_BA:raise ValueError('Exact owned BA baseline required;RJ unmapped')
    programs=validate_programs(programs);parent=inspect_parent(parent_raw)
    if not parent or parent['mode'] not in PARENTS:raise ValueError('Existing source,utility orauthored module required')
    fs=NDS(parent_raw);old_payload=fs.get_file('mod/sf3_module.bin');origin=parent['ram_address'];reserve=parent['reserve_bytes']
    b,_,o=overlay8(parent_raw);pos=lambda a:o+a-b
    bb,_,bo=overlay8(baseline)
    if parent_raw[pos(0x021302cc):pos(0x02130478)]!=baseline[bo+0x021302cc-bb:bo+0x02130478-bb]:raise ValueError('Selected builder ABI changed')
    arm9,_,arm_base,_=struct.unpack_from('<4I',parent_raw,0x20)
    for address,value in [(CACHE_R3_PRESERVE_ADDRESS,CACHE_R3_PRESERVE_BYTES),(CACHE_I_ADDRESS,CACHE_I_BYTES)]:
        if parent_raw[arm9+address-arm_base:arm9+address-arm_base+len(value)]!=value:raise ValueError('Native cache ABI changed')
    hooks=deepcopy(parent['hooks'])+deepcopy(HOOKS)
    if len({h['address'] for h in hooks})!=len(hooks):raise ValueError('Overlapping selected/parent hooks')
    offset=(len(old_payload)+3)&~3;extension_origin=origin+offset
    extension_source='''.syntax unified
.cpu arm9e
.thumb
.section .text,"ax",%progbits
.global selected_modifier_extension_header
selected_modifier_extension_header:
.ascii "SF3M"
.word 1,0,0,0
'''+function_source(programs)+installer_source(len(hooks)).replace('source_install','selected_modifier_install')
    extension,ext_symbols=compile_source(extension_source,extension_origin)
    if offset+len(extension)>reserve:raise ValueError('Selected modifiers exceed parent module reservation')
    if set(ext_symbols)&set(parent['symbols']):raise ValueError('Composite native symbol collision')
    symbols={**parent['symbols'],**ext_symbols}
    payload=bytearray(old_payload+bytes(offset-len(old_payload))+extension)
    tag=int.from_bytes(hashlib.sha256(old_payload+extension_source.encode()+json.dumps(programs,sort_keys=True).encode()).digest()[:4],'little')
    installer=symbols['selected_modifier_install_hooks']
    struct.pack_into('<II',payload,offset+12,installer|1,tag)
    fill_symbols={**symbols,'source_install_table':symbols['selected_modifier_install_table']}
    payload=bytes(fill_table(payload,origin,fill_symbols,hooks,hook_bytes))
    assert payload[:len(old_payload)]==old_payload
    loader,_=compile_source(bootstrap_source(parent['module_id'],extension_origin,installer,tag),CAVE)
    if len(loader)>CAVE_SIZE:raise ValueError('Composite loader exceeds cave')
    staged=bytearray(parent_raw);old_cave=bytes(staged[pos(CAVE):pos(CAVE)+CAVE_SIZE])
    staged[pos(CAVE):pos(CAVE)+CAVE_SIZE]=loader+bytes(CAVE_SIZE-len(loader))
    for h in hooks:staged[pos(h['address']):pos(h['address'])+4]=hook_bytes(h,h['original'])
    table,length=struct.unpack_from('<II',staged,0x50)
    struct.pack_into('<I',staged,table+parent['module_id']*32+8,len(payload))
    meta=dict(schema='sf3-native-module-v1',mode=MODE,module_id=parent['module_id'],ram_address=origin,reserve_bytes=reserve,
        payload_bytes=len(payload),payload_sha256=hashlib.sha256(payload).hexdigest(),loader_bytes=len(loader),loader_sha256=hashlib.sha256(loader).hexdigest(),
        symbols=symbols,programs=deepcopy(parent['programs']),selected_modifiers=programs,hooks=hooks,hook_installation='deferred_preflighted_native',
        config_tag=tag,extension_offset=offset,extension_source_sha256=hashlib.sha256(extension_source.encode()).hexdigest(),
        parent_module=deepcopy(parent),parent_cave_hex=old_cave.hex(),parent_ROM_sha256=hashlib.sha256(parent_raw).hexdigest(),
        mutable_regions=deepcopy(parent.get('mutable_regions',[])))
    raw=NDS(bytes(staged)).build(replacements={'mod/sf3_module.bin':payload,'mod/sf3_module.json':(json.dumps(meta,sort_keys=True)+'\n').encode()})
    inspect_module(raw,NDS(raw),meta)
    return raw,dict(status='PRIVATE_SELECTED_MODIFIER_COMPOSITE_PROTOTYPE',mode=MODE,module_id=meta['module_id'],ram_address=hex(origin),reserve_bytes=reserve,
        payload_bytes=len(payload),payload_sha256=meta['payload_sha256'],loader_bytes=len(loader),config_tag=tag,programs=meta['programs'],selected_modifiers=programs,
        module_symbols={k:hex(v) for k,v in symbols.items()},hooks=[dict(address=hex(h['address']),original=hex(h['original']),symbol=h['symbol'],
            **({'encoding':h['encoding']} if 'encoding' in h else {})) for h in hooks],mutable_regions=meta['mutable_regions'],
        hook_installation=meta['hook_installation'],parent_mode=parent['mode'],parent_payload_bytes=len(old_payload),parent_payload_sha256=parent['payload_sha256'],
        parent_ROM_sha256=meta['parent_ROM_sha256'],parent_payload_byte_exact=True,extension_offset=offset,publicly_registered=False,
        new_ROM_files=0,new_state_files=0,native_gameplay_accepted=False)


def inspect_module(raw,fs,meta):
    assert meta['mode']==MODE and validate_programs(meta['selected_modifiers'])==meta['selected_modifiers']
    parent=meta['parent_module'];assert parent['mode'] in PARENTS
    assert meta['programs']==parent['programs'] and meta['mutable_regions']==parent.get('mutable_regions',[])
    payload=fs.get_file('mod/sf3_module.bin');origin=meta['ram_address'];symbols=meta['symbols'];offset=meta['extension_offset']
    assert len(payload)==meta['payload_bytes']<=meta['reserve_bytes'] and hashlib.sha256(payload).hexdigest()==meta['payload_sha256']
    assert hashlib.sha256(payload[:parent['payload_bytes']]).hexdigest()==parent['payload_sha256']
    assert offset==(parent['payload_bytes']+3)&~3 and payload[parent['payload_bytes']:offset]==bytes(offset-parent['payload_bytes'])
    assert symbols['selected_modifier_extension_header']==origin+offset
    assert payload[offset:offset+8]==b'SF3M\x01\0\0\0'
    assert struct.unpack_from('<II',payload,offset+12)==(symbols['selected_modifier_install_hooks']|1,meta['config_tag'])
    assert all(symbols[k]==v for k,v in parent['symbols'].items())
    assert meta['hooks']==parent['hooks']+HOOKS and meta['hook_installation']=='deferred_preflighted_native'
    b,_,o=overlay8(raw);pos=lambda a:o+a-b
    for i,h in enumerate(meta['hooks']):
        assert raw[pos(h['address']):pos(h['address'])+4]==hook_bytes(h,h['original'])
        assert struct.unpack_from('<III',payload,symbols['selected_modifier_install_table']-origin+12*i)==(
            h['address'],int.from_bytes(hook_bytes(h,h['original']),'little'),int.from_bytes(hook_bytes(h,symbols[h['symbol']]),'little'))
    assert hashlib.sha256(raw[pos(CAVE):pos(CAVE)+meta['loader_bytes']]).hexdigest()==meta['loader_sha256']
    assert struct.unpack_from('<I',raw,pos(OV8_CTOR_SLOT))[0]==CAVE|1
    arm9,_,arm_base,_=struct.unpack_from('<4I',raw,0x20)
    assert struct.unpack_from('<I',raw,arm9+ARENA_HI_LITERAL-arm_base)[0]==origin==ARENA_HI-meta['reserve_bytes']
    table,length=struct.unpack_from('<II',raw,0x50);assert (meta['module_id']+1)*32<=length
    assert struct.unpack_from('<8I',raw,table+meta['module_id']*32)==(meta['module_id'],origin,len(payload),0,
        symbols['module_ctor_table'],symbols['module_ctor_table']+4,fs.files['mod/sf3_module.bin'],0)
    # Delegate the parent's semantic/geometry checks using its byte-identical
    # payload and original hook/loader view; no ROM file or FS rebuild is needed.
    staged=bytearray(raw);cave=bytes.fromhex(meta['parent_cave_hex']);assert len(cave)==CAVE_SIZE
    staged[pos(CAVE):pos(CAVE)+CAVE_SIZE]=cave
    for h in parent['hooks']:
        target=h['original'] if parent.get('hook_installation')=='deferred_preflighted_native' else parent['symbols'][h['symbol']]
        staged[pos(h['address']):pos(h['address'])+4]=hook_bytes(h,target)
    struct.pack_into('<I',staged,table+meta['module_id']*32+8,parent['payload_bytes'])
    class ParentFS:
        files=fs.files
        def get_file(self,name):
            return payload[:parent['payload_bytes']] if name=='mod/sf3_module.bin' else fs.get_file(name)
    if parent['mode']=='m23_source_programs':
        from native_source_program import inspect_source_module as check
    elif parent['mode']=='m23_utility_programs':
        from native_utility_program import inspect_module as check
    else:
        from native_authored_action import inspect_module as check
    check(bytes(staged),ParentFS(),parent)
    return meta
