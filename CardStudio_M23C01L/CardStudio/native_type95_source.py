"""Scoped type95 root -> explicit native profile pointer -> Slash lineage.

Only explicitly reviewed overlay/row contracts are admitted. Dynamic overlays remain
native; shared addresses never imply equivalent implementations. Root identity
is captured at its overlay8 constructor call and retained by each child.
"""
DEFINITIONS = {
    'meteor_of_crimson':dict(selector=19,overlay=101,root_call=0x0214e8a2,
                         root_vtable=0x0219bc90,rows=2,donors=[206],
                         primary_tail=dict(vtable=0x02182df8,caller=0x02176029,
                           identity='native_parent',parent_chain_vtables=[0x02182d50],
                           row_counter=dict(offset=0x118,bytes=1,subtract=1),
                           apply_after_init=dict(pointer=0x02182e48,original=0x02175fd8))),
    'light_of_saint':dict(selector=43,overlay=102,root_call=0x0214ee7e,
                         root_vtable=0x0219b748,rows=5,donors=[396],
                         child_caller=0x0215d373,leaf_parent_vtable=0x02180500,
                         profile_offset=0x12c,persistent_slash_epochs=True,
                         controller_context=dict(caller=0x0219b553,parent_sp=52)),
    'torrent_wave':dict(selector=42,overlay=93,root_call=0x0214ee4a,
                         root_vtable=0x0219bd88,rows=15,donors=[395],
                         child_caller=0x0219b90b,leaf_parent_vtable=0x0219be10,
                         native_typed_role_rows=True,saved_controller_rows=True,
                         controller_context=dict(caller=0x0219b5d3,parent_sp=56,initial_y_sp=69)),
    'flying_impact':dict(selector=33,overlay=62,root_call=0x0214ebda,
                         root_vtable=0x0219b708,rows=28,donors=[394],
                         child_caller=0x0219b5df,native_typed_role_rows=True,
                         native_counter_source='leaf_packet',native_counter_offset=9,
                         native_counter_bytes=1,native_counter_signed=True,native_counter_reverse_from=26),
    'gemini_thunder':dict(selector=34,overlay=68,root_call=0x0214ec10,
                         root_vtable=0x0219b9a8,rows=2,donors=[391],
                         child_caller=0x0219b889,native_phase_byte_offset=0xf5,
                         native_phase_rows={27:0,23:1},native_typed_role_rows=True),
    'rogue_break':dict(selector=35,overlay=85,root_call=0x0214ec48,
                         root_vtable=0x0219bac0,rows=2,donors=[392],
                         child_caller=0x0219b8a3,additional_child_callers=[0x0219b8cf],
                         native_phase_byte_offset=0xf5,native_phase_rows={15:0,47:1},native_typed_role_rows=True,
                         native_overlay_mutable_ranges=[(0x0219baa0,0x18)]),
    'avalanche_drum':dict(selector=40,overlay=76,root_call=0x0214ed4e,
                         root_vtable=0x0219b648,rows=15,donors=[393],native_typed_role_rows=True,
                         primary_tail=dict(vtable=0x02180f10,caller=0x02162e2f,
                            identity='root_profile',profile_offset=0xf8,
                            row_counter=dict(offset=0x26,bytes=2,reverse_from=5,column_stride=3))),
    'g_meteor_laser':dict(selector=17,overlay=89,root_call=0x0214e836,
                         root_vtable=0x0219b808,rows=56,donors=[201],
                         external_leaf_adapter='gmeteor',persistent_slash_groups=True),
    'pain_hell_flame':dict(selector=41,overlay=92,root_call=0x0214ed82,
                         root_vtable=0x0219b708,rows=12,donors=[397],
                         primary_tail=dict(vtable=0x021813cc,caller=0x021655ef,
                            identity='root_profile',profile_offset=0xf4,
                            row_counter=dict(offset=0x118,bytes=1,subtract=1))),
    'noised_wizard': dict(selector=45,overlay=None,root_call=0x0214ef24,
                         root_constructor=0x0217011c,root_profile_argument=3,
                         root_vtable=0x02181fb4,child_caller=0x021703f7,
                         rows=1,donors=[108,109,110,308],single_source=True),
    'wing_blade': dict(selector=16,overlay=79,root_call=0x0214ee14,
                      root_vtable=0x0219c188,child_caller=0x0214dfb9,
                      rows=11,donors=[196],native_typed_role_rows=True,root_stack_arguments=1,
                      additional_child_callers=[0x0219bec1],direct_leaf_row=10,
                      wrapped_child_callers={0x0219bf61:0,0x0219bfb3:1}),
    'ox_tackle': dict(selector=18,overlay=96,root_call=0x0214e86e,
                     root_vtable=0x0219ba2c,child_caller=0x0214dfb9,
                     rows=1,donors=[204],single_source=True,
                     native_overlay_mutable_ranges=[(0x0219ba00,0x2c)],
                     wrapped_child_callers={0x0219b8c5:0}),
    'sirius': dict(selector=14,overlay=95,root_call=0x0214e802,
                  root_vtable=0x0219b8e0,rows=8,donors=[193,194,195,374],persistent_tail_epochs=True,
                  native_overlay_mutable_ranges=[(0x0219b8c0,12)],
                  primary_tail=dict(vtable=0x02182124,caller=0x021709f5,
                                    identity='native_parent',phase_group_setup='source_sirius_setup')),
    'yeti_blizzard': dict(selector=29,overlay=72,root_call=0x0214eac0,
                  root_vtable=0x0219b668,rows=6,donors=[324,325,326,375],
                  primary_tail=dict(vtable=0x0217f900,caller=0x02156fc9,setup_call=0x02156fc4,
                                    identity='root_profile',profile_offset=0xf8,
                                    row_counter=dict(offset=0x26,bytes=2,reverse_from=6))),
    'condor_geograph': dict(selector=23,overlay=61,root_call=0x0214e980,
                  root_vtable=0x0219b648,rows=9,donors=[330,331,332,377],
                  primary_tail=dict(vtable=0x02180f10,caller=0x02162e2f,setup_call=0x02162e2a,
                                    identity='root_profile',profile_offset=0xf4,
                                    row_counter=dict(offset=0x24,bytes=2))),
    'heal_wizard': dict(selector=46,overlay=None,root_call=0x0214ef5a,
                         root_constructor=0x021704b8,root_profile_argument=3,
                         root_vtable=0x0218203c,child_caller=0x021707f7,
                         rows=1,donors=[111,112,113,309],single_source=True),
    'phantom_black': dict(selector=10,overlay=54,root_call=0x0214e6e4,
                         root_vtable=0x0219b6c8,child_caller=0x021614ff,
                         rows=3,donors=[181,182,183,370],
                         parameter_controller=dict(parameter_offset=0x12c,index_offset=0x11a,
                                                   vtable=0x02180c70)),
    'moon_disaster': dict(selector=12,overlay=106,root_call=0x0214e754,
                         root_vtable=0x0219b928,rows=3,donors=[187,188,189,372],
                         primary_tail=dict(vtable=0x02180f10,caller=0x02162e2f,
                           identity='saved_root',saved_root_offset=64,setup_call=0x02162e2a,
                           outer_caller_offset=68,outer_caller=0x0219b7e5,
                           row_counter=dict(offset=0x118,bytes=1))),
    'club_strong': dict(selector=2,overlay=46,root_call=0x0214e536,
                         root_vtable=0x0219b828,rows=32,donors=[157,158,159,362],persistent_tail_groups=True,
                         primary_tail=dict(vtable=0x0217ffd4,caller=0x0215a08d,
                           identity='root_profile',profile_offset=0xf4,phase_group_setup='source_club_setup',
                           row_frame=dict(caller_offset=124,fixed_caller=0x0219b56b,
                             indexed_caller=0x0219b5cb,index_offset=112,index_count=3,row_base=1,row_stride=232))),
    'queen_virgo': dict(selector=3,overlay=47,root_call=0x0214e572,
                         root_vtable=0x0219b608,rows=6,donors=[160,161,162,363],
                         primary_tail=dict(vtable=0x02180458,caller=0x0215c65f,
                           identity='root_profile',profile_offset=0xf4,profile_saved_offset=32,
                           row_actor=dict(offset=0x121,bytes=1))),
    # The historical internal jack_corvus family below denotes Ophiuca's
    # selector27. Keep its published identity; selector8 is the Corvus raven.
    'corvus_raven': dict(selector=8,overlay=67,root_call=0x0214e674,
                         root_vtable=0x0219b548,rows=15,donors=[163,164,165,364],
                         primary_tail=dict(vtable=0x0218112c,caller=0x021640e1,
                           identity='root_profile',profile_offset=0xf4,row_actor_cell=True,
                           apply_after_init=dict(pointer=0x0218117c,original=0x02164164))),
    'leo_kingdom_gx': dict(selector=38,overlay=104,root_call=0x0214ece4,
                         root_vtable=0x0219b7e8,child_caller=0x0219b6ad,
                         rows=12,donors=[388],persistent_slash_epochs=True),
    'spade_magnet': dict(selector=0, overlay=39, root_call=0x0214e4be,
                         root_vtable=0x0219b93c, child_caller=0x0219b75f,
                         rows=2, donors=[151,152,153,360]),
    'diamond_ice': dict(selector=1, overlay=42, root_call=0x0214e4f8,
                       root_vtable=0x0219b788, child_caller=0x0219b641,
                       rows=3, donors=[154,155,156,361]),
    'ox_fire': dict(selector=6,overlay=52,root_call=0x0214e5de,
                    root_vtable=0x0219b94c,child_caller=0x0219b7a1,
                    rows=15,donors=[172,173,174,367],native_cell_rows=True),
    'cygnus_wing': dict(selector=7,overlay=80,root_call=0x0214e63a,
                       root_vtable=0x0219b774,child_caller=0x0219b5f7,
                       rows=15,donors=[175,176,177,368],native_cell_rows=True,
                       native_overlay_mutable_ranges=[(0x0219b760,12)]),
    'burai': dict(selector=11,overlay=71,root_call=0x0214e71e,
                         root_vtable=0x0219bbf4,child_caller=0x0219b99f,
                         rows=4,donors=[184,185,186,371],native_counter_offset=0x26,
                         native_overlay_mutable_ranges=[(0x0219bbe0,12)]),
    'cancer_bubble': dict(selector=24,overlay=64,root_call=0x0214e9b8,
                         root_vtable=0x0219b780,child_caller=0x0219b50b,
                         rows=1,donors=[339,340,341,380],single_source=True),
    'b_ice_hammer': dict(selector=20,overlay=55,root_call=0x0214e8d8,
                         root_vtable=0x0219bb28,child_caller=0x0219b6b9,
                         rows=1,donors=[354,355,356,385],single_source=True),
    'strong_swing': dict(selector=22,overlay=59,root_call=0x0214e948,
                         root_vtable=0x0219b9a8,child_caller=0x0219b7c5,
                         rows=10,donors=[357,358,359,386],native_counter_offset=0x26,native_counter_reverse_from=9),
    'brachio_wave': dict(selector=31,overlay=91,root_call=0x0214eb6e,
                         root_vtable=0x0219b7e8,child_caller=0x0219b655,
                         rows=1,donors=[327,328,329,376],single_source=True,profile_offset=0xf8),
    'axis_jet': dict(selector=21,overlay=56,root_call=0x0214e910,
                         root_vtable=0x0219bb28,child_caller=0x0219b499,
                         rows=15,donors=[351,352,353,384],native_cell_rows=True),
    'origa_general': dict(selector=26,overlay=66,root_call=0x0214ea26,
                         root_vtable=0x0219b828,child_caller=0x0219b64b,
                         rows=15,donors=[342,343,344,381],native_cell_rows=True),
    'wolf_forest': dict(selector=9,overlay=97,root_call=0x0214e6ae,
                         root_vtable=0x0219ba88,child_caller=0x0219b92b,
                         rows=2,donors=[178,179,180,369],native_phase_byte_offset=0xf5,
                         native_phase_rows={2:0,1:1}),
    'acid_ace': dict(selector=15,overlay=78,root_call=0x0214edbe,
                         root_vtable=0x0219bba8,child_caller=0x0219ba17,
                         rows=1,donors=[169,170,171,366],single_source=True),
    'libra_balance': dict(selector=25,overlay=65,root_call=0x0214e9f2,
                         root_vtable=0x0219b888,child_caller=0x0219b747,
                         additional_child_callers=[0x0219b777],rows=4,donors=[345,346,347,382],
                         native_timer_call_rows=dict(offset=0x24,timer_bases={1:0,9:2})),
    'gemini_spark': dict(selector=28,overlay=69,root_call=0x0214ea8c,
                         root_vtable=0x0219be08,child_caller=0x0219bce3,
                         rows=2,donors=[336,337,338,379],nested_controller=True,
                         leaf_parent_vtable=0x0219be90,leaf_source_row=1),
    'pegasus_magic_gx': dict(selector=37,overlay=90,root_call=0x0214ecb0,
                         root_vtable=0x0219b968,child_caller=0x0219b7f7,
                         rows=1,donors=[387],single_source=True,profile_offset=0xf8),
    'dragon_sky_gx': dict(selector=39,overlay=73,root_call=0x0214ed1a,
                         root_vtable=0x0219b6a8,child_caller=0x0219b563,
                         rows=10,donors=[389],profile_offset=0xf8,
                         native_counter_offset=0x119,native_counter_bytes=1,
                         native_counter_reverse_from=9),
    'apollo_flame': dict(selector=13,overlay=105,root_call=0x0214e78c,
                         root_vtable=0x0219bd48,rows=1,donors=[190,191,192,373],profile_offset=0xf8,
                         primary_tail=dict(vtable=0x0219bdd0,caller=0x0219b653,
                                           identity='root_profile',profile_offset=0xf8)),
    'jack_corvus': dict(selector=27,overlay=63,root_call=0x0214ea58,
                         root_vtable=0x0219b7c8,rows=1,donors=[333,334,335,378],
                         primary_tail=dict(vtable=0x0219b7c8,caller=0x0219b0d3,
                                           identity='root_self')),
    'gorgon_eye': dict(selector=36,overlay=70,root_call=0x0214ec7c,
                         root_vtable=0x0219b608,rows=1,donors=[390],profile_offset=0xf8,
                         primary_tail=dict(vtable=0x0219b690,caller=0x0219b47b,
                                           identity='root_profile',profile_offset=0xf8)),
    'crown_thunder': dict(selector=30,overlay=74,root_call=0x0214eaf6,
                         root_vtable=0x0219b6a8,rows=5,donors=[348,349,350,383],
                         primary_tail=dict(vtable=0x0219b730,caller=0x0219b559,
                                           identity='root_profile',profile_offset=0xf4,
                                           row_counter=dict(offset=0x118,bytes=4))),
    'grave_joker': dict(selector=4,overlay=75,root_call=0x0214e5a8,
                         root_vtable=0x0219b7a8,rows=4,donors=[166,167,168,365],
                         child_caller=0x0219b63b,root_leaf_source_row=3,
                         primary_tail=dict(vtable=0x0218127c,caller=0x02164ab3,
                           identity='root_profile',profile_offset=0xf4,
                           row_frame=dict(caller_offset=68,fixed_caller=0x0219b52b,
                             indexed_caller=0x0219b58f,index_offset=60,index_count=2,row_base=1))),
}
DONORS = {c:(name,95,d['rows']) for name,d in DEFINITIONS.items() for c in d['donors']}
PROFILE_COPY_HOOK = 0x0214df4c
PROFILE_COPY_ORIGINAL = 0x3a246848


