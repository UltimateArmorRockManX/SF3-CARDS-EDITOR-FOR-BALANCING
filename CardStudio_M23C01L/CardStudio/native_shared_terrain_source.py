"""Shared per-hit terrain creation, attached to captured native source rows."""
import re
from copy import deepcopy
from native_terrain_source import DONORS as CLASSIC,FULL,bits


def required(programs):
    return any(p['donor_id'] not in CLASSIC and any(h.get('terrain') is not None for h in p['hits']) for p in programs)


def render_programs(programs):
    result=deepcopy(programs)
    for p in result:
        if p['donor_id'] in CLASSIC:continue
        for h in p['hits']:
            if h.get('terrain') is not None:h['_shared_terrain_route']=True
    return result


def row_marker(hit):
    if not hit.get('_shared_terrain_route'):return ''
    spec=hit['terrain']
    return f"# SF3_TERRAIN {spec['kind']} {bits(spec)}\n"


def context_guards():
    return [dict(address=a,bytes_hex=b,kind='native_shared_terrain_dispatch') for a,b in (
        (0x21356a4,'281c019200f0f4ff301c00f02ffa002804d1301c291c00f0a5f9a7e0019a301c291c00f0abf8301c291c00f09bf9301c291cc6f6caee2978'),
        (0x2135a08,'38b50c1ca2780121051c11420bd00321226a0905114206d1211c3431097804220023c6f656ed201c36300178012008425cd0a17980200840802857d00223081c'))]

