"""Allocated source programs independent of the experimental two-phase chain.

Only explicitly mapped BA families/variants are accepted. Source-row ordering
uses the native action counter where verified, never accepted-contact counts.
The actor+8 guard is adjacency to PLAYER in the native object list, not an
ownership field. Other allocation topologies can be skipped; generalized source
provenance is not established by the currently accepted controls.
"""
from copy import deepcopy
import hashlib
import json
import struct
from native_composite import M13_BA, CAVE, CAVE_SIZE, overlay8, thumb_bl
from native_per_hit import validate_hit, effect_rows, FLAG_FIELDS
from native_module import (compile_source, append_reserved_image, ARENA_HI, ARENA_HI_LITERAL,
                           FS_LOAD_OVERLAY, OV8_CTOR_SLOT, DEFAULT_RESERVE)
from native_direct_sources import DEFINITIONS as DIRECT_SOURCES,context_guards as direct_source_guards
from native_power_variants import BASE_DONORS as POWER_VARIANT_BASES
from native_parent_source import DEFINITIONS as PARENT_SOURCES

STATUS = 'EXPERIMENTAL_NATIVE_SOURCE_PROGRAM'
MODE = 'm23_source_programs'
FAMILIES = {
    'piranha':dict(hook=0x02138eec,vtable=0x0219b5f4,captured_only=True,piranha_lineage=True,library_gate='piranha_source_backend'),
    'count_bomb':dict(hook=0x0214dff0,vtable=0x0217e09c,captured_only=True,count_bomb_lineage=True,library_gate='count_bomb_source_backend'),
    'break_count_bomb':dict(hook=0x0214dff0,vtable=0x0217e09c,captured_only=True,count_bomb_lineage=True,renderer_family='count_bomb',library_gate='count_bomb_source_backend'),
    'cannon': dict(hook=0x0213ef2c, vtable=0x0217d464),
    'slash': dict(hook=0x0214dff0, vtable=0x0217e09c),
    'mini_grenade': dict(hook=0x0214f1f0, vtable=0x0217e294, phase_rows=True),
    'drill_arm': dict(hook=0x0214dff0, vtable=0x0217e09c, controller_emissions=True),
    'air_spread': dict(hook=0x0213ef2c, vtable=0x0217d464, phase_rows=True),
    'windy_attack': dict(hook=0x0214dff0, vtable=0x0217e09c, factory_role_rows=True),
    'hammer': dict(hook=0x0214dff0, vtable=0x0217e09c, factory_role_rows=True,library_gate='hammer_source_backend'),
    'jet': dict(hook=0x0214dff0,vtable=0x0217e09c,motion_source_rows=True,captured_only=True,library_gate='jet_motion_source_backend'),
    'flash_spear':dict(hook=0x0214dff0,vtable=0x0217e09c,cast_counter_rows=True,captured_only=True,library_gate='flash_spear_source_backend'),
    'dance':dict(hook=0x0214dff0,vtable=0x0217e09c,cast_counter_rows=True,cast_clock_rows=True,captured_only=True,library_gate='dance_clock_source_backend'),
    'thousand_kick':dict(hook=0x0214dff0,vtable=0x0217e09c,cast_counter_rows=True,native_stage_timer_rows=True,
        captured_only=True,library_gate='thousand_kick_source_backend'),
    'beast_swing': dict(hook=0x0214dff0, vtable=0x0217e09c, indirect_single_source=True),
    'vulcan_seed': dict(hook=0x0216f52c, vtable=0x02181dd0, constructor_ordinal=True),
    'bubble_hook': dict(hook=0x0215777e, vtable=0x0217f9b4, controller_phase_emissions=True),
}
FAMILIES.update({name:dict(hook=d['hook'],vtable=d['vtable'],captured_only=True,library_gate='wave_source_backend',
    **{feature:True for feature in ('conditional_child_rows','phase_rows','native_epoch_rows','motion_state_rows','motion_counter_rows','native_factory_index_rows','native_factory_cell_rows','native_overlay_leaf') if d.get(feature)}) for name,d in DIRECT_SOURCES.items()})
FAMILIES.update({name:dict(hook=d['setup'],vtable=d['vtable'],captured_only=True,controller_index_emissions=True,library_gate='parent_source_backend',**({'native_pattern_slot_rows':True} if d.get('pattern_slot_offset') is not None else {})) for name,d in PARENT_SOURCES.items()})
from native_flame_source import DONORS as FLAME_DONORS,context_guards as flame_guards
FAMILIES['flame']=dict(hook=0x021605ba,vtable=0x021808b0,captured_only=True,propagated_cell_rows=True,library_gate='parent_source_backend')
FAMILIES['panel_storm']=dict(hook=0x0213ef2c,vtable=0x0217d464,captured_only=True,storm_panel_rows=True,native_typed_role_rows=True,library_gate='panel_storm_source_backend')
from native_mad_vulcan_source import COUNTS as MAD_COUNTS,context_guards as mad_guards
FAMILIES['mad_vulcan']=dict(hook=0x0213ef2c,vtable=0x0217d464,captured_only=True,shot_counter_rows=True,cast_counter_rows=True,library_gate='mad_vulcan_source_backend')
from native_heavy_dawn_source import DONORS as HEAVY_DONORS,context_guards as heavy_guards
FAMILIES['heavy_dawn']=dict(hook=0x0214dff0,vtable=0x0217e09c,captured_only=True,typed_mixed_parent_rows=True,library_gate='parent_source_backend')
from native_inazuma_head_source import DONORS as HEAD_DONORS,context_guards as head_guards
FAMILIES['inazuma_head']=dict(hook=0x0214dff0,vtable=0x0217e09c,captured_only=True,typed_parent_slash_source=True,library_gate='parent_source_backend')
from native_mu_technology_source import DONORS as MU_DONORS,context_guards as mu_guards
FAMILIES['mu_technology']=dict(hook=0x0213ef2c,vtable=0x0217d464,captured_only=True,cast_counter_rows=True,library_gate='mu_technology_source_backend')
from native_type95_source import DEFINITIONS as TYPE95_SOURCES,DONORS as TYPE95_DONORS,context_guards as type95_guards
from native_missile_source import DEFINITIONS as MISSILE_SOURCES,DONORS as MISSILE_DONORS,context_guards as missile_guards
FAMILIES.update({name:dict(hook=0x02138eec if d.get('primary_tail') else 0x0214dff0,vtable=d.get('primary_tail',{}).get('vtable',0x0217e09c),captured_only=True,type95_profile_lineage=True,native_type95_cell_rows=bool(d.get('native_cell_rows')),library_gate='type95_source_backend') for name,d in TYPE95_SOURCES.items()})
for name,d in TYPE95_SOURCES.items():
    if d.get('native_typed_role_rows'):FAMILIES[name]['native_typed_role_rows']=True
    if d.get('persistent_slash_epochs') or d.get('persistent_tail_groups') or d.get('persistent_tail_epochs') or d.get('persistent_slash_groups'):FAMILIES[name]['phase_rows']=True
    if d.get('primary_tail',{}).get('row_actor_cell'):FAMILIES[name]['native_factory_cell_rows']=True
