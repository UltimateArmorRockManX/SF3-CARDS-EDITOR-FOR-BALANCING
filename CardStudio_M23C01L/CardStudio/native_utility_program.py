"""Bounded BA utility actions with ordered native health/protection/panel ops.

The new handler replaces the mapped Recover initialization only for explicitly
programmed PLAYER card IDs. Other actors/cards retain native initialization.
Programs own their action delay; they do not run the donor's Recover10 first.
This is separate from source-hit modules; combining allocations is unsupported.
"""
from copy import deepcopy
import hashlib
import struct
from native_composite import M13_BA,CAVE,CAVE_SIZE,overlay8
from native_module import (ARENA_HI,ARENA_HI_LITERAL,OV8_CTOR_SLOT,DEFAULT_RESERVE,
    compile_source,append_reserved_image)
from native_source_program import loader_source,hook_bytes,module_source as source_header,inspect_source_module

STATUS='EXPERIMENTAL_NATIVE_UTILITY_PROGRAM'
MODE='m23_utility_programs'
HOOK=0x02153f0c
ORIGINAL=0x02153f24
DONOR=126
SCENE_OPERATIONS=frozenset(('restore_health','field_object','buster_max','warrior_blood','warlock_boost'))
PANEL_KINDS=(0,2,3,4,6,7,8,9,10,13,14,15,16,17)


def integer(value,minimum,maximum,label):
    if type(value) is not int or not minimum<=value<=maximum:raise ValueError(label+' outside verified range')


def validate_operations(operations):
    if not isinstance(operations,list) or not 1<=len(operations)<=16:
        raise ValueError('Utility program requires1..16 ordered operations')
    for op in operations:
        if not isinstance(op,dict):raise ValueError('Utility operation must be a typed object')
        kind=op.get('op')
        if kind=='restore_health':
            if set(op)!={'op','amount'}:raise ValueError('Health requires amount only')
            integer(op['amount'],0,32767,'Health amount')
        elif kind=='barrier':
            if set(op) not in ({'op','kind'},{'op','kind','strength'}):raise ValueError('Barrier requires kind and optional strength')
            integer(op['kind'],0,2,'Barrier kind')
            if 'strength' in op:integer(op['strength'],1,255,'Barrier strength')
        elif kind=='ordinary_invisible':
            if set(op)!={'op','duration_ticks'}:raise ValueError('Ordinary Invisible requires duration_ticks')
            integer(op['duration_ticks'],0,65535,'Ordinary Invisible duration')
        elif kind=='gauge_rate':
            if set(op)!={'op','step_per_update'}:raise ValueError('Gauge requires step_per_update')
            integer(op['step_per_update'],0,16384,'Gauge step')
        elif kind in ('buster_max','warrior_blood','warlock_boost'):
            from native_buff_effects import validate
            validate(op)
        elif kind=='divide_line':
            from native_divide_line import validate
            validate(op)
        elif kind=='field_object':
            from native_field_objects import validate
            validate(op)
        elif kind=='mu_rejection':
            from native_mu_rejection import validate
            validate(op)
        elif kind=='double_stone':
            from native_double_stone import validate
            validate(op)
        elif kind in ('shrink_field','restore_field'):
            from native_field_effect import validate
            validate(op)
        elif kind=='panel':
            if set(op) not in ({'op','kind','cells'},{'op','kind','cells','duration_ticks'}):
                raise ValueError('Panel requires kind, explicit cells and optional mapped duration')
            if type(op['kind']) is not int or op['kind'] not in PANEL_KINDS:
                raise ValueError('Panel kind is not mapped for this adapter')
            if 'duration_ticks' in op:
                if op['kind']!=9:raise ValueError('Custom panel duration is mapped only for Attack Panel kind9')
                integer(op['duration_ticks'],0,65535,'Attack Panel duration')
            if not isinstance(op['cells'],list) or not 1<=len(op['cells'])<=15:raise ValueError('Panel requires1..15 cells')
            seen=set()
            for cell in op['cells']:
                if not isinstance(cell,list) or len(cell)!=2:raise ValueError('Panel cell requires [x,y]')
                integer(cell[0],0,2,'Panel x');integer(cell[1],0,4,'Panel y')
                if tuple(cell) in seen:raise ValueError('Duplicate cell in one panel operation')
                seen.add(tuple(cell))
        else:raise ValueError('Unmapped utility operation')
    return deepcopy(operations)


