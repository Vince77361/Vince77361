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
    w, h = 1200, 480
    sx, sy, sw, sh = 40, 32, 1120, 372
    cyc = 14.0
    out = [svg_open(w, h, "VINCE-OS boot screen. Vince, full-stack developer. Consistency.")]
    extra = (f'<clipPath id="scr"><rect x="{sx}" y="{sy}" width="{sw}" height="{sh}" rx="30"/></clipPath>'
             '<linearGradient id="bez" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#2c302d"/>'
             '<stop offset="1" stop-color="#161917"/></linearGradient>'
             '<linearGradient id="glass" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#fff" stop-opacity=".07"/>'
             '<stop offset=".45" stop-color="#fff" stop-opacity="0"/></linearGradient>')
    boot = [
        ("> MEMORY TEST", "640K OK"),
        ("> LOADING TS GO PY DART SWIFT", "OK"),
        ("> MOUNTING WEB / MOBILE / DESKTOP", "OK"),
    ]
    k = 2
    clips = []
    lines = []
    t = 0.3
    for i, (lab, val) in enumerate(boot):
        s = leader(lab, val, 46)
        lx, ly = 84, 96 + i * 26
        full = tw(s, k) + 4
        step = 0.022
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

    # bezel
    out.append(f'<rect x="4" y="4" width="{w - 8}" height="{h - 8}" rx="38" fill="url(#bez)" stroke="#3c433e" stroke-width="2"/>')
    out.append(f'<rect x="{sx - 10}" y="{sy - 10}" width="{sw + 20}" height="{sh + 20}" rx="36" fill="#080a09"/>')
    out.append('<g clip-path="url(#scr)">')
    out.append(f'<rect x="{sx}" y="{sy}" width="{sw}" height="{sh}" fill="url(#phos)"/>')
    rnd = random.Random(7361)
    for _ in range(46):
        x = rnd.randint(sx + 10, sx + sw - 10)
        y = rnd.randint(sy + 10, sy + sh - 10)
        s = rnd.choice((2, 2, 3, 4))
        col = rnd.choice((G, G, C, W))
        lo, hi = rnd.uniform(.05, .2), rnd.uniform(.35, .8)
        out.append(f'<rect x="{x}" y="{y}" width="{s}" height="{s}" fill="{col}" opacity="{hi:.2f}">'
                   f'<animate attributeName="opacity" values="{hi:.2f};{lo:.2f};{hi:.2f}" dur="{rnd.uniform(1.5, 4.5):.1f}s" '
                   f'begin="-{rnd.uniform(0, 4):.1f}s" repeatCount="indefinite"/></rect>')
    body = []
    body.append(text("VINCE-OS BIOS V1.0   (C) 2023   VINCE77361", 84, 62, 2, G2))
    body.extend(lines)
    title = text("VINCE", 92, 192, 14, G2) + text("VINCE", 84, 184, 14, G, 'filter="url(#glow)"')
    body.append(appear(t + 0.1, title))
    tag = "CONSISTENCY."
    tag_el = text(tag, 84, 306, 4, A, 'filter="url(#glow)"')
    cur = (f'<rect x="{84 + tw(tag, 4) + 14}" y="306" width="18" height="28" fill="{A}" shape-rendering="crispEdges">'
           f'{blink(1.0)}</rect>')
    body.append(appear(t + 0.5, tag_el + cur))
    body.append(appear(t + 0.9, text("FULL-STACK DEVELOPER  /  WEB  MOBILE  DESKTOP", 84, 352, 2, C)))
    ps = "^ PRESS START"
    body.append(appear(t + 1.3, f'<g>{text(ps, sx + sw - 48 - tw(ps, 3), 350, 3, P, "filter=\"url(#glow)\"")}{blink(1.0)}</g>'))
    flop = sprite(FLOPPY, FLOPPY_PAL, 0, 0, 10)
    body.append(f'<g transform="translate(905 120)">{flop}<animateTransform attributeName="transform" type="translate" '
                f'values="905 120;905 110" calcMode="discrete" dur="1.4s" repeatCount="indefinite"/></g>')
    out.append(f'<g>{"".join(body)}<animate attributeName="opacity" values="1;1;.92;1;1;.96;1" dur="5s" repeatCount="indefinite"/></g>')
    out.append(crt_overlay(sx, sy, sw, sh, 6))
    out.append(f'<rect x="{sx}" y="{sy}" width="{sw}" height="{sh}" fill="url(#glass)"/>')
    out.append("</g>")
    # bottom bezel details
    out.append(f'<circle cx="84" cy="442" r="6" fill="{G}"><animate attributeName="opacity" values="1;.35;1" dur="2.4s" repeatCount="indefinite"/></circle>')
    out.append(text("POWER", 102, 436, 2, "#59625b"))
    out.append(text("VINCE-OS 1200", 520, 436, 2, "#59625b"))
    for i in range(10):
        out.append(f'<rect x="{900 + i * 18}" y="430" width="8" height="24" rx="3" fill="#0d0f0e"/>')
    out.append('<circle cx="1112" cy="442" r="11" fill="#0d0f0e" stroke="#3c433e" stroke-width="2"/>')
    out.append("</svg>")
    return "".join(out)


