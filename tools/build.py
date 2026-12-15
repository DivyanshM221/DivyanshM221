"""Generates the profile README graphics (SVG, text converted to outlines).

Run:  python -I tools/build.py   (needs fonttools, brotli, pillow, uharfbuzz)
Inputs : tools/fonts/*.ttf, tools/img/*.webp
Outputs: profile-readme/assets/*.svg
"""
import base64, io, os, sys
from fontTools.ttLib import TTFont
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen
from fontTools.varLib import instancer
import uharfbuzz as hb
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FONTS = os.path.join(ROOT, "tools", "fonts")
IMG = os.path.join(ROOT, "tools", "img")
OUT = os.path.join(ROOT, "profile-readme", "assets")
os.makedirs(OUT, exist_ok=True)

# ---- brand tokens (taken from divyanshmehta.co.in) -------------------------
INK, PAPER = "#0e0e0c", "#fbfaf6"
CREAM, MUTED, LINE, LIME = "#f4f1ea", "#8d8b84", "#2b2b27", "#c8f031"
SITE = "https://www.divyanshmehta.co.in"

# ---- text -> outlines -------------------------------------------------------
_fonts = {}


def _font(name, wght=None):
    key = (name, wght)
    if key not in _fonts:
        tt = TTFont(os.path.join(FONTS, name + ".ttf"))
        if wght is not None and "fvar" in tt:
            tt = instancer.instantiateVariableFont(tt, {"wght": wght})
            buf = io.BytesIO(); tt.save(buf); buf.seek(0); tt = TTFont(buf)
        blob = hb.Blob(open(os.path.join(FONTS, name + ".ttf"), "rb").read()) if wght is None else None
        if blob is None:
            buf = io.BytesIO(); tt.save(buf); blob = hb.Blob(buf.getvalue())
        face = hb.Face(blob)
        _fonts[key] = (tt, hb.Font(face), tt["head"].unitsPerEm)
    return _fonts[key]


def measure(s, name, size, wght=None, track=0.0):
    tt, hf, upm = _font(name, wght)
    buf = hb.Buffer(); buf.add_str(s); buf.guess_segment_properties()
    hb.shape(hf, buf, {"kern": True, "liga": True})
    adv = sum(p.x_advance for p in buf.glyph_positions) * size / upm
    return adv + track * len(s)


def text(s, x, y, name, size, fill, wght=None, track=0.0, anchor="start", opacity=None, cls=None):
    """Return an SVG <path> for string s; (x, y) is the baseline origin."""
    tt, hf, upm = _font(name, wght)
    buf = hb.Buffer(); buf.add_str(s); buf.guess_segment_properties()
    hb.shape(hf, buf, {"kern": True, "liga": True})
    gs = tt.getGlyphSet(); order = tt.getGlyphOrder()
    scale = size / upm
    total = sum(p.x_advance for p in buf.glyph_positions) * scale + track * len(s)
    if anchor == "middle": x -= total / 2
    elif anchor == "end": x -= total
    pen = SVGPathPen(gs, ntos=lambda v: ("%.2f" % v).rstrip("0").rstrip("."))
    cx = 0.0
    for info, pos in zip(buf.glyph_infos, buf.glyph_positions):
        tp = TransformPen(pen, (scale, 0, 0, -scale, x + cx + pos.x_offset * scale, y - pos.y_offset * scale))
        gs[order[info.codepoint]].draw(tp)
        cx += pos.x_advance * scale + track
    a = f' opacity="{opacity}"' if opacity is not None else ""
    c = f' class="{cls}"' if cls else ""
    return f'<path{c} fill="{fill}"{a} d="{pen.getCommands()}"/>'


def img_uri(fname, w, h, box=None, q=78, focus=(0.5, 0.5)):
    im = Image.open(os.path.join(IMG, fname)).convert("RGB")
    if box: im = im.crop(box)
    # cover-fit to w x h around focus point
    r = max(w / im.width, h / im.height)
    im = im.resize((round(im.width * r), round(im.height * r)), Image.LANCZOS)
    l = min(max(round(focus[0] * im.width - w / 2), 0), im.width - w)
    t = min(max(round(focus[1] * im.height - h / 2), 0), im.height - h)
    im = im.crop((l, t, l + w, t + h))
    b = io.BytesIO(); im.save(b, "JPEG", quality=q, optimize=True, progressive=True)
    return "data:image/jpeg;base64," + base64.b64encode(b.getvalue()).decode()


