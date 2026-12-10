"""Consistent concept headings and quiet full-name captions."""

from manim import Text

from prag_video.theme import FONT, LABEL_SIZE, TEXT_MUTED, TITLE_SIZE

CAPTION_MARGIN = 0.2


def concept_title(text, camera, color):
    return Text(text, font=FONT, font_size=TITLE_SIZE, color=color).move_to(
        [camera.frame_center[0], camera.frame_height / 2 - 0.6, 0]
    )


def concept_caption(text, camera):
    caption = Text(text, font=FONT, font_size=LABEL_SIZE * 0.65,
                   color=TEXT_MUTED).set_opacity(0.75)
    caption.move_to([
        camera.frame_center[0] - camera.frame_width / 2 + CAPTION_MARGIN + caption.width / 2,
        camera.frame_center[1] - camera.frame_height / 2 + CAPTION_MARGIN + caption.height / 2,
        0,
    ])
    return caption