FAMILIES.update({name:dict(hook=0x2156fc4,vtable=0x217f900,captured_only=True,typed_profile_parent_source=True,
    library_gate='missile_source_backend') for name in MISSILE_SOURCES})
from native_trap_origin import context_guards as origin_guards,validate_bank as origin_bank,regions as origin_regions
from native_bomblyzer import source_guards as bomblyzer_guards
FAMILIES['bomblyzer']=dict(hook=0x214dff0,vtable=0x217e09c,captured_only=True,native_typed_role_rows=True,bomblyzer_rows=True,library_gate='bomblyzer_source_backend')
from native_trap_source import DONORS as TRAP_DONORS,context_guards as trap_guards,validate_banks as trap_bank_guards
FAMILIES.update({name:dict(hook=0x214dff0,vtable=0x217e09c,captured_only=True,
    trap_counter_rows=True,library_gate='trap_counter_source_backend') for name in ('trap_counter','anti_sword_counter')})
FAMILIES['elemental_grenade']=dict(FAMILIES['mini_grenade'],captured_only=True,
    renderer_family='mini_grenade',renderer_phase_rows=[5],library_gate='grenade_variant_source_backend')
FAMILIES['bobo_bomb']=dict(FAMILIES['mini_grenade'],captured_only=True,
    renderer_family='mini_grenade',renderer_phase_rows=[5],library_gate='bobo_bomb_source_backend')
DONORS = {
    **{d:('panel_storm',64,15) for d in (229,230,231)},
    **{d:('piranha',69,76) for d in (220,221,222,316)},
    **{d:('count_bomb',33,1) for d in (45,46,47,287)},
    199:('break_count_bomb',61,1),
    198:('thousand_kick',60,24),
    **{d:('bobo_bomb',51,1) for d in (214,215,216,314)},
    **{d:('elemental_grenade',54,1) for d in (232,233,234)},
    1: ('cannon', 0x0d, 1), 2: ('cannon', 0x0d, 1), 3: ('cannon', 0x0d, 1),
    19: ('slash', 0x10, 1), 20: ('slash', 0x12, 1), 21: ('slash', 0x11, 1),
    236: ('slash', 0x3b, 1), 237: ('slash', 0x3b, 1), 238: ('slash', 0x3b, 1),
    261: ('slash', 0x4a, 3), 262: ('slash', 0x4a, 4),
    263: ('slash', 0x4a, 5), 321: ('slash', 0x4a, 5),
    8: ('mini_grenade', 0x0f, 6),
    9: ('drill_arm', 0x53, 3), 10: ('drill_arm', 0x53, 3), 11: ('drill_arm', 0x53, 3),
    5: ('air_spread', 0x0e, 3), 6: ('air_spread', 0x0e, 3), 7: ('air_spread', 0x0e, 3),
    15: ('windy_attack', 0x52, 2), 16: ('windy_attack', 0x52, 2), 17: ('windy_attack', 0x52, 2),
    4: ('cannon', 0x1f, 1),
    12: ('beast_swing', 0x27, 1), 13: ('beast_swing', 0x27, 1), 14: ('beast_swing', 0x27, 1),
    246: ('vulcan_seed', 0x42, 9),
    22: ('slash', 0x56, 1),
    23: ('slash', 0x13, 1), 24: ('slash', 0x13, 1), 25: ('slash', 0x13, 1),
    48: ('slash', 0x19, 1), 49: ('slash', 0x19, 1), 50: ('slash', 0x19, 1),
    60: ('bubble_hook', 0x1b, 3), 61: ('bubble_hook', 0x1b, 3), 62: ('bubble_hook', 0x1b, 3),
    **{d:('hammer',22,2) for d in [36,37,38,284]},
    **{d:('jet',40,4) for d in [33,34,35,283]},
    **{d:('slash',46,1) for d in [96,97,98,304]},
    **{d:('flash_spear',81,5) for d in [78,79,80,298]},
    272: ('cannon',13,1), 273: ('cannon',31,1),
    **{d:('cannon',55,1) for d in [87,88,89,301]},
    **{d:('cannon',68,1) for d in [28,243,244,245]},
    274: ('air_spread',14,3), 275: ('mini_grenade',15,6),
    **{d:('slash',52,1) for d in [239,240,241]},
    **{d:('slash',53,1) for d in [242,323]},
    279: ('slash',32,1),
    117: ('dance',35,2),118: ('dance',35,3),311: ('dance',35,4),
}
DONORS.update({donor:(name,action,d['source_rows']) for name,d in DIRECT_SOURCES.items() for donor,action in d['donors'].items()})
DONORS.update({donor:DONORS[base] for donor,base in POWER_VARIANT_BASES.items()})
DONORS.update({donor:(name,d['action'],d['rows']) for name,d in PARENT_SOURCES.items() for donor in d['donors']})
from native_additional_variants import DEFINITIONS as ADDITIONAL_VARIANTS,context_guards as additional_variant_guards
DONORS.update({card:(d['family'],d['action'],d['rows']) for card,d in ADDITIONAL_VARIANTS.items()})
DONORS.update({card:('flame',action,12) for card,action in FLAME_DONORS.items()})
DONORS.update({card:('mad_vulcan',41,count) for card,count in MAD_COUNTS.items()})
DONORS.update({card:('heavy_dawn',action,18) for card,action in HEAVY_DONORS.items()})
DONORS.update({card:('inazuma_head',action,1) for card,action in HEAD_DONORS.items()})
DONORS.update({card:('mu_technology',action,3) for card,action in MU_DONORS.items()})
DONORS.update(TYPE95_DONORS)
DONORS.update(MISSILE_DONORS)
DONORS[120]=('bomblyzer',37,6)
DONORS.update(TRAP_DONORS)
CAPTURED_VARIANT_GROUPS={4:'plasma_source_variant_backend',273:'plasma_source_variant_backend',
    **{d:'cannon_parameter_variant_backend' for d in [272,87,88,89,301,28,243,244,245]},
    **{d:'slash_parameter_variant_backend' for d in [22,23,24,25,48,49,50,96,97,98,304,239,240,241,242,323,279]}}
