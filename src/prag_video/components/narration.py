"""Narration beats that work with synthetic or prerecorded speech."""

from contextlib import contextmanager
from types import SimpleNamespace

from manim import config, logger

from prag_video.voiceover import safe_run_time


class NarratedScene:
    """Mixin for a ``VoiceoverScene`` (list it first among the bases).

    With synthetic speech each ``narration(text)`` is a plain voiceover block.
    For a prerecorded track, open one outer ``self.voiceover`` over a script with
    bookmarks ``beat_0`` … ``beat_N`` and store its tracker as
    ``self._recorded_tracker``; each ``narration`` then budgets the time from
    ``beat_i`` to ``beat_{i+1}`` of that shared track, in order.
    """

    @contextmanager
    def narration(self, text):
        """Keep synthetic clauses; budget recorded beats from the shared track."""
        tracker = getattr(self, "_recorded_tracker", None)
        if tracker is None:
            with self.voiceover(text=text) as synthetic:
                yield synthetic
            return
        index = getattr(self, "_narration_index", 0)
        self._narration_index = index + 1
        self.wait_until_bookmark(f"beat_{index}")
        end = tracker.bookmark_times[f"beat_{index + 1}"]
        duration = safe_run_time(end - self.renderer.time, f"Narration beat {index}")
        yield SimpleNamespace(
            duration=duration,
            time_until_bookmark=tracker.time_until_bookmark,
            get_remaining_duration=tracker.get_remaining_duration,
            bookmark_times=tracker.bookmark_times,
        )
        if self.renderer.time - end > 1 / config.frame_rate:
            logger.warning("Narration beat %d missed its end bookmark by %.3fs",
                           index, self.renderer.time - end)
        self.safe_wait(end - self.renderer.time)
