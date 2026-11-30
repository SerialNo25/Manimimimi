# PRAG video

A small [Manim Community](https://www.manim.community/) project for a 90-second
scientific animation about importance-weighted document encoding for Parametric
RAG. It has two independently renderable scenes for
collaborative development.

## Install

The project targets macOS, including Apple Silicon. Install the native
libraries required by Manim, then sync the locked Python environment:

```bash
brew install cairo pango pkg-config ffmpeg sox
uv sync --locked
```

For mathematical text, install a LaTeX distribution such as MacTeX when a scene
starts using `MathTex`:

```bash
brew install --cask mactex-no-gui
```

Inter is the preferred font. Manim falls back to the platform sans-serif font
when Inter is unavailable.

## Render

Render one narrated low-quality preview. The native macOS `say` command uses an
installed system voice and works offline:

```bash
uv run prag-video render SceneOne --quality l
```

Render both scenes at the production settings in `manim.cfg`:

```bash
uv run prag-video render all
```

Render Bonito, the small narrated voiceover-timing example:

```bash
uv run manim src/prag_video/scenes/bonito.py Bonito
```

`hello_manim.py` remains available as the untouched legacy source.

## Export

After rendering all production scenes, concatenate them and remove the
placeholder narration without re-timing the animation:

```bash
uv run prag-video concat
```

All scene renders now default to Apple ProRes 4444 MOV directly from Manim
(`prores_ks`, profile 4, `yuva444p10le`, configured in `manim.cfg`).
Production files are `media/videos/scene_one/1080p60/SceneOne.mov`, and likewise
for Scenes Two and Three. Quality flags change resolution and FPS, not the codec.
Re-render older MP4 scenes to produce these MOV files.
Use `uv run prag-video render SceneOne` (or `SceneTwo`, `SceneThree`, `all`):
the helper also corrects a Manim/PyAV MOV profile-tag issue via a lossless remux,
retaining narration. A direct `manim` invocation skips that correction.

The export command writes `output/prag_video.mov` by copying the ProRes video
streams and removing audio, preserving their frame rate and animation timing
without another encode. Scene renders retain narration. The backgrounds remain
opaque; the codec does not make them transparent.
Manim and Manim Voiceover cache generated files beneath `media/`;
both `media/` and `output/` are ignored by Git.
Concatenation removes all narration, including human recordings, for the
Final Cut Pro workflow. Individual scene renders retain the narration.

The shared speech service converts `say`'s native AIFF output to the MP3 cache
format required by Manim Voiceover. The generated files remain inside the
ignored Manim voiceover cache.

Set the project-wide narration speed with `SPEECH_RATE` in
`src/prag_video/theme.py`. The value is expressed in words per minute and is
included in the voiceover cache key.

## Human narration and bookmarks

Each scene chooses its recording using its own path in
`src/prag_video/theme.py`:

- `SCENE_ONE_RECORDING`: `media/voiceovers/human-narrations/VO.wav`
- `SCENE_TWO_RECORDING`: `media/voiceovers/human-narrations/VO2.wav`
- `SCENE_THREE_RECORDING`: `media/voiceovers/human-narrations/VO3.wav`

Place the corresponding narration at each path, or edit the paths in the theme.
Paths are relative to the project root (absolute paths also work). The selected
file is transcribed and matched to that scene's `NARRATION` script; filenames
are not chosen automatically. A single full recording can be used for both
scenes by setting both paths to it, provided it contains both scenes' scripts.
Keep backups outside `media/`, which is ignored by Git.

Install the optional local transcription backend (Whisper and stable-ts, the
backend used by Manim Voiceover):

```bash
uv sync --locked --extra transcribe
PRAG_NARRATION_SOURCE=prerecorded uv run --extra transcribe prag-video render SceneOne --quality l
PRAG_NARRATION_SOURCE=prerecorded uv run --extra transcribe prag-video render SceneTwo --quality l
PRAG_NARRATION_SOURCE=prerecorded uv run --extra transcribe prag-video render SceneThree --quality l
```

Alternatively set `NARRATION_SOURCE = "prerecorded"` in `theme.py`. Set it to
`"say"` for rapid synthetic previews. Both recording paths,
`TRANSCRIPTION_MODEL` (default `base`) and `TRANSCRIPTION_OPTIONS` are configured
there too. Transcription runs on CPU; the first use downloads model weights and
then works locally without API keys. No microphone recorder is used.

The recording is automatically included in the scene's video. Each scene plays
its matched excerpt continuously across its visual sections, using the
bookmarks in its `RECORDED_SCRIPT` as timing boundaries. The synthetic preview
uses separate narration blocks.

Raw transcription lives in `media/voiceovers/transcriptions/`, keyed by audio
content, model, transcription options and backend versions. Replacing audio or
changing transcription settings invalidates it. Editing animations, script or
bookmarks only remaps the cached words. MP3 excerpts and alignment data are kept
separately in the normal ignored voiceover cache. Keep a separate backed-up copy
of your original recordings: the entire `media/` directory is gitignored.

For another scene, use `PrerecordedSpeechService(path_to_audio)` with the normal
`set_speech_service()` and `self.voiceover()` interfaces. A single block can span
the whole scene:

```python
with self.voiceover(text="A document <bookmark mark='learn'/>becomes knowledge.") as tracker:
    self.wait_until_bookmark("learn")  # start at a spoken word
    self.play(animation, run_time=safe_run_time(tracker.get_remaining_duration()))
```

Import `safe_run_time` and `play_until_bookmark` from `prag_video.voiceover`.
To finish at a bookmark, including a signed offset, use:

```python
play_until_bookmark(self, tracker, "learn", animation, offset=-0.2)
```

For an animation between two bookmarks, wait for the first, then call
`play_until_bookmark` for the second. Fixed-duration `self.play` calls can be
mixed in normally. Standard `tracker.time_until_bookmark("learn", buff=0.2)`
and `tracker.get_remaining_duration()` also work; wrap their runtimes with
`safe_run_time`. The helpers warn and use one frame when a deadline has expired
or too little time remains. They cannot recover an already missed deadline.
`self.safe_wait(tracker.time_until_bookmark("learn", buff=-0.2))` starts early;
a positive buffer starts late. The standard `wait_until_bookmark` safely ignores
an already expired bookmark.

For individual timing corrections set `SCENE_ONE_BOOKMARK_OVERRIDES` in the
theme to a mapping such as `{"beat_1": 7.4}`, or a path to a JSON file containing
that mapping. Values are seconds in the **original recording**, not scene time.
Generic services accept the same mapping via `bookmark_overrides=` on the
constructor or a voiceover block. Corrections must be chronological and inside
the selected audio range; they never alter raw word timestamps.
Scene Two has its own `SCENE_TWO_BOOKMARK_OVERRIDES` setting.

For scenes with multiple voiceover blocks the service automatically matches each
block to the next relevant part of the recording and creates cached MP3 excerpts.
It never replays the entire file for every block. For repeated/ambiguous phrases,
use `self.voiceover(text=..., audio_range=(5.0, 10.5))`: no manually exported clips
are needed. Separate blocks play when entered, so fixed animations between them
introduce pauses; use one outer voiceover block, as Scene One does, to retain a
continuous recording. Poor script matches produce warnings; very poor automatic
range matches fail with a request to correct the script or select a range.

Manim Voiceover 0.3.7's `transcribe` extra pins a 2023 Whisper release. This
project's optional extra uses current Whisper/stable-ts releases with the same
backend interface instead. Word-to-script mapping uses Python's standard-library
sequence matching because the stock tracker only scales character positions;
unmatched words are interpolated and should be checked by listening.
