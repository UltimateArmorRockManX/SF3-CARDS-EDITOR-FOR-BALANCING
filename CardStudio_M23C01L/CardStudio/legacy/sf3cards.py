"""Lossless, strictly scoped Star Force 3 JP Rev.01 card art research tools.

Important: card.bin archive resource indexes are NOT Battle Card gameplay IDs.
The verified format here is only the 64x64, 4-bit tiled ART resource and
16-color RGB555 palette resource. Other sizes are intentionally unsupported.

No code in this module assigns gameplay IDs, changes stats or patches ARM9.
"""
from __future__ import annotations
import binascii
from dataclasses import dataclass
import struct
import zlib

from nds import NDS
from sfarc import SFArc
from sf3text import raw_entry

CARD_PATH = 'datbin/com/card.bin'
PNG_SIGNATURE = b'\x89PNG\r\n\x1a\n'
ART_HEADER = struct.pack('<HHII', 64, 64, 12, 64)
ART_BYTES = 12 + 64 * 64 // 2


def _nintendo_555_to_rgb(value: int) -> tuple[int, int, int]:
    return tuple(((value >> shift) & 31) * 255 // 31 for shift in (0, 5, 10))


def palette_to_rgb(blob: bytes) -> list[tuple[int, int, int]]:
    if len(blob) != 32:
        raise ValueError('Expected exactly 16 RGB555 entries (32 bytes)')
    return [_nintendo_555_to_rgb(x) for x in struct.unpack('<16H', blob)]


def _palette_from_png(rgb: list[tuple[int, int, int]]) -> bytes:
    if len(rgb) != 16:
        raise ValueError('Indexed PNG palette must have exactly 16 colors')
    vals=[]
    for color in rgb:
        vals.append(sum((min(31, (c * 31 + 127) // 255) << shift) for c, shift in zip(color, (0, 5, 10))))
    return struct.pack('<16H', *vals)


def _image_from_raw(data: bytes) -> bytes:
    if len(data) != ART_BYTES or data[:12] != ART_HEADER:
        raise ValueError('Only verified 64x64, 4bpp card art is supported')
    out = bytearray(4096)
    for j, packed in enumerate(data[12:]):
        for p, color in enumerate((packed & 15, packed >> 4)):
            src_pixel = j * 2 + p
            tile = src_pixel // 64
            tile_x = tile % 8
            tile_y = tile // 8
            local = src_pixel % 64
            dst = (tile_y * 8 + local // 8) * 64 + tile_x * 8 + local % 8
            out[dst] = color
    return bytes(out)


def _raw_from_image(pixels: bytes) -> bytes:
    if len(pixels) != 4096 or any(p > 15 for p in pixels):
        raise ValueError('Expected 4096 pixels with palette indexes 0..15')
    out = bytearray(ART_HEADER)
    for tile_y in range(8):
        for tile_x in range(8):
            for y in range(8):
                for x in range(0, 8, 2):
                    off = (tile_y * 8 + y) * 64 + tile_x * 8 + x
                    out.append(pixels[off] | (pixels[off + 1] << 4))
    return bytes(out)


def _png_chunk(kind: bytes, contents: bytes) -> bytes:
    return (struct.pack('>I', len(contents)) + kind + contents +
            struct.pack('>I', binascii.crc32(kind + contents) & 0xffffffff))


def encode_indexed_png(pixels: bytes, rgb: list[tuple[int,int,int]]) -> bytes:
    """Write a standard indexed, no-interlace 64x64 PNG using only stdlib."""
    if len(rgb) != 16:
        raise ValueError('Palette requires 16 colors')
    if len(pixels) != 4096 or any(n>15 for n in pixels):
        raise ValueError('Only 64x64, 4-bit pixels are supported')
    ihdr=struct.pack('>IIBBBBB',64,64,8,3,0,0,0)
    palette=bytes(c for rgb_triplet in rgb for c in rgb_triplet)
    raw=b''.join(b'\x00'+pixels[y*64:(y+1)*64] for y in range(64))
    return (PNG_SIGNATURE+_png_chunk(b'IHDR',ihdr)+_png_chunk(b'PLTE',palette)+
            _png_chunk(b'IDAT',zlib.compress(raw,9))+_png_chunk(b'IEND',b''))


def decode_indexed_png(blob:bytes) -> tuple[bytes,list[tuple[int,int,int]]]:
    """Read 8-bit indexed PNG with filters 0..4. Reject unsupported conversions."""
    if not blob.startswith(PNG_SIGNATURE):
        raise ValueError('Not a PNG')
    off=8;ihdr=None;palette=None;idat=[];ended=False
    while off+12<=len(blob):
        length=struct.unpack_from('>I',blob,off)[0]
        if length>20_000_000 or off+12+length>len(blob):
            raise ValueError('Invalid PNG chunk length')
        name=blob[off+4:off+8];data=blob[off+8:off+8+length]
        crc=struct.unpack_from('>I',blob,off+8+length)[0]
        if binascii.crc32(name+data)&0xffffffff !=crc:
            raise ValueError('PNG CRC mismatch')
        off+=12+length
        if name==b'IHDR':
            if ihdr is not None or len(data)!=13:raise ValueError('Invalid IHDR')
            ihdr=struct.unpack('>IIBBBBB',data)
            if ihdr != (64,64,8,3,0,0,0):
                raise ValueError('Only 64x64, 8-bit indexed, noninterlaced PNG accepted')
        elif name==b'PLTE':
            if len(data)!=48:raise ValueError('Require exactly 16-color PLTE')
            palette=[tuple(data[i:i+3]) for i in range(0,48,3)]
        elif name==b'IDAT':
            idat.append(data)
        elif name==b'IEND':
            if data or off!=len(blob):raise ValueError('Invalid IEND or trailing bytes')
            ended=True;break
        elif name in (b'tRNS',b'gAMA',b'sRGB',b'pHYs',b'tEXt',b'iTXt',b'zTXt',b'cHRM',b'bKGD',b'tIME'):
            pass
        elif name[0]&32==0:
            raise ValueError('Unrecognized critical PNG chunk: '+name.decode('ascii','replace'))
    if not ended or ihdr is None or palette is None or not idat:
        raise ValueError('Incomplete PNG')
    compressed=b''.join(idat)
    decomp=zlib.decompressobj()
    raw=decomp.decompress(compressed,4161)
    if len(raw)!=4160 or decomp.unconsumed_tail or decomp.unused_data or not decomp.eof:
        raise ValueError('Unexpected PNG decompressed size')
    out=bytearray();prev=bytearray(64)
    for y in range(64):
        filtr=raw[y*65];line=bytearray(raw[y*65+1:y*65+65])
        if filtr>4:raise ValueError('Unknown PNG filter type')
        for i in range(64):
            a=line[i-1] if i else 0
            b=prev[i]
            c=prev[i-1] if i else 0
            if filtr==1:predict=a
            elif filtr==2:predict=b
            elif filtr==3:predict=(a+b)//2
            elif filtr==4:
                p=a+b-c;dist=(abs(p-a),abs(p-b),abs(p-c));predict=(a,b,c)[dist.index(min(dist))]
            else:predict=0
            line[i]=(line[i]+predict)&255
        out.extend(line);prev=line
    if any(p>15 for p in out):
        raise ValueError('PNG uses palette index >=16')
    return bytes(out),palette


@dataclass(frozen=True)
class CardResource:
    index:int
    pixels:bytes


class CardArchive:
    def __init__(self,rom_bytes:bytes):
        self.rom=rom_bytes
        self.nds=NDS(rom_bytes)
        if self.nds.game_code not in ('CRBJ','CRRJ') or self.nds.revision != 1:
            raise ValueError('Only verified Japanese Rev.01 Black Ace/Red Joker accepted')
        self.arc=SFArc(self.nds.get_file(CARD_PATH))

    def art(self,index:int) -> CardResource:
        if not 0<=index<len(self.arc.entries):raise ValueError('Invalid card art archive index')
        return CardResource(index,_image_from_raw(raw_entry(self.arc.entries[index])))

    def palette(self,index:int) -> bytes:
        if not 0<=index<len(self.arc.entries):raise ValueError('Invalid palette archive index')
        if self.arc.entries[index].raw_size!=32:
            raise ValueError('Resource is not a 16-color palette')
        return raw_entry(self.arc.entries[index])

    def image_candidates(self):
        return [i for i,e in enumerate(self.arc.entries)
                if e.raw_size==ART_BYTES and raw_entry(e)[:12]==ART_HEADER]

    def palette_candidates(self):
        return [i for i,e in enumerate(self.arc.entries) if e.raw_size==32]

    def export_png(self,art:int,palette:int) -> bytes:
        return encode_indexed_png(self.art(art).pixels,palette_to_rgb(self.palette(palette)))

    def import_png(self,art:int,palette:int,png:bytes,*,update_palette:bool=False) -> tuple[bytes,dict]:
        original=self.art(art)
        old_pal=self.palette(palette)
        pixels,rgb=decode_indexed_png(png)
        new_pal=_palette_from_png(rgb)
        if not update_palette and palette_to_rgb(new_pal)!=palette_to_rgb(old_pal):
            raise ValueError('PNG palette differs; use --update-palette to modify the shared resource explicitly')
        if pixels==original.pixels and (not update_palette or new_pal==old_pal):
            return self.rom,{'art_resource_index':art,'palette_resource_index':palette,
                             'pixels_changed':0,'palette_changed':False,'rom_changed':False,
                             'WARNING':'Art resource index is not a gameplay card ID'}
        changes={art:_raw_from_image(pixels)}
        if update_palette:
            if art==palette:raise ValueError('Image index and palette cannot be equal')
            changes[palette]=new_pal
        archive=self.arc.replace_raw(changes)
        rebuilt=self.nds.build(replacements={CARD_PATH:archive})
        new=CardArchive(rebuilt)
        assert new.art(art).pixels==pixels
        assert new.palette(palette)==(new_pal if update_palette else old_pal)
        return rebuilt,{'art_resource_index':art,'palette_resource_index':palette,
                        'pixels_changed':sum(x!=y for x,y in zip(pixels,original.pixels)),
                        'palette_changed':bool(update_palette and new_pal!=old_pal),
                        'rom_changed':rebuilt!=self.rom,
                        'WARNING':'Art resource index is not a gameplay card ID; palette resources may be shared'}

    def append_art_with_palette(self,png:bytes) -> tuple[bytes,dict]:
        pixels,rgb=decode_indexed_png(png)
        old_num=len(self.arc.entries)
        art_blob=_raw_from_image(pixels)
        palette_blob=_palette_from_png(rgb)
        # Append image and palette BEFORE the original empty archive sentinel.
        first=SFArc(self.arc.add_raw(art_blob))
        appended=first.add_raw(palette_blob)
        repacked=self.nds.build(replacements={CARD_PATH:appended})
        modified=CardArchive(repacked)
        if len(modified.arc.entries)!=old_num+2:raise AssertionError('Archive entry count')
        # old indexes INCLUDING all original nonempty resources remain identical.
        for i,old in enumerate(self.arc.entries):
            if old.raw_size:
                candidate=modified.arc.entries[i]
                if candidate.raw_size!=old.raw_size or raw_entry(candidate)!=raw_entry(old):
                    raise AssertionError('Existing archive asset was changed')
        assert modified.art(old_num-1).pixels==pixels
        assert palette_to_rgb(modified.palette(old_num))==palette_to_rgb(palette_blob)
        return repacked,{'new_art_resource_index':old_num-1,
                         'new_palette_resource_index':old_num,
                         'old_resource_count':old_num,'new_resource_count':old_num+2,
                         'referenced_by_game':False,
                         'WARNING':'Asset append only: no Battle Card ID, gameplay entry, or ARM9 hook'}
