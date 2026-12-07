"""BA M13 code/data allocation through a reserved ARM9 overlay.

Reserve the top of main arena before heaps are created. Native FS loads the
new image; the old cave contains only its loader. No existing overlay or
heap is relocated. Gameplay acceptance is separate from a successful build.
"""
import hashlib
import json
from pathlib import Path
import re
import struct
import subprocess
import tempfile

from native_composite import M13_BA,CAVE,CAVE_SIZE,HOOK_SITE,NATIVE_HELPER,overlay8,thumb_bl
from native_per_hit import HOOK as HIT_HOOK,ORIGINAL as HIT_ORIGINAL,assembly as hit_assembly,parse_advanced,STATUS
from native_toolchain import llvm_tool
from native_position import RETURN_HOOK,RETURN_ORIGINAL,POSITION_POLICIES,assembly as position_assembly
from native_lifecycle import CANCEL_HOOK,CANCEL_ORIGINAL,CANCELLATION_POLICY,DEATH_HOOK,DEATH_ORIGINAL,DEATH_POLICY,assembly as lifecycle_assembly
from native_wide_hit import HOOK as WIDE_HOOK,ORIGINAL as WIDE_ORIGINAL,assembly as wide_assembly
from legacy.nds import NDS,align4,crc16_nintendo

ARENA_HI=0x023e0000
ARENA_HI_LITERAL=0x0208e9bc
FS_LOAD_OVERLAY=0x02094fac
OV8_CTOR_SLOT=0x0217c1dc
DEFAULT_RESERVE=0x4000


def compile_source(source,origin):
    with tempfile.TemporaryDirectory(prefix='sf3_module_') as folder:
        d=Path(folder);(d/'module.s').write_text(source,encoding='utf-8')
        commands=[['clang','--target=armv5te-none-eabi','-mthumb','-c',str(d/'module.s'),'-o',str(d/'module.o')],
                  ['ld.lld',f'-Ttext={hex(origin)}','-e','module_ctor','-nostdlib',str(d/'module.o'),'-o',str(d/'module.elf')],
                  ['llvm-objcopy','-O','binary','-j','.text',str(d/'module.elf'),str(d/'module.bin')]]
        for cmd in commands:
            cmd[0]=llvm_tool(cmd[0]);subprocess.run(cmd,check=True,capture_output=True,text=True)
        nm=subprocess.run([llvm_tool('llvm-nm'),'-n',str(d/'module.elf')],check=True,capture_output=True,text=True).stdout
        symbols={parts[2]:int(parts[0],16)&~1 for line in nm.splitlines()
                 if len(parts:=line.split())==3 and re.fullmatch('[0-9a-fA-F]+',parts[0])}
        return (d/'module.bin').read_bytes(),symbols


def module_source(card_id,hits,stage2_damage,position_policy='native',stage2_hit=None):
    source=Path(__file__).resolve().parents[1]/'experimental_source/M23C01L/consumed_slot_l09_experimental.s'
    scheduler=source.read_text(encoding='utf-8')
    for name in ['_start','done','reset','pending','copy_descriptor','wide_action','phase_flag']:
        scheduler=re.sub(r'\b'+name+r'\b','scheduler_'+name,scheduler)
    # Keep the existing guarded scheduler algorithm; bind its descriptor to
    # the requested damage instead of silently keeping its historical91.
    old='.byte 0,26,0,4,4,8,6,0,143,1,0,0,0,4,2,0,91,0,'
    if old not in scheduler:raise ValueError('Scheduler source descriptor signature changed')
    scheduler=scheduler.replace(old,f'.byte 0,26,0,4,4,8,6,0,143,1,0,0,0,4,2,0,{stage2_damage&255},{stage2_damage>>8},')
    hit=hit_assembly(card_id,hits)
    for name in ['_start','done','flags','hit_rows','effect_loop','effect_next']:
        hit=re.sub(r'\b'+name+r'\b','hit_'+name,hit)
    prefix='''.syntax unified
.cpu arm9e
.thumb
.section .text,"ax",%progbits
.global module_header,module_ctor,module_ctor_table
module_header:
.ascii "SF3M"
.word 1
module_init_count: .word 0
.word 0
.thumb_func
module_ctor:
 push {r3,lr}
 ldr r0,=module_init_count
 ldr r1,[r0]
 adds r1,#1
 str r1,[r0]
 pop {r3,pc}
.align 2
.ltorg
'''
    # Separate pools keep every Thumb literal in range as the module grows.
    return prefix+scheduler+'\n.ltorg\n'+hit+'\n.align 2\nmodule_ctor_table: .word 0\n'+(position_assembly() if position_policy=='keep_lockon_anchor' else '')+lifecycle_assembly()+(wide_assembly(card_id,stage2_hit) if stage2_hit is not None else '')


