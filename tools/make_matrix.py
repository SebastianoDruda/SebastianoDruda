"""Build matrix.svg: a pixelated portrait spinning in front of matrix rain.

Usage: python tools/make_matrix.py PORTRAIT assets/matrix.svg PREVIEW_PNG (needs Pillow)
"""
import random
import sys

from PIL import Image, ImageOps

src, out_svg, out_png = sys.argv[1:4]

W, H = 840, 300
GRID = 64          # pixels per side of the face
CELL = 4           # svg units per face pixel
FACE = GRID * CELL # 260
FX, FY = (W - FACE) // 2, (H - FACE) // 2 - 6

# --- pixelate -------------------------------------------------------------
im = Image.open(src).convert("L")
im = im.crop((300, 80, 1300, 1080))           # head and shoulders, square
im = ImageOps.autocontrast(im, cutoff=1)
im = im.point(lambda v: int(255 * (v / 255) ** 1.6))  # deepen midtones
im = im.resize((GRID, GRID), Image.LANCZOS)
px = im.load()

# brightness -> green level (0 = transparent)
PALETTE = ["#003b00", "#008f11", "#00c832", "#39ff6a", "#b6ffc8"]
CUTS = [60, 95, 140, 190, 235]  # lower bound of each level


def level(v):
    lv = 0
    for i, c in enumerate(CUTS):
        if v >= c:
            lv = i + 1
    return lv


paths = {i: [] for i in range(1, len(PALETTE) + 1)}
for y in range(GRID):
    for x in range(GRID):
        lv = level(px[x, y])
        if lv:
            paths[lv].append(f"M{x * CELL} {y * CELL}h{CELL}v{CELL}h-{CELL}z")

# preview png (static, face only)
prev = Image.new("RGB", (GRID, GRID), "black")
pp = prev.load()
for y in range(GRID):
    for x in range(GRID):
        lv = level(px[x, y])
        if lv:
            h = PALETTE[lv - 1]
            pp[x, y] = tuple(int(h[i:i + 2], 16) for i in (1, 3, 5))
prev.resize((GRID * 8, GRID * 8), Image.NEAREST).save(out_png)

# --- matrix rain ----------------------------------------------------------
rnd = random.Random(42)
GLYPHS = "0123456789アイウエオカキクケコサシスセソタチツテトナニヌネノハヒフヘホマミムメモヤユヨラリルレロワン"
COL = 20
rain = []
for i, x in enumerate(range(6, W, COL)):
    n = rnd.randint(10, 18)
    chars = [rnd.choice(GLYPHS) for _ in range(n)]
    tspans = "".join(
        f'<tspan x="{x}" dy="{18}"{" class=\"h\"" if k == n - 1 else ""}>{c}</tspan>'
        for k, c in enumerate(chars)
    )
    dur = rnd.uniform(3.5, 8.0)
    delay = -rnd.uniform(0, dur)
    opacity = rnd.uniform(0.35, 0.9)
    rain.append(
        f'<text class="r" style="animation-duration:{dur:.2f}s;'
        f'animation-delay:{delay:.2f}s;opacity:{opacity:.2f}" y="0">{tspans}</text>'
    )

face_paths = "\n".join(
    f'<path fill="{PALETTE[lv - 1]}" d="{"".join(p)}"/>' for lv, p in paths.items()
)

