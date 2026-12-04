"""M22: read-only, evidence-aware catalog of native SF3 card descriptors and motion assets.

This is NOT a combat effect dispatcher or a card-to-motion mapping. Asset indices in
motions.bin are NOT Battle Card IDs. No save/ROM mutation is performed here.
"""
from __future__ import annotations

from collections import Counter, defaultdict
import csv
import hashlib
import json
import re
from pathlib import Path
from typing import Any

from editor_core import NDS, SFArc, CardEffectCandidate, CardVisualStats, decode_text, codec, get_script
from editor_core import read_group, offsets, sha, verify_rom

MOTIONS = 'datbin/com/motions.bin'
MODELS = 'datbin/com/models.bin'
KNOWN_ANIMATION_CONTAINERS = {
    b'BCA0': ('joint_animation', '.nsbca', b'JNT0'),
    b'BTA0': ('texture_transform_animation', '.nsbta', b'SRT0'),
    b'BTP0': ('texture_pattern_animation', '.nsbtp', b'PAT0'),
    b'BMA0': ('material_animation', '.nsbma', b'MAT0'),
    b'BVA0': ('visibility_animation', '.nsbva', b'VIS0'),
}


def motion_type(payload: bytes) -> dict[str, Any]:
    """Describe only verified Nintendo container headers; don't infer attack semantics."""
    magic = payload[:4]
    info = KNOWN_ANIMATION_CONTAINERS.get(magic)
    if info is None:
        return {'magic': magic.hex(), 'kind': 'unclassified', 'extension': '.bin',
                'header_valid': False, 'container_size': None, 'block_magic': None}
    kind, ext, block = info
    size = int.from_bytes(payload[8:12], 'little') if len(payload) >= 12 else None
    block_magic = payload[0x14:0x18] if len(payload) >= 0x18 else b''
    valid = (len(payload) >= 0x18 and payload[4:6] == b'\xff\xfe'
             and payload[6:8] == b'\x01\x00' and size == len(payload)
             and block_magic == block)
    return {'magic': magic.decode('ascii'), 'kind': kind, 'extension': ext,
            'header_valid': bool(valid), 'container_size': size,
            'block_magic': block_magic.decode('ascii', 'replace') if block_magic else None}


def embedded_identifiers(payload: bytes) -> list[str]:
    """ASCII tokens embedded near container headers (not verified human-readable names).

    These strings help search e.g. pl000/shl/efc but are NOT proof of card ownership.
    """
    if motion_type(payload)['kind'] == 'unclassified':
        return []
    tokens=re.findall(rb'[A-Za-z][A-Za-z0-9_]{4,15}', payload[:256])
    found=[]
    for token in tokens:
        if not (b'_' in token or re.match(rb'[a-z]{2,6}\d\d',token)):
            continue
        if token[:4] in (b'JNT0',b'BCA0',b'BTA0',b'SRT0',b'BTP0',b'PAT0',b'MAT0'):
            continue
        name=token.decode('ascii','ignore')
        if name not in found:
            found.append(name)
    return found[:12]


def _make_motion_row(index: int, entry) -> dict[str, Any]:
    classified = motion_type(entry.payload) if not entry.compressed else motion_type(b'')
    return {'motion_index': index, 'kind': classified['kind'], 'magic': classified['magic'],
            'extension': classified['extension'], 'header_valid': classified['header_valid'],
            'container_size': classified['container_size'], 'block_magic': classified['block_magic'],
            'raw_size': entry.raw_size, 'stored_size': len(entry.payload),
            'compressed': entry.compressed, 'sha256': sha(entry.payload),
            'embedded_identifiers': '|'.join(embedded_identifiers(entry.payload)) if not entry.compressed else '',
            'card_link_status': 'NOT_MAPPED', 'origin_game': 'UNKNOWN',
            'combat_hitbox': 'UNKNOWN', 'attack_timing': 'UNKNOWN'}


def motion_index(data: bytes) -> list[dict[str, Any]]:
    verify_rom(data)
    arc = SFArc(NDS(data).get_file(MOTIONS))
    return [_make_motion_row(i, e) for i, e in enumerate(arc.entries)]


def raw_motion(data: bytes, index: int) -> tuple[bytes, dict[str, Any]]:
    """Read-only extraction of one existing asset; no claims about its in-game owner."""
    verify_rom(data)
    arc = SFArc(NDS(data).get_file(MOTIONS))
    if not isinstance(index, int) or isinstance(index, bool) or not 0 <= index < len(arc.entries):
        raise ValueError('motion_index outside archive bounds')
    entry = arc.entries[index]
    row = _make_motion_row(index, entry)
    if row['kind'] == 'unclassified' or not row['header_valid']:
        raise ValueError('Only validated animation containers can be exported as standalone assets')
    return entry.payload, row


