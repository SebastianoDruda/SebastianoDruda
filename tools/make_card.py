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
SILHOUETTE = [
    (560, 165), (700, 140), (860, 150), (1010, 195), (1095, 290), (1110, 430), (1105, 600),
    (1130, 610), (1135, 700), (1100, 790), (1045, 810), (990, 900), (965, 960), (975, 1010),
    (1100, 1080), (1250, 1180), (1340, 1330), (1380, 1637), (0, 1637), (0, 1160), (180, 1070),
    (380, 960), (520, 880), (560, 850), (515, 760), (500, 680), (450, 640), (445, 590),
    (500, 560), (510, 430), (525, 300),
]
CROP = (380, 120, 1240, 1300)
CELLS_X = 66                 # braille cells across; each cell is 2 x 4 dots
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
GAP = 44
FS, LH, CW = 15, 25, 9.03            # 15px monospace, ~0.6em per glyph
TX = PAD + ART_W + GAP
W = round(TX + WRAP * CW + PAD)
H = round(ART_H + PAD * 1.4)
art_x, art_y = PAD, H - ART_H        # the bust sits on the bottom edge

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
<rect x=".5" y=".5" width="{W - 1}" height="{H - 1}" rx="12" fill="{t['panel']}" stroke="{t['border']}"/>
<g fill="none" stroke-linecap="round">
<path stroke="{t['lo']}" stroke-width="2.1" d="{''.join(paths['lo'])}"/>
<path stroke="{t['hi']}" stroke-width="2.3" d="{''.join(paths['hi'])}"/>
</g>
<text class="p" x="{f(TX)}" y="{f(ty)}">sebastiano@druda:~$ cat hello.txt</text>
<text class="hello" x="{f(TX)}" y="{f(ty + 44)}">Hello, I’m <tspan class="name">Sebastiano</tspan>.</text>
<text class="body" xml:space="preserve">{para}</text>
<rect class="cursor" x="{f(TX + last_w + 6)}" y="{f(ty + 76 + (len(body) - 1) * LH - 13)}" width="9" height="17"/>
</svg>
"""
    path = f"{out_dir.rstrip('/')}/{name}_mode.svg"
    open(path, "w", encoding="utf-8").write(svg)
    print(path, len(svg.encode()), "bytes", W, "x", H)
