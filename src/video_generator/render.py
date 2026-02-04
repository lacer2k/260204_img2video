"""Rendering utilities for the fade-to-black prototype."""

from __future__ import annotations

import json
import random
import secrets
import shutil
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Callable, Dict, List, Tuple

from .text_overlay import TextOverlay, generate_text_overlay

RESOLUTIONS: dict[str, Tuple[int, int]] = {
    "landscape": (1920, 1080),
    "portrait": (1080, 1920),
}

FONT_PRESETS = {
    "landscape": 56,
    "portrait": 52,
}

TRANSITION_PROGRESS_EXPR = "clip((t-2)/1,0,1)"
LINEAR_PROGRESS_EXPR = "if(lt(t,2),0,if(gt(t,3),1,t-2))"
GRAIN_PROGRESS_EXPR = "clip((T-2)/1,0,1)"

def _zoom_progress_expr() -> str:
    start = 60  # 2 seconds * 30fps
    duration = 30
    end = start + duration
    rise = f"(on-{start})*gte(on,{start})/{duration}"
    clamp = f"(on-{end})*gte(on,{end})/{duration}"
    return f"({rise})-({clamp})"


def _detect_image_orientation(image_path: Path) -> str | None:
    """Return 'portrait' or 'landscape' based on the primary video stream."""
    try:
        result = subprocess.run(
            [
                shutil.which("ffprobe") or "ffprobe",
                "-v",
                "error",
                "-select_streams",
                "v:0",
                "-show_entries",
                "stream=width,height",
                "-of",
                "json",
                str(image_path),
            ],
            capture_output=True,
            check=True,
            text=True,
        )
    except (subprocess.CalledProcessError, FileNotFoundError):
        return None
    try:
        info = json.loads(result.stdout)
        stream = info["streams"][0]
        width = int(stream["width"])
        height = int(stream["height"])
    except (KeyError, IndexError, ValueError, json.JSONDecodeError):
        return None
    if width <= 0 or height <= 0:
        return None
    return "portrait" if height > width else "landscape"


class RenderError(Exception):
    """Custom exception for rendering failures."""


@dataclass
class RenderConfig:
    image_path: Path
    text_path: Path
    audio_path: Path
    output_path: Path
    video_format: str
    font_file: Path | None = None
    effect: str | None = None

    def validate(self, *, skip_inputs: bool = False) -> None:
        if self.video_format not in RESOLUTIONS:
            raise RenderError(
                f"video_format must be one of {tuple(RESOLUTIONS.keys())}, "
                f"got '{self.video_format}'"
            )
        if not skip_inputs:
            for attr in ("image_path", "text_path", "audio_path"):
                path = getattr(self, attr)
                if not Path(path).exists():
                    raise RenderError(f"{attr} not found: {path}")
        if self.font_file and not Path(self.font_file).exists():
            raise RenderError(
                "Font file not found. Provide --font-file pointing to a serif font."
            )

    @property
    def resolution(self) -> Tuple[int, int]:
        return RESOLUTIONS[self.video_format]

    @property
    def font_size(self) -> int:
        return FONT_PRESETS.get(self.video_format, 54)


def _escape_ffmpeg_value(value: str) -> str:
    escaped = value.replace("\\", "\\\\")
    escaped = escaped.replace(":", "\\:")
    escaped = escaped.replace("'", "\\'")
    return escaped


@dataclass(frozen=True)
class TransitionEffect:
    name: str
    build: Callable[[str, str, int, int, random.Random], str]


def _effect_fade(input_label: str, output_label: str, width: int, height: int, rng: random.Random) -> str:
    return (
        f"{input_label}fps=30,"
        "fade=t=out:st=2:d=1"
        f"{output_label}"
    )


def _effect_grain(input_label: str, output_label: str, width: int, height: int, rng: random.Random) -> str:
    intensity = rng.uniform(60, 110)
    return (
        f"{input_label}fps=30,"
        f"geq='lum=p(X,Y)+({intensity})*{GRAIN_PROGRESS_EXPR}':cb=128:cr=128,"
        "fade=t=out:st=2:d=1"
        f"{output_label}"
    )


def _effect_pixelate(input_label: str, output_label: str, width: int, height: int, rng: random.Random) -> str:
    block = rng.randint(24, 52)
    factor_expr = f"(1+{TRANSITION_PROGRESS_EXPR}*({block}-1))"
    return (
        f"{input_label}fps=30,"
        f"scale=w='iw/{factor_expr}':h='ih/{factor_expr}':flags=neighbor:eval=frame,"
        f"scale={width}:{height}:flags=neighbor,"
        "fade=t=out:st=2:d=1"
        f"{output_label}"
    )


def _effect_blur(input_label: str, output_label: str, width: int, height: int, rng: random.Random) -> str:
    radius = rng.uniform(40, 65)
    return (
        f"{input_label}fps=30,"
        f"boxblur={radius}*{TRANSITION_PROGRESS_EXPR}:1,"
        "fade=t=out:st=2:d=1"
        f"{output_label}"
    )


def _effect_zoom(input_label: str, output_label: str, width: int, height: int, rng: random.Random) -> str:
    min_scale = rng.uniform(0.45, 0.65)
    progress_expr = _zoom_progress_expr()
    zoom_expr = f"1-({1-min_scale})*({progress_expr})"
    return (
        f"{input_label}"
        f"zoompan=z='{zoom_expr}':d=1:s={width}x{height},"
        "fps=30,"
        "fade=t=out:st=2:d=1"
        f"{output_label}"
    )


