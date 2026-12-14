"""Check a video's renders against its storyboard and the platform figures.

Usage, from ~/video-playbook with the .venv active:

    python tools/check_video.py ~/videos/<brand>/<slug>            # final renders
    python tools/check_video.py ~/videos/<brand>/<slug> --draft    # drafts: length and loudness only

For each output in the storyboard it checks the matching file in out/ and prints one
line per check: PASS, WARN or FAIL, with what was measured and the limit (decision C3).
The same report is saved next to the file as <file>-check.txt. It exits with code 1
if anything failed, so a script can stop before a failed file is exported.

This first version checks frame size, length, file size by upload route and loudness.
Where make_video.py made a smaller upload file (<file>-upload.mp4) because the master
was over its route's limit, the upload file is the one checked: it is what gets posted.
Button areas, caption contrast and the music licence come in milestone 11.
"""

import argparse
import datetime
import re
import subprocess
import sys
from pathlib import Path

from common import check_ffmpeg, load_platforms
from make_video import load, approved, total_length

PLATFORMS = load_platforms()
VERTICAL = {"9:16", "1:1", "4:5"}  # YouTube treats square and taller uploads of 3 minutes or less as Shorts


def probe(path: Path) -> dict:
    """Frame size and duration of a render."""
    out = subprocess.run(
        ["ffprobe", "-v", "error", "-select_streams", "v:0",
         "-show_entries", "stream=width,height:format=duration", "-of", "csv=p=0:s=,", str(path)],
        capture_output=True, text=True, check=True,
    ).stdout.split()
    # ffprobe prints the stream line (width,height) and then the format line (duration).
    w, h = out[0].split(",")[:2]
    return {"width": int(w), "height": int(h), "duration": float(out[1].strip(","))}


def loudness(path: Path) -> dict:
    """Integrated loudness (LUFS) and true peak (dBTP), measured by ffmpeg's ebur128 filter."""
    log = subprocess.run(
        ["ffmpeg", "-hide_banner", "-nostats", "-i", str(path), "-vn",
         "-af", "ebur128=peak=true", "-f", "null", "-"],
        capture_output=True, text=True,
    ).stderr
    # The summary at the end of the log has "I: -14.1 LUFS" and, under "True peak:",
    # "Peak: -1.2 dBFS". Only the summary is read, so the last match is used.
    i = re.findall(r"^\s*I:\s+(-?[\d.]+|-inf) LUFS", log, re.M)
    tp = re.findall(r"True peak:\s*\n\s*Peak:\s+(-?[\d.]+|-inf)", log)
    to_num = lambda v: float("-inf") if v == "-inf" else float(v)
    return {"i": to_num(i[-1]) if i else None, "tp": to_num(tp[-1]) if tp else None}


def check(path: Path, output: dict, total: float, draft: bool) -> list:
    """All checks for one file. Each result is (status, check name, detail)."""
    res = []
    if not path.exists():
        return [("FAIL", "file", f"{path.name} not found; run make_video.py first")]

    info = probe(path)
    plat = PLATFORMS["platforms"][output["platform"]]

    # Frame size: the master size for the output's ratio (finals only, decision C4).
    if not draft:
        want = tuple(PLATFORMS["masters"]["sizes"][output["ratio"]])
        got = (info["width"], info["height"])
        res.append(("PASS" if got == want else "FAIL", "frame size",
                    f"{got[0]} x {got[1]} (needs {want[0]} x {want[1]})"))

    # Length: matches the storyboard, and within the platform's maximum.
    d = info["duration"]
    res.append(("PASS" if abs(d - total) <= 0.1 else "FAIL", "length vs storyboard",
                f"{d:.2f} s (storyboard {total:.2f} s)"))
    # The maximum is either one number for every upload route, or a list by route.
    route = output.get("route")
    limit = plat.get("max_length_s")
    if isinstance(limit, dict):
        limit = limit.get(route, limit.get("any", "unknown"))
    if limit is None:
        res.append(("PASS", "length vs platform", f"{d:.2f} s (no maximum)"))
    elif limit == "unknown":
        res.append(("WARN", "length vs platform", f"{d:.2f} s; no maximum known for route {route!r}"))
    else:
        res.append(("PASS" if d <= limit else "FAIL", "length vs platform",
                    f"{d:.2f} s (maximum {limit} s, route {route})"))
    if output["platform"] == "youtube" and output["ratio"] in VERTICAL and d <= 180:
        res.append(("WARN", "YouTube Short", "square or vertical and 3 minutes or less: "
                    "YouTube will treat this as a Short"))

    # File size by upload route (finals only).
    if not draft:
        limits = plat.get("file_limit_mb") or {}
        mb = path.stat().st_size / 1e6
        cap = limits.get(route, limits.get("any"))
        if not limits:
            res.append(("PASS", "file size", f"{mb:.1f} MB (no limit)"))
        elif cap is None:
            res.append(("WARN", "file size", f"{mb:.1f} MB; no limit known for route {route!r}"))
        else:
            res.append(("PASS" if mb <= cap else "FAIL", "file size",
                        f"{mb:.1f} MB (limit {cap} MB, route {route})"))

    # Loudness (decision C1).
    L = PLATFORMS["loudness"]
    m = loudness(path)
    if m["i"] is None or m["i"] <= -70:   # ebur128 reports -70 LUFS for silence
        res.append(("WARN", "loudness", "no sound measured"))
    else:
        lo, hi = L["integrated_lufs"] - L["tolerance_lu"], L["integrated_lufs"] + L["tolerance_lu"]
        res.append(("PASS" if lo <= m["i"] <= hi else "FAIL", "loudness",
                    f"{m['i']:.1f} LUFS (needs {lo} to {hi})"))
        res.append(("PASS" if m["tp"] <= L["true_peak_max_dbtp"] else "FAIL", "true peak",
                    f"{m['tp']:.1f} dBTP (maximum {L['true_peak_max_dbtp']})"))
    return res


def main() -> None:
    parser = argparse.ArgumentParser(description="Check a video's renders.")
    parser.add_argument("folder", type=Path, help="The video folder, ~/videos/<brand>/<slug>")
    parser.add_argument("--draft", action="store_true", help="Check the drafts (length and loudness only)")
    args = parser.parse_args()

    folder = args.folder.expanduser().absolute()
    check_ffmpeg()
    sb = load(folder)
    slug = folder.name
    total = total_length(sb)

    if not args.draft and not approved(sb):
        print("The storyboard is not approved, so there are no final renders to check. "
              "Use --draft to check the drafts.")
        sys.exit(1)

    failed = False
    for o in sb["video"]["outputs"]:
        name = o["ratio"].replace(":", "x")
        path = folder / "out" / (f"{slug}-{name}-DRAFT.mp4" if args.draft
                                 else f"{slug}-{o['platform']}-{name}.mp4")
        upload = path.with_name(path.stem + "-upload.mp4")
        if not args.draft and upload.exists():
            path = upload
        lines = [f"{path.name}: {o['platform']}, {o['ratio']}, route {o.get('route')}"
                 + (" (draft)" if args.draft else ""),
                 f"Checked {datetime.datetime.now():%Y-%m-%d %H:%M}"]
        for status, what, detail in check(path, o, total, args.draft):
            lines.append(f"  {status:4}  {what:22} {detail}")
            failed |= status == "FAIL"
        report = "\n".join(lines)
        print(report + "\n")
        if path.exists():
            path.with_name(path.stem + "-check.txt").write_text(report + "\n")

    print("Result: FAIL" if failed else "Result: PASS")
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
