"""From retrieval at inference time to a document-specific adapter."""

from manim import (
    DOWN, LEFT, RIGHT, UP, AnimationGroup, Create, FadeIn, FadeOut, LaggedStart,
    Line, ShowPassingFlash, Succession, Text, Transform,
    VGroup, linear, smooth, squish_rate_func,
)
from manim_voiceover import VoiceoverScene

from prag_video.components import (
    TOKEN_FONT_SIZE, AdapterPiece, AttentionAnimator, DocumentBlock, LLMBlock, NarratedScene,
    TokenRow,
)
from prag_video.theme import (
    BACKGROUND, BASELINE, DOCUMENT, FONT, FRAME_WIDTH, SUBTITLE_SIZE, TEXT, TEXT_MUTED, VIOLET,
)
from prag_video.voiceover import scene_one_speech_service, safe_run_time
from prag_video.prerecorded import PrerecordedSpeechService


NARRATION = (
    "We've all done it a thousand times. Attach a document. Ask a question. To answer it, in a",
    "RAG system, the Large Language Model reads the whole document alongside the question.",
    "Each token it generates attends to the whole document.",
    "Make the document bigger, and",
    "that cost grows with it.",
    "But what if the document stopped being re-read,",
    "and became part of the model instead?",
)
RECORDED_SCRIPT = " ".join(
    f"<bookmark mark='beat_{index}'/>{line}" for index, line in enumerate(NARRATION)
) + f"<bookmark mark='beat_{len(NARRATION)}'/>"

# Layout and visual tuning for the first preview. Shared framing (FRAME_WIDTH,
# BASELINE) lives in the theme; token and block geometry live with the components.
MODEL_X = 2.5
CONTEXT_GAP = 0.3
FRAME_MARGIN = 0.65
DOCUMENT_TOKENS = ("Ice", "is", "a", "cold", "…")
EXPANDED_DOCUMENT_TOKENS = ("Ice", "is", "a", "cold", "solid", "that", "melts", "…")
QUESTION_TOKENS = ("Is", "ice", "cold", "?")
OUTPUT_TOKENS = ("Yes,", "it", "is", "…")
MIN_GENERATION_STEP = 1.0
ANSWER_CLEAR_TIME = 0.5
GROWTH_REFLOW_TIME = 0.6
PRE_GROWTH_PAUSE = 0.2
QUESTION_COLOR = TEXT_MUTED
OUTPUT_COLOR = VIOLET


class RAGIntroduction(NarratedScene, VoiceoverScene):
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
        self.animate_document_insertion()
        self.animate_token_generation()
        self.animate_document_growth()
        self.animate_parametric_transition()

    def setup_scene(self):
        self.camera.background_color = BACKGROUND
        self.set_speech_service(scene_one_speech_service())
        self.model = LLMBlock(MODEL_X, BASELINE)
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
            self.play(FadeIn(document_box, shift=DOWN * 0.12), run_time=tracker.duration * 0.2)
            self.play(document_box.animate.move_to(joined_doc), run_time=tracker.duration * 0.3)
            self.play(Transform(document_box, self.document),
                      Transform(question_box, self.question),
                      FadeIn(self.document_caption), FadeIn(self.question_caption),
                      run_time=tracker.duration * 0.38)
        self.remove(document_box, question_box)
        self.add(self.document, self.question)

    def generate(self, duration, outputs):
        context = list(self.document) + list(self.question)
        # Give each prediction a readable beat even for a short spoken clause.
        minimum = 0 if hasattr(self, "_recorded_tracker") else MIN_GENERATION_STEP
        step = safe_run_time(max(duration / len(outputs), minimum), "Token generation")
        for token in outputs:
            arcs = AttentionAnimator.arcs(context, token)
            flows = []
            for arc in arcs:
                # Consistent staggering reads as a single gathering of context.
                pulse_start = 0.08
                pulse_end = 0.9
                flows.append(AnimationGroup(
                    Succession(Create(arc, run_time=0.65), FadeOut(arc, run_time=0.35)),
                    ShowPassingFlash(arc.copy().set_stroke(width=1.8, opacity=0.8),
                                     time_width=0.16, run_time=1,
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
        with self.narration(text="Each token it generates attends to the whole document.") as tracker:
            self.generate(tracker.duration, self.outputs)

    def animate_document_growth(self):
        expanded = self.expanded_document
        self.play(FadeOut(self.outputs), FadeOut(self.answer_caption),
                  run_time=ANSWER_CLEAR_TIME)
        self.play(self.document.animate.shift(self.growth_shift),
                  self.question.animate.shift(self.growth_shift),
                  self.model.animate.shift(self.growth_shift),
                  self.document_caption.animate.shift(self.growth_shift),
                  self.question_caption.animate.shift(self.growth_shift),
                  run_time=GROWTH_REFLOW_TIME)
        self.outputs.shift(self.growth_shift)
        self.answer_caption.shift(self.growth_shift)
        self.wait(PRE_GROWTH_PAUSE)
        with self.narration(text="As the document grows,") as tracker:
            self.play(
                Transform(self.document, expanded, rate_func=smooth),
                Transform(self.document_caption,
                          self.context_caption(expanded, "Document", DOCUMENT),
                          rate_func=smooth),
                run_time=tracker.duration,
            )
        self.remove(self.document)
        self.document = expanded
        self.add(self.document)
        with self.narration(text="that cost grows with it.") as tracker:
            self.generate(tracker.duration, self.outputs)

    def animate_parametric_transition(self):
        adapter = AdapterPiece().move_to(self.document)
        # Clause-level segments align the beats with offline speech.
        with self.narration(text="But what if the document stopped being re-read,") as tracker:
            self.play(FadeOut(self.outputs), FadeOut(self.answer_caption),
                      FadeOut(self.rag_title), FadeOut(self.document_caption),
                      Transform(self.document, adapter, rate_func=smooth),
                      run_time=tracker.duration)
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
            self.play(self.document.animate.move_to(plugged),
                      self.question.animate.move_to(question_target),
                      Transform(self.question_caption,
                                self.context_caption(question_target, "Question", QUESTION_COLOR)),
                      Transform(self.model[0], model_outline),
                      self.model[1].animate.shift(final_shift),
                      run_time=tracker.duration * 0.8)
            self.outputs.move_to(final_outputs)
            self.answer_caption.move_to(self.context_caption(self.outputs, "Answer", OUTPUT_COLOR))
            self.play(FadeIn(self.outputs), FadeIn(self.answer_caption),
                      run_time=tracker.duration * 0.2)


# Preserve the project's existing render and concatenation entry point.
class SceneOne(RAGIntroduction):
    pass
