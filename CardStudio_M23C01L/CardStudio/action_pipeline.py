"""M23C-01I: typed action-plan authoring and fail-closed native backend.

The data model is extensible, but its ONLY native target remains BA M13
ID399 Vulcan Seed -> Wide Wave, one consumption. Unsupported combinations
are PROJECT_ONLY and NEVER silently converted into a bogus native effect.
"""
from __future__ import annotations
from copy import deepcopy

SCHEMA='sf3-native-action-plan-v1'
SUPPORTED_ENGINE='BA_M13'
ALLOWED_MODES=('single_cast','rearm_experimental','rearm_instrumented','latched_experimental','allocated_experimental')
ALLOWED_TARGETS=('inherit','front','spread','area')
ALLOWED_ELEMENTS=('inherit','none','fire','aqua','elec','wood','break','wind')
ALLOWED_TRIGGERS=('on_start','after_previous_idle','on_hit','on_miss')
ALLOWED_STATUSES=('paralysis','freeze','blind','invisible','bubble','flinch')
MAX_ACTIONS=8


def example_plan():
    return {'schema':SCHEMA,'card_id':399,'engine':SUPPORTED_ENGINE,
      'mode':'single_cast','consume_cards':1,'actions':[
      {'donor_id':246,'damage':None,'repeat':1,'target':'inherit','element':'inherit',
       'trigger':'on_start','statuses':[]},
      {'donor_id':57,'damage':91,'repeat':1,'target':'inherit','element':'inherit',
       'trigger':'after_previous_idle','statuses':[]}]}


def _integer(v,lo,hi,name):
    if type(v) is not int or not lo<=v<=hi:raise ValueError(f'{name} phải là integer {lo}..{hi}')


def validate_plan(plan):
    if not isinstance(plan,dict):raise ValueError('action_plan phải là object')
    required={'schema','card_id','engine','mode','consume_cards','actions'}
    if not required<=set(plan) or set(plan)-required-{'position_policy'}:raise ValueError('action_plan: các key bắt buộc là '+', '.join(sorted(required)))
    from native_position import POSITION_POLICIES
    if plan.get('position_policy','native') not in POSITION_POLICIES:raise ValueError('Unsupported position_policy')
    if plan.get('position_policy','native')!='native' and plan['mode']!='allocated_experimental':
        raise ValueError('keep_lockon_anchor requires allocated_experimental')
    if plan['schema']!=SCHEMA:raise ValueError('action_plan schema không được hỗ trợ')
    _integer(plan['card_id'],1,406,'card_id')
    if plan['engine']!=SUPPORTED_ENGINE:raise ValueError('Chỉ mô tả engine BA_M13 ở milestone này')
    if plan['mode'] not in ALLOWED_MODES:raise ValueError('mode không hợp lệ')
    _integer(plan['consume_cards'],1,8,'consume_cards')
    acts=plan['actions']
    if not isinstance(acts,list) or not 1<=len(acts)<=MAX_ACTIONS:
        raise ValueError('actions phải chứa từ 1 đến 8 bước')
    keys={'donor_id','damage','repeat','target','element','trigger','statuses'}
    for idx,a in enumerate(acts,1):
        if not isinstance(a,dict) or not keys<=set(a) or set(a)-keys-{'hits'}:
            raise ValueError(f'Action {idx}: yêu cầu 7 key: '+','.join(sorted(keys)))
        _integer(a['donor_id'],1,397,f'Action {idx}.donor_id')
        if a['damage'] is not None:_integer(a['damage'],1,1000,f'Action {idx}.damage')
        _integer(a['repeat'],1,16,f'Action {idx}.repeat')
        for field,options in (('target',ALLOWED_TARGETS),('element',ALLOWED_ELEMENTS),('trigger',ALLOWED_TRIGGERS)):
            if type(a[field]) is not str or a[field] not in options:raise ValueError(f'Action {idx}.{field} không hợp lệ')
        ss=a['statuses']
        if not isinstance(ss,list) or len(ss)>len(ALLOWED_STATUSES) or any(type(s) is not str or s not in ALLOWED_STATUSES for s in ss) or len(set(ss))!=len(ss):
            raise ValueError(f'Action {idx}.statuses không hợp lệ')
        if idx==1 and a['trigger']!='on_start':raise ValueError('Action đầu tiên phải trigger on_start')
        if 'hits' in a:
            if not isinstance(a['hits'],list) or not 1<=len(a['hits'])<=64:
                raise ValueError('Action hits requires1..64 source rows')
            from native_per_hit import validate_hit
            for hit in a['hits']:validate_hit(hit)
    return deepcopy(plan)


