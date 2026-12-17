"""Build the profile card: a dithered dot portrait in braille-style cells on
the left and a short introduction on the right, in a dark and a light version.

Usage: python tools/make_card.py PORTRAIT assets/  (needs Pillow)
"""
import html
import sys
import textwrap

from PIL import Image, ImageDraw, ImageFilter, ImageOps

src, out_dir = sys.argv[1:3]

# --- portrait -------------------------------------------------------------
# head and shoulders outline in the 1576x1637 portrait: everything outside is blank
def bezier(p0, p1, p2, p3, n=24):
    """Points along a cubic curve, without its first point."""
    out = []
    for i in range(1, n + 1):
        t = i / n
        a, b, c, d = (1 - t) ** 3, 3 * t * (1 - t) ** 2, 3 * t * t * (1 - t), t ** 3
        out.append((a * p0[0] + b * p1[0] + c * p2[0] + d * p3[0], a * p0[1] + b * p1[1] + c * p2[1] + d * p3[1]))
    return out


SHOULDER = [(975, 1010)] + bezier((975, 1010), (1060, 1040), (1150, 1050), (1205, 1080)) + bezier(
    (1205, 1080), (1262, 1112), (1290, 1180), (1292, 1310))

SILHOUETTE = [
    # hair, traced on the photo
    (545, 245), (575, 200), (610, 175), (660, 160), (720, 155), (800, 165), (870, 180),
    (930, 198), (990, 222), (1040, 255), (1075, 295), (1098, 345), (1110, 430), (1105, 600),
    (1130, 610), (1135, 700), (1100, 790), (1045, 810), (990, 900), (965, 960), (975, 1010),
    # right shoulder: out along the collar, then a round curve down to the bottom edge
    *SHOULDER,
    (SHOULDER[-1][0], 1637),
    # left shoulder: runs out past the left edge of the crop, into the card border
    (0, 1637), (0, 1160), (180, 1070),
    (380, 960), (520, 880), (560, 850), (515, 760), (500, 680), (450, 640), (445, 590),
    (500, 560), (510, 430), (522, 360), (530, 300),
]
CROP = (290, 120, 1310, 1300)
DOT = 2.8                    # distance between dot centres
ART_TARGET_W = 468           # width of the portrait on the card

base = Image.open(src).convert("L")
mask = Image.new("L", base.size, 0)
ImageDraw.Draw(mask).polygon(SILHOUETTE, fill=255)
mask, im = mask.crop(CROP), base.crop(CROP)
# stretch the contrast on the person only (1st to 99.5th percentile), then sharpen
hist, total, acc, lo, hi = im.histogram(mask), mask.histogram()[255], 0, None, None
for level, count in enumerate(hist):
    acc += count
    if lo is None and acc > total * 0.01:
        lo = level
    if hi is None and acc > total * 0.995:
        hi = level
im = im.point(lambda v: max(0, min(255, round((v - lo) * 255 / max(1, hi - lo)))))
im = im.filter(ImageFilter.UnsharpMask(radius=3, percent=180, threshold=1))

pw = round(ART_TARGET_W / DOT)
ph = round(pw * im.size[1] / im.size[0])
# a soft edge hides the small errors of the hand-drawn outline around the hair
soft = mask.filter(ImageFilter.GaussianBlur(20)).resize((pw, ph), Image.LANCZOS)
hard = mask.resize((pw, ph), Image.LANCZOS)
im = im.resize((pw, ph), Image.LANCZOS)
P, SOFT, HARD = im.load(), soft.load(), hard.load()

ART_W, ART_H = pw * DOT, ph * DOT

# --- text -----------------------------------------------------------------
HELLO = "Hello, I’m Sebastiano."
ABOUT = (
    "I thrive at the intersection of engineering, product thinking, and entrepreneurship. "
    "I enjoy turning complex problems into intuitive digital experiences, connecting "
    "fragmented systems, and transforming ideas into working products. My approach combines "
    "hands-on development, analytical thinking, and a genuine curiosity for emerging "
    "technologies, with a particular focus on AI and intelligent automation."
)
WRAP = 54
body = textwrap.wrap(ABOUT, WRAP)

# --- layout ---------------------------------------------------------------
PAD = 34
GAP = 40
FS, LH, CW = 15, 25, 9.03            # 15px monospace, ~0.6em per glyph
TX = ART_W + GAP
W = round(TX + WRAP * CW + PAD)
H = round(ART_H + PAD * 1.4)
art_x, art_y = 0, H - ART_H          # the bust sits on the bottom and left edges

block_h = 30 + 46 + len(body) * LH   # prompt, greeting, paragraph
ty = (H - block_h) / 2 + 12

THEMES = {
    "dark": dict(bg="#0d1117", panel="#161b22", border="#30363d", hi="#7ee787", lo="#2ea043",
                 txt="#c9d1d9", head="#f0f6fc", dim="#6e7681", accent="#7ee787"),
    "light": dict(bg="#ffffff", panel="#f6f8fa", border="#d0d7de", hi="#116329", lo="#4ac26b",
                  txt="#424a53", head="#1f2328", dim="#8c959f", accent="#1a7f37"),
}
MONO = 'ui-monospace, SFMono-Regular, "SF Mono", Menlo, Consolas, "Liberation Mono", monospace'


