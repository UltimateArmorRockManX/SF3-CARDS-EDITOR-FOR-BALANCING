"""Versioned type95 source capture for both typed scene PLAYER instances.

Omitting owner_scope retains the legacy compiled image. New scoped programmes
bind the actual constructor parent and its current descriptor, including attacks
transferred by Betrayal. Other programme roots retain their original guards.
"""
import re

SCOPE='scene_players'


def required(programs):
    return any(p.get('owner_scope')==SCOPE for p in programs)


def validate_scope(program):
    if 'owner_scope' not in program:return
    from native_type95_source import DEFINITIONS
    if program['owner_scope']!=SCOPE or program['family'] not in DEFINITIONS or program.get('source_identity')!='captured_factory':
        raise ValueError('Scene PLAYER source scope requires a captured type95 family')


def context_guards(programs):
    if not required(programs):return []
    return [dict(address=0x217d234,bytes_hex='bdb01302bdb11302',kind='native_scene_PLAYER_type_identity')]


def render(source,programs):
    if not required(programs):return source
    from native_type95_source import DEFINITIONS
    selected=[p for p in programs if p['family'] in DEFINITIONS]
    for p in programs:validate_scope(p)
    before=' ldr r0,=0x021c18ac\n cmp r5,r0\n'
    assert source.count(before)==1
    source=source.replace(before,' adds r0,r5,#0\n bl scene_source_owner_valid\n cmp r0,#1\n',1)
    before=' ldr r0,=0x0221d7a8\n cmp r6,r0\n beq type95_root_descriptor\n b type95_root_native\n'
    assert source.count(before)==1
    source=source.replace(before,''' ldr r0,=0x02000000
 cmp r6,r0
 bhs scene_source_descriptor_low
 b type95_root_native
scene_source_descriptor_low:
 ldr r0,=0x02400000-44
 cmp r6,r0
 bls type95_root_descriptor
 b type95_root_native
''',1)
    # A scoped programme must not silently broaden older programmes sharing
    # its module. Their original local PLAYER and descriptor guards remain.
    for n,p in enumerate(selected):
        if p.get('owner_scope')==SCOPE:continue
        marker=f' ldr r7,=type95_program{n}_rows\n b type95_root_matched\n'
        assert source.count(marker)==1
        source=source.replace(marker,f''' ldr r0,=0x021c18ac
 cmp r5,r0
 bne type95_program{n}_root_next
 ldr r0,=0x0221d7a8
 cmp r6,r0
 bne type95_program{n}_root_next
'''+marker,1)
    changed=[0]
    def function(match):
        name=match['name'];body=match['body']
        if not (name.startswith(('type95_','source_type95_')) or 'gmeteor' in name or name in ('source_slash_wrapper','capture_phase_find_record')):
            return match[0]
        if name=='capture_phase_find_record':
            old=' ldr r2,[r1,#4]\n ldr r3,=0x021C18AC\n cmp r2,r3\n'
            assert body.count(old)==1
            # This scanner is a leaf function. Preserve its caller LR before
            # introducing a call, and retain the record pointer in r1.
            body=body.replace(old,''' ldr r2,[r1,#4]
 push {r0,lr}
 adds r0,r2,#0
 bl scene_source_owner_valid
 cmp r0,#1
 pop {r0,r3}
 mov lr,r3
''',1);changed[0]+=1
        # These values come from immutable captured-root records, never an
        # object's previous-list link. The helper preserves r1/r2 and flags
        # are evaluated before restoring any saved record pointer.
        pattern=r'( ldr r0,\[r[67],#4\]\n) ldr r1,=0x021[cC]18[aA][cC]\n cmp r0,r1\n'
        body,count=re.subn(pattern,r'\1 bl scene_source_owner_valid\n cmp r0,#1\n',body);changed[0]+=count
        pattern=r'( ldr r1,\[r[06],#4\]\n) ldr r2,=0x021[cC]18[aA][cC]\n cmp r1,r2\n'
        def owner_r1(m):
            return m[1]+' push {r0}\n adds r0,r1,#0\n bl scene_source_owner_valid\n cmp r0,#1\n pop {r0}\n'
        body,count=re.subn(pattern,owner_r1,body);changed[0]+=count
        return match['header']+name+':\n'+body
    pattern=r'(?P<header>\.thumb_func\n)(?P<name>[A-Za-z_][A-Za-z_0-9]*):\n(?P<body>.*?)(?=\.thumb_func\n|\Z)'
    source=re.sub(pattern,function,source,flags=re.S)
    assert changed[0]>=1
    return source+HELPER


HELPER='''.global scene_source_owner_valid
.thumb_func
scene_source_owner_valid:
 push {r1,r2,lr}
 cmp r0,#0
 beq scene_source_owner_bad
 ldr r1,=0x0218f7a4
 ldr r2,[r1]
 cmp r0,r2
 beq scene_source_owner_member
 ldr r2,[r1,#4]
 cmp r0,r2
 bne scene_source_owner_bad
scene_source_owner_member:
 ldr r1,[r0]
 ldr r2,=0x0217d234
 cmp r1,r2
 bne scene_source_owner_bad
 movs r0,#1
 pop {r1,r2,pc}
scene_source_owner_bad:
 movs r0,#0
 pop {r1,r2,pc}
.align 2
.ltorg
'''
