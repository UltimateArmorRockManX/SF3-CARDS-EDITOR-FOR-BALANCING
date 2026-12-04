"""M23: offline, strictly non-native battle state/conditional effect planner.

No ROM mutation, no ARM9 handler discovery, no automatic collision proof.
Purpose: reproduce source hypotheses as executable *test plans* with provenance.
All damage estimates require caller-supplied successful hit observations.
"""
from __future__ import annotations

from collections import Counter
from copy import deepcopy
from dataclasses import dataclass
from typing import Any

SCHEMA = 'sf3-m23-battle-state-preview-v1'
MAX_ID = 406  # existing research scope, NOT a proven mod-ID engine limit
FAMILIES = {
    'bushido': frozenset((96, 97, 98, 304)),
    'queen_virgo': frozenset((160, 161, 162, 363)),
    'jack_corvus': frozenset((163, 164, 165, 364)),
    'smile_coin': frozenset((39, 40, 41, 285)),
    'wingblade': frozenset((196,)),
}


def _ids(values: Any, field: str) -> list[int]:
    if not isinstance(values, list) or len(values)>30 or any(type(x) is not int or not 1 <= x <= MAX_ID for x in values):
        raise ValueError(f'{field}: must be list of max 30 card IDs 1..{MAX_ID}')
    return values


def validate_snapshot(data: dict[str, Any]) -> dict[str, Any]:
    if not isinstance(data, dict):raise ValueError('snapshot must be an object')
    s=deepcopy(data)
    for key in ('visible_ids','selected_ids'):_ids(s.get(key, []),key)
    visible=Counter(s.get('visible_ids', []))
    selected=Counter(s.get('selected_ids', []))
    if selected - visible:raise ValueError('selected_ids must be a multiset subset of visible_ids')
    if s.get('active_id') is not None:
        a=s['active_id']
        if type(a) is not int or a not in s.get('selected_ids', []):
            raise ValueError('active_id must be one of selected_ids')
    for key in ('user_hp','opponent_hp'):
        n=s.get(key,1000)
        if type(n) is not int or not 0<=n<=9999:raise ValueError(f'{key} must be 0..9999')
    for key in ('field_width','alive_thunderballs'):
        n=s.get(key,3 if key=='field_width' else 0)
        if type(n) is not int or (key=='field_width' and n not in (2,3,4,5,6)) or (key=='alive_thunderballs' and not 0<=n<=9):
            raise ValueError(f'invalid {key}')
    x=s.get('secret_input','')
    if not isinstance(x,str) or len(x)>24 or any(c not in 'LRUDAB' for c in x.upper()):raise ValueError('secret_input must use LRUDAB')
    x=s.get('hold_input','')
    if not isinstance(x,str) or x.upper() not in ('','UP','DOWN','LEFT','RIGHT'):raise ValueError('invalid hold_input')
    n=s.get('frames_since_shield_block')
    if n is not None and (type(n) is not int or not 0<=n<=100_000):raise ValueError('invalid frames_since_shield_block')
    if s.get('last_used') is not None:
        lu=s['last_used']
        if not isinstance(lu,dict) or type(lu.get('id')) is not int or not 1<=lu['id']<=MAX_ID:
            raise ValueError('last_used must have an id')
        if lu.get('owner','self') not in ('self','opponent'):raise ValueError('invalid previous-card owner')
        if not isinstance(lu.get('secret_input',''),str):raise ValueError('previous input must be text')
    s.setdefault('user_hp',1000);s.setdefault('opponent_hp',1000)
    s.setdefault('field_width',3);s.setdefault('secret_input','');s.setdefault('hold_input','')
    s.setdefault('alive_thunderballs',0)
    return s


def family_count(ids: list[int],family: str) -> int:
    return sum(i in FAMILIES[family] for i in ids)


def count_digit_max(hp:int) -> int:
    if type(hp) is not int or not 0<=hp<=9999:raise ValueError('invalid hp')
    return max(Counter(str(hp)).values())


def base_result(rule: str, s: dict[str,Any], source_rows: list[int], *, extra_sources: list[str] | None = None):
    return {
        'rule': rule, 'status':'RESEARCH_PREVIEW_NOT_NATIVE_VERIFIED',
        'source':{'type':'USER_REDACTED_PVP_NOTES','rows':source_rows,'extra_sources':extra_sources or []},
        'active_id':s.get('active_id'), 'branches':[], 'open_questions':[],
        'native_animation_links':[], 'native_collision_verified':False,
    }