def f(v):
    return f"{v:.1f}".rstrip("0").rstrip(".")


def dot_paths(theme):
    """Halftone: one dot per grid point, its size from the tone (light dots on dark,
    dark ink on light). Dots of one size share a path; rows use relative moves."""
    rows = {}                                   # width -> {y: [x, ...]}
    for y in range(ph):
        for x in range(pw):
            if HARD[x, y] < 128:
                continue
            v = P[x, y] / 255
            v = v ** 1.1 if theme == "dark" else (1 - v) ** 1.5   # lighter skin on the light card
            v *= min(1.0, SOFT[x, y] / 255 * 1.25)
            if v < 0.07:
                continue
            width = round(DOT * min(0.92, 0.2 + 0.78 * v ** 0.8) / 0.15) * 0.15
            rows.setdefault(round(width, 2), {}).setdefault(y, []).append(x)
    out = {}
    for width, by_row in rows.items():
        d = []
        for y, xs in by_row.items():
            d.append(f"M{f(art_x + (xs[0] + .5) * DOT)} {f(art_y + (y + .5) * DOT)}h0")
            d.extend(f"m{f((b - a) * DOT)} 0h0" for a, b in zip(xs, xs[1:]))
        out[width] = "".join(d)
    return out

# a dotted contour along the right shoulder, so the curve reads in both themes
sx, sy = ART_W / (CROP[2] - CROP[0]), ART_H / (CROP[3] - CROP[1])
curve = [(art_x + (x - CROP[0]) * sx, art_y + (y - CROP[1]) * sy) for x, y in SHOULDER]
contour, left = [curve[0]], 0.0
for (x0, y0), (x1, y1) in zip(curve, curve[1:]):
    seg = ((x1 - x0) ** 2 + (y1 - y0) ** 2) ** 0.5
    pos = DOT * 1.4 - left
    while pos <= seg:
        contour.append((x0 + (x1 - x0) * pos / seg, y0 + (y1 - y0) * pos / seg))
        pos += DOT * 1.4
    left = seg - (pos - DOT * 1.4)
contour = [(x, y) for x, y in contour if y > art_y + 0.62 * ART_H]   # from the collar outwards
contour_d = "".join(f"M{f(x)} {f(y)}h0" for x, y in contour)

e = html.escape
for name, t in THEMES.items():
    paths = dot_paths(name)
    dots_svg = "\n".join(
        f'<path stroke="{t["hi"] if w >= DOT * 0.45 else t["lo"]}" stroke-width="{f(w) if w % 0.1 else w}" d="{d}"/>'
        for w, d in sorted(paths.items())
    )
    para = "".join(
        f'<tspan x="{f(TX)}" y="{f(ty + 76 + i * LH)}">{e(line)}</tspan>' for i, line in enumerate(body)
    )
    last_w = len(body[-1]) * CW
    svg = f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" role="img" aria-labelledby="title">
<title id="title">{e(HELLO)} {e(ABOUT)}</title>
<style>
text {{ font-family: {MONO}; }}
.p {{ font-size: 13px; fill: {t['dim']}; }} .p b {{ fill: {t['accent']}; }}
.hello {{ font-size: 26px; font-weight: 700; fill: {t['head']}; }}
.name {{ fill: {t['accent']}; }}
.body {{ font-size: {FS}px; fill: {t['txt']}; }}
.cursor {{ fill: {t['accent']}; animation: blink 1.1s steps(1) infinite; }}
@keyframes blink {{ 50% {{ opacity: 0; }} }}
@media (prefers-reduced-motion: reduce) {{ .cursor {{ animation: none; }} }}
</style>
<defs><clipPath id="card"><rect x="1" y="1" width="{W - 2}" height="{H - 2}" rx="11.5"/></clipPath></defs>
<rect x=".5" y=".5" width="{W - 1}" height="{H - 1}" rx="12" fill="{t['panel']}"/>
<g fill="none" stroke-linecap="round" clip-path="url(#card)">
{dots_svg}
<path stroke="{t['hi']}" stroke-width="1.6" d="{contour_d}"/>
</g>
<text class="p" x="{f(TX)}" y="{f(ty)}">sebastiano@druda:~$ cat hello.txt</text>
<text class="hello" x="{f(TX)}" y="{f(ty + 44)}">Hello, I’m <tspan class="name">Sebastiano</tspan>.</text>
<text class="body" xml:space="preserve">{para}</text>
<rect x=".5" y=".5" width="{W - 1}" height="{H - 1}" rx="12" fill="none" stroke="{t['border']}"/>
<rect class="cursor" x="{f(TX + last_w + 6)}" y="{f(ty + 76 + (len(body) - 1) * LH - 13)}" width="9" height="17"/>
</svg>
"""
    path = f"{out_dir.rstrip('/')}/{name}_mode.svg"
    open(path, "w", encoding="utf-8").write(svg)
    print(path, len(svg.encode()), "bytes", W, "x", H)
