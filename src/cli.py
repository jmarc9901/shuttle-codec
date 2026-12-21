"""
Command-line interface for Shuttle Codec.

The GUI is the default entry point, but every conversion can also be driven
headlessly (cron jobs, CI pipelines, render farms, scripts):

    shuttle-codec convert clip.mp4 --preset youtube_1080p
    shuttle-codec convert *.mov --format av1 --resolution 1080p --out-dir out/
    shuttle-codec probe clip.mp4 --json
    shuttle-codec formats
    shuttle-codec doctor

This module only imports the FFmpeg engine and pure helpers, never PyQt5, so
the CLI works on machines without a display server or Qt.
"""

from __future__ import annotations

import argparse
import concurrent.futures
import json
import os
import platform
import re
import shlex
import sys
import time
from typing import Any

from . import __version__
from .ffmpeg_handler import FFmpegHandler
from .i18n import get_language, set_language, tr
from .presets import PRESETS, RESOLUTION_MAP, get_preset, get_preset_ids
from .utils import format_seconds, is_image_file, unique_output_path

# Short names accepted by --format so scripts stay readable.
VIDEO_ALIASES: dict[str, str] = {
    "h264": "MP4 (H.264)",
    "mp4": "MP4 (H.264)",
    "h265": "MP4 (H.265)",
    "hevc": "MP4 (H.265)",
    "mp4-h265": "MP4 (H.265)",
    "av1": "MP4 (AV1)",
    "mp4-av1": "MP4 (AV1)",
    "webm": "WebM (VP9)",
    "vp9": "WebM (VP9)",
    "webm-vp9": "WebM (VP9)",
    "webm-av1": "WebM (AV1)",
    "mkv": "MKV (H.264)",
    "mkv-h264": "MKV (H.264)",
    "mkv-h265": "MKV (H.265)",
    "avi": "AVI",
    "mov": "MOV",
    "prores": "MOV (ProRes)",
    "mov-prores": "MOV (ProRes)",
    "gif": "GIF",
}

AUDIO_ALIASES: dict[str, str] = {
    "mp3": "MP3",
    "aac": "AAC",
    "wav": "WAV",
    "flac": "FLAC",
    "ogg": "OGG (Vorbis)",
    "vorbis": "OGG (Vorbis)",
    "m4a": "M4A",
    "wma": "WMA",
    "opus": "Opus",
    "alac": "ALAC",
    "aiff": "AIFF",
    "ac3": "AC3",
}

IMAGE_ALIASES: dict[str, str] = {
    "png": "PNG",
    "jpg": "JPG",
    "jpeg": "JPG",
    "webp": "WebP",
    "bmp": "BMP",
    "tiff": "TIFF",
    "tif": "TIFF",
}

RESOLUTION_ALIASES: dict[str, str] = {
    "4k": "3840:2160",
    "2160p": "3840:2160",
    "1440p": "2560:1440",
    "1080p": "1920:1080",
    "720p": "1280:720",
    "480p": "854:480",
    "360p": "640:360",
}

_DIMENSIONS = re.compile(r"^(\d{2,5})[x:](\d{2,5})$")
_CLOCK = re.compile(r"^(\d+):(\d{1,2})(?::(\d{1,2}(?:\.\d+)?))?$")


class CliError(Exception):
    """A user-facing validation error (bad option, unreadable file, ...)."""


# ─── Pure parsing helpers ───────────────────────────────────────────────────
def resolve_format(query: str, formats: dict[str, dict[str, Any]], aliases: dict[str, str]) -> str | None:
    """Resolve an exact label, a case-insensitive label, an alias or an extension."""
    if query in formats:
        return query
    lowered = query.strip().lower()
    for name in formats:
        if name.lower() == lowered:
            return name
    alias = aliases.get(lowered)
    if alias in formats:
        return alias
    for name, fmt in formats.items():
        if str(fmt.get("extension", "")).lstrip(".").lower() == lowered.lstrip("."):
            return name
    return None


