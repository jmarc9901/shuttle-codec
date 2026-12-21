"""Tests for the v2.0 engine features.

Covers the new codecs/formats, the extended FFmpeg command builder (faststart,
metadata stripping, loudness normalization, audio resampling, stream copy and
hardware decoding), the machine-readable progress pipeline and the thumbnail
extractor. All FFmpeg calls are faked so the suite stays fast and offline.
"""

import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from typing import Any
from unittest.mock import MagicMock, patch

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from src.ffmpeg_handler import (
    AV1_PRESET,
    COPY_SAFE_AUDIO_CODECS,
    FASTSTART_EXTENSIONS,
    LOUDNORM_FILTER,
    SOFTWARE_ALTERNATIVES,
    FFmpegHandler,
    _duration_from_command,
    _ProgressState,
    inject_progress_args,
    parse_progress_line,
    progress_seconds,
)


class _FakeProcess:
    """Minimal Popen stand-in with iterable stdout/stderr streams."""

    def __init__(
        self,
        stdout_lines: list[str] | None = None,
        stderr_lines: list[str] | None = None,
        returncode: int = 0,
    ) -> None:
        self.stdout = iter(stdout_lines or [])
        self.stderr = iter(stderr_lines or [])
        self.returncode = returncode
        self.waited = False

    def wait(self, timeout: float | None = None) -> int:
        self.waited = True
        return self.returncode


class _TempInputMixin(unittest.TestCase):
    """Provides a real (empty) input file so `_resolve_path` succeeds."""

    def setUp(self) -> None:
        self.handler = FFmpegHandler()
        handle, self.input_path = tempfile.mkstemp(suffix=".mp4")
        os.close(handle)
        self.output_path = os.path.join(tempfile.gettempdir(), "shuttle_out.mp4")

    def tearDown(self) -> None:
        if os.path.exists(self.input_path):
            os.remove(self.input_path)


class TestNewFormats(unittest.TestCase):
    def test_video_formats_expose_new_codecs(self) -> None:
        formats = FFmpegHandler.VIDEO_FORMATS
        self.assertEqual(formats["MP4 (AV1)"]["video_codec"], "libsvtav1")
        self.assertEqual(formats["MP4 (AV1)"]["extension"], ".mp4")
        self.assertEqual(formats["WebM (AV1)"]["video_codec"], "libsvtav1")
        self.assertEqual(formats["WebM (AV1)"]["extension"], ".webm")
        self.assertEqual(formats["MOV (ProRes)"]["video_codec"], "prores_ks")
        self.assertEqual(formats["MOV (ProRes)"]["extension"], ".mov")
        self.assertEqual(formats["MOV (ProRes)"]["presets"], [])
        self.assertEqual(formats["MKV (H.265)"]["video_codec"], "libx265")
        self.assertEqual(formats["MKV (H.265)"]["extension"], ".mkv")

    def test_new_audio_formats(self) -> None:
        audio = FFmpegHandler.AUDIO_FORMATS
        self.assertEqual(audio["Opus"]["audio_codec"], "libopus")
        self.assertEqual(audio["ALAC"]["audio_codec"], "alac")
        self.assertEqual(audio["AIFF"]["audio_codec"], "pcm_s16be")
        self.assertEqual(audio["AC3"]["audio_codec"], "ac3")
        for name in ("Opus", "ALAC", "AIFF", "AC3"):
            with self.subTest(name):
                self.assertTrue(audio[name]["bitrates"])
                self.assertTrue(audio[name]["extension"].startswith("."))

    def test_new_containers_are_copy_safe_entries(self) -> None:
        for name in ("MP4 (AV1)", "MOV (ProRes)", "MKV (H.265)"):
            with self.subTest(name):
                self.assertIn(name, COPY_SAFE_AUDIO_CODECS)
        self.assertIn("opus", COPY_SAFE_AUDIO_CODECS["MP4 (AV1)"])
        self.assertIn("pcm_s24le", COPY_SAFE_AUDIO_CODECS["MOV (ProRes)"])

    def test_av1_hardware_alternatives(self) -> None:
        for encoder in ("av1_nvenc", "av1_amf", "av1_qsv"):
            self.assertEqual(SOFTWARE_ALTERNATIVES[encoder], "libsvtav1")

    def test_default_video_codecs_have_bpp_estimates(self) -> None:
        # estimate_output_size_mb returns None for a known format with no BPP.
        for name, fmt in FFmpegHandler.VIDEO_FORMATS.items():
            if fmt.get("gif_mode"):
                continue
            with self.subTest(name):
                summary = {"duration": 10.0, "width": 1920, "height": 1080, "size_mb": 20.0}
                result = FFmpegHandler().estimate_output_size_mb(
                    summary, {"format": name, "crf": fmt["default_crf"]}
                )
                self.assertIsNotNone(result)
                self.assertGreater(result or 0, 0.0)


