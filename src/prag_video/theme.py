"""Shared Neural Nocturne visual constants."""

from manim import ManimColor

BACKGROUND = ManimColor("#061525")
SURFACE = ManimColor("#102B40")
TEAL = ManimColor("#247E94")
CYAN = ManimColor("#5CCDDD")
VIOLET = ManimColor("#9E599E")
GOLD = ManimColor("#C5A278")
TEXT = ManimColor("#E3F2F5")
TEXT_MUTED = ManimColor("#88A8B9")

DOCUMENT = CYAN
PARAMETERS = VIOLET
IMPORTANT_TOKEN = GOLD
CONNECTION = TEAL

FONT = "Gill Sans"
TITLE_SIZE = 48
SUBTITLE_SIZE = 32
BODY_SIZE = 28
LABEL_SIZE = 22

TRANSITION_TIME = 0.7

# Native macOS narration speed in words per minute.
SPEECH_RATE = 120

# Scene One narration: "say" for development or "prerecorded" for human audio.
NARRATION_SOURCE = "say"
SCENE_ONE_RECORDING = "media/voiceovers/human-narrations/VO.wav"
TRANSCRIPTION_MODEL = "base"
TRANSCRIPTION_OPTIONS = {"language": "en", "device": "cpu", "fp16": False}
# Optional mapping or JSON path: bookmark names -> seconds in the original WAV.
SCENE_ONE_BOOKMARK_OVERRIDES = {}
