"""Text overlay generation using a custom bitmap font."""

from __future__ import annotations

import random
from dataclasses import dataclass
from pathlib import Path
import tempfile
from typing import List, NamedTuple

BASE_WIDTH = 5
BASE_HEIGHT = 7

# Glyph definitions use "#" for filled pixels and " " for empty.
GLYPHS = {
    "A": [
        " ## ",
        "#  #",
        "#  #",
        "####",
        "#  #",
        "#  #",
        "#  #",
    ],
    "B": [
        "### ",
        "#  #",
        "#  #",
        "### ",
        "#  #",
        "#  #",
        "### ",
    ],
    "C": [
        " ## ",
        "#  #",
        "#   ",
        "#   ",
        "#   ",
        "#  #",
        " ## ",
    ],
    "D": [
        "### ",
        "#  #",
        "#  #",
        "#  #",
        "#  #",
        "#  #",
        "### ",
    ],
    "E": [
        "####",
        "#   ",
        "#   ",
        "### ",
        "#   ",
        "#   ",
        "####",
    ],
    "F": [
        "####",
        "#   ",
        "#   ",
        "### ",
        "#   ",
        "#   ",
        "#   ",
    ],
    "G": [
        " ## ",
        "#  #",
        "#   ",
        "# ##",
        "#  #",
        "#  #",
        " ###",
    ],
    "H": [
        "#  #",
        "#  #",
        "#  #",
        "####",
        "#  #",
        "#  #",
        "#  #",
    ],
    "I": [
        "###",
        " # ",
        " # ",
        " # ",
        " # ",
        " # ",
        "###",
    ],
    "J": [
        " ###",
        "  # ",
        "  # ",
        "  # ",
        "# # ",
        "# # ",
        " ## ",
    ],
    "K": [
        "#  #",
        "# # ",
        "##  ",
        "#   ",
        "##  ",
        "# # ",
        "#  #",
    ],
    "L": [
        "#   ",
        "#   ",
        "#   ",
        "#   ",
        "#   ",
        "#   ",
        "####",
    ],
    "M": [
        "#   #",
        "## ##",
        "# # #",
        "# # #",
        "#   #",
        "#   #",
        "#   #",
    ],
    "N": [
        "#   #",
        "##  #",
        "##  #",
        "# # #",
        "#  ##",
        "#  ##",
        "#   #",
    ],
    "O": [
        " ## ",
        "#  #",
        "#  #",
        "#  #",
        "#  #",
        "#  #",
        " ## ",
    ],
    "P": [
        "### ",
        "#  #",
        "#  #",
        "### ",
        "#   ",
        "#   ",
        "#   ",
    ],
    "Q": [
        " ## ",
        "#  #",
        "#  #",
        "#  #",
        "# ##",
        "#  #",
        " ###",
    ],
    "R": [
        "### ",
        "#  #",
        "#  #",
        "### ",
        "##  ",
        "# # ",
        "#  #",
    ],
    "S": [
        " ###",
        "#   ",
        "#   ",
        " ## ",
        "   #",
        "   #",
        "### ",
    ],
    "T": [
        "#####",
        "  #  ",
        "  #  ",
        "  #  ",
        "  #  ",
        "  #  ",
        "  #  ",
    ],
    "U": [
        "#  #",
        "#  #",
        "#  #",
        "#  #",
        "#  #",
        "#  #",
        " ## ",
    ],
    "V": [
        "#   #",
        "#   #",
        "#   #",
        " # # ",
        " # # ",
        " # # ",
        "  #  ",
    ],
    "W": [
        "#   #",
        "#   #",
        "# # #",
        "# # #",
        "# # #",
        "## ##",
        "#   #",
    ],
    "X": [
        "#   #",
        " # # ",
        " # # ",
        "  #  ",
        " # # ",
        " # # ",
        "#   #",
    ],
    "Y": [
        "#   #",
        " # # ",
        " # # ",
        "  #  ",
        "  #  ",
        "  #  ",
        "  #  ",
    ],
    "Z": [
        "####",
        "   #",
        "  # ",
        "  # ",
        " #  ",
        "#   ",
        "####",
    ],
    "0": [
        " ## ",
        "#  #",
        "# ##",
        "## #",
        "#  #",
        "#  #",
        " ## ",
    ],
    "1": [
        "  # ",
        " ## ",
        "# # ",
        "  # ",
        "  # ",
        "  # ",
        " ###",
    ],
    "2": [
        " ###",
        "#   #",
        "   #",
        "  # ",
        " #  ",
        "#   ",
        "####",
    ],
    "3": [
        " ###",
        "    #",
        "    #",
        " ###",
        "    #",
        "    #",
        " ###",
    ],
    "4": [
        "#  #",
        "#  #",
        "#  #",
        "####",
        "   #",
        "   #",
        "   #",
    ],
    "5": [
        "####",
        "#   ",
        "#   ",
        "### ",
        "   #",
        "   #",
        "### ",
    ],
    "6": [
        " ## ",
        "#   ",
        "#   ",
        "### ",
        "#  #",
        "#  #",
        " ## ",
    ],
    "7": [
        "####",
        "   #",
        "  # ",
        "  # ",
        " #  ",
        " #  ",
        " #  ",
    ],
    "8": [
        " ## ",
        "#  #",
        "#  #",
        " ## ",
        "#  #",
        "#  #",
        " ## ",
    ],
    "9": [
        " ## ",
        "#  #",
        "#  #",
        " ###",
        "   #",
        "   #",
        " ## ",
    ],
    " ": [
        "    ",
        "    ",
        "    ",
        "    ",
        "    ",
        "    ",
        "    ",
    ],
    ",": [
        "    ",
        "    ",
        "    ",
        "    ",
        " ## ",
        " ## ",
        " #  ",
    ],
    ".": [
        "    ",
        "    ",
        "    ",
        "    ",
        " ## ",
        " ## ",
        "    ",
    ],
    "!": [
        " # ",
        " # ",
        " # ",
        " # ",
        " # ",
        "   ",
        " # ",
    ],
    "?": [
        " ###",
        "#   #",
        "    #",
        "  ## ",
        "  #  ",
        "     ",
        "  #  ",
    ],
    "-": [
        "    ",
        "    ",
        "    ",
        "####",
        "    ",
        "    ",
        "    ",
    ],
    ":": [
        "    ",
        " ## ",
        " ## ",
        "    ",
        " ## ",
        " ## ",
        "    ",
    ],
    "'": [
        " #  ",
        " #  ",
        " #  ",
        "    ",
        "    ",
        "    ",
        "    ",
    ],
    "’": [
        " #  ",
        " #  ",
        " #  ",
        "    ",
        "    ",
        "    ",
        "    ",
    ],
    "À": [
        " '  ",
        " ## ",
        "#  #",
        "#  #",
        "####",
        "#  #",
        "#  #",
    ],
    "È": [
        " '  ",
        "####",
        "#   ",
        "### ",
        "#   ",
        "#   ",
        "####",
    ],
    "É": [
        "  ' ",
        "####",
        "#   ",
        "### ",
        "#   ",
        "#   ",
        "####",
    ],
    "Ì": [
        " '  ",
        "###",
        " # ",
        " # ",
        " # ",
        " # ",
        "###",
    ],
    "Ò": [
        " '  ",
        " ## ",
        "#  #",
        "#  #",
        "#  #",
        "#  #",
        " ## ",
    ],
    "Ù": [
        " '  ",
        "#  #",
        "#  #",
        "#  #",
        "#  #",
        "#  #",
        " ## ",
    ],
}


