"""WIPRAG: weighting the tokens that matter, and what it buys."""

from contextlib import contextmanager
from types import SimpleNamespace

from manim import (
    BOLD, DOWN, UP, FadeIn, FadeOut, GrowFromEdge, LaggedStart, Line, Polygon, Rectangle,
    ReplacementTransform, RoundedRectangle, Text, Transform, VGroup, Write,
    linear, smooth, squish_rate_func,
)
from manim_voiceover import VoiceoverScene

from prag_video.components import LLMBlock, NarratedScene
from prag_video.components.composition import (
    ADAPTER_START, DOCKED_SHIFT, MODEL_Y, UNWEIGHTED_SHADES, closing_composition,
    gridded_adapter, label, shaded,
)
from prag_video.prerecorded import PrerecordedSpeechService
from prag_video.scenes.scene_two import (
    PAIR_PAD, ROW_GAP, TRAINING_EXAMPLE, column_width, item,
)
from prag_video.theme import (
    BACKGROUND, ENCODING, FONT, FRAME_WIDTH, LABEL_SIZE, SUBTITLE_SIZE, TEXT,
    TEXT_MUTED, TRAINING_EXAMPLES, WEIGHTED_BORDER, WEIGHTED_IMPORTANCE,
    TITLE_SIZE,
)
from prag_video.voiceover import safe_run_time, speech_service
from prag_video.components.titles import concept_caption


NARRATION = (
    "But what if the model could learn only what matters? Introducing WIPRAG.",
    "WIPRAG focuses on what matters most.",
    "The adapter now trains harder on relevant tokens.",
    "We found that the model using WIPRAG gets better at answering questions, yielding five percent performance improvement gains over normal PRAG.",
)
# Per-beat fractions; animations share the time remaining between the pauses.
BEAT_PRE_PAUSE_FRACTIONS = (0.03, 0.05, 0.05, 0.05)
BEAT_POST_PAUSE_FRACTIONS = (0.2, 0.10, 0.10, 0.10)
RECORDED_SCRIPT = " ".join(
    f"<bookmark mark='beat_{index}'/>{line}" for index, line in enumerate(NARRATION)
) + f"<bookmark mark='beat_{len(NARRATION)}'/>"

# The improvement shown in beat 3. NARRATION[3] also says "five percent":
# update both together.
IMPROVEMENT = 0.05
IMPROVEMENT_LABEL = f"+{IMPROVEMENT:.0%}"
# Beat 3 bar heights (scene units). ILLUSTRATIVE, NOT DATA: the drawn PRAG : WIPRAG
# ratio (75%) is a schematic chosen for legibility. The measured result is
# IMPROVEMENT, stated on screen as IMPROVEMENT_LABEL and in NARRATION[3].
WIPRAG_BAR_HEIGHT = 3.0
PRAG_BAR_HEIGHT = 0.75 * WIPRAG_BAR_HEIGHT

HALF_X = FRAME_WIDTH / 4
TAG_Y = 2.7
# Beat 0: the question, then the wordmark and its expansion, above the dimmed composition.
EXPANSION = "Weighted Importance Parametric Retrieval Augmented Generation"
QUESTION_LINE = "Can we learn only what matters?"
# Share of beat 0's animation time used to write the question; the WIPRAG
# post-write hold, wordmark and expansion share the remainder.
QUESTION_WRITE_FRACTION = 0.4
POST_QUESTION_WRITE_PAUSE_FRACTION = 0.45
HEADLINE_Y = 2.55
DIM_OPACITY = 0.3
RECEDE_SCALE = 0.8
RECEDE_SHIFT = 0.35
# Beat 1: Scene Two's training example (rewrite, question, answer), zoomed in.
FACT_WORDS = ("cold", "solid")
CORPUS_ZOOM = 2.0
FILLER_OPACITY = 0.45
TOKEN_PULSE = 1.15
# Beat 2: green weighted training settles every cell at a visibly stronger value.
WEIGHTED_SHADES = tuple(min(1.0, shade + 0.3) for shade in UNWEIGHTED_SHADES)
CORPUS_SCALE = 0.7
TRAINED_FILLER_OPACITY = 0.2
# Beat 3: two docked models, PRAG (violet) left and WIPRAG (green) right, a crown
# over the winner, and a schematic bar under each (heights defined at the top).
PAIR_Y = 2.0
BAR_BASE_Y = -2.5
BAR_WIDTH = 1.1
BAR_FILL_OPACITY_MULTIPLIER = 1.9
FIGURE_SIZE = SUBTITLE_SIZE * 0.9
FIGURE_LANDING_SCALE = 0.4
# After the narration the scene ends on the result, held long enough to read.
FINAL_HOLD = 2.0


