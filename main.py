# Deterministic 1024x1024 broadsheet front page, pure stdlib.
import math
import os
import struct
import zlib

W = H = 1024
CREAM = (244, 238, 222)
CARD = (250, 246, 234)
INK = (26, 26, 24)
ACCENT = (176, 40, 40)
HAIR = (128, 118, 100)

MARGIN = 32
COL_GAP = 16
ROW_GAP = 18
CARD_W = (W - 2 * MARGIN - COL_GAP) // 2
CARD_H = 190
GRID_Y = [176 + i * (CARD_H + ROW_GAP) for i in range(4)]

# 5x7 bitmap font, '#' is ink.
FONT = {
    ' ': [".....", ".....", ".....", ".....", ".....", ".....", "....."],
    'A': ["..#..", ".#.#.", "#...#", "#...#", "#####", "#...#", "#...#"],
    'B': ["####.", "#...#", "#...#", "####.", "#...#", "#...#", "####."],
    'C': [".###.", "#...#", "#....", "#....", "#....", "#...#", ".###."],
    'D': ["####.", "#...#", "#...#", "#...#", "#...#", "#...#", "####."],
    'E': ["#####", "#....", "#....", "####.", "#....", "#....", "#####"],
    'F': ["#####", "#....", "#....", "####.", "#....", "#....", "#...."],
    'G': [".###.", "#...#", "#....", "#..##", "#...#", "#...#", ".###."],
    'H': ["#...#", "#...#", "#...#", "#####", "#...#", "#...#", "#...#"],
    'I': [".###.", "..#..", "..#..", "..#..", "..#..", "..#..", ".###."],
    'J': ["..###", "...#.", "...#.", "...#.", "...#.", "#..#.", ".##.."],
    'K': ["#...#", "#..#.", "#.#..", "##...", "#.#..", "#..#.", "#...#"],
    'L': ["#....", "#....", "#....", "#....", "#....", "#....", "#####"],
    'M': ["#...#", "##.##", "#.#.#", "#.#.#", "#...#", "#...#", "#...#"],
    'N': ["#...#", "##..#", "#.#.#", "#..##", "#...#", "#...#", "#...#"],
    'O': [".###.", "#...#", "#...#", "#...#", "#...#", "#...#", ".###."],
    'P': ["####.", "#...#", "#...#", "####.", "#....", "#....", "#...."],
    'Q': [".###.", "#...#", "#...#", "#...#", "#.#.#", "#..#.", ".##.#"],
    'R': ["####.", "#...#", "#...#", "####.", "#.#..", "#..#.", "#...#"],
    'S': [".###.", "#...#", "#....", ".###.", "....#", "#...#", ".###."],
    'T': ["#####", "..#..", "..#..", "..#..", "..#..", "..#..", "..#.."],
    'U': ["#...#", "#...#", "#...#", "#...#", "#...#", "#...#", ".###."],
    'V': ["#...#", "#...#", "#...#", "#...#", "#...#", ".#.#.", "..#.."],
    'W': ["#...#", "#...#", "#...#", "#.#.#", "#.#.#", "##.##", "#...#"],
    'X': ["#...#", "#...#", ".#.#.", "..#..", ".#.#.", "#...#", "#...#"],
    'Y': ["#...#", "#...#", ".#.#.", "..#..", "..#..", "..#..", "..#.."],
    'Z': ["#####", "....#", "...#.", "..#..", ".#...", "#....", "#####"],
    '0': [".###.", "#...#", "#..##", "#.#.#", "##..#", "#...#", ".###."],
    '1': ["..#..", ".##..", "..#..", "..#..", "..#..", "..#..", ".###."],
    '2': [".###.", "#...#", "....#", "...#.", "..#..", ".#...", "#####"],
    '3': [".###.", "#...#", "....#", "..##.", "....#", "#...#", ".###."],
    '4': ["...#.", "..##.", ".#.#.", "#..#.", "#####", "...#.", "...#."],
    '5': ["#####", "#....", "#....", "####.", "....#", "#...#", ".###."],
    '6': [".###.", "#...#", "#....", "####.", "#...#", "#...#", ".###."],
    '7': ["#####", "....#", "...#.", "..#..", "..#..", "..#..", "..#.."],
    '8': [".###.", "#...#", "#...#", ".###.", "#...#", "#...#", ".###."],
    '9': [".###.", "#...#", "#...#", ".####", "....#", "#...#", ".###."],
    '.': [".....", ".....", ".....", ".....", ".....", ".##..", ".##.."],
    ',': [".....", ".....", ".....", ".....", ".....", ".##..", ".#..."],
    '-': [".....", ".....", ".....", ".###.", ".....", ".....", "....."],
    ':': [".....", ".....", ".##..", ".##..", ".....", ".##..", ".##.."],
    '!': ["..#..", "..#..", "..#..", "..#..", "..#..", ".....", "..#.."],
    "'": ["..#..", "..#..", ".#...", ".....", ".....", ".....", "....."],
    '/': ["....#", "....#", "...#.", "..#..", ".#...", "#....", "#...."],
}

