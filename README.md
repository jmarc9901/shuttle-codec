# Shuttle Codec

**A modern, elegant, and powerful GUI for FFmpeg** — Convert videos without writing a single command.

<p align="center">
  <img src="logo.png" alt="Shuttle Codec Logo" width="128"/>
</p>

<p align="center">
  <a href="https://github.com/jmarc9901/shuttle-codec/blob/main/LICENSE">
    <img src="https://img.shields.io/badge/license-Apache%202.0-blue.svg" alt="License">
  </a>
  <a href="https://www.python.org/downloads/">
    <img src="https://img.shields.io/badge/python-3.10%2B-blue" alt="Python">
  </a>
  <a href="https://github.com/jmarc9901/shuttle-codec/actions">
    <img src="https://img.shields.io/github/actions/workflow/status/jmarc9901/shuttle-codec/ci.yml?branch=main&label=CI" alt="CI">
  </a>
  <a href="https://github.com/jmarc9901/shuttle-codec">
    <img src="https://img.shields.io/github/stars/jmarc9901/shuttle-codec?style=flat&label=Stars" alt="Stars">
  </a>
  <a href="https://github.com/jmarc9901/shuttle-codec/releases">
    <img src="https://img.shields.io/github/v/release/jmarc9901/shuttle-codec" alt="Release">
  </a>
  <a href="https://github.com/jmarc9901/shuttle-codec/blob/main/CONTRIBUTING.md">
    <img src="https://img.shields.io/badge/contributions-welcome-brightgreen" alt="Contributions">
  </a>
  <a href="https://github.com/jmarc9901/shuttle-codec/actions/workflows/codeql.yml">
    <img src="https://img.shields.io/github/actions/workflow/status/jmarc9901/shuttle-codec/codeql.yml?branch=main&label=CodeQL" alt="CodeQL">
  </a>
</p>

<p align="center">
  <a href="README.es.md">🇪🇸 Español</a>
</p>

> Drag & drop any video, audio or image file to convert. Batch processing, NVENC/AMF/QSV hardware acceleration (with automatic CPU fallback), AV1/ProRes/Opus output, video trimming, GIF conversion, image and single-frame export, target-size compression, audio extraction, web-ready faststart, loudness normalization, metadata stripping and a **full headless CLI**. Catppuccin Mocha dark theme. Responsive interface adapts to any screen size.

---

## Screenshots

<p align="center">
  <img src="screenshot.png" alt="Shuttle Codec main window" width="800"/>
  <br/>
  <em>Simple mode with live preview, file info, presets and output estimate</em>
</p>

<p align="center">
  <img src="docs/demo.gif" alt="Shuttle Codec demo" width="800"/>
  <br/>
  <em>Simple mode → Presets → Expert mode → Language switch</em>
</p>

---

## Features

### User-Friendly
- **Simple/Expert Mode**: Simple mode by default (format only), toggle for advanced options
- **Drag & Drop**: Supports multiple files at once
- **Keyboard Shortcuts**: Ctrl+O (open), Ctrl+E (convert), Ctrl+Q (quit), Delete (remove)
- **Auto-detection**: Analyzes codec and resolution on file load, suggests optimal settings
- **Live Preview**: A thumbnail of the loaded video appears in the info panel
- **Info Panel**: Codecs, resolution, FPS, audio layout, size, and duration always visible
- **Responsive**: Adapts to any window size with automatic scrolling
- **🌐 Internationalization**: Spanish and English UI, switchable from the header