def project_spec(project):
    programs=[]
    for key,entry in project.get('cards',{}).items():
        advanced=entry.get('advanced') if isinstance(entry,dict) else None
        if not isinstance(advanced,dict) or advanced.get('status')!=STATUS:continue
        card=int(key)
        if str(card)!=key or card not in {*range(1,398),399}:raise ValueError('Utility card identity is not mapped')
        fields={'status','delay_ticks','operations'}
        if not fields<=set(advanced) or set(advanced)-fields-{'owner_scope'}:raise ValueError('Utility requires status/delay_ticks/operations and optional owner_scope')
        if 'owner_scope' in advanced and (advanced['owner_scope']!='scene_players' or entry.get('effect_donor',card)!=DONOR):
            raise ValueError('Scene utility scope requires the mapped Recover action')
        integer(advanced['delay_ticks'],0,255,'Utility action delay')
        operations=validate_operations(advanced['operations'])
        donor=entry.get('effect_donor',card)
        if donor in (124,205):
            kind='mega_crusher' if donor==124 else 'doppel_mirror'
            if len(operations)!=1 or operations[0].get('op')!='field_object' or operations[0].get('kind')!=kind or advanced['delay_ticks']!=0:
                raise ValueError('Native field object action requires its matching single operation and delay0')
            programs.append(dict(card_id=card,donor_id=donor,action_type=80 if donor==124 else 84,delay_ticks=0,operations=operations))
            continue
        if 'owner_scope' in advanced and any(op['op'] not in SCENE_OPERATIONS for op in operations):
            raise ValueError('Scene utility scope is not mapped for this operation')
        if entry.get('effect_donor',card)==200:
            if len(operations)!=1 or operations[0]['op']!='mu_rejection' or advanced['delay_ticks']!=0:
                raise ValueError('Native Mu Rejection keeps donor200 and requires one operation/delay0')
            programs.append(dict(card_id=card,donor_id=200,action_type=91,delay_ticks=0,operations=operations))
            continue
        if any(op['op']=='double_stone' for op in operations):
            if len(operations)!=1 or entry.get('effect_donor',card)!=119 or advanced['delay_ticks']!=0:
                raise ValueError('Double Stone HP keeps native119 and requires one operation/delay0')
            programs.append(dict(card_id=card,donor_id=119,action_type=36,delay_ticks=0,operations=operations))
            continue
        if entry.get('effect_donor',card)!=DONOR:raise ValueError('Utility program requires mapped Recover10 donor126')
        programs.append(dict(card_id=card,donor_id=DONOR,action_type=0x57,
            delay_ticks=advanced['delay_ticks'],operations=validate_operations(advanced['operations'])))
        if 'owner_scope' in advanced:programs[-1]['owner_scope']=advanced['owner_scope']
    if len(programs)>16:raise ValueError('Utility allocation supports at most16 card programs')
    if programs:
        if project.get('native_composite') is not None or project.get('action_plan') is not None:
            raise ValueError('Utility program cannot share a fixed pipeline allocation')
        if any(isinstance(e,dict) and isinstance(e.get('advanced'),dict) and e['advanced'].get('status') in
                ('EXPERIMENTAL_NATIVE_VULCAN_PER_HIT',) for e in project['cards'].values()):
            raise ValueError('Utility cannot share the old fixed Vulcan allocation')
    return sorted(programs,key=lambda p:p['card_id'])