def parse_resolution(value: str | None) -> str | None:
    """Turn `1080p`, `1920x1080`, `1920:1080` or `Original` into an FFmpeg scale string."""
    if value is None:
        return None
    text = value.strip().lower()
    if text in ("", "original", "none", "source"):
        return None
    if text in RESOLUTION_ALIASES:
        return RESOLUTION_ALIASES[text]
    for label, scale in RESOLUTION_MAP.items():
        if label.lower() == text:
            return scale
    match = _DIMENSIONS.match(text)
    if match:
        return f"{int(match.group(1))}:{int(match.group(2))}"
    raise CliError(f"Unknown resolution '{value}'. Use e.g. 1080p, 1280x720 or Original.")


def parse_time(value: str) -> float:
    """Parse `12.5`, `1:30` or `00:01:30.5` into seconds."""
    text = value.strip()
    try:
        seconds = float(text)
    except ValueError:
        match = _CLOCK.match(text)
        if not match:
            raise CliError(f"Invalid time '{value}'. Use seconds or HH:MM:SS.") from None
        first, second, third = match.groups()
        if third is None:
            seconds = int(first) * 60 + float(second)
        else:
            seconds = int(first) * 3600 + int(second) * 60 + float(third)
    if seconds < 0:
        raise CliError(f"Time cannot be negative: '{value}'.")
    return seconds


def parse_trim(value: str | None) -> tuple[float | None, float | None]:
    """Parse `START-END` (e.g. `10-25`, `00:01:00-00:02:30`) into (start, duration)."""
    if not value:
        return None, None
    if "-" not in value:
        raise CliError("--trim expects START-END, e.g. --trim 10-25 or --trim 00:01:00-00:02:30.")
    start_text, _, end_text = value.partition("-")
    start = parse_time(start_text)
    end = parse_time(end_text)
    if end <= start:
        raise CliError("--trim end must be greater than start.")
    return start, end - start


# ─── Settings construction ──────────────────────────────────────────────────
def _video_settings(handler: FFmpegHandler, args: argparse.Namespace) -> tuple[str, dict[str, Any]]:
    preset: dict[str, Any] | None = None
    if args.preset:
        preset = get_preset(args.preset)
        if preset is None:
            known = ", ".join(get_preset_ids())
            raise CliError(f"Unknown preset '{args.preset}'. Available: {known}")

    fmt_query = args.format or (preset.get("format") if preset else None) or "MP4 (H.264)"
    fmt_name = resolve_format(str(fmt_query), handler.VIDEO_FORMATS, VIDEO_ALIASES)
    if fmt_name is None:
        raise CliError(f"Unknown video format '{fmt_query}'. Run 'shuttle-codec formats' to list them.")
    fmt = handler.VIDEO_FORMATS[fmt_name]
    is_gif = bool(fmt.get("gif_mode"))

    resolution: str | None = None
    if args.resolution is not None:
        resolution = parse_resolution(args.resolution)
    elif preset:
        resolution = RESOLUTION_MAP.get(str(preset.get("resolution", "Original")))

    framerate: str | None = None
    if args.fps is not None:
        framerate = None if str(args.fps).lower() == "original" else str(args.fps)
    elif preset and preset.get("framerate") not in (None, "Original"):
        framerate = str(preset.get("framerate"))

    crf: int | None = None
    max_colors = 256
    if preset:
        if is_gif:
            max_colors = int(preset.get("max_colors", 256))
        else:
            crf = preset.get("crf")
    if args.crf is not None:
        if is_gif:
            max_colors = max(2, min(256, int(args.crf)))
        else:
            crf = int(args.crf)
    if args.colors is not None and is_gif:
        max_colors = max(2, min(256, int(args.colors)))

    enc_preset = args.encoder_preset or (preset.get("enc_preset") if preset else None) or "medium"
    keep_audio = True
    if preset and "keep_audio" in preset:
        keep_audio = bool(preset["keep_audio"])
    if args.keep_audio is not None:
        keep_audio = bool(args.keep_audio)
    if args.no_audio:
        keep_audio = False
    if is_gif:
        keep_audio = False

    audio_codec = args.audio_codec or "aac"
    settings: dict[str, Any] = {
        "format": fmt_name,
        "crf": None if is_gif else (crf if crf is not None else fmt["default_crf"]),
        "max_colors": max_colors,
        "preset": enc_preset if fmt["presets"] else "",
        "resolution": resolution,
        "framerate": framerate,
        "keep_audio": keep_audio,
        "copy_audio": bool(args.copy_audio and keep_audio),
        "audio_codec": audio_codec,
        "audio_bitrate": args.audio_bitrate or "192k",
        "hw_accel": bool(args.hw_accel),
        "hw_decode": bool(args.hw_decode),
        "copy_video": bool(args.copy_video),
        "faststart": bool(args.faststart or (preset and fmt["extension"] == ".mp4")),
        "strip_metadata": bool(args.strip_metadata),
        "loudnorm": bool(args.loudnorm),
        "target_size_mb": args.target_size,
        "extension": fmt["extension"],
    }
    if args.sample_rate:
        settings["sample_rate"] = args.sample_rate
    if args.channels:
        settings["channels"] = args.channels
    return fmt_name, settings