def context_guards(programs):
    if not any(p['family'] in DEFINITIONS for p in programs):return []
    result=[dict(address=a, bytes_hex=b, kind='native_type95_explicit_profile_lineage') for a,b in [
        (0x0214e40c,'78b583b0041c00f0affd4d20800021584a892e2a'),
        (0x0214df20,'10b50a78041c28300270201c0a89543002804e204a88800022524878002801d0012000e000204f229200a0544868243a'),
    ]]
    if any(DEFINITIONS.get(p['family'],{}).get('controller_context') for p in programs):
        result.append(dict(address=0x021381dc,bytes_hex='10b5041cfef780fe054802212060201c2d3001704520034980002150201c10bd',kind='native_controller_initializer_creator_frame'))
    if any(p['family']=='gemini_spark' for p in programs):
        result.extend(dict(address=a,bytes_hex=b,kind='native_typed_child_registration_frame') for a,b in [
            (0x02136bb0,'70b5161c0c1c311c051c00f00bf80448211c'),
            (0x02136bc6,'a9197431087070bdc046'),
            (0x02162de0,'38b50c1c2178051c2830017060786885a078a8844620a178800029500020e884281c6168ac300160281ca168b0300160281ce168b4300160281c291c5430ac31d6f718fd2169281c0022'),
            (0x02162e2e,'38bd38b5'),
        ])
    if any(DEFINITIONS.get(p['family'],{}).get('primary_tail') for p in programs):
        result.extend(dict(address=a,bytes_hex=b,kind='native_source_setup_tail_frame') for a,b in [
            (0x02138ea0,'70b5051c4320800028580c1c161c'),
            (0x02138ee4,'311cfdf72bf9281c00f080fc70bd'),
        ])
    native_leaf_guards={
        'meteor_of_crimson':[(0x02175bdc,'f8b50c1c051c1f1c9446002c03d1016809698847f8bd206828300178281c28300170666846208000331c2a18042118785b1c1070521c491ef9d147208000331d2a18032603cb03c2761efbd1186810602189281c543001804e21e06889006850227c081d2a544a1d6046a854881d2f54285c002801d1002000e004201d3968542168281c0022c0f7a5fff8bd'),(0x02175f14,'70b5051c0c1c03d0002a01d0002b04d1281c01680969884770bd201c28300178281c283001701188281c5430018046218900181c6e1804220178401c3170761c521ef9d1472080001b1d2a18032603cb03c2761efbd1186800a910604e200a7c80002a54097d401c00222954281c211cc0f714fe70bd0000'),(0x02175fd8,'10b5041c211cac305431c3f717fc4e218900615c201c01238a002b4989580022c1f76af8201cc1f7f7fb2849201c01220023c1f77bf901222549201c131cc1f775f946218900201c61180022c2f73cff432080002258002a03d091680b3808439060432080002258002a04d00620116a0002084310621748215c00290bd12d382058002807d00278802111430170026a114911430162201c0021fdf7d9fe201c0121fdf7d5fe201cc3f7caf8201c00229c300270201c0121f43001804520074980002150a28410bd'),(0x02175da0,'f0b583b0051c5430008802ae0024308001274ce0291c28310978274b281c02aa86f6aeec002844d0281c611cc0f798ff002802d0006f062830d1281c611cc0f7f9fe00203056f157c3f734ff002825d00320009001954122131c68680121fb3394f66af8061c03d0c2f7e8f913483060002e1ed04f239b00e85c291c02aa0090981c285c243beb180190301c00f072f8281c311c621cc0f7bbfe0ae0012031562e20285608187070601c0006040e052cb0d303b0'),(0x02136d00,'401874300078c100014840587047c046')],
        'g_meteor_laser':[(0x0216b13c,'70b50c1c051c161c002c01d0002e04d1281c01680969884770bd201c28300178281c2830'),
            (0x0216b1a0,'38b5051c1c1c03d101680969884738bdfff7c4ff2a1c231cf432042118785b1c1070521c491ef9d12b1c241df833032203cc03c3'),
            (0x0216b48c,'38b584b0041c1d48215c042934d2201c5430008800aa4d1c10802e2161560123'),
            (0x0216b4c8,'201cf4300290108890810e480322d4f75ffe051c0cd001a9e2f71efd12210901081c6a581738104368500d201e3168520348215c491c2154')],
        'pain_hell_flame':[(0x02165584,'f8b50c1c051c1f1c002c03d1016809698847f8bd'),
            (0x021655e0,'3068391c1860281c0022d3f759fc281c0421fef73ffd'),
            (0x02164074,'432292008058002800d0c1707047'),
            (0x02139218,'432189004158002902d001202c3108707047')],
        'noised_wizard':[(0x0217011c,'f8b50c1c051c201c28300178281c28300170201c0168161c'),
            (0x02170398,'38b588b0041c0221f5300170201c28300078')],
        'wing_blade':[(0x0214dfac,'70b5051c161c1c1cfff7b4ff002c02d0218805482952')],
        'ox_tackle':[(0x0214dfac,'70b5051c161c1c1cfff7b4ff002c02d0218805482952')],
        'sirius':[(0x021708d8,'38b50c1c051c206828300178281c283001704e208000a168'),
            (0x021709e6,'46218900201c61180022c8f756fa201cc8f70ffc201c00f0'),
            (0x02170d34,'a08c401ea084a08c002800d046e10120211ca084'),
            (0x02170e58,'15200001215c082909d3e18c491ee184e18c002901d10020ece0002121541520'),
            (0x02136d00,'401874300078c100014840587047c046fcf81802')],
        'yeti_blizzard':[(0x02156f88,'38b5051cac300c1cdff7ecff46208000211c28180c31dff7e5ff281ca169dc3001604920a18b800000222950a07fa884281ce17f28300170216a281ce1f76cff')],
        'condor_geograph':[(0x02162de0,'38b50c1c2178051c2830017060786885a078a884')],
        'avalanche_drum':[(0x02162de0,'38b50c1c2178051c2830017060786885a078a884')],
        'heal_wizard':[(0x021704b8,'f8b50c1c051c201c28300178281c28300170201c0168161c'),
            (0x02170790,'30b585b0011c0922f5310a704b22111cb9314252011c2831')],
        'phantom_black':[(0x02161228,'f8b5141c002901d0002c03d1016809698847f8bd002b00d1'),
            (0x021614b0,'10b5041c1448411c225c615c8a4222d2211c54310a88011c'),
            (0x021614fa,'ecf711fd0248215c491c215410bd1a010000')],
        'moon_disaster':[(0x02162de0,'38b50c1c2178051c2830017060786885a078a884'),
            (0x02162e2e,'38bd38b5')],
        'club_strong':[(0x0215a00c,'38b5051c081c2830141c0278281c2830'),
            (0x0215a048,'21680420085e462189006850081c227e14302a54081c627e15302a54'),
            (0x0215a1ec,'10b54b49041c615c00290cd1211c494b54310022dcf75efd'),
            (0x0215a2ba,'a08c401ea084a08c002826d14b208000205c002804d1201c01680969884710bd201cdef7a6ff432080002058002801d0dcf7d7f84b208000215c491e2154401c205ca08409e0')],
        'queen_virgo':[(0x0215c598,'0fb4f0b58bb00e1c051c1f1c149c002e'),
            (0x0215c610,'10a92c540a7d011c08316a54002a01d1002100e00121401c29543b1c'),
            (0x0215c18c,'1220032100012954281c28300078def759f8002804d012200001295c891c2954')],
        'corvus_raven':[(0x02164084,'0fb470b50c1c051c1e1c002c03d1'),
            (0x021640cc,'281c0e49d8300160f434281c211c0022d4f7e0fe281c0421fff7c6ff432080002958002901d01e2048834720012180002954')],
    }
    for family,ranges in native_leaf_guards.items():
        if any(p['family']==family for p in programs):
            result.extend(dict(address=a,bytes_hex=b,kind='native_typed_leaf_constructor_and_role') for a,b in ranges)
    return result


