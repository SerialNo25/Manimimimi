
from manim import *
import numpy as np


# ============================================================
# BONITO — THE PRAG RESEARCH JOURNEY
# ============================================================

BG = "#101820"
ACCENT = BLUE_C
GOLD = YELLOW_C


def make_bonito():
    """A tiny, reusable fish facing right."""
    body = Ellipse(
        width=1.5, height=0.85,
        fill_color=BLUE_C, fill_opacity=1,
        stroke_color=BLUE_E, stroke_width=2
    )
    tail = Polygon(
        [-0.65, 0.0, 0],
        [-1.25, 0.42, 0],
        [-1.25, -0.42, 0],
        fill_color=BLUE_D, fill_opacity=1,
        stroke_width=0
    )
    fin = Triangle(
        fill_color=BLUE_D, fill_opacity=1,
        stroke_width=0
    ).scale(0.24).shift(UP * 0.41)

    eye = Circle(
        radius=0.105,
        fill_color=WHITE, fill_opacity=1,
        stroke_width=0
    ).shift(RIGHT * 0.4 + UP * 0.13)

    pupil = Dot(
        eye.get_center() + RIGHT * 0.025,
        radius=0.043,
        color=BLACK
    )

    smile = Arc(
        radius=0.15,
        start_angle=PI * 1.1,
        angle=PI * 0.65,
        color=BLACK,
        stroke_width=2
    ).shift(RIGHT * 0.45 + DOWN * 0.1)

    return VGroup(tail, body, fin, eye, pupil, smile)


def make_paper():
    """Minimal research-paper icon."""
    page = RoundedRectangle(
        width=2.5, height=3.15,
        corner_radius=0.08,
        fill_color=WHITE, fill_opacity=1,
        stroke_color=GREY_B
    )

    heading = Text(
        "Su et al.", font_size=25, color=BLACK
    ).move_to(page.get_top() + DOWN * 0.48)

    lines = VGroup(*[
        Line(
            LEFT * 0.82, RIGHT * 0.82,
            color=GREY_B, stroke_width=3
        )
        for _ in range(6)
    ]).arrange(DOWN, buff=0.22)
    lines.move_to(page.get_center() + DOWN * 0.28)

    return VGroup(page, heading, lines)


def make_bin():
    """The legendary poubelle."""
    body = Polygon(
        [-0.85, 0.85, 0],
        [0.85, 0.85, 0],
        [0.65, -0.95, 0],
        [-0.65, -0.95, 0],
        fill_color=GREY_D,
        fill_opacity=1,
        stroke_color=GREY_B
    )

    lid = Rectangle(
        width=2.0, height=0.17,
        fill_color=GREY_B, fill_opacity=1,
        stroke_width=0
    ).move_to(UP * 0.91)

    label = Text(
        "poubelle", font_size=23, color=WHITE
    ).move_to(DOWN * 0.1)

    return VGroup(body, lid, label)


