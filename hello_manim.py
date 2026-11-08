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

class Heyy(Scene):
    def construct(self):
        # 1. CREATE an object
        title = Text("Hello PRAG!")
        square = Square(color=WHITE)

        # 2. POSITION it
        title.to_edge(UP)

        # 3. ANIMATE its appearance
        self.play(Write(title))

        self.play(title.animate.set_color(RED))

        # 4. ANIMATE a change
        self.play(title.animate.shift(DOWN))

        # 5. WAIT before ending
        self.wait(1)

        self.play(Transform(title, square))

class PRAG(Scene):
    def construct(self) -> None:
        # 1. Title in the middle of the screen
        title = Text("Lets check into PRAG progress").move_to(ORIGIN)
        
        # 2. A line below the title
        line = Line(LEFT * 2, RIGHT * 2).next_to(title, DOWN, buff=0.5)
        
        # 3. Animations
        self.play(Write(title))
        self.play(Create(line))
        self.wait(1)
        
        # 4. Transform the line into another text, move it to center, and move title to top edge/shrink
        new_text = Text("We are going to do this one change per step to keep the design small.").scale(0.7)
        new_text.move_to(ORIGIN)
        
        self.play(
            Transform(line, new_text),
            title.animate.to_edge(UP).scale(0.8)
        )
        self.wait(2)
