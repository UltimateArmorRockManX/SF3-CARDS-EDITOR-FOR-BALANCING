"""Independent native hit element mask and Sword/Wind/Break request flags.

Row ABI remains28 bytes. Effect-presence low8 bits retain their original use;
bit8 is reserved for authored-source power,bit9 marks element replacement,
and bits10..13 hold Fire/Aqua/Elec/Wood. Missing/null inherits;[] clears.
"""
ELEMENT_BITS={'fire':1,'aqua':2,'elec':4,'wood':8}
ELEMENT_LABELS={'fire':'Lửa','aqua':'Nước','elec':'Điện','wood':'Gỗ'}
ATTRIBUTE_BITS={'sword':0x200,'wind':2,'break':0x10}
ATTRIBUTE_LABELS={'sword':'Kiếm (Sword)','wind':'Gió (Wind)','break':'Phá (Break)'}


def element_mask(elements):
    if not isinstance(elements,list) or any(not isinstance(e,str) or e not in ELEMENT_BITS for e in elements) or len(set(elements))!=len(elements):
        raise ValueError('elements phải là danh sách không trùng gồm fire/aqua/elec/wood; [] là không hệ, null theo game')
    return sum(ELEMENT_BITS[e] for e in elements)


def element_row_bits(elements):return 0x200|(element_mask(elements)<<10)


def apply_assembly(profile,row,label):
    return f''' ldrh r0,[{row},#10]
 lsls r1,r0,#22
 bpl {label}
 lsrs r0,r0,#10
 movs r1,#15
 ands r0,r1
 strb r0,[{profile},#2]
{label}:
'''


def patch_source_assembly(source):
    """Opt-in code path only; old projects retain byte-identical assembly."""
    import re
    count=0
    # The shared native/source/phase wrappers use r4 profile and r7 row.
    def insert(match):
        nonlocal count
        count+=1
        return match.group()+apply_assembly('r4','r7',f'hit_element_done_{count}')
    source,n=re.subn(r' str r0,\[r4,#8\]\n(?= ldrh r5,\[r7,#10\]\n)',insert,source)
    if not n:raise ValueError('No reviewed hit-profile writer for element override')
    if 'capture_phase_snapshot:' in source:
        before=' bl capture_phase_baseline_address\n adds r7,#4\n'
        if source.count(before)!=1:raise ValueError('Phase element snapshot signature changed')
        source=source.replace(before,' bl capture_phase_baseline_address\n ldrb r3,[r7,#2]\n adds r7,#4\n',1)
        before=' bne capture_phase_snapshot_loop\n cmp r6,#0\n'
        if source.count(before)!=1:raise ValueError('Phase element snapshot loop changed')
        source=source.replace(before,' bne capture_phase_snapshot_loop\n subs r0,#28\n strb r3,[r0,#2]\n cmp r6,#0\n',1)
        before=' adds r5,r0,#0\n ldrh r0,[r7,#4]\n'
        if source.count(before)!=1:raise ValueError('Phase element restore signature changed')
        restore=''' adds r5,r0,#0
 ldrh r0,[r7,#6]
 lsls r0,r0,#22
 bpl capture_phase_restore_element_done
 ldrb r0,[r5,#2]
 strb r0,[r6,#2]
capture_phase_restore_element_done:
 ldrh r0,[r7,#4]
'''
        source=source.replace(before,restore,1)
    return source


def patch_authored_assembly(source):
    before=' str r0,[r5,#8]\n ldrh r0,[r6,#10]\n'
    if source.count(before)!=1:raise ValueError('Authored element profile writer changed')
    return source.replace(before,' str r0,[r5,#8]\n'+apply_assembly('r5','r6','authored_hit_element_done')+' ldrh r0,[r6,#10]\n',1)
