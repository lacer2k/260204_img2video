# Video Generator Prototype

## Overview
- Goal: validate the FFmpeg-only pipeline that turns an image + 500 char max text + MP3/WAV into a 5 s cinematic outro (2 s still frame, 1 s transition, 2 s rolling credits).
- Auto-format: the renderer inspects every source image with `ffprobe` and picks `1920x1080` for landscape media or `1080x1920` for portrait assets. All downstream math (safe-margins, scroll y positions, filters) adapts to the chosen resolution.
- Randomization: every render seeds a fresh `Random` object (`secrets.randbits(64)`), so the selected transition, font style, pixelation magnitude, blur radius, etc., differ per video. The active effect and font name are written into the MP4 metadata (see `comment=effect=…;font_style=…`).

## Inputs
| Field        | Required | Notes |
|--------------|----------|-------|
| `image_path` | ✅ | Local image path **or** `--image-url` pointing to HTTPS/file URLs. FFmpeg scales/crops while preserving SAR and auto-detects orientation. |
| `text_path`  | ✅ | UTF‑8 file or inline `--text-string` (≤500 chars recommended). Accented characters are normalized to ASCII fallbacks (e.g. `è → e'`) to keep the custom bitmap font deterministic. |
| `audio_path` | Optional | Provide an explicit MP3/WAV path, pass `--audio-url` per file remoti (scaricati in temporanei e rimossi a fine job), **or** rely on `--audio-library` (default: `source_material/`) to pick a random track. All audio is trimmed to 5 s, resampled to 48 kHz AAC 192 kbps, and faded out negli ultimi 0.5 s. |
| `format`     | Optional | CLI flag (`landscape`/`portrait`). The auto-orientation override in `execute_render` will supersede this when the image aspect ratio disagrees with the flag. |
| `effect`     | Optional | `fade_to_black`, `grain_dissolve`, `pixelate_dissolve`, `blur_to_black`, `zoom_out_fade`, `slide_out`, or `random` (default). |
| `font_file`  | Optional | Future override hook; omitted in the current prototype because text is rendered via bitmap glyphs. |

## Timeline
```
0s – 2s   Still image (scaled/cropped, SAR=1)
2s – 3s   Transition effect (random or forced via --effect)
3s – 5s   Credits scroll: pre-rendered bitmap overlay on pure black background
```

## Transitions (2 s → 3 s)
- **fade_to_black**: `fade=t=out:st=2:d=1`.
- **grain_dissolve**: luminance noise ramps from 0 → ~100 via `geq` before fading to black.
- **pixelate_dissolve**: time-aware `scale=w='iw/(1+α*(block-1))'` that grows the mosaic blocks before the fade.
- **blur_to_black**: gaussian blur radius grows to ~50px while simultaneously fading out.
- **zoom_out_fade**: uses `zoompan` with a frame-count–based easing, shrinking the image to ~50% before the blackout.
- **slide_out**: renders a black backing layer and eases the still image off-screen along a random axis.

Each effect enforces a 30 fps cadence, clamps to the 2 → 3 s window, and ends with the black background ready for text.

## Text Overlay
- Bitmap glyph grid (5×7 cells scaled up per style) rendered into a temporary `.pgm`.
- Six “font styles” (serif_classic, elegant_condensed, wide_modern, roman_grand, noir_bold, art_deco) tweak width ratios, serifs, shearing, and line heights.
- Safe-area margins: ≥10 % of width/height; overlay width ≤80 % of the frame; automatic wrapping keeps words inside the column.
- Scroll path: starts near the lower safe zone and travels only as much as needed to keep the block visible ≈70 % of the 3–5 s window, so text stays legible.

## CLI Usage
```bash
python3 -m video_generator.cli \
  --image-url https://example.com/photo.jpg \   # oppure --image /local/file.png
  --text-string "Oscurato ma virale: il paradosso Fabrizio Corona" \  # oppure --text file.txt
  --audio-url https://cdn.example.com/score.mp3 \  # oppure --audio file locale; random se omesso
  --format landscape \  # hint, verrà corretto se l'immagine è portrait
  --effect random \
  --output out.mp4
```
- Exit status `0` → success; on FFmpeg failures the CLI prints the reason after three retries.
- Metadata check: `ffprobe -v error -show_entries format=tags=comment -of default=nw=1:nk=1 out.mp4`.

## Sample Renderer
`python3 scripts/render_samples.py`
- Converts the four AVIF test images from `source_material/` into PNGs under `tests/assets/sample_renders/`.
- Writes the four Italian taglines (Corona / Scandalo / Celebrità / Silenzio) into per-sample text files.
- Generates four MP4s (`sample_1.mp4` … `sample_4.mp4`) showcasing random fonts + effects. Portrait assets yield 1080×1920 outputs automatically.

