# Video Playbook
## How Claude Edits a Video, the Same Way Every Time

**Author:** Taofeek Salami  
**Current Version:** 0.14.0  
**First Formalised:** December 2026  
**Last Updated:** December 2026

---

# Purpose

This playbook is the standard way a video goes from idea to published post when Claude does the editing. Any chat pointed at this repository follows the same stages, the same design rules and the same checks, so a video edited today matches one edited next month.

It covers short social videos and YouTube videos made with ffmpeg on a Mac: cutting and joining clips, resizing for each platform, text and captions, music and loudness, and export.

---

# Version History

| Version | Date | Major Changes |
|---------|------|---------------|
| 0.1.0 | December 2026 | Repository scaffold: folder structure, Mac set-up (ffmpeg-full, whisper.cpp, a Homebrew Python venv), where footage lives, the disk rule, licence terms for brand media, and how far a brand file can override the design rules. Stages, recipes, tools and templates are named but not yet written. |
| 0.1.1 | December 2026 | Set-up checked from a fresh terminal, and the check commands added with their expected results (Checking the Set-up). PyYAML pinned to 6.0.4. |
| 0.2.0 | December 2026 | Design rules for video (`DESIGN_RULES.md`): words per text card, caption limits from the Netflix English guide, type sizes, contrast worked out against a scrim's worst case, a 60 px margin plus platform areas, banned faces and font files kept in the repo, graphics motion, opening frame, one highlight per brand, tells to remove, and a check before export. |
| 0.3.0 | December 2026 | Platform figures (`PLATFORMS.md`), checked 14 December 2026 with sources: one master per ratio at 1080 px on the short side, H.264 and AAC-LC at the recorded frame rate, −14 LUFS and −1 dBTP, length and file-size limits by upload route, bitrate guidance, and 9:16 button areas to be measured from phone screenshots, with the largest published figures used until then. |
| 0.3.1 | December 2026 | 9:16 button areas measured from screenshots (TikTok on a Tecno Camon 50 Pro, YouTube Shorts on a Tecno Pouvoir 4 Pro) and the figures `check_video.py` uses, rounded up with 20 px for error, replacing the largest published figures. Design rules: anything that has to be seen stays 60 px from the side edges, because TikTok cuts about 36 px off each side on tall screens. |
| 0.4.0 | December 2026 | Video folders: briefs, storyboards and publish logs kept with the footage in `~/videos/<brand>/<slug>/`, named `YYYY-MM-DD-short-name`; times written as `MM:SS.mmm`; the approval gate (drafts get a contact sheet and a 540p preview only). Templates for `brief.md`, `storyboard.yaml` and `publish.yaml`, and `tools/new_video.py`. Covers and thumbnails added as a v1.0 recipe. |
| 0.5.0 | December 2026 | `tools/make_video.py`, first version: reads and checks the storyboard, renders each shot to a reusable piece (cut, speed, fill and crop with `focus`, one steady frame rate), joins the pieces, fades the sound and sets −14 LUFS; drafts get a 540p preview and a contact sheet until the storyboard is approved. Tested on two phone clips (one upright with a rotation tag, one sideways sped up 8×). |
| 0.6.0 | December 2026 | `tools/check_video.py`: frame size, length (against the storyboard and the platform), file size by upload route and loudness, with a PASS/WARN/FAIL report saved beside each file; drafts get the length and loudness checks only. Platform numbers the tools use moved to `playbook/platforms.yaml`, which `make_video.py` and `check_video.py` both read. `make_video.py` aims peaks at −1.5 dBTP, after a render measured −0.9 on the Mac. |
| 0.7.0 | December 2026 | First brand file, `brands/midesyarncreation.md`: colours from her card's design file with contrast ratios (solid purple panels), Oswald Bold and Atkinson Hyperlegible with their font files and licences in `brands/fonts/`, prices in Oswald (Atkinson has no ₦), a yellow yarn-strand highlight, her logo redrawn as SVG in `brands/assets/`, a footage naming rule, tone, and a Whisper word list with US and UK stitch names. |
| 0.7.1 | December 2026 | Fixes from the v0.7.0 audit. X limits by upload route: 140 seconds and 512 MB from the web and apps without Premium; the 20-minute and 8 GB figures apply only to API uploads; `check_video.py` reads lengths by route. Outputs are set only in `storyboard.yaml`; the brief points to it. `make_video.py` re-renders pieces made by an older version of itself, and labels contact-sheet stills with their shot id. Design rules mark the frame-sampling and button-area checks as coming in milestone 11. LICENSE excludes brand assets and example stills; the README names the fonts' licence. C2PA metadata removed from the logo SVGs. Brand file: monogram `#000000`; her agreement to her area being named. |
| 0.7.2 | December 2026 | Test video 1 defined as a timelapse built from her original clips (making, finished, packing), since no single timelapse recording exists; the recipes table follows it, and speed-ups of 100× or more wait for a long recording. Brand file: her agreement, as parent, to clips of her child. |
| 0.7.3 | December 2026 | Brand file: orders by WhatsApp DM to the number on her card, which she has agreed to show in videos and in this file. |
| 0.8.0 | December 2026 | Text cards (text recipe, first version): `tools/text_cards.py` draws each shot's card with Pillow and `make_video.py` lays it over the shot with a fade; layout from the design rules and the platform's button areas; checks on words per card, time on screen and fit. Brand values the tools read go in `brands/<brand>.yaml`; logo PNGs rendered from the SVGs. Pillow added to `requirements.txt`. |
| 0.9.0 | December 2026 | Craft layer: `playbook/EDITING_CRAFT.md` (editing in passes; cut types including J- and L-cuts; transitions; rhythm; speed ramps, punch-ins, stabilisation; colour match then brand look; voice clean-up, room tone, ducking, sound effects; word-by-word captions; review passes), each rule tied to a storyboard field. Review passes added to the workflow and as a checklist in the brief. The storyboard template lists the new fields. Nine recipes added for v1.0 (20 in all). Styles are measured as a fingerprint of a reference video. Design rule 10 says plainly that only punch-ins and whooshes on every cut are banned. |
| 0.10.0 | December 2026 | Milestone 7b, part 1: transitions (crossfade, dip to brand colour), text positions upper and centre, text slide-up, logo top left by default. The video's length now counts crossfade overlaps, in `make_video.py` and `check_video.py` alike. `check_video.py` reports a silent video as a WARN, not a failed loudness check. |
| 0.11.0 | December 2026 | Milestone 7b, part 2: colour match on neutral areas with capped corrections (`tools/colour.py`), the brand look from the brand's YAML file, and stabilisation (vidstab) with the crop held to 10%. Her brand look: contrast and saturation ×1.05, no tint. |
| 0.12.0 | December 2026 | Milestone 7b, part 3: music mixed in from a file in the video folder (`audio.music`); cuts moved onto the music's beats (`on_beat`, beats found by aubio, moves of up to 0.25 s); stepped speed ramps (`speed_ramp`, 5 steps). A full render with music needs the track's licence logged in `publish.yaml`. Music for posts that sell comes from Pixabay Music (decision MU1). aubio added to the set-up. |
| 0.13.0 | December 2026 | Milestone 7b, part 4: punch-ins (`punch_in`, an instant jump to 1.10–1.25× and back, with the limits checked); the cover exported as a PNG with its card (`cover`); an upload file made by two-pass x264 when a master is over its route's file limit, aimed at 95% of the limit. `check_video.py` checks the upload file when there is one. |
| **0.14.0** | December 2026 | Music route chosen per video (decision MU4): `music: in-app` exports the video without music, for a trending sound from TikTok's Commercial Sounds added in the app and logged in `publish.yaml`; `on_beat` is refused with it, as the beats are not known. Voice-over planned as milestone 7c (decision VO1). |