def write(name, w, h, body, css=""):
    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" '
           f'width="{w}" height="{h}" viewBox="0 0 {w} {h}" role="img">'
           f'<style>{css}@media (prefers-reduced-motion:reduce){{*{{animation:none!important}}}}</style>{body}</svg>')
    open(os.path.join(OUT, name), "w").write(svg)
    print(f"{name:22s} {len(svg)/1024:6.1f} KB")


def arrow(x, y, s=9, color=LIME, sw=1.6):
    """Diagonal up-right arrow, top-right corner at (x, y)."""
    return (f'<path d="M{x-s} {y+s} L{x} {y} M{x-s} {y} H{x} V{y+s}" fill="none" stroke="{color}" '
            f'stroke-width="{sw}" stroke-linecap="square"/>')


W = 830

# =============================================================================
# 1. HERO
# =============================================================================
def hero():
    H = 430
    words = ["RESEARCHING", "DEFINING", "BUILDING", "SHIPPING"]
    x = 40
    wx = []
    for wd in words:
        wx.append(x); x += measure(wd, "mono", 11, 500, 1.6) + 26
    css = f"""
    .dot{{animation:pulse 2.4s ease-in-out infinite}}
    @keyframes pulse{{0%,100%{{opacity:1}}50%{{opacity:.25}}}}
    .w{{opacity:0;animation:cyc 8s linear infinite}}
    .w1{{animation-delay:0s}}.w2{{animation-delay:2s}}.w3{{animation-delay:4s}}.w4{{animation-delay:6s}}
    @keyframes cyc{{0%{{opacity:0}}3%{{opacity:1}}22%{{opacity:1}}25%{{opacity:0}}100%{{opacity:0}}}}
    .rise{{animation:rise 1.1s cubic-bezier(.2,.7,.2,1) both}}
    .r2{{animation-delay:.15s}}.r3{{animation-delay:.35s}}
    @keyframes rise{{from{{opacity:0;transform:translateY(14px)}}to{{opacity:1;transform:none}}}}
    .scan{{animation:scan 9s linear infinite}}
    @keyframes scan{{from{{transform:translateX(-60px)}}to{{transform:translateX(900px)}}}}
    """
    portrait = img_uri("profile.webp", 460, H, box=(560, 0, 1672, 942), focus=(0.42, 0.40), q=80)
    b = f"""
    <defs>
      <pattern id="dots" width="22" height="22" patternUnits="userSpaceOnUse"><circle cx="1" cy="1" r="1" fill="#1d1d1a"/></pattern>
      <linearGradient id="fade" x1="0" x2="1"><stop offset="0" stop-color="#fff" stop-opacity="0"/><stop offset=".42" stop-color="#fff" stop-opacity=".92"/><stop offset="1" stop-color="#fff"/></linearGradient>
      <mask id="m"><rect x="{W-460}" width="460" height="{H}" fill="url(#fade)"/></mask>
      <linearGradient id="glow" x1="0" x2="1"><stop offset="0" stop-color="{LIME}" stop-opacity="0"/><stop offset=".5" stop-color="{LIME}" stop-opacity=".9"/><stop offset="1" stop-color="{LIME}" stop-opacity="0"/></linearGradient>
      <clipPath id="c"><rect width="{W}" height="{H}" rx="14"/></clipPath>
    </defs>
    <g clip-path="url(#c)">
      <rect width="{W}" height="{H}" fill="{INK}"/>
      <rect width="{W}" height="{H}" fill="url(#dots)"/>
      <image href="{portrait}" x="{W-460}" y="0" width="460" height="{H}" mask="url(#m)" opacity=".96"/>
      <rect y="{H-1.5}" width="60" height="1.5" fill="url(#glow)" class="scan" style="width:120px"/>
    </g>
    <rect x=".5" y=".5" width="{W-1}" height="{H-1}" rx="14" fill="none" stroke="{LINE}"/>

    {text("DIVYANSH / 2026", 40, 46, "mono", 11, MUTED, 500, 1.8)}
    <circle class="dot" cx="{W-40-measure("OPEN TO PM ROLES  ·  BOOKING JAN 2027","mono",11,500,1.8)-16}" cy="42.5" r="3.5" fill="{LIME}"/>
    {text("OPEN TO PM ROLES  ·  BOOKING JAN 2027", W-40, 46, "mono", 11, CREAM, 500, 1.8, "end")}
    <line x1="40" y1="64" x2="{W-40}" y2="64" stroke="{LINE}"/>

    <g class="rise">{text("AI PRODUCT MANAGER  ·  DESIGNER  ·  BUILDER", 40, 118, "mono", 12, LIME, 500, 2.2)}</g>
    <g class="rise r2">{text("I BUILD.", 34, 252, "sans", 132, CREAM, 700, -5.5)}</g>
    <g class="rise r3">{text("I turn ideas into things you can actually use.", 40, 306, "italic", 31, CREAM)}</g>

    <line x1="40" y1="352" x2="{W-40}" y2="352" stroke="{LINE}"/>
    {''.join(text(w, wx[i], 388, "mono", 11, "#5c5b57", 500, 1.6) for i, w in enumerate(words))}
    {''.join(f'<g class="w w{i+1}">' + text(w, wx[i], 388, "mono", 11, LIME, 600, 1.6) + '</g>' for i, w in enumerate(words))}
    """
    write("hero.svg", W, H, b, css)


