"""Thunder uses fixed relative-depth/column candidates, not dense spawn ordinals."""
DEFINITION=dict(
    hook=0x02171a80,vtable=0x0218231c,allocation_hook=0x02141234,
    release_hooks=[0x02171d00,0x02171d0c],constructor=0x02171a68,
    donors={258:78,259:78,260:78,320:78},source_rows=9,
    allocation_bytes=0x138,native_factory_cell_rows=True,
    guards=[
        (0x21411bc,'f0b583b0051c3148f6f762fc02285ad93c21081cf83028588183291c28310a7801212a4851400906090e8022f6f782fc061c552029562e202856091802a84170002002af387030e0281c28300178204841185a208000085c092834d21d4902a8f8f78cfe00281cd00320009001954122131c68680121f733c8f650fe041c03d0f6f7ceff14482060002c0ad0291c4d2328319b00eb580978201c02aa0c3330f005fc00203856401c3870002038560228cadd2e2002aa012153562856181850705056b042bcd103b0f0bdc046088a1802188b1802201000001c231802'),
        (0x2171a68,'38b5051c0c1c291c28310c70291c128854310a80191c0022c7f70efa281cc7f7c7fb0249085d401c085538bd808c1802'),
        (0x2171ae8,'10b50121041cc7f72ffb002804d0201c01680969884710bd3448b6f7f5ff002862d1207f002804d0012821d002282dd053e0201ca0300068002801d1002007e0201c94300078002801d1012000e00020002842d00120207704200022a0842449201c131cc5f7dafb201cc7f76bfb34e0a08c401ea084a08c00282ed1022020770a20e084201c00f045f826e0201cac30211cd031021c18f7fce8201c211c5430ac31c7f763fea08c401ea084a08c002813d1e08c401ee084e08c002804d1201c01680969884710bd201c211cac305431c7f72cfe201c00f01df8201cc5f7cefb5434201cc8f7c0f810bdc046'),
        (0x2171cfc,'10b5041cc6f7b4fa201c10bd10b5041cc6f7aefa201c10bd'),
        (0x2139f38,'10b5031c0c1c0021012259569a560448fdf740fe204201d0012010bd002010bd088a1802'),
        (0x2137a8c,'70b50a210022052301248518ee562d57751b8d4200d2291c521c032af5d3481c70bd'),
    ])


def cell_capture(offset=0,register=7):
    # Original r7 addresses the native factory's two-byte cell pair, including
    # its normal main-RAM mirror. Read through the guest bus before allocation.
    displacement='' if offset==0 else ',#'+str(offset)
    if type(register) is not int or not 0<=register<=7:raise ValueError('Native cell pointer register must be r0..r7')
    return f' ldr r4,[sp,#{12+register*4}]\n ldrh r4,[r4{displacement}]\n str r4,[sp,#8]\n'


def cell_selection(prefix,label,depths=3):
    return f''' ldr r0,[sp,#24]
 lsrs r1,r0,#8
 lsls r0,r0,#24
 lsrs r0,r0,#24
 cmp r0,#2
 bls {label}_column_valid
 b {prefix}_return
{label}_column_valid:
 ldr r2,[r4,#4]
 movs r3,#0x55
 ldrsb r3,[r2,r3]
 subs r1,r1,r3
 movs r3,#0x2e
 ldrsb r3,[r2,r3]
 muls r1,r3,r1
 subs r1,#1
 cmp r1,#{depths-1}
 bls {label}_depth_valid
 b {prefix}_return
{label}_depth_valid:
 movs r3,#3
 muls r1,r3,r1
 adds r0,r0,r1
{label}_cell_index_ready:
 cmp r0,#{depths*3}
 blo {label}_cell_index_valid
 b {prefix}_return
{label}_cell_index_valid:
 strb r0,[r4,#9]
 movs r1,#28
 muls r0,r1,r0
 ldr r1,={label}_rows
 adds r1,r1,r0
'''