CAPTURED_VARIANT_GROUPS.update({donor:CAPTURED_VARIANT_GROUPS[base] for donor,base in POWER_VARIANT_BASES.items() if base in CAPTURED_VARIANT_GROUPS})
CAPTURED_VARIANT_GROUPS.update({card:'slash_parameter_variant_backend' for card,d in ADDITIONAL_VARIANTS.items() if d['family']=='slash'})
CAPTURED_ONLY_DONORS = set(CAPTURED_VARIANT_GROUPS)
ORIGINAL = 0x02138ea0
CACHE_R3_PRESERVE_ADDRESS=0x0208e6a0
CACHE_R3_PRESERVE_BYTES=bytes.fromhex('00c0a0e3001081e01f00c0e39acf07ee3e0f07ee200080e2010050e1faffffba1eff2fe1')
CACHE_I_ADDRESS=0x0208e6dc
CACHE_I_BYTES=bytes.fromhex('001081e01f00c0e3350f07ee200080e2010050e1fbffffba1eff2fe1')


def row_policy(family):
    if family not in FAMILIES:raise ValueError('Source family is not mapped')
    feature=FAMILIES[family]
    return 'native_source_phase' if feature.get('phase_rows') else 'native_source_role' if feature.get('factory_role_rows') or feature.get('conditional_child_rows') or feature.get('native_factory_index_rows') or feature.get('native_pattern_slot_rows') or feature.get('native_factory_cell_rows') or feature.get('propagated_cell_rows') or feature.get('typed_profile_parent_source') or feature.get('native_typed_role_rows') or feature.get('trap_counter_rows') else 'native_source_ordinal'


def deferred_hooks_required(programs):
    from native_shared_terrain_source import required
    if required(programs):return True
    if any(p['family']=='panel_storm' for p in programs):return True
    if any(FAMILIES[p['family']].get('trap_counter_rows') or FAMILIES[p['family']].get('bomblyzer_rows') for p in programs):return True
    return any(any(FAMILIES[p['family']].get(k) for k in ('constructor_ordinal','controller_phase_emissions','controller_index_emissions','motion_source_rows','cast_counter_rows','conditional_child_rows','native_epoch_rows','motion_state_rows','motion_counter_rows','native_factory_index_rows','native_factory_cell_rows','propagated_cell_rows','shot_counter_rows','typed_mixed_parent_rows','typed_parent_slash_source','type95_profile_lineage','typed_profile_parent_source','count_bomb_lineage','native_overlay_leaf','piranha_lineage')) for p in programs)


def factory_role_context_guards(programs=None):
    from native_factory_roles import context_guards
    return context_guards({'windy_attack'} if programs is None else {p['family'] for p in programs if FAMILIES[p['family']].get('factory_role_rows')})


def slash_parameter_context_guards():
    return [dict(address=a,bytes_hex=b.hex(),kind='native_slash_parameter_profile_and_active_frames') for a,b in [
        (0x0214032a,thumb_bl(0x0214032a,0x02140198)),
        (0x02140602,thumb_bl(0x02140602,0x02140198)),
        (0x02140674,thumb_bl(0x02140674,0x02140198)),
        (0x0214df20,bytes.fromhex('10b50a78041c28300270201c0a8954300280'))]]


def current_values(data,card_id,entry):
    """Recover validated source settings from an edited ROM without sidecars."""
    if entry.get('advanced') is not None:return None
    from native_module import inspect_module
    try:module=inspect_module(data)
    except (AssertionError,KeyError,TypeError) as exc:raise ValueError('Stored source module could not be verified') from exc
    if not module:return None
    programs=module.get('programme_groups',{}).get('source',[]) if module.get('mode')=='m23_native_module_bundle' else module.get('programs',[]) if module.get('mode')==MODE else []
    program=next((p for p in programs if p['card_id']==card_id),None)
    if program is None or entry.get('effect_donor',program['donor_id'])!=program['donor_id']:return None
    advanced=dict(status=STATUS,family=program['family'],multi_hit=dict(hit_policy=row_policy(program['family']),hits=deepcopy(program['hits'])))
    for key in ('source_identity','owner_scope'):
        if key in program:advanced[key]=program[key]
    result=dict(effect_donor=program['donor_id'],advanced=advanced)
    project_spec(dict(cards={str(card_id):result}))
    return result


