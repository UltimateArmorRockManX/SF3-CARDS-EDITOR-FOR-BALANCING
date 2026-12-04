"""Typed parent allocation with an explicit native emitter ordinal register.

The captured root's explicit factory anchor and immutable program identity are
copied into each allocated child. Neither list links nor contact counts select
rows. Guarded contracts use Anger Fire r4 or Meteor controller pattern byte+A4.
"""
DEFINITIONS={'anger_fire':dict(root_allocation=0x02140eca,root_vtable=0x021817a0,
    child_allocation=0x0216b70e,setup=0x02162e2a,vtable=0x02180f10,
    action=56,rows=3,donors=[54,55,56,290]),
    'kesa_pasa':dict(root_allocation=0x021412b2,root_vtable=0x021824f4,
        child_allocation=0x0217241a,setup=0x02171ec4,vtable=0x0218244c,
        action=79,rows=3,donors=[226,227,228,318],native_snapshot=True,
        native_counter_call_rows=dict(caller_stack_offset=92,initial_caller=0x02172391,
            update_caller=0x021723c1,counter_offset=0x26,reverse_from=3)),
    'meteor':dict(root_allocation=0x02154292,root_vtable=0x0217f430,child_allocation=0x02153e2a,setup=0x02156fc4,vtable=0x0217f900,
        action=20,rows=9,donors=[26,27,281],pattern_slot_offset=0xa4,guards=[
            (0x2154280,'38b582b00321051c0091019568684122a823b5f621fe041c03d0e2f703fb09482060002c0bd0291c4d2328319b00eb582a1c0978201c54320c33fff733fd02b038bdc04630f41702'),
            (0x2153d24,'10b5041c28300170201c1188543084340180191c0248221c2023b5f6a5fd10bdb4360e0210b5041c211cff22a4310a70211c0822a5310a7000f02ef8002809d10548064900227f23c7f612f8201c01680969884710bdc046bc081002b901000010b5041ca18c491ea184a18c002911d100f012f8201ca5300078411e201ca5300170201ca5300078002803d1201c01680969884710bd000010b58cb0041c0621a18400f045f802a9088009881e48814201d1002036e006a802a9e5f729fd06993222002092030391079004922e216156089b4a43991a059102210903099102a908844122131c042003a98877201c28300078e733c877201c84300b9003200090019460680121b6f655f8041c03d0e4f7d3f906482060002c03d0201c03a903f0a1f801200cb010bd80ff000000f91702f8b5051c2c1c1e4f0c26a434281ca4300078082803d22078401c207003e0291ca43100200870291ca43109782f2028564900795641430120411a00a8017055202b562e202a56281ca430007840003918012008565043191800a84170291c28310978084b281c00aaa8f630ec002802d000a80088f8bd761ec8d10348f8bdc0461ca71702ee1f000180ff000010b5041ce2f760fd201c10bd10b5041ce2f75afd201c10bd'),
            (0x2156f88,'38b5051cac300c1cdff7ecff46208000211c28180c31dff7e5ff281ca169dc3001604920a18b800000222950a07fa884281ce17f28300170216a281ce1f76cff281ce2f725f938bd38b54922051c9200ab5814225a431b4901238c1889586268e0f772f8a168002904d0227c281c0023e0f784f9e168002904d0627c281c0123e0f77cf9618a002904d00f4800227f23c3f6bcfe281c291c5430ac31e2f716fc4621281c89005c306918e2f70ffc46218900281caa8c6918d035ac302b1ce2f7b3ff38bde8a81702bc08100210b5041c217f002904d001291ed002293bd04be0ac30211cd031021c32f782ee201c211c5430ac31e2f7eafb201c5c30e2f764fea08c401ea084a08c002835d101202077201ce2f7c7f82fe0e2f7baf8201c0121e2f752f800280ad1211c28310978221c134b201c5432a5f630eb002807d0201c00f020f8201c01680969884714e0022020770520a084201cac30211cd031021c32f746eea08c401ea084a08c002803d1201c016809698847201ce0f72ff910bd2210000030b585b0041c492080002058052826d800187844c0880004001487440a00cc000a00540054000e010023201c00932830221c007806215432e2f714fc4a48702100227f23c3f620fe211c2831221c0978201c54321023a5f6deea002800d180e0221c28342378414804215432e2f73ef877e0211c02a85431e2f756fb3c48552103903c4802aa0090201c283000780023e2f78afb384805210622e3f77bfb492189006058032806d12f48702100227f23c3f6eafd05e02c48fa3100227f23c3f6e3fd211c28310978221c201c54321023a5f6a0ea002844d0221c28342378234804215432e2f702f83be00320009001944122131c60680221cb33b2f667fe051c03d0dff769fe1d482860002d07d054340023281c0621221c0093fcf78bfb1248174900227f23c3f6affd1ae0211c02a85431e2f7f9fa0e48283403900d4855210090207802aa0023e2f72efb0a4805210622e3f71ffb0448702100227f23c3f693fd05b030bdc046bc081002088a180200d0fdffdca8170298f7180230f31702ce01000010b5041ce0f7eaff201c10bd10b5041ce0f7e4ff201c10bd'),
            (0x217a71c,'ff0400040104ff0300030103ff0200020102'),
            (0x217a8e8,'2403011000000000ac050210000000000000e900'),
        ])}


