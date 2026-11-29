"""Document, model and adapter blocks shared by the scenes."""

import numpy as np
from manim import LEFT, Polygon, RoundedRectangle, Text, VGroup, VMobject

from prag_video.components.tokens import TOKEN_FONT_SIZE, TOKEN_HEIGHT, TOKEN_PADDING
from prag_video.theme import (
    BASELINE, DOCUMENT, FONT, LABEL_SIZE, PARAMETERS, SUBTITLE_SIZE, SURFACE, TEAL, TEXT,
)

MODEL_HEIGHT = 1.4
MODEL_CORNER_RADIUS = 0.16
MODEL_COLOR = TEAL


class DocumentBlock(VGroup):
    def __init__(self, width=2.0, label="Document", color=DOCUMENT):
        box = RoundedRectangle(width=width, height=TOKEN_HEIGHT,
                               corner_radius=0.045, color=color,
                               fill_color=SURFACE, fill_opacity=1, stroke_width=1.5)
        text = Text(label, font=FONT, font_size=TOKEN_FONT_SIZE, color=TEXT)
        if text.width > width - 2 * TOKEN_PADDING:
            text.scale_to_fit_width(width - 2 * TOKEN_PADDING)
        super().__init__(box, text)


class LLMBlock(VGroup):
    """A plain model block that can open a socket during docking."""

    def __init__(self, x=0.0, y=BASELINE):
        outline = self.outline_at(x, y)
        label = Text("LLM", font=FONT, font_size=SUBTITLE_SIZE, color=TEXT).move_to([x, y, 0])
        super().__init__(outline, label)

    @staticmethod
    def outline_at(x, y, socket_depth=0):
        """Identical paths let the socket open without moving the corners."""
        left, right = x - 0.75, x + 0.75
        bottom, top = y - MODEL_HEIGHT / 2, y + MODEL_HEIGHT / 2
        radius = MODEL_CORNER_RADIUS
        handle = radius * 0.55228475
        shape = VMobject(color=MODEL_COLOR, fill_color=SURFACE,
                         fill_opacity=1, stroke_width=2)
        def point(px, py):
            return np.array([px, py, 0])

        shape.start_new_path(point(left + radius, bottom))
        shape.add_line_to(point(right - radius, bottom))
        shape.add_cubic_bezier_curve_to(
            point(right - radius + handle, bottom),
            point(right, bottom + radius - handle), point(right, bottom + radius))
        shape.add_line_to(point(right, top - radius))
        shape.add_cubic_bezier_curve_to(
            point(right, top - radius + handle),
            point(right - radius + handle, top), point(right - radius, top))
        shape.add_line_to(point(left + radius, top))
        shape.add_cubic_bezier_curve_to(
            point(left + radius - handle, top),
            point(left, top - radius + handle), point(left, top - radius))
        for vertex in (
            [left, y + 0.22, 0], [left + socket_depth, y + 0.22, 0],
            [left + socket_depth, y - 0.22, 0], [left, y - 0.22, 0],
            [left, bottom + radius, 0],
        ):
            shape.add_line_to(np.array(vertex))
        shape.add_cubic_bezier_curve_to(
            point(left, bottom + radius - handle),
            point(left + radius - handle, bottom), point(left + radius, bottom))
        shape.close_path()
        return shape

    def socket_outline(self):
        """Build the matching cutout at the model's current position."""
        x, y, _ = self.get_center()
        return self.outline_at(x, y, socket_depth=0.2)


class AdapterPiece(VGroup):
    """A labeled document adapter with one connector on its right edge."""

    def __init__(self):
        outline = Polygon(
            [-0.65, -0.55, 0], [0.45, -0.55, 0], [0.45, -0.22, 0],
            [0.65, -0.22, 0], [0.65, 0.22, 0], [0.45, 0.22, 0],
            [0.45, 0.55, 0], [-0.65, 0.55, 0],
            color=PARAMETERS, fill_color=SURFACE, fill_opacity=1, stroke_width=2,
        )
        label = Text("Doc.", font=FONT, font_size=LABEL_SIZE, color=TEXT)
        label.move_to(LEFT * 0.1)
        super().__init__(outline, label)