def cue(text, phrase):
    """Fraction of a narration line spoken before ``phrase`` begins."""
    return text.index(phrase) / len(text)


def words(line_mobject, line):
    """(lower-case word, its glyphs without trailing punctuation) for each word.

    Manim's Text has one glyph per non-space character, in order.
    """
    result, index = [], 0
    for word in line.split(" "):
        core = word.rstrip(".,?!")
        result.append((core.lower(), VGroup(*line_mobject[index:index + len(core)])))
        index += len(word)
    return result


def docked_pair(model_x, y, shades, color):
    """A model with its socket open and a trained adapter plugged in."""
    model = LLMBlock(model_x, y)
    model[0].become(model.socket_outline())
    adapter, cells = gridded_adapter((model_x - 1.2, y))
    adapter[0].set_stroke(ENCODING)
    cells.set_stroke(ENCODING)
    for cell, target in zip(cells, shaded(cells, shades, color)):
        cell.become(target)
    return VGroup(model, adapter, cells)


def bar(x, height, color, fill_opacity):
    """A bar standing on the shared baseline."""
    return Rectangle(width=BAR_WIDTH, height=height, stroke_color=color, stroke_width=1.25,
                     fill_color=color,
                     fill_opacity=min(1.0, fill_opacity * BAR_FILL_OPACITY_MULTIPLIER)).move_to(
        [x, BAR_BASE_Y + height / 2, 0])


def crown():
    """A small WIPRAG-colored crown marking the winner."""
    return Polygon([-0.22, 0, 0], [0.22, 0, 0], [0.27, 0.22, 0], [0.13, 0.1, 0],
                   [0, 0.26, 0], [-0.13, 0.1, 0], [-0.27, 0.22, 0],
                   color=WEIGHTED_IMPORTANCE, fill_color=WEIGHTED_IMPORTANCE,
                   fill_opacity=1, stroke_width=0)


