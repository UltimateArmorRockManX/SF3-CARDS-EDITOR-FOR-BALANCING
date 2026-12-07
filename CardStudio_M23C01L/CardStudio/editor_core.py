"""SF3 Card Studio core: validated native adapters compile; other drafts remain notes.

Expects the owner to supply an existing Japanese Rev.01 M13 diagnostic ROM.
This module edits verified metadata; IDs 398 and 400–406 are experimental.
"""
from __future__ import annotations
import base64
import hashlib
import json
from pathlib import Path
import struct
import sys
from typing import Any
from card_names import english_name
from card_types import decode_type,validate_type_fields,apply_type_fields,apply_attribute_fields
sys.path.insert(0, str(Path(__file__).resolve().parent / 'legacy'))
from nds import NDS
from sfarc import SFArc
from sf3text import ScriptCodec, raw_entry, msg_records, decrypt_msg, get_script, rewrite_msg
from sf3cards import CardArchive, decode_indexed_png
from sf3cardmeta import CardVisualStats, CardEffectCandidate
from bps import create_patch, apply_patch
from native_composite import validate_config as validate_native_config, apply_native
from action_pipeline import verify_project_binding
from native_per_hit import project_spec as per_hit_spec, apply_native_per_hit, EFFECT_FIELDS, FLAG_FIELDS, FLINCH_SEMANTICS, KNOCKBACK_SEMANTICS, GUARD_REMOVAL_FIELDS, GUARD_REMOVAL_SEMANTICS, effect_minimum

ORIGINAL_SHA256={
    'CRBJ':'64ff3011d41dbcb56990f355254fe765c5088daf2915f695e31420114356743a',
    'CRRJ':'eaa53a29170a6740ac2f9476321149ccf95f0bc54835fdb51ca66cf5165aca1b'
}
M13_SHA256={
    'CRBJ':'e9864e4c90646afb5a94678d275494c5c127cc43a2e35374bde8b2642281b11c',
    'CRRJ':'7a439d8f56de48584469df64364babcc921d5eabaf9dd64c82f08a93c4620d05'
}
# Verified with owner-supplied M13 and M4 record layouts (records indexed from card 1).
TABLES={
    'CRBJ':{'visual_399':0xD0204,'effect_399':0xD1124},
    'CRRJ':{'visual_399':0xD021C,'effect_399':0xD113C},
}
NAME_PATH='datbin/jpn/mess_static.bin'
DESC_PATH='datbin/jpn/mess_sub.bin'
NAME_GROUP=15
DESC_GROUP=1
MAX_CARD_TEXT=406
ACTIVE_CARD_IDS=set(range(1,398))|{399}
EXPERIMENTAL_CARD_IDS={398}|set(range(400,407))
# ID398 contains a native Blank Card descriptor (not zero); allow modifying
# its existing row, NEVER overwrite as a zero free slot. Other experimental
# IDs 400..406 have zero metadata rows in the verified M13 ROMs.



class UnsafeROM(ValueError): pass

def sha(data):return hashlib.sha256(data).hexdigest()

def codec():
    d=Path(__file__).resolve().parent/'legacy'
    return ScriptCodec(d/'mmsf3.ini',d/'rnr3-utf8.tbl')

def verify_rom(data:bytes,*,permit_generated=False,manifest:dict|None=None)->str:
    from rom_layout import LayoutROM
    if isinstance(data,LayoutROM):return data.layout_code
    rom=NDS(data)
    code=rom.game_code
    if sha(data)==M13_SHA256[code]:return code
    if permit_generated and manifest and manifest.get('output_sha256')==sha(data) and manifest.get('base_m13_sha256')==M13_SHA256[code]:
        return code
    raise UnsafeROM('ROM không khớp M13 BA/RJ đã kiểm chứng. Không ghi ROM lạ; nạp đúng ROM M13.')

