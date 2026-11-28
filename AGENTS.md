# PRAG video agent guide

This repository produces a 90-second, 1920x1080, 30 FPS scientific animation
about importance-weighted document encoding for Parametric RAG. Keep the project
small and use `uv` for Python dependency management.

## Structure and ownership

- `src/prag_video/scenes/scene_one.py` and `scene_two.py` are independent
  placeholder scenes and the main collaboration boundaries.
- `src/prag_video/theme.py` owns all visual constants. Coordinate edits because
  they affect every scene.
- Put a visual in `components/` only after it is actually reused by scenes.
- `assets/images/` and `assets/narration/` contain intentional source assets.
- `media/` and `output/` are generated and must stay untracked.
- Keep `hello_manim.py` as the legacy reference. `Bonito` is a standalone
  themed voiceover-timing example; it need not mirror the legacy animation.

Whisper/stable-ts are optional and authorized for prerecorded narration only.
Do not add GPU dependencies, cloud services, API keys, music, sound effects,
microphone capture, or unrelated audio-processing infrastructure.

## Neural Nocturne

The style is scientific, elegant, atmospheric, and restrained: a dark neural
field with cyan information flow, violet parameter structures, and selective
gold emphasis. Treat reference artwork as inspiration, never as a permanent
background.

Use only the palette and semantic aliases from `prag_video.theme`:

| Constant | Hex | Meaning |
| --- | --- | --- |
| `BACKGROUND` | `#061525` | Primary background |
| `SURFACE` | `#102B40` | Object surfaces |
| `TEAL` | `#247E94` | Supporting connections |
| `CYAN` | `#5CCDDD` | Knowledge and information flow |
| `VIOLET` | `#9E599E` | Model parameters and LoRA |
| `GOLD` | `#C5A278` | Important facts and weighted tokens |
| `TEXT` | `#E3F2F5` | Primary text |
| `TEXT_MUTED` | `#88A8B9` | Secondary text |

Never hardcode scene colors. Prefer Inter and use the shared type sizes: title
48, subtitle 32, body 28, diagram label 22. Use `MathTex` for mathematical
notation. Preserve negative space, alignment, thin connections, and high
contrast. Gold always carries meaning.

## Motion and narration

Animation explains state: pulse for activation, flow for information movement,
transform for learning or parameter change, and fade for entry or removal.
Prefer smooth transitions around 0.5-0.9 seconds and avoid decorative motion.

Use `VoiceoverScene` with the shared `MacOSSpeechService`, which runs the native
macOS `say` command offline and converts its AIFF output to Manim Voiceover's
MP3 cache format. Synchronize at sentence level:

```python
with self.voiceover(text="Narration text.") as tracker:
    self.play(animation, run_time=tracker.duration)
```

Use `SPEECH_RATE` from `prag_video.theme` as the project-wide words-per-minute
setting. Keep narration split into visual sections so timing changes do not
accumulate across scene boundaries.

Scene One selects Say or `PrerecordedSpeechService` through `NARRATION_SOURCE`
in the theme (or `PRAG_NARRATION_SOURCE` in the environment). Human narration
is at `media/voiceovers/human-narrations/VO.wav`. Use one outer voiceover block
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