---

# Workflow

Every video goes through six stages, in order.

```text
Brief → Storyboard (approval gate) → Edit → Check → Export → Publish log
```

| Stage | What happens |
|-------|--------------|
| 1. Brief | What the video is for, which brand, and the footage available. |
| 2. Storyboard | The outputs (platform, upload route such as TikTok from the Android app, and ratio) and a shot-by-shot plan in `storyboard.yaml`. Nothing is rendered in full until the storyboard is approved (see The Approval Gate). |
| 3. Edit | In passes: assembly, rough cut, fine cut, sound, colour, graphics, export (`EDITING_CRAFT.md`). Each draft is watched muted, for its first 3 seconds and at full speed before it goes for approval; `make_video.py` renders the full video only from the approved storyboard. |
| 4. Check | `check_video.py` checks the render against the platform and the design rules. |
| 5. Export | The final file for each platform. |
| 6. Publish log | Where and when the video was posted, and the licence for any music used, in `publish.yaml`. |

Each stage is written out in full as the tools are built.

## Starting a Video

From `~/video-playbook`, with the `.venv` active:

```bash
python tools/new_video.py --brand <brand> --name "<short name>" --date <posting day> --dry-run
python tools/new_video.py --brand <brand> --name "<short name>" --date <posting day>
```

