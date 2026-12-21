# Architecture

How Shuttle Codec is put together, why the modules are split the way they are,
and where to add things. Written for contributors; the user-facing docs live in
[USER_GUIDE.md](USER_GUIDE.md).

## Layers

```
        ┌──────────────────────────────────────────┐
        │ src/main.py                              │  GUI bootstrap (HiDPI, QApplication)
        │ src/cli.py                               │  headless CLI (argparse, no Qt)
        ├──────────────────────────────────────────┤
        │ src/app.py       MainWindow              │  UI + orchestration
        │ src/theme.py     palette + stylesheet    │
        │ src/i18n.py      ES/EN strings           │
        │ src/presets.py   use-case presets        │
        ├──────────────────────────────────────────┤
        │ src/workers.py   ConversionThread        │  QThread + batch manager
        │                  BatchConversionManager  │
        ├──────────────────────────────────────────┤
        │ src/ffmpeg_handler.py   FFmpegHandler    │  command building + execution
        │ src/ffmpeg_downloader.py  binary lookup  │
        ├──────────────────────────────────────────┤
        │ src/utils.py                             │  helpers with no Qt/FFmpeg state
        │ src/diagnostics.py   bug-report text     │
        └──────────────────────────────────────────┘
```

The rule of thumb: **no FFmpeg knowledge in the UI and no Qt in the FFmpeg
layer.** `FFmpegHandler` never imports PyQt5; `cli.py`, `diagnostics.py` and
`presets.py` are pure data/functions. That is what makes the whole command
surface testable without a display, and what lets the CLI run on servers with no
Qt installed. The GUI is imported lazily by `cli.py` only when it is launched
with no arguments.

## Threading model

- The GUI thread never blocks on a conversion: `MainWindow._run_conversion_thread`
  builds the command, then hands it to `ConversionThread` (a `QThread`).
- `ConversionThread.run()` calls `FFmpegHandler.start_conversion()`, which spawns
  FFmpeg with **both pipes open**. A daemon reader consumes `-progress pipe:1`
  from stdout (machine-readable `key=value` blocks) and a second daemon reader
  drains stderr for the duration, errors and the legacy `time=` fallback.
  Reading both pipes on separate threads keeps the UI responsive and prevents
  the encoder from blocking on a full pipe.
- Results come back as Qt signals (`progress`, `eta_update`, `log`,
  `conversion_done`). The custom completion signal is named `conversion_done` on
  purpose: overriding `QThread.finished` is a classic PyQt footgun.
- `BatchConversionManager` runs the queue sequentially, one `ConversionThread` per
  item. `cancel()` cancels the in-flight FFmpeg process, drains the queue and
  resets the index; the late `conversion_done` of the cancelled item is handled
  without reporting a completed batch.
- The CLI has no Qt threads: it runs jobs sequentially or in a
  `ThreadPoolExecutor` (`-j`), and **each job gets its own `FFmpegHandler`** and
  process, so parallel conversions share no mutable state.
- Closing the window during a conversion asks for confirmation, cancels, and
  joins the worker (`wait()`) before the process exits.

## Anatomy of a conversion

1. **Load.** `MainWindow.load_file()` probes the input once
   (`FFmpegHandler.get_media_info`) and derives everything else — codecs,
   resolution, duration, size, FPS, audio layout — from that single ffprobe
   result. The result is cached by `(path, mtime, size)`, so re-probing the same
   file is free. The window then decides the mode: `video`, `audio` (no video
   stream), `image` (still image) or `extract_audio` (explicit toggle). A small
   PNG thumbnail is read from an FFmpeg image pipe for the info panel.
2. **Settings.** `_get_settings_from_ui()` returns `(mode, settings)`. In simple
   mode the settings come from the selected preset instead of the expert widgets.
   The returned dict is the only contract between the UI and the handler; the CLI
   builds the same dict through `src/cli.py`.
3. **Command.** `FFmpegHandler.build_convert_command()` turns `(input, output,
   mode, settings, trim)` into an argument list. Each mode has one code path;
   shared pieces (hardware encoder choice, target bitrate, image quality) are
   helpers. For a single frame the seek (`-ss`) goes **before** `-i`, which is
   orders of magnitude faster on long files; for a trim it goes after, where it is
   accurate. Faststart, metadata stripping, loudness normalization, audio
   resampling and hardware decoding are appended here.
4. **Execution.** `start_conversion()` injects `-progress pipe:1 -nostats` before
   the output path (which always stays last), parses the stdout blocks for
   percentages/ETA and drains stderr for the duration and the last error lines.
   The legacy `time=` parser remains as a fallback. Progress is monotonic, capped
   at 99 % until the process succeeds, and only forced to 100 % on a real
   success.
