"""Safe managed same-path ROM edits for verified JP Rev.01 original and M13.

A first-write backup contains the exact file the owner selected (original OR M13).
Later updates always rebuild from that immutable backup, never compound patches.
Unknown ROM revisions and external edits fail closed.
"""
from __future__ import annotations
import json, os, tempfile
from pathlib import Path
from editor_core import sha, prepare_rom, validate_project, patch_rom, empty_project

SCHEMA='sf3-card-studio-managed-v2'
EXPORT_SCHEMA='sf3-card-studio-managed-export-v3'

def paths(path):
    p=Path(path)
    return (Path(str(p)+'.cardstudio.base.nds'),Path(str(p)+'.cardstudio.state.json'))

def _temp_file(path,data):
    fd,name=tempfile.mkstemp(prefix='.'+path.name+'.',suffix='.pending',dir=path.parent)
    try:
        with os.fdopen(fd,'wb') as f:
            f.write(data); f.flush(); os.fsync(f.fileno())
        return Path(name)
    except BaseException:
        Path(name).unlink(missing_ok=True)
        raise

def _replace(path,data):
    t=_temp_file(path,data)
    try:os.replace(t,path)
    finally:t.unlink(missing_ok=True)

def _regular(path):
    p=Path(path)
    if p.is_symlink() or not p.is_file():
        raise ValueError('Đường dẫn ROM phải là file thường, không phải symlink')
    return p

def load_managed(path,*,with_baseline_path=False):
    """Return (original_selected_baseline, saved_project_or_None, is_managed).

    The baseline can be a stock ROM; prepare_rom converts it only in memory.
    """
    p=_regular(path);backup,state=paths(p)
    current=p.read_bytes()
    def result(base,project,managed,reference):
        return (base,project,managed,reference) if with_baseline_path else (base,project,managed)
    if not backup.exists() and not state.exists():
        try:prepare_rom(current)
        except (ValueError,KeyError):
            from rom_exports import load_export
            try:base,project,reference=load_export(p,current)
            except (ValueError,KeyError,RuntimeError,AssertionError,TypeError,OSError):
                from rom_layout import recognize
                return result(recognize(current),None,False,p)
            else:return result(base,project,False,reference)
        return result(current,None,False,p)
    if not backup.is_file() or not state.is_file():
        raise ValueError('Thiếu backup hoặc manifest; cần khôi phục thủ công trước khi ghi')
    base=backup.read_bytes()
    rec=json.loads(state.read_text(encoding='utf-8'))
    if rec.get('schema')==EXPORT_SCHEMA:
        from rom_exports import find_baseline
        if rec.get('base_sha256')!=sha(base) or rec.get('output_sha256')!=sha(current):
            raise ValueError('ROM / backup / manifest khác checksum; không ghi đè')
        compile_base,reference=find_baseline(p,rec.get('compile_base_sha256'),rec.get('compile_base_reference'))
        prepared,code,_=prepare_rom(compile_base);project=rec['project'];validate_project(project)
        if rec.get('game_code')!=code:raise ValueError('Game code của bản xuất không khớp nền')
        expected=base if rec.get('restored') else patch_rom(prepared,project)[0]
        if expected!=current:raise ValueError('ROM và cấu hình bản xuất không tái tạo giống nhau')
        return result(compile_base,project,True,reference)
    try:_,code,kind=prepare_rom(base)
    except (ValueError,KeyError):
        from rom_layout import recognize
        base=recognize(base);_,code,kind=prepare_rom(base)
    if rec.get('schema')!=SCHEMA or rec.get('game_code')!=code or rec.get('source_kind')!=kind or rec.get('base_sha256')!=sha(base):
        raise ValueError('Backup / manifest không nhất quán; từ chối ghi đè')
    if rec.get('output_sha256')!=sha(current):
        raise ValueError('ROM đã thay đổi bên ngoài hoặc quá trình lưu bị ngắt; từ chối ghi đè')
    project=rec.get('project')
    validate_project(project)
    if rec.get('restored'):
        expected=base
    else:
        m13,_,_=prepare_rom(base)
        expected,_=patch_rom(m13,project)
    if expected!=current:
        # M23C-01K shipped a genuine bug: the whole 16-byte Vulcan visual
        # record overwrote ID399 image/palette indices. Permit exactly those
        # four old image bytes, and only if the complete legacy output matches
        # the manifest checksum already checked above. Never accept unknown edits.
        old_format=False
        if (code=='CRBJ' and project.get('native_composite')
                and not project.get('cards',{}).get('399',{}).get('art_png_b64')):
            from editor_core import offsets
            a,_=offsets(code,399)
            donor_a,_=offsets(code,246)
            legacy=bytearray(expected)
            legacy[a+4:a+8]=m13[donor_a+4:donor_a+8]
            old_format=bytes(legacy)==current
        if not old_format:
            raise ValueError('ROM và project/manifest không thể tái tạo giống nhau; từ chối ghi')
    return result(base,project,True,backup)

