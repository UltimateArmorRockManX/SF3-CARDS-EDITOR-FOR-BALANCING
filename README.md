# SF3 CardStudio

A desktop card editor for **Mega Man Star Force 3**, built for making balance
changes and testing custom cards on Nintendo DS ROMs.

CardStudio edits card data, exposes the native effects that have been mapped,
and exports a new ROM with a BPS patch and an audit file. It also generates
Action Replay codes for putting cards into a Folder so you can test them in game.

**Version 0.3 is a source release.** Bring your own ROM; game files, saves,
emulators, and research captures are not included.

## Getting started

Install **Python 3.10 or newer with Tcl/Tk**. On Windows, include the Python
Launcher (`py`) during installation, then run `START_WINDOWS.bat` from the
repository root. The basic editor needs no pip packages.

You can also launch it from a terminal:

```powershell
py -3 CardStudio_M23C01L/CardStudio/card_studio.py
```

1. Choose **Open ROM**, then find a card by ID or English name.
2. Edit its card data, use **Bulk damage**, or open **Edit effects**.
3. Switch cards freely; edits stay in memory. Choose **Save project** once to
   save all cards, including the form currently open. This does not write to the ROM.
4. Choose **Export ROM / BPS** to build a separate ROM, patch, and audit file.
5. Use **Folder test cards** to generate a code for trying the card in game.

Keep the base ROM, project JSON, and exported audit together. CardStudio uses
these to recover an exported ROM's editable configuration. The **Tools** menu
also offers overwrite-with-backup and restore operations.

The effect editor groups damage, flags, status requests, guard removal, panels,
and detailed notes into separate tabs. Save/apply actions stay at the bottom.
The mouse wheel scrolls the form under the pointer; it does not change combo
or spinbox values. Resize the window or drag the divider to give the hit list
or settings more room.

Shortcuts: **Ctrl+O** opens a ROM, **Ctrl+S** saves the project, and **Ctrl+E**
opens the effect editor.

**Revert card** discards unsaved edits on the current card while keeping changes
to other cards. **Revert all** also discards unsaved project settings. Both return
to the last successful project save, or to the project recovered when you opened
the ROM or project file. They do not remove edits already present at that point.
The footer shows how many cards have unsaved changes. Edits remain in memory
until you save; closing the app or opening another ROM/project asks whether to
save, discard, or continue editing. Use **Tools > Save project as...** for a copy.

The effect editor's **Apply to draft** button is optional. Switching cards,
closing an editor, saving the project, or exporting a ROM also collects its
current values. Invalid input keeps you on the current card so you can correct
it or revert it. Exporting a ROM does not change the project's saved checkpoint.

## Interface and ROM languages

The interface starts in **English**. The **Language** selector switches between
English, Vietnamese, Spanish, French, Japanese, and Simplified Chinese without
reopening the project. Your choice is saved in your user settings, outside the
repository. Translations are bundled with the app; no network access is needed
to use them. The initial catalogs include machine-assisted translations, with
the main controls and game terminology reviewed. Corrections are welcome.

**ROM text** is a separate setting:

| Option | Exported text |
| --- | --- |
| Original (Japanese) | Keeps the base ROM's text |
| English | Compact English card names, descriptions, and selected fixed menus |
| Vietnamese (ASCII) | English card names and short Vietnamese descriptions and labels without accents |

Both packs cover 397 native card names and descriptions, 139 nonempty Ability
names, 58 nonempty Ability descriptions, and 405 selected menu, form, and Noise
Info text segments. They include fixed labels used in MegaMan Info. Some prompts
and labels still remain Japanese, including text stored in graphics. Story and
NPC dialogue are left unchanged.

Card names are shortened to fit the game's lists. Card and Ability descriptions
use up to three lines of 12 characters. A name or description you explicitly
edit in the project takes priority over the language pack. Neither pack changes
the card's effects to match its description.

These are fixed-text patches for the supported Japanese ROM layouts, not a
conversion to the North American game. The English wording follows the original
card meanings and uses compact English aliases; it does not claim to reproduce
every string from the North American release.

## What you can edit

- Base damage, names, descriptions, elements, and card attributes.
- Standard, Mega, or Giga class, with an independent White Card flag.
- Individual hits and phases for effect families with a registered native
  backend. Multiple selected hits can receive the same changes.
- Supported recovery, panel, barrier, aura, and selected-card modifier effects.
- Experimental custom card ID399, created only when you request it.

The current library provides 351 source-card paths, 39 support presets, and
five native parameter presets: 395 of the 397 native IDs have an editing path.
This is an editing coverage count, not a claim that every effect or battle
context has been fully classified.

Known inherited values appear in the forms. An unknown value is not treated as
zero, and opening a form does not silently turn inherited behavior into an
override. Mixed values in a multi-hit selection stay unset until you edit them.

Captured native hit inputs describe requests before the game applies context
filters. A shown zero means no request in that captured source; it is not a
promise about every possible battle interaction. Unmapped rows stay unknown.

Compiling native effect programs also requires LLVM's `clang`, `ld.lld`,
`llvm-objcopy`, and `llvm-nm` on `PATH`. Install that toolchain separately.

## ROM support and current limits

Editing is supported on verified **Japanese Rev.01 Black Ace and Red Joker**
original/M13 bases. Other ROMs can be opened for inspection, but CardStudio will
not write with guessed offsets when it cannot identify the layout. New native
effect backends share their reviewed implementation between Black Ace and Red
Joker through a guarded address map. Red Joker supports registered source,
support, selection and custom action programs, including mixed exports and
reading settings back from an exported ROM. Runtime evidence has a stated
scope; it does not cover every card, target or multiplayer interaction.

Most native cards have a partial editing path. The full effect library is still
incomplete: Acid Illegal (207) and Undead Rebirth (270) are deferred, and some
special interactions and battle contexts remain unverified. Secondary-input
editing, a visual animation/object/hitbox editor, and Noise/Kaizou Gear editing
are not finished. IDs398 and 400-406 are experimental; IDs407 and above do not
have a complete in-game allocation path.

Per-hit damage and native multipliers can take priority over the base damage
field. A draft control or JSON entry is not proof that an effect has an executable
backend. Export audits describe what was actually compiled.

Wi-Fi fingerprint isolation is not implemented. This release does not guarantee
that a modified ROM is kept apart from stock ROMs or a different mod build online.

## Checking a source checkout

```powershell
py -3 tools/release_audit.py
py -3 tools/smoke_release.py
py -3 tools/check_ui_layout.py
```

The audit checks the tracked files against `RELEASE_FILES.json`, checks registry
hashes, and rejects private game binaries. The smoke check starts the interface
and loads the current component library. It is not a gameplay test.

To also check a small damage edit and supported native compilation in memory:

```powershell
py -3 tools/smoke_release.py --rom "path\to\your\base.nds"
```

That check does not export a ROM or save state. The public registry contains
research references and hashes; the private captures needed to replay that
research are not distributed.

See [PUSH_GITHUB_RELEASE.md](PUSH_GITHUB_RELEASE.md) for the manual 0.3 push and
release steps, and [RELEASE_NOTES.md](RELEASE_NOTES.md) for the release notes.
The release uses an explicit file allowlist. Do not upload a ZIP of the entire
working directory.

## License and credit

Maintained by **UltimateArmorRockManX**. See [LICENSE.md](LICENSE.md) for the
PolyForm Noncommercial License 1.0.0 and [NOTICE](NOTICE) for the required notice.
Mega Man Star Force and its game assets belong to their respective owners.
