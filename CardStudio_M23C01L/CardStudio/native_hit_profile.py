"""BA M13 descriptor construction recovered from 0x02130554..0x02130654.

This models the base native constructor, not the subsequent context and
action-specific hit setup. It does not claim complete status classification.
"""
import struct

BA_ELEMENT_HEADER = bytes.fromhex('0001020408000000')
BA_VISUAL_TO_HIT_FLAGS = ((0x80,0x200),(0x100,0x10),(0x200,0x8),
                          (0x400,0x2),(0x800,0x100),(0x1000,0x1))


def ba_descriptor_template(visual, effect, card_id):
    if len(visual)!=16 or len(effect)!=8 or type(card_id) is not int or not 1<=card_id<=406:
        raise ValueError('Exact native metadata rows and a valid card ID required')
    flags=int.from_bytes(visual[2:4],'little')
    out=bytearray(44)
    out[0]=1 if flags&2 else 2 if flags&4 else 0
    out[1]=effect[3]
    out[2]=effect[0]>>4
    out[3]=effect[1]&15
    out[4]=effect[1]>>4
    out[5]=effect[6]
    out[6]=effect[2]
    struct.pack_into('<H',out,8,card_id)
    out[10:12]=effect[4:6]
    out[13]=effect[1]&15
    out[14]=BA_ELEMENT_HEADER[(visual[0]>>2)&7]
    out[16:18]=visual[8:10]
    native_flags=sum(dst for src,dst in BA_VISUAL_TO_HIT_FLAGS if flags&src)
    struct.pack_into('<I',out,20,native_flags)
    return bytes(out)
