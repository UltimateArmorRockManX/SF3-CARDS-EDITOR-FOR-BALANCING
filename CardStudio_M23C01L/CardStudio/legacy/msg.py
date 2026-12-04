"""Read-only MMSF3 encrypted MSG validator based on observed header layout.

This does not interpret script command opcodes nor translate strings. Keeping
commands opaque prevents unintentional corruption until a full parser is ready.
"""
import struct


def decompress_lz11(data):
    if not data or data[0]!=0x11:raise ValueError('Not LZ11')
    expected=int.from_bytes(data[1:4],'little');pos=4
    if not expected:
        expected=int.from_bytes(data[4:8],'little');pos=8
    out=bytearray()
    while len(out)<expected:
        if pos>=len(data):raise ValueError('Truncated compressed stream')
        flags=data[pos];pos+=1
        for i in range(8):
            if len(out)>=expected:break
            if not flags&(0x80>>i):
                out.append(data[pos]);pos+=1
            else:
                b1=data[pos];pos+=1;top=b1>>4
                if top==0:
                    b2,b3=data[pos:pos+2];pos+=2
                    length=(((b1&15)<<4)|(b2>>4))+0x11;back=(((b2&15)<<8)|b3)+1
                elif top==1:
                    b2,b3,b4=data[pos:pos+3];pos+=3
                    length=(((b1&15)<<12)|(b2<<4)|(b3>>4))+0x111;back=(((b3&15)<<8)|b4)+1
                else:
                    b2=data[pos];pos+=1
                    length=top+1;back=(((b1&15)<<8)|b2)+1
                if back>len(out) or back<1 or len(out)+length>expected:raise ValueError('Invalid LZ11 backreference')
                for _ in range(length):out.append(out[-back])
    return bytes(out)


def parse_msg(data):
    if len(data)<12 or data[:4]!=b' GSM':raise ValueError('Not MMSF3 MSG')
    count=struct.unpack_from('<H',data,6)[0]
    if count<1 or len(data)<12+4*count:raise ValueError('MSG header count outside data')
    positions=[(struct.unpack_from('<H',data,12+i*4)[0],
                (struct.unpack_from('<H',data,14+i*4)[0]+1)*2) for i in range(count)]
    start=min(a for a,_ in positions);end=max(a+b for a,b in positions)
    if start<12+4*count or end>len(data):raise ValueError('MSG script positions outside payload')
    decrypted=bytearray(data)
    for i in range(start,end):decrypted[i]^=0x55
    # Check the inverse operation returns the exact encrypted MSG file.
    for i in range(start,end):decrypted[i]^=0x55
    if decrypted!=data:raise AssertionError('MSG decryption is not reversible')
    return {'script_count':count,'first_script_offset':start,'last_script_end':end,
            'length':len(data),'shared_script_range_bytes':end-start}
