"""Experimental single-cell source class for authored actions.

Registry acceptance is separate from low-level compilation. Native base
collision/list methods are reused;
the allocated class has its own setup,update andper-source field data.
"""
from copy import deepcopy
import struct
from native_composite import overlay8
from native_per_hit import validate_hit,FLAG_FIELDS,effect_rows
from native_utility_program import function_source

OP='emit_source'

def validate_operation(op):
    if not isinstance(op,dict) or set(op)!={'op','forward_tiles','column_offset','lifetime_ticks','hit'} or op['op']!=OP:raise ValueError('Source requires op/forward_tiles/column_offset/lifetime_ticks/hit')
    for name,low,high in [('forward_tiles',0,4),('column_offset',-2,2),('lifetime_ticks',1,4096)]:
        if type(op[name]) is not int or not low<=op[name]<=high:raise ValueError('Source '+name+' outside declared range')
    validate_hit(op['hit']);return deepcopy(op)

def has_sources(programs):return any(op['op']==OP for p in programs for step in p['steps'] for op in step['operations'])

def inspect_source_class(raw,payload,symbols,origin,programs):
    """Check the bounded callback interface and every immutable source row."""
    b,_,o=overlay8(raw);native=o+0x0217d464-b
    expected=list(struct.unpack_from('<42I',raw,native))
    for at,name in [(0x50,'authored_source_setup'),(0x64,'authored_source_update')]:
        target=symbols[name]
        assert origin<=target<origin+len(payload) and target%2==0
        expected[at//4]=target|1
    offset=symbols['authored_source_vtable']-origin
    assert 0<=offset<=len(payload)-0xa8 and struct.unpack_from('<42I',payload,offset)==tuple(expected)
    assert expected[-2:]==[0,0]
    index=0
    for p in programs:
        for step in p['steps']:
            for n,op in enumerate(step['operations']):
                if op['op']!=OP:continue
                validate_operation(op);hit=op['hit']
                mask=sum(bit for key,bit in FLAG_FIELDS.items() if hit.get(key) is not None)
                value=sum(bit for key,bit in FLAG_FIELDS.items() if hit.get(key) is True)
                effects,values=effect_rows(hit);effects|=0x100 if hit.get('power') is not None else 0
                row=struct.pack('<HhHHIIHH8H',op['forward_tiles'],op['column_offset'],op['lifetime_ticks'],0,
                    mask,value,hit.get('power') or 0,effects,*values)
                at=symbols[f'authored_source_spec_{index}_{n}']-origin
                assert 0<=at<=len(payload)-len(row) and payload[at:at+len(row)]==row
            index+=1


def step_source(step,index):
    text=f'''.thumb_func
utility_program_{index}:
 push {{r4,lr}}
 adds r4,r0,#0
''';helpers='';data=''
    for n,op in enumerate(step['operations']):
        text+=' adds r0,r4,#0\n'
        if op['op']==OP:
            name=f'authored_source_spec_{index}_{n}'
            text+=f' ldr r1,={name}\n bl authored_source_spawn\n'
            hit=op['hit'];mask=sum(bit for field,bit in FLAG_FIELDS.items() if hit.get(field) is not None)
            value=sum(bit for field,bit in FLAG_FIELDS.items() if hit.get(field) is True)
            effects,values=effect_rows(hit)
            # Bit8 records explicit power (including zero);low8 bits are the
            # effect-presence vector. Public power limits still apply.
            effects|=0x100 if hit.get('power') is not None else 0
            data+=f'.align 2\n{name}:\n.hword {op["forward_tiles"]},{op["column_offset"]},{op["lifetime_ticks"]},0\n'
            data+=f'.word {mask},{value}\n.hword {hit.get("power") or 0},{effects}\n.hword '+','.join(map(str,values))+'\n'
        elif op['op']=='conditional_drain':
            name=f'drain_spec_{index}_{n}'
            text+=f' ldr r1,={name}\n bl drain_spawn\n'
            data+=f'.align 2\n{name}: .word {op["threshold_hp"]},{op["hp_per_update"]}\n'
        else:
            name=f'{index}_{n}';text+=f' ldr r3,=utility_program_{name}\n blx r3\n'
            helpers+=function_source(dict(operations=[op]),name,set_delay=False)
    text+=f' adds r0,r4,#0\nutility_program_ready_{index}:\n nop\n pop {{r4,pc}}\n.align 2\n.ltorg\n'
    return text+helpers+data

def source_assembly(baseline):
    if baseline[12:16]==b'CRRJ':
        from native_variant import NativeLayout
        layout=NativeLayout('RJ');at=layout.position(baseline,0x217d464)
        callbacks=list(layout.profile['authored_source_callbacks'])
        if [layout.address(v) if v else 0 for v in callbacks]!=list(struct.unpack_from('<40I',baseline,at)):
            raise ValueError('RJ native source callbacks changed')
    else:
        b,_,o=overlay8(baseline);at=o+0x0217d464-b
        callbacks=list(struct.unpack_from('<40I',baseline,at))
    if baseline[at+0xa0:at+0xa8]!=bytes(8):raise ValueError('Native source table boundary signature changed')
    callbacks[0x50//4]='authored_source_setup';callbacks[0x64//4]='authored_source_update'
    table='.align 2\nauthored_source_vtable:\n'+''.join('.word '+(hex(v) if isinstance(v,int) else v)+'\n' for v in callbacks)+'.word 0,0\n'
    return '''.global authored_source_spawn,authored_source_allocated,authored_source_profile_ready
.global authored_source_setup,authored_source_update,authored_source_vtable,authored_source_tick_ready
.thumb_func
authored_source_spawn:
 push {r4-r7,lr}
 sub sp,#12
 adds r4,r0,#0
 adds r5,r1,#0
 movs r0,#3
 str r0,[sp]
 str r4,[sp,#4]
 ldr r0,[r4,#4]
 movs r1,#1
 movs r2,#0x41
 ldr r3,=0x154
 ldr r6,=0x02009ED9
 blx r6
 adds r6,r0,#0
 beq authored_source_spawn_done
authored_source_allocated:
 ldr r3,=0x021381DD
 blx r3
 ldr r0,=0x0217D464
 str r0,[r6]
 adds r0,r6,#0
 adds r1,r4,#0
 ldr r2,=authored_context+16
 movs r3,#1
 ldr r7,=0x0213EE95
 blx r7
 ldr r0,=authored_source_vtable
 str r0,[r6]
 ldr r0,=0x144
 ldrh r1,[r5,#4]
 str r1,[r6,r0]
 adds r0,#4
 ldr r1,=authored_context
 ldr r1,[r1,#4]
 str r1,[r6,r0]
 adds r0,#4
 str r4,[r6,r0]
 adds r0,#4
 adds r1,r5,#0
 adds r1,#8
 str r1,[r6,r0]
 movs r0,#0x2e
 ldrsb r7,[r4,r0]
 cmp r7,#1
 beq authored_source_direction_ready
 movs r0,#0
 subs r0,#1
 cmp r7,r0
 bne authored_source_reject
authored_source_direction_ready:
 ldrh r1,[r5]
 subs r1,#1
 muls r1,r7,r1
 movs r0,#0x55
 ldrsb r0,[r6,r0]
 adds r7,r0,r1
 cmp r7,#0
 blt authored_source_reject
 cmp r7,#4
 bgt authored_source_reject
 movs r0,#2
 ldrsh r1,[r5,r0]
 movs r0,#0x54
 ldrsb r0,[r6,r0]
 adds r5,r0,r1
 cmp r5,#0
 blt authored_source_reject
 cmp r5,#2
 bgt authored_source_reject
 adds r0,r6,#0
 adds r0,#0x54
 strb r5,[r0]
 strb r7,[r0,#1]
 adds r1,r0,#0
 adds r0,r6,#0
 adds r0,#0xac
 ldr r3,=0x02139815
 blx r3
 ldr r0,=0x119
 movs r1,#1
 strb r1,[r6,r0]
 b authored_source_spawn_done
authored_source_reject:
 adds r0,r6,#0
 ldr r3,=0x0213899D
 blx r3
authored_source_spawn_done:
 add sp,#12
 pop {r4-r7,pc}
.align 2
.ltorg
.thumb_func
authored_source_setup:
 push {r4,lr}
 adds r4,r0,#0
 adds r1,r0,#0
 adds r1,#0xff
 adds r1,#0x19
 movs r2,#0
 ldr r3,=0x02138EA1
 blx r3
 adds r0,r4,#0
 bl authored_source_apply_row
 pop {r4,pc}
.align 2
.ltorg
.thumb_func
authored_source_apply_row:
 push {r4-r7,lr}
 sub sp,#4
 adds r4,r0,#0
 movs r0,#0x43
 lsls r0,r0,#2
 ldr r5,[r4,r0]
 cmp r5,#0
 beq authored_source_apply_done
 ldr r0,=0x150
 ldr r6,[r4,r0]
 ldr r0,[r5,#8]
 ldr r1,[r6]
 bics r0,r1
 ldr r1,[r6,#4]
 orrs r0,r1
 str r0,[r5,#8]
 ldrh r0,[r6,#10]
 movs r1,#1
 lsls r1,r1,#8
 tst r0,r1
 beq authored_source_effects
 ldrh r0,[r6,#8]
 strh r0,[r5,#4]
authored_source_effects:
 ldrh r7,[r6,#10]
 adds r6,#12
 adds r5,#16
 movs r3,#8
authored_source_effect_loop:
 lsrs r7,r7,#1
 bcc authored_source_effect_next
 ldrh r0,[r6]
 strh r0,[r5]
authored_source_effect_next:
 adds r6,#2
 adds r5,#2
 subs r3,#1
 bne authored_source_effect_loop
authored_source_apply_done:
 adds r0,r4,#0
authored_source_profile_ready:
 nop
 add sp,#4
 pop {r4-r7,pc}
.align 2
.ltorg
.thumb_func
authored_source_update:
 push {r4,lr}
 adds r4,r0,#0
 ldr r1,=0x144
 ldr r0,[r4,r1]
 cmp r0,#0
 bne authored_source_live
 adds r0,r4,#0
 ldr r3,=0x0213899D
 blx r3
 b authored_source_update_done
authored_source_live:
 subs r0,#1
 str r0,[r4,r1]
authored_source_update_done:
 adds r0,r4,#0
authored_source_tick_ready:
 nop
 pop {r4,pc}
.align 2
.ltorg
'''+table
