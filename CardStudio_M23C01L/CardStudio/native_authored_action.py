"""Prototype native action timelines on a new opcode, independent of donor actions.

Registry acceptance remains separate from project andbinary validation.
Native utility consumers are reused;their mapped semantics do not change.
"""
from copy import deepcopy
import hashlib
import json
import struct
from native_composite import M13_BA,CAVE,CAVE_SIZE,overlay8
from native_module import ARENA_HI,ARENA_HI_LITERAL,OV8_CTOR_SLOT,compile_source,append_reserved_image
from native_source_program import module_source as source_header,hook_bytes,CACHE_R3_PRESERVE_ADDRESS,CACHE_R3_PRESERVE_BYTES,CACHE_I_ADDRESS,CACHE_I_BYTES
from native_source_installer import installer_source,fill_table,bootstrap_source
from native_utility_program import validate_operations as validate_utility_operations,function_source

MODE='m23_authored_action_programs'
STATUS='EXPERIMENTAL_NATIVE_AUTHORED_ACTION'
ACTION=254
HOOKS=[dict(address=0x0213dc60,original=0x77617849,symbol='authored_action_begin',encoding='thumb_inline'),
       dict(address=0x0213d3de,original=0x28667f60,symbol='authored_action_gate',encoding='thumb_inline')]

def validate_operations(operations):
    if not isinstance(operations,list) or not 1<=len(operations)<=16:raise ValueError('Action requires1..16 ordered operations')
    if any(isinstance(op,dict) and op.get('op')=='field_object' for op in operations):raise ValueError('Field objects are admitted only through utility programs')
    if any(isinstance(op,dict) and op.get('op')=='mu_rejection' for op in operations):raise ValueError('Mu Rejection is admitted only through utility programs')
    if any(isinstance(op,dict) and op.get('op')=='double_stone' for op in operations):raise ValueError('Double Stone HP requires its original native119 action')
    if not any(isinstance(op,dict) and op.get('op') in ('emit_source','conditional_drain') for op in operations):return validate_utility_operations(operations)
    from native_authored_source import validate_operation
    from native_conditional_drain import validate_operation as validate_drain
    return [validate_operation(op) if isinstance(op,dict) and op.get('op')=='emit_source' else
        validate_drain(op) if isinstance(op,dict) and op.get('op')=='conditional_drain' else validate_utility_operations([op])[0] for op in operations]

def validate_programs(programs):
    if not isinstance(programs,list) or not 1<=len(programs)<=16:raise ValueError('Authored actions require1..16 programs')
    checked=[];seen=set()
    for p in programs:
        if not isinstance(p,dict) or set(p)!={'card_id','finish_tick','steps'}:raise ValueError('Action requires card_id/finish_tick/steps')
        card=p['card_id'];finish=p['finish_tick'];steps=p['steps']
        if type(card) is not int or card not in {*range(1,398),399} or card in seen:raise ValueError('Unique native/custom399 action ID required')
        if type(finish) is not int or not 1<=finish<=4096:raise ValueError('Action finish update outside1..4096')
        if not isinstance(steps,list) or not 1<=len(steps)<=16:raise ValueError('Action requires1..16 scheduled steps')
        rows=[];prior=-1
        for step in steps:
            if not isinstance(step,dict) or set(step)!={'tick','operations'}:raise ValueError('Step requires tick/operations')
            tick=step['tick']
            if type(tick) is not int or not prior<tick<finish:raise ValueError('Step ticks must increase strictly before finish')
            prior=tick;rows.append(dict(tick=tick,operations=validate_operations(step['operations'])))
        seen.add(card);checked.append(dict(card_id=card,finish_tick=finish,steps=rows))
    return sorted(checked,key=lambda p:p['card_id'])

def project_spec(project):
    programs=[]
    for key,entry in project.get('cards',{}).items():
        advanced=entry.get('advanced') if isinstance(entry,dict) else None
        if not isinstance(advanced,dict) or advanced.get('status')!=STATUS:continue
        card=int(key)
        if str(card)!=key:raise ValueError('Canonical authored card ID required')
        if set(advanced)!={'status','finish_tick','steps'}:raise ValueError('Authored action requires status/finish_tick/steps')
        if entry.get('effect_donor') is not None and (type(entry['effect_donor']) is not int or not 1<=entry['effect_donor']<=397):raise ValueError('Optional combat/art template must be native1..397')
        programs.append(dict(card_id=card,finish_tick=advanced['finish_tick'],steps=deepcopy(advanced['steps'])))
    if not programs:return []
    if project.get('native_composite') is not None or project.get('action_plan') is not None:raise ValueError('Authored actions cannot share a fixed pipeline allocation')
    other={'EXPERIMENTAL_NATIVE_VULCAN_PER_HIT'}
    if any(isinstance(e,dict) and isinstance(e.get('advanced'),dict) and e['advanced'].get('status') in other for e in project['cards'].values()):raise ValueError('Authored actions cannot share another native module allocation')
    return validate_programs(programs)

