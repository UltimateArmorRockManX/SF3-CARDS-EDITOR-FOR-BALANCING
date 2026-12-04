"""Mad Vulcan native shot counter; short-lived kind15 children stay native."""
COUNTS={102:5,103:8,104:12,306:15}
GUARDS=[(0x0217b30c,'05080c0f'),(0x0216d0be,'caf721f9'),(0x0216d18c,'d0f77efd'),
    (0x0213ee94,'f8b50c1c051c201c28300178281c28300170201c0168171c89691e1c8847291c5431088055202e212a566356ea31e330d3182a1c553213702e50381c69182022b9f684eaf8bd'),
    (0x0213f308,'10b5041c552162562e215420615620565118faf7b1fc002811d049200f21800021520748211c0322fff7d4ff002806d046229200211ca218ff23fff7a7fd10bd'),
    (0x0216d0ce,'0221a17701224d21a284890061588b782e49c95c0023e1842d49caf70cf9a08c401ea084a08c00284bd103200021a084201c0a1ccaf769f92648211c0322d2f7e6f8002807d04d229200a258211c0c320123d1f7b8fe0023'),
    (0x0216d172,'e08c401ee084e08c002808d10320a07705e0')]
def context_guards(programs):
    return [dict(address=a,bytes_hex=b,kind='native_mad_vulcan_counter_and_child_copy') for a,b in GUARDS] if any(p['family']=='mad_vulcan' for p in programs) else []
def root_selection(prefix,label,program):
    count=COUNTS[program['donor_id']]
    return f''' ldr r0,[sp,#24]
 movs r1,#{count}
 bl source_mad_vulcan_motion_ordinal
 cmp r0,#{program['source_rows']}
 blo {label}_remaining_max
 b {prefix}_return
{label}_remaining_max:
 strb r0,[r4,#9]
 movs r1,#28
 muls r0,r1,r0
 ldr r1,={label}_rows
 adds r1,r1,r0
'''