The brand must have a file in `brands/`. The tool refuses to start when less than 15 GB is free (Disk Rule) or when ffmpeg lacks a filter the recipes need.

## Video Folders

Each video has one folder, `~/videos/<brand>/<slug>/`. The slug is the planned posting day and a short name, `YYYY-MM-DD-short-name` (for example `2026-12-20-blanket-timelapse`), so folders sort in posting order.

| Item | Holds |
|------|-------|
| `brief.md` | A block of fields (brand, slug, posting date, deadline), then what the video is for, in words |
| `storyboard.yaml` | The outputs (platform, upload route, ratio), the shot-by-shot plan and the approval status. The outputs are set here only, so there is one place to change them. |
| `publish.yaml` | Post links and dates, and the music's log: file, title, artist, source page, licence, download date and proof |
| `music/` | The music track and a saved copy of its licence page, made when a track is chosen |
| `raw/` | The footage, as it came off the phone |
| `out/` | Drafts, renders, covers and upload files |

Times in a storyboard are written `MM:SS.mmm` (for example `"39:55.000"`), as QuickTime shows them when scrubbing a clip; `HH:MM:SS.mmm` for clips over an hour.

## Making a Video

```bash
python tools/make_video.py ~/videos/<brand>/<slug>            # draft, or full render once approved
python tools/make_video.py ~/videos/<brand>/<slug> --draft    # draft even when approved
```

`make_video.py` reads `storyboard.yaml` and stops on anything that would make a wrong render: a missing clip, a shot past the end of its clip, an unquoted time, an unknown ratio, music shorter than the video. A full render with music also stops until the music is logged in `publish.yaml`.