class PRAG(Scene):

    def clear_scene(self):
        """Safely remove everything currently on screen."""
        if self.mobjects:
            self.play(
                *[FadeOut(m) for m in list(self.mobjects)],
                run_time=0.5
            )

    def construct(self) -> None:
        self.camera.background_color = BG

        # ====================================================
        # 1. ORIGINAL INTRO — text preserved exactly
        # ====================================================

        title = Text(
            "Lets check into PRAG progress"
        ).move_to(ORIGIN)

        line = Line(
            LEFT * 2, RIGHT * 2
        ).next_to(title, DOWN, buff=0.5)

        self.play(Write(title))
        self.play(Create(line))
        self.wait(1)

        new_text = Text(
            "We are going to do this one change per step to keep the design small."
        ).scale(0.7)
        new_text.move_to(ORIGIN)

        self.play(
            Transform(line, new_text),
            title.animate.to_edge(UP).scale(0.6).set_color(BLUE)
        )
        self.wait(1)

        # FIX: Transform(line, new_text) modifies 'line'.
        # 'new_text' is not the displayed scene object.
        self.play(
            FadeOut(line),
            FadeOut(title)
        )

        full_name = Text(
            "Parametric Retrieval Augmented Generation"
        ).scale(0.7).move_to(ORIGIN)

        self.play(Write(full_name))

        abbrev = Text("PRAG").move_to(ORIGIN)
        self.play(Transform(full_name, abbrev))

        self.play(
            full_name.animate.to_edge(UP).set_color(BLUE)
        )
        self.wait(1)

        # ====================================================
        # 2. INTRODUCING BONITO
        # ====================================================

        bonito = make_bonito()
        bonito.move_to(LEFT * 8 + DOWN * 0.3)

        self.add(bonito)
        self.play(
            bonito.animate.move_to(DOWN * 0.35),
            run_time=1.2
        )

        name = Text(
            "BONITO",
            font_size=34,
            color=GOLD
        ).next_to(bonito, DOWN, buff=0.3)

        self.play(FadeIn(name, shift=UP * 0.2))
        self.wait(0.4)

        self.play(
            FadeOut(name),
            FadeOut(full_name),
            bonito.animate.move_to(LEFT * 4 + DOWN * 0.5)
        )

        # ====================================================
        # 3. THE ORIGINAL PAPER & REVEALING URL
        # ====================================================

        paper = make_paper()
        paper.move_to(RIGHT * 1.5)

        self.play(FadeIn(paper, shift=UP * 0.4))

        url = Text(
            "REVEALING URL!",
            font_size=39,
            color=RED_C
        ).move_to(RIGHT * 1.3)

        self.play(
            ReplacementTransform(paper, url),
            run_time=0.8
        )
        self.play(Indicate(url, color=RED), run_time=0.6)

        # The scandal leads directly to the trash.
        trash = make_bin()
        trash.move_to(RIGHT * 3.3 + DOWN * 1)

        discarded = make_paper().scale(0.38)
        discarded.move_to(url.get_center())

        self.play(
            FadeOut(url),
            FadeIn(trash),
            FadeIn(discarded)
        )

        self.play(
            discarded.animate
                .move_to(trash.get_center())
                .scale(0.3)
                .rotate(PI / 3),
            run_time=0.7
        )
        self.play(FadeOut(discarded))
        self.wait(0.3)

        # ====================================================
        # 4. ESS = 0.3 — THE FLOOR
        # ====================================================

        self.clear_scene()

        formula = Text(
            "ESS = 0.3",
            font_size=58,
            color=GOLD
        ).to_edge(UP, buff=0.8)

        self.play(Write(formula))

        floor = Line(
            LEFT * 5, RIGHT * 5,
            color=BLUE_C,
            stroke_width=7
        ).shift(DOWN * 1.2)

        floor_label = Text(
            "THE FLOOR",
            font_size=27,
            color=BLUE_C
        ).next_to(floor, DOWN, buff=0.25)

        self.play(
            Create(floor),
            FadeIn(floor_label)
        )

        weights = VGroup(*[
            Circle(
                radius=0.3,
                fill_color=GOLD,
                fill_opacity=1,
                stroke_width=0
            ) for _ in range(3)
        ]).arrange(RIGHT, buff=0.6)

        weights.move_to(UP * 1.1)

        self.play(FadeIn(weights))

        self.play(
            weights.animate.shift(DOWN * 1.95),
            rate_func=there_and_back_with_pause,
            run_time=1.3
        )

        insight = Text(
            "WEIGHTS RESPECT THE FLOOR",
            font_size=33,
            color=GREEN_C
        ).move_to(UP * 0.5)

        self.play(
            FadeOut(weights),
            FadeIn(insight, scale=1.1)
        )
        self.wait(0.5)

        # ====================================================
        # 5. DÉPOUBELLER!
        # ====================================================

        self.clear_scene()

        trash = make_bin().move_to(DOWN * 1.25)
        self.play(FadeIn(trash, shift=UP * 0.3))

        # The most important scientific operation.
        magic = Text(
            "DÉPOUBELLER!",
            font_size=72,
            color=GOLD,
            weight=BOLD
        ).move_to(UP * 1.65)

        self.play(
            GrowFromCenter(magic),
            Flash(magic, color=GOLD),
            run_time=0.9
        )

        paper = make_paper().scale(0.45)
        paper.move_to(trash.get_center())

        self.add(paper)

        self.play(
            paper.animate
                .move_to(UP * 0.15)
                .scale(1.5)
                .rotate(-TAU),
            FadeOut(trash),
            run_time=1.3
        )

        weighted = Text(
            "PRAG + WEIGHTS",
            font_size=40,
            color=GREEN_C
        ).move_to(DOWN * 1.8)

        self.play(
            FadeIn(weighted, shift=UP * 0.3)
        )
        self.wait(0.4)

        # ====================================================
        # 6. THE BEAUTIFUL LOSS GRAPH
        # ====================================================

        self.clear_scene()

        axes = Axes(
            x_range=[0, 8, 2],
            y_range=[0, 4.5, 1],
            x_length=8,
            y_length=4.5,
            axis_config={
                "include_numbers": False,
                "color": GREY_B
            },
            tips=False
        ).move_to(DOWN * 0.25)

        x_label = Text(
            "Training Steps", font_size=24
        ).next_to(axes.x_axis, DOWN, buff=0.25)

        y_label = Text(
            "Loss", font_size=24
        ).next_to(axes.y_axis, LEFT, buff=0.2)

        graph = axes.plot(
            lambda x: 0.65 + 3.2 * np.exp(-1.15 * x),
            x_range=[0, 8],
            color=GREEN_C,
            stroke_width=6
        )

        self.play(
            Create(axes),
            FadeIn(x_label),
            FadeIn(y_label)
        )

        self.play(
            Create(graph),
            run_time=2.3,
            rate_func=linear
        )

        pretty = Text(
            "Everyone wondered why the\nloss graph was so pretty",
            font_size=32,
            color=GOLD
        ).to_edge(UP, buff=0.3)

        self.play(Write(pretty))
        self.wait(0.7)

        # Emphasize the plateau.
        plateau_line = Line(
            axes.c2p(5.2, 0.65),
            axes.c2p(8, 0.65),
            color=GOLD,
            stroke_width=8
        )

        self.play(
            Create(plateau_line),
            run_time=0.7
        )

        plateau_text = Text(
            "PLATEAU",
            font_size=52,
            color=GOLD
        ).move_to(UP * 1.6)

        self.play(
            FadeOut(pretty),
            FadeIn(plateau_text),
        )
        self.wait(0.3)

        # ====================================================
        # 7. APPLE-STYLE PRODUCT PIVOT
        # ====================================================

        self.play(
            FadeOut(axes),
            FadeOut(graph),
            FadeOut(plateau_line),
            FadeOut(x_label),
            FadeOut(y_label),
            plateau_text.animate.move_to(ORIGIN)
        )

        # Plateau -> iPlateau
        product_name = Text(
            "iPlateau",
            font_size=76,
            color=WHITE
        ).move_to(ORIGIN)

        self.play(
            Transform(
                plateau_text,
                product_name
            ),
            run_time=1.2
        )

        slogan = Text(
            "Think Flat.",
            font_size=29,
            color=GREY_B
        ).move_to(DOWN * 1.0)

        price = Text(
            "Starting at $999",
            font_size=25,
            color=GREY_A
        ).move_to(DOWN * 1.7)

        self.play(
            FadeIn(slogan, shift=UP * 0.2),
            FadeIn(price, shift=UP * 0.2)
        )
        self.wait(0.6)

        # ====================================================
        # 8. THE REVIEWS
        # ====================================================

        self.clear_scene()

        review_title = Text(
            "iPlateau Reviews",
            font_size=43
        ).to_edge(UP, buff=0.8)

        stars = Text(
            "★☆☆☆☆",
            font_size=70,
            color=RED_C
        ).move_to(UP * 0.5)

        review = Text(
            '"I don\'t see anything good about it\n because it\'s literally the worst."',
            font_size=42,
            color=RED_C
        ).move_to(DOWN * 0.75)

        self.play(Write(review_title))
        self.play(FadeIn(stars))
        self.play(Write(review))
        self.wait(0.7)

        # ====================================================
        # 9. LIVE BURNING
        # ====================================================

        self.clear_scene()

        device = RoundedRectangle(
            width=3.1, height=0.45,
            corner_radius=0.12,
            fill_color=GREY_C,
            fill_opacity=1,
            stroke_color=WHITE
        ).move_to(DOWN * 0.6)

        self.play(FadeIn(device))

        flames = VGroup(*[
            Text("🔥", font_size=52)
            for _ in range(3)
        ]).arrange(RIGHT, buff=0.25)
        flames.next_to(device, UP, buff=0.05)

        self.play(FadeIn(flames, shift=UP * 0.3))

        gratis = Text(
            "Gratis Cooking",
            font_size=44
        ).move_to(UP * 2)

        self.play(Write(gratis))

        strike = Line(
            gratis.get_left(),
            gratis.get_right(),
            color=RED,
            stroke_width=7
        )

        self.play(Create(strike))

        self.play(
            FadeOut(strike),
            FadeOut(gratis),
            FadeOut(device),
            FadeOut(flames)
        )

        premium = Text(
            "LIVE BURNING™",
            font_size=63,
            color=ORANGE
        ).move_to(UP * 0.5)

        subscription = Text(
            "$29.99 / month",
            font_size=38,
            color=WHITE
        ).move_to(DOWN * 0.7)

        self.play(
            GrowFromCenter(premium),
            run_time=0.9
        )
        self.play(FadeIn(subscription))
        self.wait(0.7)

        # ====================================================
        # 10. THE FINAL SCIENTIFIC RESULT
        # ====================================================

        self.clear_scene()

        stages = [
            "PRAG",
            "iPlateau",
            "Live Burning",
            "Recurring Revenue"
        ]

        flow = VGroup()

        for i, stage in enumerate(stages):
            color = GOLD if i == 3 else WHITE
            flow.add(Text(stage, font_size=35, color=color))

            if i < len(stages) - 1:
                flow.add(
                    Text("↓", font_size=30, color=GREY_B)
                )

        flow.arrange(DOWN, buff=0.23)
        flow.move_to(ORIGIN)

        self.play(
            LaggedStart(
                *[FadeIn(obj, shift=UP * 0.15) for obj in flow],
                lag_ratio=0.22
            ),
            run_time=2
        )
        self.wait(0.7)

        self.play(FadeOut(flow))

        ending = Text(
            "Revenue-Augmented Generation",
            font_size=42,
            color=GOLD
        ).move_to(ORIGIN)

        self.play(Write(ending), run_time=1.4)

        bonito = make_bonito().scale(0.8)
        bonito.next_to(ending, DOWN, buff=0.7)

        self.play(FadeIn(bonito, shift=RIGHT * 0.4))
        self.wait(2)

        self.play(
            FadeOut(ending),
            FadeOut(bonito)
        )

