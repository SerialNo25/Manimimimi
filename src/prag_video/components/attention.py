"""Attention arcs from context tokens to a predicted token."""

from manim import RIGHT, UP, CubicBezier, VGroup

from prag_video.components.tokens import TOKEN_HEIGHT
from prag_video.theme import GOLD


class AttentionAnimator:
    """Illustrative weighted links from available tokens to a prediction."""

    @staticmethod
    def arcs(context, target):
        arcs = VGroup()
        end = target.get_top() + UP * 0.05
        longest_span = max(abs(end[0] - token.get_top()[0]) for token in context)
        # A nested fan clears the model's upper edge while leaving title space.
        max_rise = 2.2 * TOKEN_HEIGHT
        for token in context:
            start = token.get_top() + UP * 0.05
            height = max_rise / 0.75 * abs(end[0] - start[0]) / longest_span
            inset = 0.6 * height * RIGHT
            arc = CubicBezier(start, start + inset + UP * height,
                              end - inset + UP * height, end)
            # Carry source colors through the links; gold marks the key fact.
            color = GOLD if token[1].text == "cold" else token[0].get_stroke_color()
            important = token[1].text == "cold"
            arc.set_stroke(color, width=1.6 if important else 1.1,
                           opacity=0.65 if important else 0.38)
            arcs.add(arc)
        return arcs
