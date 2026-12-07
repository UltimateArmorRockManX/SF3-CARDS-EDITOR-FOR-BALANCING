"""Per-card Stone HP after native initialization; preserve action36 and inputs."""
from copy import deepcopy
import hashlib,struct

FACTORY=0x2153fc8
BASE=0x21381e0
INIT=0x217f230
COMPONENT='utility.double_stone'

def validate(op):
    if not isinstance(op,dict) or set(op)!={'op','hp'} or op['op']!='double_stone':raise ValueError('Double Stone requires two object HP values')
    if not isinstance(op['hp'],list) or len(op['hp'])!=2 or any(type(v) is not int or not 1<=v<=32767 for v in op['hp']):
        raise ValueError('Each Stone HP must be an integer from1to32767')
    return deepcopy(op)

def native_program(p):return p.get('donor_id')==119 and p.get('action_type')==36

def hooks(programs):
    if not any(native_program(p) for p in programs):return []
    return [dict(address=FACTORY,original=0x219b0a0,symbol='double_stone_factory'),
            dict(address=BASE,original=0x2136ee4,symbol='double_stone_base_initializer'),
            dict(address=INIT,original=0x2153358,symbol='double_stone_init',encoding='thumb_pointer')]

def native_values(data,donor):
    from editor_core import verify_rom
    if donor!=119:raise ValueError('Double Stone requires native donor119')
    if verify_rom(data)=='CRRJ':
        from native_rj_module import require_engine
        require_engine(data);return dict(op='double_stone',hp=[300,300])
    if verify_rom(data)!='CRBJ':raise ValueError('Double Stone is not mapped for this ROM')
    try:validate_abi(data)
    except ValueError:
        # A validated existing module may own these same native hook words.
        # Restore only declared originals in a temporary inspection view.
        from native_module import inspect_module
        from native_source_program import hook_bytes
        from native_composite import overlay8
        meta=inspect_module(data)
        if not meta:raise ValueError('Native Stone ABI changed without a recognized module')
        base,_,offset=overlay8(data);view=bytearray(data)
        for h in meta.get('hooks',[]):
            a=h['address']
            if any(lo<=a and a+4<=lo+n for lo,n,_ in GUARDS):
                view[offset+a-base:offset+a-base+4]=hook_bytes(h,h['original'])
        validate_abi(bytes(view))
    return dict(op='double_stone',hp=[300,300])

def current_values(data,card,entry):
    from native_utility_program import STATUS
    native_values(data,119)
    a=entry.get('advanced',{})
    if a:
        if entry.get('effect_donor',card)!=119 or a.get('status')!=STATUS or len(a.get('operations',[]))!=1:
            raise ValueError('Card does not use native Double Stone HP parameters')
        return validate(a['operations'][0])
    try:
        from native_module import inspect_module
        meta=inspect_module(data) or {}
    except (ValueError,KeyError,AssertionError):meta={}
    rows=meta.get('programme_groups',{}).get('utility',[]) if meta.get('mode')=='m23_native_module_bundle' else meta.get('programs',[])
    for p in rows:
        if p['card_id']==card and native_program(p):return validate(p['operations'][0])
    if entry.get('effect_donor',card)!=119:raise ValueError('Card is not native Double Stone')
    return dict(op='double_stone',hp=[300,300])

def validate_abi(data):
    from editor_core import offsets
    from native_composite import overlay8
    from legacy.nds import NDS
    _,e=offsets('CRBJ',119)
    if data[e:e+8]!=bytes.fromhex('0200002400000000'):raise ValueError('Native Double Stone descriptor changed')
    b,_,o=overlay8(data)
    for a,n,digest in GUARDS:
        if hashlib.sha256(data[o+a-b:o+a-b+n]).hexdigest()!=digest:raise ValueError('Native Stone factory/initializer ABI changed')
    fs=NDS(data);at,size=struct.unpack_from('<II',data,0x50)
    bank=next((r for p in range(at,at+size,32) if (r:=struct.unpack_from('<8I',data,p))[0]==41),None)
    if bank is None or bank[1:4]!=(0x219b0a0,480,0) or bank[7]:raise ValueError('Native Double Stone bank changed')
    lo,hi=fs.fat[bank[6]]
    if hashlib.sha256(data[lo:hi]).hexdigest()!=BANK_SHA:raise ValueError('Native Double Stone placement/input logic changed')

