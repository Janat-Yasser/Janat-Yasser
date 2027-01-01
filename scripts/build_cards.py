# Copyright (c) 2026 Janat Yasser. All rights reserved.
"""
Draws the profile README out of contribution-graph cells.

    python scripts/build_cards.py        ->  assets/cards/*.svg, and "Now" in README.md

Every picture is a grid of the same small squares in the same five purples.
The header is my name in cells above the real calendar (data/contributions.json,
saved by fetch_contributions.py). Each project card draws its idea in cells.

The cards are plain SVG with CSS animations, so they play inside a GitHub README.
Fonts are subset and embedded. Under "reduce motion" nothing moves and each card
shows a complete still frame. Every number on a card comes from the linked repository.
"""
import base64
import io
import json
import random
import re
from datetime import date, timedelta
from pathlib import Path
from xml.sax.saxutils import escape

from fontTools import subset
from fontTools.ttLib import TTFont

ROOT = Path(__file__).resolve().parent.parent
FONTS = ROOT / "assets" / "fonts"
OUT = ROOT / "assets" / "cards"

BG = "#0d1117"  # GitHub's own dark background, so the cards have no visible edge there
INK, MUTED, FAINT = "#eceaf4", "#a9a6b8", "#7f7c90"
LEVELS = ["#000000", "#3d0a56", "#68369b", "#8354bd", "#a885f2"]  # none -> most
FUTURE = "#161b22"
FACES = {
    "In": "inter-latin-400-normal.woff2",
    "In6": "inter-latin-600-normal.woff2",
    "Jb": "jetbrains-mono-latin-500-normal.woff2",
}


def font_data_uri(file, chars):
    font = TTFont(FONTS / file, recalcTimestamp=False)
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

    def __init__(self, w, h, label):
        self.w, self.h, self.label = w, h, label
        self.parts, self.css = [], []
        self.chars = {k: set() for k in FACES}

    def add(self, s):
        self.parts.append(s)

    def text(self, x, y, s, face="In", size=14, fill=MUTED, anchor="start", extra=""):
        self.chars[face].update(s)
        self.add(f'<text x="{x:g}" y="{y:g}" font-family="{face}" font-size="{size}" fill="{fill}" '
                 f'text-anchor="{anchor}"{extra}>{escape(s)}</text>')

    def render(self):
        faces = "".join(f'@font-face{{font-family:{k};src:url({font_data_uri(f, self.chars[k])}) format("woff2")}}'
                        for k, f in FACES.items() if self.chars[k])
        levels = "".join(f".l{i}{{fill:{c}}}" for i, c in enumerate(LEVELS)) + f".lf{{fill:{FUTURE}}}"
        base = (".in{animation:in .5s ease-out both}@keyframes in{from{opacity:0}}")
        still = "@media (prefers-reduced-motion:reduce){*{animation:none!important}}"
        return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {self.w} {self.h}" width="{self.w}" height="{self.h}" '
                f'role="img" aria-label="{escape(self.label)}"><title>{escape(self.label)}</title>'
                f'<style>{faces}{levels}{base}{"".join(self.css)}{still}</style>'
                f'<rect width="{self.w}" height="{self.h}" rx="12" fill="{BG}"/>{"".join(self.parts)}</svg>\n')


class Grid:
    """Cells on a fixed pitch, like the contribution graph."""

    def __init__(self, x, y, pitch, gap=2):
        self.x, self.y, self.p, self.s = x, y, pitch, pitch - gap

    def cell(self, col, row, level, extra=""):
        return (f'<rect class="l{level}" x="{self.x + col * self.p:g}" y="{self.y + row * self.p:g}" '
                f'width="{self.s:g}" height="{self.s:g}" rx="1.5"{extra}/>')

    def empty(self, cols, rows):
        return "".join(self.cell(c, r, 0) for c in range(cols) for r in range(rows))


def delay(s):
    return f' style="animation-delay:{s:.2f}s"'


