"""Offline voiceover using the native macOS speech synthesizer."""

from pathlib import Path
from math import isfinite
import os
import shutil
import subprocess
from sys import platform

from manim_voiceover.services.base import SpeechService
from manim_voiceover.helper import remove_bookmarks
from manim import config, logger

from prag_video.theme import SPEECH_RATE


class MacOSSpeechService(SpeechService):
    """Generate locally with ``say`` and cache MP3 audio for Manim Voiceover."""

    def __init__(
        self,
        voice: str | None = None,
        rate: int = SPEECH_RATE,
        **kwargs,
    ) -> None:
        if platform != "darwin" or shutil.which("say") is None:
            raise RuntimeError("MacOSSpeechService requires the macOS 'say' command")
        if rate <= 0:
            raise ValueError("Speech rate must be positive")
        self.voice = voice
        self.rate = rate
        super().__init__(**kwargs)

    def generate_from_text(
        self,
        text: str,
        cache_dir: str | None = None,
        path: str | None = None,
    ) -> dict:
        cache_dir = cache_dir or self.cache_dir
        input_data = {
            "input_text": text,
            "service": "macos-say",
            "voice": self.voice or "system-default",
            "rate": self.rate,
            "cache_version": 3,
        }

        cached_result = self.get_cached_result(input_data, cache_dir)
        if cached_result is not None:
            return cached_result

        audio_path = path or self.get_audio_basename(input_data) + ".mp3"
        audio_file = Path(cache_dir) / audio_path
        synthesis_file = audio_file.with_suffix(".aiff")

        command = ["say", "-r", str(self.rate)]
        if self.voice:
            command.extend(["-v", self.voice])
        command.extend(["-o", str(synthesis_file), remove_bookmarks(text)])

        try:
            subprocess.run(command, check=True)
            subprocess.run(
                [
                    "ffmpeg",
                    "-loglevel",
                    "error",
                    "-y",
                    "-i",
                    str(synthesis_file),
                    str(audio_file),
                ],
                check=True,
            )
        finally:
            synthesis_file.unlink(missing_ok=True)

        return {
            "input_text": text,
            "input_data": input_data,
            "original_audio": audio_path,
        }


def speech_service(scene_key):
    """Select a scene's narration through the shared theme (or a render-time override).

    ``scene_key`` names the theme entries to read, e.g. ``"scene_two"`` reads
    ``SCENE_TWO_RECORDING`` and ``SCENE_TWO_BOOKMARK_OVERRIDES``.
    """
    from prag_video import theme

    source = os.environ.get("PRAG_NARRATION_SOURCE", theme.NARRATION_SOURCE)
    if source == "say":
        return MacOSSpeechService()
    if source != "prerecorded":
        raise ValueError("NARRATION_SOURCE must be 'say' or 'prerecorded'")
    from prag_video.prerecorded import PrerecordedSpeechService

    prefix = scene_key.upper()
    try:
        recording = getattr(theme, f"{prefix}_RECORDING")
    except AttributeError:
        raise ValueError(f"theme.py has no {prefix}_RECORDING entry") from None
    root = Path(__file__).resolve().parents[2]
    return PrerecordedSpeechService(
        root / recording,
        model=theme.TRANSCRIPTION_MODEL,
        transcription_options=theme.TRANSCRIPTION_OPTIONS,
        bookmark_overrides=getattr(theme, f"{prefix}_BOOKMARK_OVERRIDES", {}),
    )


def scene_one_speech_service():
    """Scene One's narration; kept for existing callers."""
    return speech_service("scene_one")


def safe_run_time(duration, label="animation"):
    """Keep expired/too-short timing constraints out of Manim's play calls."""
    if not isfinite(duration):
        raise ValueError(f"{label} duration must be finite")
    minimum = 1 / config.frame_rate
    if duration < minimum:
        logger.warning("%s has only %.3fs available; using one frame (%.3fs). "
                       "Move its bookmark or shorten the preceding animation.",
                       label, duration, minimum)
    return max(float(duration), minimum)


def play_until_bookmark(scene, tracker, mark, *animations, offset=0, **kwargs):
    """Finish at a bookmark plus an optional signed offset; warn if too late."""
    remaining = tracker.bookmark_times[mark] - scene.renderer.time + offset
    scene.play(*animations, run_time=safe_run_time(remaining, f"Bookmark {mark!r}"), **kwargs)
