"""First minimal placeholder scene."""

from manim import FadeIn, Text
from manim_voiceover import VoiceoverScene

from prag_video.theme import BACKGROUND, FONT, TEXT, TITLE_SIZE
from prag_video.voiceover import MacOSSpeechService


class SceneOne(VoiceoverScene):
    """A small starting point for the first part of the video."""

    def construct(self) -> None:
        self.camera.background_color = BACKGROUND
        self.set_speech_service(MacOSSpeechService())

        title = Text("Scene One", font=FONT, font_size=TITLE_SIZE, color=TEXT)
        with self.voiceover(text="This is the first placeholder scene.") as tracker:
            self.play(FadeIn(title), run_time=tracker.duration)
