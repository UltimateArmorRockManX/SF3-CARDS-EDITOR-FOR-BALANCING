"""M22-B SF3 conditional-card research.  Pure, offline, read-only draft logic.

Predictions below are *reference hypotheses*, not ROM-engine patches or verified
per-hit battle outcomes.  The ROM/card/save is never read or modified here.
"""
from __future__ import annotations
from dataclasses import dataclass, asdict
import json
from pathlib import Path

BUSHIDO = frozenset((96, 97, 98, 304))
VIRGO = frozenset((160, 161, 162, 363))
CORVUS = frozenset((163, 164, 165, 364))
BASE_DAMAGE = {96:110,97:140,98:170,304:200,160:60,161:80,162:100,363:120,
               163:150,164:180,165:300,364:380}
FAMILIES = {'edogiri':tuple(sorted(BUSHIDO)), 'queen_virgo':tuple(sorted(VIRGO)),
            'jack_corvus':tuple(sorted(CORVUS))}

@dataclass(frozen=True)
class InteractionObservation:
    card_id: int
    family: str
    activation: str
    power_bonus_candidate: int|None
    range_candidate: str|None
    animation_change_candidate: str|None
    properties_candidate: tuple[str,...]
    confidence: str = 'SOURCE_SUPPORTED_NOT_NATIVE_TRACED'


def parse_ids(raw: str) -> list[int]:
    """Comma/space-delimited card IDs. Duplicates represent real selected copies."""
    if not raw.strip():return []
    tokens=raw.replace(',', ' ').split()
    if len(tokens)>30:raise ValueError('Maximum 30 card entries per research input')
    out=[]
    for t in tokens:
        if not t.isdecimal():raise ValueError(f'Not a decimal card ID: {t}')
        v=int(t)
        if not 1<=v<=406:raise ValueError(f'ID out of supported research range: {v}')
        out.append(v)
    return out


def evaluate(visible:list[int], selected:list[int]) -> dict:
    """Reference predictions for Custom Screen snapshot; no game-engine emulation.

    visible is the full Custom Screen snapshot *before* confirming selections.
    selected contains cards CONFIRMED for battle, in selection order, and must be a multiset subset. A merely visible card never activates a conditional effect.
    """
    if not isinstance(visible,list) or not isinstance(selected,list):
        raise TypeError('visible/selected must be ID lists')
    parse_ids(','.join(map(str,visible)))
    parse_ids(','.join(map(str,selected)))
    if len(visible)>30 or len(selected)>30:raise ValueError('Too many cards')
    remaining=list(visible)
    for i in selected:
        if i not in remaining:raise ValueError(f'Selected card {i} not present in screen snapshot')
        remaining.remove(i)
    bcount=sum(i in BUSHIDO for i in selected)
    virgo_selected=any(i in VIRGO for i in selected)
    corvus_selected=any(i in CORVUS for i in selected)
    predictions=[]
    for i in selected:
        if i in BUSHIDO:
            bonus=50*min(2,max(0,bcount-1))
            r='1x1_front' if bcount<=1 else ('3x1_front' if bcount==2 else '3x2_front')
            props=('anti_invisible','wind','barrier_removal','aura_removal') if bcount>=3 else ()
            predictions.append(InteractionObservation(i,'edogiri','selected_family_count',bonus,r,
                'range_and_coverage_change',props))
        elif i in VIRGO:
            predictions.append(InteractionObservation(i,'queen_virgo','opposite_family_selected_into_battle',
                None,None,'water_dragon_6_segments' if corvus_selected else 'water_dragon_base_4_segments',()))
        elif i in CORVUS:
            predictions.append(InteractionObservation(i,'jack_corvus','opposite_family_selected_into_battle',
                None,None,'two_fire_waves' if virgo_selected else 'one_fire_wave',()))
    return {
        'schema':'sf3-m22b-conditional-preview-v1',
        'execution_status':'PROJECT_ONLY_NOT_EXECUTABLE',
        'screen_snapshot':visible,'selection_order':selected,'activation_scope':'SELECTED_FOR_BATTLE_ONLY',
        'edogiri_selected_count':bcount,'virgo_selected':virgo_selected,'corvus_selected':corvus_selected,
        'predictions':[asdict(p) for p in predictions],
        'caveats':[
          'Native handler, exact timing, collision count and HP have not been traced.',
          'Edogiri at 3+ selected has anti-invisible and Wind (barrier/aura removal); it does NOT grant player Invincible.',
          'Damage bonus is candidate for each selected Edogiri; damage is applied only on actual collision.',
          'Corvus/Virgo boost requires counterpart selected into battle; merely visible on Custom Screen is insufficient. User correction; native handler untraced.',
          'A Japanese reference says >=3 selected uses the same +100/3x2 tier; 4+ cards remain untested in native runtime.',
          'Galaxy Advances and card IDs beyond ROM catalog are not resolved.'
        ]}

def save_draft(path:Path,report:dict):
    path=Path(path)
    path.write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
