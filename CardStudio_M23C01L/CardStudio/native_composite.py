"""M23C-01G/H guarded native action hook, source distribution (ROM not bundled).

For Black Ace JP Rev01 M13 only; ID399 Vulcan Seed -> Wide Wave.
G only has prepared native replay evidence; normal cold-boot two-phase gameplay is not accepted. H re-arm is not accepted.
This module plugs into editor_core.patch_rom so managed_rom backup/manifest
continue to apply. Unknown revisions and mismatched original instructions fail.
"""
from __future__ import annotations
from pathlib import Path
import hashlib,struct

M13_BA='e9864e4c90646afb5a94678d275494c5c127cc43a2e35374bde8b2642281b11c'
WIDE_ACTION=bytes.fromhex('001a0004040806008f010000000402005b000000010100000000000000000000000000000000000000000000')
HOOK_SITE=0x0213B8F8
NATIVE_HELPER=0x0213B9DC
CAVE=0x0217CFE0
CAVE_SIZE=0xE8
LEGACY_MODES=('m23c01g_single_cast','m23c01h_rearm','m23c01k_instrumented','m23c01k2_latched')
ALLOCATED_MODE='m23c01l_allocated'
MODES=LEGACY_MODES+(ALLOCATED_MODE,)


def validate_config(config):
    if not isinstance(config,dict) or not {'mode','stage2_damage'}<=set(config) or set(config)-{'mode','stage2_damage','position_policy','stage2_hit'}:
        raise ValueError('native_composite phải chứa đúng mode và stage2_damage')
    if config['mode'] not in MODES:
        raise ValueError('Native mode không hỗ trợ (chỉ M23C-01G/H Black Ace M13)')
    from native_position import POSITION_POLICIES
    if config.get('position_policy','native') not in POSITION_POLICIES:
        raise ValueError('Unsupported position_policy; only native/keep_lockon_anchor are implemented')
    if config.get('position_policy','native')!='native' and config['mode']!=ALLOCATED_MODE:
        raise ValueError('keep_lockon_anchor requires allocated_experimental')
    if 'stage2_hit' in config:
        if config['mode']!=ALLOCATED_MODE:raise ValueError('stage2_hit requires allocated_experimental')
        from native_per_hit import validate_hit
        validate_hit(config['stage2_hit'])
    damage=config['stage2_damage']
    if type(damage) is not int or not 1<=damage<=1000:
        raise ValueError('Stage 2 damage phải là số nguyên 1..1000')


def thumb_bl(src,dst):
    if src&1 or dst&1:raise ValueError('Unaligned Thumb BL')
    delta=dst-src-4
    if delta&1 or not -4194304<=delta<4194304:
        raise ValueError('Thumb BL destination out of range')
    off=delta>>1
    return struct.pack('<HH',0xF000|((off>>11)&0x7FF),0xF800|(off&0x7FF))


def overlay8(raw):
    if raw[12:16]!=b'CRBJ':raise ValueError('Native M23C chỉ hỗ trợ BA M13, không vá RJ')
    oft,olen=struct.unpack_from('<II',raw,0x50)
    fat,fl=struct.unpack_from('<II',raw,0x48)
    if not (oft>0 and olen>0 and olen%32==0 and oft+olen<=len(raw) and fat>0 and fl%8==0 and fat+fl<=len(raw)):
        raise ValueError('NDS overlay/FAT header không hợp lệ')
    for off in range(oft,oft+olen,32):
        oid,base,size,bss,is_,ie,fid,flags=struct.unpack_from('<8I',raw,off)
        if oid==8:
            if (fid+1)*8>fl:raise ValueError('Overlay8 FAT ID out of range')
            start,end=struct.unpack_from('<II',raw,fat+fid*8)
            if not (0<start<end<=len(raw) and end-start==size):
                raise ValueError('Overlay8 size mismatch')
            return base,size,start
    raise ValueError('Overlay8 not found')


def apply_native(baseline:bytes,prepared:bytes,config:dict):
    """Return (patched ROM bytes, native audit). Caller supplies verified M13 base."""
    validate_config(config)
    if config['mode']==ALLOCATED_MODE:
        from native_module import build_module
        return build_module(baseline,prepared,399,[{} for _ in range(9)],config['stage2_damage'],
            position_policy=config.get('position_policy','native'),stage2_hit=config.get('stage2_hit'))
    if hashlib.sha256(baseline).hexdigest()!=M13_BA:
        raise ValueError('Native M23C chỉ áp cho ROM Black Ace M13 gốc đúng SHA256')
    base,size,off=overlay8(prepared)
    bbase,bsize,boff=overlay8(baseline)
    if (base,size)!=(bbase,bsize):
        raise ValueError('Overlay8 layout changed in rebuilt ROM')
    def position(addr):
        if not base<=addr<base+size:raise ValueError('Native address outside overlay8')
        return off+(addr-base)
    site=position(HOOK_SITE)
    cave=position(CAVE)
    old=thumb_bl(HOOK_SITE,NATIVE_HELPER)
    if prepared[site:site+4]!=old:
        raise ValueError('Native BL guard không đúng, từ chối ghi')
    if prepared[cave:cave+CAVE_SIZE]!=bytes(CAVE_SIZE):
        raise ValueError('Code cave đã bị sử dụng, từ chối ghi')
    payload_file=Path(__file__).parent/'native_payloads'/(config['mode']+'.bin')
    blob=bytearray(payload_file.read_bytes())
    if len(blob)>CAVE_SIZE or blob.count(WIDE_ACTION)!=1:
        raise ValueError('Compiled native payload không hợp lệ')
    at=blob.find(WIDE_ACTION)
    blob[at+0x10:at+0x12]=config['stage2_damage'].to_bytes(2,'little')
    patched=bytearray(prepared)
    patched[site:site+4]=thumb_bl(HOOK_SITE,CAVE)
    patched[cave:cave+len(blob)]=blob
    audit={'mode':config['mode'], 'status':('EXPERIMENTAL_G_COLD_BOOT_NOT_ACCEPTED' if config['mode']==MODES[0] else 'EXPERIMENTAL_LATCH_UNVERIFIED' if config['mode']==MODES[3] else 'EXPERIMENTAL_COUNTERS_NOT_NATIVE_ACCEPTED' if config['mode']==MODES[2] else 'STATIC_ONLY_REARM_NOT_NATIVE_ACCEPTED'),
           'card_id':399,'stage1_donor':246,'stage2_donor':57,'stage2_damage':config['stage2_damage'],
           'hook_address':hex(HOOK_SITE),'cave_address':hex(CAVE),'payload_length':len(blob),
           'payload_sha256':hashlib.sha256(blob).hexdigest(),
           'warning':'Disk hook is not runtime proof; M23C-01K.2 latch needs cold-boot evidence for stage2; native multi-use and interruption unverified; Black Ace M13 only'}
    return bytes(patched),audit
