"""Recognize readable JP card tables from ROM contents, independent of names.

This grants metadata access only. Native engine installation still requires
its exact baseline and instruction guards.
"""
from functools import lru_cache
from pathlib import Path
from types import MappingProxyType

class LayoutROM(bytes):
    def __new__(cls,data,code,evidence):
        obj=super().__new__(cls,data);obj.layout_code=code;obj.layout_evidence=MappingProxyType(evidence)
        return obj

@lru_cache(maxsize=2)
def reference(code):
    from editor_core import M13_SHA256,sha
    root=Path(__file__).resolve().parents[2]
    p=root/'OWNER_ASSETS'/('BA_M13.nds' if code=='CRBJ' else 'RJ_M13.nds')
    if not p.is_file():return None
    data=p.read_bytes()
    return data if sha(data)==M13_SHA256[code] else None

def recognize(data):
    from editor_core import (NDS,SFArc,raw_entry,decrypt_msg,msg_records,TABLES,
        NAME_PATH,DESC_PATH,NAME_GROUP,DESC_GROUP,offsets,UnsafeROM,sha)
    fs=NDS(data)
    counts=[]
    for path,group,expected in ((NAME_PATH,NAME_GROUP,407),(DESC_PATH,DESC_GROUP,409)):
        arc=SFArc(fs.get_file(path));count=len(msg_records(decrypt_msg(raw_entry(arc.entries[group]))))
        if count!=expected:raise UnsafeROM('Đọc được ROM nhưng bố cục bảng tên/mô tả card chưa được hỗ trợ')
        counts.append(count)
    # A validated RJ engine/module identifies its own card-table layout.
    # Reopening an export must not depend on a private reference ROM folder.
    import struct
    if struct.unpack_from('<4I',data,0x20)==(0x4000,0x2000800,0x2000000,0xe5064):
        from native_rj_module import native_engine_matches
        if native_engine_matches(data):
            return LayoutROM(data,'CRRJ',dict(method='VALIDATED_RJ_NATIVE_ENGINE_AND_MSG_LAYOUT',
                filename_used=False,name_count=counts[0],description_count=counts[1],
                input_sha256=sha(data),native_engine_installation=False))
    matches=[]
    for code in TABLES:
        base=reference(code)
        if base is None:continue
        same=[];valid=0
        for card in range(1,398):
            a,b=offsets(code,card)
            if a+16>len(data) or b+8>len(data):break
            # Artwork links distinguish the table positions. Damage, class,
            # elements and effect bytes may all have been edited by other tools.
            if data[a+4:a+8]==base[a+4:a+8]:same.append(card)
            art=int.from_bytes(data[a+4:a+6],'little');palette=int.from_bytes(data[a+6:a+8],'little')
            if art<1024 and palette<1024:valid+=1
        bands={min(3,(c-1)//100) for c in same}
        if len(same)>=32 and len(bands)==4 and valid>=390:matches.append((len(same),code,valid))
    matches.sort(reverse=True)
    if not matches or len(matches)>1 and matches[0][0]==matches[1][0]:
        raise UnsafeROM('Đọc được container NDS nhưng chưa xác định chắc chắn vị trí bảng card; không dùng địa chỉ phỏng đoán')
    score,code,valid=matches[0]
    return LayoutROM(data,code,dict(method='JP_MSG_COUNTS_AND_DISTRIBUTED_CARD_ART_LINKS',
        filename_used=False,name_count=counts[0],description_count=counts[1],
        matching_art_links=score,valid_native_records=valid,input_sha256=sha(data),native_engine_installation=False))
