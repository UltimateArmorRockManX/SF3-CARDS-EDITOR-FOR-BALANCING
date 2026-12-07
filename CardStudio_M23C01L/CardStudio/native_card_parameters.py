"""Classified native parameters written through existing card metadata.

Black Hole consumes signed descriptor power as an HP threshold; there
is no source-hit block. The original handler, mode and resources are retained.
"""
from card_details import effective_metadata,stage_damage
from editor_core import verify_rom
DONORS=(114,115,116,197,310)
COMPONENT='effect.native.black_hole_threshold'
DARKNESS_COMPONENT='effect.native.darkness_hole_threshold'

def threshold_values(data,card_id,entry):
    code=verify_rom(data)
    if code not in ('CRBJ','CRRJ'):raise ValueError('Native Black Hole layout is not mapped')
    donor=entry.get('effect_donor',card_id)
    if donor not in DONORS or entry.get('advanced'):raise ValueError('This card does not use a mapped native Black Hole handler')
    _,effect,power=effective_metadata(data,card_id,entry)
    mode=1 if donor==197 else 0
    if effect[3]!=34 or effect[0]>>4!=mode:raise ValueError('Black Hole mode/type changed; native threshold contract is not applicable')
    if code=='CRRJ':
        from native_rj_module import require_engine
        require_engine(data)
        return dict(donor_id=donor,mode=mode,raw_power=power,threshold_hp=power if power<32768 else power-65536)
    from native_conditional_drain import native_bank
    from native_composite import overlay8
    native_bank(data)
    b,_,o=overlay8(data)
    if data[o+0x216d046-b:o+0x216d05a-b]!=bytes.fromhex('4d2080002e581023b278f35e201c291c2ef0e5f8'):
        raise ValueError('Native Black Hole descriptor-input ABI changed')
    return dict(donor_id=donor,mode=mode,raw_power=power,threshold_hp=power if power<32768 else power-65536)

def prepare_threshold(data,project,card_id,value):
    if type(value) is not int or not 0<=value<=32767:raise ValueError('Black Hole threshold requires an integer from0to32767')
    current=threshold_values(data,card_id,project.get('cards',{}).get(str(card_id),{}))
    return stage_damage(project,[card_id],value),current