def current_values(raw,card_id,entry):
    if entry.get('advanced') is not None:return None
    from native_module import inspect_module
    module=inspect_module(raw)
    if not module:return None
    rows=module.get('programme_groups',{}).get('authored',[]) if module.get('mode')=='m23_native_module_bundle' else module.get('programs',[]) if module.get('mode')==MODE else []
    p=next((p for p in rows if p['card_id']==card_id),None)
    if p is None:return None
    return dict(status=STATUS,finish_tick=p['finish_tick'],steps=deepcopy(p['steps']))

def action_source(programs,baseline=None):
    from native_authored_source import has_sources,step_source,source_assembly
    from native_conditional_drain import has_drains,assembly as drain_assembly
    emitted=has_sources(programs)
    drained=has_drains(programs)
    source=source_header([]).replace('module_init_count: .word 0\n.word 0\n','module_init_count: .word 0\n.word 0\nmodule_config_tag: .word 0\n',1)
    source+='''.global authored_action_begin,authored_action_gate,authored_action_update
.global authored_action_step_ready,authored_action_finish,authored_context,authored_context_end
.thumb_func
authored_action_begin:
 push {r0-r3,lr}
 sub sp,#4
 ldr r0,=0x021C18AC
 cmp r4,r0
 beq authored_begin_player
 b authored_begin_restore
authored_begin_player:
 ldr r0,=authored_context
 movs r2,#0
 str r2,[r0]
 str r2,[r0,#4]
 str r2,[r0,#8]
 str r2,[r0,#12]
 ldrb r2,[r1,#1]
 cmp r2,#254
 beq authored_begin_marker
 b authored_begin_restore
authored_begin_marker:
 ldrh r2,[r1,#8]
'''
    for index,p in enumerate(programs):
        snapshot=(f''' adds r0,#16
 adds r1,#12
 movs r3,#8
authored_begin_snapshot{index}:
 ldr r2,[r1]
 str r2,[r0]
 adds r0,#4
 adds r1,#4
 subs r3,#1
 bne authored_begin_snapshot{index}
''' if emitted else '')
        source+=f''' ldr r3,={p['card_id']}
 cmp r2,r3
 bne authored_begin_next{index}
 str r4,[r0]
 str r2,[r0,#4]
 ldr r3,=authored_program{index}
 str r3,[r0,#8]
{snapshot} b authored_begin_restore
authored_begin_next{index}:
'''
    source+='''authored_begin_restore:
 add sp,#4
 pop {r0-r3}
 ldrb r1,[r1,#1]
 strb r1,[r4,#0x1d]
 pop {pc}
.align 2
.ltorg
.thumb_func
authored_action_gate:
 push {r1-r7,lr}
 ldrb r0,[r4,#0x1d]
 cmp r0,#254
 bne authored_gate_native
 ldr r1,=0x021C18AC
 cmp r4,r1
 bne authored_gate_native
 ldr r5,=authored_context
 ldr r0,[r5]
 cmp r0,r4
 bne authored_gate_native
 ldr r1,[r5,#4]
 ldr r2,[r5,#8]
'''
    for index,p in enumerate(programs):
        source+=f''' ldr r3,={p['card_id']}
 cmp r1,r3
 bne authored_gate_next{index}
 ldr r3,=authored_program{index}
 cmp r2,r3
 beq authored_gate_run
 b authored_gate_native
authored_gate_next{index}:
'''
    source+=''' b authored_gate_native
authored_gate_run:
 adds r0,r4,#0
 bl authored_action_update
 ldr r0,=0x0213D8C3
 str r0,[sp,#28]
 pop {r1-r7,pc}
authored_gate_native:
 ldr r0,=0x021C18AC
 cmp r4,r0
 bne authored_gate_native_restore
 ldr r0,=authored_context
 movs r1,#0
 str r1,[r0]
 str r1,[r0,#4]
 str r1,[r0,#8]
 str r1,[r0,#12]
authored_gate_native_restore:
 ldr r0,[sp,#28]
 mov lr,r0
 pop {r1-r7}
 add sp,#4
 ldrb r0,[r4,#0x1d]
 cmp r0,#0x66
 bx lr
.align 2
.ltorg
.thumb_func
authored_action_update:
 push {r4-r7,lr}
 sub sp,#4
 adds r4,r0,#0
 ldr r5,=authored_context
 ldr r6,[r5,#12]
 ldr r7,[r5,#8]
 ldr r0,[r7]
 cmp r6,r0
 bhs authored_action_finish
 ldr r0,[r7,#4]
 str r0,[sp]
 adds r7,#8
authored_step_loop:
 ldr r0,[r7]
 cmp r0,r6
 bne authored_step_next
 adds r0,r4,#0
 ldr r3,[r7,#4]
authored_action_step_ready:
 blx r3
authored_step_next:
 adds r7,#8
 ldr r0,[sp]
 subs r0,#1
 str r0,[sp]
 bne authored_step_loop
 adds r6,#1
 str r6,[r5,#12]
 b authored_update_done
authored_action_finish:
 adds r0,r4,#0
 ldr r3,=0x0213DC8D
 blx r3
 movs r0,#0
 str r0,[r5]
 str r0,[r5,#4]
 str r0,[r5,#8]
 str r0,[r5,#12]
authored_update_done:
 add sp,#4
 pop {r4-r7,pc}
.align 2
.ltorg
'''
    functions='';index=0
    for n,p in enumerate(programs):
        source+=f'.align 2\nauthored_program{n}:\n.word {p["finish_tick"]},{len(p["steps"])}\n'
        for step in p['steps']:
            source+=f'.word {step["tick"]},utility_program_{index}\n'
            functions+=step_source(step,index) if emitted or drained else function_source(dict(operations=step['operations']),index,set_delay=False)
            index+=1
    if emitted:
        if baseline is None:raise ValueError('Source class compilation requires owned native interface bytes')
        for register,base_register in [('r2','r0'),('r1','r0'),('r0','r5')]:
            point=f' str {register},[{base_register},#12]\n';assert source.count(point)==1
            source=source.replace(point,point+''.join(f' str {register},[{base_register},#{at}]\n' for at in range(16,48,4)))
        functions+=source_assembly(baseline)
        if any(op.get('hit',{}).get('elements') is not None for p in programs for step in p['steps'] for op in step['operations']):
            from hit_elements import patch_authored_assembly
            functions=patch_authored_assembly(functions)
    if drained:functions+=drain_assembly()
    return source+functions+f'\n.align 2\nauthored_context: .space {48 if emitted else 16}\nauthored_context_end:\n'+installer_source(len(HOOKS))

