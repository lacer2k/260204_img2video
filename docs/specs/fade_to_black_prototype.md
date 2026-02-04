# Fade-to-Black Prototype Spec

## Goal
Validate the FFmpeg-based pipeline by generating a full 5-second video from image + text + audio using a single transition effect (fade_to_black).

## Inputs
- `image_path`: required JPG/PNG, any size. Script scales to requested format.
- `text_path`: required UTF-8 text file (<=500 chars) consumed by FFmpeg `drawtext`.
- `audio_path`: required MP3/WAV trimmed to 5s via FFmpeg.
- `format`: `landscape` (`1920x1080`) or `portrait` (`1080x1920`).
- `output_path`: required mp4 path.

## Behavior
1. Normalize media:
   - Scale image to target resolution, `setsar=1`.
   - Convert/trim audio to 5s AAC 192 kbps, fade-out last 0.5s.
2. Apply una transizione fra 2s e 3s:
   - L'opzione `--effect` del CLI permette di forzare `fade_to_black`, `grain_dissolve`, `pixelate_dissolve`, `blur_to_black`, `zoom_out_fade`.
   - Con il default `--effect random` il worker sceglie uniformemente un effetto e registra il nome nei metadata.
3. Render credits-style scroll da 3s a 5s:
   - Because the bundled FFmpeg build lacks `drawtext`, the script pre-renders text into a grayscale bitmap derived from multiple 5x7 glyph “styles”. Each render randomly selects a style profile (serif_classic, elegant_condensed, wide_modern) that tweaks width ratio, spacing, and scaling so the typography feels less repetitive.
   - Safe-area guarantees: overlay width capped at ≤70 % of frame and vertically padded so the block never touches the edges; long words are wrapped automatically.
   - Scroll expression moves the block from the lower safe-area to the upper safe-area over ~2.4 s, meaning the text lingers within the frame for most of the 3‑5 s window (slower and more legible than the initial spec).
4. Embed metadata: il commento ora è `effect=<effect_name>;font_style=<style_name>` per analytics/debugging.
5. Robustezza: `execute_render` ritenta automaticamente l'esecuzione FFmpeg fino a 3 volte prima di fallire definitivamente (rigenera ogni volta l'overlay per evitare file corrotti).
6. Fail fast with descriptive errors when inputs missing or FFmpeg exits non-zero.

## CLI
`python -m video_generator.cli --image path --text path --audio path --format landscape --output out.mp4 [--effect random|fade_to_black|grain_dissolve|pixelate_dissolve|blur_to_black|zoom_out_fade]`

## Tests
1. **Command assembly**: given sample inputs, build expected FFmpeg filter graph snippet.
2. **End-to-end render smoke**: generate synthetic image/audio/text, run CLI, assert mp4 exists, duration ~5s (FFprobe via FFmpeg) and metadata comment contains `effect=fade_to_black`.

## Acceptance Criteria
- Script executes without manual FFmpeg calls.
- Output video matches 5s duration ±0.05s.
- Only fade_to_black implemented but code structured to add more effects later.

## Sample Renders
- Run `python3 scripts/render_samples.py` to generate four demo outputs in `tests/assets/sample_renders/`.
- Each sample pairs one of the `.avif` images with a distinct MP3 track and text variant:
  1. *Oscurato ma virale: il paradosso Fabrizio Corona*
  2. *Scandalo programmato: quando il buio alimenta i riflettori digitali*
  3. *Celebrità clandestina: l'algoritmo impazzisce per ciò che censura*
  4. *Silenzio imposto, eco globale: l'effetto boomerang della notorietà vietata*
- The script auto-converts the source images to PNG (ffmpeg) before feeding them to the renderer so the `-loop 1` workflow keeps working even for AVIF inputs.
