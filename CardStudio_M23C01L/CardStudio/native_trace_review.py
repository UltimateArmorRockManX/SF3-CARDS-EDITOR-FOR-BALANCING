"""Read-only Card Studio explanation for M23C-01L-03 engine probes.

Never upgrades a mode to supported status or writes to a ROM/project.
"""
from __future__ import annotations
import json
from pathlib import Path

def is_l03_trace(value):
    return isinstance(value,dict) and value.get('checkpoint')=='M23C-01L-03' and value.get('classification')=='READ_ONLY_FASTMEM_NOT_GAMEPLAY_ACCEPTANCE'

def review_l03(value):
    if not is_l03_trace(value):raise ValueError('Đây không phải trace M23C-01L-03 hợp lệ')
    events=value.get('events')
    if not isinstance(events,list) or len(events)>200000:
        raise ValueError('Danh sách events bị thiếu hoặc vượt giới hạn')
    if any(not isinstance(e,dict) for e in events):raise ValueError('Event không hợp lệ')
    encountered={e.get('action_id') for e in events}
    armed=any(e.get('stage1_arm',0)>0 for e in events)
    returned=any(e.get('stage2_after_init',0)>0 for e in events)
    wide=any(e.get('effect_type')==26 for e in events)
    actor_post=any(e.get('stage2_after_init',0)>0 and e.get('actor_state') not in (0,None) for e in events)
    two_cards=any(e.get('queue_count',0)>1 for e in events)
    single_id399=any(e.get('queue_count')==1 and e.get('queue_slot0')==399
                     and e.get('queue_slot1')==65535 for e in events)
    lines=['M23C-01L-03 — TRACE ENGINE THỬ NGHIỆM (CHỈ ĐỌC)',
       f'Snapshot thay đổi: {len(events)}, mẫu RAM: {value.get("samples","?")}',
       f'ID399 đã thấy trong descriptor: {"CÓ" if 399 in encountered else "KHÔNG"}',
       f'Hàng đợi đúng một ID399 (ô 2 trống): {"CÓ" if single_id399 else "CHƯA"}',
       f'Vulcan được arm: {"CÓ" if armed else "CHƯA"}',
       f'Descriptor Wide type 0x1A: {"CÓ" if wide else "CHƯA"}',
       f'Initializer pha 2 trả về: {"CÓ" if returned else "CHƯA"}',
       f'Actor active sau initializer: {"CÓ" if actor_post else "CHƯA"}',
       f'Queue có trên 1 card: {"CÓ — kiểm tra thao tác chọn card" if two_cards else "Không quan sát thấy"}',
       '', 'Hàng đợi có ID399 chỉ chứng minh thao tác chọn card, không chứng minh action chạy.',
       'KHÔNG NGHIỆM THU HAI HITBOX / ANIMATION.',
       'Ngay cả khi counter pha 2 tăng, cần trace object animation/collision độc lập và gameplay GUI.']
    return '\n'.join(lines)

def open_l03(path):
    p=Path(path)
    if p.stat().st_size>16*1024*1024:raise ValueError('Trace quá lớn (giới hạn 16 MiB)')
    value=json.loads(p.read_text(encoding='utf-8'))
    return review_l03(value)


def transitions_l03(value):
    """Return distinct observable RAM transitions, never inferred action events.

    Counter resets/wraps cannot be counted as a new action. A nonzero initial
    snapshot is baseline, not proof a counter increment occurred in capture.
    """
    if not is_l03_trace(value):
        raise ValueError('Trace M23C-01L-03 không hợp lệ')
    events=value.get('events')
    if not isinstance(events,list) or len(events)>200000 or any(not isinstance(e,dict) for e in events):
        raise ValueError('Events không hợp lệ')
    names=('stage1_arm','stage2_after_init')
    output=[]
    for before,after in zip(events, events[1:]):
        for name in names:
            x,y=before.get(name),after.get(name)
            if type(x) is int and type(y) is int and 0<=x<y<=255:
                output.append({'at_ms':after.get('ms'), 'counter':name,'old':x,'new':y,
                               'action_id':after.get('action_id'),
                               'effect_type':after.get('effect_type')})
        for name in ('action_id','effect_type','actor_state','queue_count'):
            x,y=before.get(name),after.get(name)
            if x!=y:
                output.append({'at_ms':after.get('ms'),'field':name,'old':x,'new':y})
    return output


def review_l03_strict(value):
    """GUI-readable addendum with evidence strength separated by category."""
    base=review_l03(value)
    shifts=transitions_l03(value)
    arms=[t for t in shifts if t.get('counter')=='stage1_arm']
    returns=[t for t in shifts if t.get('counter')=='stage2_after_init']
    return (base+'\n\nPHÂN TÍCH CHUYỂN TRẠNG THÁI (L-04):\n'
            f'Tăng counter stage 1 trong cửa sổ: {len(arms)}\n'
            f'Tăng counter stage 2 trong cửa sổ: {len(returns)}\n'
            f'Tổng thay đổi quan sát được: {len(shifts)}\n'
            'Giá trị counter không đổi hoặc khác 0 ở snapshot đầu KHÔNG được tính là cast mới.\n'
            'Chưa theo dõi riêng object animation/hitbox/collision: KHÔNG NGHIỆM THU.')
