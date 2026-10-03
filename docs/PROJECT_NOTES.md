# Langrisser I (PSX) English Translation — Project Notes

Goal: playable English patch for Langrisser I (disc 1 of "Langrisser I & II" JP).
User is "Warsong Jester". All RE verified by reproducing the langrisser12psx repo's
JP dumps 2032/2032 exactly.

## Environment caution
/tmp is wiped between sessions; the outputs mount can also RESET (tools/merged got
wiped once). Everything is regenerable from tools/. Backup copies kept in /tmp/backup.
Rebuild order: buildmap2 -> merge_script -> merge_extras -> insert -> patch_bin.
Game files carved to /tmp/files/LANG1 (re-carve from disc via ISO LBAs if missing).
Extract disc with npm 7zip-bin (chmod +x .../7za) into /tmp/game.

## Disc / files (Track 1, MODE2/2352, ISO9660)
LBA,size: LANG1.EXE(83,456704) FONT.DAT(758,27648) SCEN.DAT(2558,530432)
CLASS.DAT(754) FIGHT.DAT(749) IMG.DAT(531) FACE.DAT(772). Files read by NAME
via CdSearchFile at boot; each file's data sectors can be overwritten in place.

## SCEN.DAT
Header: 22 u32 sector-aligned offsets (21 scenario blocks + end). Block: offset
table (u32[n], word0/4=count) -> sections. Section2 = TEXT BANK (uncompressed):
its own offset table -> sub-sections 0=menu(146) 1=names(95) 2=items(143)
3=soundtest(501) 4=dict(239) 5=dialogue 6=misc 7=summary 8=endings(scen17 only,52).
Sects 0-4 identical in every block. Strings NUL-terminated, packed.

## Text encoding (dialogue engine)
byte 0x00=end. 0x01 aa=color, 0x02=player name, 0x03=number, 0x04 aa=dict[aa-1],
0x05=blank, 0x06 07=page break, 0x08=newline, 0x09 aa=name sect1[aa+1].
char byte c in 0x0a..0xf6 -> glyph c-0x0a; two-byte 0xf7..0xff: (c1-0xf7)*255+c2+0xec.
glyphmap.json = 979 glyphs. FONT.DAT: 1536 glyphs, 12x12 1bpp, 18 B each,
row-major MSB-first, loaded 0x80170400, glyph tile = base+glyph*18.

## Key EXE addrs (load 0x80010000, gp 0x8007e560)
0x80011ba4 decompressor(dst,src) — emulate w/ tools/mipsemu.py (proven).
0x80015b58(sect,idx) get text-bank string ptr. 0x80016304/0x800163c4 glyph draw.
0x8001632c x-advance +=3 units (1 unit=4px). PATCH -> +=2 (8px). File offset 0x6b2c
(= 0x800 header + 0x632c). Word 0x24420003 -> 0x24420002. DO NOT touch 0x800162a8
(=3, glyph VRAM upload width; changing it garbles all glyphs).