class TestBuildCommandFeatures(_TempInputMixin):
    def _cmd(self, mode: str, settings: dict[str, Any], output: str | None = None, **kwargs: Any) -> list[str]:
        cmd = self.handler.build_convert_command(
            self.input_path,
            output or self.output_path,
            mode,
            settings,
            **kwargs,
        )
        self.assertIsNotNone(cmd)
        return cmd or []

    @staticmethod
    def _pair(cmd: list[str], flag: str) -> str | None:
        if flag not in cmd:
            return None
        index = cmd.index(flag)
        if index + 1 >= len(cmd):
            return None
        return cmd[index + 1]

    def test_av1_uses_numeric_svt_preset_and_crf(self) -> None:
        cmd = self._cmd("video", {"format": "MP4 (AV1)", "crf": 30, "preset": "slow", "keep_audio": False})
        self.assertEqual(self._pair(cmd, "-c:v"), "libsvtav1")
        self.assertEqual(self._pair(cmd, "-crf"), "30")
        self.assertEqual(self._pair(cmd, "-preset"), str(AV1_PRESET["slow"]))

    def test_av1_default_preset_is_medium(self) -> None:
        cmd = self._cmd("video", {"format": "WebM (AV1)", "crf": 35, "keep_audio": False})
        self.assertEqual(self._pair(cmd, "-c:v"), "libsvtav1")
        self.assertEqual(self._pair(cmd, "-preset"), str(AV1_PRESET["medium"]))

    def test_prores_uses_apple_profile_without_crf(self) -> None:
        cmd = self._cmd(
            "video",
            {"format": "MOV (ProRes)", "crf": 12, "keep_audio": False},
            output=os.path.join(tempfile.gettempdir(), "shuttle_out.mov"),
        )
        self.assertEqual(self._pair(cmd, "-c:v"), "prores_ks")
        self.assertEqual(self._pair(cmd, "-profile:v"), "3")
        self.assertEqual(self._pair(cmd, "-vendor"), "apl0")
        self.assertEqual(self._pair(cmd, "-pix_fmt"), "yuv422p10le")
        self.assertNotIn("-crf", cmd)

    def test_av1_hardware_encoder_selection_and_fallback(self) -> None:
        self.handler._encoders_cache = " V....D av1_nvenc  NVIDIA NVENC AV1 encoder"
        self.assertEqual(self.handler._get_hw_encoder("MP4 (AV1)"), "av1_nvenc")
        cmd = self._cmd(
            "video",
            {"format": "MP4 (AV1)", "crf": 30, "hw_accel": True, "keep_audio": False},
        )
        self.assertEqual(self._pair(cmd, "-c:v"), "av1_nvenc")
        self.assertEqual(self._pair(cmd, "-cq"), "30")
        fallback = self.handler.build_software_fallback(cmd)
        self.assertIsNotNone(fallback)
        assert fallback is not None
        self.assertEqual(self._pair(fallback, "-c:v"), "libsvtav1")
        self.assertEqual(self._pair(fallback, "-crf"), "30")
        self.assertNotIn("-cq", fallback)
        self.assertEqual(fallback[-1], self.output_path)

    def test_faststart_only_applied_to_mp4_family(self) -> None:
        mp4 = self._cmd("video", {"format": "MP4 (H.264)", "faststart": True, "keep_audio": False})
        self.assertEqual(self._pair(mp4, "-movflags"), "+faststart")
        mov = self._cmd(
            "video",
            {"format": "MOV", "faststart": True, "keep_audio": False},
            output=os.path.join(tempfile.gettempdir(), "shuttle_out.mov"),
        )
        self.assertEqual(self._pair(mov, "-movflags"), "+faststart")
        mkv = self._cmd(
            "video",
            {"format": "MKV (H.264)", "faststart": True, "keep_audio": False},
            output=os.path.join(tempfile.gettempdir(), "shuttle_out.mkv"),
        )
        self.assertNotIn("-movflags", mkv)
        off = self._cmd("video", {"format": "MP4 (H.264)", "faststart": False, "keep_audio": False})
        self.assertNotIn("-movflags", off)
        self.assertTrue({".mp4", ".mov"} <= FASTSTART_EXTENSIONS)

    def test_strip_metadata_in_all_media_modes(self) -> None:
        video = self._cmd("video", {"format": "MP4 (H.264)", "strip_metadata": True, "keep_audio": False})
        self.assertEqual(self._pair(video, "-map_metadata"), "-1")
        audio = self._cmd(
            "audio", {"format": "MP3", "bitrate": "192k", "strip_metadata": True}, output="out.mp3"
        )
        self.assertEqual(self._pair(audio, "-map_metadata"), "-1")
        extract = self._cmd(
            "extract_audio",
            {"audio_codec": "libmp3lame", "bitrate": "192k", "strip_metadata": True},
            output="out.mp3",
        )
        self.assertEqual(self._pair(extract, "-map_metadata"), "-1")
        image = self._cmd("image", {"format": "PNG", "strip_metadata": True}, output="out.png")
        self.assertEqual(self._pair(image, "-map_metadata"), "-1")

    def test_loudnorm_forces_audio_reencode_even_when_copy_requested(self) -> None:
        with patch.object(self.handler, "can_copy_audio", return_value=True):
            plain = self._cmd(
                "video",
                {"format": "MP4 (H.264)", "copy_audio": True, "keep_audio": True},
            )
            self.assertEqual(self._pair(plain, "-c:a"), "copy")
            normalized = self._cmd(
                "video",
                {"format": "MP4 (H.264)", "copy_audio": True, "loudnorm": True, "keep_audio": True},
            )
        self.assertEqual(self._pair(normalized, "-c:a"), "aac")
        self.assertEqual(self._pair(normalized, "-af"), LOUDNORM_FILTER)

    def test_audio_codec_and_bitrate_override(self) -> None:
        cmd = self._cmd(
            "video",
            {
                "format": "MP4 (H.264)",
                "keep_audio": True,
                "audio_codec": "ac3",
                "audio_bitrate": "384k",
            },
        )
        self.assertEqual(self._pair(cmd, "-c:a"), "ac3")
        self.assertEqual(self._pair(cmd, "-b:a"), "384k")

    def test_webm_keeps_container_codec_over_audio_choice(self) -> None:
        cmd = self._cmd(
            "video",
            {"format": "WebM (VP9)", "keep_audio": True, "audio_codec": "aac", "audio_bitrate": "auto"},
        )
        self.assertEqual(self._pair(cmd, "-c:a"), "libopus")
        self.assertNotIn("-b:a", cmd)

    def test_sample_rate_and_channels_in_video_audio_and_extract(self) -> None:
        video = self._cmd(
            "video",
            {"format": "MP4 (H.264)", "keep_audio": True, "sample_rate": 48000, "channels": 1},
        )
        self.assertEqual(self._pair(video, "-ar"), "48000")
        self.assertEqual(self._pair(video, "-ac"), "1")
        audio = self._cmd(
            "audio",
            {"format": "WAV", "bitrate": "auto", "sample_rate": "44100", "channels": "2"},
            output="out.wav",
        )
        self.assertEqual(self._pair(audio, "-ar"), "44100")
        self.assertEqual(self._pair(audio, "-ac"), "2")
        extract = self._cmd(
            "extract_audio",
            {
                "audio_codec": "aac",
                "bitrate": "auto",
                "sample_rate": 48000,
                "channels": 2,
                "loudnorm": True,
            },
            output="out.m4a",
        )
        self.assertEqual(self._pair(extract, "-ar"), "48000")
        self.assertEqual(self._pair(extract, "-ac"), "2")
        self.assertEqual(self._pair(extract, "-af"), LOUDNORM_FILTER)
        # "auto" means the encoder chooses, so no bitrate flag is passed.
        self.assertNotIn("-b:a", extract)

    def test_audio_mode_loudnorm(self) -> None:
        cmd = self._cmd(
            "audio", {"format": "MP3", "bitrate": "auto", "loudnorm": True}, output="out.mp3"
        )
        self.assertEqual(self._pair(cmd, "-af"), LOUDNORM_FILTER)

    def test_copy_video_stream_copy(self) -> None:
        cmd = self._cmd("video", {"format": "MP4 (H.264)", "copy_video": True, "keep_audio": False})
        self.assertEqual(self._pair(cmd, "-c:v"), "copy")
        self.assertNotIn("-crf", cmd)

    def test_hw_decode_added_before_input(self) -> None:
        cmd = self._cmd(
            "video",
            {"format": "MP4 (H.264)", "hw_decode": True, "keep_audio": False},
        )
        self.assertEqual(self._pair(cmd, "-hwaccel"), "auto")
        self.assertLess(cmd.index("-hwaccel"), cmd.index("-i"))
        off = self._cmd("video", {"format": "MP4 (H.264)", "hw_decode": False, "keep_audio": False})
        self.assertNotIn("-hwaccel", off)

    def test_new_audio_formats_build_commands(self) -> None:
        cases = {"Opus": "libopus", "ALAC": "alac", "AIFF": "pcm_s16be", "AC3": "ac3"}
        for name, codec in cases.items():
            with self.subTest(name):
                fmt = FFmpegHandler.AUDIO_FORMATS[name]
                cmd = self._cmd(
                    "audio",
                    {"format": name, "bitrate": fmt["bitrates"][0]},
                    output=f"out{fmt['extension']}",
                )
                self.assertEqual(self._pair(cmd, "-c:a"), codec)
                self.assertIn("-vn", cmd)

    def test_output_path_stays_last(self) -> None:
        cmd = self._cmd(
            "video",
            {
                "format": "MP4 (H.264)",
                "faststart": True,
                "strip_metadata": True,
                "keep_audio": True,
                "loudnorm": True,
            },
        )
        self.assertEqual(cmd[-1], self.output_path)
        self.assertEqual(cmd.count("-y"), 1)


