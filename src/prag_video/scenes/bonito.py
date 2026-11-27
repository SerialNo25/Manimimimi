"""A compact narrated example for testing the project's voiceover workflow."""

from manim import (
    DOWN,
    LEFT,
    RIGHT,
    UP,
    Axes,
    Circle,
    Create,
    FadeIn,
    FadeOut,
    Line,
    Text,
    VGroup,
    Write,
    linear,
)
from manim_voiceover import VoiceoverScene

from prag_video.theme import BACKGROUND, CYAN, FONT, GOLD, SURFACE, TEXT, TEXT_MUTED, VIOLET
from prag_video.voiceover import MacOSSpeechService


class Bonito(VoiceoverScene):
    """Minimal scene where every visual beat uses its narration duration."""

    def construct(self) -> None:
        self.camera.background_color = BACKGROUND
        self.set_speech_service(MacOSSpeechService())

        title = Text("PRAG progress", font=FONT, font_size=48, color=TEXT)
        self.narrated_play("Let us check on PRAG progress.", Write(title))

        subtitle = Text(
            "importance-weighted document encoding",
            font=FONT,
            font_size=28,
            color=TEXT_MUTED,
        ).next_to(title, DOWN, buff=0.35)
        self.narrated_play(
            "We begin with importance-weighted document encoding.",
            FadeIn(subtitle, shift=UP * 0.15),
        )

        paper = VGroup(
            Circle(radius=0.9, color=CYAN, fill_color=SURFACE, fill_opacity=1),
            Text("document", font=FONT, font_size=22, color=TEXT),
        ).arrange(DOWN, buff=-0.55).move_to(LEFT * 3 + DOWN * 0.7)
        self.narrated_play("A document enters the retrieval pipeline.", FadeIn(paper))

        tokens = VGroup(*[
            Circle(radius=0.16, color=GOLD, fill_color=GOLD, fill_opacity=1)
            for _ in range(4)
        ]).arrange(RIGHT, buff=0.25).move_to(DOWN * 0.7)
        arrow = Line(paper.get_right(), tokens.get_left(), color=CYAN, stroke_width=3)
        self.narrated_play(
            "Its selected tokens carry importance weights.",
            Create(arrow),
            FadeIn(tokens),
        )

        model = VGroup(
            Circle(radius=1.05, color=VIOLET, fill_color=SURFACE, fill_opacity=1),
            Text("PRAG", font=FONT, font_size=30, color=TEXT),
        ).arrange(DOWN, buff=-0.62).move_to(RIGHT * 3 + DOWN * 0.7)
        model_arrow = Line(tokens.get_right(), model.get_left(), color=CYAN, stroke_width=3)
        self.narrated_play(
            "Those weighted tokens update the parametric model.",
            Create(model_arrow),
            FadeIn(model),
        )

        self.narrated_play(
            "The highlighted weights show which information matters most.",
            tokens.animate.set_color(GOLD).scale(1.35),
        )

        self.narrated_play(
            "We now inspect a simple training curve.",
            FadeOut(VGroup(title, subtitle, paper, arrow, tokens, model_arrow, model)),
        )

        axes = Axes(
            x_range=[0, 6, 1],
            y_range=[0, 4, 1],
            x_length=8,
            y_length=4,
            tips=False,
            axis_config={"color": TEXT_MUTED},
        ).shift(DOWN * 0.35)
        curve = axes.plot(lambda x: 0.7 + 2.8 * (0.45**x), color=CYAN, stroke_width=5)
        self.narrated_play("Training reduces the loss over time.", Create(axes), Create(curve, rate_func=linear))

        conclusion = Text(
            "important facts receive more capacity",
            font=FONT,
            font_size=32,
            color=GOLD,
        ).to_edge(UP)
        self.narrated_play(
            "The test concludes: important facts receive more capacity.",
            Write(conclusion),
        )

        final_title = Text("Bonito", font=FONT, font_size=52, color=TEXT)
        self.narrated_play(
            "Bonito confirms that animation timing follows the synthesized script.",
            FadeOut(VGroup(axes, curve, conclusion)),
            FadeIn(final_title),
        )

    def narrated_play(self, text: str, *animations, **kwargs) -> None:
        """Render one visual beat for exactly its synthesized narration duration."""
        with self.voiceover(text=text) as tracker:
            self.play(*animations, run_time=tracker.duration, **kwargs)
