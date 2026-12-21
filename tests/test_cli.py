"""Tests for the headless CLI (`src.cli`).

The CLI is deliberately Qt-free: it exercises the same FFmpeg engine the GUI
uses, so these tests also serve as the contract for automation users.
"""

import contextlib
import io
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from src.cli import (
    CliError,
    build_jobs,
    build_parser,
    main,
    parse_resolution,
    parse_time,
    parse_trim,
    resolve_format,
)
from src.ffmpeg_downloader import find_ffmpeg_status
from src.ffmpeg_handler import FFmpegHandler
from src.i18n import get_language, set_language

HAS_FFMPEG = find_ffmpeg_status().ok
_ORIGINAL_LANG = get_language()


def _run_cli(argv: list[str]) -> tuple[int, str, str]:
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        code = main(argv)
    return code, out.getvalue(), err.getvalue()


class TestParsingHelpers(unittest.TestCase):
    def test_resolve_format_exact_case_insensitive_alias_and_extension(self) -> None:
        formats = FFmpegHandler.VIDEO_FORMATS
        aliases = {"h265": "MP4 (H.265)", "prores": "MOV (ProRes)", "mkv": "MKV (H.264)"}
        self.assertEqual(resolve_format("MP4 (H.264)", formats, aliases), "MP4 (H.264)")
        self.assertEqual(resolve_format("webm (vp9)", formats, aliases), "WebM (VP9)")
        self.assertEqual(resolve_format("prores", formats, aliases), "MOV (ProRes)")
        self.assertEqual(resolve_format(".mkv", formats, aliases), "MKV (H.264)")
        self.assertIsNone(resolve_format("nope", formats, aliases))

    def test_parse_resolution_variants(self) -> None:
        self.assertEqual(parse_resolution("1080p"), "1920:1080")
        self.assertEqual(parse_resolution("720P"), "1280:720")
        self.assertEqual(parse_resolution("1920x1080"), "1920:1080")
        self.assertEqual(parse_resolution("1280:720"), "1280:720")
        self.assertEqual(parse_resolution("1920x1080 (1080p)"), "1920:1080")
        self.assertIsNone(parse_resolution("Original"))
        self.assertIsNone(parse_resolution(None))
        with self.assertRaises(CliError):
            parse_resolution("huge")

    def test_parse_time_variants(self) -> None:
        self.assertEqual(parse_time("12.5"), 12.5)
        self.assertEqual(parse_time("1:30"), 90.0)
        self.assertEqual(parse_time("01:02:03.5"), 3723.5)
        with self.assertRaises(CliError):
            parse_time("abc")
        with self.assertRaises(CliError):
            parse_time("-3")

    def test_parse_trim(self) -> None:
        self.assertEqual(parse_trim(None), (None, None))
        self.assertEqual(parse_trim("10-25"), (10.0, 15.0))
        self.assertEqual(parse_trim("00:01:00-00:02:30"), (60.0, 90.0))
        with self.assertRaises(CliError):
            parse_trim("25-10")
        with self.assertRaises(CliError):
            parse_trim("42")