def type95_source(programs, phase_baselines=False, shared_slash_owned=False,shared_primary_setup=None,shared_tail_setups=None):
    from native_source_program import row_source, ORIGINAL
    from native_captured_source import source_wrapper
    selected = [p for p in programs if p['family'] in DEFINITIONS]
    if not selected:return '',[]
    clear = ' bl capture_phase_clear_slot\n' if phase_baselines else ''
    root_choices = ''
    leaf_choices = ''
    rows = ''
    for n,p in enumerate(selected):
        d=DEFINITIONS[p['family']];label=f'type95_program{n}'
        root_choices += f''' ldr r0,={p['card_id']}
 ldrh r1,[r6,#8]
 cmp r0,r1
 bne {label}_root_next
 ldrh r0,[r6,#10]
 cmp r0,#{d['selector']}
 bne {label}_root_next
 ldr r0,[r4]
 ldr r1,={d['root_vtable']}
 cmp r0,r1
 bne {label}_root_next
 ldr r7,={label}_rows
 b type95_root_matched
{label}_root_next:
'''
        if d.get('external_leaf_adapter')=='gmeteor':
            from native_gmeteor_source import grouped_rows
            rows+=grouped_rows(label,p['hits'])
            root_choices+=f' b {label}_root_pool_end\n.align 2\n.ltorg\n{label}_root_pool_end:\n'
            continue
        if d.get('primary_tail') and 'root_leaf_source_row' not in d:
            if d.get('persistent_tail_groups'):
                from native_club_source import grouped_rows
                rows+=grouped_rows(label,p['hits'])
            elif d.get('persistent_tail_epochs'):
                from native_per_hit import FLAG_FIELDS,effect_rows
                mask=sum(bit for key,bit in FLAG_FIELDS.items() if any(h.get(key) is not None for h in p['hits']))
                effects=0
                for hit in p['hits']:effects|=effect_rows(hit)[0]
                rows += '.align 2\n'+label+'_rows:\n'+f'.word {mask}\n.hword {int(any(h.get("power") is not None for h in p["hits"]))},{effects}\n'+''.join(row_source(h) for h in p['hits'])
            else:rows += '.align 2\n'+label+'_rows:\n'+''.join(row_source(h) for h in p['hits'])
            root_choices += f' b {label}_root_pool_end\n.align 2\n.ltorg\n{label}_root_pool_end:\n'
            continue
        ordinal = f''' movs r0,#0xf5
 ldrb r0,[r5,r0]
 cmp r0,#13
 beq {label}_row0
 cmp r0,#12
 bne type95_leaf_done
 movs r1,#1
 b {label}_row_ready
{label}_row0:
 movs r1,#0
''' if p['family']=='spade_magnet' else f''' ldrb r0,[r5,#0x1d]
 cmp r0,#4
 bne type95_leaf_done
 ldrh r0,[r5,#0x24]
 cmp r0,#17
 beq {label}_row0
 cmp r0,#21
 beq {label}_row1
 cmp r0,#25
 bne type95_leaf_done
 movs r1,#2
 b {label}_row_ready
{label}_row1:
 movs r1,#1
 b {label}_row_ready
{label}_row0:
 movs r1,#0
'''
        # Branches to common exits can exceed Thumb conditional range in a
        # large programme list, so each programme has a bounded local exit.
        ordinal=ordinal.replace('bne type95_leaf_done',f'beq {label}_ordinal_continue0\n b type95_leaf_done\n{label}_ordinal_continue0:',1) if p['family']=='spade_magnet' else ordinal
        if p['family']=='diamond_ice':
            ordinal=ordinal.replace('bne type95_leaf_done',f'beq {label}_ordinal_state\n b type95_leaf_done\n{label}_ordinal_state:',1)
            ordinal=ordinal.replace('bne type95_leaf_done',f'beq {label}_ordinal_timer\n b type95_leaf_done\n{label}_ordinal_timer:',1)
        if d.get('native_cell_rows'):
            ordinal=f''' bl type95_native_cell_ordinal
 cmp r1,#15
 blo {label}_cell_valid
 b type95_leaf_done
{label}_cell_valid:
'''
        if 'native_counter_offset' in d:
            offset=d['native_counter_offset'];width=d.get('native_counter_bytes',2)
            assert width in (1,2) and 0<=offset<=0xffff and offset%width==0
            load=(f' ldrh r1,[r5,#{offset:#x}]\n' if width==2 and offset<=62 else
                  f" ldr r0,={offset:#x}\n {'ldrb' if width==1 else 'ldrh'} r1,[r5,r0]\n")
            if d.get('native_counter_source')=='leaf_packet':
                assert width==1 and d.get('native_counter_signed') and 0<=offset<=255
                load=f' ldr r0,[sp,#8]\n movs r1,#{offset}\n ldrsb r1,[r0,r1]\n'
            ordinal=f'''{load}\
.global {label}_counter_ready
{label}_counter_ready:
 cmp r1,#{d['rows']}
 blo {label}_{p['family']}_ordinal
 b type95_leaf_done
{label}_{p['family']}_ordinal:
'''
            if 'native_counter_reverse_from' in d:
                initial=d['native_counter_reverse_from'];assert 0<=initial<=255
                ordinal=ordinal.replace(f'{label}_counter_ready:\n',f'{label}_counter_ready:\n movs r0,#{initial}\n subs r1,r0,r1\n',1)
        if d.get('single_source') or d.get('persistent_slash_epochs'):ordinal=' movs r1,#0\n'
        if 'root_leaf_source_row' in d:ordinal=f" movs r1,#{d['root_leaf_source_row']}\n"
        if 'leaf_source_row' in d:ordinal=f" movs r1,#{d['leaf_source_row']}\n"
        if 'native_phase_byte_offset' in d:
            offset=d['native_phase_byte_offset'];mapping=d['native_phase_rows']
            assert 0<=offset<=255 and sorted(mapping.values())==list(range(d['rows']))
            assert all(0<=phase<=255 for phase in mapping)
            ordinal=f''' movs r0,#{offset:#x}
 ldrb r1,[r5,r0]
.global {label}_phase_ready
{label}_phase_ready:
'''
            for phase,row in mapping.items():
                ordinal+=f' cmp r1,#{phase}\n beq {label}_phase{phase}\n'
            ordinal+=' b type95_leaf_done\n'
            for phase,row in mapping.items():
                ordinal+=f'{label}_phase{phase}:\n movs r1,#{row}\n b {label}_row_ready\n'
        if d.get('saved_controller_rows'):
            ordinal=f''' movs r0,#9
 ldrsb r1,[r6,r0]
 ldr r2,[sp,#8]
 ldrsb r2,[r2,r0]
 subs r1,r1,r2
.global {label}_wave_ready
{label}_wave_ready:
 cmp r1,#5
 blo {label}_wave_valid
 b type95_leaf_done
{label}_wave_valid:
 movs r0,#3
 muls r1,r0,r1
 ldr r0,[sp,#40]
 adds r0,#1
.global {label}_column_ready
{label}_column_ready:
 cmp r0,#3
 blo {label}_column_valid
 b type95_leaf_done
{label}_column_valid:
 adds r1,r1,r0
'''
        if 'native_timer_call_rows' in d:
            rule=d['native_timer_call_rows'];offset=rule['offset'];timers=rule['timer_bases']
            assert 0<=offset<=62 and offset%2==0 and len(d['additional_child_callers'])==1
            assert sorted(base+role for base in timers.values() for role in range(2))==list(range(d['rows']))
            ordinal=f''' ldrh r1,[r5,#{offset:#x}]
.global {label}_timer_ready
{label}_timer_ready:
'''
            for timer,base in timers.items():
                assert 0<=timer<=255
                ordinal+=f' cmp r1,#{timer}\n beq {label}_timer{timer}\n'
            ordinal+=' b type95_leaf_done\n'
            for timer,base in timers.items():
                ordinal+=f'{label}_timer{timer}:\n movs r1,#{base}\n b {label}_timer_matched\n'
            ordinal+=f'''{label}_timer_matched:
 ldr r0,[sp,#44]
.global {label}_role_ready
{label}_role_ready:
 ldr r2,={d['child_caller']}
 cmp r0,r2
 beq {label}_row_ready
 adds r1,#1
'''
        if d.get('parameter_controller'):
            c=d['parameter_controller']
            ordinal=f''' ldr r2,[sp,#8]
 ldr r0,={c['parameter_offset']}
 subs r2,r2,r0
 ldr r0,[r2]
.global {label}_controller_vtable_ready
{label}_controller_vtable_ready:
 ldr r1,={c['vtable']}
 cmp r0,r1
 beq {label}_controller_valid
 b type95_leaf_done
{label}_controller_valid:
 ldr r0,={c['index_offset']}
 ldrb r1,[r2,r0]
.global {label}_counter_ready
{label}_counter_ready:
 cmp r1,#{d['rows']}
 blo {label}_controller_index_valid
 b type95_leaf_done
{label}_controller_index_valid:
'''
        if d.get('wrapped_child_callers'):
            direct=(f" ldr r0,[sp,#44]\n ldr r1,={d['additional_child_callers'][0]}\n cmp r0,r1\n bne {label}_wrapped_entry\n movs r1,#{d['direct_leaf_row']}\n b {label}_row_ready\n{label}_wrapped_entry:\n" if 'direct_leaf_row' in d else '')
            ordinal=direct+f''' ldr r0,[sp,#28]
.global {label}_wrapped_parent_ready
{label}_wrapped_parent_ready:
 cmp r0,r5
 beq {label}_wrapped_parent_valid
 b type95_leaf_done
{label}_wrapped_parent_valid:
 ldr r0,[sp,#60]
.global {label}_wrapped_caller_ready
{label}_wrapped_caller_ready:
'''
            for caller,row in d['wrapped_child_callers'].items():
                ordinal+=f' ldr r1,={caller}\n cmp r0,r1\n beq {label}_wrapped_row{row}\n'
            ordinal+=' b type95_leaf_done\n'
            for row in d['wrapped_child_callers'].values():
                ordinal+=f'{label}_wrapped_row{row}:\n movs r1,#{row}\n b {label}_row_ready\n'
        caller_guard=f''' ldr r0,[sp,#44]
 ldr r1,={d['child_caller']}
 cmp r0,r1
 beq {label}_leaf_caller
'''
        for caller in d.get('additional_child_callers',[]):
            caller_guard+=f' ldr r1,={caller}\n cmp r0,r1\n beq {label}_leaf_caller\n'
        leaf_table=f"{label}_rows+{d['leaf_source_row']*28}" if 'leaf_source_row' in d else f'{label}_rows'
        reset_table=f' ldr r7,={label}_rows\n' if 'leaf_source_row' in d else ''
        leaf_choices += f''' ldr r0,={leaf_table}
 cmp r7,r0
 bne {label}_leaf_next
{reset_table} ldr r0,[r5]
 ldr r1,={d.get('leaf_parent_vtable',d['root_vtable'])}
 cmp r0,r1
 beq {label}_leaf_vtable
 b type95_leaf_done
{label}_leaf_vtable:
{caller_guard} b type95_leaf_done
{label}_leaf_caller:
{ordinal}{label}_row_ready:
.global {label}_ordinal_ready
{label}_ordinal_ready:
 str r1,[sp]
 movs r0,#28
 muls r1,r0,r1
 adds r7,r7,r1
 b type95_leaf_matched
{label}_leaf_next:
 b {label}_pool_end
.align 2
.ltorg
{label}_pool_end:
'''
        header=''
        if d.get('persistent_slash_epochs'):
            from native_per_hit import FLAG_FIELDS,effect_rows
            mask=sum(bit for key,bit in FLAG_FIELDS.items() if any(h.get(key) is not None for h in p['hits']))
            effects=0
            for hit in p['hits']:effects|=effect_rows(hit)[0]
            header=f'.word {mask}\n.hword {int(any(h.get("power") is not None for h in p["hits"]))},{effects}\n'
        rows += '.align 2\n'+label+'_rows:\n'+header+''.join(row_source(h) for h in p['hits'])
        root_choices += f' b {label}_root_pool_end\n.align 2\n.ltorg\n{label}_root_pool_end:\n'
    source = f'''.global type95_root_wrapper,type95_root_matched,type95_root_record_ready,type95_leaf_matched,type95_leaf_record_ready
.thumb_func
type95_root_wrapper:
 push {{r4-r7,lr}}
 sub sp,#20
 str r0,[sp]
 str r1,[sp,#4]
 str r2,[sp,#8]
 str r3,[sp,#12]
 adds r4,r0,#0
 adds r5,r1,#0
 ldr r0,=0x021c18ac
 cmp r5,r0
 beq type95_root_anchor
 b type95_root_native
type95_root_anchor:
 cmp r4,#0
 bne type95_root_nonzero
 b type95_root_native
type95_root_nonzero:
 movs r0,#0x4d
 lsls r0,r0,#2
 ldr r6,[r5,r0]
 ldr r0,=0x0221d7a8
 cmp r6,r0
 beq type95_root_descriptor
 b type95_root_native
type95_root_descriptor:
 ldrb r0,[r6,#1]
 cmp r0,#95
 beq type95_root_action
 b type95_root_native
type95_root_action:
 adds r0,r6,#0
 adds r0,#12
 ldr r1,[sp,#8]
 cmp r0,r1
 beq type95_root_profile
 b type95_root_native
type95_root_profile:
{root_choices} b type95_root_native
type95_root_matched:
 bl type95_find_slot
 cmp r0,#0
 beq type95_root_native
 str r4,[r0]
 str r5,[r0,#4]
 ldrh r1,[r6,#8]
 lsls r1,r1,#16
 movs r2,#95
 orrs r1,r2
 str r1,[r0,#8]
 str r7,[r0,#12]
{clear}type95_root_record_ready:
 nop
type95_root_native:
 ldr r0,[sp]
 ldr r1,[sp,#4]
 ldr r2,[sp,#8]
 ldr r3,[sp,#12]
 ldr r4,=0x0219b0a1
 blx r4
 add sp,#20
 pop {{r4-r7,pc}}
.align 2
.ltorg

.global type95_leaf_wrapper,type95_leaf_matched,type95_leaf_record_ready
.thumb_func
type95_leaf_wrapper:
 push {{r0-r7,lr}}
 sub sp,#4
 ldr r5,[r1,#4]
 subs r5,#0xf4
 ldr r6,=source_capture_records
 movs r2,#32
type95_leaf_find_root:
 ldr r0,[r6]
 cmp r0,r5
 beq type95_leaf_root
 adds r6,#16
 subs r2,#1
 bne type95_leaf_find_root
 b type95_leaf_done
type95_leaf_root:
 ldr r0,[r6,#4]
 ldr r1,=0x021c18ac
 cmp r0,r1
 beq type95_leaf_anchor
 b type95_leaf_done
type95_leaf_anchor:
 ldrb r0,[r6,#8]
 cmp r0,#95
 beq type95_leaf_action
 b type95_leaf_done
type95_leaf_action:
 ldr r7,[r6,#12]
{leaf_choices} b type95_leaf_done
type95_leaf_matched:
 bl type95_find_slot
 cmp r0,#0
 beq type95_leaf_done
 str r4,[r0]
 ldr r1,[r6,#4]
 str r1,[r0,#4]
 ldr r1,[r6,#8]
 ldr r2,[sp]
 lsls r2,r2,#8
 orrs r1,r2
 str r1,[r0,#8]
 str r7,[r0,#12]
{clear}type95_leaf_record_ready:
 nop
type95_leaf_done:
 ldr r0,[sp,#8]
 ldr r0,[r0,#4]
 str r0,[sp,#4]
 ldr r2,[sp,#12]
 subs r2,#0x24
 str r2,[sp,#12]
 add sp,#4
 pop {{r0-r7,pc}}
.align 2
.ltorg

.thumb_func
type95_find_slot:
 ldr r0,=source_capture_records
 movs r1,#32
 movs r2,#0
type95_slot_scan:
 ldr r3,[r0]
 cmp r3,r4
 beq type95_slot_return
 cmp r3,#0
 bne type95_slot_next
 cmp r2,#0
 bne type95_slot_next
 adds r2,r0,#0
type95_slot_next:
 adds r0,#16
 subs r1,#1
 bne type95_slot_scan
 adds r0,r2,#0
type95_slot_return:
 bx lr
.align 2
.ltorg
{rows}
'''
    alternate_offsets={DEFINITIONS[p['family']].get('profile_offset',0xf4) for p in selected if not DEFINITIONS[p['family']].get('primary_tail') or 'root_leaf_source_row' in DEFINITIONS[p['family']]}-{0xf4}
    if alternate_offsets:
        source=source.replace(' sub sp,#4\n ldr r5,[r1,#4]\n',' sub sp,#4\n movs r0,#0\n str r0,[sp]\n ldr r5,[r1,#4]\n',1)
        old=' bne type95_leaf_find_root\n b type95_leaf_done\ntype95_leaf_root:'
        alternative=' bne type95_leaf_find_root\n'
        previous=0
        for offset in sorted(alternate_offsets):
            delta=offset-0xf4;assert 0<delta<=255
            scan='type95_leaf_find_alternate_root' if offset==max(alternate_offsets) else f'type95_leaf_find_alternate_root_{delta}'
            alternative+=f''' subs r5,#{delta-previous}
 movs r0,#{delta}
 str r0,[sp]
 ldr r6,=source_capture_records
 movs r2,#32
{scan}:
 ldr r0,[r6]
 cmp r0,r5
 beq type95_leaf_root
 adds r6,#16
 subs r2,#1
 bne {scan}
'''
            previous=delta
        alternative+=' b type95_leaf_done\ntype95_leaf_root:'
        assert old in source;source=source.replace(old,alternative,1)
        for n,p in enumerate(selected):
            if DEFINITIONS[p['family']].get('primary_tail') and 'root_leaf_source_row' not in DEFINITIONS[p['family']]:continue
            label=f'type95_program{n}';expected=DEFINITIONS[p['family']].get('profile_offset',0xf4)-0xf4
            old=f' cmp r7,r0\n bne {label}_leaf_next\n'
            guard=f''' ldr r0,[sp]
.global {label}_layout_ready
{label}_layout_ready:
 cmp r0,#{expected}
 beq {label}_profile_layout
 b type95_leaf_done
{label}_profile_layout:
'''
            assert old in source;source=source.replace(old,old+guard,1)
    if any(p['family']=='gemini_spark' for p in selected):
        scan='type95_leaf_find_alternate_root' if alternate_offsets else 'type95_leaf_find_root'
        old=f' bne {scan}\n b type95_leaf_done\ntype95_leaf_root:'
        layout=' movs r0,#0\n str r0,[sp]\n' if alternate_offsets else ''
        fallback=f''' bne {scan}
 ldr r0,[sp,#44]
 ldr r1,=0x0219bce3
 cmp r0,r1
 beq type95_leaf_saved_frame
 b type95_leaf_done
type95_leaf_saved_frame:
 ldr r5,[sp,#52]
.global type95_slash_parent_ready
type95_slash_parent_ready:
 cmp r5,#0
 bne type95_leaf_saved_nonzero
 b type95_leaf_done
type95_leaf_saved_nonzero:
{layout} ldr r6,=source_capture_records
 movs r2,#32
type95_leaf_find_saved_parent:
 ldr r0,[r6]
 cmp r0,r5
 beq type95_leaf_root
 adds r6,#16
 subs r2,#1
 bne type95_leaf_find_saved_parent
 b type95_leaf_done
type95_leaf_root:'''
        assert old in source;source=source.replace(old,fallback,1)
    if any(DEFINITIONS[p['family']].get('saved_controller_rows') for p in selected):
        scan='type95_leaf_find_saved_parent' if any(p['family']=='gemini_spark' for p in selected) else 'type95_leaf_find_alternate_root' if alternate_offsets else 'type95_leaf_find_root'
        old=f' bne {scan}\n b type95_leaf_done\ntype95_leaf_root:'
        layout=' movs r0,#0\n str r0,[sp]\n' if alternate_offsets else ''
        fallback=f''' bne {scan}
 ldr r5,[sp,#24]
{layout} ldr r6,=source_capture_records
 movs r2,#32
type95_leaf_saved_controller:
 ldr r0,[r6]
 cmp r0,r5
 beq type95_leaf_root
 adds r6,#16
 subs r2,#1
 bne type95_leaf_saved_controller
 b type95_leaf_done
type95_leaf_root:'''
        assert old in source;source=source.replace(old,fallback,1)
        old=' ldr r1,[r6,#8]\n ldr r2,[sp]\n lsls r2,r2,#8\n'
        new=' ldr r1,[r6,#8]\n ldr r2,=0xffff00ff\n ands r1,r2\n ldr r2,[sp]\n lsls r2,r2,#8\n'
        assert old in source;source=source.replace(old,new,1)
    if any(DEFINITIONS[p['family']].get('native_cell_rows') for p in selected):
        source+='''.global type95_native_cell_ordinal,type95_native_cell_ready
.thumb_func
type95_native_cell_ordinal:
 ldr r0,[sp,#8]
 ldrh r0,[r0,#8]
type95_native_cell_ready:
 lsls r1,r0,#24
 lsrs r1,r1,#24
 cmp r1,#2
 bhi type95_native_cell_invalid
 lsrs r2,r0,#8
 cmp r2,#4
 bhi type95_native_cell_invalid
 movs r3,#3
 muls r2,r3,r2
 adds r1,r1,r2
 bx lr
type95_native_cell_invalid:
 movs r1,#255
 bx lr
.align 2
.ltorg
'''
    # Keep metadata symbols unchanged for previously accepted programme images.
    if any(p['family'] in ('heal_wizard','phantom_black','moon_disaster') or DEFINITIONS[p['family']].get('root_constructor') for p in selected):
        old=' ldr r1,[sp,#8]\n cmp r0,r1\n'
        marker='.global type95_root_profile_argument_ready\ntype95_root_profile_argument_ready:\n'
        assert old in source
        source=source.replace(old,' ldr r1,[sp,#8]\n'+marker+' cmp r0,r1\n',1)
    # Static roots can use a different constructor ABI. Dispatch the native
    # call by its saved return site even when no programme/owner matches.
    static=[DEFINITIONS[p['family']] for p in selected if DEFINITIONS[p['family']].get('root_constructor')]
    if static:
        profile=''
        dispatch=' ldr r4,=0x0219b0a1\n'
        for i,d in enumerate({d['root_call']:d for d in static}.values()):
            assert d['root_profile_argument']==3
            profile+=f''' ldr r2,[sp,#36]
 ldr r3,={d['root_call']+5}
 cmp r2,r3
 bne type95_root_abi_next{i}
 ldr r1,[sp,#12]
type95_root_abi_next{i}:
'''
            dispatch+=f''' ldr r0,[sp,#36]
 ldr r1,={d['root_call']+5}
 cmp r0,r1
 bne type95_root_dispatch_next{i}
 ldr r4,={d['root_constructor']|1}
type95_root_dispatch_next{i}:
'''
        marker='.global type95_root_profile_argument_ready\ntype95_root_profile_argument_ready:\n'
        old=' ldr r1,[sp,#8]\n'+marker+' cmp r0,r1\n'
        assert old in source
        source=source.replace(old,' ldr r1,[sp,#8]\n'+profile+marker+' cmp r0,r1\n',1)
        old='type95_root_native:\n ldr r0,[sp]\n'
        source=source.replace(old,'type95_root_native:\n'+dispatch+' ldr r0,[sp]\n',1)
        source=source.replace(' ldr r4,=0x0219b0a1\n blx r4\n',' blx r4\n',1)
    stack_roots={DEFINITIONS[p['family']]['root_call']:DEFINITIONS[p['family']] for p in selected
                 if DEFINITIONS[p['family']].get('root_stack_arguments')}
    if stack_roots:
        choose=''
        for n,(site,d) in enumerate(stack_roots.items()):
            assert d['root_stack_arguments']==1
            choose+=f''' ldr r5,[sp,#36]
 ldr r6,={site+5}
 cmp r5,r6
 bne type95_root_stack_next{n}
 ldr r5,[sp,#40]
 sub sp,#8
 str r5,[sp]
 blx r4
 add sp,#8
 b type95_root_native_return
type95_root_stack_next{n}:
'''
        old=' blx r4\n add sp,#20\n pop {r4-r7,pc}\n'
        assert old in source
        source=source.replace(old,choose+' blx r4\ntype95_root_native_return:\n add sp,#20\n pop {r4-r7,pc}\n',1)
    hooks=[dict(address=DEFINITIONS[f]['root_call'],original=DEFINITIONS[f].get('root_constructor',0x0219b0a0),symbol='type95_root_wrapper')
           for f in dict.fromkeys(p['family'] for p in selected)]
    has_slash=any(not DEFINITIONS[p['family']].get('external_leaf_adapter') and (not DEFINITIONS[p['family']].get('primary_tail') or 'root_leaf_source_row' in DEFINITIONS[p['family']]) for p in selected)
    if has_slash:hooks.append(dict(address=PROFILE_COPY_HOOK, original=PROFILE_COPY_ORIGINAL,
                      encoding='thumb_inline', symbol='type95_leaf_wrapper'))
    if has_slash and not shared_slash_owned:
        source += source_wrapper('type95_slash',vtable=0x0217e09c)
        hooks.append(dict(address=0x0214dff0, original=ORIGINAL, symbol='source_type95_slash_wrapper'))
    if any(DEFINITIONS[p['family']].get('nested_controller') for p in selected):
        from native_type95_controllers import render
        extra,extra_hooks=render(selected,phase_baselines,shared_primary_setup)
        source+=extra;hooks.extend(extra_hooks)
    if any(DEFINITIONS[p['family']].get('controller_context') for p in selected) or any(p['family']=='panel_storm' for p in programs):
        from native_type95_controller_context import render as controller_context_source
        extra,extra_hooks=controller_context_source(selected,phase_baselines,storm_programs=[p for p in programs if p['family']=='panel_storm'])
        source+=extra;hooks.extend(extra_hooks)
    if any(DEFINITIONS[p['family']].get('primary_tail') for p in selected):
        from native_type95_profiles import render
        frames={site:dict(symbol=symbol,delta=24) for site,symbol in (shared_tail_setups or {}).items()}
        if any(DEFINITIONS[p['family']].get('nested_controller') for p in selected):
            frames[0x02162e2a]=dict(symbol=shared_primary_setup or 'source_type95_primary_wrapper',delta=64)
        extra,extra_hooks=render(selected,phase_baselines,frames)
        source+=extra;hooks.extend(extra_hooks)
    return source,hooks