ASM = r'''
.thumb_func
shared_terrain_bind:
 push {r0-r7,lr}
 ldr r5,=source_capture_records
 ldr r6,=shared_terrain_rows
 movs r2,#32
shared_bind_loop:
 ldr r0,[r5]
 cmp r0,#0
 beq shared_bind_next
 ldr r1,[r5,#4]
 ldr r3,=0x021c18ac
 cmp r1,r3
 bne shared_bind_next
 movs r1,#0x43
 lsls r1,r1,#2
 ldr r1,[r0,r1]
 cmp r1,r4
 bne shared_bind_next
 ldr r1,[r6]
 cmp r1,r0
 bne shared_bind_new
 ldr r1,[r6,#4]
 cmp r1,r4
 bne shared_bind_new
 ldr r1,[r6,#8]
 cmp r1,r7
 beq shared_bind_done
shared_bind_new:
 str r0,[r6]
 str r4,[r6,#4]
 str r7,[r6,#8]
 movs r0,#0
 str r0,[r6,#12]
 b shared_bind_done
shared_bind_next:
 adds r5,#16
 adds r6,#16
 subs r2,#1
 bne shared_bind_loop
shared_bind_done:
 pop {r0-r7,pc}
.align 2
.ltorg
.thumb_func
shared_terrain_retire:
 push {r0-r3,lr}
 ldr r1,=shared_terrain_rows
 movs r2,#32
shared_retire_loop:
 ldr r3,[r1]
 cmp r3,r0
 bne shared_retire_next
 movs r3,#0
 str r3,[r1]
 str r3,[r1,#4]
 str r3,[r1,#8]
 str r3,[r1,#12]
shared_retire_next:
 adds r1,#16
 subs r2,#1
 bne shared_retire_loop
 pop {r0-r3,pc}
.align 2
.ltorg
.thumb_func
shared_terrain_lookup:
 push {r3-r7,lr}
 adds r4,r0,#0
 ldr r5,=source_capture_records
 ldr r6,=shared_terrain_rows
 movs r2,#32
shared_dispatch_scan:
 ldr r7,[r5]
 cmp r7,#0
 beq shared_dispatch_next
 ldr r0,[r5,#4]
 ldr r1,=0x021c18ac
 cmp r0,r1
 bne shared_dispatch_next
 movs r0,#0x43
 lsls r0,r0,#2
 ldr r0,[r7,r0]
 cmp r0,r4
 bne shared_dispatch_next
 ldr r0,[r6]
 cmp r0,r7
 bne shared_lookup_none
 ldr r0,[r6,#4]
 cmp r0,r4
 bne shared_lookup_none
 ldr r0,[r6,#8]
 ldr r3,=shared_terrain_config
shared_lookup_config:
 ldr r1,[r3]
 cmp r1,#0
 beq shared_lookup_none
 cmp r1,r0
 beq shared_lookup_found
 adds r3,#8
 b shared_lookup_config
shared_lookup_found:
 adds r0,r3,#0
 adds r1,r6,#0
 adds r2,r7,#0
 pop {r3-r7,pc}
shared_dispatch_next:
 adds r5,#16
 adds r6,#16
 subs r2,#1
 bne shared_dispatch_scan
shared_lookup_none:
 movs r0,#0
 pop {r3-r7,pc}
.align 2
.ltorg
.thumb_func
shared_terrain_dispatch:
 push {r0-r7,lr}
 sub sp,#28
 adds r4,r1,#0
 adds r0,r4,#0
 bl shared_terrain_lookup
 cmp r0,#0
 beq shared_dispatch_native
 str r0,[sp,#24]
 adds r6,r1,#0
 adds r5,r2,#0
shared_dispatch_bound:
 @NATURAL@
 movs r0,#0x36
 ldrb r0,[r4,r0]
 movs r1,#1
 tst r0,r1
 beq shared_dispatch_restore_aux
 ldr r0,[sp,#4]
 movs r1,#0x80
 tst r0,r1
 bne shared_dispatch_restore_aux
 ldr r0,[r6,#12]
 cmp r0,#0
 bne shared_dispatch_done
 ldr r0,[sp,#24]
 ldrh r0,[r0,#4]
 cmp r0,#0
 beq shared_dispatch_latch_only
 movs r0,#0x2e
 ldrb r1,[r4,r0]
 cmp r1,#2
 bhi shared_dispatch_done
 adds r0,#1
 ldrb r2,[r4,r0]
 cmp r2,#4
 bhi shared_dispatch_done
 str r1,[sp,#8]
 str r2,[sp,#12]
 ldr r0,[sp,#24]
 ldrh r0,[r0,#4]
 movs r1,#0x28
 ldrb r1,[r5,r1]
 lsls r1,r1,#16
 orrs r0,r1
 str r0,[sp,#16]
 movs r0,#0x2e
 ldrsb r0,[r5,r0]
 str r0,[sp,#20]
shared_dispatch_latch_only:
 movs r0,#1
 lsls r0,r0,#31
 str r0,[r6,#12]
 ldr r0,[sp,#24]
 ldrh r0,[r0,#4]
 cmp r0,#0
 beq shared_dispatch_done
 str r6,[sp,#4]
 movs r4,#0
shared_paint_loop:
 @GRENADE_CONTEXT@
 ldr r0,[sp,#24]
 ldrh r0,[r0,#6]
 movs r1,#1
 lsls r1,r1,r4
 tst r0,r1
 beq shared_paint_next
 ldr r5,=shared_offsets
 lsls r6,r4,#1
 ldrsb r0,[r5,r6]
 ldr r1,[sp,#8]
 adds r0,r0,r1
 add r1,sp,#0
 strb r0,[r1]
 adds r6,#1
 ldrsb r0,[r5,r6]
 ldr r1,[sp,#12]
 adds r0,r0,r1
 add r1,sp,#0
 strb r0,[r1,#1]
 ldr r0,[sp,#16]
 add r1,sp,#0
 movs r2,#1
 ldr r3,[sp,#20]
 ldr r7,=0x02139e79
 blx r7
 @MARK_CELL@
shared_paint_next:
 adds r4,#1
 cmp r4,#9
 blo shared_paint_loop
 b shared_dispatch_done
shared_dispatch_restore_aux:
 ldr r0,[sp,#4]
 strb r0,[r4,#6]
 b shared_dispatch_done
shared_dispatch_native:
 ldr r0,[sp,#28]
 ldr r1,[sp,#32]
 ldr r2,[sp,#36]
 ldr r3,[sp,#40]
 ldr r7,=0x02135a09
 blx r7
shared_dispatch_done:
 add sp,#28
 pop {r0-r7,pc}
.align 2
.ltorg
shared_offsets:
.byte -1,-1,0,-1,1,-1,-1,0,0,0,1,0,-1,1,0,1,1,1
.align 2
shared_terrain_rows: .space 512
shared_terrain_rows_end:
'''

NATURAL = r'''
 ldrb r0,[r4,#6]
 str r0,[sp,#4]
 movs r1,#63
 bics r0,r1
 strb r0,[r4,#6]
 ldr r0,[sp,#28]
 adds r1,r4,#0
 ldr r2,[sp,#36]
 ldr r3,[sp,#40]
 ldr r7,=0x02135a09
 blx r7
'''

MARK_CELL = r'''
 add r1,sp,#0
 ldrb r0,[r1]
 cmp r0,#2
 bhi shared_paint_next
 ldrb r2,[r1,#1]
 cmp r2,#4
 bhi shared_paint_next
 movs r1,#5
 muls r0,r1,r0
 adds r0,r0,r2
 movs r1,#1
 lsls r1,r1,r0
 ldr r0,[sp,#4]
 ldr r2,[r0,#12]
 orrs r2,r1
 str r2,[r0,#12]
'''

