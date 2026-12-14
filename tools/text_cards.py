"""Draw a shot's text card (and logo) as a see-through PNG the size of the frame.

make_video.py lays the PNG over the shot with ffmpeg, fading it in and out (decision R5).
Everything is drawn on a 1080 px-wide frame and then scaled, so a 540p draft looks
exactly like the full render, only smaller.

Layout (decision R7, from DESIGN_RULES.md and PLATFORMS.md):
  - one solid panel in the brand's panel colour, sized to its text, left-aligned at 60 px
  - the panel's bottom edge sits just above the platform's bottom button area
  - its width stops short of the right-hand button column, and long lines wrap
  - first line in the headline face at 72 px; further lines in the body face at 52 px
  - 40 px padding; an optional highlight strand under one word, in the accent colour
  - position: lower (default), upper (just below the top button area) or centre
  - an optional logo on its own panel: top-left (default), top-right, or above-card
"""

import math
from pathlib import Path

import yaml
from PIL import Image, ImageDraw, ImageFont

from common import REPO, fail, load_platforms

BASE_W = 1080          # every card is drawn at this width, then scaled
MARGIN = 60            # DESIGN_RULES.md section 5
PAD = 40               # space inside the panel
GAP = 20               # between the logo panel and the text panel
HEADLINE_PX = 72       # DESIGN_RULES.md section 3: headlines 72-120
BODY_PX = 52           # body text 48-64
LINE_GAP = 14          # between lines inside a card
LOGO_W = 420           # logo width on its panel


def hex_rgb(h: str) -> tuple:
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def load_brand(name: str) -> dict:
    """The brand's machine-readable values (brands/<brand>.yaml)."""
    path = REPO / "brands" / f"{name}.yaml"
    if not path.exists():
        fail(f"no {path.relative_to(REPO)}; text cards need the brand's colours and fonts.")
    return yaml.safe_load(path.read_text())


def areas(platforms: list, ratio: str) -> dict:
    """Space to keep clear on each side for these outputs (they share one ratio).

    In 9:16, each platform's button areas apply and the largest figure on each side
    wins (PLATFORMS.md). Elsewhere, and never less than, the design-rule margin.
    """
    out = {k: MARGIN for k in ("top", "bottom", "left", "right")}
    out["right_from_y"] = 0          # the right-hand area starts this far down
    if ratio == "9:16":
        froms = []
        for p in platforms:
            a = load_platforms()["platforms"][p].get("button_areas") or {}
            for k in ("top", "bottom", "left", "right"):
                out[k] = max(out[k], a.get(k, 0))
            if "right_from_y" in a:
                froms.append(a["right_from_y"])
        # The highest starting point of any platform's right-hand buttons wins.
        out["right_from_y"] = min(froms) if froms else 0
    return out


def wrap(draw, text: str, font, max_w: int) -> list:
    """Break text into lines no wider than max_w, at spaces."""
    lines, line = [], ""
    for word in text.split():
        trial = f"{line} {word}".strip()
        if draw.textlength(trial, font=font) <= max_w or not line:
            line = trial
        else:
            lines.append(line)
            line = word
    lines.append(line)
    return lines


