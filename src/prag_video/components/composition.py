"""The docked-adapter answer composition: Scene Two's closing frame, Scene Three's opening."""

from types import SimpleNamespace

from manim import (
    DOWN, LEFT, RIGHT, UP, Arrow, DashedVMobject, Line, RoundedRectangle, Square,
    Text, VGroup,
)

from prag_video.components.blocks import AdapterPiece, LLMBlock
from prag_video.components.tokens import TOKEN_FONT_SIZE, TokenRow
from prag_video.theme import (
    DOCUMENT, FONT, FRAME_WIDTH, PARAMETERS, SURFACE, TEXT_MUTED, VIOLET,
)

SMALL_FONT = TOKEN_FONT_SIZE * 0.85
MODEL_Y = 0.0
# Where the adapter is trained (left half) before it docks.
ADAPTER_START = (-FRAME_WIDTH / 4, MODEL_Y)
# Shifts the model so the docked adapter-plus-model pair is centred.
DOCKED_SHIFT = 0.55
CELL_SIZE = 0.14
CELL_GAP = 0.04
# Scene Two's unweighted training result, one value per cell of the 3x3 grid.
UNWEIGHTED_SHADES = (0.8, 0.45, 0.65, 0.3, 0.9, 0.55, 0.7, 0.4, 0.6)
QUESTION_TOKENS = ("Is", "ice", "cold", "?")
ANSWER_TOKENS = ("Yes,", "it", "is", "…")
QUESTION_COLOR = TEXT_MUTED
ANSWER_COLOR = VIOLET
QUESTION_INPUT_GAP = 0.75
CONTEXT_SIZE = (2.6, 0.6)
CONTEXT_Y = -1.45


def label(text, size=TOKEN_FONT_SIZE, color=TEXT_MUTED):
    return Text(text, font=FONT, font_size=size, color=color)


def caption(mobject, text, color):
    """Scene One's quiet grouping mark: a thin rule with a muted label below."""
    rule = Line(LEFT * mobject.width / 2, RIGHT * mobject.width / 2,
                color=color, stroke_width=1, stroke_opacity=0.45)
    rule.next_to(mobject, DOWN, buff=0.18)
    return VGroup(rule, label(text).next_to(rule, DOWN, buff=0.12))


def gridded_adapter(center):
    """The adapter piece with its label raised over an empty 3x3 parameter grid."""
    adapter = AdapterPiece().move_to([*center[:2], 0])
    adapter[1].shift(UP * 0.28)
    cells = VGroup(*(Square(CELL_SIZE, stroke_color=PARAMETERS, stroke_width=0.75,
                            stroke_opacity=0.5, fill_color=SURFACE, fill_opacity=1)
                     for _ in UNWEIGHTED_SHADES))
    cells.arrange_in_grid(3, 3, buff=CELL_GAP).move_to(adapter.get_center() + [-0.1, -0.22, 0])
    return adapter, cells


def shaded(cells, shades, color=PARAMETERS):
    """Copies of the grid's cells filled to the given trained strengths."""
    return [cell.copy().set_fill(color, opacity=shade) for cell, shade in zip(cells, shades)]


def answer_layout(model_x=DOCKED_SHIFT, model_y=MODEL_Y):
    """Every piece of the docked answer composition, at its final position."""
    model = LLMBlock(model_x, model_y)
    plugged = [model.get_x() - 1.2, model_y, 0]
    docked_adapter = AdapterPiece().move_to(plugged)
    question = TokenRow(QUESTION_TOKENS, QUESTION_COLOR).next_to(
        docked_adapter, LEFT, buff=QUESTION_INPUT_GAP
    ).set_y(model_y)
    question_caption = caption(question, "Question", QUESTION_COLOR)
    arrow = Arrow(question.get_right() + RIGHT * 0.08,
                  docked_adapter.get_left() + LEFT * 0.08,
                  buff=0, stroke_width=1.5, tip_length=0.14, color=TEXT_MUTED,
                  max_stroke_width_to_length_ratio=10)
    answer = TokenRow(ANSWER_TOKENS, ANSWER_COLOR).next_to(model, RIGHT, buff=0.35)
    answer_caption = caption(answer, "Answer", ANSWER_COLOR)
    context = DashedVMobject(
        RoundedRectangle(width=CONTEXT_SIZE[0], height=CONTEXT_SIZE[1], corner_radius=0.08),
        num_dashes=44).set_stroke(DOCUMENT, width=1, opacity=0.4)
    context.move_to([model.get_x(), CONTEXT_Y, 0])
    context_label = label("Context window, empty", SMALL_FONT).next_to(context, DOWN, buff=0.14)
    return SimpleNamespace(
        model=model, socket=model.socket_outline(), plugged=plugged,
        question=question, question_caption=question_caption,
        arrow=arrow, answer=answer, answer_caption=answer_caption, context=context,
        context_label=context_label,
    )


def closing_composition():
    """Scene Two's final frame as one static group: docked adapter, question, answer."""
    adapter, cells = gridded_adapter(ADAPTER_START)
    layout = answer_layout()
    for cell, target in zip(cells, shaded(cells, UNWEIGHTED_SHADES)):
        cell.become(target)
    pair = VGroup(adapter, cells)
    pair.shift(layout.plugged - adapter.get_center())
    layout.model[0].become(layout.socket)
    # The adapter is drawn over the model, as Scene Two's last animations leave it.
    return VGroup(layout.model, pair, layout.context,
                  layout.context_label, layout.question, layout.question_caption,
                  layout.arrow, layout.answer, layout.answer_caption), layout, adapter, cells
