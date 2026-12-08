#!/usr/bin/env python3
"""Launcher-hub artwork for Project Pyrrhus (RecompLauncher's developer hub): cover, backdrop, logo and icon.

An extension of tools/release/installer_art.py (same palette D8, same Rajdhani fonts and pins, same wordmark, tag,
hazard stripes, HUD brackets and scanlines; imported from it, not copied). It lives in its own file so that adding it
does not change installer_art.py's hash, which installer/art/art.json pins (an edit there would make the committed
installer art "stale" without any pixel changing). Everything is drawn from shapes, gradients and text: an original
scene of an industrial skyline with arc towers, storm clouds, lightning and embers. No figures, helmets, game logo,
box art, screenshots or any mark of the game's owners; "Killzone 2 PC port" is plain text and "Unofficial fan
project" is on the cover and the backdrop. No game data. Needs Pillow (the .#re shell).

    python3 tools/release/hub_art.py --hub OUT_DIR [--variant storm|ember|all] [--sheet SHEET.png]
    python3 tools/release/hub_art.py --hub OUT_DIR --stand-in-fonts   # Pillow's built-in font (host test only)
    python3 tools/release/hub_art.py --publish   # the chosen variant -> public/assets/hub/ + installer/art/hub.json
    python3 tools/release/hub_art.py --check     # exit 1 when a published file is missing, changed or stale
    python3 tools/release/installer_art.py --fetch-fonts              # the fonts (shared with the installer art)

Outputs (OUT_DIR/<variant>/): cover.png 600x900 (RGB), backdrop.png 1920x620 (RGB), logo.png 1600x240 (RGBA,
transparent background), icon.png 512x512 (RGB); OUT_DIR/hub.json (sizes and SHA-256 of every file, of this script,
of installer_art.py and of the fonts; Pillow/FreeType versions). --sheet writes a contact sheet of every variant
(not shipped). Deterministic: a fixed LCG seeds every scene (no random module, no time); same scripts + fonts +
Pillow = same bytes. --hub never writes into installer/art or public/ (drafts).
Published (--publish; the storm variant, chosen 2026-12-02): public/assets/hub/ (exported as assets/hub/) holds
cover.png, backdrop.png, logo.png, icon.png and the site hero's text-free backdrop-plain.png (1920x620) +
backdrop-plain@2x.png (3840x1240; same scene, no frame, tag, title or tagline); installer/art/hub.json pins them
(SHA-256, this script's and installer_art.py's hashes, fonts, Pillow/FreeType/zlib). --check: files vs hub.json, a stale
generator, the 2 MB limit of the public export, and a fresh render that must be byte-identical; it fails (rc 1) without
Pillow, the fonts or the recorded library versions (--allow-skip: hashes only, a host without them; never in CI).

Layout grid (GRID, final pixels; shared with Project Helghast so the two listings line up): titles in Rajdhani Bold,
labels in Rajdhani Medium; y values are the top of the caps (baseline = top + cap height).
"""
import argparse
import hashlib
import io
import json
import math
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import installer_art as art  # noqa: E402

ROOT = art.ROOT
HUB_SIZES = {"cover.png": (600, 900), "backdrop.png": (1920, 620), "logo.png": (1600, 240), "icon.png": (512, 512)}
VARIANT_NAMES = ("storm", "ember")
UNOFFICIAL = "UNOFFICIAL FAN PROJECT"
TAGLINE = "Killzone 2 PC port"

# The layout grid, in final pixels. margin = the frame line's inset, brackets = the HUD corners' inset, safe = the box
# every mark stays inside (x0, y0, x1, y1). tag = the "Unofficial fan project" box's top-left and its cap height.
# title = the stacked wordmark (PROJECT over PYRRHUS): top-left, cap height of each line, gap between the lines, max
# width; logo box = (x, y, w, h) of the title. rule = the orange line under the title (y, thickness). tagline = top
# and cap height. band = the hazard stripes (x0, y0, x1, y1). horizon = the skyline's ground line.
GRID = {
    "cover.png": {"margin": 24, "brackets": 14, "bracket_len": 72, "safe": (40, 40, 560, 860),
                  "tag": (40, 562, 14), "title": (40, 610, 64, 14, 520), "rule": (762, 4), "tagline": (782, 18),
                  "band": (40, 828, 560, 844), "horizon": 540},
    "backdrop.png": {"margin": 16, "brackets": 8, "bracket_len": 96, "safe": (96, 64, 1824, 556),
                     "tag": (96, 96, 16), "title": (96, 150, 92, 20, 764), "rule": (380, 4), "tagline": (402, 26),
                     "band": (96, 580, 1824, 594), "horizon": 460},
    "icon.png": {"margin": 0, "brackets": 10, "bracket_len": 120, "safe": (32, 32, 480, 480),
                 "band": (32, 448, 480, 476), "horizon": 420},
    "logo.png": {"pad": 40, "cap": 160, "safe": (40, 40, 1560, 200)},
}
TITLE_TRACK = 0.06   # the wordmark's letter spacing (em), as installer_art.wordmark
LABEL_TRACK = 0.08


def logo_box(slot):
    """(x, y, w, h) of the title area in `slot`: max width, two caps plus the gap."""
    x, y, cap, gap, w = GRID[slot]["title"]
    return x, y, w, 2 * cap + gap


# ------------------------------------------------------------------------------------------------------ colours
def mix(a, b, t):
    return tuple(round(x + (y - x) * t) for x, y in zip(a, b))


def C(name):
    return art.rgb(name)


