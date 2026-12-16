# mmUltra · Money Maker Ultra

Create vertical videos locally from a terminal. Pick a puzzle, animal arena, racing simulation, musical orbit or bilingual lesson. Customize the template, preview frames and export an MP4 with an optional closing card.

**Open-source alpha · GPL-3.0-only** · No mmUltra account, hosted renderer or usage quota. Your computer renders the video. You can [monetize finished media](OUTPUT-PERMISSION.md).

| Penguin Reveal | Wild League | The Train Jump |
| --- | --- | --- |
| ![Penguin puzzle](studio/slice.jpg) | ![Animal arena](studio/arena.jpg) | ![Train physics](studio/train.jpg) |
| **AI Racing** | **Musical Orbits** | **Octopus Reveal** |
| ![Learning to drive](studio/race.jpg) | ![Musical orbits](studio/orbit.jpg) | ![Octopus puzzle](studio/octopus.jpg) |

## Start here · mmUltra CLI

Tested on macOS with Apple Silicon, Node.js 24 and npm 11, Python 3.14, FFmpeg with libx264 and ffprobe, and macOS system fonts. Other systems are unverified. For the first run, start with a puzzle. It requires no speech models.

```sh
git clone https://github.com/tahavsn/mmUltra.git
cd mmUltra
npx mmultra
```

Run the command **inside the checkout**. The project is not published on npm. Enter a menu number, press Enter to accept a default, or type `q` at a menu to leave. Rendering, settings, uploads and exports stay local. Dependency setup, first-time model downloads and explicitly checking for updates can use the network.

### First run

Install the system tools and fonts separately. The setup command installs Pillow in a private Python environment. Use the other commands to check dependencies and render a sample.

```sh
npx mmultra setup
npx mmultra doctor
npx mmultra preview --template slicing --output sample.jpg
```

The Python installation needs venv and pip. Interactive rendering also offers setup if Pillow is missing.

Only the train lesson uses speech. For a new narration setup on Apple Silicon, install Python 3.12 and run `npx mmultra setup --voice` in addition to the basic setup. First synthesis downloads the model weights. Existing narration and default videos are reused when available.

### Direct commands

```sh
npx mmultra templates
npx mmultra profile --name science --cta-en 'Follow for more' --cta-de 'Folge für mehr' --use
npx mmultra preview --template slicing --output penguin.jpg
npx mmultra create --template slicing --image ./my-photo.jpg --answer 'FOX!' --output fox.mp4
npx mmultra export --template train --mode explainer --lang de --profile science
npx mmultra export --template arena --lives 1 --speed 480 --no-card
npx mmultra exports
```

Use `create` without a template for guided setup. With a template it exports directly unless you add `--preview`. Run `npx mmultra create --help` for all options. A quiz is the train default. Other templates include `octopus`, `race` and `orbit`. Puzzle images are center-cropped. The language option controls the CTA for non-narrated formats. Exports include a closing card unless disabled. Preview sheets cover the content only.

Use `profile --list` to see profiles, `profile --name NAME --edit --use` to edit and activate one, or `--profile NAME` for a single export. Profiles store a handle, two CTA lines, accent color and duration. Jobs and uploaded images stay under the data folder in `studio/`. The checkout uses `local/`. Set `MMULTRA_HOME` to customize this location. Use `settings` to see the paths. The final output path is written to standard output. Progress goes to standard error. The optional `--output` creates a separate copy and keeps any matching SRT. Existing files are protected.

For development, see [Contributing](CONTRIBUTING.md) and [known limitations](CHANGELOG.md). Run `npm pack --pack-destination local` after setup for a local npm tarball. The CLI and rendering code are included. Install the tarball in a separate project with `npm install /path/to/mmultra-0.3.0-alpha.1.tgz` and run `npx mmultra` there. An installed package uses `~/.mmultra` by default.

## License

