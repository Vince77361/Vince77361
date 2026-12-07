#!/usr/bin/env python3
"""Retro CRT / arcade SVG generator for the profile README.

  static mode:  python3 scripts/retro.py static <out_dir> <icons_dir>
  stats mode:   GITHUB_TOKEN=... python3 scripts/retro.py stats <out_dir> <user> [snake.svg]

Everything is drawn with a built-in 5x7 bitmap font, so the SVGs need no
web fonts and render the same inside GitHub's <img> sandbox.
"""
import datetime as dt
import json
import os
import random
import re
import sys
import urllib.request

# ── palette ──────────────────────────────────────────────────────────────
BG = "#070b08"
G = "#39ff88"     # phosphor green
G2 = "#1c7a42"    # mid green
GD = "#174d2c"    # dim green
A = "#ffc23d"     # amber
P = "#ff5fa2"     # arcade pink
C = "#5fd7ff"     # cyan
W = "#d8ffe6"     # near white

# ── 5x7 bitmap font ($ = heart, ^ = play arrow, ~ = full block) ─────────
_F = {
    "A": ".###. #...# #...# ##### #...# #...# #...#",
    "B": "####. #...# #...# ####. #...# #...# ####.",
    "C": ".###. #...# #.... #.... #.... #...# .###.",
    "D": "####. #...# #...# #...# #...# #...# ####.",
    "E": "##### #.... #.... ####. #.... #.... #####",
    "F": "##### #.... #.... ####. #.... #.... #....",
    "G": ".###. #...# #.... #.### #...# #...# .####",
    "H": "#...# #...# #...# ##### #...# #...# #...#",
    "I": ".###. ..#.. ..#.. ..#.. ..#.. ..#.. .###.",
    "J": "..### ...#. ...#. ...#. ...#. #..#. .##..",
    "K": "#...# #..#. #.#.. ##... #.#.. #..#. #...#",
    "L": "#.... #.... #.... #.... #.... #.... #####",
    "M": "#...# ##.## #.#.# #.#.# #...# #...# #...#",
    "N": "#...# #...# ##..# #.#.# #..## #...# #...#",
    "O": ".###. #...# #...# #...# #...# #...# .###.",
    "P": "####. #...# #...# ####. #.... #.... #....",
    "Q": ".###. #...# #...# #...# #.#.# #..#. .##.#",
    "R": "####. #...# #...# ####. #.#.. #..#. #...#",
    "S": ".#### #.... #.... .###. ....# ....# ####.",
    "T": "##### ..#.. ..#.. ..#.. ..#.. ..#.. ..#..",
    "U": "#...# #...# #...# #...# #...# #...# .###.",
    "V": "#...# #...# #...# #...# #...# .#.#. ..#..",
    "W": "#...# #...# #...# #.#.# #.#.# #.#.# .#.#.",
    "X": "#...# #...# .#.#. ..#.. .#.#. #...# #...#",
    "Y": "#...# #...# .#.#. ..#.. ..#.. ..#.. ..#..",
    "Z": "##### ....# ...#. ..#.. .#... #.... #####",
    "0": ".###. #...# #..## #.#.# ##..# #...# .###.",
    "1": "..#.. .##.. ..#.. ..#.. ..#.. ..#.. .###.",
    "2": ".###. #...# ....# ...#. ..#.. .#... #####",
    "3": "####. ....# ....# .###. ....# ....# ####.",
    "4": "...#. ..##. .#.#. #..#. ##### ...#. ...#.",
    "5": "##### #.... ####. ....# ....# #...# .###.",
    "6": "..##. .#... #.... ####. #...# #...# .###.",
    "7": "##### ....# ...#. ..#.. .#... .#... .#...",
    "8": ".###. #...# #...# .###. #...# #...# .###.",
    "9": ".###. #...# #...# .#### ....# ...#. .##..",
    ".": "..... ..... ..... ..... ..... .##.. .##..",
    ",": "..... ..... ..... ..... .##.. ..#.. .#...",
    ":": "..... .##.. .##.. ..... .##.. .##.. .....",
    "-": "..... ..... ..... ##### ..... ..... .....",
    "_": "..... ..... ..... ..... ..... ..... #####",
    "/": "....# ....# ...#. ..#.. .#... #.... #....",
    "(": "...#. ..#.. .#... .#... .#... ..#.. ...#.",
    ")": ".#... ..#.. ...#. ...#. ...#. ..#.. .#...",
    "!": "..#.. ..#.. ..#.. ..#.. ..#.. ..... ..#..",
    "?": ".###. #...# ....# ...#. ..#.. ..... ..#..",
    ">": ".#... ..#.. ...#. ....# ...#. ..#.. .#...",
    "<": "...#. ..#.. .#... #.... .#... ..#.. ...#.",
    "+": "..... ..#.. ..#.. ##### ..#.. ..#.. .....",
    "=": "..... ..... ##### ..... ##### ..... .....",
    "#": ".#.#. .#.#. ##### .#.#. ##### .#.#. .#.#.",
    "*": "..... #.#.# .###. ##### .###. #.#.# .....",
    "'": "..#.. ..#.. .#... ..... ..... ..... .....",
    "&": ".##.. #..#. #.#.. .#... #.#.# #..#. .##.#",
    "%": "##... ##..# ...#. ..#.. .#... #..## ...##",
    "[": ".###. .#... .#... .#... .#... .#... .###.",
    "]": ".###. ...#. ...#. ...#. ...#. ...#. .###.",
    "|": "..#.. ..#.. ..#.. ..#.. ..#.. ..#.. ..#..",
    "@": ".###. #...# #.### #.#.# #.### #.... .####",
    "$": "..... .#.#. ##### ##### .###. ..#.. .....",
    "^": "#.... ##... ###.. ####. ###.. ##... #....",
    "~": "##### ##### ##### ##### ##### ##### #####",
    " ": "..... ..... ..... ..... ..... ..... .....",
}
FONT = {k: v.split() for k, v in _F.items()}


