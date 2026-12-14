# Tools

Built in milestone 5 and completed in milestone 11. All three run from the repository's `.venv` and check that ffmpeg has the filters the recipes need before they start. `common.py` holds what they share: the ffmpeg filter check, the free-space check and the paths.

| Tool | What it does |
|------|-----------------|
| `new_video.py` | Creates `~/videos/<brand>/<slug>/` with `raw/`, `out/` and the brief, storyboard and publish log from the templates. Refuses to start when the brand has no file, the folder exists, less than 15 GB is free, or ffmpeg lacks a filter. `--dry-run` shows what it would make. |
| `make_video.py` | Renders a video from its storyboard: a draft (540p preview and contact sheet) until the storyboard is approved, then one full render per output. This version cuts, joins, sets speed, fills and crops to the ratio, fades the sound and sets loudness; text, captions, music and covers come with their recipes. |
| `check_video.py` | *Not yet written.* Checks a render: frame size, length, safe zones, caption contrast, loudness, file size, and that the music licence is logged. |
