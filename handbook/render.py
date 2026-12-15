"""Lay out one self-contained, bookmarked lesson per physical page."""

import json, os, sys
from pathlib import Path
from reportlab.pdfgen.canvas import Canvas
from reportlab.pdfbase import pdfmetrics as fm
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.lib.colors import HexColor
from .content import DEST, ROOT, CHAPTERS, PAGES, START, examples
from .exhibits import CHARTS, SOURCES, EXCEPTIONS

NAVY = "#112D44"
INK = "#152F43"
TEAL = "#006F69"
SEA = "#00887F"
GOLD = "#F0BB67"
PAPER = "#FDFCF9"
MINT = "#E4F3F0"
STEEL = "#496272"
RULE = "#C6D5D7"
WHITE = "#FFFFFF"
LIGHT = "#BCE7DE"
OCHRE = "#904C24"
W, H = 630, 870
L = 43
A = W - 2 * L
S = "Sans"
B = "Bold"
T = "Text"
I = "Italic"
M = "Mono"
PATH = DEST / "learning_handbook.pdf"
TMP = ROOT.parent / "tmp" / "pdfs"


def fonts():
    win = Path(os.environ.get("WINDIR", "C:/Windows")) / "Fonts"
    uni = Path("/usr/share/fonts/truetype/dejavu")
    for k, w, l in [
        (S, "segoeui", "DejaVuSans"),
        (B, "segoeuib", "DejaVuSans-Bold"),
        (T, "georgia", "DejaVuSerif"),
        (I, "georgiai", "DejaVuSerif-Italic"),
        (M, "consola", "DejaVuSansMono"),
        ("Symbols", "seguisym", "DejaVuSans"),
    ]:
        f = win / (w + ".ttf")
        if not f.is_file():
            f = uni / (l + ".ttf")
        fm.registerFont(TTFont(k, str(f)))


def width(v, font, size):
    return fm.stringWidth(str(v), font, size)


def fit(s, font, size, space):
    return min(size, size * space / max(width(s, font, size), 1))


def box(x, y, w, h, color):
    pdf.setFillColor(HexColor(color))
    pdf.rect(x, H - y - h, w, h, fill=1, stroke=0)


def rule(y, x=L, w=A, color=RULE, h=0.7):
    box(x, y, w, h, color)


def label(s, x, y, font=S, size=11, color=INK, align="left", limit=None):
    if limit:
        size = fit(s, font, size, limit)
    s = str(s)
    w = width(s, font, size)
    if align == "right":
        x -= w
    if align == "center":
        x -= w / 2
    assert x >= 0 and x + w <= W + 0.1 and y < H and y > 0, (num, s, x, y, w)
    pdf.setFillColor(HexColor(color))
    pdf.setFont(font, size)
    pdf.drawString(x, H - y, s)
    for char in s:
        if ord(char) not in fm.getFont(font).face.charWidths:
            missing.add((font, char))
    return w


def wrap(s, font, size, w):
    out = []
    for token in s.split():
        if not out or width(out[-1] + " " + token, font, size) > w:
            out.append(token)
        else:
            out[-1] += " " + token
    assert all(width(line, font, size) <= w + 0.1 for line in out), (s, w)
    # Avoid a one-word final line.
    if len(out) > 1 and len(out[-1].split()) == 1:
        prev = out[-2].split()
        if len(prev) > 2 and width(prev[-1] + " " + out[-1], font, size) <= w:
            out[-1] = prev.pop() + " " + out[-1]
            out[-2] = " ".join(prev)
    return out


def para(s, x, y, font, size, w, leading, color=INK, paint=True):
    lines = wrap(s, font, size, w)
    if paint:
        for i, v in enumerate(lines):
            label(v, x, y + size + i * leading, font, size, color)
    return y + leading * len(lines)


def jump(x, y, w, h, dest):
    pdf.linkRect("", dest, (x, H - y - h, x + w, H - y), relative=0, thickness=0)


def url(x, y, w, h, uri):
    pdf.linkURL(uri, (x, H - y - h, x + w, H - y), relative=0, thickness=0)


