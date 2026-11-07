# Manim experiments

This project uses [uv](https://docs.astral.sh/uv/) to manage the Python version
and dependencies, and [Manim Community Edition](https://www.manim.community/)
to create animations.

## First-time setup

### macOS native prerequisite

Manim's `pycairo` dependency may need to compile from source on macOS. Install
the Cairo library and the `pkg-config` discovery tool with Homebrew before
running `uv sync`:

```bash
brew install cairo pkg-config
```

From this directory, create the project environment and install dependencies:

```bash
uv sync
```

`uv` uses Python 3.12, as recorded in `.python-version`. It will obtain that
Python version if it is not already available.

## Render the example

```bash
uv run manim -pqh hello_manim.py HelloManim
```

The command renders the scene at high quality and opens the resulting video.
Manim writes generated files beneath `media/`, which is intentionally ignored
by Git.

For a faster preview while experimenting, use:

```bash
uv run manim -pql hello_manim.py HelloManim
```