def build_module(baseline,prepared,programs,reserve=0x4000):
    if baseline[12:16]==b'CRRJ':
        from native_rj_module import build_module as build_rj
        return build_rj(baseline,prepared,programs,style='authored',reserve=reserve)
    from native_field_effect import guard_native_code
    guard_native_code(baseline,prepared,programs)
    if hashlib.sha256(baseline).hexdigest()!=M13_BA:raise ValueError('Exact owned BA M13 required')
    programs=validate_programs(programs)
    from editor_core import offsets
    staged_metadata=bytearray(prepared);marker_patches=[]
    for p in programs:
        _,effect_offset=offsets('CRBJ',p['card_id']);before=staged_metadata[effect_offset+3]
        staged_metadata[effect_offset+3]=ACTION
        marker_patches.append(dict(card_id=p['card_id'],file_offset=effect_offset+3,before=before,after=ACTION))
    prepared=bytes(staged_metadata)
    if type(reserve) is not int or reserve%0x1000 or not 0x1000<=reserve<=0x10000:raise ValueError('Invalid action reservation')
    origin=ARENA_HI-reserve;base,_,offset=overlay8(prepared);pos=lambda a:offset+a-base
    arm9,_,arm9_base,_=struct.unpack_from('<4I',prepared,0x20);arena_pos=arm9+ARENA_HI_LITERAL-arm9_base
    if struct.unpack_from('<I',prepared,arena_pos)[0]!=ARENA_HI:raise ValueError('Occupied native arena reservation')
    if prepared[pos(CAVE):pos(CAVE)+CAVE_SIZE]!=bytes(CAVE_SIZE) or prepared[pos(OV8_CTOR_SLOT):pos(OV8_CTOR_SLOT)+4]!=bytes(4):raise ValueError('Occupied action module allocation')
    ovt,size=struct.unpack_from('<II',prepared,0x50);module_id=size//32
    if size%32 or module_id!=158:raise ValueError('Unexpected BA overlay count')
    for at in range(ovt,ovt+size,32):
        row=struct.unpack_from('<8I',prepared,at)
        if row[1]<ARENA_HI and row[1]+row[2]+row[3]>origin:raise ValueError('Action reservation overlaps native overlay')
    for hook in HOOKS:
        if prepared[pos(hook['address']):pos(hook['address'])+4]!=hook_bytes(hook,hook['original']):raise ValueError('Native action gate signature changed')
    for a,value in [(CACHE_R3_PRESERVE_ADDRESS,CACHE_R3_PRESERVE_BYTES),(CACHE_I_ADDRESS,CACHE_I_BYTES)]:
        if prepared[arm9+a-arm9_base:arm9+a-arm9_base+len(value)]!=value:raise ValueError('Native cache helper signature changed')
    from native_authored_source import has_sources
    from native_conditional_drain import has_drains,preflight as drain_preflight,relocated_bank
    emitted=has_sources(programs)
    drained=has_drains(programs)
    if drained:drain_preflight(baseline,prepared)
    if emitted:
        for address,size in [(0x0217d464,0xa8),(0x021381dc,32),(0x0213ee94,70),(0x0213826c,20),(0x02138ea0,16),
                (0x0213899c,16),(0x02139814,32),(0x02136fe0,24),(0x0213f42c,32)]:
            original_base,_,original_offset=overlay8(baseline);before=baseline[original_offset+address-original_base:original_offset+address-original_base+size]
            if prepared[pos(address):pos(address)+size]!=before:raise ValueError('Native authored source interface signature changed')
    source=action_source(programs,baseline);payload,symbols=compile_source(source,origin)
    if len(payload)>reserve:raise ValueError('Action programs exceed reserved image')
    function_index=0
    for index,p in enumerate(programs):
        table=symbols[f'authored_program{index}']-origin
        assert struct.unpack_from('<II',payload,table)==(p['finish_tick'],len(p['steps']))
        for step_index,step in enumerate(p['steps']):
            assert struct.unpack_from('<II',payload,table+8+8*step_index)==(step['tick'],symbols[f'utility_program_{function_index}']|1)
            function_index+=1
    payload=bytearray(payload);struct.pack_into('<I',payload,symbols['module_ctor_table']-origin,symbols['module_ctor']|1)
    if drained:
        at=symbols['drain_bank']-origin;payload[at:at+1184]=relocated_bank(baseline,symbols)
    tag=int.from_bytes(hashlib.sha256(source.encode()+json.dumps(programs,sort_keys=True).encode()+struct.pack('<II',origin,reserve)).digest()[:4],'little')
    struct.pack_into('<II',payload,12,symbols['source_install_hooks']|1,tag)
    payload=bytes(fill_table(payload,origin,symbols,HOOKS,hook_bytes))
    loader,_=compile_source(bootstrap_source(module_id,origin,symbols['source_install_hooks'],tag),CAVE)
    if len(loader)>CAVE_SIZE:raise ValueError('Action bootstrap exceeds native cave')
    staged=bytearray(prepared);staged[pos(CAVE):pos(CAVE)+len(loader)]=loader
    struct.pack_into('<I',staged,pos(OV8_CTOR_SLOT),CAVE|1);struct.pack_into('<I',staged,arena_pos,origin)
    meta=dict(schema='sf3-native-module-v1',mode=MODE,module_id=module_id,ram_address=origin,reserve_bytes=reserve,
        payload_bytes=len(payload),payload_sha256=hashlib.sha256(payload).hexdigest(),loader_bytes=len(loader),loader_sha256=hashlib.sha256(loader).hexdigest(),
        symbols=symbols,programs=programs,hooks=deepcopy(HOOKS),hook_installation='deferred_preflighted_native',config_tag=tag,
        mutable_regions=[dict(symbol='authored_context',offset=symbols['authored_context']-origin,bytes=48 if emitted else 16,kind='immutable_origin_and_native_update_cursor')])
    final,fid=append_reserved_image(prepared,staged,payload,meta,symbols,module_id,origin)
    return final,dict(status='EXPERIMENTAL_ALLOCATED_NATIVE_AUTHORED_ACTIONS',native_gameplay_accepted=False,mode=MODE,module_id=module_id,file_id=fid,
        ram_address=hex(origin),reserve_bytes=reserve,payload_bytes=len(payload),payload_sha256=meta['payload_sha256'],loader_bytes=len(loader),
        module_symbols={k:hex(v) for k,v in symbols.items()},programs=programs,config_tag=tag,hook_installation='deferred_preflighted_native',
        action_marker_patches=marker_patches,
        mutable_regions=meta['mutable_regions'],hooks=[dict(address=hex(h['address']),original=hex(h['original']),symbol=h['symbol'],encoding=h['encoding']) for h in HOOKS],
        new_native_action_opcode=ACTION,source_sha256=hashlib.sha256(source.encode()).hexdigest(),
        limitations=['Component registry acceptance isseparate from project compilation',
            'Private conditional HP consumer;native eligibility/mode2 HP handling and imported graphics;positive per-instance rate;not a source hit orarbitrary status programme' if drained else
            'Experimental new single-cell source class;native base collision/list callbacks reused;no arbitrary hitboxes orauthored visual assets' if emitted else 'Native utility operations only;no new source objects orarbitrary hitboxes yet',
            'Cancellation/death/reset/cold/PvP unaccepted'])

