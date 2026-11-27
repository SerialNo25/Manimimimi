"""Minimal placeholder for the closing scene."""

from manim import DOWN, FadeIn, Text, VGroup
from manim_voiceover import VoiceoverScene

from prag_video.theme import BACKGROUND, FONT, GOLD, SUBTITLE_SIZE, TEXT, TEXT_MUTED, TITLE_SIZE
from prag_video.voiceover import MacOSSpeechService


class Conclusion(VoiceoverScene):
    def construct(self) -> None:
        self.camera.background_color = BACKGROUND
        self.set_speech_service(MacOSSpeechService())

        message = VGroup(
            Text("Retrieve less.", font=FONT, font_size=TITLE_SIZE, color=TEXT),
            Text("Encode what matters.", font=FONT, font_size=TITLE_SIZE, color=GOLD),
            Text(
                "Scientific narrative to follow",
                font=FONT,
                font_size=SUBTITLE_SIZE,
                color=TEXT_MUTED,
            ),
        ).arrange(DOWN, buff=0.3)

        with self.voiceover(text="This is a placeholder for the final conclusion.") as tracker:
            self.play(FadeIn(message), run_time=tracker.duration)
