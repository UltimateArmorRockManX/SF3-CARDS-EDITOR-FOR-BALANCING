"""Leo GX: one captured Slash source with12 native cache-reset epochs.

Native actor+13E counts11..0. No accepted-hit, allocation or host-frame counter.
The shared Slash update remains native for every unmatched source record.
"""
UPDATE=0x0214e008
UPDATE_POINTER=0x0217e100


def render(programs,source):
    import re
    from native_type95_source import DEFINITIONS
    from native_kogarashi_source import phase_source
    typed=[p for p in programs if p['family'] in DEFINITIONS]
    selected=[(f'type95_program{n}_rows',p['source_rows']) for n,p in enumerate(typed) if DEFINITIONS[p['family']].get('persistent_slash_epochs')]
    labels=[label for label,_ in selected]
    assert labels
    choices=''
    for n,label in enumerate(labels):
        choices+=f' ldr r2,={label}\n cmp r1,r2\n beq capture_leo_record_done\n'
    extra=f'''.thumb_func
capture_leo_record:
 push {{r3,lr}}
 bl capture_phase_find_record
 cmp r0,#0
 beq capture_leo_record_done
 ldr r1,[r0,#12]
{choices} movs r0,#0
capture_leo_record_done:
 pop {{r3,pc}}
.align 2
.ltorg
.thumb_func
source_leo_setup:
 push {{r3-r7,lr}}
 adds r4,r0,#0
 bl capture_leo_record
 cmp r0,#0
 beq source_leo_setup_done
 adds r5,r0,#0
 adds r1,r0,#0
 adds r0,r4,#0
 movs r2,#1
 bl capture_phase_snapshot
 ldr r1,[r5,#12]
 adds r1,#8
 adds r0,r4,#0
 bl capture_phase_apply
 adds r0,r5,#0
 bl capture_phase_valid_address
 movs r1,#0x81
 strb r1,[r0]
 movs r0,#1
source_leo_setup_done:
 pop {{r3-r7,pc}}
.align 2
.ltorg
'''
    # Every shared Slash setup owner can reach the Leo leaf. Test its immutable
    # row-table identity before generic one-row interpretation of that pointer.
    def protect(m):
        prefix=m.group(1)
        return f'''{prefix}_row:
 adds r0,r4,#0
 bl source_leo_setup
 cmp r0,#0
 bne {prefix}_done
 adds r3,r4,#0
'''
    source,count=re.subn(r'(source_[a-z0-9_]+)_row:\n adds r3,r4,#0\n',protect,source)
    assert count or any(p['family']=='light_of_saint' for p in typed),'No shared setup owner to dispatch persistent source'
    template,_=phase_source()
    start=template.index('.thumb_func\nsource_kogarashi_phase_update:')
    template=template[start:]
    begin=template.index(' ldrh r0,[r4,#0x24]\n')
    end=template.index(' adds r6,#1\n',begin)
    limits={count for _,count in selected}
    if len(limits)==1:
        maximum=next(iter(limits))-1
        epoch=f''' cmp r1,#{maximum}
 bhi source_kogarashi_update_done
 movs r6,#{maximum}
 subs r6,r6,r1
'''
    else:
        epoch=' ldr r0,[r5,#12]\n'
        for n,(label,count) in enumerate(selected):epoch+=f' ldr r2,={label}\n cmp r0,r2\n beq source_kogarashi_limit{n}\n'
        epoch+=' b source_kogarashi_update_done\n'
        for n,(_,count) in enumerate(selected):epoch+=f'source_kogarashi_limit{n}:\n movs r6,#{count-1}\n b source_kogarashi_limit_ready\n'
        epoch+='source_kogarashi_limit_ready:\n cmp r1,r6\n bhi source_kogarashi_update_done\n subs r6,r6,r1\n'
    template=template[:begin]+''' ldr r0,=0x13e
 ldrh r1,[r4,r0]
source_kogarashi_epoch_ready:
'''+epoch+template[end:]
    template=template.replace(' bl capture_phase_find_record\n',' bl capture_leo_record\n')
    template=template.replace('='+str(0x02181c80)+'\n','=0x0217e09c\n')
    template=template.replace('='+str(0x0216ec9c|1)+'\n','='+str(UPDATE|1)+'\n')
    template=template.replace('source_kogarashi_','source_leo_')
    extra+='.global source_leo_phase_update,source_leo_epoch_ready,source_leo_profile_ready\n'+template
    return source+extra,[dict(address=UPDATE_POINTER,original=UPDATE,symbol='source_leo_phase_update',encoding='thumb_pointer')]
