"""Reuse the persistent baseline adapter with a guarded native motion-state selector.

The native object's lifetime/contact cache and movement stay unchanged. Rows
select by native motion state, not by successful contact count or host frames.
"""
from native_kogarashi_source import phase_source as collision_epoch_template,VTABLE,INIT,UPDATE


def phase_source(family,definition):
    if (family,definition['source_rows']) not in [('shuriken',3),('dancing_blade',5),('death_scythe',4),('ice_spinning',12),('smile_coin',4)]:raise ValueError('Unmapped native motion-state contract')
    source,_=collision_epoch_template()
    selector=''' ldrh r0,[r4,#0x24]
 cmp r0,#1
 blo source_kogarashi_update_done
 cmp r0,#30
 bhi source_kogarashi_update_done
 movs r0,#0x46
 lsls r0,r0,#2
 ldr r1,[r4,r0]
source_kogarashi_epoch_ready:
 cmp r1,#5
 bhi source_kogarashi_update_done
 movs r6,#5
 subs r6,r6,r1
'''
    replacement=''' ldrb r1,[r4,#0x1c]
source_kogarashi_epoch_ready:
 cmp r1,#2
 bhi source_kogarashi_update_done
 adds r6,r1,#0
'''
    if family=='dancing_blade':
        replacement=''' ldrh r1,[r4,#0x24]
source_kogarashi_epoch_ready:
 cmp r1,#1
 blo source_kogarashi_update_done
 cmp r1,#5
 bhi source_kogarashi_update_done
 movs r6,#5
 subs r6,r6,r1
'''
    if family=='ice_spinning':
        replacement=''' ldrh r1,[r4,#0x26]
source_kogarashi_epoch_ready:
 cmp r1,#1
 blo source_kogarashi_update_done
 cmp r1,#12
 bhi source_kogarashi_update_done
 movs r6,#12
 subs r6,r6,r1
'''
    if family=='smile_coin':
        replacement=''' movs r0,#0x49
 lsls r0,r0,#2
 ldrh r1,[r4,r0]
source_kogarashi_epoch_ready:
 cmp r1,#3
 bhi source_kogarashi_update_done
 movs r6,#3
 subs r6,r6,r1
'''
    if family=='death_scythe':
        replacement=''' ldrb r1,[r4,#0x1c]
source_kogarashi_epoch_ready:
 cmp r1,#1
 bls source_kogarashi_narrow
 cmp r1,#2
 beq source_kogarashi_expanded
 cmp r1,#3
 bne source_kogarashi_update_done
 ldrh r1,[r4,#0x26]
 cmp r1,#0
 bne source_kogarashi_update_done
 movs r6,#3
 b source_kogarashi_selected
source_kogarashi_expanded:
 ldrh r1,[r4,#0x26]
 cmp r1,#1
 blo source_kogarashi_update_done
 cmp r1,#2
 bhi source_kogarashi_update_done
 movs r6,#3
 subs r6,r6,r1
 b source_kogarashi_selected
source_kogarashi_narrow:
 movs r6,#0
source_kogarashi_selected:
'''
    if source.count(selector)!=1:raise ValueError('Persistent phase template selector changed')
    source=source.replace(selector,replacement)
    if family=='smile_coin':
        start=source.index('.thumb_func\nsource_kogarashi_phase_init:');end=source.index('.thumb_func\nsource_kogarashi_phase_update:',start)
        source=source[:start]+source[end:]
    source=source.replace('source_kogarashi_','source_'+family+'_').replace('source_'+family+'_epoch_ready','source_'+family+('_counter_ready' if family in ('dancing_blade','ice_spinning','smile_coin') else '_state_ready'))
    for old,new in [(VTABLE,definition['vtable']),(INIT|1,definition['initialization']|1),(UPDATE|1,definition['update']|1)]:
        source=source.replace('='+str(old)+'\n','='+str(new)+'\n')
    hooks=[dict(address=definition['initialization_pointer'],original=definition['initialization'],symbol='source_'+family+'_phase_init',encoding='thumb_pointer'),
        dict(address=definition['update_pointer'],original=definition['update'],symbol='source_'+family+'_phase_update',encoding='thumb_pointer')]
    return source,hooks[1:] if family=='smile_coin' else hooks
