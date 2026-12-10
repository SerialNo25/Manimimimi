"""Render scene previews and export the clean ProRes master."""

from __future__ import annotations

import argparse
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SCENES = {
    "SceneOne": ROOT / "src/prag_video/scenes/scene_one.py",
    "SceneTwo": ROOT / "src/prag_video/scenes/scene_two.py",
    "SceneThree": ROOT / "src/prag_video/scenes/scene_three.py",
}


def render(scene: str, quality: str | None) -> None:
    from manim import config, tempconfig
    from manim.constants import QUALITIES

    names = list(SCENES) if scene == "all" else [scene]
    for name in names:
        command = ["manim"]
        if quality:
            command.append(f"-q{quality}")
        command.extend([str(SCENES[name]), name])
        subprocess.run(command, cwd=ROOT, check=True)
        settings = {}
        if quality:
            settings["quality"] = next(
                key for key, value in QUALITIES.items() if value["flag"] == quality
            )
        with tempconfig(settings):
            if config.video_codec == "prores_ks" and config.format == "mov":
                video_dir = config.get_dir("video_dir", module_name=SCENES[name].stem)
                finalize_prores(ROOT / video_dir / f"{name}.mov")


def finalize_prores(video: Path) -> None:
    """Correct Manim/PyAV's final MOV tag without re-encoding picture or audio."""
    temporary = video.with_name(f"{video.stem}.prores.mov")
    subprocess.run(
        ["ffmpeg", "-v", "error", "-y", "-i", str(video), "-map", "0",
         "-c", "copy", "-tag:v", "ap4h", str(temporary)],
        check=True,
    )
    temporary.replace(video)


def concatenate() -> None:
    videos = [
        ROOT / f"media/videos/{scene_path.stem}/1080p60/{name}.mov"
        for name, scene_path in SCENES.items()
    ]
    missing = [path for path in videos if not path.exists()]
    if missing:
        formatted = "\n".join(f"  {path.relative_to(ROOT)}" for path in missing)
        raise SystemExit(f"Render all production scenes first. Missing:\n{formatted}")

    output_dir = ROOT / "output"
    output_dir.mkdir(exist_ok=True)
    manifest = output_dir / ".concat.txt"
    manifest.write_text("".join(f"file '{path}'\n" for path in videos), encoding="utf-8")
    try:
        subprocess.run(
            [
                "ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", str(manifest),
                "-map", "0:v:0", "-c:v", "copy", "-tag:v", "ap4h", "-an",
                str(output_dir / "prag_video.mov"),
            ],
            cwd=ROOT,
            check=True,
        )
    finally:
        manifest.unlink(missing_ok=True)


def main() -> None:
    parser = argparse.ArgumentParser(prog="prag-video")
    subcommands = parser.add_subparsers(dest="command", required=True)

    render_parser = subcommands.add_parser("render", help="render one scene or all scenes")
    render_parser.add_argument("scene", choices=[*SCENES, "all"])
    render_parser.add_argument("--quality", choices=["l", "m", "h", "p", "k"])
    subcommands.add_parser("concat", help="export production renders as silent ProRes 4444 MOV")

    args = parser.parse_args()
    if args.command == "render":
        render(args.scene, args.quality)
    else:
        concatenate()


if __name__ == "__main__":
    main()
