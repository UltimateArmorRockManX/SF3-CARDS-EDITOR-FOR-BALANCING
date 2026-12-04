"""Native factory call sites distinguish immutable source roles."""
ROLES={'windy_attack':[(0x02141323,'damage'),(0x02141373,'wind')],
       'hammer':[(0x0216ccff,'first'),(0x0216cd49,'second')]}


def role_selection(family,prefix,label):
    first,second=ROLES[family]
    return f''' ldr r0,[sp,#24]
 ldr r1,={first[0]:#010x}
 cmp r0,r1
 beq {label}_{first[1]}
 ldr r1,={second[0]:#010x}
 cmp r0,r1
 beq {label}_{second[1]}
 b {prefix}_return
{label}_{second[1]}:
 movs r0,#1
 strb r0,[r4,#9]
 ldr r1,={label}_rows+28
 b {label}_role_ready
{label}_{first[1]}:
 ldr r1,={label}_rows
{label}_role_ready:
'''


def context_guards(families):
    from native_composite import thumb_bl
    values=[(0x02140198,bytes.fromhex('10b582b0009201914868532301214122'))]
    if 'windy_attack' in families:values.extend((a,thumb_bl(a,0x02140198)) for a in [0x0214131e,0x0214136e])
    if 'hammer' in families:
        values.append((0x0216ccb8,bytes.fromhex('10b584b0041c5a20011cda3161580884211c28310a7801a9da300a7001224a7004224a8020580c300290542020560872552022562e202056101848722548211c0322d3f74dfa002802d001a9e1f70cf901ab0821092259569a561f48caf75aff1e49084234d1012101a841804d218900635810205a6982435a616058122242736058002202841348211c0322d3f728fa002802d001a9e1f7e7f8231c28331b780d48042103aaccf74bfaa28c09480521cdf79afd00230093283420781c2103aaccf7fafd0648074900227f23aef606f804b010bd')))
        values.append((0x0216cd94,bytes.fromhex('20100000')))
    return [dict(address=a,bytes_hex=b.hex(),kind='native_factory_role_caller_or_stack_frame') for a,b in values]