def header(ch, j, title):
    name, short, n = CHAPTERS[ch - 1]
    box(0, 0, W, H, PAPER)
    if num == 1:
        box(0, 0, W, 165, NAVY)
        box(L, 27, 30, 3, GOLD)
        label("RESEARCH HANDBOOK     /     EQUITY CAPITAL MARKETS", L, 49, B, 9, LIGHT)
        label("Price discovery in Indian IPOs", L, 95, T, 35, WHITE, limit=A)
        label(
            "Investor behaviour, valuation and machine learning    /    2018–2026", L, 123, S, 13, LIGHT
        )
        label(
            "STUDY THROUGH 14 DEC 2026      •      100 WORKED LESSONS      •      PYTHON + SQL",
            L,
            148,
            B,
            8.5,
            GOLD,
        )
        label("CHAPTER GUIDE     /     SELECT A TOPIC", L, 188, B, 8.8, TEAL)
        col = A / 3
        for i, (_, topic, _) in enumerate(CHAPTERS):
            xx = L + i // 5 * col
            yy = 208 + i % 5 * 16
            label(str(START[i]).zfill(2), xx, yy, M, 9.4, TEAL)
            label(topic, xx + 20, yy, S, 9.6, NAVY, limit=col - 25)
            jump(xx, yy - 11, col - 4, 15, "ch" + str(i + 1))
        rule(287)
        label("01     INDIAN CAPITAL MARKETS", L, 306, B, 8.7, TEAL)
        label(title, L, 333, T, 21.5, NAVY)
        return 345
    if j == 1:
        box(0, 0, W, 118, NAVY)
        label(str(ch).zfill(2), L, 82, T, 51, GOLD)
        x = L + 86
        label(f"CHAPTER {ch:02}   /   {n} LESSONS", x, 39, B, 9, LIGHT)
        lines = wrap(name, T, 23, A - 90)
        for k, line in enumerate(lines):
            label(line, x, 74 - (len(lines) - 1) * 9 + 27 * k, T, 23, WHITE)
        label(title, L, 157, T, 25, NAVY, limit=A)
        return 172
    label("INDIAN IPOs     /     RESEARCH HANDBOOK", L, 33, B, 8.8, STEEL)
    label(f"{num:03}    /    100", W - L, 33, M, 9.4, TEAL, "right")
    rule(47)
    label(f"{ch:02}    {name.upper()}", L, 71, B, 9, TEAL, limit=A - 100)
    label(f"LESSON  {j} / {n}", W - L, 71, B, 8.8, STEEL, "right")
    label(title, L, 112, T, 27, NAVY, limit=A)
    return 130


def chart(x, y, w, h, entry):
    title, names, values = entry
    label(title, x, y + 9, B, 9.3, TEAL, limit=w - 2)
    col = max(width(t, S, 8.7) for t in names) + 7
    left = x + col
    step = (h - 16) / len(names)
    for i, (s, v) in enumerate(zip(names, values)):
        cy = y + 17 + (i + 0.5) * step
        label(s, x, cy + 3, S, 8.7, STEEL)
        span = w - col - 46
        box(left, cy - 3, span, 6, "#DFE8E9")
        box(left, cy - 3, span * v / max(values), 6, SEA if i == len(names) - 1 else NAVY)
        label(f"{v:,}", x + w, cy + 3, M, 8.9, INK, "right", 44)


def codebox(y, code, result, sz, paint):
    lines = code.splitlines()
    lh = sz * 1.32
    high = 42 + len(lines) * lh
    if paint:
        box(L, y, A, high, NAVY)
        label(f"PYTHON    /    {num:03}", L + 13, y + 16, B, 8, GOLD)
        label("learning_examples.py", W - L - 13, y + 16, M, 8.7, LIGHT, "right")
        for i, v in enumerate(lines):
            xx = L + 14
            yy = y + 32 + lh * i
            text, marker, comment = v.partition("#")
            tx = label(text, xx, yy, M, sz, WHITE, limit=A - 26)
            if marker:
                label("#" + comment, xx + tx, yy, M, sz, LIGHT, limit=A - 26 - tx)
        label("OUTPUT", L + 14, y + high - 9, B, 8, GOLD)
        label(result, L + 66, y + high - 9, M, sz, WHITE, limit=A - 84)
    return y + high


def practice(x, y, w, heading, question, answer, size, paint):
    if paint:
        rule(y, x, w, TEAL if x == L else OCHRE, 1.6)
        label(heading, x, y + 18, B, 8.8, TEAL if x == L else OCHRE)
    y = para(question, x, y + 25, B, size, w, size * 1.3, NAVY, paint)
    return para(answer, x, y + 7, S, size, w, size * 1.38, INK, paint)


