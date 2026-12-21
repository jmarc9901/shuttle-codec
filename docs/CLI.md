# Shuttle Codec — CLI Reference

🌐 **Español:** [CLI.es.md](CLI.es.md)

Shuttle Codec is also a headless FFmpeg front-end. The CLI uses the same engine
as the desktop application, but imports **no PyQt5** and never needs a display,
which makes it suitable for servers, CI runners, cron jobs and render farms.

```bash
shuttle-codec convert clip.mp4 --preset youtube_1080p
shuttle-codec probe clip.mp4 --json
shuttle-codec doctor
```

---

## 1. Invocation

After installing the package (`pip install -e .`) the `shuttle-codec` command is
on your `PATH`. A source checkout can always run the module directly:

```bash
python -m src.cli convert clip.mp4 --preset youtube_1080p
```

Running `shuttle-codec` with no arguments opens the GUI (Qt is imported lazily,
only in that case).

### Global options

| Option | Meaning |
|--------|---------|
| `--version` | Print `shuttle-codec <version>` and exit. |
| `--lang {en,es}` | Language for messages and preset labels. Defaults to `SHUTTLE_LANG` or English. |

### Exit codes

| Code | Meaning |
|------|---------|
| `0` | Everything succeeded. |
| `1` | A conversion failed at runtime, or `probe`/`doctor` could not read the environment. |
| `2` | Invalid arguments, unknown format/preset, missing input or another validation error. |

The CLI writes results to stdout and errors to stderr, so it composes with
normal shell redirection.

---

## 2. `convert`

```text
shuttle-codec convert INPUT [INPUT ...] [options]
```

Every input is validated and its command is built **before** anything runs. If
one input is invalid, nothing is converted. Inputs are detected automatically:

| Input | Mode |
|-------|------|
| `.png`, `.jpg`, `.webp`, `.bmp`, `.tiff` | Image conversion |
| Video with an audio track | Video conversion (audio kept) |
| Audio-only file | Audio conversion |
| Any video plus `--extract-audio` | Audio extraction |
| Any video plus `--frame-at TIME` | Single-frame image export |

### Output naming

- `-o FILE` writes exactly there (single input).
- `-d DIR` (or `-o DIR` with several inputs) writes `<stem>_shuttle<ext>` inside
  that folder.
- Without either option the output goes next to each input.
- Generated names never overwrite an existing file or another item of the same
  batch: `clip_shuttle.mp4`, `clip_shuttle_1.mp4`, `clip_shuttle_2.mp4`, ...
- Explicit `-o` paths are honoured as-is and may overwrite.

### Video options

| Option | Description |
|--------|-------------|
| `--format FORMAT` | Video format label or alias. See the table below. |
| `--preset ID` | Use-case preset (see `shuttle-codec presets`). |
| `--crf N` | Constant quality; lower is better. Range depends on the codec. |
| `--encoder-preset NAME` | `ultrafast` ... `veryslow`. AV1 and VP9 are translated to their native controls. |
| `--resolution VALUE` | `1080p`, `720p`, `4k`, `1280x720`, `1920:1080` or `Original`. |
| `--fps VALUE` | Output frame rate, e.g. `30`, `23.976` or `Original`. |
| `--target-size MB` | Compute the bitrate to land near a size in MB. |
| `--colors N` | GIF palette size (2-256). |
| `--copy-video` | Remux the video stream without re-encoding. |
| `--hw-accel` | Use a hardware encoder when available. |
| `--hw-decode` | Decode on the GPU when possible (`-hwaccel auto`). |
| `--faststart` | Move the MP4/MOV index to the front. |
| `--strip-metadata` | Drop container tags and chapters. |
| `--trim START-END` | Cut a segment, e.g. `10-25` or `00:01:00-00:02:30`. |

### Audio options

| Option | Description |
|--------|-------------|
| `--no-audio` | Drop the audio track. |
| `--keep-audio` / `--no-keep-audio` | Explicitly keep or drop audio. |
| `--copy-audio` | Stream-copy audio when the target container supports the source codec. |
| `--audio-codec CODEC` | Encoder for video outputs (default `aac`). |
| `--audio-bitrate RATE` | e.g. `192k`, `320k` or `auto`. |
| `--sample-rate HZ` | e.g. `48000`. |
| `--channels N` | `1` (mono) or `2` (stereo). |
| `--loudnorm` | EBU R128 normalization to `-16 LUFS`. Forces an audio re-encode. |
| `--extract-audio` | Save only the audio track. |
| `--audio-format FORMAT` | Format for audio-only inputs and extraction (default `MP3`). |

### Image options

| Option | Description |
|--------|-------------|
| `--image-format FORMAT` | `png`, `jpg`, `webp`, `bmp`, `tiff`. |
| `--quality N` | Image quality 1-100 (default `92`). |
| `--frame-at TIME` | Export one frame at a timestamp (seconds or `HH:MM:SS`). |
| `--resolution VALUE` | Resize the image with Lanczos filtering. |

### Execution options

| Option | Description |
|--------|-------------|
| `-j, --jobs N` | Convert N files in parallel (default `1`). |
| `--dry-run` | Print the FFmpeg command(s) and exit without converting. |
| `-q, --quiet` | Only print errors. |

### Format aliases

| Alias | Output |
|-------|--------|
| `h264`, `mp4` | MP4 (H.264) |
| `h265`, `hevc`, `mp4-h265` | MP4 (H.265) |
| `av1`, `mp4-av1` | MP4 (AV1) |
| `webm`, `vp9`, `webm-vp9` | WebM (VP9) |
| `webm-av1` | WebM (AV1) |
| `mkv`, `mkv-h264` | MKV (H.264) |
| `mkv-h265` | MKV (H.265) |
| `mov` | MOV (H.264) |
| `prores`, `mov-prores` | MOV (ProRes 422 HQ) |
| `avi` | AVI |
| `gif` | GIF |

