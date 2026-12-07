"""M23C-01K.1: Read-only audit of *disk ROM* output; no emulator or game-acceptance claims.

Helps distinguish a Vulcan-only metadata donor from a genuine two-stage overlay hook.
This validates the bytes saved by Card Studio, NOT that the second stage will hit a target.
"""
from __future__ import annotations
import argparse
import hashlib
import json
from pathlib import Path
import struct
from native_composite import (CAVE, HOOK_SITE, NATIVE_HELPER, LEGACY_MODES,
                              WIDE_ACTION, overlay8, thumb_bl)
from editor_core import offsets


def inspect_bytes(raw: bytes) -> dict:
    if raw[12:16] not in (b'CRBJ',b'CRRJ'):
        return {'status': 'UNSUPPORTED_ROM', 'game_code': raw[12:16].decode('ascii', errors='replace'),
                'note': 'Native composite chỉ hỗ trợ Black Ace JP Rev01 M13'}
    code=raw[12:16].decode('ascii')
    if code=='CRRJ':
        from native_variant import NativeLayout
        layout=NativeLayout('RJ');base,size,off=layout.overlay(raw)
        pos=lambda a:off+layout.address(a)-base
        hook_site,native_helper,cave=map(layout.address,(HOOK_SITE,NATIVE_HELPER,CAVE))
    else:
        base,size,off = overlay8(raw)
        pos=lambda a: off+a-base
        hook_site,native_helper,cave=HOOK_SITE,NATIVE_HELPER,CAVE
    site=raw[pos(HOOK_SITE):pos(HOOK_SITE)+4]
    hook=site==thumb_bl(hook_site,cave)
    unpatched=site==thumb_bl(hook_site,native_helper)
    a,b=offsets(code,399)
    image,palette=struct.unpack_from('<HH',raw,a+4)
    effect_type=raw[b+3]
    response={'status':'HOOK_PRESENT' if hook else 'HOOK_MISSING' if unpatched else 'HOOK_UNKNOWN',
      'game_code':code, 'rom_sha256':hashlib.sha256(raw).hexdigest(),
      'hook_present':hook,'hook_bytes':site.hex(),
      'card_id':399,'effect_type':f'0x{effect_type:02X}',
      'icon_image_index':image,'icon_palette_index':palette,
      'icon_from_vulcan':(image,palette)==(124,423),
      'original_id399_art_preserved':(image,palette)==(623,624),
      'mode_detected':None,'stage2_damage':None,
      'note':'Disk bytes only. A valid hook does NOT prove actual in-game two-hit action.'}
    from native_module import inspect_module
    module=inspect_module(raw)
    if module:
        response.update(status='COMPOSITE_PATCH_VERIFIED_ON_DISK',hook_present=True,
            mode_detected=module['mode'],stage2_damage=module.get('stage2_damage'),
            allocated_module={'id':module['module_id'],'ram_address':hex(module['ram_address']),
                              'reserve_bytes':module['reserve_bytes'],'payload_bytes':module['payload_bytes']})
        if 'stage2_hit' in module:response['stage2_hit']=module['stage2_hit']
        if module['mode']=='m23_native_module_bundle':
            response.update(status='SHARED_NATIVE_MODULE_PATCH_VERIFIED_ON_DISK',native_module_bundle=module['programme_groups'],
                bundle_selected_modifiers=module['selected_modifiers'],constructor_count=module['constructor_count'])
        elif module['mode']=='m23_authored_action_programs':
            response.update(status='AUTHORED_ACTION_PATCH_VERIFIED_ON_DISK',native_authored_actions=module['programs'])
            source_ops=[op for p in module['programs'] for step in p['steps'] for op in step['operations'] if op['op']=='emit_source']
            if source_ops:response['authored_source_class']=dict(shape='single_cell',operations=len(source_ops),object_bytes=0x154,per_source_hit_rows=True,visual_assets=False)
            drains=[op for p in module['programs'] for step in p['steps'] for op in step['operations'] if op['op']=='conditional_drain']
            if drains:response['conditional_drain_class']=dict(operations=len(drains),controller_bytes=0x9c,child_bytes=0x104,
                private_code_data=True,per_instance_rate=True,source_hit_rows=False,visual_assets='imported_native')
        elif module['mode']=='m23_utility_programs':
            response.update(status='UTILITY_PROGRAM_PATCH_VERIFIED_ON_DISK',native_utility_programs=module['programs'])
        elif module['mode']=='m23_selected_modifier_programs':
            response.update(status='SELECTED_MODIFIER_PATCH_VERIFIED_ON_DISK',native_selected_modifiers=module['programs'])
        elif module['mode']=='m23_selected_modifier_composite':
            response.update(status='SELECTED_MODIFIER_COMPOSITE_PATCH_VERIFIED_ON_DISK',
                native_selected_modifiers=module['selected_modifiers'],parent_mode=module['parent_module']['mode'],
                parent_programs=module['parent_module']['programs'],parent_payload_byte_exact=True)
        elif 'programs' in module:
            response.update(status='SOURCE_PROGRAM_PATCH_VERIFIED_ON_DISK',native_source_programs=module['programs'])
        return response
    if hook and code=='CRBJ':
        cave=raw[pos(CAVE):pos(CAVE)+0xE8]
        for mode in LEGACY_MODES:
            expected=bytearray((Path(__file__).parent/'native_payloads'/f'{mode}.bin').read_bytes())
            at=expected.find(WIDE_ACTION)
            if at<0:continue
            dmg_pos=at+0x10
            damage=int.from_bytes(cave[dmg_pos:dmg_pos+2],'little')
            expected[dmg_pos:dmg_pos+2]=cave[dmg_pos:dmg_pos+2]
            if 1<=damage<=1000 and cave[:len(expected)]==expected and cave[len(expected):]==bytes(len(cave)-len(expected)):
                response['mode_detected']=mode
                response['stage2_damage']=damage
                response['status']='COMPOSITE_PATCH_VERIFIED_ON_DISK'
                break
        if not response['mode_detected']:
            response['status']='HOOK_PRESENT_UNKNOWN_PAYLOAD'
    return response