def card_index(data: bytes) -> list[dict[str, Any]]:
    code = verify_rom(data)
    c = codec()
    _a, _raw, dec, count = read_group(data, 'datbin/jpn/mess_static.bin', 15)
    if count != 407:
        raise ValueError('Name table does not match JP Rev.01')
    rows=[]
    for id_ in range(1,398):
        a,b=offsets(code,id_)
        v=CardVisualStats.parse(data[a:a+16])
        e=CardEffectCandidate.parse(data[b:b+8])
        rows.append({'card_id':id_, 'name':decode_text(c,get_script(dec,id_)),
                     'damage':v.base_damage, 'element_candidate':v.primary_element,
                     'visual_flags_hex':f'{v.flags:04X}',
                     'art_resource_index':v.image_index, 'palette_resource_index':v.palette_index,
                     'effect_signature':sha(e.raw)[:16], 'effect_raw_hex':e.raw.hex(),
                     'attack_type_candidate':e.attack_type_candidate,
                     'effect_variable_candidate':e.effect_variable_candidate,
                     'effect_sublevel_candidate':e.sublevel_and_unknown & 15,
                     'hidden_input_status':'UNKNOWN', 'per_hit_effect_status':'UNKNOWN',
                     'motion_links':[], 'card_to_motion_mapping':'NOT_ESTABLISHED'})
    return rows


def group_cards(cards: list[dict[str, Any]]) -> dict[str, Any]:
    """Rows with same attack-type byte may have totally different behavior."""
    by_type=defaultdict(list); by_full=defaultdict(list)
    for c in cards:
        by_type[c['attack_type_candidate']].append(c['card_id'])
        by_full[c['effect_raw_hex']].append(c['card_id'])
    return {'attack_type_groups':[
                {'candidate_byte': f'0x{k:02X}', 'count':len(ids), 'card_ids':ids}
                for k,ids in sorted(by_type.items())],
            'exact_effect_groups':[
                {'raw_effect_hex':raw, 'count':len(ids), 'card_ids':ids}
                for raw,ids in sorted(by_full.items())],
            'caveat':'Grouping only; attack type != animation ID or unique effect handler'}


def summarize(cards: list[dict[str, Any]], motions: list[dict[str, Any]]) -> dict[str, Any]:
    kinds=Counter(x['kind'] for x in motions)
    valid=Counter(x['kind'] for x in motions if x['header_valid'])
    dupe=Counter(x['sha256'] for x in motions)
    group=group_cards(cards)
    return {'schema':'sf3-m22-effect-inventory-v1', 'native_card_rows':len(cards),
            'motion_archive_entries':len(motions), 'motion_kind_counts':dict(sorted(kinds.items())),
            'validated_container_kind_counts':dict(sorted(valid.items())),
            'distinct_motion_payloads':len(dupe),
            'duplicate_payload_entries':sum(n-1 for n in dupe.values()),
            'candidate_attack_type_group_count':len(group['attack_type_groups']),
            'distinct_effect_rows':len(group['exact_effect_groups']),
            'card_to_motion_links_verified':0,
            'scope':'Only SF3 JP Rev.01 M13 source; includes motions for entire game, not just cards',
            'limits':['No inferred card→animation link', 'No native multi-effect execution',
                      'No assumption of old-game origin', 'No custom hidden-input handler',
                      'No proof every motion can be used during battle']}


def cross_variant(first: bytes, second: bytes) -> dict[str, Any]:
    a=verify_rom(first);b=verify_rom(second)
    if {a,b} != {'CRBJ','CRRJ'}:raise ValueError('Expected one BA and one RJ')
    result={'game_codes':[a,b]}
    for field,path in [('motions',MOTIONS),('models',MODELS),('cards_asset_bank','datbin/com/card.bin')]:
        x=SFArc(NDS(first).get_file(path)).entries
        y=SFArc(NDS(second).get_file(path)).entries
        result[field]={'count_a':len(x),'count_b':len(y),
                       'different_indices':[i for i,(p,q) in enumerate(zip(x,y))
                                            if p.payload != q.payload or p.raw_size != q.raw_size
                                            or p.compressed != q.compressed],
                       'different_count_plus_length':abs(len(x)-len(y))}
    p,q=card_index(first),card_index(second)
    result['card_descriptor_difference_ids']=[x['card_id'] for x,y in zip(p,q)
                if x['effect_raw_hex']!=y['effect_raw_hex'] or x['damage']!=y['damage']
                or x['art_resource_index']!=y['art_resource_index']]
    return result


