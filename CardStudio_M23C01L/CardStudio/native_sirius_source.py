"""Sirius: eight native movement legs on one persistent collision source.

Actor state2 and native byte150 select the row. Contacts, frame counts and
allocation success do not advance the programme. Native path/panels stay native.
"""
VTABLE=0x02182124
INIT=0x0217091c
UPDATE=0x02170a10
INIT_POINTER=0x02182174
UPDATE_POINTER=0x02182188

def render(programs):
    from native_type95_source import DEFINITIONS
    from native_kogarashi_source import phase_source
    typed=[p for p in programs if p['family'] in DEFINITIONS]
    labels=[f'type95_program{n}_rows' for n,p in enumerate(typed) if p['family']=='sirius']
    choices=''.join(f' ldr r2,={label}\n cmp r1,r2\n beq capture_sirius_done\n' for label in labels)
    source=f'''.thumb_func
capture_sirius_record:
 push {{r3,lr}}
 bl capture_phase_find_record
 cmp r0,#0
 beq capture_sirius_done
 ldr r1,[r0,#12]
{choices} movs r0,#0
capture_sirius_done:
 pop {{r3,pc}}
.align 2
.ltorg
.global source_sirius_setup
.thumb_func
source_sirius_setup:
 push {{r3-r7,lr}}
 adds r4,r0,#0
 bl capture_sirius_record
 cmp r0,#0
 beq source_sirius_setup_done
 adds r1,r0,#0
 adds r0,r4,#0
 movs r2,#1
 bl capture_phase_snapshot
source_sirius_setup_done:
 pop {{r3-r7,pc}}
.align 2
.ltorg
'''
    template,_=phase_source();template=template[template.index('.thumb_func\nsource_kogarashi_phase_init:'):]
    start=template.index(' ldrh r0,[r4,#0x24]\n');end=template.index(' adds r6,#1\n',start)
    template=template[:start]+''' ldrb r0,[r4,#0x1c]
 cmp r0,#2
 bne source_kogarashi_update_done
 ldr r0,=0x150
 ldrb r1,[r4,r0]
source_kogarashi_epoch_ready:
 cmp r1,#7
 bhi source_kogarashi_update_done
 adds r6,r1,#0
'''+template[end:]
    template=template.replace(' bl capture_phase_find_record\n',' bl capture_sirius_record\n')
    for old,new in [(0x02181c80,VTABLE),(0x0216ec44|1,INIT|1),(0x0216ec9c|1,UPDATE|1)]:
        template=template.replace('='+str(old)+'\n','='+str(new)+'\n')
    source+='.global source_sirius_phase_init,source_sirius_phase_update,source_sirius_epoch_ready,source_sirius_profile_ready\n'
    source+=template.replace('source_kogarashi_','source_sirius_')
    return source,[dict(address=INIT_POINTER,original=INIT,symbol='source_sirius_phase_init',encoding='thumb_pointer'),
                   dict(address=UPDATE_POINTER,original=UPDATE,symbol='source_sirius_phase_update',encoding='thumb_pointer')]