def project_spec(project):
    programs = []
    for key, entry in project.get('cards', {}).items():
        advanced = entry.get('advanced') if isinstance(entry, dict) else None
        if not isinstance(advanced, dict) or advanced.get('status') != STATUS:
            continue
        card = int(key)
        if card not in {*range(1, 398), 399}:
            raise ValueError('Source program supports native IDs1..397 and custom399 only')
        fields={'status','family','multi_hit'}
        if not fields<=set(advanced) or set(advanced)-fields-{'source_identity','owner_scope'}:
            raise ValueError('Source program requires status/family/multi_hit and optional source_identity/owner_scope')
        if 'source_identity' in advanced and advanced['source_identity']!='captured_factory':
            raise ValueError('Source identity supports captured_factory only; omit for legacy adjacency')
        donor = entry.get('effect_donor', card)
        if type(donor) is not int or donor not in DONORS:
            raise ValueError('Source program donor family/variant is not mapped')
        family, action, count = DONORS[donor]
        if donor in CAPTURED_ONLY_DONORS and advanced.get('source_identity')!='captured_factory':
            raise ValueError('This native parameter variant requires captured_factory identity')
        if FAMILIES[family].get('captured_only') and advanced.get('source_identity')!='captured_factory':
            raise ValueError('This direct native source family requires captured_factory identity')
        if FAMILIES[family].get('controller_emissions') and advanced.get('source_identity')!='captured_factory':
            raise ValueError('Native controller emissions require captured_factory identity')
        if FAMILIES[family].get('factory_role_rows') and advanced.get('source_identity')!='captured_factory':
            raise ValueError('Native factory roles require captured_factory identity')
        if FAMILIES[family].get('indirect_single_source') and advanced.get('source_identity')!='captured_factory':
            raise ValueError('Native single-source controllers require captured_factory identity')
        if FAMILIES[family].get('constructor_ordinal') and advanced.get('source_identity')!='captured_factory':
            raise ValueError('Native constructor ordinals require captured_factory identity')
        if FAMILIES[family].get('controller_phase_emissions') and advanced.get('source_identity')!='captured_factory':
            raise ValueError('Native controller phase emissions require captured_factory identity')
        if advanced['family'] != family:
            raise ValueError('Source program family does not match native donor variant')
        multi = advanced['multi_hit']
        policy=row_policy(family)
        if not isinstance(multi, dict) or set(multi) != {'hit_policy', 'hits'} or multi['hit_policy'] != policy:
            raise ValueError('Source program requires '+policy+' policy and hits')
        if policy=='native_source_phase' and advanced.get('source_identity')!='captured_factory':
            raise ValueError('Native source phases require captured_factory identity')
        hits = multi['hits']
        if not isinstance(hits, list) or len(hits) != count:
            raise ValueError(f'Native donor{donor} requires exactly{count} source rows')
        for hit in hits:
            validate_hit(hit,allow_terrain=True)
        if any(hit.get('terrain') is not None for hit in hits):
            from native_terrain_source import DONORS as TERRAIN_DONORS
            if advanced.get('source_identity')!='captured_factory':
                raise ValueError('Terrain authoring requires captured native source identity')
            if donor not in TERRAIN_DONORS and any(h.get('terrain') is not None and h['terrain']['kind'] is None for h in hits):
                raise ValueError('Choose an explicit terrain kind for this source; null terrain inherits the game')
        record=dict(card_id=card, donor_id=donor, family=family,
            action_type=action, source_rows=count, hits=deepcopy(hits))
        if 'source_identity' in advanced:record['source_identity']=advanced['source_identity']
        if 'owner_scope' in advanced:record['owner_scope']=advanced['owner_scope']
        from native_scene_source import validate_scope
        validate_scope(record)
        programs.append(record)
    if len(programs) > 16:
        raise ValueError('Source allocation currently supports at most16 card programs')
    if programs:
        if len({p.get('source_identity','legacy_adjacency') for p in programs})!=1:
            raise ValueError('Captured factory and legacy adjacency programs cannot share one module')
        if project.get('native_composite') is not None or project.get('action_plan') is not None:
            raise ValueError('Standalone source allocation cannot be combined with the fixed action pipeline')
        if any(isinstance(entry, dict) and isinstance(entry.get('advanced'), dict)
               and entry['advanced'].get('status') == 'EXPERIMENTAL_NATIVE_VULCAN_PER_HIT'
               for entry in project['cards'].values()):
            raise ValueError('Standalone source and legacy Vulcan allocations cannot own the same ROM module')
    return sorted(programs, key=lambda p: p['card_id'])


def row_source(hit):
    mask = sum(bit for name, bit in FLAG_FIELDS.items() if hit.get(name) is not None)
    value = sum(bit for name, bit in FLAG_FIELDS.items() if hit.get(name) is True)
    effect_mask, values = effect_rows(hit)
    from native_shared_terrain_source import row_marker
    return row_marker(hit)+f'.word {mask},{value}\n.hword {65535 if hit.get("power") is None else hit["power"]},{effect_mask}\n.hword '+','.join(map(str, values))+'\n'


def hook_bytes(hook,target):
    if hook.get('encoding')=='thumb_pointer_from_arm':
        return struct.pack('<I',target if target==hook['original'] else target|1)
    if hook.get('encoding')=='thumb_inline' and target==hook['original']:
        return struct.pack('<I',target)
    return struct.pack('<I',target|1) if hook.get('encoding')=='thumb_pointer' else thumb_bl(hook['address'],target)


def family_source(family, programs):
    prefix = 'source_'+family
    match = ''
    selectors = ''
    rows = ''
    for index, program in enumerate(programs):
        label = prefix+'_program'+str(index)
        match += f''' ldr r1,={program['card_id']}
 cmp r0,r1
 bne {label}_next
 b {label}
{label}_next:
'''
        selectors += f'''{label}:
 ldrb r0,[r5,#1]
 cmp r0,#{program['action_type']}
 beq {label}_type_ok
 b {prefix}_done
{label}_type_ok:
'''
        if program['source_rows'] > 1:
            selectors += f''' ldr r0,=0x021C18AC
 ldrh r0,[r0,#0x26]
 cmp r0,#1
 bhs {label}_min_ok
 b {prefix}_done
{label}_min_ok:
 cmp r0,#{program['source_rows']}
 bls {label}_max_ok
 b {prefix}_done
{label}_max_ok:
 movs r1,#{program['source_rows']}
 subs r0,r1,r0
 movs r1,#28
 muls r0,r1,r0
 ldr r7,={label}_rows
 adds r7,r7,r0
'''
        else:
            selectors += f' ldr r7,={label}_rows\n'
        selectors += f' b {prefix}_apply\n'
        rows += '.align 2\n'+label+'_rows:\n'+''.join(row_source(hit) for hit in program['hits'])
    return f'''.syntax unified
.cpu arm9e
.thumb
.section .text,"ax",%progbits
.global {prefix}_wrapper,{prefix}_profile_ready
.thumb_func
{prefix}_wrapper:
 push {{r3-r7,lr}}
 adds r4,r0,#0
 ldr r3,={ORIGINAL|1}
 blx r3
 push {{r0-r3}}
 ldr r0,[r4,#8]
 ldr r1,=0x021C18AC
 cmp r0,r1
 beq {prefix}_owner_ok
 b {prefix}_done
{prefix}_owner_ok:
 ldr r0,[r4]
 ldr r1,={FAMILIES[family]['vtable']}
 cmp r0,r1
 beq {prefix}_vtable_ok
 b {prefix}_done
{prefix}_vtable_ok:
 ldr r5,=0x0221D7A8
 ldrh r0,[r5,#8]
{match}
 b {prefix}_done
.align 2
.ltorg
{selectors}
{prefix}_apply:
 adds r3,r4,#0
 movs r0,#0x43
 lsls r0,r0,#2
 ldr r4,[r4,r0]
 cmp r4,#0
 bne {prefix}_block_ok
 b {prefix}_done
{prefix}_block_ok:
 ldrh r0,[r7,#8]
 ldr r1,=65535
 cmp r0,r1
 beq {prefix}_flags
 strh r0,[r4,#4]
{prefix}_flags:
 ldr r0,[r4,#8]
 ldr r1,[r7]
 bics r0,r1
 ldr r1,[r7,#4]
 orrs r0,r1
 str r0,[r4,#8]
 ldrh r5,[r7,#10]
 adds r6,r7,#0
 adds r6,#12
 adds r4,#16
 movs r2,#8
{prefix}_effect_loop:
 lsrs r5,r5,#1
 bcc {prefix}_effect_next
 ldrh r0,[r6]
 strh r0,[r4]
{prefix}_effect_next:
 adds r4,#2
 adds r6,#2
 subs r2,#1
 bne {prefix}_effect_loop
 adds r0,r3,#0
{prefix}_profile_ready:
 nop
{prefix}_done:
 pop {{r0-r3}}
 pop {{r3-r7,pc}}
.align 2
.ltorg
{rows}
'''


