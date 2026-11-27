"""Offline voiceover using the native macOS speech synthesizer."""

from pathlib import Path
import shutil
import subprocess
from sys import platform

from manim_voiceover.services.base import SpeechService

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
        command.extend(["-o", str(synthesis_file), text])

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
