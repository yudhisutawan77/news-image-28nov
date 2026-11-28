#!/usr/bin/env python3
"""draw.py -- renders the front page for Saturday 28 November 2026.

Pure Python 3 standard library. Draws a 1024x1024 newspaper front page
with a 5x7 bitmap font and a hand-written PNG encoder (zlib + struct).
Run:  python3 draw.py   -> writes entry.png next to this file.
"""
import struct
import zlib

W, H = 1024, 1024

# ---- palette ------------------------------------------------------------
INK    = (22, 22, 26)      # near-black text
PAPER  = (250, 246, 236)   # newsprint cream
RED    = (172, 32, 32)     # headline accent
BLUE   = (26, 64, 138)     # story accent
TEAL   = (14, 96, 96)
GOLD   = (176, 128, 20)
GREY   = (110, 108, 100)
LIGHT  = (238, 232, 218)   # panel fill
SKY    = (196, 216, 232)
SEA    = (52, 96, 148)
SAND   = (224, 200, 150)
GREEN  = (46, 110, 54)
WHITE  = (255, 255, 255)


# ---- canvas -------------------------------------------------------------
class Canvas:
    def __init__(self, w, h, bg):
        self.w, self.h = w, h
        self.px = bytearray(bg) * (w * h)

    def set(self, x, y, c):
        if 0 <= x < self.w and 0 <= y < self.h:
            i = (y * self.w + x) * 3
            self.px[i:i + 3] = bytes(c)

    def fill_rect(self, x, y, w, h, c):
        x0, y0 = max(0, x), max(0, y)
        x1, y1 = min(self.w, x + w), min(self.h, y + h)
        if x1 <= x0 or y1 <= y0:
            return
        row = bytes(c) * (x1 - x0)
        for yy in range(y0, y1):
            i = (yy * self.w + x0) * 3
            self.px[i:i + len(row)] = row

    def rect(self, x, y, w, h, c, t=1):
        self.fill_rect(x, y, w, t, c)
        self.fill_rect(x, y + h - t, w, t, c)
        self.fill_rect(x, y, t, h, c)
        self.fill_rect(x + w - t, y, t, h, c)

    def hline(self, x, y, w, c, t=1):
        self.fill_rect(x, y, w, t, c)

    def vline(self, x, y, h, c, t=1):
        self.fill_rect(x, y, t, h, c)

    def line(self, x0, y0, x1, y1, c, t=1):
        dx, dy = abs(x1 - x0), abs(y1 - y0)
        sx = 1 if x0 < x1 else -1
        sy = 1 if y0 < y1 else -1
        err = dx - dy
        while True:
            self.fill_rect(x0 - t // 2, y0 - t // 2, t, t, c)
            if x0 == x1 and y0 == y1:
                return
            e2 = 2 * err
            if e2 > -dy:
                err -= dy
                x0 += sx
            if e2 < dx:
                err += dx
                y0 += sy

    def disc(self, cx, cy, r, c):
        for yy in range(cy - r, cy + r + 1):
            dx = int((r * r - (yy - cy) ** 2) ** 0.5)
            self.fill_rect(cx - dx, yy, 2 * dx + 1, 1, c)

    def ring(self, cx, cy, r, c, t=2):
        for k in range(t):
            rr = r - k
            for a in range(360):
                import math
                x = cx + int(rr * math.cos(math.radians(a)))
                y = cy + int(rr * math.sin(math.radians(a)))
                self.set(x, y, c)

    def poly(self, pts, c):
        """Filled polygon, scanline fill."""
        if len(pts) < 3:
            return
        ys = [p[1] for p in pts]
        for y in range(min(ys), max(ys) + 1):
            xs = []
            n = len(pts)
            for i in range(n):
                x0, y0 = pts[i]
                x1, y1 = pts[(i + 1) % n]
                if (y0 <= y < y1) or (y1 <= y < y0):
                    xs.append(x0 + (y - y0) * (x1 - x0) / (y1 - y0))
            xs.sort()
            for i in range(0, len(xs) - 1, 2):
                self.fill_rect(int(xs[i]), y, int(xs[i + 1]) - int(xs[i]) + 1, 1, c)

    def triangle(self, x0, y0, x1, y1, x2, y2, c):
        self.poly([(x0, y0), (x1, y1), (x2, y2)], c)


# ---- 5x7 bitmap font (uppercase, digits, punctuation) -------------------
def _g(*rows):
    return rows


FONT = {
    'A': _g(".###.", "#...#", "#...#", "#####", "#...#", "#...#", "#...#"),
    'B': _g("####.", "#...#", "#...#", "####.", "#...#", "#...#", "####."),
    'C': _g(".####", "#....", "#....", "#....", "#....", "#....", ".####"),
    'D': _g("####.", "#...#", "#...#", "#...#", "#...#", "#...#", "####."),
    'E': _g("#####", "#....", "#....", "####.", "#....", "#....", "#####"),
    'F': _g("#####", "#....", "#....", "####.", "#....", "#....", "#...."),
    'G': _g(".####", "#....", "#....", "#.###", "#...#", "#...#", ".###."),
    'H': _g("#...#", "#...#", "#...#", "#####", "#...#", "#...#", "#...#"),
    'I': _g(".###.", "..#..", "..#..", "..#..", "..#..", "..#..", ".###."),
    'J': _g("..###", "...#.", "...#.", "...#.", "...#.", "#..#.", ".##.."),
    'K': _g("#...#", "#..#.", "#.#..", "##...", "#.#..", "#..#.", "#...#"),
    'L': _g("#....", "#....", "#....", "#....", "#....", "#....", "#####"),
    'M': _g("#...#", "##.##", "#.#.#", "#.#.#", "#...#", "#...#", "#...#"),
    'N': _g("#...#", "##..#", "#.#.#", "#..##", "#...#", "#...#", "#...#"),
    'O': _g(".###.", "#...#", "#...#", "#...#", "#...#", "#...#", ".###."),
    'P': _g("####.", "#...#", "#...#", "####.", "#....", "#....", "#...."),
    'Q': _g(".###.", "#...#", "#...#", "#...#", "#.#.#", "#..#.", ".##.#"),
    'R': _g("####.", "#...#", "#...#", "####.", "#.#..", "#..#.", "#...#"),
    'S': _g(".####", "#....", "#....", ".###.", "....#", "....#", "####."),
    'T': _g("#####", "..#..", "..#..", "..#..", "..#..", "..#..", "..#.."),
    'U': _g("#...#", "#...#", "#...#", "#...#", "#...#", "#...#", ".###."),
    'V': _g("#...#", "#...#", "#...#", "#...#", "#...#", ".#.#.", "..#.."),
    'W': _g("#...#", "#...#", "#...#", "#.#.#", "#.#.#", "##.##", "#...#"),
    'X': _g("#...#", "#...#", ".#.#.", "..#..", ".#.#.", "#...#", "#...#"),
    'Y': _g("#...#", "#...#", ".#.#.", "..#..", "..#..", "..#..", "..#.."),
    'Z': _g("#####", "....#", "...#.", "..#..", ".#...", "#....", "#####"),
    '0': _g(".###.", "#...#", "#..##", "#.#.#", "##..#", "#...#", ".###."),
    '1': _g("..#..", ".##..", "..#..", "..#..", "..#..", "..#..", ".###."),
    '2': _g(".###.", "#...#", "....#", "...#.", "..#..", ".#...", "#####"),
    '3': _g(".###.", "#...#", "....#", "..##.", "....#", "#...#", ".###."),
    '4': _g("...#.", "..##.", ".#.#.", "#..#.", "#####", "...#.", "...#."),
    '5': _g("#####", "#....", "####.", "....#", "....#", "#...#", ".###."),
    '6': _g(".###.", "#....", "#....", "####.", "#...#", "#...#", ".###."),
    '7': _g("#####", "....#", "...#.", "..#..", "..#..", "..#..", "..#.."),
    '8': _g(".###.", "#...#", "#...#", ".###.", "#...#", "#...#", ".###."),
    '9': _g(".###.", "#...#", "#...#", ".####", "....#", "....#", ".###."),
    ' ': _g(".....", ".....", ".....", ".....", ".....", ".....", "....."),
    '.': _g(".....", ".....", ".....", ".....", ".....", ".##..", ".##.."),
    ',': _g(".....", ".....", ".....", ".....", ".....", ".##..", ".#..."),
    '!': _g("..#..", "..#..", "..#..", "..#..", "..#..", ".....", "..#.."),
    '?': _g(".###.", "#...#", "....#", "...#.", "..#..", ".....", "..#.."),
    '-': _g(".....", ".....", ".....", "#####", ".....", ".....", "....."),
    ':': _g(".....", ".##..", ".##..", ".....", ".##..", ".##..", "....."),
    ';': _g(".....", ".##..", ".##..", ".....", ".##..", ".#...", "#...."),
    "'": _g("..#..", "..#..", ".....", ".....", ".....", ".....", "....."),
    '"': _g(".#.#.", ".#.#.", ".....", ".....", ".....", ".....", "....."),
    '/': _g("....#", "...#.", "...#.", "..#..", ".#...", ".#...", "#...."),
    '(': _g("...#.", "..#..", ".#...", ".#...", ".#...", "..#..", "...#."),
    ')': _g(".#...", "..#..", "...#.", "...#.", "...#.", "..#..", ".#..."),
    '%': _g("#...#", "#..#.", "...#.", "..#..", ".#...", "#..#.", "#...#"),
    '&': _g(".##..", "#..#.", "#..#.", ".#...", "#.#.#", "#..#.", ".##.#"),
    '+': _g(".....", "..#..", "..#..", "#####", "..#..", "..#..", "....."),
    '=': _g(".....", ".....", "#####", ".....", "#####", ".....", "....."),
    '$': _g("..#..", ".####", "#.#.#", ".###.", "..#.#", "####.", "..#.."),
}


def text_w(s, scale):
    return len(s) * 6 * scale - scale


def draw_text(cv, x, y, s, scale, color, align="l"):
    s = s.upper()
    w = text_w(s, scale)
    if align == "c":
        x -= w // 2
    elif align == "r":
        x -= w
    cx = x
    for ch in s:
        glyph = FONT.get(ch, FONT['?'])
        for r, row in enumerate(glyph):
            for ccol, bit in enumerate(row):
                if bit == '#':
                    cv.fill_rect(cx + ccol * scale, y + r * scale, scale, scale, color)
        cx += 6 * scale
    return w


def wrap(text, max_chars):
    words, lines, cur = text.split(), [], ""
    for wd in words:
        nxt = (cur + " " + wd).strip()
        if len(nxt) <= max_chars:
            cur = nxt
        else:
            if cur:
                lines.append(cur)
            cur = wd
    if cur:
        lines.append(cur)
    return lines


def draw_para(cv, x, y, text, scale, color, max_chars, lh=None):
    lh = lh or (9 * scale)
    for i, ln in enumerate(wrap(text, max_chars)):
        draw_text(cv, x, y + i * lh, ln, scale, color)
    return y + len(wrap(text, max_chars)) * lh


# ---- PNG encoder --------------------------------------------------------
def write_png(path, cv):
    raw = bytearray()
    stride = cv.w * 3
    for y in range(cv.h):
        raw.append(0)  # filter: none
        raw += cv.px[y * stride:(y + 1) * stride]
    comp = zlib.compress(bytes(raw), 9)

    def chunk(typ, data):
        c = struct.pack(">I", len(data)) + typ + data
        return c + struct.pack(">I", zlib.crc32(typ + data) & 0xFFFFFFFF)

    ihdr = struct.pack(">IIBBBBB", cv.w, cv.h, 8, 2, 0, 0, 0)
    png = b"\x89PNG\r\n\x1a\n"
    png += chunk(b"IHDR", ihdr)
    png += chunk(b"IDAT", comp)
    png += chunk(b"IEND", b"")
    with open(path, "wb") as f:
        f.write(png)
    return len(png)


# ---- illustrations (simple drawn shapes, no photos) ---------------------
def starburst(cv, cx, cy, r1, r2, c, n=12):
    import math
    pts = []
    for i in range(2 * n):
        r = r1 if i % 2 == 0 else r2
        a = math.pi * i / n
        pts.append((cx + int(r * math.cos(a)), cy + int(r * math.sin(a))))
    cv.poly(pts, c)


def draw_ballot_box(cv, x, y, w, h):
    # ballot box + paper with a tick
    cv.fill_rect(x, y + h // 3, w, 2 * h // 3, BLUE)
    cv.rect(x, y + h // 3, w, 2 * h // 3, INK, 3)
    cv.fill_rect(x + w // 4, y + h // 3 - 4, w // 2, 8, INK)
    cv.fill_rect(x + w // 8, y, w * 3 // 4, h // 3, WHITE)
    cv.rect(x + w // 8, y, w * 3 // 4, h // 3, INK, 2)
    cv.line(x + w // 4, y + h // 6, x + w // 2, y + h // 4, RED, 5)
    cv.line(x + w // 2, y + h // 4, x + w * 3 // 4, y + 4, RED, 5)


def draw_taiwan_island(cv, x, y, s):
    # schematic Taiwan: long narrow island, tilted
    pts = [(x + 8 * s, y), (x + 12 * s, y + 6 * s), (x + 11 * s, y + 16 * s),
           (x + 7 * s, y + 24 * s), (x + 4 * s, y + 16 * s), (x + 3 * s, y + 6 * s)]
    cv.poly(pts, GREEN)
    cv.disc(x + 8 * s, y + 5 * s, 2 * s, RED)   # Taipei dot
    draw_text(cv, x + 13 * s, y + 3 * s, "TAIPEI", 1, INK)


def draw_ship_sinking(cv, x, y, w, h):
    # capsized corvette + sea drones + waves
    cv.poly([(x, y + h // 2), (x + w // 3, y + h // 4), (x + w * 2 // 3, y + h // 3),
             (x + w, y + h // 2), (x + w * 3 // 4, y + h * 3 // 4), (x + w // 4, y + h * 3 // 4)],
            (90, 90, 96))
    cv.fill_rect(x + w // 2, y + h // 6, 6, h // 4, INK)          # mast, tilted
    cv.fill_rect(x + w // 2 - 14, y + h // 6 - 8, 34, 8, INK)
    starburst(cv, x + w // 4, y + h // 3, 26, 12, GOLD)           # blast
    starburst(cv, x + w * 3 // 4, y + h // 4, 20, 9, GOLD)
    for i, dx in enumerate((10, w // 2, w - 30)):
        cv.disc(x + dx, y + 8 + (i % 2) * 14, 5, INK)             # drones
        cv.fill_rect(x + dx - 12, y + 4 + (i % 2) * 14, 24, 2, INK)
    for k in range(3):
        yy = y + h - 14 - k * 10
        cv.hline(x + 6, yy, w - 12, SEA, 4)


def draw_school_blast(cv, x, y, w, h):
    # school building with flag + explosion
    cv.fill_rect(x, y + h // 2, w, h // 2, SAND)
    cv.rect(x, y + h // 2, w, h // 2, INK, 3)
    cv.triangle(x - 6, y + h // 2, x + w // 2, y + h // 5, x + w + 6, y + h // 2, RED)
    cv.fill_rect(x + w // 2 - 3, y + 2, 4, h // 5, INK)
    cv.poly([(x + w // 2 + 1, y + 4), (x + w // 2 + 26, y + 10), (x + w // 2 + 1, y + 16)], RED)
    for i in range(3):
        cv.fill_rect(x + 12 + i * (w // 3), y + h * 2 // 3, w // 6, h // 4, SKY)
        cv.rect(x + 12 + i * (w // 3), y + h * 2 // 3, w // 6, h // 4, INK, 2)
    starburst(cv, x + w - 8, y + h // 4, 34, 15, GOLD)
    starburst(cv, x + w - 8, y + h // 4, 20, 9, RED)


def draw_australia(cv, x, y, s):
    pts = [(x + 2 * s, y + 6 * s), (x + 8 * s, y + 2 * s), (x + 20 * s, y + 3 * s),
           (x + 26 * s, y + 7 * s), (x + 24 * s, y + 13 * s), (x + 16 * s, y + 15 * s),
           (x + 12 * s, y + 11 * s), (x + 6 * s, y + 12 * s)]
    cv.poly(pts, GOLD)
    cv.disc(x + 21 * s, y + 11 * s, 2 * s, RED)   # Melbourne / Victoria


def draw_scales(cv, x, y, s):
    # scales of justice
    cv.vline(x + 8 * s, y, 16 * s, INK, 3)
    cv.hline(x, y + 2 * s, 16 * s, INK, 3)
    cv.line(x, y + 2 * s, x - 2 * s, y + 8 * s, INK, 2)
    cv.line(x, y + 2 * s, x + 2 * s, y + 8 * s, INK, 2)
    cv.line(x + 16 * s, y + 2 * s, x + 14 * s, y + 8 * s, INK, 2)
    cv.line(x + 16 * s, y + 2 * s, x + 18 * s, y + 8 * s, INK, 2)
    cv.poly([(x - 5 * s, y + 8 * s), (x + 5 * s, y + 8 * s), (x, y + 11 * s)], GOLD)
    cv.poly([(x + 11 * s, y + 8 * s), (x + 21 * s, y + 8 * s), (x + 16 * s, y + 11 * s)], GOLD)
    cv.fill_rect(x + 6 * s, y + 16 * s, 4 * s, 2 * s, INK)


def draw_hall(cv, x, y, w, h):
    # wedding hall, roof cracked by a strike
    cv.fill_rect(x, y + h // 2, w, h // 2, LIGHT)
    cv.rect(x, y + h // 2, w, h // 2, INK, 3)
    cv.triangle(x - 4, y + h // 2, x + w // 2, y + h // 6, x + w + 4, y + h // 2, TEAL)
    cv.line(x + w // 2, y + h // 6, x + w // 2 + 14, y + h // 2, INK, 4)
    cv.fill_rect(x + w // 2 - 8, y + h * 2 // 3, 16, h // 3, INK)
    starburst(cv, x + w // 2, y + h // 6, 18, 9, GOLD)
    cv.disc(x + 14, y + h - 12, 4, RED)          # candle flame dot
    cv.fill_rect(x + 11, y + h - 8, 6, 8, WHITE)


# ---- front page ---------------------------------------------------------
def story_head(cv, x, y, w, kicker, color):
    draw_text(cv, x, y, kicker, 2, color)
    cv.hline(x, y + 20, w, color, 3)


def build():
    cv = Canvas(W, H, PAPER)
    M = 28                      # margin
    CW = W - 2 * M              # content width

    # masthead
    cv.hline(M, 18, CW, INK, 4)
    draw_text(cv, W // 2, 30, "THE WORLD IN ONE DAY", 5, INK, align="c")
    draw_text(cv, W // 2, 78, "THE WORLD'S NEWS IN ONE PICTURE", 2, GREY, align="c")
    cv.hline(M, 108, CW, INK, 2)
    draw_text(cv, W // 2, 122, "SATURDAY, 28 NOVEMBER 2026", 4, RED, align="c")
    cv.hline(M, 162, CW, INK, 4)

    # ---- lead story: TAIWAN -------------------------------------------
    y = 182
    story_head(cv, M, y, CW, "LEAD STORY  -  TAIPEI, TAIWAN", RED)
    draw_text(cv, M, y + 30, "TAIWAN VOTES: KMT HOLDS", 3, INK)
    draw_text(cv, M, y + 62, "TAIPEI AS NUCLEAR VOTE PASSES", 3, INK)
    draw_para(cv, M, y + 100,
              "TAIWAN VOTED ON SATURDAY IN LOCAL ELECTIONS HELD UNDER "
              "CHINESE MILITARY PRESSURE. THE OPPOSITION KUOMINTANG KEPT "
              "TAIPEI AND NEW TAIPEI.",
              2, INK, 50)
    draw_para(cv, M, y + 172,
              "VOTERS ALSO BACKED A RETURN TO NUCLEAR POWER: 7.4 MILLION "
              "YES TO 4.6 MILLION NO, ENDING THE NUCLEAR-FREE POLICY.",
              2, BLUE, 50)
    # illustration panel, right side
    px, py, pw, ph = 640, y + 24, 328, 196
    cv.fill_rect(px, py, pw, ph, SKY)
    cv.rect(px, py, pw, ph, INK, 3)
    draw_ballot_box(cv, px + 24, py + 40, 110, 110)
    draw_taiwan_island(cv, px + 190, py + 30, 5)
    draw_text(cv, px + 24, py + 168, "BALLOT BOX, TAIPEI", 1, INK)

    # ---- row 2: two stories -------------------------------------------
    y = 448
    half = (CW - 24) // 2
    # Ukraine / Libya
    story_head(cv, M, y, half, "WAR AT SEA  -  BENGHAZI, LIBYA", BLUE)
    draw_text(cv, M, y + 30, "KYIV: LIBYA STRIKE WAS", 2, INK)
    draw_text(cv, M, y + 52, "NOT CLEARED WITH ALLIES", 2, INK)
    draw_para(cv, M, y + 84,
              "ZELENSKYY SAID UKRAINE SANK THE RUSSIAN WARSHIP MERKURY IN "
              "BENGHAZI WITHOUT TELLING EUROPEAN ALLIES. A RUSSIAN ARMS "
              "CONVOY TURNED BACK.",
              2, INK, 36)
    draw_ship_sinking(cv, M, y + 170, half, 70)
    # Afghanistan
    ax = M + half + 24
    story_head(cv, ax, y, half, "DISASTER  -  KUNAR, AFGHANISTAN", RED)
    draw_text(cv, ax, y + 30, "BLAST BESIDE SCHOOL", 2, INK)
    draw_text(cv, ax, y + 52, "KILLS 7 PUPILS, HURTS 100", 2, INK)
    draw_para(cv, ax, y + 84,
              "A BLAST AT A DEPOT OF MINING EXPLOSIVES BESIDE A MIDDLE "
              "SCHOOL IN ASADABAD KILLED AT LEAST SEVEN PUPILS AND WOUNDED "
              "ABOUT 100.",
              2, INK, 36)
    draw_school_blast(cv, ax, y + 170, half, 70)

    # ---- row 3: three stories -----------------------------------------
    y = 726
    third = (CW - 48) // 3
    cols = [M, M + third + 24, M + 2 * (third + 24)]
    # Australia
    story_head(cv, cols[0], y, third, "AUSTRALIA", TEAL)
    draw_text(cv, cols[0], y + 30, "LABOR LOSES", 2, INK)
    draw_text(cv, cols[0], y + 52, "VICTORIA", 2, INK)
    draw_para(cv, cols[0], y + 82,
              "JESS WILSON IS SET TO BECOME PREMIER AFTER THE LANDSLIDE WIN.",
              2, INK, 24)
    draw_australia(cv, cols[0] + 60, y + 172, 4)
    # Kenya
    story_head(cv, cols[1], y, third, "KENYA", GOLD)
    draw_text(cv, cols[1], y + 30, "CULT LEADER", 2, INK)
    draw_text(cv, cols[1], y + 52, "GUILTY OF 123", 2, INK)
    draw_text(cv, cols[1], y + 74, "DEATHS", 2, INK)
    draw_para(cv, cols[1], y + 104,
              "PAUL MACKENZIE WAS CONVICTED OVER 123 FOLLOWERS WHO FASTED "
              "TO DEATH.",
              2, INK, 24)
    draw_scales(cv, cols[1] + 110, y + 160, 4)
    # Myanmar
    story_head(cv, cols[2], y, third, "MYANMAR", RED)
    draw_text(cv, cols[2], y + 30, "STRIKE ON", 2, INK)
    draw_text(cv, cols[2], y + 52, "WEDDING HALL", 2, INK)
    draw_text(cv, cols[2], y + 74, "KILLS ABOUT 20", 2, INK)
    draw_para(cv, cols[2], y + 104,
              "AN AIRSTRIKE HIT A WEDDING VENUE ON SATURDAY. ABOUT 20 "
              "PEOPLE DIED, INCLUDING CHILDREN.",
              2, INK, 24)
    draw_hall(cv, cols[2] + 30, y + 188, 200, 48)

    # ---- footer strip: also today --------------------------------------
    y = 972
    cv.hline(M, y, CW, INK, 3)
    draw_text(cv, M, y + 10, "ALSO TODAY:", 2, RED)
    draw_text(cv, M + 150, y + 10,
              "GERMANY PASSES RECORD 556 BN EURO BUDGET  -  TRIBUNAL REJECTS "
              "ARGENTINA BID TO HALT FALKLANDS OIL DRILLING  -  SPAIN VOTES SUNDAY",
              1, INK)
    draw_text(cv, W // 2, y + 30, "SATURDAY, 28 NOVEMBER 2026  -  SIX STORIES, FIVE CONTINENTS",
              1, GREY, align="c")
    return cv


def main():
    cv = build()
    n = write_png("entry.png", cv)
    print("wrote entry.png", n, "bytes,", cv.w, "x", cv.h)


if __name__ == "__main__":
    main()