svg = f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" role="img" aria-labelledby="t">
<title id="t">Sebastiano's face, pixelated in matrix green, spinning in front of falling code</title>
<style>
  .r {{ font: 15px ui-monospace, "SF Mono", Menlo, Consolas, monospace; fill: #00a82b;
        animation: fall linear infinite; }}
  .r .h {{ fill: #d9ffe2; }}
  @keyframes fall {{ from {{ transform: translateY(-380px); }} to {{ transform: translateY({H + 20}px); }} }}

  .spin {{ transform-box: fill-box; transform-origin: center;
           animation: spin 7s cubic-bezier(.65,0,.35,1) infinite; }}
  @keyframes spin {{
    0%, 55%  {{ transform: scaleX(1); }}
    66%      {{ transform: scaleX(0.02); }}
    77%      {{ transform: scaleX(-1); }}
    85%      {{ transform: scaleX(-1); }}
    93%      {{ transform: scaleX(0.02); }}
    100%     {{ transform: scaleX(1); }}
  }}
  .glitch {{ animation: glitch 7s steps(1) infinite; }}
  @keyframes glitch {{
    0%, 30%, 32%, 100% {{ transform: translate(0,0); opacity: 1; }}
    30.5% {{ transform: translate(-4px,0); opacity: .7; }}
    31.2% {{ transform: translate(3px,1px); opacity: .9; }}
  }}
  .scan {{ animation: scan 3.2s linear infinite; }}
  @keyframes scan {{ from {{ transform: translateY(-10px); }} to {{ transform: translateY({FACE + 10}px); }} }}

  .say {{ font: 600 15px ui-monospace, "SF Mono", Menlo, Consolas, monospace; fill: #39ff6a; }}
  .type {{ transform-box: fill-box; transform-origin: left center; animation: type 7s steps(24) infinite; }}
  @keyframes type {{ 0% {{ transform: scaleX(0); }} 35%, 100% {{ transform: scaleX(1); }} }}
  .caret {{ animation: blink 1s steps(1) infinite; }}
  @keyframes blink {{ 50% {{ opacity: 0; }} }}

  @media (prefers-reduced-motion: reduce) {{
    .r, .spin, .glitch, .scan, .type, .caret {{ animation: none; }}
  }}
</style>
<defs>
  <clipPath id="faceclip"><rect width="{FACE}" height="{FACE}"/></clipPath>
  <clipPath id="typeclip"><rect class="type" x="0" y="0" width="236" height="30"/></clipPath>
  <radialGradient id="glow" cx="50%" cy="50%" r="50%">
    <stop offset="0" stop-color="#000" stop-opacity=".95"/>
    <stop offset=".75" stop-color="#000" stop-opacity=".85"/>
    <stop offset="1" stop-color="#000" stop-opacity="0"/>
  </radialGradient>
  <linearGradient id="scanline" x1="0" y1="0" x2="0" y2="1">
    <stop offset="0" stop-color="#39ff6a" stop-opacity="0"/>
    <stop offset=".5" stop-color="#39ff6a" stop-opacity=".35"/>
    <stop offset="1" stop-color="#39ff6a" stop-opacity="0"/>
  </linearGradient>
</defs>
<rect width="{W}" height="{H}" rx="10" fill="#000"/>
<g>{"".join(rain)}</g>
<ellipse cx="{W / 2}" cy="{FY + FACE / 2}" rx="{FACE * 0.72}" ry="{FACE * 0.62}" fill="url(#glow)"/>
<g transform="translate({FX} {FY})">
  <rect x="-6" y="-6" width="{FACE + 12}" height="{FACE + 12}" rx="6" fill="#000" stroke="#00ff41" stroke-opacity=".35"/>
  <g class="glitch"><g class="spin" clip-path="url(#faceclip)">
    <rect width="{FACE}" height="{FACE}" fill="none"/>
{face_paths}
  </g></g>
  <g clip-path="url(#faceclip)"><rect class="scan" y="0" width="{FACE}" height="10" fill="url(#scanline)"/></g>
</g>
<g transform="translate({W - 262} {H - 36})">
  <rect x="-10" y="-4" width="252" height="30" rx="4" fill="#000" fill-opacity=".85"/>
  <g clip-path="url(#typeclip)"><text class="say" x="0" y="16">&gt; wake up, Sebastiano… <tspan class="caret">█</tspan></text></g>
</g>
</svg>
"""

open(out_svg, "w", encoding="utf-8").write(svg)
print(len(svg), "bytes")