def _audio_settings(handler: FFmpegHandler, args: argparse.Namespace) -> tuple[str, dict[str, Any]]:
    fmt_query = args.audio_format or "MP3"
    fmt_name = resolve_format(str(fmt_query), handler.AUDIO_FORMATS, AUDIO_ALIASES)
    if fmt_name is None:
        raise CliError(f"Unknown audio format '{fmt_query}'. Run 'shuttle-codec formats' to list them.")
    fmt = handler.AUDIO_FORMATS[fmt_name]
    bitrate = args.audio_bitrate
    if bitrate is None:
        supported = fmt.get("bitrates", [])
        if str(fmt.get("audio_codec", "")).startswith("pcm") or supported == ["auto"]:
            bitrate = "auto"
        elif "192k" in supported:
            bitrate = "192k"
        else:
            bitrate = supported[0] if supported else "auto"
    settings: dict[str, Any] = {
        "format": fmt_name,
        "bitrate": bitrate,
        "extension": fmt["extension"],
        "loudnorm": bool(args.loudnorm),
    }
    if args.sample_rate:
        settings["sample_rate"] = args.sample_rate
    if args.channels:
        settings["channels"] = args.channels
    return fmt_name, settings


def _extract_audio_settings(handler: FFmpegHandler, args: argparse.Namespace) -> tuple[str, dict[str, Any]]:
    fmt_name, audio = _audio_settings(handler, args)
    fmt = handler.AUDIO_FORMATS[fmt_name]
    settings: dict[str, Any] = {
        "format": fmt_name,
        "audio_codec": fmt["audio_codec"],
        "bitrate": audio["bitrate"],
        "extension": fmt["extension"],
        "loudnorm": bool(args.loudnorm),
        "strip_metadata": bool(args.strip_metadata),
    }
    if args.sample_rate:
        settings["sample_rate"] = args.sample_rate
    if args.channels:
        settings["channels"] = args.channels
    return fmt_name, settings


def _image_settings(handler: FFmpegHandler, args: argparse.Namespace) -> tuple[str, dict[str, Any]]:
    fmt_query = args.image_format or "PNG"
    fmt_name = resolve_format(str(fmt_query), handler.IMAGE_FORMATS, IMAGE_ALIASES)
    if fmt_name is None:
        raise CliError(f"Unknown image format '{fmt_query}'. Run 'shuttle-codec formats' to list them.")
    fmt = handler.IMAGE_FORMATS[fmt_name]
    settings: dict[str, Any] = {
        "format": fmt_name,
        "quality": args.quality if args.quality is not None else 92,
        "resolution": parse_resolution(args.resolution),
        "extension": fmt["extension"],
        "strip_metadata": bool(args.strip_metadata),
    }
    return fmt_name, settings


