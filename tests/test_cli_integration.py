import json
import math
import os
import struct
import subprocess
import sys
import unittest
import wave
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))


class CLITest(unittest.TestCase):
    def create_test_image(self, path: Path) -> None:
        subprocess.run(
            [
                "ffmpeg",
                "-y",
                "-f",
                "lavfi",
                "-i",
                "color=c=navy:s=640x360",
                "-frames:v",
                "1",
                str(path),
            ],
            check=True,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )

    def create_test_audio(self, path: Path, duration: float = 6.0) -> None:
        sample_rate = 48_000
        total_frames = int(sample_rate * duration)
        amplitude = 0.3
        freq = 440
        with wave.open(str(path), "w") as wav:
            wav.setnchannels(1)
            wav.setsampwidth(2)
            wav.setframerate(sample_rate)
            frames = bytearray()
            for i in range(total_frames):
                value = int(
                    amplitude
                    * 32767
                    * math.sin(2 * math.pi * freq * i / sample_rate)
                )
                frames.extend(struct.pack("<h", value))
            wav.writeframes(frames)

    def create_test_text(self, path: Path) -> None:
        path.write_text(
            "PROTOTYPE\nFade to black validation\nLine three with more detail."
        )

    def run_ffprobe(self, path: Path) -> dict:
        result = subprocess.run(
            [
                "ffprobe",
                "-v",
                "error",
                "-show_entries",
                "format=duration:format_tags=comment",
                "-of",
                "json",
                str(path),
            ],
            capture_output=True,
            check=True,
            text=True,
        )
        return json.loads(result.stdout)

    def test_cli_produces_video(self):
        tmp_path = Path("tests/assets/run")
        if tmp_path.exists():
            for item in tmp_path.iterdir():
                if item.is_file():
                    item.unlink()
        else:
            tmp_path.mkdir(parents=True)

        image = tmp_path / "image.ppm"
        audio = tmp_path / "audio.wav"
        text = tmp_path / "text.txt"
        output = tmp_path / "out.mp4"

        self.create_test_image(image)
        self.create_test_audio(audio)
        self.create_test_text(text)

        cmd = [
            sys.executable,
            "-m",
            "video_generator.cli",
            "--image",
            str(image),
            "--text",
            str(text),
            "--audio",
            str(audio),
            "--format",
            "landscape",
            "--output",
            str(output),
        ]
        env = {**dict(os.environ), "PYTHONPATH": str(SRC)}
        subprocess.run(cmd, check=True, env=env)

        self.assertTrue(output.exists())

        metadata = self.run_ffprobe(output)
        duration = float(metadata["format"]["duration"])
        comment = metadata["format"].get("tags", {}).get("comment", "")

        self.assertAlmostEqual(duration, 5.0, delta=0.1)
        self.assertTrue(comment.startswith("effect="))
        self.assertIn(";font_style=", comment)


if __name__ == "__main__":
    unittest.main()
