"""Evidence-backed engine components, separate from executable capabilities.

Reading the library never loads a ROM. Native addresses are variant-scoped;
only explicitly registered adapters can prepare existing backend requests.
"""
from __future__ import annotations

import argparse
from collections import Counter
from copy import deepcopy
import hashlib
import json
from pathlib import Path, PurePosixPath
import re

SCHEMA = 'sf3-engine-component-library-v1'
LAYERS = ('action', 'object', 'hit', 'effect', 'interaction', 'resource', 'allocation')
LEVELS = ('STATIC', 'USER_REPORTED', 'CONTROLLED_NATIVE', 'EXPERIMENTAL_BACKEND')
BACKEND_ADAPTERS = ('vulcan_per_hit', 'allocated_chain', 'keep_lockon_anchor', 'wide_phase_hit', 'native_source_program','native_utility_program','native_authored_action','native_selected_modifier','native_module_bundle','native_card_parameter')
LIBRARY_ROOT = Path(__file__).resolve().parents[1]/'engine_components'


def _dependencies(component,adapter=None):
    bindings=([component['backend']] if component['backend'] is not None else [])+component.get('backend_bindings',[])
    overrides=[b['depends_on'] for b in bindings if b['adapter']==adapter and 'depends_on' in b]
    return list(dict.fromkeys(ref for group in overrides for ref in group)) if overrides else component['depends_on']


def _relative(value):
    if not isinstance(value, str) or '\\' in value or ':' in value:
        raise ValueError('Evidence path must be workspace-relative POSIX text')
    path = PurePosixPath(value)
    if path.is_absolute() or '..' in path.parts or not path.parts:
        raise ValueError('Evidence path escapes workspace')
    return value


def default_library_path():
    pointer = LIBRARY_ROOT/'CURRENT.json'
    if not pointer.is_file():
        return LIBRARY_ROOT/'v1/library.json'
    data = json.loads(pointer.read_text(encoding='utf-8'))
    if data.get('schema') != 'sf3-component-library-pointer-v1':
        raise ValueError('Unsupported current component library pointer')
    path = (LIBRARY_ROOT/_relative(data['path'])).resolve()
    if not path.is_relative_to(LIBRARY_ROOT.resolve()):
        raise ValueError('Current component library escapes its data directory')
    return path


DEFAULT_PATH = default_library_path()


def validate_library(data):
    if not isinstance(data, dict) or data.get('schema') != SCHEMA:
        raise ValueError('Unsupported engine component library schema')
    for key in ('cards', 'components', 'evidence', 'summary'):
        if not isinstance(data.get(key), dict):
            raise ValueError('Library requires mapping: '+key)
    for ref, evidence in data['evidence'].items():
        _relative(ref)
        if evidence['path'] != ref or not re.fullmatch('[0-9a-f]{64}', evidence['sha256']):
            raise ValueError('Invalid evidence digest/reference: '+ref)
        if type(evidence['size']) is not int or evidence['size'] < 0:
            raise ValueError('Invalid evidence size: '+ref)
    for key, card in data['cards'].items():
        variant = card['variant']
        if variant not in ('BA', 'RJ') or type(card['card_id']) is not int or not 1 <= card['card_id'] <= 397:
            raise ValueError('Invalid native card identity')
        if key != f'{variant}:{card["card_id"]}' or card['fully_classified'] is not False:
            raise ValueError('Invalid card key or unsupported full classification claim')
        if variant == 'RJ' and (card['dispatch'] is not None or card['base_descriptor_hex'] is not None):
            raise ValueError('BA executable mappings cannot be copied to RJ')
        if not re.fullmatch('[0-9a-f]{16}', card['effect_raw_hex']):
            raise ValueError('Invalid parameter record')
        for ref in card['component_ids']:
            if ref not in data['components'] or key not in data['components'][ref]['card_refs']:
                raise ValueError('Broken card/component link: '+key)
    for key, observation in data.get('native_runtime_observations',{}).items():
        if key not in data['cards'] or key!=f'BA:{observation.get("card_id")}' or observation.get('variant')!='BA':
            raise ValueError('Native runtime observation has no verified BA card scope')
        if observation.get('fully_classified') is not False or observation.get('backend_binding_proven') is not False:
            raise ValueError('A bounded observation cannot establish full semantics/backend support')
        if not re.fullmatch('[0-9a-f]{64}',observation.get('case_sha256','')) or observation.get('journal') not in data['evidence']:
            raise ValueError('Native runtime observation lacks journal evidence')
    for key, component in data['components'].items():
        if component['id'] != key or component['layer'] not in LAYERS or component['level'] not in LEVELS:
            raise ValueError('Invalid component identity/layer/level: '+key)
        if not component['evidence_refs'] or any(r not in data['evidence'] for r in component['evidence_refs']):
            raise ValueError('Missing component evidence: '+key)
        if any(v not in ('BA', 'RJ') for v in component['variants']):
            raise ValueError('Invalid variant scope')
        for card in component['card_refs']:
            if card not in data['cards'] or card.split(':')[0] not in component['variants']:
                raise ValueError('Invalid component card scope: '+key)
            if key not in data['cards'][card]['component_ids']:
                raise ValueError('Missing reverse component link')
        if any(ref not in data['components'] for ref in component['depends_on']):
            raise ValueError('Unresolved component dependency: '+key)
        bindings = [component['backend']] if component['backend'] is not None else []
        bindings += component.get('backend_bindings', [])
        for backend in bindings:
            if component['level'] != 'EXPERIMENTAL_BACKEND' or not component['variants']:
                raise ValueError('Only experimental components have registered backends')
            variant=backend.get('context',{}).get('variant','BA')
            if variant not in component['variants']:raise ValueError('Backend variant is outside its component scope')
            if variant=='RJ' and backend['adapter'] not in ('native_source_program','native_utility_program','native_authored_action','native_selected_modifier','native_module_bundle','native_card_parameter'):
                raise ValueError('RJ backend adapter has not been ported')
            if backend['adapter'] not in BACKEND_ADAPTERS:
                raise ValueError('Unknown executable backend adapter')
            if any(ref not in data['components'] for ref in backend.get('depends_on',[])):
                raise ValueError('Unresolved backend dependency: '+key)
    # Dependencies must remain acyclic before they can be resolved for authoring.
    active, complete = set(), set()
    def visit(key):
        if key in active:
            raise ValueError('Cyclic component dependencies')
        if key in complete:
            return
        active.add(key)
        for ref in data['components'][key]['depends_on']:
            visit(ref)
        active.remove(key)
        complete.add(key)
    for key in data['components']:
        visit(key)
    scoped={b['adapter'] for c in data['components'].values() for b in ([c['backend']] if c['backend'] else [])+c.get('backend_bindings',[]) if 'depends_on' in b}
    for adapter in scoped:
        active,complete=set(),set()
        def visit_scoped(key):
            if key in active:raise ValueError('Cyclic backend dependencies: '+adapter)
            if key in complete:return
            active.add(key)
            for ref in _dependencies(data['components'][key],adapter):visit_scoped(ref)
            active.remove(key);complete.add(key)
        for key in data['components']:visit_scoped(key)
    if data['summary']['fully_classified_cards'] != 0 or data['summary']['generic_custom_handler_backend']:
        raise ValueError('Partial library cannot claim complete semantics/general executable handlers')
    if data['summary']['cards_per_variant'] != dict(Counter(c['variant'] for c in data['cards'].values())):
        raise ValueError('Library summary card counts differ')
    if data['summary']['component_count'] != len(data['components']):
        raise ValueError('Library summary component count differs')
    return data