from native_stealth_laser_source import DEFINITION as STEALTH_LASER
DEFINITIONS['stealth_laser']=STEALTH_LASER
from native_dummy_spider_source import DEFINITION as DUMMY_SPIDER
DEFINITIONS['dummy_spider']=DUMMY_SPIDER


DEFINITIONS['kesa_pasa']['guards']=[(34869912, '38b582b0051c4d20800028580321c1730091019568684122a423c8f611fe041c03d0f5f7f3fa07482060002c08d04d2080002b58201c9a78291c0c3331f01cf802b038bdf4241802'), (35070736, 'f8b50c1c051c201c28300178281c28300170201c0168161c89691f1c8847291c54310880301c03213af7e6ef0806000e6885281c211c0022c4f732fc8435381c291c202286f644e8f8bd'), (35070812, '10b5041c211c543100f074f82f202056411c201c54300170552021562e20205640000918201c55300170211c201c543100f024f80220e08410bd'), (35070872, '10b5041ca18c491ea184a18c002915d15422a3562f22a256211c54319b1a221c5432137000f00cf8e08c401ee084e08c002803d1201c01680969884710bd'), (35070936, '30b587b0051c2830027802a802706a8d427009884122131c4180291c8431069100210171052141710221c1803220800304900f48012105900320009001956868ef3397f65dfd041c08d0c5f7dbfe09482060462080002018a1f63cfc002c03d0201c02a9fff722fd0220a88407b030bd'), (35069572, '38b5041c221c0b78283213704a786285221c4b88543213804b230a799b00e2501a1c4d79083aa5501a1fcd88103ba550221c8d68b0321560ca68e25009690022c6f7ecff201cc7f7')]

def context_guards(families=None):
    result = [dict(address=a,bytes_hex=b,kind='native_parent_emitter_contract') for a,b in [
        (0x02140eb8,'38b582b00321051c0091019568684122a823'),
        (0x02140ece,'041c03d0f5f7e7fc08482060002c09d04d2080002b58201c1a1c9b78291c0c322af063fb02b038bdc046a0171802'),
        (0x0216b5b8,'f8b50c1c051c201c28300178281c28300170201c0168171c89691e1c8847291c5431088008482022215c02200140281ca43001603006000e68858435381c291c8cf6f2eef8bdc04621010000'),
        (0x0216b604,'10b5041c552162562e2161565218211c55310a70002100f029f8201ca4300068002804d1201c01680969884710bd0420a0840220e08410bd'),
        (0x0216b63c,'10b5041ca18c491ea184a18c002910d10421a184e28c0321891a00f00bf8e08c401ee084e08c002803d1201c01680969884710bd'),
        (0x0216b670,'38b588b0051c55200c1c2d49285602aa0b5750702f2154206956285659434018107000201056cef7c9fa002810d1281c016809698847e88c01283ed0214954200a572f21695628565143411802a8017004a802a9cef7b6f82e2029562d20069a4843101a06900a2080030590281c2830017802a80171688d032141f708ed4122131c491d02a8417102218171281c8430079003200090019568680121e733'),
        (0x0216b712,'041c03d0ccf761fd07482060002c03d0201c03a9f7f75bfb08b038bdc04670b2170271b21702100f1802'),
        (0x02162de0,'38b50c1c2178051c2830017060786885a078a8844620a178800029500020e884281c6168ac300160281ca168b0300160281ce168b4300160281c291c5430ac31d6f718fd2169281c0022'),
        (0x0217b270,'0001ff')]] if families is None or 'anger_fire' in families else []
    if families and 'meteor' in families:
        result.extend(dict(address=a,bytes_hex=b,kind='native_parent_emitter_contract') for a,b in DEFINITIONS['meteor']['guards'])
    if families and 'kesa_pasa' in families:
        result.extend(dict(address=a,bytes_hex=b,kind='native_parent_counter_and_saved_frame_contract') for a,b in DEFINITIONS['kesa_pasa']['guards'])
    if families and 'stealth_laser' in families:
        result.extend(dict(address=a,bytes_hex=b,kind='native_parent_emitter_contract') for a,b in DEFINITIONS['stealth_laser']['guards'])
    if families and 'dummy_spider' in families:
        result.extend(dict(address=a,bytes_hex=b,kind='native_parent_emitter_contract') for a,b in DEFINITIONS['dummy_spider']['guards'])
    return result