Labels are accepted too (`"MP4 (AV1)"`, `"MOV (ProRes)"`, ...) and matching is
case-insensitive. The file extension is also accepted (`.mkv`, `mp4`, ...).

### Audio aliases

`mp3`, `aac`, `wav`, `flac`, `ogg`/`vorbis`, `m4a`, `wma`, `opus`, `alac`,
`aiff`, `ac3`.

### Examples

```bash
# YouTube 1080p with the tuned preset (faststart included)
shuttle-codec convert clip.mp4 --preset youtube_1080p

# Modern codec, 1080p, faststart, clean metadata
shuttle-codec convert clip.mov --format av1 --resolution 1080p \
  --crf 32 --encoder-preset fast --faststart --strip-metadata -o clip-av1.mp4

# ProRes master for an editor
shuttle-codec convert clip.mp4 --format prores -o clip-master.mov

# Trim and normalize a phone recording
shuttle-codec convert input.mp4 --trim 00:00:05-00:01:05 --loudnorm -o clean.mp4

# Extract Opus audio, mono 48 kHz
shuttle-codec convert talk.mp4 --extract-audio --audio-format opus \
  --bitrate 96k --sample-rate 48000 --channels 1 -o talk.opus

# Export a frame at 1:05 as JPG
shuttle-codec convert clip.mp4 --frame-at 1:05 --image-format jpg \
  --quality 90 -o poster.jpg

# Remux to MKV without touching the video stream
shuttle-codec convert clip.mp4 --format mkv --copy-video -o clip.mkv

# Compress to roughly 25 MB
shuttle-codec convert clip.mp4 --target-size 25 -o small.mp4

# Batch: 4 parallel jobs, generated names in ./out
shuttle-codec convert *.mov -d out -j 4 --preset web_720p

# Inspect what would run (nothing is encoded)
shuttle-codec convert clip.mp4 --format av1 --dry-run
```

> **Hardware encoding:** `--hw-accel` uses NVENC/AMF/QSV when FFmpeg reports a
> matching encoder. If it fails at runtime the CLI retries the job on the CPU
> automatically, exactly like the GUI. `--hw-decode` only affects decoding and
> falls back to software transparently.

---

## 3. `probe`

```bash
shuttle-codec probe clip.mp4
shuttle-codec probe clip.mp4 --json
```

Human-readable output shows file name, size, video/audio codecs, dimensions,
duration, bitrate, FPS and audio sample rate/channels. `--json` emits the same
summary as a stable JSON object, ready for `jq`, scripts or dashboards.

```json
{
  "filename": "clip.mp4",
  "size_mb": 42.1,
  "video_codec": "h264",
  "audio_codec": "aac",
  "width": 1920,
  "height": 1080,
  "duration": 83.2,
  "duration_str": "00:01:23",
  "bitrate": 4100,
  "fps": 29.97,
  "audio_sample_rate": 48000,
  "audio_channels": 2
}
```

---

## 4. `formats`

```bash
shuttle-codec formats
shuttle-codec formats --json
```

Lists every video, audio and image output with its extension and FFmpeg codec.
`--json` returns `{"video": {...}, "audio": {...}, "image": {...}}` for tooling
that needs to validate user input before calling `convert`.

---

## 5. `presets`

```bash
shuttle-codec presets
shuttle-codec presets --json
```

Lists the use-case presets with their translated label and description. The ids
are the values accepted by `--preset`:

`youtube_1080p`, `youtube_4k`, `tiktok`, `whatsapp`, `telegram`, `discord`,
`twitter_gif`, `web_720p`, `high_quality`, `small_size`.

---

## 6. `doctor`

```bash
shuttle-codec doctor
shuttle-codec doctor --json
```

Reports the Shuttle Codec version, Python version, platform, FFmpeg/FFprobe
paths and availability, the FFmpeg version and the detected hardware encoder
(NVENC/AMF/QSV). Exit code `0` means both binaries are usable; `1` means
something is missing.

Use it as the first step of a CI job or when a conversion fails before starting.

---

## 7. Automation recipes

### PowerShell (Windows)

```powershell
Get-ChildItem *.mov | ForEach-Object {
  shuttle-codec convert $_.FullName --preset web_720p -d ".\out"
}
```

### Bash (Linux/macOS)

```bash
find ./recordings -name '*.mp4' -print0 |
  xargs -0 -I{} shuttle-codec convert {} --preset web_720p -d ./out
```

### CI smoke test

```bash
shuttle-codec doctor --json
shuttle-codec convert sample.mp4 --trim 0-2 --encoder-preset ultrafast -q -o /tmp/out.mp4
```

### Machine-readable preset names

```bash
shuttle-codec presets --json | jq -r 'keys[]'
```

---

## 8. Notes and limitations

- FFmpeg and FFprobe must be available: bundled next to the application,
  installed on `PATH`, or downloaded with `python download_ffmpeg.py`.
- The CLI is **stateless**: it does not read the GUI settings (language comes
  from `--lang`/`SHUTTLE_LANG`, output naming is deterministic).
- `--copy-video` is a remux: if the target container cannot hold the source
  codec, FFmpeg rejects the command. That is intentional — the CLI never
  silently re-encodes when you asked for a copy.
- `--target-size` needs a readable duration; without one the job falls back to
  constant quality, just like the GUI.
- Progress lines are drawn only when stdout is a terminal. Redirected output
  stays clean for logs; failures always print the final FFmpeg lines to stderr.

---

See also the [user guide](USER_GUIDE.md), [troubleshooting](TROUBLESHOOTING.md)
and [architecture](ARCHITECTURE.md).