class TestProgressHelpers(unittest.TestCase):
    def test_inject_progress_keeps_output_last(self) -> None:
        cmd = ["ffmpeg", "-i", "in.mp4", "-c:v", "libx264", "-y", "out.mp4"]
        result = inject_progress_args(cmd)
        self.assertEqual(result[-1], "out.mp4")
        self.assertEqual(
            result[-5:], ["-y", "-progress", "pipe:1", "-nostats", "out.mp4"]
        )
        self.assertEqual(cmd, ["ffmpeg", "-i", "in.mp4", "-c:v", "libx264", "-y", "out.mp4"])

    def test_inject_progress_is_idempotent_and_safe_on_short_commands(self) -> None:
        cmd = ["ffmpeg", "-progress", "pipe:1", "-i", "in.mp4", "out.mp4"]
        self.assertEqual(inject_progress_args(cmd), cmd)
        self.assertEqual(inject_progress_args(["ffmpeg"]), ["ffmpeg"])
        self.assertEqual(inject_progress_args([]), [])

    def test_parse_progress_line(self) -> None:
        self.assertEqual(parse_progress_line("out_time_us=2500000\n"), ("out_time_us", "2500000"))
        self.assertEqual(parse_progress_line("  speed = 1.5x  "), ("speed", "1.5x"))
        self.assertIsNone(parse_progress_line("no separator here"))
        self.assertIsNone(parse_progress_line("=value"))
        self.assertIsNone(parse_progress_line(""))

    def test_progress_seconds_prefers_microseconds(self) -> None:
        self.assertEqual(progress_seconds({"out_time_us": "1500000"}), 1.5)
        self.assertEqual(progress_seconds({"out_time_ms": "2000000"}), 2.0)
        self.assertEqual(progress_seconds({"out_time": "00:01:30.500000"}), 90.5)
        self.assertEqual(progress_seconds({"out_time": "01:02:03.25"}), 3723.25)
        # N/A falls through to the next available field.
        self.assertEqual(
            progress_seconds({"out_time_us": "N/A", "out_time": "00:00:05.000000"}), 5.0
        )
        self.assertIsNone(progress_seconds({"out_time_us": "N/A"}))
        self.assertIsNone(progress_seconds({}))
        self.assertEqual(progress_seconds({"out_time_us": "-100000"}), 0.0)

    def test_duration_from_trim_command(self) -> None:
        self.assertEqual(_duration_from_command(["ffmpeg", "-i", "in.mp4", "-t", "12.5", "out.mp4"]), 12.5)
        self.assertIsNone(_duration_from_command(["ffmpeg", "-i", "in.mp4", "out.mp4"]))
        self.assertIsNone(_duration_from_command(["ffmpeg", "-t", "nope", "out.mp4"]))
        self.assertIsNone(_duration_from_command(["ffmpeg", "-t", "0", "out.mp4"]))

    def test_progress_state_percent_is_monotonic_and_capped(self) -> None:
        state = _ProgressState(100.0, 100.0)
        self.assertEqual(state.percent(10), 10)
        self.assertIsNone(state.percent(10))
        self.assertIsNone(state.percent(5))
        self.assertEqual(state.percent(50), 50)
        self.assertEqual(state.percent(100), 99)
        self.assertIsNone(state.percent(0))
        self.assertIsNone(state.percent(-1))

    def test_progress_state_without_duration_reports_nothing(self) -> None:
        state = _ProgressState(100.0, None)
        self.assertIsNone(state.percent(20))
        self.assertIsNone(state.eta(20, 110.0))
        state.set_duration(80.0)
        self.assertEqual(state.duration, 80.0)
        state.set_duration(50.0)  # first known duration wins
        self.assertEqual(state.duration, 80.0)

    def test_progress_state_eta_is_throttled(self) -> None:
        state = _ProgressState(100.0, 100.0)
        first = state.eta(25.0, 110.0, speed=2.5)
        self.assertIsNotNone(first)
        assert first is not None
        self.assertEqual(first[0], "0m 30s")
        self.assertEqual(first[1], "2.5x")
        self.assertIsNone(state.eta(30.0, 110.5, speed=2.5))
        second = state.eta(50.0, 112.0, speed=2.5)
        self.assertIsNotNone(second)
        assert second is not None
        self.assertEqual(second[0], "0m 20s")

    def test_progress_state_eta_computes_speed_when_unknown(self) -> None:
        state = _ProgressState(100.0, 100.0)
        update = state.eta(50.0, 110.0)
        self.assertIsNotNone(update)
        assert update is not None
        self.assertEqual(update[0], "0m 10s")
        self.assertEqual(update[1], "5.0x")


