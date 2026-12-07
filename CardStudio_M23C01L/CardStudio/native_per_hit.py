"""Experimental executable per-projectile overrides for BA M13 Vulcan.

Nine ordinal projectile rows inherit native context by default. Stand-alone
mode owns the old cave; allocated combined mode uses native_module instead.
It is not the allocator or general new-action architecture required later.
The actor+8 comparison against PLAYER gates native list adjacency at setup;
it does not establish an immutable source owner or general provenance.
"""
from pathlib import Path
import hashlib
import struct
import subprocess
import tempfile
from native_composite import M13_BA,CAVE,CAVE_SIZE,overlay8,thumb_bl
from native_toolchain import llvm_tool

STATUS='EXPERIMENTAL_NATIVE_VULCAN_PER_HIT'
HOOK=0x0216f52c
ORIGINAL=0x02138ea0
GUARD_REMOVAL_FIELDS={'remove_flinch_guard':0x400,'remove_paralysis_guard':0x20000,
                      'remove_freeze_guard':0x40000,'remove_bubble_guard':0x400000,
                      'remove_blind_confuse_guards':0x180000,
                      'remove_gravity_knockback_guards':0xa00000}
FLAG_FIELDS={'iframe_grant':0x100,'pierce_invulnerability':0x8,'flinch':0x1,
             **GUARD_REMOVAL_FIELDS,'sword':0x200,'wind':0x2,'break':0x10}
GUARD_REMOVAL_SEMANTICS='Per-hit native source flags remove the named consumer guards before status requests from the same hit. Blind/confuse and gravity/knockback are coupled native groups. Missing/null inherits; false clears only source removal flags, without adding target protection. This does not establish all equipped ability identities, permanent equipment removal, or true Invincible bypass.'
FLINCH_SEMANTICS='Native source bit0 reaction request, independent of iframe grant and paralysis. Null inherits; false clears only the source bit. Target guards/primary status may suppress the short reaction; the native guarded fallback can clear freeze/bubble. No knockback or guaranteed interruption.'
KNOCKBACK_SEMANTICS='Native signed slot7 distance request in cells,-4..4; positive pushes and negative pulls relative to native facing. Not a duration. Null inherits;0 clears only this source request. Immunity, occupied cells, board edges and target context remain native. Does not stop an active target displacement or guarantee the requested distance.'
# Native request-vector slots; HP Bug uses a level, knockback a cell count.
EFFECT_FIELDS={'paralysis':(0,'duration_ticks',3600),'blind':(1,'duration_ticks',3600),
               'confuse':(2,'duration_ticks',3600),'freeze':(3,'duration_ticks',3600),
               'bubble':(4,'duration_ticks',3600),'gravity':(5,'duration_ticks',3600),
               'hp_bug':(6,'level',9),'knockback':(7,'distance_cells',4)}


def effect_minimum(name):
    return -4 if name=='knockback' else 0


def effect_value_valid(name,value):
    return type(value) is int and effect_minimum(name)<=value<=EFFECT_FIELDS[name][2]


def decode_effect_request(name,raw):
    """Decode the native u16 storage, retaining signed displacement requests."""
    value=raw-0x10000 if name=='knockback' and raw&0x8000 else raw
    return value if effect_value_valid(name,value) else None


def effect_rows(hit):
    mask=0;values=[0]*8
    if hit.get('elements') is not None:
        from hit_elements import element_row_bits
        mask|=element_row_bits(hit['elements'])
    for name,setting in (hit.get('effects') or {}).items():
        slot,key,_=EFFECT_FIELDS[name]
        if setting is not None and setting[key] is not None:
            mask|=1<<slot;values[slot]=setting[key]
    return mask,values


def has_effect_overrides(hits):
    return any(effect_rows(h)[0] for h in hits)


def parse_advanced(value):
    if not isinstance(value,dict) or value.get('status')!=STATUS:
        return None
    if set(value)!={'status','multi_hit'}:
        raise ValueError('Native per-hit: require status and multi_hit only')
    spec=value['multi_hit']
    if not isinstance(spec,dict) or set(spec)!={'hit_policy','hits'} or spec['hit_policy']!='actual_collision_only':
        raise ValueError('Native per-hit: require actual_collision_only policy and hits')
    hits=spec['hits']
    if not isinstance(hits,list) or len(hits)!=9:
        raise ValueError('Vulcan native backend requires exactly nine projectile rows')
    for h in hits:validate_hit(h)
    return hits