def prepare_rom(data:bytes)->tuple[bytes,str,str]:
    """Accept exact owner original or exact M13 JP Rev.01; return verified M13 base.

    No heuristic patching of unknown revisions, so gameplay-critical offsets stay safe.
    """
    from rom_layout import LayoutROM
    if isinstance(data,LayoutROM):return data,data.layout_code,'recognized_layout'
    rom=NDS(data)
    code=rom.game_code
    digest=sha(data)
    if digest==M13_SHA256[code]:
        return data, code, 'm13'
    if digest==ORIGINAL_SHA256[code]:
        prefix='BA' if code=='CRBJ' else 'RJ'
        patch=(Path(__file__).resolve().parent/'patches'/f'{prefix}_JP_Rev01_ORIGINAL_TO_M13.bps').read_bytes()
        built=apply_patch(data,patch)
        if sha(built)!=M13_SHA256[code]:
            raise UnsafeROM('Bản vá khởi tạo gốc → M13 không khớp hash đích')
        return built, code, 'original'
    raise UnsafeROM('Chỉ nhận ROM Nhật Rev.01 gốc hoặc M13 đã xác minh (BA/RJ); ROM không rõ nguồn bị từ chối.')

def offsets(code,id):
    if id not in ACTIVE_CARD_IDS|EXPERIMENTAL_CARD_IDS:raise ValueError('Chỉ hỗ trợ ID1..397, 399 và thử nghiệm 398, 400..406')
    t=TABLES[code];return t['visual_399']+(id-399)*16,t['effect_399']+(id-399)*8

def decode_text(c,raw):
    out=[]
    for x in c.tokenize(raw):
        if x['kind']=='text':out.append(x['value'])
        elif x['kind']=='symbol':out.append(x['value'])
        elif x['kind']=='command' and x['name']=='end':pass
        elif x['kind']=='command':out.append(f"[{x['name']}]")
        else:out.append(f"[0x{x['hex']}]")
    return ''.join(out).strip()

def read_group(data,path,group):
    arc=SFArc(NDS(data).get_file(path))
    raw=raw_entry(arc.entries[group])
    dec=decrypt_msg(raw)
    return arc,raw,dec,len(msg_records(dec))

def read_card(data:bytes,id:int)->dict:
    code=verify_rom(data)
    if not 1<=id<=MAX_CARD_TEXT:raise ValueError('Chỉ hỗ trợ xem ID 1..406 trong bảng tên')
    c=codec()
    _,_,name_dec,name_count=read_group(data,NAME_PATH,NAME_GROUP)
    _,_,desc_dec,desc_count=read_group(data,DESC_PATH,DESC_GROUP)
    if name_count!=407 or desc_count!=409:raise ValueError('MSG layout không phù hợp')
    detail={'id':id,'english_name':english_name(id),'game':code,'editable':id in ACTIVE_CARD_IDS|EXPERIMENTAL_CARD_IDS,
            'experimental':id in EXPERIMENTAL_CARD_IDS,
            'name':decode_text(c,get_script(name_dec,id)),
            'description':decode_text(c,get_script(desc_dec,id)),
            'effect_donor':id if id<=397 else 1,
            'damage':0,'element_candidate':None,'raw_effect_hex':'',
            'image_resource':None,'palette_resource':None}
    if id in ACTIVE_CARD_IDS|EXPERIMENTAL_CARD_IDS:
        a,b=offsets(code,id)
        v=CardVisualStats.parse(data[a:a+16])
        e=CardEffectCandidate.parse(data[b:b+8])
        detail.update(damage=v.base_damage,element_candidate=v.primary_element,
                      raw_effect_hex=e.raw.hex(),image_resource=v.image_index,
                      palette_resource=v.palette_index, flags_hex=f'{v.flags:04X}')
        detail.update(decode_type(data[a]))
    return detail

def empty_project():return {'schema':'sf3-card-studio-m19','cards':{},'experimental_extended':False,
    'notes':'Chương trình nâng cao chỉ ghi ROM qua backend đã đăng ký; bản thiết kế khác chỉ lưu project.'}

