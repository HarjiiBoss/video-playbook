"""Create a new video's folder from the templates.

Usage, from ~/video-playbook with the .venv active:

    python tools/new_video.py --brand midesyarncreation --name "blanket timelapse" --date 2026-12-20 --dry-run
    python tools/new_video.py --brand midesyarncreation --name "blanket timelapse" --date 2026-12-20

It makes ~/videos/<brand>/<YYYY-MM-DD-short-name>/ holding:
    brief.md, storyboard.yaml, publish.yaml   (from templates/)
    raw/                                      (footage goes here)
    out/                                      (drafts and renders go here)
"""

import argparse
import datetime
import re
import sys
from pathlib import Path

from common import MIN_FREE_GB, REPO, VIDEOS_ROOT, check_ffmpeg, fail, free_gb

TEMPLATES = ["brief.md", "storyboard.yaml", "publish.yaml"]
SUBFOLDERS = ["raw", "out"]


def make_slug(date: str, name: str) -> str:
    """Build the folder name YYYY-MM-DD-short-name (playbook, Video Folders)."""
    try:
        datetime.date.fromisoformat(date)
    except ValueError:
        fail(f"--date must be YYYY-MM-DD, got {date!r}.")
    # Lower case, and every run of characters that are not letters or digits becomes
    # one hyphen, so "Blanket Timelapse!" becomes "blanket-timelapse".
    short = re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")
    if not short:
        fail("--name needs at least one letter or digit.")
    return f"{date}-{short}"


def main() -> None:
    parser = argparse.ArgumentParser(description="Create a new video folder.")
    parser.add_argument("--brand", required=True, help="Brand file name in brands/, without .md")
    parser.add_argument("--name", required=True, help="Short name, for example 'blanket timelapse'")
    parser.add_argument("--date", required=True, help="Planned posting day, YYYY-MM-DD")
    parser.add_argument("--root", type=Path, default=VIDEOS_ROOT,
                        help="Folder that holds the brand folders (default ~/videos)")
    parser.add_argument("--dry-run", action="store_true", help="Show what would be made, make nothing")
    args = parser.parse_args()

    # 1. The brand must have a file, so every video belongs to a known brand.
    if not (REPO / "brands" / f"{args.brand}.md").exists():
        fail(f"no brand file brands/{args.brand}.md. Brands: see brands/README.md.")

    slug = make_slug(args.date, args.name)
    folder = args.root / args.brand / slug

    # 2. Never overwrite an existing video.
    if folder.exists():
        fail(f"{folder} already exists.")

    # 3. Disk Rule.
    gb = free_gb(args.root)
    if gb < MIN_FREE_GB:
        fail(f"only {gb:.1f} GB free; the Disk Rule needs {MIN_FREE_GB} GB. "
             "Move published footage off the Mac first.")

    # 4. Catch a broken ffmpeg now, before any footage is gathered for this video.
    check_ffmpeg()

    print(f"Video folder: {folder}")
    print(f"Free space:   {gb:.1f} GB")
    for sub in SUBFOLDERS:
        print(f"  {sub}/")
    for name in TEMPLATES:
        print(f"  {name}")

    if args.dry_run:
        print("Dry run: nothing made.")
        return

    for sub in SUBFOLDERS:
        (folder / sub).mkdir(parents=True)
    for name in TEMPLATES:
        text = (REPO / "templates" / name).read_text()
        text = (text.replace("{{brand}}", args.brand)
                    .replace("{{slug}}", slug)
                    .replace("{{date}}", args.date))
        (folder / name).write_text(text)

    print("Made. Next: copy the footage into raw/, then fill in brief.md.")


if __name__ == "__main__":
    main()