def module_source(programs):
    prefix = '''.syntax unified
.cpu arm9e
.thumb
.section .text,"ax",%progbits
.global module_header,module_ctor,module_ctor_table
module_header:
.ascii "SF3M"
.word 1
module_init_count: .word 0
.word 0
.thumb_func
module_ctor:
 push {r3,lr}
 ldr r0,=module_init_count
 ldr r1,[r0]
 adds r1,#1
 str r1,[r0]
 pop {r3,pc}
.align 2
.ltorg
'''
    for family in FAMILIES:
        selected = [program for program in programs if program['family'] == family]
        if selected:
            prefix += family_source(family, selected)
    return prefix+'\n.align 2\nmodule_ctor_table: .word 0\n'


def loader_source(module_id, hooks, reuse_cache_pointer=False):
    table = '\n'.join(f'.word {hook["address"]},{struct.unpack("<I",hook_bytes(hook,hook.get("original",ORIGINAL)))[0]}' for hook in hooks)
    # ARM9 word stores round an unaligned address down. Thumb BL sites may be
    # only halfword aligned; preserve both the BL and its neighboring opcode.
    restore=' strh r1,[r0]\n lsrs r1,r1,#16\n strh r1,[r0,#2]' if any(h['address'] & 3 for h in hooks) else ' str r1,[r0]'
    # The guarded BA ARM cache helper leaves r3 untouched. Deriving its adjacent
    # I-cache helper saves one literal word for otherwise oversized hook tables.
    icache=' adds r3,#0x3c' if reuse_cache_pointer else ' ldr r3,=0x0208E6DC'
    return f'''.syntax unified
.cpu arm9e
.thumb
.section .text,"ax",%progbits
.global module_ctor
.thumb_func
module_ctor:
 push {{r3-r7,lr}}
 movs r0,#0
 movs r1,#{module_id}
 ldr r3,={FS_LOAD_OVERLAY}
 blx r3
 cmp r0,#0
 bne source_loader_done
 adr r4,source_restore_table
 movs r5,#{len(hooks)}
source_restore_loop:
 ldmia r4!,{{r0,r1}}
{restore}
 adds r6,r0,#0
 movs r1,#4
 ldr r3,=0x0208E6A0
 blx r3
 adds r0,r6,#0
 movs r1,#4
{icache}
 blx r3
 subs r5,#1
 bne source_restore_loop
source_loader_done:
 pop {{r3-r7,pc}}
.align 2
.ltorg
source_restore_table:
{table}
'''


