"""G Meteor Laser: four controller emission slots,14 native Slash epochs each.

Bind after the original leaf constructor. Its explicit profile belongs to a
typed controller whose native parent0 is the captured type95 root. Source
remaining13E selects phase13..0; no contact/host frame counter is introduced.
"""
GROUP_ROWS=14
GROUP_STRIDE=8+28*GROUP_ROWS
LEAF_CALL=0x0216b4e0
LEAF_ORIGINAL=0x0214df20
UPDATE=0x0214e008
UPDATE_POINTER=0x0217e100

def grouped_rows(label,hits):
    from native_source_program import row_source
    from native_per_hit import FLAG_FIELDS,effect_rows
    assert len(hits)==56
    result='.align 2\n'+label+'_rows:\n'
    for group in range(4):
        rows=hits[group*14:group*14+14]
        mask=sum(bit for key,bit in FLAG_FIELDS.items() if any(h.get(key) is not None for h in rows))
        effects=0
        for hit in rows:effects|=effect_rows(hit)[0]
        result+=f'{label}_group{group}:\n.word {mask}\n.hword {int(any(h.get("power") is not None for h in rows))},{effects}\n'
        result+=''.join(row_source(h) for h in rows)
    return result

def render(programs,existing_source,setup_owned=False):
    import re
    from native_type95_source import DEFINITIONS
    from native_kogarashi_source import phase_source
    from native_captured_source import source_wrapper
    typed=[p for p in programs if p['family'] in DEFINITIONS]
    labels=[f'type95_program{n}_rows' for n,p in enumerate(typed) if p['family']=='g_meteor_laser']
    root_choices=''.join(f' ldr r0,={label}\n cmp r7,r0\n beq gmeteor_root_selected\n' for label in labels)
    record_choices=''
    for n,label in enumerate(labels):
        record_choices+=f''' ldr r2,={label}
 movs r3,#4
capture_gmeteor_table{n}:
 cmp r1,r2
 bne capture_gmeteor_table{n}_next
 pop {{r3,pc}}
capture_gmeteor_table{n}_next:
 ldr r0,={GROUP_STRIDE}
 adds r2,r2,r0
 subs r3,#1
 bne capture_gmeteor_table{n}
'''
    # Keep the original record in r4 while r0 holds the group stride.
    record_choices=record_choices.replace(f' ldr r0,={GROUP_STRIDE}\n adds r2,r2,r0\n',f' movs r0,#100\n lsls r0,r0,#2\n adds r2,r2,r0\n')
    # Preserve record separately while walking group headers.
    record_choices=record_choices.replace(' pop {r3,pc}\n',' adds r0,r4,#0\n pop {r3-r4,pc}\n')
    source=f'''.global gmeteor_leaf_wrapper,gmeteor_leaf_record_ready
.thumb_func
gmeteor_leaf_wrapper:
 push {{r4-r7,lr}}
 sub sp,#20
 str r0,[sp]
 str r1,[sp,#4]
 str r2,[sp,#8]
 str r3,[sp,#12]
 movs r0,#0
 mvns r0,r0
 str r0,[sp,#16]
 ldr r0,[sp,#36]
.global gmeteor_leaf_caller_ready
gmeteor_leaf_caller_ready:
 ldr r1,=0x0216b4e5
 cmp r0,r1
 bne gmeteor_call_native
 ldr r4,[sp]
 ldr r0,[r4]
 ldr r1,=0x0217e09c
 cmp r0,r1
 bne gmeteor_call_native
 ldr r5,[sp,#4]
 ldr r5,[r5,#4]
 subs r5,#0xf4
 ldr r0,[r5]
.global gmeteor_controller_class_ready
gmeteor_controller_class_ready:
 ldr r1,=0x02181718
 cmp r0,r1
 bne gmeteor_call_native
 adds r0,r5,#0
 movs r1,#0
 ldr r3,=0x02136d01
 blx r3
.global gmeteor_native_parent_ready
gmeteor_native_parent_ready:
 cmp r0,#0
 beq gmeteor_call_native
 ldr r1,[r0]
 ldr r2,=0x0219b808
 cmp r1,r2
 bne gmeteor_call_native
 adds r3,r0,#0
 ldr r6,=source_capture_records
 movs r2,#32
gmeteor_root_find:
 ldr r0,[r6]
 cmp r0,r3
 beq gmeteor_root_found
 adds r6,#16
 subs r2,#1
 bne gmeteor_root_find
 b gmeteor_call_native
gmeteor_root_found:
 ldr r0,[r6,#4]
 ldr r1,=0x021c18ac
 cmp r0,r1
 bne gmeteor_call_native
 ldrb r0,[r6,#8]
 cmp r0,#95
 bne gmeteor_call_native
 ldr r7,[r6,#12]
{root_choices} b gmeteor_call_native
gmeteor_root_selected:
 ldr r0,=0x115
 ldrb r1,[r5,r0]
.global gmeteor_group_ready
gmeteor_group_ready:
 cmp r1,#4
 bhs gmeteor_call_native
 str r1,[sp,#16]
 ldr r0,={GROUP_STRIDE}
 muls r1,r0,r1
 adds r7,r7,r1
gmeteor_call_native:
 push {{r4-r7}}
 ldr r0,[sp,#16]
 ldr r1,[sp,#20]
 ldr r2,[sp,#24]
 ldr r3,[sp,#28]
 ldr r4,={LEAF_ORIGINAL|1}
 blx r4
 pop {{r4-r7}}
 push {{r0-r3}}
 ldr r0,[sp,#32]
 cmp r0,#4
 bhs gmeteor_return
 bl type95_find_slot
 cmp r0,#0
 beq gmeteor_return
 str r4,[r0]
 ldr r1,[r6,#4]
 str r1,[r0,#4]
 ldr r1,[r6,#8]
 ldr r2,[sp,#32]
 lsls r2,r2,#8
 orrs r1,r2
 str r1,[r0,#8]
 str r7,[r0,#12]
 bl capture_phase_clear_slot
.global gmeteor_leaf_record_ready
gmeteor_leaf_record_ready:
 nop
gmeteor_return:
 pop {{r0-r3}}
 add sp,#20
 pop {{r4-r7,pc}}
.align 2
.ltorg
.thumb_func
capture_gmeteor_record:
 push {{r3-r4,lr}}
 sub sp,#4
 bl capture_phase_find_record
 cmp r0,#0
 beq capture_gmeteor_record_done
 adds r4,r0,#0
 ldr r1,[r0,#12]
{record_choices} movs r0,#0
capture_gmeteor_record_done:
 add sp,#4
 pop {{r3-r4,pc}}
.align 2
.ltorg
.global source_gmeteor_setup,source_gmeteor_baseline_ready
.thumb_func
source_gmeteor_setup:
 push {{r3-r7,lr}}
 adds r4,r0,#0
 bl capture_gmeteor_record
 cmp r0,#0
 beq source_gmeteor_setup_done
 adds r5,r0,#0
 adds r1,r0,#0
 adds r0,r4,#0
 movs r2,#1
 bl capture_phase_snapshot
 adds r0,r4,#0
source_gmeteor_baseline_ready:
 nop
 ldr r1,[r5,#12]
 adds r1,#8
 adds r0,r4,#0
 bl capture_phase_apply
 adds r0,r5,#0
 bl capture_phase_valid_address
 movs r1,#0x81
 strb r1,[r0]
 adds r0,r4,#0
.global source_gmeteor_initial_profile_ready
source_gmeteor_initial_profile_ready:
 nop
 movs r0,#1
source_gmeteor_setup_done:
 pop {{r3-r7,pc}}
.align 2
.ltorg
'''
    # Success returns must drop the alignment word before restoring registers.
    source=source.replace(' adds r0,r4,#0\n pop {r3-r4,pc}\n',' adds r0,r4,#0\n add sp,#4\n pop {r3-r4,pc}\n')
    if len(labels)>4:
        source=source.replace(' beq capture_gmeteor_record_done\n',
            ' bne capture_gmeteor_record_nonzero\n add sp,#4\n pop {r3-r4,pc}\ncapture_gmeteor_record_nonzero:\n',1)
    template,_=phase_source()
    template=template[template.index('.thumb_func\nsource_kogarashi_phase_update:'):]
    begin=template.index(' ldrh r0,[r4,#0x24]\n');end=template.index(' adds r6,#1\n',begin)
    template=template[:begin]+''' ldr r0,=0x13e
 ldrh r1,[r4,r0]
source_kogarashi_epoch_ready:
 cmp r1,#13
 bhi source_kogarashi_update_done
 movs r6,#13
 subs r6,r6,r1
'''+template[end:]
    template=template.replace(' bl capture_phase_find_record\n',' bl capture_gmeteor_record\n')
    template=template.replace('='+str(0x02181c80)+'\n','=0x0217e09c\n')
    original='source_leo_phase_update' if any(p['family']=='leo_kingdom_gx' for p in programs) else str(UPDATE|1)
    template=template.replace('='+str(0x0216ec9c|1)+'\n','='+original+'\n')
    source+='.global source_gmeteor_phase_update,source_gmeteor_epoch_ready,source_gmeteor_profile_ready\n'
    source+=template.replace('source_kogarashi_','source_gmeteor_')
    # Keep common conditional exits local with16 programmes.
    lines=[];serial=0
    for line in source.splitlines():
        p=line.split()
        if len(p)==2 and p[0] in ('beq','bne','bhs') and p[1] in ('gmeteor_call_native','gmeteor_return'):
            label=f'gmeteor_exit{serial}';serial+=1
            inverse={'beq':'bne','bne':'beq','bhs':'blo'}[p[0]]
            lines.extend([f' {inverse} {label}',f' b {p[1]}',label+':'])
        else:lines.append(line)
    source='\n'.join(lines)+'\n'
    hooks=[dict(address=LEAF_CALL,original=LEAF_ORIGINAL,symbol='gmeteor_leaf_wrapper'),
        dict(address=UPDATE_POINTER,original=UPDATE,symbol='source_gmeteor_phase_update',encoding='thumb_pointer')]
    if not setup_owned:
        existing_source+=source_wrapper('gmeteor_slash',vtable=0x0217e09c)
        hooks.append(dict(address=0x0214dff0,original=0x02138ea0,symbol='source_gmeteor_slash_wrapper'))
    def protect(match):
        prefix=match.group(1)
        return f'''{prefix}_row:
 adds r0,r4,#0
 bl source_gmeteor_setup
 cmp r0,#0
 bne {prefix}_done
'''
    existing_source,count=re.subn(r'(source_[a-z0-9_]+)_row:\n',protect,existing_source)
    assert count,'No shared Slash setup owner for G Meteor Laser baseline'
    return existing_source+source,hooks
