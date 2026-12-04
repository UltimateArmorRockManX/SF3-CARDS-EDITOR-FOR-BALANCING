"""Heavy Dawn:17 native gravity emissions, then one landing source.

Rows are native emission opportunities, not accepted-contact counts. Native
PLAYER->falling actor->gravity Slash anchors preserve immutable programme ID.
"""
DONORS={42:24,43:24,44:24,286:24}
DEFINITION=dict(root_allocation=0x0213ffb0,root_vtable=0x0217e1ec,child_allocation=0x0214f16c,setup=0x0214dff0,vtable=0x0217e09c,action=24,rows=18)
GUARDS=[(34865046, '4d20800028580f2101830320009001954122131c68680121f733c9f692ff041c03d0f8f710f90a482060002c08d04d229200aa58201c291c0c3202ab0ef0e5ff'), (34926496, '10b528310978041c28300170201c19885430018046218900101c61182022a9f610ea10bd'), (34926532, '10b5041c211cac305431eaf721fc9621201c0903b03001600d49201c4a1c0023e8f774f846218900201c61180022e9f755ff201ceaf70ef90649201ce8f784fb0548064900227f23cbf6c2fe10bd'), (34926628, '18b581b0041c217f002904d0012914d002295dd070e049218900625a521e6252615a002905d101223449131c2277e8f757f9201c00f06ef85ee0211cb0310a6832210903521a211cb0310a60211cb0310968002939dc2a495430eaf75bff002804d0201c01680969884745e0201c0021b0300160022020770f20a084201ceaf7c3f8201c283000782e23e356010404200843211c54310622eaf7dcfe194803210f22ebf7ebfb184814210090201c283054340078221c0023eaf748fc1348144900227f23cbf654fe16e000f023f813e0a08c401ea084a08c00280dd10023201c00932830221c00780b215432eaf72efc201c01680969884701b018bd'), (34926904, '18b585b0011c2831097802ac00222170627001216180a280e180802323726272021c54321288cc33628103220092019040684122baf6b4fe041c03d0e9f732f809482060002c0dd0201c02a9fef792fe122109010220625880061043605004201231605205b018bd'), (34927012, '10b5041ce9f760f8201c10bd10b5041ce9f75af8201c10bd')]

def context_guards(programs):
    return [dict(address=a,bytes_hex=b,kind='native_heavy_dawn_gravity_and_landing') for a,b in GUARDS] if any(p['family']=='heavy_dawn' for p in programs) else []

def heavy_dawn_source(programs,phase_baselines=False,shared_slash_owned=False):
    from native_parent_source import parent_source
    from native_captured_source import source_wrapper,RELEASE
    from native_source_program import ORIGINAL
    prefix='capture_heavy_dawn_child'
    selector=f''' push {{r0}}
 ldrb r0,[r5,#0x1c]
 cmp r0,#0
 bne {prefix}_falling
 movs r0,#0x49
 lsls r0,r0,#2
 ldrh r1,[r5,r0]
 cmp r1,#1
 blo {prefix}_invalid
 cmp r1,#14
 bhi {prefix}_invalid
 movs r0,#14
 subs r1,r0,r1
 b {prefix}_selected
{prefix}_falling:
 cmp r0,#1
 bne {prefix}_invalid
 movs r0,#0xb0
 ldr r1,[r5,r0]
 ldr r0,=0x96000
 cmp r1,r0
 beq {prefix}_fall0
 ldr r0,=0x64000
 cmp r1,r0
 beq {prefix}_fall1
 ldr r0,=0x32000
 cmp r1,r0
 bne {prefix}_invalid
 movs r1,#16
 b {prefix}_selected
{prefix}_fall0:
 movs r1,#14
 b {prefix}_selected
{prefix}_fall1:
 movs r1,#15
 b {prefix}_selected
{prefix}_invalid:
 pop {{r0}}
 b {prefix}_native
{prefix}_selected:
 pop {{r0}}
'''
    source,hooks=parent_source('heavy_dawn',programs,phase_baselines,definition=DEFINITION,selector_assembly=selector)
    wrapper=source_wrapper('heavy_dawn_root',vtable=DEFINITION['root_vtable'])
    marker='source_heavy_dawn_root_row:\n';assert wrapper.count(marker)==1
    source+=wrapper.replace(marker,marker+' adds r7,#252\n adds r7,#224\n')
    hooks.append(dict(address=0x0214eff2,original=ORIGINAL,symbol='source_heavy_dawn_root_wrapper'))
    hooks.extend(dict(address=a,original=RELEASE,symbol='source_capture_release') for a in [0x0214f1a8,0x0214f1b4])
    if shared_slash_owned:hooks=[h for h in hooks if h['address']!=0x0214dff0]
    else:hooks.extend(dict(address=a,original=RELEASE,symbol='source_capture_release') for a in [0x0214e160,0x0214e16c])
    return source,hooks
