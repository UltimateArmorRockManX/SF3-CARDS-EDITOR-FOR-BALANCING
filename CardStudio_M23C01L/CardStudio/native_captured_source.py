"""Capture mapped factory anchor and selected row before native source setup.

This supports only the verified direct PLAYER factories. The anchor is captured
from the factory's explicit allocator argument, not read from a mutable list
link. It is not generalized ownership inference for indirect native emitters.
"""
from native_source_program import FAMILIES, ORIGINAL, row_source
from native_direct_sources import DEFINITIONS as DIRECT_SOURCES

ALLOCATOR = 0x02009ed8
RELEASE = 0x0213826c
RECORD_COUNT = 32
RECORD_BYTES = 16
FACTORIES = {
    'cannon': dict(allocation_hook=0x0213f2ee, release_hooks=[0x0213f430,0x0213f43c]),
    'slash': dict(allocation_hook=0x021401aa, release_hooks=[0x0214e160,0x0214e16c]),
    'mini_grenade': dict(allocation_hook=0x0214010a, release_hooks=[0x0214fb90,0x0214fb9c]),
}
FACTORIES.update({name:dict(allocation_hook=d['allocation_hook'],release_hooks=d['release_hooks']) for name,d in DIRECT_SOURCES.items()})


def allocation_wrapper(family, programs, phase_baselines=False, controller=False, failed_callback=None,origin_cell=False):
    prefix='capture_'+family
    motion=any(FAMILIES[p['family']].get('motion_source_rows') for p in programs)
    casts=list(dict.fromkeys(p['family'] for p in programs if FAMILIES[p['family']].get('motion_source_rows') or FAMILIES[p['family']].get('cast_counter_rows')))
    roles=bool(casts) or any(FAMILIES[p['family']].get('factory_role_rows') for p in programs)
    capture_caller=' ldr r4,[sp,#60]\n str r4,[sp,#8]\n' if roles else ''
    indexed=any(FAMILIES[p['family']].get('native_factory_index_rows') for p in programs)
    if indexed:
        if roles:raise ValueError('Factory index and caller origin cannot share scratch storage')
        capture_caller=' ldr r4,[sp,#40]\n str r4,[sp,#8]\n' # Original native r7 loop index, before allocator calls.
    if any(FAMILIES[p['family']].get('native_factory_cell_rows') for p in programs):
        if indexed or roles:raise ValueError('Factory cell capture requires its own scratch value')
        from native_thunder_source import cell_capture
        capture_caller=cell_capture(DIRECT_SOURCES[family].get('native_factory_cell_offset',0),DIRECT_SOURCES[family].get('native_factory_cell_register',7))
    choices='';rows=''
    bounded_pools=len(programs)>8 and any(FAMILIES[p['family']].get('native_factory_cell_rows') or FAMILIES[p['family']].get('shot_counter_rows') or FAMILIES[p['family']].get('native_stage_timer_rows') or FAMILIES[p['family']].get('piranha_lineage') for p in programs)
    for index,program in enumerate(programs):
        label=prefix+'_program'+str(index)
        choices+=f''' ldr r0,={program['card_id']}
 cmp r6,r0
 bne {label}_next
 cmp r7,#{program['action_type']}
 beq {label}_matched
 b {prefix}_return
{label}_matched:
'''
        if FAMILIES[program['family']].get('native_factory_cell_rows'):
            from native_thunder_source import cell_selection
            choices+=cell_selection(prefix,label,DIRECT_SOURCES[program['family']].get('native_factory_cell_depths',3))
        elif FAMILIES[program['family']].get('native_factory_index_rows'):
            choices+=f''' ldr r0,[sp,#24]
{label}_index_ready:
 cmp r0,#3
 blo {label}_index_valid
 b {prefix}_return
{label}_index_valid:
 strb r0,[r4,#9]
 movs r1,#28
 muls r0,r1,r0
 ldr r1,={label}_rows
 adds r1,r1,r0
'''
        elif FAMILIES[program['family']].get('conditional_child_rows'):
            choices+=f' ldr r1,={label}_rows\n'
        elif FAMILIES[program['family']].get('phase_rows'):
            choices+=f' ldr r1,={label}_rows\n'
        elif FAMILIES[program['family']].get('factory_role_rows'):
            from native_factory_roles import role_selection
            choices+=role_selection(program['family'],prefix,label)
        elif FAMILIES[program['family']].get('motion_source_rows'):
            from native_jet_motion import motion_selection
            choices+=motion_selection(prefix,label)
        elif FAMILIES[program['family']].get('shot_counter_rows'):
            from native_mad_vulcan_source import root_selection
            choices+=root_selection(prefix,label,program)
        elif FAMILIES[program['family']].get('cast_counter_rows'):
            from native_cast_source import ordinal_selection
            choices+=ordinal_selection(program['family'],prefix,label,program)
        elif program['source_rows']>1 and not controller:
            choices+=f''' ldr r0,=0x021C18AC
 ldrh r0,[r0,#0x26]
 cmp r0,#1
 bhs {label}_min
 b {prefix}_return
{label}_min:
 cmp r0,#{program['source_rows']}
 bls {label}_max
 b {prefix}_return
{label}_max:
 movs r1,#{program['source_rows']}
 subs r0,r1,r0
 movs r1,#28
 muls r0,r1,r0
 ldr r1,={label}_rows
 adds r1,r1,r0
'''
        else:choices+=f' ldr r1,={label}_rows\n'
        choices+=f''' str r1,[r4,#12]
 b {prefix}_return
{label}_next:
'''
        if bounded_pools:
            choices+=f' b {label}_pool_end\n.align 2\n.ltorg\n{label}_pool_end:\n'
        rows+='.align 2\n'+label+'_rows:\n'
        if FAMILIES[program['family']].get('phase_rows'):
            from native_per_hit import FLAG_FIELDS,effect_rows
            flag_mask=sum(bit for name,bit in FLAG_FIELDS.items() if any(h.get(name) is not None for h in program['hits']))
            effect_mask=0
            for hit in program['hits']:effect_mask|=effect_rows(hit)[0]
            rows+=f'.word {flag_mask}\n.hword {int(any(h.get("power") is not None for h in program["hits"]))},{effect_mask}\n'
        rows+=''.join(row_source(h) for h in program['hits'])
    clear_baseline=' bl capture_phase_clear_slot\n' if phase_baselines else ''
    failed_call=' bl '+failed_callback+'\n' if failed_callback else ''
    origin_capture=f''' movs r1,#0x55
 ldrb r0,[r5,r1]
 movs r1,#0x2e
 ldrsb r1,[r5,r1]
 cmp r1,#0
 bge {prefix}_origin_forward
 movs r1,#8
 orrs r0,r1
{prefix}_origin_forward:
 strb r0,[r4,#9]
''' if origin_cell else ''
    motion_origin=(''.join(' ldr r0,[sp,#8]\n bl source_'+f+'_factory_origin\n' for f in casts)+' ldr r0,[sp,#12]\n ldr r1,[sp,#16]\n ldr r2,[sp,#20]\n ldr r3,[sp,#24]\n') if casts else ''
    return f'''.global {prefix}_allocation
.thumb_func
{prefix}_allocation:
 push {{r0-r7,lr}}
 sub sp,#12
{capture_caller} ldr r4,[sp,#48]
 str r4,[sp]
 ldr r5,[sp,#52]
 str r5,[sp,#4]
 ldr r6,=0x0221D7A8
 ldrb r7,[r6,#1]
 ldrh r6,[r6,#8]
{motion_origin} ldr r4,={ALLOCATOR|1}
 blx r4
 push {{r0-r3}}
 cmp r0,#0
 bne {prefix}_allocated
{failed_call} b {prefix}_return
{prefix}_allocated:
 adds r4,r0,#0
 ldr r0,=source_capture_records
 movs r1,#{RECORD_COUNT}
 movs r2,#0
{prefix}_find:
 ldr r3,[r0]
 cmp r3,r4
 beq {prefix}_slot
 cmp r3,#0
 bne {prefix}_next
 cmp r2,#0
 bne {prefix}_next
 adds r2,r0,#0
{prefix}_next:
 adds r0,#{RECORD_BYTES}
 subs r1,#1
 bne {prefix}_find
 cmp r2,#0
 bne {prefix}_free_slot
 b {prefix}_return
{prefix}_free_slot:
 adds r0,r2,#0
{prefix}_slot:
 str r4,[r0]
 str r5,[r0,#4]
 lsls r1,r6,#16
 orrs r1,r7
 str r1,[r0,#8]
 movs r1,#0
 str r1,[r0,#12]
{clear_baseline} adds r4,r0,#0
 ldr r0,=0x021C18AC
 cmp r5,r0
 beq {prefix}_direct_PLAYER
 b {prefix}_return
{prefix}_direct_PLAYER:
{origin_capture}{choices}
{prefix}_return:
 pop {{r0-r3}}
 add sp,#12
 add sp,#16
 pop {{r4-r7,pc}}
.align 2
.ltorg
{rows}
'''


