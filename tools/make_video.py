"""Render a video from its storyboard.

Usage, from ~/video-playbook with the .venv active:

    python tools/make_video.py ~/videos/<brand>/<slug>
    python tools/make_video.py ~/videos/<brand>/<slug> --draft

While the storyboard's approval.status is draft (or with --draft), it makes only a
preview: a contact sheet and a 540p video with DRAFT in its name (The Approval Gate).
Once approved, it makes the full render, one file per output, in out/.

How it works (playbook, decision R1): each shot is rendered to its own short file in
out/work/, then the pieces are joined without re-encoding the picture. A piece is only
re-rendered when its shot, its clip or the output settings change.

It cuts, joins, sets speed (with optional ramps), fits footage to the ratio, draws text
cards, matches colour, steadies shaky shots, adds transitions, mixes in licensed music,
moves cuts onto its beats, adds punch-ins, fades the sound and sets loudness. It also
exports the cover and, where a master is over its upload limit, a smaller upload file.
Captions come with their recipe.
"""

import argparse
import datetime
import hashlib
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

import yaml
from PIL import Image

from common import REPO, check_ffmpeg, fail, load_platforms
import colour
import text_cards

# Platform numbers come from playbook/platforms.yaml (decision C2).
PLATFORMS = load_platforms()

# Output sizes for each ratio (PLATFORMS.md, Masters): 1080 px on the short side.
SIZES = {ratio: tuple(wh) for ratio, wh in PLATFORMS["masters"]["sizes"].items()}

# Frame rates a video can be set to. Phone footage often has an odd or varying rate
# (27.9 fps, say); every piece must share one steady rate to be joined, so the clips'
# rate is rounded to the nearest of these, never above the masters' maximum.
STANDARD_FPS = [r for r in (24, 25, 30, 48, 50, 60) if r <= PLATFORMS["masters"]["max_fps"]]

# Encoder settings (decision R4). CRF is x264's quality setting: lower is better and bigger.
FINAL = {"short_side": 1080, "crf": 18, "preset": "slow"}
DRAFT = {"short_side": 540, "crf": 28, "preset": "veryfast"}

# Loudness (PLATFORMS.md, Masters). The true-peak aim is lower than the -1 dBTP limit,
# because encoding the sound to AAC afterwards can push peaks up by about 0.1 dB
# (decision C1). LRA (loudness range) 11 is loudnorm's usual setting.
_L = PLATFORMS["loudness"]
LOUDNESS = f"I={_L['integrated_lufs']}:TP={_L['render_true_peak_dbtp']}:LRA=11"

# A fingerprint of this file and the text-card drawer. It goes into every piece's name,
# so pieces made by an older version of either are rendered again rather than reused.
TOOL_HASH = hashlib.sha1(Path(__file__).read_bytes()
                         + Path(text_cards.__file__).read_bytes()).hexdigest()[:8]

# Text cards fade in and out over this many seconds (DESIGN_RULES.md section 7: 150-400 ms).
CARD_FADE = 0.25
# A card with motion: slide-up also rises this far while it fades in (rule 7: 54 px or less).
SLIDE_PX = 54

# Stabilisation (EDITING_CRAFT.md section 5, decision S1): the correction may move the
# picture at most 5% of its height each way, and a fixed 10% zoom hides the edges, so the
# crop can never pass the 10% cap.
STAB_SHAKINESS = 5
STAB_SMOOTHING = 15      # frames either side: about half a second at 30 fps
STAB_ZOOM_PCT = 10

# Transitions (EDITING_CRAFT.md section 3). A crossfade overlaps the two shots, so it
# shortens the video by its own length; a dip fades out to the brand colour and back in,
# half in each shot, so the length is unchanged.
TRANSITIONS = {"cut", "crossfade", "dip"}
DEFAULT_TRANSITION_S = {"crossfade": 0.4, "dip": 0.5}

# Cutting on the beat (EDITING_CRAFT.md section 4, decision MU2): a shot marked on_beat
# starts on the nearest beat if one is this close; the previous shot gets longer or
# shorter to make room. If no beat is that close, the cut stays where it is.
BEAT_SNAP_S = 0.25
# With the original sound kept, the music is turned down this much from its own level,
# unless level_db says otherwise. This is a fixed level, not a gap below the speech:
# lowering music only while someone speaks is ducking (milestone 10). With the original
# muted, loudness is set on the music alone, so no level is needed.
MUSIC_UNDER_DB = -12
# Speed ramps (EDITING_CRAFT.md section 5, decision MU3): the speed changes in this many
# even steps. Each step is a plain speed, so the ramp is easy to check frame by frame.
RAMP_STEPS = 5
# Punch-ins (EDITING_CRAFT.md section 5, decision PI1): an instant jump to a closer
# framing and back, like a cut to a closer shot. Limits from the same section.
PUNCH_SCALE = (1.10, 1.25)
PUNCH_MIN_HOLD = 1.0
PUNCH_GAP_S = 15         # at most one punch-in per 15 seconds of video

# Compression (decision CP1): the upload file is aimed at 95% of the route's limit, so
# the container's overhead and the encoder's small misses still fit. Below this video
# bitrate, 1080p phone footage starts to look blocky (*starting value*), so it warns.
UPLOAD_HEADROOM = 0.95
UPLOAD_MIN_KBPS = 3000

# Font for the shot labels on the contact sheet (any open-licence font in the repo would do).
LABEL_FONT = REPO / "brands" / "fonts" / "atkinson-hyperlegible" / "AtkinsonHyperlegible-Bold.ttf"

TIME_RE = re.compile(r"^(?:(\d+):)?(\d{1,2}):(\d{2}(?:\.\d{1,3})?)$")


# ---------------------------------------------------------------- reading the storyboard

def seconds(value, where: str) -> float:
    """Turn 'MM:SS.mmm' or 'HH:MM:SS.mmm' into seconds."""
    if not isinstance(value, str):
        # YAML reads an unquoted 39:55 as the number 2395 (base 60), silently.
        # Requiring quotes stops that mistake.
        fail(f"{where}: write the time in quotes, for example \"39:55.000\" (got {value!r}).")
    m = TIME_RE.match(value.strip())
    if not m:
        fail(f"{where}: {value!r} is not MM:SS.mmm or HH:MM:SS.mmm.")
    hours, minutes, secs = m.groups()
    return int(hours or 0) * 3600 + int(minutes) * 60 + float(secs)


