"""Boxed token rows shared by the scenes."""

from manim import RIGHT, UP, RoundedRectangle, Text, VGroup

from prag_video.theme import FONT, LABEL_SIZE, SURFACE, TEXT

TOKEN_HEIGHT = 0.48
TOKEN_FONT_SIZE = LABEL_SIZE * 0.85
TOKEN_PADDING = 0.075
TOKEN_GAP = 0.055


class TokenRow(VGroup):
    """A row of independently addressable, boxed representative tokens."""

    def __init__(self, labels, color):
        tokens = []
        for label in labels:
            # A temporary capital provides the same font baseline for every
            # word, including lowercase letters, punctuation, and descenders.
            text = Text("H" + label, font=FONT, font_size=TOKEN_FONT_SIZE,
                        color=TEXT, disable_ligatures=True)
            reference = text[0]
            reference_y = reference.get_center()[1]
            text.remove(reference)
            text.shift(UP * -reference_y).set_x(0)
            text.text = label
            box = RoundedRectangle(width=text.width + 2 * TOKEN_PADDING,
                                   height=TOKEN_HEIGHT, corner_radius=0.045,
                                   color=color, fill_color=SURFACE,
                                   fill_opacity=1, stroke_width=1.25)
            tokens.append(VGroup(box, text))
        super().__init__(*tokens)
        self.arrange(RIGHT, buff=TOKEN_GAP)
