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
    (560, 165), (700, 140), (860, 150), (1010, 195), (1095, 290), (1110, 430), (1105, 600),
    (1130, 610), (1135, 700), (1100, 790), (1045, 810), (990, 900), (965, 960), (975, 1010),
    # right shoulder: out along the collar, then a round curve down to the bottom edge
    *SHOULDER,
    (SHOULDER[-1][0], 1637),
    # left shoulder: runs out past the left edge of the crop, into the card border
    (0, 1637), (0, 1160), (180, 1070),
    (380, 960), (520, 880), (560, 850), (515, 760), (500, 680), (450, 640), (445, 590),
    (500, 560), (510, 430), (525, 300),
]
CROP = (290, 120, 1310, 1300)
CELLS_X = 78                 # braille cells across; each cell is 2 x 4 dots
DOT = 3.0                    # distance between dots

base = Image.open(src).convert("L")
mask = Image.new("L", base.size, 0)
ImageDraw.Draw(mask).polygon(SILHOUETTE, fill=255)
mask, im = mask.crop(CROP), base.crop(CROP)
im = ImageOps.equalize(im, mask=mask)                     # contrast from the face, not the backdrop
im = im.filter(ImageFilter.UnsharpMask(radius=4, percent=120, threshold=2))

pw = CELLS_X * 2
ph = round(pw * im.size[1] / im.size[0])
ph -= ph % 4
im = im.resize((pw, ph), Image.LANCZOS)
mask = mask.resize((pw, ph), Image.LANCZOS).point(lambda v: 255 if v > 127 else 0)
P = im.load()
# Floyd-Steinberg dithering: light dots on the dark card, dark ink on the light one
DOTS = {
    "dark": Image.composite(im, Image.new("L", im.size, 0), mask).convert("1").load(),
    "light": Image.composite(ImageOps.invert(im), Image.new("L", im.size, 0), mask).convert("1").load(),
}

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
    """Dots as zero-length round-capped strokes, split in a strong and a soft set."""
    D = DOTS[theme]
    out = {"hi": [], "lo": []}
    for y in range(ph):
        for x in range(pw):
            if D[x, y]:
                strong = P[x, y] > 170 if theme == "dark" else P[x, y] < 85
                out["hi" if strong else "lo"].append(f"M{f(art_x + (x + .5) * DOT)} {f(art_y + (y + .5) * DOT)}h0")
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
<path stroke="{t['lo']}" stroke-width="2.1" d="{''.join(paths['lo'])}"/>
<path stroke="{t['hi']}" stroke-width="2.3" d="{''.join(paths['hi'])}"/>
<path stroke="{t['hi']}" stroke-width="2.3" d="{contour_d}"/>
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