def n(v):
    return f"{round(v, 2):g}"


def tw(s, k):
    """Pixel width of a string at scale k."""
    return (len(s) * 6 - 1) * k if s else 0


def text(s, x, y, k, fill, extra=""):
    d = []
    for i, ch in enumerate(s.upper()):
        rows = FONT.get(ch, FONT[" "])
        gx = x + i * 6 * k
        for r, row in enumerate(rows):
            c = 0
            while c < 5:
                if row[c] == "#":
                    s0 = c
                    while c < 5 and row[c] == "#":
                        c += 1
                    run = (c - s0) * k
                    d.append(f"M{n(gx + s0 * k)} {n(y + r * k)}h{n(run)}v{n(k)}h{n(-run)}z")
                else:
                    c += 1
    if not d:
        return ""
    return f'<path d="{"".join(d)}" fill="{fill}" shape-rendering="crispEdges" {extra}/>'


def sprite(grid, pal, x, y, k):
    paths = {}
    for r, row in enumerate(grid):
        c = 0
        while c < len(row):
            ch = row[c]
            if ch in pal:
                s0 = c
                while c < len(row) and row[c] == ch:
                    c += 1
                run = (c - s0) * k
                paths.setdefault(ch, []).append(
                    f"M{n(x + s0 * k)} {n(y + r * k)}h{n(run)}v{n(k)}h{n(-run)}z")
            else:
                c += 1
    return "".join(
        f'<path d="{"".join(v)}" fill="{pal[ch]}" shape-rendering="crispEdges"/>'
        for ch, v in paths.items())


def leader(label, value, width):
    dots = max(2, width - len(label) - len(value) - 2)
    return f"{label} {'.' * dots} {value}"


def svg_open(w, h, label):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" '
            f'viewBox="0 0 {w} {h}" role="img" aria-label="{label}">')


def defs(extra=""):
    return f"""<defs>
<pattern id="scan" width="4" height="4" patternUnits="userSpaceOnUse"><rect width="4" height="2" fill="#000" opacity="0.32"/></pattern>
<pattern id="dash" width="12" height="2" patternUnits="userSpaceOnUse"><rect width="6" height="2" fill="{GD}"/></pattern>
<radialGradient id="vig" cx="50%" cy="50%" r="72%"><stop offset="62%" stop-color="#000" stop-opacity="0"/><stop offset="100%" stop-color="#000" stop-opacity="0.7"/></radialGradient>
<radialGradient id="phos" cx="50%" cy="42%" r="75%"><stop offset="0" stop-color="#0f2617"/><stop offset="1" stop-color="{BG}"/></radialGradient>
<linearGradient id="roll" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{G}" stop-opacity="0"/><stop offset=".5" stop-color="{G}" stop-opacity=".08"/><stop offset="1" stop-color="{G}" stop-opacity="0"/></linearGradient>
<filter id="glow" x="-5%" y="-40%" width="110%" height="180%"><feGaussianBlur stdDeviation="2.4" result="b"/><feMerge><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge></filter>
{extra}</defs>"""