def detect_mode(handler: FFmpegHandler, file_path: str, args: argparse.Namespace) -> str:
    """Pick the conversion mode from the file contents and explicit options."""
    if args.extract_audio:
        return "extract_audio"
    if args.frame_at is not None:
        return "image"
    if is_image_file(file_path):
        return "image"
    summary = handler.get_file_summary(file_path)
    if summary is not None and not summary.get("video_codec"):
        return "audio"
    return "video"


def _plan_output(
    input_path: str,
    args: argparse.Namespace,
    extension: str,
    single: bool,
    reserved: set[str] | None = None,
) -> str:
    """Resolve where the converted file goes without silently clobbering files."""
    explicit: str | None = None
    target_dir: str | None = None
    if args.output and single and not os.path.isdir(args.output):
        explicit = args.output
    elif args.output:
        if not single and os.path.isfile(args.output):
            raise CliError("--output must be a directory when converting several inputs.")
        target_dir = args.output

    if explicit is not None:
        parent = os.path.dirname(os.path.abspath(explicit))
        os.makedirs(parent, exist_ok=True)
        return explicit

    directory = args.out_dir or target_dir or os.path.dirname(os.path.abspath(input_path))
    os.makedirs(directory, exist_ok=True)
    stem = os.path.splitext(os.path.basename(input_path))[0]
    return unique_output_path(os.path.join(directory, f"{stem}_shuttle{extension}"), reserved)


class _Job:
    """One validated conversion, ready to print (dry-run) or execute."""

    def __init__(
        self,
        input_path: str,
        output_path: str,
        mode: str,
        cmd: list[str],
        fallback: list[str] | None,
    ) -> None:
        self.input_path = input_path
        self.output_path = output_path
        self.mode = mode
        self.cmd = cmd
        self.fallback = fallback


def build_jobs(handler: FFmpegHandler, args: argparse.Namespace) -> list[_Job]:
    """Validate every input and build all commands before running anything."""
    single = len(args.inputs) == 1
    jobs: list[_Job] = []
    reserved: set[str] = set()
    trim_start, trim_duration = parse_trim(args.trim)
    frame_time: float | None = None
    if args.frame_at is not None:
        frame_time = parse_time(args.frame_at)

    for input_path in args.inputs:
        if not os.path.isfile(input_path):
            raise CliError(f"Input file not found: {input_path}")
        mode = detect_mode(handler, input_path, args)
        if args.frame_at is not None and mode != "image":
            raise CliError("--frame-at only applies to video inputs.")

        if mode == "video":
            _, settings = _video_settings(handler, args)
        elif mode == "audio":
            _, settings = _audio_settings(handler, args)
        elif mode == "extract_audio":
            _, settings = _extract_audio_settings(handler, args)
        else:
            _, settings = _image_settings(handler, args)

        extension = str(settings.get("extension") or ".mp4")
        output_path = _plan_output(input_path, args, extension, single, reserved)

        job_start = frame_time if mode == "image" and frame_time is not None else trim_start
        job_duration = None if mode == "image" else trim_duration
        cmd = handler.build_convert_command(
            input_path, output_path, mode, settings,
            trim_start=job_start, trim_duration=job_duration,
        )
        if not cmd:
            raise CliError(f"Could not build a conversion command for {input_path}")
        fallback = handler.build_software_fallback(cmd)
        jobs.append(_Job(input_path, output_path, mode, cmd, fallback))
    return jobs