def validate_project(project):
    from fixed_localization import validate_mode
    validate_mode(project)
    if project.get('schema')!='sf3-card-studio-m19':raise ValueError('Sai định dạng project')
    if not isinstance(project.get('cards'),dict):raise ValueError('cards phải là object')
    if not isinstance(project.get('experimental_extended',False),bool):raise ValueError('experimental_extended phải là boolean')
    if type(project.get('empty_custom_slot',False)) is not bool:raise ValueError('empty_custom_slot phải là boolean')
    verify_project_binding(project)
    per_hit_spec(project)
    from native_source_program import project_spec as source_program_spec
    source_program_spec(project)
    from native_utility_program import project_spec as utility_program_spec
    utility_program_spec(project)
    from native_authored_action import project_spec as authored_action_spec
    authored_action_spec(project)
    from native_selected_modifier import project_spec as selected_modifier_spec
    selected_modifier_spec(project)
    native=project.get('native_composite')
    if native is not None:
        validate_native_config(native)
        if not project.get('cards',{}).get('399') or project['cards']['399'].get('effect_donor')!=246:
            raise ValueError('Composite experimental bắt buộc ID399 effect_donor=246 (Vulcan Seed)')
        # ID399's dedicated artwork resource 623/624 is independent of stage-1 donor.
        # An optional indexed PNG may still be imported by the existing verified importer.
    for key,p in project['cards'].items():
        i=int(key)
        if str(i)!=key or i not in ACTIVE_CARD_IDS|EXPERIMENTAL_CARD_IDS:raise ValueError('ID chưa được phép ghi ROM: '+key)
        if i in EXPERIMENTAL_CARD_IDS and not project.get('experimental_extended',False):
            raise ValueError('ID398 và 400..406 yêu cầu bật chế độ thử nghiệm trước khi ghi ROM')
        if not isinstance(p,dict):raise ValueError('Card entry phải là object')
        validate_type_fields(p)
        if 'damage' in p and (not isinstance(p['damage'],int) or isinstance(p['damage'],bool) or not 0<=p['damage']<=65535):raise ValueError('Damage ngoài u16')
        for f in ('name','description'):
            if f in p and not isinstance(p[f],str):raise ValueError(f+' phải là chuỗi')
        if 'name' in p and not 1<=len(p['name'])<=16:raise ValueError('Name phải dài 1..16 ký tự')
        if 'description' in p:
            desc=p['description']
            if len(desc)>80 or desc.count('\n')>2 or any(len(x)>24 for x in desc.splitlines()):
                raise ValueError('Description giới hạn 3 dòng x 24 ký tự, tổng 80 ký tự (tạm bảo thủ)')
        if p.get('effect_donor') is not None and (not isinstance(p['effect_donor'],int) or not 1<=p['effect_donor']<=397):
            raise ValueError('Effect template chỉ nhận ID1..397')
        if p.get('art_png_b64') and i!=399:raise ValueError('Chỉ ID399 có art/palette riêng đã xác minh')
        if p.get('art_png_b64'):
            png=base64.b64decode(p['art_png_b64'],validate=True)
            decode_indexed_png(png)
        if i in EXPERIMENTAL_CARD_IDS and p.get('effect_donor') is None:
            raise ValueError('ID thử nghiệm phải có effect_donor từ 1..397')
        # Explicit native programs are validated above; other advanced sketches
        # are retained as project-only data.
        if 'advanced' in p and not isinstance(p['advanced'],dict):raise ValueError('Advanced phải là object')

# Eight validated ARM9 upper bounds and three distinct folder gates in M13.
# Preserve the ninth exclusion-range START literal (398); do not widen it.
_ARM9_ID_BOUNDS=(0x22418,0x2245C,0x224CC,0x22504,0x22584,0x225D8,0x2266C,0x227C0)
_ARM9_FOLDER_RJ=(0x2C8E4,0x2C8E8,0x2CA50)