class TestStartConversion(unittest.TestCase):
    def setUp(self) -> None:
        self.handler = FFmpegHandler()
        self.cmd = ["ffmpeg", "-i", "in.mp4", "-t", "10", "-c:v", "libx264", "-y", "out.mp4"]

    def test_parses_progress_stream_and_finishes_at_100(self) -> None:
        progress: list[tuple[int, str]] = []
        eta: list[tuple[str, str]] = []
        fake = _FakeProcess(
            stdout_lines=[
                "out_time_us=1000000",
                "speed=1.0x",
                "progress=continue",
                "out_time_us=5000000",
                "progress=continue",
                "out_time_us=10000000",
                "progress=continue",
                "progress=end",
            ],
            stderr_lines=[
                "frame=1 fps=0 q=28.0 size=0kB time=00:00:00.00",
                "Conversion complete",
            ],
            returncode=0,
        )
        with patch("subprocess.Popen", return_value=fake) as popen:
            ok = self.handler.start_conversion(
                self.cmd,
                progress_callback=lambda p, t: progress.append((p, t)),
                eta_callback=lambda a, b: eta.append((a, b)),
            )
        self.assertTrue(ok)
        self.assertEqual([p for p, _ in progress], [10, 50, 99, 100])
        self.assertTrue(all(text == "" for _, text in progress))
        self.assertEqual(self.handler.last_error, "frame=1 fps=0 q=28.0 size=0kB time=00:00:00.00\nConversion complete")
        run_cmd = popen.call_args[0][0]
        self.assertIn("-progress", run_cmd)
        self.assertEqual(run_cmd[-1], "out.mp4")

    def test_stderr_time_is_used_as_fallback_and_duration_detected(self) -> None:
        progress: list[int] = []
        cmd = ["ffmpeg", "-i", "in.mp4", "-c:v", "libx264", "-y", "out.mp4"]
        fake = _FakeProcess(
            stdout_lines=[],
            stderr_lines=[
                "Duration: 00:00:20.00, start: 0.000000, bitrate: 1000 kb/s",
                "frame=10 time=00:00:10.00 bitrate=900kbits/s",
                "frame=20 time=00:00:19.99 bitrate=900kbits/s",
            ],
            returncode=0,
        )
        with patch("subprocess.Popen", return_value=fake):
            ok = self.handler.start_conversion(
                cmd, progress_callback=lambda p, _t: progress.append(p)
            )
        self.assertTrue(ok)
        self.assertEqual(progress, [50, 99, 100])

    def test_failure_does_not_report_100_and_keeps_error_tail(self) -> None:
        progress: list[int] = []
        stderr = [f"noise line {i}" for i in range(20)]
        stderr.append("[libx264 @ 0x1] Unknown encoder 'libx264'")
        fake = _FakeProcess(stdout_lines=[], stderr_lines=stderr, returncode=1)
        with patch("subprocess.Popen", return_value=fake):
            ok = self.handler.start_conversion(
                self.cmd, progress_callback=lambda p, _t: progress.append(p)
            )
        self.assertFalse(ok)
        self.assertEqual(progress, [])
        lines = self.handler.last_error.splitlines()
        self.assertLessEqual(len(lines), 12)
        self.assertIn("Unknown encoder", lines[-1])
        self.assertNotIn("noise line 0", self.handler.last_error)

    def test_last_error_reset_between_runs(self) -> None:
        self.handler.last_error = "old failure"
        fake = _FakeProcess(stdout_lines=[], stderr_lines=[], returncode=0)
        with patch("subprocess.Popen", return_value=fake):
            self.assertTrue(self.handler.start_conversion(self.cmd))
        self.assertEqual(self.handler.last_error, "")