class TextStyle(NamedTuple):
    name: str
    width_ratio: float
    padding_ratio: float
    line_height_factor: float
    scale_multiplier: float
    char_spacing_factor: float
    max_height_ratio: float
    shear: float = 0.0
    stroke_gain: int = 0
    serif: bool = False


TEXT_STYLES: List[TextStyle] = [
    TextStyle(
        name="serif_classic",
        width_ratio=0.68,
        padding_ratio=0.12,
        line_height_factor=1.9,
        scale_multiplier=1.05,
        char_spacing_factor=0.6,
        max_height_ratio=0.62,
        shear=0.05,
        stroke_gain=0,
        serif=True,
    ),
    TextStyle(
        name="elegant_condensed",
        width_ratio=0.55,
        padding_ratio=0.15,
        line_height_factor=1.85,
        scale_multiplier=0.95,
        char_spacing_factor=0.45,
        max_height_ratio=0.58,
        shear=-0.12,
        stroke_gain=0,
        serif=False,
    ),
    TextStyle(
        name="wide_modern",
        width_ratio=0.62,
        padding_ratio=0.18,
        line_height_factor=2.1,
        scale_multiplier=1.1,
        char_spacing_factor=0.65,
        max_height_ratio=0.6,
        shear=0.0,
        stroke_gain=1,
        serif=False,
    ),
    TextStyle(
        name="roman_grand",
        width_ratio=0.75,
        padding_ratio=0.1,
        line_height_factor=2.0,
        scale_multiplier=1.25,
        char_spacing_factor=0.55,
        max_height_ratio=0.56,
        shear=0.02,
        stroke_gain=1,
        serif=True,
    ),
    TextStyle(
        name="noir_bold",
        width_ratio=0.58,
        padding_ratio=0.14,
        line_height_factor=1.7,
        scale_multiplier=1.15,
        char_spacing_factor=0.4,
        max_height_ratio=0.52,
        shear=-0.08,
        stroke_gain=2,
        serif=False,
    ),
    TextStyle(
        name="art_deco",
        width_ratio=0.5,
        padding_ratio=0.17,
        line_height_factor=1.65,
        scale_multiplier=0.9,
        char_spacing_factor=0.35,
        max_height_ratio=0.55,
        shear=0.15,
        stroke_gain=0,
        serif=True,
    ),
]