def function_source(program,index,*,set_delay=True):
    label=f'utility_program_{index}'
    text=f'''.thumb_func
{label}:
 push {{r4-r7,lr}}
 sub sp,#12
 adds r4,r0,#0
'''
    if set_delay:text+=f''' movs r1,#{program['delay_ticks']}
 strh r1,[r4,#0x24]
'''
    for n,op in enumerate(program['operations']):
        prefix=label+'_op'+str(n)
        if op['op']=='restore_health':
            # Bound the argument before the native signed-u16 store. A large
            # positive request must not wrap the actor's health below zero.
            text+=f''' movs r0,#0xf4
 ldrsh r1,[r4,r0]
 movs r0,#0xf6
 ldrsh r2,[r4,r0]
 subs r2,r2,r1
 ble {prefix}_done
 ldr r1,={op['amount']}
 cmp r1,r2
 bls {prefix}_amount
 adds r1,r2,#0
{prefix}_amount:
 adds r0,r4,#0
 movs r2,#0
 ldr r3,=0x021390CD
 blx r3
{prefix}_done:
'''
        elif op['op'] in ('shrink_field','restore_field'):
            from native_field_effect import operation_source
            text+=operation_source(op,prefix)
        elif op['op']=='barrier':
            text+=f''' adds r0,r4,#0
 movs r1,#{op['kind']}
 ldr r3,=0x0213944D
 blx r3
'''
            if 'strength' in op:
                text+=f''' movs r0,#0x43
 lsls r0,r0,#2
 ldr r0,[r4,r0]
 cmp r0,#0
 beq {prefix}_done
 adds r0,#0x25
 movs r1,#{op['strength']}
 strb r1,[r0]
{prefix}_done:
'''
        elif op['op']=='ordinary_invisible':
            for group in [4,0,3]:
                text+=f''' adds r0,r4,#0
 movs r1,#{group}
 ldr r3,=0x0214B149
 blx r3
 cmp r0,#0
 bne {prefix}_done
'''
            text+=f''' movs r0,#0x43
 lsls r0,r0,#2
 ldr r0,[r4,r0]
 cmp r0,#0
 beq {prefix}_done
 adds r0,#0x5c
 ldr r1,={op['duration_ticks']}
 strh r1,[r0]
{prefix}_done:
'''
        elif op['op'] in ('buster_max','warrior_blood','warlock_boost'):
            from native_buff_effects import assembly
            text+=assembly(op,prefix)
        elif op['op']=='divide_line':
            from native_divide_line import assembly
            text+=assembly(op,prefix)
        elif op['op']=='field_object':
            from native_field_objects import assembly
            text+=assembly(op,prefix)
        elif op['op']=='mu_rejection':
            from native_mu_rejection import assembly
            text+=assembly(op,prefix)
        elif op['op']=='gauge_rate':
            text+=f''' ldr r0,=0x021888D0
 movs r1,#1
 ldr r3,=0x0213F479
 blx r3
 ldr r0,=0x021888D0
 ldr r1,={op['step_per_update']}
 str r1,[r0,#4]
'''
        else:
            for cell_index,(x,y) in enumerate(op['cells']):
                text+=f''' ldr r0,={x|(y<<8)}
 mov r2,sp
 strh r0,[r2]
 adds r0,r4,#0
 adds r0,#0x28
 ldrb r0,[r0]
 movs r1,#{op['kind']}
 ldr r3,=0x0213A1ED
 blx r3
'''
                if 'duration_ticks' in op:
                    # Resolve the actual cell after the native setter. Its
                    # immutable-kind and validity gates must remain effective.
                    done=prefix+'_cell'+str(cell_index)+'_done'
                    text+=f''' ldr r0,=0x02188A08
 mov r1,sp
 ldr r3,=0x02137C29
 blx r3
 cmp r0,#0
 beq {done}
 ldrh r1,[r0,#0x2a]
 cmp r1,#9
 bne {done}
 adds r5,r0,#0
 ldr r0,=0x02188A08
 adds r1,r5,#0
 movs r2,#9
 movs r3,#0
 ldr r6,=0x02137CA1
 blx r6
 cmp r0,#9
 bne {done}
 adds r0,r5,#0
 adds r0,#0xf8
 ldr r1,={op['duration_ticks']}
 strh r1,[r0]
{done}:
 b {done}_pool_end
.align 2
.ltorg
{done}_pool_end:
'''
        text+=f' b {prefix}_pool_end\n.align 2\n.ltorg\n{prefix}_pool_end:\n'
    text+=' adds r0,r4,#0\nutility_program_ready_'+str(index)+':\n nop\n add sp,#12\n pop {r4-r7,pc}\n.align 2\n.ltorg\n'
    return text