def loader_source(module_id,position_policy='native',wide=False):
    # On failure restore every original call site, so a missing image cannot
    # dispatch into uninitialized memory. Clean D-cache and invalidate I-cache.
    words=[(HOOK_SITE,struct.unpack('<I',thumb_bl(HOOK_SITE,NATIVE_HELPER))[0]),
           (HIT_HOOK,struct.unpack('<I',thumb_bl(HIT_HOOK,HIT_ORIGINAL))[0]),
           (CANCEL_HOOK,struct.unpack('<I',thumb_bl(CANCEL_HOOK,CANCEL_ORIGINAL))[0]),
           (DEATH_HOOK,struct.unpack('<I',thumb_bl(DEATH_HOOK,DEATH_ORIGINAL))[0])]
    if position_policy=='keep_lockon_anchor':words.append((RETURN_HOOK,struct.unpack('<I',thumb_bl(RETURN_HOOK,RETURN_ORIGINAL))[0]))
    if wide:words.append((WIDE_HOOK,struct.unpack('<I',thumb_bl(WIDE_HOOK,WIDE_ORIGINAL))[0]))
    restore=''
    for addr,value in words:
        restore+=f''' ldr r0,={addr}
 ldr r1,={value}
 str r1,[r0]
 movs r1,#4
 ldr r3,=0x0208E6A0
 blx r3
 ldr r0,={addr}
 movs r1,#4
 ldr r3,=0x0208E6DC
 blx r3
'''
    return f'''.syntax unified
.cpu arm9e
.thumb
.section .text,"ax",%progbits
.global module_ctor
.thumb_func
module_ctor:
 push {{r3-r7,lr}}
 movs r0,#0
 movs r1,#{module_id}
 ldr r3,={FS_LOAD_OVERLAY}
 blx r3
 cmp r0,#0
 bne ready
{restore}
ready:
 pop {{r3-r7,pc}}
.align 2
.ltorg
'''