def variant(name):
    """Sky and silhouette colours, every one a blend of palette colours. storm: a cold night sky lit by the arcs,
    fires on the horizon; ember: a rust dusk sky, the arcs the only blue."""
    bg, glow, line, orange, arc = C("bg"), C("glow"), C("line"), C("orange"), C("arc")
    if name == "storm":
        return {"top": mix(bg, arc, 0.06), "mid": mix(bg, arc, 0.22), "horizon": mix(mix(bg, arc, 0.3), orange, 0.3),
                "cloud": mix(bg, arc, 0.32), "lit": mix(bg, C("arc-hi"), 0.6), "far": mix(bg, arc, 0.16),
                "near": bg, "fire": mix(orange, bg, 0.2)}
    if name == "ember":
        return {"top": mix(bg, glow, 0.5), "mid": mix(glow, orange, 0.25), "horizon": mix(orange, C("orange-hi"), 0.3),
                "cloud": mix(glow, line, 0.6), "lit": mix(line, arc, 0.5), "far": mix(glow, line, 0.5),
                "near": bg, "fire": C("orange-hi")}
    raise ValueError(f"unknown variant {name}")


class Rng:
    """Numerical Recipes' 32-bit LCG: the same numbers on every platform and Python version."""

    def __init__(self, seed):
        self.s = seed & 0xFFFFFFFF

    def next(self):
        self.s = (self.s * 1664525 + 1013904223) & 0xFFFFFFFF
        return self.s / 4294967296.0

    def uni(self, a, b):
        return a + (b - a) * self.next()


# ------------------------------------------------------------------------------------------------------- scene
def solid(size, col):
    from PIL import Image
    return Image.new("RGB", size, col)


def paint(img, col, mask, scale=1.0):
    """Lay `col` over img through an L mask (scaled)."""
    from PIL import Image
    if scale != 1.0:
        mask = mask.point(lambda v: round(v * scale))
    return Image.composite(solid(img.size, col), img, mask)


def sky(W, H, hz, cols):
    """Vertical gradient top -> mid -> horizon down to the horizon line; the near ground below it."""
    from PIL import ImageDraw
    img = solid((W, H), cols["near"])
    d = ImageDraw.Draw(img)
    for y in range(hz):
        t = y / max(1, hz - 1)
        c = mix(cols["top"], cols["mid"], t / 0.6) if t < 0.6 else mix(cols["mid"], cols["horizon"],
                                                                       ((t - 0.6) / 0.4) ** 1.6)
        d.line((0, y, W - 1, y), fill=c)
    return img


def clouds(img, rng, hz, cols, n, lit_points, lit_r):
    """Layered storm clouds (blurred ellipses), lit in arc blue around the lightning's origins."""
    from PIL import Image, ImageChops, ImageDraw, ImageFilter
    W, H = img.size
    m = Image.new("L", (W, H), 0)
    d = ImageDraw.Draw(m)
    for _ in range(n):
        cx = rng.uni(-0.1, 1.1) * W
        cy = hz * 0.8 * rng.next() ** 1.5
        rx = rng.uni(0.12, 0.34) * max(W, hz)
        ry = rx * rng.uni(0.10, 0.22)
        d.ellipse((cx - rx, cy - ry, cx + rx, cy + ry), fill=round(rng.uni(80, 230)))
    m = m.filter(ImageFilter.GaussianBlur(max(W, hz) * 0.012))
    img = paint(img, cols["cloud"], m, 0.85)
    lm = Image.new("L", (W, H), 0)
    ld = ImageDraw.Draw(lm)
    for (x, y) in lit_points:
        ld.ellipse((x - lit_r, y - lit_r * 0.6, x + lit_r, y + lit_r * 0.6), fill=255)
    lm = lm.filter(ImageFilter.GaussianBlur(lit_r * 0.5))
    return paint(img, cols["lit"], ImageChops.multiply(m, lm))


def fire_glow(img, spots, col, strength=0.7):
    """Soft fire light on the horizon: blurred ellipses (x, y, rx, ry)."""
    from PIL import Image, ImageDraw, ImageFilter
    m = Image.new("L", img.size, 0)
    d = ImageDraw.Draw(m)
    for x, y, rx, ry in spots:
        d.ellipse((x - rx, y - ry, x + rx, y + ry), fill=255)
    m = m.filter(ImageFilter.GaussianBlur(max(r for _, _, r, _ in spots) * 0.45))
    return paint(img, col, m, strength)