def build_source_module(baseline, prepared, programs, reserve=DEFAULT_RESERVE):
    if baseline[12:16]==b'CRRJ':
        from native_rj_module import build_module
        return build_module(baseline,prepared,programs,style='source',reserve=reserve)
    if hashlib.sha256(baseline).hexdigest() != M13_BA:
        raise ValueError('Source module requires exact BA M13; RJ code is unmapped')
    if not programs or type(reserve) is not int or reserve % 0x1000 or not 0x1000 <= reserve <= 0x10000:
        raise ValueError('Nonempty validated source programs and4K..64K reservation required')
    fields={'card_id','donor_id','family','action_type','source_rows','hits'}
    if not isinstance(programs,list) or any(not isinstance(p,dict) or not fields<=set(p) or set(p)-fields-{'source_identity','owner_scope'} for p in programs):
        raise ValueError('Source programs must be validated typed records')
    cards={}
    for program in programs:
        if type(program['card_id']) is not int or str(program['card_id']) in cards:
            raise ValueError('Source program card identities must be unique integers')
        cards[str(program['card_id'])]=dict(effect_donor=program['donor_id'],advanced=dict(status=STATUS,
            family=program['family'],multi_hit=dict(hit_policy=row_policy(program['family']),hits=program['hits'])))
        if 'source_identity' in program:cards[str(program['card_id'])]['advanced']['source_identity']=program['source_identity']
        if 'owner_scope' in program:cards[str(program['card_id'])]['advanced']['owner_scope']=program['owner_scope']
    checked=project_spec(dict(cards=cards))
    if checked!=sorted(programs,key=lambda p:p['card_id']):
        raise ValueError('Source program action/row metadata does not match mapped native variant')
    programs=checked
    trap_bank_guards(baseline,programs);trap_bank_guards(prepared,programs)
    origin = ARENA_HI-reserve
    base, _, offset = overlay8(prepared)
    pos = lambda address: offset+address-base
    arm9, _, arm9_base, _ = struct.unpack_from('<4I', prepared, 0x20)
    arena_pos = arm9+ARENA_HI_LITERAL-arm9_base
    if struct.unpack_from('<I', prepared, arena_pos)[0] != ARENA_HI:
        raise ValueError('Arena high signature changed')
    if prepared[pos(CAVE):pos(CAVE)+CAVE_SIZE] != bytes(CAVE_SIZE) or prepared[pos(OV8_CTOR_SLOT):pos(OV8_CTOR_SLOT)+4] != bytes(4):
        raise ValueError('Source loader/constructor allocation already occupied')
    ovt, ovt_size = struct.unpack_from('<II', prepared, 0x50)
    module_id = ovt_size//32
    if ovt_size % 32 or module_id != 158:
        raise ValueError('Overlay allocation differs from verified BA M13')
    for position in range(ovt, ovt+ovt_size, 32):
        row = struct.unpack_from('<8I', prepared, position)
        if row[1] < ARENA_HI and row[1]+row[2]+row[3] > origin:
            raise ValueError('Source reservation overlaps a native overlay')
    hooks = [dict(address=FAMILIES[family]['hook'], original=ORIGINAL, symbol='source_'+family+'_wrapper')
             for family in FAMILIES if any(p['family'] == family for p in programs)]
    captured=programs[0].get('source_identity')=='captured_factory'
    deferred=deferred_hooks_required(programs)
    if captured:
        from native_captured_source import captured_source
        from native_shared_terrain_source import render_programs
        source,hooks=captured_source(render_programs(programs))
    else:source=module_source(programs)
    from native_scene_source import render as scene_source
    source=scene_source(source,programs)
    if any(h.get('elements') is not None for p in programs for h in p['hits']):
        from hit_elements import patch_source_assembly
        source=patch_source_assembly(source)
    from native_terrain_source import DONORS as CLASSIC_TERRAIN
    terrain_config={p['card_id']:p['hits'][0]['terrain'] for p in programs if p['donor_id'] in CLASSIC_TERRAIN and p['hits'][0].get('terrain') is not None}
    if terrain_config:
        from native_terrain_source import render
        source,hooks=render(source,hooks,programs,terrain_config)
    from native_shared_terrain_source import required as shared_terrain_required
    if shared_terrain_required(programs):
        from native_shared_terrain_source import render as shared_terrain_render
        source,hooks=shared_terrain_render(source,hooks,programs)
    for hook in hooks:
        if prepared[pos(hook['address']):pos(hook['address'])+4] != hook_bytes(hook,hook['original']):
            raise ValueError('Native source setup hook signature changed')
    context_guards=direct_source_guards(programs)
    context_guards.extend(trap_guards(programs)+bomblyzer_guards(programs)+origin_guards(programs))
    from native_scene_source import context_guards as scene_guards
    context_guards.extend(scene_guards(programs))
    origin_bank(baseline,programs);origin_bank(prepared,programs)
    if terrain_config:
        from native_terrain_source import context_guards as terrain_guards
        context_guards.extend(terrain_guards())
    if shared_terrain_required(programs):
        from native_shared_terrain_source import context_guards as shared_terrain_guards
        context_guards.extend(shared_terrain_guards())
    context_guards.extend(additional_variant_guards(programs))
    context_guards.extend(flame_guards(programs))
    context_guards.extend(mad_guards(programs))
    context_guards.extend(heavy_guards(programs))
    context_guards.extend(head_guards(programs))
    context_guards.extend(mu_guards(programs))
    context_guards.extend(type95_guards(programs))
    from native_storm_source import context_guards as storm_guards
    context_guards.extend(storm_guards(programs))
    context_guards.extend(missile_guards(programs))
    if any(p['family']=='thousand_kick' for p in programs):
        from native_thousand_kick import context_guards as kick_guards
        context_guards.extend(kick_guards())
    if any(p['family']=='flash_spear' for p in programs):
        from native_flash_spear import context_guards as spear_guards
        context_guards.extend(spear_guards())
    if any(p['family']=='dance' for p in programs):
        from native_dance import context_guards as dance_guards
        context_guards.extend(dance_guards())
    if any(p['family']=='jet' for p in programs):
        from native_jet_motion import context_guards as jet_guards
        context_guards.extend(jet_guards())
    if any(FAMILIES[p['family']].get('count_bomb_lineage') for p in programs):
        from native_count_bomb import context_guards as count_guards
        context_guards.extend(count_guards())
    if any(p['family']=='piranha' for p in programs):
        from native_piranha_source import context_guards as piranha_guards
        context_guards.extend(piranha_guards())
    if any(p['family'] in PARENT_SOURCES for p in programs):
        from native_parent_source import context_guards as parent_guards
        context_guards.extend(parent_guards({p['family'] for p in programs}))
    if any(CAPTURED_VARIANT_GROUPS.get(p['donor_id'])=='slash_parameter_variant_backend' for p in programs):
        context_guards.extend(slash_parameter_context_guards())
    if any(FAMILIES[p['family']].get('factory_role_rows') for p in programs):
        context_guards.extend(factory_role_context_guards(programs))
    if any(FAMILIES[p['family']].get('indirect_single_source') for p in programs):
        from native_beast_source import context_guards as beast_guards
        context_guards.extend(beast_guards())
    if deferred:
        from native_source_installer import context_guards as finalizer_guards,installer_source
        context_guards.extend(finalizer_guards())
        if any(p['family']=='vulcan_seed' for p in programs):
            from native_vulcan_source import context_guards as vulcan_guards
            context_guards.extend(vulcan_guards())
        if any(p['family']=='bubble_hook' for p in programs):
            from native_bubble_hook_source import context_guards as bubble_guards
            context_guards.extend(bubble_guards())
        source=source.replace('module_init_count: .word 0\n.word 0\n',
            'module_init_count: .word 0\n.word 0\nmodule_config_tag: .word 0\n',1)
        source+=installer_source(len(hooks))
        for address,value in [(CACHE_R3_PRESERVE_ADDRESS,CACHE_R3_PRESERVE_BYTES),(CACHE_I_ADDRESS,CACHE_I_BYTES)]:
            cache_pos=arm9+address-arm9_base
            if prepared[cache_pos:cache_pos+len(value)]!=value:
                raise ValueError('Native installer cache helper signature changed')
    for guard in context_guards:
        address=guard['address'];expected=bytes.fromhex(guard['bytes_hex'])
        if prepared[pos(address):pos(address)+len(expected)]!=expected:
            raise ValueError('Native factory role caller/frame signature changed' if guard['kind']=='native_factory_role_caller_or_stack_frame' else
                'Native '+('Direct source factory/parameter' if guard['kind']=='native_direct_source_factory_parameter' else
                'Parent emitter contract' if guard['kind']=='native_parent_emitter_contract' else
                'Jet motion cast/grid' if guard['kind']=='native_jet_motion_cast_and_grid' else
                'Flash Spear counter/cast' if guard['kind']=='native_flash_spear_counter_cast' else
                'Dance animation clock/cast' if guard['kind']=='native_dance_animation_clock_cast' else
                'Bubble Hook controller phase/relation' if guard['kind']=='native_bubble_hook_controller_phase_and_relation' else
                'Slash parameter' if guard['kind']=='native_slash_parameter_profile_and_active_frames' else
                'Vulcan constructor/finalizer' if deferred else 'Beast owner/controller/failure frame')+' signature changed')
    payload, symbols = compile_source(source, origin)
    if len(payload) > reserve:
        # Independent role/epoch tables can exceed the default16K with
        # many programmes. Reuse the existing bounded arena reservation path;
        # old projects and explicit non-default reservations stay unchanged.
        if reserve==DEFAULT_RESERVE and (shared_terrain_required(programs) or any(p['family'] in ('club_strong','g_meteor_laser','piranha','flying_impact','torrent_wave','light_of_saint','panel_storm') for p in programs)):
            expanded=(len(payload)+0xfff)&~0xfff
            if expanded<=0x10000:return build_source_module(baseline,prepared,programs,reserve=expanded)
        raise ValueError('Source programs exceed reserved module space')
    payload = bytearray(payload)
    struct.pack_into('<I', payload, symbols['module_ctor_table']-origin, symbols['module_ctor'] | 1)
    if deferred:
        from native_source_installer import fill_table,bootstrap_source
        tag=int.from_bytes(hashlib.sha256(source.encode()+json.dumps(programs,sort_keys=True).encode()+struct.pack('<II',origin,reserve)).digest()[:4],'little')
        struct.pack_into('<II',payload,12,symbols['source_install_hooks']|1,tag)
        payload=fill_table(payload,origin,symbols,hooks,hook_bytes)
    payload = bytes(payload)
    loader, _ = compile_source(bootstrap_source(module_id,origin,symbols['source_install_hooks'],tag) if deferred else loader_source(module_id, hooks), CAVE)
    reuse_cache_pointer=False
    if len(loader)>CAVE_SIZE:
        cache_pos=arm9+CACHE_R3_PRESERVE_ADDRESS-arm9_base
        if prepared[cache_pos:cache_pos+len(CACHE_R3_PRESERVE_BYTES)]!=CACHE_R3_PRESERVE_BYTES:
            raise ValueError('Native cache helper does not match the verified r3-preserving code')
        loader,_=compile_source(loader_source(module_id,hooks,reuse_cache_pointer=True),CAVE)
        reuse_cache_pointer=True
    if len(loader) > CAVE_SIZE:
        raise ValueError('Source loader exceeds guarded cave')
    staged = bytearray(prepared)
    staged[pos(CAVE):pos(CAVE)+len(loader)] = loader
    staged[pos(OV8_CTOR_SLOT):pos(OV8_CTOR_SLOT)+4] = struct.pack('<I', CAVE | 1)
    struct.pack_into('<I', staged, arena_pos, origin)
    if not deferred:
        for hook in hooks:
            staged[pos(hook['address']):pos(hook['address'])+4] = hook_bytes(hook,symbols[hook['symbol']])
    embedded = dict(schema='sf3-native-module-v1', mode=MODE, module_id=module_id, ram_address=origin,
        reserve_bytes=reserve, payload_bytes=len(payload), payload_sha256=hashlib.sha256(payload).hexdigest(),
        loader_bytes=len(loader), loader_sha256=hashlib.sha256(loader).hexdigest(), symbols=symbols,
        programs=programs, hooks=hooks)
    if reuse_cache_pointer:embedded['loader_cache_pointer_reuse']=True
    if deferred:embedded.update(hook_installation='deferred_preflighted_native',config_tag=tag)
    if captured:
        embedded.update(source_identity='captured_factory',mutable_regions=[dict(symbol='source_capture_records',
            offset=symbols['source_capture_records']-origin,bytes=symbols['source_capture_records_end']-symbols['source_capture_records'],
            kind='native_factory_source_lifetime_records')])
        if 'source_capture_baselines' in symbols:
            embedded['mutable_regions'].extend(dict(symbol=name,offset=symbols[name]-origin,
                bytes=symbols[name+'_end']-symbols[name],kind='native_source_phase_baseline')
                for name in ['source_capture_baselines','source_capture_baseline_valid'])
        if 'shared_terrain_rows' in symbols:
            embedded['mutable_regions'].append(dict(symbol='shared_terrain_rows',offset=symbols['shared_terrain_rows']-origin,
                bytes=512,kind='native_terrain_source_row_and_painted_cells'))
        embedded['mutable_regions'].extend(origin_regions(symbols,origin,programs))
    final, file_id = append_reserved_image(prepared, staged, payload, embedded, symbols, module_id, origin)
    return final, dict(status='EXPERIMENTAL_ALLOCATED_NATIVE_SOURCE_PROGRAMS', mode=MODE,
        native_gameplay_accepted=False, module_id=module_id, file_id=file_id, ram_address=hex(origin),
        reserve_bytes=reserve, payload_bytes=len(payload), payload_sha256=embedded['payload_sha256'],
        loader_bytes=len(loader), module_symbols={key:hex(value) for key,value in symbols.items()},
        **(dict(loader_cache_pointer_reuse=True) if reuse_cache_pointer else {}),
        **(dict(hook_installation='deferred_preflighted_native',config_tag=tag) if deferred else {}),
        programs=programs, hooks=[dict(address=hex(h['address']), original=hex(h['original']), symbol=h['symbol'],
            **(dict(encoding=h['encoding']) if 'encoding' in h else {})) for h in hooks],
        **(dict(context_guards=context_guards) if context_guards else {}),
        **(dict(source_identity='captured_factory',mutable_regions=embedded['mutable_regions']) if captured else {}),
        source_sha256=hashlib.sha256(source.encode()).hexdigest(),
        allocation=('Native arena reservation and FS overlay; mapped controller lineage with per-family source selectors and scoped native failure recovery'
            if any(FAMILIES[p['family']].get('indirect_single_source') for p in programs) else
            'Native arena reservation and FS overlay; per-controller allocation-attempt ordinal, no fixed phase scheduler'
            if any(FAMILIES[p['family']].get('controller_emissions') for p in programs) else
            'Native arena reservation and FS overlay; no fixed phase scheduler or mutable ordinal latch'))


