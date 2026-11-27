"""Second minimal placeholder scene."""

from manim import FadeIn, Text
from manim_voiceover import VoiceoverScene

from prag_video.theme import BACKGROUND, FONT, GOLD, TITLE_SIZE
from prag_video.voiceover import MacOSSpeechService


class SceneTwo(VoiceoverScene):
    """A small starting point for the second part of the video."""

    def construct(self) -> None:
        self.camera.background_color = BACKGROUND
        self.set_speech_service(MacOSSpeechService())

        title = Text("Scene Two", font=FONT, font_size=TITLE_SIZE, color=GOLD)
        with self.voiceover(text="This is the second placeholder scene.") as tracker:
            self.play(FadeIn(title), run_time=tracker.duration)
