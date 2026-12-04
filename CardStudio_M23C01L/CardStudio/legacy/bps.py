"""Simple, standards-conforming BPS patch writer and independent verifier.

Uses only SourceRead and TargetRead opcodes; outputs efficient sparse patches
for append-only changes to equal-sized NDS ROMs. No third-party libraries.
"""
import struct,zlib


def encode_number(n):
    if n<0:raise ValueError('negative integer')
    result=bytearray()
    while True:
        x=n&0x7f;n>>=7
        if n==0:
            result.append(x|0x80);break
        result.append(x);n-=1
    return bytes(result)


def read_number(data,pos):
    value=0;shift=1
    while True:
        if pos>=len(data):raise ValueError('Truncated BPS number')
        x=data[pos];pos+=1
        value+=(x&0x7f)*shift
        if x&0x80:break
        shift<<=7;value+=shift
    return value,pos


def create_patch(source,target):
    patch=bytearray(b'BPS1')
    patch.extend(encode_number(len(source)))
    patch.extend(encode_number(len(target)))
    patch.extend(encode_number(0))
    i=0;n=len(target)
    while i<n:
        if i<len(source) and source[i]==target[i]:
            a=i;i+=1
            while i<n and i<len(source) and source[i]==target[i]:i+=1
            patch.extend(encode_number(((i-a-1)<<2)|0))
        else:
            a=i;i+=1
            while i<n and (i>=len(source) or source[i]!=target[i]):i+=1
            patch.extend(encode_number(((i-a-1)<<2)|1))
            patch.extend(target[a:i])
    patch.extend(struct.pack('<I',zlib.crc32(source)))
    patch.extend(struct.pack('<I',zlib.crc32(target)))
    patch.extend(struct.pack('<I',zlib.crc32(patch)))
    return bytes(patch)


def apply_patch(source,patch):
    if patch[:4]!=b'BPS1' or len(patch)<16:raise ValueError('Not BPS')
    if zlib.crc32(patch[:-4])!=struct.unpack_from('<I',patch,len(patch)-4)[0]:
        raise ValueError('BPS patch CRC mismatch')
    if zlib.crc32(source)!=struct.unpack_from('<I',patch,len(patch)-12)[0]:
        raise ValueError('Source ROM CRC mismatch')
    pos=4;source_len,pos=read_number(patch,pos)
    target_len,pos=read_number(patch,pos)
    metadata_size,pos=read_number(patch,pos)
    pos+=metadata_size
    if source_len!=len(source):raise ValueError('Wrong source size')
    out=bytearray()
    while pos<len(patch)-12:
        code,pos=read_number(patch,pos)
        action=code&3;length=(code>>2)+1
        if action==0:
            a=len(out);out.extend(source[a:a+length])
            if len(out)-a!=length:raise ValueError('SourceRead overrun')
        elif action==1:
            out.extend(patch[pos:pos+length]);pos+=length
        else:
            raise ValueError('Unsupported SourceCopy/TargetCopy patch action')
    if len(out)!=target_len or zlib.crc32(out)!=struct.unpack_from('<I',patch,len(patch)-8)[0]:
        raise ValueError('Target ROM length / checksum mismatch')
    return bytes(out)