def probe(path: Path) -> dict:
    """Read a clip's duration and average frame rate with ffprobe."""
    out = subprocess.run(
        ["ffprobe", "-v", "error", "-select_streams", "v:0",
         "-show_entries", "stream=avg_frame_rate,width,height:format=duration", "-of", "json", str(path)],
        capture_output=True, text=True, check=True,
    ).stdout
    info = json.loads(out)
    num, den = info["streams"][0]["avg_frame_rate"].split("/")
    st = info["streams"][0]
    return {"duration": float(info["format"]["duration"]), "fps": float(num) / float(den),
            "short_side": min(int(st["width"]), int(st["height"]))}


def has_audio(path: Path) -> bool:
    out = subprocess.run(
        ["ffprobe", "-v", "error", "-select_streams", "a", "-show_entries", "stream=index",
         "-of", "csv=p=0", str(path)],
        capture_output=True, text=True, check=True,
    ).stdout
    return bool(out.strip())


def load(folder: Path) -> dict:
    """Read storyboard.yaml and stop on anything that would make a wrong render."""
    path = folder / "storyboard.yaml"
    if not path.exists():
        fail(f"no storyboard.yaml in {folder}.")
    sb = yaml.safe_load(path.read_text())

    brand = sb["video"]["brand"]
    if not (REPO / "brands" / f"{brand}.md").exists():
        fail(f"no brand file brands/{brand}.md.")

    outputs = sb["video"].get("outputs") or []
    if not outputs:
        fail("video.outputs is empty.")
    for o in outputs:
        if o.get("ratio") not in SIZES:
            fail(f"output {o.get('platform')}: ratio must be one of {', '.join(SIZES)}.")
        if o.get("platform") not in PLATFORMS["platforms"]:
            fail(f"output platform must be one of {', '.join(PLATFORMS['platforms'])} "
                 f"(playbook/platforms.yaml), got {o.get('platform')!r}.")

    clips = {}
    for c in sb.get("footage") or []:
        f = folder / c["file"]
        if not f.is_file():
            fail(f"footage {c['id']}: {f} not found.")
        clips[c["id"]] = {"path": f, **probe(f)}

    shots = sb.get("shots") or []
    if not shots:
        fail("no shots.")
    for s in shots:
        where = f"shot {s.get('id')}"
        if s.get("clip") not in clips:
            fail(f"{where}: clip {s.get('clip')!r} is not in footage.")
        s["_in"] = seconds(s["in"], f"{where} in")
        s["_out"] = seconds(s["out"], f"{where} out")
        clip_len = clips[s["clip"]]["duration"]
        if not 0 <= s["_in"] < s["_out"]:
            fail(f"{where}: in must be before out.")
        if s["_out"] > clip_len + 0.05:
            fail(f"{where}: out {s['out']} is past the end of clip {s['clip']} "
                 f"({clip_len:.3f} s).")
        s["_out"] = min(s["_out"], clip_len)
        s["_speed"] = float(s.get("speed", 1))
        if s["_speed"] <= 0:
            fail(f"{where}: speed must be above 0.")
        focus = s.get("focus", 0.5)
        if not 0 <= float(focus) <= 1:
            fail(f"{where}: focus must be between 0 and 1.")
        s["_focus"] = float(focus)
        t = s.get("transition_in", "cut")
        if t not in TRANSITIONS:
            fail(f"{where}: transition_in must be one of {', '.join(sorted(TRANSITIONS))}.")
        s["_trans"] = t
        s["_trans_s"] = float(s.get("transition_s", DEFAULT_TRANSITION_S.get(t, 0)))
        ramp = s.get("speed_ramp") or {}
        s["_ramp"] = (float(ramp.get("in", 0)), float(ramp.get("out", 0)))
        if any(s["_ramp"]) and s["_speed"] <= 1:
            fail(f"{where}: speed_ramp eases into a speed-up, so speed must be above 1.")
        if min(s["_ramp"]) < 0:
            fail(f"{where}: speed_ramp in and out are seconds of video, 0 or more.")
        s["_clip_len"] = clip_len
        segments(s, where)  # stops here if the ramps do not fit in the shot

    if shots[0]["_trans"] != "cut":
        fail("shot 1 cannot have a transition in: there is nothing before it.")
    if sum(1 for s in shots if s["_trans"] == "dip") > 1:
        fail("a dip to brand colour is used at most once a video (EDITING_CRAFT.md section 3).")

    # Music and beats come before the length checks below, because a cut moved onto a
    # beat changes the length of the shot before it.
    sb["_music"] = load_music(sb, folder)
    snap_to_beats(shots, sb["_music"], folder, sb.get("_music_in_app", False))

    for s in shots:
        if s.get("text") or s.get("logo"):
            check_card(s, f"shot {s['id']}")
    for a_, b_ in zip(shots, shots[1:]):
        if b_["_trans"] != "cut":
            half = b_["_trans_s"] if b_["_trans"] == "crossfade" else b_["_trans_s"] / 2
            for sh in (a_, b_):
                if shot_len(sh) < half + 0.2:
                    fail(f"shot {sh['id']} is too short for the {b_['_trans']} next to it.")
    check_punch_ins(shots)
    # Each shot knows what its neighbours do, so a dip can fade out at its end.
    for a_, b_ in zip(shots, shots[1:]):
        a_["_dip_out"] = b_["_trans_s"] / 2 if b_["_trans"] == "dip" else 0
    shots[-1].setdefault("_dip_out", 0)
    for s in shots:
        s["_dip_in"] = s["_trans_s"] / 2 if s["_trans"] == "dip" else 0

    # Colour (decisions C1, C2): a reference clip for matching, and the brand look.
    ref_id = sb.get("match_to")
    for s in shots:
        r = s.get("match_to", ref_id)
        if r is not None and r not in clips:
            fail(f"shot {s['id']}: match_to {r!r} is not in footage.")
        s["_match_to"] = r
    if sb.get("look") not in (None, "brand"):
        fail("look must be brand, or left out.")

    if sb.get("cover"):
        check_cover(sb["cover"], clips)
    if sb["_music"] and total_length(sb) > sb["_music"]["length"] - sb["_music"]["start"] + 0.01:
        fail(f"the music runs out: {sb['_music']['length'] - sb['_music']['start']:.2f} s from "
             f"music.start, but the video is {total_length(sb):.2f} s.")

    sb["_clips"] = clips
    return sb