# =============================================================================
# 2. STATS (paper strip = editorial inversion)
# =============================================================================
def stats():
    H = 144; T = 16  # T = transparent top margin
    items = [("500+", "SCOREVEDAA USERS"), ("50+", "USER INTERVIEWS"), ("7", "CLIENT SITES SHIPPED"), ("300+", "SCREENS PROTOTYPED")]
    col = (W - 80) / 4
    css = ".s{animation:up .9s ease-out both}.s1{animation-delay:.1s}.s2{animation-delay:.25s}.s3{animation-delay:.4s}.s4{animation-delay:.55s}@keyframes up{from{opacity:0;transform:translateY(8px)}to{opacity:1;transform:none}}"
    b = f'<rect y="{T}" width="{W}" height="{H-T}" rx="14" fill="{PAPER}"/><g transform="translate(0,{T})">'
    for i, (n, l) in enumerate(items):
        x = 40 + i * col
        if i: b += f'<line x1="{x-18}" y1="30" x2="{x-18}" y2="{H-30}" stroke="#d9d6cc"/>'
        b += f'<g class="s s{i+1}">' + text(n, x, 76, "serif", 58, INK) + text(l, x + 2, 102, "mono", 10, "#5c5b57", 500, 1.6) + "</g>"
    b += "</g>"
    write("stats.svg", W, H, b, css)


# =============================================================================
# 3. SECTION LABELS
# =============================================================================
def label(fname, num, title, right=""):
    H = 54
    b = (text(num, 4, 34, "mono", 11, LIME, 600, 2) +
         text(title, 4 + measure(num, "mono", 11, 600, 2) + 18, 34, "mono", 11, CREAM, 500, 2.4) +
         (text(right, W - 4, 34, "mono", 11, MUTED, 500, 1.8, "end") if right else "") +
         f'<line x1="0" y1="46" x2="{W}" y2="46" stroke="{LINE}"/>')
    write(fname, W, H, b)


