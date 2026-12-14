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

This first version cuts, joins, sets speed, fits footage to the ratio, fades the
sound and sets loudness. Text, captions, music and covers come with their recipes.
"""

import argparse
import datetime
import hashlib
import json
import re
import subprocess
import sys
from pathlib import Path

import yaml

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
        if s.get("text") or s.get("logo"):
            check_card(s, where)

    if shots[0]["_trans"] != "cut":
        fail("shot 1 cannot have a transition in: there is nothing before it.")
    if sum(1 for s in shots if s["_trans"] == "dip") > 1:
        fail("a dip to brand colour is used at most once a video (EDITING_CRAFT.md section 3).")
    for a_, b_ in zip(shots, shots[1:]):
        if b_["_trans"] != "cut":
            half = b_["_trans_s"] if b_["_trans"] == "crossfade" else b_["_trans_s"] / 2
            for sh in (a_, b_):
                if (sh["_out"] - sh["_in"]) / sh["_speed"] < half + 0.2:
                    fail(f"shot {sh['id']} is too short for the {b_['_trans']} next to it.")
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
        print("Note: the cover is not exported yet (covers recipe, milestones 7 and 10).")
    if (sb.get("audio") or {}).get("music"):
        print("Note: music is not mixed in yet (music recipe, milestone 7).")

    sb["_clips"] = clips
    return sb


def check_card(s: dict, where: str) -> None:
    """Text card timing: inside the shot, and long enough to read (DESIGN_RULES.md section 1).

    A shot has one card; its lines share the card's time on screen, from the earliest
    start to the latest end among them.
    """
    shot_len = (s["_out"] - s["_in"]) / s["_speed"]
    items = s.get("text") or []
    if s.get("logo") and not items:
        fail(f"{where}: a logo needs a text card under it.")
    starts = [seconds(t["start"], f"{where} text start") for t in items]
    ends = [st + float(t["duration"]) for st, t in zip(starts, items)]
    s["_card"] = (min(starts), max(ends))
    if s["_card"][1] > shot_len + 0.01:
        fail(f"{where}: the text card runs past the end of the shot ({shot_len:.2f} s).")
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


def total_length(sb: dict) -> float:
    """The video's length: the shots' lengths, less the overlap of each crossfade."""
    shots = sb["shots"]
    return (sum((s["_out"] - s["_in"]) / s["_speed"] for s in shots)
            - sum(s["_trans_s"] for s in shots if s["_trans"] == "crossfade"))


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
    length = (s["_out"] - s["_in"]) / s["_speed"]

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
                      s.get("_colour"), look, bool(s.get("stabilise")),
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
    vf = (pre + f"setpts=(PTS-STARTPTS)/{s['_speed']},fps={fps},"
          f"scale={w}:{h}:force_original_aspect_ratio=increase,"
          f"crop={w}:{h}:(iw-{w})*{s['_focus']}:(ih-{h})*{s['_focus']},"
          f"setsar=1,format=yuv420p")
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


def loudness_filter(joined: Path, fades: str) -> str:
    """Two-pass loudness: measure first, then set it exactly (linear, so no pumping)."""
    res = run(["ffmpeg", "-hide_banner", "-i", str(joined), "-vn",
               "-af", f"{fades}loudnorm={LOUDNESS}:print_format=json", "-f", "null", "-"])
    # loudnorm prints its measurements as JSON at the end of the log.
    m = json.loads(res.stderr[res.stderr.rindex("{"):res.stderr.rindex("}") + 1])
    if float(m["input_i"]) < -70:
        # Silence (or nearly): there is nothing to set the loudness of.
        return fades.rstrip(",") or "anull"
    return (f"{fades}loudnorm={LOUDNESS}:measured_I={m['input_i']}:measured_TP={m['input_tp']}"
            f":measured_LRA={m['input_lra']}:measured_thresh={m['input_thresh']}"
            f":offset={m['target_offset']}:linear=true")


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
            t += (prev["_out"] - prev["_in"]) / prev["_speed"]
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

    run(["ffmpeg", "-y", "-v", "error", "-i", str(joined),
         "-af", loudness_filter(joined, fades) + ",aresample=48000",
         "-c:v", "copy", "-c:a", "aac", "-b:a", "384k",
         # faststart puts the index at the front, so platforms can start playing sooner.
         "-movflags", "+faststart", str(target)])


def contact_sheet(pieces: list, shots: list, target: Path, work: Path) -> None:
    """One still from the middle of each shot, in a grid, in shot order."""
    stills = []
    for p, s in zip(pieces, shots):
        # The middle of the text card if the shot has one, so the still shows it;
        # otherwise the middle of the shot.
        mid = sum(s["_card"]) / 2 if s.get("_card") else (s["_out"] - s["_in"]) / s["_speed"] / 2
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
        else:
            target = out / f"{slug}-{name}-DRAFT.mp4"
            assemble(pieces, sb, total, target, work, mode)
            sheet = out / f"{slug}-{name}-DRAFT-contact-sheet.png"
            contact_sheet(pieces, sb["shots"], sheet, work)
            print(f"  -> {target.relative_to(folder)}")
            print(f"  -> {sheet.relative_to(folder)} (each still labelled with its shot id)")

    if not final:
        print("Draft only. Approve the storyboard (approval.status: approved, approved_on: date) "
              "for the full render.")


if __name__ == "__main__":
    main()