def check_punch_ins(shots: list) -> None:
    """punch_in: {at, scale, hold}, times in seconds of the shot as it plays.

    EDITING_CRAFT.md section 5: 1.10-1.25x, held at least 1 s, at most one per
    15 seconds of video, and never in two shots in a row.
    """
    start, times = 0.0, []
    for k, s in enumerate(shots):
        if k:
            start += shot_len(shots[k - 1]) - (s["_trans_s"] if s["_trans"] == "crossfade" else 0)
        p = s.get("punch_in")
        s["_punch"] = None
        if not p:
            continue
        where = f"shot {s['id']}"
        at = seconds(p["at"], f"{where} punch_in at")
        scale, hold = float(p.get("scale", 1.15)), float(p.get("hold", PUNCH_MIN_HOLD))
        if not PUNCH_SCALE[0] <= scale <= PUNCH_SCALE[1]:
            fail(f"{where}: punch_in scale must be {PUNCH_SCALE[0]} to {PUNCH_SCALE[1]}.")
        if hold < PUNCH_MIN_HOLD:
            fail(f"{where}: a punch-in is held at least {PUNCH_MIN_HOLD} s.")
        if at + hold > shot_len(s) + 0.01:
            fail(f"{where}: the punch-in runs past the end of the shot ({shot_len(s):.2f} s).")
        if k and shots[k - 1].get("punch_in"):
            fail(f"{where}: punch-ins in two shots in a row (EDITING_CRAFT.md section 5).")
        if times and start + at - times[-1] < PUNCH_GAP_S:
            fail(f"{where}: punch-ins are at least {PUNCH_GAP_S} s apart; the last was at "
                 f"{times[-1]:.1f} s.")
        times.append(start + at)
        s["_punch"] = (at, scale, hold)


def check_cover(cover: dict, clips: dict) -> None:
    """cover: {clip, at, text, position, focus}: a still from a clip, with one card."""
    if cover.get("clip") not in clips:
        fail(f"cover: clip {cover.get('clip')!r} is not in footage.")
    cover["_at"] = seconds(cover.get("at"), "cover at")
    if cover["_at"] >= clips[cover["clip"]]["duration"]:
        fail("cover: at is past the end of its clip.")
    words = len(str(cover.get("text") or "").split())
    if words > 12:
        fail(f"cover: {words} words; design rule 1 allows 12.")


def audio_length(path: Path) -> float:
    out = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(path)],
        capture_output=True, text=True, check=True,
    ).stdout
    return float(out.strip())


def load_music(sb: dict, folder: Path):
    """audio.music: a file in this video's folder, where in it to start, and its level.

    Where the track came from and its licence are logged in publish.yaml, not here
    (decision MU1); the full render checks that log (licence_logged below).

    music: in-app means a sound from TikTok's Commercial Sounds, added in the app after
    the render (decision MU4). The licence only covers use inside TikTok, so the file
    never passes through this tool: the video is exported without music, and there are
    no beats to cut to.
    """
    m = (sb.get("audio") or {}).get("music")
    if m == "in-app":
        sb["_music_in_app"] = True
        return None
    if not m:
        return None
    if not isinstance(m, dict) or not m.get("file"):
        fail("audio.music needs file: music/<name>.mp3 (or music: null for none).")
    path = folder / m["file"]
    if not path.is_file():
        fail(f"music file {path} not found.")
    keep = (sb.get("audio") or {}).get("original", "keep") == "keep"
    return {"path": path, "file": m["file"],
            "start": seconds(m["start"], "music start") if m.get("start") else 0.0,
            "level_db": float(m.get("level_db", MUSIC_UNDER_DB if keep else 0)),
            "length": audio_length(path)}


def beat_times(music: dict, work: Path) -> list:
    """The track's beats in seconds, found by aubio and kept in out/work/beats.json.

    aubio reads WAV most reliably, so the track is first decoded to a mono WAV.
    """
    if not shutil.which("aubio"):
        fail("on_beat needs aubio, which finds the beats: brew install aubio "
             "(VIDEO_PLAYBOOK.md, Set-up).")
    work.mkdir(parents=True, exist_ok=True)
    cache_file = work / "beats.json"
    cache = json.loads(cache_file.read_text()) if cache_file.exists() else {}
    st = music["path"].stat()
    key = f"{music['path'].name}|{st.st_size}|{st.st_mtime}"
    if key not in cache:
        wav = work / "music-beats.wav"
        run(["ffmpeg", "-y", "-v", "error", "-i", str(music["path"]), "-ac", "1",
             "-ar", "44100", str(wav)])
        out = subprocess.run(["aubio", "beat", str(wav)], capture_output=True, text=True,
                             check=True).stdout
        cache[key] = [float(x) for x in out.split()]
        cache_file.write_text(json.dumps(cache))
    return cache[key]


def snap_to_beats(shots: list, music, folder: Path, in_app: bool = False) -> None:
    """Move each on_beat cut to the nearest beat within BEAT_SNAP_S (decision MU2).

    The cut is where the new shot starts; for a crossfade, the middle of the mix. To move
    it, the previous shot ends earlier or later in its clip. Cuts are taken in order, so
    each move is counted before the next cut is placed.
    """
    marked = [s for s in shots if s.get("on_beat")]
    if not marked:
        return
    if not music:
        if in_app:
            fail("on_beat needs a track this tool mixes; with music: in-app the beats are "
                 "not known. Take on_beat off, or use a music file.")
        fail("on_beat needs music: set audio.music in the storyboard.")
    if shots[0].get("on_beat"):
        print("Note: shot 1 starts the video; to start on a beat, set music.start to a beat.")
    # Beats in video time: the music starts at music.start in the track.
    beats = [b - music["start"] for b in beat_times(music, folder / "out" / "work")]
    print(f"Beats: {len(beats)} found in {music['file']}; cuts move up to {BEAT_SNAP_S} s.")
    start = 0.0
    for k, s in enumerate(shots):
        if k:
            prev = shots[k - 1]
            start += shot_len(prev) - (s["_trans_s"] if s["_trans"] == "crossfade" else 0)
        if not (k and s.get("on_beat")):
            continue
        cut = start + (s["_trans_s"] / 2 if s["_trans"] == "crossfade" else 0)
        near = min(beats, key=lambda b: abs(b - cut), default=None)
        if near is None or abs(near - cut) > BEAT_SNAP_S:
            print(f"  {s['id']}: no beat within {BEAT_SNAP_S} s of {cut:.2f} s; cut left there")
            continue
        delta = near - cut
        # The previous shot's out point moves at its full speed (the part between ramps).
        new_out = prev["_out"] + delta * prev["_speed"]
        if new_out > prev["_clip_len"]:
            print(f"  {s['id']}: the beat at {near:.2f} s needs more of clip {prev['clip']} "
                  f"than it has; cut left at {cut:.2f} s")
            continue
        prev["_out"] = new_out
        segments(prev, f"shot {prev['id']}")  # stops if a shorter shot no longer fits its ramps
        start += delta
        print(f"  {s['id']}: cut moved {delta:+.2f} s to the beat at {near:.2f} s "
              f"({prev['id']} now ends at {prev['_out']:.3f} in its clip)")


