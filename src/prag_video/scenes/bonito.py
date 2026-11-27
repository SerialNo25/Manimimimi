"""The legacy PRAG animation rendered through the shared Neural Nocturne palette."""

import importlib.util
from functools import partial
from pathlib import Path

from manim_voiceover import VoiceoverScene

from prag_video.theme import BACKGROUND, CYAN, FONT, GOLD, SURFACE, TEAL, TEXT, TEXT_MUTED, VIOLET


def _load_legacy_scene():
    source = Path(__file__).resolve().parents[3] / "hello_manim.py"
    spec = importlib.util.spec_from_file_location("prag_legacy_scene", source)
    if spec is None or spec.loader is None:
        raise ImportError(f"Could not load legacy scene from {source}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


legacy = _load_legacy_scene()
LEGACY_TEXT = legacy.Text


class Bonito(legacy.PRAG, VoiceoverScene):
    """Compatibility scene matching ``hello_manim.PRAG`` with centralized colors."""

    def construct(self) -> None:
        palette = {
            "BG": BACKGROUND,
            "ACCENT": CYAN,
            "GOLD": GOLD,
            "BLUE": CYAN,
            "BLUE_C": CYAN,
            "BLUE_D": TEAL,
            "BLUE_E": SURFACE,
            "GREEN_C": CYAN,
            "GREY_A": TEXT_MUTED,
            "GREY_B": TEXT_MUTED,
            "GREY_C": SURFACE,
            "GREY_D": SURFACE,
            "ORANGE": GOLD,
            "RED": VIOLET,
            "RED_C": VIOLET,
            "WHITE": TEXT,
        }
        for name, color in palette.items():
            setattr(legacy, name, color)
        legacy.Text = partial(LEGACY_TEXT, font=FONT)
        super().construct()
