"""Shared native cast identity generator; selectors retain per-family semantics."""
CASTS={
    'thousand_kick':dict(action=60,rows=24,begin=0x0216d652,begin_original=0x02137304,
        end=0x0216d6c6,end_original=0x0213dc8c,caller=0x0216d70f,mode='native_kick_phases',preserve_begin_arguments=True),
    "jet":dict(action=40,rows=4,begin=0x0216ce28,begin_original=0x0216cf2c,end=0x0216cf08,end_original=0x0213dc8c,caller=0x0216cff1,mode="motion"),
    "flash_spear":dict(action=81,rows=5,begin=0x0216ddbc,begin_original=0x0216de90,end=0x0216ddfa,end_original=0x0213dc8c,caller=0x0216de63,mode="remaining_counter"),
    "dance":dict(action=35,rows=4,row_counts=[2,3,4],begin=0x0216c9de,begin_original=0x02137304,end=0x0216ca9a,end_original=0x0213dc8c,caller=0x0216caf9,mode="animation_clock"),
    "mad_vulcan":dict(action=41,rows=15,row_counts=[5,8,12,15],begin=0x0216d0be,begin_original=0x02137304,end=0x0216d18c,end_original=0x0213dc8c,caller=0x0216d111,mode="native_shot_counter",allocation_prefix="cannon",preserve_begin_arguments=True),
    "mu_technology":dict(action=71,rows=3,begin=0x0216d942,begin_original=0x02137304,end=0x0216da4c,end_original=0x0213dc8c,caller=0x0216db59,mode="native_timed_burst",allocation_prefix="cannon",preserve_begin_arguments=True),
}


def ordinal_selection(family,prefix,label,program=None):
    if CASTS[family]['mode']=='animation_clock':
        rows=program['source_rows'];interval=12//rows
        return f''' ldr r0,[sp,#24]
 ldr r1,={CASTS[family]['caller']}
 cmp r0,r1
 beq {label}_clock_caller
 b {prefix}_return
{label}_clock_caller:
 ldr r0,[sp,#52]
 movs r1,#{interval}
 movs r2,#{rows}
 bl source_{family}_motion_ordinal
 cmp r0,#{rows}
 blo {label}_clock_row
 b {prefix}_return
{label}_clock_row:
 strb r0,[r4,#9]
 movs r1,#28
 muls r0,r1,r0
 ldr r1,={label}_rows
 adds r1,r1,r0
'''
    return f''' ldr r0,[sp,#24]
 bl source_{family}_motion_ordinal
 cmp r0,#{CASTS[family]["rows"]}
 blo {label}_motion_row
 b {prefix}_return
{label}_motion_row:
 strb r0,[r4,#9]
 movs r1,#28
 muls r0,r1,r0
 ldr r1,={label}_rows
 adds r1,r1,r0
'''