def check_card(s: dict, where: str) -> None:
    """Text card timing: inside the shot, and long enough to read (DESIGN_RULES.md section 1).

    A shot has one card; its lines share the card's time on screen, from the earliest
    start to the latest end among them.
    """
    length = shot_len(s)
    items = s.get("text") or []
    if s.get("logo") and not items:
        fail(f"{where}: a logo needs a text card under it.")
    starts = [seconds(t["start"], f"{where} text start") for t in items]
    ends = [st + float(t["duration"]) for st, t in zip(starts, items)]
    s["_card"] = (min(starts), max(ends))
    if s["_card"][1] > length + 0.01:
        fail(f"{where}: the text card runs past the end of the shot ({length:.2f} s).")
    headline = items[0]["words"]
    words = len(headline.split())
    need = max(2.0, words / 3 + 1)
    if words > 12:
        fail(f"{where}: {words} words on one card; design rule 1 allows 12.")
    if s["_card"][1] - s["_card"][0] < need - 0.01:
        fail(f"{where}: {words} words need at least {need:.1f} s on screen (design rule 1).")


def prepare_colour(sb: dict, work: Path) -> None:
    """Measure each shot's neutral colours and work out its capped correction (C1).

    Measurements are saved in out/work/colour.json, keyed by clip, size, date and range,
    so a re-render does not measure again.
    """
    cache_file = work / "colour.json"
    cache = json.loads(cache_file.read_text()) if cache_file.exists() else {}

    def measured(clip_id, start, end):
        c = sb["_clips"][clip_id]
        st = c["path"].stat()
        k = f"{c['path'].name}|{st.st_size}|{st.st_mtime}|{start:.3f}|{end:.3f}"
        if k not in cache:
            cache[k] = colour.neutral_stats(c["path"], start, end)
        return cache[k]

    printed = False
    for s in sb["shots"]:
        r = s.get("_match_to")
        if r is None:
            s["_colour"] = None
            continue
        ref = measured(r, 0, sb["_clips"][r]["duration"])
        cur = measured(s["clip"], s["_in"], s["_out"])
        if not ref or not cur:
            print(f"  {s['id']}: no neutral areas found; colour left as shot")
            s["_colour"] = None
            continue
        s["_colour"] = colour.correction(cur, ref)
        if not printed:
            print(f"Colour match to {r} (neutral areas: Y {ref['y']:.1f}, U {ref['u']:.1f}, "
                  f"V {ref['v']:.1f}):")
            printed = True
        c = s["_colour"]
        capped = " (capped)" if abs(c["dy"]) >= colour.MAX_Y_SHIFT or \
            max(abs(c["du"]), abs(c["dv"])) >= colour.MAX_UV_SHIFT else ""
        print(f"  {s['id']}: brightness {c['dy']:+.1f}, U {c['du']:+.1f}, V {c['dv']:+.1f}{capped}")
    cache_file.write_text(json.dumps(cache, indent=1))


def segments(s: dict, where: str = "") -> list:
    """The shot as parts of (seconds of clip, speed): ramp-in steps, full speed, ramp-out steps.

    A ramp of R seconds is RAMP_STEPS steps of R / RAMP_STEPS seconds of video each. The
    step speeds rise evenly on a ratio scale from 1 to the shot's speed (for 5x: 1.31,
    1.71, 2.24, 2.92, 3.82), because the eye reads speed changes as ratios, not sums.
    """
    speed = s["_speed"]
    ramp_in, ramp_out = s.get("_ramp", (0, 0))
    steps = [speed ** (k / (RAMP_STEPS + 1)) for k in range(1, RAMP_STEPS + 1)]
    up = [(ramp_in / RAMP_STEPS * sp, sp) for sp in steps] if ramp_in else []
    down = [(ramp_out / RAMP_STEPS * sp, sp) for sp in reversed(steps)] if ramp_out else []
    middle = (s["_out"] - s["_in"]) - sum(c for c, _ in up + down)
    if middle < 0:
        fail(f"{where}: the speed ramps need more of the clip than in to out gives.")
    return up + [(middle, speed)] + down


def shot_len(s: dict) -> float:
    """A shot's length in the video, in seconds."""
    return sum(c / sp for c, sp in segments(s))


def pts_filter(s: dict) -> str:
    """setpts for the shot's speed: one speed, or the ramp's steps.

    setpts gives each frame its new time. With ramps, a frame's new time adds up the time
    of each step before it: if(lt(x, end of step 1), time in step 1, if(...)). x is the
    frame's time from the start of the shot, in clip seconds.
    """
    parts = segments(s)
    if len(parts) == 1:
        return f"setpts=(PTS-STARTPTS)/{s['_speed']}"
    x = "(T-STARTT)"
    src, out = 0.0, 0.0
    pieces = []
    for c, sp in parts:
        pieces.append((src + c, f"{out:.6f}+({x}-{src:.6f})/{sp:.6f}"))
        src, out = src + c, out + c / sp
    expr = pieces[-1][1]
    for end, here in reversed(pieces[:-1]):
        expr = f"if(lt({x}\\,{end:.6f})\\,{here}\\,{expr})"
    return f"setpts={expr}/TB"


def total_length(sb: dict) -> float:
    """The video's length: the shots' lengths, less the overlap of each crossfade."""
    shots = sb["shots"]
    return (sum(shot_len(s) for s in shots)
            - sum(s["_trans_s"] for s in shots if s["_trans"] == "crossfade"))


MUSIC_LOG_FIELDS = ("file", "title", "artist", "source", "licence", "downloaded_on", "proof")


