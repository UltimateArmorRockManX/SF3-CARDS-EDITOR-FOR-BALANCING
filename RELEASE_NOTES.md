# SF3 CardStudio 0.2

Version 0.2 adds interface languages and an English fixed-text export option.
This is a preview source release; ROMs, saves, emulator binaries, toolchains,
and private research captures are not included.

## New in 0.2

- Fixed initial language rendering for tabs and column headings, including newly
  opened editors. Completed missing short labels and translated the Folder test
  instructions while keeping the generated Action Replay bytes unchanged.
- Reconnected captured native hit inputs for 47 Black Ace cards, including the
  Cannon family and Plasma Gun. Readback is checked against the card metadata;
  untouched forms retain inheritance. Captured zero requests are distinguished
  from unknown values and do not establish every possible battle outcome.
- English is the default interface language. A visible selector also offers
  Vietnamese, Spanish, French, Japanese, and Simplified Chinese.
- Interface language changes apply in the current window and are saved in user
  settings. Project values, editable card text, and JSON are kept separate from
  translated labels.
- A separate ROM text selector offers original Japanese, compact English, or
  Vietnamese without accents. Existing Vietnamese localization projects remain
  compatible.
- The English pack covers the same fixed-text scope as the Vietnamese pack:
  397 card names and descriptions, 139 nonempty Ability names, 58 nonempty
  Ability descriptions, and 405 selected menu/form/Noise Info text segments.
- README and release instructions are now in English.

## Scope

The ROM language packs preserve control commands and unselected resources.
Explicit project edits to a card's name or description take priority. Story
dialogue remains unchanged, and some fixed prompts and graphics remain Japanese.
The English pack is not a North American ROM conversion or a full-story patch.

Core editing from 0.1 remains available: bulk damage, card class and White flag,
mapped per-hit effects, supported utility effects, and Folder test codes.

## Known limits

Native effect support remains incomplete and primarily Black Ace. Acid Illegal
207 and Undead Rebirth270 are deferred. IDs407 and above, secondary-input
editing, visual animation/object/hitbox editing, and Noise/Kaizou Gear editing
are not complete. The Wi-Fi fingerprint lock is not implemented or tested.

The interface catalogs are initial translations and may need wording corrections,
particularly in technical research views. The application uses the bundled
catalogs offline.

Python 3.10+ with Tcl/Tk is required. LLVM is needed when compiling native effect
programs. Supply your own verified Japanese Rev.01 BA/RJ original or M13 base.
