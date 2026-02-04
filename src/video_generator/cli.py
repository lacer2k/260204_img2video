"""Command-line interface for the video generator prototype."""

from __future__ import annotations

import argparse
import contextlib
import random
import sys
import tempfile
import urllib.parse
import urllib.request
from pathlib import Path

from .render import EFFECT_CHOICES, RenderConfig, RenderError, execute_render

ROOT = Path(__file__).resolve().parents[2]
DEFAULT_AUDIO_LIBRARY = ROOT / "source_material"


def _download_remote_asset(url: str, *, suffix: str | None = None) -> Path:
    parsed = urllib.parse.urlparse(url)
    ext = suffix or Path(parsed.path).suffix or ""
    tmp = tempfile.NamedTemporaryFile(delete=False, suffix=ext)
    tmp_path = Path(tmp.name)
    try:
        with urllib.request.urlopen(url) as response, tmp:
            chunk = response.read()
            tmp.write(chunk)
    except Exception as exc:  # pragma: no cover - urllib raises different errors per scheme
        tmp_path.unlink(missing_ok=True)
        raise RenderError(f"Unable to download asset from {url}: {exc}") from exc
    return tmp_path


def _write_temp_text(content: str) -> Path:
    tmp = tempfile.NamedTemporaryFile(delete=False, suffix="_text.txt", mode="w", encoding="utf-8")
    with tmp:
        tmp.write(content)
    return Path(tmp.name)


def _select_audio_track(directory: Path) -> Path:
    if not directory.exists():
        raise RenderError(f"Audio library directory not found: {directory}")
    candidates = [
        p for p in directory.iterdir() if p.suffix.lower() in {".mp3", ".wav", ".m4a", ".aac"}
    ]
    if not candidates:
        raise RenderError(f"No audio tracks found in {directory}")
    return random.choice(candidates)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Generate a 5s video prototype with fade-to-black effect.",
    )
    image_group = parser.add_mutually_exclusive_group(required=True)
    image_group.add_argument("--image", type=Path, help="Path to input image")
    image_group.add_argument("--image-url", help="Remote image URL (https:// or file://) to download")

    text_group = parser.add_mutually_exclusive_group(required=True)
    text_group.add_argument("--text", type=Path, help="Path to UTF-8 text file")
    text_group.add_argument("--text-string", help="Inline UTF-8 text content")

    audio_group = parser.add_mutually_exclusive_group()
    audio_group.add_argument(
        "--audio",
        type=Path,
        help="Path to audio file. If omitted, a random track is picked from --audio-library.",
    )
    audio_group.add_argument("--audio-url", help="Remote audio URL (https:// or file://)")
    parser.add_argument(
        "--format",
        choices=("landscape", "portrait"),
        default="landscape",
        help="Output aspect ratio",
    )
    parser.add_argument("--output", required=True, type=Path, help="Path to output .mp4")
    parser.add_argument(
        "--audio-library",
        type=Path,
        default=DEFAULT_AUDIO_LIBRARY,
        help="Directory containing fallback audio tracks (default: source_material)",
    )
    parser.add_argument(
        "--font-file",
        type=Path,
        help="Optional serif font file to override the default system font",
    )
    parser.add_argument(
        "--effect",
        choices=tuple(EFFECT_CHOICES) + ("random",),
        default="random",
        help="Transition effect to use (default: random)",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    temp_paths: list[Path] = []
    with contextlib.ExitStack() as stack:
        def register_temp(path: Path) -> Path:
            temp_paths.append(path)
            stack.callback(lambda p=path: p.unlink(missing_ok=True))
            return path

        try:
            if args.image_url:
                image_path = register_temp(_download_remote_asset(args.image_url))
            elif args.image:
                image_path = args.image
            else:  # pragma: no cover - guarded by mutually exclusive group
                parser.error("Provide --image or --image-url")

            if args.text_string is not None:
                text_path = register_temp(_write_temp_text(args.text_string))
            elif args.text:
                text_path = args.text
            else:  # pragma: no cover - guarded
                parser.error("Provide --text or --text-string")

            audio_path = args.audio
            if args.audio_url:
                audio_path = register_temp(_download_remote_asset(args.audio_url))
            if audio_path is None:
                audio_path = _select_audio_track(args.audio_library)

            config = RenderConfig(
                image_path=image_path,
                text_path=text_path,
                audio_path=audio_path,
                output_path=args.output,
                video_format=args.format,
                font_file=args.font_file,
                effect=args.effect,
            )
            execute_render(config)
        except RenderError as exc:
            parser.error(str(exc))
    return 0


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