def licence_logged(folder: Path, music: dict) -> list:
    """What is missing from publish.yaml's music log for this track (decision MU1).

    Music is only used with its licence on record: where it came from, the licence,
    the day it was downloaded and a saved copy of the licence page as proof.
    """
    path = folder / "publish.yaml"
    log = ((yaml.safe_load(path.read_text()) or {}).get("music") or {}) if path.exists() else {}
    missing = [f for f in MUSIC_LOG_FIELDS if not log.get(f)]
    if log.get("file") and log["file"] != music["file"]:
        missing.append(f"file (the log names {log['file']}, the storyboard {music['file']})")
    if log.get("proof") and not (folder / str(log["proof"])).is_file():
        missing.append(f"proof (no file {log['proof']} in the video folder)")
    return missing


def approved(sb: dict) -> bool:
    """The Approval Gate: approved status and a real date."""
    a = sb.get("approval") or {}
    if a.get("status") != "approved":
        return False
    when = a.get("approved_on")
    if isinstance(when, datetime.date):
        return True
    try:
        datetime.date.fromisoformat(str(when))
        return True
    except ValueError:
        fail("approval.status is approved but approved_on is not a date (YYYY-MM-DD).")


# ---------------------------------------------------------------- rendering

def run(cmd: list) -> subprocess.CompletedProcess:
    """Run ffmpeg; on failure show its last lines, which say what went wrong."""
    res = subprocess.run(cmd, capture_output=True, text=True)
    if res.returncode != 0:
        print("\n".join(res.stderr.splitlines()[-15:]), file=sys.stderr)
        fail("ffmpeg failed (its message is above).")
    return res


def frame_size(ratio: str, short_side: int) -> tuple:
    w, h = SIZES[ratio]
    scale = short_side / min(w, h)
    # Sizes must be even numbers for 4:2:0 video.
    return int(round(w * scale / 2) * 2), int(round(h * scale / 2) * 2)


def choose_fps(sb: dict) -> int:
    used = {s["clip"] for s in sb["shots"]}
    top = max(sb["_clips"][c]["fps"] for c in used)
    return min(STANDARD_FPS, key=lambda r: abs(r - top))


def render_shot(s: dict, sb: dict, size: tuple, fps: int, mode: dict, work: Path,
                platforms: list, ratio: str) -> Path:
    """Render one shot to a piece: cut, speed, fit to the frame, steady frame rate."""
    clip = sb["_clips"][s["clip"]]
    w, h = size
    keep_sound = (sb.get("audio") or {}).get("original", "keep") == "keep" and s["_speed"] == 1
    length = shot_len(s)

    # The piece's name is a fingerprint of everything that shapes it, including this
    # tool's own version, so an unchanged shot is not rendered again (decision R1).
    card = s.get("_card")
    look = None
    if sb.get("look") == "brand":
        look = text_cards.load_brand(sb["video"]["brand"]).get("look")
        if not look:
            fail("look: brand, but the brand's YAML file has no look.")
    brand_file = REPO / "brands" / f"{sb['video']['brand']}.yaml"
    key = json.dumps([s["clip"], s["_in"], s["_out"], s["_speed"], s["_focus"], keep_sound,
                      w, h, fps, mode, TOOL_HASH, clip["path"].stat().st_size,
                      clip["path"].stat().st_mtime, s.get("text"), s.get("logo"),
                      s.get("logo_position"), s.get("_dip_in"), s.get("_dip_out"), platforms,
                      s.get("_colour"), look, bool(s.get("stabilise")), s.get("_ramp"), s.get("_punch"),
                      brand_file.read_text() if card and brand_file.exists() else None],
                     sort_keys=True, default=str)
    piece = work / f"{s['id']}-{hashlib.sha1(key.encode()).hexdigest()[:10]}.mkv"
    if piece.exists():
        print(f"  {s['id']}: unchanged, reused")
        return piece

    # Video filters, in order:
    #   setpts   restarts the timestamps at 0 and divides them by the speed
    #   fps      makes the frame rate steady
    #   scale    grows the picture until it covers the frame (decision R2: fill)
    #   crop     cuts the excess; focus 0 keeps the left/top edge, 1 the right/bottom
    # Order matters: stabilise on the original frames (before any speed change), then
    # colour, then speed, frame rate and framing.
    pre = ""
    if s.get("stabilise"):
        trf = work / f"{piece.stem}.trf"
        # Pass 1 measures the shake into a file; pass 2 (below) corrects it.
        run(["ffmpeg", "-y", "-v", "error", "-ss", f"{s['_in']:.3f}", "-to", f"{s['_out']:.3f}",
             "-i", str(clip["path"]), "-vf",
             f"vidstabdetect=shakiness={STAB_SHAKINESS}:result='{trf}'", "-f", "null", "-"])
        maxshift = round(clip["short_side"] * STAB_ZOOM_PCT / 200)
        pre += (f"vidstabtransform=input='{trf}':smoothing={STAB_SMOOTHING}:optzoom=0:"
                f"zoom={STAB_ZOOM_PCT}:maxshift={maxshift},")
    if s.get("_colour"):
        pre += colour.match_filter(s["_colour"]) + ","
    if look:
        pre += colour.look_filter(look) + ","
    vf = (pre + f"{pts_filter(s)},fps={fps},"
          f"scale={w}:{h}:force_original_aspect_ratio=increase,"
          f"crop={w}:{h}:(iw-{w})*{s['_focus']}:(ih-{h})*{s['_focus']},"
          f"setsar=1,format=yuv420p")
    # A punch-in: a second, enlarged copy of the frame is laid over it while the punch-in
    # lasts. It is cropped with the shot's focus, so the point the shot keeps in view stays
    # where it is in the frame, and the jump reads as a cut to a closer shot.
    if s.get("_punch"):
        at, scale, hold = s["_punch"]
        zw, zh = int(round(w * scale / 2) * 2), int(round(h * scale / 2) * 2)
        vf += (f",split[pa][pb];[pb]scale={zw}:{zh},crop={w}:{h}:"
               f"{(zw - w) * s['_focus']:.0f}:{(zh - h) * s['_focus']:.0f}[pz];"
               f"[pa][pz]overlay=enable='between(t,{at:.3f},{at + hold:.3f})',format=yuv420p")
    # A dip to the brand colour: this shot fades in from it, or out to it at its end.
    if s.get("_dip_in") or s.get("_dip_out"):
        dip_colour = "0x" + text_cards.load_brand(sb["video"]["brand"])["colours"]["panel"].lstrip("#")
        if s["_dip_in"]:
            vf += f",fade=t=in:st=0:d={s['_dip_in']:.3f}:color={dip_colour}"
        if s["_dip_out"]:
            vf += f",fade=t=out:st={length - s['_dip_out']:.3f}:d={s['_dip_out']:.3f}:color={dip_colour}"

    cmd = ["ffmpeg", "-y", "-v", "error",
           # -ss and -to before -i: seek in the input; ffmpeg still cuts on the exact frame.
           "-ss", f"{s['_in']:.3f}", "-to", f"{s['_out']:.3f}", "-i", str(clip["path"])]
    n_in = 1
    if card:
        # The card is a still image; -loop 1 repeats it for the length of the shot.
        png = text_cards.card_png(s, sb["video"]["brand"], platforms, ratio, size,
                                  work / f"{piece.stem}-card.png")
        cmd += ["-loop", "1", "-t", f"{length:.3f}", "-i", str(png)]
        n_in += 1
        st, en = card
        # Slide-up: the card starts SLIDE_PX lower and rises into place while it fades in,
        # easing out (fast, then slowing), so it settles rather than stops.
        y = "0"
        if (s.get("text") or [{}])[0].get("motion") == "slide-up":
            dist = SLIDE_PX * w / (1920 if ratio == "16:9" else 1080)
            p = f"clip((t-{st:.3f})/{CARD_FADE},0,1)"
            y = f"'{dist:.1f}*pow(1-{p},2)'"
        # Fade the card's see-through layer in at its start and out at its end; before
        # and after, it is fully transparent. Then lay it over the picture.
        graph = (f"[0:v]{vf}[base];"
                 f"[1:v]format=rgba,fade=t=in:st={st:.3f}:d={CARD_FADE}:alpha=1,"
                 f"fade=t=out:st={en - CARD_FADE:.3f}:d={CARD_FADE}:alpha=1[card];"
                 f"[base][card]overlay=x=0:y={y}:eval=frame:shortest=1,format=yuv420p[v]")
        video = ["-filter_complex", graph, "-map", "[v]"]
    else:
        video = ["-vf", vf, "-map", "0:v:0"]
    if keep_sound and has_audio(clip["path"]):
        cmd += video + ["-map", "0:a:0",
                        "-af", "asetpts=PTS-STARTPTS,aresample=48000,aformat=channel_layouts=stereo"]
    else:
        # Sped-up shots and muted footage get silence (decision R3), so every piece
        # has a sound track and the pieces join cleanly.
        cmd += ["-f", "lavfi", "-t", f"{length:.3f}", "-i", "anullsrc=r=48000:cl=stereo"]
        cmd += video + ["-map", f"{n_in}:a:0"]
    cmd += ["-t", f"{length:.3f}",
            "-c:v", "libx264", "-profile:v", "high", "-crf", str(mode["crf"]),
            "-preset", mode["preset"], "-pix_fmt", "yuv420p",
            "-color_primaries", "bt709", "-color_trc", "bt709", "-colorspace", "bt709",
            # Audio stays uncompressed in the pieces; it is encoded once, at the end.
            "-c:a", "pcm_s16le", str(piece)]
    run(cmd)
    print(f"  {s['id']}: rendered ({length:.2f} s)")
    return piece