def inspect_source_module(raw, fs, meta):
    assert meta['mode'] in (MODE,'m23_utility_programs')
    source_programs=meta['programs'] if meta['mode']==MODE else []
    payload = fs.get_file('mod/sf3_module.bin')
    origin, symbols = meta['ram_address'], meta['symbols']
    assert payload[:8] == b'SF3M\x01\x00\x00\x00'
    assert len(payload) == meta['payload_bytes'] and hashlib.sha256(payload).hexdigest() == meta['payload_sha256']
    if meta.get('source_identity')=='captured_factory':
        start=symbols['source_capture_records']-origin
        end=symbols['source_capture_records_end']-origin
        assert end-start==512 and 0<=start<end<=len(payload)
        assert payload[start:end]==bytes(512)
        expected=[dict(symbol='source_capture_records',offset=start,bytes=512,kind='native_factory_source_lifetime_records')]
        if any(FAMILIES[p['family']].get('phase_rows') for p in source_programs):
            for name,size in [('source_capture_baselines',896),('source_capture_baseline_valid',32)]:
                begin=symbols[name]-origin;end=symbols[name+'_end']-origin
                assert end-begin==size and payload[begin:end]==bytes(size)
                expected.append(dict(symbol=name,offset=begin,bytes=size,kind='native_source_phase_baseline'))
        from native_shared_terrain_source import required as shared_terrain_required
        if shared_terrain_required(source_programs):
            begin=symbols['shared_terrain_rows']-origin;end=symbols['shared_terrain_rows_end']-origin
            assert end-begin==512 and payload[begin:end]==bytes(512)
            expected.append(dict(symbol='shared_terrain_rows',offset=begin,bytes=512,kind='native_terrain_source_row_and_painted_cells'))
        expected.extend(origin_regions(symbols,origin,source_programs))
        assert meta['mutable_regions']==expected
        assert all(p.get('source_identity')=='captured_factory' for p in source_programs)
    arm9, _, base, _ = struct.unpack_from('<4I', raw, 0x20)
    if meta.get('loader_cache_pointer_reuse'):
        p=arm9+CACHE_R3_PRESERVE_ADDRESS-base
        assert raw[p:p+len(CACHE_R3_PRESERVE_BYTES)]==CACHE_R3_PRESERVE_BYTES
    assert struct.unpack_from('<I', raw, arm9+ARENA_HI_LITERAL-base)[0] == origin == ARENA_HI-meta['reserve_bytes']
    ov_base, _, ov_offset = overlay8(raw)
    pos = lambda address: ov_offset+address-ov_base
    guards=factory_role_context_guards(source_programs) if any(FAMILIES[p['family']].get('factory_role_rows') for p in source_programs) else []
    guards.extend(direct_source_guards(source_programs))
    guards.extend(additional_variant_guards(source_programs))
    guards.extend(flame_guards(source_programs))
    guards.extend(mad_guards(source_programs))
    guards.extend(heavy_guards(source_programs))
    guards.extend(head_guards(source_programs))
    guards.extend(mu_guards(source_programs))
    guards.extend(type95_guards(source_programs))
    guards.extend(missile_guards(source_programs))
    guards.extend(trap_guards(source_programs)+bomblyzer_guards(source_programs)+origin_guards(source_programs));trap_bank_guards(raw,source_programs);origin_bank(raw,source_programs)
    from native_scene_source import context_guards as scene_guards
    guards.extend(scene_guards(source_programs))
    from native_shared_terrain_source import required as shared_terrain_required
    if shared_terrain_required(source_programs):
        from native_shared_terrain_source import context_guards as shared_terrain_guards
        guards.extend(shared_terrain_guards())
    if any(p['family']=='thousand_kick' for p in source_programs):
        from native_thousand_kick import context_guards as kick_guards
        guards.extend(kick_guards())
    if any(p['family']=='flash_spear' for p in source_programs):
        from native_flash_spear import context_guards as spear_guards
        guards.extend(spear_guards())
    if any(p['family']=='dance' for p in source_programs):
        from native_dance import context_guards as dance_guards
        guards.extend(dance_guards())
    if any(p['family']=='jet' for p in source_programs):
        from native_jet_motion import context_guards as jet_guards
        guards.extend(jet_guards())
    if any(p['family'] in PARENT_SOURCES for p in source_programs):
        from native_parent_source import context_guards as parent_guards
        guards.extend(parent_guards({p['family'] for p in source_programs}))
    if any(CAPTURED_VARIANT_GROUPS.get(p['donor_id'])=='slash_parameter_variant_backend' for p in source_programs):
        guards.extend(slash_parameter_context_guards())
    if any(FAMILIES[p['family']].get('indirect_single_source') for p in source_programs):
        from native_beast_source import context_guards as beast_guards
        guards.extend(beast_guards())
    deferred=deferred_hooks_required(source_programs)
    if deferred:
        from native_source_installer import context_guards as finalizer_guards
        guards.extend(finalizer_guards())
        if any(p['family']=='vulcan_seed' for p in source_programs):
            from native_vulcan_source import context_guards as vulcan_guards
            guards.extend(vulcan_guards())
        if any(p['family']=='bubble_hook' for p in source_programs):
            from native_bubble_hook_source import context_guards as bubble_guards
            guards.extend(bubble_guards())
        assert meta['hook_installation']=='deferred_preflighted_native'
        for address,value in [(CACHE_R3_PRESERVE_ADDRESS,CACHE_R3_PRESERVE_BYTES),(CACHE_I_ADDRESS,CACHE_I_BYTES)]:
            cache_pos=arm9+address-base
            assert raw[cache_pos:cache_pos+len(value)]==value
        assert struct.unpack_from('<II',payload,12)==(symbols['source_install_hooks']|1,meta['config_tag'])
        for i,h in enumerate(meta['hooks']):
            assert struct.unpack_from('<III',payload,symbols['source_install_table']-origin+12*i)==(
                h['address'],struct.unpack('<I',hook_bytes(h,h['original']))[0],struct.unpack('<I',hook_bytes(h,symbols[h['symbol']]))[0])
    else:assert 'hook_installation' not in meta
    for guard in guards:
        value=bytearray.fromhex(guard['bytes_hex'])
        # Immediate hooks can sit inside a larger guarded native function.
        # Retain every surrounding byte; compare its hook bytes to the exact
        # generated branch rather than to the preflight's original BL.
        if not deferred:
            start=guard['address'];stop=start+len(value)
            for hook in meta['hooks']:
                lo=max(start,hook['address']);hi=min(stop,hook['address']+4)
                if lo<hi:
                    original=hook_bytes(hook,hook['original'])
                    assert value[lo-start:hi-start]==original[lo-hook['address']:hi-hook['address']]
                    branch=hook_bytes(hook,symbols[hook['symbol']])
                    value[lo-start:hi-start]=branch[lo-hook['address']:hi-hook['address']]
        assert raw[pos(guard['address']):pos(guard['address'])+len(value)]==value
    for hook in meta['hooks']:
        assert raw[pos(hook['address']):pos(hook['address'])+4] == hook_bytes(hook,hook['original'] if deferred else symbols[hook['symbol']])
    assert struct.unpack_from('<I', raw, pos(OV8_CTOR_SLOT))[0] == CAVE | 1
    assert hashlib.sha256(raw[pos(CAVE):pos(CAVE)+meta['loader_bytes']]).hexdigest() == meta['loader_sha256']
    table, length = struct.unpack_from('<II', raw, 0x50)
    assert (meta['module_id']+1)*32 <= length
    row = struct.unpack_from('<8I', raw, table+meta['module_id']*32)
    assert row == (meta['module_id'], origin, len(payload), 0, symbols['module_ctor_table'],
                   symbols['module_ctor_table']+4, fs.files['mod/sf3_module.bin'], 0)
    return meta
