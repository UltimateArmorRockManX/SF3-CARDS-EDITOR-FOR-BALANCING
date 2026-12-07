"""Explicit native engine layouts shared by renderers, writers and inspectors.

Logical addresses belong to the reviewed BA generators. RJ relocates those
addresses through a frozen numeric profile; card/hit logic is never translated.
"""
from functools import lru_cache
import hashlib,json,re,struct
from pathlib import Path

ORIGINAL_SHA256={
    'BA':'e9864e4c90646afb5a94678d275494c5c127cc43a2e35374bde8b2642281b11c',
    'RJ':'7a439d8f56de48584469df64364babcc921d5eabaf9dd64c82f08a93c4620d05'}
TOKEN=re.compile(r'(?<![A-Za-z0-9_])(?:0x[0-9a-fA-F]+|[0-9]+)(?![A-Za-z0-9_])')

@lru_cache(maxsize=1)
def rj_profile():
    raw=Path(__file__).with_name('native_rj_layout.json').read_bytes()
    d=json.loads(raw)
    if d.get('schema')!='sf3-native-layout-profile-v1' or d.get('variant')!='RJ' or d.get('original_sha256')!=ORIGINAL_SHA256['RJ']:
        raise ValueError('Unsupported RJ native layout profile')
    return d,hashlib.sha256(raw).hexdigest()

class NativeLayout:
    def __init__(self,variant):
        if variant not in ORIGINAL_SHA256:raise ValueError('Native engine variant is not mapped')
        self.variant=variant;self.code='CRBJ' if variant=='BA' else 'CRRJ'
        self.profile,self.profile_sha256=rj_profile() if variant=='RJ' else ({},None)
        self.direct={int(k,16):int(v,16) for k,v in self.profile.get('address_map',{}).items()}
        self.spans=self.profile.get('code_spans',[])+self.profile.get('data_spans',[])

    def address(self,value):
        if self.variant=='BA':return value
        if value in self.direct:return self.direct[value]
        if value&1 and value-1 in self.direct:return self.direct[value-1]+1
        for a,b,c in self.spans:
            if a<=value<b:return value+c-a
        a,b,delta=self.profile['shared_bank_span']
        if a<=value<b:return value+delta
        if 0x1ff0000<=value<0x2000000 or 0x23d0000<=value<=0x23e0000 or value in (0x2000000,0x2400000):return value
        raise ValueError(f'Native {self.variant} address is not mapped:0x{value:08X}')

    def assembly(self,source):
        if self.variant=='BA':return source
        def replace(match):
            text=match[0];value=int(text,16) if text.lower().startswith('0x') else int(text)
            # Validated hit flags occupy the low24 bits, powers/effects are
            # u16, and packed original Thumb words lie outside this range.
            # User row data therefore never passes through address relocation.
            return hex(self.address(value)) if 0x2000000<=value<0x2400000 else text
        return TOKEN.sub(replace,source)

    def hook(self,hook):
        h=dict(hook);h['address']=self.address(h['address'])
        if h.get('encoding')!='thumb_inline':h['original']=self.address(h['original'])
        elif self.variant!='BA':
            # Inline words can contain a PC-relative Thumb BL/BLX, rather
            # than two ordinary instructions. Decode its operand, relocate
            # the call site and target, then encode it again. Never treat
            # the packed instruction word itself as a native address.
            first=h['original']&0xffff;second=h['original']>>16
            if first&0xf800==0xf000 and second&0xf800 in (0xf800,0xe800):
                blx=second&0xf800==0xe800
                displacement=((first&0x7ff)<<12)|((second&0x7ff)<<1)
                if displacement&0x400000:displacement-=0x800000
                pc=(hook['address']+4)&~3 if blx else hook['address']+4
                target=self.address(pc+displacement)
                new_pc=(h['address']+4)&~3 if blx else h['address']+4
                displacement=target-new_pc
                if displacement%2 or not -0x400000<=displacement<0x400000 or blx and target%4:
                    raise ValueError('Relocated native Thumb call is outside its instruction range')
                first=0xf000|((displacement>>12)&0x7ff)
                second=(0xe800 if blx else 0xf800)|((displacement>>1)&(0x7fe if blx else 0x7ff))
                h['original']=first|(second<<16)
        return h

    def overlay(self,raw,overlay_id=8):
        table,length=struct.unpack_from('<II',raw,0x50);fat,fat_length=struct.unpack_from('<II',raw,0x48)
        if length%32 or table+length>len(raw):raise ValueError('Invalid native overlay table')
        for p in range(table,table+length,32):
            row=struct.unpack_from('<8I',raw,p)
            if row[0]!=overlay_id:continue
            if (row[6]+1)*8>fat_length:raise ValueError('Native overlay file ID is out of range')
            start,end=struct.unpack_from('<II',raw,fat+row[6]*8)
            if not 0<start<end<=len(raw) or end-start!=row[2]:raise ValueError('Invalid native overlay file bounds')
            if overlay_id==8 and self.variant=='RJ' and tuple(row[1:4])!=(0x21265a0,0x5cd20,0x139a0):raise ValueError('RJ battle overlay layout changed')
            return row[1],row[2],start
        raise ValueError('Native overlay not found')

    def position(self,raw,logical_address):
        base,size,offset=self.overlay(raw)
        address=self.address(logical_address)
        if not base<=address<=base+size-4:raise ValueError('Native hook is outside the battle overlay')
        return offset+address-base

    def verify_original(self,raw):
        if hashlib.sha256(raw).hexdigest()!=ORIGINAL_SHA256[self.variant]:raise ValueError(f'Exact owned {self.variant} M13 native baseline required')

    def guard_prepared(self,baseline,prepared):
        """Metadata edits may not silently replace code used by native plans."""
        self.verify_original(baseline)
        for oid in [8,*range(39,107)]:
            a,n,o=self.overlay(baseline,oid);b,m,p=self.overlay(prepared,oid)
            if (a,n)!=(b,m) or baseline[o:o+n]!=prepared[p:p+m]:raise ValueError(f'Native overlay{oid} changed before module installation')
        # ARM9 contains editable card records alongside executable/data regions.
        # Compare it after masking exactly those existing metadata rows.
        from editor_core import offsets
        ao,_,ab,an=struct.unpack_from('<4I',baseline,0x20);bo,_,bb,bn=struct.unpack_from('<4I',prepared,0x20)
        if (ab,an)!=(bb,bn):raise ValueError('Native ARM9 layout changed')
        left=bytearray(baseline[ao:ao+an]);right=bytearray(prepared[bo:bo+bn])
        for card in range(1,407):
            visual,effect=offsets(self.code,card)
            for position,width in [(visual,16),(effect,8)]:
                i=position-ao
                if not 0<=i<=an-width:raise ValueError('Card metadata is outside ARM9')
                left[i:i+width]=right[i:i+width]=bytes(width)
        if left!=right:raise ValueError('Native ARM9 changed outside the card metadata tables')

@lru_cache(maxsize=2)
def layout_for_baseline(raw):
    digest=hashlib.sha256(raw).hexdigest()
    variant=next((v for v,h in ORIGINAL_SHA256.items() if h==digest),None)
    if variant is None:raise ValueError('Native engine baseline is not mapped')
    return NativeLayout(variant)
