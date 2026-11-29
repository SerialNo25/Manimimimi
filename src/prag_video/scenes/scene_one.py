"""From retrieval at inference time to a document-specific adapter."""

import numpy as np
from contextlib import contextmanager
from types import SimpleNamespace

from manim import (
    DOWN, LEFT, RIGHT, UP, AnimationGroup, Create, CubicBezier, FadeIn, FadeOut, LaggedStart,
    Line, Polygon, RoundedRectangle, ShowPassingFlash, Succession, Text, Transform,
    VGroup, VMobject, config, linear, logger, smooth, squish_rate_func,
)
from manim_voiceover import VoiceoverScene

from prag_video.theme import (
    BACKGROUND, DOCUMENT, FONT, GOLD, LABEL_SIZE, SUBTITLE_SIZE, SURFACE, TEAL, TEXT,
    PARAMETERS, TEXT_MUTED, VIOLET,
)
from prag_video.voiceover import scene_one_speech_service, safe_run_time
from prag_video.prerecorded import PrerecordedSpeechService


NARRATION = (
    "We've all done it a thousand times. Attach a document. Ask a question.",
    "To answer it, in a",
    "RAG system, the Large Language Model reads the whole document alongside the question.",
    "Each token it generates attends to the whole document. ",
    "Make the document bigger, ",
    "and that cost grows with it.",
    "But what if the document stopped being re-read,",
    "and became part of the model instead?",
)
RECORDED_SCRIPT = " ".join(
    f"<bookmark mark='beat_{index}'/>{line}" for index, line in enumerate(NARRATION)
) + f"<bookmark mark='beat_{len(NARRATION)}'/>"

# Layout and visual tuning for the first preview.
FRAME_WIDTH = 10.5
BASELINE = -0.35
MODEL_X = 2.5
MODEL_HEIGHT = 1.4
MODEL_CORNER_RADIUS = 0.16
MODEL_COLOR = TEAL
TOKEN_HEIGHT = 0.48
TOKEN_FONT_SIZE = LABEL_SIZE * 0.85
TOKEN_PADDING = 0.075
TOKEN_GAP = 0.055
CONTEXT_GAP = 0.3
FRAME_MARGIN = 0.65
DOCUMENT_TOKENS = ("Ice", "is", "a", "cold", "…")
EXPANDED_DOCUMENT_TOKENS = ("Ice", "is", "a", "cold", "solid", "that", "melts", "…")
QUESTION_TOKENS = ("Is", "ice", "cold", "?")
OUTPUT_TOKENS = ("Yes,", "it", "is", "…")
# Fractions of the generation beat; clearing and shifting use the remainder.
GENERATION_FRACTION = 0.65
POST_GENERATION_PAUSE_FRACTION = 0.10
POST_REFLOW_PAUSE_FRACTION = 0.10
POST_GROWTH_PAUSE_FRACTION = 0.30
POST_SECOND_GENERATION_PAUSE_FRACTION = 0.20
# Each adapter beat uses its remaining fraction for animation.
ADAPTER_MORPH_PRE_PAUSE_FRACTION = 0.2
ADAPTER_MORPH_POST_PAUSE_FRACTION = 0.2
ADAPTER_DOCK_PRE_PAUSE_FRACTION = 0.01
ADAPTER_DOCK_POST_PAUSE_FRACTION = 0.6
# Share that transition between clearing the answer and shifting the pipeline.
ANSWER_CLEAR_FRACTION = 0.4
QUESTION_COLOR = TEXT_MUTED
OUTPUT_COLOR = VIOLET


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

    def __init__(self):
        x, y = MODEL_X, BASELINE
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