## EXE name tables (separate decoder, byte->glyph)
Decoder: byte>=0xb1 -> glyph=byte-0xb1; byte<0xb1 -> halfword table[0x80077eb8+b*2].
CLASS names: pointer array at 0x8007a4d0 (254 entries, class ID). Char names use a
DIFFERENT mechanism (array at 0x8007a940 points into 0x8004xxxx, NOT this encoding;
HUD char names still JP — unresolved).
Repo L1ExeBlock1.txt(255 #EN)=classes (idx k <-> pointer[k-1]); Block2=char names.

## Build 3 — REVERTED (hung at loader splash)
- FONT_EN.DAT: ASCII pixel font (PIL default, narrowed <=7px), glyph slots per
  tools/en_charmap.json (letters/punct 0-83, space 84, digits 85-94, accents 95-97).
- SCEN_EN.DAT (0x76000, fits in 259-sector slot): sects0-2 translated menu/names/
  items in all blocks; sect3/4 emptied to 1 NUL (unused by EN — no /4 or /9 emitted);
  5/6/7/8 = dialogue+misc+summary+endings; scen20 quiz. tools/insert.py + reflow.py.
- reflow.py: re-wraps each window to real geometry + repaginates (/6/7 hard page,
  /8 soft for prose). Budgets (chars/line,lines/page): dialogue 20x4, summary 22x6,
  quizd 18x3, quizm 18x4, endings 20x4, misc 20x1, names>=18, menu/items per-string
  from JP box width (EN=JP glyphs*1.5). MENU_OVERRIDES/ITEM_OVERRIDES/DESC_SET in
  insert.py hold hand-shortened strings for tiny boxes. Overflow report prints any
  UI string still exceeding its box (currently clean).
- LANG1_EN.EXE: class-name pointer table repointed to a new English string pool in
  free space at 0x8007ca94 (0x1070 free; pool 1151 B). 254 classes translated from
  repo EN. + advance patch. Only diffs vs orig: pool, ptr array, advance word.
- patch_bin.py: fresh copy of orig track1, writes SCEN(2558)+FONT(758)+full
  EXE(83), regenerates EDC/ECC (tools/edcecc.py, self-tested bit-exact).
  Output: outputs/"Langrisser I & II (English WIP) (Track 1).bin" + .cue.
  md5=97c54708801dec1b08818a4c23cbafc0.

## Known-good in testing (Warsong Jester screenshots)
Main dialogue, prologue, character name "Ledin" (equip), stats AT/DF/MP/MV.

## Remaining / next
- HUD character names still JP (array 0x8007a940 mechanism unresolved).
- しきはんい/しゅうせい (command range / modifier) labels on equip screen still JP
  hiragana (EXE, separate small strings).
- Name-entry screen unverified. Movies unsubtitled (.ssa files exist).
- ~25 dialogue lines fall back to repo-draft EN; 8 lines flagged 'place /2 manually'.
- Playtest each scenario; confirm dialogue never spills below box (lpp tuning).


## Build 3 REGRESSION + Build 4 (current, safe)
- Build 3 hung at the "LANGRISSER I&II" loader splash right after selecting
  Langrisser I, before the L1 title screen -> LANG1.EXE broke at load/init.
- Only EXE change in Build 3 was the class-name string pool relocated to
  0x8007ca94 + pointer array rewrite. That region is inside the gp global window
  (gp 0x8007e560; pool at gp-0x1acc) and, although not statically gp-referenced,
  it is loaded-preserved data whose disturbance breaks init. ROOT CAUSE not 100%
  proven but class-name EXE edits are the sole boot-path change vs booting Build 2.
- Build 4 = SAFE: LANG1.EXE gets ONLY the advance patch (0x6b2c 03->02, the exact
  Build-2 config the user confirmed boots to gameplay) + Build-3 SCEN (menus/items
  fixes, same structure as booting Build 2). Verified: EXE differs from original by
  the single advance byte only. md5=3290cab81accd6e095344c5193543322.
- Class names remain Japanese-garbled (cosmetic) until a PROVEN-safe insertion.

## Class-name insertion — how to do it safely next time
- In-place overwrite of the 132 unique class strings: 993 B available (fragmented
  slots), 1151 B needed -> OVER by 158, and 6 slots have only 3 usable chars. Not
  viable without heavy abbreviation.
- Relocation needs space that is (a) loaded & preserved, (b) not gp-global/BSS,
  (c) not code, (d) unreferenced. BSS clear at entry runs 0x8007eb80..0x800d7370,
  so avoid >=0x8007eb80. Candidate padding <0x8007eb80 must be proven unreferenced
  by scanning ALL 32-bit words (not just gp-relative) for pointers into it AND
  confirming it's past code end (~0x80074xxx). Safest of all: verify the chosen
  build actually boots in an emulator before shipping (can't test from here — rely
  on Warsong Jester, change ONE variable at a time).
- Class EN list: repo L1ExeBlock1.txt #EN[k+1] <-> class pointer[k]. Encoder:
  byte-0xb1 for glyph>=0 (or halfword table 0x80077eb8 inverse). All letters/space/
  apostrophe/period encodable; digits are NOT via this decoder.

## Build 5 — menu/item overflow fixes; md5=b4fc4f33bb657ca399b58bd34e33655c


## Build 6 — FFT font (current); md5=9034efbead9dea4ad83d4b1c19aaed68
- User supplied Final Fantasy Tactics font as font-white.psd (550x560, RGB, 1621857 B,
  in /tmp/backup). Grid: cell 10 wide x 14 tall, origin y=2, 55 cols x 40 rows.
  Char map (row,col): 0-9=(0,0..9); A-Z=(0,10..35); a-s=(0,36..54); t-z=(1,0..6);
  '!'=(1,7) '?'=(1,9) ':'=(1,15) '.'=(1,40) ','=(4,13) '-'=(4,11). Digits/letters
  max width 6px (fits 8px advance). Caps rows 0-9, descenders row 10.
- FONT_FFT.DAT = current FONT_EN.DAT base (JP glyphs + old punctuation) with FFT
  letters+digits+(. , - ! ? :) written in, VOFF=1 (shift down 1 -> caps rows1-10,
  desc row11). Built by ad-hoc script (re-extractable from PSD; see fft_preview.png).
- Disc = advance-only EXE + SCEN(build5) + FONT_FFT.DAT. Font-only change vs build5,
  data-only, boots-safe. Looks much cleaner/bolder than the PIL font.
- Remaining FFT punctuation not yet lifted (' " ( ) ; / etc. still from old font).
  Full FFT western-punct hunt = future polish.

## Font tool (browser)
- outputs/"Langrisser Font Tool.html": self-contained, renders any TTF/OTF (or system
  font) into the ASCII glyph slots at 8px, live preview, patches the one FONT.DAT
  sector + EDC/ECC in JS (verified vs disc bit-exact in node), downloads patched bin.
  Does NOT yet support the FFT bitmap as a preset (renders fonts only).


## Font tool v2 (browser) — FFT preset + pixel editor + custom preview
- outputs/"Langrisser Font Tool.html" now: (1) FFT preset (embedded 98 ASCII glyph
  tiles as base64 = FONT_FFT.DAT[0:1764], verified round-trip); (2) per-glyph pixel
  editor (click sheet or type char, 12x12 grid, click/drag toggle, Clear/Revert,
  dashed 8px advance marker); (3) custom multi-line preview textarea. Working state
  = GLYPHS{char->12x12}; TTF presets render via canvas, FFT loads embedded tiles,
  edits persist on top. Patch writes GLYPHS to all 98 ASCII slots + EDC/ECC (one
  sector). Edits from sliders re-render TTF (discard manual edits) by design.


## Build 7 — quiz blank-beat fix (current); md5=d8d14ca29c63dd10d73a550d0eeefc23
- Symptom: opening quiz showed extra empty "click-through" message boxes.
- Cause: /6/7 page break in the engine = clear box + wait for click, so every page
  split shows an empty box beat. Original quiz intro strings had ZERO /6/7 (each fit
  one box); my English was longer so reflow added breaks -> extra blank beats.
  Data verified 100% clean (no empty pages, no stray/color/blank codes, page-break
  bytes match original 06 07). Not a data corruption — purely the number of page
  splits.
- Fix: quiz box actually holds 4 lines x ~15 JP glyphs (proven by sect6 battle-
  tutorial pages). Widened reflow budget quizd/quizm 18x3/18x4 -> 21x4. Intro clicks
  dropped 20->15; strings 1,2,4,6,9 now single-box (no blank); most questions single
  page (Q30 still 3 pages, as in original). Font still FFT.
- RISK/verify: assumed goddess dialogue box (sect5) shows 4 lines like tutorial box
  (sect6). If the 4th line clips in-game, revert quizd to (21,3).
- To fully remove the last ~5 intro blanks, tighten wording of strings 0,3,5,7,8 to
  <=~84 chars (would edit WJ's script -> ask first).


## Build 8 — English class names (current, ISOLATED TEST); md5=d2c0c431ed5d532e0cba43749264af74
- Class names finally inserted the SAFE way (Build 3 hung because its pool went to
  0x8007ca94, a gp-global region cleared/used at init).
- Method: repack all 131 unique English class strings INTO the two existing
  class-string regions themselves (cluster A 0x8007a334 x406 B, cluster B
  0x8007e5d8 x746 B = 1152 B; English = 1151 B, fits with 0 overflow via first-fit).
  Rewrite the 254-entry pointer array (0x8007a4d0) to the packed addresses. NO new
  region touched. Pointer array + string bytes are read at class-DISPLAY time, not
  boot -> should be boot-safe. Verified: EXE diffs vs original are ONLY regionA,
  regionB, pointer array, advance word (0 stray bytes). tools/build_classnames.py.
- Encoder: byte = g2b[glyph] where g2b inverts the name decoder (byte-0xb1 for
  glyph>=0, else halfword table 0x80077eb8). All class names encodable, no digits.
- Disc = FFT font + quiz-fix SCEN + LANG1_CLASS.EXE (has advance patch). This is the
  ONE new variable vs the booting build 7, so if it boots, class names are safe.
- IF THIS BOOTS: same technique can do the in-battle command menu + HUD char names
  (find their tables, repack in place, repoint). IF IT HANGS: pointer-array rewrite
  or class-string region is the cause (unlikely since not touched at init).


## Build 9 — class names FIXED (current); md5=adc4f458a89975330f07ea36ca94fe06
### Root cause of Build 8's garbled classes (TWO bugs)
1) WRONG ARRAY BASE. Game indexes the class pointer table at **0x8007a4cc** (255
   entries, class k -> repo en[k]), NOT 0x8007a4d0. Code builds it at 0x80045cec /
   0x80055890 / 0x800558b0 (lui 0x8008 + addiu -0x5b34) and passes it as a0 with
   class id in a1 to draw fns 0x800454c4 / 0x800555c8 / 0x80055610.
2) WRONG ENCODER. The name decoder has SPECIAL-CASE bytes checked BEFORE the table:
   0x20->glyph 0x54(space), 0x30->0x5e('0'), 0x31-0x39->b+0x24('1'-'9'),
   0x47->0x1d0. Otherwise: b<0xb1 -> tbl16[0x80077eb8+b*2]; 0xb1<=b<=0xd6 -> b-0xb1.
   My old inverse ignored the specials and could emit 0x20/0x30-0x39/0x47 for
   ordinary letters -> those letters garbled (others rendered fine, matching the
   partial garble seen in-game). Verified: original 'ファイター' bytes cc a7 b2 c0 b0
   -> glyphs 27,75,1,15,74 (renders ファイター; with EN font = "Fv":u" == the
   Build-5 garble, confirming this IS the class decoder).
### The real constraint
Class-name encoding can only address 67 glyph slots: 0-37, 54, 73-94, 108,117,154,
160,235,238. Letters previously sat in slots (Q-Z 38-47, b-s 55-72) that are
UNREACHABLE -> impossible to spell them. FIX: re-laid out en_charmap so all
letters/space/underscore live in reachable slots (A-Z->0-25, a-z->26-37,54,73-83,
108,117, '_'->154, space->84 via byte 0x20, digits->85-94 via bytes 0x30-0x39 which
the specials map naturally). Punctuation/accents moved to non-reachable slots
(dialogue uses byte=glyph+0xa and can address any glyph, so it is unconstrained).
### Rebuild chain (all regenerated for the new layout)
tools/build_font_fft.py (FFT PSD -> FONT_FFT.DAT at new slots) ->
insert.py (re-encode all SCEN text) -> tools/build_classnames.py (class strings,
correct decoder inverse, base 0x8007a4cc, class k -> en[k]; placeholder class 0
points to original 0x8007a328 so it needn't be repacked) -> patch_bin.
Packed A 406/406, B 745/746, 131 unique. 254/255 classes decode correctly (class 0
is the untouched original blank). Stray diffs outside safe regions: 0.
### NOTE
tools/en_charmap.json CHANGED -> the browser font tool's embedded SLOTS map and FFT
base64 preset are now STALE and must be regenerated before reuse.


## Build 10 — Langrisser IV font (current); md5=acd2216c7a5d9a1d1c1696eec1c8f0b5
- Source: user-supplied SYSTEM.BIN (110592 B = 6144 glyphs) from Langrisser IV.
  FORMAT IS IDENTICAL to LangI FONT.DAT: 1bpp 12x12, 18 bytes/glyph, row-major
  MSB-first. Direct lift, no conversion. Glyphs only ~5px wide (roomy at 8px
  advance); caps rows 1-8, descenders to row 10, row 0 free for diacritics.
- L4 char -> glyph index: 0x00 space; 0x01-0x06 = " # $ % & ' ; 0x07-0x10 = 0-9;
  0x11-0x17 = ( ) * + : ; @ ; 0x18-0x31 = A-Z; 0x32 '['; 0x33 '`';
  0x34-0x4D = a-z; 0x50 ',' 0x51 '.' 0x52 '?' 0x53 '-' 0x54 '/'.
  0x4E and 0x4F and 0x55-0x6B are BROKEN/fragmented in the raw file (the L4
  translation team's chart was captioned "gap diaeresis restored" = they fixed
  them). So '!' is HAND-DRAWN and all accents are COMPOSED from clean base letters
  + diacritics (tools/build_font_l4.py: diaeresis/acute/grave/circumflex/tilde/
  ring/cedilla; letter shifted down 1 row when it needs headroom).
- Accents added to en_charmap (non-reachable slots are fine - dialogue uses
  byte=glyph+0xa and can address any glyph): ö ü ä ë ï é á í ó ú è à ì ò ù ê â î
  ô û ñ å ç Ö Ü Ä É Å Ç Ñ. charmap now 125 entries. Script currently only needs
  'ö' (Böser); rest are available for future names.
- Chain: build_font_l4.py -> insert.py (re-encode SCEN) -> build_classnames.py ->
  patch_bin. Verified on disc: font/SCEN/EXE match, classes 1/4/6/71 =
  Fighter/Gladiator/Knight/General, 0 checksum-invalid sectors.
- FONT_FFT.DAT (build_font_fft.py) retained as the alternative font.


## Build 11 — Böser umlaut + font tool updated (current)
- Class names CONFIRMED WORKING in-game (Volkoff=Sword Master, Böser=Dark Master).
- 'Boser' rendered without umlaut because the NAMES table (SCEN sect1 entry 80) was
  spelled 'Boser' while the DIALOGUE says 'Böser'. Fixed via NAME_FIXES in
  insert.py {'Boser':'Böser'} so it survives rebuilds. Verified on disc: name[80]
  = 'Böser'. (ö = slot 70 -> SCEN byte 0x50.)
- Font tool ("Langrisser Font Tool.html") updated for the new layout:
  * SLOTS map replaced with the current 125-entry en_charmap (incl. all accents).
    NOTE: use a lambda in re.sub when injecting JSON or Python eats the backslash
    key ("\\") and breaks the JS object.
  * Embedded default font = Langrisser IV (tiles 0..154, 2790 B base64), preset
    renamed "Langrisser IV (recommended)" and is the default on load.
  * Patch routine is now MULTI-SECTOR aware: glyph slots now reach 154 (>2048 B),
    so tiles span FONT.DAT sectors 0-1. fontOff() maps a FONT.DAT byte offset to
    the right disc sector and only the touched sectors get EDC/ECC regenerated.
  * Verified in node: embedded tiles == FONT_L4.DAT, accents present, backslash key
    intact, and fontOff() mapping reproduces the on-disc font byte-for-byte.


## In-battle COMMAND MENU = GRAPHICS, not text (investigation)
- 移動/攻撃/魔法/治療/指令 are NOT in any SCEN text section and NOT encodable via the
  EXE name encoding. Searched every section + EXE. They are IMAGES.
- ## IMG.DAT format (DECODED)
  Container: u32 offset table (entry0/4 = count = 346 entries), then LZ-compressed
  blobs (SAME compressor as SCEN, decompress via 0x80011ba4 / tools/mipsemu.py).
  Decompressed blob = 8-byte header + pixel data.
  Header: u16 x2 (zero), then u16 w_tiles, u16 h_tiles. Image is LINEAR 4bpp,
  width = w_tiles*8 px, height = h_tiles*8 px, data = W*H/2 bytes.
  (NOT tiled - linear rows, 2 px per byte, low nibble = left pixel.)
- Decompressed 284/346 entries OK; 62 fail in the emulator (27,29-35,39-62,122-136,
  150-164,180,345) - likely need more emu steps or an unsupported opcode path.
- FOUND SO FAR:
  * entry 339 = 魔 , entry 340 = 法  -> the "Magic" command menu item (individual
    16x16 kanji images!). Other menu kanji likely among the 62 failed entries.
  * entry 342 = UI ATLAS (128x88): stat labels ATDFMPVHPL, digits, AND the
    しきはんい / しゅうせい equip-screen labels, plus katakana rows used by the HUD.
    Translating this ONE image fixes the equip labels + stat text.
  * entry 000 = HUD bar graphics; 003 = "SCENARIO" text; 344 = big digits.
  * contact sheet: outputs/img_contact.png (all 232 renderable entries).
- ## BLOCKER for inserting edited graphics
  I have a DECOMPRESSOR but no COMPRESSOR. Options:
  (a) literal-only LZ output (format: bit1 + bit1 + 8 data bits per byte = 10 bits/
      byte, ~1.25x expansion; END = all-ones match code). Easy, but bloats data.
  (b) write a real match-emitting compressor (verify by round-tripping through the
      proven decompressor).
  IMG.DAT is 439404 B in 215 sectors (440320) => only ~916 B slack, so (a) is only
  viable for a couple of small kanji; the UI atlas needs (b) or relocation.


## LZ CODEC — tools/lzcodec.py (DONE, verified both directions)
Full token grammar reverse-engineered from LANG1.EXE (decoder 0x80011ba4; bit
readers getbit 0x80011990 / getbits8 0x800119ec / getbits4 0x80011a54; copy
0x80011acc; dist helpers 0x80011b28 (4-bit) and 0x80011b70 (8-bit)):
  1 1              +8bit   -> literal byte
  1 0 0            +4bit   -> literal 0..15
  1 0 1 0 0 / 1 0 1 0 1 / 1 0 1 1 0 / 1 0 1 1 1 -> literal 0x10 / 0x30 / 0x80 / 0xFF
  0 0              +4bit d -> copy len1     (4-bit dist: 0 => 16)
  0 1 0            +4bit d -> copy len2
  0 1 1 0          +4bit d -> copy len3
  0 1 1 1 0        +8bit d -> copy len2     (8-bit dist: 0 => 256)
  0 1 1 1 1 0      +8bit d -> copy len3
  0 1 1 1 1 1 0    +8bit d -> copy len4
  0 1 1 1 1 1 1 0  +4bit L +8bit d -> copy len L+5 (5..20)
  0 1 1 1 1 1 1 1  -> END
copy(dist,len) copies forward byte-by-byte from out-dist (overlap OK).
CRITICAL GOTCHA: the 4-bit-dist tokens resolve 0 => 16 (in helper 0x80011b28);
ONLY the 8-bit-dist path lets copy() turn 0 => 256. Getting this wrong makes the
decoder read before the buffer start.
BIT-READER QUIRK (faithfully reproduced in Writer): an 8-bit read while byte-
aligned (bitcount==8) consumes a WHOLE fresh byte, bypassing the bit buffer.
- decompress(): validated == emulator output on ALL 284 emulator-decoded entries,
  and unpacks 345/346 IMG.DAT entries (345 still fails).
- compress(): optimal DP parse (cost table per token). Output verified BY THE GAME'S
  OWN DECOMPRESSOR (emulated) on 8 entries. Produces 8-16% SMALLER than the
  original game data (ratio 0.84-0.92) => re-inserting edited graphics has room to
  spare; no size pressure on IMG.DAT.

## Command-menu graphics hunt (IN PROGRESS)
IMG.DAT unpacked to /tmp/img_all (345 entries). Format: 8-byte header
(u16,u16, w_tiles, h_tiles) then LINEAR 4bpp, W=w_tiles*8, H=h_tiles*8.
Identified: 000 HUD bar; 003 "SCENARIO"; 018-021 equipment icons (32x80);
337/338 vertical stat labels (16x40); 339=魔 340=法 (16x16); 342 UI ATLAS
(128x88: AT/DF/MP/HP labels, digits, しきはんい/しゅうせい, katakana); 344 big digits.
NOT FOUND YET: 移動/攻撃/治療/指令 menu kanji. Not in IMG.DAT small entries, not in
any SCEN text section. FIGHT.DAT is not an offset-table container (word0=0x120012);
MAP.DAT does have one (15 entries). Next places to look: SCEN per-block graphics
sections (5+), MAP.DAT entries, raw 4bpp blocks inside LANG1.EXE.


## Build 12 — GRAPHICS PIPELINE PROOF OF CONCEPT (current)
md5=afd6e4ce7e01e8d1587f87a4b2eee847
- tools/gfx.py: IMG.DAT unpack / grid edit / repack. rebuild() keeps ORIGINAL
  compressed bytes for untouched entries, recompresses only edited ones, rewrites
  the offset table. Verified: rebuild with NO edits reproduces IMG.DAT byte-for-byte.
- tools/edit_atlas.py: PoC edit of entry 342 (UI atlas, 128x88).
  ATLAS LAYOUT = 8x8 cell grid, text palette index 1 on background index 7:
    y=0  A T D F M P V H P L            (stat labels)
    y=8  + - 0 1 2 3 4 5 6 7 8 9 10 ±
    y=16 . % / (arrows) a A P P R Q S Z C M D
    y=24 し き は ん い ゅ う せ X + icons   <-- equip label glyphs
    y=32..63 katakana rows (HUD names)
    y=64..79 gauges/bars
    y=80 big digits + 地形
  Equip labels are COMPOSED from y=24 cells:
    "しきはんい" (command range) = cells x=0,8,16,24,32
    "しゅうせい" (modifier)      = cells x=0,40,48,56,32   <-- SHARES cells 0 and 32
  Because the two labels share cells, they cannot both be spelled independently.
  PoC wrote R a n g e | M o d into x=0..56 -> label A should read "Range";
  label B will reveal its true cell order in-game (expected "RMode").
- Rebuilt IMG.DAT 439404 -> 439101 B (fits, 303 B slack). 344 untouched entries
  byte-identical; edited entry verified by the GAME's own decompressor.
- Disc: SCEN(2558) + FONT_L4(758) + LANG1_CLASS.EXE(83) + IMG_EN.DAT(531, 215
  sectors). All checksums valid.
- PIPELINE IS PROVEN: decompress -> edit pixels -> recompress -> rebuild container
  -> patch disc -> verify. Any IMG.DAT graphic can now be translated.

## Command-menu hunt — still not located
Ruled out: all SCEN text sections; IMG.DAT small entries (18-21 are equipment
icons, 337/338 are vertical stat labels, only 339=魔 340=法 are 16x16 kanji);
SCEN per-block non-text sections (no image-shaped blobs); MAP.DAT (map data, not
images); raw/u16 glyph-index searches (only coincidental 2-byte hits).
NEXT STEP (definitive): find the CODE that draws the in-battle command window and
see what it reads. The menu appears on unit-select; trace from the battle UI draw
routines. 魔/法 existing as standalone 16x16 images suggests menu items ARE images,
so the remaining 8 kanji should exist somewhere similar (possibly inside a larger
sheet, or in FACE.DAT / an unscanned container).

## Build 13 + MENU TRACE (Warsong Jester screenshot: equip/shop screen still JP)
Trigger: user asked "was this supposed to have changed" — equip-screen stat
labels しきはんい/しゅうせい and shop buttons still Japanese after Build 12.

FINDINGS (static trace of LANG1.EXE + IMG.DAT + SCEN.DAT):
1. Boot file loader @0x80011684: 15 files, 0x18-byte records based at 0x800a69a0
   (runtime-filled). Filename ptr table @vaddr 0x80077cb0, IMG.DAT = file index 0.
2. Equip stat labels しきはんい/しゅうせい live in the UI atlas — present in BOTH
   IMG.DAT entry 0 (128x128) AND entry 342 (128x88), identical y=24 cell row.
   Build 12 edited only 342 -> no on-screen change -> live screen reads entry 0.
   Build 13 edits BOTH (edit_atlas2.py); disc patched in place at LBA 531,
   0 bad checksums, 343 other entries byte-identical. TEST PENDING.
   (Shared-cell caveat still holds: label A="Range" ok, label B renders "RMode".)
3. TEXT vs IMAGE resolved:
   - Menu LIST strings ARE text in SCEN.DAT block0 sect0 (menu, 146 strs):
     spell names[16-47], unit types[103-120], 購入リスト[75], 売却リスト[76],
     /2の装備[66], save/prompt strings, etc. Fully translatable via insert.py.
   - Standalone shop buttons 装備/購入/売却, title アイテム装備, and command-menu
     items 移動/攻撃/治療/指令: NOT in any SCEN text section (exact-match scan of
     all 21 blocks = 0 hits), NOT in EXE as dialogue text (the 0x6acb4 b1b2 hit
     is coincidental class-name-pool bytes).
   - IMG.DAT small-entry census: only 4 small entries — 17,23 (32x32 icons),
     339,340 (16x16 kanji). 339/340 rendered (ink=palette value 3) = 魔 / 法.
     No other menu kanji exist as standalone images. Vertical/strip entries
     (16x96,32x48,32x80,32x128,128x16) are all icons/terrain/gauges, no kanji.
     Entries 326/327 (unparseable img header) = BGR555 CLUT/palette data, not tiles.
CONCLUSION: command menu + shop buttons draw 16x16 kanji TILES; only 魔/法 sit in
IMG.DAT. The remaining menu kanji tiles must live elsewhere (raw/uncompressed in
LANG1.EXE or another file) OR be drawn by the menu code from a tile bank not yet
located. DEFINITIVE NEXT STEP: emulate/trace the command-window draw routine
(appears on unit-select) — find where entries 339/340 (or the 16x16 tile blitter)
are read; siblings reveal the source of the other kanji.
Der Langrisser (SNES) toolchain (uploaded) confirms the sister engine draws shop
menu items as VWF font text; its decomp.c/font tools are cross-reference material.

## Build 14 — equip labels DONE properly (Range/Bonus) + bg fix + DRAW TRACE
Test result: Build 13 changed the labels on screen -> CONFIRMED equip screen reads
IMG.DAT entry 0. But (a) black box behind labels, (b) shared-cell 'RMode'.
DRAW ROUTINE TRACED (LANG1.EXE @0x8002d0a0): equip stat panel copies fixed 20-byte
records from data tables at vaddr 0x80010298/0x2ac/0x2c0/0x308/0x314/0x320 onto the
stack, then blits atlas tiles. Atlas entry0 is 16 tiles wide; label row y=24 = tile
row 3. Tile lists found in EXE .data:
  label A "しきはんい" tiles [48,49,50,51,52] @file 0xaac (vaddr 0x800102ac)
  label B "しゅうせい" tiles [48,53,54,55,52] @file 0xae4 (inside 0x2c0 block)
Shared tiles 48 & 52 -> labels can't be spelled independently by pixels alone.
FIX (edit_atlas3.py): draw 'Range' into tiles 48-52; draw 'Bonus' into FREE tiles
57-61 (row3 cols9-13, x=72..104, confirmed ink=0); repoint label B in EXE
0xae4: [48,53,54,55,52]->[57,58,59,60,61]. bg index 7->0 (transparent) fixes box.
EXE diffs vs orig = 6 bytes only: 0xae4/6/8/a/c (label B) + 0x6b2c (advance). Tiny
in-place data change, no relocation -> boot-safe expected. Disc patched: IMG @531
(215 sec), full EXE @83 (223 sec), 0 bad checksums. IMG rebuilt only tiles 48-52 &
57-61; all other atlas cells pristine (no regression to other screens using row3).
Menu/names/items text = already 100% English (0 JP strings) — no text easy-wins left.
NEXT: same tilemap-table mechanism (records @0x80010280+) should also drive the
in-battle command window + shop buttons (装備/購入/売却) + title アイテム装備; map
those records to their atlas tiles / find their kanji tile source, then translate.

## Build 15 — REVERT Build 14 regressions (class names + Bonus garble)
Build 14 broke TWO things (Warsong Jester screenshot):
1. Class name "Fighter"->"bpBPo": I wrote a PRISTINE-based EXE, dropping the
   class-name insertion. FIX: base EXE = /tmp/backup/LANG1_CLASS.EXE (1518-byte
   class-name diff + advance 0x24420002), NOT pristine. LESSON: any EXE rebuild
   MUST start from LANG1_CLASS.EXE, never pristine LANG1.EXE.
2. "Bonus" garbled: repointed label B to tiles 57-61 (row3 cols9-13). Those cells
   are NOT blank in pristine (they hold ± % / arrow UI in palette values 2/3) AND
   more importantly tile indices 57-61 are NOT addressable-in-VRAM the way 48-55
   are -> the tile->VRAM u,v mapping is NOT simply row*16+col. Only tiles the
   original UI uses (48-55 on row3) are proven addressable. My free-tile theory
   (any blank cell in the used bbox is in-VRAM) is FALSE.
Build 15 = SAFE: EXE=LANG1_CLASS.EXE (no label repoint, label B stays
[48,53,54,55,52]); atlas draws Range into tiles48-52 + 'Mod' into tiles53,54,55,
bg=0. So label A="Range", label B="RMode" (clean, shared tiles 48/52 force
R..e). cols>=9 untouched. Disc: IMG@531 + EXE@83, 0 bad checksums.
TODO for true "Bonus": trace the equip blit function (starts ~0x8002d0a0, marshals
20-byte records from tables @0x80010298/2ac/2c0/308/314/320 onto stack, draws
later) to recover the tile-index -> VRAM u,v formula; then pick 5 genuinely
addressable free tiles and repoint label B. Shared-tile constraint means without
a repoint, label B is locked to R__e.

## Build 16 — equip label BLIT TRACE result: 64px texture window -> Range/Raise
Full trace of equip draw (func 0x8002d098..0x8002d768):
- Label draw records marshaled from tables @0x800102xx; helper 0x8002cfd0 is the
  number->2-digit-tile formatter (digit d -> tile 0x12+d, i.e. digits at tiles
  18-27 = atlas row1 cols2-11). CONFIRMS tile index = atlas cell (col=t%16,
  row=t//16), 16-wide grid. Low-level primitive setup at 0x8001bc38.
- KEY: the label glyph blit uses a 64px-wide TEXTURE WINDOW -> only atlas cols 0-7
  (u<64) are addressable for the label row; u>=64 WRAPS (that's why Build 14 tiles
  57-61 garbled, not a bug in my edit). So row3 addressable = tiles 48-55 (8 total).
- Labels A & B share tiles 48 (pos0) & 52 (pos4). Two 5-char words must share
  first+last glyph. 8 tiles exactly fit two 5-char words that share first+last.
- => literal independent "Bonus" is IMPOSSIBLE next to "Range" (would need 10
  distinct addressable tiles; only 8 exist). Optimal clean pair = Range/Raise:
  A[48,49,50,51,52]=R,a,n,g,e ; B[48,53,54,55,52]=R,a,i,s,e. No EXE change, no
  repoint, no addressability risk. Draw tiles 48-55 = R,a,n,g,e,a,i,s.
- Build 16 = atlas-only (EXE stays LANG1_CLASS.EXE). IMG@531, 0 bad checksums.
LESSON: atlas label edits are limited to the per-label 64px texture window; can't
freely relocate tiles. For >8-tile menus, must edit within each menu's own window.
NEXT (other menus): shop buttons 装備/購入/売却, title アイテム装備, in-battle command
menu 移動/攻撃/魔法/治療/指令 — find their draw records + texture windows + kanji tile
source (only 魔/法 exist as IMG 339/340; rest unlocated). Same record mechanism
likely; each menu has its own window so widths differ.

## Build 17 — equip labels FINAL: Area / Perk (user choice)
Constraint recap: label row = 64px texture window = 8 tiles (48-55). Two 4-letter
independent words fit exactly (no shared tiles). Atlas row3: 48=A 49=r 50=e 51=a
(Area) ; 52=P 53=e 54=r 55=k (Perk). Records repointed in EXE (base LANG1_CLASS):
  label A 0xaac [48,49,50,51,52]->[48,49,50,51,0]
  label B 0xae4 [48,53,54,55,52]->[52,53,54,55,0]
Trailing 0 = blank (proven: original records had trailing 0s that rendered
nothing). EXE = 3 byte diffs vs LANG1_CLASS (0xab4,0xae4,0xaec) + inherits class
names + advance. Disc: IMG@531 + EXE@83, 0 bad checksums. VERIFY: labels read
"Area"/"Perk" cleanly, no trailing artifact (only unproven bit is 0-at-pos4).
Reusable technique for other menus: (1) find the menu's draw record (tile-index
list) in EXE .data near 0x800102xx-ish, (2) find its texture-window width, (3)
draw English into the atlas tiles within that window / repoint the record.

## Build 18 — REVERT to Range/Raise (user: park deeper menu work as later project)
Build 17 (Area/Perk) test: atlas letters changed but labels showed "AreaP"/"AerkP"
= ORIGINAL records [48,49,50,51,52] & [48,53,54,55,52] with new atlas letters.
=> the EXE record repoint at 0xaac/0xae4 DID NOT take effect this time, even though
Build 14's 0xae4 repoint DID change label B. PUZZLE for later: the label records
are likely RELOCATED/regenerated at runtime (copied from another source, or these
static tables are re-inited), so static edits to 0xaac/0xae4 don't stick reliably.
Must find where the records are populated at runtime before repointing works.
Build 18 = SAFE Range/Raise: atlas tiles 48-55 = R,a,n,g,e,a,i,s; EXE =
LANG1_CLASS.EXE (original records, NO repoint). label A=[48,49,50,51,52]=Range,
label B=[48,53,54,55,52]=Raise. Disc IMG@531 + EXE@83, 0 bad checksums. SHIPPED.

### LATER PROJECT (flagged by Warsong Jester): menu graphics translation
Scope: equip labels literal Bonus/Perk (needs record repoint that STICKS),
shop buttons 装備/購入/売却, title アイテム装備, in-battle command menu
移動/攻撃/魔法/治療/指令. Blockers to solve: (1) why static record repoints don't
persist (runtime re-init of the 0x800102xx tables?) — trace the code that writes
these tables at screen-init; (2) kanji tile SOURCE for command/shop menus (only
魔/法 exist as IMG 339/340; rest unlocated — likely a kanji tile bank in EXE/other
file or drawn from FONT.DAT via an unfound menu table); (3) each menu's texture-
window width. Technique proven on equip labels (atlas tile edit within window).

## Kanji tile source hunt — FULL menu-render architecture reversed (this session)
GOAL: find source of 装備/購入/売却 (shop buttons), アイテム装備 (title),
移動/攻撃/魔法/治療/指令 (command menu).

MENU ARCHITECTURE (fully traced):
- Menu widget system: 0x8001b2ac/0x8001b174 create menu; 0x8001c674 add-item
  (a0=menu,a1,a2=x,a3=y, [sp+0x10]=sect, [sp+0x14]=idx); 0x8001b324 finalize.
- Item label draw: 0x80015c8c(x,y,sect,idx) -> 0x80015b58(sect,idx) walks
  NUL-terminated strings in subsection `sect` of text bank = 0x8001eec0(2) =
  resource 2 (pointer table @0x80163a00, slot 2 = current block's SCEN text-bank
  section2). idx is 1-based. Then 0x80015c20 draws the string with the font.
  => ALL text-based menus (spell lists, unit lists, objectives sect6, shop item
  lists) are SCEN text-bank strings and ARE translatable via the existing pipeline.
- 0x80011f68(entry,x,y,ot) = draw IMG.DAT sprite by entry index. 50 call sites,
  all entries <=0x158(344). Kanji IMG entries: ONLY 339=魔,340=法, drawn on the
  EQUIP screen (fn 0x80047a64) as the "usable magic" indicator (conditional), at
  separate positions -> they are standalone 魔 / 法 indicators, NOT a 魔法 menu item.

DEAD ENDS (exhaustive) for 装備/購入/売却 / アイテム装備 / 移動/攻撃/治療/指令:
- NOT standalone strings in ANY SCEN text-bank subsection, ANY of 21 blocks
  (exact-match search = 0 hits; only appear inside longer strings like 購入リスト,
  or as SFX names in sect3 soundtest e.g. 装備[53]).
- NOT hardcoded FONT glyph indices in code (immediate search = coincidental only).
- NOT standalone IMG.DAT sprites (only 魔/法); not baked into window frames
  (334/335 = stone borders, clean); IMG small-entry census exhausted.
- NOT in FACE.DAT as kanji-sized images (512 entries: raw portraits + nested
  sub-containers; 41 LZ-decode, 0 kanji-sized). Coincidental u8/dialogue hits only.
- NOT dialogue-encoded or u16 glyph-index strings in EXE/FACE/DATs.

CONCLUSION: these specific menu kanji are graphics that don't exist as static
standalone tiles in any container reachable by file inspection. Most likely a
menu-kanji tile bank that is composed/decompressed into a scratch/VRAM buffer at
runtime in the shop/battle context (or a nested FACE sub-container reached only
then). Static analysis has been exhausted.

DEFINITIVE NEXT STEP = DYNAMIC: run the disc in a debugging PSX emulator
(PCSX-Redux / no$psx / Mednafen-debugger), open the shop, dump VRAM to see the
kanji tiles, and breakpoint the tile-upload (LoadImage/DMA) to trace the source
address -> map back to a file/offset. Needs an emulator w/ debugger (not available
in this sandbox). Everything else (text menus, dialogue, class names, equip
labels) is done and translatable.

## VRAM dump analysis (Warsong Jester provided vram.bin from DuckStation @ shop)
vram.bin = 1MB (1024x512 16bpp). Findings:
- CONFIRMED: Range/Raise equip labels render correctly on the real shop screen.
- Menu kanji (装備/購入/売却 buttons, title アイテム装備, cmd menu) are a dedicated
  16x16 pixel font, VISUALLY DISTINCT from 12x12 FONT.DAT (compared 装: 0.61 match
  to scaled FONT.DAT -> different font). Extracted clean 16x16 bitmaps of the 6
  shop-button kanji from the framebuffer (templates_check.png good).
- The kanji appear in VRAM ONLY in the two framebuffers (0,0)+(0,256) and the title
  bar — NO persistent 16x16 font texture cache anywhere in VRAM. EXE debug strings
  in the disc contain "tpage:/clut:/tw (%d,%d)" -> GPU textured w/ texture windows,
  so the font is uploaded TRANSIENTLY (blit then VRAM reused).
- EXHAUSTIVE file search for the 16x16 kanji (装/購/備 shapes) = NO MATCH in:
  LANG1.EXE, IMG.DAT (raw+LZ entries), FONT.DAT, FIGHT/CLASS/COL/MAP.DAT, FACE.DAT
  top-level — tested 1bpp & 4bpp, row & column major, MSB & LSB bit order.
- ISO map: root has LANG1(530), LANG2(13137), LANG1.EXE(83,456704), LANG2.EXE(306),
  MOVIE. LANG1 files: IMG(531,439404) FONT(758) SCEN(2558) FACE(772,3657728)
  CLASS(754) FIGHT(749) COL(747) MAP(746) VOICE(2817). LANG2 has its own set
  (BG.DAT lba25130 4MB is Langrisser II bg, not used by Lang I shop).
CONCLUSION: 16x16 menu font is in a LANG1 file but in a nested/differently-packed
or differently-compressed container not yet cracked.
BEST NEXT ARTIFACT: a MAIN RAM dump (2MB) from DuckStation at the shop screen. The
decompressed 16x16 font lives in main RAM (it's the source the CPU/GPU draws from);
with RAM+VRAM I can locate the full font, extract it, and trace which decompress
produced it -> file+offset. Alternatively breakpoint decompressor 0x80011ba4 on
shop-open to log its src (file) / dst.

## RAM dump + savestate analysis (shopram.bin 2MB, shopsavestate.sav)
- RAM address mapping verified: EXE text at RAM 0x10000 matches LANG1.EXE (0x800+).
- FONT.DAT is NOT present anywhere in the shop RAM dump -> the shop does NOT use the
  12x12 dialogue font. Confirms a separate menu font.
- Searched shop RAM (2MB) for the 16x16 kanji (装/購/備 from VRAM) in EVERY format:
  1bpp row/col MSB/LSB, 4bpp (nonzero & per-index ink), 16bpp. BEST correlation
  anywhere = 0.76 (= random noise for a 256-px pattern). Font is NOT in RAM as a
  bitmap.
- Searched VRAM 4bpp plane, all 8 orientations: best 0.76 -> font NOT a persistent
  VRAM texture either.
- Re-searched IMG.DAT decompressed entries 4bpp per-ink-index: best 0.78 -> not there.
CONCLUSION (definitive): the 16x16 menu font is decompressed DIRECTLY TO VRAM,
blitted to the framebuffer once, and its VRAM/RAM scratch is reused -> it exists as
a bitmap only transiently. Static dumps taken while the shop is *displayed* (not at
the decompress instant) cannot contain it. It lives compressed in a LANG1 file in a
nested/alt-packed container not yet cracked (FACE nested sub-containers unchecked).
NEXT OPTIONS:
 (A) Fully recurse-decompress FACE.DAT nested containers + search (one remaining gap).
 (B) DuckStation debugger: exec breakpoint @0x80011ba4 (decompressor(dst=a0,src=a1)),
     enter shop, log a1(src) each hit -> map src to file+offset = font source.
 (C) VRAM dump captured at the EXACT frame the shop menu first appears (font still in
     VRAM before scratch reuse).
Have clean 16x16 bitmaps of 装備購入売却 extracted from VRAM (templates_check.png) for
designing English replacements once source is found.

## Menu-font hunt — final state (breakpoint + RAM/VRAM dumps, method validated)
- Breakpoint @0x80011BA4 confirmed working: sample hit decompress(dst=0x801CFC00,
  src=0x800F9066). Fires constantly (it decompresses ALL graphics).
- FILE-LOAD MAP (from shop RAM dump, matching file bytes to RAM):
    IMG.DAT   @ RAM ~0x0F8000 (len 0x6b46c)   <- src 0xF9066 was an IMG title entry
    MAP.DAT   @ ~0x16AA00
    COL.DAT   @ ~0x16B000
    FIGHT.DAT @ ~0x16C000
    CLASS.DAT @ ~0x16E800
    FONT.DAT  @ ~0x170400 (12x12 dialogue font IS resident; head bytes reused)
    SCEN/FACE  not fully resident (streamed/on-demand).
- SEARCH METHOD VALIDATED: finds 魔 (IMG entry 339) at corr 1.0. Trustworthy.
- Menu 16x16 font vs FONT.DAT 12x12 scaled: DIFFERENT fonts (font_vs_menu.png) —
  distinct stroke layout, not FONT.DAT.
- Menu-font 装 best correlation everywhere: RAM 0.76, VRAM(4bpp all orient) 0.76,
  IMG(4bpp per-index) 0.78, FACE(top+nested) 0.76, 8bpp 0.75, 1/4/16bpp all fail.
  = NOISE LEVEL everywhere. The font is NOT present as a bitmap in RAM, VRAM, or any
  file's decompressed entries.
CONCLUSION (final): the 16x16 menu font is decompressed straight to VRAM at the
instant a menu opens and immediately overwritten; its compressed source is in a
LANG1 file region that is NOT a standard offset-table entry (raw sub-region or a
container my parser doesn't recognize), so neither dumps-after-the-fact nor
entry-wise file decompression reveal it. The ONLY capture that pins it is the a1
(src) of the specific decompress call at menu-open (breakpoint), which then maps via
the file-load map above to a file+offset. Everything else in the translation is done.

## ★ MENU KANJI FONT FOUND (breakpoint trace, PCSX-Redux) ★
Warsong Jester's PCSX-Redux Lua breakpoint on decompressor 0x80011ba4 (return-false
removed to keep it armed; Enable Debugger + Interpreter required) logged all
decompress sources on scenario load. Key insight (WJ): the menu font loads ONCE at
SCENARIO START (kanji appear on the prep screen), stays resident, so opening
item-equip later triggers no new decompress.
Decompiled every logged src from the RAM dump -> found kanji-grid sheets at RAM
0x101ca2 / 0x102b02 / 0x1038f2. Matched the compressed bytes back to the disc:
  => IMG.DAT file offsets 0x9be4 / 0xaa44 / 0xb834 = IMG ENTRIES 37, 38, 39.
Each is 128x128 4bpp = 8x8 grid of 16x16 kanji/katakana glyphs (the MENU FONT).
Why earlier searches missed it: (a) never rendered entries 37-39 (mid-file, not in
the 328-344 UI cluster I inspected); (b) template-matching used the VRAM-RENDERED
glyph which differs from the stored glyph -> always ~0.76 (noise). The font WAS in
IMG.DAT all along. rendered: kanjifont_37/38/39.png.
NEXT: map which cells = 装備/購入/売却 (shop), アイテム装備 (title), 移動/攻撃/魔法/
治療/指令 (command menu); edit those 16x16 cells to English (a 2-kanji word = 32x16
px for the English word) via the proven gfx.rebuild pipeline (edits only the changed
entry, keeps others byte-identical). Same technique as equip labels.

## Menu-font editing — where it stands (honest)
- Found kanji graphics in IMG.DAT entries 37/38/39 (128x128 4bpp, anti-aliased,
  loaded at scenario start). BUT slide-matching the VRAM shop glyph 装 against them
  = 0.71 max (noise). Also 0.75 vs the gap-region small-glyph sheets (166041/1660d9),
  0.85 vs everything else. => entries 37/38/39 are the SCENARIO TEXT kanji, NOT the
  shop-button font.
- Root obstacle: the on-screen shop kanji (装備/購入/売却) do NOT correspond
  pixel-for-pixel to ANY stored bitmap found (files, RAM, VRAM textures, kanji
  sheets) at better than ~0.85. They appear to be transformed/scaled/composed at
  draw time, so bitmap-matching cannot locate their editable source. Tried: 1/4/8/
  16bpp, row/col major, MSB/LSB, nonzero & per-index ink, position-sliding, 12/14/16
  px sizes, de-tiling, on RAM/VRAM/IMG/FACE/EXE and every logged decompress output.
- Breakpoint infra that DID work (for future attempts): PCSX-Redux, Enable Debugger
  + Interpreter CPU, Lua console:
    count=0; bp=PCSX.addBreakpoint(0x80011ba4,'Exec',4,'d',function() count=count+1;
    local r=PCSX.getRegisters().GPR.n; print(string.format('#%d src=%08x',count,r.a1))
    end)   -- NO return false (that makes it one-shot).
  Scenario-load decompress sources (RAM): kanji sheets 0x101ca2/0x102b02/0x1038f2
  (=IMG entries 37/38/39); terrain 0x16697d/0x16818d; small-glyph 0x166041/0x1660d9;
  many IMG entries 0x0f8xxx-0x10xxxx. File-load map: IMG@~0xf8000, FONT.DAT@0x170400.
CONCLUSION: the shop/command/title menu KANJI are the one remaining untranslated
element. Everything else (dialogue, class names, all menu TEXT, equip Range/Raise
labels) is done & playable. The kanji-graphic path is blocked at "locate editable
source" despite exhaustive effort + working breakpoint capture.

## Cross-reference: L3 / L5 / Dramatic Edition repos (what they revealed)
Reviewed three sister-project repos to crack the menu-kanji font:
- **Dramatic Edition (Saturn, SAME game)** — docs/in_battle_ui/MENU_CHROME.md +
  IMG_DAT_CODEC.md. THE key doc. Confirms the in-battle command ring
  (移動/攻撃/魔法/治療/指令) + system menus are a RUNTIME-COMPOSED tile font:
  each 16x16 glyph = 4 consecutive 8x8 tiles, assembled glyph-by-glyph at runtime
  from a separate menu font; menu label strings are written by BUILDER CODE as
  1-byte custom codes (NOT a static table) -> explains why byte-searches for glyph
  runs only hit coincidental matches (matches my PSX experience exactly). Their
  team marked this exact feature **DEFERRED** — "an engineering effort (runtime
  glyph injection + string rewrite), not a discovery problem." On Saturn the font
  is a Huffman-LZ asset they couldn't decode; recommended path = runtime code
  injection (add Latin tiles to VRAM + rewrite builder strings).
- **Langrisser V (PS1, same platform)** — FONT_RENDERING_MODEL.md confirms: 12x12
  1bpp font, glyph index*18 (== my FONT.DAT format), AND crucially the renderer
  applies a BLACK OUTLINE/SHADOW + bolding around glyphs => on-screen glyph !=
  stored glyph. This explains my 0.75-0.85 match failures. IMG.DAT there is a
  different (uncompressed, 16-asset) container; menus mostly use the 12x12 text
  font (translatable), not a 16x16 graphic font.
- **Langrisser III (Saturn)** — text-pipeline repo, less relevant to the font.

TAKEAWAY for PSX Langrisser I&II menu kanji:
- The shop/command/title kanji are a runtime-COMPOSED tile font (4x 8x8 per glyph)
  with a rendered outline/bold pass, and builder-written 1-byte-code strings.
- Even accounting for the outline (erode/dilate + IoU matching), the on-screen shop
  kanji do NOT cleanly map to IMG entries 37/38/39 -> those are likely the
  SCENARIO-TEXT kanji, a different set. The composed menu font is stored as 8x8
  tiles (order/packing not yet cracked on PSX) and the strings are code-written.
- This matches the DE team's conclusion: it's a runtime code-injection + builder-
  string-rewrite engineering project, deferred even by experienced Langrisser
  hackers. Not a quick static edit.

## ★ Build 19 — BOTTOM-BAR CHARACTER NAMES TRANSLATED (DE-repo unblocked) ★
The DE repo's BOTTOMBAR/CLASS_NAMES docs showed the bottom bar draws a class
string AND a character-name string, both editable. Applied to PSX:
- Char-name pointer table @ 0x8007a940 (47 entries, 42 unique) -> half-width
  katakana name strings in pool 0x8007e8c4..0x8007e9f5 (305 B). Confirmed by
  decoding: da c3 de a8 dd = ﾚﾃﾞｨﾝ = Ledin.
- Renderer: BOTH class names (table 0x8007a4cc, loaded @0x80045ce8) and char
  names (table 0x8007a940, loaded @0x80045d00) call the SAME draw fn 0x800454c4.
  => char names use the same name-decoder + font as class names (already English).
- tools/build_charnames.py: romanize 42 names via namemap + half->full katakana,
  encode with the class-name encoder (byte->glyph, en_charmap reachable slots),
  repack IN PLACE into the 305-B pool (English total 295 B, FITS), rewrite the 47
  pointers preserving sharing. Base = LANG1_CLASS.EXE (keeps class names+advance).
  Verify: names decode correctly; 0 stray diffs outside pool+table.
- Names: Ledin Narm Chris Taylor Jessica Albert Hawking Lance Thorn Volkoff Ilzach
  Digos Zeld Celia Nagya Nicolis De Morte Ka Iroh Laias Leticia Antonof Bernoui
  Nelwie Zaldaf Scardis Garvess Morgan Kilhiner Distin Aozam Rislam + generics
  Soldier Commander Priest Villager Pirate Vigilante Cossel Adon Samson Balan.
  (romanizations are best-effort; user can refine any — all fit the 305 B pool.)
- Disc: EXE @LBA83 (LANG1_EN.EXE), IMG unchanged (Range/Raise). 0 bad checksums.
STATUS: bottom bar (class + character names) now English. Remaining JP = only the
runtime-composed menu-graphic kanji (shop buttons/command ring/title) — the
DE-confirmed deferred frontier.

## Build 20 — character names -> authoritative spellings (user's LangrisserINames.xlsx)
Parsed user's xlsx (99 #JP/#EN pairs) -> tools/names_authoritative.json. Generic
unit types keyed by kanji in xlsx mapped to their katakana readings (シキカン=指揮官
->Commander, etc.). build_charnames.py now loads this map. Fixed empty-string bug
('' is falsy -> fell through to '?' fallback; now uses `kf in EN`). 42 unique names
re-packed 302/305 B, 0 stray diffs, disc EXE@83 re-patched, 0 bad checksums.
Corrections vs my guesses: Illzach Xeld "Doh Motov" "Kah Iroh" Laetita Antonov
Bernoulli Nervye Zaldaff Scaladis Galvez Kirchner Asam Lythrum Sampson Valan.
NOTE: names NOT in the 47-entry bottom-bar table (e.g. ボーゼル=Böser, monsters) are
in the xlsx map but unused here; Böser's 'ö' is unreachable by the name-decoder (would
need font/encoding work if ever added to this table).

## Build 21 — BOTTOM STRIP names fixed (ALL CAPS) + detail panel
Root cause (matches DE repo): bottom strip (renderer 0x8002f31c, name conv byte-0x70)
and detail panel (0x800454c4, name-decoder byte-0xb1) decode the SAME name string
differently -> my mixed-case English showed as katakana on the strip.
FIX: (1) patch 0x8002f3c4 addiu a3,a3,-0x70 -> -0xb1 (0x24e7ff90->0x24e7ff4f) so the
strip converter matches the detail decoder for byte>=0xb1. 0x8002f31c is used ONLY
for class+char name strings (4 callers, all name tables) -> safe. (2) UPPERCASE all
class + char names and encode each letter as byte=glyph+0xb1 (enc() now prefers the
0xb1-0xd6 range for glyphs<=0x25) so A-Z land in the range both renderers convert
identically. (3) drop spaces from multi-word char names (strip can't render space
cleanly). VERIFIED: detail vs strip decoders agree on all 47 names, 0 mismatch.
Disc EXE@83, 0 bad checksums. Names now English (all caps) on BOTH the detail panel
and the bottom status strip.
