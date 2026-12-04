"""Native field-manager requests, separate from painting ordinary panels."""
PATTERNS={'single_front':9,'double_rows':10}
MANAGER=0x02188a08

def validate(op):
    if op['op']=='restore_field':
        if set(op)!={'op'}:raise ValueError('Field restore has no additional parameters')
    elif set(op)!={'op','pattern'} or not isinstance(op['pattern'],str) or op['pattern'] not in PATTERNS:
        raise ValueError('Field shrink requires single_front or double_rows pattern')

def operation_source(op,label):
    # A new request must not destroy an unfinished native request. Bounds,
    # participants, occupancy and subsequent movement remain native.
    source=f''' ldr r0,={MANAGER}
 ldrb r1,[r0,#8]
 cmp r1,#0
 bne {label}_done
'''
    if op['op']=='restore_field':
        source+=''' ldr r3,=0x02150c5d
 blx r3
'''
    else:
        source+=f''' adds r1,r4,#0
 adds r1,#0x28
 ldrb r1,[r1]
 adds r2,r4,#0
 adds r2,#0x54
 movs r3,#{PATTERNS[op['pattern']]}
 ldr r5,=0x02150c3d
 blx r5
'''
    return source+label+'_done:\n'

def guard_native_code(baseline,prepared,programs):
    operations=[op for p in programs for op in (p.get('operations',[]) or [op for s in p.get('steps',[]) for op in s['operations']])]
    if not any(op['op'] in ('shrink_field','restore_field') for op in operations):return
    from native_composite import overlay8
    b,_,o=overlay8(baseline);pb,_,po=overlay8(prepared)
    for address,size in ((0x2150c3c,44),(0x2150e14,64)):
        if baseline[o+address-b:o+address-b+size]!=prepared[po+address-pb:po+address-pb+size]:
            raise ValueError('Native field-manager ABI changed')