class ComponentLibrary:
    def __init__(self, data):
        self._data = deepcopy(validate_library(data))

    @classmethod
    def load(cls, path=DEFAULT_PATH):
        return cls(json.loads(Path(path).read_text(encoding='utf-8')))

    @property
    def summary(self):
        return deepcopy(self._data['summary'])

    @property
    def version(self):
        return self._data['version']

    def card(self, card_id, variant='BA'):
        if type(card_id) is not int or variant not in ('BA', 'RJ'):
            raise ValueError('Use an integer native card ID and BA/RJ variant')
        try:
            result=deepcopy(self._data['cards'][f'{variant}:{card_id}'])
            observation=self._data.get('native_runtime_observations',{}).get(f'{variant}:{card_id}')
            if observation is not None:result['native_runtime_observation']=deepcopy(observation)
            return result
        except KeyError:
            raise ValueError('Native library covers IDs1..397') from None

    def component(self, component_id):
        return deepcopy(self._data['components'][component_id])

    def search(self, *, text='', layer=None, level=None, variant=None, card_id=None, backend_only=False):
        if layer is not None and layer not in LAYERS or level is not None and level not in LEVELS:
            raise ValueError('Unknown component layer/level')
        if variant is not None and variant not in ('BA', 'RJ'):
            raise ValueError('Unknown variant')
        linked = None
        if card_id is not None:
            linked = set(self.card(card_id, variant or 'BA')['component_ids'])
        query = text.casefold().strip()
        rows = []
        for key, component in self._data['components'].items():
            if linked is not None and key not in linked:
                continue
            if layer and component['layer'] != layer or level and component['level'] != level:
                continue
            if variant and variant not in component['variants'] or backend_only and component['backend'] is None:
                continue
            if query and query not in json.dumps(component, ensure_ascii=False).casefold():
                continue
            rows.append(deepcopy(component))
        return rows

    def resolve(self, component_ids,*,adapter=None):
        """Dependency order only; resolving a graph does not make it executable."""
        if adapter is not None and adapter not in BACKEND_ADAPTERS:raise ValueError('Unknown dependency adapter')
        found, ordered = set(), []
        def visit(key):
            if key in found:
                return
            component = self._data['components'][key]
            for dependency in _dependencies(component,adapter):
                visit(dependency)
            found.add(key)
            ordered.append(deepcopy(component))
        for key in component_ids:
            visit(key)
        return ordered

    def verify_evidence(self, workspace):
        root = Path(workspace).resolve()
        for row in self._data['evidence'].values():
            path = (root/row['path']).resolve()
            if not path.is_relative_to(root) or not path.is_file():
                raise ValueError('Missing or escaped evidence: '+row['path'])
            if path.stat().st_size != row['size'] or hashlib.sha256(path.read_bytes()).hexdigest() != row['sha256']:
                raise ValueError('Evidence changed: '+row['path'])
        return len(self._data['evidence'])

    def preview_smile_counter(self, hp):
        """Native-derived counter formula only; never promises spawns or hits."""
        if type(hp) is not int or not 1 <= hp <= 9999:
            raise ValueError('Smile formula preview requires integer HP1..9999')
        formula = self._data['components']['interaction.smile.hp_counter']['contract'].get('native_formula')
        if not formula:
            raise ValueError('This registry has no native Smile formula contract')
        table = formula['table']
        if len(table) != 8 or any(type(value) is not int for value in table):
            raise ValueError('Invalid native counter table')
        digits = [(hp//10**i) % 10 for i in range(4)]
        mask = 0
        if digits[1]:
            if digits[1] == digits[0]:
                mask |= 1
            if digits[1] == digits[2]:
                mask |= 2
        if digits[2] and digits[2] == digits[3]:
            mask |= 4
        return dict(status='NATIVE_DERIVED_FORMULA_PREVIEW_ONLY', HP=hp, digits_units_first=digits,
                    adjacency_mask=mask, counter=table[mask], expected_spawn_count=None,
                    expected_accepted_hit_count=None, writes_ROM=False,
                    source_component='interaction.smile.hp_counter')

    def prepare_vulcan_hits(self, hits, *, variant='BA', card_id=399, donor_id=246, mode='allocated_experimental'):
        """Validate a request for the existing backend; does not write or patch ROM.

        The nine rows are projectile ordinals, not accepted-contact ordinals.
        Research components cannot be passed through as new executable effects.
        """
        if variant != 'BA' or card_id != 399 or donor_id != 246 or mode != 'allocated_experimental':
            raise ValueError('Registered adapter supports allocated BA399 with native246 only')
        from native_per_hit import STATUS, parse_advanced
        advanced = dict(status=STATUS, multi_hit=dict(hit_policy='actual_collision_only', hits=deepcopy(hits)))
        parse_advanced(advanced)
        components = set()
        fields = {'power': 'hit.power', 'iframe_grant': 'hit.invisible_grant',
                  'pierce_invulnerability': 'hit.invisible_bypass', 'flinch': 'hit.flinch'}
        from native_per_hit import GUARD_REMOVAL_FIELDS
        fields.update({name:'hit.'+name for name in GUARD_REMOVAL_FIELDS})
        fields.update({name:'hit.'+name for name in ('elements','sword','wind','break')})
        for hit in hits:
            components.update(fields[key] for key in fields if key in hit)
            components.update('effect.'+name for name in (hit.get('effects') or {}))
        for key in components:
            if key not in self._data['components']:
                raise ValueError('Component is not registered in this library generation: '+key)
            backend = self._data['components'][key]['backend']
            if not backend or backend['adapter'] != 'vulcan_per_hit':
                raise ValueError('Component has no registered per-hit backend: '+key)
        return advanced, dict(status='EXISTING_EXPERIMENTAL_BACKEND_REQUEST_VALIDATED',
                              component_ids=sorted(components), variant=variant, card_id=card_id,
                              donor_id=donor_id, mode=mode, writes_ROM=False,
                              cold_boot_battle_accepted=False, generic_handler_authoring=False)

    def prepare_chain(self, project=None, *, variant='BA', card_id=399,
                      stage1_damage=None, stage2_damage=91, position_policy='native', hits=None, stage2_hit=None):
        """Bind registered chain/position components to the existing project compiler.

        Returns a new project; does not write files or bypass export validation.
        """
        if variant != 'BA' or card_id != 399 or position_policy not in ('native', 'keep_lockon_anchor'):
            raise ValueError('Registered chain supports BA399 and native/keep_lockon_anchor position only')
        ids = ['action.allocated_chain']
        if stage2_hit is not None:
            self.prepare_wide_hit(stage2_hit, variant=variant, card_id=card_id)
            ids.append('hit.wide_wave.source_program')
        if position_policy == 'keep_lockon_anchor':
            ids.append('action.keep_lockon_anchor')
        resolved = self.resolve(ids)
        for component in resolved:
            if component['id'] != 'allocation.reserved_overlay' and component['backend'] is None:
                raise ValueError('Chain component has no registered executable adapter')
        from action_pipeline import example_plan, apply_plan
        from editor_core import empty_project, validate_project
        plan = example_plan()
        plan['mode'] = 'allocated_experimental'
        plan['position_policy'] = position_policy
        plan['actions'][0]['damage'] = stage1_damage
        plan['actions'][1]['damage'] = stage2_damage
        if stage2_hit is not None:
            plan['actions'][1]['hits'] = [deepcopy(stage2_hit)]
        result, audit = apply_plan(empty_project() if project is None else project, plan)
        if hits is not None:
            advanced, _ = self.prepare_vulcan_hits(hits, variant=variant, card_id=card_id)
            result['cards']['399']['advanced'] = advanced
        validate_project(result)
        audit = dict(audit, library_component_ids=[row['id'] for row in resolved], writes_ROM=False)
        return result, audit

    def prepare_source_program(self, hits, project=None, *, variant='BA', card_id=399, donor_id=1, source_identity=None, owner_scope=None):
        """Prepare independent native source rows through family-scoped registry gates."""
        from native_source_program import STATUS, DONORS, FAMILIES, project_spec, row_policy
        from native_per_hit import GUARD_REMOVAL_FIELDS
        from editor_core import empty_project, validate_project
        if variant not in ('BA','RJ') or type(card_id) is not int or card_id not in {*range(1,398),399} or type(donor_id) is not int or donor_id not in DONORS:
            raise ValueError('Registered source adapter requires a mapped native1..397/custom399 donor variant')
        if source_identity is None:
            allocation=self._data['components'].get('allocation.source_module',{})
            source_identity='captured_factory' if allocation.get('contract',{}).get('captured_factory_identity_backend') else 'legacy_adjacency'
        if source_identity not in ('legacy_adjacency','captured_factory'):
            raise ValueError('Unsupported registered source identity policy')
        family, _, count = DONORS[donor_id]
        if owner_scope is None:
            from native_type95_source import DEFINITIONS
            node=self._data['components'].get('object.source.scene_player_identity',{})
            owner_scope='scene_players' if family in DEFINITIONS and source_identity=='captured_factory' and node.get('contract',{}).get('default_for_type95') else 'local_player'
        if owner_scope not in ('local_player','scene_players'):
            raise ValueError('Unsupported source owner scope')
        policy=row_policy(family)
        result = deepcopy(empty_project() if project is None else project)
        entry = result['cards'].setdefault(str(card_id), {})
        entry.update(effect_donor=donor_id, advanced=dict(status=STATUS, family=family,
            multi_hit=dict(hit_policy=policy, hits=deepcopy(hits))))
        if source_identity=='captured_factory':entry['advanced']['source_identity']=source_identity
        if owner_scope=='scene_players':entry['advanced']['owner_scope']=owner_scope
        programmes=project_spec(result)
        fields = {'power':'hit.power', 'iframe_grant':'hit.invisible_grant',
                  'pierce_invulnerability':'hit.invisible_bypass', 'flinch':'hit.flinch'}
        fields.update({name:'hit.'+name for name in GUARD_REMOVAL_FIELDS})
        fields.update({name:'hit.'+name for name in ('elements','sword','wind','break')})
        fields['terrain']='effect.hit.terrain'
        def admitted(programme):
            own_family=programme['family'];own_donor=programme['donor_id'];own_count=programme['source_rows']
            identity=programme.get('source_identity','legacy_adjacency');own_policy=row_policy(own_family)
            required={'allocation.source_module','hit.source.'+own_family}
            if identity=='captured_factory':required.add('object.source.captured_factory_identity')
            if programme.get('owner_scope')=='scene_players':required.add('object.source.scene_player_identity')
            if own_policy=='native_source_phase':required.add('object.source.native_phase_baseline')
            if own_family in ('trap_counter','anti_sword_counter') and programme['card_id']!=own_donor:required.add('object.source.native_trap_placement_origin')
            for hit in programme['hits']:
                required.update(fields[key] for key in hit if key in fields)
                required.update('effect.'+key for key in (hit.get('effects') or {}))
            for key in required:
                if key not in self._data['components']:
                    raise ValueError('This library generation has no registered standalone source adapter: '+key)
                row=self._data['components'][key]
                bindings=([row['backend']] if row['backend'] is not None else [])+row.get('backend_bindings',[])
                if not any(b['adapter']=='native_source_program' and
                           b.get('context',{}).get('variant')==variant and
                           own_family in b['context'].get('families',[]) and
                           own_donor in b['context'].get('donor_ids',[]) and
                           identity in b['context'].get('source_identities',['legacy_adjacency']) and
                           ('source_rows_by_donor' not in b['context'] or b['context']['source_rows_by_donor'].get(str(own_donor))==own_count) and
                           own_policy in b['context'].get('row_policies',[b['context'].get('row_policy','native_source_ordinal')]) for b in bindings):
                    raise ValueError('Component has no registered source adapter for this donor family: '+key)
            return required
        # A supported edit must not admit an unregistered programme already
        # present on another card. Gate every source in the resulting module.
        all_ids={p['card_id']:admitted(p) for p in programmes};ids=all_ids[card_id]
        validate_project(result);self._admit_selected_modifiers(result,variant);self._admit_native_bundle(result,variant)
        return result, dict(status='EXPERIMENTAL_NATIVE_SOURCE_REQUEST_VALIDATED', component_ids=sorted(ids),
            variant=variant, card_id=card_id, donor_id=donor_id, family=family, source_rows=count,
            source_policy=policy, writes_ROM=False, generic_handler_authoring=False,
            source_guard=('captured_typed_PLAYER_and_saved_native_object_group_iteration' if FAMILIES[family].get('bomblyzer_rows') else
                'captured_typed_PLAYER_constructor_frame_and_counter_role' if FAMILIES[family].get('trap_counter_rows') else
                'captured_native_cast_and_stage_timer' if FAMILIES[family].get('native_stage_timer_rows') else
                'captured_native_parent_profile_and_constructor_frame' if FAMILIES[family].get('typed_profile_parent_source') else
                'captured_PLAYER_factory_and_immutable_cast_cell_propagation' if FAMILIES[family].get('propagated_cell_rows') else
                'captured_type95_PLAYER_root_profile_and_native_requested_cell' if FAMILIES[family].get('native_type95_cell_rows') else
                'captured_type95_PLAYER_root_and_explicit_native_profile_pointer' if FAMILIES[family].get('type95_profile_lineage') else
                'captured_native_early_or_expanded_cache_context' if family=='death_scythe' else
                'captured_native_factory_cell_candidate' if FAMILIES[family].get('native_factory_cell_rows') else
                'captured_native_parent_pattern_slot' if FAMILIES[family].get('native_pattern_slot_rows') else
                'captured_native_factory_index_and_independent_child_profile' if FAMILIES[family].get('native_factory_index_rows') else
                'captured_native_source_travel_remaining_counter' if FAMILIES[family].get('motion_counter_rows') else
                'captured_native_source_motion_state' if FAMILIES[family].get('motion_state_rows') else
                'captured_native_source_collision_reset_epoch' if FAMILIES[family].get('native_epoch_rows') else
                'captured_native_parent_and_optional_Up_detonation_role' if FAMILIES[family].get('conditional_child_rows') else
                'captured_native_cast_and_animation_clock' if FAMILIES[family].get('cast_clock_rows') else
                'captured_native_cast_and_remaining_counter' if FAMILIES[family].get('cast_counter_rows') else
                'captured_native_motion_cast_and_factory_anchor' if FAMILIES[family].get('motion_source_rows') else
                'captured_native_constructor_explicit_PLAYER_and_attempt_ordinal' if FAMILIES[family].get('constructor_ordinal') else
                'captured_controller_factory_chain_to_PLAYER' if any(FAMILIES[family].get(k) for k in ('controller_emissions','indirect_single_source','controller_phase_emissions','controller_index_emissions')) else
                'captured_direct_factory_anchor_is_PLAYER') if source_identity=='captured_factory' else 'previous_object_list_link_is_PLAYER_at_setup',
            source_identity=source_identity,owner_scope=owner_scope,immutable_owner_guard=False,
            generalized_foreign_owner_isolation_accepted=False)

    def prepare_utility_program(self,operations,project=None,*,variant='BA',card_id=399,delay_ticks=2,preserve_native_action=False,owner_scope=None):
        """Gate each ordered utility operation through its registered native adapter."""
        from native_utility_program import STATUS,project_spec,SCENE_OPERATIONS
        from editor_core import empty_project,validate_project
        if variant not in ('BA','RJ') or type(card_id) is not int or card_id not in {*range(1,398),399}:
            raise ValueError('Registered utility adapter requires a mapped native1..397/custom399')
        result=deepcopy(empty_project() if project is None else project)
        native_stone=isinstance(operations,list) and len(operations)==1 and isinstance(operations[0],dict) and operations[0].get('op')=='double_stone'
        if type(preserve_native_action) is not bool:raise ValueError('preserve_native_action must be boolean')
        native_mu=preserve_native_action and isinstance(operations,list) and len(operations)==1 and isinstance(operations[0],dict) and operations[0].get('op')=='mu_rejection'
        native_field=preserve_native_action and isinstance(operations,list) and len(operations)==1 and isinstance(operations[0],dict) and operations[0].get('op')=='field_object' and operations[0].get('kind') in ('mega_crusher','doppel_mirror')
        if preserve_native_action and not (native_stone or native_mu or native_field):raise ValueError('No native action parameter adapter for these operations')
        donor=(124 if operations[0]['kind']=='mega_crusher' else 205) if native_field else 200 if native_mu else 119 if native_stone else 126
        if owner_scope is None:
            node=self._data['components'].get('action.utility.scene_player_identity',{})
            eligible=isinstance(operations,list) and all(isinstance(op,dict) and op.get('op') in SCENE_OPERATIONS for op in operations)
            owner_scope='scene_players' if donor==126 and eligible and node.get('contract',{}).get('default_for_action87') else 'local_player'
        if owner_scope not in ('local_player','scene_players') or owner_scope=='scene_players' and donor!=126:
            raise ValueError('Scene utility scope requires the mapped Recover action')
        result['cards'].setdefault(str(card_id),{}).update(effect_donor=donor,
            advanced=dict(status=STATUS,delay_ticks=delay_ticks,operations=deepcopy(operations)))
        if owner_scope=='scene_players':result['cards'][str(card_id)]['advanced']['owner_scope']=owner_scope
        programmes=project_spec(result)
        if any(p.get('owner_scope')=='scene_players' for p in programmes):
            node=self._data['components'].get('action.utility.scene_player_identity',{})
            bindings=([node['backend']] if node.get('backend') else [])+node.get('backend_bindings',[])
            if not any(b['adapter']=='native_utility_program' and b.get('context',{}).get('variant')==variant and b['context'].get('donor_ids')==[126] for b in bindings):
                raise ValueError('Scene utility ownership is not registered in this library')
        ids={'allocation.utility_module'} if native_stone or native_mu or native_field else {'allocation.utility_module','action.utility.ordered_program'}
        if native_mu:ids.add('action.mu_rejection.native_duration')
        if native_field:ids.add('action.field_object.native_parameters')
        if owner_scope=='scene_players':ids.add('action.utility.scene_player_identity')
        for op in operations:
            ids.add('utility.'+op['op'])
            if op['op']=='field_object' and 'dot_damage' in op:ids.add('effect.native_mirror.dot_damage')
            if op['op']=='panel' and 'duration_ticks' in op:ids.add('utility.panel.attack_duration')
            if op['op']=='panel' and op['kind'] in range(13,18):ids.add('utility.trap_panel_placement')
        for key in ids:
            row=self._data['components'].get(key)
            if row is None:raise ValueError('This library has no registered utility adapter: '+key)
            bindings=([row['backend']] if row['backend'] is not None else [])+row.get('backend_bindings',[])
            valid=[b for b in bindings if b['adapter']=='native_utility_program' and
                b.get('context',{}).get('variant')==variant and b['context'].get('donor_ids')==[donor]]
            if not valid:raise ValueError('Component has no registered utility adapter: '+key)
            if key=='utility.panel' and not any(all(op['kind'] in b['context'].get('panel_kinds',[])
                    for op in operations if op['op']=='panel') for b in valid):
                raise ValueError('Panel kind has no registered utility adapter')
            if key=='utility.gauge_rate' and not any(all(
                    b['context'].get('step_range',[1,0])[0]<=op['step_per_update']<=b['context'].get('step_range',[1,0])[1]
                    for op in operations if op['op']=='gauge_rate') for b in valid):
                raise ValueError('Gauge step has no registered utility adapter')
            if key in ('utility.buster_max','utility.warlock_boost','utility.mu_rejection') and not any(all(
                    b['context'].get('duration_range',[1,0])[0]<=op['duration_ticks']<=b['context'].get('duration_range',[1,0])[1]
                    for op in operations if 'utility.'+op['op']==key) for b in valid):
                raise ValueError('Buff duration has no registered utility adapter')
            if key=='utility.divide_line' and not any(all(all(col in b['context'].get('column_indices',[]) for col in op['columns'])
                    for op in operations if op['op']=='divide_line') for b in valid):
                raise ValueError('Divide Line columns have no registered utility adapter')
            if key=='utility.field_object' and not any(all(op['kind'] in b['context'].get('object_kinds',[])
                    for op in operations if op['op']=='field_object') for b in valid):
                raise ValueError('Field object kind has no registered utility adapter')
            if key=='utility.field_object' and any(op['op']=='field_object' and
                    any(field in op for field in ('hp','duration_ticks')) for op in operations):
                if not self.component(key).get('contract',{}).get('hp_duration_editable'):
                    raise ValueError('Field object HP/lifetime parameters are not registered')
                for field,range_key in [('hp','hp_range'),('duration_ticks','duration_range')]:
                    if not any(all(b['context'].get(range_key,[1,0])[0]<=op[field]<=b['context'].get(range_key,[1,0])[1]
                            for op in operations if op['op']=='field_object' and field in op) for b in valid):
                        raise ValueError('Field object parameter has no registered native range: '+field)
            if key=='utility.double_stone' and not any(all(b['context'].get('hp_range',[1,0])[0]<=v<=b['context'].get('hp_range',[1,0])[1]
                    for v in operations[0]['hp']) for b in valid):
                raise ValueError('Stone HP has no registered native adapter')
            if key=='utility.panel.attack_duration' and not any(all(
                    op['kind'] in b['context'].get('panel_kinds',[]) and
                    b['context'].get('duration_range',[1,0])[0]<=op['duration_ticks']<=b['context'].get('duration_range',[1,0])[1]
                    for op in operations if op['op']=='panel' and 'duration_ticks' in op) for b in valid):
                raise ValueError('Panel duration has no registered utility adapter')
        validate_project(result);self._admit_selected_modifiers(result,variant);self._admit_native_bundle(result,variant)
        return result,dict(status='EXPERIMENTAL_NATIVE_UTILITY_REQUEST_VALIDATED',component_ids=sorted(ids),
            variant=variant,card_id=card_id,donor_id=donor,operations=len(operations),delay_ticks=delay_ticks,
            writes_ROM=False,ordered_operations=not (native_stone or native_mu or native_field),original_donor_initializer_replaced=not (native_stone or native_mu or native_field),
            generic_arbitrary_handler_authoring=False)

    def prepare_authored_action(self,steps,*,finish_tick,project=None,variant='BA',card_id=399,template_id=None):
        """Prepare a bound action timeline; an imported combat template is optional."""
        from native_authored_action import STATUS,ACTION,project_spec
        from editor_core import empty_project,validate_project
        if variant not in ('BA','RJ') or type(card_id) is not int or card_id not in {*range(1,398),399}:raise ValueError('Authored action requires BA/RJ native1..397/custom399')
        if template_id is not None and (type(template_id) is not int or not 1<=template_id<=397):raise ValueError('Optional template requires native1..397')
        result=deepcopy(empty_project() if project is None else project);entry=result['cards'].setdefault(str(card_id),{})
        if template_id is not None:entry['effect_donor']=template_id
        entry['advanced']=dict(status=STATUS,finish_tick=finish_tick,steps=deepcopy(steps));programs=project_spec(result)
        # Gate the complete resulting module, including programmes already in
        # the input project; an older registry must not admit a hidden source.
        operations=[op for p in programs for step in p['steps'] for op in step['operations']]
        source_ops=[op for op in operations if op['op']=='emit_source']
        drain_ops=[op for op in operations if op['op']=='conditional_drain']
        ids={'allocation.authored_action_module','action.authored_timeline',*('utility.'+op['op'] for op in operations if op['op']!='emit_source')}
        drain_ids={'allocation.authored_drain_objects','object.authored.conditional_drain','utility.conditional_drain'}
        if drain_ops:ids.update(drain_ids)
        source_ids={'allocation.authored_source_object','object.authored.single_cell','hit.authored.single_cell'}
        if source_ops:
            from native_per_hit import GUARD_REMOVAL_FIELDS
            fields={'power':'hit.power','iframe_grant':'hit.invisible_grant','pierce_invulnerability':'hit.invisible_bypass','flinch':'hit.flinch',
                **{name:'hit.'+name for name in GUARD_REMOVAL_FIELDS}}
            fields.update({name:'hit.'+name for name in ('elements','sword','wind','break')})
            for op in source_ops:
                source_ids.update(fields[key] for key in op['hit'] if key in fields)
                source_ids.update('effect.'+key for key in (op['hit'].get('effects') or {}))
            ids.update(source_ids)
        if any(op['op']=='panel' and 'duration_ticks' in op for op in operations):ids.add('utility.panel.attack_duration')
        for key in ids:
            node=self._data['components'].get(key)
            if node is None:raise ValueError('This library has no authored action component: '+key)
            bindings=([node['backend']] if node['backend'] else [])+node.get('backend_bindings',[])
            valid=[b for b in bindings if b['adapter']=='native_authored_action' and b.get('context',{}).get('variant')==variant and b['context'].get('action_type')==ACTION]
            valid=[b for b in valid if all(p['card_id'] in b['context'].get('custom_card_ids',[]) or
                b['context'].get('native_card_range',[1,0])[0]<=p['card_id']<=b['context'].get('native_card_range',[1,0])[1] for p in programs)]
            if source_ops and key in source_ids:
                valid=[b for b in valid if b['context'].get('source_kind')=='authored_single_cell' and 'emit_source' in b['context'].get('operations',[])]
                if key=='object.authored.single_cell':
                    valid=[b for b in valid if all(all(b['context'].get(field+'_range',[1,0])[0]<=op[field]<=b['context'].get(field+'_range',[1,0])[1]
                        for field in ['forward_tiles','column_offset','lifetime_ticks']) for op in source_ops)]
            if drain_ops and key in drain_ids:
                valid=[b for b in valid if b['context'].get('consumer_kind')=='conditional_hp_drain' and 'conditional_drain' in b['context'].get('operations',[])]
                valid=[b for b in valid if all(all(b['context'].get(field+'_range',[1,0])[0]<=op[field]<=b['context'].get(field+'_range',[1,0])[1]
                    for field in ['threshold_hp','hp_per_update']) for op in drain_ops)]
            if not valid:raise ValueError('Component has no authored action binding for this origin: '+key)
            if key.startswith('utility.'):
                kind=key.split('.')[1];requested=[op for op in operations if op['op']==kind]
                if not any(kind in b['context'].get('operations',[]) for b in valid):raise ValueError('Utility operation isnot bound to authored actions')
                if kind=='gauge_rate' and not any(all(b['context'].get('step_range',[1,0])[0]<=op['step_per_update']<=b['context'].get('step_range',[1,0])[1] for op in requested) for b in valid):raise ValueError('Gauge step isnot bound to authored actions')
        validate_project(result);self._admit_selected_modifiers(result,variant);self._admit_native_bundle(result,variant)
        resolved=self.resolve(sorted(ids),adapter='native_authored_action')
        audit=dict(status='EXPERIMENTAL_NATIVE_AUTHORED_ACTION_REQUEST_VALIDATED',variant=variant,card_id=card_id,
            component_ids=sorted(ids),resolved_component_ids=[n['id'] for n in resolved],action_type=ACTION,finish_tick=finish_tick,
            steps=len(steps),template_id=entry.get('effect_donor'),donor_required=False,writes_ROM=False,
            tick_unit='native PLAYER action-update callback',new_source_objects=bool(source_ops),source_operations=len(source_ops),
            source_shape='single_cell' if source_ops else None,arbitrary_hitboxes=False,generic_arbitrary_handler_authoring=False)
        if drain_ops:audit.update(conditional_drain_operations=len(drain_ops),conditional_drain_uses_source_hit_rows=False)
        return result,audit

    def prepare_recovery_template(self,template_id,project=None,*,variant='BA',card_id=399,amount=None,action_hold_ticks=2):
        from recovery_templates import RECOVERY_AMOUNTS,COMPONENT,operation
        op=operation(template_id,amount);node=self._data['components'].get(COMPONENT,{})
        binding=node.get('backend') or {}
        if binding.get('adapter')!='native_utility_program' or node.get('contract',{}).get('native_amounts')!={str(k):v for k,v in RECOVERY_AMOUNTS.items()}:
            raise ValueError('Library has no registered Recover template set')
        result,audit=self.prepare_utility_program([op],project=project,variant=variant,card_id=card_id,delay_ticks=action_hold_ticks)
        audit.update(recovery_template_id=template_id,recovery_amount=op['amount'],operations_start='native initializer,without initial wait',
            action_hold_ticks=action_hold_ticks,original_variant_animation_accepted=False)
        return result,audit

    def _admit_native_bundle(self,project,variant='BA'):
        from native_source_program import project_spec as source_spec,STATUS as SOURCE_STATUS
        from native_utility_program import project_spec as utility_spec,STATUS as UTILITY_STATUS
        from native_authored_action import project_spec as action_spec,STATUS as ACTION_STATUS
        groups=dict(source=source_spec(project),utility=utility_spec(project),authored=action_spec(project))
        if sum(bool(p) for p in groups.values())<2:return
        node=self._data['components'].get('allocation.native_module_bundle',{});bindings=([node['backend']] if node.get('backend') else [])+node.get('backend_bindings',[])
        binding=next((b for b in bindings if b['adapter']=='native_module_bundle' and b.get('context',{}).get('variant')==variant),{})
        if binding.get('adapter')!='native_module_bundle' or binding.get('context',{}).get('variant')!=variant or not all(
            style in binding['context'].get('styles',[]) for style,programs in groups.items() if programs):
            raise ValueError('Library has no registered shared source/utility/authored allocation')
        statuses=dict(source=SOURCE_STATUS,utility=UTILITY_STATUS,authored=ACTION_STATUS)
        # A single-style view terminates this validation recursion. Each existing
        # adapter retains its own field/variant admission, including hidden rows.
        for style,programs in groups.items():
            if not programs:continue
            solo=deepcopy(project)
            for entry in solo['cards'].values():
                if entry.get('advanced',{}).get('status') in set(statuses.values())-{statuses[style]}:entry.pop('advanced')
            first=programs[0]
            if style=='source':self.prepare_source_program(first['hits'],project=solo,variant=variant,card_id=first['card_id'],donor_id=first['donor_id'],source_identity=first.get('source_identity','legacy_adjacency'),owner_scope=first.get('owner_scope','local_player'))
            elif style=='authored':self.prepare_authored_action(first['steps'],finish_tick=first['finish_tick'],project=solo,variant=variant,card_id=first['card_id'])
            else:
                for p in programs:self.prepare_utility_program(p['operations'],project=solo,variant=variant,card_id=p['card_id'],delay_ticks=p['delay_ticks'],preserve_native_action=p['action_type'] in (36,80,84,91),owner_scope=p.get('owner_scope','local_player'))

    def _admit_selected_modifiers(self,project,variant='BA'):
        from native_selected_modifier import project_spec,FIELDS
        programs=project_spec(project)
        if not programs:return []
        required={'allocation.selected_modifier','interaction.selection.configurable_previous_card_modifier'}
        if any('element_condition' in p for p in programs):required.add('interaction.selection.modifier_element_condition')
        for key in required:
            row=self._data['components'].get(key,{})
            bindings=([row['backend']] if row.get('backend') else [])+row.get('backend_bindings',[])
            if not any(b['adapter']=='native_selected_modifier' and b.get('context',{}).get('variant')==variant and
                       all(k in b['context'].get('fields',[]) for p in programs for k in FIELDS if p[k] is not None)
                       for b in bindings):raise ValueError('Library has no registered selected modifier adapter: '+key)
            if key=='interaction.selection.modifier_element_condition' and not any(all(p['element_condition'] in b.get('context',{}).get('element_conditions',[]) for p in programs if 'element_condition' in p) for b in bindings):
                raise ValueError('Library has no registered modifier element condition')
        return sorted(required)

    def prepare_native_bomblyzer_damage(self,data,damage,project=None,*,variant='BA',card_id):
        from native_bomblyzer import prepare_damage,COMPONENT
        from editor_core import empty_project,validate_project
        if variant not in ('BA','RJ') or type(card_id) is not int or not 1<=card_id<=406:raise ValueError('Native Bomblyzer parameters require a supported BA/RJ metadata identity')
        project=empty_project() if project is None else project;validate_project(project)
        result,current=prepare_damage(data,project,card_id,damage)
        row=self._data['components'].get(COMPONENT,{})
        bindings=([row['backend']] if row.get('backend') else [])+row.get('backend_bindings',[])
        if not any(b['adapter']=='native_card_parameter' and b.get('context',{}).get('variant')==variant and b['context'].get('donor_ids')==[120]
                and b['context'].get('parameter')=='base_explosion_damage' and b['context'].get('damage_range',[1,0])[0]<=damage<=b['context'].get('damage_range',[1,0])[1] for b in bindings):
            raise ValueError('Library has no registered native Bomblyzer damage backend')
        return result,dict(status='NATIVE_BOMBLYZER_DAMAGE_REQUEST_VALIDATED',component_ids=[COMPONENT],card_id=card_id,donor_id=current['donor_id'],
            variant=variant,base_explosion_damage=damage,native_handler_preserved=True,writes_ROM=False)

    def prepare_native_card_parameter(self,data,values,project=None,*,variant='BA',card_id):
        from native_card_parameters import prepare_threshold,COMPONENT,DARKNESS_COMPONENT
        from editor_core import empty_project,validate_project
        if variant not in ('BA','RJ') or type(card_id) is not int or card_id not in {*range(1,398),399}:raise ValueError('Native card parameters require a mapped BA/RJ card identity')
        if not isinstance(values,dict) or set(values)!={'threshold_hp'}:raise ValueError('Native Black Hole requires threshold_hp only')
        project=empty_project() if project is None else project
        validate_project(project)
        result,current=prepare_threshold(data,project,card_id,values['threshold_hp'])
        component=DARKNESS_COMPONENT if current['mode']==1 else COMPONENT
        row=self._data['components'].get(component,{})
        bindings=([row['backend']] if row.get('backend') else [])+row.get('backend_bindings',[])
        if not any(b['adapter']=='native_card_parameter' and b.get('context',{}).get('variant')==variant and current['donor_id'] in b['context'].get('donor_ids',[]) and b['context'].get('mode')==current['mode'] and b['context'].get('threshold_hp_range',[1,0])[0]<=values['threshold_hp']<=b['context'].get('threshold_hp_range',[1,0])[1] for b in bindings):
            raise ValueError('Library has no registered native Black Hole parameter backend')
        return result,dict(status='NATIVE_CARD_PARAMETER_REQUEST_VALIDATED',component_ids=[component],card_id=card_id,donor_id=current['donor_id'],mode=current['mode'],variant=variant,threshold_hp=values['threshold_hp'],native_handler_preserved=True,writes_ROM=False)

    def prepare_selected_modifier(self,values,project=None,*,variant='BA',card_id=399):
        from editor_core import empty_project,validate_project
        from native_selected_modifier import validate_programs,FIELDS,validate_fields
        if variant not in ('BA','RJ'):raise ValueError('Selected modifier variant is not mapped')
        validate_fields(values)
        validate_programs([dict(card_id=card_id,**deepcopy(values))])
        result=deepcopy(empty_project() if project is None else project)
        result['cards'].setdefault(str(card_id),{})['selected_modifier']=deepcopy(values)
        ids=self._admit_selected_modifiers(result,variant);validate_project(result);self._admit_native_bundle(result,variant)
        return result,dict(status='EXPERIMENTAL_NATIVE_SELECTED_MODIFIER_REQUEST_VALIDATED',component_ids=ids,
            variant=variant,card_id=card_id,fields=[k for k in FIELDS if values[k] is not None]+(['element_condition'] if 'element_condition' in values else []),writes_ROM=False,
            phase='Native selection confirmation before casting',target='Previous queued card onlywhen nativeflags allow',
            per_hit_overrides_have_priority=True,zero_clears_active_target=False)

    def prepare_wide_hit(self, hit, *, variant='BA', card_id=399, donor_id=57, phase_index=1):
        """Bind a single Wide source row; field adapters are checked individually."""
        if variant!='BA' or type(card_id) is not int or card_id!=399 or type(donor_id) is not int or donor_id!=57 or type(phase_index) is not int or phase_index!=1:
            raise ValueError('Registered Wide adapter requires BA399 phase2/native57')
        from native_per_hit import validate_hit, GUARD_REMOVAL_FIELDS
        validate_hit(hit)
        fields={'power':'hit.power','iframe_grant':'hit.invisible_grant',
                'pierce_invulnerability':'hit.invisible_bypass','flinch':'hit.flinch'}
        fields.update({name:'hit.'+name for name in GUARD_REMOVAL_FIELDS})
        fields.update({name:'hit.'+name for name in ('elements','sword','wind','break')})
        ids={'hit.wide_wave.source_program'}
        ids.update(fields[key] for key in hit if key in fields)
        ids.update('effect.'+key for key in (hit.get('effects') or {}))
        for key in ids:
            if key not in self._data['components']:
                raise ValueError('This library generation has no registered Wide per-hit adapter: '+key)
            row=self._data['components'][key]
            bindings=([row['backend']] if row['backend'] is not None else [])+row.get('backend_bindings',[])
            if not any(b['adapter']=='wide_phase_hit' for b in bindings):
                raise ValueError('Component has no registered Wide source adapter: '+key)
        return deepcopy(hit),dict(status='EXISTING_EXPERIMENTAL_WIDE_SOURCE_REQUEST_VALIDATED',
            component_ids=sorted(ids),variant=variant,card_id=card_id,donor_id=donor_id,
            phase_index=phase_index,source_rows=1,writes_ROM=False,generic_handler_authoring=False,
            source_guard='previous_object_list_link_is_PLAYER_at_setup',immutable_owner_guard=False)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--library', type=Path, default=DEFAULT_PATH)
    parser.add_argument('--card', type=int)
    parser.add_argument('--variant', choices=['BA', 'RJ'], default='BA')
    parser.add_argument('--layer', choices=LAYERS)
    parser.add_argument('--search', default='')
    parser.add_argument('--backend-only', action='store_true')
    parser.add_argument('--verify-evidence', type=Path)
    parser.add_argument('--smile-hp', type=int)
    parser.add_argument('--native-observation',type=int,help='Read bounded runtime evidence;does not imply a working backend')
    args = parser.parse_args()
    library = ComponentLibrary.load(args.library)
    if args.verify_evidence:
        print(json.dumps(dict(verified_evidence_files=library.verify_evidence(args.verify_evidence))))
    elif args.native_observation is not None:
        print(json.dumps(library.card(args.native_observation,args.variant).get('native_runtime_observation'),ensure_ascii=True,indent=2))
    elif args.smile_hp is not None:
        print(json.dumps(library.preview_smile_counter(args.smile_hp), indent=2))
    elif args.card or args.layer or args.search or args.backend_only:
        print(json.dumps(library.search(text=args.search, layer=args.layer, card_id=args.card,
                         variant=args.variant, backend_only=args.backend_only), ensure_ascii=True, indent=2))
    else:
        print(json.dumps(library.summary, indent=2))


if __name__ == '__main__':
    main()