def build_module(baseline,prepared,card_id,hits,stage2_damage=91,reserve=DEFAULT_RESERVE,position_policy='native',stage2_hit=None):
    if hashlib.sha256(baseline).hexdigest()!=M13_BA:
        raise ValueError('Reserved native module requires exact BA M13; RJ executable mapping is not verified')
    if position_policy not in POSITION_POLICIES:raise ValueError('Unsupported position_policy')
    if card_id!=399 or type(stage2_damage) is not int or not 1<=stage2_damage<=1000:
        raise ValueError('Combined scheduler currently supports card399 and stage2 damage1..1000')
    parse_advanced({'status':STATUS,'multi_hit':{'hit_policy':'actual_collision_only','hits':hits}})
    if stage2_hit is not None:
        from native_per_hit import validate_hit
        validate_hit(stage2_hit)
    if type(reserve) is not int or reserve%0x1000 or not 0x1000<=reserve<=0x10000:
        raise ValueError('Module reservation must be4K-aligned,4K..64K')
    origin=ARENA_HI-reserve
    b,size,o=overlay8(prepared);pos=lambda addr:o+addr-b
    arm9_off,_,arm9_base,_=struct.unpack_from('<4I',prepared,0x20)
    arena_pos=arm9_off+ARENA_HI_LITERAL-arm9_base
    if struct.unpack_from('<I',prepared,arena_pos)[0]!=ARENA_HI:
        raise ValueError('Native main-arena high-bound signature changed')
    for addr,target in [(HOOK_SITE,NATIVE_HELPER),(HIT_HOOK,HIT_ORIGINAL),(CANCEL_HOOK,CANCEL_ORIGINAL),(DEATH_HOOK,DEATH_ORIGINAL)]:
        if prepared[pos(addr):pos(addr)+4]!=thumb_bl(addr,target):raise ValueError('Original hook signature changed')
    if position_policy=='keep_lockon_anchor' and prepared[pos(RETURN_HOOK):pos(RETURN_HOOK)+4]!=thumb_bl(RETURN_HOOK,RETURN_ORIGINAL):
        raise ValueError('Native return hook signature changed')
    if stage2_hit is not None and prepared[pos(WIDE_HOOK):pos(WIDE_HOOK)+4]!=thumb_bl(WIDE_HOOK,WIDE_ORIGINAL):
        raise ValueError('Native Wide source hook signature changed')
    if prepared[pos(CAVE):pos(CAVE)+CAVE_SIZE]!=bytes(CAVE_SIZE):raise ValueError('Loader cave occupied')
    if prepared[pos(OV8_CTOR_SLOT):pos(OV8_CTOR_SLOT)+4]!=bytes(4):raise ValueError('Overlay8 constructor slot is not the guarded null entry')
    ovt_off,ovt_size=struct.unpack_from('<II',prepared,0x50)
    if ovt_size%32:raise ValueError('Overlay table size is invalid')
    module_id=ovt_size//32
    if module_id!=158:raise ValueError('Unexpected baseline overlay ID allocation')
    rows=[struct.unpack_from('<8I',prepared,p) for p in range(ovt_off,ovt_off+ovt_size,32)]
    for row in rows:
        lo,hi=row[1],row[1]+row[2]+row[3]
        if lo<ARENA_HI and hi>origin:raise ValueError('Reserved module overlaps an existing overlay')
    source=module_source(card_id,hits,stage2_damage,position_policy,stage2_hit)
    payload,symbols=compile_source(source,origin)
    if len(payload)>reserve:raise ValueError('Module code/data exceed reserved arena space')
    payload=bytearray(payload)
    struct.pack_into('<I',payload,symbols['module_ctor_table']-origin,symbols['module_ctor']|1)
    payload=bytes(payload)
    loader,_=compile_source(loader_source(module_id,position_policy,stage2_hit is not None),CAVE)
    if len(loader)>CAVE_SIZE:raise ValueError('Module loader exceeds its guarded cave')
    staged=bytearray(prepared)
    staged[pos(CAVE):pos(CAVE)+len(loader)]=loader
    staged[pos(OV8_CTOR_SLOT):pos(OV8_CTOR_SLOT)+4]=struct.pack('<I',CAVE|1)
    staged[pos(HOOK_SITE):pos(HOOK_SITE)+4]=thumb_bl(HOOK_SITE,symbols['scheduler__start'])
    staged[pos(HIT_HOOK):pos(HIT_HOOK)+4]=thumb_bl(HIT_HOOK,symbols['hit__start'])
    staged[pos(CANCEL_HOOK):pos(CANCEL_HOOK)+4]=thumb_bl(CANCEL_HOOK,symbols['lifecycle_cancel_wrapper'])
    staged[pos(DEATH_HOOK):pos(DEATH_HOOK)+4]=thumb_bl(DEATH_HOOK,symbols['lifecycle_death_wrapper'])
    if position_policy=='keep_lockon_anchor':staged[pos(RETURN_HOOK):pos(RETURN_HOOK)+4]=thumb_bl(RETURN_HOOK,symbols['position_return_wrapper'])
    if stage2_hit is not None:staged[pos(WIDE_HOOK):pos(WIDE_HOOK)+4]=thumb_bl(WIDE_HOOK,symbols['wide_hit__start'])
    struct.pack_into('<I',staged,arena_pos,origin)
    embedded={'schema':'sf3-native-module-v1','mode':'m23c01l_allocated','module_id':module_id,
        'ram_address':origin,'reserve_bytes':reserve,'payload_bytes':len(payload),
        'payload_sha256':hashlib.sha256(payload).hexdigest(),
        'loader_sha256':hashlib.sha256(loader).hexdigest(),'loader_bytes':len(loader),
        'symbols':symbols,'stage2_damage':stage2_damage,'card_id':card_id,
        'cancellation_policy':CANCELLATION_POLICY,'death_policy':DEATH_POLICY}
    if position_policy!='native':embedded['position_policy']=position_policy
    if stage2_hit is not None:embedded['stage2_hit']=stage2_hit
    final,module_fid=append_reserved_image(prepared,staged,payload,embedded,symbols,module_id,origin)
    return final,{'status':'EXPERIMENTAL_RESERVED_OVERLAY_COMBINED_BACKEND','native_gameplay_accepted':False,
        'module_id':module_id,'file_id':module_fid,'ram_address':hex(origin),'reserve_bytes':reserve,
        'payload_bytes':len(payload),'payload_sha256':hashlib.sha256(payload).hexdigest(),
        'module_symbols':{k:hex(v) for k,v in symbols.items()},'loader_bytes':len(loader),
        'arena_hi_patch':{'address':hex(ARENA_HI_LITERAL),'before':hex(ARENA_HI),'after':hex(origin)},
        'allocation':'Top of native main arena reserved before heap initialization; new ARM9 overlay, code/data outside232-byte cave',
        'loader':'Native FS_LoadOverlay(ARM9,158) from guarded overlay8 constructor; restores original hooks on load failure',
        'stage2_damage':stage2_damage,'card_id':card_id,'source_sha256':hashlib.sha256(source.encode()).hexdigest(),
        'position_policy':position_policy,
        'cancellation_policy':CANCELLATION_POLICY,
        'death_policy':DEATH_POLICY,
        **({'stage2_hit':stage2_hit,'stage2_hit_family':'wide_wave'} if stage2_hit is not None else {}),
        'mode':'m23c01l_allocated',
        'limitations':['BA M13 only','Fixed native246->57 scheduler remains experimental',
            'Cold boot battle/cancellation/reset acceptance requires separate runtime evidence']}