def skyline(d, rng, x0, x1, hz, unit, col, hmin, hmax, cap=None, windows=None):
    """Industrial blocks along the horizon: stepped roofs, stacks, tanks, gantries. cap(x) -> max height there.
    windows: (draw, colour, size) for tiny lit windows (near layer only)."""
    x = x0 - rng.uni(0, 0.05) * unit
    while x < x1:
        bw = rng.uni(0.05, 0.14) * unit
        h = rng.uni(hmin, hmax) * unit
        if cap:
            h = min(h, cap(x + bw / 2))
        top = hz - h
        d.rectangle((x, top, x + bw, hz + 2), fill=col)
        r = rng.next()
        if r < 0.3:     # a stepped roof
            d.rectangle((x + bw * 0.2, top - h * 0.18, x + bw * 0.75, top), fill=col)
        elif r < 0.55:  # a smoke stack
            sx = x + bw * rng.uni(0.15, 0.7)
            sh = h * rng.uni(0.45, 0.9)
            if cap:
                sh = min(sh, max(0.0, cap(sx) - h))
            sw = max(2.0, bw * 0.12)
            d.rectangle((sx, top - sh, sx + sw, top), fill=col)
            d.rectangle((sx - sw * 0.3, top - sh, sx + sw * 1.3, top - sh + sw * 0.6), fill=col)
        elif r < 0.75:  # a dome tank
            d.ellipse((x + bw * 0.05, top - bw * 0.35, x + bw * 0.95, top + bw * 0.35), fill=col)
        elif r < 0.9:   # a gantry: a raised deck on legs
            g = h * 0.35
            if not cap or cap(x + bw / 2) > h + g:
                d.rectangle((x - bw * 0.3, top - g, x + bw * 1.3, top - g + max(2.0, unit * 0.008)), fill=col)
                for lx in (x - bw * 0.25, x + bw * 1.2):
                    d.rectangle((lx, top - g, lx + max(2.0, unit * 0.006), hz), fill=col)
        if windows:
            wd, wc, ws = windows
            for _ in range(int(h * bw / (unit * unit) * 220)):
                if rng.next() < 0.35:
                    wx, wy = rng.uni(x + ws, x + bw - 2 * ws), rng.uni(top + ws, hz - 2 * ws)
                    wd.rectangle((wx, wy, wx + ws, wy + ws * 0.7), fill=wc)
        x += bw + rng.uni(-0.01, 0.03) * unit


def arc_tower(d, glow, cx, hz, top, w, col):
    """An arc tower: a tapering lattice mast, two cross-arms, a coil ring and a glowing tip. -> the tip (x, y)."""
    h = hz - top
    lw = max(2, round(w * 0.06))
    neck = top + h * 0.22
    # two legs and the X bracing between them
    legs = [((cx - w / 2, hz), (cx - w * 0.08, neck)), ((cx + w / 2, hz), (cx + w * 0.08, neck))]
    for a, b in legs:
        d.line((a, b), fill=col, width=lw * 2)
    steps = 7
    for i in range(steps):
        t0, t1 = i / steps, (i + 1) / steps
        def at(t, s):
            return (cx + s * (w / 2 + (w * 0.08 - w / 2) * t), hz + (neck - hz) * t)
        d.line((at(t0, -1), at(t1, 1)), fill=col, width=lw)
        d.line((at(t0, 1), at(t1, -1)), fill=col, width=lw)
        d.line((at(t1, -1), at(t1, 1)), fill=col, width=lw)
    # the mast, cross-arms, coil ring and tip
    d.rectangle((cx - w * 0.05, top + h * 0.06, cx + w * 0.05, neck + lw), fill=col)
    for k, (yy, aw) in enumerate(((neck, 0.62), (top + h * 0.13, 0.42))):
        d.rectangle((cx - w * aw, yy - lw, cx + w * aw, yy + lw), fill=col)
        for s in (-1, 1):
            d.rectangle((cx + s * w * aw - lw * 1.5, yy - lw * 4, cx + s * w * aw + lw * 1.5, yy + lw), fill=col)
    ry = w * 0.12
    d.ellipse((cx - w * 0.34, top + h * 0.06 - ry, cx + w * 0.34, top + h * 0.06 + ry), outline=col,
              width=lw * 2)
    tip = (cx, top)
    d.ellipse((cx - w * 0.11, top - w * 0.11, cx + w * 0.11, top + w * 0.11), fill=col)
    glow.ellipse((cx - w * 0.5, top - w * 0.5, cx + w * 0.5, top + w * 0.5), fill=255)
    return tip


def zap(rng, p0, p1, rough, depth):
    """A lightning path from p0 to p1 by midpoint displacement (deterministic: rng)."""
    pts = [p0, p1]
    for _ in range(depth):
        out = [pts[0]]
        for a, b in zip(pts, pts[1:]):
            dx, dy = b[0] - a[0], b[1] - a[1]
            ln = math.hypot(dx, dy) or 1.0
            off = rng.uni(-1, 1) * rough * ln
            out += [((a[0] + b[0]) / 2 - dy / ln * off, (a[1] + b[1]) / 2 + dx / ln * off), b]
        pts = out
    return pts


def lightning(img, rng, bolts, width):
    """bolts: [(p0, p1, rough)]; each gets two or three branches. Halo, arc-blue body, arc-hi core."""
    from PIL import Image, ImageDraw, ImageFilter
    W, H = img.size
    paths = []
    for p0, p1, rough in bolts:
        main = zap(rng, p0, p1, rough, 6)
        paths.append((main, 1.0))
        ln = math.hypot(p1[0] - p0[0], p1[1] - p0[1])
        for _ in range(2 + int(rng.next() * 2)):
            s = main[int(rng.uni(0.15, 0.6) * len(main))]
            e = (s[0] + rng.uni(-0.35, 0.35) * ln, s[1] + rng.uni(0.12, 0.3) * ln)
            paths.append((zap(rng, s, e, 0.3, 4), 0.45))
    layers = []
    for k in (5.0, 1.8, 0.7):
        m = Image.new("L", (W, H), 0)
        md = ImageDraw.Draw(m)
        for pts, wt in paths:
            md.line(pts, fill=255, width=max(1, round(width * k * wt)), joint="curve")
        layers.append(m)
    halo = layers[0].filter(ImageFilter.GaussianBlur(width * 4))
    img = paint(img, C("arc"), halo, 0.75)
    img = paint(img, C("arc"), layers[1])
    return paint(img, C("arc-hi"), layers[2])