# ─── Execution ──────────────────────────────────────────────────────────────
def _run_job(job: _Job, quiet: bool, show_progress: bool) -> bool:
    handler = FFmpegHandler()
    label = os.path.basename(job.input_path)
    if not quiet and not show_progress:
        print(f"▶ {label} → {job.output_path}", flush=True)

    def on_progress(pct: int, _status: str) -> None:
        if show_progress and not quiet:
            sys.stdout.write(f"\r  [{pct:3d}%] {label} ")
            sys.stdout.flush()

    def on_eta(eta: str, speed: str) -> None:
        if show_progress and not quiet:
            sys.stdout.write(f"\r  [{label}] ETA {eta} ({speed}) ")
            sys.stdout.flush()

    started = time.time()
    success = handler.start_conversion(job.cmd, progress_callback=on_progress, eta_callback=on_eta)
    if not success and job.fallback and not handler.cancel_requested():
        # Same automatic CPU retry the GUI performs when a GPU encoder fails.
        if show_progress and not quiet:
            sys.stdout.write(f"\r  ⚠ hardware encoder failed, retrying {label} on CPU... ")
            sys.stdout.flush()
        try:
            if os.path.isfile(job.output_path):
                os.remove(job.output_path)
        except OSError:
            pass
        success = handler.start_conversion(job.fallback, progress_callback=on_progress, eta_callback=on_eta)

    if show_progress and not quiet:
        sys.stdout.write("\r" + " " * 100 + "\r")
        sys.stdout.flush()
    elapsed = format_seconds(time.time() - started)
    if success:
        if not quiet:
            print(f"✅ {label} → {job.output_path}  ({elapsed})", flush=True)
    else:
        error = handler.last_error.strip()
        stream = sys.stderr
        stream.write(f"❌ {label}: conversion failed\n")
        if error:
            for line in error.splitlines()[-4:]:
                stream.write(f"   {line}\n")
        stream.flush()
    return success


def cmd_convert(handler: FFmpegHandler, args: argparse.Namespace) -> int:
    jobs = build_jobs(handler, args)
    if not jobs:
        print("No inputs to convert.", file=sys.stderr)
        return 2

    if args.dry_run:
        for job in jobs:
            print(shlex.join(job.cmd))
        return 0

    started = time.time()
    results: list[bool] = []
    parallel = max(1, int(args.jobs))
    if parallel == 1:
        show_progress = sys.stdout.isatty() and not args.quiet
        for job in jobs:
            results.append(_run_job(job, bool(args.quiet), show_progress))
    else:
        # Parallel jobs share nothing: each gets its own handler/process.
        with concurrent.futures.ThreadPoolExecutor(max_workers=parallel) as pool:
            futures = [pool.submit(_run_job, job, bool(args.quiet), False) for job in jobs]
            for future in futures:
                results.append(future.result())

    ok = sum(1 for r in results if r)
    total = len(results)
    if not args.quiet:
        print(f"Done: {ok}/{total} succeeded in {format_seconds(time.time() - started)}")
    return 0 if ok == total else 1


def cmd_probe(handler: FFmpegHandler, args: argparse.Namespace) -> int:
    if not os.path.isfile(args.file):
        print(f"File not found: {args.file}", file=sys.stderr)
        return 1
    summary = handler.get_file_summary(args.file)
    if summary is None:
        print(f"Could not read media info from: {args.file}", file=sys.stderr)
        return 1
    if args.json:
        print(json.dumps(summary, indent=2, ensure_ascii=False))
        return 0
    print(f"File:      {summary['filename']}")
    print(f"Size:      {summary['size_mb']:.1f} MB")
    if summary.get("video_codec"):
        width, height = summary.get("width"), summary.get("height")
        dims = f" {width}x{height}" if width and height else ""
        print(f"Video:     {summary['video_codec']}{dims}")
    if summary.get("audio_codec"):
        print(f"Audio:     {summary['audio_codec']}")
    if summary.get("duration"):
        print(f"Duration:  {summary['duration_str']}")
    if summary.get("bitrate"):
        print(f"Bitrate:   {summary['bitrate']} kbps")
    if summary.get("fps"):
        print(f"FPS:       {summary['fps']:.2f}")
    if summary.get("audio_sample_rate"):
        print(f"Sample:    {summary['audio_sample_rate']} Hz, {summary.get('audio_channels') or '?'} ch")
    return 0


