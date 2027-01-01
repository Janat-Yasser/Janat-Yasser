# Copyright (c) 2026 Janat Yasser. All rights reserved.
"""
Draws the animated cards on the profile README, in a light and a dark version.

    python scripts/build_cards.py        ->  assets/cards/*.svg

Every card is a plain SVG with its own CSS animations, so it plays inside a
GitHub README (which allows no JavaScript). Fonts are subset to the characters
each card uses and embedded, so the cards look the same everywhere. Under
"reduce motion" every animation is switched off and each card shows its final
frame. The "On the bench" card is drawn from now.json, so updating it means
editing that file.

The theme is winter: blue, lavender and gold, on snow or on midnight.

Every number on a card is a result from one of the linked repositories.
"""
import base64
import io
import json
import random
from pathlib import Path
from xml.sax.saxutils import escape

from fontTools import subset
from fontTools.ttLib import TTFont

ROOT = Path(__file__).resolve().parent.parent
FONTS = ROOT / "assets" / "fonts"
OUT = ROOT / "assets" / "cards"

THEMES = {  # winter: snow and midnight, with hints of ice blue, lavender and gold
    "light": dict(card="#fbfcff", ink="#1f2a44", muted="#55617c", faint="#6f7b96", line="#dce4f1", soft="#eef3fb",
                  blue="#3f7fc4", purple="#7d6cc9", gold="#d19a35", goldtext="#8f6410", ice="#a9c8ea", lilac="#c5bcec",
                  sky=["#cfe0f5", "#e3e0f6", "#fbeedb"], orb="#fffaf0", glow="#ffdf9a", star="#ffffff", far="#c3cdea", mid="#a3b3dc",
                  cap="#ffffff", shade="#dfe6f6", hill="#eaf0fb", ground="#ffffff", pine="#5d7aa6", pine2="#8299c4",
                  snow="#ffffff", wood="#7b6a8e", wire="#8c97b5"),
    "dark": dict(card="#111827", ink="#eef2fb", muted="#a9b5cc", faint="#8390ab", line="#26334b", soft="#1a2438",
                 blue="#7db7f0", purple="#b0a1f3", gold="#f0c36b", goldtext="#f0c36b", ice="#4f749e", lilac="#6d62a6",
                 sky=["#0e1630", "#252a58", "#5b4a80"], orb="#fbe6b0", glow="#f0c36b", star="#fdf3d6", far="#3b427a", mid="#2c3566",
                 cap="#cfdaf3", shade="#8e9fd0", hill="#8fa2cf", ground="#c6d3ee", pine="#16213f", pine2="#232f58",
                 snow="#ffffff", wood="#2b2340", wire="#59658c"),
}
FACES = {  # css family -> file
    "Fr": "fraunces-latin-600-normal.woff2",
    "In": "inter-latin-400-normal.woff2",
    "In6": "inter-latin-600-normal.woff2",
    "Jb": "jetbrains-mono-latin-500-normal.woff2",
}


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


