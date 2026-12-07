"""Native Bomblyzer metadata power; retain dynamic object/context semantics."""
import hashlib
from card_details import effective_metadata,stage_damage
from editor_core import verify_rom
COMPONENT='effect.native.bomblyzer_damage'
GUARDS=((0x215413c,324,'6cdc172af5c174734c966689402e07e7d706591bdae16c075a3218986b01c387'),
        (0x214df20,92,'f4a10305c55e21fe23b38eabd8c7ecaeab2e61905abb50a4779a3a2c499699eb'))


def source_guards(programs):
    if not any(p['family']=='bomblyzer' for p in programs):return []
    return [dict(address=a,bytes_hex=b,kind='native_bomblyzer_constructor_and_object_iteration') for a,b in SOURCE_GUARD_BYTES]


def render_sources(programs,source,hooks,phase_baselines=False):
    """Capture the native three-group/two-attempt loop, including misses.

    The copied-profile constructor still has the helper's saved outer R5
    (native object index) and LR (native object group) in its original frame.
    These are independent of accepted contacts and allocator success.
    """
    from native_source_program import row_source
    from native_captured_source import source_wrapper
    selected=[p for p in programs if p['family']=='bomblyzer']
    choices='';tables='';labels=[]
    for i,p in enumerate(selected):
        label=f'bomblyzer_program{i}_rows';labels.extend(f'{label}+{28*j}' for j in range(6))
        tables+='\n.align 2\n'+label+':\n'+''.join(row_source(h) for h in p['hits'])
        choices+=f''' ldr r0,={p['card_id']}
 cmp r6,r0
 bne bomblyzer_program{i}_next
 movs r0,#28
 muls r0,r7,r0
 ldr r7,={label}
 adds r7,r7,r0
 ldr r6,={p['card_id']<<16|37}
 b bomblyzer_store
bomblyzer_program{i}_next:
 b bomblyzer_pool{i}_end
.align 2
.ltorg
bomblyzer_pool{i}_end:
'''
    copy=next((h for h in hooks if h['address']==0x214df54),None)
    if copy and copy['symbol']!='trap_copied_profile':raise ValueError('Unknown native copied-profile constructor owner')
    # Both adapters read the original constructor frame. Share one pushed
    # frame and tail-chain its capture, rather than nesting another40 bytes.
    call=' ldr r4,=0x01ff83e0\n blx r4\n'
    if copy:hooks=[h for h in hooks if h is not copy]
    body='''.global bomblyzer_copied_profile
.thumb_func
bomblyzer_copied_profile:
 push {r0-r7,lr}
 sub sp,#4
 str r0,[sp]
'''+call+''' str r0,[sp,#4]
 str r1,[sp,#8]
 str r2,[sp,#12]
 str r3,[sp,#16]
 ldr r4,[sp,#20]
 ldr r5,[sp,#24]
 ldr r7,[sp,#44]
.global bomblyzer_caller_ready
bomblyzer_caller_ready:
 nop
 ldr r0,=0x02154243
 cmp r7,r0
 bne bomblyzer_done
 bl bomblyzer_parent_valid
 cmp r0,#0
 beq bomblyzer_done
 ldr r0,[r4]
 ldr r1,=0x0217e09c
 cmp r0,r1
 bne bomblyzer_done
 ldr r0,=0x134
 ldr r2,[r5,r0]
 ldr r0,=0x02000000
 cmp r2,r0
 blo bomblyzer_done
 ldr r0,=0x02400000-44
 cmp r2,r0
 bhi bomblyzer_done
 adds r0,r2,#0
 adds r0,#12
 ldr r1,[sp]
 cmp r0,r1
 bne bomblyzer_done
 ldrb r0,[r2,#1]
 cmp r0,#37
 bne bomblyzer_done
 ldrh r0,[r2,#10]
 cmp r0,#0
 bne bomblyzer_done
 ldrb r0,[r2,#13]
 cmp r0,#6
 bne bomblyzer_done
 ldr r7,[sp,#72]
 ldr r0,[sp,#76]
.global bomblyzer_native_iteration_ready
bomblyzer_native_iteration_ready:
 nop
 cmp r7,#2
 bhs bomblyzer_done
 ldr r1,=0x0215416d
 cmp r0,r1
 beq bomblyzer_group_ready
 ldr r1,=0x0215419f
 cmp r0,r1
 bne bomblyzer_group_last
 adds r7,#2
 b bomblyzer_group_ready
bomblyzer_group_last:
 ldr r1,=0x021541d1
 cmp r0,r1
 bne bomblyzer_done
 adds r7,#4
bomblyzer_group_ready:
 ldrh r6,[r2,#8]
'''+choices+''' b bomblyzer_done
bomblyzer_store:
 ldr r0,=source_capture_records
 movs r1,#32
 movs r2,#0
bomblyzer_find:
 ldr r3,[r0]
 cmp r3,r4
 beq bomblyzer_slot
 cmp r3,#0
 bne bomblyzer_next
 cmp r2,#0
 bne bomblyzer_next
 adds r2,r0,#0
bomblyzer_next:
 adds r0,#16
 subs r1,#1
 bne bomblyzer_find
 cmp r2,#0
 beq bomblyzer_done
 adds r0,r2,#0
bomblyzer_slot:
 str r4,[r0]
 str r5,[r0,#4]
 str r6,[r0,#8]
 str r7,[r0,#12]
'''+(' bl capture_phase_clear_slot\n' if phase_baselines else '')+'''.global bomblyzer_source_record_ready
bomblyzer_source_record_ready:
 nop
bomblyzer_done:
 add sp,#4
 pop {r0-r7,pc}
.align 2
.ltorg
.thumb_func
bomblyzer_parent_valid:
.global bomblyzer_parent_ready
bomblyzer_parent_ready:
 nop
 cmp r5,#0
 beq bomblyzer_parent_no
 ldr r0,=0x0218f7a4
 ldr r1,[r0]
 cmp r5,r1
 beq bomblyzer_parent_member
 ldr r1,[r0,#4]
 cmp r5,r1
 bne bomblyzer_parent_no
bomblyzer_parent_member:
 ldr r0,[r5]
 ldr r1,=0x0217d234
 cmp r0,r1
 bne bomblyzer_parent_no
 movs r0,#1
 bx lr
bomblyzer_parent_no:
 movs r0,#0
 bx lr
.align 2
.ltorg
'''+tables
    owned=next((h for h in hooks if h['address']==0x214dff0),None)
    wrapper=source_wrapper('bomblyzer',call_original=owned is None)
    if owned:
        wrapper=wrapper.replace(' adds r4,r0,#0\n',' adds r4,r0,#0\n bl '+owned['symbol']+'\n',1)
        hooks=[h for h in hooks if h is not owned]
    old=''' ldr r2,=0x021C18AC
 cmp r1,r2
 beq source_bomblyzer_anchor
 b source_bomblyzer_done
'''
    new=''' ldr r2,=0x0218f7a4
 ldr r3,[r2]
 cmp r1,r3
 beq source_bomblyzer_owner
 ldr r3,[r2,#4]
 cmp r1,r3
 bne source_bomblyzer_done
source_bomblyzer_owner:
 ldr r2,[r1]
 ldr r3,=0x0217d234
 cmp r2,r3
 beq source_bomblyzer_anchor
 b source_bomblyzer_done
'''
    assert old in wrapper;wrapper=wrapper.replace(old,new,1)
    if len(labels)>24:
        wrapper=wrapper.replace(' bne source_bomblyzer_done\n',' beq bomblyzer_owner_still_valid\n b source_bomblyzer_done\nbomblyzer_owner_still_valid:\n',1)
    selection=''.join(f' ldr r1,={label}\n cmp r7,r1\n bne bomblyzer_row_next{i}\n b bomblyzer_row_valid\nbomblyzer_row_next{i}:\n' for i,label in enumerate(labels))
    if len(labels)>24:
        for i in range(17,len(labels),18):
            marker=f'bomblyzer_row_next{i}:\n'
            selection=selection.replace(marker,marker+f' b bomblyzer_rows_pool{i}\n.align 2\n.ltorg\nbomblyzer_rows_pool{i}:\n',1)
    wrapper=wrapper.replace('source_bomblyzer_row:\n','source_bomblyzer_row:\n'+selection+' b source_bomblyzer_done\nbomblyzer_row_valid:\n',1)
    member=''.join(f' ldr r1,={label}\n cmp r0,r1\n bne bomblyzer_member_next{i}\n b bomblyzer_row_member_yes\nbomblyzer_member_next{i}:\n' for i,label in enumerate(labels))
    if len(labels)>24:
        for i in range(17,len(labels),18):
            marker=f'bomblyzer_member_next{i}:\n'
            member=member.replace(marker,marker+f' b bomblyzer_member_pool{i}\n.align 2\n.ltorg\nbomblyzer_member_pool{i}:\n',1)
    if copy:body=body.replace('bomblyzer_done:\n add sp,#4\n pop {r0-r7,pc}\n','bomblyzer_done:\n b trap_copied_after_copy\n',1)
    body+=wrapper+'''.global bomblyzer_row_member
.thumb_func
bomblyzer_row_member:
 push {r1,lr}
'''+member+''' movs r0,#0
 pop {r1,pc}
bomblyzer_row_member_yes:
 movs r0,#1
 pop {r1,pc}
.align 2
.ltorg
'''
    import re
    inverse={'beq':'bne','bne':'beq','blo':'bhs','bhi':'bls','bhs':'blo'};serial=[0]
    def relax(match):
        serial[0]+=1;label='bomblyzer_continue_'+str(serial[0])
        return f' {inverse[match[1]]} {label}\n b bomblyzer_done\n{label}:\n'
    body=re.sub(r'^ (beq|bne|blo|bhi|bhs) bomblyzer_done\n',relax,body,flags=re.M)
    hooks.extend([dict(address=0x214df54,original=0xea44f6aa,encoding='thumb_inline',symbol='bomblyzer_copied_profile'),
                  dict(address=0x214dff0,original=0x2138ea0,symbol='source_bomblyzer_wrapper')])
    return source+body,hooks

