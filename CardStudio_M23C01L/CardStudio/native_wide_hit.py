"""One native Wide Wave source row in the allocated BA399 second phase.

The original source setup runs first. The wrapper checks actor+8 adjacency to
PLAYER, active custom-card identity and action type. Actor+8 is a mutable list
link, not ownership. Fields inherit independently; other allocation topologies
and generalized source provenance remain unaccepted.
This is a family adapter, not a generic handler for every native object.
"""
import re
from native_per_hit import assembly as vulcan_assembly, has_effect_overrides, validate_hit

HOOK = 0x02151c3c
ORIGINAL = 0x02138ea0
FAMILY = 'wide_wave'


def assembly(card_id, hit):
    validate_hit(hit)
    source = vulcan_assembly(card_id, [hit])
    selector = f''' ldr r0,=0x021C18AC
 ldrh r0,[r0,#0x26]
 cmp r0,#8
 bhi done
 movs r1,#{28 if has_effect_overrides([hit]) else 12}
 muls r0,r1,r0
 adr r1,hit_rows
 adds r7,r1,r0
'''
    if source.count(selector) != 1:
        raise ValueError('Native source row selector changed')
    source = source.replace(selector, ''' ldr r0,=0x0221D7A8
 ldrb r0,[r0,#1]
 cmp r0,#0x1a
 bne done
 adr r7,hit_rows
''')
    for name in ['_start', 'done', 'flags', 'hit_rows', 'effect_loop', 'effect_next','hit_element_done_1']:
        source = re.sub(r'\b'+name+r'\b', 'wide_hit_'+name, source)
    return source