| How it renders | Why |
|----------------|-----|
| Each shot is rendered to its own file in `out/work/`, then the pieces are joined without re-encoding the picture. A piece is reused until its shot, its clip, the output settings or `make_video.py` itself change. | One wrong shot can be opened on its own, and a change re-renders only that shot. |
| Footage fills the frame and the excess is cropped, centred. A shot's `focus` (0 = left or top edge, 1 = right or bottom) moves the crop. | No bars; the crop is written in the storyboard and approved with it. |
| Punch-ins: `punch_in: {at, scale, hold}` jumps to a closer framing (1.10–1.25×) at `at` and back after `hold` seconds, like a cut to a closer shot. The zoom keeps the shot's `focus` point where it is in the frame. `make_video.py` stops one that is outside 1.10–1.25×, held under 1 s, past the end of its shot, in two shots in a row, or within 15 s of the last. | Decision PI1; `EDITING_CRAFT.md` section 5. |
| Cover: `cover: {clip, at, text}` is exported as a PNG at the output's size, `<slug>-<platform>-<ratio>-cover.png` (with the draft: `-DRAFT-cover.png`). It uses the crop and colour of the shot that shows that moment, or its own `focus` and a colour match if no shot does. The text is one card, centred unless `position` says otherwise. | Decision CV1; design rule 8. |
| A shot with a speed other than 1 loses its own sound. | Sound at high speed is noise; music covers it. |
| Every clip is set to one steady frame rate: the highest average rate among the clips, rounded to 24, 25, 30, 48, 50 or 60. | Phone footage often has an odd, varying rate (27.9 fps, say); pieces must share one rate to join. |
| Final: x264, CRF 18, preset `slow`, 1080 px short side. Draft: 540 px, CRF 28, preset `veryfast`. | CRF is x264's quality setting (lower is better and bigger). `slow` packs more quality into each MB. |
| Text cards are drawn by `tools/text_cards.py` (Pillow) as a see-through image of the frame and laid over the shot, fading in and out over 250 ms. One solid panel in the brand's panel colour per card, sized to its text, at the 60 px left margin, its bottom just above the platform's bottom button area and its width short of the right-hand buttons; first line in the brand's headline face at 72 px, further lines in its body face at 52 px; an optional highlight strand under one word, and an optional logo panel above. A shot's text items share one card. `make_video.py` stops a card with more than 12 words, too short to read, or running past its shot. | Same drawing as the approved mockup; every value comes from DESIGN_RULES.md, PLATFORMS.md and the brand's YAML file. |
| Colour: with `match_to`, each shot's neutral areas (near-white and grey) are measured against the reference clip and corrected, capped at ±25 brightness and ±6 white-balance points; the measurements are kept in `out/work/colour.json`. With `look: brand`, the brand's light grade follows. `stabilise: true` steadies a shot on its original frames, before any speed change, with the crop held to 10%. | `EDITING_CRAFT.md` sections 5 and 6; decisions C1, C2, S1. |
| Transitions: a hard cut by default; `transition_in: crossfade` overlaps two shots for 0.4 s (the video is shorter by that much); `transition_in: dip` fades out to the brand's panel colour and back in over 0.5 s, at most once a video. Without crossfades the pieces join without re-encoding; with them, the join is encoded once. | `EDITING_CRAFT.md` section 3. |
| Text cards sit `lower` (default), `upper` or `centre`; `motion: slide-up` makes a card rise 54 px while it fades in. The logo sits top left by default (`logo_position`: `top-left`, `top-right` or `above-card`). `make_video.py` stops a card or logo that would overlap, sit in a button area or run under the right-hand buttons. | Decisions L2 and R7; design rules 5 and 7. |
| Music, one of two routes chosen per video (decision MU4). `music: in-app`: the video is exported without music and she adds a trending sound from TikTok's Commercial Sounds in the app, then logs its name in `publish.yaml`; `on_beat` cannot be used, as the beats are not known. A music file: `audio.music.file` is mixed in from `music.start` for the video's length. With the original sound muted, the music is the whole sound; with it kept, the music is lowered 12 dB from its own level (`level_db`) until ducking arrives in milestone 10. | Decision MU1: a file we hold is a file we can measure, cut to and log. |
| Cuts on beats: a shot marked `on_beat: true` starts on the nearest beat within 0.25 s; the shot before it ends earlier or later in its clip to make room. For a crossfade, the middle of the mix lands on the beat. Beats are found by aubio and kept in `out/work/beats.json`. `make_video.py` prints each move, and each cut it left alone. | Decision MU2: the approved timing moves by a quarter-second at most. |
| Speed ramps: `speed_ramp: {in: 0.8, out: 0.8}` eases into and out of a shot's speed over that many seconds of video, in 5 even steps of speed (for 5×: 1.31, 1.71, 2.24, 2.92, 3.82×). The eased parts play slower, so a ramp makes the shot longer. | Decision MU3: each step is a plain speed, so the ramp can be checked frame by frame. |
| Sound is faded as the storyboard says, then set to −14 LUFS with peaks aimed at −1.5 dBTP, in two passes (measure, then set). | PLATFORMS.md, Masters. Two passes hit the target without pumping. Encoding the sound to AAC afterwards can push peaks up by about 0.1 dB, so the aim is half a decibel under the −1 dBTP limit. |