class TestEstimateWithNewSettings(unittest.TestCase):
    def setUp(self) -> None:
        self.handler = FFmpegHandler()
        self.summary = {"duration": 60.0, "width": 1920, "height": 1080, "size_mb": 42.0}

    def test_copy_video_estimate_matches_source(self) -> None:
        result = self.handler.estimate_output_size_mb(
            self.summary, {"format": "MKV (H.264)", "copy_video": True}
        )
        self.assertEqual(result, 42.0)

    def test_prores_estimate_ignores_crf(self) -> None:
        low = self.handler.estimate_output_size_mb(
            self.summary, {"format": "MOV (ProRes)", "crf": 10}
        )
        high = self.handler.estimate_output_size_mb(
            self.summary, {"format": "MOV (ProRes)", "crf": 40}
        )
        self.assertEqual(low, high)
        self.assertIsNotNone(low)
        self.assertGreater(low or 0, 0)

    def test_av1_is_more_efficient_than_x264_at_default(self) -> None:
        av1 = self.handler.estimate_output_size_mb(
            self.summary, {"format": "MP4 (AV1)", "crf": 35}
        )
        x264 = self.handler.estimate_output_size_mb(
            self.summary, {"format": "MP4 (H.264)", "crf": 23}
        )
        self.assertIsNotNone(av1)
        self.assertIsNotNone(x264)
        self.assertLess(av1 or 0, x264 or 0)


