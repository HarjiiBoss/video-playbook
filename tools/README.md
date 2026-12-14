# Tools

Built in milestone 5 and completed in milestone 11. All three run from the repository's `.venv` and check that ffmpeg has the filters the recipes need before they start. `common.py` holds what they share: the ffmpeg filter check, the free-space check, the paths, and reading `playbook/platforms.yaml`. `text_cards.py` draws text cards and `colour.py` measures and matches colour, both for `make_video.py`.

| Tool | What it does |
|------|-----------------|
| `new_video.py` | Creates `~/videos/<brand>/<slug>/` with `raw/`, `out/` and the brief, storyboard and publish log from the templates. Refuses to start when the brand has no file, the folder exists, less than 15 GB is free, or ffmpeg lacks a filter. `--dry-run` shows what it would make. |
| `make_video.py` | Renders a video from its storyboard: a draft (540p preview and contact sheet) until the storyboard is approved, then one full render per output. This version cuts, joins, sets speed, fills and crops to the ratio, draws text cards and the logo, fades the sound and sets loudness; captions, music and covers come with their recipes. |
| `check_video.py` | Checks each output's render against the storyboard and `playbook/platforms.yaml`: frame size, length, file size by upload route and loudness, with a PASS/WARN/FAIL report saved beside the file; drafts get the length and loudness checks only. Button areas, caption contrast and the music licence come in milestone 11. |