def module_source(programs):
    from native_mu_rejection import native_program as native_mu,native_source
    if any(native_mu(p) for p in programs):
        tail='\n.align 2\nmodule_ctor_table: .word 0\n'
        normal=module_source([p for p in programs if not native_mu(p)])
        assert normal.endswith(tail)
        return normal[:-len(tail)]+native_source(programs)+tail
    from native_double_stone import native_program,render
    native=[p for p in programs if native_program(p)]
    if native:
        tail='\n.align 2\nmodule_ctor_table: .word 0\n'
        normal=module_source([p for p in programs if not native_program(p)])
        assert normal.endswith(tail)
        stone_source=render(native)
        from native_field_objects import parameter_kinds
        if parameter_kinds(programs):
            needle='double_stone_base_initializer:\n push {r0-r7,lr}\n sub sp,#4\n'
            assert needle in stone_source
            stone_source=stone_source.replace(needle,needle+' ldr r0,[sp,#4]\n bl field_object_clear_reused\n',1)
        return normal[:-len(tail)]+stone_source+tail
    source=source_header([]).replace('module_ctor_table: .word 0','')
    source+='''.global utility_init_wrapper
.thumb_func
utility_init_wrapper:
 push {r0-r7,lr}
 sub sp,#4
 ldr r2,=0x021C18AC
 cmp r0,r2
 beq utility_player
 b utility_native
utility_player:
 cmp r1,#0
 beq utility_selector
 b utility_native
utility_selector:
 movs r2,#0x4d
 lsls r2,r2,#2
 ldr r5,[r0,r2]
 cmp r5,#0
 bne utility_descriptor
 b utility_native
utility_descriptor:
 ldrb r2,[r5,#1]
 cmp r2,#0x57
 beq utility_recover
 b utility_native
utility_recover:
 ldrh r6,[r5,#8]
'''
    for i,p in enumerate(programs):
        from native_field_action import native as native_field
        if native_field(p):continue
        legacy_guard=(f' ldr r2,=0x021C18AC\n cmp r0,r2\n bne utility_next_{i}\n'
            if any(q.get('owner_scope')=='scene_players' for q in programs) and p.get('owner_scope')!='scene_players' else '')
        source+=f''' ldr r2,={p['card_id']}
 cmp r6,r2
 bne utility_next_{i}
{legacy_guard}\
 ldr r3,=utility_program_{i}
 blx r3
 add sp,#4
 pop {{r0-r7}}
 pop {{pc}}
utility_next_{i}:
'''
    source+='''utility_native:
 add sp,#4
 pop {r0-r7}
 pop {r3}
 mov lr,r3
 ldr r3,=0x02153F25
 bx r3
.align 2
.ltorg
'''
    from native_field_action import native as native_field,render as native_field_source
    source+=''.join(function_source(p,i) for i,p in enumerate(programs) if not native_field(p))
    from native_field_objects import parameter_source
    source+=parameter_source(programs)
    source+=native_field_source(programs)
    if any(p.get('owner_scope')=='scene_players' for p in programs):
        old=' ldr r2,=0x021C18AC\n cmp r0,r2\n beq utility_player\n'
        assert source.count(old)==1
        source=source.replace(old,' bl utility_scene_owner_valid\n cmp r0,#1\n ldr r0,[sp,#4]\n beq utility_player\n',1)
        from native_scene_source import HELPER
        source+=HELPER.replace('scene_source_owner','utility_scene_owner')
    return source+'\n.align 2\nmodule_ctor_table: .word 0\n'


def _program_entry(program):
    advanced=dict(status=STATUS,delay_ticks=program['delay_ticks'],operations=program['operations'])
    if 'owner_scope' in program:advanced['owner_scope']=program['owner_scope']
    return dict(effect_donor=program['donor_id'],advanced=advanced)


