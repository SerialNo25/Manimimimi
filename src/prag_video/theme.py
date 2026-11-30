"""Shared Neural Nocturne visual constants."""

from manim import ManimColor, interpolate_color

BACKGROUND = ManimColor("#061525")
SURFACE = ManimColor("#102B40")
TEAL = ManimColor("#247E94")
CYAN = ManimColor("#5CCDDD")
VIOLET = ManimColor("#9E599E")
GOLD = ManimColor("#C5A278")
LIGHT_GREEN = ManimColor("#238C73")
TEXT = ManimColor("#E3F2F5")
TEXT_MUTED = ManimColor("#88A8B9")

DOCUMENT = CYAN
PARAMETERS = VIOLET
IMPORTANT_TOKEN = GOLD
CONNECTION = TEAL

# Scene Two's progression: document content, selected examples, model parameters.
AUGMENTATION = DOCUMENT
TRAINING_EXAMPLES = GOLD
ENCODING = PARAMETERS
WEIGHTED_IMPORTANCE = LIGHT_GREEN
WEIGHTED_BORDER = interpolate_color(LIGHT_GREEN, TEXT, 0.45)

FONT = "Gill Sans"
TITLE_SIZE = 48
SUBTITLE_SIZE = 32
BODY_SIZE = 28
LABEL_SIZE = 22

TRANSITION_TIME = 0.7

# Shared camera framing (scene units, 16:9) and the vertical line the token
# pipeline sits on. FRAME_WIDTH is pinned to Scene 1's measured content width
# (11.158: its expanded document row plus margins, rounded up). Scene 1 uses it
# only as a floor, max(FRAME_WIDTH, content width), so if either scene's content
# grows, re-measure and raise this value, or the two cameras drift apart
# silently and the cut between scenes jumps in scale.
FRAME_WIDTH = 11.16
BASELINE = -0.35

# Native macOS narration speed in words per minute.
SPEECH_RATE = 120

# Narration for every scene: "say" for development or "prerecorded" for human audio.
NARRATION_SOURCE = "say"
TRANSCRIPTION_MODEL = "base"
TRANSCRIPTION_OPTIONS = {"language": "en", "device": "cpu", "fp16": False}
# Per-scene recordings. Bookmark overrides are an optional mapping or JSON path:
# bookmark names -> seconds in that scene's original WAV.
SCENE_ONE_RECORDING = "media/voiceovers/human-narrations/WIPRAG_VO_1_1.wav"
SCENE_ONE_BOOKMARK_OVERRIDES = {}
SCENE_TWO_RECORDING = "media/voiceovers/human-narrations/WIPRAG_VO_2_1.wav"
SCENE_TWO_BOOKMARK_OVERRIDES = {}
SCENE_THREE_RECORDING = "media/voiceovers/human-narrations/WIPRAG_VO_3_1.wav"
SCENE_THREE_BOOKMARK_OVERRIDES = {}
