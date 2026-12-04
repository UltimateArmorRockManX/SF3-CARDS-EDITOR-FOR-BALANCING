"""Conservative typed decoding for SF3 JP Rev01 card records.

16-byte layout matches published Prof9 research and ROM observations.
Battle effect meaning has NOT been validated in-game. Preserve unknown bits.
"""
from __future__ import annotations
from dataclasses import dataclass
from collections import Counter
import struct

@dataclass(frozen=True)
class CardVisualStats:
    raw: bytes
    color: int
    primary_element: int
    library: int
    unknown_byte1: int
    flags: int
    image_index: int
    palette_index: int
    base_damage: int
    star_bonuses: tuple[int,...]

    @classmethod
    def parse(cls, raw: bytes):
        if len(raw)!=16:raise ValueError('card record must be 16 bytes')
        b0,b1,flags,img,pal,dmg=struct.unpack_from('<BBHHHH',raw)
        return cls(raw,b0&3,(b0>>2)&7,(b0>>5)&3,b1,flags,img,pal,dmg,tuple(raw[10:16]))

    def as_dict(self):
        return {'raw_hex':self.raw.hex(),
                'card_color_candidate':self.color,
                'primary_element_candidate':self.primary_element,
                'library_tier_candidate':self.library,
                'unknown_byte_1':self.unknown_byte1,
                'flags_hex':f'0x{self.flags:04X}',
                'flag_show_damage_candidate':bool(self.flags&1),
                'flag_library_presence_candidate_UNVERIFIED':bool(self.flags&8),
                'flag_secondary_sword_candidate':bool(self.flags&0x80),
                'flag_secondary_break_candidate':bool(self.flags&0x100),
                'flag_secondary_wind_candidate':bool(self.flags&0x400),
                'flag_hidden_damage_candidate':bool(self.flags&0x4000),
                'image_index':self.image_index,'palette_index':self.palette_index,
                'base_damage':self.base_damage,'star_bonuses':list(self.star_bonuses)}

@dataclass(frozen=True)
class CardEffectCandidate:
    raw: bytes
    sublevel_and_unknown: int
    unknown_1: int
    unknown_2: int
    attack_type_candidate: int
    effect_variable_candidate: int
    flags_unknown: int
    padding_unknown: int

    @classmethod
    def parse(cls,raw:bytes):
        if len(raw)!=8:raise ValueError('effect record must be 8 bytes')
        var=struct.unpack_from('<H',raw,4)[0]
        return cls(raw,raw[0],raw[1],raw[2],raw[3],var,raw[6],raw[7])

    def as_dict(self):
        return {'raw_hex':self.raw.hex(), 'sublevel_candidate':self.sublevel_and_unknown&15,
                'unknown_high_nibble':self.sublevel_and_unknown>>4,'unknown_byte1':self.unknown_1,
                'unknown_byte2':self.unknown_2,'attack_type_candidate':self.attack_type_candidate,
                'effect_variable_candidate':self.effect_variable_candidate,
                'unknown_byte6':self.flags_unknown,'unknown_byte7':self.padding_unknown}

def analyze_card_tables(research):
    data=[];effects=[]
    for i in range(1,398):
        d=CardVisualStats.parse(bytes.fromhex(research.read_record('card_parameters',i)['raw_hex']))
        e=CardEffectCandidate.parse(bytes.fromhex(research.read_record('card_secondary',i)['raw_hex']))
        data.append(d); effects.append(e)
    return {'game_code':research.nds.game_code,'total_normal_cards':len(data),
            'visual_metadata_first_four':{str(i+1):data[i].as_dict() for i in range(4)},
            'effect_metadata_first_four':{str(i+1):effects[i].as_dict() for i in range(4)},
            'candidate_attack_type_counts':dict(sorted(Counter(x.attack_type_candidate for x in effects).items())),
            'visual_flag_counts':dict(sorted(Counter(f'0x{x.flags:04X}' for x in data).items())),
            'cautions':['The post describes US ROM, this analysis targets JP rev01',
                        'Names, actual effects, card folder, rewards, and save formats remain unknown',
                        'A zero gap may be reserved or dynamically referenced: cannot treat it as free until proven']}