def current_values(data,card_id,entry):
    """Recover stored operations and scope from a verified module, without pinning."""
    if entry.get('advanced') is not None:return None
    from native_module import inspect_module
    try:module=inspect_module(data)
    except (AssertionError,KeyError,TypeError) as exc:raise ValueError('Stored utility module could not be verified') from exc
    if not module:return None
    rows=module.get('programme_groups',{}).get('utility',[]) if module.get('mode')=='m23_native_module_bundle' else module.get('programs',[]) if module.get('mode')==MODE else []
    program=next((p for p in rows if p['card_id']==card_id),None)
    if program is None or entry.get('effect_donor',program['donor_id'])!=program['donor_id']:return None
    if module.get('variant')=='RJ':
        from native_rj_module import require_engine
        require_engine(data)
        result=_program_entry(program);project_spec(dict(cards={str(card_id):result}));return deepcopy(result)
    for op in program['operations']:
        if op['op'] in ('buster_max','warrior_blood','warlock_boost'):
            from native_buff_effects import _guard_native_buff_code
            _guard_native_buff_code(data,{'buster_max':203,'warrior_blood':250,'warlock_boost':271}[op['op']])
        elif op['op']=='field_object':
            from native_field_objects import _abi_view
            _abi_view(data)
    result=_program_entry(program);project_spec(dict(cards={str(card_id):result}));return deepcopy(result)


def _guard_scene_identity(data,programs):
    from native_field_action import native as native_field
    if not any(p.get('owner_scope')=='scene_players' or native_field(p) for p in programs):return
    base,_,offset=overlay8(data);at=offset+0x217d234-base
    if data[at:at+8]!=bytes.fromhex('bdb01302bdb11302'):raise ValueError('Native utility PLAYER type changed')


