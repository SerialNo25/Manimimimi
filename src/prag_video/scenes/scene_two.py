"""How PRAG turns idle project documents into a plug-in adapter."""

from contextlib import contextmanager
from types import SimpleNamespace

from manim import (
    DOWN, LEFT, RIGHT, AnimationGroup, FadeIn, FadeOut, GrowArrow, LaggedStart, Create,
    ReplacementTransform, RoundedRectangle, Transform, VGroup, Write, linear, smooth,
    squish_rate_func, there_and_back,
)
from manim_voiceover import VoiceoverScene

from prag_video.components import TOKEN_FONT_SIZE, DocumentBlock, LLMBlock, NarratedScene
from prag_video.components.composition import (
    ADAPTER_START, UNWEIGHTED_SHADES, answer_layout, gridded_adapter, label, shaded,
)
from prag_video.prerecorded import PrerecordedSpeechService
from prag_video.theme import (
    AUGMENTATION, BACKGROUND, BASELINE, DOCUMENT, ENCODING, FRAME_WIDTH, LABEL_SIZE,
    SUBTITLE_SIZE, SURFACE, TEXT, TRAINING_EXAMPLES,
)
from prag_video.voiceover import safe_run_time, speech_service
from prag_video.components.titles import concept_caption, concept_title


NARRATION = (
    "Project files sit there for weeks. While the folder is not used, the model learns the documents.",
    "PRAG learns documents in three steps.",
    "First",
    "we augment the original document by rewriting the text and generating question and answer pairs derived from it.",
    "From those we assemble a small training set,",
    "and train a low-rank adapter on it.",
    "Attach it to the model, and the knowledge becomes available to answer questions directly.",
)
# Per-beat fractions; animations use the time between the pauses.
BEAT_PRE_PAUSE_FRACTIONS = (0.05, 0.35, 0.0, 0.05, 0.05, 0.05, 0.05)
BEAT_POST_PAUSE_FRACTIONS = (0.10, 0.01, 0.0, 0.10, 0.10, 0.10, 0.10)
# Fraction of the active animation time to hold the three step labels.
STAGE_LABEL_HOLD_FRACTION = 0.30
RECORDED_SCRIPT = " ".join(
    f"<bookmark mark='beat_{index}'/>{line}" for index, line in enumerate(NARRATION)
) + f"<bookmark mark='beat_{len(NARRATION)}'/>"

# Beats 0-1: idle files, stage strip and the settled document.
PROJECT_FILES = ("Document A", "Document B", "Document C", "Document D")
FOCUS_FILE = "Document B"
FILE_WIDTH = 1.5
FILE_GRID_X = -1.0
DRIFT = 0.6
IDLE_MODEL_X = 2.9
DIM_STROKE = 0.45
DIM_TEXT = 0.55
STAGES = ("Augment", "Example Generation", "Encode")
STAGE_COLORS = (AUGMENTATION, TRAINING_EXAMPLES, ENCODING)
STAGE_Y = 1.3
STRIP_Y = 2.7

# Beats 2-3: titled boxes. The previous artefact sits in the left half, the new
# one in the right half; both share a top edge below the stage strip.
HALF_X = FRAME_WIDTH / 4
BOX_TOP = 2.2
BOX_PAD = 0.2
BOX_PAD_X = 0.15
TITLE_GAP = 0.18
COLUMN_GAP = 0.2
ROW_FONT = TOKEN_FONT_SIZE * 0.85
HEADER_FONT = TOKEN_FONT_SIZE * 0.75
ROW_HEIGHT = 0.42
ROW_GAP = 0.1
ITEM_PAD = 0.15
PAIR_PAD = 0.06
PAIR_GAP = 0.14
PASSAGE = "Ice is a cold solid that melts."
REWRITES = ("Ice is cold and solid.", "Ice is frozen water.", "Warm ice melts.",
            "Cold ice is solid.")
# Questions and answers on their own lines: two pairs over four rows.
QA_PAIRS = ("Q: Is ice cold?", "A: Yes, ice is cold.", "Q: Is ice a gas?",
            "A: No, ice is a solid.")