def ordinal_source(d):
    if d['mode']=='native_kick_phases':
        return f'''.thumb_func
source_jet_motion_ordinal:
 push {{r1-r3,lr}}
 ldr r1,={d['caller']}
 cmp r0,r1
 bne source_jet_motion_invalid
 ldrb r1,[r5,#0x1e]
 cmp r1,#1
 beq source_jet_kick_opening
 cmp r1,#2
 bne source_jet_motion_invalid
 ldrh r1,[r5,#0x24]
 cmp r1,#2
 blo source_jet_motion_invalid
 cmp r1,#46
 bhi source_jet_motion_invalid
 movs r0,#1
 tst r0,r1
 bne source_jet_motion_invalid
 movs r0,#46
 subs r0,r0,r1
 lsrs r0,r0,#1
 adds r0,#1
 b source_jet_motion_index_ready
source_jet_kick_opening:
 movs r0,#0
source_jet_motion_index_ready:
 cmp r0,#24
 bhs source_jet_motion_invalid
 pop {{r1-r3,pc}}
source_jet_motion_invalid:
 movs r0,#0
 subs r0,#1
 pop {{r1-r3,pc}}
.align 2
.ltorg
'''
    if d['mode']=='native_timed_burst':
        return f'''.thumb_func
source_jet_motion_ordinal:
 push {{r1-r3,lr}}
 ldr r1,={d['caller']}
 cmp r0,r1
 bne source_jet_motion_invalid
 ldr r1,[r5,#0x30]
 cmp r1,#1
 blo source_jet_motion_invalid
 ldr r3,=32760
 cmp r1,r3
 bhi source_jet_motion_invalid
 ldrh r2,[r5,#0x24]
 movs r0,#2
 cmp r2,#16
 beq source_jet_motion_index_ready
 adds r3,r1,#0
 adds r3,#16
 movs r0,#1
 cmp r2,r3
 beq source_jet_motion_index_ready
 adds r3,r3,r1
 subs r3,#1
 movs r0,#0
 cmp r2,r3
 bne source_jet_motion_invalid
source_jet_motion_index_ready:
 pop {{r1-r3,pc}}
source_jet_motion_invalid:
 movs r0,#0
 subs r0,#1
 pop {{r1-r3,pc}}
.align 2
.ltorg
'''
    if d['mode']=='native_shot_counter':
        return f'''.thumb_func
source_jet_motion_ordinal:
 push {{r1-r3,lr}}
 ldr r2,={d['caller']}
 cmp r0,r2
 bne source_jet_motion_invalid
 ldrh r2,[r5,#0x26]
 cmp r2,#1
 blo source_jet_motion_invalid
 cmp r2,r1
 bhi source_jet_motion_invalid
 subs r0,r1,r2
source_jet_motion_index_ready:
 pop {{r1-r3,pc}}
source_jet_motion_invalid:
 movs r0,#0
 subs r0,#1
 pop {{r1-r3,pc}}
.align 2
.ltorg
'''
    if d['mode']=='animation_clock':
        return '''.thumb_func
source_jet_motion_ordinal:
 push {r1-r3,lr}
 lsls r3,r0,#20
 bne source_jet_motion_invalid
 lsrs r0,r0,#12
 cmp r0,#6
 blo source_jet_motion_invalid
 cmp r0,#18
 bhs source_jet_motion_invalid
 subs r0,#6
 movs r3,#0
source_jet_clock_divide:
 cmp r0,r1
 blo source_jet_clock_remainder
 subs r0,r0,r1
 adds r3,#1
 b source_jet_clock_divide
source_jet_clock_remainder:
 cmp r0,#0
 bne source_jet_motion_invalid
 adds r0,r3,#0
source_jet_motion_index_ready:
 cmp r0,r2
 bhs source_jet_motion_invalid
 pop {r1-r3,pc}
source_jet_motion_invalid:
 movs r0,#0
 subs r0,#1
 pop {r1-r3,pc}
.align 2
.ltorg
'''
    if d["mode"]=="motion":
        # Keep the established Jet assembler text byte-for-byte.
        return '''.thumb_func
source_jet_motion_ordinal:
 push {r1-r3,lr}
 ldr r1,={FACTORY_CALLER}
 cmp r0,r1
 bne source_jet_motion_invalid
 movs r0,#0x54
 ldrb r1,[r5,r0]
 movs r0,#0x5a
 ldrb r2,[r5,r0]
 cmp r1,r2
 bne source_jet_motion_invalid
 movs r0,#0x55
 ldrsb r1,[r5,r0]
 cmp r1,#4
 bhi source_jet_motion_invalid
 movs r0,#0x5b
 ldrsb r2,[r5,r0]
 cmp r2,#4
 bhi source_jet_motion_invalid
 movs r0,#0x2e
 ldrsb r3,[r5,r0]
 cmp r3,#1
 beq source_jet_motion_direction
 movs r0,#1
 negs r0,r0
 cmp r3,r0
 bne source_jet_motion_invalid
source_jet_motion_direction:
 subs r1,r1,r2
 muls r1,r3,r1
 subs r1,#1
source_jet_motion_index_ready:
 cmp r1,#4
 bhs source_jet_motion_invalid
 adds r0,r1,#0
 pop {r1-r3,pc}
source_jet_motion_invalid:
 movs r0,#0
 subs r0,#1
 pop {r1-r3,pc}
.align 2
.ltorg
'''.replace("{FACTORY_CALLER}",str(d["caller"]))
    return f'''.thumb_func
source_jet_motion_ordinal:
 push {{r1-r3,lr}}
 ldr r1,={d["caller"]}
 cmp r0,r1
 bne source_jet_motion_invalid
 ldrh r1,[r5,#0x26]
 cmp r1,#{d["rows"]}
 bhs source_jet_motion_invalid
 movs r0,#{d["rows"]-1}
 subs r1,r0,r1
source_jet_motion_index_ready:
 cmp r1,#{d["rows"]}
 bhs source_jet_motion_invalid
 adds r0,r1,#0
 pop {{r1-r3,pc}}
source_jet_motion_invalid:
 movs r0,#0
 subs r0,#1
 pop {{r1-r3,pc}}
.align 2
.ltorg
'''


