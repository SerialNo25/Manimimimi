"""Focused cache/alignment smoke tests; no model download or real transcription."""

from pathlib import Path
from types import SimpleNamespace
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import Mock, patch
import wave

from manim_voiceover.tracker import VoiceoverTracker

from prag_video.prerecorded import PrerecordedSpeechService
from prag_video.voiceover import safe_run_time


class PrerecordedSmokeTest(unittest.TestCase):
    def setUp(self):
        self.temp = TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.audio = Path(self.temp.name) / "voice.wav"
        with wave.open(str(self.audio), "wb") as audio:
            audio.setnchannels(1)
            audio.setsampwidth(2)
            audio.setframerate(8000)
            audio.writeframes(b"\0\0" * 24000)
        result = SimpleNamespace(
            text="Alpha beta gamma delta.",
            segments_to_dicts=lambda: [{"words": [
                {"word": word, "start": i * .6, "end": i * .6 + .4}
                for i, word in enumerate(("Alpha", " beta", " gamma", " delta."))
            ]}],
        )
        self.load_model = Mock(return_value=SimpleNamespace(transcribe=Mock(return_value=result)))
        self.backend = patch.dict("sys.modules", {"stable_whisper": SimpleNamespace(load_model=self.load_model)})
        self.backend.start()
        self.addCleanup(self.backend.stop)
        self.versions = patch("prag_video.prerecorded.version", return_value="test")
        self.versions.start()
        self.addCleanup(self.versions.stop)

    def service(self, **kwargs):
        return PrerecordedSpeechService(self.audio, cache_dir=Path(self.temp.name) / "cache", **kwargs)

    def tracker(self, data):
        return VoiceoverTracker(SimpleNamespace(renderer=SimpleNamespace(time=0)), data,
                                Path(self.temp.name) / "cache")

    def test_cache_survives_script_and_bookmark_edits_but_not_audio_or_config_changes(self):
        first = self.service()
        first._wrap_generate_from_text("Alpha <bookmark mark='b'/>beta gamma delta.")
        edited = self.service()
        data = edited._wrap_generate_from_text("Alpha beta <bookmark mark='g'/>gamma delta again.")
        self.assertEqual(self.load_model.call_count, 1)
        self.assertIsNone(edited._whisper_model)
        self.assertAlmostEqual(self.tracker(data).time_until_bookmark("g"), 1.2)
        self.service(model="tiny")._transcription()
        self.assertEqual(self.load_model.call_count, 2)
        # Alter bytes while retaining the filename.
        with self.audio.open("ab") as recording:
            recording.write(b"changed")
        self.service()._transcription()
        self.assertEqual(self.load_model.call_count, 3)

    def test_overrides_and_successive_blocks_use_local_timestamps(self):
        service = self.service()
        service._wrap_generate_from_text("Alpha beta")
        data = service._wrap_generate_from_text(
            "<bookmark mark='g'/>gamma delta.", bookmark_overrides={"g": 1.35})
        tracker = self.tracker(data)
        self.assertAlmostEqual(tracker.time_until_bookmark("g"), .15)
        self.assertGreater(tracker.get_remaining_duration(), 0)
        ranged = self.service()._wrap_generate_from_text(
            "<bookmark mark='g'/>gamma delta.", audio_range=(1.2, 3))
        self.assertAlmostEqual(self.tracker(ranged).time_until_bookmark("g"), 0)
        tracker.scene.renderer.time = 10
        self.assertEqual(tracker.time_until_bookmark("g"), 0)
        self.assertGreater(safe_run_time(0), 0)


if __name__ == "__main__":
    unittest.main()