def sound_mix(sb: dict, total: float) -> tuple:
    """The inputs and the start of the sound graph: the video's own sound, with any music.

    The music is cut from music.start for the video's length. Under kept original sound
    it sits level_db below it; with the original muted it is the whole sound. The graph
    ends mid-chain, so the fades and loudness can follow it.
    """
    music = sb.get("_music")
    if not music:
        return [], "[0:a]"
    m = (f"[1:a]atrim=start={music['start']:.3f}:duration={total:.3f},asetpts=PTS-STARTPTS,"
         f"aresample=48000,aformat=channel_layouts=stereo,volume={music['level_db']}dB")
    if (sb.get("audio") or {}).get("original", "keep") == "keep":
        # normalize=0: amix would otherwise halve both sounds.
        return ["-i", str(music["path"])], f"{m}[mu];[0:a][mu]amix=inputs=2:duration=first:normalize=0,"
    return ["-i", str(music["path"])], f"{m},"


def loudness_filter(joined: Path, extra: list, start: str, fades: str) -> str:
    """Two-pass loudness: measure first, then set it exactly (linear, so no pumping).

    Returns the whole sound graph, from start to the finished sound, labelled [aout].
    """
    res = run(["ffmpeg", "-hide_banner", "-i", str(joined), *extra, "-filter_complex",
               f"{start}{fades}loudnorm={LOUDNESS}:print_format=json[aout]",
               "-map", "[aout]", "-f", "null", "-"])
    # loudnorm prints its measurements as JSON at the end of the log.
    m = json.loads(res.stderr[res.stderr.rindex("{"):res.stderr.rindex("}") + 1])
    if float(m["input_i"]) < -70:
        # Silence (or nearly): there is nothing to set the loudness of.
        return f"{start}{fades}anull[aout]"
    return (f"{start}{fades}loudnorm={LOUDNESS}:measured_I={m['input_i']}"
            f":measured_TP={m['input_tp']}:measured_LRA={m['input_lra']}"
            f":measured_thresh={m['input_thresh']}:offset={m['target_offset']}:linear=true,"
            f"aresample=48000[aout]")


