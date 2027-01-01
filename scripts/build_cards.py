# Copyright (c) 2026 Janat Yasser. All rights reserved.
"""
Draws the profile README as a winter pinboard, in a light and a dark version.

    python scripts/build_cards.py        ->  assets/cards/*.svg

Every pin is a plain SVG with its own CSS animations, so it plays inside a
GitHub README (which allows no JavaScript). It snows in the header and the slides. Fonts are
subset to the characters each pin uses and embedded, so the pins look the same
everywhere. Under "reduce motion" nothing moves and each pin shows a complete
still frame.

The projects are a slideshow: one picture, one project at a time, with a version
with larger words for phones and a stacked, unmoving one for "reduce motion".
"On the bench" is drawn from now.json and "Still wrapped" from private.json
(names and dates only), so updating them means editing those files.

Every number on a pin is a result from one of the linked repositories.
"""
import base64
import io
import json
import random
import re
import textwrap
from pathlib import Path
from xml.sax.saxutils import escape

from fontTools import subset
from fontTools.ttLib import TTFont

ROOT = Path(__file__).resolve().parent.parent
FONTS = ROOT / "assets" / "fonts"
OUT = ROOT / "assets" / "cards"

# `skies` are the picture backgrounds (top, bottom); every pin picks one.
THEMES = {
    "light": dict(card="#fdfdff", ink="#2a3352", muted="#5c6784", line="#e1e6f3", blue="#5b93d1", purple="#8f7fd6",
                  gold="#e0a93f", goldtext="#8a6112", ice="#a8c9ea", lilac="#c8bff0", snow="#ffffff", track="#ffffff",
                  hero=["#cddff6", "#e2dcf7", "#fbe6dc"], orb="#fffaf0", glow="#ffe0a0",
                  hills=["#cfd6ef", "#b5c0e4", "#98a8d6"], pines=["#8fa2cf", "#6c83b6", "#4f6799"],
                  lake="#dbe6f8", bank="#ffffff", wood="#7a6790", pale="#ffffff",
                  skies=dict(ice=("#cfe1f6", "#e9f1fc"), lilac=("#dcd5f6", "#f1edfd"), dawn=("#dcd8f5", "#fdeedd"), mist=("#d3def5", "#ece7fb"))),
    "dark": dict(card="#131a2c", ink="#eef1fb", muted="#a9b4cf", line="#28334f", blue="#86bbf2", purple="#b5a6f5",
                 gold="#f3c874", goldtext="#f3c874", ice="#5d84b3", lilac="#7c70b8", snow="#ffffff", track="#101730",
                 hero=["#0f1733", "#2a2c60", "#77588f"], orb="#fdebbd", glow="#f3c874",
                 hills=["#484a86", "#363b72", "#272e5c"], pines=["#2b3466", "#1e2750", "#141b3a"],
                 lake="#5a5f9c", bank="#cdd8f1", wood="#2a2140", pale="#d5dff5",
                 skies=dict(ice=("#15264a", "#274872"), lilac=("#221f4c", "#443a78"), dawn=("#1f2250", "#66507f"), mist=("#18224a", "#3a3f78"))),
}
FACES = {  # css family -> file
    "Fr": "fraunces-soft-latin-450-italic.woff2",
    "Nu": "nunito-latin-400-normal.woff2",
    "Nu7": "nunito-latin-700-normal.woff2",
    "Ca": "caveat-latin-600-normal.woff2",
}
STILL = "@media (prefers-reduced-motion: reduce)"


def font_data_uri(file, chars):
    font = TTFont(FONTS / file)
    missing = {ch for ch in chars if ord(ch) not in font.getBestCmap()}
    if missing:
        raise SystemExit(f"{file} has no glyph for {missing}")
    opts = subset.Options()
    opts.flavor = "woff2"
    opts.layout_features = ["kern", "liga", "calt"]
    opts.name_IDs = []
    s = subset.Subsetter(opts)
    s.populate(text="".join(sorted(chars | {" "})))
    s.subset(font)
    buf = io.BytesIO()
    font.flavor = "woff2"
    font.save(buf)
    return "data:font/woff2;base64," + base64.b64encode(buf.getvalue()).decode()


def delay(s):
    return f"animation-delay:{s:.2f}s"


