"""Render four sample videos pairing local images/audio/text variants."""

from __future__ import annotations

from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from video_generator.render import RenderConfig, execute_render
OUTPUT_DIR = ROOT / "tests" / "assets" / "sample_renders"

ASSETS_DIR = ROOT / "source_material"

SAMPLES = [
    {
        "image": ASSETS_DIR / "premium_photo-1761931962706-6b8da093a35e.avif",
        "audio": ASSETS_DIR / "Paperotta City Tour.mp3",
        "text": "Oscurato ma virale: il paradosso Fabrizio Corona",
    },
    {
        "image": ASSETS_DIR / "premium_photo-1764003928826-5d870c2e7032.avif",
        "audio": ASSETS_DIR / "Paperotta City Tour-2.mp3",
        "text": "Scandalo programmato: quando il buio alimenta i riflettori digitali",
    },
    {
        "image": ASSETS_DIR / "photo-1769372131380-a6cccb922301.avif",
        "audio": ASSETS_DIR / "Pupino di Milano.mp3",
        "text": "Celebrità clandestina: l'algoritmo impazzisce per ciò che censura",
    },
    {
        "image": ASSETS_DIR / "photo-1769631417306-a1da09f42b20.avif",
        "audio": ASSETS_DIR / "Pupino di Milano-2.mp3",
        "text": "Silenzio imposto, eco globale: l'effetto boomerang della notorietà vietata",
    },
]


def convert_image(source: Path, dest: Path) -> None:
    dest.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run(
        [
            "ffmpeg",
            "-y",
            "-i",
            str(source),
            "-frames:v",
            "1",
            str(dest),
        ],
        check=True,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )


def render_samples() -> None:
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    for idx, sample in enumerate(SAMPLES, start=1):
        image = sample["image"]
        audio = sample["audio"]
        text_content = sample["text"]
        if not image.exists():
            raise SystemExit(f"Missing image file: {image}")
        if not audio.exists():
            raise SystemExit(f"Missing audio file: {audio}")
        converted_image = OUTPUT_DIR / f"image_{idx}.png"
        convert_image(image, converted_image)

        text_path = OUTPUT_DIR / f"text_variant_{idx}.txt"
        text_path.write_text(text_content, encoding="utf-8")
        output_path = OUTPUT_DIR / f"sample_{idx}.mp4"
        config = RenderConfig(
            image_path=converted_image,
            text_path=text_path,
            audio_path=audio,
            output_path=output_path,
            video_format="landscape",
        )
        print(f"Rendering sample {idx}: {output_path}")
        execute_render(config)


if __name__ == "__main__":
    render_samples()