def export_indexes(data: bytes, folder: Path, *, compare_data: bytes | None=None) -> dict[str, Any]:
    """Only exported JSON/CSV; never export copyrighted animation bytes by default."""
    verify_rom(data)
    folder=Path(folder);folder.mkdir(parents=True,exist_ok=True)
    cards=card_index(data); models=model_index(data)
    motions=candidate_model_links(motion_index(data),models)
    summary=summarize(cards,motions)
    summary['model_archive_entries']=len(models)
    summary['model_kind_counts']=dict(sorted(Counter(r['kind'] for r in models).items()))
    summary['string_only_motion_model_candidate_count']=sum(bool(r['candidate_model_indices']) for r in motions)
    summary['verified_motion_model_links']=0
    summary['asset_families']=len(asset_family_summary(motions,models))
    summary['source_rom_sha256']=sha(data)
    summary['source_game_code']=NDS(data).game_code
    group=group_cards(cards)
    paths={'card_effect_catalog':'CARD_EFFECT_CATALOG.json',
           'effect_groups':'EFFECT_GROUPS.json',
           'motion_index':'MOTION_INDEX.csv',
           'model_index':'MODEL_INDEX.csv',
           'family_summary':'ASSET_FAMILIES.csv',
           'summary':'M22_INVENTORY_SUMMARY.json'}
    def jsonfile(name, obj):
        (folder/name).write_text(json.dumps(obj,indent=2,ensure_ascii=False),encoding='utf-8')
    jsonfile(paths['card_effect_catalog'],cards)
    jsonfile(paths['effect_groups'],group)
    jsonfile(paths['summary'],summary)
    with (folder/paths['motion_index']).open('w',newline='',encoding='utf-8-sig') as f:
        w=csv.DictWriter(f,fieldnames=list(motions[0]))
        w.writeheader();w.writerows(motions)
    with (folder/paths['model_index']).open('w',newline='',encoding='utf-8-sig') as f:
        w=csv.DictWriter(f,fieldnames=list(models[0]));w.writeheader();w.writerows(models)
    families=asset_family_summary(motions,models)
    with (folder/paths['family_summary']).open('w',newline='',encoding='utf-8-sig') as f:
        w=csv.DictWriter(f,fieldnames=list(families[0]));w.writeheader();w.writerows(families)
    if compare_data is not None:
        cv=cross_variant(data,compare_data)
        jsonfile('BA_RJ_VARIANT_COMPARISON.json',cv)
        paths['compare']='BA_RJ_VARIANT_COMPARISON.json'
    return {'summary':summary,'files':paths}


def asset_family_summary(motions: list[dict], models: list[dict]) -> list[dict]:
    by_family=defaultdict(list)
    bmd_count=Counter()
    for m in models:
        if m['kind']!='3d_model':continue
        name=m['embedded_primary_identifier']
        prefix=re.match(r'[a-z]+',name)
        if prefix:bmd_count[prefix.group(0)]+=1
    for motion in motions:
        name=motion.get('embedded_identifiers','').split('|')[0]
        prefix=re.match(r'[a-z]+',name)
        fam=prefix.group(0) if prefix else 'UNLABELED'
        by_family[fam].append(motion)
    return [{'family_prefix':fam,'motion_count':len(rows),
             'validated_motion_containers':sum(r['header_valid'] for r in rows),
             'unique_payloads':len({r['sha256'] for r in rows}),
             'candidate_model_string_matches':sum(bool(r.get('candidate_model_indices')) for r in rows),
             'model_bank_3d_count_with_same_prefix':bmd_count.get(fam,0),
             'card_assignments_verified':0,
             'semantic_note':'Filename-prefix grouping only; NOT confirmed as a battle effect'}
            for fam,rows in sorted(by_family.items(),key=lambda item:(-len(item[1]),item[0]))]


def example_composition() -> dict[str, Any]:
    """A DESIGN SPEC ONLY. Not a ROM patch. All example motion links left blank."""
    return {'schema':'sf3-m22-composition-draft-v1','status':'PROJECT_ONLY_NOT_EXECUTABLE',
            'target_card_id':400,
            'phases':[
                {'phase_id':'opening','donor_card_id':196,'motion_indices':[],
                 'trigger':'on_card_use', 'input_sequence':None, 'wait_frames':0,
                 'hit_design':[{'damage':100,'element':'unknown','status':'unknown',
                                'collision_rule':'actual_hit_only'}]},
                {'phase_id':'followup','donor_card_id':1,'motion_indices':[],
                 'trigger':'after_previous_phase', 'input_sequence':'LLR', 'wait_frames':12,
                 'hit_design':[{'damage':50,'element':'unknown','status':'unknown',
                                'collision_rule':'actual_hit_only'}]}
            ], 'runtime_supported':False,
            'notes':'M22 draft: no card-to-motion mapping, 3D skeleton compatibility, or hitbox dispatcher yet.'}