class SceneThree(NarratedScene, VoiceoverScene):
    def construct(self):
        self.setup_scene()
        self._narration_index = 0
        if isinstance(self.speech_service, PrerecordedSpeechService):
            with self.voiceover(text=RECORDED_SCRIPT) as tracker:
                self._recorded_tracker = tracker
                self.animate_sections()
        else:
            self.animate_sections()
        # Silent: the result holds so it can be read before the cut.
        self.wait(FINAL_HOLD)

    def animate_sections(self):
        self.animate_question()
        self.animate_weighting()
        self.animate_weighted_encoding()
        self.animate_comparison()

    def setup_scene(self):
        self.camera.background_color = BACKGROUND
        self.set_speech_service(speech_service("scene_three"))
        # Same framing as Scenes One and Two so the cuts do not jump in scale.
        self.camera.frame_width = FRAME_WIDTH
        self.camera.frame_height = FRAME_WIDTH * 9 / 16
        self.camera.frame_center = [0, 0, 0]

    def beat(self, tracker, start, end, name):
        """Run time for the fraction [start, end] of a narration beat."""
        return safe_run_time(tracker.duration * (end - start), name)

    @contextmanager
    def paused_beat(self, index):
        """Reserve each narration beat's pre- and post-pause for its holds."""
        pre = BEAT_PRE_PAUSE_FRACTIONS[index]
        post = BEAT_POST_PAUSE_FRACTIONS[index]
        if pre < 0 or post < 0 or pre + post >= 1:
            raise ValueError(f"Invalid pause fractions for Scene Three beat {index}")
        with self.narration(NARRATION[index]) as tracker:
            if pre:
                self.wait(tracker.duration * pre)
            yield SimpleNamespace(duration=tracker.duration * (1 - pre - post))
            if post:
                self.wait(tracker.duration * post)

    def animate_question(self):
        # Opens exactly on Scene Two's closing frame.
        closing, _, _, _ = closing_composition()
        self.add(closing)
        headline = Text(QUESTION_LINE, font=FONT, font_size=SUBTITLE_SIZE, color=TEXT)
        headline.move_to([0, HEADLINE_Y, 0])
        wordmark = Text("WIPRAG", font=FONT, font_size=TITLE_SIZE, color=WEIGHTED_IMPORTANCE)
        wordmark.move_to(headline)
        expansion = concept_caption(EXPANSION, self.camera)
        if not 0 < QUESTION_WRITE_FRACTION < 1:
            raise ValueError("QUESTION_WRITE_FRACTION must be between 0 and 1")
        if not 0 <= POST_QUESTION_WRITE_PAUSE_FRACTION < 1 - QUESTION_WRITE_FRACTION:
            raise ValueError("Post-write pause must leave time for the WIPRAG morph")
        introduce = QUESTION_WRITE_FRACTION + POST_QUESTION_WRITE_PAUSE_FRACTION
        with self.paused_beat(0) as tracker:
            self.play(closing.animate.set_opacity(DIM_OPACITY).scale(RECEDE_SCALE)
                      .shift(DOWN * RECEDE_SHIFT),
                      Write(headline),
                      run_time=self.beat(tracker, 0, QUESTION_WRITE_FRACTION, "Question draws"))
            if POST_QUESTION_WRITE_PAUSE_FRACTION:
                self.wait(tracker.duration * POST_QUESTION_WRITE_PAUSE_FRACTION)
            # The wordmark lands first; its expansion follows as a gloss.
            gloss = introduce + 0.55 * (1 - introduce)
            self.play(ReplacementTransform(headline, wordmark, rate_func=smooth),
                      run_time=self.beat(tracker, introduce, gloss, "WIPRAG wordmark"))
            self.play(FadeIn(expansion),
                      run_time=self.beat(tracker, gloss, 1, "WIPRAG expansion"))
        self.closing, self.wordmark, self.expansion = closing, wordmark, expansion

    def animate_weighting(self):
        # The same blocks Scene Two stacked into its "Training examples" box.
        width = column_width()
        blocks = VGroup(*(item(text, width) for text in TRAINING_EXAMPLE))
        for block in blocks:
            block[0].set_stroke(TRAINING_EXAMPLES)
        blocks.arrange(DOWN, buff=ROW_GAP)
        outline = RoundedRectangle(width=width + 2 * PAIR_PAD, height=blocks.height + 2 * PAIR_PAD,
                                   corner_radius=0.07, stroke_color=TRAINING_EXAMPLES, stroke_width=1,
                                   stroke_opacity=0.6, fill_opacity=0).move_to(blocks)
        lines = VGroup(outline, blocks).scale(CORPUS_ZOOM).move_to([0, -0.1, 0])
        texts = [block[1] for block in blocks]
        tokens = [token for text_mobject, text in zip(texts, TRAINING_EXAMPLE)
                  for token in words(text_mobject, text)]
        facts = [VGroup(*(glyphs for word, glyphs in tokens if word == fact))
                 for fact in FACT_WORDS]
        fact_glyphs = {id(g) for group in facts for glyphs in group for g in glyphs}
        filler = VGroup(*(g for text in texts for g in text if id(g) not in fact_glyphs))
        tag = self.wordmark.copy().scale(SUBTITLE_SIZE / TITLE_SIZE).move_to([0, TAG_Y, 0])
        steps = (0.4, 0.7, 1.0)
        with self.paused_beat(1) as tracker:
            # Zoom in on the training corpus built in Scene Two.
            self.play(FadeOut(self.closing), Transform(self.wordmark, tag),
                      FadeIn(lines, scale=0.6),
                      run_time=self.beat(tracker, 0, 0.25, "Zoom into corpus"))
            self.play(filler.animate.set_color(TEXT_MUTED).set_opacity(FILLER_OPACITY),
                      run_time=self.beat(tracker, 0.25, steps[0], "Filler dims"))
            # Activation: fact-carrying words take on the weighted approach's green.
            for group, start, end, fact in zip(facts, steps, steps[1:], FACT_WORDS):
                middle = (start + end) / 2
                self.play(*(glyphs.animate.set_color(WEIGHTED_IMPORTANCE).scale(TOKEN_PULSE)
                            for glyphs in group),
                          run_time=self.beat(tracker, start, middle, f"Highlight {fact}"))
                self.play(*(glyphs.animate.scale(1 / TOKEN_PULSE) for glyphs in group),
                          run_time=self.beat(tracker, middle, end, f"Settle {fact}"))
        self.corpus, self.facts, self.filler = lines, facts, filler

    def animate_weighted_encoding(self):
        adapter, cells = gridded_adapter(ADAPTER_START)
        # The weighted adapter carries the same green as the important tokens.
        adapter[0].set_stroke(WEIGHTED_IMPORTANCE)
        cells.set_stroke(WEIGHTED_IMPORTANCE)
        targets = shaded(cells, WEIGHTED_SHADES, WEIGHTED_IMPORTANCE)
        with self.paused_beat(2) as tracker:
            self.play(self.corpus.animate.scale(CORPUS_SCALE).move_to([HALF_X, MODEL_Y, 0]),
                      FadeIn(adapter), FadeIn(cells),
                      run_time=self.beat(tracker, 0, 0.22, "Corpus and adapter"))
            # Relevant tokens flow in; the cells shade green, harder than before.
            flowing = [glyphs.copy().set_z_index(1) for group in self.facts for glyphs in group]
            grid = cells.get_center()
            self.play(LaggedStart(*(token.animate.move_to(grid).scale(0.4).set_opacity(0)
                                    for token in flowing), lag_ratio=0.15,
                                  rate_func=squish_rate_func(smooth, 0, 0.7)),
                      self.filler.animate(rate_func=squish_rate_func(smooth, 0, 0.4))
                      .set_opacity(TRAINED_FILLER_OPACITY),
                      LaggedStart(*(Transform(cell, target) for cell, target in zip(cells, targets)),
                                  lag_ratio=0.3, rate_func=squish_rate_func(linear, 0.3, 1)),
                      run_time=self.beat(tracker, 0.22, 1, "Weighted cells shade"))
            self.remove(*flowing)
        self.weighted = VGroup(adapter, cells)
        self.weighted_piece = adapter

    def animate_comparison(self):
        right_model = LLMBlock(HALF_X + DOCKED_SHIFT, PAIR_Y)
        right_socket = right_model.socket_outline()
        plugged = [right_model.get_x() - 1.2, PAIR_Y, 0]
        left = docked_pair(-HALF_X + DOCKED_SHIFT, PAIR_Y, UNWEIGHTED_SHADES, ENCODING)
        winner = crown().scale(0.8).next_to(right_model, UP, buff=0.08).set_x(HALF_X)
        baseline = Line([-HALF_X - 1.3, BAR_BASE_Y, 0], [HALF_X + 1.3, BAR_BASE_Y, 0],
                        color=TEXT_MUTED, stroke_width=1, stroke_opacity=0.45)
        left_bar = bar(-HALF_X, PRAG_BAR_HEIGHT, ENCODING, 0.45)
        right_bar = bar(HALF_X, WIPRAG_BAR_HEIGHT, WEIGHTED_IMPORTANCE, 0.85)
        right_bar.set_stroke(WEIGHTED_BORDER, width=1.5, opacity=1)
        left_label = label("PRAG", LABEL_SIZE, ENCODING).next_to(
            baseline, DOWN, buff=0.18).set_x(-HALF_X)
        right_label = Text("WIPRAG", font=FONT, font_size=LABEL_SIZE * 1.2, color=WEIGHTED_IMPORTANCE,
                           weight=BOLD).next_to(baseline, DOWN, buff=0.16).set_x(HALF_X)
        figure = Text(IMPROVEMENT_LABEL, font=FONT, font_size=FIGURE_SIZE, color=WEIGHTED_IMPORTANCE)
        figure.next_to(right_bar, UP, buff=0.15)
        text = NARRATION[3]
        result = cue(text, "five percent")
        with self.paused_beat(3) as tracker:
            self.play(FadeOut(self.corpus), FadeOut(self.wordmark), FadeOut(self.expansion),
                      FadeIn(right_model),
                      run_time=self.beat(tracker, 0, 0.08, "Clear corpus"))
            # Same docking as before: the socket opens as the weighted adapter arrives.
            self.play(self.weighted.animate.shift(plugged - self.weighted_piece.get_center()),
                      Transform(right_model[0], right_socket),
                      run_time=self.beat(tracker, 0.08, 0.28, "Weighted adapter docks"))
            self.play(FadeIn(left), FadeIn(baseline),
                      run_time=self.beat(tracker, 0.28, 0.38, "Unweighted model"))
            self.play(GrowFromEdge(left_bar, DOWN), FadeIn(left_label),
                      run_time=self.beat(tracker, 0.38, 0.48, "PRAG bar"))
            self.play(GrowFromEdge(right_bar, DOWN), FadeIn(right_label),
                      run_time=self.beat(tracker, 0.48, result, "WIPRAG bar"))
            # Arrival: the figure grows into place on "five percent"; the crown marks the winner.
            self.play(FadeIn(figure, scale=FIGURE_LANDING_SCALE), FadeIn(winner, scale=0.5),
                      run_time=self.beat(tracker, result, result + 0.12, "Result lands"))