GRENADE_CONTEXT = r'''
 ldr r0,[sp,#4]
 ldr r0,[r0]
 ldr r1,[r0]
 ldr r2,=0x0217e294
 cmp r1,r2
 bne shared_paint_mask
 movs r1,#0x43
 lsls r1,r1,#2
 ldr r0,[r0,r1]
 ldrb r0,[r0,#1]
 cmp r0,#1
 bne shared_paint_mask
 cmp r4,#4
 bne shared_paint_next
shared_paint_mask:
'''


def render(source,hooks,programs):
    rows=[]
    def mark(match):
        label='shared_terrain_row'+str(len(rows));rows.append((label,int(match[1]),int(match[2])))
        return '.global '+label+'\n'+label+':\n'
    source=re.sub(r'# SF3_TERRAIN (\d+) (\d+)\n',mark,source)
    if not rows:raise ValueError('Shared terrain programme has no configured native rows')
    marker=' ldrh r5,[r7,#10]\n adds r6,r7,#0\n adds r6,#12\n'
    if marker not in source:raise ValueError('No captured hit-profile writer for shared terrain')
    source=source.replace(marker,' bl shared_terrain_bind\n'+marker)
    for name in ('source_capture_release','source_capture_actual_finalizer'):
        source=re.sub('('+name+r':\n push [^\n]+\n)',r'\1 bl shared_terrain_retire\n',source)
    asm=ASM.replace('@NATURAL@',NATURAL).replace('@MARK_CELL@',MARK_CELL).replace('@GRENADE_CONTEXT@',GRENADE_CONTEXT)+FIRE_FILTER
    scene=any(p.get('owner_scope')=='scene_players' for p in programs)
    if scene or any(p['family'] in ('trap_counter','anti_sword_counter','bomblyzer') for p in programs):
        # Keep all old images byte-identical. Only this opt-in path admits a
        # secondary typed PLAYER, and only for an immutable trap counter row.
        before=''' ldr r1,[r5,#4]
 ldr r3,=0x021c18ac
 cmp r1,r3
 bne shared_bind_next
'''
        assert asm.count(before)==1
        asm=asm.replace(before,''' ldr r0,[r5,#4]
 bl shared_terrain_owner_allowed
 cmp r0,#0
 beq shared_bind_next
 ldr r0,[r5]
''',1)
        before=''' ldr r0,[r5,#4]
 ldr r1,=0x021c18ac
 cmp r0,r1
 bne shared_dispatch_next
'''
        assert asm.count(before)==1
        asm=asm.replace(before,''' ldr r0,[r5,#4]
 bl shared_terrain_owner_allowed
 cmp r0,#0
 beq shared_dispatch_next
''',1)
        asm+='''
.thumb_func
shared_terrain_owner_allowed:
 push {r2-r4,lr}
 adds r4,r0,#0
 ldr r1,=0x021c18ac
 cmp r4,r1
 beq shared_terrain_owner_yes
 cmp r4,#0
 beq shared_terrain_owner_no
 ldr r1,=0x0218f7a8
 ldr r1,[r1]
 cmp r4,r1
 bne shared_terrain_owner_no
 ldr r0,[r4]
 ldr r1,=0x0217d234
 cmp r0,r1
 bne shared_terrain_owner_no
 ldr r0,[r5,#12]
 bl trap_counter_row_member
 pop {r2-r4,pc}
shared_terrain_owner_yes:
 movs r0,#1
 pop {r2-r4,pc}
shared_terrain_owner_no:
 movs r0,#0
 pop {r2-r4,pc}
.align 2
.ltorg
'''
        if scene:
            old_start=asm.index('.thumb_func\nshared_terrain_owner_allowed:')
            asm=asm[:old_start]+SCENE_OWNER
        if not scene and any(p['family']=='bomblyzer' for p in programs):
            both=any(p['family'] in ('trap_counter','anti_sword_counter') for p in programs)
            replacement=(' bl trap_counter_row_member\n cmp r0,#0\n bne shared_terrain_owner_yes\n ldr r0,[r5,#12]\n' if both else '')+' bl bomblyzer_row_member\n'
            assert asm.count(' bl trap_counter_row_member\n')==1
            asm=asm.replace(' bl trap_counter_row_member\n',replacement,1)
    inverse={'beq':'bne','bne':'beq','bhi':'bls','bhs':'blo','blo':'bhs','bpl':'bmi','bmi':'bpl'}
    lines=[];serial=0
    for line in asm.splitlines():
        parts=line.split()
        if len(parts)==2 and parts[0] in inverse:
            label=f'shared_branch_{serial}';serial+=1
            lines.extend([' '+inverse[parts[0]]+' '+label,' b '+parts[1],label+':'])
        else:lines.append(line)
    source+='\n'.join(lines)+'\n.align 2\nshared_terrain_config:\n'
    source+=''.join(f'.word {label}\n.hword {kind},{mask}\n' for label,kind,mask in rows)+'.word 0\n.hword 0,0\n'
    for address in (0x21356ba,0x21356ce):hooks.append(dict(address=address,original=0x2135a08,symbol='shared_terrain_dispatch'))
    address=0x2135a2a;target=0x1ffc4d8;delta=target-((address+4)&~3)
    word=(0xf000|((delta>>12)&0x7ff))|((0xe800|((delta>>1)&0x7ff))<<16)
    hooks.append(dict(address=address,original=word,symbol='shared_terrain_clear',encoding='thumb_inline'))
    return source,hooks