def player():
    w, h = 1200, 480
    b = []
    b.append(pixel_frame(40, 96, 200, 184, 3, GD))
    b.append(sprite(MONITOR, MON_PAL, 60, 112, 10))
    b.append(f'<rect x="120" y="162" width="30" height="10" fill="{G}" shape-rendering="crispEdges">{blink(0.9)}</rect>')
    fields = [
        ("NAME", "VINCE", A),
        ("CLASS", "FULL-STACK DEV", G),
        ("MOTTO", "CONSISTENCY.", A),
        ("SINCE", "2023", G),
        ("STATUS", "SHIPPING DAILY", C),
    ]
    for i, (lab, val, col) in enumerate(fields):
        y = 104 + i * 36
        b.append(text(lab, 280, y, 3, G2))
        dots = "." * (14 - len(lab))
        b.append(text(dots, 280 + tw(lab + " ", 3), y, 3, GD))
        b.append(text(val, 280 + 15 * 18, y, 3, col, 'filter="url(#glow)"'))
    b.append(text("P1", 1100, 104, 3, P))
    b.append(f'<g>{text("READY", 1058, 140, 2, G)}{blink(1.6)}</g>')
    boxes = [
        ("WEB", ["NEXT.JS   REACT", "NESTJS   EXPRESS", "FASTAPI   FIBER"]),
        ("MOBILE", ["FLUTTER", "REACT NATIVE   EXPO", "SWIFTUI"]),
        ("DESKTOP", ["TAURI", "SWIFTUI (MACOS)", "GO TOOLING"]),
    ]
    for i, (t, items) in enumerate(boxes):
        x, y = 40 + i * 380, 304
        b.append(pixel_frame(x, y, 360, 144, 3, GD))
        b.append(text("^", x + 20, y + 20, 3, P))
        b.append(text(t, x + 46, y + 20, 3, A))
        for j, it in enumerate(items):
            b.append(text(it, x + 22, y + 64 + j * 26, 2, G))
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
    w, h = 1200, 560
    slot, gap_x, gap_y, x0, y0 = 76, 16, 18, 236, 98
    b, cursor_xy, names = [], [], []
    idx = 0
    for r, (row, items) in enumerate(INVENTORY):
        ry = y0 + r * (slot + gap_y)
        b.append(text(row, 48, ry + 28, 3, A))
        b.append(text(f"{len(items):02d}", 160, ry + 31, 2, GD))
        for c, (key, name) in enumerate(items):
            x = x0 + c * (slot + gap_x)
            b.append(f'<rect x="{x + 3}" y="{ry + 3}" width="{slot - 6}" height="{slot - 6}" fill="#0a150e"/>')
            b.append(pixel_frame(x, ry, slot, slot, 3, GD))
            path = fiber_svg if key == "fiber" else os.path.join(icons_dir, f"{key}.svg")
            vb, inner = load_icon(path, f"i{idx}_")
            b.append(f'<svg x="{x + 12}" y="{ry + 12}" width="52" height="52" viewBox="{vb}">{inner}</svg>')
            cursor_xy.append((x - 7, ry - 7))
            names.append(name)
            idx += 1
    N = len(names)
    dur = N * 0.55
    xs = ";".join(str(p[0]) for p in cursor_xy)
    ys = ";".join(str(p[1]) for p in cursor_xy)
    cur = pixel_frame(0, 0, slot + 14, slot + 14, 4, A)
    b.append(f'<g transform="translate({cursor_xy[0][0]} {cursor_xy[0][1]})">{cur}'
             f'<animateTransform attributeName="transform" type="translate" calcMode="discrete" '
             f'values="{";".join(f"{x} {y}" for x, y in cursor_xy)}" dur="{dur:g}s" repeatCount="indefinite"/></g>')
    ly = h - 66
    b.append(f'<rect x="24" y="{ly - 18}" width="{w - 48}" height="2" fill="{GD}"/>')
    b.append(text("> SELECTED:", 48, ly, 3, G2))
    for i, name in enumerate(names):
        vals = ";".join("1" if j == i else "0" for j in range(N))
        b.append(f'<g opacity="{1 if i == 0 else 0}">{text(name, 48 + tw("> SELECTED: ", 3) + 6, ly, 3, A, "filter=\"url(#glow)\"")}'
                 f'<animate attributeName="opacity" calcMode="discrete" values="{vals}" dur="{dur:g}s" repeatCount="indefinite"/></g>')
    cnt = f"ITEMS {N:02d}/{N:02d}"
    b.append(text(cnt, w - 48 - tw(cnt, 3), ly, 3, G))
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
    w, h = 1200, 300
    b = []
    t1 = "THANKS FOR PLAYING!"
    b.append(text(t1, (w - tw(t1, 6)) // 2, 34, 6, G, 'filter="url(#glow)"'))
    t2 = "INSERT COIN TO CONTINUE"
    b.append(f'<g>{text(t2, (w - tw(t2, 3)) // 2, 118, 3, A)}{blink(1.1)}</g>')
    t3 = "CONTINUE? "
    full = tw(t3 + "9", 4)
    x = (w - full) // 2
    b.append(text(t3, x, 168, 4, P))
    dx = x + len(t3) * 24
    for i, d in enumerate("9876543210"):
        vals = ";".join("1" if j == i else "0" for j in range(10))
        b.append(f'<g opacity="{1 if i == 0 else 0}">{text(d, dx, 168, 4, P, "filter=\"url(#glow)\"")}'
                 f'<animate attributeName="opacity" calcMode="discrete" values="{vals}" dur="10s" repeatCount="indefinite"/></g>')
    hearts = "$ $ $ $ $"
    b.append(text(hearts, (w - tw(hearts, 3)) // 2, 236, 3, P))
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
    w, h = 1200, 640
    b = []
    rows = [
        ("CONTRIBUTIONS", d["contrib"]), ("CURRENT STREAK", d["streak"]), ("LONGEST STREAK", d["best"]),
        ("COMMITS", d["commits"]), ("PULL REQUESTS", d["prs"]), ("PUBLIC REPOS", d["repos"]),
        ("STARS EARNED", d["stars"]),
    ]
    b.append(text("RANK  STAT", 48, 96, 2, GD))
    b.append(text("SCORE", 48 + 26 * 18, 96, 2, GD))
    for i, (lab, val) in enumerate(rows):
        y = 124 + i * 38
        rank = ["1ST", "2ND", "3RD", "4TH", "5TH", "6TH", "7TH"][i]
        b.append(text(rank, 48, y, 3, P if i == 0 else G2))
        b.append(text(leader(lab, "", 20).rstrip(), 48 + 5 * 18, y, 3, G))
        b.append(text(f"{val:06d}", 48 + 5 * 18 + 21 * 18, y, 3, A, 'filter="url(#glow)"'))
    lx = 690
    b.append(text("TOP LANGUAGES", lx, 96, 2, GD))
    for i, (name, pct) in enumerate(d["langs"]):
        y = 128 + i * 48
        b.append(text(name[:10], lx, y + 4, 2, G))
        blocks = 14
        lit = max(1, round(pct / 100 * blocks))
        for j in range(blocks):
            col = A if j < lit else "#10241a"
            b.append(f'<rect x="{lx + 136 + j * 20}" y="{y}" width="16" height="20" fill="{col}" shape-rendering="crispEdges"/>')
        p = f"{pct:.0f}%" if pct >= 1 else "<1%"
        b.append(text(p, w - 48 - tw(p, 2), y + 4, 2, A))
    # contribution calendar
    cy = 418
    b.append(f'<rect x="24" y="{cy - 22}" width="{w - 48}" height="2" fill="{GD}"/>')
    b.append(text("LAST 12 MONTHS", 48, cy - 8 + 4, 2, GD))
    weeks = d["weeks"][-53:]
    mx = max([c for wk in weeks for c in wk] + [1])
    pal = ["#0f1d14", "#124a2a", "#1c7a42", "#27b35e", G]
    cell, gap = 16, 4
    gx = (w - (len(weeks) * (cell + gap) - gap)) // 2
    gy = cy + 22
    cells = []
    for wi, wk in enumerate(weeks):
        for di, c in enumerate(wk):
            lvl = 0 if c == 0 else (1 if c / mx <= .25 else 2 if c / mx <= .5 else 3 if c / mx <= .75 else 4)
            cells.append(f'<rect x="{gx + wi * (cell + gap)}" y="{gy + di * (cell + gap)}" width="{cell}" height="{cell}" fill="{pal[lvl]}"/>')
    gw = len(weeks) * (cell + gap)
    b.append(f'<clipPath id="wipe"><rect x="{gx - 2}" y="{gy - 2}" height="{7 * (cell + gap) + 4}" width="{gw + 4}">'
             f'<animate attributeName="width" values="0;{gw + 4}" dur="1.8s" fill="freeze"/></rect></clipPath>')
    b.append(f'<g clip-path="url(#wipe)" shape-rendering="crispEdges">{"".join(cells)}</g>')
    fy = gy + 7 * (cell + gap) + 12
    b.append(text(f"UPDATED {d['updated']}", gx, fy, 2, GD))
    lg = "LESS"
    lx2 = gx + gw - 4 - (tw("LESS", 2) + 12 + 5 * 20 + 8 + tw("MORE", 2))
    b.append(text(lg, lx2, fy, 2, GD))
    for i, col in enumerate(pal):
        b.append(f'<rect x="{lx2 + tw(lg, 2) + 12 + i * 20}" y="{fy - 1}" width="16" height="16" fill="{col}"/>')
    b.append(text("MORE", lx2 + tw(lg, 2) + 12 + 5 * 20 + 8, fy, 2, GD))
    alt = (f"High scores. Contributions in the last year: {d['contrib']}. Current streak: {d['streak']} days. "
           f"Longest streak: {d['best']} days. Commits: {d['commits']}. Pull requests: {d['prs']}. "
           f"Public repos: {d['repos']}. Stars: {d['stars']}. Top languages: "
           + ", ".join(f"{nm} {p:.0f}%" if p >= 1 else f"{nm} under 1%" for nm, p in d["langs"]) + ".")
    return panel(w, h, "03", "HI-SCORE", "".join(b), alt)


def quest(snake_path):
    w = 1200
    b = []
    inner_h = 0
    if snake_path and os.path.exists(snake_path):
        s = open(snake_path, encoding="utf-8").read()
        m = re.search(r"<svg\b([^>]*)>", s)
        attrs = m.group(1)
        vb = re.search(r'viewBox="([^"]+)"', attrs).group(1)
        vx, vy, vw, vh = (float(v) for v in vb.split())
        inner = s[m.end():s.rstrip().rfind("</svg>")]
        tw_ = 1100
        inner_h = round(tw_ * vh / vw)
        b.append(f'<svg x="{(w - tw_) // 2}" y="96" width="{tw_}" height="{inner_h}" viewBox="{vb}">{inner}</svg>')
    else:
        inner_h = 160
        msg = "NO SIGNAL"
        b.append(f'<g>{text(msg, (w - tw(msg, 5)) // 2, 150, 5, GD)}{blink(1.2)}</g>')
    h = 96 + inner_h + 70
    q = "QUEST: EAT EVERY COMMIT"
    b.append(text(q, 48, h - 54, 2, G2))
    lv = "STAGE 01"
    b.append(text(lv, w - 48 - tw(lv, 2), h - 54, 2, A))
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
