# Templates

`new_video.py` copies these into each new video folder, filling in `{{brand}}`, `{{slug}}` and `{{date}}`.

| Template | Becomes | Holds |
|----------|---------|-------|
| `brief.md` | `brief.md` | A block of fields (brand, slug, posting date, deadline), then what the video is for, in words; outputs are set in the storyboard |
| `storyboard.yaml` | `storyboard.yaml` | The outputs (platform, upload route, ratio), the shot-by-shot plan and the approval status |
| `publish.yaml` | `publish.yaml` | Post links and dates, and the music's title, source and licence |