Final renders are masters, not upload files: phone footage at CRF 18 can run to about 25 Mbps, far over a 72 MB limit for a minute of video. When a master is over its route's file limit, `make_video.py` also makes `<master>-upload.mp4`: two-pass x264 at the bitrate that fills 95% of the limit, the sound copied unchanged (decision CP1). Pass 1 measures how hard each part of the video is to encode; pass 2 spends the bits where they are needed. Below 3,000 kbps of picture (*starting value*) it warns that detail will look blocky. A master under its limit is uploaded as it is.

## Checking a Video

```bash
python tools/check_video.py ~/videos/<brand>/<slug>            # final renders
python tools/check_video.py ~/videos/<brand>/<slug> --draft    # drafts
```

For each output in the storyboard, `check_video.py` checks its file in `out/` (the upload file, if `make_video.py` made one) and prints one line per check, PASS, WARN or FAIL, with the measured value and the limit. The same report is saved as `<file>-check.txt` beside the file. It exits with code 1 if anything failed.

| Check | Final | Draft | Passes when |
|-------|-------|-------|-------------|
| Frame size | Yes | No | The master size for the ratio |
| Length | Yes | Yes | Within 0.1 s of the storyboard, and within the platform's maximum |
| YouTube Short | Yes | Yes | A WARN when a square or vertical video for YouTube is 3 minutes or less, because YouTube will treat it as a Short |
| File size | Yes | No | Within the limit for the output's upload route |
| Loudness | Yes | Yes | −14 ± 1 LUFS, and true peak no higher than −1.0 dBTP, measured on the finished file |

All the limits come from `playbook/platforms.yaml`. Button areas, caption contrast and the music licence are added in milestone 11; until then, `make_video.py` refuses a full render whose music is not logged in `publish.yaml`.

## The Approval Gate

While `approval.status` is `draft`, `make_video.py` makes only a contact sheet (one still per shot, labelled with its shot id) and a 540p preview with `DRAFT` in its file name. It renders in full only when `approval.status` is `approved` and `approval.approved_on` holds the date.


---

# Set-up

Everything runs on the Mac. Claude can also run renders and checks in its own workspace when files are sent to it, but the Mac is the reference.

## Tools

| Tool | Checked | How it is installed | Why this one |
|------|---------|---------------------|--------------|
| ffmpeg-full | 9.1, 14 Dec 2026 | `brew install ffmpeg-full`, then put it on the path (step 1 below) | The standard Homebrew `ffmpeg` has no `drawtext`, `subtitles` or `ass` filters, so it cannot put text on screen or burn in captions. |
| whisper.cpp (`whisper-cli`) | 14 Dec 2026 | Comes with ffmpeg-full | Speech-to-text that runs on the Mac's graphics chip and fits in 8 GB of RAM. Speech models cannot run in Claude's workspace. |
| Whisper model `large-v3-turbo-q5_0` | 14 Dec 2026 | Downloaded to `~/models/whisper/` (step 2 below) | The most accurate model that is practical on an 8 GB Mac; about 550 MB. |
| aubio | 0.4.9, 14 Dec 2026 | `brew install aubio` | Finds the beats in a music track, so cuts can land on them (decision B1). |
| Python | 3.13.18, Homebrew | `brew install python@3.13` | The repository's `.venv` is built from Homebrew's Python, not Anaconda's, so a conda update cannot break it. |

## First-time set-up

1. Put ffmpeg-full on the path. It is keg-only (Homebrew does not link it, because it is an alternate version of `ffmpeg`):
   ```bash
   echo 'export PATH="/opt/homebrew/opt/ffmpeg-full/bin:$PATH"' >> ~/.zshrc
   source ~/.zshrc
   ```
2. Download the Whisper model:
   ```bash
   mkdir -p ~/models/whisper
   curl -L -o ~/models/whisper/ggml-large-v3-turbo-q5_0.bin https://huggingface.co/ggerganov/whisper.cpp/resolve/main/ggml-large-v3-turbo-q5_0.bin
   ```