def embers(img, rng, n, area, size):
    """Sparks drifting up from the fires: short slanted streaks, a soft glow and a bright core."""
    from PIL import Image, ImageDraw, ImageFilter
    x0, y0, x1, y1 = area
    m = Image.new("L", img.size, 0)
    c = Image.new("L", img.size, 0)
    md, cd = ImageDraw.Draw(m), ImageDraw.Draw(c)
    for _ in range(n):
        x, y = rng.uni(x0, x1), y0 + (y1 - y0) * rng.next() ** 0.6
        s = size * rng.uni(0.5, 1.4)
        dx, dy = s * rng.uni(0.5, 2.0), -s * rng.uni(1.0, 3.0)
        md.line((x, y, x + dx, y + dy), fill=255, width=max(1, round(s * 1.2)))
        cd.line((x, y, x + dx * 0.6, y + dy * 0.6), fill=round(rng.uni(140, 255)), width=max(1, round(s * 0.5)))
    img = paint(img, C("orange"), m.filter(ImageFilter.GaussianBlur(size * 1.2)), 0.9)
    return paint(img, C("orange-hi"), c)


def frame(d, slot, ss, W, H):
    g = GRID[slot]
    m = g["margin"] * ss
    if m:
        d.rectangle((m, m, W - m - 1, H - m - 1), outline=C("line"), width=max(1, ss * 2))
    b = g["brackets"] * ss
    art.brackets(d, b, b, W - b - 1, H - b - 1, g["bracket_len"] * ss, max(1, round(ss * 4)), C("orange-hi"))


def band(img, slot, ss):
    x0, y0, x1, y1 = (v * ss for v in GRID[slot]["band"])
    img.paste(art.stripes(x1 - x0, y1 - y0, round((y1 - y0) * 1.8), C("orange"), C("bg")), (x0, y0))


def label_tag(d, fonts, x, y, cap, max_w, text):
    """The orange tag (dark text) in the label face (Rajdhani Medium); -> (w, h)."""
    f, tw, ch = art.fit(fonts, "small", text, max_w, cap, LABEL_TRACK)
    padx, pady = round(0.8 * ch), round(0.5 * ch)
    d.rectangle((x, y - pady, x + tw + 2 * padx, y + ch + pady), fill=C("orange"))
    art.draw_text(d, (x + padx, y), text, f, C("bg"), LABEL_TRACK)
    return tw + 2 * padx, ch + 2 * pady


def text_block(d, fonts, slot, ss):
    """Tag, stacked wordmark, rule, tagline at the grid's places. -> the wordmark's drawn width (drawing px)."""
    g = GRID[slot]
    tx, ty, tcap = g["tag"]
    label_tag(d, fonts, tx * ss, ty * ss, tcap * ss, (g["safe"][2] - tx) * ss, UNOFFICIAL)
    x, y, cap, gap, mw = g["title"]
    f = title_font(fonts, cap * ss, mw * ss)
    ww = max(art.text_w(f, w, TITLE_TRACK) for w in ("PROJECT", "PYRRHUS"))
    art.draw_text(d, (x * ss, y * ss), "PROJECT", f, C("text"), TITLE_TRACK)
    art.draw_text(d, (x * ss, (y + cap + gap) * ss), "PYRRHUS", f, C("orange"), TITLE_TRACK)
    ry, rt = g["rule"]
    d.rectangle((x * ss, ry * ss, x * ss + ww, (ry + rt) * ss - 1), fill=C("orange"))
    gy, gcap = g["tagline"]
    fl, _, _ = art.fit(fonts, "small", TAGLINE, mw * ss, gcap * ss, 0.04)
    art.draw_text(d, (x * ss, gy * ss), TAGLINE, fl, C("text"), 0.04)
    return ww


def title_font(fonts, cap, max_w):
    """The largest Rajdhani Bold whose caps fit `cap` and whose wider line fits max_w (both lines one size)."""
    a = art.fit(fonts, "head", "PROJECT", max_w, cap, TITLE_TRACK)[0]
    b = art.fit(fonts, "head", "PYRRHUS", max_w, cap, TITLE_TRACK)[0]
    return fonts.get("head", min(a.size, b.size))


def darken_left(img, x1, strength):
    """A left-to-right shade (bg) over the text column so the title reads on the sky."""
    from PIL import Image
    W, H = img.size
    g = Image.linear_gradient("L").rotate(-90, expand=True).resize((max(1, x1), H))  # 255 left -> 0 right
    g = g.point(lambda v: round(255 * (v / 255) ** 0.7))
    m = Image.new("L", (W, H), 0)
    m.paste(g, (0, 0))
    return paint(img, C("bg"), m, strength)


def finish(img, w, h):
    from PIL import Image
    return art.scanlines(img.resize((w, h), Image.Resampling.LANCZOS))


