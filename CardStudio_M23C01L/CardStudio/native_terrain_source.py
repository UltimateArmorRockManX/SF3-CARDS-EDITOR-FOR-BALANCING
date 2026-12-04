"""Opt-in native Ink/Grenade terrain configuration, independent of damage.

The first mapped producer set has one public hit row per card. Terrain masks
filter native cells: direct Grenade contact remains center-only, while native
landing/explosion may add its eight neighbors. No new contact is synthesized.
"""
from copy import deepcopy
INK={243:0,244:1,245:2}
GRENADES={233:3,234:4}
DONORS={**INK,**GRENADES}
OFFSETS=[(x,y) for y in range(-1,2) for x in range(-1,2)]
FULL=[list(p) for p in OFFSETS]
PAINT=0x01ffc4d8
PANEL=0x02137c58
GRENADE=0x0214fb76


def context_guards():
    return [dict(address=a,bytes_hex=b,kind='native_terrain_writer_context') for a,b in (
        (0x2135a40,'802857d00223081c1840022808d10020211ca07134310978274a281cc6f63ceda17904200840042809d10020211ca07134310978214a281c0323c6f62eeda17901200840012809d10020211ca071343109781b4a281c0723c6f61eeda1791020'),
        (0x214fb44,'00a90390281c28300078e9f73fff688d811e0c48425c012a0dd0281c283000782e23eb5601041004000c0843291c5431221ceaf77ff904b0'),
        (0x2137c58,'70b514680e1c1d1c002c09d0211c321c002300f019f8011c201c2a1c00f0bef870bd000070b514680e1c1d1c002c09d0211c321c002300f007f8011c201c2a1c00f034fa70bd0000'),
        (0x2139e78,'08b50090081c111c1a1c024bc2f6deeb08bdc046919e130208b50b1c1904021c0348090c1b0cfff7abf9012008bdc046'))]

def validate(value):
    if value is None:return None
    if not isinstance(value,dict) or set(value)!={'kind','cells'}:raise ValueError('terrain requires kind andrelative cells')
    if value['kind'] is not None and (type(value['kind']) is not int or value['kind'] not in (0,2,3,7)):
        raise ValueError('terrain kind supports inherit/null,off0,grass2,ice3,poison7')
    cells=value['cells']
    if not isinstance(cells,list) or len(cells)>9:raise ValueError('terrain cells require0..9 relative offsets')
    seen=set()
    for p in cells:
        if not isinstance(p,list) or len(p)!=2 or any(type(v) is not int or not -1<=v<=1 for v in p):raise ValueError('terrain offsets requireinteger dx/dy in-1..1')
        if tuple(p) in seen:raise ValueError('Duplicate terrain cell')
        seen.add(tuple(p))
    return deepcopy(value)

def bits(spec):return sum(1<<OFFSETS.index(tuple(p)) for p in spec['cells'])

