# Assets and dependencies

## Included project material

| Material | Origin |
| --- | --- |
| Puzzle images | Original procedural drawings in scripts/balloon.py, penguin.py and animals.py |
| Arena, race, orbit and lesson visuals | Drawing routines in scripts, including arena_art.py, race_art.py, orbit_art.py, jump_art.py and lesson_art.py |
| Studio template covers | Six JPEG frame crops from local renders of the included examples |
| Sound and music | Synthesized by the renderers from the project score in music/orbits.json and procedural cues |
| Lesson scripts and timings | Project examples in lessons. No recorded speech or model files are included |

## External software and models

These are installed or supplied separately. Check upstream terms for the version you use before redistributing software, fonts, model weights or third-party assets.

- [Node.js](https://github.com/nodejs/node/blob/main/LICENSE), [Python](https://docs.python.org/3/license.html), [Pillow](https://github.com/python-pillow/Pillow/blob/main/LICENSE) and [FFmpeg](https://ffmpeg.org/legal.html). Rendering expects an FFmpeg build with libx264 and ffprobe.
- [DejaVu fonts](https://dejavu-fonts.github.io/License.html) or fonts already on the host, including macOS Arial, Impact, Georgia and Arial Black. No font files ship with the project.
- Optional speech uses [MLX Audio](https://github.com/Blaizzy/mlx-audio), [Qwen3-TTS 1.7B](https://huggingface.co/mlx-community/Qwen3-TTS-12Hz-1.7B-CustomVoice-4bit) or [0.6B](https://huggingface.co/mlx-community/Qwen3-TTS-12Hz-0.6B-CustomVoice-4bit), [faster-whisper](https://github.com/SYSTRAN/faster-whisper) and [Whisper small](https://huggingface.co/Systran/faster-whisper-small). The examples use a preset voice. The linked Qwen model cards list Apache-2.0. The Systran model card lists MIT. These identifiers describe those distributions and do not establish rights in a particular video.

The source release excludes outside reference media, personal profiles, model caches and user exports. Only use artwork, voices and other inputs you have permission to use.
