"""Capture Jet cast identity independently of its optional visual allocation.

Sources retain the captured cast key and use native signed movement distance
for row selection. PLAYER+26, spawn successes and elapsed frames are unused.
One existing capture slot holds the active PLAYER cast; no new BSS is needed.
"""
BEGIN_HOOK=0x0216ce28
BEGIN_ORIGINAL=0x0216cf2c
END_HOOK=0x0216cf08
END_ORIGINAL=0x0213dc8c
FACTORY_CALLER=0x0216cff1


def context_guards():
    from native_composite import thumb_bl
    return [dict(address=a,bytes_hex=b.hex(),kind='native_jet_motion_cast_and_grid') for a,b in [
        (BEGIN_HOOK,thumb_bl(BEGIN_HOOK,BEGIN_ORIGINAL)),(END_HOOK,thumb_bl(END_HOOK,END_ORIGINAL)),
        (0x0216ce1e,bytes.fromhex('e17f002903d10121e177')),
        (0x0216ce56,bytes.fromhex('201c543000885a34208054e0')),
        (0x0216ceec,bytes.fromhex('00a90120095655202056814208d0201c00f060f804e0')),
        (0x0216cfc0,bytes.fromhex('00b583b0011c2830007800aa107000205070022050804d20800008580c300190081c54300088108105480322d3f7d4f8002802d000a9e0f793ff03b000bdc046'))]]


def motion_selection(prefix,label):
    return f''' ldr r0,[sp,#24]
 bl source_jet_motion_ordinal
 cmp r0,#4
 blo {label}_motion_row
 b {prefix}_return
{label}_motion_row:
 strb r0,[r4,#9]
 movs r1,#28
 muls r0,r1,r0
 ldr r1,={label}_rows
 adds r1,r1,r0
'''


def jet_source(shared_programs,phase_baselines=False,force_reuse=False):
    from native_cast_source import render_cast
    return render_cast(shared_programs,phase_baselines,"jet",force_reuse=force_reuse)
