"""Build the profile card: a pixel-art portrait on
the left and a short introduction on the right, in a dark and a light version.

Usage: python tools/make_card.py PORTRAIT assets/  (needs Pillow)
"""
import html
import sys
import textwrap

from PIL import Image, ImageDraw, ImageFilter

src, out_dir = sys.argv[1:3]

# --- portrait -------------------------------------------------------------
# The face is never masked by hand: everything brighter than the backdrop shows.
# Only the hair and the jacket, which are as dark as the backdrop, get outlines,
# traced on the 1576x1637 photo from its own tones.
HAIR = [
    (530, 330), (545, 245), (575, 200), (610, 175), (660, 160), (720, 155), (800, 165), (870, 180),
    (930, 198), (990, 222), (1040, 255), (1075, 295), (1098, 345), (1112, 440), (1105, 520),
    (620, 520), (540, 470),
]
JACKET = [
    (0, 1140), (100, 1090), (225, 1040), (330, 995), (440, 945), (520, 895), (600, 960),
    (980, 1000), (1060, 1050), (1125, 1100), (1200, 1125), (1250, 1150), (1300, 1200),
    (1325, 1250), (1340, 1300), (1345, 1637), (0, 1637),
]
CROP = (290, 120, 1400, 1300)
PX = 5                       # size of one pixel on the card
ART_TARGET_W = 470

photo = Image.open(src).convert("L").crop(CROP)
shape = Image.new("L", (1576, 1637), 0)
ImageDraw.Draw(shape).polygon(HAIR, fill=255)
ImageDraw.Draw(shape).polygon(JACKET, fill=255)
shape = shape.crop(CROP)

pw = round(ART_TARGET_W / PX)
ph = round(pw * photo.size[1] / photo.size[0])
small = photo.resize((pw, ph), Image.LANCZOS)
bright = photo.filter(ImageFilter.GaussianBlur(3)).resize((pw, ph), Image.LANCZOS)
shape = shape.resize((pw, ph), Image.LANCZOS)
P, B, S = small.load(), bright.load(), shape.load()
# lit pixels (skin, shirt) plus the hair and jacket outlines, grown by one pixel...
lit = [[S[x, y] > 127 or B[x, y] > 95 for x in range(pw)] for y in range(ph)]
grown = [[any(lit[j][i] for j in range(max(0, y - 1), min(ph, y + 2)) for i in range(max(0, x - 1), min(pw, x + 2)))
          for x in range(pw)] for y in range(ph)]
# ...and everything they enclose (glasses, eyes, moustache): only the backdrop that
# reaches the edge of the photo stays empty
outside = [[False] * pw for _ in range(ph)]
todo = [(x, y) for x in range(pw) for y in (0, ph - 1)] + [(x, y) for y in range(ph) for x in (0, pw - 1)]
while todo:
    x, y = todo.pop()
    if 0 <= x < pw and 0 <= y < ph and not outside[y][x] and not grown[y][x]:
        outside[y][x] = True
        todo += [(x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)]
VISIBLE = [[not outside[y][x] for x in range(pw)] for y in range(ph)]

# tones: 0 = darkest visible (hair, jacket) .. 5 = highlights; 2x2 ordered dither between steps
CUTS = [0, 62, 98, 135, 172, 210]
BAYER = [[-4, 1], [4, -1]]


def tone(x, y):
    v = P[x, y] + BAYER[y % 2][x % 2]
    return max(i for i, c in enumerate(CUTS) if v >= c)


TONES = [[tone(x, y) if VISIBLE[y][x] else None for x in range(pw)] for y in range(ph)]
ART_W, ART_H = pw * PX, ph * PX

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
    "dark": dict(bg="#0d1117", panel="#161b22", border="#30363d",
                 ramp=["#103d20", "#17602f", "#22893f", "#36b956", "#7be594", "#d2fadb"],
                 txt="#c9d1d9", head="#f0f6fc", dim="#6e7681", accent="#7ee787"),
    "light": dict(bg="#ffffff", panel="#f6f8fa", border="#d0d7de",
                  ramp=["#0a3a1b", "#1b6a37", "#3f9b5c", "#8ccf9d", "#c8ebd0", "#e9f7ed"],
                  txt="#424a53", head="#1f2328", dim="#8c959f", accent="#1a7f37"),
}
MONO = 'ui-monospace, SFMono-Regular, "SF Mono", Menlo, Consolas, "Liberation Mono", monospace'


def f(v):
    return f"{v:.1f}".rstrip("0").rstrip(".")


def pixel_paths():
    """Each tone becomes one path of horizontal runs, drawn as thick butt-capped strokes."""
    out = {}
    for y in range(ph):
        x = 0
        while x < pw:
            t = TONES[y][x]
            if t is None:
                x += 1
                continue
            run = 1
            while x + run < pw and TONES[y][x + run] == t:
                run += 1
            out.setdefault(t, []).append(f"M{f(art_x + x * PX)} {f(art_y + (y + .5) * PX)}h{run * PX}")
            x += run
    return {t: "".join(d) for t, d in out.items()}


PIXELS = pixel_paths()

e = html.escape
for name, t in THEMES.items():
    pixels_svg = "\n".join(
        f'<path stroke="{t["ramp"][tn]}" d="{d}"/>' for tn, d in sorted(PIXELS.items()) if t["ramp"][tn]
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
<g fill="none" stroke-width="{PX}" clip-path="url(#card)" shape-rendering="crispEdges">
{pixels_svg}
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
