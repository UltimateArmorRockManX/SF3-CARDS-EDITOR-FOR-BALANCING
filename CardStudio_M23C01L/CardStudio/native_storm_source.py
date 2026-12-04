"""Storm sources keep the native consumed-panel identity, not emission order."""
DONORS={229:2,230:3,231:7}

def context_guards(programs):
    if not any(p['family']=='panel_storm' for p in programs):return []
    return [dict(address=0x21381dc,bytes_hex='10b5041cfef780fe054802212060201c2d3001704520034980002150201c10bd',kind='native_storm_base_initializer')]

def context_cases(programs,phase_baselines):
    from native_source_program import row_source
    cases='';rows=''
    for n,p in enumerate(programs):
        label=f'storm_program{n}'
        cases+=f''' ldr r1,=0x0219b1f9
 cmp r0,r1
 bne {label}_next
 ldr r5,[sp,#68]
.global {label}_parent_ready
{label}_parent_ready:
 ldr r1,=0x021c18ac
 cmp r5,r1
 bne {label}_next
 movs r1,#0x4d
 lsls r1,r1,#2
 ldr r6,[r5,r1]
 cmp r6,#0
 beq {label}_next
 ldrb r1,[r6,#1]
 cmp r1,#64
 bne {label}_next
 ldrh r1,[r6,#8]
 ldr r2,={p['card_id']}
 cmp r1,r2
 bne {label}_next
 add r0,sp,#72
 movs r1,#0
 ldrsb r7,[r0,r1]
 cmp r7,#2
 bhi {label}_next
 movs r1,#1
 ldrsb r2,[r0,r1]
 cmp r2,#4
 bhi {label}_next
 lsls r0,r7,#2
 adds r7,r7,r0
 adds r7,r7,r2
.global {label}_cell_ready
{label}_cell_ready:
 cmp r7,#15
 bhs {label}_next
 ldr r0,=source_capture_records
 movs r1,#32
 movs r2,#0
{label}_find_slot:
 ldr r3,[r0]
 cmp r3,r4
 beq {label}_slot
 cmp r3,#0
 bne {label}_scan_next
 cmp r2,#0
 bne {label}_scan_next
 adds r2,r0,#0
{label}_scan_next:
 adds r0,#16
 subs r1,#1
 bne {label}_find_slot
 adds r0,r2,#0
 cmp r0,#0
 beq {label}_next
{label}_slot:
 str r4,[r0]
 str r5,[r0,#4]
 ldr r1,={(p['card_id']<<16)|64}
 lsls r2,r7,#8
 orrs r1,r2
 str r1,[r0,#8]
 movs r1,#28
 muls r7,r1,r7
 ldr r1,={label}_rows
 adds r1,r1,r7
 str r1,[r0,#12]
'''
        if phase_baselines:cases+=' bl capture_phase_clear_slot\n'
        cases+=f'''.global {label}_record_ready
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
        rows+='.align 2\n'+label+'_rows:\n'+''.join(row_source(h) for h in p['hits'])
    return cases,rows
