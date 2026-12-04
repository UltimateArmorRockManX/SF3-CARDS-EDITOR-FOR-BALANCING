"""M23C-01L-08 read-only evidence classification for melonDS GDB entry traces.

Queue occupancy is not an action. An initializer entered with the 44-byte Wide
Wave descriptor is stronger evidence, but STILL does not prove animation,
projectile lifetime, collision, or that a second hit occurred. No ROM writes.
"""
from __future__ import annotations
import argparse,json
from pathlib import Path

CARD_ID=399
TYPE_VULCAN=0x42
TYPE_WIDE=0x1A

def audit_l08(trace:dict)->dict:
    if not isinstance(trace,dict):raise ValueError('trace must be object')
    events=trace.get('events')
    if not isinstance(events,list) or len(events)>10000:raise ValueError('events invalid or excessive')
    if any(not isinstance(e,dict) for e in events):raise ValueError('bad event')
    errors=trace.get('errors',[])
    if not isinstance(errors,list):raise ValueError('bad trace errors')
    queue_seen=[];wide_permission=[];wide_initializer=[];first_prepare=[]
    for i,e in enumerate(events):
        if e.get('queue_count_candidate')==2 and e.get('queue_slot0_candidate')==399 and e.get('queue_slot1_candidate') in (57,399):queue_seen.append(i)
        if e.get('event')=='action_prepare' and e.get('type_candidate')==TYPE_VULCAN and e.get('card_id_candidate')==CARD_ID:first_prepare.append(i)
        if e.get('event')=='permission_check' and e.get('type_candidate')==TYPE_WIDE and e.get('card_id_candidate')==CARD_ID and e.get('args',[None,None])[1]=='0x0000018F':wide_permission.append(i)
        if e.get('event')=='initializer_entry' and e.get('type_candidate')==TYPE_WIDE and e.get('card_id_candidate')==CARD_ID and e.get('args',[None,None])[0]=='0x021C18AC':wide_initializer.append(i)
    chain=[]
    for a in first_prepare:
        b=next((x for x in wide_permission if x>a),None)
        c=next((x for x in wide_initializer if b is not None and x>b),None)
        if c is not None:
            chain=[a,b,c];break
    if chain and not errors and trace.get('capture_state')=='FINALIZED':level='WIDE_NATIVE_INITIALIZER_ENTRY_OBSERVED'
    elif queue_seen:level='QUEUE_ONLY_STAGE2_NOT_INITIALIZED'
    else:level='NO_STAGE2_NATIVE_EVIDENCE'
    return {
        'classification':level,'event_count':len(events),
        'queue_stage2_indices':queue_seen,'vulcan_prepare_indices':first_prepare,
        'wide_permission_indices':wide_permission,'wide_initializer_indices':wide_initializer,
        'ordered_vulcan_to_wide_native_entries':chain,
        'trace_errors':errors,'native_second_initializer_observed':bool(chain),
        'second_animation_and_hitbox':'NOT_PROVEN',
        'two_independent_native_hits':'NOT_PROVEN',
        'pass_native':False,
    }

def review_l08(trace:dict)->str:
    a=audit_l08(trace)
    return '\n'.join([
        'M23C-01L-08 — GIÁM ĐỊNH ARM9 / CHỈ ĐỌC',
        'Phân loại: '+a['classification'],
        'Sự kiện: '+str(a['event_count']),
        'Queue pha hai: '+str(len(a['queue_stage2_indices']))+' điểm',
        'Vulcan prepare ID399/type0x42: '+str(len(a['vulcan_prepare_indices']))+' điểm',
        'Wide permission ID399/type0x1A: '+str(len(a['wide_permission_indices']))+' điểm',
        'Wide initializer ID399/type0x1A: '+str(len(a['wide_initializer_indices']))+' điểm',
        'Thứ tự prepare→permission→init: '+str(a['ordered_vulcan_to_wide_native_entries']),
        'Lỗi trace: '+str(a['trace_errors']),
        '',
        'CHƯA CHỨNG MINH animation/hitbox/va chạm pha hai.',
        'Bắt đầu hàm native không đồng nghĩa Wide Wave gây hit.',
        'ROM experimental KHÔNG tự chuyển thành backend nghiệm thu.'
    ])

def main():
    ap=argparse.ArgumentParser();ap.add_argument('trace',type=Path);ap.add_argument('--out',type=Path,required=True)
    a=ap.parse_args();p=a.trace
    if p.stat().st_size>16*1024*1024:raise ValueError('trace too large')
    if a.out.exists():raise FileExistsError('refuse overwrite audit')
    output=audit_l08(json.loads(p.read_text(encoding='utf-8')))
    a.out.write_text(json.dumps(output,indent=2,ensure_ascii=False)+'\n',encoding='utf-8')
    print(json.dumps(output,ensure_ascii=False))
if __name__=='__main__':main()