BUF = bytearray(W * H * 3)


def set_pixel(x, y, c):
    if 0 <= x < W and 0 <= y < H:
        i = (y * W + x) * 3
        BUF[i] = c[0]
        BUF[i + 1] = c[1]
        BUF[i + 2] = c[2]


def draw_rect(x, y, w, h, c):
    x0, y0 = max(0, x), max(0, y)
    x1, y1 = min(W, x + w), min(H, y + h)
    for yy in range(y0, y1):
        row = yy * W
        for xx in range(x0, x1):
            i = (row + xx) * 3
            BUF[i] = c[0]
            BUF[i + 1] = c[1]
            BUF[i + 2] = c[2]


def draw_disc(cx, cy, r, c):
    r2 = r * r
    for yy in range(cy - r, cy + r + 1):
        for xx in range(cx - r, cx + r + 1):
            dx, dy = xx - cx, yy - cy
            if dx * dx + dy * dy <= r2:
                set_pixel(xx, yy, c)


def draw_ring(cx, cy, r, c, t=2):
    outer, inner = r * r, (r - t) * (r - t)
    for yy in range(cy - r, cy + r + 1):
        for xx in range(cx - r, cx + r + 1):
            dx, dy = xx - cx, yy - cy
            d = dx * dx + dy * dy
            if inner < d <= outer:
                set_pixel(xx, yy, c)


def draw_line(x0, y0, x1, y1, c, t=1):
    dx, sx = abs(x1 - x0), 1 if x0 < x1 else -1
    dy, sy = -abs(y1 - y0), 1 if y0 < y1 else -1
    err, r = dx + dy, t // 2
    while True:
        if t <= 1:
            set_pixel(x0, y0, c)
        else:
            draw_disc(x0, y0, r, c)
        if x0 == x1 and y0 == y1:
            break
        e2 = 2 * err
        if e2 >= dy:
            err += dy
            x0 += sx
        if e2 <= dx:
            err += dx
            y0 += sy


def fill_polygon(pts, c):
    x0, x1 = min(p[0] for p in pts), max(p[0] for p in pts)
    y0, y1 = min(p[1] for p in pts), max(p[1] for p in pts)
    n = len(pts)
    for yy in range(y0, y1 + 1):
        for xx in range(x0, x1 + 1):
            inside = False
            j = n - 1
            for i in range(n):
                xi, yi = pts[i]
                xj, yj = pts[j]
                if (yi > yy) != (yj > yy):
                    xc = (xj - xi) * (yy - yi) / (yj - yi) + xi
                    if xx < xc:
                        inside = not inside
                j = i
            if inside:
                set_pixel(xx, yy, c)


def measure(text, scale):
    return len(text) * 6 * scale


def draw_text(x, y, text, scale, color):
    for ch in text:
        glyph = FONT.get(ch, FONT[' '])
        for row in range(7):
            bits = glyph[row]
            for col in range(5):
                if bits[col] == '#':
                    draw_rect(x + col * scale, y + row * scale, scale, scale, color)
        x += 6 * scale
    return len(text) * 6 * scale


def wrap(text, scale, max_w):
    lines, current = [], ''
    for word in text.split(' '):
        trial = word if not current else current + ' ' + word
        if measure(trial, scale) <= max_w:
            current = trial
        else:
            if current:
                lines.append(current)
            current = word
    if current:
        lines.append(current)
    return lines


# Glyphs, drawn centered on (cx, cy).
def glyph_flag(cx, cy):
    draw_line(cx - 28, cy + 30, cx - 28, cy - 30, INK, 3)
    draw_disc(cx - 28, cy - 33, 3, INK)
    draw_rect(cx - 26, cy - 30, 46, 36, INK)
    draw_rect(cx - 26, cy - 18, 46, 12, CREAM)


