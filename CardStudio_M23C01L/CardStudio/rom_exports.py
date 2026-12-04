"""Recover an exported edit against its exact known baseline, never by header.

New receipts retain the project. Legacy receipts can reconstruct metadata and
source programmes. A byte-exact rebuild is required before editing is enabled.
"""
import copy,json,os,re
from pathlib import Path
from editor_core import (M13_SHA256,ORIGINAL_SHA256,UnsafeROM,sha,prepare_rom,
    verify_rom,empty_project,validate_project,patch_rom,offsets,read_group,
    NAME_PATH,DESC_PATH,NAME_GROUP,DESC_GROUP,codec,decode_text,get_script)

def export_receipt(report,project,source,output):
    result=copy.deepcopy(report)
    result.update(cardstudio_export_schema='sf3-cardstudio-export-v1',project=copy.deepcopy(project),
        source_reference=os.path.relpath(Path(source).resolve(),Path(output).resolve().parent))
    return result

def find_baseline(path,expected,reference=None):
    path=Path(path);workspace=Path(__file__).resolve().parents[2]
    code=next((k for k,v in M13_SHA256.items() if v==expected),None)
    if code is None:raise UnsafeROM('Audit không chỉ tới nền BA/RJ đã xác minh')
    prefix='BA' if code=='CRBJ' else 'RJ'
    candidates=[]
    if reference:
        ref=Path(reference);candidates.append(ref if ref.is_absolute() else path.parent/ref)
    candidates.extend([path.parent/(prefix+'_M13.nds'),workspace/'OWNER_ASSETS'/(prefix+'_M13.nds')])
    candidates.extend(sorted(path.parent.glob('*.nds'))[:32])
    seen=set()
    for candidate in candidates:
        candidate=candidate.resolve()
        if candidate in seen or candidate==path.resolve() or not candidate.is_file():continue
        seen.add(candidate);data=candidate.read_bytes();digest=sha(data)
        if digest not in (M13_SHA256[code],ORIGINAL_SHA256[code]):continue
        prepared,_,_=prepare_rom(data)
        if sha(prepared)==expected:return data,candidate
    raise UnsafeROM('Không tìm thấy ROM nền đúng checksum của bản đã xuất. Giữ ROM nền cạnh bản xuất hoặc tại đường dẫn nguồn trong audit.')

def recover_legacy(base,current,report):
    code=verify_rom(base);project=empty_project();c=codec();groups={}
    for row in report.get('cards',[]):
        card=int(row['id']);fields=row.get('fields',[]);entry={};a,b=offsets(code,card)
        if 'base_damage' in fields:entry['damage']=int.from_bytes(current[a+8:a+10],'little')
        for field in fields:
            match=re.fullmatch(r'effect_row_from_(\d+)',field)
            if match:entry['effect_donor']=int(match[1])
        for field,path,group in [('name',NAME_PATH,NAME_GROUP),('description',DESC_PATH,DESC_GROUP)]:
            if field not in fields:continue
            if path not in groups:groups[path]=read_group(current,path,group)[2]
            entry[field]=decode_text(c,get_script(groups[path],card))
        from card_types import decode_type,CARD_ATTRIBUTE_BITS
        types=decode_type(current[a])
        for field in ('card_class','white_card','element'):
            if field in fields:entry[field]=types[field]
        if 'card_attributes' in fields:
            flags=int.from_bytes(current[a+2:a+4],'little');entry['card_attributes']={key:bool(flags&bit) for key,bit in CARD_ATTRIBUTE_BITS.items()}
        if any(f.startswith('art_png_') for f in fields):
            from sf3cards import CardArchive
            import base64
            entry['art_png_b64']=base64.b64encode(CardArchive(current).export_png(623,624)).decode('ascii')
        if entry:project['cards'][str(card)]=entry
    source=report.get('native_source_programs')
    if source:
        from native_source_program import STATUS,row_policy
        for p in source['programs']:
            entry=project['cards'].setdefault(str(p['card_id']),{})
            entry['effect_donor']=p['donor_id']
            entry['advanced']=dict(status=STATUS,family=p['family'],multi_hit=dict(hit_policy=row_policy(p['family']),hits=copy.deepcopy(p['hits'])))
            if p.get('source_identity'):entry['advanced']['source_identity']=p['source_identity']
    if any(report.get(key) for key in ('native_composite','native_per_hit','native_utility_programs','native_authored_actions','native_module_bundle','native_selected_modifiers')):
        raise UnsafeROM('Bản xuất cũ cần project gốc để khôi phục đầy đủ cấu hình nâng cao')
    project['experimental_extended']=bool(report.get('experimental_ids'))
    validate_project(project);return project

def load_export(path,current=None):
    path=Path(path);current=path.read_bytes() if current is None else current
    receipt=Path(str(path)+'.audit.json')
    digest=sha(current);report=None
    for candidate in dict.fromkeys([receipt,*sorted(path.parent.glob('*.audit.json'))]):
        if not candidate.is_file():continue
        try:value=json.loads(candidate.read_text(encoding='utf-8'))
        except (ValueError,OSError):continue
        if value.get('output_sha256')==digest:report=value;break
    if report is None:raise UnsafeROM('Không có audit khớp nội dung ROM để khôi phục project; thử đọc trực tiếp bố cục card')
    base,reference=find_baseline(path,report.get('base_m13_sha256'),report.get('source_reference'))
    prepared,code,_=prepare_rom(base)
    if report.get('game_code')!=code:raise UnsafeROM('Game code trong audit không khớp ROM nền')
    project=copy.deepcopy(report['project']) if report.get('cardstudio_export_schema')=='sf3-cardstudio-export-v1' else recover_legacy(prepared,current,report)
    validate_project(project)
    rebuilt,_=patch_rom(prepared,project)
    if rebuilt!=current:raise UnsafeROM('Không tái tạo được chính xác bản xuất từ project/audit và ROM nền; chỉ mở để kiểm tra')
    return base,project,reference