def append_reserved_image(prepared,staged,payload,embedded,symbols,module_id,origin,*,ctor_count=1):
    """Shared ROM-FS allocation; hook selection and source semantics stay outside."""
    if type(ctor_count) is not int or not 1<=ctor_count<=3:raise ValueError('Native overlay supports1..3 module constructors')
    ovt_off,ovt_size=struct.unpack_from('<II',prepared,0x50)
    fs=NDS(bytes(staged));module_fid=len(fs.fat)
    built=bytearray(fs.build(mod_files={'mod/sf3_module.bin':payload,
        'mod/sf3_module.json':(json.dumps(embedded,sort_keys=True)+'\n').encode('utf-8')},append_to_mod=True))
    table=prepared[ovt_off:ovt_off+ovt_size]+struct.pack('<8I',module_id,origin,len(payload),0,
        symbols['module_ctor_table'],symbols['module_ctor_table']+4*ctor_count,module_fid,0)
    table_pos=(struct.unpack_from('<I',built,0x80)[0]+31)&~31
    end=table_pos+len(table)
    if end>len(built):raise ValueError('Overlay table extension exceeds ROM capacity')
    built[table_pos:end]=table
    struct.pack_into('<II',built,0x50,table_pos,len(table))
    struct.pack_into('<I',built,0x80,align4(end))
    struct.pack_into('<H',built,0x15e,crc16_nintendo(built[:0x15e]))
    final=bytes(built);parsed=NDS(final)
    assert parsed.get_file('mod/sf3_module.bin')==payload and parsed.files['mod/sf3_module.bin']==module_fid
    return final,module_fid