def crt_overlay(x, y, w, h, roll_dur=7):
    return (f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="url(#scan)"/>'
            f'<rect x="{x}" y="{y}" width="{w}" height="90" fill="url(#roll)">'
            f'<animate attributeName="y" values="{y - 90};{y + h}" dur="{roll_dur}s" repeatCount="indefinite"/></rect>'
            f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="url(#vig)"/>')


def pixel_frame(x, y, w, h, t, color, opacity=1):
    """Rectangular border with notched (pixel) corners."""
    o = f' opacity="{opacity}"' if opacity != 1 else ""
    r = [
        (x + 2 * t, y, w - 4 * t, t), (x + 2 * t, y + h - t, w - 4 * t, t),
        (x, y + 2 * t, t, h - 4 * t), (x + w - t, y + 2 * t, t, h - 4 * t),
        (x + t, y + t, t, t), (x + w - 2 * t, y + t, t, t),
        (x + t, y + h - 2 * t, t, t), (x + w - 2 * t, y + h - 2 * t, t, t),
    ]
    d = "".join(f"M{n(a)} {n(b)}h{n(c)}v{n(e)}h{n(-c)}z" for a, b, c, e in r)
    return f'<path d="{d}" fill="{color}"{o} shape-rendering="crispEdges"/>'


def notched_clip(cid, w, h, s=4):
    pts = [(2 * s, 0), (w - 2 * s, 0), (w - 2 * s, s), (w - s, s), (w - s, 2 * s), (w, 2 * s),
           (w, h - 2 * s), (w - s, h - 2 * s), (w - s, h - s), (w - 2 * s, h - s), (w - 2 * s, h),
           (2 * s, h), (2 * s, h - s), (s, h - s), (s, h - 2 * s), (0, h - 2 * s), (0, 2 * s),
           (s, 2 * s), (s, s), (2 * s, s)]
    return f'<clipPath id="{cid}"><polygon points="{" ".join(f"{a},{b}" for a, b in pts)}"/></clipPath>'


def blink(dur=1.0):
    return (f'<animate attributeName="opacity" values="1;0" calcMode="discrete" '
            f'dur="{dur}s" repeatCount="indefinite"/>')


def panel(w, h, num, title, body, label, extra_defs=""):
    out = [svg_open(w, h, label), defs(notched_clip("pc", w, h) + extra_defs)]
    out.append('<g clip-path="url(#pc)">')
    out.append(f'<rect width="{w}" height="{h}" fill="url(#phos)"/>')
    # title bar
    x = 36
    out.append(f'<g>{text("^", x, 30, 3, P)}{blink(1.2)}</g>')
    x += 30
    out.append(text(num, x, 30, 3, A))
    x += tw(num, 3) + 18
    out.append(text(title, x, 30, 3, G, 'filter="url(#glow)"'))
    x += tw(title, 3) + 24
    out.append(f'<rect x="{x}" y="39" width="{w - 110 - x}" height="2" fill="url(#dash)"/>')
    for i, op in enumerate((1, .6, .3)):
        out.append(f'<rect x="{w - 96 + i * 20}" y="32" width="14" height="16" fill="{G}" opacity="{op}" shape-rendering="crispEdges"/>')
    out.append(f'<rect x="24" y="70" width="{w - 48}" height="2" fill="{GD}"/>')
    out.append(f'<g>{body}<animate attributeName="opacity" values="1;1;.93;1;1;.96;1" dur="6s" repeatCount="indefinite"/></g>')
    out.append(crt_overlay(0, 0, w, h))
    out.append("</g>")
    out.append(pixel_frame(0, 0, w, h, 4, G, .55))
    out.append(pixel_frame(10, 10, w - 20, h - 20, 2, GD))
    out.append("</svg>")
    return "".join(out)


# ── sprites ──────────────────────────────────────────────────────────────
FLOPPY = [
    "OOOOOOOOOOOOO.",
    "OBBSSSSSSSBBBO",
    "OBBSSSBBSSBBBO",
    "OBBSSSBBSSBBBO",
    "OBBSSSSSSSBBBO",
    "OBBBBBBBBBBBBO",
    "OBLLLLLLLLLLBO",
    "OBLWWWWWWWWLBO",
    "OBLLLLLLLLLLBO",
    "OBLWWWWWWLLLBO",
    "OBLLLLLLLLLLBO",
    "OBLLLLLLLLLLBO",
    "OBBBBBBBBBBBBO",
    "OOOOOOOOOOOOOO",
]
FLOPPY_PAL = {"O": G, "B": "#12301f", "S": "#b8c4bc", "L": A, "W": "#8a5a00"}

MONITOR = [
    ".OOOOOOOOOOOOOO.",
    "OCCCCCCCCCCCCCCO",
    "OCFFFFFFFFFFFFCO",
    "OCFTFFFFFFFFFFCO",
    "OCFFTFFFFFFFFFCO",
    "OCFTFFFFFFFFFFCO",
    "OCFFFFFFFFFFFFCO",
    "OCFFFFFFFFFFFFCO",
    "OCCCCCCCCCCCCCCO",
    ".OOOOOOOOOOOOOO.",
    "......OCCO......",
    "....OOOOOOOO....",
    "................",
    "OOOOOOOOOOOOOOOO",
    "OK.K.K.K.K.K.K.O",
    "OOOOOOOOOOOOOOOO",
]
MON_PAL = {"O": G, "C": "#1d2b22", "F": "#06120b", "T": G, "K": G2}


# ── static assets ────────────────────────────────────────────────────────
def hero():
    w, h = 800, 500
    sx, sy, sw, sh = 32, 28, 736, 392
    cyc = 14.0
    out = [svg_open(w, h, "VINCE-OS boot screen. Vince, full-stack developer. Consistency.")]
    extra = (f'<clipPath id="scr"><rect x="{sx}" y="{sy}" width="{sw}" height="{sh}" rx="26"/></clipPath>'
             '<linearGradient id="bez" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#2c302d"/>'
             '<stop offset="1" stop-color="#161917"/></linearGradient>'
             '<linearGradient id="glass" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#fff" stop-opacity=".07"/>'
             '<stop offset=".45" stop-color="#fff" stop-opacity="0"/></linearGradient>')
    boot = [
        ("> MEMORY TEST", "640K OK"),
        ("> LOADING TS GO PY DART", "OK"),
        ("> MOUNTING WEB / MOBILE", "OK"),
    ]
    k = 3
    clips, lines = [], []
    t = 0.3
    lx = 64
    for i, (lab, val) in enumerate(boot):
        s = leader(lab, val, 34)
        ly = 82 + i * 32
        full = tw(s, k) + 4
        step = 0.025
        kt, vals = ["0"], ["0"]
        for c in range(1, len(s) + 1):
            kt.append(f"{(t + (c - 1) * step) / cyc:.5f}")
            vals.append(str(c * 6 * k))
        t_end = t + len(s) * step
        kt.append("1")
        vals.append(str(full))
        clips.append(f'<clipPath id="t{i}"><rect x="{lx}" y="{ly - 2}" height="{7 * k + 4}" width="{full}">'
                     f'<animate attributeName="width" calcMode="discrete" values="{";".join(vals)}" '
                     f'keyTimes="{";".join(kt)}" dur="{cyc}s" repeatCount="indefinite"/></rect></clipPath>')
        lines.append(f'<g clip-path="url(#t{i})">{text(s, lx, ly, k, G)}</g>')
        t = t_end + 0.25
    out.append(defs(extra + "".join(clips)))

    def appear(at, inner):
        return (f'<g>{inner}<animate attributeName="opacity" calcMode="discrete" values="0;1" '
                f'keyTimes="0;{at / cyc:.4f}" dur="{cyc}s" repeatCount="indefinite"/></g>')

    out.append(f'<rect x="4" y="4" width="{w - 8}" height="{h - 8}" rx="34" fill="url(#bez)" stroke="#3c433e" stroke-width="2"/>')
    out.append(f'<rect x="{sx - 9}" y="{sy - 9}" width="{sw + 18}" height="{sh + 18}" rx="32" fill="#080a09"/>')
    out.append('<g clip-path="url(#scr)">')
    out.append(f'<rect x="{sx}" y="{sy}" width="{sw}" height="{sh}" fill="url(#phos)"/>')
    rnd = random.Random(7361)
    for _ in range(34):
        x = rnd.randint(sx + 10, sx + sw - 10)
        y = rnd.randint(sy + 10, sy + sh - 10)
        s = rnd.choice((2, 3, 3, 4))
        col = rnd.choice((G, G, C, W))
        lo, hi = rnd.uniform(.05, .2), rnd.uniform(.35, .8)
        out.append(f'<rect x="{x}" y="{y}" width="{s}" height="{s}" fill="{col}" opacity="{hi:.2f}">'
                   f'<animate attributeName="opacity" values="{hi:.2f};{lo:.2f};{hi:.2f}" dur="{rnd.uniform(1.5, 4.5):.1f}s" '
                   f'begin="-{rnd.uniform(0, 4):.1f}s" repeatCount="indefinite"/></rect>')
    body = [text("VINCE-OS BIOS V1.0  (C) 2023", lx, 52, 2, G2)]
    body.extend(lines)
    title = text("VINCE", lx + 7, 196, 14, G2) + text("VINCE", lx, 189, 14, G, 'filter="url(#glow)"')
    body.append(appear(t + 0.1, title))
    tag = "CONSISTENCY."
    tag_el = text(tag, lx, 308, 5, A, 'filter="url(#glow)"')
    cur = (f'<rect x="{lx + tw(tag, 5) + 14}" y="308" width="22" height="35" fill="{A}" shape-rendering="crispEdges">'
           f'{blink(1.0)}</rect>')
    body.append(appear(t + 0.5, tag_el + cur))
    body.append(appear(t + 0.9, text("FULL-STACK DEV", lx, 370, 3, C)))
    ps = "^ PRESS START"
    body.append(appear(t + 1.3, f'<g>{text(ps, sx + sw - 32 - tw(ps, 3), 370, 3, P, "filter=\"url(#glow)\"")}{blink(1.0)}</g>'))
    flop = sprite(FLOPPY, FLOPPY_PAL, 0, 0, 10)
    fx, fy = sx + sw - 32 - 140, 176
    body.append(f'<g transform="translate({fx} {fy})">{flop}<animateTransform attributeName="transform" type="translate" '
                f'values="{fx} {fy};{fx} {fy - 10}" calcMode="discrete" dur="1.4s" repeatCount="indefinite"/></g>')
    out.append(f'<g>{"".join(body)}<animate attributeName="opacity" values="1;1;.92;1;1;.96;1" dur="5s" repeatCount="indefinite"/></g>')
    out.append(crt_overlay(sx, sy, sw, sh, 6))
    out.append(f'<rect x="{sx}" y="{sy}" width="{sw}" height="{sh}" fill="url(#glass)"/>')
    out.append("</g>")
    by = 458
    out.append(f'<circle cx="64" cy="{by}" r="7" fill="{G}"><animate attributeName="opacity" values="1;.35;1" dur="2.4s" repeatCount="indefinite"/></circle>')
    out.append(text("POWER", 84, by - 10, 3, "#59625b"))
    for i in range(8):
        out.append(f'<rect x="{560 + i * 18}" y="{by - 14}" width="8" height="28" rx="3" fill="#0d0f0e"/>')
    out.append(f'<circle cx="736" cy="{by}" r="12" fill="#0d0f0e" stroke="#3c433e" stroke-width="2"/>')
    out.append("</svg>")
    return "".join(out)


def player():
    w = 800
    b = []
    b.append(pixel_frame(32, 92, 160, 160, 3, GD))
    b.append(sprite(MONITOR, MON_PAL, 48, 108, 8))
    b.append(f'<rect x="96" y="148" width="24" height="8" fill="{G}" shape-rendering="crispEdges">{blink(0.9)}</rect>')
    b.append(text("P1", w - 32 - tw("P1", 3), 92, 3, P))
    fields = [
        ("NAME", "VINCE", A),
        ("CLASS", "FULL-STACK DEV", G),
        ("MOTTO", "CONSISTENCY.", A),
        ("SINCE", "2023", G),
        ("STATUS", "SHIPPING DAILY", C),
    ]
    fx = 216
    for i, (lab, val, col) in enumerate(fields):
        y = 96 + i * 32
        b.append(text(lab, fx, y, 3, G2))
        b.append(text("." * (8 - len(lab)), fx + tw(lab + " ", 3), y, 3, GD))
        b.append(text(val, fx + 9 * 18, y, 3, col, 'filter="url(#glow)"'))
    rows = [
        ("WEB", ["NEXT.JS  REACT  NESTJS", "EXPRESS  FASTAPI  FIBER"]),
        ("MOBILE", ["FLUTTER  REACT NATIVE", "EXPO  SWIFTUI"]),
        ("DESKTOP", ["TAURI  SWIFTUI (MACOS)", "GO TOOLING"]),
    ]
    y = 276
    for name, items in rows:
        b.append(pixel_frame(32, y, w - 64, 92, 3, GD))
        b.append(text("^", 52, y + 22, 3, P))
        b.append(text(name, 78, y + 22, 3, A))
        for j, it in enumerate(items):
            b.append(text(it, 236, y + 20 + j * 32, 3, G))
        y += 104
    h = y + 20
    alt = ("Player sheet. Name: Vince. Class: full-stack developer. Motto: consistency. Since 2023. "
           "Web: Next.js, React, NestJS, Express, FastAPI, Fiber. Mobile: Flutter, React Native, Expo, SwiftUI. "
           "Desktop: Tauri, SwiftUI for macOS, Go tooling.")
    return panel(w, h, "01", "PLAYER", "".join(b), alt)


INVENTORY = [
    ("LANG", [("ts", "TYPESCRIPT"), ("js", "JAVASCRIPT"), ("go", "GO"), ("py", "PYTHON"),
              ("dart", "DART"), ("swift", "SWIFT")]),
    ("FRONT", [("react", "REACT"), ("nextjs", "NEXT.JS"), ("tailwind", "TAILWIND CSS"),
               ("flutter", "FLUTTER"), ("tauri", "TAURI")]),
    ("BACK", [("nodejs", "NODE.JS"), ("nestjs", "NESTJS"), ("express", "EXPRESS"), ("fastapi", "FASTAPI"),
              ("fiber", "FIBER"), ("prisma", "PRISMA"), ("postgres", "POSTGRESQL"), ("sqlite", "SQLITE"),
              ("supabase", "SUPABASE")]),
    ("TOOLS", [("git", "GIT"), ("github", "GITHUB"), ("vercel", "VERCEL"), ("figma", "FIGMA")]),
]


def load_icon(path, prefix):
    s = open(path, encoding="utf-8").read()
    s = re.sub(r"<script.*?</script>", "", s, flags=re.S | re.I)
    s = re.sub(r"\son\w+=\"[^\"]*\"", "", s)
    m = re.search(r"<svg\b([^>]*)>", s)
    vb = re.search(r'viewBox="([^"]+)"', m.group(1)).group(1)
    inner = s[m.end():s.rstrip().rfind("</svg>")]
    ids = set(re.findall(r'\bid="([^"]+)"', inner))
    for i in sorted(ids, key=len, reverse=True):
        inner = re.sub(rf'\bid="{re.escape(i)}"', f'id="{prefix}{i}"', inner)
        inner = inner.replace(f"url(#{i})", f"url(#{prefix}{i})").replace(f'href="#{i}"', f'href="#{prefix}{i}"')
    return vb, inner


def inventory(icons_dir, fiber_svg):
    w = 800
    slot, gap = 64, 12
    x0 = 48
    b, cursor_xy, names = [], [], []
    idx = 0
    y = 92
    for row, items in INVENTORY:
        b.append(text(row, x0, y, 3, A))
        b.append(text(f"{len(items):02d}", x0 + tw(row, 3) + 16, y, 3, G2))
        ry = y + 34
        for c, (key, name) in enumerate(items):
            x = x0 + c * (slot + gap)
            b.append(f'<rect x="{x + 3}" y="{ry + 3}" width="{slot - 6}" height="{slot - 6}" fill="#0a150e"/>')
            b.append(pixel_frame(x, ry, slot, slot, 3, GD))
            path = fiber_svg if key == "fiber" else os.path.join(icons_dir, f"{key}.svg")
            vb, inner = load_icon(path, f"i{idx}_")
            b.append(f'<svg x="{x + 10}" y="{ry + 10}" width="44" height="44" viewBox="{vb}">{inner}</svg>')
            cursor_xy.append((x - 6, ry - 6))
            names.append(name)
            idx += 1
        y = ry + slot + 26
    N = len(names)
    dur = N * 0.55
    cur = pixel_frame(0, 0, slot + 12, slot + 12, 4, A)
    b.append(f'<g transform="translate({cursor_xy[0][0]} {cursor_xy[0][1]})">{cur}'
             f'<animateTransform attributeName="transform" type="translate" calcMode="discrete" '
             f'values="{";".join(f"{x} {yy}" for x, yy in cursor_xy)}" dur="{dur:g}s" repeatCount="indefinite"/></g>')
    ly = y + 14
    b.append(f'<rect x="24" y="{ly - 18}" width="{w - 48}" height="2" fill="{GD}"/>')
    b.append(text(">", x0, ly, 3, G2))
    for i, name in enumerate(names):
        vals = ";".join("1" if j == i else "0" for j in range(N))
        b.append(f'<g opacity="{1 if i == 0 else 0}">{text(name, x0 + 30, ly, 3, A, "filter=\"url(#glow)\"")}'
                 f'<animate attributeName="opacity" calcMode="discrete" values="{vals}" dur="{dur:g}s" repeatCount="indefinite"/></g>')
    cnt = f"{N:02d}/{N:02d}"
    b.append(text(cnt, w - 48 - tw(cnt, 3), ly, 3, G))
    h = ly + 60
    alt = "Inventory (tech stack). " + "; ".join(f"{row}: " + ", ".join(nm for _, nm in items) for row, items in INVENTORY)
    return panel(w, h, "02", "INVENTORY", "".join(b), alt)


def button(label, alt):
    k = 3
    tx = 54
    w = tx + tw(label, k) + 28
    h = 60
    out = [svg_open(w, h, alt), defs()]
    out.append(f'<rect x="4" y="4" width="{w - 8}" height="{h - 8}" fill="#0f1d15"/>')
    out.append(f'<rect x="4" y="4" width="{w - 8}" height="4" fill="{G2}"/><rect x="4" y="4" width="4" height="{h - 8}" fill="{G2}"/>')
    out.append(f'<rect x="4" y="{h - 8}" width="{w - 8}" height="4" fill="#030604"/><rect x="{w - 8}" y="4" width="4" height="{h - 8}" fill="#030604"/>')
    out.append(pixel_frame(0, 0, w, h, 4, G, .8))
    out.append(f'<g>{text("^", 26, 20, k, P)}{blink(1.0)}</g>')
    out.append(text(label, tx, 20, k, A, 'filter="url(#glow)"'))
    out.append("</svg>")
    return "".join(out)


def footer():
    w, h = 800, 300
    b = []
    t1 = "THANKS FOR"
    t1b = "PLAYING!"
    b.append(text(t1, (w - tw(t1, 7)) // 2, 34, 7, G, 'filter="url(#glow)"'))
    b.append(text(t1b, (w - tw(t1b, 7)) // 2, 94, 7, G, 'filter="url(#glow)"'))
    t2 = "INSERT COIN"
    b.append(f'<g>{text(t2, (w - tw(t2, 4)) // 2, 170, 4, A)}{blink(1.1)}</g>')
    t3 = "CONTINUE? "
    x = (w - tw(t3 + "9", 4)) // 2
    b.append(text(t3, x, 214, 4, P))
    dx = x + len(t3) * 24
    for i, d in enumerate("9876543210"):
        vals = ";".join("1" if j == i else "0" for j in range(10))
        b.append(f'<g opacity="{1 if i == 0 else 0}">{text(d, dx, 214, 4, P, "filter=\"url(#glow)\"")}'
                 f'<animate attributeName="opacity" calcMode="discrete" values="{vals}" dur="10s" repeatCount="indefinite"/></g>')
    hearts = "$ $ $ $ $"
    b.append(text(hearts, (w - tw(hearts, 3)) // 2, 256, 3, P))
    svg = [svg_open(w, h, "Thanks for playing! Insert coin to continue."), defs(notched_clip("pc", w, h))]
    svg.append('<g clip-path="url(#pc)">')
    svg.append(f'<rect width="{w}" height="{h}" fill="url(#phos)"/>')
    svg.append(f'<g>{"".join(b)}<animate attributeName="opacity" values="1;1;.93;1;1;.96;1" dur="6s" repeatCount="indefinite"/></g>')
    svg.append(crt_overlay(0, 0, w, h))
    svg.append("</g>")
    svg.append(pixel_frame(0, 0, w, h, 4, G, .55))
    svg.append(pixel_frame(10, 10, w - 20, h - 20, 2, GD))
    svg.append("</svg>")
    return "".join(svg)


# ── live stats (run by GitHub Actions) ──────────────────────────────────
QUERY = """query($login:String!){ user(login:$login){
  repositories(first:100, ownerAffiliations:OWNER, privacy:PUBLIC, isFork:false){ totalCount
    nodes{ stargazerCount languages(first:10, orderBy:{field:SIZE, direction:DESC}){ edges{ size node{ name } } } } }
  contributionsCollection{ totalCommitContributions totalPullRequestContributions
    contributionCalendar{ totalContributions weeks{ contributionDays{ date contributionCount } } } } } }"""


def fetch(user, token):
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": QUERY, "variables": {"login": user}}).encode(),
        headers={"Authorization": f"bearer {token}", "Content-Type": "application/json",
                 "User-Agent": "retro-readme"})
    with urllib.request.urlopen(req, timeout=30) as r:
        res = json.load(r)
    if "errors" in res:
        raise SystemExit(f"GraphQL error: {res['errors']}")
    u = res["data"]["user"]
    cc = u["contributionsCollection"]
    days = [d for wk in cc["contributionCalendar"]["weeks"] for d in wk["contributionDays"]]
    weeks = [[d["contributionCount"] for d in wk["contributionDays"]] for wk in cc["contributionCalendar"]["weeks"]]
    counts = [d["contributionCount"] for d in days]
    cur = 0
    i = len(counts) - 1
    if i >= 0 and counts[i] == 0:
        i -= 1  # today may still be in progress
    while i >= 0 and counts[i] > 0:
        cur += 1
        i -= 1
    best = run = 0
    for c in counts:
        run = run + 1 if c > 0 else 0
        best = max(best, run)
    langs = {}
    stars = 0
    for r in u["repositories"]["nodes"]:
        stars += r["stargazerCount"]
        for e in r["languages"]["edges"]:
            langs[e["node"]["name"]] = langs.get(e["node"]["name"], 0) + e["size"]
    total = sum(langs.values()) or 1
    top = sorted(langs.items(), key=lambda kv: -kv[1])[:5]
    return {
        "contrib": cc["contributionCalendar"]["totalContributions"],
        "streak": cur, "best": best,
        "commits": cc["totalCommitContributions"],
        "prs": cc["totalPullRequestContributions"],
        "repos": u["repositories"]["totalCount"],
        "stars": stars,
        "langs": [(name, size * 100 / total) for name, size in top],
        "weeks": weeks,
        "updated": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%d"),
    }


def scoreboard(d):
    w = 800
    b = []
    x0 = 48
    rows = [
        ("CONTRIBUTIONS", d["contrib"]), ("CURRENT STREAK", d["streak"]), ("LONGEST STREAK", d["best"]),
        ("COMMITS", d["commits"]), ("PULL REQUESTS", d["prs"]), ("PUBLIC REPOS", d["repos"]),
        ("STARS EARNED", d["stars"]),
    ]
    sc_x = w - 48 - tw("000000", 3)
    b.append(text("RANK", x0, 92, 3, G2))
    b.append(text("SCORE", w - 48 - tw("SCORE", 3), 92, 3, G2))
    for i, (lab, val) in enumerate(rows):
        y = 130 + i * 36
        rank = ["1ST", "2ND", "3RD", "4TH", "5TH", "6TH", "7TH"][i]
        b.append(text(rank, x0, y, 3, P if i == 0 else G2))
        lab_x = x0 + 5 * 18
        b.append(text(lab, lab_x, y, 3, G))
        dots_x = lab_x + tw(lab + " ", 3)
        nd = max(2, (sc_x - 18 - dots_x) // 18)
        b.append(text("." * nd, dots_x, y, 3, GD))
        b.append(text(f"{val:06d}", sc_x, y, 3, A, 'filter="url(#glow)"'))
    y = 130 + 7 * 36 + 12
    b.append(f'<rect x="24" y="{y}" width="{w - 48}" height="2" fill="{GD}"/>')
    y += 24
    b.append(text("TOP LANGUAGES", x0, y, 3, G2))
    y += 38
    for i, (name, pct) in enumerate(d["langs"]):
        b.append(text(name[:10], x0, y + 2, 3, G))
        blocks = 14
        lit = max(1, round(pct / 100 * blocks))
        bx = x0 + 11 * 18 + 8
        for j in range(blocks):
            col = A if j < lit else "#10241a"
            b.append(f'<rect x="{bx + j * 22}" y="{y}" width="18" height="24" fill="{col}" shape-rendering="crispEdges"/>')
        p = f"{pct:.0f}%" if pct >= 1 else "<1%"
        b.append(text(p, w - 48 - tw(p, 3), y + 2, 3, A))
        y += 40
    y += 4
    b.append(f'<rect x="24" y="{y}" width="{w - 48}" height="2" fill="{GD}"/>')
    y += 24
    b.append(text("LAST 12 MONTHS", x0, y, 3, G2))
    weeks = d["weeks"][-53:]
    mx = max([c for wk in weeks for c in wk] + [1])
    pal = ["#0f1d14", "#124a2a", "#1c7a42", "#27b35e", G]
    cell, gap = 10, 3
    gw = len(weeks) * (cell + gap) - gap
    gx = (w - gw) // 2
    gy = y + 38
    cells = []
    for wi, wk in enumerate(weeks):
        for di, c in enumerate(wk):
            lvl = 0 if c == 0 else (1 if c / mx <= .25 else 2 if c / mx <= .5 else 3 if c / mx <= .75 else 4)
            cells.append(f'<rect x="{gx + wi * (cell + gap)}" y="{gy + di * (cell + gap)}" width="{cell}" height="{cell}" fill="{pal[lvl]}"/>')
    b.append(f'<clipPath id="wipe"><rect x="{gx - 2}" y="{gy - 2}" height="{7 * (cell + gap) + 4}" width="{gw + 4}">'
             f'<animate attributeName="width" values="0;{gw + 4}" dur="1.8s" fill="freeze"/></rect></clipPath>')
    b.append(f'<g clip-path="url(#wipe)" shape-rendering="crispEdges">{"".join(cells)}</g>')
    fy = gy + 7 * (cell + gap) + 18
    b.append(text(d["updated"], x0, fy, 3, G2))
    lg, mr = "LESS", "MORE"
    sq = 16
    lw = tw(lg, 3) + 10 + 5 * (sq + 4) + 6 + tw(mr, 3)
    lx2 = w - 48 - lw
    b.append(text(lg, lx2, fy, 3, G2))
    for i, col in enumerate(pal):
        b.append(f'<rect x="{lx2 + tw(lg, 3) + 10 + i * (sq + 4)}" y="{fy + 2}" width="{sq}" height="{sq}" fill="{col}"/>')
    b.append(text(mr, lx2 + tw(lg, 3) + 10 + 5 * (sq + 4) + 6, fy, 3, G2))
    h = fy + 60
    alt = (f"High scores. Contributions in the last year: {d['contrib']}. Current streak: {d['streak']} days. "
           f"Longest streak: {d['best']} days. Commits: {d['commits']}. Pull requests: {d['prs']}. "
           f"Public repos: {d['repos']}. Stars: {d['stars']}. Top languages: "
           + ", ".join(f"{nm} {p:.0f}%" if p >= 1 else f"{nm} under 1%" for nm, p in d["langs"]) + ".")
    return panel(w, h, "03", "HI-SCORE", "".join(b), alt)


def quest(snake_path):
    w = 800
    b = []
    if snake_path and os.path.exists(snake_path):
        s = open(snake_path, encoding="utf-8").read()
        m = re.search(r"<svg\b([^>]*)>", s)
        vb = re.search(r'viewBox="([^"]+)"', m.group(1)).group(1)
        vx, vy, vw, vh = (float(v) for v in vb.split())
        inner = s[m.end():s.rstrip().rfind("</svg>")]
        tw_ = 736
        inner_h = round(tw_ * vh / vw)
        b.append(f'<svg x="{(w - tw_) // 2}" y="88" width="{tw_}" height="{inner_h}" viewBox="{vb}">{inner}</svg>')
    else:
        inner_h = 140
        msg = "NO SIGNAL"
        b.append(f'<g>{text(msg, (w - tw(msg, 5)) // 2, 140, 5, GD)}{blink(1.2)}</g>')
    h = 88 + inner_h + 70
    b.append(text("EAT EVERY COMMIT", 48, h - 56, 3, G2))
    lv = "STAGE 01"
    b.append(text(lv, w - 48 - tw(lv, 3), h - 56, 3, A))
    return panel(w, h, "04", "QUEST LOG", "".join(b), "Contribution snake eating the contribution graph.")


def main():
    mode, out_dir = sys.argv[1], sys.argv[2]
    os.makedirs(out_dir, exist_ok=True)

    def save(name, content):
        with open(os.path.join(out_dir, name), "w", encoding="utf-8") as f:
            f.write(content)

    here = os.path.dirname(os.path.abspath(__file__))
    if mode == "static":
        icons_dir = sys.argv[3]
        save("hero.svg", hero())
        save("player.svg", player())
        save("inventory.svg", inventory(icons_dir, os.path.join(here, "..", "assets", "fiber.svg")))
        save("footer.svg", footer())
        save("btn-portfolio.svg", button("PORTFOLIO", "Portfolio"))
        save("btn-repos.svg", button("REPOS", "Repositories"))
        save("btn-mail.svg", button("MAIL", "Mail"))
    elif mode == "stats":
        user = sys.argv[3]
        snake = sys.argv[4] if len(sys.argv) > 4 else None
        data = fetch(user, os.environ["GITHUB_TOKEN"])
        save("scoreboard.svg", scoreboard(data))
        save("quest.svg", quest(snake))
    else:
        raise SystemExit("mode must be static or stats")


if __name__ == "__main__":
    main()
