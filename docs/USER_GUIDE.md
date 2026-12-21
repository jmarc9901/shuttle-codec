# Shuttle Codec — User Guide

🌐 **Español:** [USER_GUIDE.es.md](USER_GUIDE.es.md)

Shuttle Codec converts video, audio and images using FFmpeg, without typing a
single command. FFmpeg is bundled inside the application, so there is nothing
else to install. A full headless CLI is included for automation; see the
[CLI reference](CLI.md).

---

## 1. Installing

| Platform | How |
|----------|-----|
| Windows | Download `shuttle-codec-<version>-setup.exe` from the [releases page](https://github.com/jmarc9901/shuttle-codec/releases) and run it, or use the portable `shuttle-codec.exe` |
| macOS | Download `shuttle-codec-macos.zip`, unzip it and drag the binary wherever you like |
| Linux | Download `shuttle-codec-x86_64.AppImage` (built best-effort), `chmod +x` it and run it. If a release has no AppImage, the plain `shuttle-codec` binary is always published and works the same way |

> The first launch of an unsigned build can be flagged by SmartScreen
> ("Windows protected your PC" → *More info* → *Run anyway*) or by Gatekeeper.
> That warning disappears once the release is code-signed; see
> [RELEASING.md](RELEASING.md).

## 2. The interface

```
┌───────────────────────────────────────────────────────────────────────┐
│ Shuttle Codec · author            🐞 Report   [language]   FFmpeg: ✓  │  header
├───────────────────────────────────────────────────────────────────────┤
│ [ file path ......................... ]  📁 Browse  ✕                 │  file bar
│ 📄 clip.mp4   📦 42.1 MB   🎬 H264 1920x1080   🎵 AAC   ⏱ 01:23  📏 ≈ 32 MB │  info panel
├───────────────────────────────────────────────────────────────────────┤
│ ⚙ Show advanced options                                               │  mode toggle
│ ⚡ Quick convert → [ YouTube (1080p H.264) ▾ ]                        │  presets (simple mode)
├───────────────────────────────────────────────────────────────────────┤
│ 🎬 Video            │  📦 Batch list                                │
│ 🎵 Audio            │  ...                                          │
│ 🖼 Image            │                                               │  expert mode
│ ✂ Trim              │                                               │
├───────────────────────────────────────────────────────────────────────┤
│ Progress: ⏱ Remaining 00:12  ⚡ 3.4x                                   │
│ ▶ Start conversion        ✕ Cancel                                    │
├───────────────────────────────────────────────────────────────────────┤
│ Log                                                                   │
└───────────────────────────────────────────────────────────────────────┘
```

### Simple mode (default)

Pick a **preset** and press **Start conversion**. Presets are tuned per
destination: YouTube 1080p/4K, **TikTok**, WhatsApp, Telegram, Discord, Twitter
GIF, **web 720p**, high quality and small size.

### Expert mode

Click **⚙ Show advanced options** to get full control:

- **🎬 Video** — output format (MP4 H.264/H.265/**AV1**, MKV H.264/H.265, AVI,
  MOV H.264/**ProRes**, WebM VP9/**AV1**, GIF), encoder preset, quality (CRF),
  resolution, FPS, keep the original audio, **audio codec/bitrate**, hardware
  acceleration and **hardware decoding**, **target size**, **extract audio
  only**, **faststart**, **strip metadata**, **normalize volume** and **copy
  video** (remux).
- **🎵 Audio** — audio-only inputs (MP3, AAC, WAV, FLAC, OGG, M4A, WMA, **Opus**,
  **ALAC**, **AIFF**, **AC3**) plus the format used by *Extract audio only*;
  sample rate, mono/stereo and loudness normalization.
- **🖼 Image** — output format (PNG, JPG, WebP, BMP, TIFF), quality, resolution,
  and **export a single frame** from a video.
- **✂ Trim** — cut a segment by start/end time.
- **📦 Batch list** — queue many files, choose an **output folder** and convert
  them one after another. Existing files are never overwritten.

## 3. Everyday workflows

### Drag & drop

Drop one or more files anywhere in the window. A single file is loaded for
editing; multiple files are queued in the batch list automatically.

### Compress to a size limit (e.g. Discord's 25 MB)

1. Open the file and switch to expert mode.
2. Tick **Target size** and type `25` MB.
3. Check the estimate in the info panel (it shows `≈ 25 MB`).
4. Convert.

The CRF slider is disabled in this mode: Shuttle Codec computes the bitrate
needed to land near that size. If a file has no readable duration, it falls back
to constant quality automatically.

### Export a frame (thumbnail / screenshot)

1. Load the video and switch to expert mode.
2. In **🖼 Image**, tick **Export a single frame** and choose the timestamp.
3. Pick PNG (lossless) or JPG/WebP (smaller) and convert.

### Convert images

Loading a `.png`, `.jpg`, `.webp`, `.bmp` or `.tiff` switches the window to
image mode: choose the output format, quality and resolution (Lanczos
downscaling) and convert. Batch conversion of images works the same way.

### Extract the audio of a video

Tick **Extract audio only** in the Video group, choose MP3/AAC/Opus/FLAC/… in the
Audio group and convert. The video stream is dropped (`-vn`). You can also pick a
sample rate, mono/stereo and loudness normalization.

### Publish for the web (YouTube, social, a website)

Use a preset (they enable `+faststart` on MP4) or, in expert mode, keep
**Faststart** checked. The index moves to the front of the file so players and
browsers can start before the download finishes.

For a clean, consistent upload:

1. Keep **Faststart** on.
2. Tick **Strip metadata** to remove tags, GPS data and chapters.
3. Tick **Normalize volume** if the audio comes from different sources; it
   applies EBU R128 normalization (`-16 LUFS`).

### Change the container without re-encoding

In expert mode tick **Copy video**. The video stream is remuxed untouched
(instant, lossless); only the container and, if needed, the audio are rewritten.
This is ideal for MKV → MP4, MOV → MP4 or extracting a stream for another tool.

### Convert a whole folder

Add files to the **Batch list** with ➕, remove the ones you don't want with ➖
(or the `Delete` key), then press **Start conversion**. Every item uses the
current settings, and the queue is remembered for the next session (files that
no longer exist are skipped).

Use the **output folder** row to send every result to one directory. Generated
names are collision-free (`clip_shuttle.mp4`, `clip_shuttle_1.mp4`, ...), so a
batch never overwrites an existing file. After a successful single or batch
conversion, **Open output folder** jumps straight to the result.

Tick **Shut down when finished** to power the machine off after a long batch.
A 60-second countdown is shown and you can cancel it.

## 4. Hardware acceleration

If NVENC (NVIDIA), AMF (AMD) or QSV (Intel) is available, the checkbox appears in
the Video group. Enable it for much faster encoding.

**If the GPU encoder fails for any reason** (outdated driver, GPU busy, too many
concurrent sessions), Shuttle Codec retries the same job on the CPU instead of
failing and says so in the log. You never lose a conversion because of a driver.

## 5. Knowing what you will get

The info panel always shows the input (codec, resolution, FPS, audio layout,
size, duration) and an estimated output size (`📏 ≈ 32 MB`). A thumbnail of the
loaded video is shown next to it as a visual confirmation. The estimate is a rule
of thumb calibrated on H.264 CRF 23 and shows `—` when it cannot be computed
(GIF, unknown duration, "auto" audio bitrate).

During a conversion you get a progress bar, the remaining time and the encoding
speed. The **Log** panel keeps the full record, including the exact FFmpeg
command that was run.

## 6. Keyboard shortcuts

| Shortcut | Action |
|----------|--------|
| `Ctrl+O` | Browse for a file |
| `Ctrl+E` | Start the conversion |
| `Ctrl+Q` | Quit |
| `Delete` | Remove the selected batch items |

## 7. Language and settings

Use the language selector in the header to switch between **Español** and
**English**; the change is instant and is remembered.

Shuttle Codec remembers the window size and position, the mode, the last
settings, the batch output folder and the batch queue. That data lives in the Qt
settings store for the application (`HKCU\Software\ShuttleCodec` on Windows, the
Qt configuration file for `ShuttleCodec` on macOS/Linux).

## 8. Reporting a problem

Click **🐞 Report** in the header: GitHub opens a new issue pre-filled with your
version, operating system, Python/Qt/FFmpeg versions and the last lines of the
log. Describe what happened and submit it. If the browser cannot be opened, the
same text is copied to the clipboard.

## 9. Command line

Every conversion can run without the GUI. After `pip install -e .`:

```bash
shuttle-codec convert clip.mp4 --preset youtube_1080p
shuttle-codec convert clip.mov --format av1 --resolution 1080p -o clip-av1.mp4
shuttle-codec probe clip.mp4 --json
shuttle-codec doctor
```

The CLI uses the same presets, formats and engine as the window and needs no
display. See the [CLI reference](CLI.md) for every option, exit code and
automation recipe.

## 10. Troubleshooting

See [TROUBLESHOOTING.md](TROUBLESHOOTING.md).
