"""Render native card objects, not a guessed square tileset.

The 64/108/154 values in image headers count 4bpp tiles. card.bin entries
0/1/2 contain the corresponding native sprite cells. Their character indices
use 64-byte units; a 4bpp tile uses 32 bytes. The final eight pixels on the
right and bottom are padding outside the displayed Standard/Mega/Giga art.
"""
import struct
import zlib
from sf3text import raw_entry
from sf3cards import palette_to_rgb,_png_chunk,PNG_SIGNATURE

SIZES=(((8,8),(16,16),(32,32),(64,64)),
       ((16,8),(32,8),(32,16),(64,32)),
       ((8,16),(8,32),(16,32),(32,64)))
LAYOUTS={64:0,108:1,154:2}
FRAME_TILES={64:64,108:108,154:154,128:64,216:108}


def native_cells(archive,count):
    blob=raw_entry(archive.arc.entries[LAYOUTS[count]])
    section=struct.unpack_from('<I',blob,12)[0]
    frames,first,next_frame=struct.unpack_from('<III',blob,section)
    if frames!=2 or first!=12 or (next_frame-first)%8:
        raise ValueError('Unknown native card cell table')
    cells=[]
    for offset in range(section+first,section+next_frame,8):
        char,x,y,size,shape,palette,last,extra=struct.unpack_from('<BbbBBBBB',blob,offset)
        if size>3 or shape>2 or palette or extra or last not in (0,1):
            raise ValueError('Unsupported card cell attributes')
        width,height=SIZES[shape][size]
        if char*2+width*height//64>count:raise ValueError('Card cell exceeds graphics')
        cells.append(dict(tile=char*2,x=x,y=y,width=width,height=height))
    return cells


def decode_native_art(archive,art):
    raw=raw_entry(archive.arc.entries[art])
    count,allocated,start,repeated=struct.unpack_from('<HHII',raw)
    if count not in FRAME_TILES or allocated!=count or repeated!=count or start!=12 or len(raw)!=12+count*32:
        raise ValueError('Unknown native card graphics layout')
    # Some art resources contain two consecutive frames. This preview shows frame0.
    frame_tiles=FRAME_TILES[count]
    cells=native_cells(archive,frame_tiles)
    left=min(c['x'] for c in cells);top=min(c['y'] for c in cells)
    width=max(c['x']+c['width'] for c in cells)-left-8
    height=max(c['y']+c['height'] for c in cells)-top-8
    if (width,height)!={64:(64,48),108:(88,64),154:(104,80)}[frame_tiles]:
        raise ValueError('Unexpected native card bounds')
    pixels=bytearray(width*height);coverage=bytearray(width*height)
    for cell in cells:
        for y in range(cell['height']):
            dy=cell['y']-top+y
            if not 0<=dy<height:continue
            for x in range(cell['width']):
                dx=cell['x']-left+x
                if not 0<=dx<width:continue
                tile=cell['tile']+(y//8)*(cell['width']//8)+x//8
                pixel=(y%8)*8+x%8;packed=raw[start+tile*32+pixel//2]
                at=dy*width+dx
                if coverage[at]:raise ValueError('Overlapping native card art cells')
                pixels[at]=(packed>>(4*(pixel%2)))&15;coverage[at]=1
    if not all(coverage):raise ValueError('Native card art contains gaps')
    return bytes(pixels),width,height


def preview_png(archive,art,palette):
    pixels,width,height=decode_native_art(archive,art)
    colors=palette_to_rgb(archive.palette(palette))
    header=struct.pack('>IIBBBBB',width,height,8,3,0,0,0)
    rows=b''.join(b'\0'+pixels[y*width:(y+1)*width] for y in range(height))
    return (PNG_SIGNATURE+_png_chunk(b'IHDR',header)+
        _png_chunk(b'PLTE',bytes(v for rgb in colors for v in rgb))+
        _png_chunk(b'IDAT',zlib.compress(rows,9))+_png_chunk(b'IEND',b''))