def inspect_file(path: Path) -> dict:
    p=Path(path)
    r=inspect_bytes(p.read_bytes())
    state=Path(str(p)+'.cardstudio.state.json')
    if state.is_file():
        rec=json.loads(state.read_text(encoding='utf-8'))
        r['manifest_sha256_matches_disk']=rec.get('output_sha256')==r.get('rom_sha256')
        project=rec.get('project',{})
        from native_source_program import project_spec, MODE
        r['manifest_selected_mode']=MODE if project_spec(project) else (project.get('native_composite') or {}).get('mode')
        from native_utility_program import project_spec as utility_spec,MODE as UTILITY_MODE
        if utility_spec(project):r['manifest_selected_mode']=UTILITY_MODE
        from native_authored_action import project_spec as authored_spec,MODE as AUTHORED_MODE
        if authored_spec(project):r['manifest_selected_mode']=AUTHORED_MODE
        from native_selected_modifier import project_spec as selected_spec,MODE as SELECTED_MODE
        if selected_spec(project):
            r['manifest_selected_mode']='m23_selected_modifier_composite' if r['manifest_selected_mode'] else SELECTED_MODE
        if sum(bool(spec(project)) for spec in [project_spec,utility_spec,authored_spec])>1 or r.get('game_code')=='CRRJ' and selected_spec(project) and any(spec(project) for spec in [project_spec,utility_spec,authored_spec]):r['manifest_selected_mode']='m23_native_module_bundle'
        r['manifest_selected_mode_matches_disk']=r['manifest_selected_mode']==r.get('mode_detected')
    else:
        r['manifest_present']=False
    return r