def choose_text_style(rng: random.Random | None = None) -> TextStyle:
    rng = rng or random
    return rng.choice(TEXT_STYLES)


@dataclass
class TextOverlay:
    path: Path
    width: int
    height: int
    style_name: str
    safe_margin_x: int
    safe_margin_y: int


def _wrap_lines(text: str, max_chars: int) -> List[str]:
    if max_chars <= 1:
        return [c for c in text.replace("\n", "") if c]
    lines: List[str] = []
    for paragraph in text.splitlines():
        paragraph = paragraph.strip()
        if not paragraph:
            lines.append("")
            continue
        words = paragraph.split(" ")
        current = ""
        for word in words:
            if not word:
                continue
            candidate = f"{current} {word}".strip()
            if len(candidate) <= max_chars:
                current = candidate
            else:
                if current:
                    lines.append(current)
                while len(word) > max_chars:
                    lines.append(word[:max_chars])
                    word = word[max_chars:]
                current = word
        if current:
            lines.append(current)
    if not lines:
        lines.append("")
    return lines


def _get_glyph(char: str) -> List[str]:
    return GLYPHS.get(char.upper(), GLYPHS[" "])


def _write_pgm(path: Path, width: int, height: int, pixels: bytearray) -> None:
    with path.open("wb") as fh:
        header = f"P5\n{width} {height}\n255\n".encode("ascii")
        fh.write(header)
        fh.write(pixels)


def _normalize_text(text: str) -> str:
    replacements = {
        "’": "'",
        "‘": "'",
        "´": "'",
        "`": "'",
        "“": '"',
        "”": '"',
        "À": "A'",
        "à": "a'",
        "È": "E'",
        "è": "e'",
        "É": "E'",
        "é": "e'",
        "Ì": "I'",
        "ì": "i'",
        "Ò": "O'",
        "ò": "o'",
        "Ù": "U'",
        "ù": "u'",
    }
    return "".join(replacements.get(ch, ch) for ch in text)


