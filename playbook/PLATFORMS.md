# Platforms

Frame size, length, file limits, loudness and button areas for each platform. Platforms change these often, so every figure carries the date it was checked and its source. Check a platform's figures again whenever an upload is refused or looks wrong, and update this file.

Last full check: **14 December 2026**.

The numbers the tools use are in `platforms.yaml`, next to this file. This file holds their sources, dates and reasons. The two must match: change both together.

---

## Masters

One master per ratio, 1080 px on its short side. Every platform gets the master for its ratio.

| Ratio | Size | Used for |
|-------|------|----------|
| 9:16 | 1080 × 1920 | TikTok, YouTube Shorts, X (portrait) |
| 1:1 | 1080 × 1080 | X, YouTube Shorts |
| 4:5 | 1080 × 1350 | X |
| 16:9 | 1920 × 1080 | YouTube, X (landscape) |

| Setting | Value |
|---------|-------|
| Container | MP4 |
| Video | H.264 High Profile, 8-bit, 4:2:0, progressive |
| Frame rate | The rate the footage was recorded at, never above 60 fps |
| Colour | BT.709 |
| Audio | AAC-LC, stereo |
| Loudness | −14 LUFS integrated, −1 dBTP true peak (*starting value*) |

TikTok publishes no loudness target; −14 LUFS is the figure most often given for YouTube, and it is used for every platform.

---

## Length and File Size

`check_video.py` fails a video over the platform's maximum length, and checks the file against the limit for the **upload route** named in the brief.

| Platform and route | Maximum length | Maximum file size | Checked | Source |
|--------------------|----------------|-------------------|---------|--------|
| TikTok, Android app | 10 minutes (*see note*) | 72 MB | 14 Dec 2026 | Third-party guides (1) |
| TikTok, iPhone app | 10 minutes (*see note*) | 287.6 MB | 14 Dec 2026 | Third-party guides (1) |
| YouTube Shorts | 3 minutes | — | 14 Dec 2026 | YouTube Help (2) |
| YouTube | — | — | 14 Dec 2026 | YouTube Help (3) |
| X, standard account | 20 minutes | 8 GB | Oct 2026 copy, read 14 Dec 2026 | X developer docs (4) |
| X, Premium account | 125 minutes | 16 GB | Oct 2026 copy, read 14 Dec 2026 | X developer docs (4) |

**TikTok length:** guides disagree. Some give 60 minutes for uploads; others say 60 minutes was only being tested with some users. 10 minutes is used until an upload shows otherwise.

**YouTube Shorts:** a square or vertical upload up to 3 minutes long is a Short. `check_video.py` warns when a vertical video for YouTube runs past 3 minutes, because it would stop being a Short.

**X:** a standard account plays video at 720p even when 1080p is uploaded; Premium plays 1080p. Many guides still quote 140 seconds and 512 MB, which are out of date.

---

## Bitrate

| Platform | Guidance | Source |
|----------|----------|--------|
| YouTube | 1080p SDR: 8 Mbps at 24–30 fps, 12 Mbps at 48–60 fps; stereo audio 384 kbps | YouTube Help (3) |
| X | At least 5,000 kbps video and 128 kbps audio | X developer docs (4) |
| TikTok | No published figure; the file must fit the route's size limit | — |

---

## Button Areas (9:16)

Platforms place their own buttons, captions and names over the video. Text and logos stay out of these areas as well as the 60 px margin in `DESIGN_RULES.md`.

Published figures disagree by up to 340 px, so the areas are **measured from screenshots** on the phones the videos are watched on, then scaled to a 1080 × 1920 frame. Positions read from a screenshot can be off by about 10 px, so each figure is rounded up to the next 10 px and given 20 px more.

### Measured

| Platform | Phone | Measured | Top | Bottom | Left | Right |
|----------|-------|----------|-----|--------|------|-------|
| TikTok | Tecno Camon 50 Pro | 14 Dec 2026 | 239 | 381 | 36 cut off | 171, from 824 down |
| YouTube Shorts | Tecno Pouvoir 4 Pro | 14 Dec 2026 | 0 | 114 | 46 (bottom area only) | 149, from 978 down |

**TikTok** fills this phone's screen, which is taller than 9:16, by cutting about 36 px off each side of the video. The top area holds the tabs and the "Explore topics" search bar; the bottom holds the title, caption, sound line and search strip; the right column holds the avatar, like, comment, save and share buttons.

**YouTube Shorts** shows the whole 9:16 frame on this phone. The Shorts title bar and caption line sit outside the video. The bottom area holds the channel name and Subscribe button; the right column holds like, comment, save, share and remix. The Google Lens button that appears when a Short is paused is not counted.

### Used by `check_video.py`

| Platform | Top | Bottom | Left | Right |
|----------|-----|--------|------|-------|
| TikTok | 260 | 410 | 60 | 200, from 800 px down |
| YouTube Shorts | 60 | 140 | 60 | 170, from 960 px down |

Where the measured figure is smaller than the 60 px design-rule margin, the margin is used. A 9:16 video going to both platforms takes the larger figure on each side.

Measure again when a platform redesigns its app, or for a new phone the audience uses, and add a row.

Published figures compared on 14 December 2026:

| Source | Top | Bottom | Left | Right |
|--------|-----|--------|------|-------|
| Ignite Social Media | 108 | 320 | 60 | 120 |
| aividpipeline.com | 220 | 440 | 40 | 150 |
| socialync.io | 240 | 660 | 120 | 120 |

---

## Sources

1. TikTok upload limits, from third-party guides (TikTok's own help pages were not reachable): Shopify, "TikTok video size"; Descript, "TikTok video size"; HeyOrca, "TikTok media specs 2026".
2. YouTube Help, "Understand three-minute YouTube Shorts": https://support.google.com/youtube/answer/15424877
3. YouTube Help, "YouTube recommended upload encoding settings": https://support.google.com/youtube/answer/1722171
4. X developer documentation, "Media best practices": https://docs.x.com/x-api/media/quickstart/best-practices