class TestThumbnail(unittest.TestCase):
    def setUp(self) -> None:
        self.handler = FFmpegHandler()
        handle, self.path = tempfile.mkstemp(suffix=".mp4")
        os.close(handle)

    def tearDown(self) -> None:
        if os.path.exists(self.path):
            os.remove(self.path)

    def test_reads_png_from_pipe_with_requested_timestamp(self) -> None:
        result = MagicMock(returncode=0, stdout=b"\x89PNG\r\n\x1a\nfake")
        with patch("subprocess.run", return_value=result) as run:
            data = self.handler.extract_thumbnail_png(self.path, timestamp=2.5, width=120)
        self.assertEqual(data, b"\x89PNG\r\n\x1a\nfake")
        cmd = run.call_args[0][0]
        self.assertEqual(cmd[cmd.index("-ss") + 1], "2.500")
        self.assertIn("-frames:v", cmd)
        self.assertIn("scale=120:-2:flags=lanczos", cmd)
        self.assertEqual(cmd[-4:], ["image2pipe", "-vcodec", "png", "pipe:1"])
        self.assertEqual(run.call_args[1]["timeout"], 15)

    def test_returns_none_on_missing_file_or_ffmpeg_error(self) -> None:
        self.assertIsNone(self.handler.extract_thumbnail_png("/nonexistent/file.mp4", timestamp=1))
        failed = MagicMock(returncode=1, stdout=b"")
        with patch("subprocess.run", return_value=failed):
            self.assertIsNone(self.handler.extract_thumbnail_png(self.path, timestamp=1))
        with patch("subprocess.run", side_effect=subprocess.TimeoutExpired("ffmpeg", 15)):
            self.assertIsNone(self.handler.extract_thumbnail_png(self.path, timestamp=1))
        with patch("subprocess.run", return_value=MagicMock(returncode=0, stdout=b"")):
            self.assertIsNone(self.handler.extract_thumbnail_png(self.path, timestamp=1))

    @unittest.skipUnless(shutil.which("ffmpeg"), "FFmpeg not installed")
    def test_real_ffmpeg_produces_png_and_summary_fields(self) -> None:
        video = os.path.join(tempfile.gettempdir(), "shuttle_thumb_source.mp4")
        try:
            subprocess.run(
                [
                    "ffmpeg", "-hide_banner", "-loglevel", "error", "-y",
                    "-f", "lavfi", "-i", "testsrc=size=320x240:rate=25:duration=1",
                    "-f", "lavfi", "-i", "sine=frequency=440:sample_rate=48000:duration=1",
                    "-c:v", "libx264", "-pix_fmt", "yuv420p", "-c:a", "aac", "-shortest", video,
                ],
                check=True,
                capture_output=True,
                timeout=60,
            )
            data = self.handler.extract_thumbnail_png(video, width=128)
            self.assertIsNotNone(data)
            assert data is not None
            self.assertTrue(data.startswith(b"\x89PNG\r\n\x1a\n"))
            summary = self.handler.get_file_summary(video)
            self.assertIsNotNone(summary)
            assert summary is not None
            self.assertAlmostEqual(float(summary["fps"]), 25.0, places=1)
            self.assertEqual(summary["audio_sample_rate"], 48000)
            self.assertEqual(summary["audio_channels"], 1)
        finally:
            if os.path.exists(video):
                os.remove(video)


