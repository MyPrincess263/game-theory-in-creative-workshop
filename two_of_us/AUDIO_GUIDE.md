# Audio guide - voices, sound effects, music

## 1. Where do the voices go? (no new folder needed)
Your folders are already right:

    assets/audio/adam/        one .mp3 per Adam line
    assets/audio/emma/        one .mp3 per Emma line
    assets/audio/narrator/    one .mp3 per narrator line
    assets/audio/music/       theme.mp3 (in game), menu.mp3 (title screen)
    assets/audio/sfx/         71 sound effects (already generated)

**Nothing to add to the code.** Every time a line appears, `ui.py` (`DialogueBox.say`) builds the file name from the speaker and the text,
`<speaker>/<first words>_<code>`, and plays `assets/audio/<that name>.mp3` if it exists. No file = silent, the game never breaks.
(I removed the old `voice/` level and the 19 hand-written voice names in `scenarios/couch.py`: two of them shared one name for different
sentences and one Adam line pointed to the narrator folder.)

## 2. What to generate
`assets_checklist/` was rebuilt from the current dialogue (the old list was out of date):

| file | use |
|---|---|
| `VOICE_SCRIPT_adam.txt` / `_emma.txt` / `_narrator.txt` | the lines to generate, in story order, grouped by scene, with the mood (happy, sad...) and the exact target file |
| `voice_lines.csv` | the same as a table (id, scene, mood, text, file) |

Totals: Adam 236, Emma 125, narrator 73 = 434 lines. 30 narrator lines are tagged `[opt]`: they are the "What do you do?" prompts above the choices,
optional. Emma's choice buttons are not spoken (the game never voices them).

## 3. Fast workflow
1. Generate a character's lines in script order and download them into one folder.
2. `python tools/import_voices.py adam <folder>` shows the preview, then add `--apply` to copy them with the right names.
   It refuses to copy if the count does not match. `--by-name` sorts by file name instead of creation date.
   (Or rename by hand using the `save_as` path.)
3. `python tools/check_assets.py` shows how many lines each character has, and flags files the game will never call. `--missing` lists what is left.
4. If anyone edits a line of dialogue, its file name changes: run `python tools/export_checklist.py` (about 1 minute) then check_assets again.

## 4. What the game now does with voices
- The text types at the speed of the voice and finishes just before it ends.
- Typing "blips" are muted while a voice plays (per character otherwise: blip_adam, blip_emma, blip_narrator).
- The music lowers to 45% while someone talks, then comes back. Pressing E to skip stops the voice.
- Your music files are very loud (theme about -9.5 LUFS, menu -12 LUFS with peaks above 0 dBFS), so the default music volume is now 30%
  (`DEFAULT_MUSIC` in `audio.py`). If your voices sound too quiet or loud, change `DEFAULT_VOICE`, `DEFAULT_MUSIC`, `DUCK_LEVEL` there.
- Record voices at a normal level (about -18 to -16 LUFS) with no long silence at the start.

## 5. Sound effects
All 71 are in `assets/audio/sfx/`. Most are tied to the exact moment a change appears on screen (the couch moves, the dial turns, a clue is found,
a day card shows, the power cuts, footsteps on wood or tile...), so the timing follows the game automatically. `Sfx("name", delay)` in a scenario can
delay a sound to land after another one.
**I could not listen to them** (they are synthesized by `tools/make_sfx.py`). Audition with `python tools/sfx_test.py`, starting with
`door_open`, `birds`, `womp`, `found`, `coin_flip`, `heater_on`, `zzz`, `anger`. Too loud? Edit its line in `SFX_GAIN` (audio.py).
Want a real recording? Drop a file with the same name in `assets/audio/sfx/` (wav, ogg or mp3).

## 6. Music
`theme.mp3` plays in the game, `menu.mp3` on the title screen, with fades between them. During the blackout scene the music fades almost to silence
and returns when the lights come back.
