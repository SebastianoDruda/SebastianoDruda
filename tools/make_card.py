"""Build the neofetch-style profile card: an ASCII portrait on the left and
key/value lines with dot leaders on the right, in a dark and a light version.

Usage: python tools/make_card.py PORTRAIT assets/  (needs Pillow)
"""
import datetime as dt
import html
import sys

from PIL import Image, ImageDraw, ImageFilter, ImageOps

src, out_dir = sys.argv[1:3]

# --- ASCII portrait -------------------------------------------------------
RAMP = " .'`^\",:;Il!i~+_-?][}{1)(|/tfjrxnuvczXYUJCQLOZmwqpdbkhao*#MW&8%B@$"
ART_COLS = 64
# head and shoulders outline in the 1576x1637 portrait: everything outside is blank
SILHOUETTE = [
    (560, 165), (700, 140), (860, 150), (1010, 195), (1095, 290), (1110, 430), (1105, 600),
    (1130, 610), (1135, 700), (1100, 790), (1045, 810), (990, 900), (965, 960), (975, 1010),
    (1100, 1080), (1250, 1180), (1340, 1330), (1380, 1637), (0, 1637), (0, 1160), (180, 1070),
    (380, 960), (520, 880), (560, 850), (515, 760), (500, 680), (450, 640), (445, 590),
    (500, 560), (510, 430), (525, 300),
]
CROP = (300, 110, 1340, 1637)

im = Image.open(src).convert("L")
mask = Image.new("L", im.size, 0)
ImageDraw.Draw(mask).polygon(SILHOUETTE, fill=255)
mask = mask.filter(ImageFilter.GaussianBlur(6)).crop(CROP)
im = ImageOps.autocontrast(im.crop(CROP), cutoff=1)
im = im.filter(ImageFilter.UnsharpMask(radius=6, percent=160, threshold=2))
w, h = im.size
ART_ROWS = round(ART_COLS * h / w * 0.5)   # glyphs are about twice as tall as wide
im = im.resize((ART_COLS, ART_ROWS), Image.LANCZOS).point(lambda v: int(255 * (v / 255) ** 1.8))
mask = mask.resize((ART_COLS, ART_ROWS), Image.LANCZOS)
p, m = im.load(), mask.load()
art = []                                   # per row: [(level, text), ...]
for y in range(ART_ROWS):
    runs = []
    for x in range(ART_COLS):
        if m[x, y] < 128:
            ch, lv = " ", 0
        else:
            b = p[x, y] / 255
            ch = RAMP[min(len(RAMP) - 1, max(1, int(b * len(RAMP))))]
            lv = 1 if b < 0.12 else 2 if b < 0.32 else 3 if b < 0.58 else 4
        if runs and (runs[-1][0] == lv or ch == " "):
            runs[-1][1] += ch
        else:
            runs.append([lv, ch])
    art.append(runs)

# --- info lines -----------------------------------------------------------
WIDTH = 66                                  # characters per info line


def uptime(since, today):
    months = (today.year - since.year) * 12 + today.month - since.month - (today.day < since.day)
    y, mo = divmod(months, 12)
    return f"{y} years, {mo} month{'s' if mo != 1 else ''}"


today = dt.date.today()
INFO = [
    ("head", "sebastiano@druda"),
    ("kv", "Role", "Software Engineer, Product Builder"),
    ("kv", "Host", "Free University of Bozen-Bolzano (MSc)"),
    ("kv", "Kernel", "Engineering × Product × Entrepreneurship"),
    ("kv", "Shell", "zsh + Claude Code"),
    ("kv", "GitHub.Uptime", uptime(dt.date(2022, 11, 16), today)),
    ("blank",),
    ("kv", "Languages.Programming", "Python, TypeScript, Java, PHP"),
    ("kv", "Languages.Frameworks", "SvelteKit, Astro, React Native"),
    ("kv", "Languages.Data", "PostgreSQL, PostGIS, MySQL, SQLite"),
    ("kv", "Languages.Real", "Italian, English"),
    ("blank",),
    ("kv", "Focus.Work", "AI, automation and digital systems"),
    ("kv", "Focus.Research", "Human-AI collaboration, EASE 2026"),
    ("section", "Now"),
    ("kv", "Brop.it", "Sales & Partnerships Manager"),
    ("kv", "FiscoBud", "Co-Founder & Product Manager"),
    ("kv", "csi srl", "Web Developer & Digital Systems"),
    ("section", "Projects"),
    ("kv", "Apps", "atmos, Pieno, Bundyclock"),
    ("kv", "Research", "Coval, Storyframe, BüGrü"),
    ("kv", "Clients", "csi srl, Linea Impianti"),
    ("section", "Contact"),
    ("kv", "Website", "sebastianodruda.it"),
    ("kv", "GitHub", "SebastianoDruda"),
    ("section", "GitHub Stats"),
    ("pair", ("Repos", "24 {Public: 2}"), ("Stars", "2")),
    ("pair", ("Commits (last year)", "5,155"), ("Followers", "3")),
]

e = html.escape


