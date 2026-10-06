LANGRISSER I (PSX) — ENGLISH PATCH — SETUP
==========================================

Put these THREE files together in one folder:

  1. Langrisser I & II (English WIP).cue          <- from this output folder
  2. Langrisser I & II (English WIP) (Track 1).bin <- from this output folder (the patched game)
  3. Langrisser I & II (Japan) (Track 2).bin       <- the AUDIO track from YOUR ORIGINAL rip
                                                      (I only rebuild Track 1; Track 2 is
                                                      unchanged CDDA music. Copy/rename your
                                                      original Track 2 to this exact name.)

Then open the .cue in your emulator.

VERIFY YOU HAVE THE LATEST BUILD (Build 21)
-------------------------------------------
Track 1 .bin MD5 should be:
  b3f8afd6f3500a9260f31f70f8bbfaf0
(If your local copy has a different MD5, you have an OLD copy — recopy the .bin.)

IMPORTANT
---------
- I patch the SAME filename in place every build, so the name never changes — only the
  contents. Always overwrite your local .bin with the newest one from the folder.
- If the game looks unchanged after copying, your emulator is caching it: remove the game
  from the emulator's list and re-add the .cue (DuckStation especially remembers discs).

WHAT'S TRANSLATED (Build 21)
----------------------------
- All dialogue, scenario text, prologues, endings, opening quiz
- Class names + character names (bottom status bar + detail panel) — ALL CAPS
- Item names/descriptions, spell/summon names, unit types
- Menu TEXT (Buy/Sell lists, Items Carried, Yes/No, save prompts, etc.)
- Equip-screen stat labels (Range / Raise)
STILL JAPANESE (known hard frontier):
- The runtime-composed menu-GRAPHIC kanji only: the in-battle command ring
  (Move/Attack/Magic/Heal/Command), the shop buttons (Equip/Buy/Sell), and the
  "Item Equip" title. These are drawn by a runtime tile-composition system that even
  dedicated Langrisser efforts have deferred.