def propose(s:dict[str,Any], rule:str, **kw) -> dict[str, Any]:
    x={'branch':rule,'effect_candidate':kw,'status':'SOURCE_HYPOTHESIS_NOT_NATIVE_VERIFIED'}
    return x


def evaluate_snapshot(snapshot:dict[str, Any], *, bushido_count_mode:str='selected', smile_cap_mode:str='both') ->dict[str, Any]:
    """Non-native effect planner; never claims a hit landed or damage occurred."""
    s=validate_snapshot(snapshot)
    if bushido_count_mode != 'selected':raise ValueError('Bushido stack counts only selected battle cards')
    if smile_cap_mode not in ('both','9','12'):raise ValueError('invalid coin cap mode')
    active=s.get('active_id');sel=s.get('selected_ids',[])
    results=[]
    if active is None:
        return {'schema':SCHEMA,'execution_status':'PROJECT_ONLY_NOT_ROM_EXECUTABLE',
                'activation_scope':'SELECTED_FOR_BATTLE_ONLY','snapshot':s,'hypotheses':[],
                'uncertainty_policy':'No active card selected; no conditional effect activated',
                'native_trace_required':True}
    if active in FAMILIES['bushido']:
        r=base_result('bushido_stacking',s,[4]);n=family_count(sel,'bushido')
        tier=1 if n<2 else (2 if n==2 else 3)
        power=(0,50,100)[tier-1]
        r['branches'].append(propose(s,'tier_by_committed_selection',selected_stack_count=n,bonus_per_card_candidate=power,
             range_candidate=('1x1_front','3x1_front','3x2_front')[tier-1],
             attack_properties_candidate=['wind','anti_invisible','remove_barrier_on_contact'] if tier==3 else []))
        r['open_questions']=['Only selected_ids (cards committed to battle) count; merely visible cards do not.',
                             'Wind/barrier removal ordering and per-hit effects still need native collision trace.']
        results.append(r)
    if active in FAMILIES['jack_corvus']:
        r=base_result('jack_queen_interaction',s,[63]);present=family_count(sel,'queen_virgo')>0
        r['branches'].append(propose(s,'virgo_selected' if present else 'no_virgo_selected',
              counterpart_selected_for_battle=present,extra_attack_waves_candidate=1 if present else 0))
        r['open_questions']=['Selection requirement comes from user correction; native handler/timing remains untraced.']
        results.append(r)
    if active in FAMILIES['queen_virgo']:
        r=base_result('virgo_jack_interaction',s,[62]);present=family_count(sel,'jack_corvus')>0
        r['branches'].append(propose(s,'jack_selected' if present else 'no_jack_selected',
              counterpart_selected_for_battle=present,extra_hits_candidate=2 if present else 0))
        results.append(r)
    if active in FAMILIES['smile_coin']:
        r=base_result('smile_coin_hp_digits',s,[],extra_sources=['M22C_GUIDE_ENGLISH_12_VS_JP_9_CONFLICT'])
        n=count_digit_max(s['user_hp'])
        for cap in ([9,12] if smile_cap_mode=='both' else [int(smile_cap_mode)]):
            r['branches'].append(propose(s,f'hit_cap_{cap}',user_hp=s['user_hp'],dominant_digit_frequency=n,
                                            attacks_candidate=min(n*3,cap),hit_limit_hypothesis=cap))
        r['open_questions']=['Disagreement: reported max 9 vs 12. Must test on JP Rev.01.']
        results.append(r)
    if active in FAMILIES['wingblade']:
        r=base_result('wingblade_secret_input',s,[72]);code=s['secret_input'].upper()
        if code=='LLR':
            r['branches'].append(propose(s,'secret_LLR_sword',properties_candidate=['break','anti_invisible'],
                        damage_candidate=None,hit_count_candidate=None))
        elif code=='RRL':
            r['branches'].append(propose(s,'secret_RRL_guns',hit_count_candidate=6,hit_count_conflict='older hypothesis 16',
                           per_hit_damage_candidate=None,properties_candidate=['projectile_through_obstacles']))
        else:r['branches'].append(propose(s,'base_wingblade',no_secret_input_or_unrecognized=True))
        r['open_questions']=['Six vs sixteen shots conflict requires native hit counter trace; not a deterministic damage value.']
        results.append(r)
    # Optional history/field/input mechanisms where native ID mapping remains unresolved:
    alias=str(s.get('card_alias','')).casefold().strip()
    if alias=='madfire':
        r=base_result('madfire_shield_history',s,[23])
        age=s.get('frames_since_shield_block')
        if age is None:
            r['branches'].append(propose(s,'undetermined',required_state='recent_shield_block',attacks_candidate=None))
        else:
            # Duration of buff is unknown: do NOT invent a time threshold.
            r['branches'].append(propose(s,'unknown_buff_duration',frames_since_block=age,
                    attacks_candidate_range=[1,3],pending_duration_trace=True))
        results.append(r)
    if alias=='earth thunder':
        r=base_result('earth_thunder_persistent_projectiles',s,[31]);live=s['alive_thunderballs']
        r['branches'].append(propose(s,'active_entity_cap',alive_before=live,
                      maximum_new_projectiles_candidate=9-live,alive_after_at_most=9,
                      previously_alive_projectiles_not_destroyed=True))
        results.append(r)
    if alias=='sharkattack':
        r=base_result('shark_attack_hold_up',s,[27]);up=s['hold_input'].upper()=='UP'
        r['branches'].append(propose(s,'hold_up' if up else 'normal',mode_candidate='adjacent_columns' if up else 'same_column',
                                  regular_count_candidate=({3:1,4:2,5:3}.get(s['field_width'])),
                                  field_width=s['field_width']))
        results.append(r)
    if alias=='card revive':
        r=base_result('card_revive_wingblade',s,[51]);last=s.get('last_used')
        if last and last['id']==196:
            r['branches'].append(propose(s,'revive_wingblade',owner=last.get('owner','self'),
                     secret_input_replay_candidate=last.get('secret_input','') if last.get('owner','self')=='self' else None,
                     replay_bonus_candidate=last.get('owner','self')=='self'))
        else:r['branches'].append(propose(s,'non_wingblade_or_no_history',bonus_unknown=True))
        results.append(r)
    return {'schema':SCHEMA,'execution_status':'PROJECT_ONLY_NOT_ROM_EXECUTABLE','activation_scope':'SELECTED_FOR_BATTLE_ONLY',
            'snapshot':s, 'hypotheses':results,
            'uncertainty_policy':'Community observations and external guides are candidates; no hit/damage proof',
            'native_trace_required':True}