## Tests
1. `python3 -m unittest tests.test_command_builder`
   - Validates that `build_ffmpeg_command` wires the expected filter graph (fade clauses, alphamerge, metadata).
2. `python3 -m unittest tests.test_cli_integration`
   - Synthesizes media, runs the CLI, ensures duration ≈5 s and metadata comment contains both effect + font style.
3. `python3 scripts/render_samples.py`
   - Smoke test across real AVIF/MP3 pairs, useful for manual QA of fonts, transitions, and orientation switching.

## Troubleshooting
- **Text clamps too close to the edge** ⇒ ensure the input text file does not exceed 500 chars and that you’re looking at the latest render (safe-margin logic already enforces ≥10 % padding).
- **No font variety** ⇒ remember the RNG is seeded once per process; re-run the CLI (not via una REPL persistente) or controlla i metadata per il campo `font_style`.
- **Remote download fallisce** ⇒ il CLI salva i file in temporanei. Assicurati che l'URL sia accessibile e che `ffmpeg` supporti il formato dell'immagine scaricata.
- **“No such filter” FFmpeg errors** ⇒ usually indicates an outdated FFmpeg build missing `zoompan`/`blend`. Install FFmpeg ≥ 6.0 with the standard filter set (Homebrew 8.0.1_2 is known-good).

## Operational / API Integration
- **Download handling**: sia `--image-url` sia `--audio-url` sfruttano `urllib` e salvano l’asset in un file temporaneo registrato in un `ExitStack`, così viene eliminato automaticamente dopo il render. Nessun asset remoto rimane persistente nel filesystem del worker.
- **Retry semantics**: `execute_render` mantiene tre tentativi sull’intera pipeline FFmpeg. Se il download remoto fallisce la CLI abortisce immediatamente con un errore descrittivo; basta rilanciare il job/API call perché ogni run ripete il download in un nuovo temp file.
- **Uso via API**: lo spec `POST /generate-video` resta invariato. Il worker HTTP può semplicemente:
  1. Ricevere `image_url`, `text`, `audio_mode/audio_file` dal payload.
  2. Per ogni URL creare un file temporaneo (puoi riutilizzare `_download_remote_asset` del CLI).
  3. Preparare `RenderConfig` con i path (temporanei o locali) e chiamare `execute_render`.
  4. Caricare `output_path` su R2/S3 e restituire il JSON con `video_url`, `effect_used`, `audio_used`, `render_time_ms`.
- **Fallback audio library**: nell’API puoi usare `audio_mode=random_file` per lasciare che il worker selezioni automaticamente una traccia locale (come fa il CLI quando ometti `--audio`/`--audio-url`). Basta puntare `--audio-library` (o la configurazione equivalente nel worker) a una cartella con MP3/WAV pronti.

### FastAPI handler di esempio
```python
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, HttpUrl
from pathlib import Path
import tempfile, time

from video_generator.cli import (
    _download_remote_asset,
    _write_temp_text,
    _select_audio_track,
    DEFAULT_AUDIO_LIBRARY,
)
from video_generator.render import RenderConfig, execute_render, RenderError

app = FastAPI()
OUTPUT_ROOT = Path("/data/renders")

class GeneratePayload(BaseModel):
    image_url: HttpUrl
    text: str
    audio_url: HttpUrl | None = None
    format: str = "landscape"
    effect: str = "random"

@app.post("/generate-video")
def generate_video(payload: GeneratePayload):
    started = time.perf_counter()
    with tempfile.TemporaryDirectory() as tmpdir:
        image = _download_remote_asset(str(payload.image_url))
        text_path = _write_temp_text(payload.text)
        audio = (
            _download_remote_asset(str(payload.audio_url))
            if payload.audio_url
            else _select_audio_track(DEFAULT_AUDIO_LIBRARY)
        )
        output = OUTPUT_ROOT / f"render_{int(time.time()*1000)}.mp4"
        output.parent.mkdir(parents=True, exist_ok=True)
        config = RenderConfig(
            image_path=Path(image),
            text_path=Path(text_path),
            audio_path=Path(audio),
            output_path=output,
            video_format=payload.format,
            effect=payload.effect,
        )
        try:
            execute_render(config)
        except RenderError as exc:
            raise HTTPException(status_code=400, detail=str(exc))
    return {
        "video_url": f"https://cdn.example.com/{output.name}",
        "effect_used": payload.effect,
        "audio_used": Path(audio).name,
        "duration": 5.0,
        "render_time_ms": int((time.perf_counter() - started) * 1000),
    }
```
Sostituisci `OUTPUT_ROOT`/upload con il tuo storage (R2/S3) e, in produzione, esegui il render in un worker asincrono/queued per non bloccare il thread HTTP.