def render_cast(shared_programs,phase_baselines=False,family="jet",force_reuse=False):
    d=CASTS[family]
    programs=[(p,f'capture_{d.get("allocation_prefix","slash")}_program{i}_rows') for i,p in enumerate(shared_programs) if p['family']==family]
    if not programs or any(p['action_type']!=d['action'] or p['source_rows'] not in d.get('row_counts',[d['rows']]) for p,_ in programs):raise ValueError('Only mapped native cast action/row contracts are supported')
    reuse=' cmp r0,r5\n beq source_jet_begin_free\n' if force_reuse or len({p['family'] for p in shared_programs if p['family'] in CASTS})>1 else ''
    clear=' bl capture_phase_clear_slot\n' if phase_baselines else ''
    begin_call=(f''' ldr r0,[sp,#4]
 ldr r1,[sp,#8]
 ldr r2,[sp,#12]
 ldr r3,[sp,#16]
 ldr r7,={d['begin_original']|1}
 blx r7
''' if d['mode']=='animation_clock' or d.get('preserve_begin_arguments') else f''' ldr r0,[sp,#4]
 ldr r3,={d['begin_original']|1}
 blx r3
''')
    choices=''
    for index,(p,table) in enumerate(programs):
        choices+=f''' ldr r0,={p['card_id']}
 cmp r6,r0
 bne source_jet_begin_next{index}
 ldr r7,={table}
 b source_jet_begin_matched
source_jet_begin_next{index}:
'''
    row_checks=''.join(f''' ldr r0,={table}
 cmp r3,r0
 beq source_jet_origin_valid
''' for _,table in programs)
    source=f'''.global source_jet_cast_begin,source_jet_cast_captured,source_jet_cast_end,source_jet_cast_retired
.global source_jet_factory_origin,source_jet_origin_valid,source_jet_motion_ordinal,source_jet_motion_index_ready
.thumb_func
source_jet_clear_cast:
 push {{r0-r4,lr}}
 ldr r1,=0x021C18AC
 cmp r0,r1
 bne source_jet_clear_done
 ldr r4,=source_capture_records
 movs r2,#32
source_jet_clear_find:
 ldr r1,[r4]
 cmp r0,r1
 beq source_jet_clear_found
 adds r4,#16
 subs r2,#1
 bne source_jet_clear_find
 b source_jet_clear_done
source_jet_clear_found:
 ldrb r1,[r4,#8]
 cmp r1,#{d['action']}
 bne source_jet_clear_done
 adds r0,r4,#0
{clear} movs r1,#0
 str r1,[r4]
 str r1,[r4,#4]
 str r1,[r4,#8]
 str r1,[r4,#12]
source_jet_cast_retired:
 nop
source_jet_clear_done:
 pop {{r0-r4,pc}}
.align 2
.ltorg
.thumb_func
source_jet_cast_begin:
 push {{r0-r7,lr}}
 sub sp,#4
 bl source_jet_clear_cast
 ldr r5,[sp,#4]
 ldr r0,=0x021C18AC
 cmp r5,r0
 beq source_jet_begin_player
 b source_jet_begin_native
source_jet_begin_player:
 ldr r0,=0x134
 ldr r6,[r5,r0]
 ldr r0,=0x0221D7A8
 cmp r6,r0
 beq source_jet_begin_descriptor
 b source_jet_begin_native
source_jet_begin_descriptor:
 ldrb r0,[r6,#1]
 cmp r0,#{d['action']}
 beq source_jet_begin_action
 b source_jet_begin_native
source_jet_begin_action:
 ldrh r6,[r6,#8]
{choices} b source_jet_begin_native
source_jet_begin_matched:
 ldr r4,=source_capture_records
 movs r1,#32
source_jet_begin_slot:
 ldr r0,[r4]
{reuse} cmp r0,#0
 beq source_jet_begin_free
 adds r4,#16
 subs r1,#1
 bne source_jet_begin_slot
 b source_jet_begin_native
source_jet_begin_free:
 adds r0,r4,#0
{clear} str r5,[r4]
 str r5,[r4,#4]
 lsls r6,r6,#16
 movs r0,#{d['action']}
 orrs r6,r0
 str r6,[r4,#8]
 str r7,[r4,#12]
source_jet_cast_captured:
 nop
source_jet_begin_native:
{begin_call} str r0,[sp,#4]
 add sp,#4
 pop {{r0-r7}}
 pop {{pc}}
.align 2
.ltorg
.thumb_func
source_jet_cast_end:
 push {{r0-r7,lr}}
 sub sp,#4
 bl source_jet_clear_cast
 ldr r0,[sp,#4]
 ldr r3,={d['end_original']|1}
 blx r3
 str r0,[sp,#4]
 add sp,#4
 pop {{r0-r7}}
 pop {{pc}}
.align 2
.ltorg
.thumb_func
source_jet_factory_origin:
 push {{r0-r5,lr}}
 ldr r1,={d['caller']}
 cmp r0,r1
 beq source_jet_origin_caller
 b source_jet_origin_done
source_jet_origin_caller:
 movs r6,#0
 movs r7,#0
 ldr r0,=0x021C18AC
 cmp r5,r0
 bne source_jet_origin_done
 ldr r1,=source_capture_records
 movs r2,#32
source_jet_origin_find:
 ldr r0,[r1]
 cmp r0,r5
 beq source_jet_origin_found
 adds r1,#16
 subs r2,#1
 bne source_jet_origin_find
 b source_jet_origin_done
source_jet_origin_found:
 ldr r0,[r1,#4]
 cmp r0,r5
 bne source_jet_origin_done
 ldrb r0,[r1,#8]
 cmp r0,#{d['action']}
 bne source_jet_origin_done
 ldr r3,[r1,#12]
{row_checks} b source_jet_origin_done
source_jet_origin_valid:
 ldrh r6,[r1,#10]
 movs r7,#{d['action']}
source_jet_origin_done:
 pop {{r0-r5,pc}}
.align 2
.ltorg
{ordinal_source(d)}'''
    source=source.replace('source_jet_',f'source_{family}_')
    return source,[dict(address=d['begin'],original=d['begin_original'],symbol='source_'+family+'_cast_begin'),
        dict(address=d['end'],original=d['end_original'],symbol='source_'+family+'_cast_end')]