def inspect_module(raw):
    """Read-only consistency audit; successful disk checks are not gameplay proof."""
    fs=NDS(raw)
    if 'mod/sf3_module.bin' not in fs.files:return None
    meta=json.loads(fs.get_file('mod/sf3_module.json').decode('utf-8'))
    if meta.get('variant')=='RJ':
        from native_rj_module import inspect_module as inspect_rj
        return inspect_rj(raw,fs,meta)
    if meta.get('mode')=='m23_source_programs':
        from native_source_program import inspect_source_module
        return inspect_source_module(raw,fs,meta)
    if meta.get('mode')=='m23_utility_programs':
        from native_utility_program import inspect_module as inspect_utility_module
        return inspect_utility_module(raw,fs,meta)
    if meta.get('mode')=='m23_authored_action_programs':
        from native_authored_action import inspect_module as inspect_authored_module
        return inspect_authored_module(raw,fs,meta)
    if meta.get('mode')=='m23_selected_modifier_programs':
        from native_selected_modifier import inspect_module as inspect_selected_module
        return inspect_selected_module(raw,fs,meta)
    if meta.get('mode')=='m23_selected_modifier_composite':
        from native_selected_composite import inspect_module as inspect_selected_composite
        return inspect_selected_composite(raw,fs,meta)
    if meta.get('mode')=='m23_native_module_bundle':
        from native_module_bundle import inspect_module as inspect_bundle
        return inspect_bundle(raw,fs,meta)
    payload=fs.get_file('mod/sf3_module.bin');origin=meta['ram_address'];symbols=meta['symbols']
    b,size,o=overlay8(raw);pos=lambda addr:o+addr-b
    assert payload[:8]==b'SF3M\x01\x00\x00\x00'
    assert len(payload)==meta['payload_bytes'] and hashlib.sha256(payload).hexdigest()==meta['payload_sha256']
    arm9,_,base,_=struct.unpack_from('<4I',raw,0x20)
    assert struct.unpack_from('<I',raw,arm9+ARENA_HI_LITERAL-base)[0]==origin==ARENA_HI-meta['reserve_bytes']
    assert raw[pos(HOOK_SITE):pos(HOOK_SITE)+4]==thumb_bl(HOOK_SITE,symbols['scheduler__start'])
    assert raw[pos(HIT_HOOK):pos(HIT_HOOK)+4]==thumb_bl(HIT_HOOK,symbols['hit__start'])
    if meta.get('cancellation_policy')==CANCELLATION_POLICY:
        assert raw[pos(CANCEL_HOOK):pos(CANCEL_HOOK)+4]==thumb_bl(CANCEL_HOOK,symbols['lifecycle_cancel_wrapper'])
    if meta.get('death_policy')==DEATH_POLICY:
        assert raw[pos(DEATH_HOOK):pos(DEATH_HOOK)+4]==thumb_bl(DEATH_HOOK,symbols['lifecycle_death_wrapper'])
    if 'stage2_hit' in meta:
        assert raw[pos(WIDE_HOOK):pos(WIDE_HOOK)+4]==thumb_bl(WIDE_HOOK,symbols['wide_hit__start'])
    if meta.get('position_policy')=='keep_lockon_anchor':
        assert raw[pos(RETURN_HOOK):pos(RETURN_HOOK)+4]==thumb_bl(RETURN_HOOK,symbols['position_return_wrapper'])
    assert struct.unpack_from('<I',raw,pos(OV8_CTOR_SLOT))[0]==CAVE|1
    loader=raw[pos(CAVE):pos(CAVE)+meta['loader_bytes']]
    assert hashlib.sha256(loader).hexdigest()==meta['loader_sha256']
    table,length=struct.unpack_from('<II',raw,0x50)
    assert (meta['module_id']+1)*32<=length
    row=struct.unpack_from('<8I',raw,table+meta['module_id']*32)
    assert row==(meta['module_id'],origin,len(payload),0,symbols['module_ctor_table'],
                 symbols['module_ctor_table']+4,fs.files['mod/sf3_module.bin'],0)
    return meta