class TestSummaryFields(_TempInputMixin):
    def test_summary_exposes_fps_and_audio_layout(self) -> None:
        info = {
            "format": {"duration": "12.5", "bit_rate": "2500000"},
            "streams": [
                {
                    "codec_type": "video", "codec_name": "h264", "width": 1280, "height": 720,
                    "avg_frame_rate": "30000/1001",
                },
                {"codec_type": "audio", "codec_name": "aac", "sample_rate": "48000", "channels": 2},
            ],
        }
        with patch.object(self.handler, "get_media_info", return_value=info):
            summary = self.handler.get_file_summary(self.input_path)
        self.assertIsNotNone(summary)
        assert summary is not None
        self.assertAlmostEqual(float(summary["fps"]), 29.97, places=2)
        self.assertEqual(summary["audio_sample_rate"], 48000)
        self.assertEqual(summary["audio_channels"], 2)
        self.assertEqual(summary["bitrate"], 2500)
        self.assertEqual(summary["duration"], 12.5)

    def test_summary_handles_video_only_and_bad_frame_rate(self) -> None:
        info = {
            "format": {"duration": "3.0"},
            "streams": [
                {"codec_type": "video", "codec_name": "vp9", "width": 640, "height": 360, "avg_frame_rate": "0/0"},
            ],
        }
        with patch.object(self.handler, "get_media_info", return_value=info):
            summary = self.handler.get_file_summary(self.input_path)
        assert summary is not None
        self.assertIsNone(summary["fps"])
        self.assertIsNone(summary["audio_sample_rate"])
        self.assertIsNone(summary["bitrate"])


if __name__ == "__main__":
    unittest.main()