# ------------------------------------------------------------------------------------------------------- slots
def cover(fonts, var, seed=2):
    """600x900: storm sky and lightning over the arc towers in the top 60 %, the title below the horizon."""
    from PIL import Image, ImageDraw
    slot, ss = "cover.png", 4
    w, h = HUB_SIZES[slot]
    W, H = w * ss, h * ss
    cols, rng = variant(var), Rng(seed)
    hz = GRID[slot]["horizon"] * ss
    towers = [(0.24, 0.20, 0.085), (0.70, 0.105, 0.11), (0.93, 0.33, 0.06)]   # (x, top, base width) of W/H/W
    tips = [(tx * W, ty * H) for tx, ty, _ in towers]
    img = sky(W, H, hz, cols)
    img = clouds(img, rng, hz, cols, 26, [(0.45 * W, 0.02 * H), (0.05 * W, 0.03 * H)], 0.3 * W)
    img = fire_glow(img, [(0.5 * W, hz, 0.7 * W, 0.08 * H), (0.12 * W, hz, 0.25 * W, 0.05 * H),
                          (0.82 * W, hz, 0.3 * W, 0.06 * H)], cols["fire"], 0.55)
    d = ImageDraw.Draw(img)
    skyline(d, rng, 0, W, hz, H, cols["far"], 0.05, 0.16)
    gl = Image.new("L", (W, H), 0)
    gd = ImageDraw.Draw(gl)
    near = ImageDraw.Draw(img)
    skyline(near, rng, 0, W, hz, H, cols["near"], 0.02, 0.09, windows=(near, mix(C("orange"), C("bg"), 0.3), 2 * ss))
    for (tx, ty, tw) in towers:
        arc_tower(near, gd, tx * W, hz, ty * H, tw * W, cols["near"])
    from PIL import ImageFilter
    img = paint(img, C("arc-hi"), gl.filter(ImageFilter.GaussianBlur(0.03 * W)), 0.8)
    img = lightning(img, rng, [((0.45 * W, 0), tips[1], 0.22), ((0.05 * W, 0.02 * H), tips[0], 0.2),
                               (tips[0], tips[1], 0.16), (tips[1], tips[2], 0.18)], 1.6 * ss)
    img = embers(img, rng, 70, (0, 0.30 * H, W, hz + 0.02 * H), 1.3 * ss)
    d = ImageDraw.Draw(img)
    frame(d, slot, ss, W, H)
    text_block(d, fonts, slot, ss)
    band(img, slot, ss)
    return finish(img, w, h)


def backdrop(fonts, var, seed=3, plain=False, scale=1):
    """1920x620: the title column left over a shaded sky; the towers and lightning on the right two thirds.
    plain=True: the same scene without the frame, tag, title and tagline (the site's hero puts HTML text there);
    scale=2: twice the size (3840x1240), the same scene (ss = drawing pixels per grid pixel)."""
    from PIL import Image, ImageDraw, ImageFilter
    slot, ss = "backdrop.png", {1: 3, 2: 4}[scale]
    w, h = HUB_SIZES[slot]
    W, H = w * ss, h * ss
    cols, rng = variant(var), Rng(seed)
    hz = GRID[slot]["horizon"] * ss
    col_x1 = (GRID[slot]["title"][0] + GRID[slot]["title"][4]) * ss       # the text column's right edge
    towers = [(0.56, 0.17, 0.045), (0.77, 0.06, 0.06), (0.92, 0.30, 0.035), (0.47, 0.42, 0.025)]
    tips = [(tx * W, ty * H) for tx, ty, _ in towers]
    img = sky(W, H, hz, cols)
    img = clouds(img, rng, hz, cols, 40, [(0.62 * W, 0), (0.86 * W, 0)], 0.16 * W)
    img = fire_glow(img, [(0.7 * W, hz, 0.35 * W, 0.12 * H), (0.3 * W, hz, 0.3 * W, 0.08 * H)], cols["fire"], 0.6)
    tline = (GRID[slot]["tagline"][0] + GRID[slot]["tagline"][1] + 14) * ss   # buildings stay below the tagline

    def cap(x):
        return (hz - tline) if x < col_x1 else 10 * H

    d = ImageDraw.Draw(img)
    skyline(d, rng, 0, W, hz, H, cols["far"], 0.05, 0.20, cap=cap)
    gl = Image.new("L", (W, H), 0)
    gd = ImageDraw.Draw(gl)
    skyline(d, rng, 0, W, hz, H, cols["near"], 0.02, 0.10, cap=cap,
            windows=(d, mix(C("orange"), C("bg"), 0.3), 2 * ss))
    for (tx, ty, tw) in towers:
        arc_tower(d, gd, tx * W, hz, ty * H, tw * W, cols["near"])
    img = paint(img, C("arc-hi"), gl.filter(ImageFilter.GaussianBlur(0.012 * W)), 0.8)
    img = lightning(img, rng, [((0.62 * W, 0), tips[0], 0.22), ((0.86 * W, 0), tips[1], 0.2),
                               (tips[0], tips[1], 0.14), (tips[1], tips[2], 0.16), (tips[3], tips[0], 0.18)],
                    1.5 * ss)
    img = embers(img, rng, 120, (0.40 * W, 0.35 * H, W, hz + 0.03 * H), 1.2 * ss)
    img = darken_left(img, round(col_x1 * 1.15), 0.7)
    d = ImageDraw.Draw(img)
    if not plain:
        frame(d, slot, ss, W, H)
        text_block(d, fonts, slot, ss)
    band(img, slot, ss)
    return finish(img, w * scale, h * scale)


def icon(fonts, var, seed=5):
    """512x512: one arc tower against a fire glow, struck by lightning, over the hazard band. Big shapes only, so
    it reads at 64 px; no text."""
    from PIL import Image, ImageDraw, ImageFilter
    slot, ss = "icon.png", 4
    w, h = HUB_SIZES[slot]
    W, H = w * ss, h * ss
    cols, rng = variant(var), Rng(seed)
    hz = GRID[slot]["horizon"] * ss
    img = sky(W, H, hz, cols)
    img = clouds(img, rng, hz, cols, 10, [(0.15 * W, 0)], 0.5 * W)
    img = fire_glow(img, [(0.5 * W, hz, 0.55 * W, 0.30 * H)], cols["fire"], 0.85)
    d = ImageDraw.Draw(img)
    skyline(d, rng, 0, W, hz, H, cols["far"], 0.04, 0.12)
    gl = Image.new("L", (W, H), 0)
    tip = arc_tower(d, ImageDraw.Draw(gl), 0.5 * W, hz, 0.17 * H, 0.36 * W, cols["near"])
    img = paint(img, C("arc-hi"), gl.filter(ImageFilter.GaussianBlur(0.05 * W)), 0.55)
    img = lightning(img, rng, [((0.10 * W, 0), tip, 0.2), ((0.95 * W, 0.04 * H), tip, 0.16)], 4.5 * ss)
    img = embers(img, rng, 14, (0.08 * W, 0.45 * H, 0.92 * W, hz), 3 * ss)
    d = ImageDraw.Draw(img)
    frame(d, slot, ss, W, H)
    band(img, slot, ss)
    return img.resize((w, h), Image.Resampling.LANCZOS)