class Card:
    """Collects SVG markup and the characters each font needs."""

    def __init__(self, w, h, t, label):
        self.w, self.h, self.t, self.label = w, h, t, label
        self.parts, self.css = [], []
        self.chars = {k: set() for k in FACES}

    def add(self, s):
        self.parts.append(s)

    def text(self, x, y, s, face="In", size=14, fill="ink", anchor="start", cls="", style="", spacing=0):
        self.chars[face].update(s)
        c = self.t.get(fill, fill)
        ls = f' letter-spacing="{spacing}"' if spacing else ""
        klass = f' class="{cls}"' if cls else ""
        st = f' style="{style}"' if style else ""
        self.add(f'<text x="{x}" y="{y}" font-family="{face}" font-size="{size}" fill="{c}" text-anchor="{anchor}"{ls}{klass}{st}>{escape(s)}</text>')

    def frame(self):
        t = self.t
        self.add(f'<rect x="1" y="1" width="{self.w - 2}" height="{self.h - 2}" rx="16" fill="{t["card"]}" stroke="{t["line"]}" stroke-width="1.5"/>')

    def render(self):
        faces = "".join(
            f'@font-face{{font-family:{k};src:url({font_data_uri(f, self.chars[k])}) format("woff2");}}'
            for k, f in FACES.items() if self.chars[k])
        base = (".fade{animation:fade .8s ease-out both}"
                "@keyframes fade{from{opacity:0}to{opacity:1}}"
                ".rise{animation:rise .9s cubic-bezier(.2,.7,.2,1) both}"
                "@keyframes rise{from{opacity:0;transform:translateY(10px)}to{opacity:1;transform:none}}"
                "@media (prefers-reduced-motion: reduce){*{animation:none!important}}")
        return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {self.w} {self.h}" width="{self.w}" height="{self.h}" '
                f'role="img" aria-label="{escape(self.label)}"><title>{escape(self.label)}</title>'
                f'<style>{faces}{base}{"".join(self.css)}</style>{"".join(self.parts)}</svg>')


def delay(s):
    return f"animation-delay:{s}s"


def flake(x, y, r, color, width=1.4, cls="spin"):
    """A six-armed snowflake."""
    arm = f"M0 0V{-r}M0 {-r * .62:.1f}l{-r * .27:.1f} {-r * .27:.1f}M0 {-r * .62:.1f}l{r * .27:.1f} {-r * .27:.1f}"
    arms = "".join(f'<path d="{arm}" transform="rotate({a})"/>' for a in range(0, 360, 60))
    return (f'<g transform="translate({x} {y})" stroke="{color}" stroke-width="{width}" stroke-linecap="round" fill="none">'
            f'<g class="{cls}">{arms}</g></g>')


# ---------------------------------------------------------------- hero
def mountain(x, y, half, base, t, fill):
    """A paper-cut peak with a snow cap, lit from the left."""
    k = (base - y) / half  # slope
    d = half * .3
    cap = f"M{x} {y}L{x - d:.0f} {y + d * k:.0f}l{d * .5:.0f} -7l{d * .35:.0f} 13l{d * .4:.0f} -11l{d * .35:.0f} 12L{x + d:.0f} {y + d * k:.0f}Z"
    side = f"M{x} {y}L{x + d * .25:.0f} {y + d * k * .55:.0f}L{x + d * .6:.0f} {y + d * k + 5:.0f}L{x + d:.0f} {y + d * k:.0f}Z"
    return (f'<path d="M{x - half} {base}L{x} {y}L{x + half} {base}Z" fill="{fill}"/>'
            f'<path d="{cap}" fill="{t["cap"]}"/><path d="{side}" fill="{t["shade"]}"/>')


def pine(x, base, h, t, fill):
    """Four tiers of branches with a little snow on each."""
    out = f'<rect x="{x - h * .03:.1f}" y="{base - h * .1:.1f}" width="{h * .06:.1f}" height="{h * .12:.1f}" fill="{t["wood"]}"/>'
    for i in range(3, -1, -1):
        top, w, d = base - h + i * h * .2, h * (.13 + i * .055), h * .3
        out += (f'<path d="M{x} {top:.1f}Q{x + w * .35:.1f} {top + d * .7:.1f} {x + w:.1f} {top + d:.1f}'
                f'Q{x} {top + d * 1.14:.1f} {x - w:.1f} {top + d:.1f}Q{x - w * .35:.1f} {top + d * .7:.1f} {x} {top:.1f}Z" fill="{fill}"/>'
                f'<path d="M{x} {top:.1f}Q{x - w * .35:.1f} {top + d * .7:.1f} {x - w:.1f} {top + d:.1f}'
                f'Q{x - w * .45:.1f} {top + d * .86:.1f} {x} {top + d * .42:.1f}Z" fill="{t["cap"]}" opacity=".8"/>')
    return out