def _activate_extended_ids(original:bytes,out:bytearray,code:str):
    arm9=struct.unpack_from('<I',original,0x20)[0]
    for i in range(400,407):
        a,b=offsets(code,i)
        if original[a:a+16]!=bytes(16) or original[b:b+8]!=bytes(8):
            raise ValueError(f'ID{i} không còn là vùng zero dự kiến; không ghi đè')
    if struct.unpack_from('<I',original,arm9+0x228CC)[0]!=398:
        raise ValueError('Exclusion guard changed; abort')
    folder=_ARM9_FOLDER_RJ if code=='CRRJ' else tuple(v-0x18 for v in _ARM9_FOLDER_RJ)
    for off in _ARM9_ID_BOUNDS+folder:
        if struct.unpack_from('<I',original,arm9+off)[0]!=399:
            raise ValueError(f'ID bound unexpectedly changed at ARM9+0x{off:X}')
        struct.pack_into('<I',out,arm9+off,406)

def patch_rom(data:bytes, project:dict)->tuple[bytes,dict]:
    code=verify_rom(data)
    validate_project(project)
    # Authoring is NOT equivalent to native support. Never write a card that
    # pretends to execute the unsupported action plan. Saving the project JSON
    # remains permitted so research specs are not lost.
    if project.get('action_plan') is not None:
        from action_pipeline import compile_plan
        native_config, plan_capability=compile_plan(project['action_plan'])
        if native_config is None:
            raise ValueError('Action Plan chỉ được lưu project, CHƯA thể ghi ROM: '+
                             '; '.join(plan_capability['reasons']))
    cards=project['cards']
    from fixed_localization import validate_mode,apply_fixed_text
    localized=validate_mode(project)
    if not cards and not localized:raise ValueError('Chưa có card nào trong project')
    c=codec()
    out=bytearray(data)
    extension_ids=EXPERIMENTAL_CARD_IDS.intersection(map(int,cards.keys()))
    if extension_ids - {398}:
        _activate_extended_ids(data,out,code)
    audit=[]
    native_cfg=project.get('native_composite')
    changes_name={};changes_desc={}
    if cards and project.get('empty_custom_slot') and '399' not in cards:
        a,b=offsets(code,399)
        out[a:a+16]=bytes(16);out[b:b+8]=bytes(8)
        changes_name[399]=b'\x00\x00';changes_desc[399]=b'\x00\x00'
        audit.append(dict(id=399,fields=['clear_uncreated_custom_slot'],original_visual=data[a:a+16].hex(),original_effect=data[b:b+8].hex()))
    for key,entry in sorted(cards.items(),key=lambda kv:int(kv[0])):
        id=int(key);a,b=offsets(code,id)
        oldvisual=CardVisualStats.parse(data[a:a+16]);oldeff=bytes(data[b:b+8])
        if id in EXPERIMENTAL_CARD_IDS - {398}:
            donor_a,donor_b=offsets(code,entry['effect_donor'])
            out[a:a+16]=data[donor_a:donor_a+16]
            out[b:b+8]=data[donor_b:donor_b+8]
        row={'id':id,'fields':[],'original_visual':oldvisual.raw.hex(),'original_effect':oldeff.hex()}
        if id==399 and native_cfg:
            da,_=offsets(code,246)
            out[a:a+16]=data[da:da+16]
            # Retain ID399's dedicated art while borrowing Vulcan's battle metadata.
            # Bytes 4..7 are u16 image_index and palette_index, not effect fields.
            out[a+4:a+8]=data[a+4:a+8]
            row['fields'].extend(('native_stage1_visual_from_246', 'native_icon_palette_preserved_from_399'))
        if entry.get('effect_donor') is not None:
            # The native descriptor constructor consumes combat properties
            # from BOTH metadata tables. Copying only the eight-byte effect
            # row leaves the destination's iframe/pierce/element flags active.
            donor_a,_=offsets(code,entry['effect_donor'])
            out[a:a+4]=data[donor_a:donor_a+4]
            out[a+8:a+16]=data[donor_a+8:donor_a+16]
            row['fields'].append('donor_combat_metadata_with_destination_art_preserved')
            row['donor_combat_visual_hex']=bytes(out[a:a+16]).hex()
        if id == 398:row['EXPERIMENTAL']='existing native Blank Card row, edited in place; runtime not validated'
        elif id in EXPERIMENTAL_CARD_IDS:row['EXPERIMENTAL']='unverified runtime, full visual/effect clone'
        if 'damage' in entry:
            struct.pack_into('<H',out,a+8,entry['damage'])
            row['fields'].append('base_damage')
        if any(field in entry for field in ('card_class','white_card','element')):
            out[a]=apply_type_fields(out[a],entry)
            row['fields'].extend(field for field in ('card_class','white_card','element') if field in entry)
            row['card_type_after']=decode_type(out[a])
        if 'card_attributes' in entry:
            flags=apply_attribute_fields(int.from_bytes(out[a+2:a+4],'little'),entry)
            out[a+2:a+4]=flags.to_bytes(2,'little');row['fields'].append('card_attributes')
        if entry.get('effect_donor') is not None:
            donor=entry['effect_donor'];_,donor_offset=offsets(code,donor)
            out[b:b+8]=data[donor_offset:donor_offset+8]
            row['fields'].append(f'effect_row_from_{donor}')
        if 'name' in entry:
            changes_name[id]=c.encode_text(entry['name'])+b'\x00\x00'
            row['fields'].append('name')
        if 'description' in entry:
            changes_desc[id]=c.encode_text(entry['description'])+b'\x00\x00'
            row['fields'].append('description')
        if entry.get('art_png_b64'):
            if (oldvisual.image_index,oldvisual.palette_index)!=(623,624):
                raise ValueError('ID399 phải trỏ tới tài nguyên riêng 623/624')
            row['fields'].append('art_png_623_624')
        if entry.get('advanced',{}).get('status')=='EXPERIMENTAL_NATIVE_AUTHORED_ACTION':
            row['fields'].append('authored_action_opcode254')
            row['effect_caveat']='Own native action timeline; optional template supplies combat/art defaults only'
        if entry.get('advanced') and entry['advanced'].get('status') not in ('EXPERIMENTAL_NATIVE_VULCAN_PER_HIT','EXPERIMENTAL_NATIVE_SOURCE_PROGRAM','EXPERIMENTAL_NATIVE_UTILITY_PROGRAM','EXPERIMENTAL_NATIVE_AUTHORED_ACTION'):
            row['NOT_IN_ROM']='advanced effect/hit/secret-input definition (project only)'
        row['effect_caveat']=('Own native action timeline; optional template supplies combat/art defaults only' if entry.get('advanced',{}).get('status')=='EXPERIMENTAL_NATIVE_AUTHORED_ACTION' else
            'Combat metadata and effect row inherited; ID-specific subroutines/context still require separate validation')
        audit.append(row)
    raw=bytes(out)
    if changes_name or changes_desc:
        n=NDS(raw);replacements={}
        for path,group,changed,expected in ((NAME_PATH,NAME_GROUP,changes_name,407),(DESC_PATH,DESC_GROUP,changes_desc,409)):
            if not changed:continue
            arc=SFArc(n.get_file(path))
            oldmsg=raw_entry(arc.entries[group]); dec=decrypt_msg(oldmsg)
            if len(msg_records(dec))!=expected:raise ValueError('Unexpected card MSG count')
            # The target script should not contain commands except the terminator.
            if any(any(t['kind']=='command' and t['name']!='end' for t in c.tokenize(get_script(dec,i))) for i in changed):
                raise ValueError('Script chứa lệnh đặc biệt: không được thay thẳng')
            newmsg=rewrite_msg(oldmsg,changed)
            newdec=decrypt_msg(newmsg)
            if any(get_script(newdec,i)!=x for i,x in changed.items()):raise AssertionError('Script readback mismatch')
            if any(get_script(newdec,i)!=get_script(dec,i) for i in range(expected) if i not in changed):
                raise AssertionError('Modified unselected text script')
            replacements[path]=arc.replace_raw({group:newmsg})
        raw=n.build(replacements=replacements)
    # After a NitroFS rebuild, ARM9 payload content stays at its fixed file offset.
    for key,entry in sorted(cards.items(),key=lambda kv:int(kv[0])):
        if entry.get('art_png_b64'):
            png=base64.b64decode(entry['art_png_b64'])
            art=CardArchive(raw)
            raw,_report=art.import_png(623,624,png,update_palette=True)
            # RGB555 rounds colors; assert indexed artwork pixels identical.
            srcpixels,_=decode_indexed_png(png)
            dstpixels,_=decode_indexed_png(CardArchive(raw).export_png(623,624))
            if srcpixels!=dstpixels:raise AssertionError('Artwork changed on write')
    final=NDS(raw)
    for key,entry in cards.items():
        id=int(key);a,b=offsets(code,id)
        if 'damage' in entry and CardVisualStats.parse(raw[a:a+16]).base_damage!=entry['damage']:
            raise AssertionError('Damage readback')
        if any(field in entry for field in ('card_class','white_card','element')):
            source,_=offsets(code,entry.get('effect_donor',id))
            if raw[a]!=apply_type_fields(data[source],entry):raise AssertionError('Card class / White / element readback')
        if 'card_attributes' in entry:
            source,_=offsets(code,entry.get('effect_donor',id))
            expected=apply_attribute_fields(int.from_bytes(data[source+2:source+4],'little'),entry)
            if int.from_bytes(raw[a+2:a+4],'little')!=expected:raise AssertionError('Card attributes readback')
        if entry.get('effect_donor') is not None:
            _,d_off=offsets(code,entry['effect_donor'])
            if raw[b:b+8]!=data[d_off:d_off+8]:raise AssertionError('Effect row readback')
        for field,path,grp in (('name',NAME_PATH,NAME_GROUP),('description',DESC_PATH,DESC_GROUP)):
            if field not in entry:continue
            arc=SFArc(final.get_file(path));dec=decrypt_msg(raw_entry(arc.entries[grp]))
            if get_script(dec,id)!=c.encode_text(entry[field])+b'\x00\x00':raise AssertionError(field+' mismatch')
    plan_audit=verify_project_binding(project)
    native_audit=None
    hit_audit=None
    hit_spec=per_hit_spec(project)
    from native_source_program import project_spec as source_program_spec,build_source_module
    source_specs=source_program_spec(project)
    from rom_layout import LayoutROM
    if isinstance(data,LayoutROM) and (source_specs or hit_spec or native_cfg):
        raise ValueError('ROM này đọc và sửa được dữ liệu card. Cần nền đã xác minh cùng project để biên dịch lại chương trình native; chương trình sẵn có vẫn được giữ khi chỉ sửa dữ liệu.')
    source_audit=None
    from native_utility_program import project_spec as utility_program_spec,build_module as build_utility_module
    utility_specs=utility_program_spec(project)
    utility_audit=None
    from native_authored_action import project_spec as authored_action_spec,build_module as build_authored_module
    authored_specs=authored_action_spec(project);authored_audit=None
    from native_selected_modifier import project_spec as selected_modifier_spec
    selected_specs=selected_modifier_spec(project);selected_audit=None;bundle_audit=None
    if isinstance(data,LayoutROM) and (utility_specs or authored_specs or selected_specs):
        raise ValueError('Bố cục này cho phép sửa dữ liệu card; biên dịch chương trình native cần ROM nền và project đã xác minh.')
    if sum(bool(p) for p in [source_specs,utility_specs,authored_specs])>1 or code=='CRRJ' and selected_specs and any([source_specs,utility_specs,authored_specs]):
        from native_module_bundle import build_module as build_bundle
        raw,bundle_audit=build_bundle(data,raw,source_specs,utility_specs,authored_specs,selected_specs)
    elif authored_specs:
        raw,authored_audit=build_authored_module(data,raw,authored_specs)
    elif utility_specs:
        raw,utility_audit=build_utility_module(data,raw,utility_specs)
    elif source_specs:
        raw,source_audit=build_source_module(data,raw,source_specs)
    elif native_cfg and native_cfg['mode']=='m23c01l_allocated':
        from native_module import build_module
        hits=hit_spec[1] if hit_spec else [{} for _ in range(9)]
        raw,native_audit=build_module(data,raw,399,hits,native_cfg['stage2_damage'],position_policy=native_cfg.get('position_policy','native'),stage2_hit=native_cfg.get('stage2_hit'))
        if hit_spec:
            hit_audit={'status':'EXPERIMENTAL_ALLOCATED_NATIVE_PER_HIT','native_gameplay_accepted':False,
                'card_id':399,'projectile_count':9,'module_id':native_audit['module_id'],
                'code_address':native_audit['module_symbols']['hit__start'],
                'supported_fields':['power',*FLAG_FIELDS,'effects'],
                'flinch_semantics':FLINCH_SEMANTICS,
                'knockback_semantics':KNOCKBACK_SEMANTICS,
                'guard_removal_flags':{name:hex(mask) for name,mask in GUARD_REMOVAL_FIELDS.items()},
                'guard_removal_semantics':GUARD_REMOVAL_SEMANTICS,
                'supported_effects':{name:{'slot':slot,'parameter':field,'minimum':effect_minimum(name),'maximum':limit}
                                     for name,(slot,field,limit) in EFFECT_FIELDS.items()},
                'effect_semantics':'Per-projectile native source requests; target immunity, priority, refresh and context remain native. Null inherits; zero clears only that source request.',
                'inheritance':'Native setup first; only explicit per-projectile fields overridden',
                'pierce_side_effect':'Native bypass clears the existing timer'}
    elif native_cfg:
        raw,native_audit=apply_native(data,raw,native_cfg)
    if hit_spec and hit_audit is None:
        raw,hit_audit=apply_native_per_hit(data,raw,*hit_spec)
    if selected_specs and bundle_audit is None:
        if authored_audit or utility_audit or source_audit:
            from native_selected_composite import build_module as build_selected_module
        else:
            from native_selected_modifier import build_module as build_selected_module
        raw,selected_audit=build_selected_module(data,raw,selected_specs)
        selected_audit.pop('publicly_registered',None)
        selected_audit.update(status='EXPERIMENTAL_NATIVE_SELECTED_MODIFIERS',registry_admission_checked=False)
    raw,localization_audit=apply_fixed_text(raw,project,c)
    arm9_start=struct.unpack_from('<I',data,0x20)[0]; arm9_size=struct.unpack_from('<I',data,0x2c)[0]
    audit_record={'version':'M21','status':'EXPERIMENTAL_UNVERIFIED' if extension_ids or hit_spec or source_specs or utility_specs or authored_specs else 'ROM_BUILD_ONLY',
                 'experimental':bool(extension_ids) or bool(native_cfg) or bool(hit_spec) or bool(source_specs) or bool(utility_specs) or bool(authored_specs),'experimental_ids':sorted(extension_ids),
                 'native_source_programs':source_audit,
                 'native_per_hit':hit_audit,
                 'native_composite':native_audit,'action_plan':plan_audit,
                 'base_m13_sha256':sha(data),'output_sha256':sha(raw),'game_code':code,
                 'changed':raw!=data,'cards':audit,
                 'unsupported':['IDs >=407','native gameplay confirmation for 400..406','new custom attack handlers','hidden LLR/RRL input handlers',
                                'per-hit overrides outside registered source-family adapters','Vietnamese glyphs absent in JP font'],
                 'notes':['M23C-01I action plans are authorable; only Vulcan→Wide has sequencing backend', 'Advanced sketches are project-only except registered native per-hit/source/phase and composite programs', 'M23C-01H rearm is not native-accepted', 'Experimental IDs need native testing',
                          'No runtime playtest was performed by ROM builder']}
    if utility_audit:audit_record['native_utility_programs']=utility_audit
    if localization_audit:audit_record['fixed_text_localization']=localization_audit
    if bundle_audit:
        audit_record['native_module_bundle']=bundle_audit
        audit_record['notes'].append('Shared native allocation for source,utility andauthored card programmes;selection modifiers retain their own phase')
        if authored_specs:audit_record['unsupported']=[s for s in audit_record['unsupported'] if s!='new custom attack handlers']+['arbitrary new hitbox geometry']
    if selected_audit:
        audit_record['native_selected_modifiers']=selected_audit
        audit_record.update(status='EXPERIMENTAL_UNVERIFIED',experimental=True)
    if authored_audit:
        audit_record['native_authored_actions']=authored_audit
        audit_record['unsupported']=[s for s in audit_record['unsupported'] if s!='new custom attack handlers']+['new source/object/hitbox handlers']
        audit_record['notes'].append('Action254 timelines compile ordered native utility operations; new source objects and arbitrary hitboxes remain open')
    return raw,audit_record