def render(source,hooks,programs,config):
    """config maps immutable programmed card IDs to validated terrain specs."""
    selected=[p for p in programs if p['card_id'] in config]
    if not selected:return source,hooks
    rows=''
    for p in selected:
        donor=p['donor_id'];spec=validate(config[p['card_id']])
        if donor not in DONORS or p['source_rows']!=1 or p.get('source_identity')!='captured_factory':raise ValueError('Terrain producer requires mapped one-row captured Ink/Grenade')
        kind=65535 if spec['kind'] is None else spec['kind'];vtable=0x217d464 if donor in INK else 0x217e294
        rows+=f".hword {p['card_id']},{p['action_type']},{DONORS[donor]},{kind},{bits(spec)},0\n.word {vtable}\n"
    # Keep the existing row ABI and every untouched project byte-identical.
    if any(p['donor_id'] in INK for p in selected):
        marker=' ldrh r5,[r7,#10]\n adds r6,r7,#0\n adds r6,#12\n'
        if marker not in source:raise ValueError('No reviewed native profile writer for terrain')
        source=source.replace(marker,' bl source_terrain_apply\n'+marker)
        # BLX-to-ARM instructions are kept as their exact original words by
        # the existing inline-hook encoding; the wrapper calls ARM explicitly.
        # Original words are stable BA instructions; populated below once from
        # their canonical branch encoding, never from an unidentified layout.
        for address in (0x2135a5c,0x2135a7a,0x2135a98):
            pc=(address+4)&~3;delta=PAINT-pc
            word=(0xf000|((delta>>12)&0x7ff))|((0xe800|((delta>>1)&0x7ff))<<16)
            hooks.append(dict(address=address,original=word,symbol='source_terrain_paint',encoding='thumb_inline'))
    if any(p['donor_id'] in GRENADES for p in selected):hooks.append(dict(address=GRENADE,original=0x2139e78,symbol='source_terrain_grenade'))
    asm=r'''
.global source_terrain_apply,source_terrain_paint,source_terrain_grenade
.thumb_func
source_terrain_config_actor:
 push {r1-r7,lr}
 adds r4,r0,#0
 ldr r5,=source_capture_records
 movs r6,#32
terrain_actor_scan:
 ldr r0,[r5]
 cmp r0,r4
 bne terrain_actor_next
 ldr r0,[r5,#4]
 ldr r1,=0x021c18ac
 cmp r0,r1
 bne terrain_actor_none
 ldr r7,=source_terrain_config
terrain_config_scan:
 ldrh r0,[r7]
 cmp r0,#0
 beq terrain_actor_none
 ldrh r1,[r5,#10]
 cmp r0,r1
 bne terrain_config_next
 ldrb r0,[r5,#8]
 ldrh r1,[r7,#2]
 cmp r0,r1
 bne terrain_actor_none
 movs r0,#0x2a
 ldrh r0,[r4,r0]
 ldrh r1,[r7,#4]
 cmp r0,r1
 bne terrain_actor_none
 ldr r0,[r4]
 ldr r1,[r7,#12]
 cmp r0,r1
 bne terrain_actor_none
 adds r0,r7,#0
 pop {r1-r7,pc}
terrain_config_next:
 adds r7,#16
 b terrain_config_scan
terrain_actor_next:
 adds r5,#16
 subs r6,#1
 bne terrain_actor_scan
terrain_actor_none:
 movs r0,#0
 pop {r1-r7,pc}
.align 2
.ltorg
.thumb_func
source_terrain_config_block:
 push {r1-r7,lr}
 adds r4,r0,#0
 ldr r5,=source_capture_records
 movs r6,#32
terrain_block_scan:
 ldr r7,[r5]
 cmp r7,#0
 beq terrain_block_next
 ldr r0,[r7]
 ldr r1,=0x0217d464
 cmp r0,r1
 bne terrain_block_next
 movs r0,#0x43
 lsls r0,r0,#2
 ldr r0,[r7,r0]
 cmp r0,r4
 bne terrain_block_next
 adds r0,r7,#0
 bl source_terrain_config_actor
 pop {r1-r7,pc}
terrain_block_next:
 adds r5,#16
 subs r6,#1
 bne terrain_block_scan
 movs r0,#0
 pop {r1-r7,pc}
.align 2
.ltorg
.thumb_func
source_terrain_apply:
 push {r0-r7,lr}
 sub sp,#4
 adds r0,r3,#0
 bl source_terrain_config_actor
 cmp r0,#0
 beq terrain_apply_done
 ldr r1,[r0,#12]
 ldr r2,=0x0217d464
 cmp r1,r2
 bne terrain_apply_done
 ldrh r0,[r0,#6]
 ldr r1,=65535
 cmp r0,r1
 beq terrain_apply_done
 cmp r0,#7
 bne terrain_apply_color_ready
 movs r0,#1
 b terrain_apply_bits
terrain_apply_color_ready:
 cmp r0,#3
 bne terrain_apply_bits
 movs r0,#4
terrain_apply_bits:
 ldrh r1,[r4,#6]
 movs r2,#7
 bics r1,r2
 orrs r1,r0
 strh r1,[r4,#6]
terrain_apply_done:
 add sp,#4
 pop {r0-r7,pc}
.align 2
.ltorg
.thumb_func
source_terrain_paint:
 push {r0-r7,lr}
 sub sp,#44
 adds r0,r4,#0
 bl source_terrain_config_block
 cmp r0,#0
 beq terrain_paint_native
 ldrh r1,[r0,#8]
 str r1,[sp,#12]
 ldrh r2,[r0,#6]
 cmp r2,#0
 beq terrain_paint_zero
 ldr r3,=65535
 cmp r2,r3
 bne terrain_paint_kind_ready
 ldrh r2,[r0,#4]
 ldr r3,=terrain_ink_native_kinds
 ldrb r2,[r3,r2]
terrain_paint_kind_ready:
 ldr r3,[sp,#56]
 cmp r2,r3
 bne terrain_paint_native
 cmp r1,#0
 beq terrain_paint_zero
 ldr r2,=511
 cmp r1,r2
 beq terrain_paint_native
 ldr r4,[sp,#60]
 movs r0,#0x34
 ldrb r0,[r4,r0]
 ldr r1,[sp,#48]
 cmp r0,r1
 bne terrain_paint_native
 movs r0,#0x2e
 ldrb r1,[r4,r0]
 cmp r1,#2
 bhi terrain_paint_native
 str r1,[sp,#4]
 adds r0,#1
 ldrb r1,[r4,r0]
 cmp r1,#4
 bhi terrain_paint_native
 str r1,[sp,#8]
 ldr r5,[sp,#44]
 movs r6,#15
terrain_paint_preflight:
 ldrb r0,[r5,#19]
 cmp r0,#19
 bhi terrain_paint_native
 adds r5,#24
 subs r6,#1
 bne terrain_paint_preflight
 movs r0,#0
 str r0,[sp,#16]
 str r0,[sp,#20]
terrain_paint_loop:
 ldr r0,[sp,#20]
 lsls r0,r0,#3
 ldr r5,=0x02188a28
 adds r5,r5,r0
 ldr r0,[r5,#4]
 ldr r1,[sp,#52]
 tst r0,r1
 beq terrain_paint_skip
 ldr r0,[sp,#20]
 movs r1,#24
 muls r0,r1,r0
 ldr r6,[sp,#44]
 adds r6,r6,r0
 ldrb r1,[r6,#19]
 movs r2,#0
terrain_paint_member_loop:
 cmp r2,r1
 bhs terrain_paint_skip
 ldrb r0,[r6,r2]
 ldr r3,[sp,#48]
 cmp r0,r3
 beq terrain_paint_member
 adds r2,#1
 b terrain_paint_member_loop
terrain_paint_member:
 ldr r0,[sp,#20]
 lsls r0,r0,#1
 ldr r1,=terrain_panel_coordinates
 ldrb r2,[r1,r0]
 ldr r3,[sp,#4]
 subs r2,r2,r3
 adds r2,#1
 cmp r2,#2
 bhi terrain_paint_skip
 adds r0,#1
 ldrb r0,[r1,r0]
 ldr r3,[sp,#8]
 subs r0,r0,r3
 adds r0,#1
 cmp r0,#2
 bhi terrain_paint_skip
 movs r1,#3
 muls r0,r1,r0
 adds r0,r0,r2
 movs r1,#1
 lsls r1,r1,r0
 ldr r0,[sp,#12]
 tst r0,r1
 beq terrain_paint_skip
 ldr r0,=0x02188a08
 ldr r1,[sp,#56]
 adds r2,r5,#0
 movs r3,#0
 ldr r7,=0x02137c59
 blx r7
 ldr r0,[sp,#16]
 adds r0,#1
 str r0,[sp,#16]
terrain_paint_skip:
 ldr r0,[sp,#20]
 adds r0,#1
 str r0,[sp,#20]
 cmp r0,#15
 blo terrain_paint_loop
 ldr r0,[sp,#16]
 b terrain_paint_return
terrain_paint_zero:
 movs r0,#0
 b terrain_paint_return
terrain_paint_native:
 ldr r0,[sp,#44]
 ldr r1,[sp,#48]
 ldr r2,[sp,#52]
 ldr r3,[sp,#56]
 ldr r6,=0x01ffc4d8
 blx r6
terrain_paint_return:
 str r0,[sp,#44]
 add sp,#44
 pop {r0-r7,pc}
.align 2
.ltorg
.thumb_func
source_terrain_grenade:
 push {r0-r7,lr}
 sub sp,#28
 adds r0,r5,#0
 bl source_terrain_config_actor
 cmp r0,#0
 beq terrain_grenade_native
 ldr r1,[r0,#12]
 ldr r2,=0x0217e294
 cmp r1,r2
 bne terrain_grenade_native
 ldr r1,[sp,#36]
 cmp r1,#1
 beq terrain_grenade_pattern_known
 cmp r1,#18
 bne terrain_grenade_native
terrain_grenade_pattern_known:
 ldrh r5,[r0,#8]
 ldrh r0,[r0,#6]
 cmp r0,#0
 beq terrain_grenade_zero
 cmp r5,#0
 beq terrain_grenade_zero
 ldr r2,=65535
 cmp r0,r2
 beq terrain_grenade_kind_ready
 ldr r2,[sp,#28]
 lsrs r2,r2,#16
 lsls r2,r2,#16
 orrs r0,r2
 str r0,[sp,#28]
terrain_grenade_kind_ready:
 ldr r0,=511
 cmp r5,r0
 beq terrain_grenade_native
 cmp r1,#1
 bne terrain_grenade_ring
 movs r0,#16
 tst r5,r0
 bne terrain_grenade_native
 b terrain_grenade_zero
terrain_grenade_ring:
 movs r6,#0
 movs r4,#0
terrain_grenade_cells:
 cmp r6,#4
 beq terrain_grenade_cell_next
 movs r0,#1
 lsls r0,r0,r6
 tst r5,r0
 beq terrain_grenade_cell_next
 ldr r0,=terrain_relative_offsets
 lsls r1,r6,#1
 movs r2,#0
 ldrsb r2,[r0,r1]
 ldr r3,[sp,#32]
 ldrb r3,[r3]
 adds r2,r2,r3
 add r3,sp,#0
 strb r2,[r3]
 adds r1,#1
 ldrsb r2,[r0,r1]
 ldr r3,[sp,#32]
 ldrb r3,[r3,#1]
 adds r2,r2,r3
 add r3,sp,#0
 strb r2,[r3,#1]
 ldr r0,[sp,#28]
 add r1,sp,#0
 movs r2,#1
 ldr r3,[sp,#40]
 ldr r7,=0x02139e79
 blx r7
 adds r4,r4,r0
terrain_grenade_cell_next:
 adds r6,#1
 cmp r6,#9
 blo terrain_grenade_cells
 adds r0,r4,#0
 b terrain_grenade_return
terrain_grenade_zero:
 movs r0,#0
 b terrain_grenade_return
terrain_grenade_native:
 ldr r0,[sp,#28]
 ldr r1,[sp,#32]
 ldr r2,[sp,#36]
 ldr r3,[sp,#40]
 ldr r7,=0x02139e79
 blx r7
terrain_grenade_return:
 str r0,[sp,#28]
 add sp,#28
 pop {r0-r7,pc}
.align 2
.ltorg
terrain_ink_native_kinds: .byte 2,3,7,0
.align 2
terrain_panel_coordinates:
.byte 0,0,0,1,0,2,0,3,0,4,1,0,1,1,1,2,1,3,1,4,2,0,2,1,2,2,2,3,2,4
terrain_relative_offsets:
.byte -1,-1,0,-1,1,-1,-1,0,0,0,1,0,-1,1,0,1,1,1
.align 2
source_terrain_config:
'''
    # Long conditional branches retain their condition with a local inverse.
    lines=[];serial=0
    for line in asm.splitlines():
        p=line.split()
        if len(p)==2 and p[0] in ('beq','bne','bhi','bhs','blo') and (p[1].startswith('terrain_paint_') or p[1] in ('terrain_grenade_native','terrain_grenade_zero')):
            label=f'terrain_branch_{serial}';serial+=1
            inverse={'beq':'bne','bne':'beq','bhi':'bls','bhs':'blo','blo':'bhs'}[p[0]]
            lines.extend([f' {inverse} {label}',f' b {p[1]}',label+':'])
        else:lines.append(line)
    asm='\n'.join(lines)+'\n'+rows+'.hword 0,0,0,0,0,0\n.word 0\n.align 2\n'
    return source+asm,hooks
