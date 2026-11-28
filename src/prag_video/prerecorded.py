"""Imported narration, using Manim Voiceover's optional Whisper backend."""

from difflib import SequenceMatcher
import hashlib
from importlib.metadata import version
import json
import math
from pathlib import Path
import re
import subprocess

from manim import logger
from manim_voiceover.helper import remove_bookmarks
from manim_voiceover.services.base import SpeechService
from manim_voiceover.tracker import AUDIO_OFFSET_RESOLUTION


BOOKMARK = re.compile(r"<bookmark\s+mark=['\"](\w+)['\"]\s*/>")
WORD = re.compile(r"\w+(?:['’]\w+)*", re.UNICODE)


def _digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True).encode()).hexdigest()


def _words(text):
    return [(m.group().lower().replace("’", "'"), m.start()) for m in WORD.finditer(text)]


class PrerecordedSpeechService(SpeechService):
    """Match successive script blocks to one recording and cache its raw words.

    ``audio_range=(start, end)`` selects seconds in the original recording when
    automatic sequential matching is ambiguous. Overrides also use original
    recording seconds and can be supplied as a dictionary or a JSON path.
    """

    def __init__(self, audio_file, model="base", transcription_options=None,
                 bookmark_overrides=None, **kwargs):
        if kwargs.get("global_speed", 1) != 1:
            raise ValueError("Prerecorded narration must retain its original speed")
        super().__init__(**kwargs)
        self.audio_file = Path(audio_file).resolve()
        if not self.audio_file.is_file():
            raise FileNotFoundError(f"Narration recording not found: {self.audio_file}")
        self.model = model
        self.options = {"language": "en", "device": "cpu", "fp16": False,
                        **(transcription_options or {})}
        self.bookmark_overrides = bookmark_overrides or {}
        self._cursor = 0
        self._raw = None

    def _transcription(self):
        if self._raw is not None:
            return self._raw
        try:
            backend = {name: version(name) for name in ("openai-whisper", "stable-ts")}
        except Exception as exc:
            raise RuntimeError("Prerecorded narration requires: uv sync --extra transcribe") from exc
        # Content, model, options and backend versions determine this cache;
        # script text, bookmarks, file paths and animations never enter its key.
        with self.audio_file.open("rb") as recording:
            audio_hash = hashlib.file_digest(recording, "sha256").hexdigest()
        self.recording_key = _digest({"audio": audio_hash, "model": self.model,
                                      "options": self.options, "backend": backend,
                                      "schema": 1})
        directory = Path(self.cache_dir) / "transcriptions"
        directory.mkdir(parents=True, exist_ok=True)
        cache = directory / f"{self.recording_key}.json"
        if cache.exists():
            self._raw = json.loads(cache.read_text())
        else:
            logger.info("Transcribing %s with Whisper %s (one-time cache miss)",
                        self.audio_file.name, self.model)
            # Reuse the exact backend loaded by SpeechService.set_transcription,
            # but lazily, so cached renders do not load model weights.
            import stable_whisper

            options = dict(self.options)
            device = options.pop("device")
            self._whisper_model = stable_whisper.load_model(self.model, device=device)
            result = self._whisper_model.transcribe(str(self.audio_file), **options)
            words = [word for segment in result.segments_to_dicts()
                     for word in segment["words"]]
            self._raw = {"text": result.text, "words": words}
            cache.write_text(json.dumps(self._raw, indent=2), encoding="utf-8")
        if not self._raw["words"]:
            raise ValueError("No speech detected in the narration recording")
        return self._raw

    def _select_words(self, script, words, audio_range):
        if audio_range is not None:
            start, end = map(float, audio_range)
            if not (math.isfinite(start) and math.isfinite(end) and 0 <= start < end):
                raise ValueError("audio_range must satisfy 0 <= start < end")
            selected = [w for w in words if start <= w["start"] < end]
            if not selected:
                raise ValueError("No transcribed words inside audio_range")
            self._cursor = max(i + 1 for i, w in enumerate(words) if w in selected)
            return selected, start, end

        target = [w for w, _ in _words(script)]
        available = []
        for index in range(self._cursor, len(words)):
            available.extend((token, index) for token, _ in _words(words[index]["word"]))
        if not target or not available:
            raise ValueError("No remaining narration to match; check script or audio_range")
        tokens = [token for token, _ in available]
        # Search contiguous windows, favoring the earliest good match. This
        # avoids matching common words scattered across the entire recording.
        candidates = {0}
        candidates.update(max(0, i - j) for i, token in enumerate(tokens)
                          for j, first in enumerate(target[:3]) if token == first)
        best = (-1, 0, 0)
        for start in sorted(candidates):
            for length in range(max(1, int(len(target) * .65)), int(len(target) * 1.4) + 3):
                end = min(len(tokens), start + length)
                score = SequenceMatcher(None, target, tokens[start:end], autojunk=False).ratio()
                if score > best[0]:
                    best = (score, start, end)
        score, first, last = best
        if score < .65:
            raise ValueError(f"Script/recording match is unreliable ({score:.0%}); "
                             "check the script or specify audio_range=(start, end)")
        first_word, last_word = available[first][1], available[last - 1][1]
        if first_word > self._cursor:
            logger.warning("Skipping %d unreferenced narration words before this block",
                           first_word - self._cursor)
        self._cursor = last_word + 1
        start = 0 if first_word == 0 else words[first_word]["start"]
        end = (words[last_word + 1]["start"] if last_word + 1 < len(words)
               else self.audio_duration)
        return words[first_word:last_word + 1], start, end

    def generate_from_text(self, text, cache_dir=None, path=None, audio_range=None,
                           bookmark_overrides=None):
        raw = self._transcription()
        self.audio_duration = float(subprocess.check_output([
            "ffprobe", "-v", "error", "-show_entries", "format=duration",
            "-of", "default=noprint_wrappers=1:nokey=1", str(self.audio_file),
        ]))
        script = remove_bookmarks(text)
        selected, start, end = self._select_words(script, raw["words"], audio_range)
        if end > self.audio_duration + .01:
            raise ValueError("audio_range extends beyond the recording")
        duration = end - start

        script_words = _words(script)
        spoken = [(token, word["start"] - start)
                  for word in selected for token, _ in _words(word["word"])]
        matcher = SequenceMatcher(None, [w for w, _ in script_words],
                                  [w for w, _ in spoken], autojunk=False)
        if matcher.ratio() < .8:
            logger.warning("Script differs from recording (word match %.0f%%). "
                           "Review bookmarks or supply manual corrections.", 100 * matcher.ratio())
        # Map matching words to SCRIPT character offsets. The stock tracker
        # otherwise scales character positions by transcript length, which
        # drifts when the speaker omits or changes a word. Interpolate gaps.
        anchors = {0: 0.0, len(script): duration}
        for block in matcher.get_matching_blocks():
            for offset in range(block.size):
                anchors[script_words[block.a + offset][1]] = max(0, spoken[block.b + offset][1])

        overrides = bookmark_overrides if bookmark_overrides is not None else self.bookmark_overrides
        if isinstance(overrides, (str, Path)):
            overrides = json.loads(Path(overrides).read_text())
        for match in BOOKMARK.finditer(text):
            mark = match.group(1)
            if mark in overrides:
                value = float(overrides[mark]) - start
                if not 0 <= value <= duration:
                    raise ValueError(f"Bookmark override {mark!r} falls outside this audio block")
                position = len(remove_bookmarks(text[:match.start()]))
                anchors[position] = value
        # Only bookmark positions need interpolation; remove conflicting
        # neighboring word anchors around manual corrections beforehand.
        manual = {len(remove_bookmarks(text[:m.start()])): float(overrides[m.group(1)]) - start
                  for m in BOOKMARK.finditer(text) if m.group(1) in overrides}
        manual_times = [time for _, time in sorted(manual.items())]
        if manual_times != sorted(manual_times):
            raise ValueError("Manual bookmark timestamps must follow script order")
        for position, time in manual.items():
            anchors = {p: t for p, t in anchors.items()
                       if p == position or (p < position and t <= time) or (p > position and t >= time)}
        ordered = sorted(anchors.items())
        boundaries = [{"text_offset": p, "audio_offset": round(t * AUDIO_OFFSET_RESOLUTION),
                       "word_length": 1, "text": script[p:p + 1], "boundary_type": "Word"}
                      for p, t in ordered]

        # VoiceoverTracker 0.3.7 reads duration with mutagen.MP3 regardless of
        # extension. Keep the original WAV untouched and supply an MP3 copy.
        audio_name = path or f"imported-{_digest([self.recording_key, start, end])[:20]}.mp3"
        if Path(audio_name).suffix.lower() != ".mp3":
            raise ValueError("Manim Voiceover 0.3.7 requires an MP3 cache path")
        audio_path = Path(cache_dir or self.cache_dir) / audio_name
        if not audio_path.exists():
            subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(self.audio_file),
                            "-ss", str(start), "-t", str(duration), "-c:a", "libmp3lame",
                            str(audio_path)], check=True)
        return {"input_text": text, "input_data": {"recording": self.recording_key,
                "range": [start, end], "input_text": text}, "original_audio": audio_name,
                "word_boundaries": boundaries}
