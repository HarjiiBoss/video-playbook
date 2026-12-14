# Tools

Built in milestone 5 and completed in milestone 11. All three run from the repository's `.venv` and check that ffmpeg has the filters the recipes need before they start. `common.py` holds what they share: the ffmpeg filter check, the free-space check and the paths.

| Tool | What it does |
|------|-----------------|
| `new_video.py` | Creates `~/videos/<brand>/<slug>/` with `raw/`, `out/` and the brief, storyboard and publish log from the templates. Refuses to start when the brand has no file, the folder exists, less than 15 GB is free, or ffmpeg lacks a filter. `--dry-run` shows what it would make. |
| `make_video.py` | *Not yet written.* Renders a video from its storyboard: a draft (contact sheet and 540p preview) until the storyboard is approved, then the full render. |
| `check_video.py` | *Not yet written.* Checks a render: frame size, length, safe zones, caption contrast, loudness, file size, and that the music licence is logged. |
