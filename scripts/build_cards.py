# Copyright (c) 2026 Janat Yasser. All rights reserved.
"""
Draws the pictures on the profile README, in a light and a dark version.

    python scripts/build_cards.py        ->  assets/cards/*.svg

    hero       my name over a winter ridgeline drawn in fine lines, with a little snow
    projects   a slideshow, one project at a time, each with a figure of its own result
               (-phone: words under the figure; -still: all of them, for "reduce motion")
    private    private projects, names and last-commit dates only, from private.json
    bench      what I'm working on, from now.json

Everything is plain SVG with CSS animations, because a GitHub README allows no
JavaScript. Fonts are subset to the characters used and embedded. Under "reduce
motion" nothing moves and every picture is complete.

Every number is a result from one of the linked repositories.
"""
import base64
import io
import json
import math
import random
import textwrap
from pathlib import Path
from xml.sax.saxutils import escape

from fontTools import subset
from fontTools.ttLib import TTFont

ROOT = Path(__file__).resolve().parent.parent
FONTS = ROOT / "assets" / "fonts"
OUT = ROOT / "assets" / "cards"

THEMES = {
    "light": dict(card="#fcfcfe", sky="#e9eef8", glow="#ece6f7", ink="#1d2536", muted="#566077", faint="#6f7990", line="#e0e5ef", rule="#d3dae8",
                  blue="#3f78b8", purple="#7a66c4", gold="#b07c22", snow="#9fb2d2"),
    "dark": dict(card="#0f141f", sky="#151d31", glow="#2b2740", ink="#eceff7", muted="#a3adc2", faint="#8590a8", line="#222b3d", rule="#2e394f",
                 blue="#7fb0e6", purple="#a797ec", gold="#dcb36a", snow="#dfe7f7"),
}
FACES = {  # css family -> file
    "Fr": "fraunces-latin-340-normal.woff2",
    "Dm": "dm-sans-latin-400-normal.woff2",
    "Dm5": "dm-sans-latin-500-normal.woff2",
}
SECONDS = 7  # per slide


class Canvas:
    """Collects SVG markup, CSS, and the characters each font needs."""

    def __init__(self, t):
        self.t, self.parts, self.css = t, [], []
        self.chars = {k: set() for k in FACES}

    def add(self, s):
        self.parts.append(s)

    def text(self, x, y, s, face="Dm", size=14, fill="muted", anchor="start", spacing=0):
        self.chars[face].update(s)
        ls = f' letter-spacing="{spacing}"' if spacing else ""
        self.add(f'<text x="{x:g}" y="{y:g}" font-family="{face}" font-size="{size}" fill="{self.t[fill]}" text-anchor="{anchor}"{ls}>{escape(s)}</text>')

    def line(self, x1, y1, x2, y2, stroke="rule", width=1, extra=""):
        self.add(f'<line x1="{x1:g}" y1="{y1:g}" x2="{x2:g}" y2="{y2:g}" stroke="{self.t[stroke]}" stroke-width="{width}"{extra}/>')

    def dot(self, x, y, r, fill, extra=""):
        self.add(f'<circle cx="{x:g}" cy="{y:g}" r="{r:g}" fill="{self.t[fill]}"{extra}/>')

    def panel(self, w, h, x=0):
        self.add(f'<rect x="{x + .75:g}" y=".75" width="{w - 1.5:g}" height="{h - 1.5:g}" rx="14" fill="{self.t["card"]}" stroke="{self.t["line"]}" stroke-width="1.2"/>')

    def render(self, w, h, label):
        faces = "".join(f'@font-face{{font-family:{k};src:url({font_data_uri(f, self.chars[k])}) format("woff2");}}' for k, f in FACES.items() if self.chars[k])
        css = "".join(dict.fromkeys(self.css))
        return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" role="img" aria-label="{escape(label)}">'
                f'<title>{escape(label)}</title><style>{faces}{css}@media (prefers-reduced-motion: reduce){{*{{animation:none!important}}}}</style>'
                f'{"".join(self.parts)}</svg>')


def font_data_uri(file, chars):
    font = TTFont(FONTS / file)
    opts = subset.Options()
    opts.flavor = "woff2"
    opts.layout_features = ["kern", "liga"]
    opts.name_IDs = []
    s = subset.Subsetter(opts)
    s.populate(text="".join(sorted(chars | {" "})))
    s.subset(font)
    buf = io.BytesIO()
    font.flavor = "woff2"
    font.save(buf)
    return "data:font/woff2;base64," + base64.b64encode(buf.getvalue()).decode()