def generate_text_overlay(
    text_path: Path,
    video_width: int,
    video_height: int,
    font_size: int,
    *,
    style: TextStyle | None = None,
    rng: random.Random | None = None,
) -> TextOverlay:
    text = _normalize_text(text_path.read_text(encoding="utf-8")).strip()
    if not text:
        text = " "
    rng = rng or random
    style = style or choose_text_style(rng)
    safe_margin_x = max(40, int(video_width * 0.1))
    safe_margin_y = max(30, int(video_height * 0.1))
    max_overlay_width = max(80, video_width - 2 * safe_margin_x)
    target_width = min(
        max_overlay_width,
        max(80, int(video_width * style.width_ratio)),
    )
    max_overlay_height = max(
        80, min(int(video_height * style.max_height_ratio), video_height - 2 * safe_margin_y)
    )

    def build_layout(scale: int):
        char_width = BASE_WIDTH * scale
        char_height = BASE_HEIGHT * scale
        char_spacing = max(1, int(scale * style.char_spacing_factor))
        max_chars = max(1, (target_width + char_spacing) // (char_width + char_spacing))
        lines = _wrap_lines(text, max_chars)
        padding = max(safe_margin_y // 2, int(video_height * style.padding_ratio))
        line_height = max(char_height + char_spacing, int(font_size * style.line_height_factor))
        total_height = padding * 2 + line_height * len(lines)
        return {
            "lines": lines,
            "char_width": char_width,
            "char_height": char_height,
            "char_spacing": char_spacing,
            "line_height": line_height,
            "padding": padding,
            "total_height": total_height,
        }

    scale = max(1, int((font_size / BASE_HEIGHT) * style.scale_multiplier))
    layout = build_layout(scale)
    while layout["total_height"] > max_overlay_height and scale > 1:
        scale -= 1
        layout = build_layout(scale)

    pixels = bytearray(target_width * layout["total_height"])

    for line_index, line in enumerate(layout["lines"]):
        glyphs = [_get_glyph(ch) for ch in line]
        if glyphs:
            content_width = (
                len(glyphs) * layout["char_width"]
                + (len(glyphs) - 1) * layout["char_spacing"]
            )
        else:
            content_width = 0
        x_cursor = max(0, (target_width - content_width) // 2)
        y_cursor = layout["padding"] + line_index * layout["line_height"]
        for glyph in glyphs:
            for y, row in enumerate(glyph):
                row = row.ljust(BASE_WIDTH)
                for x, cell in enumerate(row):
                    if cell != "#":
                        continue
                    for dy in range(scale):
                        for dx in range(scale + style.stroke_gain):
                            shear_offset = int(style.shear * (y * scale + dy))
                            px = x_cursor + x * scale + dx + shear_offset
                            py = y_cursor + y * scale + dy
                            if style.serif and (y == 0 or y == BASE_HEIGHT - 1):
                                extra = [-1, 0, 1]
                            else:
                                extra = [0]
                            for ex in extra:
                                tx = px + ex
                                if 0 <= tx < target_width and 0 <= py < layout["total_height"]:
                                    pixels[py * target_width + tx] = 255
            x_cursor += layout["char_width"] + layout["char_spacing"]

    tmp = tempfile.NamedTemporaryFile(delete=False, suffix="_text.pgm")
    tmp_path = Path(tmp.name)
    tmp.close()
    _write_pgm(tmp_path, target_width, layout["total_height"], pixels)
    return TextOverlay(
        path=tmp_path,
        width=target_width,
        height=layout["total_height"],
        style_name=style.name,
        safe_margin_x=safe_margin_x,
        safe_margin_y=safe_margin_y,
    )