def native_values(data,card_id,entry):
    from native_composite import overlay8
    code=verify_rom(data)
    if code not in ('CRBJ','CRRJ') or entry.get('effect_donor',card_id)!=120 or entry.get('advanced'):
        raise ValueError('Native Bomblyzer parameters require donor120 without an action override')
    _,effect,power=effective_metadata(data,card_id,entry)
    if effect!=bytes.fromhex('0200002500000000'):raise ValueError('Native Bomblyzer effect changed')
    if code=='CRRJ':
        from native_rj_module import require_engine
        require_engine(data)
    else:
        b,_,o=overlay8(data)
        for address,size,digest in GUARDS:
            if hashlib.sha256(data[o+address-b:o+address-b+size]).hexdigest()!=digest:raise ValueError('Native Bomblyzer detonation/profile-copy ABI changed')
    return dict(donor_id=120,base_explosion_damage=power,native_signed_power=power if power<32768 else power-65536,
        source_count='Native eligible field-object count atuse time',native_handler_preserved=True)

def prepare_damage(data,project,card_id,value):
    if type(value) is not int or not 0<=value<=32767:raise ValueError('Bomblyzer base damage requires an integer from0to32767')
    current=native_values(data,card_id,project.get('cards',{}).get(str(card_id),{}))
    return stage_damage(project,[card_id],value),current

