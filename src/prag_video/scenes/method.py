"""Minimal placeholder for the method scene."""

from manim import Arrow, Circle, FadeIn, Text, VGroup
from manim_voiceover import VoiceoverScene

from prag_video.theme import (
    BACKGROUND,
    CONNECTION,
    DOCUMENT,
    FONT,
    IMPORTANT_TOKEN,
    LABEL_SIZE,
    PARAMETERS,
    TEXT,
)
from prag_video.voiceover import MacOSSpeechService


class Method(VoiceoverScene):
    def construct(self) -> None:
        self.camera.background_color = BACKGROUND
        self.set_speech_service(MacOSSpeechService())

        document = Circle(radius=0.8, color=DOCUMENT)
        document_label = Text("document", font=FONT, font_size=LABEL_SIZE, color=TEXT)
        source = VGroup(document, document_label)

        weights = VGroup(
            *[Circle(radius=0.12, color=IMPORTANT_TOKEN, fill_opacity=1) for _ in range(3)]
        ).arrange(buff=0.25)
        weights.next_to(source, buff=1.0)

        parameters = Circle(radius=0.8, color=PARAMETERS).next_to(weights, buff=1.0)
        parameter_label = Text("parameters", font=FONT, font_size=LABEL_SIZE, color=TEXT)
        parameter_label.move_to(parameters)
        target = VGroup(parameters, parameter_label)

        flow = Arrow(source.get_right(), target.get_left(), color=CONNECTION, buff=0.15)

        with self.voiceover(text="Important information flows into model parameters.") as tracker:
            self.play(
                FadeIn(source), FadeIn(flow), FadeIn(weights), FadeIn(target),
                run_time=tracker.duration,
            )
