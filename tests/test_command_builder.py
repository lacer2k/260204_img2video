import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from video_generator.render import EFFECTS, RenderConfig, build_ffmpeg_command
from video_generator.text_overlay import TextOverlay


class CommandBuilderTest(unittest.TestCase):
    def test_build_command_includes_expected_filters(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            image = tmp_path / "image.png"
            text = tmp_path / "text.txt"
            audio = tmp_path / "audio.wav"
            output = tmp_path / "out.mp4"
            for file in (image, text, audio):
                file.write_bytes(b"test")

            config = RenderConfig(
                image_path=image,
                text_path=text,
                audio_path=audio,
                output_path=output,
                video_format="landscape",
            )
            overlay_file = tmp_path / "overlay.pgm"
            overlay_file.write_bytes(b"P5\n1 1\n255\n\x00")
            overlay = TextOverlay(
                path=overlay_file,
                width=1,
                height=1,
                style_name="test_style",
                safe_margin_x=40,
                safe_margin_y=40,
            )

            effect = EFFECTS["fade_to_black"]
            command = build_ffmpeg_command(config, overlay, effect)
            joined = " ".join(command)

            self.assertIn("-filter_complex", command)
            self.assertIn("fade=t=out:st=2:d=1", joined)
            self.assertIn("alphamerge", joined)
            self.assertIn("crop=1920:1080", joined)
            self.assertIn("force_original_aspect_ratio=increase", joined)
            self.assertIn("-metadata", command)
            self.assertIn("comment=effect=fade_to_black;font_style=", joined)
            self.assertEqual(command[-1], str(config.output_path))


if __name__ == "__main__":
    unittest.main()
