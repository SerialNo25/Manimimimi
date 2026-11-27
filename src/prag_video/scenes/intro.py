"""Minimal placeholder for the opening scene."""

from manim import Create, DOWN, FadeIn, Line, Text
from manim_voiceover import VoiceoverScene

from prag_video.theme import (
    BACKGROUND,
    CONNECTION,
    FONT,
    SUBTITLE_SIZE,
    TEXT,
    TEXT_MUTED,
    TITLE_SIZE,
)
from prag_video.voiceover import MacOSSpeechService


class Intro(VoiceoverScene):
    def construct(self) -> None:
        self.camera.background_color = BACKGROUND
        self.set_speech_service(MacOSSpeechService())

        title = Text("Parametric RAG", font=FONT, font_size=TITLE_SIZE, color=TEXT)
        subtitle = Text(
            "Importance-weighted document encoding",
            font=FONT,
            font_size=SUBTITLE_SIZE,
            color=TEXT_MUTED,
        ).next_to(title, DOWN, buff=0.35)
        rule = Line(title.get_left(), title.get_right(), color=CONNECTION).next_to(
            subtitle, DOWN, buff=0.4
        )

        with self.voiceover(text="A placeholder introduction to Parametric RAG.") as tracker:
            self.play(FadeIn(title), FadeIn(subtitle), run_time=tracker.duration)
        self.play(Create(rule), run_time=0.7)
