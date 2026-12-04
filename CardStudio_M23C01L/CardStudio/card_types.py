"""Independent native library class and Custom Screen white/color metadata."""
CARD_CLASSES={'standard':0,'mega':1,'giga':2}
CLASS_LABELS={'standard':'Standard','mega':'Mega','giga':'Giga'}
ELEMENTS={'none':0,'fire':1,'aqua':2,'elec':3,'wood':4}
ELEMENT_LABELS={'none':'Không hệ (None)','fire':'Lửa (Fire)','aqua':'Nước (Aqua)',
    'elec':'Điện (Elec)','wood':'Gỗ (Wood)'}
CARD_ATTRIBUTE_BITS={'sword':0x80,'wind':0x400,'break':0x100}


def validate_type_fields(entry):
    if 'card_class' in entry and (not isinstance(entry['card_class'],str) or entry['card_class'] not in CARD_CLASSES):
        raise ValueError('Loại card phải là standard, mega hoặc giga')
    if 'white_card' in entry and type(entry['white_card']) is not bool:
        raise ValueError('White Card phải là bật hoặc tắt')
    if 'element' in entry and (not isinstance(entry['element'],str) or entry['element'] not in ELEMENTS):
        raise ValueError('Hệ card phải là none, fire, aqua, elec hoặc wood')
    if 'card_attributes' in entry:
        values=entry['card_attributes']
        if not isinstance(values,dict) or set(values)-set(CARD_ATTRIBUTE_BITS) or any(type(value) is not bool for value in values.values()):
            raise ValueError('Thuộc tính card chỉ gồm sword/wind/break bật hoặc tắt')


def decode_type(value):
    # Native library consumers shift left24/right29: all three high bits.
    kind=(value>>5)&7
    return dict(card_class=next((key for key,number in CARD_CLASSES.items() if number==kind),None),
        white_card=(value&3)==0,native_class=kind,native_color=value&3,
        element=next((key for key,number in ELEMENTS.items() if number==((value>>2)&7)),None),native_element=(value>>2)&7)


def apply_type_fields(value,entry):
    validate_type_fields(entry)
    if 'card_class' in entry or 'white_card' in entry:
        old=decode_type(value)
        kind=CARD_CLASSES[entry['card_class']] if 'card_class' in entry else old['native_class']
        white=entry.get('white_card',old['white_card'])
        if kind not in CARD_CLASSES.values():raise ValueError('Chọn Standard, Mega hoặc Giga cho metadata loại card chưa nhận diện')
        value=(value&~0xe3)|(kind<<5)|(0 if white else kind+1)
    if 'element' in entry:value=(value&~0x1c)|(ELEMENTS[entry['element']]<<2)
    return value


def effective_type(data,code,card_id,entry):
    from editor_core import offsets
    donor=entry.get('effect_donor',card_id)
    offset,_=offsets(code,donor)
    return decode_type(apply_type_fields(data[offset],entry))


def apply_attribute_fields(flags,entry):
    validate_type_fields(entry)
    for key,value in entry.get('card_attributes',{}).items():
        bit=CARD_ATTRIBUTE_BITS[key];flags=(flags&~bit)|(bit if value else 0)
    return flags


def effective_card_attributes(data,code,card_id,entry):
    from editor_core import offsets
    offset,_=offsets(code,entry.get('effect_donor',card_id))
    flags=apply_attribute_fields(int.from_bytes(data[offset+2:offset+4],'little'),entry)
    return {key:bool(flags&bit) for key,bit in CARD_ATTRIBUTE_BITS.items()}
