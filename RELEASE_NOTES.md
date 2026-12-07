# SF3 CardStudio 0.3

A preview source release with a more compact editor and expanded native effect
support for the Japanese Rev.01 Black Ace and Red Joker ROMs.

## Editor

- Keep edits across multiple cards, then save the project once. Revert one card
  or all edits to the last saved/opened checkpoint; the active form is included
  when saving or exporting. Unsaved edits are checked before closing or opening
  another project/ROM.
- Grouped hit settings into Damage, Flags, Status, Guards, Panels, and Details.
  The apply controls stay visible while the settings scroll.
- Reduced repeated toolbars and moved longer explanations out of the editing
  area. Forms resize and wrap their text for smaller windows.
- Fixed mouse-wheel routing, including nested forms. Scrolling over a combo or
  spinbox no longer changes its value accidentally.
- Kept bulk hit selection, inline card switching, and the Folder test-card tool.
- Improved current-value readback. Opening a form without editing preserves
  inherited values, including when reopening an exported ROM.

## Native effects

- Added guarded Red Joker versions of the shared source, support, selection,
  custom action, and mixed-module backends.
- Fixed Red Joker inline native-call relocation used by panel changes, Ink
  painting, and Bomblyzer source editing.
- Expanded captured per-hit values, conditional variants, compound elements,
  guard removal, and native parameter editing.
- Preserved native casting actions for supported Mirror, Mega Crusher, and
  Mu Rejection settings rather than replacing their timing with a generic cast.

The library has editing paths for 395 of 397 native IDs: 351 source cards,
39 support presets, and five native parameter presets. Evidence remains scoped
by hit, variant, owner, and battle context.

## Known limits

Acid Illegal (207) and Undead Rebirth (270) remain deferred. Secondary-input
editing, visual animation/object/hitbox authoring, and Noise/Kaizou Gear editing
are not complete. Natural multiplayer and every lifecycle/target interaction
have not been fully verified. Wi-Fi fingerprint isolation is not implemented.

## Installation

Run `START_WINDOWS.bat` with Python 3.10 or newer and Tcl/Tk installed.
Native compilation also needs LLVM on PATH. See README.md for setup and usage.

Only reviewed application source, bundled editor data, and required patches are
included. ROMs, saves, states, emulators, toolchains, and private research are
excluded. Bring your own supported ROM.