def validate_hit(h, *, allow_terrain=False):
    """Validate one source-row override, shared by verified family adapters."""
    if not isinstance(h,dict) or set(h)-{'power','effects','elements',*FLAG_FIELDS, *({'terrain'} if allow_terrain else set())}:
        raise ValueError('Native per-hit supports power,elements,Sword/Wind/Break,protection/flinch/guard-removal booleans and effects only')
    if allow_terrain and h.get('terrain') is not None:
        from native_terrain_source import validate
        validate(h['terrain'])
    if h.get('power') is not None and (type(h['power']) is not int or not 0<=h['power']<=1000):
        raise ValueError('Per-hit power must be null/inherit or integer0..1000')
    for key in FLAG_FIELDS:
        if h.get(key) is not None and type(h[key]) is not bool:
            raise ValueError(key+' must be null/inherit or boolean')
    if h.get('elements') is not None:
        from hit_elements import element_mask
        element_mask(h['elements'])
    effects=h.get('effects')
    if effects is not None:
        if not isinstance(effects,dict) or set(effects)-set(EFFECT_FIELDS):
            raise ValueError('Unsupported effects; flinch is a top-level boolean request; arbitrary effects are not mapped')
        for name,setting in effects.items():
            if setting is None:continue
            _,field,limit=EFFECT_FIELDS[name]
            if not isinstance(setting,dict) or set(setting)!={field}:
                raise ValueError(name+' requires '+field+' only')
            value=setting[field]
            if value is not None and not effect_value_valid(name,value):
                raise ValueError(name+'.'+field+f' must be null/inherit or integer{effect_minimum(name)}..{limit}')
    return h


def project_spec(project):
    specs=[]
    for key,entry in project.get('cards',{}).items():
        if not isinstance(entry,dict):raise ValueError('Card entry must be an object')
        hits=parse_advanced(entry.get('advanced'))
        if hits is not None:
            if entry.get('effect_donor')!=246:
                raise ValueError('Native per-hit requires the full native246 donor profile')
            specs.append((int(key),hits))
    if len(specs)>1:raise ValueError('This experimental cave backend supports one configured card per ROM')
    if specs and project.get('native_composite',{}).get('mode')=='m23c01l_allocated' and specs[0][0]!=399:
        raise ValueError('Allocated combined scheduler and per-hit program must target the same card399')
    if specs and project.get('native_composite') and project['native_composite'].get('mode')!='m23c01l_allocated':
        raise ValueError('Native per-hit and the two-phase scheduler both own the same cave; separate allocator is not implemented')
    if specs and has_effect_overrides(specs[0][1]) and project.get('native_composite',{}).get('mode')!='m23c01l_allocated':
        raise ValueError('Per-hit effects require allocated_experimental; the standalone cave cannot fit the expanded request table')
    return specs[0] if specs else None


def assembly(card_id,hits):
    extended=has_effect_overrides(hits)
    rows=[]
    for h in hits:
        mask=sum(bit for name,bit in FLAG_FIELDS.items() if h.get(name) is not None)
        value=sum(bit for name,bit in FLAG_FIELDS.items() if h.get(name) is True)
        effect_mask,effect_values=effect_rows(h)
        row=f'.word {mask}, {value}\n.hword {65535 if h.get("power") is None else h["power"]}, {effect_mask}'
        if extended:row+='\n.hword '+', '.join(map(str,effect_values))
        rows.append(row)
    effects_code=''' ldrh r5,[r7,#10]
 adds r6,r7,#0
 adds r6,#12
 adds r4,#16
 movs r2,#8
effect_loop:
 lsrs r5,r5,#1
 bcc effect_next
 ldrh r0,[r6]
 strh r0,[r4]
effect_next:
 adds r4,#2
 adds r6,#2
 subs r2,#1
 bne effect_loop
''' if extended else ''
    source=f'''.syntax unified
.cpu arm9e
.thumb
.section .text,"ax",%progbits
.global _start
.thumb_func
_start:
 push {{r3-r7,lr}}
 adds r4,r0,#0
 ldr r3,=0x02138EA1
 blx r3
 ldr r0,[r4,#8]
 ldr r1,=0x021C18AC
 cmp r0,r1
 bne done
 ldr r0,=0x0221D7A8
 ldrh r0,[r0,#8]
 ldr r1,={card_id}
 cmp r0,r1
 bne done
 ldr r0,=0x021C18AC
 ldrh r0,[r0,#0x26]
 cmp r0,#8
 bhi done
 movs r1,#{28 if extended else 12}
 muls r0,r1,r0
 adr r1,hit_rows
 adds r7,r1,r0
 movs r0,#0x43
 lsls r0,r0,#2
 ldr r4,[r4,r0]
 cmp r4,#0
 beq done
 ldrh r0,[r7,#8]
 ldr r1,=65535
 cmp r0,r1
 beq flags
 strh r0,[r4,#4]
flags:
 ldr r0,[r4,#8]
 ldr r1,[r7]
 bics r0,r1
 ldr r1,[r7,#4]
 orrs r0,r1
 str r0,[r4,#8]
{effects_code}
done:
 pop {{r3-r7,pc}}
.align 2
.ltorg
.align 2
hit_rows:
{chr(10).join(rows)}
'''
    if any(h.get('elements') is not None for h in hits):
        from hit_elements import patch_source_assembly
        source=patch_source_assembly(source)
    return source