FIRE_FILTER = r'''.thumb_func
shared_terrain_clear:
 push {r0-r7,lr}
 sub sp,#44
 adds r0,r4,#0
 bl shared_terrain_lookup
 cmp r0,#0
 beq shared_clear_native
 ldrh r2,[r0,#4]
 cmp r2,#2
 bne shared_clear_native
 ldr r1,[r1,#12]
 cmp r1,#0
 bpl shared_clear_native
 str r1,[sp,#12]
 ldr r4,[sp,#60]
 movs r0,#0x34
 ldrb r0,[r4,r0]
 ldr r1,[sp,#48]
 cmp r0,r1
 bne shared_clear_native
 ldr r5,[sp,#44]
 movs r6,#15
shared_clear_preflight:
 ldrb r0,[r5,#19]
 cmp r0,#19
 bhi shared_clear_native
 adds r5,#24
 subs r6,#1
 bne shared_clear_preflight
 movs r0,#0
 str r0,[sp,#16]
 str r0,[sp,#20]
shared_clear_loop:
 ldr r0,[sp,#20]
 lsls r0,r0,#3
 ldr r5,=0x02188a28
 adds r5,r5,r0
 ldr r0,[r5,#4]
 ldr r1,[sp,#52]
 tst r0,r1
 beq shared_clear_skip
 ldr r0,[sp,#20]
 movs r1,#24
 muls r0,r1,r0
 ldr r6,[sp,#44]
 adds r6,r6,r0
 ldrb r1,[r6,#19]
 movs r2,#0
shared_clear_member_loop:
 cmp r2,r1
 bhs shared_clear_skip
 ldrb r0,[r6,r2]
 ldr r3,[sp,#48]
 cmp r0,r3
 beq shared_clear_member
 adds r2,#1
 b shared_clear_member_loop
shared_clear_member:
 ldr r0,[sp,#20]
 movs r1,#1
 lsls r1,r1,r0
 ldr r0,[sp,#12]
 tst r0,r1
 bne shared_clear_skip
 ldr r0,=0x02188a08
 ldr r1,[sp,#56]
 adds r2,r5,#0
 movs r3,#0
 ldr r7,=0x02137c59
 blx r7
 ldr r0,[sp,#16]
 adds r0,#1
 str r0,[sp,#16]
shared_clear_skip:
 ldr r0,[sp,#20]
 adds r0,#1
 str r0,[sp,#20]
 cmp r0,#15
 blo shared_clear_loop
 ldr r0,[sp,#16]
 b shared_clear_return
shared_clear_zero:
 movs r0,#0
 b shared_clear_return
shared_clear_native:
 ldr r0,[sp,#44]
 ldr r1,[sp,#48]
 ldr r2,[sp,#52]
 ldr r3,[sp,#56]
 ldr r6,=0x01ffc4d8
 blx r6
shared_clear_return:
 str r0,[sp,#44]
 add sp,#44
 pop {r0-r7,pc}
.align 2
.ltorg
'''


SCENE_OWNER=r''' .thumb_func
shared_terrain_owner_allowed:
 push {r1-r4,lr}
 adds r4,r0,#0
 bl scene_source_owner_valid
 cmp r0,#1
 bne shared_scene_owner_no
 ldr r1,=0x0218f7a4
 ldr r1,[r1]
 cmp r4,r1
 beq shared_scene_owner_yes
 ldr r0,[r5,#12]
 ldr r1,=shared_terrain_config
shared_scene_owner_row:
 ldr r2,[r1]
 cmp r2,#0
 beq shared_scene_owner_no
 cmp r0,r2
 beq shared_scene_owner_yes
 adds r1,#8
 b shared_scene_owner_row
shared_scene_owner_yes:
 movs r0,#1
 pop {r1-r4,pc}
shared_scene_owner_no:
 movs r0,#0
 pop {r1-r4,pc}
.align 2
.ltorg
'''