# Beat 3's training example: (column, row) of each block it moves, in stacking order.
EXAMPLE_BLOCKS = (("rewrites", 0), ("qa_pairs", 0), ("qa_pairs", 1))
COLUMNS = {"rewrites": REWRITES, "qa_pairs": QA_PAIRS}
TRAINING_EXAMPLE = tuple(COLUMNS[column][row] for column, row in EXAMPLE_BLOCKS)

# Beats 4-5: the adapter grid and the closing composition live in
# components/composition.py, shared with Scene Three's opening.


def cue(text, phrase):
    """Fraction of a narration line spoken before ``phrase`` begins."""
    return text.index(phrase) / len(text)


def stage_window(target, color):
    return RoundedRectangle(width=target.width + 0.3, height=target.height + 0.22,
                            corner_radius=0.08, stroke_color=color, stroke_width=1.25,
                            fill_opacity=0).move_to(target)


def item(text, width):
    """A boxed derived passage or Q&A pair, padded so writing never meets the edge."""
    box = RoundedRectangle(width=width, height=ROW_HEIGHT, corner_radius=0.045,
                           color=DOCUMENT, fill_color=SURFACE, fill_opacity=1,
                           stroke_width=1.25)
    return VGroup(box, label(text, ROW_FONT, TEXT).move_to(box))


def titled_box(title, width, height, x, top=BOX_TOP, color=DOCUMENT):
    """A thin document frame with its title centred at the top."""
    frame = RoundedRectangle(width=width, height=height, corner_radius=0.1,
                             stroke_color=color, stroke_width=1.25, fill_opacity=0)
    frame.move_to([x, top - height / 2, 0])
    heading = label(title, color=color)
    heading.move_to([x, top - BOX_PAD - heading.height / 2, 0])
    return VGroup(frame, heading)


def content_top(top=BOX_TOP):
    return top - BOX_PAD - label("Document").height - TITLE_GAP


def column_width():
    texts = [label(t, ROW_FONT).width for t in REWRITES + QA_PAIRS]
    headers = [label(t, HEADER_FONT).width for t in ("Passage rewrites",
                                                     "Question and answer pairs")]
    return max(max(texts) + 2 * ITEM_PAD, max(headers))


def pair_layout():
    """Row centres and size shared by the augmented and training boxes."""
    width = column_width()
    box_width = 2 * width + COLUMN_GAP + 2 * (BOX_PAD_X + PAIR_PAD)
    header_height = label("Passage rewrites", HEADER_FONT).height
    first_row = content_top() - header_height - 0.14 - ROW_HEIGHT / 2
    step = ROW_HEIGHT + 2 * PAIR_PAD + PAIR_GAP
    row_ys = [first_row - i * step for i in range(len(REWRITES))]
    box_height = BOX_TOP - (row_ys[-1] - ROW_HEIGHT / 2 - PAIR_PAD) + BOX_PAD
    return width, box_width, box_height, row_ys


