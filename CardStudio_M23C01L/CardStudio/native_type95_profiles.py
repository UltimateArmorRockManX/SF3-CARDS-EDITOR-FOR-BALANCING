"""Typed source-setup tail: explicit root profile or captured root itself.

2138EA0 saves r4-r6/LR. At2138EEC, r5 is actor, r4 original input,
and the native constructor return is SP+12. Preserve this frame and the
original post-setup helper's return registers; apply only after typed binding.
"""
SITE=0x02138eec
ORIGINAL=0x021397f0

def render(programs,phase_baselines=False,setup_frames=None):
 from native_type95_source import DEFINITIONS
 from native_captured_source import source_wrapper
 choices='';wrappers='';dispatch='';extra_hooks=[];init_wrappers=set()
 indexed=any(any(DEFINITIONS[p['family']].get('primary_tail',{}).get(key) for key in ('row_counter','row_frame','row_actor','row_actor_cell')) for p in programs)
 for n,p in enumerate(programs):
  d=DEFINITIONS[p['family']];rule=d.get('primary_tail')
  if not rule:continue
  label=f'type95_tail_program{n}';symbol=f'type95_tail_{n}'
  frame=(setup_frames or {}).get(rule.get('setup_call'))
  delta=frame['delta'] if frame else 0
  # Thumb function symbols already carry bit0 in assembler literals.
  frame_guard=(f" ldr r0,[sp,#52]\n ldr r1,={frame['symbol']}+8\n cmp r0,r1\n bne {label}_next\n" if frame else '')
  ordinal=''
  if indexed:
   counter=rule.get('row_counter') or rule.get('row_actor')
   if counter:
    offset=counter['offset'];width=counter['bytes'];assert width in (1,2,4) and 0<=offset<=0xffff and offset%width==0 and 1<=d['rows']<=255
    reverse=(f" movs r0,#{counter['reverse_from']}\n subs r1,r0,r1\n" if 'reverse_from' in counter else '')
    if 'subtract' in counter:
     assert type(counter['subtract']) is int and 0<counter['subtract']<=255
     reverse+=f" subs r1,#{counter['subtract']}\n"
    column='';bound=d['rows']
    if 'column_stride' in counter:
     stride=counter['column_stride'];assert stride==3 and d['rows']%stride==0
     bound=d['rows']//stride
     column=f''' movs r0,#{stride}
 muls r1,r0,r1
 movs r0,#0x54
 ldrb r2,[r4,r0]
.global {label}_column_ready
{label}_column_ready:
 cmp r2,#{stride-1}
 bhi {label}_next
 adds r1,r1,r2
.global {label}_cell_ready
{label}_cell_ready:
'''
    ordinal=f''' ldr r0,={offset}
 {'ldrb' if width==1 else 'ldrh' if width==2 else 'ldr'} r1,[{'r4' if rule.get('row_actor') else 'r5'},r0]
{reverse}\
.global {label}_counter_ready
{label}_counter_ready:
 cmp r1,#{bound}
 bhs {label}_next
{column} str r1,[sp]
 movs r0,#28
 muls r1,r0,r1
 adds r7,r7,r1
'''
   elif rule.get('row_actor_cell'):
    assert d['rows']==15
    ordinal=f''' movs r0,#0x54
 ldrb r1,[r4,r0]
 cmp r1,#2
 bhi {label}_next
 adds r0,#1
 ldrb r2,[r4,r0]
 cmp r2,#4
 bhi {label}_next
 movs r0,#3
 muls r2,r0,r2
 adds r1,r1,r2
.global {label}_cell_ready
{label}_cell_ready:
 cmp r1,#15
 bhs {label}_next
 str r1,[sp]
 movs r0,#28
 muls r1,r0,r1
 adds r7,r7,r1
'''
   elif rule.get('row_frame'):
    frame=rule['row_frame'];assert frame['row_base']+frame['index_count']<=d['rows']
    stride=f" ldr r0,={frame['row_stride']}\n" if 'row_stride' in frame else ' movs r0,#28\n'
    ordinal=f''' ldr r1,[sp,#{frame['caller_offset']}]
.global {label}_frame_caller_ready
{label}_frame_caller_ready:
 ldr r0,={frame['fixed_caller']}
 cmp r1,r0
 beq {label}_frame_fixed
 ldr r0,={frame['indexed_caller']}
 cmp r1,r0
 bne {label}_next
 ldr r1,[sp,#{frame['index_offset']}]
.global {label}_frame_index_ready
{label}_frame_index_ready:
 cmp r1,#{frame['index_count']}
 bhs {label}_next
 adds r1,#{frame['row_base']}
 b {label}_frame_selected
{label}_frame_fixed:
 movs r1,#0
{label}_frame_selected:
 str r1,[sp]
{stride} muls r1,r0,r1
 adds r7,r7,r1
'''
   else:ordinal=' movs r1,#0\n str r1,[sp]\n'
  parent=(f" ldr r5,[sp,#{rule.get('profile_saved_offset',20)}]\n ldr r0,={rule['profile_offset']}\n subs r5,r5,r0\n" if rule['identity']=='root_profile' else ' adds r5,r4,#0\n ldr r0,[sp,#20]\n ldr r1,=0x0221d7b4\n cmp r0,r1\n bne '+label+'_next\n')
  if rule['identity']=='saved_root':
   parent=f''' ldr r0,[sp,#{rule['outer_caller_offset']+delta}]
 ldr r1,={rule['outer_caller']}
 cmp r0,r1
 bne {label}_next
 ldr r5,[sp,#{rule['saved_root_offset']+delta}]
'''
  elif rule['identity']=='native_parent':
   parent=' adds r0,r4,#0\n movs r1,#0\n ldr r3,=0x02136d01\n blx r3\n adds r5,r0,#0\n'
   for hop,vtable in enumerate(rule.get('parent_chain_vtables',[])):
    assert hop<2 and type(vtable) is int and 0x02000000<=vtable<0x02400000
    parent+=f''' .global {label}_parent_hop{hop}_ready
{label}_parent_hop{hop}_ready:
 cmp r5,#0
 beq {label}_next
 ldr r0,[r5]
 .global {label}_parent_hop{hop}_vtable_ready
{label}_parent_hop{hop}_vtable_ready:
 ldr r1,={vtable}
 cmp r0,r1
 bne {label}_next
 adds r0,r5,#0
 movs r1,#0
 ldr r3,=0x02136d01
 blx r3
 adds r5,r0,#0
'''
  choices+=f''' ldr r0,[r4]
 ldr r1,={rule['vtable']}
 cmp r0,r1
 bne {label}_next
{frame_guard} ldr r0,[sp,#{52+delta}]
.global {label}_caller_ready
{label}_caller_ready:
 ldr r1,={rule['caller']}
 cmp r0,r1
 bne {label}_next
{parent} ldr r0,[sp,#20]
.global {label}_parent_ready
{label}_parent_ready:
 cmp r5,#0
 beq {label}_next
 ldr r6,=source_capture_records
 movs r2,#32
{label}_find:
 ldr r0,[r6]
 cmp r0,r5
 beq {label}_found
 adds r6,#16
 subs r2,#1
 bne {label}_find
 b {label}_next
{label}_found:
 ldr r0,[r5]
.global {label}_parent_vtable_ready
{label}_parent_vtable_ready:
 ldr r1,={d['root_vtable']}
 cmp r0,r1
 bne {label}_next
 ldr r0,[r6,#4]
 ldr r1,=0x021c18ac
 cmp r0,r1
 bne {label}_next
 ldrb r0,[r6,#8]
 cmp r0,#95
 bne {label}_next
 ldr r7,[r6,#12]
 ldr r0,=type95_program{n}_rows
 cmp r7,r0
 bne {label}_next
{ordinal} b type95_tail_matched
{label}_next:
 b {label}_pool_end
.align 2
.ltorg
{label}_pool_end:
'''
  if rule.get('phase_group_setup'):
   dispatch+=f''' ldr r0,[sp,#24]
 ldr r1,[r0]
 ldr r2,={rule['vtable']}
 cmp r1,r2
 bne {label}_apply_next
 bl {rule['phase_group_setup']}
 b type95_tail_return
{label}_apply_next:
'''
  elif rule.get('apply_after_init'):
   # The raven constructor writes native gravity30 after the common setup tail.
   # Bind here, then author after native init so explicit gravity overrides win
   # and untouched gravity inherits30. One shared class pointer, any programme.
   if p['family'] not in init_wrappers:
    init_wrappers.add(p['family']);init=rule['apply_after_init'];symbol='type95_init_'+p['family']
    wrappers+=source_wrapper(symbol,vtable=rule['vtable'],native_original=init['original'],native_snapshot=True)
    extra_hooks.append(dict(address=init['pointer'],original=init['original'],symbol='source_'+symbol+'_wrapper',encoding='thumb_pointer'))
  elif not frame:
   dispatch+=f''' ldr r0,[sp,#24]
 ldr r1,[r0]
 ldr r2,={rule['vtable']}
 cmp r1,r2
 bne {label}_apply_next
 bl source_{symbol}_wrapper
 b type95_tail_return
{label}_apply_next:
'''
   wrappers+=source_wrapper(symbol,call_original=False,vtable=rule['vtable'])
 clear=' bl capture_phase_clear_slot\n' if phase_baselines else ''
 asm=f'''.global type95_profile_tail,type95_tail_record_ready
.thumb_func
type95_profile_tail:
 push {{r0-r7,lr}}
 sub sp,#4
 movs r0,#0
 str r0,[sp]
 ldr r4,[sp,#24]
 ldr r0,[sp,#4]
 cmp r0,r4
 bne type95_tail_native
 ldr r0,[sp,#28]
 cmp r0,#0
 bne type95_tail_native
{choices} b type95_tail_native
type95_tail_matched:
 bl type95_find_slot
 cmp r0,#0
 beq type95_tail_native
 str r4,[r0]
 ldr r1,[r6,#4]
 str r1,[r0,#4]
 ldr r1,[r6,#8]
 str r1,[r0,#8]
 str r7,[r0,#12]
{clear}type95_tail_record_ready:
 nop
 movs r0,#1
 str r0,[sp]
type95_tail_native:
 ldr r0,[sp,#4]
 ldr r1,[sp,#8]
 ldr r2,[sp,#12]
 ldr r3,[sp,#16]
 ldr r7,={ORIGINAL|1}
 blx r7
 str r0,[sp,#4]
 str r1,[sp,#8]
 str r2,[sp,#12]
 str r3,[sp,#16]
 ldr r0,[sp]
 cmp r0,#0
 beq type95_tail_return
{dispatch}type95_tail_return:
 add sp,#4
 pop {{r0-r7,pc}}
.align 2
.ltorg
{wrappers}'''
 # Sixteen programmes may put a common conditional exit beyond Thumb range.
 asm=asm.replace(' bne type95_tail_native',' beq type95_tail_actor_valid\n b type95_tail_native\ntype95_tail_actor_valid:',1)
 asm=asm.replace(' bne type95_tail_native',' beq type95_tail_mode_valid\n b type95_tail_native\ntype95_tail_mode_valid:',1)
 if indexed:
  asm=asm.replace(' bl type95_find_slot\n cmp r0,#0\n beq type95_tail_native\n',
      ' bl type95_find_slot\n cmp r0,#0\n bne type95_tail_slot_valid\n movs r0,#0\n str r0,[sp]\n b type95_tail_native\ntype95_tail_slot_valid:\n',1)
  asm=asm.replace(' ldr r1,[r6,#8]\n str r1,[r0,#8]\n',
      ' ldr r1,[r6,#8]\n ldr r2,[sp]\n lsls r2,r2,#8\n orrs r1,r2\n str r1,[r0,#8]\n',1)
  # Literal jumps keep the sixteen-programme case within Thumb branch limits.
  # r3 is scratch here and restored from the saved native input before helper.
  for destination in ('type95_tail_native','type95_tail_matched'):
   asm=asm.replace(' b '+destination+'\n',' ldr r3,='+destination+'+1\n bx r3\n')
 return asm,[dict(address=SITE,original=ORIGINAL,symbol='type95_profile_tail'),*extra_hooks]
