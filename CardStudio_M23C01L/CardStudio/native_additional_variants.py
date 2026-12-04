"""Additional typed native IDs on existing source mechanisms.

These signatures preserve each origin's native parameter preparation. They do
not assert equivalence of the cards' selection, power or lifecycle semantics.
"""
DEFINITIONS={
    18:dict(family='slash',action=72,rows=1,role='Panic Cloud native status source',guards=[
        (0x02154534,'01a90322087000204870012048804d20800028580c300290208808810648291cebf720fe002802d001a9f9f7dffc04b038bdc046')]),
    249:dict(family='slash',action=65,rows=1,role='Destroy Upper native adjacent source',guards=[
        (0x02141054,'552162562e21615651185972211c2831097803221970002159705a802058211c0c3001900748fff78df8051c02d000a90cf04cff201c291c0222f5f7')]),
    251:dict(family='slash',action=67,rows=1,role='Muramasa native computed source profile',guards=[
        (0x021402fe,'00aa107054202856107255202b562e20285618185072012050701048005d50806858291c0c3001900e480322fff735ff061c02d000a90df0f4fd')]),
    277:dict(family='beast_swing',action=39,rows=1,role='Beast Swing X native controller/leaf',guards=[]),
    282:dict(family='ground_wave',action=21,rows=1,role='Ground Wave X native stage parameter4',guards=[(0x02179534,'06050404')]),
    123:dict(family='slash',action=76,rows=1,role='Flame Axe native parameter9/profile calculation',guards=[(0x0217967c,'18000210060000196d000403')]),
    138:dict(family='slash',action=30,rows=1,role='Whistle native parameter15/pull source',guards=[(0x021796c4,'1b0002100000000002100004')]),
}

def context_guards(programs):
    return [dict(address=a,bytes_hex=b,kind='native_additional_variant_parameter_path') for card,d in DEFINITIONS.items()
        if any(p['donor_id']==card for p in programs) for a,b in d['guards']]