def snowfall(c, w, h, n, size, secs, color, seed):
    """Falls forever: two copies of the same flakes, one a card-height above the other."""
    rnd = random.Random(seed)
    dots = "".join(f'<circle cx="{rnd.uniform(0, w):.0f}" cy="{rnd.uniform(0, h):.0f}" r="{rnd.uniform(.6, 1) * size:.1f}"/>' for _ in range(n))
    c.add(f'<g class="sway"><g class="fall" style="animation-duration:{secs}s" fill="{color}" opacity=".85">{dots}'
          f'<g transform="translate(0 {-h})">{dots}</g></g></g>')


def hero(t):
    W, H = 880, 340
    c = Card(W, H, t, "Janat Yasser. i code occasionally. A winter evening: snow falling on mountains and pines, "
                      "a cabin with its windows lit, and a string of blue, lavender and gold lights.")
    s = t["sky"]
    c.add(f'<defs><clipPath id="r"><rect x="1" y="1" width="{W - 2}" height="{H - 2}" rx="18"/></clipPath>'
          f'<linearGradient id="sky" x1="0" y1="0" x2=".25" y2="1"><stop offset="0" stop-color="{s[0]}"/>'
          f'<stop offset=".5" stop-color="{s[1]}"/><stop offset=".85" stop-color="{s[2]}"/></linearGradient>'
          f'<radialGradient id="glow"><stop offset="0" stop-color="{t["glow"]}" stop-opacity=".75"/>'
          f'<stop offset="1" stop-color="{t["glow"]}" stop-opacity="0"/></radialGradient></defs>')
    c.css.append(f".fall{{animation:fall 20s linear infinite}}@keyframes fall{{to{{transform:translateY({H}px)}}}}"
                 ".sway{animation:sway 7s ease-in-out infinite alternate}@keyframes sway{from{transform:translateX(-9px)}to{transform:translateX(9px)}}"
                 ".tw{animation:tw 3.4s ease-in-out infinite}@keyframes tw{0%,100%{opacity:1}50%{opacity:.35}}"
                 ".puff{animation:puff 6s ease-out infinite}@keyframes puff{0%{transform:none;opacity:0}20%{opacity:.5}100%{transform:translate(16px,-44px);opacity:0}}")
    c.add(f'<g clip-path="url(#r)"><rect width="{W}" height="{H}" fill="url(#sky)"/>')
    rnd = random.Random(4)
    stars = [(rnd.uniform(20, 860), rnd.uniform(44, 190)) for _ in range(44)]
    for x, y in stars:
        if x < 470 and 66 < y < 176:  # keep the name clear
            continue
        c.add(f'<circle cx="{x:.0f}" cy="{y:.0f}" r="{rnd.uniform(.6, 1.5):.1f}" fill="{t["star"]}" '
              f'class="tw" style="{delay(round(-rnd.uniform(0, 3.4), 1))}"/>')
    c.add(f'<circle cx="716" cy="104" r="78" fill="url(#glow)"/><circle cx="716" cy="104" r="27" fill="{t["orb"]}"/>')
    for x, y, half in [(60, 222, 150), (300, 226, 150), (480, 190, 170), (830, 142, 210)]:
        c.add(mountain(x, y, half, 320, t, t["far"]))
    for x, y, half in [(180, 244, 130), (610, 168, 190), (400, 240, 130)]:
        c.add(mountain(x, y, half, 320, t, t["mid"]))
    snowfall(c, W, H, 46, 1.5, 26, t["snow"], 1)
    c.add(f'<path d="M0 284Q150 262 330 284T640 276T880 262V340H0Z" fill="{t["hill"]}"/>')
    for x, b, h in [(34, 290, 52), (70, 286, 38), (372, 292, 40), (420, 292, 54), (452, 292, 36), (560, 288, 48), (590, 286, 62), (846, 274, 70)]:
        c.add(pine(x, b, h, t, t["pine2"]))
    # the cabin
    c.add(f'<circle cx="716" cy="278" r="62" fill="url(#glow)" class="tw" style="animation-duration:6s"/>')
    for d in (0, 2, 4):
        c.add(f'<circle cx="744" cy="226" r="5" fill="{t["cap"]}" opacity="0" class="puff" style="{delay(d)}"/>')
    c.add(f'<rect x="738" y="230" width="11" height="24" fill="{t["wood"]}"/><rect x="736" y="227" width="15" height="5" rx="2.5" fill="{t["cap"]}"/>'
          f'<rect x="680" y="260" width="74" height="40" fill="{t["wood"]}"/>'
          f'<path d="M717 226L766 264H668Z" fill="{t["cap"]}"/><path d="M717 240L748 264H686Z" fill="{t["wood"]}"/>'
          f'<rect x="689" y="270" width="16" height="15" rx="1.5" fill="{t["gold"]}"/><rect x="729" y="270" width="16" height="15" rx="1.5" fill="{t["gold"]}"/>'
          f'<path d="M697 270v15M689 277.5h16M737 270v15M729 277.5h16" stroke="{t["wood"]}" stroke-width="1.3"/>'
          f'<path d="M710 300v-20a7 7 0 0 1 14 0v20Z" fill="{t["purple"]}"/><circle cx="717" cy="257" r="3.5" fill="{t["gold"]}"/>')
    c.add(f'<path d="M0 312Q190 284 420 308T880 292V340H0Z" fill="{t["ground"]}"/>')
    for x, b, h in [(498, 314, 62), (530, 316, 84), (640, 308, 66), (790, 306, 92), (822, 308, 64), (22, 318, 66)]:
        c.add(pine(x, b, h, t, t["pine"]))
    snowfall(c, W, H, 26, 2.7, 15, t["snow"], 2)
    # string lights
    wire, bulbs, k = "M-4 8", "", 0
    for x0, x1, dip in [(-4, 290, 26), (290, 590, 26), (590, 884, 26)]:
        wire += f"Q{(x0 + x1) / 2:.0f} {8 + 2 * dip} {x1} 8"
        for i in range(1, 8):
            u = i / 8
            bx, by = x0 + (x1 - x0) * u, 8 + 4 * dip * u * (1 - u)
            col = t[("gold", "blue", "purple")[k % 3]]
            bulbs += (f'<g class="tw" style="{delay(round(-(k * 1.3 % 3.4), 1))}"><circle cx="{bx:.0f}" cy="{by + 6:.0f}" r="8" fill="{col}" opacity=".22"/>'
                      f'<ellipse cx="{bx:.0f}" cy="{by + 6:.0f}" rx="3.2" ry="4.4" fill="{col}"/></g>')
            k += 1
    c.add(f'<path d="{wire}" fill="none" stroke="{t["wire"]}" stroke-width="1.3"/>{bulbs}</g>')
    c.text(48, 128, "Janat Yasser", "Fr", 62, "ink", cls="rise", style=delay(0.1))
    c.text(52, 166, "i code occasionally", "In", 17.5, "ink", cls="rise", style=delay(0.35))
    c.add(f'<rect x="1" y="1" width="{W - 2}" height="{H - 2}" rx="18" fill="none" stroke="{t["line"]}" stroke-width="1.5"/>')
    return c