def validate_composition(definition:dict) -> dict:
    """Validate composable phases with explicit timelines; never assert native animation mappings."""
    if not isinstance(definition,dict) or definition.get('schema')!='sf3-m23-composition-v1':
        raise ValueError('unsupported composition schema')
    phases=definition.get('phases')
    if not isinstance(phases,list) or not 1<=len(phases)<=32:raise ValueError('1..32 phases required')
    ids=set();out=[]
    for i,p in enumerate(phases):
        if not isinstance(p,dict) or not isinstance(p.get('key'),str) or not p['key'] or p['key'] in ids:
            raise ValueError(f'invalid/duplicate phase key {i}')
        ids.add(p['key'])
        for field in ('start_frame','duration_frames','hit_count_candidate'):
            n=p.get(field)
            if type(n) is not int or n< (0 if field=='start_frame' else 1) or n>100000:
                raise ValueError(f'{field} invalid in {p["key"]}')
        donor=p.get('donor_card_id')
        if donor is not None and (type(donor) is not int or not 1<=donor<=397):raise ValueError('invalid donor card ID')
        mid=p.get('motion_index_candidate')
        if mid is not None and (type(mid) is not int or not 0<=mid<1749):raise ValueError('invalid motion index')
        n=p.get('damage_per_hit_candidate')
        if n is not None and (type(n) is not int or not 0<=n<=65535):raise ValueError('invalid per-hit candidate damage')
        if not isinstance(p.get('properties_candidate',[]),list) or not all(isinstance(x,str) for x in p.get('properties_candidate',[])):
            raise ValueError('properties must be list[str]')
        out.append(deepcopy(p))
    return {'schema':'sf3-m23-composition-plan-v1', 'status':'RESEARCH_PROJECT_ONLY_NOT_ROM_EXECUTABLE',
            'phases':sorted(out,key=lambda r:(r['start_frame'],r['key'])),
            'phase_count':len(out),
            'candidate_total_hit_slots':sum(r['hit_count_candidate'] for r in out),
            'candidate_max_raw_damage':sum((r['damage_per_hit_candidate'] or 0)*r['hit_count_candidate'] for r in out),
            'candidate_motion_indices':sorted({r['motion_index_candidate'] for r in out if r.get('motion_index_candidate') is not None}),
            'limits':['Animation IDs are unverified with respect to donor cards.',
                      'Hit slots do not guarantee any hit or HP damage.',
                      'No ROM/ARM9 changes, custom animation dispatcher or native collision hooks.']}


