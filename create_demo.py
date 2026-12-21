"""Regenerate the README demo GIF and the repository screenshot.

The script boots the real PyQt5 window offscreen, loads a short synthetic clip
so the info panel and thumbnail are populated, and captures both assets:

- ``screenshot.png`` (root): simple mode with the default YouTube preset.
- ``docs/demo.gif``: simple mode -> preset change -> expert mode -> language
  switch -> back to simple mode.

Run it from a source checkout with FFmpeg available on PATH:

    python create_demo.py
"""

import os
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent
os.chdir(ROOT)
sys.path.insert(0, str(ROOT))

from PyQt5.QtCore import QSettings
from PyQt5.QtTest import QTest
from PyQt5.QtWidgets import QApplication

SETTINGS_TEMP = tempfile.TemporaryDirectory(prefix="shuttle-demo-settings-")
QSettings.setDefaultFormat(QSettings.IniFormat)
QSettings.setPath(QSettings.IniFormat, QSettings.UserScope, SETTINGS_TEMP.name)
QSettings.setPath(QSettings.IniFormat, QSettings.SystemScope, SETTINGS_TEMP.name)

app = QApplication(sys.argv)

from src.app import MainWindow
from src.i18n import set_language


def create_sample_video(path: Path) -> None:
    """Encode a short, colourful 720p clip with audio for the info panel."""
    subprocess.run(
        [
            "ffmpeg", "-y", "-loglevel", "error",
            "-f", "lavfi", "-i", "testsrc2=size=1280x720:rate=30",
            "-f", "lavfi", "-i", "sine=frequency=330:sample_rate=48000",
            "-t", "42",
            "-c:v", "libx264", "-preset", "ultrafast", "-crf", "30", "-pix_fmt", "yuv420p",
            "-c:a", "aac", "-b:a", "128k", "-shortest",
            str(path),
        ],
        check=True,
    )


def capture(window: MainWindow, path: Path, frames: list[Path]) -> None:
    app.processEvents()
    QTest.qWait(120)
    app.processEvents()
    pixmap = window.grab()
    if not pixmap.save(str(path)):
        raise RuntimeError(f"Could not save {path}")
    frames.append(path)
    print(f"  Captured: {path}")


def select_preset(window: MainWindow, preset_id: str) -> None:
    index = window.preset_combo.findData(preset_id)
    if index >= 0:
        window.preset_combo.setCurrentIndex(index)
        window._on_preset_change(index)


def switch_language(window: MainWindow, language: str) -> None:
    index = window.lang_combo.findData(language)
    if index >= 0:
        window.lang_combo.setCurrentIndex(index)
        window._on_language_change(index)


def main() -> None:
    with tempfile.TemporaryDirectory(prefix="shuttle-demo-media-") as media_dir:
        sample = Path(media_dir) / "demo_clip.mp4"
        print("Encoding synthetic demo clip...")
        create_sample_video(sample)

        window = MainWindow()
        window.resize(1120, 820)
        window.show()
        window._check_ffmpeg()
        set_language("es")
        window.retranslate_ui()

        window.load_file(str(sample))
        select_preset(window, "youtube_1080p")
        QTest.qWait(150)
        app.processEvents()

        frames: list[Path] = []
        docs_dir = ROOT / "docs"
        docs_dir.mkdir(exist_ok=True)

        print("[1/5] Simple mode, Spanish, YouTube 1080p...")
        capture(window, ROOT / "screenshot.png", frames)

        # The expert view needs more vertical room to show the video group.
        window.resize(1120, 980)
        QTest.qWait(80)
        app.processEvents()
        capture(window, docs_dir / "frame_00.png", frames)

        print("[2/5] Switching to TikTok preset...")
        select_preset(window, "tiktok")
        capture(window, docs_dir / "frame_01.png", frames)

        print("[3/5] Expert mode, Spanish...")
        window.expert_btn.setChecked(True)
        window._toggle_mode()
        capture(window, docs_dir / "frame_02.png", frames)

        print("[4/5] Switching to English...")
        switch_language(window, "en")
        capture(window, docs_dir / "frame_03.png", frames)

        print("[5/5] Back to simple mode, Web 720p preset...")
        window.expert_btn.setChecked(False)
        window._toggle_mode()
        select_preset(window, "web_720p")
        capture(window, docs_dir / "frame_04.png", frames)

        print("Encoding docs/demo.gif with FFmpeg...")
        subprocess.run(
            [
                "ffmpeg", "-y", "-loglevel", "error", "-framerate", "1",
                "-i", str(docs_dir / "frame_%02d.png"),
                "-filter_complex",
                "scale=800:-1:flags=lanczos,split[s0][s1];"
                "[s0]palettegen=max_colors=128[p];[s1][p]paletteuse=dither=bayer",
                "-loop", "0",
                str(docs_dir / "demo.gif"),
            ],
            check=True,
        )
        for frame in frames[1:]:
            frame.unlink(missing_ok=True)
        window.close()
        app.quit()
        print("Done: screenshot.png and docs/demo.gif updated.")


if __name__ == "__main__":
    try:
        main()
    finally:
        SETTINGS_TEMP.cleanup()