def lesson(y, fields, result, scale, gap, paint=False):
    title, term, gloss, body, formula, method, code, q, ans, iv, reply = fields
    s = 11.9 * scale
    z = 11.5 * scale
    if paint:
        label(term, L, y + z, B, z, TEAL)
    y = para(gloss, L, y + z + 4, S, z, A, z * 1.34, STEEL, paint)
    y = para(body, L, y + gap, T, s, A, s * 1.46, INK, paint)
    y += gap
    coord = y
    mathsize = 12.5 * scale
    count = len(wrap(formula, B, mathsize, A - 28))
    h1 = mathsize * 1.35 * count + 18
    if paint:
        box(L, y, A, h1, MINT)
        box(L, y, 3, h1, SEA)
        para(formula, L + 13, y + 8, B, mathsize, A - 28, mathsize * 1.35, TEAL)
    y = coord + h1 + gap
    exhibit = CHARTS.get(num)
    if exhibit:
        tw = 304
        high = max(73, len(exhibit[1]) * 14 + 18)
        y2 = para(method, L, y, S, z, tw, z * 1.39, INK, paint)
        if paint:
            box(L + tw + 13, y + 1, 0.7, max(y2 - y, high), RULE)
            chart(L + tw + 26, y, A - tw - 26, high, exhibit)
        y = max(y + high, y2)
    else:
        y = para(method, L, y, S, z, A, z * 1.39, INK, paint)
    y = codebox(y + gap, code, result, 10.8 * scale, paint)
    y += gap * 1.17
    half = (A - 25) / 2
    a = practice(L, y, half, "EXERCISE    /    SOLUTION", q, ans, 11.2 * scale, paint)
    b = practice(
        L + half + 25, y, half, "INTERVIEW    /    MODEL ANSWER", iv, reply, 11.2 * scale, paint
    )
    return max(a, b)


def footer(ch, j):
    rule(798)
    label("READING", L, 816, B, 8, STEEL)
    x = L + 52
    for name, link in EXCEPTIONS.get(num, SOURCES[ch]):
        w = label(name, x, 816, S, 8.9, TEAL)
        url(x, 804, w, 15, link)
        x += w + 15
    assert x < W - 20, (x, num)
    label("CONTENTS", L, 845, B, 8.2, TEAL)
    jump(L, 832, 55, 17, "ch1")
    label("Examples are illustrative unless identified as project results.", L + 70, 845, I, 8.1, STEEL)
    label(f"{num:03}", W - L, 846, M, 12, NAVY, "right")
    if num > 1:
        label("PREV", W - L - 105, 845, B, 8.2, TEAL)
        jump(W - L - 109, 833, 31, 18, "pg" + str(num - 1))
    if num < 100:
        label("NEXT", W - L - 69, 845, B, 8.2, TEAL)
        jump(W - L - 73, 833, 32, 18, "pg" + str(num + 1))
    box(0, H - 4, W, 4, "#E1EBE9")
    box(0, H - 4, W * num / 100, 4, TEAL)


def render(outputs):
    global pdf, num, missing
    missing = set()
    fonts()
    pdf = Canvas(str(PATH), pagesize=(W, H), pageCompression=1, invariant=True)
    pdf.setTitle("Price Discovery in Indian IPOs | 100 worked lessons")
    pdf.setSubject("Equity capital markets, behavioural finance and quantitative research in Python")
    pdf.setAuthor("India IPO Quant Intelligence • Research handbook")
    pdf.setViewerPreference("DisplayDocTitle", "true")
    data = []
    for num, (ch, j, fields) in enumerate(PAGES, 1):
        pdf.bookmarkPage("pg" + str(num))
        if j == 1:
            pdf.bookmarkPage("ch" + str(ch))
            pdf.addOutlineEntry(f"{ch:02}  {CHAPTERS[ch - 1][0]}", "ch" + str(ch), level=0, closed=True)
        pdf.addOutlineEntry(f"{num:03}   {fields[0]}", "pg" + str(num), level=1)
        top = header(ch, j, fields[0])

        def measure(scale, gap, paint=False):
            return lesson(top, fields, outputs[num - 1], scale, gap, paint)

        scale = 1.115 if num > 1 else 0.95
        while measure(scale, 9) > 781 and scale > 0.76:
            scale -= 0.01
        gap = 9
        while gap < 25 and measure(scale, gap + 1) <= 780:
            gap += 1
        bottom = measure(scale, gap, True)
        data.append((num, round(scale, 3), gap, round(bottom, 1)))
        assert bottom < 790, data[-1]
        footer(ch, j)
        pdf.showPage()
    pdf.save()
    print(
        "Layout",
        min(data, key=lambda x: x[1]),
        min(data, key=lambda x: x[3]),
        max(data, key=lambda x: x[3]),
    )
    if missing:
        raise ValueError(missing)
    (TMP / "layout.json").write_text(json.dumps(data))
    print(PATH, PATH.stat().st_size)


if __name__ == "__main__":
    render(json.loads((TMP / "outputs.json").read_text()) if "--reuse" in sys.argv else examples())
