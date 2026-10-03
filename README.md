# Langrisser I (PSX) — English Translation

A work-in-progress English translation patch for **Langrisser I**, running on the
Japanese PlayStation release *Langrisser I & II* (Masaya / NCS, 1997). This repo
contains the **translation tooling, data, and a distributable patch** — it does
**not** contain any game data. You supply your own legally-owned disc.

> **Status: work in progress.** Menus, the in-battle command system, unit/class
> names, and large parts of the story script are translated. Some battle-scene
> screens are still being worked on.

---

## What's translated so far

- In-battle **command ring** (Move / Attack / Magic / Heal / Order / Summon)
- Order and other in-battle submenus (Fight / Attack / Defend / Move)
- Scenario-prep screen (Troops / Equip / Place / Sortie)
- Equip & shop menu (Equip / Buy / Sell)
- System / pause menu (Save / Load / Victory / Config / End)
- Config menu (Speed / Screen / Combat / Voices / Fast / Normal)
- Unit **class names** and **character names**
- Story **dialogue script** (in progress)

---

## Applying the patch

**You need your own copy** of *Langrisser I & II (Japan)* as a `.bin/.cue`
(MODE2/2352 rip). The patch applies to **Track 1 only**; Track 2 (audio) is
unchanged.

**Source disc the patch is built against — Track 1:**

| Hash  | Value |
|-------|-------|
| MD5   | `6ed6e5461125c39f7a14345bc19fc6d3` |
| SHA1  | `5477f40953b7051a531ad44239d1fb1ffb191321` |
| CRC32 | `B2EBDB90` |
| Size  | `673,483,440` bytes |

If your Track 1 doesn't match, the patch won't apply cleanly — you likely have a
different rip.

### Steps

1. Get an xdelta tool:
   - **Windows (GUI):** [Delta Patcher](https://github.com/marco-calautti/DeltaPatcher/releases)
   - **Any OS (CLI):** `xdelta3` (e.g. `apt install xdelta3`, `brew install xdelta`)
2. Apply `patches/Langrisser1_EN_WIP.xdelta` to your
   `Langrisser I & II (Japan) (Track 1).bin`.

   CLI example:
   ```
   xdelta3 -d -s "Langrisser I & II (Japan) (Track 1).bin" \
       patches/Langrisser1_EN_WIP.xdelta \
       "Langrisser I & II (English) (Track 1).bin"
   ```
3. Keep the original `.cue` (and Track 2) next to the patched Track 1, renaming
   to match if needed. Load the `.cue` in a PlayStation emulator (tested with
   PCSX-Redux).

---

## Building from source

The patch is produced by a set of Python 3 tools that edit the disc in place
(unpacking the LZ-compressed `IMG.DAT` font container, repainting font tiles,
and repointing the char-index menu tables in `LANG1.EXE`, with CD-ROM EDC/ECC
regenerated per sector).

```
# Point at a *copy* of your Track 1 .bin, then:
python src/lang1_menu.py apply "Langrisser I & II (Japan) (Track 1).bin"
```

Requires only Python 3 (no third-party packages for the core patcher). See
`docs/PROJECT_NOTES.md` for the full reverse-engineering notes — file formats,
the menu char-index system, tile layouts, memory addresses, and the techniques
used for each screen.

### Regenerating the distributable patch

With an original Track 1 and a patched Track 1, any xdelta3 tool produces the
`.xdelta`:
```
xdelta3 -e -9 -s original_track1.bin patched_track1.bin Langrisser1_EN_WIP.xdelta
```

---

## Repository layout

```
src/            Python patchers (lang1_menu.py is the main one)
src/tools/      Reverse-engineering + codec helpers (LZ, EDC/ECC, IMG, etc.)
data/           Translation data: char maps, font data, name tables, script text
patches/        Distributable xdelta patch (diff-only, no game data)
docs/           Project notes and setup notes
```

---

## Legal

This project is a fan translation. It contains **no copyrighted Nintendo/Masaya/
NCS game code or assets** — only original tooling, translated text written by the
project author, and a binary *diff* (xdelta) that is meaningless without a disc
you already own. *Langrisser* and all game content are property of their
respective rights holders. Dump and patch only discs you legally own.

## License

The tooling and translation text in this repository are released under the MIT
License (see `LICENSE`). This license covers **only** the contents of this repo;
it grants no rights to any game data, which is not included here.

## Credits

Translation and tooling by the project author, with reverse-engineering assistance.
Reference material from the Langrisser fan-translation community.