# ---------------------------------------------------------------- big cards
SPIN = ".spin{animation:spin 40s linear infinite}@keyframes spin{to{transform:rotate(360deg)}}"


def card_base(t, title, lines, footer, label, accent="blue"):
    c = Card(430, 250, t, label)
    c.frame()
    c.text(26, 46, title, "Fr", 24, "ink")
    c.css.append(SPIN)
    c.add(flake(394, 38, 11, t[accent]))
    for i, l in enumerate(lines):
        c.text(26, 182 + i * 20, l, "In", 13.5, "muted")
    c.text(26, 230, footer, "Jb", 10, "faint", spacing=1.4)
    return c


def ecg_beat(x, v=False):
    """One beat starting at x, 64 px wide. Normal: P, narrow QRS, T. V: no P, wide tall QRS, inverted T."""
    b = 120
    if not v:
        return (f"M{x} {b} l8 0 q4 -7 8 0 l6 0 l3 4 l4 -40 l4 48 l3 -12 l6 0 q7 -12 14 0 l7 0")
    return f"M{x} {b} l10 0 l6 6 l9 -52 l10 70 l7 -24 q8 14 16 0 l6 0"


def cardiosim(t):
    c = card_base(t, "CardioSim",
                  ["An ECG monitor whose CNN labels every beat. On unseen",
                   "patients: 91% of ventricular beats caught, 90% precise."],
                  "PYTHON · PYQT5 · MIT-BIH · PAPER",
                  "CardioSim: an animated ECG trace with ventricular beats highlighted. 91% of ventricular beats caught, 90% precise, on unseen patients.")
    t_ = t
    seq = "NNNVNNNNVNNN"
    w = 64
    normal, ventric, labels = [], [], []
    for rep in range(2):
        for i, s in enumerate(seq):
            x = (rep * len(seq) + i) * w
            (ventric if s == "V" else normal).append(ecg_beat(x, s == "V"))
            if s == "V":
                labels.append(x + 20)
    period = len(seq) * w
    c.add(f'<defs><clipPath id="ecg"><rect x="26" y="62" width="378" height="92" rx="8"/></clipPath>'
          f'<linearGradient id="fadeR" x1="0" x2="1"><stop offset="0" stop-color="{t_["card"]}" stop-opacity="0"/>'
          f'<stop offset="1" stop-color="{t_["card"]}"/></linearGradient></defs>')
    c.add(f'<rect x="26" y="62" width="378" height="92" rx="8" fill="{t_["soft"]}"/>')
    c.css.append(f".scroll{{animation:scroll 9s linear infinite}}@keyframes scroll{{from{{transform:translateX(26px)}}to{{transform:translateX({26 - period}px)}}}}")
    vlab = "".join(f'<text x="{x}" y="72" font-family="Jb" font-size="10" fill="{t_["goldtext"]}">V</text>' for x in labels)
    c.chars["Jb"].update("V")
    c.add(f'<g clip-path="url(#ecg)"><g class="scroll">'
          f'<path d="{" ".join(normal)}" stroke="{t_["blue"]}" stroke-width="1.8" fill="none" stroke-linejoin="round"/>'
          f'<path d="{" ".join(ventric)}" stroke="{t_["gold"]}" stroke-width="2.2" fill="none" stroke-linejoin="round"/>'
          f'{vlab}</g></g>')
    c.add(f'<rect x="364" y="62" width="40" height="92" fill="url(#fadeR)"/>')
    return c


