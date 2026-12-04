"""Native flame propagation: immutable cast cell and per-cell hit profiles.

Machine Flame and Daba Flame retain their own action/kind/branch parameters.
Both use the same root allocator, child allocator, constructor and hit setup.
Twelve rows represent three columns at forward depths1..4, not spawn counts.
"""
DONORS={**{c:58 for c in [51,52,53,289]},**{c:48 for c in [211,212,213,313]}}
DEFINITION=dict(root_allocation=0x0216d336,root_vtable=0x021808b0,child_allocation=0x021607b0,
    setup=0x021605ba,vtable=0x021808b0,actions=[48,58],rows=12,propagate_origin_cell=True)
GUARDS=[
    (0x0216d274,'70b584b0051c0c1c2748291c032200f04ff8061c45d0281c00952830017800a801714d2080002858032180783ff72cef00a841715421695655222e238171a956eb56c918c171111cdf3169580c310391002c04d0012c11d0022c0dd018e0df32a9588a781149895c017202214172142181720321c1720be005214171012200a802720421417214218172c27208013254301c00a9f3f7d0f8281c311c0222c9f74dfc04b070bdc046'),
    (0x0216d324,'10b582b00092019148685123012141229b009cf6cffd041c03d0caf74dff02482060201c02b010bdb0081802'),
    (0x021604ac,'10b5041c4e2208689200a050201c0b792830037048796085201ccb88543003800b7a901d23544b7ad01d23548b7a101d2354501dcb7a203a2354c868a118202297f678ef4e2189006158201c0022d6f759fb10bd'),
    (0x02160500,'10b5041c4f208000215ca184411c615ce184011d615c401d2154201c211cac305431d9f777f9608d81002b484158201cb03001602e216356618d201cb4308a00264900688958264a59434118201cb4300160608d23490301c958d258201c0023d6f7b6fd608d01011f484158002904d00022201c131cd6f7c5fe608d01011b484158002904d0201c00220123d6f7bafe608d032801d005280ad115490220625c104205d002208243625401202431605446218900201c61180022d8f771fc0d49605c012806d1081c2438225c022024391043605410bdc046'),
    (0x02160674,'38b584b0041c4248215c00297dd0c01f2058002802d10020009000e00094201c2830007800aa55211071608d50715420205690712e2023566556ea302018eb18d3710b1cea33e35c5b1e53720b1ce733e35c93720b1ce833'),
    (0x02160788,'70b582b0051c0e1c0620072130567156d9f772fa002819d003200090019551236868012141229b00a9f692fb041c03d0d7f710fd06482060002c07d0201c311cfff770fe05208001295c215402b070bdb0081802'),
    (0x02160840,'10b5041cd7f712fd201c10bd10b5041cd7f70cfd201c10bd'),
]

def context_guards(programs):
    return [dict(address=a,bytes_hex=b,kind='native_flame_propagation_parameter_path') for a,b in GUARDS] if any(p['family']=='flame' for p in programs) else []

def flame_source(programs,phase_baselines=False):
    from native_parent_source import parent_source
    from native_captured_source import source_wrapper
    source,hooks=parent_source('flame',programs,phase_baselines,definition=DEFINITION)
    prefix='source_flame';choices=''
    def fail(condition,label):
        inverse={'bne':'beq','bhi':'bls','blo':'bhs','beq':'bne'}[condition]
        return f' {inverse} {prefix}_{label}_ok\n b {prefix}_done\n{prefix}_{label}_ok:\n'
    for index,p in enumerate(programs):
        label=prefix+f'_cell_program{index}'
        choices+=f''' ldrh r1,[r5,#10]
 ldr r2,={p['card_id']}
 cmp r1,r2
 bne {label}_next
 ldrb r1,[r5,#8]
 cmp r1,#{p['action_type']}
'''+fail('bne',f'action{index}')+f''' ldr r6,=capture_flame_program{index}_rows
 b {prefix}_cell_matched
{label}_next:
'''
        if len(programs)>8:choices+=f' b {label}_pool_end\n.align 2\n.ltorg\n{label}_pool_end:\n'
    geometry=f''' adds r5,r0,#0
{choices} b {prefix}_done
{prefix}_cell_matched:
 movs r0,#0x55
 ldrb r1,[r4,r0]
 ldrb r2,[r5,#9]
 movs r3,#7
 ands r3,r2
 subs r1,r1,r3
 movs r3,#8
 tst r2,r3
 beq {prefix}_positive
 rsbs r1,r1,#0
{prefix}_positive:
 cmp r1,#1
'''+fail('blo','depth_low')+''' cmp r1,#4
'''+fail('bhi','depth_high')+''' movs r0,#0x54
 ldrb r0,[r4,r0]
 cmp r0,#2
'''+fail('bhi','column')+f''' subs r1,#1
 movs r2,#3
 muls r1,r2,r1
 adds r0,r0,r1
.global {prefix}_cell_index_ready
{prefix}_cell_index_ready:
 movs r1,#28
 muls r0,r1,r0
 adds r7,r6,r0
 str r7,[r5,#12]
'''
    wrapper=source_wrapper('flame');marker=prefix+'_row:\n'
    assert wrapper.count(marker)==1
    source=source.replace(wrapper,wrapper.replace(marker,marker+geometry))
    return source,hooks