def logo(fonts, var=None):
    """1600x240 RGBA: PROJECT PYRRHUS on one line (Rajdhani Bold), transparent around it, with a soft dark edge so the
    off-white PROJECT still reads on a light page. Same in every variant."""
    from PIL import Image, ImageDraw, ImageFilter
    slot, ss = "logo.png", 4
    w, h = HUB_SIZES[slot]
    g = GRID[slot]
    pad, cap = g["pad"], g["cap"]
    layer = Image.new("RGBA", (w * ss, h * ss), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    probe = Image.new("RGBA", (w * ss, h * ss), (0, 0, 0, 0))
    ww, ch = art.wordmark(ImageDraw.Draw(probe), fonts, 0, 0, cap * ss, (w - 2 * pad) * ss, one_line=True)
    art.wordmark(d, fonts, round((w * ss - ww) / 2), round((h * ss - ch) / 2), cap * ss, (w - 2 * pad) * ss,
                 one_line=True)
    text = layer.resize((w, h), Image.Resampling.LANCZOS)
    a = text.getchannel("A")
    edge = a.filter(ImageFilter.MaxFilter(9)).filter(ImageFilter.GaussianBlur(3)).point(lambda v: round(v * 0.8))
    shade = Image.new("RGBA", (w, h), C("bg") + (0,))
    shade.putalpha(edge)
    return Image.alpha_composite(shade, text)


SLOTS = {"cover.png": cover, "backdrop.png": backdrop, "logo.png": logo, "icon.png": icon}

# The published set (the storm variant, chosen 2026-12-02): the four hub slots plus the site's text-free
# backdrop at 1x and 2x, in public/assets/hub/ (exported as assets/hub/); the manifest installer/art/hub.json pins them.
PUBLISH_VARIANT = "storm"
PUB_HUB = art.PUBLIC_OUT / "hub"
HUB_MANIFEST = art.OUT / "hub.json"
PUBLISH = {**HUB_SIZES, "backdrop-plain.png": (1920, 620), "backdrop-plain@2x.png": (3840, 1240)}
HUB_MAX_BYTES = 2 * 1024 * 1024   # the public export refuses binary files over 2 MB


def render_publish(fonts):
    """-> {file name: (png bytes, (w, h))}: the published set."""
    out = render_hub(fonts, PUBLISH_VARIANT)
    for name, scale in (("backdrop-plain.png", 1), ("backdrop-plain@2x.png", 2)):
        out[name] = (art.png_bytes(backdrop(fonts, PUBLISH_VARIANT, plain=True, scale=scale)), PUBLISH[name])
    return out


def publish_manifest(files, fonts):
    return {"format": 1, "variant": PUBLISH_VARIANT, "public_dir": "assets/hub",
            "generator_sha256": art.sha256(pathlib.Path(__file__).read_bytes()),
            "installer_art_sha256": art.script_hash(), "fonts_sha256": dict(sorted(fonts.hashes.items())),
            "fonts_source": art.GF, **art.versions(),
            "files": {n: {"size": list(sz), "bytes": len(b), "sha256": art.sha256(b)} for n, (b, sz) in sorted(files.items())}}


def size_problems(files):
    return [f"{n} is {len(b)} bytes, the limit is under {HUB_MAX_BYTES}" for n, (b, _) in sorted(files.items())
            if len(b) >= HUB_MAX_BYTES]


def check_publish(pub_dir, manifest_path, fonts_dir, require_render=True):
    """-> list of problems: the manifest made by these exact scripts, every file present and as pinned, the set
    complete, under the size limit; with the fonts present (same pins, same Pillow/FreeType/zlib) a fresh render is
    byte-identical. require_render (the default; CI and the gates): missing fonts and other library versions are
    problems; False (--allow-skip) checks hashes only."""
    mpath = pathlib.Path(manifest_path)
    if not mpath.is_file():
        return [f"{mpath} missing (run tools/release/hub_art.py --publish)"]
    man = json.loads(mpath.read_text(encoding="utf-8"))
    probs = []
    if man.get("generator_sha256") != art.sha256(pathlib.Path(__file__).read_bytes()):
        probs.append("hub.json was made by another version of hub_art.py: publish again")
    if man.get("installer_art_sha256") != art.script_hash():
        probs.append("hub.json was made with another version of installer_art.py (shared drawing): publish again")
    if set(man.get("files", {})) != set(PUBLISH):
        probs.append(f"hub.json lists {sorted(man.get('files', {}))}, the generator makes {sorted(PUBLISH)}")
    for name, meta in man.get("files", {}).items():
        p = pathlib.Path(pub_dir) / name
        if not p.is_file():
            probs.append(f"{name} missing")
        elif art.sha256(p.read_bytes()) != meta["sha256"]:
            probs.append(f"{name} differs from hub.json (edited by hand? publish again)")
        elif meta["bytes"] >= HUB_MAX_BYTES:
            probs.append(f"{name} is {meta['bytes']} bytes, the limit is under {HUB_MAX_BYTES}")
    if art.missing_fonts(fonts_dir) and require_render:
        probs.append(f"fonts missing in {fonts_dir}: {', '.join(sorted(set(art.missing_fonts(fonts_dir))))} "
                     f"(installer_art.py --fetch-fonts; --allow-skip only on a host without them)")
    if not art.missing_fonts(fonts_dir) or require_render:
        probs += art.version_problems(man, "hub.json")
    if not probs and not art.missing_fonts(fonts_dir):
        fonts = art.Fonts(fonts_dir)
        if fonts.hashes != man.get("fonts_sha256"):
            probs.append("the fonts in --fonts differ from the ones hub.json was made with")
        else:
            for name, (data, _) in render_publish(fonts).items():
                if art.sha256(data) != man["files"][name]["sha256"]:
                    probs.append(f"{name}: a fresh render differs (non-deterministic or stale)")
    return probs


# ------------------------------------------------------------------------------------------------------ outputs
def render_hub(fonts, var):
    """-> {file name: (png bytes, (w, h))} for one variant."""
    out = {}
    for name, fn in SLOTS.items():
        out[name] = (art.png_bytes(fn(fonts, var)), HUB_SIZES[name])
    return out


def manifest(rendered, fonts):
    return {"format": 1, "generator_sha256": art.sha256(pathlib.Path(__file__).read_bytes()),
            "installer_art_sha256": art.script_hash(), "fonts_sha256": dict(sorted(fonts.hashes.items())),
            "stand_in_fonts": fonts.stand_in, **art.versions(), "grid": GRID,
            "variants": {v: {n: {"size": list(sz), "bytes": len(b), "sha256": art.sha256(b)}
                             for n, (b, sz) in sorted(fs.items())} for v, fs in rendered.items()}}


def checker(w, h, cell=16):
    from PIL import Image, ImageDraw
    im = Image.new("RGBA", (w, h), (200, 200, 200, 255))
    d = ImageDraw.Draw(im)
    for y in range(0, h, cell):
        for x in range((y // cell) % 2 * cell, w, 2 * cell):
            d.rectangle((x, y, x + cell - 1, y + cell - 1), fill=(240, 240, 240, 255))
    return im


def hub_sheet(rendered, path, stand_in=False):
    """One row per variant on a launcher-like grey: cover and backdrop at 1/2, the logo at 1/4 on a light checker
    and on dark, the icon at 256, 64 and 32 px (scaled down, as a launcher would)."""
    from PIL import Image, ImageDraw, ImageFont
    rows = []
    for v, fs in rendered.items():
        ims = {n: Image.open(io.BytesIO(b)).convert("RGBA") for n, (b, _) in fs.items()}
        cv = ims["cover.png"].resize((300, 450), Image.Resampling.LANCZOS)
        bd = ims["backdrop.png"].resize((960, 310), Image.Resampling.LANCZOS)
        lg = ims["logo.png"].resize((400, 60), Image.Resampling.LANCZOS)
        ic = ims["icon.png"]
        row = Image.new("RGBA", (300 + 960 + 256 + 64 + 80, 480), (38, 38, 40, 255))
        row.alpha_composite(cv, (0, 30))
        row.alpha_composite(bd, (320, 30))
        lt = checker(440, 110)
        lt.alpha_composite(lg, (20, 25))
        row.alpha_composite(lt, (320, 360))
        dk = Image.new("RGBA", (440, 110), (20, 20, 22, 255))
        dk.alpha_composite(lg, (20, 25))
        row.alpha_composite(dk, (840, 360))
        x = 1300
        row.alpha_composite(ic.resize((256, 256), Image.Resampling.LANCZOS), (x, 30))
        row.alpha_composite(ic.resize((64, 64), Image.Resampling.LANCZOS), (x, 300))
        row.alpha_composite(ic.resize((32, 32), Image.Resampling.LANCZOS), (x + 80, 316))
        ImageDraw.Draw(row).text((0, 6), f"variant: {v}", fill=(230, 230, 230, 255),
                                 font=ImageFont.load_default(18))
        rows.append(row)
    W = max(r.size[0] for r in rows) + 40
    H = sum(r.size[1] + 20 for r in rows) + 60
    sheet = Image.new("RGBA", (W, H), (38, 38, 40, 255))
    y = 20
    for r in rows:
        sheet.alpha_composite(r, (20, y))
        y += r.size[1] + 20
    note = ("STAND-IN FONT (Pillow built-in): NOT Rajdhani; layout preview only" if stand_in
            else "font: Rajdhani Bold / Medium (OFL). Draft, not committed: for the maintainer to choose.")
    ImageDraw.Draw(sheet).text((20, H - 34), note, fill=(255, 90, 90, 255) if stand_in else (230, 230, 230, 255),
                               font=ImageFont.load_default(18))
    sheet.convert("RGB").save(path)


def forbidden(out):
    """Drafts never go into the committed art folders."""
    o = pathlib.Path(out).resolve()
    for p in (art.OUT, art.PUB):
        p = p.resolve()
        if o == p or p in o.parents:
            return True
    return False


def publish_main(a):
    pub, mpath = pathlib.Path(a.public_out), pathlib.Path(a.manifest)
    try:
        import PIL  # noqa: F401
    except ImportError:
        if a.check and a.allow_skip:
            print("hub_art: SKIP --check (no Pillow; --allow-skip)")
            return 0
        print("hub_art: needs Pillow (run it in the .#re shell; --check --allow-skip only where there is none)",
              file=sys.stderr)
        return 1
    if a.check:
        probs = check_publish(pub, mpath, a.fonts, require_render=not a.allow_skip)
        for p in probs:
            print("hub_art: " + p, file=sys.stderr)
        if not probs:
            how = ("files match hub.json; hashes only, render not compared" if art.missing_fonts(a.fonts)
                   else "files match hub.json, fresh render identical")
            print(f"hub_art: OK ({how})")
        return 1 if probs else 0
    if a.stand_in_fonts and (pub.resolve() == PUB_HUB.resolve() or mpath.resolve() == HUB_MANIFEST.resolve()):
        print("hub_art: --stand-in-fonts never writes into public/assets/hub or installer/art (pass --public-out and "
              "--manifest)", file=sys.stderr)
        return 2
    if mpath.is_file() and not a.update_versions:
        probs = art.version_problems(json.loads(mpath.read_text(encoding="utf-8")), "hub.json", only_recorded=True)
        if probs:
            print("hub_art: " + "; ".join(probs), file=sys.stderr)
            return 1
    try:
        fonts = art.Fonts(a.fonts, a.stand_in_fonts)
    except FileNotFoundError as e:
        print(f"hub_art: {e} (tools/release/installer_art.py --fetch-fonts)", file=sys.stderr)
        return 1
    apath = art.OUT / "art.json"
    pinned = json.loads(apath.read_text(encoding="utf-8")).get("fonts_sha256", {}) if apath.is_file() else {}
    if pinned and not a.stand_in_fonts and fonts.hashes != pinned:
        print("hub_art: the fonts differ from installer/art/art.json's pins", file=sys.stderr)
        return 1
    files = render_publish(fonts)
    probs = size_problems(files)
    if probs:
        print("hub_art: " + "; ".join(probs), file=sys.stderr)
        return 1
    pub.mkdir(parents=True, exist_ok=True)
    for name, (data, _) in files.items():
        (pub / name).write_bytes(data)
    mpath.parent.mkdir(parents=True, exist_ok=True)
    mpath.write_text(json.dumps(publish_manifest(files, fonts), indent=1) + "\n", encoding="utf-8", newline="\n")
    print(f"hub_art: published {PUBLISH_VARIANT}: " + ", ".join(f"{n} {len(b)} B" for n, (b, _) in sorted(files.items()))
          + f" -> {pub}, manifest {mpath}")
    return 0


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    mode = ap.add_mutually_exclusive_group(required=True)
    mode.add_argument("--hub", help="drafts: output folder (one subfolder per variant + hub.json)")
    mode.add_argument("--publish", action="store_true", help=f"write the {PUBLISH_VARIANT} set + its manifest")
    mode.add_argument("--check", action="store_true", help="exit 1 when a published file is missing, changed or stale")
    ap.add_argument("--public-out", default=str(PUB_HUB))
    ap.add_argument("--manifest", default=str(HUB_MANIFEST))
    ap.add_argument("--variant", default="all", choices=VARIANT_NAMES + ("all",))
    ap.add_argument("--fonts", default=str(art.FONTS))
    ap.add_argument("--stand-in-fonts", action="store_true")
    ap.add_argument("--allow-skip", action="store_true",
                    help="--check on a host without Pillow or the fonts: skip what cannot run (hashes only); never in CI")
    ap.add_argument("--update-versions", action="store_true",
                    help="--publish although Pillow/FreeType/zlib differ from hub.json's (a reviewed bump)")
    ap.add_argument("--sheet", default="")
    a = ap.parse_args(argv)
    if a.check or a.publish:
        return publish_main(a)
    out = pathlib.Path(a.hub)
    if forbidden(out) or (a.sheet and forbidden(pathlib.Path(a.sheet).parent)):
        print("hub_art: drafts never write into installer/art or public/ (the maintainer picks a draft first)",
              file=sys.stderr)
        return 2
    try:
        import PIL  # noqa: F401
    except ImportError:
        print("hub_art: needs Pillow (run it in the .#re shell)", file=sys.stderr)
        return 1
    try:
        fonts = art.Fonts(a.fonts, a.stand_in_fonts)
    except FileNotFoundError as e:
        print(f"hub_art: {e} (tools/release/installer_art.py --fetch-fonts)", file=sys.stderr)
        return 1
    mpath = art.OUT / "art.json"
    pinned = json.loads(mpath.read_text(encoding="utf-8")).get("fonts_sha256", {}) if mpath.is_file() else {}
    if pinned and not a.stand_in_fonts and fonts.hashes != pinned:
        print("hub_art: the fonts differ from installer/art/art.json's pins", file=sys.stderr)
        return 1
    names = VARIANT_NAMES if a.variant == "all" else (a.variant,)
    rendered = {v: render_hub(fonts, v) for v in names}
    for v, fs in rendered.items():
        (out / v).mkdir(parents=True, exist_ok=True)
        for n, (b, _) in fs.items():
            (out / v / n).write_bytes(b)
    (out / "hub.json").write_text(json.dumps(manifest(rendered, fonts), indent=1) + "\n", encoding="utf-8",
                                  newline="\n")
    if a.sheet:
        hub_sheet(rendered, a.sheet, a.stand_in_fonts)
    for v, fs in rendered.items():
        print(f"hub_art: {v}: " + ", ".join(f"{n} {sz[0]}x{sz[1]} {len(b)} B" for n, (b, sz) in sorted(fs.items())))
    print(f"hub_art: wrote {out}" + (f" and {a.sheet}" if a.sheet else ""))
    return 0


if __name__ == "__main__":
    sys.exit(main())