def rag(t):
    c = card_base(t, "RAG Faithfulness Detector",
                  ["Does an AI answer say what its sources say? It checks",
                   "claim by claim, without calling a language model."],
                  "PYTHON · SCIKIT-LEARN · LIVE DEMO · PAPER",
                  "RAG Faithfulness Detector: held-out accuracy rose from 46% (version 1) to 86% (version 2).", "purple")
    c.text(26, 78, "held-out set, written before the rules existed", "In", 12, "faint")
    c.css.append(".grow{transform-box:fill-box;transform-origin:left center;animation:grow 1.4s cubic-bezier(.3,.8,.2,1) both}"
                 "@keyframes grow{from{transform:scaleX(0)}to{transform:scaleX(1)}}")
    full = 290
    for i, (lab, v, col, d) in enumerate([("v1", 0.46, "lilac", 0.3), ("v2", 0.86, "purple", 0.9)]):
        yy = 96 + i * 32
        c.text(26, yy + 15, lab, "Jb", 12, "muted")
        c.add(f'<rect x="58" y="{yy}" width="{full}" height="20" rx="5" fill="{t["soft"]}"/>')
        c.add(f'<rect x="58" y="{yy}" width="{full * v:.0f}" height="20" rx="5" fill="{t[col]}" class="grow" style="{delay(d)}"/>')
        c.text(58 + full + 12, yy + 15, f"{round(v * 100)}%", "Jb", 13, "ink", cls="fade", style=delay(d + 1.1))
    return c