def assemble(pieces: list, sb: dict, total: float, target: Path, work: Path,
             mode: dict) -> None:
    """Join the pieces, fade and set the loudness.

    With only cuts and dips, the pieces are joined without re-encoding the picture.
    A crossfade needs both shots' frames mixed, so then the join is one ffmpeg graph:
    xfade for the picture and acrossfade for the sound, and the picture is encoded once.
    """
    joined = work / f"{target.stem}-joined.mkv"
    shots = sb["shots"]
    if not any(s["_trans"] == "crossfade" for s in shots):
        listing = work / f"{target.stem}-pieces.txt"
        listing.write_text("".join(f"file '{p.resolve()}'\n" for p in pieces))
        run(["ffmpeg", "-y", "-v", "error", "-f", "concat", "-safe", "0", "-i", str(listing),
             "-c", "copy", str(joined)])
    else:
        cmd = ["ffmpeg", "-y", "-v", "error"]
        for p in pieces:
            cmd += ["-i", str(p)]
        # Every stream gets the same timebase first: xfade refuses inputs whose timebases
        # differ, and concat would otherwise hand on a different one from its inputs.
        graph = [f"[{k}:v]settb=AVTB,setpts=PTS-STARTPTS[pv{k}];"
                 f"[{k}:a]asetpts=PTS-STARTPTS[pa{k}]" for k in range(len(pieces))]
        v, a, t = "[pv0]", "[pa0]", 0.0
        for k in range(1, len(pieces)):
            prev = shots[k - 1]
            t += shot_len(prev)
            cur = shots[k]
            if cur["_trans"] == "crossfade":
                d = cur["_trans_s"]
                t -= d
                # offset: when, in the joined video so far, the next shot starts to mix in.
                graph.append(f"{v}[pv{k}]xfade=transition=fade:duration={d}:offset={t:.3f},"
                             f"settb=AVTB[v{k}]")
                graph.append(f"{a}[pa{k}]acrossfade=d={d}[a{k}]")
            else:
                graph.append(f"{v}[pv{k}]concat=n=2:v=1:a=0,settb=AVTB[v{k}]")
                graph.append(f"{a}[pa{k}]concat=n=2:v=0:a=1[a{k}]")
            v, a = f"[v{k}]", f"[a{k}]"
        cmd += ["-filter_complex", ";".join(graph), "-map", v, "-map", a,
                "-c:v", "libx264", "-profile:v", "high", "-crf", str(mode["crf"]),
                "-preset", mode["preset"], "-pix_fmt", "yuv420p",
                "-color_primaries", "bt709", "-color_trc", "bt709", "-colorspace", "bt709",
                "-c:a", "pcm_s16le", str(joined)]
        run(cmd)

    audio = sb.get("audio") or {}
    fades = ""
    if float(audio.get("fade_in") or 0) > 0:
        fades += f"afade=t=in:d={float(audio['fade_in'])},"
    if float(audio.get("fade_out") or 0) > 0:
        d = float(audio["fade_out"])
        fades += f"afade=t=out:st={max(total - d, 0):.3f}:d={d},"

    extra, start = sound_mix(sb, total)
    run(["ffmpeg", "-y", "-v", "error", "-i", str(joined), *extra,
         "-filter_complex", loudness_filter(joined, extra, start, fades),
         "-map", "0:v", "-map", "[aout]",
         "-c:v", "copy", "-c:a", "aac", "-b:a", "384k",
         # faststart puts the index at the front, so platforms can start playing sooner.
         "-movflags", "+faststart", str(target)])


def contact_sheet(pieces: list, shots: list, target: Path, work: Path) -> None:
    """One still from the middle of each shot, in a grid, in shot order."""
    stills = []
    for p, s in zip(pieces, shots):
        # The middle of the text card if the shot has one, so the still shows it;
        # otherwise the middle of the shot.
        mid = sum(s["_card"]) / 2 if s.get("_card") else shot_len(s) / 2
        still = work / f"{p.stem}.png"
        # Each still is labelled with its shot id, top left, white on a dark box.
        label = (f"drawtext=fontfile='{LABEL_FONT}':text='{s['id']}':x=h/40:y=h/40:"
                 f"fontsize=h/14:fontcolor=white:box=1:boxcolor=black@0.75:boxborderw=12")
        run(["ffmpeg", "-y", "-v", "error", "-ss", f"{mid:.3f}", "-i", str(p),
             "-vf", label, "-frames:v", "1", str(still)])
        stills.append(still)
    cols = min(len(stills), 4)
    inputs = []
    for st in stills:
        inputs += ["-i", str(st)]
    # xstack lays the stills out on a grid, each placed at a multiple of the first
    # still's width (w0) and height (h0); a missing cell at the end stays black.
    pos = []
    for i in range(len(stills)):
        c, r = i % cols, i // cols
        x = "+".join(["w0"] * c) or "0"
        y = "+".join(["h0"] * r) or "0"
        pos.append(f"{x}_{y}")
    if len(stills) == 1:
        run(["ffmpeg", "-y", "-v", "error", "-i", str(stills[0]), str(target)])
    else:
        run(["ffmpeg", "-y", "-v", "error", *inputs, "-filter_complex",
             f"xstack=inputs={len(stills)}:layout={'|'.join(pos)}:fill=black",
             str(target)])


def export_cover(sb: dict, size: tuple, ratio: str, platforms: list, target: Path) -> None:
    """The cover: one still at cover.at, with cover.text on one card (decision CV1).

    It is made to look like the video. If a shot uses that moment of the clip, the
    shot's crop and colour correction are used; otherwise the cover's own focus
    (default 0.5) and a colour match measured around that moment. The card is drawn
    by text_cards.py, like every other card, centred unless cover.position says so.
    """
    cover = sb["cover"]
    clip = sb["_clips"][cover["clip"]]
    at = cover["_at"]
    w, h = size
    shot = next((s for s in sb["shots"]
                 if s["clip"] == cover["clip"] and s["_in"] <= at <= s["_out"]), None)
    focus = float(cover.get("focus", shot["_focus"] if shot else 0.5))
    corr = shot.get("_colour") if shot else None
    if not shot and sb.get("match_to"):
        ref_clip = sb["_clips"][sb["match_to"]]
        ref = colour.neutral_stats(ref_clip["path"], 0, ref_clip["duration"])
        cur = colour.neutral_stats(clip["path"], max(at - 1, 0), min(at + 1, clip["duration"]))
        corr = colour.correction(cur, ref) if ref and cur else None
    chain = ""
    if corr:
        chain += colour.match_filter(corr) + ","
    if sb.get("look") == "brand":
        chain += colour.look_filter(text_cards.load_brand(sb["video"]["brand"])["look"]) + ","
    chain += (f"scale={w}:{h}:force_original_aspect_ratio=increase,"
              f"crop={w}:{h}:(iw-{w})*{focus}:(ih-{h})*{focus},setsar=1")
    still = target.with_suffix(".frame.png")
    run(["ffmpeg", "-y", "-v", "error", "-ss", f"{at:.3f}", "-i", str(clip["path"]),
         "-vf", chain, "-frames:v", "1", str(still)])
    img = Image.open(still).convert("RGBA")
    still.unlink()
    if cover.get("text"):
        item = {"words": cover["text"], "position": cover.get("position", "centre"),
                "highlight": cover.get("highlight")}
        card = text_cards.draw_card([item], None, None, sb["video"]["brand"], platforms, ratio, size)
        img.alpha_composite(card)
    img.convert("RGB").save(target)