class Pin:
    """A rounded card: a picture on top with snow falling in it, a snowdrift, then words."""

    def __init__(self, w, h, t, label, sky=None, art=0):
        self.w, self.h, self.t, self.label, self.art = w, h, t, label, art
        self.parts, self.css = [], []
        self.chars = {k: set() for k in FACES}
        # the 4px margin is the gap between pins
        self.add(f'<defs><clipPath id="c"><rect x="4" y="4" width="{w - 8}" height="{h - 8}" rx="24"/></clipPath></defs>'
                 f'<g clip-path="url(#c)"><rect width="{w}" height="{h}" fill="{t["card"]}"/>')
        if sky:
            a, b = t["skies"][sky]
            self.add(f'<linearGradient id="sky" x2=".3" y2="1"><stop stop-color="{a}"/><stop offset="1" stop-color="{b}"/></linearGradient>'
                     f'<rect width="{w}" height="{art + 14}" fill="url(#sky)"/>')
            self.snow(w // 10, 1.6, 17, w + len(label))  # behind the drawing, so it never covers a label
            self.snow(w // 22, 2.8, 10, w + len(label) + 1)

    def add(self, s):
        self.parts.append(s)

    def text(self, x, y, s, face="Nu", size=13.5, fill="muted", anchor="start", cls="", style=""):
        self.chars[face].update(s)
        c = self.t.get(fill, fill)
        klass = f' class="{cls}"' if cls else ""
        st = f' style="{style}"' if style else ""
        self.add(f'<text x="{x}" y="{y}" font-family="{face}" font-size="{size}" fill="{c}" text-anchor="{anchor}"{klass}{st}>{escape(s)}</text>')

    def snow(self, n, size, secs, seed, h=None, opacity=.9):
        """Falls forever: two copies of the same flakes, one a picture-height above the other."""
        h = h or self.art + 14
        rnd = random.Random(seed)
        dots = "".join(f'<circle cx="{rnd.uniform(0, self.w):.0f}" cy="{rnd.uniform(0, h):.0f}" r="{rnd.uniform(.55, 1) * size:.1f}"/>'
                       for _ in range(n))
        self.add(f'<g class="sway" style="animation-duration:{secs * .37:.1f}s"><g class="fall" style="animation-duration:{secs}s" '
                 f'fill="{self.t["snow"]}" opacity="{opacity}">{dots}<g transform="translate(0 {-h})">{dots}</g></g></g>')
        self.css.append(f".fall{{animation:fall 20s linear infinite}}@keyframes fall{{to{{transform:translateY({h}px)}}}}")

    def words(self, title, sentence, big):
        """The snowdrift, and under it a title and one sentence. `big` sets them larger, for small screens."""
        w, a = self.w, self.art
        self.add(f'<path d="M0 {a}C{w * .18:.0f} {a - 15} {w * .32:.0f} {a - 9} {w * .5:.0f} {a}S{w * .84:.0f} {a + 9} {w} {a - 7}V{self.h}H0Z" fill="{self.t["card"]}"/>')
        self.text(26, a + (39 if big else 31), title, "Fr", 30 if big else 21, "ink")
        for i, l in enumerate(textwrap.wrap(sentence, 50) if big else [sentence]):
            self.text(26, a + (67 + i * 24 if big else 51), l, "Nu", 20 if big else 11.8)

    def body(self):
        return ("".join(self.parts) + f'</g><rect x="4.75" y="4.75" width="{self.w - 9.5}" height="{self.h - 9.5}" rx="23.5" fill="none" '
                f'stroke="{self.t["line"]}" stroke-width="1.5"/>')

    def style(self):
        return BASE + "".join(dict.fromkeys(self.css))

    def render(self):
        return svg(self.w, self.h, self.label, fonts(self.chars) + self.style(), self.body())


BASE = (".sway{animation:sway 6s ease-in-out infinite alternate}"
        "@keyframes sway{from{transform:translateX(-8px)}to{transform:translateX(8px)}}"
        ".rise{animation:rise 1.1s cubic-bezier(.2,.7,.2,1) both}"
        "@keyframes rise{from{opacity:0;transform:translateY(10px)}to{opacity:1;transform:none}}"
        ".tw{animation:tw 3.6s ease-in-out infinite}@keyframes tw{0%,100%{opacity:1}50%{opacity:.5}}")


def fonts(chars):
    return "".join(f'@font-face{{font-family:{k};src:url({font_data_uri(f, chars[k])}) format("woff2");}}' for k, f in FACES.items() if chars[k])


def svg(w, h, label, css, body):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" role="img" aria-label="{escape(label)}">'
            f'<title>{escape(label)}</title><style>{css}{STILL}{{*{{animation:none!important}}}}</style>{body}</svg>')


def pine(x, base, h, fill, snow=None, decor=""):
    """A soft, rounded pine: three overlapping tiers."""
    out = f'<rect x="{x - h * .035:.1f}" y="{base - h * .12:.1f}" width="{h * .07:.1f}" height="{h * .14:.1f}" rx="1" fill="{fill}"/>'
    for i in (2, 1, 0):
        top, w, d = base - h + i * h * .23, h * (.17 + i * .065), h * .42
        out += (f'<path d="M{x} {top:.1f}C{x + w * .25:.1f} {top + d * .5:.1f} {x + w * .7:.1f} {top + d * .8:.1f} {x + w:.1f} {top + d * .92:.1f}'
                f'Q{x} {top + d * 1.16:.1f} {x - w:.1f} {top + d * .92:.1f}C{x - w * .7:.1f} {top + d * .8:.1f} {x - w * .25:.1f} {top + d * .5:.1f} {x} {top:.1f}Z" fill="{fill}"/>')
        if snow:
            out += (f'<path d="M{x} {top:.1f}C{x - w * .25:.1f} {top + d * .5:.1f} {x - w * .7:.1f} {top + d * .8:.1f} {x - w:.1f} {top + d * .92:.1f}'
                    f'Q{x - w * .35:.1f} {top + d * .78:.1f} {x} {top + d * .34:.1f}Z" fill="{snow}" opacity=".85"/>')
    return out + decor


def flake(x, y, r, color, width=1.3, secs=40):
    """A six-armed snowflake, turning slowly."""
    arm = f"M0 0V{-r}M0 {-r * .6:.1f}l{-r * .28:.1f} {-r * .28:.1f}M0 {-r * .6:.1f}l{r * .28:.1f} {-r * .28:.1f}"
    arms = "".join(f'<path d="{arm}" transform="rotate({a})"/>' for a in range(0, 360, 60))
    return (f'<g transform="translate({x} {y})" stroke="{color}" stroke-width="{width}" stroke-linecap="round" fill="none">'
            f'<g class="spin" style="animation-duration:{secs}s">{arms}</g></g>')


SPIN = ".spin{animation:spin 40s linear infinite}@keyframes spin{to{transform:rotate(360deg)}}"


def cottage(x, y, s, t):
    """A small house with lit windows; (x, y) is the middle of its doorstep."""
    return (f'<g transform="translate({x} {y}) scale({s})"><circle cy="-14" r="52" fill="url(#glow)" class="tw" style="animation-duration:6s"/>'
            f'<rect x="12" y="-60" width="9" height="24" rx="1.5" fill="{t["wood"]}"/><rect x="10" y="-63" width="13" height="5" rx="2.5" fill="{t["pale"]}"/>'
            f'<path d="M-27 -32L0 -56L27 -32V0H-27Z" fill="{t["wood"]}"/>'
            f'<path d="M-36 -27Q-37 -32 -32 -35L-5 -59Q0 -63 5 -59L32 -35Q37 -32 36 -27Q32 -24 28 -28L0 -51L-28 -28Q-32 -24 -36 -27Z" fill="{t["pale"]}"/>'
            f'<rect x="-20" y="-25" width="12" height="13" rx="3" fill="{t["gold"]}"/><rect x="8" y="-25" width="12" height="13" rx="3" fill="{t["gold"]}"/>'
            f'<path d="M-6 0V-15a6 6 0 0 1 12 0V0Z" fill="{t["purple"]}"/></g>')


# ---------------------------------------------------------------- header
def hero(t):
    w, h = 820, 330
    c = Pin(w, h, t, "Janat Yasser. i code occasionally. Snow falling on a frozen lake at dusk, with layered hills, pines, "
                     "three cottages with their lights on, and a big soft moon.")
    s = t["hero"]
    c.add(f'<linearGradient id="sky" x2=".1" y2="1"><stop stop-color="{s[0]}"/><stop offset=".45" stop-color="{s[1]}"/><stop offset=".78" stop-color="{s[2]}"/></linearGradient>'
          f'<radialGradient id="glow"><stop stop-color="{t["glow"]}" stop-opacity=".6"/><stop offset="1" stop-color="{t["glow"]}" stop-opacity="0"/></radialGradient>'
          f'<filter id="soft" x="-20%" y="-60%" width="140%" height="220%"><feGaussianBlur stdDeviation="15"/></filter>'
          f'<rect width="{w}" height="{h}" fill="url(#sky)"/>')
    c.css.append(SPIN + ".drift{animation:drift 14s ease-in-out infinite alternate}@keyframes drift{from{transform:translateX(-26px)}to{transform:translateX(26px)}}"
                 ".flurry{animation:flurry 16s linear infinite}@keyframes flurry{from{transform:translate(0,-40px)}50%{transform:translate(26px,165px)}to{transform:translate(-6px,370px)}}"
                 f"{STILL}{{.flurry{{transform:translateY(var(--y))}}}}")
    # northern lights
    for d, col, o, sec in [("M-40 90C120 20 240 120 420 62S700 30 880 84", "blue", .34, 15), ("M-40 150C160 96 300 160 470 112S740 90 880 138", "purple", .36, 19)]:
        c.add(f'<path d="{d}" stroke="{t[col]}" stroke-width="34" fill="none" opacity="{o}" filter="url(#soft)" class="drift" style="animation-duration:{sec}s"/>')
    rnd = random.Random(9)
    for _ in range(46):
        x, y = rnd.uniform(20, 800), rnd.uniform(16, 150)
        if not (270 < x < 550 and 60 < y < 150):  # keep the name clear
            c.add(f'<circle cx="{x:.0f}" cy="{y:.0f}" r="{rnd.uniform(.6, 1.5):.1f}" fill="{t["orb"]}" class="tw" style="{delay(-rnd.uniform(0, 3.6))}"/>')
    c.add(f'<circle cx="668" cy="82" r="80" fill="url(#glow)"/><circle cx="668" cy="82" r="27" fill="{t["orb"]}"/>')
    c.add('<g transform="translate(0 -70)">')  # the land, drawn for a 400px tall picture
    far, mid, near = t["hills"]
    c.add(f'<path d="M0 262C70 216 130 214 210 250C270 210 340 200 420 246C500 196 590 190 660 236C720 206 770 204 820 226V400H0Z" fill="{far}"/>'
          f'<path d="M0 282C110 240 190 254 290 280C390 250 480 250 570 276C660 244 750 246 820 264V400H0Z" fill="{mid}"/>')
    p1, p2, p3 = t["pines"]
    for x, b, ht in [(44, 288, 44), (70, 284, 56), (98, 288, 40), (232, 292, 42), (256, 290, 54), (452, 290, 40), (474, 288, 52), (498, 290, 44),
                     (700, 282, 52), (726, 280, 64), (752, 284, 46), (778, 282, 56)]:
        c.add(pine(x, b, ht, p1))
    # the lake, and the moon in it
    c.add(f'<path d="M0 290C160 280 300 292 430 288S700 278 820 286V400H0Z" fill="{t["pale"]}" opacity=".9"/>'
          f'<ellipse cx="452" cy="330" rx="300" ry="28" fill="{t["lake"]}"/>')
    for i, (y, r) in enumerate([(313, 30), (322, 42), (331, 34), (340, 24), (348, 14)]):
        c.add(f'<rect x="{648 - r}" y="{y}" width="{2 * r}" height="3.4" rx="1.7" fill="{t["glow"]}" opacity=".75" class="tw" style="{delay(-i * .7)}"/>')
    for x, y, sc in [(176, 306, .82), (338, 300, .7), (560, 298, .76)]:
        c.add(cottage(x, y, sc, t))
    for x, b, ht in [(128, 312, 60), (216, 310, 48), (388, 302, 44), (606, 302, 52)]:
        c.add(pine(x, b, ht, p2, t["pale"]))
    c.add(f'<path d="M0 352C120 326 240 346 380 364S660 372 820 340V400H0Z" fill="{t["bank"]}"/>')
    for x, b, ht in [(30, 366, 104), (78, 362, 70), (738, 372, 84), (786, 366, 122)]:
        c.add(pine(x, b, ht, p3, t["pale"]))
    c.add("</g>")
    c.snow(44, 1.4, 24, 1, h)
    c.snow(28, 2.8, 13, 2, h)
    for i, (x, r, col) in enumerate([(110, 8, "snow"), (262, 6, "snow"), (424, 7, "gold"), (590, 8, "snow"), (720, 6, "snow"), (352, 6, "blue"), (520, 6, "purple")]):
        y = 40 + i * 97 % 270
        c.add(f'<g class="flurry" style="--y:{y}px;{delay(-i * 2.3)}">{flake(x, 0, r, t[col], 1.2, 14)}</g>')
    c.text(410, 102, "Janat Yasser", "Fr", 46, "ink", "middle", cls="rise", style=delay(.1))
    c.text(410, 133, "i code occasionally", "Ca", 23, "ink", "middle", cls="rise", style=delay(.4))
    return c


SLIDE_H = {False: 222, True: 272}  # with small words, with big ones


# ---------------------------------------------------------------- slides
def ecg_beat(x, v=False, b=92):
    """One beat starting at x, 64 px wide. Normal: P, narrow QRS, T. V: no P, wide tall QRS, inverted T."""
    if not v:
        return f"M{x} {b} l8 0 q4 -8 8 0 l6 0 l3 4 l4 -46 l4 55 l3 -13 l6 0 q7 -14 14 0 l8 0"
    return f"M{x} {b} l10 0 l6 7 l9 -62 l10 82 l7 -27 q8 16 16 0 l6 0"


def cardiosim(t, big):
    c = Pin(546, SLIDE_H[big], t, "CardioSim: an ECG trace scrolling through falling snow, its ventricular beats in gold. "
                         "91% of ventricular beats caught, 90% precise, on unseen patients.", "ice", 154)
    seq, w = "NNNVNNNNVNNN", 64
    period = len(seq) * w
    normal, ventric, notes = [], [], []
    for i, s in enumerate(seq * 2):
        (ventric if s == "V" else normal).append(ecg_beat(i * w, s == "V"))
        if s == "V":
            notes.append(f'<text x="{i * w + 26}" y="26" font-family="Ca" font-size="17" fill="{t["goldtext"]}" text-anchor="middle">odd one!</text>')
    c.chars["Ca"].update("odd one!")
    c.css.append(f".scroll{{animation:scroll 13s linear infinite}}@keyframes scroll{{to{{transform:translateX(-{period}px)}}}}")
    c.add(f'<g class="scroll" fill="none" stroke-linejoin="round" stroke-linecap="round"><path d="{"".join(normal)}" stroke="{t["blue"]}" stroke-width="2.4"/>'
          f'<path d="{"".join(ventric)}" stroke="{t["gold"]}" stroke-width="3"/>{"".join(notes)}</g>')
    c.words("CardioSim", "An ECG monitor that catches 91% of ventricular beats, on patients it had never seen.", big)
    return c


def roboforge(t, big):
    c = Pin(546, SLIDE_H[big], t, "RoboForge: a small robot drives through the snow between pine trees, following a dashed trail.", "dawn", 154)
    route = "M70 116C130 128 170 120 210 92S300 36 370 50S486 70 470 102S350 132 290 118S150 66 96 64S30 104 70 116Z"
    c.add(f'<path d="{route}" fill="none" stroke="{t["purple"]}" stroke-width="2" stroke-dasharray="1 8" stroke-linecap="round"/>')
    for x, b, h in [(150, 108, 46), (232, 46, 36), (396, 106, 50), (420, 110, 36), (40, 62, 40), (512, 66, 48), (322, 98, 34)]:
        c.add(pine(x, b, h, t["pines"][1], t["pale"]))
    c.css.append(f'.drive{{offset-path:path("{route}");offset-rotate:0deg;offset-distance:22%;animation:drive 16s linear infinite}}'
                 "@keyframes drive{from{offset-distance:0%}to{offset-distance:100%}}")
    c.add(f'<g class="drive"><circle r="24" fill="{t["gold"]}" opacity=".22"/><path d="M0 -13V-20" stroke="{t["ink"]}" stroke-width="1.6"/>'
          f'<circle cy="-21" r="2.6" fill="{t["gold"]}" class="tw"/><rect x="-13" y="-13" width="26" height="19" rx="7.5" fill="{t["card"]}" stroke="{t["gold"]}" stroke-width="2.2"/>'
          f'<circle cx="-4.5" cy="-4" r="2" fill="{t["ink"]}"/><circle cx="4.5" cy="-4" r="2" fill="{t["ink"]}"/>'
          f'<circle cx="-7" cy="8" r="4" fill="{t["purple"]}"/><circle cx="7" cy="8" r="4" fill="{t["purple"]}"/></g>')
    c.words("RoboForge", "Describe a robot, get its code, and watch it drive before you build it.", big)
    return c


def rag(t, big):
    c = Pin(546, SLIDE_H[big], t, "RAG Faithfulness Detector: two mugs, filled to 46% for version 1 and 86% for version 2, its accuracy on a held-out set.", "lilac", 154)
    c.css.append(".fill{transform-box:fill-box;transform-origin:center bottom;animation:fill 1.8s cubic-bezier(.3,.8,.2,1) both}@keyframes fill{from{transform:scaleY(0)}}"
                 ".steam{animation:steam 4s ease-in-out infinite}@keyframes steam{0%{opacity:0;transform:translateY(5px)}50%{opacity:.8}100%{opacity:0;transform:translateY(-7px)}}")
    for x, b, h in [(44, 160, 78), (92, 158, 52), (462, 160, 56), (508, 158, 86)]:
        c.add(pine(x, b, h, t["pines"][1], t["pale"]))
    top, mh, mw = 56, 70, 56  # the level in each mug is its score
    for i, (x, v, name, col) in enumerate([(178, .46, "v1", "lilac"), (300, .86, "v2", "purple")]):
        c.add(f'<clipPath id="m{i}"><path d="M{x} {top}h{mw}v{mh - 12}q0 12 -12 12h{24 - mw}q-12 0 -12 -12Z"/></clipPath>'
              f'<path d="M{x + mw} {top + 16}h6q12 0 12 14t-12 14h-6" fill="none" stroke="{t["pale"]}" stroke-width="5"/>'
              f'<g clip-path="url(#m{i})"><rect x="{x}" y="{top}" width="{mw}" height="{mh}" fill="{t["track"]}" opacity=".6"/>'
              f'<rect x="{x}" y="{top + mh * (1 - v):.1f}" width="{mw}" height="{mh * v:.1f}" fill="{t[col]}" class="fill" style="{delay(.3 + i * .4)}"/></g>'
              f'<path d="M{x} {top}v{mh - 12}q0 12 12 12h{mw - 24}q12 0 12 -12v{12 - mh}" fill="none" stroke="{t["pale"]}" stroke-width="3" stroke-linecap="round"/>')
        c.text(x + mw / 2, top + mh - 11, f"{round(v * 100)}%", "Nu7", 16, "ink" if i == 0 else "card", "middle")
        c.text(x + mw / 2, top - 30, name, "Ca", 18, "ink", "middle")
        for k in (-8, 8):
            c.add(f'<path d="M{x + mw / 2 + k} {top - 7}q-4 -5 0 -9t0 -8" fill="none" stroke="{t["pale"]}" stroke-width="2" stroke-linecap="round" class="steam" style="{delay(-(i + k) % 4)}"/>')
    c.words("RAG Faithfulness", "Does an AI answer say what its sources say? This one checks, and got from 46% to 86%.", big)
    return c


def ham(t, big):
    c = Pin(546, SLIDE_H[big], t, "The Leaky Split: two slopes. Split by image, balanced accuracy drops from 0.845 on validation to 0.728 on the official test. "
                         "Split by lesion, from 0.770 to 0.722.", "mist", 154)
    for x, b, h in [(38, 160, 70), (500, 158, 84), (460, 160, 46)]:
        c.add(pine(x, b, h, t["pines"][1], t["pale"]))
    x0, x1 = 170, 390

    def y(v):
        return 112 - (v - .72) / .125 * 70
    c.css.append(".sled{animation:sled 5s cubic-bezier(.5,0,.7,1) infinite}@keyframes sled{0%,12%{transform:none;opacity:0}20%{opacity:1}70%{opacity:1}"
                 "80%,100%{transform:translate(var(--dx),var(--dy));opacity:0}}")
    for x, lab in [(x0, "validation"), (x1, "real test")]:
        c.add(f'<path d="M{x} 34V118" stroke="{t["pale"]}" stroke-width="2" stroke-dasharray="1 7" stroke-linecap="round" opacity=".8"/>')
        c.text(x, 135, lab, "Ca", 16, "ink", "middle")
    for v0, v1, name, col, dy in [(.845, .728, "by photo", "gold", -2), (.770, .722, "by mole", "blue", 11)]:
        ya, yb = y(v0), y(v1)
        c.add(f'<path d="M{x0} {ya:.1f}L{x1} {yb:.1f}" stroke="{t[col]}" stroke-width="3.6" stroke-linecap="round"/>'
              f'<circle cx="{x0}" cy="{ya:.1f}" r="5.5" fill="{t[col]}"/><circle cx="{x1}" cy="{yb:.1f}" r="5.5" fill="{t[col]}"/>'
              f'<circle cx="{x0}" cy="{ya - 6:.1f}" r="4" fill="{t["snow"]}" opacity="0" class="sled" style="--dx:{x1 - x0}px;--dy:{yb - ya:.1f}px;{delay(0 if col == "gold" else 1)}"/>')
        c.text(x0 - 11, round(ya, 1) - 1, name, "Nu7", 11.5, "ink", "end")
        c.text(x0 - 11, round(ya, 1) + 12, f"{v0:.3f}", "Nu", 11.5, "ink", "end")
        c.text(x1 + 11, round(yb, 1) + dy, f"{v1:.3f}", "Nu", 11.5, "ink")
    c.words("The Leaky Split", "One careless split, and validation flatters the model by 11.7 points.", big)
    return c


def coldstart(t, big):
    c = Pin(546, SLIDE_H[big], t, "Cold Starts: guests wait in the snow while an inn lights its rooms one by one. When a rush starts, 15.5% of requests wait; "
                         "with 45 containers always warm, 1.2% do, for 3.6 times the container-hours.", "mist", 154)
    for x, b, h in [(40, 156, 74), (78, 158, 50), (500, 156, 82), (462, 158, 48)]:
        c.add(pine(x, b, h, t["pines"][1], t["pale"]))
    c.css.append(".lit{animation:lit 12s ease-out infinite}@keyframes lit{0%{opacity:0}4%,90%{opacity:1}100%{opacity:0}}"
                 ".hop{animation:hop 1.6s ease-in-out infinite}@keyframes hop{0%,70%,100%{transform:none}85%{transform:translateY(-4px)}}")
    x0, y0 = 118, 46
    c.add(f'<rect x="{x0 + 146}" y="14" width="13" height="28" rx="2" fill="{t["wood"]}"/><rect x="{x0 + 143}" y="11" width="19" height="6" rx="3" fill="{t["pale"]}"/>'
          f'<rect x="{x0}" y="{y0 - 8}" width="190" height="130" fill="{t["wood"]}"/>'
          f'<path d="M{x0 - 14} {y0 - 2}Q{x0 - 12} {y0 - 10} {x0} {y0 - 14}L{x0 + 18} {y0 - 24}H{x0 + 172}L{x0 + 190} {y0 - 14}Q{x0 + 202} {y0 - 10} {x0 + 204} {y0 - 2}Q{x0 + 198} {y0 + 3} {x0 + 190} {y0 - 1}H{x0}Q{x0 - 8} {y0 + 3} {x0 - 14} {y0 - 2}Z" fill="{t["pale"]}"/>')
    order = [9, 2, 13, 6, 0, 11, 4, 8, 1, 12, 5, 10, 3, 7]
    for i in range(14):
        x, y = x0 + 13 + i % 7 * 25, y0 + 12 + i // 7 * 29
        c.add(f'<rect x="{x}" y="{y}" width="14" height="18" rx="4" fill="{t["ink"]}" opacity=".16"/>')
        k = order.index(i)
        anim = f' class="lit" style="{delay(k * .55)}"' if k > 2 else ""
        c.add(f'<rect x="{x}" y="{y}" width="14" height="18" rx="4" fill="{t["gold"]}"{anim}/>')
    c.add(f'<path d="M{x0 + 84} 158v-36a11 11 0 0 1 22 0v36Z" fill="{t["purple"]}"/><circle cx="{x0 + 101}" cy="136" r="1.6" fill="{t["gold"]}"/>')
    for i, col in enumerate(["blue", "purple", "gold", "lilac", "blue"]):  # the queue
        x, h = 334 + i * 24, (28, 34, 25, 32, 27)[i]
        c.add(f'<g class="hop" style="{delay(-i * .37)}"><rect x="{x - 8}" y="{152 - h}" width="16" height="{h + 6}" rx="8" fill="{t[col]}"/>'
              f'<circle cx="{x}" cy="{150 - h}" r="6.5" fill="{t["pale"]}"/><path d="M{x - 7} {148 - h}a7 7.5 0 0 1 14 0Z" fill="{t["wood"]}"/>'
              f'<circle cx="{x}" cy="{139 - h}" r="2.4" fill="{t["pale"]}"/></g>')
    c.text(382, 92, "brr, 15.5% of us wait", "Ca", 18, "ink", "middle")
    c.words("Cold Starts", "When a rush starts, 15.5% of requests wait in the cold. What does it cost to fix?", big)
    return c


def lesion(t, big):
    c = Pin(546, SLIDE_H[big], t, "Lesion Service: a photo of a mole in a snow globe, and the model's real answer: ordinary mole 75%, actinic keratosis 24%, "
                         "five others share 1%. A research demo, not a medical device.", "lilac", 154)
    a, b = t["skies"]["ice"]
    c.add(f'<linearGradient id="ball" x2="0" y2="1"><stop stop-color="{a}"/><stop offset="1" stop-color="{b}"/></linearGradient>'
          f'<path d="M84 124h72l9 20q1 5 -5 5H80q-6 0 -5 -5Z" fill="{t["wood"]}"/><rect x="82" y="120" width="76" height="8" rx="4" fill="{t["gold"]}"/>'
          f'<circle cx="120" cy="72" r="54" fill="url(#ball)"/><path d="M73 98Q96 86 120 97T167 98A54 54 0 0 1 73 98Z" fill="{t["pale"]}"/>'
          + pine(86, 102, 36, t["pines"][1], t["pale"]) + pine(155, 103, 30, t["pines"][1], t["pale"])
          + '<g transform="translate(121 70) rotate(-7)"><rect x="-25" y="-31" width="50" height="60" rx="4" fill="#fff"/>'  # a polaroid of the mole
            '<rect x="-20" y="-26" width="40" height="40" rx="2" fill="#f1cdb9"/>'
            '<path d="M-8 -12q3 -6 9 -4q3 -4 8 -1q6 2 4 7q4 4 -1 8q-3 5 -9 2q-6 4 -10 -1q-5 -5 -1 -11Z" fill="#7d5040"/>'
            '<path d="M1 -9q4 -2 6 2M-4 -3q1 4 5 4" stroke="#5d382e" stroke-width="2.4" stroke-linecap="round" fill="none"/>'
            '<path d="M-14 7h.1M14 -20h.1M-15 -19h.1" stroke="#c99a84" stroke-width="2" stroke-linecap="round"/></g>')
    rnd = random.Random(3)
    c.css.append(".globe{animation:globe 7s linear infinite}@keyframes globe{to{transform:translateY(108px)}}")
    dots = [(rnd.uniform(72, 168), rnd.uniform(18, 126), rnd.uniform(1.2, 2.4)) for _ in range(18)]
    c.add('<clipPath id="inside"><circle cx="120" cy="72" r="53"/></clipPath><g clip-path="url(#inside)"><g class="globe" fill="#fff">'
          + "".join(f'<circle cx="{x:.0f}" cy="{y - k:.0f}" r="{r:.1f}"/>' for x, y, r in dots for k in (0, 108)) + "</g></g>"
          + f'<circle cx="120" cy="72" r="54" fill="none" stroke="{t["pale"]}" stroke-width="4"/>'
            '<path d="M80 52q8 -18 24 -24" fill="none" stroke="#fff" stroke-width="5" stroke-linecap="round" opacity=".75"/>')
    c.css.append(".grow{transform-box:fill-box;transform-origin:left center;animation:grow 1.5s cubic-bezier(.3,.8,.2,1) both}@keyframes grow{from{transform:scaleX(0)}}")
    for i, (name, v, col) in enumerate([("ordinary mole", 75, "blue"), ("actinic keratosis", 24, "purple"), ("five others", 1, "gold")]):
        y = 34 + i * 38
        c.text(226, y, name, "Nu7", 12.5, "ink")
        c.add(f'<rect x="226" y="{y + 7}" width="230" height="11" rx="5.5" fill="{t["track"]}" opacity=".6"/>'
              f'<rect x="226" y="{y + 7}" width="{max(230 * v / 100, 2.3):.1f}" height="11" rx="{5.5 if v > 5 else 1.1}" fill="{t[col]}" class="grow" style="{delay(.3 + i * .25)}"/>')
        c.text(470, y + 17, f"{v}%", "Nu7", 14, "ink")
    c.words("Lesion Service", "A photo in, seven calibrated probabilities out. A research demo, not a medical device.", big)
    return c


# ---------------------------------------------------------------- two quiet cards: nothing moves here
def quiet(t, title, note, label, sky):
    c = Pin(410, 176, t, label)
    a, b = t["skies"][sky]
    c.add(f'<linearGradient id="sky" x2="1" y2=".5"><stop stop-color="{a}"/><stop offset="1" stop-color="{b}"/></linearGradient><rect width="410" height="176" fill="url(#sky)"/>')
    c.text(28, 42, title, "Fr", 21, "ink")
    c.text(382, 41, note, "Ca", 16, "ink", "end")
    return c


def wrapped(t, private):
    """Private projects: names and dates only."""
    items = private["items"]
    c = quiet(t, "Still wrapped", "private, last commits", "Still wrapped, private for now: " + ", ".join(f"{i['name']} (last commit {i['last']})" for i in items), "lilac")
    c.add(f'<path d="M0 156C70 146 130 160 210 154S350 146 410 156V176H0Z" fill="{t["bank"]}"/>')
    step = 366 / len(items)
    for i, it in enumerate(items):
        x, (box, bow) = 22 + step * (i + .5), (("blue", "gold"), ("purple", "pale"), ("gold", "purple"), ("lilac", "gold"), ("ice", "purple"))[i % 5]
        w, h, y = 36, (28, 25, 31, 26, 29)[i % 5], 156
        c.text(round(x, 1), 78, it["name"], "Fr", 15.5, "ink", "middle")
        c.text(round(x, 1), 96, it["last"].lower(), "Ca", 15.5, "goldtext", "middle")
        c.add(f'<rect x="{x - w / 2:.1f}" y="{y - h}" width="{w}" height="{h}" rx="4" fill="{t[box]}"/>'
              f'<rect x="{x - w / 2 - 2.5:.1f}" y="{y - h - 3}" width="{w + 5}" height="9" rx="3" fill="{t[box]}" stroke="{t["ink"]}" stroke-opacity=".14"/>'
              f'<rect x="{x - 3:.1f}" y="{y - h - 3}" width="6" height="{h + 3}" fill="{t[bow]}"/>'
              f'<path d="M{x:.1f} {y - h - 3}q-13 -1 -11 -8t11 8q9 -15 11 -8t-11 8Z" fill="{t[bow]}"/>')
    return c


def bench(t, now):
    items = now["items"][:3]
    c = quiet(t, "On the bench", f"as of {now['updated']}", "On the bench: " + "; ".join(f"{i['title']} ({i['status']})" for i in items), "mist")
    for k, it in enumerate(items):
        y, run = 82 + k * 31, it["status"] == "running"
        c.add(flake(36, y - 5, 8, t["gold"] if run else t["purple"], 1.4))
        c.text(56, y, it["title"], "Nu7", 13.5, "ink")
        c.text(382, y, it["status"], "Ca", 17, "goldtext" if run else "muted", "end")
    return c


# ---------------------------------------------------------------- the slideshow
SECONDS = 6  # per slide


def scoped(pin, name):
    """A pin's markup and CSS with every id, class and animation renamed, so many pins can share one file."""
    body = re.sub(r'class="([^"]+)"', lambda m: 'class="' + " ".join(f"{name}-{k}" for k in m.group(1).split()) + '"', pin.body())
    body = re.sub(r'\bid="', f'id="{name}-', body).replace("url(#", f"url(#{name}-")
    css = re.sub(r"(@keyframes |animation:)(?!none)([a-zA-Z])", rf"\1{name}-\2", pin.style())
    css = re.sub(r"\.([a-zA-Z][\w-]*)(?=\{)", rf".{name}-\1", css)
    return body, css


def merged(slides):
    """Every slide's picture and CSS, ready to place, with one shared set of fonts."""
    chars, css, bodies = {k: set() for k in FACES}, [], []
    for name, pin in slides.items():
        body, style = scoped(pin, name)
        bodies.append(body)
        css.append(style)
        for f in FACES:
            chars[f] |= pin.chars[f]
    return bodies, chars, css


def place(body, x, y, pin):
    return f'<svg x="{x}" y="{y}" width="{pin.w}" height="{pin.h}" viewBox="0 0 {pin.w} {pin.h}">{body}</svg>'


def slideshow(slides):
    """One project at a time, sliding past forever."""
    bodies, chars, css = merged(slides)
    first = next(iter(slides.values()))
    t, n, w, h, step = first.t, len(slides), first.w, first.h, first.w + 10

    def steps(size):
        return "".join(f"{k / n * 100:.2f}%{{transform:translateX({k * size}px);animation-timing-function:linear}}"
                       f"{(k + .86) / n * 100:.2f}%{{transform:translateX({k * size}px);animation-timing-function:cubic-bezier(.6,0,.25,1)}}" for k in range(n))

    dot, x0 = 14, w / 2 - (n - 1) * 7
    css.append(f".deck{{animation:deck {n * SECONDS}s infinite}}@keyframes deck{{{steps(-step)}100%{{transform:translateX({-n * step}px)}}}}"
               f".dot{{animation:dot {n * SECONDS}s infinite}}@keyframes dot{{{steps(dot)}100%{{transform:none}}}}")
    row = "".join(place(b, k * step, 0, first) for k, b in enumerate(bodies + bodies[:1]))  # the first again, so the loop has no seam
    dots = "".join(f'<circle cx="{x0 + k * dot:g}" cy="{h + 9}" r="2.6" fill="{t["lilac"]}"/>' for k in range(n))
    return svg(w, h + 18, "Projects, one at a time. " + " ".join(p.label for p in slides.values()), fonts(chars) + "".join(css),
               f'<clipPath id="window"><rect width="{w}" height="{h}"/></clipPath><g clip-path="url(#window)"><g class="deck">{row}</g></g>'
               f'{dots}<circle cx="{x0:g}" cy="{h + 9}" r="3.8" fill="{t["gold"]}" class="dot"/>')


def still(slides):
    """Every slide at once, two to a row, for "reduce motion"."""
    bodies, chars, css = merged(slides)
    first = next(iter(slides.values()))
    w, h = first.w, first.h
    return svg(w * 2 + 4, h * ((len(slides) + 1) // 2), "Projects. " + " ".join(p.label for p in slides.values()), fonts(chars) + "".join(css),
               "".join(place(b, k % 2 * (w + 4), k // 2 * h, first) for k, b in enumerate(bodies)))


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    now, private = (json.loads((ROOT / f).read_text(encoding="utf-8")) for f in ("now.json", "private.json"))
    builders = {"cardiosim": cardiosim, "ham": ham, "roboforge": roboforge, "rag": rag, "coldstart": coldstart, "lesion": lesion}
    for theme, t in THEMES.items():
        small, big = ({name: build(t, size) for name, build in builders.items()} for size in (False, True))
        pictures = {"hero": hero(t).render(), "bench": bench(t, now).render(), "wrapped": wrapped(t, private).render(),
                    "projects": slideshow(small), "projects-phone": slideshow(big), "projects-still": still(big)}
        for name, picture in pictures.items():
            (OUT / f"{name}-{theme}.svg").write_text(picture, encoding="utf-8")
    print("cards ->", OUT)


if __name__ == "__main__":
    main()