def roboforge(t):
    c = card_base(t, "RoboForge",
                  ["Describe a robot once: get firmware, ROS 2 packages and",
                   "wiring docs, then watch it drive before you build it."],
                  "TYPESCRIPT · NEXT.JS · LIVE DEMO",
                  "RoboForge: a robot drives around obstacles in a 2D simulator, its distance sensor's ray sweeping ahead.", "gold")
    c.add(f'<rect x="26" y="62" width="378" height="98" rx="8" fill="{t["soft"]}" stroke="{t["line"]}"/>')
    for gx in range(26 + 42, 404, 42):
        c.add(f'<line x1="{gx}" y1="62" x2="{gx}" y2="160" stroke="{t["line"]}" stroke-width="1"/>')
    for (bx, by, bw, bh) in [(120, 74, 34, 30), (250, 118, 40, 30)]:
        c.add(f'<rect x="{bx}" y="{by}" width="{bw}" height="{bh}" rx="4" fill="{t["card"]}" stroke="{t["line"]}" stroke-width="1.5"/>')
    c.add(f'<circle cx="345" cy="98" r="15" fill="{t["card"]}" stroke="{t["line"]}" stroke-width="1.5"/>')
    route = "M50 136 C 95 136, 95 136, 160 132 S 225 84, 290 92 S 370 140, 330 146 S 160 150, 90 112 S 40 136, 50 136 Z"
    c.add(f'<path d="{route}" fill="none" stroke="{t["purple"]}" stroke-opacity=".5" stroke-width="1.5" stroke-dasharray="3 5"/>')
    c.css.append(".ray{animation:ray 1.2s ease-in-out infinite alternate}@keyframes ray{from{opacity:.25}to{opacity:.9}}")
    c.add(f'<g><g class="ray"><line x1="0" y1="0" x2="38" y2="0" stroke="{t["blue"]}" stroke-width="1.6" stroke-dasharray="3 3"/></g>'
          f'<circle r="8" fill="{t["card"]}" stroke="{t["gold"]}" stroke-width="2.4"/>'
          f'<path d="M-2 -4 L4 0 L-2 4 Z" fill="{t["gold"]}"/>'
          f'<animateMotion dur="11s" repeatCount="indefinite" rotate="auto" path="{route}"/></g>')
    return c


def ham(t):
    """Validation -> official test, mean of five draws of each split."""
    c = card_base(t, "The Leaky Split",
                  ["Photos of the same mole on both sides of the split made",
                   "validation overstate the real score by 11.7 points."],
                  "PYTHON · HAM10000 · 5 DRAWS PER SPLIT",
                  "ham10000: split by image, balanced accuracy falls from 0.845 on validation to 0.728 on the official test. "
                  "Split by lesion, from 0.770 to 0.722.", "blue")
    c.css.append(".draw{stroke-dasharray:190;stroke-dashoffset:190;animation:draw 1.3s cubic-bezier(.6,0,.2,1) forwards}"
                 "@keyframes draw{to{stroke-dashoffset:0}}@media (prefers-reduced-motion: reduce){.draw{stroke-dashoffset:0}}")
    x0, x1, y = 150, 320, lambda v: 138 - (v - .72) / .125 * 66
    for x, lab in [(x0, "validation"), (x1, "official test")]:
        c.add(f'<line x1="{x}" y1="66" x2="{x}" y2="143" stroke="{t["line"]}" stroke-width="1.5" stroke-dasharray="3 4"/>')
        c.text(x, 157, lab, "In", 11, "faint", "middle")
    for v0, v1, name, col, dy, d in [(.845, .728, "by image", "gold", -2, .3), (.770, .722, "by lesion", "blue", 9, .6)]:
        c.add(f'<path d="M{x0} {y(v0):.1f}L{x1} {y(v1):.1f}" stroke="{t[col]}" stroke-width="3" stroke-linecap="round" class="draw" style="{delay(d)}"/>')
        for x, v in [(x0, v0), (x1, v1)]:
            c.add(f'<circle cx="{x}" cy="{y(v):.1f}" r="5" fill="{t[col]}" stroke="{t["card"]}" stroke-width="1.5"/>')
        c.text(x0 - 13, y(v0) + 1, name, "In6", 12, "ink", "end")
        c.text(x0 - 13, y(v0) + 15, f"{v0:.3f}", "Jb", 11, "muted", "end")
        c.text(x1 + 13, y(v1) + dy, f"{v1:.3f}", "Jb", 11, "muted")
    return c


