"""Native Mega Crusher/Mirror action parameter capture for typed scene owners."""
import re
from native_scene_source import HELPER

KINDS={'mega_crusher':(124,80,0x21546c2,0x2172884,0x2182590,0x28),
       'doppel_mirror':(205,84,0x2154718,0x21757f4,0x2182ca8,0)}

def native(p):return (p.get('donor_id'),p.get('action_type')) in ((124,80),(205,84))

def render(programs):
    selected=[p for p in programs if native(p)]
    if not selected:return ''
    text=''
    for kind,(donor,action,site,ctor,vt,parent_delta) in KINDS.items():
        rows=[p for p in selected if p['donor_id']==donor]
        if not rows:continue
        prefix='native_field_'+kind
        text+=f'''.global {prefix}
.thumb_func
{prefix}:
 push {{r0-r7,lr}}
 sub sp,#4
 ldr r0,[sp,#36]
 ldr r1,={site+5}
.global {prefix}_caller_ready
{prefix}_caller_ready:
 nop
 cmp r0,r1
 bne {prefix}_fallback
 ldr r4,[sp,#4]
 ldr r0,[r4]
 ldr r1,={vt}
 cmp r0,r1
 bne {prefix}_fallback
 ldr r5,[sp,#24]
 subs r5,#{parent_delta}
 adds r0,r5,#0
 bl native_field_owner_valid
 cmp r0,#1
 bne {prefix}_fallback
 adds r0,r5,#0
 adds r0,#0x28
 ldrb r0,[r0]
 ldr r1,[sp,#8]
 cmp r0,r1
 bne {prefix}_fallback
 ldr r6,[sp,#12]
 add r0,sp,#48
 cmp r6,r0
 bne {prefix}_fallback
 ldr r0,=0x134
 ldr r2,[r5,r0]
 ldr r0,=0x02000000
 cmp r2,r0
 blo {prefix}_fallback
 ldr r0,=0x02400000-44
 cmp r2,r0
 bhi {prefix}_fallback
 ldrb r0,[r2,#1]
 cmp r0,#{action}
 bne {prefix}_fallback
 ldrh r3,[r2,#8]
.global {prefix}_id_ready
{prefix}_id_ready:
 nop
'''
        for n,p in enumerate(rows):
            op=p['operations'][0];cfg=f'{prefix}_cfg{n}'
            text+=f''' ldr r0,={p['card_id']}
 cmp r3,r0
 bne {prefix}_next{n}
 ldr r7,={cfg}
 movs r0,#0x54
 ldrsb r0,[r5,r0]
 ldr r1,={op['column_offset']&0xffffffff}
 adds r0,r0,r1
 cmp r0,#0
 blt {prefix}_skip
 cmp r0,#2
 bgt {prefix}_skip
 strb r0,[r6]
 movs r0,#0x2e
 ldrsb r0,[r5,r0]
 ldr r1,={op['forward_tiles']&0xffffffff}
 muls r0,r1,r0
 movs r1,#0x55
 ldrsb r1,[r5,r1]
 adds r0,r1,r0
 cmp r0,#0
 blt {prefix}_skip
 cmp r0,#4
 bgt {prefix}_skip
 strb r0,[r6,#1]
 b {prefix}_matched
{prefix}_next{n}:
 b {prefix}_pool{n}
.align 2
.ltorg
{cfg}: .word {op.get('hp',0)},{op.get('duration_ticks',0)},{op.get('dot_damage',0)},{4 if 'dot_damage' in op else 0}
{prefix}_pool{n}:
'''
        text+=f''' b {prefix}_fallback
{prefix}_matched:
 ldr r0,={ctor|1}
 mov r12,r0
 ldr r0,[sp,#4]
 ldr r1,[sp,#8]
 ldr r2,[sp,#12]
 ldr r3,[sp,#16]
 blx r12
 str r0,[sp,#4]
 str r1,[sp,#8]
 str r2,[sp,#12]
 str r3,[sp,#16]
'''
        from native_field_objects import parameter_kinds
        if parameter_kinds(programs):text+=f'''
 ldr r2,[r7]
 ldr r3,[r7,#4]
 cmp r2,#0
 bne {prefix}_register
 cmp r3,#0
 beq {prefix}_dot
{prefix}_register:
 adds r0,r4,#0
 ldr r1,={vt}
 bl field_object_register
'''
        text+=f'''
{prefix}_dot:
'''
        if kind=='doppel_mirror' and any('dot_damage' in p['operations'][0] for p in rows):
            text+=f''' ldr r0,[r7,#12]
 cmp r0,#0
 beq {prefix}_ready
 adds r0,r4,#0
 ldr r1,[r7,#8]
 bl mirror_dot_register
'''
        text+=f'''.global {prefix}_ready
{prefix}_ready:
 nop
 add sp,#4
 pop {{r0-r7,pc}}
{prefix}_skip:
 adds r0,r4,#0
 ldr r3,=0x0213826d
 blx r3
 movs r0,#0
 str r0,[sp,#4]
.global {prefix}_skipped
{prefix}_skipped:
 nop
 add sp,#4
 pop {{r0-r7,pc}}
{prefix}_fallback:
 ldr r3,[sp,#36]
 mov lr,r3
 ldr r3,={ctor|1}
 str r3,[sp,#36]
 add sp,#4
 pop {{r0-r7,pc}}
.align 2
.ltorg
'''
        # Choice tables can exceed a Thumb conditional branch's small range.
        inverse={'bne':'beq','blo':'bhs','bhi':'bls','blt':'bge','bgt':'ble'};counter=[0]
        def relax(m):
            counter[0]+=1;label=f'{prefix}_near{counter[0]}'
            return f' {inverse[m[1]]} {label}\n b {m[2]}\n{label}:\n'
        text=re.sub(r'^ (bne|blo|bhi|blt|bgt) ('+prefix+r'_(?:fallback|skip))\n',relax,text,flags=re.M)
    return text+HELPER.replace('scene_source_owner','native_field_owner')


def hooks(programs):
    result=[]
    for kind,(donor,action,site,ctor,vt,parent_delta) in KINDS.items():
        if any(native(p) and p['donor_id']==donor for p in programs):result.append(dict(address=site,original=ctor,symbol='native_field_'+kind))
    return result