def _effect_slide(input_label: str, output_label: str, width: int, height: int, rng: random.Random) -> str:
    direction = rng.choice(("left", "right", "up", "down"))
    progress_expr = f"pow({TRANSITION_PROGRESS_EXPR},0.65)"
    if direction in ("left", "right"):
        sign = "-" if direction == "left" else ""
        x_expr = f"{sign}(main_w*{progress_expr})"
        y_expr = "0"
    else:
        sign = "-" if direction == "up" else ""
        x_expr = "0"
        y_expr = f"{sign}(main_h*{progress_expr})"
    return (
        f"color=c=black:s={width}x{height}:d=5[slidebg];"
        f"{input_label}format=rgba,setsar=1[slidesrc];"
        f"[slidebg][slidesrc]overlay=x='{x_expr}':y='{y_expr}':shortest=1[slidemix];"
        f"[slidemix]fps=30,fade=t=out:st=2:d=1{output_label}"
    )


EFFECTS: Dict[str, TransitionEffect] = {
    "fade_to_black": TransitionEffect("fade_to_black", _effect_fade),
    "grain_dissolve": TransitionEffect("grain_dissolve", _effect_grain),
    "pixelate_dissolve": TransitionEffect("pixelate_dissolve", _effect_pixelate),
    "blur_to_black": TransitionEffect("blur_to_black", _effect_blur),
    "zoom_out_fade": TransitionEffect("zoom_out_fade", _effect_zoom),
    "slide_out": TransitionEffect("slide_out", _effect_slide),
}
EFFECT_CHOICES = tuple(EFFECTS.keys())


def _select_effect(name: str | None, rng: random.Random) -> TransitionEffect:
    if name and name != "random":
        effect = EFFECTS.get(name)
        if not effect:
            raise RenderError(f"Unknown effect '{name}'. Valid options: {', '.join(EFFECT_CHOICES)} or 'random'.")
        return effect
    return rng.choice(list(EFFECTS.values()))


def build_ffmpeg_command(
    config: RenderConfig,
    overlay: TextOverlay,
    effect: TransitionEffect,
    *,
    rng: random.Random | None = None,
) -> List[str]:
    config.validate()
    width, height = config.resolution
    overlay_path = _escape_ffmpeg_value(str(overlay.path.resolve()))
    safe_margin = max(overlay.safe_margin_y, int(height * 0.12))
    top_y = safe_margin
    bottom_y = max(top_y, height - safe_margin - overlay.height)
    start_y = bottom_y
    available_motion = max(0, start_y - top_y)
    slow_window = max(int(height * 0.18), overlay.height // 2, 0)
    motion = min(available_motion, slow_window)
    if available_motion == 0:
        motion = 0
    end_y = max(top_y, start_y - motion)
    progress_expr = "clip(((t-3)/2),0,1)"
    scroll_expr = f"{end_y}+({start_y - end_y})*(1-{progress_expr})"
    rng = rng or random.Random()

    effect_filter = effect.build("[scaled]", "[vis]", width, height, rng)

    filter_parts = [
        f"color=c=white@1:s={overlay.width}x{overlay.height}:d=5[textwhite]",
        "[0:v]"
        f"scale={width}:{height}:force_original_aspect_ratio=increase,"
        f"crop={width}:{height},setsar=1,format=rgba[scaled]",
        effect_filter,
        "[2:v]scale={w}:{h},format=gray,trim=0:5,setpts=PTS-STARTPTS[textmask]".format(
            w=overlay.width, h=overlay.height
        ),
        "[textwhite][textmask]alphamerge[text]",
        (
            "[vis][text]overlay="
            "x=(main_w-overlay_w)/2:"
            f"y='{scroll_expr}':"
            "enable='between(t,3,5)'[v]"
        ),
    ]
    filter_complex = ";".join(filter_parts)

    command: List[str] = [
        shutil.which("ffmpeg") or "ffmpeg",
        "-y",
        "-loop",
        "1",
        "-i",
        str(config.image_path),
        "-i",
        str(config.audio_path),
        "-loop",
        "1",
        "-i",
        overlay_path,
        "-filter_complex",
        filter_complex,
        "-map",
        "[v]",
        "-map",
        "1:a",
        "-c:v",
        "libx264",
        "-profile:v",
        "high",
        "-preset",
        "medium",
        "-crf",
        "23",
        "-pix_fmt",
        "yuv420p",
        "-r",
        "30",
        "-movflags",
        "+faststart",
        "-c:a",
        "aac",
        "-b:a",
        "192k",
        "-ar",
        "48000",
        "-af",
        "atrim=0:5,afade=t=out:st=4.5:d=0.5",
        "-metadata",
        "title=fade_to_black_prototype",
        "-metadata",
        f"comment=effect={effect.name};font_style={overlay.style_name}",
        "-t",
        "5",
        str(config.output_path),
    ]
    return command


def execute_render(config: RenderConfig, *, max_retries: int = 3) -> None:
    rng = random.Random(secrets.randbits(64))
    last_error: RenderError | None = None

    detected_format = _detect_image_orientation(config.image_path)
    if detected_format and config.video_format != detected_format:
        config.video_format = detected_format

    for attempt in range(1, max_retries + 1):
        overlay = generate_text_overlay(
            config.text_path,
            config.resolution[0],
            config.resolution[1],
            config.font_size,
            rng=rng,
        )
        effect = _select_effect(config.effect, rng)
        command = build_ffmpeg_command(config, overlay, effect, rng=rng)
        try:
            subprocess.run(command, check=True)
            return
        except subprocess.CalledProcessError as exc:
            last_error = RenderError(
                f"FFmpeg failed with exit code {exc.returncode} (attempt {attempt}/{max_retries})."
            )
            if attempt == max_retries:
                raise last_error from exc
            else:
                print(str(last_error), file=sys.stderr)
        finally:
            try:
                overlay.path.unlink()
            except FileNotFoundError:
                pass