# ---------------------------------------------------------------- header
def ridge(rnd, base, height, w):
    """One ridgeline: a few sharp peaks, a little roughness, flat under the name."""
    peaks = [(rnd.uniform(.3, 1.02) * w, rnd.uniform(.35, 1), rnd.uniform(38, 95)) for _ in range(7)]
    rough, pts = 0, []
    for x in range(-6, w + 7, 6):
        rough = rough * .72 + rnd.uniform(-1, 1)
        rise = max(h * math.exp(-abs(x - cx) / s) for cx, h, s in peaks)
        open_ = 1 / (1 + math.exp(-(x - w * .47) / 52))  # 0 on the left, 1 on the right
        pts.append(f"{x} {base - rise * height * open_ - rough * (.5 + 1.5 * open_):.1f}")
    return "M" + "L".join(pts)


def hero(t):
    w, h = 820, 280
    c = Canvas(t)
    c.css.append(".draw{stroke-dasharray:1;animation:draw 3.2s cubic-bezier(.5,0,.2,1) both}@keyframes draw{from{stroke-dashoffset:1}}"
                 f".fall{{animation:fall 40s linear infinite}}@keyframes fall{{to{{transform:translateY({h}px)}}}}"
                 ".sway{animation:sway 11s ease-in-out infinite alternate}@keyframes sway{from{transform:translateX(-7px)}to{transform:translateX(7px)}}")
    c.add(f'<defs><clipPath id="frame"><rect width="{w}" height="{h}" rx="14"/></clipPath>'
          f'<linearGradient id="sky" x2="1" y2=".7"><stop offset=".1" stop-color="{t["card"]}"/><stop offset=".6" stop-color="{t["sky"]}"/><stop offset="1" stop-color="{t["glow"]}"/></linearGradient>'
          f'<linearGradient id="ice" gradientUnits="userSpaceOnUse" x1="0" x2="{w}"><stop stop-color="{t["blue"]}" stop-opacity=".15"/><stop offset=".45" stop-color="{t["blue"]}"/>'
          f'<stop offset="1" stop-color="{t["purple"]}"/></linearGradient>'
          f'<linearGradient id="sun" gradientUnits="userSpaceOnUse" x1="0" x2="{w}"><stop offset=".2" stop-color="{t["gold"]}" stop-opacity="0"/><stop offset=".55" stop-color="{t["gold"]}"/>'
          f'<stop offset="1" stop-color="{t["gold"]}"/></linearGradient></defs><g clip-path="url(#frame)"><rect width="{w}" height="{h}" fill="url(#sky)"/>')
    rnd = random.Random(26)
    n = 15
    for i in range(n):
        d = ridge(rnd, 158 + i * 9.4, 112 - i * 6.2, w)
        gold = i == 4
        c.add(f'<path d="{d}V{h + 4}H-6Z" fill="{t["card"]}" fill-opacity=".82"/>'
              f'<path d="{d}" fill="none" stroke="url(#{"sun" if gold else "ice"})" stroke-width="{1.7 if gold else 1}" stroke-opacity="{1 if gold else .35 + .5 * i / n:.2f}" '
              f'stroke-linejoin="round" pathLength="1" class="draw" style="animation-delay:{i * .09:.2f}s"/>')
    for count, size, secs, op in ((46, .9, 46, .55), (22, 1.5, 30, .8)):
        flakes = "".join(f'<circle cx="{rnd.uniform(0, w):.0f}" cy="{rnd.uniform(0, h):.0f}" r="{rnd.uniform(.6, 1) * size:.1f}"/>' for _ in range(count))
        c.add(f'<g class="sway"><g class="fall" style="animation-duration:{secs}s" fill="{t["snow"]}" opacity="{op}">{flakes}<g transform="translate(0 {-h})">{flakes}</g></g></g>')
    c.add(f'</g><rect x=".75" y=".75" width="{w - 1.5}" height="{h - 1.5}" rx="14" fill="none" stroke="{t["line"]}" stroke-width="1.2"/>')
    c.text(44, 86, "Janat Yasser", "Fr", 42, "ink")
    c.text(46, 114, "i code occasionally", "Dm", 15)
    return c.render(w, h, "Janat Yasser. i code occasionally. A winter mountain ridgeline drawn in fine blue and lavender lines, one of them gold, with a little snow falling.")


