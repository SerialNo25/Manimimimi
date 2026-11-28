# PRAG video agent guide

This repository produces a 90-second scientific animation about
importance-weighted document encoding for Parametric RAG. Use `manim.cfg` for
shared rendering settings. Keep the project small and use `uv` for dependency
management.

## Structure and ownership

- `src/prag_video/scenes/scene_one.py` and `scene_two.py` are independent
  placeholder scenes and the main collaboration boundaries.
- [src/prag_video/theme.py](src/prag_video/theme.py) is the single source of
  truth for shared styling and narration settings. Coordinate edits because
  they affect every scene; do not duplicate its values in documentation.
- Put a visual in `components/` only after it is actually reused by scenes.
- `assets/images/` and `assets/narration/` contain intentional source assets.
- `media/` and `output/` are generated and must stay untracked.
- Keep `hello_manim.py` as the legacy reference. `Bonito` is a standalone
  themed voiceover-timing example; it need not mirror the legacy animation.

Whisper/stable-ts are optional and authorized for prerecorded narration only.
Do not add GPU dependencies, cloud services, API keys, music, sound effects,
microphone capture, or unrelated audio-processing infrastructure.

## Neural Nocturne

Read [theme.py](src/prag_video/theme.py) for the palette, semantic color aliases,
font, type sizes, and default transition duration. Import these settings from
`prag_video.theme`; make shared style changes there rather than hardcoding them
in scenes or repeating them here.

Keep the composition scientific, elegant, atmospheric, and restrained. Preserve
negative space, consistent alignment, thin connections, and high contrast.
Use `MathTex` for mathematical notation. Treat reference artwork as inspiration,
never as a permanent background.

## Motion and narration

Animation explains state: pulse for activation, flow for information movement,
transform for learning or parameter change, and fade for entry or removal.
Use the shared transition duration from the theme and avoid decorative motion.

Use `VoiceoverScene` with the shared `MacOSSpeechService`, which runs the native
macOS `say` command offline and converts its AIFF output to Manim Voiceover's
MP3 cache format. Synchronize at sentence level:

```python
with self.voiceover(text="Narration text.") as tracker:
    self.play(animation, run_time=tracker.duration)
```

Default to computer-generated narration through the shared `MacOSSpeechService`
(the native macOS `say` command) when no voiceover recording is supplied or no
explicit narration-source instruction is given. Use prerecorded narration when
explicitly requested and a recording is available. If an explicitly requested
recording is missing, report it and use Say for a development preview rather
than silently treating synthetic narration as the requested human recording.

Use `SPEECH_RATE` from `prag_video.theme` as the project-wide words-per-minute
setting. Keep narration split into visual sections so timing changes do not
accumulate across scene boundaries.

Scene One selects Say or `PrerecordedSpeechService` through `NARRATION_SOURCE`
in the theme (or `PRAG_NARRATION_SOURCE` in the environment). Read the recording
path and transcription configuration from the theme. Use one outer voiceover block
for continuous scene audio and standard `<bookmark mark='name'/>` timing.
Raw transcription caches must depend on audio content and transcription
configuration, never script, bookmarks or animation code. Keep manual bookmark
corrections separate. Use `safe_run_time` or `play_until_bookmark` for deadlines
that can expire; never pass nonpositive runtimes to animations. Install the
optional backend with `uv sync --extra transcribe`; base installs retain Say.

Generate clean final video by stripping the audio stream during concatenation;
never change animation durations to remove narration. Generated speech belongs in
the ignored Manim media cache. The final human narration is added in Final Cut
Pro.

## Code and verification

Favor small functions and composition over frameworks or inheritance trees.
Keep scene logic local and extract components only for proven reuse. Every main
scene must render independently. Avoid machine-specific paths.

Before handing off shared changes, run `uv sync --locked`, import the package,
render each affected scene, and verify the clean concatenated export when both
scene outputs are available. Commit source, configuration, deliberate
assets, and `uv.lock`; never commit generated video, audio caches, environments,
or Python caches.