def source_wrapper(family, call_original=True, *,vtable=None,native_original=ORIGINAL,native_snapshot=False):
    prefix='source_'+family
    vtable=FAMILIES[family]['vtable'] if vtable is None else vtable
    original=f' ldr r3,={native_original|1}\n blx r3\n' if call_original else ''
    snapshot=f' adds r0,r4,#0\n.global {prefix}_native_snapshot_ready\n{prefix}_native_snapshot_ready:\n nop\n' if native_snapshot else ''
    return f'''.global {prefix}_wrapper,{prefix}_profile_ready
.thumb_func
{prefix}_wrapper:
 push {{r3-r7,lr}}
 adds r4,r0,#0
{original} push {{r0-r3}}
{snapshot}\
 ldr r0,[r4]
 ldr r1,={vtable}
 cmp r0,r1
 beq {prefix}_vtable
 b {prefix}_done
{prefix}_vtable:
 ldr r0,=source_capture_records
 movs r1,#{RECORD_COUNT}
{prefix}_lookup:
 ldr r2,[r0]
 cmp r2,r4
 beq {prefix}_found
 adds r0,#{RECORD_BYTES}
 subs r1,#1
 bne {prefix}_lookup
 b {prefix}_done
{prefix}_found:
 ldr r1,[r0,#4]
 ldr r2,=0x021C18AC
 cmp r1,r2
 beq {prefix}_anchor
 b {prefix}_done
{prefix}_anchor:
 ldr r7,[r0,#12]
 cmp r7,#0
 bne {prefix}_row
 b {prefix}_done
{prefix}_row:
 adds r3,r4,#0
 movs r0,#0x43
 lsls r0,r0,#2
 ldr r4,[r4,r0]
 cmp r4,#0
 bne {prefix}_block
 b {prefix}_done
{prefix}_block:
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
'''