def guard_native_code(baseline,prepared,programs):
    if not any(native_program(p) for p in programs):return
    native_values(baseline,119);validate_abi(prepared)

def render(programs):
    selected=[p for p in programs if native_program(p)]
    if not selected:return ''
    choices='';tables=''
    for n,p in enumerate(selected):
        op=validate(p['operations'][0]);label=f'double_stone_program{n}'
        choices+=f''' ldr r0,={p['card_id']}
 ldrh r1,[r5,#8]
 cmp r0,r1
 bne {label}_next
 ldr r0,={label}_hp
 ldr r1,=double_stone_active
 str r4,[r1]
 str r0,[r1,#4]
 movs r0,#1
 str r0,[sp]
 b double_stone_factory_native
{label}_next:
'''
        tables+=f'.align 2\n{label}_hp: .hword {op["hp"][0]},{op["hp"][1]}\n'
    source=f'''.global double_stone_factory,double_stone_base_initializer,double_stone_capture_actor,double_stone_init
.thumb_func
double_stone_factory:
 push {{r0-r7,lr}}
 sub sp,#4
 movs r0,#0
 str r0,[sp]
 ldr r4,[sp,#4]
 ldr r0,=0x021c18ac
 cmp r4,r0
 bne double_stone_factory_native
 ldr r0,=double_stone_active
 ldr r0,[r0]
 cmp r0,#0
 bne double_stone_factory_native
 ldr r0,=0x134
 ldr r5,[r4,r0]
 cmp r5,#0
 beq double_stone_factory_native
 ldrb r0,[r5,#1]
 cmp r0,#36
 bne double_stone_factory_native
{choices}
double_stone_factory_native:
 ldr r0,[sp,#4]
 ldr r1,[sp,#8]
 ldr r2,[sp,#12]
 ldr r3,[sp,#16]
 ldr r7,=0x0219b0a1
 blx r7
 push {{r0-r3}}
 ldr r0,[sp,#16]
 cmp r0,#0
 beq double_stone_factory_done
 movs r0,#0
 ldr r1,=double_stone_active
 str r0,[r1]
 str r0,[r1,#4]
double_stone_factory_done:
 pop {{r0-r3}}
 str r0,[sp,#4]
 str r1,[sp,#8]
 str r2,[sp,#12]
 str r3,[sp,#16]
 add sp,#4
 pop {{r0-r7,pc}}
.align 2
.ltorg

.thumb_func
double_stone_base_initializer:
 push {{r0-r7,lr}}
 sub sp,#4
 ldr r0,[sp,#4]
 ldr r1,[sp,#44]
 ldr r2,[sp,#28]
 bl double_stone_capture_actor
 add sp,#4
 ldr r3,[sp,#32]
 mov lr,r3
 ldr r3,=0x02136ee5
 str r3,[sp,#32]
 pop {{r0-r7,pc}}
.align 2
.ltorg

.thumb_func
double_stone_capture_actor:
 push {{r4-r7,lr}}
 sub sp,#4
 adds r4,r0,#0
 adds r5,r1,#0
 adds r6,r2,#0
 ldr r7,=double_stone_pending
 movs r3,#32
 movs r2,#0
double_stone_clear_reused:
 ldr r0,[r7]
 cmp r0,r4
 bne double_stone_clear_next
 str r2,[r7]
 str r2,[r7,#4]
double_stone_clear_next:
 adds r7,#8
 subs r3,#1
 bne double_stone_clear_reused
 ldr r0,=0x0219b1e1
.global double_stone_creator_ready
double_stone_creator_ready:
 cmp r5,r0
 bne double_stone_capture_done
 cmp r6,#1
 bhi double_stone_capture_done
 ldr r0,=double_stone_active
 ldr r1,[r0]
 ldr r2,=0x021c18ac
 cmp r1,r2
 bne double_stone_capture_done
 ldr r0,[r0,#4]
 cmp r0,#0
 beq double_stone_capture_done
 lsls r6,r6,#1
 ldrh r6,[r0,r6]
 ldr r7,=double_stone_pending
 movs r3,#32
double_stone_capture_free:
 ldr r0,[r7]
 cmp r0,#0
 beq double_stone_capture_found
 adds r7,#8
 subs r3,#1
 bne double_stone_capture_free
 b double_stone_capture_done
double_stone_capture_found:
 str r4,[r7]
 str r6,[r7,#4]
.global double_stone_record_ready
double_stone_record_ready:
 nop
double_stone_capture_done:
 add sp,#4
 pop {{r4-r7,pc}}
.align 2
.ltorg

.thumb_func
double_stone_init:
 push {{r0-r7,lr}}
 sub sp,#4
 ldr r7,=0x02153359
 blx r7
 push {{r0-r3}}
 ldr r4,[sp,#20]
 ldr r7,=double_stone_pending
 movs r3,#32
double_stone_init_scan:
 ldr r0,[r7]
 cmp r0,r4
 beq double_stone_init_found
 adds r7,#8
 subs r3,#1
 bne double_stone_init_scan
 b double_stone_init_done
double_stone_init_found:
 ldr r6,[r7,#4]
 movs r0,#0
 str r0,[r7]
 str r0,[r7,#4]
 ldr r0,[r4]
 ldr r1,=0x0217f1e0
 cmp r0,r1
 bne double_stone_init_done
 ldrh r0,[r4,#0x2a]
 cmp r0,#3
 bne double_stone_init_done
 movs r0,#0xf4
 strh r6,[r4,r0]
 adds r0,#2
 strh r6,[r4,r0]
.global double_stone_hp_written
double_stone_hp_written:
 nop
double_stone_init_done:
 pop {{r0-r3}}
 str r0,[sp,#4]
 str r1,[sp,#8]
 str r2,[sp,#12]
 str r3,[sp,#16]
 add sp,#4
 pop {{r0-r7,pc}}
.align 2
.ltorg
{tables}
.global double_stone_active,double_stone_pending
.align 2
double_stone_active: .space 8
double_stone_pending: .space 256
'''
    if len(selected)<=4:return source
    lines=[];serial=0
    for line in source.splitlines():
        parts=line.split();opposite={'beq':'bne','bne':'beq','bhi':'bls'}
        if len(parts)==2 and parts[0] in opposite:
            label=f'double_stone_long_branch{serial}';serial+=1
            lines.extend([' '+opposite[parts[0]]+' '+label,' b '+parts[1],label+':'])
        else:lines.append(line)
    return '\n'.join(lines)+'\n'

def mutable_regions(symbols,origin,programs):
    if not any(native_program(p) for p in programs):return []
    return [dict(symbol=name,offset=symbols[name]-origin,bytes=size) for name,size in [('double_stone_active',8),('double_stone_pending',256)]]

# Exact owned M13 signatures, filled from the native code/table inventory.
GUARDS=((34947006, 14, '73c62c98db5fa74359f0fef08872429734d11ab8c7062ec9c831ad9d7b6baa55'), (34832860, 32, '4f21d07eb45f386f15660ef3fa05ab3bf55fc3c1988060aa3da5b8e31bf96816'), (34943812, 20, '23e04e3a3e065158addd3265888db39bd2625b4fe4226e2e13adc0a26816440b'), (34943832, 196, '4a68711096c81db3fcf0f0a6889b56ddb10f36967d0d519e5c7111777db98e7e'), (35123680, 104, 'f34be8684cc047dbb2c066f276890c6e30ba8a0299e3e4d84634c202448383b9'), (35104312, 4, 'f625e6f8860a165d6331d6396688703a5a8c61cc49e7023d79354b8361ab9aa6'))
BANK_SHA='6b314544e88b51f837e390c16d42d25ceac8f3326786f182587e78a5ed8b0425'
