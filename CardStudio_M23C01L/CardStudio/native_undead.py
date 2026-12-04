"""Read-only native Undead Rebirth contract, not an authored recall backend."""
import hashlib

COMPONENT='interaction.undead_rebirth.native_recall'
GUARDS=((0x21309c8,116,'e393ddc05d031a10a68ae85220d66eae46f19591cfeb47fa954edbb3ae39a309'),
        (0x21314c4,184,'af29c77393dc732c601de0d7fc8543c82eb3f2e507306de25dc79d031d98e018'),
        (0x213c57c,168,'adb2a3a500812306ba498cb927f9413365f46063274a77bc09a42a214e2e5ef4'),
        (0x2137df4,64,'2ce85932507896d7a9ba533ce337bdb730c0632ef69145e1f26f9cb7a0f0b817'))

def native_conditions(data,donor):
    from editor_core import verify_rom,offsets
    from native_composite import overlay8
    if verify_rom(data)!='CRBJ' or donor!=270:raise ValueError('Undead Rebirth is mapped for BA270 only')
    _,at=offsets('CRBJ',donor)
    if data[at:at+8]!=bytes.fromhex('0600006000000000'):raise ValueError('Native Undead Rebirth descriptor changed')
    base,_,offset=overlay8(data)
    for address,size,digest in GUARDS:
        if hashlib.sha256(data[offset+address-base:offset+address-base+size]).hexdigest()!=digest:
            raise ValueError('Native Undead Rebirth eligibility/recall ABI changed')
    return dict(requires_recorded_summon=True,history_metadata_mask=0x2000,
        eligible_panel_kinds=[5,12],panel_flag_mask=0x1020,consumes_one_panel=True,
        restores_panel_kind=0,holy_accepted=False,reconstructs_current_card_metadata=True,
        authored_recall_backend=False)