def bitrate_kbps(path: Path, stream: str) -> float:
    out = subprocess.run(
        ["ffprobe", "-v", "error", "-select_streams", stream, "-show_entries",
         "stream=bit_rate", "-of", "csv=p=0", str(path)],
        capture_output=True, text=True, check=True,
    ).stdout.strip()
    return float(out) / 1000 if out and out != "N/A" else 0.0


def fit_upload(master: Path, output: dict, total: float, work: Path) -> None:
    """Make <master>-upload.mp4 under the route's file limit, if the master is over it.

    Two-pass x264 (decision CP1): pass 1 measures how hard each part of the video is to
    encode; pass 2 shares the bits out by that measurement, at an average bitrate worked
    out from the limit. The sound is copied as it is. The master is never changed.
    """
    limits = PLATFORMS["platforms"][output["platform"]].get("file_limit_mb") or {}
    cap = limits.get(output.get("route"), limits.get("any"))
    upload = master.with_name(master.stem + "-upload.mp4")
    if not cap:
        return
    mb = master.stat().st_size / 1e6
    if mb <= cap:
        if upload.exists():
            upload.unlink()   # an upload file from an earlier, longer render would mislead
        print(f"     {mb:.1f} MB is under the {cap} MB limit; upload this file as it is.")
        return
    # Bits available for the picture: the limit, less the margin and the sound.
    kbps = cap * 1e6 * UPLOAD_HEADROOM * 8 / total / 1000 - bitrate_kbps(master, "a:0")
    if kbps < UPLOAD_MIN_KBPS:
        print(f"     Warning: only {kbps:.0f} kbps of picture fits {cap} MB at this length; "
              f"expect blocky detail. A shorter cut or another route would look better.")
    log = work / f"{master.stem}-2pass"
    enc = ["-c:v", "libx264", "-profile:v", "high", "-preset", "slow", "-b:v", f"{kbps:.0f}k",
           "-pix_fmt", "yuv420p", "-color_primaries", "bt709", "-color_trc", "bt709",
           "-colorspace", "bt709", "-passlogfile", str(log)]
    run(["ffmpeg", "-y", "-v", "error", "-i", str(master), *enc, "-pass", "1", "-an",
         "-f", "null", "-"])
    run(["ffmpeg", "-y", "-v", "error", "-i", str(master), *enc, "-pass", "2",
         "-c:a", "copy", "-movflags", "+faststart", str(upload)])
    for f in work.glob(f"{log.name}*"):
        f.unlink()   # pass-1 logs are only needed for pass 2
    print(f"     -> {upload.name}: {upload.stat().st_size / 1e6:.1f} MB at {kbps:.0f} kbps "
          f"(limit {cap} MB; master {mb:.1f} MB)")


# ---------------------------------------------------------------- main

def main() -> None:
    parser = argparse.ArgumentParser(description="Render a video from its storyboard.")
    parser.add_argument("folder", type=Path, help="The video folder, ~/videos/<brand>/<slug>")
    parser.add_argument("--draft", action="store_true", help="Make the draft even if approved")
    args = parser.parse_args()

    folder = args.folder.expanduser().absolute()
    check_ffmpeg()
    sb = load(folder)
    slug = folder.name

    final = approved(sb) and not args.draft
    if sb["_music"]:
        missing = licence_logged(folder, sb["_music"])
        if missing and final:
            fail("the music's licence is not logged in publish.yaml; missing: "
                 + ", ".join(missing) + ".")
        if missing:
            print("Note: before the full render, log the music in publish.yaml; missing: "
                  + ", ".join(missing) + ".")
    if sb.get("_music_in_app"):
        print("Note: music: in-app. This video is exported without music; add the sound in "
              "TikTok from Commercial Sounds, then log its name in publish.yaml (MU4).")
    mode = FINAL if final else DRAFT
    fps = choose_fps(sb)
    total = total_length(sb)
    out = folder / "out"
    work = out / "work"
    work.mkdir(parents=True, exist_ok=True)
    prepare_colour(sb, work)

    print(f"{slug}: {'FULL RENDER' if final else 'DRAFT'}, {len(sb['shots'])} shots, "
          f"{total:.2f} s, {fps} fps")
    target_len = sb["video"].get("target_length")
    if target_len:
        print(f"Target length {target_len}: this cut is {total - seconds(target_len, 'target_length'):+.2f} s from it.")

    # Outputs that share a ratio share the same pieces.
    for ratio in dict.fromkeys(o["ratio"] for o in sb["video"]["outputs"]):
        size = frame_size(ratio, mode["short_side"])
        print(f"{ratio} at {size[0]} x {size[1]}:")
        platforms = [o["platform"] for o in sb["video"]["outputs"] if o["ratio"] == ratio]
        pieces = [render_shot(s, sb, size, fps, mode, work, platforms, ratio) for s in sb["shots"]]
        name = ratio.replace(":", "x")
        if final:
            for o in (o for o in sb["video"]["outputs"] if o["ratio"] == ratio):
                target = out / f"{slug}-{o['platform']}-{name}.mp4"
                assemble(pieces, sb, total, target, work, mode)
                print(f"  -> {target.relative_to(folder)}")
                fit_upload(target, o, total, work)
                if sb.get("cover"):
                    cover = out / f"{slug}-{o['platform']}-{name}-cover.png"
                    export_cover(sb, size, ratio, [o["platform"]], cover)
                    print(f"  -> {cover.relative_to(folder)}")
        else:
            target = out / f"{slug}-{name}-DRAFT.mp4"
            assemble(pieces, sb, total, target, work, mode)
            sheet = out / f"{slug}-{name}-DRAFT-contact-sheet.png"
            contact_sheet(pieces, sb["shots"], sheet, work)
            print(f"  -> {target.relative_to(folder)}")
            print(f"  -> {sheet.relative_to(folder)} (each still labelled with its shot id)")
            if sb.get("cover"):
                cover = out / f"{slug}-{name}-DRAFT-cover.png"
                export_cover(sb, size, ratio, platforms, cover)
                print(f"  -> {cover.relative_to(folder)}")

    if not final:
        print("Draft only. Approve the storyboard (approval.status: approved, approved_on: date) "
              "for the full render.")


if __name__ == "__main__":
    main()