# ---------------------------------------------------------------- figures, each drawn in a 440 x 200 box
def fig_ecg(c):
    t, b, w = c.t, 112, 62

    def beat(x, v):
        if v:
            return f"M{x} {b}h10l6 7l9 -74l10 98l7 -31q8 17 15 0h5"
        return f"M{x} {b}h8q4 -7 8 0h6l3 4l4 -52l4 62l3 -14h5q7 -13 14 0h7"
    seq = "NNNVNNNNVNN"
    period = len(seq) * w
    c.css.append(f".ecg{{animation:ecg 15s linear infinite}}@keyframes ecg{{to{{transform:translateX(-{period}px)}}}}")
    c.add('<clipPath id="ecg-box"><rect width="440" height="200"/></clipPath>')
    for y in range(20, 200, 32):
        c.line(0, y, 440, y, "line")
    for x in range(12, 440, 32):
        c.line(x, 4, x, 196, "line")
    beats = {k: "".join(beat(i * w, s == "V") for i, s in enumerate(seq * 2) if s == k) for k in "NV"}
    c.add(f'<g clip-path="url(#ecg-box)"><g class="ecg" fill="none" stroke-linejoin="round" stroke-linecap="round"><path d="{beats["N"]}" stroke="{t["blue"]}" stroke-width="1.6"/>'
          f'<path d="{beats["V"]}" stroke="{t["gold"]}" stroke-width="2"/></g></g>')


def fig_split(c):
    x0, x1 = 120, 330

    def y(v):
        return 158 - (v - .72) / .125 * 118
    for x, lab in ((x0, "validation"), (x1, "official test")):
        c.line(x, 24, x, 166)
        c.text(x, 188, lab, size=12, fill="faint", anchor="middle")
    for v0, v1, name, col, dy in ((.845, .728, "split by photo", "gold", -3), (.770, .722, "split by mole", "blue", 12)):
        c.line(x0, y(v0), x1, y(v1), col, 1.8)
        for x, v in ((x0, v0), (x1, v1)):
            c.dot(x, y(v), 4, col, f' stroke="{c.t["card"]}" stroke-width="2"')
        c.text(x0 - 14, y(v0) - 2, name, "Dm5", 12.5, "ink", "end")
        c.text(x0 - 14, y(v0) + 14, f"{v0:.3f}", size=12, anchor="end")
        c.text(x1 + 14, y(v1) + dy, f"{v1:.3f}", size=12)