def bench(t, now):
    c = Card(880, 138, t, "On the bench now: " + "; ".join(i["title"] for i in now["items"]))
    c.frame()
    c.text(28, 44, "On the bench", "Fr", 22, "ink")
    c.text(852, 42, f"UPDATED {now['updated'].upper()}", "Jb", 10, "faint", "end", spacing=1.2)
    c.css.append(SPIN)
    for i, it in enumerate(now["items"][:3]):
        x = 28 + i * 287
        running = it.get("status") == "running"
        c.add(flake(x + 9, 83, 9, t["gold" if running else ("blue", "blue", "purple")[i]], 1.5, "spin" if running else ""))
        c.text(x + 25, 80, it["title"], "In6", 13, "ink")
        c.text(x + 25, 99, it["detail"], "In", 11.2, "muted")
        c.text(x + 25, 117, it.get("status", "").upper(), "Jb", 9.5, "goldtext" if running else "faint", spacing=1.2)
    return c


# ---------------------------------------------------------------- small tiles
def tile(t, title, sub, label):
    c = Card(280, 132, t, label)
    c.frame()
    c.text(20, 38, title, "Fr", 17.5, "ink")
    c.text(260, 36, "LIVE ↗", "Jb", 10, "goldtext", "end", spacing=1.2)
    c.text(20, 58, sub, "In", 12, "muted")
    return c


def algoviz(t):
    c = tile(t, "AlgoViz", "Sorts, paths and trees, step by step.", "AlgoViz: bars swapping places as a sort runs.")
    hs = [22, 40, 14, 34, 28, 46, 18, 30, 38, 24, 44, 16]
    x0, w, gap, base = 20, 15, 5, 116
    c.css.append(".swapA{animation:swapA 3.2s ease-in-out infinite}.swapB{animation:swapB 3.2s ease-in-out infinite}"
                 "@keyframes swapA{0%,25%{transform:none}45%,100%{transform:translateX(40px)}}"
                 "@keyframes swapB{0%,25%{transform:none}45%,100%{transform:translateX(-40px)}}"
                 ".hot{animation:hot 3.2s ease-in-out infinite}@keyframes hot{0%,15%,55%,100%{opacity:0}22%,45%{opacity:1}}")
    for i, h in enumerate(hs):
        x = x0 + i * (w + gap)
        cls = "swapA" if i == 3 else "swapB" if i == 5 else ""
        if cls:
            c.add(f'<g class="{cls}"><rect x="{x}" y="{base - h}" width="{w}" height="{h}" rx="3" fill="{t[("ice", "blue", "lilac", "purple")[i % 4]]}"/>'
                  f'<rect x="{x}" y="{base - h}" width="{w}" height="{h}" rx="3" fill="{t["gold"]}" class="hot"/></g>')
        else:
            c.add(f'<rect x="{x}" y="{base - h}" width="{w}" height="{h}" rx="3" fill="{t[("ice", "blue", "lilac", "purple")[i % 4]]}"/>')
    return c