# =============================================================================
# 4. WORK CARDS
# =============================================================================
CARDS = [
    ("01", "scorevedaa.webp", "ScoreVedaa", "AI CAT prep: from idea to 500+ users, 6 features shipped", "AI PRODUCT", "LIVE", "scorevedaa", (0.5, 0.2)),
    ("02", "memorable-tourism.webp", "Memorable Tourism", "Travel storytelling with rule-based trip planning", "CLIENT · WEB", "LIVE", "memorable-tourism", (0.5, 0.3)),
    ("03", "neuramach-ai.webp", "NeuraMach.AI", "Repositioning an AI company around what it can do", "STRATEGY · WEB", "LIVE", "neuramach-ai", (0.5, 0.3)),
    ("04", "studio-2four.webp", "Studio 2Four", "A motion-led site for a creative studio", "CLIENT · WEB", "IN PROGRESS", "studio-2four", (0.5, 0.4)),
]


def card(c):
    num, imgf, title, desc, tag, status, slug, focus = c
    CW, CH, IH = 410, 318, 206
    css = ".arr{transition:none}"
    uri = img_uri(imgf, CW * 2, IH * 2, focus=focus, q=74)
    live = status == "LIVE"
    pill_w = measure(status, "mono", 9.5, 600, 1.5) + 22
    b = f"""
    <defs><clipPath id="cc"><rect width="{CW}" height="{CH}" rx="14"/></clipPath>
      <linearGradient id="sh" x1="0" y1="0" x2="0" y2="1"><stop offset=".55" stop-color="{INK}" stop-opacity="0"/><stop offset="1" stop-color="{INK}"/></linearGradient></defs>
    <g clip-path="url(#cc)">
      <rect width="{CW}" height="{CH}" fill="{INK}"/>
      <image href="{uri}" width="{CW}" height="{IH}" preserveAspectRatio="xMidYMid slice"/>
      <rect width="{CW}" height="{IH}" fill="url(#sh)"/>
    </g>
    <rect x=".5" y=".5" width="{CW-1}" height="{CH-1}" rx="14" fill="none" stroke="{LINE}"/>
    {text(num, 24, 38, "mono", 11, CREAM, 600, 2)}
    <rect x="{CW-24-pill_w}" y="22" width="{pill_w}" height="24" rx="12" fill="{INK}" fill-opacity=".72" stroke="{LINE}"/>
    <circle cx="{CW-24-pill_w+12}" cy="34" r="3" fill="{LIME if live else '#d9a441'}"{' class="dot"' if live else ''}/>
    {text(status, CW-24-pill_w+21, 37.5, "mono", 9.5, CREAM, 600, 1.5)}
    {text(title, 24, 246, "serif", 34, CREAM)}
    {arrow(CW-26, 224, 11)}
    {text(desc, 24, 275, "sans", 12.5, "#b7b5ad", 400)}
    {text(tag, 24, 301, "mono", 9.5, MUTED, 500, 1.8)}
    """
    css = ".dot{animation:p 2.4s ease-in-out infinite}@keyframes p{0%,100%{opacity:1}50%{opacity:.25}}"
    write(f"work-{slug}.svg", CW, CH, b, css)


# =============================================================================
# 5. PROCESS
# =============================================================================
def process():
    H = 168
    steps = [("01", "Research"), ("02", "Define"), ("03", "Design"), ("04", "Build"), ("05", "Ship")]
    n = len(steps); x0, x1 = 90, W - 90; gap = (x1 - x0) / (n - 1)
    css = f"""
    .trav{{animation:go 7s cubic-bezier(.6,0,.4,1) infinite}}
    @keyframes go{{0%{{transform:translateX(0)}}85%,100%{{transform:translateX({x1-x0}px)}}}}
    .fillb{{transform-origin:{x0}px 0;animation:fill 7s cubic-bezier(.6,0,.4,1) infinite}}
    @keyframes fill{{0%{{transform:scaleX(0)}}85%,100%{{transform:scaleX(1)}}}}
    """
    b = f'<rect width="{W}" height="{H}" rx="14" fill="{INK}"/><rect x=".5" y=".5" width="{W-1}" height="{H-1}" rx="14" fill="none" stroke="{LINE}"/>'
    b += f'<line x1="{x0}" y1="62" x2="{x1}" y2="62" stroke="{LINE}" stroke-width="1.5"/>'
    b += f'<line class="fillb" x1="{x0}" y1="62" x2="{x1}" y2="62" stroke="{LIME}" stroke-width="1.5"/>'
    for i, (nn, t) in enumerate(steps):
        x = x0 + i * gap
        b += f'<circle cx="{x}" cy="62" r="5" fill="{INK}" stroke="{MUTED}" stroke-width="1.5"/>'
        b += text(nn, x, 96, "mono", 10, MUTED, 500, 2, "middle")
        b += text(t, x, 132, "serif", 36, CREAM, anchor="middle")
    b += f'<g class="trav"><circle cx="{x0}" cy="62" r="9" fill="{LIME}" fill-opacity=".22"/><circle cx="{x0}" cy="62" r="4.5" fill="{LIME}"/></g>'
    b += text("ONE PERSON ACROSS PRODUCT, DESIGN AND ENGINEERING — FEWER HANDOFFS", W / 2, 32, "mono", 10, MUTED, 500, 2, "middle")
    write("process.svg", W, H, b, css)