def build_module(baseline,prepared,programs,reserve=DEFAULT_RESERVE):
    if baseline[12:16]==b'CRRJ':
        from native_rj_module import build_module as build_rj
        return build_rj(baseline,prepared,programs,style='utility',reserve=reserve)
    from native_double_stone import guard_native_code as guard_stone
    guard_stone(baseline,prepared,programs)
    from native_field_objects import guard_native_code as guard_objects
    guard_objects(baseline,prepared,programs)
    from native_mu_rejection import guard_native_code as guard_mu,native_program as native_mu
    guard_mu(baseline,prepared,programs)
    from native_field_effect import guard_native_code
    guard_native_code(baseline,prepared,programs)
    if hashlib.sha256(baseline).hexdigest()!=M13_BA:raise ValueError('Exact BA M13 required for utility code; RJ is unmapped')
    _guard_scene_identity(prepared,programs)
    cards={str(p['card_id']):_program_entry(p) for p in programs}
    if not programs or project_spec(dict(cards=cards))!=programs:raise ValueError('Validated unique utility records required')
    if type(reserve) is not int or reserve%0x1000 or not 0x1000<=reserve<=0x10000:raise ValueError('Invalid utility reservation')
    origin=ARENA_HI-reserve;base,_,offset=overlay8(prepared);pos=lambda a:offset+a-base
    arm9,_,arm9_base,_=struct.unpack_from('<4I',prepared,0x20)
    arena_pos=arm9+ARENA_HI_LITERAL-arm9_base
    if struct.unpack_from('<I',prepared,arena_pos)[0]!=ARENA_HI:raise ValueError('Arena high signature changed')
    if prepared[pos(CAVE):pos(CAVE)+CAVE_SIZE]!=bytes(CAVE_SIZE) or prepared[pos(OV8_CTOR_SLOT):pos(OV8_CTOR_SLOT)+4]!=bytes(4):
        raise ValueError('Utility allocation already occupied')
    ovt,size=struct.unpack_from('<II',prepared,0x50);module_id=size//32
    if size%32 or module_id!=158:raise ValueError('Unexpected native overlay count')
    for p in range(ovt,ovt+size,32):
        row=struct.unpack_from('<8I',prepared,p)
        if row[1]<ARENA_HI and row[1]+row[2]+row[3]>origin:raise ValueError('Utility reservation overlaps native overlay')
    hooks=program_hooks(programs)
    for h in hooks:
        if prepared[pos(h['address']):pos(h['address'])+4]!=hook_bytes(h,h['original']):raise ValueError('Native utility initialization signature changed')
    source=module_source(programs);payload,symbols=compile_source(source,origin)
    if len(payload)>reserve:raise ValueError('Utility program exceeds reserved space')
    payload=bytearray(payload);struct.pack_into('<I',payload,symbols['module_ctor_table']-origin,symbols['module_ctor']|1);payload=bytes(payload)
    loader,_=compile_source(loader_source(module_id,hooks),CAVE)
    if len(loader)>CAVE_SIZE:raise ValueError('Utility loader exceeds guarded cave')
    staged=bytearray(prepared);staged[pos(CAVE):pos(CAVE)+len(loader)]=loader
    staged[pos(OV8_CTOR_SLOT):pos(OV8_CTOR_SLOT)+4]=struct.pack('<I',CAVE|1)
    struct.pack_into('<I',staged,arena_pos,origin)
    for h in hooks:staged[pos(h['address']):pos(h['address'])+4]=hook_bytes(h,symbols[h['symbol']])
    from native_double_stone import mutable_regions
    from native_field_objects import parameter_regions
    regions=mutable_regions(symbols,origin,programs)+parameter_regions(symbols,origin,programs)
    meta=dict(schema='sf3-native-module-v1',mode=MODE,module_id=module_id,ram_address=origin,
        reserve_bytes=reserve,payload_bytes=len(payload),payload_sha256=hashlib.sha256(payload).hexdigest(),
        loader_bytes=len(loader),loader_sha256=hashlib.sha256(loader).hexdigest(),symbols=symbols,programs=programs,hooks=hooks)
    if regions:meta['mutable_regions']=regions
    final,file_id=append_reserved_image(prepared,staged,payload,meta,symbols,module_id,origin)
    return final,dict(status='EXPERIMENTAL_ALLOCATED_NATIVE_UTILITY_PROGRAMS',mode=MODE,
        native_gameplay_accepted=False,module_id=module_id,file_id=file_id,ram_address=hex(origin),reserve_bytes=reserve,
        payload_bytes=len(payload),payload_sha256=meta['payload_sha256'],loader_bytes=len(loader),
        module_symbols={k:hex(v) for k,v in symbols.items()},programs=programs,
        hooks=[dict(address=hex(h['address']),original=hex(h['original']),symbol=h['symbol'],**({'encoding':h['encoding']} if 'encoding' in h else {})) for h in hooks],
        **(dict(mutable_regions=regions) if regions else {}),
        source_sha256=hashlib.sha256(source.encode()).hexdigest(),
        semantics=('Native Mu Rejection action91/camera/activation is retained; its configured timer is changed only at the original native grant call' if any(native_mu(p) for p in programs) else
            'Native Double Stone action36/inputs are retained and object HP is authored after native init; other utility operations keep their own mapped Recover action' if regions else
            'Ordered utility operations replace Recover initialization for explicit PLAYER card IDs; native consumers and protection/panel gates retained'))


def inspect_module(raw,fs,meta):
    result=inspect_source_module(raw,fs,meta)
    _guard_scene_identity(raw,meta['programs'])
    cards={str(p['card_id']):_program_entry(p) for p in meta['programs']}
    assert project_spec(dict(cards=cards))==meta['programs']
    assert meta['hooks']==program_hooks(meta['programs'])
    return result

def program_hooks(programs):
    from native_double_stone import native_program,hooks
    from native_field_objects import parameter_hooks
    from native_mu_rejection import native_program as native_mu,native_hooks
    from native_field_action import native as native_field,hooks as field_hooks
    return ([dict(address=HOOK,original=ORIGINAL,symbol='utility_init_wrapper')] if any(not native_program(p) and not native_mu(p) and not native_field(p) for p in programs) else [])+hooks(programs)+parameter_hooks(programs)+native_hooks(programs)+field_hooks(programs)
