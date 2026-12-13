# Adding assets to "Two of Us" - complete step-by-step guide

**Golden rule:** every asset is optional. Missing file = the game draws that thing by code. Add them one by one, run the game, check.
Screen is 640x360 logical pixels (auto-enlarged). Give your images in HIGH resolution: the game shrinks them.

## Step 0 - Generate your working kit (once)
    python tools/make_templates.py      # makes assets_templates/ (labelled blank PNG for every image + layout_guide.png)
    python tools/export_checklist.py    # makes assets_checklist/voice_lines.csv (every spoken line + exact voice filename)
    python tools/check_assets.py        # shows what is present / missing / wrong ratio (run it after every batch)

## Step 1 - Look at the layout
Open `assets_templates/layout_guide.png`: the apartment with every object framed.
Red = animated furniture (drawn separately, NOT part of the background). Blue = fixed furniture. Green = decor that appears in the story.
`assets_templates/images/apartment_bg_EXAMPLE_current_art.png` = the current background, as a base to paint over.
Positions are fixed by the game (collisions and interaction zones follow them): keep your furniture where the frames are.

## Step 2 - Portraits (assets/images/portraits/)
Square PNG, 256x256 (min 128), head and shoulders, face centred (edges get cropped in the HUD).
Files: emma_neutral / emma_happy / emma_sad / emma_angry / emma_blush / emma_surprised .png, same 6 for adam_, and narrator.png.
Fallback: if `emma_happy.png` is missing the game tries `emma.png`, then the drawn face.
Shown in the dialogue box (52x52) and top HUD (40x44).

## Step 3 - Character sprites (assets/images/characters/emma.png and adam.png)
One sheet each, 4x4 grid, equal cells, transparent background. Recommended cell 128x192 (ratio 2:3) -> sheet 512x768.
Rows top to bottom: facing DOWN, LEFT, RIGHT, UP. Columns: 0 = standing, 1-2-3 = walk cycle.
Feet touch the bottom-centre of each cell. On screen a character is 28x42. Note: with a sprite sheet the facial expression is not
redrawn (emotes appear as the floating hearts/anger/? icons), so draw a neutral face.

## Step 4 - Background (assets/images/apartment_bg.png) - optional, big job
16:9, 1920x1080 recommended. Contains: walls, floors, rug, window, bookshelf, calendar, photo, thermostat frame, fridge, counters, sink, stove.
Must NOT contain: TV, plant, boxes, couch, dining table, drawers/sideboard, side table+phone (they are separate files, Step 5).
If you use it, the wall furniture images in Step 5 are ignored (they are already in your background).
The kitchen is darkened by code until the door opens: draw it fully lit.
The dishes, grocery items and decor of Step 6 are still drawn on top at the fixed spots.

## Step 5 - Furniture (assets/images/furniture/) - transparent PNG, any size with the same ratio as below
Fixed (use only if you do NOT use a full background): window 80x46, bookshelf 66x52, thermostat 16x24 (draw WITHOUT the number: the game writes it),
fridge 38x60, sink 56x40, stove 42x40, calendar 34x40, photo 20x26. Name: `<name>.png`.
Animated (always allowed, even with a full background); bottom-centre of the image sits on the object's footprint:
- tv.png 30x76
- table.png 128x50 (includes the chairs sticking out on both sides)
- sideboard.png 62x34 (the drawers) - phone.png 28x26 (small side table)
- plant_ok.png, plant_droopy.png, plant_mended.png 28x40 and plant_broken.png 40x40 (Gerald)
- boxes_3.png, boxes_2.png, boxes_1.png 66x50 (3, 2, 1 boxes left; with 0 nothing is drawn)
- couch_pending.png 92x38 (still in plastic: draw the plastic), couch_window.png 92x38 (faces window), couch_tv.png 38x92 (faces TV, seen from the side),
  couch_diagonal.png 95x88 (angled compromise). Couch images are centred on the couch spot.
The table also gets the cake and candles, the couch the blanket, via decor files (Step 6).

## Step 6 - Story decor (assets/images/decor/) - transparent PNG
Appears when its event happens; ratio = size below (x, y, w, h = place on screen).
popcorn 26x18 (movie night) | board 28x22 (board game) | blanket 40x20 (on the couch) | cake 22x14 (table, treats bought) | candles 52x20 (table; outage + dinner)
essentials 32x22, basics 12x22, fresh 38x16 (groceries on the counters) | memory_box 24x20 (bookshelf, ending)
nook_reading 42x34, nook_desk 36x22, nook_shared 82x34 (the free corner by the window, finale)
dishes_few 96x64, dishes_dirty 96x64, dishes_mountain 96x72 (sink; clean = nothing)

## Step 7 - Audio (assets/audio/) - .mp3, .ogg or .wav (tried in that order)
Full guide: **AUDIO_GUIDE.md**. Folders: `adam/ emma/ narrator/` (voices), `music/` (theme, menu), `sfx/` (71 effects, already made).
- Voices: ONE file per spoken line, named exactly as in `assets_checklist/voice_lines.csv` (column `save_as`), e.g. `assets/audio/adam/why_is_it_so_cold_in_here_289e22.mp3`.
  Scripts to read from: `assets_checklist/VOICE_SCRIPT_adam.txt`, `_emma.txt`, `_narrator.txt`. If a dialogue line is edited its filename changes:
  re-run `python tools/export_checklist.py`, then `python tools/check_assets.py` (shows missing and orphan files).
- SFX: list and where each one plays: `tools/sfx_catalogue.py`; regenerate with `python tools/make_sfx.py`; audition with `python tools/sfx_test.py`;
  per-sound volume: `SFX_GAIN` in audio.py. Replace any sound by dropping a file with the same name in `assets/audio/sfx/`.

## Step 8 - Font (optional): assets/fonts/main.ttf replaces the default font everywhere (use a font with accents).

## Step 9 - Test
1. python tools/check_assets.py  ([!] = wrong ratio -> redraw/crop; [ ] = missing = still drawn by code, fine).
2. python main.py, walk through Friday: thermostat -> couch -> sofa to see most images.
3. Press J for the journal. Replay with different choices to see plant states, dishes, decor.

## What cannot be replaced by files (still drawn by code)
Emote/FX icons (hearts, anger, ?, zzz...), the HUD frame/bars/day tabs, dialogue box and choices, journal paper, reflection screen,
the title screen, the kitchen door, the three kitchen counters (only through apartment_bg.png), day-transition cards, lighting tints.
If you want any of these themeable too, say which one.

## Suggested order (fastest visible result first)
portraits -> character sheets -> furniture (animated) -> decor -> music + sfx -> full background -> voices -> font.
