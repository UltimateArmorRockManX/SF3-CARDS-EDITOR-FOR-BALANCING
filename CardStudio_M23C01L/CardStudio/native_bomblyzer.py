"""Native Bomblyzer metadata power; retain dynamic object/context semantics."""
import hashlib
from card_details import effective_metadata,stage_damage
from editor_core import verify_rom
COMPONENT='effect.native.bomblyzer_damage'
GUARDS=((0x215413c,324,'6cdc172af5c174734c966689402e07e7d706591bdae16c075a3218986b01c387'),
        (0x214df20,92,'f4a10305c55e21fe23b38eabd8c7ecaeab2e61905abb50a4779a3a2c499699eb'))

def native_values(data,card_id,entry):
    from native_composite import overlay8
    if verify_rom(data)!='CRBJ' or entry.get('effect_donor',card_id)!=120 or entry.get('advanced'):
        raise ValueError('Native Bomblyzer parameters require a BA120 donor without an action override')
    _,effect,power=effective_metadata(data,card_id,entry)
    if effect!=bytes.fromhex('0200002500000000'):raise ValueError('Native Bomblyzer effect changed')
    b,_,o=overlay8(data)
    for address,size,digest in GUARDS:
        if hashlib.sha256(data[o+address-b:o+address-b+size]).hexdigest()!=digest:raise ValueError('Native Bomblyzer detonation/profile-copy ABI changed')
    return dict(donor_id=120,base_explosion_damage=power,native_signed_power=power if power<32768 else power-65536,
        source_count='Native eligible field-object count atuse time',native_handler_preserved=True)

def prepare_damage(data,project,card_id,value):
    if type(value) is not int or not 0<=value<=32767:raise ValueError('Bomblyzer base damage requires an integer from0to32767')
    current=native_values(data,card_id,project.get('cards',{}).get(str(card_id),{}))
    return stage_damage(project,[card_id],value),current