def write_same_path(path,project,*,expected_current_sha=None):
    p=_regular(path)
    validate_project(project)
    base,old,managed,reference=load_managed(p,with_baseline_path=True)
    current=p.read_bytes()
    if expected_current_sha is not None and sha(current)!=expected_current_sha:
        raise ValueError('ROM đã thay đổi kể từ lúc mở giao diện; vui lòng nạp lại')
    m13,code,kind=prepare_rom(base)
    output,audit=patch_rom(m13,project)
    backup,state=paths(p)
    generated_source=not managed and old is not None
    prior_record=json.loads(state.read_text(encoding='utf-8')) if managed else None
    export_managed=generated_source or prior_record and prior_record.get('schema')==EXPORT_SCHEMA
    if not managed:
        try:
            with backup.open('xb') as f:
                f.write(current if generated_source else base); f.flush(); os.fsync(f.fileno())
        except FileExistsError:
            raise ValueError('Đã có backup nhưng chưa quản lý đầy đủ; từ chối ghi đè')
        if backup.read_bytes()!=(current if generated_source else base):raise IOError('Backup không khớp trước khi thay ROM')
    record={'schema':SCHEMA,'source_kind':kind,'game_code':code,
            'base_sha256':sha(base),'output_sha256':sha(output),
            'project':project,'audit':audit,'restored':False}
    if export_managed:
        record.update(schema=EXPORT_SCHEMA,base_sha256=sha(backup.read_bytes()),
            compile_base_sha256=sha(m13),compile_base_reference=os.path.relpath(reference.resolve(),p.resolve().parent),
            baseline_project=prior_record['baseline_project'] if prior_record else old)
    encoded=json.dumps(record,ensure_ascii=False,indent=2).encode('utf-8')
    old_state=state.read_bytes() if state.exists() else None
    try:
        if p.read_bytes()!=current:
            raise ValueError('ROM đổi trong lúc chuẩn bị ghi; thao tác bị hủy')
        _replace(state,encoded)
        _replace(p,output)
    except Exception:
        if p.read_bytes()==current:
            if old_state is None:state.unlink(missing_ok=True)
            else:_replace(state,old_state)
        raise
    if sha(p.read_bytes())!=sha(output):raise IOError('ROM readback checksum mismatch')
    return {'rom':str(p),'backup':str(backup),'manifest':str(state),
            'previous_sha256':sha(current),'output_sha256':sha(output),
            'source_kind':kind,'game_code':code,
            'compile_base':str(reference if export_managed else backup),
            'experimental':audit.get('experimental',False)}

def restore_original(path,*,expected_current_sha=None):
    p=_regular(path)
    base,project,managed=load_managed(p)
    if not managed:raise ValueError('Chưa từng ghi đè bằng Card Studio')
    if expected_current_sha and sha(p.read_bytes())!=expected_current_sha:
        raise ValueError('ROM đã thay đổi bên ngoài')
    backup,state=paths(p);saved=json.loads(state.read_text(encoding='utf-8'))
    if saved.get('schema')==EXPORT_SCHEMA:
        original=backup.read_bytes();saved.update(output_sha256=sha(original),project=saved['baseline_project'],restored=True,audit={'restored_export_input':True})
        validate_project(saved['project'])
        _replace(state,json.dumps(saved,ensure_ascii=False,indent=2).encode('utf-8'))
        _replace(p,original)
        if sha(p.read_bytes())!=sha(original):raise IOError('Khôi phục bản xuất thất bại')
        return sha(original)
    _,code,kind=prepare_rom(base)
    rec={'schema':SCHEMA,'source_kind':kind,'game_code':code,
         'base_sha256':sha(base),'output_sha256':sha(base),
         'project':empty_project(),'restored':True,'audit':{'restored_baseline':kind}}
    _,state=paths(p)
    _replace(state,json.dumps(rec,ensure_ascii=False,indent=2).encode('utf-8'))
    _replace(p,base)
    if sha(p.read_bytes())!=sha(base):raise IOError('Khôi phục ROM thất bại')
    return sha(base)
