"""Colour match and brand look (EDITING_CRAFT.md section 6, decisions C1 and C2).

Matching is measured on neutral pixels only: near-white and grey areas such as her white
hijabs, tables and walls. Product colours are never measured, so they are never pushed
towards grey. The correction is capped, so a mis-measured shot cannot be ruined.
"""

import io
import subprocess
from pathlib import Path

from PIL import Image, ImageChops, ImageStat

from common import fail

SAMPLES = 12          # frames measured per shot
NEUTRAL_CHROMA = 20   # a pixel counts as neutral when U and V are within this of 128
NEUTRAL_MIN_Y = 100   # ...and it is not in shadow
MAX_Y_SHIFT = 25      # cap on the brightness change, in Y points (0-255)
MAX_UV_SHIFT = 6      # cap on the white-balance change, in U and V points
MAX_SATURATION = 1.10 # the brand look may not push saturation further (decision C2)


def _frames(path: Path, start: float, end: float):
    """Yield SAMPLES frames spread evenly from start to end, small, as Pillow images.

    Each frame is fetched with its own quick seek, which is much faster than decoding
    the whole section.
    """
    step = (end - start) / SAMPLES
    for k in range(SAMPLES):
        t = start + step * (k + 0.5)
        png = subprocess.run(
            ["ffmpeg", "-v", "error", "-ss", f"{t:.3f}", "-i", str(path), "-frames:v", "1",
             "-vf", "scale=320:-2", "-f", "image2pipe", "-vcodec", "png", "-"],
            capture_output=True, check=True,
        ).stdout
        if png:
            yield Image.open(io.BytesIO(png)).convert("RGB")


def neutral_stats(path: Path, start: float, end: float) -> dict:
    """Average Y, U and V of the neutral pixels in a clip section."""
    sums, count = [0.0, 0.0, 0.0], 0
    for img in _frames(path, start, end):
        y, u, v = img.convert("YCbCr").split()
        # Masks: 255 where a condition holds. Pillow's point() maps each pixel value.
        near = lambda ch: ch.point(lambda x: 255 if abs(x - 128) <= NEUTRAL_CHROMA else 0)
        bright = y.point(lambda x: 255 if x >= NEUTRAL_MIN_Y else 0)
        mask = ImageChops.multiply(ImageChops.multiply(near(u), near(v)), bright).convert("L")
        n = sum(mask.histogram()[255:])
        if n == 0:
            continue
        for k, ch in enumerate((y, u, v)):
            sums[k] += ImageStat.Stat(ch, mask).mean[0] * n
        count += n
    if count == 0:
        return None
    return {"y": sums[0] / count, "u": sums[1] / count, "v": sums[2] / count, "pixels": count}


def correction(shot: dict, ref: dict) -> dict:
    """Capped correction that brings the shot's neutrals to the reference's."""
    clamp = lambda x, lim: max(-lim, min(lim, x))
    dy = clamp(ref["y"] - shot["y"], MAX_Y_SHIFT)
    return {"gain": (shot["y"] + dy) / shot["y"],
            "du": clamp(ref["u"] - shot["u"], MAX_UV_SHIFT),
            "dv": clamp(ref["v"] - shot["v"], MAX_UV_SHIFT),
            "dy": dy}


def match_filter(c: dict) -> str:
    """ffmpeg filter: brightness as a gain on Y (so blacks stay black), white balance as
    small offsets on U and V."""
    return (f"lutyuv=y='clipval*{c['gain']:.4f}'"
            f":u='clipval+({c['du']:.2f})':v='clipval+({c['dv']:.2f})'")


def look_filter(look: dict) -> str:
    """The brand's light finishing grade."""
    sat = float(look.get("saturation", 1))
    if sat > MAX_SATURATION:
        fail(f"brand look saturation {sat} is above {MAX_SATURATION} (decision C2).")
    return f"eq=contrast={float(look.get('contrast', 1))}:saturation={sat}"
