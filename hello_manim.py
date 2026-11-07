from manim import *


class HelloManim(Scene):
    """A small first scene to confirm that Manim renders correctly."""

    def construct(self) -> None:
        greeting = Text("Hello, Manim!").scale(1.3)
        circle = Circle(color=BLUE).shift(DOWN * 1.5)

        self.play(Write(greeting))
        self.play(Create(circle))
        self.play(circle.animate.set_fill(BLUE, opacity=0.35))
        self.wait()