def build_files(romfile:Path, projectfile:Path, output:Path,*,bps_out:Path|None=None)->dict:
    from managed_rom import load_managed
    from rom_exports import export_receipt
    original=romfile.read_bytes();base,_,_,reference=load_managed(romfile,with_baseline_path=True);src,code,kind=prepare_rom(base)
    p=json.loads(projectfile.read_text(encoding='utf-8'))
    if output.resolve()==romfile.resolve():raise ValueError('Không ghi đè ROM đầu vào qua CLI; dùng GUI Lưu đè ROM')
    out,report=patch_rom(src,p)
    report=export_receipt(report,p,reference,output)
    report['input_source_kind']=kind
    output.parent.mkdir(parents=True,exist_ok=True)
    output.write_bytes(out)
    if bps_out:
        patch=create_patch(original,out)
        if apply_patch(original,patch)!=out:raise AssertionError('BPS roundtrip')
        bps_out.write_bytes(patch)
        report['bps_sha256']=sha(patch)
    (output.parent/(output.name+'.audit.json')).write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
    return report

def effect_catalog(data:bytes)->list[dict]:
    """Browse all native template cards; fields are candidates, not effect semantics."""
    code=verify_rom(data)
    c=codec()
    _arc,_msg,dec,count=read_group(data,NAME_PATH,NAME_GROUP)
    if count!=407:raise ValueError('Unknown name table')
    result=[]
    for i in range(1,398):
        a,b=offsets(code,i)
        e=CardEffectCandidate.parse(data[b:b+8]);v=CardVisualStats.parse(data[a:a+16])
        result.append({'id':i,'name':decode_text(c,get_script(dec,i)),'english_name':english_name(i),
                       'attack_type_candidate':e.attack_type_candidate,
                       'effect_variable_candidate':e.effect_variable_candidate,
                       'power':v.base_damage,'element_candidate':v.primary_element,
                       'effect_raw_hex':e.raw.hex()})
    return result