def glyph_bars(cx, cy):
    draw_line(cx - 30, cy + 30, cx + 30, cy + 30, INK, 3)
    draw_rect(cx - 28, cy + 16, 16, 14, INK)
    draw_rect(cx - 6, cy + 6, 16, 24, INK)
    draw_rect(cx + 16, cy - 4, 16, 34, INK)


def glyph_globe(cx, cy):
    draw_ring(cx, cy, 30, INK, 3)
    draw_line(cx - 30, cy, cx + 30, cy, INK, 2)
    draw_line(cx, cy - 30, cx, cy + 30, INK, 2)


def glyph_chip(cx, cy):
    draw_rect(cx - 30, cy - 30, 60, 60, INK)
    draw_rect(cx - 20, cy - 20, 40, 40, CARD)
    draw_rect(cx - 12, cy - 12, 24, 24, INK)
    for off in (-20, -8, 4, 16):
        draw_rect(cx + off, cy - 38, 6, 8, INK)
        draw_rect(cx + off, cy + 30, 6, 8, INK)
        draw_rect(cx - 38, cy + off, 8, 6, INK)
        draw_rect(cx + 30, cy + off, 8, 6, INK)


def glyph_ball(cx, cy):
    draw_ring(cx, cy, 30, INK, 3)
    pts = [(int(cx + 12 * math.cos(a)), int(cy + 12 * math.sin(a)))
           for a in (-math.pi / 2 + k * 2 * math.pi / 5 for k in range(5))]
    fill_polygon(pts, INK)
    for k in range(5):
        a = -math.pi / 2 + k * 2 * math.pi / 5
        draw_line(int(cx + 12 * math.cos(a)), int(cy + 12 * math.sin(a)),
                  int(cx + 30 * math.cos(a)), int(cy + 30 * math.sin(a)), INK, 2)


def glyph_cross(cx, cy):
    draw_rect(cx - 10, cy - 30, 20, 60, INK)
    draw_rect(cx - 30, cy - 10, 60, 20, INK)


def glyph_rocket(cx, cy):
    fill_polygon([(cx - 10, cy - 20), (cx + 10, cy - 20), (cx, cy - 38)], INK)
    draw_rect(cx - 10, cy - 20, 20, 44, INK)
    fill_polygon([(cx - 10, cy + 14), (cx - 10, cy + 24), (cx - 20, cy + 24)], INK)
    fill_polygon([(cx + 10, cy + 14), (cx + 10, cy + 24), (cx + 20, cy + 24)], INK)
    draw_disc(cx, cy - 6, 6, INK)
    fill_polygon([(cx - 6, cy + 24), (cx + 6, cy + 24), (cx, cy + 36)], INK)


STORIES = [
    ("POLITICS", "BERLIN PASSES BUDGET DEAL",
     "COALITION PASSES THE 2027 BUDGET, ADDING RAIL FUNDS AND A NEW DEFENCE LEVY.",
     glyph_flag, True),
    ("ECONOMY", "YUAN OIL TRADE SETS RECORD",
     "SHANGHAI CRUDE FUTURES HIT A RECORD AS MORE EXPORTERS PRICE BARRELS IN YUAN.",
     glyph_bars, False),
    ("CLIMATE", "HURRICANE SEASON BREAKS RECORDS",
     "FORECASTERS COUNTED 24 NAMED STORMS AND TWO LANDFALLS AS GRID REPAIRS BEGIN.",
     glyph_globe, False),
    ("TECHNOLOGY", "TWO-NANOMETRE CHIPS DEBUT",
     "A PILOT LINE SHIPPED FIRST 2NM SAMPLES, PROMISING FASTER, COOLER PHONES AND SERVERS.",
     glyph_chip, True),
    ("SPORT", "WORLD CUP GROUPS DRAWN",
     "EIGHT GROUPS WERE SET IN MADRID FOR THE FINALS THAT OPEN IN JULY 2027.",
     glyph_ball, False),
    ("HEALTH", "MALARIA VACCINE REACHES 40 NATIONS",
     "WHO SHIPPED 30 MILLION DOSES FOR SEASONAL CAMPAIGNS ACROSS AFRICA, A RECORD YEAR.",
     glyph_cross, False),
    ("SPACE", "LUNAR GATEWAY POWERS UP",
     "SOLAR ARRAYS AND CORE MODULE CAME ONLINE, CLEARING A PATH FOR THE 2028 CREW.",
     glyph_rocket, True),
]