def kv_line(key, value, width):
    """`. key: ....... value` as tspans, exactly `width` characters long."""
    lead = f". {key}: "
    dots = width - len(lead) - len(value) - 1
    assert dots >= 2, (key, value)
    return (f'<tspan class="d">. </tspan><tspan class="k">{e(key)}</tspan><tspan class="d">:</tspan> '
            f'<tspan class="d">{"." * dots}</tspan> <tspan class="v">{e(value)}</tspan>')


def rule(title, width, first=False):
    label = title if first else f"- {title} "
    cls = "h" if first else "s"
    return (f'<tspan class="{cls}">{e(label)}</tspan>'
            f'<tspan class="d">{"—" * (width - len(label) - 3)}-—-</tspan>')


lines = []
for item in INFO:
    kind = item[0]
    if kind == "head":
        lines.append(rule(item[1] + " ", WIDTH, first=True))
    elif kind == "section":
        lines.append(rule(item[1], WIDTH))
    elif kind == "blank":
        lines.append('<tspan class="d">.</tspan>')
    elif kind == "kv":
        lines.append(kv_line(item[1], item[2], WIDTH))
    elif kind == "pair":
        left_w = 34
        (k1, v1), (k2, v2) = item[1], item[2]
        lines.append(kv_line(k1, v1, left_w) + '<tspan class="d"> | </tspan>'
                     + kv_line(k2, v2, WIDTH - left_w - 3)[len('<tspan class="d">. </tspan>'):])

# --- layout ---------------------------------------------------------------
PAD = 30
ART_FS, ART_LH, ART_CW = 10, 12, 6.02       # 10px monospace: ~6px wide glyphs
INFO_FS, INFO_LH, INFO_CW = 14, 19.5, 8.43
ART_W = ART_COLS * ART_CW
INFO_X = PAD + ART_W + 34
W = round(INFO_X + WIDTH * INFO_CW + PAD)
INFO_H = len(lines) * INFO_LH
H = round(max(INFO_H + 2 * PAD, ART_ROWS * ART_LH + PAD))
art_top = H - ART_ROWS * ART_LH - 6      # the bust sits on the bottom edge

THEMES = {
    "dark": dict(bg="#161b22", border="#30363d", art="#56d364", txt="#c9d1d9", key="#7ee787",
                 val="#a5d6ff", dot="#484f58", head="#e6edf3", cursor="#7ee787"),
    "light": dict(bg="#f6f8fa", border="#d0d7de", art="#1a7f37", txt="#24292f", key="#1a7f37",
                  val="#0550ae", dot="#afb8c1", head="#1f2328", cursor="#1a7f37"),
}
MONO = 'ui-monospace, SFMono-Regular, "SF Mono", Menlo, Consolas, "Liberation Mono", monospace'

art_svg = "".join(
    f'<tspan x="{PAD}" y="{art_top + (i + 1) * ART_LH:.1f}">'
    + "".join(f'<tspan class="a{lv}">{e(txt)}</tspan>' for lv, txt in runs)
    + "</tspan>"
    for i, runs in enumerate(art)
)
info_svg = "".join(
    f'<tspan x="{INFO_X:.1f}" y="{PAD + 12 + i * INFO_LH:.1f}">{ln}</tspan>' for i, ln in enumerate(lines)
)
cursor_x = INFO_X + WIDTH * INFO_CW + 4
cursor_y = PAD + 12 + (len(lines) - 1) * INFO_LH

for name, t in THEMES.items():
    svg = f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" role="img" aria-labelledby="title">
<title id="title">Sebastiano Druda: an ASCII portrait next to a neofetch-style list of role, languages, projects and GitHub stats</title>
<style>
text {{ font-family: {MONO}; white-space: pre; }}
.art {{ font-size: {ART_FS}px; fill: {t['art']}; }}
.a0, .a1 {{ fill-opacity: .32; }} .a2 {{ fill-opacity: .55; }} .a3 {{ fill-opacity: .8; }} .a4 {{ fill-opacity: 1; font-weight: 600; }}
.info {{ font-size: {INFO_FS}px; fill: {t['txt']}; }}
.k {{ fill: {t['key']}; }} .v {{ fill: {t['val']}; }} .d {{ fill: {t['dot']}; }}
.h {{ fill: {t['head']}; font-weight: 600; }} .s {{ fill: {t['head']}; }}
.cursor {{ fill: {t['cursor']}; animation: blink 1.1s steps(1) infinite; }}
@keyframes blink {{ 50% {{ opacity: 0; }} }}
@media (prefers-reduced-motion: reduce) {{ .cursor {{ animation: none; }} }}
</style>
<rect x=".5" y=".5" width="{W - 1}" height="{H - 1}" rx="12" fill="{t['bg']}" stroke="{t['border']}"/>
<text class="art" xml:space="preserve">{art_svg}</text>
<text class="info" xml:space="preserve">{info_svg}</text>
<rect class="cursor" x="{cursor_x:.1f}" y="{cursor_y - 12:.1f}" width="8" height="15"/>
</svg>
"""
    path = f"{out_dir.rstrip('/')}/{name}_mode.svg"
    open(path, "w", encoding="utf-8").write(svg)
    print(path, len(svg.encode()), "bytes", W, "x", H)