def editable_card_catalog(data:bytes,project=None,*,experimental=False)->list[dict]:
    """Choose the edited card itself, independently of an imported effect donor."""
    code=verify_rom(data);c=codec();_,_,names,count=read_group(data,NAME_PATH,NAME_GROUP)
    if count!=407:raise ValueError('Unknown name table')
    entries=(project or {}).get('cards',{});result=[]
    for card in sorted(ACTIVE_CARD_IDS|EXPERIMENTAL_CARD_IDS):
        visual,_=offsets(code,card);stats=CardVisualStats.parse(data[visual:visual+16]);entry=entries.get(str(card),{})
        if 'effect_donor' in entry:
            source,_=offsets(code,entry['effect_donor']);stats=CardVisualStats.parse(data[source:source+16])
        trial=card in EXPERIMENTAL_CARD_IDS
        name=entry.get('name',decode_text(c,get_script(names,card))) or f'Card {card}'
        state='Đã lưu trong project' if entry else 'Thử nghiệm' if trial else 'Ô tùy biến' if card==399 else 'Card gốc'
        if trial and not experimental:state+=' · cần bật chế độ thử nghiệm'
        display=english_name(card)+(f' · {entry["name"]}' if entry.get('name') and entry['name']!=decode_text(c,get_script(names,card)) else '')
        donor_offset,_=offsets(code,entry.get('effect_donor',card))
        power=entry.get('damage',int.from_bytes(data[donor_offset+8:donor_offset+10],'little'))
        result.append(dict(id=card,name=name,english_name=english_name(card),display_name=display,power=power,state=state,experimental=trial,
            enabled=not trial or experimental,staged=bool(entry)))
        if card==399 and (project or {}).get('empty_custom_slot') and '399' not in entries:
            result[-1].update(name='',display_name='Custom Card · chưa tạo',power='',state='Chưa tạo · nhấn Tạo card ID399',enabled=False)
    return result
