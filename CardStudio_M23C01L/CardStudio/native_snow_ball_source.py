"""Snow Ball base collision input; native rolling/growth remains native.

Overlay51 constructor returns a travel timer in r0. The shared wrapper saves
that native return while applying one row after construction. No overlay code
is patched: the two hooks are in permanent overlay8, guarded byte-for-byte.
"""
DEFINITION=dict(hook=0x02140826,setup_original=0x0219b0a0,
    vtable=0x0219b368,allocation_hook=0x0214080e,release_hooks=[],
    donors={217:49,218:49,219:49,315:49},constructor=0x0219b0a0,
    source_rows=1,allocation_bytes=0x11c,native_overlay_leaf=True,
    native_overlay=51,guards=[(34867136, '38b584b0041c1b483321c8f6eff94d229200a1580320c873211c2831097802ab1970a15889785970542161569970552165562e2161566918d970a15841220c31039100900194131c60680121db33c9f663fb051c03d0f7f7e1fc07482860002d05d0281c02a95af03bfc801ca08404b038bdc04614360e02')])