class TestCommandBuilding(unittest.TestCase):
    def setUp(self) -> None:
        set_language("en")
        self.addCleanup(set_language, _ORIGINAL_LANG)
        self.tmp = tempfile.mkdtemp(prefix="shuttle-cli-")
        self.addCleanup(shutil.rmtree, self.tmp, ignore_errors=True)
        self.video = os.path.join(self.tmp, "clip.mp4")
        with open(self.video, "wb") as handle:
            handle.write(b"not a real video")

    def _args(self, *extra: str):
        return build_parser().parse_args(["convert", self.video, *extra])

    def test_preset_dry_run_builds_expected_command(self) -> None:
        with patch.object(FFmpegHandler, "get_file_summary", return_value={"video_codec": "h264"}):
            code, out, err = _run_cli(["convert", self.video, "--preset", "youtube_1080p", "--dry-run"])
        self.assertEqual(code, 0, err)
        self.assertIn("libx264", out)
        self.assertIn("scale=1920:1080", out)
        self.assertIn("-movflags +faststart", out)
        self.assertIn("clip_shuttle.mp4", out)

    def test_alias_and_new_codecs(self) -> None:
        with patch.object(FFmpegHandler, "get_file_summary", return_value={"video_codec": "h264"}):
            code, out, err = _run_cli([
                "convert", self.video, "--format", "av1", "--encoder-preset", "fast",
                "--crf", "38", "--loudnorm", "--strip-metadata", "--dry-run",
            ])
        self.assertEqual(code, 0, err)
        self.assertIn("libsvtav1", out)
        self.assertIn("-preset 9", out)
        self.assertIn("-crf 38", out)
        self.assertIn("loudnorm", out)
        self.assertIn("-map_metadata -1", out)

    def test_prores_command(self) -> None:
        with patch.object(FFmpegHandler, "get_file_summary", return_value={"video_codec": "h264"}):
            code, out, err = _run_cli(["convert", self.video, "--format", "prores", "-o",
                                       os.path.join(self.tmp, "out.mov"), "--dry-run"])
        self.assertEqual(code, 0, err)
        self.assertIn("prores_ks", out)
        self.assertIn("-profile:v 3", out)
        self.assertIn("out.mov", out)

    def test_trim_and_frame_export(self) -> None:
        with patch.object(FFmpegHandler, "get_file_summary", return_value={"video_codec": "h264"}):
            code, out, err = _run_cli([
                "convert", self.video, "--trim", "5-15", "-o", os.path.join(self.tmp, "t.mp4"), "--dry-run",
            ])
            self.assertEqual(code, 0, err)
            self.assertIn("-ss 5.0", out)
            self.assertIn("-t 10.0", out)

            code, out, err = _run_cli([
                "convert", self.video, "--frame-at", "1:05", "--image-format", "jpg",
                "-o", os.path.join(self.tmp, "frame.jpg"), "--dry-run",
            ])
        self.assertEqual(code, 0, err)
        self.assertIn("-ss 65.0", out)
        self.assertIn("mjpeg", out)
        self.assertIn("-frames:v 1", out)

    def test_copy_video_remux(self) -> None:
        with patch.object(FFmpegHandler, "get_file_summary", return_value={"video_codec": "h264"}):
            code, out, err = _run_cli([
                "convert", self.video, "--format", "mkv", "--copy-video",
                "-o", os.path.join(self.tmp, "r.mkv"), "--dry-run",
            ])
        self.assertEqual(code, 0, err)
        self.assertIn("-c:v copy", out)
        self.assertNotIn("-crf", out)

    def test_audio_extraction_and_opus(self) -> None:
        with patch.object(FFmpegHandler, "get_file_summary", return_value={"video_codec": "h264"}):
            code, out, err = _run_cli([
                "convert", self.video, "--extract-audio", "--audio-format", "opus",
                "--sample-rate", "48000", "--channels", "2", "-o", os.path.join(self.tmp, "a.opus"), "--dry-run",
            ])
        self.assertEqual(code, 0, err)
        self.assertIn("libopus", out)
        self.assertIn("-ar 48000", out)
        self.assertIn("-ac 2", out)
        self.assertIn("-vn", out)

    def test_unknown_format_and_missing_input_are_user_errors(self) -> None:
        code, _out, err = _run_cli(["convert", self.video, "--format", "nope", "--dry-run"])
        self.assertEqual(code, 2)
        self.assertIn("Unknown video format", err)
        code, _out, err = _run_cli(["convert", os.path.join(self.tmp, "missing.mp4"), "--dry-run"])
        self.assertEqual(code, 2)
        self.assertIn("not found", err)

    def test_batch_output_names_never_collide(self) -> None:
        other_dir = os.path.join(self.tmp, "other")
        os.makedirs(other_dir)
        other = os.path.join(other_dir, "clip.mp4")
        shutil.copy(self.video, other)
        out_dir = os.path.join(self.tmp, "out")
        args = build_parser().parse_args(["convert", self.video, other, "-d", out_dir, "--dry-run"])
        handler = FFmpegHandler()
        with patch.object(FFmpegHandler, "get_file_summary", return_value={"video_codec": "h264"}):
            jobs = build_jobs(handler, args)
        paths = [job.output_path for job in jobs]
        self.assertEqual(len(set(paths)), 2)
        self.assertTrue(all(os.path.dirname(p) == out_dir for p in paths))

    def test_explicit_output_is_overwritten_but_generated_names_are_unique(self) -> None:
        out_dir = os.path.join(self.tmp, "out")
        os.makedirs(out_dir)
        existing = os.path.join(out_dir, "clip_shuttle.mp4")
        with open(existing, "wb") as handle:
            handle.write(b"old")
        args = build_parser().parse_args(["convert", self.video, "-d", out_dir, "--dry-run"])
        handler = FFmpegHandler()
        with patch.object(FFmpegHandler, "get_file_summary", return_value={"video_codec": "h264"}):
            jobs = build_jobs(handler, args)
        self.assertEqual(jobs[0].output_path, os.path.join(out_dir, "clip_shuttle_1.mp4"))

    def test_preset_flag_conflicts_are_validated(self) -> None:
        with self.assertRaises(CliError):
            build_jobs(FFmpegHandler(), build_parser().parse_args(["convert", self.video, "--preset", "nope"]))
        args = self._args("--format", "jpg")
        with patch.object(FFmpegHandler, "get_file_summary", return_value={"video_codec": "h264"}), \
                self.assertRaises(CliError):
            build_jobs(FFmpegHandler(), args)