def validate_composition(plan: dict[str, Any], motion_count: int=1749) -> None:
    if not isinstance(plan,dict) or plan.get('schema')!='sf3-m22-composition-draft-v1':
        raise ValueError('Unknown composition schema')
    if plan.get('status')!='PROJECT_ONLY_NOT_EXECUTABLE' or plan.get('runtime_supported') is not False:
        raise ValueError('M22 cannot compile or declare custom effect runtime')
    if not isinstance(plan.get('target_card_id'),int) or not 1 <= plan['target_card_id'] <= 406:
        raise ValueError('Target outside supported Card Studio ID range')
    phases=plan.get('phases')
    if not isinstance(phases,list) or not 1<=len(phases)<=64:raise ValueError('Require 1..64 phases')
    used=set()
    for phase in phases:
        if not isinstance(phase,dict) or not isinstance(phase.get('phase_id'),str) or not phase['phase_id']:
            raise ValueError('Invalid phase ID')
        if phase['phase_id'] in used:raise ValueError('Duplicate phase ID')
        used.add(phase['phase_id'])
        donor=phase.get('donor_card_id')
        if type(donor) is not int or not 1<=donor<=397:raise ValueError('Donor must be native 1..397')
        seq=phase.get('input_sequence')
        if seq is not None and (not isinstance(seq,str) or len(seq)>16 or any(c not in 'UDLRABXY' for c in seq)):
            raise ValueError('Input sequence must be DS buttons, max 16')
        if type(phase.get('wait_frames')) is not int or not 0<=phase['wait_frames']<=3600:
            raise ValueError('Invalid wait frames')
        ids=phase.get('motion_indices')
        if not isinstance(ids,list) or any(type(i) is not int or i<0 or i>=motion_count for i in ids):
            raise ValueError('Motion index outside verified asset bank')
        hits=phase.get('hit_design')
        if not isinstance(hits,list) or not 1<=len(hits)<=32:raise ValueError('Invalid hit design')
        for hit in hits:
            if not isinstance(hit,dict) or type(hit.get('damage')) is not int or not 0<=hit['damage']<=65535:
                raise ValueError('Damage must be 0..65535')
            if hit.get('collision_rule') != 'actual_hit_only':
                raise ValueError('Damage only on confirmed actual hit')

# M22-B candidate joins based on native embedded string tokens, never verified
# code pointers or guaranteed skeleton/model compatibility.
from nitro_lz11 import decompress_lz11


def model_index(data: bytes) -> list[dict[str, Any]]:
    verify_rom(data)
    records=SFArc(NDS(data).get_file(MODELS)).entries
    rows=[]
    for i,e in enumerate(records):
        if not e.payload:
            raw=b''
        else:
            raw=decompress_lz11(e.payload) if e.compressed else e.payload
        if len(raw)!=e.raw_size:
            raise ValueError(f'models.bin entry {i} LZ11 size mismatch')
        magic=raw[:4].decode('ascii','replace') if len(raw)>=4 else ''
        if magic not in ('BMD0','BTX0'):
            kind='unclassified'
        else:
            kind='3d_model' if magic=='BMD0' else 'texture_bank'
        # These are guessed ASCII labels embedded in the first resource header.
        # Never interpret as a pointer into motion indices or a playable card.
        tok=re.findall(rb'[a-z][a-z0-9_]{3,15}',raw[:512])
        names=[n.decode('ascii') for n in tok if n[:3]!=b'pol']
        primary=names[0] if names else ''
        rows.append({'model_index':i,'kind':kind,'magic':magic,
                     'embedded_primary_identifier':primary,
                     'compressed_in_rom':bool(e.compressed),'unpacked_size':len(raw),
                     'sha256_unpacked':sha(raw),
                     'motion_link_status':'STRING_CANDIDATE_ONLY'})
    return rows


def candidate_model_links(motions: list[dict], models: list[dict]) -> list[dict]:
    """Populate a *string-only* same-prefix candidate list; not runtime tracing."""
    candidates=defaultdict(list)
    for m in models:
        if m['kind']!='3d_model':continue
        ident=m['embedded_primary_identifier'].split('_')[0]
        if ident:candidates[ident].append(m['model_index'])
    annotated=[]
    for motion in motions:
        possible=[]
        for ident in motion.get('embedded_identifiers','').split('|')[:3]:
            root=ident.split('_')[0]
            possible.extend(candidates.get(root,[]))
        row={**motion,'candidate_model_indices': '|'.join(str(i) for i in sorted(set(possible))),
             'model_link_method':'EMBEDDED_STRING_EQUALITY_UNVERIFIED' if possible else 'NONE'}
        annotated.append(row)
    return annotated