class SceneTwo(NarratedScene, VoiceoverScene):
    def construct(self):
        self.setup_scene()
        self._narration_index = 0
        if isinstance(self.speech_service, PrerecordedSpeechService):
            with self.voiceover(text=RECORDED_SCRIPT) as tracker:
                self._recorded_tracker = tracker
                self.animate_sections()
        else:
            self.animate_sections()

    def animate_sections(self):
        self.animate_idle_files()
        self.animate_stages()
        self.animate_augmentation()
        self.animate_example_generation()
        self.animate_encoding()
        self.animate_attachment()

    def setup_scene(self):
        self.camera.background_color = BACKGROUND
        self.set_speech_service(speech_service("scene_two"))
        # Same framing as Scene One so the cut does not jump in scale.
        self.camera.frame_width = FRAME_WIDTH
        self.camera.frame_height = FRAME_WIDTH * 9 / 16
        self.camera.frame_center = [0, 0, 0]
        self.prag_title = concept_title("PRAG", self.camera, ENCODING)
        self.prag_expansion = concept_caption(
            "Parametric Retrieval Augmented Generation", self.camera
        )

    def beat(self, tracker, start, end, name):
        """Run time for the fraction [start, end] of a narration beat."""
        return safe_run_time(tracker.duration * (end - start), name)

    @contextmanager
    def paused_beat(self, index):
        """Reserve the beginning and end of a narration beat for holds."""
        pre = BEAT_PRE_PAUSE_FRACTIONS[index]
        post = BEAT_POST_PAUSE_FRACTIONS[index]
        if pre < 0 or post < 0 or pre + post >= 1:
            raise ValueError(f"Invalid pause fractions for Scene Two beat {index}")
        with self.narration(NARRATION[index]) as tracker:
            if pre:
                self.wait(tracker.duration * pre)
            yield SimpleNamespace(duration=tracker.duration * (1 - pre - post))
            if post:
                self.wait(tracker.duration * post)

    def animate_idle_files(self):
        files = VGroup(*(DocumentBlock(FILE_WIDTH, name) for name in PROJECT_FILES))
        files.arrange_in_grid(2, 2, buff=(0.35, 0.3)).move_to([FILE_GRID_X, BASELINE, 0])
        for block in files:
            block[0].set_stroke(opacity=DIM_STROKE)
            block[1].set_opacity(DIM_TEXT)
        self.files = files
        self.idle_model = LLMBlock(IDLE_MODEL_X, BASELINE)
        text = NARRATION[0]
        learn = cue(text, "the model learns the documents")
        self.add(files)
        with self.paused_beat(0) as tracker:
            # Idle: the only motion is one slow pulse of the resting files.
            self.play(*(block[0].animate(rate_func=there_and_back).set_stroke(opacity=1)
                        for block in files),
                      run_time=self.beat(tracker, 0, learn, "Idle pulse"))
            self.play(FadeIn(self.idle_model),
                      FadeIn(self.prag_title), FadeIn(self.prag_expansion),
                      files.animate(rate_func=smooth).shift(RIGHT * DRIFT),
                      run_time=self.beat(tracker, learn, 1, "Files drift to model"))

    def animate_stages(self):
        labels = VGroup(*(label(s, SUBTITLE_SIZE, color)
                          for s, color in zip(STAGES, STAGE_COLORS)))
        labels.arrange(RIGHT, buff=0.8).move_to([0, STAGE_Y, 0])
        strip = labels.copy().scale(LABEL_SIZE / SUBTITLE_SIZE).arrange(RIGHT, buff=0.6)
        strip.move_to([0, STRIP_Y, 0])
        self.window = stage_window(strip[0], STAGE_COLORS[0])
        focus = self.files[PROJECT_FILES.index(FOCUS_FILE)]
        others = [b for b in self.files if b is not focus]
        # The survivor becomes the generic document while the others leave.
        renamed = DocumentBlock(FILE_WIDTH, "Document").move_to(focus)
        renamed[0].set_stroke(opacity=DIM_STROKE)
        renamed[1].set_opacity(DIM_TEXT)
        settled = DocumentBlock(FILE_WIDTH, "Document").move_to([0, BASELINE, 0])
        with self.paused_beat(1) as tracker:
            animation_tracker = SimpleNamespace(
                duration=tracker.duration * (1 - STAGE_LABEL_HOLD_FRACTION)
            )
            self.play(LaggedStart(*(FadeIn(s) for s in labels), lag_ratio=0.5),
                      *(FadeOut(b) for b in others), FadeOut(self.idle_model),
                      Transform(focus, renamed),
                      run_time=self.beat(animation_tracker, 0, 0.45, "Stage labels"))
            self.wait(tracker.duration * STAGE_LABEL_HOLD_FRACTION)
            self.play(Transform(labels, strip), Transform(focus, settled),
                      FadeOut(self.prag_title),
                      run_time=self.beat(animation_tracker, 0.45, 0.7, "Stage strip"))
            self.wait(self.beat(animation_tracker, 0.7, 1, "Stage strip hold"))
        with self.paused_beat(2) as tracker:
            self.play(FadeIn(self.window, scale=1.5), run_time=tracker.duration)
        self.stages = labels
        self.document = focus

    def animate_augmentation(self):
        width, box_width, box_height, row_ys = pair_layout()
        passage = label(PASSAGE, ROW_FONT, TEXT)
        doc_width = passage.width + 2 * (BOX_PAD + ITEM_PAD)
        doc_height = BOX_TOP - (content_top() - ROW_HEIGHT) + BOX_PAD
        # Vertically centred on the augmented box that appears beside it.
        doc_top = BOX_TOP - box_height / 2 + doc_height / 2
        doc_box = titled_box("Document", doc_width, doc_height, 0, top=doc_top)
        passage.move_to([0, content_top(doc_top) - ROW_HEIGHT / 2, 0])
        augmented = titled_box("Augmented Document", box_width, box_height, HALF_X)
        column_xs = (HALF_X - (width + COLUMN_GAP) / 2, HALF_X + (width + COLUMN_GAP) / 2)
        header_y = content_top() - label("Passage rewrites", HEADER_FONT).height / 2
        headers = VGroup(label("Passage rewrites", HEADER_FONT).move_to([column_xs[0], header_y, 0]),
                         label("Question and answer pairs", HEADER_FONT)
                         .move_to([column_xs[1], header_y, 0]))
        rewrites = VGroup(*(item(t, width).move_to([column_xs[0], y, 0])
                            for t, y in zip(REWRITES, row_ys)))
        qa_pairs = VGroup(*(item(t, width).move_to([column_xs[1], y, 0])
                            for t, y in zip(QA_PAIRS, row_ys)))
        with self.paused_beat(3) as tracker:
            # The document opens into a titled box and shows its passage.
            self.play(Transform(self.document[0], doc_box[0]),
                      Transform(self.document[1], doc_box[1]),
                      run_time=self.beat(tracker, 0, 0.12, "Document expands"))
            self.play(Write(passage), run_time=self.beat(tracker, 0.12, 0.24, "Passage"))
            # Previous artefact to the left half, the new one on the right.
            document = VGroup(self.document, passage)
            self.play(document.animate.shift(LEFT * HALF_X),
                      FadeIn(augmented), FadeIn(headers),
                      run_time=self.beat(tracker, 0.24, 0.36, "Augmented box"))
            # Write each original box and its text with matching total durations.
            self.play(LaggedStart(*(AnimationGroup(Write(left, run_time=1),
                                                    Write(right, run_time=1))
                                    for left, right in zip(rewrites, qa_pairs)),
                                  lag_ratio=0.75),
                      run_time=self.beat(tracker, 0.36, 1, "Columns write"))
        self.document = document
        self.augmented = VGroup(augmented, headers)
        self.rewrites, self.qa_pairs = rewrites, qa_pairs

    def animate_example_generation(self):
        width, box_width, box_height, row_ys = pair_layout()
        training = titled_box("Training Examples", box_width, box_height, HALF_X,
                             color=TRAINING_EXAMPLES)
        # One example: the first rewrite, then its question, then its answer, stacked.
        blocks = tuple(getattr(self, column)[row] for column, row in EXAMPLE_BLOCKS)
        step = ROW_HEIGHT + ROW_GAP
        targets = [[HALF_X, row_ys[0] - i * step, 0] for i in range(len(blocks))]
        outline = RoundedRectangle(width=width + 2 * PAIR_PAD,
                                   height=len(blocks) * ROW_HEIGHT + (len(blocks) - 1) * ROW_GAP
                                   + 2 * PAIR_PAD,
                                   corner_radius=0.07, stroke_color=TRAINING_EXAMPLES, stroke_width=1,
                                   stroke_opacity=0.6, fill_opacity=0)
        outline.move_to([HALF_X, (targets[0][1] + targets[-1][1]) / 2, 0])
        # The document is gone before the sliding box reaches it (about 40% in).
        leaving = squish_rate_func(smooth, 0, 0.35)
        with self.paused_beat(4) as tracker:
            # The augmented box takes the left half; the document fades as it approaches.
            self.play(Transform(self.window, stage_window(self.stages[1], STAGE_COLORS[1])),
                      VGroup(self.augmented, self.rewrites, self.qa_pairs)
                      .animate.shift(LEFT * 2 * HALF_X),
                      FadeOut(self.document, rate_func=leaving),
                      run_time=self.beat(tracker, 0, 0.35, "Augmented to left"))
            # The new artefact appears on the right once the half is clear.
            self.play(FadeIn(training), run_time=self.beat(tracker, 0.35, 0.5, "Training box"))
            # The rest stays behind in the augmented box: more examples to come.
            for block, target, (start, end), name in zip(
                    blocks, targets, ((0.5, 0.64), (0.64, 0.77), (0.77, 0.9)),
                    ("Rewrite moves in", "Question moves in", "Answer moves in")):
                # Draw on top: the rewrite crosses the Q&A column on its way over.
                block.set_z_index(1)
                selected = block.copy().move_to(target)
                selected[0].set_stroke(TRAINING_EXAMPLES)
                self.play(Transform(block, selected),
                          run_time=self.beat(tracker, start, end, name))
            self.play(Create(outline), run_time=self.beat(tracker, 0.9, 1, "Example outlined"))
        self.training = training
        self.example = VGroup(outline, *blocks)
        self.remaining = VGroup(*(b for b in (*self.rewrites, *self.qa_pairs) if b not in blocks))

    def animate_encoding(self):
        adapter, cells = gridded_adapter(ADAPTER_START)
        targets = shaded(cells, UNWEIGHTED_SHADES)
        outline, *blocks = self.example
        # The example's blocks flow into the grid, landing on its cell outlines so
        # they stay visible until they arrive; the grid then shades from them.
        sinks = [cells.copy().set_fill(opacity=0) for _ in blocks]
        with self.paused_beat(5) as tracker:
            self.play(Transform(self.window, stage_window(self.stages[2], STAGE_COLORS[2])),
                      self.training[0].animate.set_stroke(ENCODING),
                      self.training[1].animate.set_color(ENCODING),
                      outline.animate.set_stroke(ENCODING),
                      *(block[0].animate.set_stroke(ENCODING) for block in blocks),
                      FadeOut(self.augmented), FadeOut(self.remaining),
                      run_time=self.beat(tracker, 0, 0.15, "Window to encode"))
            self.play(FadeIn(adapter), FadeIn(cells),
                      run_time=self.beat(tracker, 0.15, 0.27, "Adapter enters"))
            # Parameter change: cells shade progressively as the example flows in.
            self.play(LaggedStart(*(ReplacementTransform(block, sink)
                                    for block, sink in zip(blocks, sinks)), lag_ratio=0.3,
                                  rate_func=squish_rate_func(smooth, 0, 0.7)),
                      FadeOut(outline, rate_func=squish_rate_func(smooth, 0, 0.3)),
                      LaggedStart(*(Transform(cell, target)
                                    for cell, target in zip(cells, targets)),
                                  lag_ratio=0.3, rate_func=squish_rate_func(linear, 0.3, 1)),
                      run_time=self.beat(tracker, 0.27, 1, "Example shades cells"))
            self.remove(*sinks)
        self.adapter = VGroup(adapter, cells)
        self.adapter_piece = adapter

    def animate_attachment(self):
        layout = answer_layout(self.adapter_piece.get_left())
        model, socket, plugged = layout.model, layout.socket, layout.plugged
        path, path_label = layout.path, layout.path_label
        question, question_caption = layout.question, layout.question_caption
        arrow, answer, answer_caption = layout.arrow, layout.answer, layout.answer_caption
        context, context_label = layout.context, layout.context_label

        text = NARRATION[6]
        knowledge = cue(text, "and the knowledge")
        shift = plugged - self.adapter_piece.get_center()
        with self.paused_beat(6) as tracker:
            self.play(FadeIn(model), FadeOut(self.stages), FadeOut(self.window),
                      FadeOut(self.prag_expansion),
                      FadeOut(self.training),
                      run_time=self.beat(tracker, 0, knowledge * 0.3, "Model enters"))
            self.play(Create(path), FadeIn(path_label),
                      run_time=self.beat(tracker, knowledge * 0.3, knowledge * 0.5, "Dock path"))
            # Same docking as Scene One: the socket opens as the adapter arrives.
            self.play(self.adapter.animate.shift(shift), Transform(model[0], socket),
                      run_time=self.beat(tracker, knowledge * 0.5, knowledge, "Docking"))
            # No document context: the empty window appears as the question flows in.
            self.play(FadeIn(context), FadeIn(context_label),
                      FadeIn(question, shift=DOWN * 0.3), FadeIn(question_caption),
                      run_time=self.beat(tracker, knowledge, knowledge + 0.18, "Question enters"))
            # Activation: the attached adapter pulses as the question reaches the model.
            self.play(GrowArrow(arrow),
                      self.adapter_piece[0].animate(rate_func=there_and_back).set_stroke(width=3.5),
                      run_time=self.beat(tracker, knowledge + 0.18, 0.8, "Question flows in"))
            self.play(FadeIn(answer, shift=RIGHT * 0.06), FadeIn(answer_caption),
                      run_time=self.beat(tracker, 0.8, 0.95, "Answer appears"))