def damage_from_observed_hits(plan:dict, observations: dict[str,list[bool]]) ->dict:
    """Calculator only: true/false hit confirmations provided by a human or native trace."""
    if plan.get('schema')!='sf3-m23-composition-plan-v1':raise ValueError('invalid plan')
    out=[];total=0
    keys={p['key'] for p in plan['phases']}
    if set(observations)!=keys:raise ValueError('need explicit observations for every phase')
    for p in plan['phases']:
        flags=observations[p['key']]
        if not isinstance(flags,list) or len(flags)!=p['hit_count_candidate'] or any(type(x) is not bool for x in flags):
            raise ValueError('one observed bool per candidate hit required')
        if p.get('damage_per_hit_candidate') is None and any(flags):
            raise ValueError('unknown damage cannot be counted as zero')
        subtotal=sum(flags)*(p.get('damage_per_hit_candidate') or 0);total+=subtotal
        out.append({'key':p['key'],'landed_hits':sum(flags),'candidate_hits':len(flags),'raw_damage_sum':subtotal})
    return {'schema':'sf3-m23-observation-calculation-v1','raw_damage_if_reported_hits_are_true':total,
            'phases':out,'caveat':'No defense, resistance, protection, combo, flinch or noise calculations included. Observations must come from external confirmation.'}

OPS={'all','any','not','selected_family_min','secret_input_is',
     'hold_input_is','hp_digit_frequency_min','field_width_max','last_used_id','opponent_invisible'}


def condition_matches(expr:dict|None, snapshot:dict, depth:int=0) ->bool:
    """Constrained, data-only conditional DSL for preview branches (no eval/code)."""
    if expr is None:return True
    if depth>8:raise ValueError('condition nesting too deep')
    if not isinstance(expr,dict) or len(expr)!=1:raise ValueError('condition must contain exactly one operator')
    op,val=next(iter(expr.items()))
    if op=='visible_family_min':raise ValueError('Deprecated visible_family_min: only selected_family_min may trigger effects')
    if op not in OPS:raise ValueError(f'unsupported operator {op}')
    if op in ('all','any'):
        if not isinstance(val,list) or not 1<=len(val)<=16:raise ValueError('invalid condition list')
        bits=[condition_matches(x,snapshot,depth+1) for x in val]
        return all(bits) if op=='all' else any(bits)
    if op=='not':return not condition_matches(val,snapshot,depth+1)
    if op=='selected_family_min':
        if not isinstance(val,dict) or set(val)!={'family','count'} or val['family'] not in FAMILIES or type(val['count']) is not int or not 0<=val['count']<=30:
            raise ValueError('family condition expects family/count')
        return family_count(snapshot.get('selected_ids',[]),val['family'])>=val['count']
    if op in ('secret_input_is','hold_input_is'):
        if not isinstance(val,str) or len(val)>24:raise ValueError('invalid input match')
        return str(snapshot.get('secret_input' if op=='secret_input_is' else 'hold_input','')).upper()==val.upper()
    if op=='hp_digit_frequency_min':
        if type(val) is not int or not 1<=val<=4:raise ValueError('invalid hp frequency')
        return count_digit_max(snapshot['user_hp'])>=val
    if op=='field_width_max':
        if type(val) is not int or not 2<=val<=6:raise ValueError('invalid field width')
        return snapshot['field_width']<=val
    if op=='last_used_id':
        if type(val) is not int or not 1<=val<=MAX_ID:raise ValueError('invalid last ID')
        return bool(snapshot.get('last_used')) and snapshot['last_used']['id']==val
    if op=='opponent_invisible':
        if type(val) is not bool:raise ValueError('invalid invisible status')
        return bool(snapshot.get('opponent_invisible',False)) is val
    raise AssertionError(op)


def evaluate_composition(definition:dict,snapshot:dict)->dict:
    """Show which *research timeline* branches would activate under given state."""
    plan=validate_composition(definition);s=validate_snapshot(snapshot)
    matched=[];omitted=[]
    for phase in plan['phases']:
        if condition_matches(phase.get('when'),s):matched.append(phase)
        else:omitted.append({'phase':phase['key'],'reason':'unmatched preview condition'})
    active={**definition,'phases':matched}
    # The validator needs at least one phase, but zero branches is a valid outcome.
    if matched:
        projected=validate_composition(active)
    else:
        projected={'schema':'sf3-m23-composition-plan-v1','status':'RESEARCH_PROJECT_ONLY_NOT_ROM_EXECUTABLE',
                   'phases':[],'phase_count':0,'candidate_total_hit_slots':0,'candidate_max_raw_damage':0,
                   'candidate_motion_indices':[],'limits':plan['limits']}
    projected['skipped_phases']=omitted
    projected['snapshot']=s
    return projected
