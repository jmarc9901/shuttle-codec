# Troubleshooting & FAQ

🌐 **Español:** [TROUBLESHOOTING.es.md](TROUBLESHOOTING.es.md)

Before anything else: the **Log** panel at the bottom of the window contains the
exact FFmpeg command and its output. When reporting a problem, press **🐞 Report**
so that information is attached automatically.

---

## The app does not start (Windows)

- **"Windows protected your PC"** — SmartScreen on unsigned builds. Click *More
  info* → *Run anyway*, or use the installer signed by the project.
- **Nothing happens when I double-click** — try running it from a terminal
  (`.\shuttle-codec.exe`) to see the error. Antivirus software sometimes
  quarantines freshly built PyInstaller executables; allow it and try again.
- **The window opens but looks tiny/blurry** — the app enables Qt's HiDPI
  scaling. On multi-monitor setups with different scale factors, log out and back
  in so Windows applies the per-monitor scaling.

## macOS: "shuttle-codec is damaged and can't be opened"

Gatekeeper blocks unsigned/quarantined binaries. Either build from source, or
remove the quarantine attribute:

```bash
xattr -dr com.apple.quarantine ./shuttle-codec
```

## Linux: the AppImage does not run

```bash
chmod +x shuttle-codec-x86_64.AppImage
./shuttle-codec-x86_64.AppImage
```

If FUSE is unavailable (common in containers), run it with
`--appimage-extract-and-run`.

If the release you downloaded has no AppImage at all (it is built best-effort),
grab the plain `shuttle-codec` binary from the same release, `chmod +x` it and
run it — it is the same application.

## "FFmpeg: ✗" in the header

Shuttle Codec looks for the binaries in this order:

1. `resources/bin/` next to the application (bundled builds ship them there).
2. Your system `PATH`.

If neither has them, install FFmpeg (`winget install Gyan.FFmpeg`,
`brew install ffmpeg`, `sudo apt install ffmpeg`) or run
`python download_ffmpeg.py` in a source checkout.

## Hardware acceleration fails or is greyed out

- The checkbox only appears when FFmpeg reports a usable encoder
  (NVENC/AMF/QSV) — the header shows which one was detected, including AV1
  hardware encoders where available.
- If encoding fails anyway, Shuttle Codec **retries on the CPU automatically**
  and writes a warning in the log. This is the most common cause of "my video
  conversion always failed" reports and it is handled for you.
- **Hardware decoding** is a separate optional checkbox (`-hwaccel auto`); it only
  affects decoding and falls back to software transparently.
- To force the CPU, simply leave the checkbox off.

## The output file is bigger/smaller than the estimate

The `📏 ≈` estimate is a rule of thumb calibrated on H.264 CRF 23 at 30 fps.
Content complexity dominates the real result: a static screen encodes far below
the estimate and high-motion footage above it. For a hard limit, use **Target
size** — that mode computes the bitrate from the size you asked for.

## Target size does not change anything

The mode needs a duration to derive the bitrate. If FFprobe cannot read it (rare
containers, images, corrupted headers), the conversion falls back to CRF and the
log says so. Remuxing the file first (`ffmpeg -i broken.mkv -c copy fixed.mp4`)
usually fixes the metadata.

## "A conversion is in progress. Cancel and exit?" on close

Shuttle Codec asks before killing a running job. *Yes* cancels the FFmpeg
process; the partial output file is deleted before a retry, but a cancelled
conversion leaves whatever FFmpeg had written so far — delete it if you don't
want it.

## Where are my settings stored? How do I reset them?

Qt's settings store for the application:

- Windows: registry key `HKCU\Software\ShuttleCodec`
- macOS: `~/Library/Preferences/com.ShuttleCodec.ShuttleCodec.plist`
- Linux: `~/.config/ShuttleCodec.conf`

Delete that entry/file to get a clean first-run state.

## Batch queue is empty after restarting

The queue is restored from the previous session, but files that no longer exist
(renamed, moved, external drive disconnected) are skipped silently. It also
becomes a plain list of paths — handy for scripts: convert them from the command
line with FFmpeg if the GUI is not what you need.