def fig_robot(c):
    t = c.t
    for x in range(14, 440, 23):
        for y in range(12, 200, 22):
            c.dot(x, y, .9, "rule")
    for x, y, w, h in ((96, 30, 62, 46), (232, 112, 70, 44)):
        c.add(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="3" fill="{t["card"]}" stroke="{t["faint"]}" stroke-width="1.1"/>')
    c.add(f'<circle cx="356" cy="82" r="23" fill="{t["card"]}" stroke="{t["faint"]}" stroke-width="1.1"/>')
    route = "M48 60C48 120 90 122 150 112S214 40 290 32S414 40 410 96S352 178 300 174S120 180 84 158S48 110 48 60Z"
    c.css.append(f'.bot{{offset-path:path("{route}");offset-rotate:auto;offset-distance:31%;animation:bot 18s linear infinite}}@keyframes bot{{from{{offset-distance:0%}}to{{offset-distance:100%}}}}')
    rays = "".join(f'<path d="M9 0L{9 + 34 * math.cos(a):.1f} {34 * math.sin(a):.1f}"/>' for a in (-.6, -.3, 0, .3, .6))
    c.add(f'<path d="{route}" fill="none" stroke="{t["purple"]}" stroke-width="1.4" stroke-dasharray="2 5"/>'
          f'<g class="bot"><g stroke="{t["blue"]}" stroke-width="1" opacity=".75">{rays}</g><circle r="8.5" fill="{t["card"]}" stroke="{t["gold"]}" stroke-width="1.8"/>'
          f'<path d="M-2.500 -3.500L4 0L-2.500 3.500Z" fill="{t["gold"]}"/></g>'.replace(".500", ".5"))


def fig_dots(c):
    """A hundred answers each: one dot is one percent."""
    for x0, score, name, col in ((44, 46, "version 1", "blue"), (246, 86, "version 2", "purple")):
        for i in range(100):
            x, y = x0 + i % 10 * 14.5, 20 + i // 10 * 14.5
            if i < score:
                c.dot(x, y, 3.9, col)
            else:
                c.add(f'<circle cx="{x:g}" cy="{y:g}" r="3.4" fill="none" stroke="{c.t["rule"]}" stroke-width="1"/>')
        c.text(x0 - 4, 188, f"{score}%", "Dm5", 15, "ink")
        c.text(x0 + 135, 188, name, size=12, fill="faint", anchor="end")


def fig_cold(c):
    """Seven keep-warm sizes and the predictive policy: what each costs, against who still waits."""
    def at(hours, share):
        return 46 + (hours - 40) / 150 * 370, 158 - share / 17 * 138
    c.line(46, 158, 416, 158)
    warm = [(50.0, 14.9), (51.0, 15.5), (64.3, 12.0), (79.2, 10.0), (95.5, 8.8), (127.2, 4.5), (182.2, 1.2)]
    pts = [at(*p) for p in warm]
    c.add(f'<path d="M{"L".join(f"{x:.1f} {y:.1f}" for x, y in pts)}" fill="none" stroke="{c.t["blue"]}" stroke-width="1.6" stroke-linejoin="round"/>')
    for x, y in pts:
        c.dot(round(x, 1), round(y, 1), 3.6, "blue", f' stroke="{c.t["card"]}" stroke-width="1.6"')
    x, y = at(53.9, 15.4)
    c.dot(round(x, 1), round(y, 1), 5, "gold", f' stroke="{c.t["card"]}" stroke-width="2"')
    c.text(x + 13, y + 1, "predictive, 15.4% wait", "Dm5", 12.5, "ink")
    x, y = pts[-1]
    c.text(x + 4, y - 30, "45 kept warm", "Dm5", 12.5, "ink", "end")
    c.text(x + 4, y - 14, "1.2% wait", size=12, anchor="end")
    for hours in (50, 100, 150):
        c.text(at(hours, 0)[0], 176, str(hours), size=11.5, fill="faint", anchor="middle")
    c.text(416, 192, "container-hours", size=11.5, fill="faint", anchor="end")


def fig_ring(c):
    """The model's real answer to one photo."""
    r, x, y, start = 72, 122, 100, 0
    around = 2 * math.pi * r
    for share, col in ((75, "blue"), (24, "gold"), (1, "faint")):
        length = share / 100 * around
        c.add(f'<circle cx="{x}" cy="{y}" r="{r}" fill="none" stroke="{c.t[col]}" stroke-width="7" stroke-dasharray="{max(length - 2.5, 2):.1f} {around:.1f}" '
              f'stroke-dashoffset="{-start:.1f}" transform="rotate(-90 {x} {y})"/>')
        start += length
    c.text(x, y + 10, "75%", "Fr", 34, "ink", "middle")
    for i, (share, name, col) in enumerate(((75, "ordinary mole", "blue"), (24, "actinic keratosis", "gold"), (1, "five others", "faint"))):
        yy = 66 + i * 36
        c.dot(246, yy - 4.5, 4, col)
        c.text(262, yy, name, "Dm5", 13, "ink")
        c.text(416, yy, f"{share}%", size=13, anchor="end")
        if i:
            c.line(246, yy - 22, 416, yy - 22, "line")


# ---------------------------------------------------------------- the slideshow
PROJECTS = [
    ("CardioSim", "An ECG monitor that catches 91% of ventricular beats, on patients it had never seen.", "Python, PyQt5, MIT-BIH", fig_ecg,
     "An ECG trace with the ventricular beats in gold."),
    ("The Leaky Split", "One careless split, and validation flatters the model by 11.7 points.", "HAM10000, five draws per split", fig_split,
     "Split by photo, balanced accuracy falls from 0.845 on validation to 0.728 on the official test. Split by mole, from 0.770 to 0.722."),
    ("RoboForge", "Describe a robot, get its firmware and ROS 2 code, and watch it drive before you build it.", "TypeScript, Next.js", fig_robot,
     "A robot seen from above, steering around obstacles."),
    ("RAG Faithfulness", "Does an AI answer say what its sources say? Checked claim by claim, no language model.", "Python, scikit-learn", fig_dots,
     "Accuracy on a held-out set: 46% for version 1, 86% for version 2."),
    ("Cold Starts", "How many requests wait when a rush starts, and what it costs to keep servers warm.", "Simulated in plain Python", fig_cold,
     "With predictive scaling 15.4% of requests wait, for 54 container-hours. With 45 containers kept warm 1.2% wait, for 182."),
    ("Lesion Service", "A photo in, seven calibrated probabilities out. A research demo, not a medical device.", "FastAPI, ONNX, Docker", fig_ring,
     "One real answer: ordinary mole 75%, actinic keratosis 24%, five others 1%."),
]
LABEL = "Projects, one at a time. " + " ".join(f"{name}: {words} {alt}" for name, words, _, _, alt in PROJECTS)
WIDE, TALL = (820, 264), (460, 366)


def slide(c, k, size):
    """Words beside the figure when there's room, under it when there isn't."""
    name, words, made_with, figure, _ = PROJECTS[k]
    w, h = size
    c.panel(w, h)
    if size == WIDE:
        c.text(44, 74, name, "Fr", 30, "ink")
        for i, l in enumerate(textwrap.wrap(words, 34)):
            c.text(44, 108 + i * 23, l, size=15.5)
        c.text(44, 222, made_with, size=12.5, fill="faint")
        c.add('<g transform="translate(346 32)">')
    else:
        c.text(28, 272, name, "Fr", 32, "ink")
        for i, l in enumerate(textwrap.wrap(words, 46)):
            c.text(28, 303 + i * 25, l, size=18.5)
        c.add('<g transform="translate(10 20)">')
    figure(c)
    c.add("</g>")


def slideshow(t, size):
    c = Canvas(t)
    (w, h), n, step = size, len(PROJECTS), size[0] + 16

    def steps(by):
        return "".join(f"{k / n * 100:.2f}%{{transform:translateX({k * by}px);animation-timing-function:linear}}"
                       f"{(k + .88) / n * 100:.2f}%{{transform:translateX({k * by}px);animation-timing-function:cubic-bezier(.7,0,.2,1)}}" for k in range(n))
    bar, x0 = 30, w / 2 - n * 15
    c.css.append(f".deck{{animation:deck {n * SECONDS}s infinite}}@keyframes deck{{{steps(-step)}100%{{transform:translateX({-n * step}px)}}}}"
                 f".mark{{animation:mark {n * SECONDS}s infinite}}@keyframes mark{{{steps(bar)}100%{{transform:none}}}}")
    c.add(f'<clipPath id="window"><rect width="{w}" height="{h}"/></clipPath><g clip-path="url(#window)"><g class="deck">')
    for k in range(n + 1):  # the first one again at the end, so the loop has no seam
        c.add(f'<g transform="translate({k * step} 0)">')
        slide(c, k % n, size)
        c.add("</g>")
    c.add("</g></g>")
    for k in range(n):
        c.line(x0 + k * bar + 4, h + 16, x0 + (k + 1) * bar - 4, h + 16, "rule", 2)
    c.line(x0 + 4, h + 16, x0 + bar - 4, h + 16, "gold", 2, ' class="mark"')
    return c.render(w, h + 22, LABEL)


def still(t):
    """Every slide at once, two to a row, for "reduce motion"."""
    c = Canvas(t)
    w, h = TALL
    for k in range(len(PROJECTS)):
        c.add(f'<g transform="translate({k % 2 * (w + 12)} {k // 2 * (h + 12)})">')
        slide(c, k, TALL)
        c.add("</g>")
    return c.render(w * 2 + 12, (h + 12) * ((len(PROJECTS) + 1) // 2) - 12, LABEL)


# ---------------------------------------------------------------- two short lists
def listing(t, title, rows, label):
    c = Canvas(t)
    w, h = 404, 214
    c.panel(w, h)
    c.text(28, 46, title, "Fr", 21, "ink")
    for i, (name, note, live) in enumerate(rows):
        y = 78 + i * 27
        if i:
            c.line(28, y - 18, w - 28, y - 18, "line")
        c.text(28, y, name, "Dm5", 13.5, "ink")
        c.text(w - 28, y, note, size=12.5, fill="gold" if live else "faint", anchor="end")
    return c.render(w, h, label)


def private(t, data):
    rows = [(i["name"], i["last"], False) for i in data["items"][:5]]
    return listing(t, "Private, for now", rows, "Private projects and their last commits: " + ", ".join(f"{n}, {d}" for n, d, _ in rows))


def bench(t, data):
    rows = [(i["title"], i["status"], i["status"] == "running") for i in data["items"][:5]]
    return listing(t, "On the bench", rows, "On the bench: " + "; ".join(f"{n} ({s})" for n, s, _ in rows))


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    now, hidden = (json.loads((ROOT / f).read_text(encoding="utf-8")) for f in ("now.json", "private.json"))
    for theme, t in THEMES.items():
        pictures = {"hero": hero(t), "projects": slideshow(t, WIDE), "projects-phone": slideshow(t, TALL), "projects-still": still(t),
                    "private": private(t, hidden), "bench": bench(t, now)}
        for name, picture in pictures.items():
            (OUT / f"{name}-{theme}.svg").write_text(picture, encoding="utf-8")
    print("cards ->", OUT)


if __name__ == "__main__":
    main()