def sysplay(t):
    c = tile(t, "Systems Playground", "Huffman, a key-value store, packets.",
             "Systems Playground: a Huffman tree being built; the sample text shrinks by 44%.")
    nodes = {"r": (110, 72), "a": (70, 92), "b": (150, 92), "c": (48, 112), "d": (92, 112), "e": (130, 112), "f": (172, 112)}
    edges = [("r", "a", "0"), ("r", "b", "1"), ("a", "c", "0"), ("a", "d", "1"), ("b", "e", "0"), ("b", "f", "1")]
    c.css.append(".edge{stroke-dasharray:40;stroke-dashoffset:40;animation:edge 4s ease-out infinite}"
                 "@keyframes edge{0%{stroke-dashoffset:40}30%,85%{stroke-dashoffset:0}100%{stroke-dashoffset:0;opacity:0}}"
                 ".node{animation:node 4s ease-out infinite}@keyframes node{0%,10%{opacity:0}25%,85%{opacity:1}100%{opacity:0}}"
                 "@media (prefers-reduced-motion: reduce){.edge{stroke-dashoffset:0}}")
    for k, (a, b, bit) in enumerate(edges):
        (xa, ya), (xb, yb) = nodes[a], nodes[b]
        c.add(f'<line x1="{xa}" y1="{ya}" x2="{xb}" y2="{yb}" stroke="{t["ice"]}" stroke-width="1.5" class="edge" style="{delay(k * 0.15)}"/>')
        c.text((xa + xb) / 2 + (-7 if bit == "0" else 5), (ya + yb) / 2 + 2, bit, "Jb", 9, "faint")
    for k, (x, yv) in nodes.items():
        col = t["purple"] if k in "cdef" else t["blue"]
        c.add(f'<circle cx="{x}" cy="{yv}" r="5" fill="{col}" class="node" style="{delay(0.2)}"/>')
    c.text(260, 100, "44%", "Jb", 20, "goldtext", "end", cls="fade", style=delay(0.8))
    c.text(260, 116, "smaller", "In", 11, "muted", "end")
    return c


def attendly(t):
    c = tile(t, "Attendly", "Attendance, warned before the limit.",
             "Attendly: an attendance grid fills in; one student's row turns gold before they hit the absence limit.")
    c.css.append(".dot{animation:fill 6s ease-out infinite}@keyframes fill{0%{opacity:.15}8%,92%{opacity:1}100%{opacity:.15}}")
    rows, cols = 4, 12
    absent = {(2, 2), (2, 5), (2, 7), (2, 9), (0, 6), (3, 3)}
    for r in range(rows):
        for k in range(cols):
            x, yv = 26 + k * 19, 76 + r * 12
            miss = (r, k) in absent
            col = t["gold"] if (miss and r == 2) else t["lilac"] if miss else t["blue"]
            op = ".9" if not miss or r == 2 else ".5"
            c.add(f'<circle cx="{x}" cy="{yv}" r="4" fill="{col}" fill-opacity="{op}" class="dot" style="{delay(k * 0.18)}"/>')
    c.add(f'<rect x="10" y="{76 + 2 * 12 - 7}" width="7" height="14" rx="2" fill="{t["gold"]}" class="fade" style="{delay(2.2)}"/>')
    return c


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    now = json.loads((ROOT / "now.json").read_text(encoding="utf-8"))
    builders = {"hero": hero, "cardiosim": cardiosim, "rag": rag, "roboforge": roboforge,
                "ham10000": ham, "bench": lambda t: bench(t, now), "algoviz": algoviz, "sysplay": sysplay, "attendly": attendly}
    for name, build in builders.items():
        for theme, t in THEMES.items():
            (OUT / f"{name}-{theme}.svg").write_text(build(t).render(), encoding="utf-8")
    print("cards ->", OUT)


if __name__ == "__main__":
    main()