def format_vietnamese(report: dict) -> str:
    if report['status']=='UNSUPPORTED_ROM':
        return 'ROM này không hỗ trợ native composite M23C: '+report['game_code']
    if 'native_module_bundle' in report:
        names={'source':'Đòn đánh theo nguồn/hit','utility':'Hiệu ứng hỗ trợ','authored':'Action tự soạn'}
        lines=['Chương trình dùng chung trong ROM: '+report['status']]
        for style,programs in report['native_module_bundle'].items():
            if programs:lines.append(names[style]+': card '+', '.join(str(p['card_id']) for p in programs))
        if report['bundle_selected_modifiers']:lines.append('Modifier khi chọn card: '+', '.join(str(p['card_id']) for p in report['bundle_selected_modifiers']))
        lines.append('Các phần dùng chung vùng cấp phát và bộ nạp; mỗi phần giữ dữ liệu và điều kiện xử lý riêng.')
        lines.append('Đây là kiểm tra file; bằng chứng chạy game được ghi riêng theo từng ngữ cảnh.')
        return '\n'.join(lines)
    if 'native_selected_modifiers' in report:
        lines=['Modifier khi chọn card: '+report['status']]
        for row in report['native_selected_modifiers']:
            value=lambda key:'kế thừa' if row[key] is None else str(row[key])
            lines.append(f"Card {row['card_id']}: cộng sức mạnh {value('power_bonus')}, tê liệt {value('paralysis_ticks')}, gravity {value('gravity_ticks')} nhịp hiệu ứng.")
        if report.get('parent_mode'):lines.append('Dùng chung module '+report['parent_mode']+'; giữ nguyên payload gốc.')
        lines.append('Chỉ sửa card đã chọn ngay trước khi đủ điều kiện native. Giá trị 0 xóa yêu cầu trạng thái sắp dùng; không xóa trạng thái đang có trên mục tiêu.')
        lines.append('Kiểm tra file xác nhận mã đã ghi; kết quả trong game cần bằng chứng riêng.')
        return '\n'.join(lines)
    if 'native_authored_actions' in report:
        lines=[f"Action mới trong ROM: {report['status']}",f"Backend: {report['mode_detected']}"]
        for row in report['native_authored_actions']:
            lines.append(f"Card {row['card_id']}: {len(row['steps'])} bước, kết thúc ở tick native {row['finish_tick']}.")
        lines.append('Timeline dùng action mới 254. Tick đếm lần cập nhật native; điều kiện bảo vệ và thao tác hỗ trợ vẫn theo engine.')
        if 'authored_source_class' in report:
            lines.append(f"Nguồn ô đơn mới: {report['authored_source_class']['operations']} thao tác tạo nguồn, mỗi nguồn giữ hit riêng. Chưa có hình hoặc animation riêng.")
        if 'conditional_drain_class' in report:
            lines.append(f"Hút HP có điều kiện: {report['conditional_drain_class']['operations']} thao tác; ngưỡng HP và tốc độ riêng cho từng instance. Dùng mã / object riêng và hình native nhập sẵn; không dùng hit row.")
        lines.append('Kiểm tra file xác nhận mã đã ghi; kết quả trong game cần bằng chứng riêng. Hình dạng hitbox tùy ý chưa được hỗ trợ.')
        return '\n'.join(lines)
    if 'native_utility_programs' in report:
        lines=[f"Tình trạng chương trình hỗ trợ: {report['status']}",f"Backend trong ROM: {report['mode_detected']}"]
        for row in report['native_utility_programs']:
            lines.append(f"Card {row['card_id']}: {len(row['operations'])} thao tác theo thứ tự, độ trễ {row['delay_ticks']} tick")
        lines.append('Thay bước khởi tạo Recover bằng chương trình đã chọn. Các điều kiện bảo vệ, HP và ô sân vẫn do engine native xử lý.')
        lines.append('Kiểm tra file xác nhận payload đã ghi; kết quả trong game cần bằng chứng riêng.')
        return '\n'.join(lines)
    if 'native_source_programs' in report:
        rows=report['native_source_programs']
        lines=[f"Tình trạng chương trình hit: {report['status']}",
               f"Backend trong ROM: {report['mode_detected']}"]
        for r in rows:
            meaning='hàng theo nhánh hẹp / ba pha mở rộng' if r['family']=='death_scythe' else 'hàng vai trò nguồn' if r['family']=='windy_attack' else 'hàng pha trên một object' if r['family'] in ('mini_grenade','air_spread') else 'hàng nguồn'
            lines.append(f"Card {r['card_id']}: {r['family']}, mẫu {r['donor_id']}, {r['source_rows']} {meaning}")
        if 'manifest_sha256_matches_disk' in report:
            lines.append(f"Checksum manifest khớp ROM: {'CÓ' if report['manifest_sha256_matches_disk'] else 'KHÔNG'}")
            lines.append(f"Mode đã chọn khớp payload: {'CÓ' if report['manifest_selected_mode_matches_disk'] else 'KHÔNG'}")
        lines.append('Hàng được chọn theo nguồn hoặc pha native của family. Va chạm và hiệu ứng còn phụ thuộc mục tiêu, vị trí và ngữ cảnh native.')
        lines.append('Kiểm tra file xác nhận payload đã ghi; cần kiểm thử trong game cho từng cấu hình.')
        return '\n'.join(lines)
    lines=[f"Tình trạng patch: {report['status']}",
           f"Hook ARM9 đã ghi: {'CÓ' if report['hook_present'] else 'KHÔNG'}",
           f"Backend trong file ROM: {report['mode_detected'] or '(không phát hiện)'}",
           f"Pha Wide Wave damage: {report['stage2_damage'] or '(không xác định)'}",
           f"ID399 effect type: {report['effect_type']}",
           f"Icon / palette: {report['icon_image_index']} / {report['icon_palette_index']}"]
    if report['icon_from_vulcan']:
        lines.append('CẢNH BÁO: bản ROM có lỗi icon cũ, lấy ảnh của Vulcan Seed.')
    elif report['original_id399_art_preserved']:
        lines.append('Icon ID399 được giữ độc lập ở tài nguyên 623/624.')
    if 'stage2_hit' in report:
        lines.append('Hit Wide có chương trình nguồn riêng: '+', '.join(report['stage2_hit']))
    if 'manifest_sha256_matches_disk' in report:
        lines.append(f"Checksum manifest khớp ROM: {'CÓ' if report['manifest_sha256_matches_disk'] else 'KHÔNG'}")
        lines.append(f"Mode đã chọn khớp payload: {'CÓ' if report['manifest_selected_mode_matches_disk'] else 'KHÔNG'}")
    if report['mode_detected']=='m23c01k2_latched':
        lines.append('01K.2: patch latch là THỬ NGHIỆM. Đã ghi đúng ROM không chứng minh pha Wide chạy trong game.')
    if not report['hook_present']:
        lines.append('Bạn mới có effect donor Vulcan; chưa ghi patch engine hai pha. Hãy áp cấu hình và Lưu đè ROM.')
    else:
        lines.append('Đã có patch trên file. Nếu chỉ thấy Vulcan: xác minh melonDS đang nạp đúng ROM này, không dùng ROM/save-state cũ.')
    lines.append('KIỂM TRA FILE KHÔNG PHẢI CHỨNG MINH HAI PHA ĐÁNH TRÚNG TRONG GAME.')
    return '\n'.join(lines)

if __name__=='__main__':
    ap=argparse.ArgumentParser(description='Read-only Card Studio ROM multi-action patch audit')
    ap.add_argument('rom',type=Path)
    ap.add_argument('--json',action='store_true')
    args=ap.parse_args()
    r=inspect_file(args.rom)
    print(json.dumps(r,ensure_ascii=False,indent=2) if args.json else format_vietnamese(r))
