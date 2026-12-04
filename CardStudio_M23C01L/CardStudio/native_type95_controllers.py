"""Typed native child-slot registration and saved constructor-argument binding.

Gemini registers two controllers through2136bb0; their byte114 is a role,
not an owner pointer. The programme follows the explicit registered parent,
then the native allocator-parent argument retained in the projectile frame.
"""
REGISTER_SITE=0x02136bc2
REGISTER_ARM=0x01ffc5c0
SETUP_SITE=0x02162e2a
SETUP_ORIGINAL=0x02138ea0

def render(programs,phase_baselines=False,shared_setup=None):
 from native_captured_source import source_wrapper
 selected=[(n,p) for n,p in enumerate(programs) if p['family']=='gemini_spark']
 if not selected:return '',[]
 choices='';primary_choices=''
 for n,p in selected:
  choices+=f''' ldr r0,=type95_program{n}_rows
 ldr r1,[r7,#12]
 cmp r0,r1
 beq type95_controller_programme
'''
  primary_choices+=f''' ldr r0,=type95_program{n}_rows
 ldr r1,[r6,#12]
 cmp r0,r1
 beq type95_primary_programme
'''
 clear=' bl capture_phase_clear_slot\n' if phase_baselines else ''
 dispatch=shared_setup or 'source_type95_primary_wrapper'
 asm=f'''.global type95_controller_register,type95_controller_parent_ready,type95_controller_role_ready,type95_controller_record_ready
.thumb_func
type95_controller_register:
 push {{r4-r7,lr}}
 sub sp,#4
 ldr r3,={REGISTER_ARM}
 blx r3
 push {{r0-r3}}
 lsls r0,r0,#24
 lsrs r0,r0,#24
 cmp r0,#255
 beq type95_controller_done
 adds r0,r4,#0
 adds r1,r5,#0
type95_controller_parent_ready:
 cmp r4,#0
 beq type95_controller_done
 cmp r5,#0
 beq type95_controller_done
 cmp r6,#1
 bls type95_controller_slot
 b type95_controller_done
type95_controller_slot:
 ldr r0,[r5]
 ldr r1,=0x0219be08
 cmp r0,r1
 bne type95_controller_done
 ldr r0,[r4]
 ldr r1,=0x0219be90
 cmp r0,r1
 bne type95_controller_done
 ldr r7,=source_capture_records
 movs r2,#32
type95_controller_find_root:
 ldr r0,[r7]
 cmp r0,r5
 beq type95_controller_root
 adds r7,#16
 subs r2,#1
 bne type95_controller_find_root
 b type95_controller_done
type95_controller_root:
 ldr r0,[r7,#4]
 ldr r1,=0x021c18ac
 cmp r0,r1
 bne type95_controller_done
 ldrb r0,[r7,#8]
 cmp r0,#95
 bne type95_controller_done
{choices} b type95_controller_done
type95_controller_programme:
 movs r0,#0x45
 lsls r0,r0,#2
 ldrb r1,[r4,r0]
type95_controller_role_ready:
 cmp r1,#2
 beq type95_controller_row0
 cmp r1,#1
 bne type95_controller_done
 movs r6,#1
 b type95_controller_row
type95_controller_row0:
 movs r6,#0
type95_controller_row:
 ldr r0,[r7,#8]
 lsls r1,r6,#8
 orrs r0,r1
 adds r5,r0,#0
 movs r0,#28
 muls r6,r0,r6
 ldr r0,[r7,#12]
 adds r6,r6,r0
 ldr r7,[r7,#4]
 bl type95_find_slot
 cmp r0,#0
 beq type95_controller_done
 str r4,[r0]
 str r7,[r0,#4]
 str r5,[r0,#8]
 str r6,[r0,#12]
{clear} ldr r3,[sp,#24]
type95_controller_record_ready:
 nop
type95_controller_done:
 pop {{r0-r3}}
 add sp,#4
 pop {{r4-r7,pc}}
.align 2
.ltorg

.global type95_primary_setup,type95_primary_parent_ready,type95_primary_parent_vtable_ready,type95_primary_record_ready
.thumb_func
type95_primary_setup:
 push {{r0-r7,lr}}
 sub sp,#4
 ldr r0,[sp,#52]
 ldr r1,=0x0219bc5b
 cmp r0,r1
 bne type95_primary_done
 ldr r4,[sp,#4]
 ldr r0,[r4]
 ldr r1,=0x02180f10
 cmp r0,r1
 bne type95_primary_done
 ldr r5,[sp,#60]
type95_primary_parent_ready:
 cmp r5,#0
 beq type95_primary_done
 ldr r6,=source_capture_records
 movs r2,#32
type95_primary_find_parent:
 ldr r0,[r6]
 cmp r0,r5
 beq type95_primary_parent
 adds r6,#16
 subs r2,#1
 bne type95_primary_find_parent
 b type95_primary_done
type95_primary_parent:
 ldr r0,[r5]
type95_primary_parent_vtable_ready:
 ldr r1,=0x0219be90
 cmp r0,r1
 bne type95_primary_done
 ldr r0,[r6,#4]
 ldr r1,=0x021c18ac
 cmp r0,r1
 bne type95_primary_done
 ldrb r0,[r6,#8]
 cmp r0,#95
 bne type95_primary_done
 ldrb r0,[r6,#9]
 cmp r0,#0
 bne type95_primary_done
{primary_choices} b type95_primary_done
type95_primary_programme:
 ldr r7,[r6,#12]
 bl type95_find_slot
 cmp r0,#0
 beq type95_primary_done
 str r4,[r0]
 ldr r1,[r6,#4]
 str r1,[r0,#4]
 ldr r1,[r6,#8]
 str r1,[r0,#8]
 str r7,[r0,#12]
{clear}type95_primary_record_ready:
 nop
type95_primary_done:
 ldr r0,[sp,#4]
 ldr r1,[sp,#8]
 ldr r2,[sp,#12]
 ldr r3,[sp,#16]
 bl {dispatch}
 str r0,[sp,#4]
 str r1,[sp,#8]
 str r2,[sp,#12]
 str r3,[sp,#16]
 add sp,#4
 pop {{r0-r7,pc}}
.align 2
.ltorg
'''
 if not shared_setup:asm+=source_wrapper('type95_primary',vtable=0x02180f10)
 # Keep conditional exits local even at the sixteen-programme capacity bound.
 lines=[];serial=0
 for line in asm.splitlines():
  parts=line.split()
  if len(parts)==2 and parts[0] in ('beq','bne') and parts[1] in ('type95_controller_done','type95_primary_done'):
   label=f'type95_profile_exit{serial}';serial+=1
   lines.extend([f" {'bne' if parts[0]=='beq' else 'beq'} {label}",f' b {parts[1]}',label+':'])
  else:lines.append(line)
 asm='\n'.join(lines)+'\n'
 # Inline encoding preserves the original ARM BLX bytes while installing a
 # Thumb BL to the new wrapper; the wrapper calls the original ARM target.
 return asm,[dict(address=REGISTER_SITE,original=0xecfef6c5,symbol='type95_controller_register',encoding='thumb_inline'),
             dict(address=SETUP_SITE,original=SETUP_ORIGINAL,symbol='type95_primary_setup')]