SOURCE_GUARD_BYTES=[(34947388,
  'f8b5071c25480025447912e02448866a301c0168096988472248311cf7f7a4fc301c0168496a8847011c381c00f042f86d1ca542ead319480025447f12e01848066c301c0168096988471748311cf7f78bfc301c0168496a8847011c381c00f029f86d1ca542ead310480025447d12e00b48866d301c0168096988470c48311cf7f772fc301c0168496a8847011c381c00f010f86d1ca542ead3f8bd38f8180218f818023cf8180254f8180258f818026cf8180238b584b00023051c00930c1c283000781b21221ce5f7b4fb4d218900685806224273281c2830027801a802700022427001224280695803220c310291218801811048291cebf7b0ff002802d001a9f9f76ffe281c283000782e23eb56010404200843211c0622e5f70ffe0748074900227f23c6f697fd034804210822e6f718fb04b038bd98f71802bc0810021e020000'),
 (34922272,
  '10b50a78041c28300270201c0a89543002804e204a88800022524878002801d0012000e000204f229200a0544868243aa1182022aaf644ea4e208000215a002901d1012121524e218900625a881c0931e284a28422520020605410bd'),
 (34767880, '201ca430022123f0e9fa201cbc30022123f0e4fa201cd430022123f0dffa201cec30022123f0dafa'),
 (34912740, '38b5051c0c1c0348291c1822bdf600ff2c7038bdb4360e02'),
 (34912764,
  'f8b5151c041c0e1c072d25d868197844c0880004001487443e003e000e000e000e000e000e000e000020617812e08200a2185768002f0cd02218127d954208d1381c016849698847201c391c00f02cf802e0401c8842ead3002120780ce08a00a3185a68002a06d15e60601805756078401c6070f8bd491c8142f0d36768381c016849698847201c391c00f00df82078401e8000201846602078401e201805756078401c6070f8bd10b5002244781ce09300c3185b68994216d14178491e417007e091004318996859608318597d521c197541788a42f4d38900002241184a6041784018027510bd521ca242e0d310bd'),
 (35115572, 'bdb01302bdb11302')]