### Powerful
- **Video Conversion**: MP4 (H.264/H.265/**AV1**), MKV (H.264/H.265), AVI, MOV (H.264/**ProRes**), WebM (VP9/**AV1**), **GIF**
- **Audio Conversion**: MP3, AAC, WAV, FLAC, OGG, M4A, WMA, **Opus**, **ALAC**, **AIFF**, **AC3**
- **Extract Audio**: Pull the audio track out of any video (MP3, AAC, Opus, FLAC, …)
- **Image Conversion**: PNG, JPG, WebP, BMP, TIFF with quality and Lanczos resizing
- **Frame Export**: Save a single frame of a video as an image at any timestamp
- **Target Size**: "Compress this to 25 MB" — the bitrate is computed for you
- **Batch Processing**: Convert multiple files with the same settings; choose an output folder and never overwrite a file (unique names are generated automatically)
- **Headless CLI**: Script every conversion, probe files as JSON, list formats/presets and diagnose the environment — no Qt or display required
- **Web-Ready MP4**: `+faststart` moves the index to the front so browsers can start playing before the download finishes
- **Privacy Controls**: Strip container metadata and chapters with one checkbox
- **Audio Normalization**: EBU R128 loudness normalization (`-16 LUFS`) for consistent volume
- **Stream Copy**: Remux the video track without re-encoding for instant, lossless container changes
- **GIF Conversion**: Optimized GIFs with palette optimization (palettegen + paletteuse)
- **Video Trimming**: Select start and end points to cut specific segments
- **Hardware Acceleration**: Auto-detects NVENC (NVIDIA), AMF (AMD), or QSV (Intel), supports **AV1 hardware encoding** where available, and **retries on the CPU automatically** if the GPU encoder fails at runtime
- **Hardware Decoding**: Optional GPU decoding for supported codecs
- **Shut Down When Done**: Unattended batch jobs, with a cancellable 60-second countdown
- **Fine Control**: CRF, encoding preset, resolution, FPS, audio codec/bitrate, sample rate, channels, and more

### Informative
- **ETA & Speed**: Estimated time remaining and speed during conversion
- **File Info**: Codecs, resolution, FPS, audio layout, bitrate, duration on load
- **Size Estimate**: Live `≈ MB` forecast that follows your settings
- **Actionable Errors**: The last FFmpeg lines are shown when a conversion fails, not a generic message
- **Open Output Folder**: Jump straight to the result after a single file or a batch
- **Persistence**: Remembers window size/position, language, last settings, output folder and the batch queue
- **Detailed Log**: Complete record of all operations, including the exact FFmpeg command
- **One-Click Bug Report**: 🐞 button opens a GitHub issue pre-filled with diagnostics

---

## Quick Start

### Option 1: Download (Recommended)
1. Go to the [latest release](https://github.com/jmarc9901/shuttle-codec/releases/latest)
2. Download the installer (`shuttle-codec-<version>-setup.exe`) or the portable
   `shuttle-codec.exe`
3. Run it — FFmpeg is already included

Every release publishes `SHA256SUMS.txt` so you can verify the download.

### Option 2: Run from Source

```bash
# Clone
git clone https://github.com/jmarc9901/shuttle-codec.git
cd shuttle-codec

# Install dependencies
pip install -r requirements.txt

# Download FFmpeg (first time only)
python download_ffmpeg.py

# Run the GUI
python -m src.main

# Or use the headless CLI (no Qt/display needed)
python -m src.cli --version
python -m src.cli convert clip.mp4 --preset youtube_1080p
python -m src.cli probe clip.mp4 --json
```

After `pip install -e .`, the same commands are available as `shuttle-codec`:

```bash
shuttle-codec convert clip.mp4 --format av1 --resolution 1080p -d out/
shuttle-codec convert *.mov --preset web_720p -j 4
shuttle-codec formats
shuttle-codec doctor
```

See the [CLI reference](docs/CLI.md) for every option.

### Build Executable

```bash
python download_ffmpeg.py
pip install -e ".[build]"   # pyinstaller + pillow
python build_exe.py
```

The executable will be at `dist/shuttle-codec.exe`.

A Windows installer can be built with [Inno Setup](https://jrsoftware.org/isinfo.php):

```bash
iscc installer/shuttle-codec.iss /DMyAppVersion=2.0.0
```

---

## Documentation

| Document | Contents |
|----------|----------|
| [User guide](docs/USER_GUIDE.md) ([es](docs/USER_GUIDE.es.md)) | Every feature, step by step |
| [CLI reference](docs/CLI.md) ([es](docs/CLI.es.md)) | Headless conversions, JSON output, automation recipes |
| [Troubleshooting & FAQ](docs/TROUBLESHOOTING.md) ([es](docs/TROUBLESHOOTING.es.md)) | Common problems, supported formats, privacy |
| [Architecture](docs/ARCHITECTURE.md) | Module map, threading model, invariants, how to extend |
| [Market analysis](docs/MARKET_ANALYSIS.md) | Competitive landscape and product roadmap (Spanish) |
| [Releasing](docs/RELEASING.md) | Release process, code signing, FFmpeg pinning |
| [Third-party notices](THIRD_PARTY_NOTICES.md) | Bundled FFmpeg/Qt licenses and what a release must ship |
| [CHANGELOG](CHANGELOG.md) | Version history |

---

## Tech Stack

| Layer | Technology |
|-------|-----------|
| Language | Python 3.10+ |
| GUI | PyQt5 |
| CLI | argparse (Qt-free, scriptable) |
| Video Engine | FFmpeg (bundled) |
| Packaging | PyInstaller |
| Theme | Catppuccin Mocha |
| Testing | pytest, unittest.mock + real FFmpeg integration runs |

---

## What's new in v2.0.0

> v2.0.0 is the **competitive edition**: the same one-click GUI, now with a
> complete headless CLI, modern codecs, web/streaming and privacy controls, a
> more robust engine pipeline and a much deeper test suite.

### ✨ Added
- **Headless CLI** (`shuttle-codec` or `python -m src.cli`): convert one or many
  files, `--preset`, `--format`, `--dry-run`, parallel batches with `-j`,
  `probe --json`, `formats`, `presets`, `doctor` and `--lang en|es`. It imports
  no Qt, so it runs on servers and CI runners without a display.
- **AV1 output**: MP4 and WebM via SVT-AV1, with AV1 hardware encoding
  (NVENC/AMF/QSV) when available and automatic CPU fallback.
- **Apple ProRes 422 HQ** in MOV for editing and mastering workflows.
- **New audio formats**: Opus, ALAC, AIFF and AC3, plus **MKV (H.265)**.
- **Web-ready MP4/MOV**: `+faststart` is on by default for MP4 presets and
  available as a checkbox and CLI flag.
- **Privacy controls**: optional metadata/chapter stripping
  (`-map_metadata -1`) in every media mode.
- **Loudness normalization**: EBU R128 `-16 LUFS` for video and audio outputs.
- **Stream copy**: remux the video track without re-encoding; audio copy stays
  container-aware.
- **Hardware decoding**: optional `-hwaccel auto` for supported codecs.
- **Audio controls**: codec, bitrate, sample rate and mono/stereo for video,
  audio-only and extraction modes.
- **Live thumbnail** of the loaded video in the info panel.
- **Batch output folder** with collision-free names and an **Open output
  folder** button after single or batch conversions.
- **New presets**: TikTok and Web 720p (10 presets total).

### ⚡ Improved
- **Machine-readable progress**: FFmpeg `-progress pipe:1` on stdout, with the
  legacy `time=` stderr parser as a fallback. Percentages are monotonic, ETA
  updates are throttled and a failed job never reports 100 %.
- **Better failure messages**: the last FFmpeg stderr lines are preserved and
  the GUI/CLI shows the final four instead of a generic error.
- **More accurate estimates**: AV1/ProRes bits-per-pixel models, source-size
  estimate for stream copy, and no CRF scaling for ProRes.
- **Richer file summary**: FPS and audio sample rate/channel layout are exposed
  in the info panel and `shuttle-codec probe`.

### 🐛 Fixed
- **Unreadable completion dialog**: dialogs, tooltips and menus now follow the
  dark theme through both the stylesheet and the application palette.
- **AMF quality was ignored**: `h264_amf`/`hevc_amf` now apply the CRF slider via
  `-rc cqp -qp_i/-qp_p`.
- **CPU fallback command** is rewritten in place, so no option ends up after the
  output path.

### 🚀 Distribution & quality
- **338 tests** with an enforced 80 % coverage floor; `ruff` clean on the whole
  tree (security rules included), `mypy --strict` clean on `src/`, CodeQL,
  weekly `pip-audit` and Dependabot.
- **Real FFmpeg integration tests** for the GUI engine and the CLI, skipped when
  no usable binary is present.
- Windows installer, macOS zip and best-effort Linux AppImage, plus SHA-256
  checksums and SLSA build provenance.

### 📚 Documentation
- New [CLI reference](docs/CLI.md) and [market analysis](docs/MARKET_ANALYSIS.md),
  with the user guide, FAQ and architecture updated in English and Spanish.

> Older releases: see [CHANGELOG.md](CHANGELOG.md).

---

## Development

```bash
pip install -e ".[dev]"

python -m pytest tests/ -v                          # 338 tests
python -m pytest tests/ --cov=src --cov-report=term # coverage (floor: 80%)
ruff check .                                        # lint (security rules included)
mypy src/                                           # strict type check
```

Install the hooks to run the same checks before every commit:

```bash
pip install pre-commit && pre-commit install
```

`tests/test_ffmpeg_integration.py` runs real conversions on synthetic clips and
skips itself when FFmpeg is unavailable, so the suite stays green everywhere.

---

## Project Structure

```
shuttle-codec/
├── src/
│   ├── __init__.py
│   ├── main.py               # GUI entry point
│   ├── cli.py                # Headless CLI (Qt-free)
│   ├── app.py                # Main window (PyQt5) + orchestration
│   ├── workers.py            # QThread conversion worker + batch manager
│   ├── ffmpeg_handler.py     # FFmpeg/FFprobe command building & execution
│   ├── ffmpeg_downloader.py  # Bundled vs system binary discovery
│   ├── presets.py            # Use-case presets + resolution map
│   ├── theme.py              # Catppuccin Mocha palette & stylesheet
│   ├── utils.py              # Icon path, time/size formatting helpers
│   ├── diagnostics.py        # Bug-report text and pre-filled issue URL
│   └── i18n.py               # ES/EN translations
├── tests/
│   ├── test_app_smoke.py        # headless UI wiring (skipped without Qt)
│   ├── test_cli.py              # CLI parsing, dry-run, JSON and real runs
│   ├── test_engine_features.py  # codecs, command flags, progress, thumbnails
│   ├── test_ffmpeg_handler.py   # commands, formats, hardware, trim, audio, images
│   ├── test_ffmpeg_integration.py # real FFmpeg runs (skipped without FFmpeg)
│   ├── test_project_consistency.py # version, translations, docs links
│   ├── test_ffmpeg_downloader.py
│   ├── test_download_ffmpeg.py  # archive extraction safety & integrity
│   ├── test_diagnostics.py      # report assembly
│   ├── test_workers.py          # batch manager & CPU fallback
│   ├── test_presets.py
│   ├── test_theme.py
│   ├── test_utils.py
│   └── test_i18n.py
├── installer/               # Inno Setup script (Windows installer)
├── docs/                    # User guide, CLI, FAQ, architecture, market analysis
├── resources/bin/           # Bundled FFmpeg binaries
├── download_ffmpeg.py       # FFmpeg downloader (with optional hash pinning)
├── build_exe.py             # PyInstaller builder
├── pyproject.toml
└── requirements.txt
```

---

## License

Apache 2.0 — With attribution and patent protection.

---

<p align="center">
  <b>Shuttle Codec</b> — Made by <a href="https://github.com/jmarc9901">@jmarc9901</a>
</p>
