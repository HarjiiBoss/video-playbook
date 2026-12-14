# Tools

Written in milestone 5 and completed in milestone 11. All three run from the repository's `.venv` and check that ffmpeg has the filters they need before they start.

| Tool | What it will do |
|------|-----------------|
| `new_video.py` | Creates a video's folder in `~/videos/<brand>/<video-slug>/` and its brief and storyboard from the templates. Refuses to start when less than 15 GB is free. |
| `make_video.py` | Renders a video from its storyboard file. |
| `check_video.py` | Checks a render: frame size, length, safe zones, caption contrast, loudness, file size, and that the music licence is logged. |
