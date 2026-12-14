"""Shared helpers for the Video Playbook tools.

Kept in one place so every tool checks ffmpeg, disk space and paths the same way.
"""

import shutil
import subprocess
import sys
from pathlib import Path

# The repository root is the folder above tools/.
REPO = Path(__file__).resolve().parent.parent

# Where each video's folder is made: ~/videos/<brand>/<slug>/ (playbook, Where Files Live).
VIDEOS_ROOT = Path.home() / "videos"

# Disk Rule: no new video when less free space than this is left.
MIN_FREE_GB = 15

# Filters the recipes need (playbook, Set-up). The standard Homebrew ffmpeg lacks
# drawtext, subtitles and ass, which is why the playbook uses ffmpeg-full.
REQUIRED_FILTERS = [
    "drawtext", "subtitles", "ass", "loudnorm",
    "ebur128", "silencedetect", "xfade", "whisper",
]


def fail(message: str) -> None:
    """Print a message and stop with exit code 1, so a shell can tell it failed."""
    print(f"Stopped: {message}", file=sys.stderr)
    sys.exit(1)


def check_ffmpeg(filters=REQUIRED_FILTERS) -> None:
    """Stop unless ffmpeg is on the path and has every filter in `filters`."""
    if shutil.which("ffmpeg") is None:
        fail("ffmpeg was not found. See Set-up in playbook/VIDEO_PLAYBOOK.md.")
    out = subprocess.run(
        ["ffmpeg", "-hide_banner", "-filters"],
        capture_output=True, text=True, check=True,
    ).stdout
    # Each filter line looks like " T. drawtext   V->V   Draw text...":
    # flags first, then the filter name, so the name is the second word.
    present = {line.split()[1] for line in out.splitlines() if len(line.split()) > 2}
    missing = [f for f in filters if f not in present]
    if missing:
        fail(
            "ffmpeg is missing these filters: " + ", ".join(missing)
            + ". Is ffmpeg-full on the path? See Set-up in playbook/VIDEO_PLAYBOOK.md."
        )


def free_gb(path: Path) -> float:
    """Free space, in GB, on the disk that holds `path` (or its nearest existing parent)."""
    while not path.exists():
        path = path.parent
    return shutil.disk_usage(path).free / 1e9


def load_platforms() -> dict:
    """The numbers in playbook/platforms.yaml (PLATFORMS.md holds their sources)."""
    import yaml  # imported here so new_video.py, which does not need it, still runs without it
    return yaml.safe_load((REPO / "playbook" / "platforms.yaml").read_text())