Copyright (C) 2026 mmUltra contributors. The software and original project materials are licensed under the [GNU General Public License version 3 only](LICENSE), without warranty. You may run, study, modify and redistribute mmUltra under that license, including commercially. An [additional permission for finished media](OUTPUT-PERMISSION.md) covers commercial videos and client work. Check [third-party materials](ASSETS.md) separately.

## Optional web interface · mmUltra Studio

Use Python 3.14, FFmpeg with libx264, ffprobe and DejaVu Sans Bold or the macOS fonts listed below. Run from the repository root. Skip environment creation and installation if the renderer environment is already set up.

```sh
python3 -m venv local/venv
local/venv/bin/python -m pip install -r requirements.txt
local/venv/bin/python scripts/studio.py
```

Open [Studio on this computer](http://127.0.0.1:8765/). Keep the terminal running. Stop with Ctrl+C after any export finishes. Use `--port 8766` if needed and open the printed address. Studio is a single-user local app. Do not expose it on a network.

1. Choose one of six templates. The bundled thumbnails come from original mmUltra renders. Play buttons appear when the original MP4 exists under `local/renders`. A fresh checkout starts with thumbnails only. Bookmarks live in the current browser.
2. Edit the template settings. For a puzzle, supply your own image and matching answer. The browser center-crops the image before sending it to the local renderer. For lessons, select quiz or explainer, language and pace. First-time narration requires the optional voice setup below and may download models. First-time racing can take longer while drivers train.
3. Edit the creator profile to set both CTA lines, accent, duration and optional handle. It saves to `local/profiles/mine.json`. Disable the closing card per video for an unbranded export.
4. Preview frames renders stills with the current settings. The player shows the original example. Export MP4 renders the full edit, reusing an existing original for unchanged settings. The optional card appears in the final export. Studio processes one job at a time.
5. My exports lists finished Studio videos and lesson subtitles. Download there or look in `local/studio/<job id>/`. This ignored folder also retains uploaded images, previews and job settings. Form edits are lost on navigation. Studio does not publish to social platforms.

Run `local/venv/bin/python scripts/check_studio.py` for offline smoke checks. They use temporary profiles and exports and do not require speech models.

## Personalize a finished video

After rendering a video, copy [the example profile](profiles/example.json) once and edit the private copy. Set your handle, accent color, closing duration (1–6 seconds) and English or German CTA. Leave the handle empty to show only the CTA.

```sh
mkdir -p local/profiles
cp -n profiles/example.json local/profiles/mine.json
python scripts/personalize.py --profile local/profiles/mine.json --preview local/renders/slice-hd.mp4
python scripts/personalize.py --profile local/profiles/mine.json local/renders/slice-hd.mp4
```

Open `local/personalized/mine/slice-hd-en.mp4`. Pass multiple 9:16 mmUltra MP4 paths with audio to export a batch. Files ending in `-de.mp4` use the German CTA. Other files default to English. For filenames without a language suffix, use `--lang de` to select German copy. This does not translate the video. The tool re-encodes a separate copy with a silent closing card, preserves the original and copies adjacent SRT captions. Preview mode writes a PNG only. Reusing the same profile name and video stem replaces the personalized export. Skip this step to publish without a CTA.

## Render the slicing puzzle

Use Python 3.14, FFmpeg with libx264, ffprobe and either DejaVu Sans Bold or Impact (plus Arial Black for the old pilot). From the project root on macOS or Linux run the following.

```sh
python3 -m venv local/venv
source local/venv/bin/activate
python -m pip install -r requirements.txt
python scripts/slice.py --stills
python scripts/slice.py
python scripts/check_slice.py
```

Open `local/renders/slice-hd.mp4` (1080 × 1920, 60 fps). The previous 720p export, if present, stays at `local/renders/slice.mp4`. Edit [the slicing configuration](puzzles/slice.json) to change the square illustration, credit, question, answer and speed per level. The renderer projects a 3D scene into a fixed orthographic view with shaded faces and a moving shadow. Each downstroke bisects one strip. The piece count equals the number of columns times the number of rows. The last grid is 64 × 64. Contact sounds and the final chord are synthesized locally. The HD renderer shades the board and block separately, adds bevels to the larger tiles and blends multiple exposures during rapid passes. The timings are choreographed and the pieces remain aligned. There is no rigid-body simulation.

## Render a series

With the default penguin rendered above, preview and render the two additional episodes. The final command verifies the three individual exports and joins them in fox, octopus, penguin order. It copies encoded video and trims audio padding before joining the tracks.

```sh
python scripts/slice.py --stills puzzles/fox.json puzzles/octopus.json
python scripts/slice.py puzzles/fox.json puzzles/octopus.json
python scripts/series.py
```

Open `local/renders/animal-challenge.mp4` for all three rounds. Each separate episode is saved as `local/renders/slice-hd-<config stem>.mp4`. Rerendering a stem replaces that output. The original penguin keeps its short filename. Supply config paths to `scripts/series.py` in the desired order to change the lineup.

To add a subject, copy [fox.json](puzzles/fox.json) to a unique filename and supply your own image, credit and answer. Use a square image with a centered subject. Other shapes are center-cropped. Episodes inherit question, timing and grid settings from [slice.json](puzzles/slice.json) unless overridden. Pass the new JSON path to `scripts/slice.py --stills`, then `scripts/slice.py` and `scripts/check_slice.py`. Use the same fonts for rendering and checking. To redraw the two bundled illustrations run `python scripts/animals.py`.

## Render Wild League

This is a noninteractive elimination video. Eight original animal emblems bounce around a shrinking ring. Contact with the pink arc costs one life. The two remaining teams get a larger scoreboard, and the last survivor gets a celebration. Use the same Python environment and FFmpeg installation as above.

```sh
python scripts/arena.py --preview
python scripts/arena.py
python scripts/check_arena.py
```

Look for `local/renders/arena-animals.mp4`, the JPG contact sheet and the JSON event log. The log contains the settings, frame rate and events. Each event stores frame, type, team index, remaining lives (or the other team index for a bump), and contact coordinates relative to the center.

Copy [animals.json](arena/animals.json) to a fresh filename for another episode. Pass that path to both scripts. Reusing the same stem replaces the output. The seed sets starting directions, speed controls the pace, and zone_degrees sets the width of the moving arc. Reorder the eight names to change starting positions. The simulation runs two steps per frame, corrects overlap and nudges speeds toward a shared target. If a configuration produces no winner within 80 seconds, try a wider arc or fewer lives.

The included seed was chosen after comparing elimination timings. The renderer uses the simulated contacts for both sound and visuals. The checker replays the event log, checks each loss against the arc angle, checks the audio level at those frames and compares decoded frames with the expected score display. It does not measure viewer retention.

## Render the learning-to-drive episode

Use the same Python environment and FFmpeg installation as above. Training and rendering run locally on CPU.

```sh
python scripts/race_sim.py
python scripts/race.py --preview
python scripts/race.py
python scripts/check_race.py
```

Open `local/renders/race-alpine.mp4`. The adjacent JSON files hold every population's weights and starting offsets, plus the video timeline. Keep these files locally to replay the run without training again. The checker recomputes finish counts, checks selection of the top controllers, samples the export and writes a CSV. [Saved results](docs/race-alpine-scores.csv) cover all 36 generations and a separate course.

### What the cars learn

Each car runs an independent time trial at fixed speed. Its network sees its heading and horizontal offsets from the lane center here and at two points ahead. Six hidden units feed one steering output. Leaving the allowed corridor ends the trial. Score rewards distance, with a finish bonus and penalties for slow or off-center finishes. Each round keeps the 12 highest scorers and makes 288 copies with random weight changes. Mutation size decreases over time. Each trial starts at a randomized lateral offset.

The video shows selected generations, with staggered launches for visibility. The first generation plays at half the subsequent speed. Cars may overlap. The gold marker follows the frontmost active car. The last trial reuses generation 36's weights and starting offsets on [a different course](racing/test-course.json) without further training. This measures simulated lane following on two related courses. It does not evaluate real-world driving or wheel-to-wheel racing.

To change the replay selection, edit `episodes` in [alpine.json](racing/alpine.json) and rerun the preview, renderer and check. Other simulation changes require training again. For a separate experiment, give the config a fresh filename and pass that path to each command. Configure a vertical course with evenly spaced center positions, keeping both edges within the 1,080-pixel canvas.

## Render Orbit · musical escape

Use the same environment as the other generators. This is a scored animation inspired by reference 15. The ball follows straight paths with equal angles of incidence and reflection. Each travel time comes from the melody, so speed changes between rebounds. A seeded search selects angular speeds and starting angles that let each phrase end with an escape.

```sh
python scripts/orbit.py --preview
python scripts/orbit.py
python scripts/check_orbit.py
```

Open `local/renders/orbit-orbits.mp4`. Its sibling JSON records the score, contact positions, gate phases and timing. To create another episode, copy [the score](music/orbits.json) to a unique filename and pass that path to all three commands. The filename stem determines the output. Each of four rings has a color, bass pitch, MIDI melody notes (60–84) and a matching list of positive tick counts. Each count is the travel time **before** its note. The last note of each phrase plays at the opening. The included arrangement uses a D minor ending. The bass, echoes and ending chord accompany the 60 illuminated melody notes.

Run the checker after changing a score. It verifies the reflection geometry, tests clearance from both gate tips every quarter frame, decodes the stereo export and checks the highlighted key and the rise in energy at each expected pitch. Some combinations of rhythm and gap width will have no clear path. Try a different seed or adjust the phrase timing.

## Render an English and German lesson

[The last train](lessons/last-train.json) teaches suspense through two openings for the same fictional event. Both versions use original animated station artwork. The narrator is a synthetic preset. The English and German scripts are written separately. The renderer does not automatically translate a script.

The tested speech setup uses Apple Silicon, Python 3.12 and Metal. The graphics stage uses the existing Pillow environment. The first voice and alignment runs require the Qwen3-TTS 0.6B CustomVoice 4-bit MLX and Whisper small model weights, downloaded automatically if missing. Use `HF_HUB_OFFLINE=1` with cached weights.

```sh
uv venv --python 3.12 local/voice
uv pip install --python local/voice/bin/python -r requirements-voice.txt
local/voice/bin/python scripts/lesson_voice.py
local/voice/bin/python scripts/lesson_align.py
local/venv/bin/python scripts/lesson.py --preview
local/venv/bin/python scripts/lesson.py
local/venv/bin/python scripts/check_lesson.py
```

Look in `local/renders` for `last-train-en` and `last-train-de`. Each has a portrait MP4 with highlighted captions, a separate SRT file, a JSON timing log and a preview sheet. To process only German, append `--lang de` to each script command. Use `--lang en` for English. A different lesson path can precede this option. Editing the narration or changing a scene seed selects a new cached take in `local/narration`. Listen before releasing. Whisper estimates word starts, with interpolation for unmatched words. A close transcript match cannot establish perfect pronunciation.

### Where will Leo land?

[Train jump](lessons/train-jump.json) uses the same environments with a larger [Qwen3-TTS](https://github.com/QwenLM/Qwen3-TTS) voice. A nonempty `delivery` instruction selects the 1.7B CustomVoice MLX 4-bit preset. Changing that instruction selects a new set of takes. Omitting it keeps the original 0.6B cache. Run these commands from the repository root.

```sh
local/voice/bin/python scripts/lesson_voice.py lessons/train-jump.json
local/voice/bin/python scripts/lesson_align.py lessons/train-jump.json
local/venv/bin/python scripts/lesson.py lessons/train-jump.json --preview
local/venv/bin/python scripts/lesson.py lessons/train-jump.json
local/venv/bin/python scripts/check_lesson.py lessons/train-jump.json
```

**Choosing a format.** The train lesson defaults to `--mode quiz` with a prediction, answer choices and reveal. For a continuous explanation, use `--mode explainer` on all stages. The files are separate, so you can keep both cuts.

```sh
local/voice/bin/python scripts/lesson_voice.py lessons/train-jump.json --mode explainer
local/voice/bin/python scripts/lesson_align.py lessons/train-jump.json --mode explainer
local/venv/bin/python scripts/lesson.py lessons/train-jump.json --mode explainer --preview
local/venv/bin/python scripts/lesson.py lessons/train-jump.json --mode explainer
local/venv/bin/python scripts/check_lesson.py lessons/train-jump.json --mode explainer
```

These commands produce `train-jump-explainer-en` and `train-jump-explainer-de` in `local/renders`. For a new lesson with only an explanation, set the top-level `"mode": "explainer"` and write the regular language scenes directly. A quiz is optional. For two versions, put the alternate scene list under each language’s `variants` object keyed by the alternate mode. Variant fields replace matching language fields, including entire seed and layout maps. Write the narration for each format. The loader rejects question marks in explainer headings and lines and rejects the train choice scene. It does not rewrite a quiz automatically.

Open `local/renders/train-jump-en.mp4` or `local/renders/train-jump-de.mp4`. The cartoon plays in slow motion. Leo jumps vertically relative to a level carriage moving straight at 100 km/h. Ignoring air resistance, he moves 16.67 m along the track in 0.6 s. The platform diagram exaggerates height. In the alternate ending, braking starts at takeoff and stays at 1.5 m/s². The mark falls behind by ½ × 1.5 × 0.6² = 0.27 m at touchdown.

The quiz uses the words “behind / right / in” or “hinter / genau / weiter” to cue the highlights and tones. The replay switches on “From” or “Von”. Update those cues in `lesson_timeline.py` and `jump_art.py` if rewriting those lines.

### Other subjects

Each scene is an array containing a layout name, localized heading and spoken line. Use the existing layouts for the train example. For new subjects, `steps` accepts one to four short rows and `compare` accepts two heading/value pairs. Place their data under `layouts` in the relevant language object, keyed by scene number starting from one. The example below shows the shape for one language. Add a corresponding German object for a bilingual export.

```json
{
  "en": {
    "voice": "Ryan",
    "tag": "STORYTELLING",
    "scenes": [
      ["compare", "A choice", "Will Mia buy coffee or catch the train?"],
      ["steps", "Your turn", "Name a choice. Add a deadline."]
    ],
    "layouts": {
      "1": [["A", "Coffee"], ["B", "Train"]],
      "2": ["Name a choice", "Add a deadline"]
    }
  }
}
```

## Earlier flat pilot · comparison only

With the same environment active, run

```sh
python scripts/render.py --preview
python scripts/render.py
python scripts/render.py --variant late
python scripts/check_puzzle.py
```

Open the MP4s under local/renders. The original artwork is included. To redraw it run `python scripts/balloon.py`. For another puzzle, copy [the configuration](puzzles/balloon.json), place a square image you can use beside it, update its credit, filename and answer, then run `python scripts/render.py --config puzzles/your-file.json`. File names derive from the configuration name and variant. Repeated renders replace that output.

Each grid size needs one MIDI note and one start time in seconds per variant. Start at zero and end before the reveal. The renderer rounds times to frames, uses the square of the grid size for the counter and plays a rising chord at reveal. The integration check targets the supplied 720 × 1280 pilot.

Hmmm... sooo if anyone really uses this (I doubt it) or even reads this it means you're someone special since I don't really promote my open source projects. What I want to say is thank you and if you think you can do it better feel free to help out :)

Have FUN and make some monaaayyyy!! :D