5. **Retry.** When the command uses a GPU encoder, the UI/CLI also builds a CPU
   equivalent (`build_software_fallback`, created before the job starts). If the
   hardware encoder fails at runtime, the worker deletes the partial output and
   reruns the fallback — unless the user cancelled.

## Invariants worth preserving

- **Every option precedes the output path.** FFmpeg silently ignores trailing
  options, so the software fallback rewrites the command *in place*, progress
  flags are injected before the output, and the integration tests assert the
  output path is the last argument.
- **Stream-copy only what the container really supports.** `COPY_SAFE_AUDIO_CODECS`
  lists the codecs each container accepts for `-c:a copy`; ffmpeg will happily mux
  Vorbis into MP4, but many players and hardware decoders reject the result, so
  anything else is re-encoded. An unknown source codec is never copied.
- **WebM always re-encodes audio** (`CONTAINER_AUDIO_CODEC`): AAC/MP3 in WebM
  fails to mux at all.
- **Loudness normalization implies an audio re-encode.** `-af loudnorm` cannot
  run on a stream copy, so `loudnorm` disables `-c:a copy` even when requested.
- **Faststart only applies to MP4-family containers** (`FASTSTART_EXTENSIONS`);
  adding `-movflags +faststart` to MKV/WebM would be ignored or rejected.
- **Metadata stripping is explicit and opt-in** (`-map_metadata -1`) and applies
  to video, audio, extraction and image modes.
- **The hardware encoder is chosen from the format's software codec**, so
  "MP4 (H.265)" can never end up on `h264_*`; AV1 maps to `av1_*` with
  `libsvtav1` as the fallback.
- **Video quality knobs are mutually exclusive**: target size (rate control)
  replaces CRF, stream copy replaces both, and the UI disables the CRF slider to
  make that visible.
- **Generated output names are collision-free.** `unique_output_path()` checks
  both the filesystem and the paths already reserved by the current batch, so
  two same-named inputs never target the same file.
- **The settings a job is built from are never persisted mid-build.** The batch
  queue is only saved when it actually changes, otherwise a refresh during
  startup would erase the queue restored from the previous session.

## Extension points

| Task | Where |
|------|-------|
| Add an output container | `FFmpegHandler.VIDEO_FORMATS`, plus a `COPY_SAFE_AUDIO_CODECS` entry unless it is GIF or a WebM format (a consistency test enforces this), and an alias in `src/cli.py` |
| Add an audio format | `FFmpegHandler.AUDIO_FORMATS`, plus aliases in `src/cli.py` if it should be scriptable |
| Add an image format | `FFmpegHandler.IMAGE_FORMATS` (`quality` says how the 1-100 slider maps) |
| Add a use-case preset | `src/presets.py` (`PRESETS` + `PRESET_ORDER`) and its two translation keys |
| Add a CLI option | `src/cli.py` parser + the matching key in the settings dict; share the handler path instead of duplicating FFmpeg logic |
| Add any user-visible string | `src/i18n.py`, both languages; a consistency test fails if a key is missing in one of them or uses different `{}` placeholders |
| Change a color | `src/theme.py` (single source of truth for the stylesheet and inline labels) |

## Testing strategy

| Suite | What it covers |
|-------|----------------|
| `test_ffmpeg_handler.py` | Command construction: formats, hardware, trim, audio, images, target size, fallback rewriting |
| `test_engine_features.py` | v2 additions: AV1/ProRes/new audio formats, faststart, metadata strip, loudnorm, audio resampling, stream copy, hardware decode, progress parsing, thumbnail, estimates |
| `test_cli.py` | CLI parsing helpers, dry-run command building, output collisions, JSON commands, real FFmpeg CLI runs (skipped without FFmpeg) |
| `test_ffmpeg_integration.py` | **Real** FFmpeg runs on 2-second synthetic clips; skips when FFmpeg or an encoder is missing |
| `test_app_smoke.py` | Headless UI (`QT_QPA_PLATFORM=offscreen`): wiring, modes, dialogs, persistence, accessibility, log, v2 controls, thumbnail, output folder |
| `test_workers.py` | Batch manager, cancellation, CPU fallback |
| `test_project_consistency.py` | Version vs CHANGELOG/README, translation parity, markdown links, documented formats |
| `test_utils.py`, `test_presets.py`, `test_theme.py`, `test_i18n.py`, `test_diagnostics.py`, `test_download_ffmpeg.py` | Helpers, unique output names, presets, palette, translations, report assembly, archive safety |

Unit tests mock `subprocess`, so they cannot catch a command FFmpeg rejects —
that is what the integration suite is for. Anything touching file paths or
settings isolation must work on Windows too (see the `QSettings` note in
`test_app_smoke.py`: the two-argument constructor uses `NativeFormat`, i.e. the
registry, so tests build an explicit `IniFormat`).