# ---------------------------------------------------------------- header
LETTERS = {
    "J": ["..##", "...#", "...#", "...#", "...#", "#..#", ".##."],
    "A": [".##.", "#..#", "#..#", "####", "#..#", "#..#", "#..#"],
    "N": ["#...#", "##..#", "##..#", "#.#.#", "#..##", "#..##", "#...#"],
    "T": ["#####", "..#..", "..#..", "..#..", "..#..", "..#..", "..#.."],
    "Y": ["#...#", "#...#", ".#.#.", "..#..", "..#..", "..#..", "..#.."],
    "S": [".###", "#...", "#...", ".##.", "...#", "...#", "###."],
    "E": ["####", "#...", "#...", "###.", "#...", "#...", "####"],
    "R": ["###.", "#..#", "#..#", "###.", "#.#.", "#..#", "#..#"],
    " ": ["."] * 7,
}
COLS, PITCH = 61, 13
LABEL_COLS = 8  # the calendar's 53 weeks sit in the last 53 columns of the name's grid
MIN_ACTIVE_DAYS = 5  # a year gets a row once there is something to see in it
MONTHS = "Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split()


def name_cells(name):
    lit, col = set(), 1
    for ch in name:
        for r, row in enumerate(LETTERS[ch]):
            lit |= {(col + i, r + 1) for i, v in enumerate(row) if v == "#"}
        col += len(LETTERS[ch][0]) + 1
    return lit, col


def calendar_rows(days):
    active = {}
    for d, n in days.items():
        if n:
            active[int(d[:4])] = active.get(int(d[:4]), 0) + 1
    years = sorted((y for y, n in active.items() if n >= MIN_ACTIVE_DAYS), reverse=True)
    return years[:4] or sorted(active, reverse=True)[:1]


def level_of(n, cuts):
    return 0 if not n else 1 + sum(n > c for c in cuts)


