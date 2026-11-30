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
from prag_video.components.titles import concept_caption, concept_title


NARRATION = (
    "We've all done it a thousand times. Attach a document. Ask a question.",
    "To answer it, in a",
    "RAG system, the Large Language Model reads the whole document alongside the question.",
    "Each token it generates attends to the entire document. ",
    "Make the document bigger, ",
    "and that cost grows with it.",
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
ATTENTION_OPACITY_SCALE = 0.7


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
        # Leave this opening clear for the external screen recording.
        with self.narration(text=NARRATION[0]) as tracker:
            self.wait(tracker.duration)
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
        self.rag_title = concept_title("RAG", self.camera, TEXT)
        self.rag_expansion = concept_caption("Retrieval Augmented Generation", self.camera)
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
            self.play(FadeIn(self.rag_title), FadeIn(self.rag_expansion),
                      run_time=tracker.duration * 0.12)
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
            for arc in arcs:
                arc.set_stroke(opacity=arc.get_stroke_opacity() * ATTENTION_OPACITY_SCALE)
            flows = []
            for arc in arcs:
                # Consistent staggering reads as a single gathering of context.
                pulse_start = 0.08
                pulse_end = 0.9
                flows.append(AnimationGroup(
                    Succession(Create(arc, run_time=step * 0.65),
                               FadeOut(arc, run_time=step * 0.35)),
                    ShowPassingFlash(arc.copy().set_stroke(
                                         width=1.8, opacity=0.8 * ATTENTION_OPACITY_SCALE),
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
                      FadeOut(self.rag_title), FadeOut(self.rag_expansion),
                      FadeOut(self.document_caption),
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