## Can I use it from the command line?

Yes. The package ships a full headless CLI that shares the engine and presets with
the GUI and does not require a display:

```bash
pip install -e .
shuttle-codec convert clip.mp4 --preset youtube_1080p
shuttle-codec probe clip.mp4 --json
shuttle-codec doctor
```

Run `shuttle-codec --help` or see the [CLI reference](CLI.md) for every option.
The exact FFmpeg command is still printed in the Log panel of the GUI.

## Does it upload my files or collect telemetry?

No. The application makes no network requests: the only network access happens at
build time, when FFmpeg is downloaded. The version, OS and log data are only sent
if you press **Report** and submit the GitHub issue yourself. The CLI is also
fully local and stateless.

## Supported formats

- **Video out**: MP4 (H.264, H.265, **AV1**), MKV (H.264, H.265), AVI,
  MOV (H.264, **ProRes 422 HQ**), WebM (VP9, **AV1**), GIF
- **Audio out**: MP3, AAC, WAV, FLAC, OGG (Vorbis), M4A, WMA, **Opus**,
  **ALAC**, **AIFF**, **AC3**
- **Image out**: PNG, JPG, WebP, BMP, TIFF (plus single-frame export from video)
- **Input**: anything FFmpeg can decode (hundreds of containers and codecs)

## How do I remove metadata or normalize the volume?

- **Strip metadata** (expert checkbox or `--strip-metadata`) adds
  `-map_metadata -1` and removes tags, GPS data and chapters in video, audio,
  extraction and image modes.
- **Normalize volume** (`--loudnorm`) applies EBU R128 gain to `-16 LUFS`. It
  forces an audio re-encode, because loudness analysis cannot run on a stream
  copy.
- **Faststart** (`--faststart`, on by default for MP4 presets) moves the index to
  the front of MP4/MOV files so browsers can start playback early. It has no
  effect on MKV/WebM/AVI.

## Why did "Copy video" fail or produce no change?

`Copy video` is a true remux: it never re-encodes. The target container must
accept the source codec (for example, H.264 inside MP4, MKV or MOV). If FFmpeg
rejects the combination, choose a compatible container or turn the option off.
When it succeeds, output size and duration match the source and the operation is
almost instant. Loudness normalization still re-encodes audio even when audio
copy is requested.

## Why is AV1 slow, or why is ProRes so large?

- **AV1** via SVT-AV1 prioritizes compression over speed. Use a faster encoder
  preset, hardware acceleration when an AV1 GPU encoder is detected, or a
  shorter clip for tests. The automatic CPU fallback still applies if hardware AV1
  fails.
- **ProRes 422 HQ** is an editing/mastering intermediate, not a delivery format:
  files are large by design and quality (CRF) is not used for it. For publishing,
  choose H.264, H.265 or AV1 instead.

## The CLI reports that FFmpeg is missing

Run `shuttle-codec doctor`; it prints the resolved FFmpeg/FFprobe paths, their
versions and the detected hardware encoder. Install FFmpeg on `PATH`, keep the
bundled binaries next to the executable, or run `python download_ffmpeg.py` in a
source checkout. Exit code `1` means a required binary or the environment check
failed.

## "Invalid or unsupported file" for a file that is fine

Shuttle Codec accepts files up to **10 GB** that FFmpeg can decode. Empty files,
files whose extension is not a media one and inputs above that limit are refused
before the conversion starts. For larger inputs, copy the command from the Log
panel and run it with FFmpeg directly.

## The conversion is very slow

- Enable hardware acceleration if the checkbox is available; hardware decoding
  (`-hwaccel auto`) can also help on high-resolution sources.
- Use a faster encoder preset (`ultrafast`/`veryfast`) instead of `slow`.
- Avoid H.265 for large files unless you need the smaller size — it is
  significantly slower than H.264 on the CPU.
- VP9 in WebM and AV1 in software are CPU-heavy by design. Use hardware AV1 when
  the header reports an AV1 encoder.
- For quick tests use **Trim** or export a single frame instead of a full file.