class TestInfoCommands(unittest.TestCase):
    def setUp(self) -> None:
        set_language("en")
        self.addCleanup(set_language, _ORIGINAL_LANG)

    def test_formats_json_lists_new_encoders(self) -> None:
        code, out, err = _run_cli(["formats", "--json"])
        self.assertEqual(code, 0, err)
        self.assertIn("MP4 (AV1)", out)
        self.assertIn("MOV (ProRes)", out)
        self.assertIn("Opus", out)

    def test_presets_json_lists_new_market_presets(self) -> None:
        code, out, err = _run_cli(["presets", "--json"])
        self.assertEqual(code, 0, err)
        self.assertIn("tiktok", out)
        self.assertIn("web_720p", out)

    def test_doctor_reports_environment(self) -> None:
        code, out, err = _run_cli(["doctor", "--json"])
        self.assertEqual(code, 0 if HAS_FFMPEG else 1, err)
        self.assertIn("ffmpeg_ok", out)
        self.assertIn("shuttle_codec", out)

    def test_probe_missing_file(self) -> None:
        code, _out, err = _run_cli(["probe", "Z:/definitely/missing.mp4"])
        self.assertEqual(code, 1)
        self.assertIn("not found", err)


@unittest.skipUnless(HAS_FFMPEG, "FFmpeg/ffprobe not available")
class TestCliIntegration(unittest.TestCase):
    """Real end-to-end runs of the CLI against a synthetic clip."""

    def setUp(self) -> None:
        set_language("en")
        self.addCleanup(set_language, _ORIGINAL_LANG)
        self.tmp = tempfile.mkdtemp(prefix="shuttle-cli-it-")
        self.addCleanup(shutil.rmtree, self.tmp, ignore_errors=True)
        self.source = os.path.join(self.tmp, "src.mp4")
        status = find_ffmpeg_status()
        assert status.ffmpeg is not None
        subprocess.run([
            status.ffmpeg, "-hide_banner", "-loglevel", "error",
            "-f", "lavfi", "-i", "testsrc=size=160x120:rate=10:duration=2",
            "-f", "lavfi", "-i", "sine=frequency=440:duration=2",
            "-c:v", "libx264", "-pix_fmt", "yuv420p", "-c:a", "aac", "-y", self.source,
        ], check=True, capture_output=True)

    def test_probe_json(self) -> None:
        code, out, err = _run_cli(["probe", self.source, "--json"])
        self.assertEqual(code, 0, err)
        self.assertIn('"video_codec": "h264"', out)
        self.assertIn('"audio_codec": "aac"', out)

    def test_convert_with_faststart_and_strip_metadata(self) -> None:
        output = os.path.join(self.tmp, "out.mp4")
        code, _out, err = _run_cli([
            "convert", self.source, "-o", output, "-q",
            "--crf", "30", "--encoder-preset", "ultrafast",
            "--faststart", "--strip-metadata", "--trim", "0-1",
        ])
        self.assertEqual(code, 0, err)
        self.assertTrue(os.path.isfile(output))
        self.assertGreater(os.path.getsize(output), 0)

    def test_batch_creates_unique_files_in_output_dir(self) -> None:
        out_dir = os.path.join(self.tmp, "batch")
        code, out, err = _run_cli([
            "convert", self.source, self.source, "-d", out_dir, "-j", "2", "-q",
            "--encoder-preset", "ultrafast", "--crf", "32",
        ])
        self.assertEqual(code, 0, err)
        files = sorted(os.listdir(out_dir))
        self.assertEqual(len(files), 2)
        self.assertNotEqual(files[0], files[1])


if __name__ == "__main__":
    unittest.main()
