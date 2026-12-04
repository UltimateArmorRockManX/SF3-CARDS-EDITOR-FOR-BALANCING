"""Bounded Nintendo LZ11 decoder for READ-ONLY asset inspection.

No ROM mutation. Strictly validates references and decompressed size to prevent
ambiguous/malformed archive data from being treated as a model.
"""

def decompress_lz11(blob: bytes, *, max_size: int=8_388_608) -> bytes:
    if len(blob)<4 or blob[0]!=0x11:
        raise ValueError('Not LZ11')
    target=int.from_bytes(blob[1:4],'little')
    pos=4
    if target==0:
        if len(blob)<8:raise ValueError('Truncated extended length')
        target=int.from_bytes(blob[4:8],'little');pos=8
    if target<=0 or target>max_size:raise ValueError('Decompressed length out of bounds')
    out=bytearray()
    while len(out)<target:
        if pos>=len(blob):raise ValueError('Truncated flag')
        flags=blob[pos];pos+=1
        for shift in range(7,-1,-1):
            if len(out)>=target:break
            if not flags & (1<<shift):
                if pos>=len(blob):raise ValueError('Truncated literal')
                out.append(blob[pos]);pos+=1
                continue
            if pos+2>len(blob):raise ValueError('Truncated match header')
            b1=blob[pos];b2=blob[pos+1];pos+=2
            hi=b1>>4
            if hi==0:
                if pos>=len(blob):raise ValueError('Truncated 3-byte match')
                b3=blob[pos];pos+=1
                amount=0x11+((b1&15)<<4)+(b2>>4)
                offset=1+((b2&15)<<8)+b3
            elif hi==1:
                if pos+2>len(blob):raise ValueError('Truncated 4-byte match')
                b3=blob[pos];b4=blob[pos+1];pos+=2
                amount=0x111+((b1&15)<<12)+(b2<<4)+(b3>>4)
                offset=1+((b3&15)<<8)+b4
            else:
                amount=hi+1
                offset=1+((b1&15)<<8)+b2
            if offset>len(out) or amount>target-len(out):
                raise ValueError('Invalid LZ11 back-reference or length')
            for _ in range(amount):out.append(out[-offset])
    return bytes(out)