def hero(cal, today):
    days = cal["days"]
    years = calendar_rows(days)
    top, row_h = 222, 124
    h = top + row_h * len(years) + 26
    c = Card(880, h, "Janat Yasser. i code occasionally. Calendar of " + cal["source"] + ": "
             + ", ".join(f"{sum(n for d, n in days.items() if d[:4] == str(y))} in {y}" for y in years) + ".")
    x0 = (880 - COLS * PITCH + 2) / 2
    g = Grid(x0, 30, PITCH)
    rnd = random.Random(7)
    lit, _ = name_cells("JANAT YASSER")
    c.css.append(".tw{animation:tw 5s ease-in-out infinite}@keyframes tw{0%,70%,100%{opacity:1}85%{opacity:.45}}")
    for col in range(COLS):
        cells = ""
        for r in range(9):
            if (col, r) in lit:
                tw = f' {delay(rnd.uniform(2, 7))[1:]}' if rnd.random() < .3 else ""
                cell = g.cell(col, r, rnd.choice([3, 4, 4, 4]), tw)
                cells += g.cell(col, r, 1) + (cell.replace('class="', 'class="tw ') if tw else cell)
            else:
                cells += g.cell(col, r, 0)
        c.add(f'<g class="in"{delay(col * .018)}>{cells}</g>')
    c.text(440, 182, "i code occasionally", "In", 19, INK, "middle")

    # quartile cuts over active days, one scale for every year
    counts = sorted(n for n in days.values() if n)
    cuts = [counts[int(len(counts) * q)] for q in (.4, .7, .9)] if counts else [1, 2, 3]
    gx = x0 + LABEL_COLS * PITCH
    for i, y in enumerate(years):
        gy = top + i * row_h
        g = Grid(gx, gy, PITCH)
        first = date(y, 1, 1)
        offset = (first.weekday() + 1) % 7  # Sunday first
        weeks, d = {}, first
        while d.year == y:
            k = (d - first).days + offset
            n = days.get(d.isoformat(), 0)
            weeks.setdefault(k // 7, []).append(g.cell(k // 7, k % 7, "f" if d > today else level_of(n, cuts)))
            if d.day == 1:
                # label the first full week of the month, as GitHub does
                c.text(gx + (k // 7 + (k % 7 > 0)) * PITCH, gy - 7, MONTHS[d.month - 1], "In", 10.5, FAINT)
            d += timedelta(1)
        for wk, cells in weeks.items():
            c.add(f'<g class="in"{delay(.5 + i * .25 + wk * .018)}>{"".join(cells)}</g>')
        for r, s in enumerate("SMTWTFS"):
            c.text(gx - 12, gy + r * PITCH + 9.5, s, "In", 9.5, FAINT, "middle")
        cy = gy + 3.5 * PITCH - 1
        c.text(0, 0, str(y), "In", 29, INK, "middle", f' transform="translate({x0 + 42:g} {cy:g}) rotate(-90)"')
    ly = h - 30
    total = sum(n for d, n in days.items() if int(d[:4]) in years)
    span = str(years[0]) if len(years) == 1 else f"{years[-1]}–{years[0]}"
    c.text(gx, ly + 10, f"{total:,} {cal['source']}, {span}", "In", 11.5, FAINT)
    right = x0 + COLS * PITCH - 2
    c.text(right, ly + 10, "more", "In", 11.5, FAINT, "end")
    lg = Grid(right - 34 - 5 * PITCH, ly, PITCH)
    for i in range(5):
        c.add(lg.cell(i, 0, i))
    c.text(lg.x - 7, ly + 10, "less", "In", 11.5, FAINT, "end")
    return c


# ---------------------------------------------------------------- project cards (28 x 7 cells)
def big(title, lines, footer, label):
    c = Card(430, 244, label)
    c.text(26, 152, title, "In6", 19, INK)
    for i, l in enumerate(lines):
        c.text(26, 176 + i * 19, l, "In", 13.5)
    c.text(26, 222, footer, "Jb", 10.5, FAINT)
    return c, Grid(26, 24, 13.5)


def cardiosim():
    c, g = big("CardioSim",
               ["An ECG monitor whose CNN labels every beat. On unseen",
                "patients: 91% of ventricular beats caught, 90% precise."],
               "Python · PyQt5 · MIT-BIH · paper",
               "CardioSim: an ECG trace scrolling by in cells, its ventricular beats lit brighter. 91% of ventricular beats caught, "
               "90% precise, on unseen patients.")
    normal = [[4], [3], [4], [1, 2, 3, 4], [4, 5], [4], [3]]
    ventricular = [[4], [3, 4], [0, 1, 2, 3], [0, 1], [1, 2, 3, 4, 5], [5, 6], [5]]
    beats = [normal, normal, ventricular, normal, normal]
    span = 7 * len(beats)
    c.add(g.empty(28, 7))
    trace = "".join(g.cell(b * 7 + i, r, 4 if beat is ventricular else 2)
                    for b, beat in enumerate(beats * 2) for i, rows in enumerate(beat) for r in rows if b * 7 + i < span + 28)
    c.css.append(f".scroll{{animation:scroll {span * .16:.1f}s steps({span}) infinite}}"
                 f"@keyframes scroll{{to{{transform:translateX(-{span * g.p:g}px)}}}}")
    c.add(f'<clipPath id="k"><rect x="{g.x}" y="{g.y}" width="{28 * g.p - 2:g}" height="{7 * g.p:g}"/></clipPath>'
          f'<g clip-path="url(#k)"><g class="scroll">{trace}</g></g>')
    return c


def bars(c, g, rows, full):
    """Two bars, two cells thick and 25 long; `full` is the value of a full bar."""
    for k, (name, value, shown, level) in enumerate(rows):
        r0 = 1 + k * 4
        c.text(g.x, g.y + (r0 - 1) * g.p + 8, name, "In", 12)
        lit = round(value / full * 50)
        for i in range(50):
            col, r = i // 2, r0 + i % 2
            c.add(g.cell(col, r, 0))
            if i < lit:
                c.add(g.cell(col, r, level).replace('class="', 'class="in ').replace("/>", delay(.3 + k * .5 + col * .03) + "/>"))
        c.text(g.x + 28 * g.p - 2, g.y + (r0 + 1) * g.p + 3, shown, "In6", 14, INK, "end")


def rag():
    c, g = big("RAG Faithfulness Detector",
               ["Does an AI answer say what its sources say? It checks",
                "claim by claim, without calling a language model."],
               "Python · scikit-learn · live demo · paper",
               "RAG Faithfulness Detector: held-out accuracy rose from 46% in version 1 to 86% in version 2.")
    bars(c, g, [("Version 1, held-out accuracy", 46, "46%", 2), ("Version 2", 86, "86%", 4)], 100)
    return c


def ham():
    c, g = big("How much does a leaky split lie?",
               ["Put photos of the same mole on both sides of the split",
                "and validation overstates the real score by 11.7 points."],
               "Python · HAM10000 · 5 draws per split",
               "ham10000: validation overstates test balanced accuracy by 11.7 points when split by image, and 4.8 when split by lesion.")
    bars(c, g, [("Split by image, points overstated", 11.7, "+11.7", 4), ("Split by lesion", 4.8, "+4.8", 2)], 12.5)
    return c


def roboforge():
    c, g = big("RoboForge",
               ["Describe a robot once: get firmware, ROS 2 packages and",
                "wiring docs, then watch it drive before you build it."],
               "TypeScript · Next.js · ROS 2 · live demo",
               "RoboForge: a robot, one bright cell with a fading trail, drives around obstacles.")
    corners = [(1, 5), (6, 5), (6, 1), (13, 1), (13, 4), (19, 4), (19, 1), (26, 1), (26, 5), (22, 5), (22, 6), (1, 6)]
    path = []
    for (xa, ya), (xb, yb) in zip(corners, corners[1:] + corners[:1]):
        sx, sy = (xb > xa) - (xb < xa), (yb > ya) - (yb < ya)
        while (xa, ya) != (xb, yb):
            path.append((xa, ya))
            xa, ya = xa + sx, ya + sy
    walls = {(x, y) for x0, y0, w, h in [(2, 1, 3, 3), (8, 3, 4, 2), (15, 0, 3, 3), (21, 3, 4, 1)]
             for x in range(x0, x0 + w) for y in range(y0, y0 + h)}
    assert not walls & set(path)
    c.add(g.empty(28, 7) + "".join(g.cell(x, y, 1) for x, y in sorted(walls)))
    n, step = len(path), .13
    c.css.append(f".go{{opacity:0;animation:go {n * step:.2f}s linear infinite}}"
                 "@keyframes go{0%{opacity:1}3%{opacity:.75}18%,99.9%{opacity:0}100%{opacity:1}}"
                 "@media (prefers-reduced-motion:reduce){.go{opacity:var(--o)}}")
    for i, (x, y) in enumerate(path):
        rest = max(0, 1 - (18 - i) / 12) if i <= 18 else 0  # the still frame: robot at step 18
        c.add(g.cell(x, y, 4, f' style="animation-delay:{(i - n) * step:.2f}s;--o:{rest:.2f}"')
              .replace('class="', 'class="go '))
    return c


# ---------------------------------------------------------------- small cards (18 x 6 cells)
def small(title, sub, label):
    c = Card(280, 166, label)
    c.text(20, 132, title, "In6", 15.5, INK)
    c.text(260, 132, "live ↗", "Jb", 10.5, LEVELS[4], "end")
    c.text(20, 151, sub, "In", 12)
    return c, Grid(20.5, 22, 13.4)


def algoviz():
    c, g = small("AlgoViz", "Sorts, paths and trees, step by step.", "AlgoViz: bars of cells being put in order by a selection sort.")
    hs = [3, 6, 1, 5, 2, 4, 6, 1, 3, 5, 2, 6, 4, 1, 5, 3, 2, 4]
    order = list(range(len(hs)))
    frames = [order[:]]
    for i in range(len(hs)):
        j = min(range(i, len(hs)), key=lambda k: hs[order[k]])
        if hs[order[j]] != hs[order[i]]:
            order[i], order[j] = order[j], order[i]
            frames.append(order[:])
    c.add(g.empty(18, 6))
    total = len(frames) + 6  # hold the sorted frame before starting over
    for b, h in enumerate(hs):
        pos = [f.index(b) for f in frames]
        keys, last = "", 0
        for k in range(1, len(pos)):
            if pos[k] != pos[k - 1]:
                keys += (f"{(k - .5) / total * 100:.1f}%{{transform:translateX({(pos[k - 1] - b) * g.p:.1f}px)}}"
                         f"{k / total * 100:.1f}%{{transform:translateX({(pos[k] - b) * g.p:.1f}px)}}")
        last = (pos[-1] - b) * g.p
        c.css.append(f"@keyframes b{b}{{0%{{transform:none}}{keys}97%{{transform:translateX({last:.1f}px)}}100%{{transform:none}}}}"
                     f".b{b}{{animation:b{b} {total * .5:.1f}s ease-in-out infinite}}")
        level = 1 + (h + 1) // 2
        c.add(f'<g class="b{b}">{"".join(g.cell(b, 5 - r, level) for r in range(h))}</g>')
    return c


def sysplay():
    c, g = small("Systems Playground", "Huffman, a key-value store, packets.",
                 "Systems Playground: a block of text, in cells, shrinking by 44% (344 bits to 192) under Huffman coding.")
    keep = round(18 * 6 * 192 / 344)
    c.css.append(".sq{opacity:0;animation:sq 6s ease-in-out infinite}"
                 "@keyframes sq{0%,20%{opacity:1}35%,85%{opacity:0}100%{opacity:1}}")
    c.add(g.empty(18, 6))
    for i in range(18 * 6):
        col, r = i // 6, i % 6
        if i < keep:
            c.add(g.cell(col, r, 3 + (i * 7 % 3 == 0)))
        else:
            c.add(g.cell(col, r, 2, delay((17 - col) * .07)).replace('class="', 'class="sq '))
    c.text(g.x + 18 * g.p - 8, g.y + 3 * g.p + 7, "−44%", "In6", 22, INK, "end",
           ' class="pc"')
    c.css.append(".pc{animation:pc 6s ease-in-out infinite}@keyframes pc{0%,38%{opacity:0}50%,84%{opacity:1}90%,100%{opacity:0}}")
    return c


def attendly():
    c, g = small("Attendly", "Attendance, warned before the limit.",
                 "Attendly: an attendance grid fills in week by week; the student close to the absence limit is lit up.")
    absent = {(0, 6), (1, 12), (3, 2), (3, 5), (3, 9), (3, 13), (5, 3), (4, 15)}
    c.add(g.empty(18, 6))
    c.css.append(".wk{animation:wk 8s ease-out infinite}@keyframes wk{0%{opacity:0}5%,94%{opacity:1}100%{opacity:0}}")
    for col in range(18):
        cells = "".join(g.cell(col, r, 4 if r == 3 else 1 + (r * 5 + col * 3) % 7 // 6) for r in range(6) if (r, col) not in absent)
        c.add(f'<g class="wk"{delay(col * .12)}>{cells}</g>')
    return c


def write_now():
    """Puts now.json into the README, between the NOW markers."""
    now = json.loads((ROOT / "now.json").read_text(encoding="utf-8"))
    body = "".join(f"`{i['status']}` &nbsp;**{escape(i['title'])}** &nbsp;{escape(i['detail'])}<br>\n" for i in now["items"])
    readme = ROOT / "README.md"
    text = readme.read_text(encoding="utf-8")
    new = re.sub(r"(<!-- NOW:START -->\n).*?(<!-- NOW:END -->)", lambda m: m.group(1) + body + m.group(2), text, flags=re.S)
    if new != text:
        readme.write_text(new, encoding="utf-8")


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    cal = json.loads((ROOT / "data" / "contributions.json").read_text(encoding="utf-8"))
    cards = {"hero": hero(cal, date.today()), "cardiosim": cardiosim(), "rag": rag(), "roboforge": roboforge(), "ham10000": ham(),
             "algoviz": algoviz(), "sysplay": sysplay(), "attendly": attendly()}
    for name, card in cards.items():
        (OUT / f"{name}.svg").write_text(card.render(), encoding="utf-8")
    write_now()
    print("cards ->", OUT)


if __name__ == "__main__":
    main()