def release_wrapper(phase_baselines=False):
    clear_baseline=' adds r0,r1,#0\n bl capture_phase_clear_slot\n' if phase_baselines else ''
    return f'''.global source_capture_release
.thumb_func
source_capture_release:
 push {{r0-r4,lr}}
 ldr r1,=source_capture_records
 movs r2,#{RECORD_COUNT}
source_capture_release_find:
 ldr r3,[r1]
 cmp r3,r0
 beq source_capture_release_found
 adds r1,#{RECORD_BYTES}
 subs r2,#1
 bne source_capture_release_find
 b source_capture_release_done
source_capture_release_found:
{clear_baseline} movs r2,#0
 str r2,[r1]
 str r2,[r1,#4]
 str r2,[r1,#8]
 str r2,[r1,#12]
source_capture_release_done:
 pop {{r0-r4}}
 pop {{r3}}
 mov lr,r3
 ldr r3,={RELEASE|1}
 bx r3
.align 2
.ltorg
'''


def captured_source(programs):
    from native_source_program import module_source,deferred_hooks_required
    # Parameter variants retain distinct public families/contracts. Compatible
    # renderers share one allocator/setup/update owner within the module.
    rendered=[]
    for p in programs:
        model=FAMILIES[p['family']];p=dict(p,family=model.get('renderer_family',p['family']))
        if 'renderer_phase_rows' in model:
            indices=model['renderer_phase_rows'];assert len(indices)==len(p['hits']) and len(set(indices))==len(indices) and all(0<=i<6 for i in indices)
            hits=[{} for _ in range(6)]
            for index,hit in zip(indices,p['hits']):hits[index]=hit
            p.update(source_rows=6,hits=hits)
        rendered.append(p)
    programs=rendered
    # Reuse the stable constructor header, without any legacy family wrapper.
    source=module_source([]).replace('.align 2\nmodule_ctor_table: .word 0\n','')
    hooks=[]
    phase_baselines=any(FAMILIES[p['family']].get('phase_rows') for p in programs)
    shared_slash=[p for p in programs if p['family'] in ('slash','windy_attack','hammer','jet','flash_spear','dance','thousand_kick')]
    has_slash=bool(shared_slash)
    has_air=any(p['family']=='air_spread' for p in programs)
    has_mad=any(p['family']=='mad_vulcan' for p in programs)
    has_mu=any(p['family']=='mu_technology' for p in programs)
    reuse_cast=has_mad or has_mu
    for family in FAMILIES:
        if family=='panel_storm':continue
        if family in ('air_spread','windy_attack','hammer','jet','flash_spear','dance','thousand_kick','mad_vulcan','mu_technology') or FAMILIES[family].get('type95_profile_lineage'):continue
        selected=[p for p in programs if p['family']==family]
        if family=='cannon' and (has_air or reuse_cast):
            selected=[p for p in programs if p['family'] in ('cannon','air_spread','mad_vulcan','mu_technology')]
        if family=='slash':selected=shared_slash
        if not selected:continue
        if FAMILIES[family].get('piranha_lineage'):continue
        if FAMILIES[family].get('trap_counter_rows') or FAMILIES[family].get('bomblyzer_rows'):continue
        if FAMILIES[family].get('count_bomb_lineage'):continue
        if FAMILIES[family].get('typed_profile_parent_source'):continue
        if FAMILIES[family].get('typed_parent_slash_source'):
            from native_inazuma_head_source import inazuma_head_source
            assembly,extra_hooks=inazuma_head_source(selected,phase_baselines,has_slash or any(p['family'] in ('drill_arm','beast_swing','heavy_dawn') for p in programs))
            source+=assembly;hooks.extend(extra_hooks);continue
        if FAMILIES[family].get('typed_mixed_parent_rows'):
            from native_heavy_dawn_source import heavy_dawn_source
            assembly,extra_hooks=heavy_dawn_source(selected,phase_baselines,has_slash or any(p['family'] in ('drill_arm','beast_swing') for p in programs))
            source+=assembly;hooks.extend(extra_hooks);continue
        if FAMILIES[family].get('propagated_cell_rows'):
            from native_flame_source import flame_source
            assembly,extra_hooks=flame_source(selected,phase_baselines)
            source+=assembly;hooks.extend(extra_hooks);continue
        if FAMILIES[family].get('controller_index_emissions'):
            from native_parent_source import parent_source
            assembly,extra_hooks=parent_source(family,selected,phase_baselines)
            source+=assembly;hooks.extend(extra_hooks)
            continue
        if FAMILIES[family].get('controller_phase_emissions'):
            from native_bubble_hook_source import bubble_hook_source
            assembly,extra_hooks=bubble_hook_source(selected,phase_baselines)
            source+=assembly;hooks.extend(extra_hooks)
            continue
        if FAMILIES[family].get('constructor_ordinal'):
            from native_vulcan_source import vulcan_source
            assembly,extra_hooks=vulcan_source(selected,phase_baselines)
            source+=assembly;hooks.extend(extra_hooks)
            continue
        if FAMILIES[family].get('controller_emissions'):
            from native_controller_source import controller_source
            assembly,extra_hooks=controller_source(selected,phase_baselines,has_slash)
            source+=assembly;hooks.extend(extra_hooks)
            continue
        if FAMILIES[family].get('indirect_single_source'):
            from native_beast_source import beast_source
            owned=has_slash or any(p['family']=='drill_arm' for p in programs)
            assembly,extra_hooks=beast_source(selected,phase_baselines,owned)
            source+=assembly;hooks.extend(extra_hooks)
            continue
        factory=FACTORIES[family]
        source+=allocation_wrapper(family,selected,phase_baselines)
        if family=='cannon' and has_air:
            from native_air_spread_source import air_spread_source
            air_asm,air_hook=air_spread_source()
            source+=source_wrapper('cannon',call_original=False)+air_asm
            hooks.append(air_hook)
        elif FAMILIES[family].get('motion_state_rows') or FAMILIES[family].get('motion_counter_rows'):
            from native_motion_state_source import phase_source
            phase_asm,phase_hooks=phase_source(family,DIRECT_SOURCES[family])
            source+=phase_asm;hooks.extend(phase_hooks)
        elif family=='kogarashi':
            from native_kogarashi_source import phase_source
            phase_asm,phase_hooks=phase_source()
            source+=phase_asm;hooks.extend(phase_hooks)
        elif FAMILIES[family].get('phase_rows'):
            from native_phase_source import phase_source
            phase_asm,phase_hook=phase_source(selected)
            source+=phase_asm;hooks.append(phase_hook)
        else:source+=source_wrapper(family,native_original=DIRECT_SOURCES.get(family,{}).get('setup_original',ORIGINAL))
        hooks.extend([dict(address=factory['allocation_hook'],original=ALLOCATOR,symbol='capture_'+family+'_allocation'),
            dict(address=FAMILIES[family]['hook'],original=DIRECT_SOURCES.get(family,{}).get('setup_original',ORIGINAL),
                symbol='source_air_spread_wrapper' if family=='cannon' and has_air else 'source_'+family+'_wrapper')])
        hooks.extend(dict(address=address,original=RELEASE,symbol='source_capture_release') for address in factory['release_hooks'])
    if any(FAMILIES[p['family']].get('typed_profile_parent_source') for p in programs):
        from native_missile_source import render
        assembly,extra_hooks=render(programs,phase_baselines,any(h['address']==0x2156fc4 for h in hooks))
        source+=assembly;hooks.extend(extra_hooks)
    if any(p['family']=='jet' for p in programs):
        from native_jet_motion import jet_source
        assembly,extra_hooks=jet_source(shared_slash,phase_baselines,force_reuse=reuse_cast)
        source+=assembly;hooks.extend(extra_hooks)
    if any(p['family']=='flash_spear' for p in programs):
        from native_cast_source import render_cast
        assembly,extra_hooks=render_cast(shared_slash,phase_baselines,'flash_spear',force_reuse=reuse_cast)
        source+=assembly;hooks.extend(extra_hooks)
    if any(p['family']=='dance' for p in programs):
        from native_cast_source import render_cast
        assembly,extra_hooks=render_cast(shared_slash,phase_baselines,'dance',force_reuse=reuse_cast)
        source+=assembly;hooks.extend(extra_hooks)
    if any(p['family']=='thousand_kick' for p in programs):
        from native_cast_source import render_cast
        assembly,extra_hooks=render_cast(shared_slash,phase_baselines,'thousand_kick',force_reuse=reuse_cast)
        source+=assembly;hooks.extend(extra_hooks)
    if reuse_cast:
        from native_cast_source import render_cast
        cannon_programs=[p for p in programs if p['family'] in ('cannon','air_spread','mad_vulcan','mu_technology')]
        for cast_family,enabled in [('mad_vulcan',has_mad),('mu_technology',has_mu)]:
            if enabled:
                assembly,extra_hooks=render_cast(cannon_programs,phase_baselines,cast_family,force_reuse=True)
                source+=assembly;hooks.extend(extra_hooks)
    if any(p['family']=='rolling_nuts' for p in programs):
        from native_related_source import related_source
        assembly,extra_hooks=related_source(programs,has_slash or any(p['family'] in ('drill_arm','beast_swing') for p in programs),phase_baselines)
        source+=assembly;hooks.extend(extra_hooks)
    if any(p['family']=='skull_arrow' for p in programs):
        from native_skull_arrow_source import child_source
        assembly,extra_hooks=child_source(programs,phase_baselines)
        source+=assembly;hooks.extend(extra_hooks)
    if any(FAMILIES[p['family']].get('type95_profile_lineage') for p in programs):
        from native_type95_source import type95_source
        shared_setup=next((h for h in hooks if h['address']==0x02162e2a),None)
        tail_setups={h['address']:h['symbol'] for h in hooks if h['address'] in (0x02162e2a,0x02156fc4)}
        assembly,extra_hooks=type95_source(programs,phase_baselines,any(h['address']==0x0214dff0 for h in hooks),shared_setup['symbol'] if shared_setup else None,tail_setups)
        if shared_setup and any(h['address']==0x02162e2a for h in extra_hooks):
            assert shared_setup['original']==0x02138ea0
            hooks.remove(shared_setup)
        source+=assembly;hooks.extend(extra_hooks)
    if any(p['family']=='count_bomb' for p in programs):
        from native_count_bomb import render
        selected=[p for p in programs if p['family']=='count_bomb']
        assembly,extra_hooks=render(selected,phase_baselines,any(h['address']==0x0214dff0 for h in hooks))
        source+=assembly;hooks.extend(extra_hooks)
    if any(p['family'] in ('leo_kingdom_gx','light_of_saint') for p in programs):
        from native_leo_source import render
        source,extra_hooks=render(programs,source)
        hooks.extend(extra_hooks)
    if any(p['family']=='g_meteor_laser' for p in programs):
        from native_gmeteor_source import render
        source,extra_hooks=render(programs,source,any(h['address']==0x0214dff0 for h in hooks))
        hooks=[h for h in hooks if h['address']!=0x0217e100]
        hooks.extend(extra_hooks)
    if any(p['family']=='club_strong' for p in programs):
        from native_club_source import render
        assembly,extra_hooks=render(programs)
        source+=assembly;hooks.extend(extra_hooks)
    if any(p['family']=='sirius' for p in programs):
        from native_sirius_source import render
        assembly,extra_hooks=render(programs)
        source+=assembly;hooks.extend(extra_hooks)
    if any(p['family']=='wing_blade' for p in programs):
        from native_wing_source import render
        assembly,extra_hooks=render(programs,phase_baselines,any(h['address']==0x0213ef2c for h in hooks))
        source+=assembly;hooks.extend(extra_hooks)
    if any(p['family']=='piranha' for p in programs):
        from native_piranha_source import render
        source,hooks=render(programs,source,hooks,phase_baselines)
    storm=[p for p in programs if p['family']=='panel_storm']
    if storm:
        if not any(FAMILIES[p['family']].get('type95_profile_lineage') for p in programs):
            from native_type95_controller_context import render as render_context
            assembly,extra_hooks=render_context([],phase_baselines,storm_programs=storm)
            source+=assembly;hooks.extend(extra_hooks)
        if not any(h['address']==0x0213ef2c for h in hooks):
            source+=source_wrapper('cannon')
            hooks.append(dict(address=0x0213ef2c,original=ORIGINAL,symbol='source_cannon_wrapper'))
    if any(FAMILIES[p['family']].get('trap_counter_rows') for p in programs):
        from native_trap_source import render as trap_render
        source,hooks=trap_render(programs,source,hooks,phase_baselines)
    if any(p['family']=='bomblyzer' for p in programs):
        from native_bomblyzer import render_sources
        source,hooks=render_sources(programs,source,hooks,phase_baselines)
    source+=release_wrapper(phase_baselines)
    if deferred_hooks_required(programs):
        from native_source_installer import finalizer_source,FINALIZER_HOOK,FINALIZER_ORIGINAL
        # The native chains converge after saving their original return address.
        # Retire once at that actual lifetime end, rather than class call sites.
        hooks=[h for h in hooks if h['symbol'] not in ('source_capture_release',
            'source_capture_controller_release','source_capture_beast_controller_release')]
        hooks.append(dict(address=FINALIZER_HOOK,original=FINALIZER_ORIGINAL,
            symbol='source_capture_actual_finalizer',encoding='thumb_inline'))
        source+=finalizer_source(phase_baselines)
    if phase_baselines:
        from native_phase_source import baseline_helpers
        source+=baseline_helpers()
    source+=f'''.align 2
.global source_capture_records,source_capture_records_end
source_capture_records: .space {RECORD_COUNT*RECORD_BYTES}
source_capture_records_end:
.align 2
module_ctor_table: .word 0
'''
    return source,hooks