def parent_source(family,programs,phase_baselines=False,definition=None,selector_assembly=None):
    from native_captured_source import allocation_wrapper,source_wrapper,ALLOCATOR
    from native_source_program import ORIGINAL
    d=DEFINITIONS[family] if definition is None else definition;prefix='capture_'+family+'_child'
    spatial=d.get('propagate_origin_cell',False)
    if any(p['family']!=family or p['action_type'] not in d.get('actions',[d.get('action')]) or p['source_rows']!=d['rows'] for p in programs):
        raise ValueError('Unsupported typed parent source contract')
    source=allocation_wrapper(family,programs,phase_baselines,controller=True,origin_cell=spatial)
    selector=' movs r1,#0\n' if spatial else ' ldr r1,[sp,#36]\n'
    if 'remaining_counter_offset' in d:
        selector=f' ldrh r1,[r5,#{d["remaining_counter_offset"]}]\n.global {prefix}_counter_ready\n{prefix}_counter_ready:\n movs r2,#{d["remaining_counter_initial"]}\n subs r1,r2,r1\n'
    if 'pattern_slot_offset' in d:
        selector=f' movs r1,#{d["pattern_slot_offset"]}\n ldrb r1,[r5,r1]\n.global {prefix}_pattern_ready\n{prefix}_pattern_ready:\n'
    def native_if(condition,label):
        inverse={'beq':'bne','bne':'beq','bhs':'blo'}[condition]
        return f' {inverse} {prefix}_{label}_continue\n b {prefix}_native\n{prefix}_{label}_continue:'
    if 'ordinal_stack_offset' in d:selector=f' ldr r1,[sp,#{d["ordinal_stack_offset"]}]\n'
    if selector_assembly is not None:selector=selector_assembly
    call_rows=d.get('native_counter_call_rows')
    if call_rows:
        rule=call_rows
        selector=f''' ldr r1,[sp,#{rule['caller_stack_offset']}]
.global {prefix}_caller_ready
{prefix}_caller_ready:
 ldr r2,={rule['initial_caller']}
 cmp r1,r2
 beq {prefix}_initial_row
 ldr r2,={rule['update_caller']}
 cmp r1,r2
 beq {prefix}_update_row
 b {prefix}_native
{prefix}_initial_row:
 movs r1,#0
 b {prefix}_selected_row
{prefix}_update_row:
 ldrh r1,[r5,#{rule['counter_offset']}]
.global {prefix}_counter_ready
{prefix}_counter_ready:
 cmp r1,#1
 blo {prefix}_invalid_counter
 cmp r1,#2
 bls {prefix}_valid_counter
{prefix}_invalid_counter:
 b {prefix}_native
{prefix}_valid_counter:
 movs r2,#{rule['reverse_from']}
 subs r1,r2,r1
{prefix}_selected_row:
'''
    choices=''
    for index,p in enumerate(programs):
        label=f'{prefix}_program{index}'
        row_check=f''' adds r2,r1,#0
 movs r3,#{d['rows']}
{label}_scan_rows:
 cmp r0,r2
 beq {label}_valid_row
 adds r2,#28
 subs r3,#1
 bne {label}_scan_rows
 b {prefix}_native
{label}_valid_row:
 adds r0,r1,#0
 ldrb r2,[r6,#8]
 cmp r2,#{p['action_type']}
{native_if('bne',f'origin_action{index}')}
''' if spatial else f' cmp r0,r1\n{native_if("bne",f"row{index}")}\n'
        choices+=f''' ldr r0,={p['card_id']}
 cmp r7,r0
 bne {label}_next
 ldr r0,[r6,#12]
 ldr r1,=capture_{family}_program{index}_rows
{row_check.rstrip()}
 b {prefix}_matched
{label}_next:
'''
        if (spatial or selector_assembly is not None) and len(programs)>8:choices+=f' b {label}_pool_end\n.align 2\n.ltorg\n{label}_pool_end:\n'
    clear=' bl capture_phase_clear_slot\n' if phase_baselines else ''
    action_check='' if spatial else f' ldrb r0,[r6,#8]\n cmp r0,#{d["action"]}\n{native_if("bne","action")}\n'
    source+=f'''.global {prefix}_allocation,{prefix}_matched,{prefix}_ordinal_ready,{prefix}_native,{prefix}_anchor_ready
.thumb_func
{prefix}_allocation:
 push {{r0-r7,lr}}
 sub sp,#20
 ldr r4,[sp,#56]
 str r4,[sp]
 ldr r5,[sp,#60]
 str r5,[sp,#4]
 movs r0,#0
 str r0,[sp,#8]
 str r0,[sp,#12]
 str r0,[sp,#16]
 cmp r5,#0
{native_if('beq','nonzero')}
 ldr r6,=source_capture_records
 movs r1,#32
{prefix}_find_parent:
 ldr r0,[r6]
 cmp r0,r5
 beq {prefix}_parent
 adds r6,#16
 subs r1,#1
 bne {prefix}_find_parent
 b {prefix}_native
{prefix}_parent:
 ldr r0,[r5]
 ldr r1,={d['root_vtable']}
 cmp r0,r1
{native_if('bne','vtable')}
 ldr r0,[r6,#4]
 ldr r1,=0x021C18AC
{prefix}_anchor_ready:
 cmp r0,r1
{native_if('bne','anchor')}
{action_check} ldrh r7,[r6,#10]
{choices} b {prefix}_native
{prefix}_matched:
{selector} cmp r1,#{d['rows']}
{native_if('bhs','ordinal')}
{prefix}_ordinal_ready:
 movs r2,#28
 muls r2,r1,r2
 adds r0,r0,r2
 str r0,[sp,#16]
 ldr r0,[r6,#4]
 str r0,[sp,#8]
 ldr r0,[r6,#8]
 lsls r1,r1,#8
 orrs r0,r1
 str r0,[sp,#12]
{prefix}_native:
 ldr r0,[sp,#20]
 ldr r1,[sp,#24]
 ldr r2,[sp,#28]
 ldr r3,[sp,#32]
 ldr r4,={ALLOCATOR|1}
 blx r4
 push {{r0-r3}}
 cmp r0,#0
 beq {prefix}_return
 ldr r1,[sp,#32]
 cmp r1,#0
 beq {prefix}_return
 adds r4,r0,#0
 ldr r0,=source_capture_records
 movs r1,#32
 movs r2,#0
{prefix}_find_slot:
 ldr r3,[r0]
 cmp r3,r4
 beq {prefix}_slot
 cmp r3,#0
 bne {prefix}_next_slot
 cmp r2,#0
 bne {prefix}_next_slot
 adds r2,r0,#0
{prefix}_next_slot:
 adds r0,#16
 subs r1,#1
 bne {prefix}_find_slot
 cmp r2,#0
 beq {prefix}_return
 adds r0,r2,#0
{prefix}_slot:
 str r4,[r0]
{clear} ldr r1,[sp,#24]
 str r1,[r0,#4]
 ldr r1,[sp,#28]
 str r1,[r0,#8]
 ldr r1,[sp,#32]
 str r1,[r0,#12]
{prefix}_return:
 pop {{r0-r3}}
 add sp,#20
 add sp,#16
 pop {{r4-r7,pc}}
.align 2
.ltorg
'''
    if call_rows:
        source=source.replace(f'{action_check} ldrh r7,[r6,#10]\n',f'{action_check} ldrh r7,[r6,#10]\n adds r0,r5,#0\n.global {prefix}_parent_ready\n{prefix}_parent_ready:\n nop\n',1)
        source=source.replace(f' str r1,[r0,#12]\n{prefix}_return:',f' str r1,[r0,#12]\n.global {prefix}_record_ready\n{prefix}_record_ready:\n nop\n{prefix}_return:',1)
    source+=source_wrapper(family,native_snapshot=d.get('native_snapshot',False))
    return source,[dict(address=d['root_allocation'],original=ALLOCATOR,symbol='capture_'+family+'_allocation'),
        dict(address=d['child_allocation'],original=ALLOCATOR,symbol=prefix+'_allocation'),
        dict(address=d['setup'],original=ORIGINAL,symbol='source_'+family+'_wrapper')]