def draw_card(items: list, logo: str, logo_pos: str, brand_name: str, platforms: list,
              ratio: str, size: tuple) -> Image.Image:
    """Return an RGBA image of the full frame, transparent except for the card."""
    brand = load_brand(brand_name)
    w_out, h_out = size
    scale = w_out / BASE_W if ratio != "16:9" else w_out / 1920
    W = BASE_W if ratio != "16:9" else 1920
    H = round(h_out / scale)
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)

    panel = hex_rgb(brand["colours"]["panel"]) + (255,)   # solid, never see-through
    text_c = hex_rgb(brand["colours"]["text"])
    accent = hex_rgb(brand["colours"]["accent"])
    head_f = ImageFont.truetype(str(REPO / brand["fonts"]["headline"]), HEADLINE_PX)
    body_f = ImageFont.truetype(str(REPO / brand["fonts"]["body"]), BODY_PX)

    a = areas(platforms, ratio)
    max_text_w = W - a["left"] - a["right"] - 2 * PAD

    # Lay out the lines: the first item is the headline, the rest are body text.
    rows = []   # (text, font, highlight word or None)
    for n, it in enumerate(items):
        font = head_f if n == 0 else body_f
        for line in wrap(d, it["words"], font, max_text_w):
            rows.append((line, font, it.get("highlight")))

    heights = [f.getbbox("Hg")[3] for _, f, _ in rows]
    text_h = sum(heights) + LINE_GAP * (len(rows) - 1)
    text_w = max(d.textlength(t, font=f) for t, f, _ in rows)
    has_strand = any(h for _, _, h in rows)
    card_h = text_h + 2 * PAD + (18 if has_strand else 0)
    x0 = a["left"]
    x1 = x0 + text_w + 2 * PAD

    # The logo on its own panel (decision L2: top left by default).
    logo_box = None
    if logo:
        logo_img = Image.open(REPO / brand["logo"][logo]).convert("RGBA")
        logo_img = logo_img.resize((LOGO_W, round(logo_img.height * LOGO_W / logo_img.width)))
        lw, lh = LOGO_W + 2 * 24, logo_img.height + 2 * 24
        where = logo_pos or "top-left"
        if where == "top-left":
            logo_box = (a["left"], a["top"], a["left"] + lw, a["top"] + lh)
        elif where == "top-right":
            # Clear of the right-hand buttons only if it ends above where they start.
            right = MARGIN if a["top"] + lh <= a["right_from_y"] else a["right"]
            logo_box = (W - right - lw, a["top"], W - right, a["top"] + lh)
        elif where != "above-card":
            fail(f"logo_position must be top-left, top-right or above-card, got {where!r}.")

    # Where the card sits (EDITING_CRAFT.md and decision R7).
    position = (items[0].get("position") or "lower") if items else "lower"
    if position == "lower":
        y1 = H - a["bottom"]
        y0 = y1 - card_h
    elif position == "upper":
        y0 = (logo_box[3] + GAP) if logo_box else a["top"]
        y1 = y0 + card_h
    elif position == "centre":
        y0 = round((H - card_h) / 2)
        y1 = y0 + card_h
    else:
        fail(f"text position must be lower, upper or centre, got {position!r}.")

    if logo and (logo_pos or "top-left") == "above-card":
        lw, lh = LOGO_W + 2 * 24, logo_img.height + 2 * 24
        logo_box = (x0, y0 - GAP - lh, x0 + lw, y0 - GAP)

    if y0 < a["top"] or y1 > H - a["bottom"]:
        fail("the text card does not fit between the top and bottom button areas; use fewer words.")
    if logo_box and logo_box[1] < a["top"]:
        fail("the logo does not fit below the top button area.")
    if logo_box and not (logo_box[3] + GAP <= y0 or logo_box[1] >= y1 + GAP):
        fail("the logo and the text card overlap; choose another position for one of them.")
    # The card must stay left of the right-hand buttons wherever they reach.
    if y1 > a["right_from_y"] and x1 > W - a["right"]:
        fail("the text card runs under the right-hand buttons; use fewer words.")

    if logo_box:
        d.rectangle(logo_box, fill=panel)
        img.alpha_composite(logo_img, (logo_box[0] + 24, logo_box[1] + 24))
    d.rectangle((x0, y0, x1, y1), fill=panel)

    y = y0 + PAD
    for (line, font, hl), h in zip(rows, heights):
        d.text((x0 + PAD, y), line, font=font, fill=text_c)
        if hl and hl in line.split():
            # The highlight strand: a wavy line of yarn under the word (brand file, Highlight).
            words = line.split()
            idx = words.index(hl)
            before = " ".join(words[:idx]) + (" " if idx else "")
            sx = x0 + PAD + d.textlength(before, font=font)
            sw = d.textlength(hl, font=font)
            sy = y + h + 6
            pts = [(sx + t, sy + 7 * math.sin(t / 22.0)) for t in range(0, int(sw) + 1, 3)]
            d.line(pts, fill=accent, width=9, joint="curve")
        y += h + LINE_GAP

    return img.resize((w_out, h_out), Image.LANCZOS)


def card_png(shot: dict, brand: str, platforms: list, ratio: str, size: tuple, out: Path) -> Path:
    """Write the shot's card to `out` and return it."""
    draw_card(shot.get("text") or [], shot.get("logo"), shot.get("logo_position"),
              brand, platforms, ratio, size).save(out)
    return out