def cmd_formats(handler: FFmpegHandler, args: argparse.Namespace) -> int:
    data = {
        "video": {
            name: {"extension": fmt["extension"], "codec": fmt["video_codec"]}
            for name, fmt in handler.VIDEO_FORMATS.items()
        },
        "audio": {
            name: {"extension": fmt["extension"], "codec": fmt["audio_codec"]}
            for name, fmt in handler.AUDIO_FORMATS.items()
        },
        "image": {
            name: {"extension": fmt["extension"], "codec": fmt["image_codec"]}
            for name, fmt in handler.IMAGE_FORMATS.items()
        },
    }
    if args.json:
        print(json.dumps(data, indent=2, ensure_ascii=False))
        return 0
    for section, entries in data.items():
        print(f"{section.upper()}:")
        for name, info in entries.items():
            print(f"  {name:<16} {info['extension']:<7} ({info['codec']})")
    return 0


def cmd_presets(_handler: FFmpegHandler, args: argparse.Namespace) -> int:
    if args.json:
        payload = {
            pid: {
                "label": tr(p["label_key"]),
                "description": tr(p["desc_key"]),
                "format": p["format"],
            }
            for pid, p in PRESETS.items()
        }
        print(json.dumps(payload, indent=2, ensure_ascii=False))
        return 0
    for pid in get_preset_ids():
        preset = PRESETS[pid]
        print(f"{pid:<16} {tr(preset['label_key'])} — {tr(preset['desc_key'])}")
    return 0


def cmd_doctor(handler: FFmpegHandler, args: argparse.Namespace) -> int:
    ffmpeg_ok = handler.check_ffmpeg()
    ffprobe_ok = handler.check_ffprobe()
    version = handler.get_ffmpeg_version()
    hw = handler.detect_hardware_acceleration()
    info: dict[str, Any] = {
        "shuttle_codec": __version__,
        "python": platform.python_version(),
        "platform": f"{platform.system()} {platform.release()} ({platform.machine()})",
        "ffmpeg_ok": ffmpeg_ok,
        "ffmpeg_path": handler.ffmpeg_path,
        "ffprobe_ok": ffprobe_ok,
        "ffprobe_path": handler.ffprobe_path,
        "ffmpeg_version": version,
        "hardware_acceleration": hw or None,
    }
    if args.json:
        print(json.dumps(info, indent=2, ensure_ascii=False))
    else:
        for key, value in info.items():
            print(f"{key:<22} {value if value is not None else '-'}")
    return 0 if ffmpeg_ok and ffprobe_ok else 1


