"""Flash Spear native pre-decrement counter and per-emission profile context."""

def context_guards():
    from native_cast_source import CASTS
    from native_composite import thumb_bl
    d=CASTS['flash_spear']
    values=[(d['begin'],thumb_bl(d['begin'],d['begin_original'])),(d['end'],thumb_bl(d['end'],d['end_original']))]
    values.extend([
        (0x2140198,bytes.fromhex('10b582b0009201914868532301214122')),
        (0x214df20,bytes.fromhex('10b50a78041c28300270201c0a89543002804e204a88800022524878002801d0012000e000204f229200a0544868243aa1182022aaf644ea')),
        (0x216dd24,bytes.fromhex('10b5041ca17f042967d849187944c988')),
        (0x216dd5a,bytes.fromhex('4d218900635828485a691040586160581c2242736158c88b002843d17820c88310bd')),
        (0x216dda4,bytes.fromhex('0321a1770121a1840521e18400221649131cc9f7a5fa201c')),
        (0x216ddc2,bytes.fromhex('a08c401ea084a08c002817d10421a184e08c401ee084e08c002800d1a177201c00f015f8')),
        (0x216de04,bytes.fromhex('fffeffff')),
        (0x216de10,bytes.fromhex('30b583b0041ce08c002806d14d20800022583438516908435061201c2830007800a9087001204870022048804d20800020580c300190542020560872552022562e202056101848720b48211c0322d2f79bf9051c02d000a9e0f75af8201c291c0222c8f79dfe65210448890000227f23acf688ff03b030bd98f71802')),
        (0x216de90,bytes.fromhex('30b587b0041c04a8a5f608ff0e480f4900900020c04302900020039004a80194c9f75cf80a48211c0322fef7ddfe051c02d000a9d0f7d6fa201c291c0422c8f76ffe07b030bd')),
    ])
    return [dict(address=a,bytes_hex=b.hex(),kind='native_flash_spear_counter_cast') for a,b in values]

