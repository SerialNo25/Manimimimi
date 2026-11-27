# PRAG video

A small [Manim Community](https://www.manim.community/) project for a 90-second
scientific animation about importance-weighted document encoding for Parametric
RAG. The source is split into three independently renderable scenes so the
intro, method, and conclusion can be developed in parallel.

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
uv run prag-video render Intro --quality l
```

Render all three scenes at the production settings in `manim.cfg`:

```bash
uv run prag-video render all
```

Render Bonito, the small narrated voiceover-timing example:

```bash
uv run manim src/prag_video/scenes/bonito.py Bonito
```

`hello_manim.py` remains available as the untouched legacy source.

## Export

After rendering all three production scenes, concatenate them and remove the
placeholder narration without re-timing the animation:

```bash
uv run prag-video concat
```

The command writes `output/prag_video.mp4`. It copies the rendered video streams
and omits audio, so the edit has exactly the same timing as the narrated
previews. Manim and Manim Voiceover cache generated files beneath `media/`;
both `media/` and `output/` are ignored by Git.

The shared speech service converts `say`'s native AIFF output to the MP3 cache
format required by Manim Voiceover. The generated files remain inside the
ignored Manim voiceover cache.

Set the project-wide narration speed with `SPEECH_RATE` in
`src/prag_video/theme.py`. The value is expressed in words per minute and is
included in the voiceover cache key.

The placeholder scenes establish the shared theme and voiceover workflow only.
They do not contain the final scientific narrative.