def inspect_module(raw,fs,meta):
    if meta.get('mode')!=MODE or validate_programs(meta['programs'])!=meta['programs']:raise ValueError('Invalid authored action module')
    origin=meta['ram_address'];symbols=meta['symbols'];payload=fs.get_file('mod/sf3_module.bin')
    assert payload[:8]==b'SF3M\x01\x00\x00\x00' and len(payload)==meta['payload_bytes']
    assert hashlib.sha256(payload).hexdigest()==meta['payload_sha256']
    assert meta['hooks']==HOOKS and meta['hook_installation']=='deferred_preflighted_native'
    assert struct.unpack_from('<II',payload,12)==(symbols['source_install_hooks']|1,meta['config_tag'])
    b,_,o=overlay8(raw);pos=lambda a:o+a-b
    for i,h in enumerate(HOOKS):
        assert raw[pos(h['address']):pos(h['address'])+4]==hook_bytes(h,h['original'])
        target=symbols[h['symbol']];assert origin<=target<origin+len(payload) and target%2==0
        assert struct.unpack_from('<III',payload,symbols['source_install_table']-origin+12*i)==(h['address'],h['original'],int.from_bytes(hook_bytes(h,target),'little'))
    assert struct.unpack_from('<I',raw,pos(OV8_CTOR_SLOT))[0]==CAVE|1
    assert hashlib.sha256(raw[pos(CAVE):pos(CAVE)+meta['loader_bytes']]).hexdigest()==meta['loader_sha256']
    arm9,_,arm9_base,_=struct.unpack_from('<4I',raw,0x20)
    assert struct.unpack_from('<I',raw,arm9+ARENA_HI_LITERAL-arm9_base)[0]==origin==ARENA_HI-meta['reserve_bytes']
    for a,value in [(CACHE_R3_PRESERVE_ADDRESS,CACHE_R3_PRESERVE_BYTES),(CACHE_I_ADDRESS,CACHE_I_BYTES)]:assert raw[arm9+a-arm9_base:arm9+a-arm9_base+len(value)]==value
    from native_authored_source import has_sources
    context_bytes=48 if has_sources(meta['programs']) else 16
    expected=[dict(symbol='authored_context',offset=symbols['authored_context']-origin,bytes=context_bytes,kind='immutable_origin_and_native_update_cursor')]
    assert meta['mutable_regions']==expected and symbols['authored_context_end']-symbols['authored_context']==context_bytes
    start=expected[0]['offset'];assert 0<=start<start+context_bytes<=len(payload) and payload[start:start+context_bytes]==bytes(context_bytes)
    if context_bytes==48:
        from native_authored_source import inspect_source_class
        inspect_source_class(raw,payload,symbols,origin,meta['programs'])
    from native_conditional_drain import has_drains,inspect_drain_class
    if has_drains(meta['programs']):inspect_drain_class(raw,payload,symbols,origin,meta['programs'])
    from editor_core import offsets
    function_index=0
    for i,p in enumerate(meta['programs']):
        assert raw[offsets('CRBJ',p['card_id'])[1]+3]==ACTION
        table=symbols[f'authored_program{i}']-origin;assert 0<=table<=len(payload)-8-8*len(p['steps'])
        assert struct.unpack_from('<II',payload,table)==(p['finish_tick'],len(p['steps']))
        for j,step in enumerate(p['steps']):
            target=symbols[f'utility_program_{function_index}'];assert origin<=target<origin+len(payload) and target%2==0
            assert struct.unpack_from('<II',payload,table+8+8*j)==(step['tick'],target|1);function_index+=1
    table,size=struct.unpack_from('<II',raw,0x50);assert (meta['module_id']+1)*32<=size
    assert struct.unpack_from('<8I',raw,table+meta['module_id']*32)==(meta['module_id'],origin,len(payload),0,symbols['module_ctor_table'],symbols['module_ctor_table']+4,fs.files['mod/sf3_module.bin'],0)
    return meta