class RAGIntroduction(VoiceoverScene):
    def construct(self):
        self.setup_scene()
        self._narration_index = 0
        if isinstance(self.speech_service, PrerecordedSpeechService):
            # One audio block keeps the complete recording continuous, even
            # across fixed-duration animations between the visual sections.
            with self.voiceover(text=RECORDED_SCRIPT) as tracker:
                self._recorded_tracker = tracker
                self.animate_sections()
        else:
            self.animate_sections()

    def animate_sections(self):
        # Leave this opening clear for the external screen recording.
        with self.narration(text=NARRATION[0]) as tracker:
            self.wait(tracker.duration)
        self.animate_document_insertion()
        self.animate_token_generation()
        self.animate_document_growth()
        self.animate_parametric_transition()

    @contextmanager
    def narration(self, text):
        """Keep synthetic clauses; budget recorded beats from the shared track."""
        tracker = getattr(self, "_recorded_tracker", None)
        if tracker is None:
            with self.voiceover(text=text) as synthetic:
                yield synthetic
            return
        index = self._narration_index
        self._narration_index += 1
        self.wait_until_bookmark(f"beat_{index}")
        end = tracker.bookmark_times[f"beat_{index + 1}"]
        duration = safe_run_time(end - self.renderer.time, f"Narration beat {index}")
        yield SimpleNamespace(
            duration=duration,
            time_until_bookmark=tracker.time_until_bookmark,
            get_remaining_duration=tracker.get_remaining_duration,
            bookmark_times=tracker.bookmark_times,
        )
        if self.renderer.time - end > 1 / config.frame_rate:
            logger.warning("Narration beat %d missed its end bookmark by %.3fs",
                           index, self.renderer.time - end)
        self.safe_wait(end - self.renderer.time)

    def setup_scene(self):
        self.camera.background_color = BACKGROUND
        self.set_speech_service(scene_one_speech_service())
        self.model = LLMBlock()
        self.document = TokenRow(DOCUMENT_TOKENS, DOCUMENT)
        self.question = TokenRow(QUESTION_TOKENS, QUESTION_COLOR)
        self.input_tokens = VGroup(self.document, self.question).arrange(RIGHT, buff=CONTEXT_GAP)
        self.input_tokens.next_to(self.model, LEFT, buff=0.3).set_y(BASELINE)
        self.outputs = TokenRow(OUTPUT_TOKENS, OUTPUT_COLOR)
        self.outputs.next_to(self.model, RIGHT, buff=0.35).set_y(BASELINE)
        self.expanded_document = TokenRow(EXPANDED_DOCUMENT_TOKENS, DOCUMENT)
        self.expanded_document.next_to(self.question, LEFT, buff=CONTEXT_GAP).set_y(BASELINE)
        initial_bounds = VGroup(self.input_tokens, self.model, self.outputs)
        initial_center = initial_bounds.get_center()[0]
        # Keep the camera fixed; center each context size by moving the pipeline.
        bounds = VGroup(self.expanded_document, self.input_tokens, self.model, self.outputs)
        expanded_width = bounds.width
        self.growth_shift = RIGHT * (initial_center - bounds.get_center()[0])
        self.expanded_document.shift(self.growth_shift)
        self.camera.frame_width = max(FRAME_WIDTH, expanded_width + 2 * FRAME_MARGIN)
        self.camera.frame_height = self.camera.frame_width * 9 / 16
        self.camera.frame_center = [initial_center, 0, 0]
        self.rag_title = Text("RAG", font=FONT, font_size=SUBTITLE_SIZE, color=TEXT)
        self.rag_title.move_to([initial_center, self.camera.frame_height / 2 - 0.85, 0])
        self.document_caption = self.context_caption(self.document, "Document", DOCUMENT)
        self.question_caption = self.context_caption(self.question, "Question", QUESTION_COLOR)
        self.answer_caption = self.context_caption(self.outputs, "Answer", OUTPUT_COLOR)

    @staticmethod
    def context_caption(row, label, color):
        """Quiet grouping marks keep token roles readable after unboxing."""
        rule = Line(LEFT * row.width / 2, RIGHT * row.width / 2,
                    color=color, stroke_width=1, stroke_opacity=0.45)
        rule.next_to(row, DOWN, buff=0.18)
        text = Text(label, font=FONT, font_size=TOKEN_FONT_SIZE,
                    color=TEXT_MUTED).next_to(rule, DOWN, buff=0.12)
        return VGroup(rule, text)

    def animate_document_insertion(self):
        question_box = DocumentBlock(self.question.width, "Question", QUESTION_COLOR)
        question_box.move_to(self.question)
        document_box = DocumentBlock(self.document.width).move_to(self.document).shift(UP * 1.55)
        joined_doc = document_box.copy().move_to(self.document)
        with self.narration(text="To answer it, in a") as tracker:
            self.play(FadeIn(question_box, shift=RIGHT * 0.1),
                      FadeIn(self.model), run_time=tracker.duration)
        # A speech boundary puts the title on "RAG" with the offline service.
        with self.narration(text="RAG system, the Large Language Model reads the whole document alongside the question.") as tracker:
            self.play(FadeIn(self.rag_title), run_time=tracker.duration * 0.12)
            self.play(FadeIn(document_box), run_time=tracker.duration * 0.2)
            self.play(document_box.animate.move_to(joined_doc), run_time=tracker.duration * 0.3)
            temp_time = 0.38
            temp_wait = 0.12
            self.wait(duration=tracker.duration * temp_wait)
            self.play(Transform(document_box, self.document),
                      Transform(question_box, self.question),
                      FadeIn(self.document_caption), FadeIn(self.question_caption),
                      run_time=tracker.duration * (temp_time-temp_wait))
        self.remove(document_box, question_box)
        self.add(self.document, self.question)

    def generate(self, duration, outputs):
        context = list(self.document) + list(self.question)
        step = safe_run_time(duration / len(outputs), "Token generation")
        for token in outputs:
            arcs = AttentionAnimator.arcs(context, token)
            flows = []
            for arc in arcs:
                # Consistent staggering reads as a single gathering of context.
                pulse_start = 0.08
                pulse_end = 0.9
                flows.append(AnimationGroup(
                    Succession(Create(arc, run_time=step * 0.65),
                               FadeOut(arc, run_time=step * 0.35)),
                    ShowPassingFlash(arc.copy().set_stroke(width=1.8, opacity=0.8),
                                     time_width=0.16, run_time=step,
                                     rate_func=squish_rate_func(linear, pulse_start, pulse_end)),
                ))
            animations = [
                LaggedStart(*flows, lag_ratio=0.035),
                FadeIn(token, shift=RIGHT * 0.06,
                       rate_func=squish_rate_func(smooth, 0.55, 0.9)),
            ]
            if token is outputs[0]:
                animations.append(FadeIn(self.answer_caption))
            self.play(*animations, run_time=step)
            context.append(token)

    def animate_token_generation(self):
        with self.narration(text=NARRATION[3].strip()) as tracker:
            self.generate(tracker.duration * GENERATION_FRACTION, self.outputs)
            self.wait(tracker.duration * POST_GENERATION_PAUSE_FRACTION)
            self.reflow_for_document_growth(
                tracker.duration * (1 - GENERATION_FRACTION
                                    - POST_GENERATION_PAUSE_FRACTION
                                    - POST_REFLOW_PAUSE_FRACTION)
            )
            self.wait(tracker.duration * POST_REFLOW_PAUSE_FRACTION)

    def reflow_for_document_growth(self, duration):
        """Clear the old answer and shift the pipeline during the pause."""
        self.play(FadeOut(self.outputs), FadeOut(self.answer_caption),
                  run_time=safe_run_time(duration * ANSWER_CLEAR_FRACTION, "Answer fade"))
        self.play(self.document.animate.shift(self.growth_shift),
                  self.question.animate.shift(self.growth_shift),
                  self.model.animate.shift(self.growth_shift),
                  self.document_caption.animate.shift(self.growth_shift),
                  self.question_caption.animate.shift(self.growth_shift),
                  run_time=safe_run_time(duration * (1 - ANSWER_CLEAR_FRACTION), "Pipeline reflow"))
        self.outputs.shift(self.growth_shift)
        self.answer_caption.shift(self.growth_shift)

    def animate_document_growth(self):
        expanded = self.expanded_document
        with self.narration(text=NARRATION[4]) as tracker:
            self.play(
                Transform(self.document, expanded, rate_func=smooth),
                Transform(self.document_caption,
                          self.context_caption(expanded, "Document", DOCUMENT),
                          rate_func=smooth),
                run_time=tracker.duration * (1 - POST_GROWTH_PAUSE_FRACTION),
            )
            self.remove(self.document)
            self.document = expanded
            self.add(self.document)
            self.wait(tracker.duration * POST_GROWTH_PAUSE_FRACTION)
        with self.narration(text=NARRATION[5]) as tracker:
            self.generate(tracker.duration * (1 - POST_SECOND_GENERATION_PAUSE_FRACTION),
                          self.outputs)
            self.wait(tracker.duration * POST_SECOND_GENERATION_PAUSE_FRACTION)

    def animate_parametric_transition(self):
        adapter = AdapterPiece().move_to(self.document)
        # Clause-level segments align the beats with offline speech.
        with self.narration(text="But what if the document stopped being re-read,") as tracker:
            self.wait(tracker.duration * ADAPTER_MORPH_PRE_PAUSE_FRACTION)
            self.play(FadeOut(self.outputs), FadeOut(self.answer_caption),
                      FadeOut(self.rag_title), FadeOut(self.document_caption),
                      Transform(self.document, adapter, rate_func=smooth),
                      run_time=tracker.duration * (1 - ADAPTER_MORPH_PRE_PAUSE_FRACTION
                                                   - ADAPTER_MORPH_POST_PAUSE_FRACTION))
            self.wait(tracker.duration * ADAPTER_MORPH_POST_PAUSE_FRACTION)
        self.remove(self.document)
        self.document = adapter
        self.add(self.document)
        plugged = adapter.copy().move_to([self.model.get_center()[0] - 1.2, BASELINE, 0])
        question_target = self.question.copy().next_to(plugged, LEFT, buff=0.4)
        # Rebalance the compact pipeline once the long document is gone.
        final_bounds = VGroup(question_target, plugged, self.model.copy(), self.outputs.copy())
        final_shift = RIGHT * (self.camera.frame_center[0] - final_bounds.get_center()[0])
        plugged.shift(final_shift)
        question_target.shift(final_shift)
        model_outline = self.model.socket_outline().shift(final_shift)
        final_outputs = self.outputs.copy().shift(final_shift)
        with self.narration(text="and became part of the model instead?") as tracker:
            self.wait(tracker.duration * ADAPTER_DOCK_PRE_PAUSE_FRACTION)
            animation_time = tracker.duration * (1 - ADAPTER_DOCK_PRE_PAUSE_FRACTION
                                                 - ADAPTER_DOCK_POST_PAUSE_FRACTION)
            self.play(self.document.animate.move_to(plugged),
                      self.question.animate.move_to(question_target),
                      Transform(self.question_caption,
                                self.context_caption(question_target, "Question", QUESTION_COLOR)),
                      Transform(self.model[0], model_outline),
                      self.model[1].animate.shift(final_shift),
                      run_time=animation_time * 0.8)
            self.outputs.move_to(final_outputs)
            self.answer_caption.move_to(self.context_caption(self.outputs, "Answer", OUTPUT_COLOR))
            self.play(FadeIn(self.outputs), FadeIn(self.answer_caption),
                      run_time=animation_time * 0.2)
            self.wait(tracker.duration * ADAPTER_DOCK_POST_PAUSE_FRACTION)


# Preserve the project's existing render and concatenation entry point.
class SceneOne(RAGIntroduction):
    pass