# =============================================================================
# 6. TOOLBOX  (monochrome tags; edit TOOLS to match reality)
# =============================================================================
TOOLS = [
    ("PRODUCT", ["Discovery", "PRDs", "Roadmaps", "Prototyping", "User interviews", "Analytics"]),
    ("DESIGN", ["Figma", "Branding", "Motion", "Design systems"]),
    ("BUILD", ["Next.js", "TypeScript", "Python", "Tailwind", "Vercel", "Claude"]),
]


def toolbox():
    rowh = 50; H = 36 + rowh * len(TOOLS)
    b = f'<rect width="{W}" height="{H}" rx="14" fill="{INK}"/><rect x=".5" y=".5" width="{W-1}" height="{H-1}" rx="14" fill="none" stroke="{LINE}"/>'
    for r, (cat, items) in enumerate(TOOLS):
        y = 18 + r * rowh + 26
        b += text(cat, 28, y + 4, "mono", 10, LIME, 600, 2)
        x = 130
        for t in items:
            w = measure(t, "sans", 12.5, 500) + 26
            b += f'<rect x="{x}" y="{y-16}" width="{w}" height="30" rx="15" fill="none" stroke="#3a3a35"/>'
            b += text(t, x + 13, y + 4, "sans", 12.5, CREAM, 500)
            x += w + 8
        if r < len(TOOLS) - 1:
            b += f'<line x1="28" y1="{y+24}" x2="{W-28}" y2="{y+24}" stroke="{LINE}" stroke-opacity=".6"/>'
    write("toolbox.svg", W, H, b)


# =============================================================================
# 7. BUTTONS + FOOTER
# =============================================================================
def button(fname, label_, primary=False):
    w = round(measure(label_, "mono", 11, 600, 2) + 62); H = 46
    fill, stroke, tc = (LIME, LIME, INK) if primary else (INK, "#3a3a35", CREAM)
    css = ".b{transition:none}"
    b = (f'<rect x=".5" y=".5" width="{w-1}" height="{H-1}" rx="23" fill="{fill}" stroke="{stroke}"/>' +
         text(label_, 24, 28, "mono", 11, tc, 600, 2) + arrow(w - 22, 17, 8, tc, 1.5))
    write(fname, w, H, b)
    return w


def footer():
    H = 70
    b = (f'<line x1="0" y1="1" x2="{W}" y2="1" stroke="{LINE}"/>' +
         text("Let's build something useful.", W / 2, 46, "italic", 30, CREAM, anchor="middle"))
    write("footer.svg", W, H, b)


if __name__ == "__main__":
    hero(); stats()
    label("h-work.svg", "01", "SELECTED WORK", "FULL CASE STUDIES ON THE SITE")
    for c in CARDS: card(c)
    label("h-process.svg", "02", "HOW I WORK")
    process()
    label("h-tools.svg", "03", "TOOLBOX")
    toolbox()
    label("h-contact.svg", "04", "SAY HELLO")
    button("btn-site.svg", "PORTFOLIO", True); button("btn-linkedin.svg", "LINKEDIN"); button("btn-email.svg", "EMAIL"); button("btn-cv.svg", "DOWNLOAD CV")
    footer()