3. Create the virtual environment from the repository folder:
   ```bash
   cd ~/video-playbook
   /opt/homebrew/bin/python3.13 -m venv .venv
   source .venv/bin/activate
   pip install -r requirements.txt
   ```
4. Check that the filters the recipes need are present:
   ```bash
   ffmpeg -hide_banner -filters | grep -wE "drawtext|subtitles|ass|loudnorm|ebur128|silencedetect|xfade|whisper"
   ```
   All eight should be listed. The tools run this check themselves before rendering.
5. Install aubio, which finds the beats in music:
   ```bash
   brew install aubio
   ```

## Checking the Set-up

Run this after the first-time set-up, and again after any Homebrew or macOS update. Quit Terminal (Cmd+Q) and open it again first, so the shell starts from `~/.zshrc` alone.

```bash
which ffmpeg
ffmpeg -version | head -1
ffmpeg -hide_banner -filters | grep -wE "drawtext|subtitles|ass|loudnorm|ebur128|silencedetect|xfade|whisper"
which whisper-cli
aubio --version
ls -lh ~/models/whisper
cd ~/video-playbook
source .venv/bin/activate
which python
python --version
python -c "import yaml; print(yaml.__version__)"
df -h ~ | tail -1
```

| Check | Expected | Result on 14 Dec 2026 |
|-------|----------|-----------------------|
| `which ffmpeg` | `/opt/homebrew/opt/ffmpeg-full/bin/ffmpeg` | Pass |
| ffmpeg version | 9.1 or later | 9.1 |
| Filters | All eight listed | Pass |
| `which whisper-cli` | `/opt/homebrew/bin/whisper-cli` | Pass |
| aubio | 0.4.9 or later | 0.4.9 |
| Whisper model | `ggml-large-v3-turbo-q5_0.bin` in `~/models/whisper/` | 547 MB |
| `which python` (venv active) | `~/video-playbook/.venv/bin/python`, even with conda's `(base)` active | Pass |
| Python | 3.13 | 3.13.18 |
| PyYAML | 6.0.4 | 6.0.4 |
| Free space | 15 GB or more (Disk Rule) | 50 GB |

## Whisper test (14 December 2026)

A 12-second voice memo, transcribed with `large-v3-turbo-q5_0` and `-l en`:

| Said | Transcribed |
|------|-------------|
| Taofeek | Taufik |
| takings | taken |
| naira | Nair |

Place names (Ilorin) and the figure (240,000) came out right. A transcript is therefore corrected before captions are made from it. Whether a list of names and terms passed to Whisper (`--prompt`) reduces these errors is tested with the captions recipe.

---

# Where Files Live

| Location | Holds |
|----------|-------|
| `~/video-playbook` | Rules, recipes, tools, templates, and finished examples (`examples/`) |
| `~/videos/<brand>/<slug>/` | One video: its brief, storyboard and publish log, footage and renders (see Video Folders) |
| `~/models/whisper/` | Whisper models |

Briefs, storyboards and publish logs stay private with the footage until the video is published. A finished video's storyboard and a few stills are copied into `examples/` only with its owner's agreement. Footage, audio and renders never go into the repository; the `.gitignore` blocks video and audio files as a safety net.

## Disk Rule

The Mac has a 256 GB drive. `new_video.py` refuses to start a new video when less than 15 GB is free. Once a video is published and logged, its intermediate files are deleted and its raw footage is moved off the Mac (external drive or cloud). Its brief, storyboard and publish log stay.

---

# Brands and the Design Rules

Each brand has a file in `brands/`. The design rules are in `DESIGN_RULES.md`.

A brand file may override the house colour rule (for example, warm colours for a yarn brand). It never overrides the contrast rule: every piece of text meets its contrast ratio, worked out with numbers.

---

# Licences

The code and text are under the MIT License. Brand assets and example media are not: they belong to their owners. A still taken from someone's footage goes into `examples/` only with their agreement.

---

# Recipes

`recipes/README.md` lists every recipe and its status. A recipe is written down only after it has worked on a real video.