# ─── Argument parser ────────────────────────────────────────────────────────
def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="shuttle-codec",
        description="Convert video, audio and images with FFmpeg — from the GUI or headlessly.",
    )
    parser.add_argument("--version", action="version", version=f"shuttle-codec {__version__}")
    parser.add_argument("--lang", choices=("en", "es"), default=os.environ.get("SHUTTLE_LANG", "en"),
                        help="Language for messages and preset names (default: en).")
    sub = parser.add_subparsers(dest="command")

    convert = sub.add_parser("convert", help="Convert one or more media files.")
    convert.add_argument("inputs", nargs="+", help="Input media files.")
    convert.add_argument("-o", "--output", help="Output file (single input) or output directory.")
    convert.add_argument("-d", "--out-dir", help="Directory for generated output names.")
    convert.add_argument("--format", help="Video format label or alias (h264, h265, av1, prores, webm, gif, ...).")
    convert.add_argument("--preset", help="Use-case preset id (see 'shuttle-codec presets').")
    convert.add_argument("--crf", type=int, help="Constant quality (lower is better).")
    convert.add_argument("--encoder-preset", help="Encoder speed preset: ultrafast ... veryslow.")
    convert.add_argument("--resolution", help="Output resolution: 1080p, 1280x720, Original.")
    convert.add_argument("--fps", help="Output frame rate, e.g. 30 or Original.")
    convert.add_argument("--target-size", type=float, metavar="MB", help="Aim for an output size in MB.")
    convert.add_argument("--colors", type=int, help="GIF palette size (2-256).")
    convert.add_argument("--audio-format", help="Audio format for audio-only inputs or extraction (mp3, flac, ...).")
    convert.add_argument("--audio-codec", help="Audio encoder for video outputs (default: aac).")
    convert.add_argument("--audio-bitrate", help="Audio bitrate, e.g. 192k.")
    convert.add_argument("--sample-rate", type=int, help="Audio sample rate in Hz (e.g. 48000).")
    convert.add_argument("--channels", type=int, help="Audio channels (1=mono, 2=stereo).")
    convert.add_argument("--no-audio", action="store_true", help="Drop the audio track.")
    convert.add_argument("--keep-audio", action=argparse.BooleanOptionalAction, default=None,
                         help="Keep (or drop) the audio track.")
    convert.add_argument("--copy-audio", action="store_true", help="Stream-copy audio when the container allows it.")
    convert.add_argument("--extract-audio", action="store_true", help="Save only the audio track of a video.")
    convert.add_argument("--image-format", help="Image format for still images / exported frames (png, jpg, webp...).")
    convert.add_argument("--quality", type=int, help="Image quality 1-100 (default: 92).")
    convert.add_argument("--frame-at", metavar="TIME", help="Export a single frame at TIME as an image.")
    convert.add_argument("--trim", metavar="START-END", help="Cut the segment START-END (seconds or HH:MM:SS).")
    convert.add_argument("--faststart", action="store_true",
                         help="Move the MP4/MOV index to the front (web streaming).")
    convert.add_argument("--strip-metadata", action="store_true", help="Remove container metadata (privacy).")
    convert.add_argument("--loudnorm", action="store_true", help="Normalize loudness to -16 LUFS (EBU R128).")
    convert.add_argument("--copy-video", action="store_true", help="Remux the video track without re-encoding.")
    convert.add_argument("--hw-accel", action="store_true", help="Use hardware encoding when available.")
    convert.add_argument("--hw-decode", action="store_true", help="Use hardware decoding when available.")
    convert.add_argument("-j", "--jobs", type=int, default=1,
                         help="Number of files to convert in parallel (default: 1).")
    convert.add_argument("--dry-run", action="store_true", help="Print the FFmpeg commands without running them.")
    convert.add_argument("-q", "--quiet", action="store_true", help="Only print errors.")
    convert.set_defaults(func=cmd_convert)

    probe = sub.add_parser("probe", help="Show media information for a file.")
    probe.add_argument("file")
    probe.add_argument("--json", action="store_true")
    probe.set_defaults(func=cmd_probe)

    formats = sub.add_parser("formats", help="List supported output formats.")
    formats.add_argument("--json", action="store_true")
    formats.set_defaults(func=cmd_formats)

    presets = sub.add_parser("presets", help="List use-case presets.")
    presets.add_argument("--json", action="store_true")
    presets.set_defaults(func=cmd_presets)

    doctor = sub.add_parser("doctor", help="Check the FFmpeg installation and environment.")
    doctor.add_argument("--json", action="store_true")
    doctor.set_defaults(func=cmd_doctor)

    return parser


def _launch_gui() -> int:
    """Start the desktop application (only place the CLI touches Qt)."""
    from .main import main as gui_main

    gui_main()
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    if argv is None:
        argv = sys.argv[1:]
    if not argv:
        return _launch_gui()
    args = parser.parse_args(argv)
    if not getattr(args, "command", None):
        return _launch_gui()

    set_language(args.lang or get_language())
    handler = FFmpegHandler()
    try:
        result: int = args.func(handler, args)
    except CliError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 2
    return result


if __name__ == "__main__":  # pragma: no cover
    sys.exit(main())
