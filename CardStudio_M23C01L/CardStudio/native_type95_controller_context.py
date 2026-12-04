"""Capture explicit native controller creator inputs before leaf emissions.

The base-initializer frame retains the exact creator return and allocator
parent/placement packet. No previous-object-list link or emission count is used.
"""
HOOK=0x021381e0
ORIGINAL=0x02136ee4


def render(programs,phase_baselines=False,storm_programs=()):
    from native_type95_source import DEFINITIONS
    selected=[(n,p,DEFINITIONS[p['family']]) for n,p in enumerate(programs) if DEFINITIONS[p['family']].get('controller_context')]
    if not selected and not storm_programs:return '',[]
    cases=''
    for n,p,d in selected:
        c=d['controller_context'];label=f'type95_context_program{n}'
        cases+=f''' ldr r1,={c['caller']}
 cmp r0,r1
 bne {label}_next
 ldr r5,[sp,#{c['parent_sp']+16}]
 ldr r6,=source_capture_records
 movs r2,#32
{label}_parent_loop:
 ldr r1,[r6]
 cmp r1,r5
 beq {label}_parent_found
 adds r6,#16
 subs r2,#1
 bne {label}_parent_loop
 b {label}_next
{label}_parent_found:
 ldr r1,[r6,#4]
 ldr r2,=0x021c18ac
 cmp r1,r2
 bne {label}_next
 ldrb r1,[r6,#8]
 cmp r1,#95
 bne {label}_next
 ldr r1,[r6,#12]
 ldr r2,=type95_program{n}_rows
 cmp r1,r2
 bne {label}_next
 ldr r1,[r5]
 ldr r2,={d['root_vtable']}
 cmp r1,r2
 bne {label}_next
 bl type95_find_slot
 cmp r0,#0
 beq type95_context_done
 str r4,[r0]
 ldr r1,[r6,#4]
 str r1,[r0,#4]
 ldr r1,[r6,#8]
'''
        if 'initial_y_sp' in c:
            offset=c['initial_y_sp']+16;base=offset&~3
            cases+=f''' add r2,sp,#{base}
 ldrb r2,[r2,#{offset-base}]
 lsls r2,r2,#8
 orrs r1,r2
'''
        cases+=''' str r1,[r0,#8]
 ldr r1,[r6,#12]
 str r1,[r0,#12]
'''
        if phase_baselines:cases+=' bl capture_phase_clear_slot\n'
        cases+=f''' .global {label}_record_ready
{label}_record_ready:
 nop
 b type95_context_done
{label}_next:
 b {label}_pool_end
.align 2
.ltorg
{label}_pool_end:
 ldr r0,[sp,#60]
'''
    rows=''
    if storm_programs:
        from native_storm_source import context_cases
        extra,rows=context_cases(storm_programs,phase_baselines);cases+=extra
        cases=cases.replace(' b type95_context_done\n',' ldr r0,=type95_context_done+1\n bx r0\n')
    source=f'''.global type95_context_initializer
.thumb_func
type95_context_initializer:
 push {{r0-r7,lr}}
 sub sp,#4
 ldr r7,={ORIGINAL|1}
 blx r7
 push {{r0-r3}}
 ldr r0,[sp,#60]
{cases}
type95_context_done:
 pop {{r0-r3}}
 str r0,[sp,#4]
 str r1,[sp,#8]
 str r2,[sp,#12]
 str r3,[sp,#16]
 add sp,#4
 pop {{r0-r7,pc}}
.align 2
.ltorg
'''
    if rows:source+=rows+'\n'
    # Programme lists can exceed Thumb conditional branch range.
    lines=[];serial=0
    for line in source.splitlines():
        s=line.split()
        if len(s)==2 and s[0] in ('beq','bne'):
            label=f'type95_context_branch{serial}';serial+=1
            lines.extend([' '+('bne' if s[0]=='beq' else 'beq')+' '+label,' b '+s[1],label+':'])
        else:lines.append(line)
    return '\n'.join(lines)+'\n',[dict(address=HOOK,original=ORIGINAL,symbol='type95_context_initializer')]
