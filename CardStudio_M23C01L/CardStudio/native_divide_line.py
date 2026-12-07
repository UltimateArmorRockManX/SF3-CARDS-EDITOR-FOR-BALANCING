"""Divide Line's native front-row gate and per-cell legality, with column selection."""
from copy import deepcopy
import hashlib
GUARDS=((0x214e174,0x104,'d3e4a83fbd12dd24c44b2e6eeeeffd9f534c5d64d76e512cc5b64cea60928582'),
        (0x2137c7c,0x114,'11ffcf960d3cf6040dbb516907db982aceb1bbc6124affb828f1c0daf22403d6'))

def validate(op):
    if not isinstance(op,dict) or set(op)!={'op','columns'} or op['op']!='divide_line':raise ValueError('Divide Line requires columns only')
    cols=op['columns']
    if not isinstance(cols,list) or len(cols)>3 or any(type(x) is not int or not 0<=x<=2 for x in cols) or len(set(cols))!=len(cols):
        raise ValueError('Divide Line columns require unique native indices0..2;empty disables placement')
    return deepcopy(op)

def native_values(data,donor):
    from editor_core import verify_rom,offsets
    from native_composite import overlay8
    code=verify_rom(data)
    if code not in ('CRBJ','CRRJ') or donor!=121:raise ValueError('Native Divide Line requires a mapped ROM and donor121')
    _,effect=offsets(code,donor)
    if data[effect:effect+8]!=bytes.fromhex('2000002600000000'):raise ValueError('Native Divide Line descriptor changed')
    if code=='CRRJ':
        from native_rj_module import require_engine
        require_engine(data);return dict(op='divide_line',columns=[0,1,2])
    base,_,offset=overlay8(data)
    for address,size,digest in GUARDS:
        start=offset+address-base
        if hashlib.sha256(data[start:start+size]).hexdigest()!=digest:raise ValueError('Native Divide Line producer/consumer ABI changed')
    return dict(op='divide_line',columns=[0,1,2])

def assembly(op,label):
    validate(op)
    if not op['columns']:return ' nop\n'
    done=label+'_done';cleanup=label+'_cleanup'
    text=f''' adds r0,r4,#0
 ldr r3,=0x0214e1b1
 blx r3
 cmp r0,#0
 beq {done}
 sub sp,#32
 mov r0,sp
 str r0,[sp,#4]
 movs r0,#1
 str r0,[sp,#8]
 movs r0,#0
 str r0,[sp,#12]
 str r0,[sp,#20]
 str r0,[sp,#24]
 ldr r0,=0xbc000002
 str r0,[sp,#16]
 movs r0,#0x55
 ldrsb r1,[r4,r0]
 movs r0,#0x2e
 ldrsb r0,[r4,r0]
 adds r1,r1,r0
 cmp r1,#0
 blt {cleanup}
 cmp r1,#4
 bgt {cleanup}
 mov r0,sp
 strb r1,[r0,#1]
'''
    for col in op['columns']:
        text+=f''' mov r0,sp
 movs r1,#{col}
 strb r1,[r0]
 adds r0,r4,#0
 add r1,sp,#4
 movs r2,#0
 ldr r3,=0x01ffbb98
 blx r3
 cmp r0,#0
 beq {label}_next_{col}
 ldr r0,=0x02188a08
 movs r1,#12
 mov r2,sp
 adds r3,r4,#0
 adds r3,#0x28
 ldrb r3,[r3]
 ldr r5,=0x0214e25d
 blx r5
{label}_next_{col}:
'''
    return text+f'''{cleanup}:
 add sp,#32
{done}:
'''