def draw_card(x, y, w, h, category, headline, summary, glyph_fn, accent):
    draw_rect(x, y, w, h, INK)
    draw_rect(x + 2, y + 2, w - 4, h - 4, CARD)

    pad, gsz = 14, 88
    tx = x + pad
    tw = w - 2 * pad - gsz - 8
    gx = x + w - pad - gsz
    gy = y + (h - gsz) // 2
    draw_rect(gx, gy, gsz, gsz, INK)
    draw_rect(gx + 2, gy + 2, gsz - 4, gsz - 4, CREAM)
    glyph_fn(gx + gsz // 2, gy + gsz // 2)

    kicker = ACCENT if accent else INK
    hlines = wrap(headline, 3, tw)
    slines = wrap(summary, 2, tw)
    text_h = 14 + 2 + 2 + 6 + len(hlines) * 24 + 8 + len(slines) * 17
    start = y + (h - text_h) // 2

    draw_text(tx, start, category, 2, kicker)
    draw_rect(tx, start + 16, measure(category, 2), 2, kicker)
    hy = start + 24
    for line in hlines:
        draw_text(tx, hy, line, 3, INK)
        hy += 24
    sy = hy + 8
    for line in slines:
        draw_text(tx, sy, line, 2, INK)
        sy += 17


def draw_grid():
    vx = MARGIN + CARD_W + COL_GAP // 2
    top = GRID_Y[0]
    bottom = GRID_Y[2] + CARD_H
    draw_rect(vx, top, 1, bottom - top, HAIR)
    for i in range(3):
        gy = GRID_Y[i] + CARD_H + ROW_GAP // 2
        draw_rect(MARGIN, gy, 2 * CARD_W + COL_GAP, 1, HAIR)


def draw_footer():
    draw_rect(MARGIN, 990, W - 2 * MARGIN, 2, ACCENT)
    draw_rect(0, 994, W, H - 994, INK)
    ty = 994 + (H - 994 - 14) // 2
    draw_text(MARGIN, ty, "WORLD REPORT", 2, CREAM)
    draw_text(W - MARGIN - measure("01", 2), ty, "01", 2, CREAM)


def draw_masthead():
    title, scale = "THE GLOBAL POST", 9
    draw_text((W - measure(title, scale)) // 2, 30, title, scale, INK)

    date, scale = "SUNDAY 29 NOVEMBER 2026", 4
    draw_text((W - measure(date, scale)) // 2, 98, date, scale, ACCENT)

    left, right = "WORLD EDITION", "LATE EDITION - ONE COIN"
    draw_text(MARGIN, 140, left, 2, INK)
    draw_text(W - MARGIN - measure(right, 2), 140, right, 2, INK)

    draw_rect(MARGIN, 168, W - 2 * MARGIN, 5, ACCENT)


def write_png(path):
    raw = bytearray()
    for y in range(H):
        raw.append(0)
        raw.extend(BUF[y * W * 3:(y + 1) * W * 3])
    compressed = zlib.compress(bytes(raw), 9)

    def chunk(kind, data):
        block = kind + data
        return (struct.pack('>I', len(data)) + block +
                struct.pack('>I', zlib.crc32(block) & 0xffffffff))

    ihdr = struct.pack('>IIBBBBB', W, H, 8, 2, 0, 0, 0)
    png = (b'\x89PNG\r\n\x1a\n' + chunk(b'IHDR', ihdr) +
           chunk(b'IDAT', compressed) + chunk(b'IEND', b''))
    with open(path, 'wb') as fh:
        fh.write(png)


def main():
    out_dir = os.environ.get('MAKEFUN_OUTPUT_DIR', '/output')
    os.makedirs(out_dir, exist_ok=True)

    draw_rect(0, 0, W, H, CREAM)
    draw_masthead()
    draw_grid()

    for i, (cat, head, summ, gfn, accent) in enumerate(STORIES):
        if i < 6:
            col, row = i % 2, i // 2
            x = MARGIN + col * (CARD_W + COL_GAP)
            draw_card(x, GRID_Y[row], CARD_W, CARD_H, cat, head, summ, gfn, accent)
        else:
            draw_card(MARGIN, GRID_Y[3], W - 2 * MARGIN, CARD_H, cat, head, summ, gfn, accent)

    draw_footer()
    write_png(os.path.join(out_dir, 'entry.png'))


if __name__ == '__main__':
    main()
