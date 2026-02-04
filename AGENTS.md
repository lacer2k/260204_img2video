# AGENTS.md

This file provides guidance to WARP (warp.dev) when working with code in this repository.

## Project Overview

FFmpeg-based video generator that creates 5-second cinematic videos from image + text + audio inputs. Produces a 2s still frame, 1s transition effect, and 2s rolling text credits. Auto-detects image orientation (landscape/portrait) and adapts resolution (1920×1080 or 1080×1920).

## Build and Test Commands

```bash
# Run all tests (quiet mode configured in pyproject.toml)
python3 -m pytest

# Run a specific test file
python3 -m pytest tests/test_command_builder.py

# Run a specific test
python3 -m pytest tests/test_cli_integration.py::CLITest::test_cli_produces_video

# Alternative: run via unittest
python3 -m unittest tests.test_command_builder
python3 -m unittest tests.test_cli_integration
```

**Install dev dependencies**: `pip install -e ".[dev]"`

**Generate sample renders** (requires source_material assets): `python3 scripts/render_samples.py`

## CLI Usage

```bash
python3 -m video_generator.cli \
  --image path/to/image.png \          # or --image-url https://...
  --text path/to/text.txt \            # or --text-string "inline text"
  --output out.mp4 \
  --format landscape \                 # optional, auto-detected from image
  --effect random                      # fade_to_black|grain_dissolve|pixelate_dissolve|blur_to_black|zoom_out_fade|slide_out|random
# Audio: --audio path or --audio-url; if omitted, picks random track from source_material/
```

## Architecture

### Pipeline Flow
1. **cli.py** parses args, handles remote asset downloads (temp files auto-cleaned), resolves audio fallback
2. **render.py** `execute_render()` → detects image orientation → generates text overlay → selects effect → builds FFmpeg command → runs with 3 retry attempts
3. **text_overlay.py** renders text into a `.pgm` bitmap using a custom 5×7 glyph system (no external fonts required)

### Effect System (`render.py`)
- Effects are registered in `EFFECTS` dict as `TransitionEffect(name, build_fn)` dataclasses
- Each `build_fn(input_label, output_label, width, height, rng)` returns an FFmpeg filter string
- Effect selection: explicit via `--effect` flag or random via seeded RNG
- All effects operate in the 2s→3s window and end with fade to black at 30fps

### Text Overlay System (`text_overlay.py`)
- Six `TextStyle` presets control typography (width ratio, spacing, shear, serifs, stroke weight)
- `generate_text_overlay()` wraps text, scales glyphs, renders to PGM, returns `TextOverlay` with positioning data
- Safe margins (≥10% of frame) prevent text from touching edges
- Accented characters normalized to ASCII fallbacks (è→e') for deterministic rendering

### Randomization
- Each render seeds `random.Random(secrets.randbits(64))` for reproducible but varied outputs
- Effect name and font style written to MP4 metadata: `comment=effect=<name>;font_style=<style>`

## Key Files

- `src/video_generator/render.py` - Core rendering logic, FFmpeg command builder, effect implementations
- `src/video_generator/cli.py` - Entry point, arg parsing, remote asset handling
- `src/video_generator/text_overlay.py` - Bitmap text rendering with glyph definitions and style presets
- `docs/specs/video_generator_pipeline.md` - Full specification including API integration example

## Requirements

- Python ≥3.11
- FFmpeg ≥6.0 with standard filters (zoompan, blend, geq)
- pytest for dev testing
