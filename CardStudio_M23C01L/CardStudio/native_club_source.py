"""Club's target-priority/random-candidate roles, each with8 native reset epochs.

One optional target-priority role plus3 native candidate slots. The native
emitter uses at most3 slots per cast; a missing priority target does not relabel
the candidate slots. Native remaining12C selects epochs7..0 after cache reset.
"""
VTABLE=0x0217ffd4
INIT=0x0215a158
UPDATE=0x0215a1ec
INIT_POINTER=0x02180024
UPDATE_POINTER=0x02180038
GROUP_ROWS=8
GROUP_STRIDE=8+28*GROUP_ROWS


def grouped_rows(label,hits):
    from native_source_program import row_source
    from native_per_hit import FLAG_FIELDS,effect_rows
    assert len(hits)==32
    result='.align 2\n'+label+'_rows:\n'
    for group in range(4):
        rows=hits[group*8:group*8+8]
        mask=sum(bit for key,bit in FLAG_FIELDS.items() if any(h.get(key) is not None for h in rows))
        effects=0
        for hit in rows:effects|=effect_rows(hit)[0]
        result+=f'{label}_group{group}:\n.word {mask}\n.hword {int(any(h.get("power") is not None for h in rows))},{effects}\n'
        result+=''.join(row_source(h) for h in rows)
    return result


def render(programs):
    from native_type95_source import DEFINITIONS
    from native_kogarashi_source import phase_source
    typed=[p for p in programs if p['family'] in DEFINITIONS]
    labels=[f'type95_program{n}_rows' for n,p in enumerate(typed) if p['family']=='club_strong']
    assert labels
    choices=''
    for n,label in enumerate(labels):
        choices+=f''' ldr r2,={label}
 movs r3,#4
capture_club_table{n}:
 cmp r1,r2
 bne capture_club_table{n}_next
 pop {{r3,pc}}
capture_club_table{n}_next:
 adds r2,#{GROUP_STRIDE}
 subs r3,#1
 bne capture_club_table{n}
'''
    source=f'''.global capture_club_record,source_club_setup,source_club_baseline_ready
.thumb_func
capture_club_record:
 push {{r3,lr}}
 ldr r1,[r0]
 ldr r2,={VTABLE}
 cmp r1,r2
 beq capture_club_actor
 movs r0,#0
 pop {{r3,pc}}
capture_club_actor:
 bl capture_phase_find_record
 cmp r0,#0
 bne capture_club_record_valid
 pop {{r3,pc}}
capture_club_record_valid:
 ldr r1,[r0,#12]
{choices} movs r0,#0
 pop {{r3,pc}}
.align 2
.ltorg
.thumb_func
source_club_setup:
 push {{r3-r7,lr}}
 adds r4,r0,#0
 bl capture_club_record
 cmp r0,#0
 beq source_club_setup_done
 adds r1,r0,#0
 adds r0,r4,#0
 movs r2,#1
 bl capture_phase_snapshot
 adds r0,r4,#0
source_club_baseline_ready:
 nop
source_club_setup_done:
 pop {{r3-r7,pc}}
.align 2
.ltorg
'''
    template,_=phase_source()
    template=template[template.index('.thumb_func\nsource_kogarashi_phase_init:'):]
    start=template.index(' ldrh r0,[r4,#0x24]\n')
    end=template.index(' adds r6,#1\n',start)
    template=template[:start]+''' ldrb r0,[r4,#0x1c]
 cmp r0,#2
 bne source_kogarashi_update_done
 ldr r0,=0x12c
 ldrb r1,[r4,r0]
source_kogarashi_epoch_ready:
 cmp r1,#7
 bhi source_kogarashi_update_done
 movs r6,#7
 subs r6,r6,r1
'''+template[end:]
    template=template.replace(' bl capture_phase_find_record\n',' bl capture_club_record\n')
    for old,new in [(0x02181c80,VTABLE),(0x0216ec44|1,INIT|1),(0x0216ec9c|1,UPDATE|1)]:
        template=template.replace('='+str(old)+'\n','='+str(new)+'\n')
    source+='.global source_club_phase_init,source_club_phase_update,source_club_epoch_ready,source_club_profile_ready\n'
    source+=template.replace('source_kogarashi_','source_club_')
    hooks=[dict(address=INIT_POINTER,original=INIT,symbol='source_club_phase_init',encoding='thumb_pointer'),
           dict(address=UPDATE_POINTER,original=UPDATE,symbol='source_club_phase_update',encoding='thumb_pointer')]
    return source,hooks