def apply_native_per_hit(baseline,prepared,card_id,hits):
    if has_effect_overrides(hits):
        raise ValueError('Per-hit effects require the allocated module, not the standalone cave')
    if hashlib.sha256(baseline).hexdigest()!=M13_BA:
        raise ValueError('Executable per-hit overrides currently require exact BA M13; no RJ addresses inferred')
    source=assembly(card_id,hits)
    b,size,o=overlay8(prepared)
    pos=lambda addr:o+addr-b
    if prepared[pos(HOOK):pos(HOOK)+4]!=thumb_bl(HOOK,ORIGINAL):
        raise ValueError('Native Vulcan hit-setup hook signature changed')
    if prepared[pos(CAVE):pos(CAVE)+CAVE_SIZE]!=bytes(CAVE_SIZE):
        raise ValueError('Native per-hit cave is occupied')
    with tempfile.TemporaryDirectory(prefix='sf3_per_hit_') as directory:
        d=Path(directory);(d/'hit.s').write_text(source,encoding='utf-8')
        commands=[['clang','--target=armv5te-none-eabi','-mthumb','-c',str(d/'hit.s'),'-o',str(d/'hit.o')],
            ['ld.lld',f'-Ttext={hex(CAVE)}','-e','_start','-nostdlib',str(d/'hit.o'),'-o',str(d/'hit.elf')],
            ['llvm-objcopy','-O','binary','-j','.text',str(d/'hit.elf'),str(d/'hit.bin')]]
        for cmd in commands:
            cmd[0]=llvm_tool(cmd[0]);subprocess.run(cmd,check=True,capture_output=True,text=True)
        payload=(d/'hit.bin').read_bytes()
    if not 0<len(payload)<=CAVE_SIZE:raise ValueError('Per-hit payload exceeds the guarded cave')
    out=bytearray(prepared)
    out[pos(HOOK):pos(HOOK)+4]=thumb_bl(HOOK,CAVE)
    out[pos(CAVE):pos(CAVE)+len(payload)]=payload
    return bytes(out),{'status':STATUS,'native_gameplay_accepted':False,
        'card_id':card_id,'projectile_count':9,'hook_address':hex(HOOK),'code_address':hex(CAVE),
        'payload_size':len(payload),'payload_sha256':hashlib.sha256(payload).hexdigest(),
        'assembly_sha256':hashlib.sha256(source.encode('utf-8')).hexdigest(),
        'supported_fields':['power','elements',*FLAG_FIELDS],
        'flinch_semantics':FLINCH_SEMANTICS,
        'guard_removal_flags':{name:hex(mask) for name,mask in GUARD_REMOVAL_FIELDS.items()},
        'guard_removal_semantics':GUARD_REMOVAL_SEMANTICS,
        'inheritance':'Native full hit setup and context first, then only explicitly configured fields are changed',
        'pierce_side_effect':'Native bypass path clears an existing target timer; not a promise to preserve that timer',
        'limits':['BA Vulcan projectile ordinal0..8 only','Cannot combine with current scheduler',
                  'Unmapped status/timing fields rejected','Cold boot/cancel/reset not accepted']}