def compile_plan(plan):
    """Return (native_config or None, read-only capability audit).

    Never automatically infer that unknown donor animations, targeting or
    status handlers work in native ROM. An unsupported valid authoring spec
    returns None instead of silently falling back to the first donor.
    """
    plan=validate_plan(plan)
    reasons=[]
    if plan['card_id']!=399:reasons.append('hook hiện chỉ hỗ trợ ID399')
    if plan['consume_cards']!=1:reasons.append('native chỉ tiêu thụ 1 card')
    if len(plan['actions'])!=2:reasons.append('native hiện chỉ ghép 2 bước')
    for i,a in enumerate(plan['actions']):
        expected=(246,57)[i] if i<2 else None
        if a['donor_id']!=expected:reasons.append(f'Action {i+1}: donor ID{a["donor_id"]} chưa có backend')
        if a['repeat']!=1:reasons.append(f'Action {i+1}: repeat chưa có backend')
        if a['target']!='inherit':reasons.append(f'Action {i+1}: target riêng chưa có backend')
        if a['element']!='inherit':reasons.append(f'Action {i+1}: element riêng chưa có backend')
        if a['statuses']:reasons.append(f'Action {i+1}: status riêng chưa có backend')
        if 'hits' in a and not (i==1 and a['donor_id']==57 and len(a['hits'])==1 and plan['mode']=='allocated_experimental'):
            reasons.append(f'Action {i+1}: per-action hits backend requires one Wide row in allocated phase2')
        if a['trigger']!=('on_start' if i==0 else 'after_previous_idle'):
            reasons.append(f'Action {i+1}: trigger chưa có backend')
    if len(plan['actions'])==2 and plan['actions'][1]['damage'] is None:
        reasons.append('Action 2: cần damage 1..1000 để định vị payload 44 byte')
    if reasons:
        return None,{'status':'PROJECT_ONLY_UNSUPPORTED_NATIVE','reasons':reasons,
                     'action_count':len(plan['actions']),'consume_cards':plan['consume_cards']}
    mode={'single_cast':'m23c01g_single_cast','rearm_experimental':'m23c01h_rearm','rearm_instrumented':'m23c01k_instrumented','latched_experimental':'m23c01k2_latched','allocated_experimental':'m23c01l_allocated'}[plan['mode']]
    config={'mode':mode,'stage2_damage':plan['actions'][1]['damage']}
    if 'position_policy' in plan:config['position_policy']=plan['position_policy']
    if 'hits' in plan['actions'][1]:config['stage2_hit']=deepcopy(plan['actions'][1]['hits'][0])
    return config,{'status':'EXPERIMENTAL_RESERVED_OVERLAY_COMBINED_BACKEND' if plan['mode']=='allocated_experimental' else 'EXPERIMENTAL_NATIVE_SINGLE_CAST' if plan['mode']=='single_cast' else 'NATIVE_REARM_STATIC_ONLY',
                   'native_gameplay_accepted':False,
                   'reasons':[],'action_count':2,'consume_cards':1,
                   'native_backend':mode,'stage1_damage':plan['actions'][0]['damage'],
                   'stage2_damage':plan['actions'][1]['damage'],
                   'warning':('Reserved overlay loading and combined handlers are experimental; cold-boot battle/cancel/reset remain unaccepted' if plan['mode']=='allocated_experimental' else '01K.2 needs cold-boot field verification; re-arm/cancellation/hitbox not native-accepted')}


def verify_project_binding(project):
    """Fail closed if plan and actual ROM-writing configuration diverge."""
    plan=project.get('action_plan')
    if plan is None:return None
    native,audit=compile_plan(plan)
    if native is None:
        if 'native_composite' in project:
            raise ValueError('Unsupported action_plan không được bật native_composite; build sẽ chỉ ghi dữ liệu card thường')
        return audit
    if project.get('native_composite')!=native:
        raise ValueError('action_plan không khớp native_composite; dùng Compile & Apply để đồng bộ')
    stage1=plan['actions'][0]['damage']
    card=project.get('cards',{}).get('399')
    if not isinstance(card,dict) or card.get('effect_donor')!=246:
        raise ValueError('action_plan native cần ID399 effect_donor=246')
    if stage1 is None:
        if 'damage' in card:raise ValueError('Action 1 damage=inherit yêu cầu bỏ trường damage của ID399')
    elif card.get('damage')!=stage1:
        raise ValueError('Action 1 damage không khớp dữ liệu ID399')
    return audit


def apply_plan(project,plan):
    """Transactional project mutation: return a new validated project mapping."""
    plan=validate_plan(plan)
    out=deepcopy(project)
    native,audit=compile_plan(plan)
    out['action_plan']=plan
    if native is None:
        out.pop('native_composite',None)
    else:
        out['native_composite']=native
        card=dict(out.setdefault('cards',{}).get('399',{}))
        # ID399 art (resources 623/624) remains independent of action donor.
        card['effect_donor']=246
        damage=plan['actions'][0]['damage']
        if damage is None:card.pop('damage',None)
        else:card['damage']=damage
        out['cards']['399']=card
    verify_project_binding(out)
    return out,audit
