#!/usr/bin/env python3
"""news-image-20261206: draw one front page summing up world news of
Sunday 6 December 2026. Pure standard library, no network, deterministic:
two runs produce identical bytes. Writes entry.png to MAKEFUN_OUTPUT_DIR
when set, otherwise to the current directory.
"""
import os
import struct
import zlib

W, H = 1024, 1024

# ---------------------------------------------------------------- palette
PAPER = (247, 243, 232)
INK = (24, 24, 22)
RED = (176, 42, 32)
NAVY = (31, 58, 95)
GREY = (110, 108, 100)
LIGHT = (232, 226, 210)
RULE = (180, 172, 152)
WHITE = (255, 255, 255)
SKY = (168, 205, 225)
SEA = (52, 96, 140)
SAND = (214, 186, 130)
GREEN = (46, 110, 62)
DARK = (30, 30, 34)

# ------------------------------------------------------- 5x7 bitmap font
# Each glyph is 7 rows of 5 cells; '#' = on, '.' = off.
FONT = {
    'A': ("01110", "10001", "10001", "11111", "10001", "10001", "10001"),
    'B': ("11110", "10001", "10001", "11110", "10001", "10001", "11110"),
    'C': ("01110", "10001", "10000", "10000", "10000", "10001", "01110"),
    'D': ("11110", "10001", "10001", "10001", "10001", "10001", "11110"),
    'E': ("11111", "10000", "10000", "11110", "10000", "10000", "11111"),
    'F': ("11111", "10000", "10000", "11110", "10000", "10000", "10000"),
    'G': ("01110", "10001", "10000", "10111", "10001", "10001", "01111"),
    'H': ("10001", "10001", "10001", "11111", "10001", "10001", "10001"),
    'I': ("01110", "00100", "00100", "00100", "00100", "00100", "01110"),
    'J': ("00111", "00010", "00010", "00010", "00010", "10010", "01100"),
    'K': ("10001", "10010", "10100", "11000", "10100", "10010", "10001"),
    'L': ("10000", "10000", "10000", "10000", "10000", "10000", "11111"),
    'M': ("10001", "11011", "10101", "10101", "10001", "10001", "10001"),
    'N': ("10001", "11001", "10101", "10011", "10001", "10001", "10001"),
    'O': ("01110", "10001", "10001", "10001", "10001", "10001", "01110"),
    'P': ("11110", "10001", "10001", "11110", "10000", "10000", "10000"),
    'Q': ("01110", "10001", "10001", "10001", "10101", "10010", "01101"),
    'R': ("11110", "10001", "10001", "11110", "10100", "10010", "10001"),
    'S': ("01111", "10000", "10000", "01110", "00001", "00001", "11110"),
    'T': ("11111", "00100", "00100", "00100", "00100", "00100", "00100"),
    'U': ("10001", "10001", "10001", "10001", "10001", "10001", "01110"),
    'V': ("10001", "10001", "10001", "10001", "10001", "01010", "00100"),
    'W': ("10001", "10001", "10001", "10101", "10101", "11011", "10001"),
    'X': ("10001", "10001", "01010", "00100", "01010", "10001", "10001"),
    'Y': ("10001", "10001", "01010", "00100", "00100", "00100", "00100"),
    'Z': ("11111", "00001", "00010", "00100", "01000", "10000", "11111"),
    '0': ("01110", "10001", "10011", "10101", "11001", "10001", "01110"),
    '1': ("00100", "01100", "00100", "00100", "00100", "00100", "01110"),
    '2': ("01110", "10001", "00001", "00110", "01000", "10000", "11111"),
    '3': ("11111", "00010", "00100", "00010", "00001", "10001", "01110"),
    '4': ("00010", "00110", "01010", "10010", "11111", "00010", "00010"),
    '5': ("11111", "10000", "11110", "00001", "00001", "10001", "01110"),
    '6': ("00110", "01000", "10000", "11110", "10001", "10001", "01110"),
    '7': ("11111", "00001", "00010", "00100", "01000", "01000", "01000"),
    '8': ("01110", "10001", "10001", "01110", "10001", "10001", "01110"),
    '9': ("01110", "10001", "10001", "01111", "00001", "00010", "01100"),
    ' ': ("00000", "00000", "00000", "00000", "00000", "00000", "00000"),
    '.': ("00000", "00000", "00000", "00000", "00000", "01100", "01100"),
    ',': ("00000", "00000", "00000", "00000", "01100", "00100", "01000"),
    '-': ("00000", "00000", "00000", "01110", "00000", "00000", "00000"),
    ':': ("00000", "01100", "01100", "00000", "01100", "01100", "00000"),
    ';': ("00000", "01100", "01100", "00000", "01100", "00100", "01000"),
    "'": ("00100", "00100", "01000", "00000", "00000", "00000", "00000"),
    '/': ("00001", "00010", "00010", "00100", "01000", "01000", "10000"),
    '(': ("00010", "00100", "01000", "01000", "01000", "00100", "00010"),
    ')': ("01000", "00100", "00010", "00010", "00010", "00100", "01000"),
    '%': ("11001", "11010", "00010", "00100", "01000", "01011", "10011"),
    '&': ("01100", "10010", "10100", "01000", "10101", "10010", "01101"),
    '!': ("00100", "00100", "00100", "00100", "00100", "00000", "00100"),
    '?': ("01110", "10001", "00001", "00110", "00100", "00000", "00100"),
    '+': ("00000", "00100", "00100", "11111", "00100", "00100", "00000"),
    '=': ("00000", "00000", "11111", "00000", "11111", "00000", "00000"),
    '$': ("00100", "01111", "10100", "01110", "00101", "11110", "00100"),
    '#': ("01010", "01010", "11111", "01010", "11111", "01010", "01010"),
    '*': ("00000", "10101", "01110", "11111", "01110", "10101", "00000"),
    '"': ("01010", "01010", "00000", "00000", "00000", "00000", "00000"),
    '_': ("00000", "00000", "00000", "00000", "00000", "00000", "11111"),
    '[': ("01110", "01000", "01000", "01000", "01000", "01000", "01110"),
    ']': ("01110", "00010", "00010", "00010", "00010", "00010", "01110"),
    '<': ("00001", "00010", "00100", "01000", "00100", "00010", "00001"),
    '>': ("10000", "01000", "00100", "00010", "00100", "01000", "10000"),
    '@': ("01110", "10001", "10111", "10101", "10110", "10000", "01110"),
}


def text_width(s, scale):
    return len(s) * 6 * scale - scale


# ------------------------------------------------------------------- canvas
class Canvas:
    def __init__(self, w, h, bg):
        self.w = w
        self.h = h
        self.px = bytearray(bg * (w * h))

    def set(self, x, y, c):
        if 0 <= x < self.w and 0 <= y < self.h:
            i = (y * self.w + x) * 3
            self.px[i], self.px[i + 1], self.px[i + 2] = c

    def rect(self, x, y, w, h, c):
        x0, y0 = max(0, x), max(0, y)
        x1, y1 = min(self.w, x + w), min(self.h, y + h)
        for yy in range(y0, y1):
            base = (yy * self.w + x0) * 3
            for xx in range(x0, x1):
                i = base + (xx - x0) * 3
                self.px[i], self.px[i + 1], self.px[i + 2] = c

    def hline(self, x, y, w, c, t=1):
        self.rect(x, y, w, t, c)

    def vline(self, x, y, h, c, t=1):
        self.rect(x, y, t, h, c)

    def line(self, x0, y0, x1, y1, c, t=1):
        dx, dy = abs(x1 - x0), abs(y1 - y0)
        sx = 1 if x0 < x1 else -1
        sy = 1 if y0 < y1 else -1
        err = dx - dy
        while True:
            self.rect(x0 - t // 2, y0 - t // 2, t, t, c)
            if x0 == x1 and y0 == y1:
                break
            e2 = 2 * err
            if e2 > -dy:
                err -= dy
                x0 += sx
            if e2 < dx:
                err += dx
                y0 += sy

    def circle(self, cx, cy, r, c, fill=True):
        for yy in range(cy - r, cy + r + 1):
            dx = int((r * r - (yy - cy) ** 2) ** 0.5) if abs(yy - cy) <= r else 0
            if fill:
                self.rect(cx - dx, yy, 2 * dx + 1, 1, c)
            else:
                self.set(cx - dx, yy, c)
                self.set(cx + dx, yy, c)

    def poly(self, pts, c):
        # scanline fill of a simple polygon
        if len(pts) < 3:
            return
        ys = [p[1] for p in pts]
        for y in range(max(0, min(ys)), min(self.h, max(ys)) + 1):
            xs = []
            n = len(pts)
            for i in range(n):
                x0, y0 = pts[i]
                x1, y1 = pts[(i + 1) % n]
                if (y0 <= y < y1) or (y1 <= y < y0):
                    xs.append(x0 + (y - y0) * (x1 - x0) / (y1 - y0))
            xs.sort()
            for j in range(0, len(xs) - 1, 2):
                self.rect(int(xs[j]), y, max(1, int(xs[j + 1]) - int(xs[j])), 1, c)

    def text(self, x, y, s, scale, c):
        for ch in s:
            g = FONT.get(ch, FONT[' '])
            for r in range(7):
                row = g[r]
                for col in range(5):
                    if row[col] == '1':
                        self.rect(x + col * scale, y + r * scale, scale, scale, c)
            x += 6 * scale

    def text_center(self, x, y, w, s, scale, c):
        tw = text_width(s, scale)
        self.text(x + max(0, (w - tw) // 2), y, s, scale, c)


def wrap(text, max_chars):
    """Greedy word wrap to lines of at most max_chars characters."""
    lines, cur = [], ""
    for word in text.split(" "):
        if cur and len(cur) + 1 + len(word) > max_chars:
            lines.append(cur)
            cur = word
        else:
            cur = (cur + " " + word) if cur else word
    if cur:
        lines.append(cur)
    return lines


# ------------------------------------------------------------------ PNG out
def write_png(cv, path):
    raw = bytearray()
    for y in range(cv.h):
        raw.append(0)
        raw += cv.px[y * cv.w * 3:(y + 1) * cv.w * 3]
    comp = zlib.compress(bytes(raw), 9)

    def chunk(typ, data):
        out = struct.pack(">I", len(data)) + typ + data
        return out + struct.pack(">I", zlib.crc32(typ + data) & 0xFFFFFFFF)

    png = b"\x89PNG\r\n\x1a\n"
    png += chunk(b"IHDR", struct.pack(">IIBBBBB", cv.w, cv.h, 8, 2, 0, 0, 0))
    png += chunk(b"IDAT", comp)
    png += chunk(b"IEND", b"")
    with open(path, "wb") as f:
        f.write(png)
    return len(png)


# ------------------------------------------------------------------- scenes
def scene_frame(cv, x, y, w, h, title, accent):
    cv.hline(x, y, w, INK, 2)
    cv.hline(x, y + h - 2, w, INK, 2)
    cv.vline(x, y, h, INK, 2)
    cv.vline(x + w - 2, y, h, INK, 2)
    cv.rect(x, y + h - 22, w, 22, INK)
    cv.text(x + 8, y + h - 17, title, 1, WHITE)
    cv.rect(x + w - 6, y + 4, 3, 3, accent)


def scene_hormuz(cv, x, y, w, h):
    # sky, sun, sea, jet, rescue boat
    for i in range(h - 22):
        t = i / max(1, h - 23)
        r = int(214 - 40 * t)
        g = int(228 - 30 * t)
        b = int(238 - 10 * t)
        cv.hline(x, y + i, w, (r, g, b))
    cv.circle(x + w - 52, y + 26, 15, (240, 196, 90))
    cv.circle(x + w - 52, y + 26, 11, (248, 214, 130))
    cv.rect(x, y + h - 62, w, 40, SEA)
    cv.rect(x, y + h - 62, w, 2, (200, 220, 232))
    for i in range(0, w, 34):
        cv.hline(x + i, y + h - 52 + (i // 34 % 2) * 6, 18, (140, 180, 210))
    # jet: fuselage + wings + tail
    jx, jy = x + 40, y + 58
    cv.poly([(jx, jy), (jx + 118, jy + 7), (jx + 128, jy + 11),
             (jx + 118, jy + 15), (jx, jy + 16)], (58, 62, 70))
    cv.poly([(jx + 52, jy + 2), (jx + 78, jy - 16), (jx + 92, jy - 14),
             (jx + 76, jy + 4)], (58, 62, 70))
    cv.poly([(jx + 58, jy + 16), (jx + 82, jy + 34), (jx + 94, jy + 32),
             (jx + 78, jy + 16)], (58, 62, 70))
    cv.poly([(jx + 6, jy + 2), (jx + 16, jy - 12), (jx + 24, jy - 10),
             (jx + 20, jy + 4)], (58, 62, 70))
    cv.circle(jx + 116, jy + 8, 3, (250, 200, 60))
    # exhaust trail
    cv.line(jx - 2, jy + 8, jx - 34, jy + 4, (250, 250, 250), 2)
    # drone rescue boat
    bx, by = x + w - 120, y + h - 52
    cv.poly([(bx, by), (bx + 64, by), (bx + 56, by + 10), (bx + 8, by + 10)],
            (240, 240, 238))
    cv.rect(bx + 26, by - 8, 12, 8, (200, 60, 40))
    cv.circle(bx + 32, by - 12, 3, (200, 60, 40))
    cv.line(bx + 6, by + 12, bx - 8, by + 16, (255, 255, 255), 2)
    cv.line(bx + 58, by + 12, bx + 72, by + 16, (255, 255, 255), 2)


def scene_tunnel(cv, x, y, w, h):
    # night, tunnel mouth, flames, smoke, road, bus
    cv.rect(x, y, w, h - 22, (28, 26, 32))
    cv.circle(x + 46, y + 30, 12, (220, 220, 200))
    # tunnel arch
    tx, tw = x + 60, w - 120
    cv.poly([(tx, y + h - 22), (tx, y + 46), (tx + 22, y + 24),
             (tx + tw - 22, y + 24), (tx + tw, y + 46),
             (tx + tw, y + h - 22)], (74, 70, 66))
    cv.poly([(tx + 12, y + h - 22), (tx + 12, y + 52), (tx + 30, y + 36),
             (tx + tw - 30, y + 36), (tx + tw - 12, y + 52),
             (tx + tw - 12, y + h - 22)], (16, 14, 18))
    # flames
    fx = tx + tw // 2
    fy = y + h - 30
    for (dx, hh, col) in [(-34, 52, (230, 90, 20)), (-16, 74, (245, 140, 30)),
                          (2, 62, (230, 90, 20)), (18, 82, (250, 180, 40)),
                          (34, 48, (230, 90, 20))]:
        cv.poly([(fx + dx - 12, fy), (fx + dx, fy - hh), (fx + dx + 12, fy)],
                col)
    cv.circle(fx - 8, fy - 30, 14, (250, 200, 70))
    cv.circle(fx + 16, fy - 22, 10, (250, 200, 70))
    # smoke
    for (sx, sy, sr) in [(fx - 44, y + 34, 16), (fx - 18, y + 22, 20),
                         (fx + 14, y + 30, 18), (fx + 42, y + 40, 14)]:
        cv.circle(sx, sy, sr, (96, 94, 92))
    # road + bus silhouette
    cv.rect(x, y + h - 30, w, 8, (52, 50, 48))
    cv.hline(x + 10, y + h - 26, w - 20, (220, 190, 60), 2)
    cv.rect(tx + 18, y + h - 56, 52, 24, (180, 40, 30))
    cv.rect(tx + 24, y + h - 52, 40, 10, (200, 220, 240))
    cv.circle(tx + 28, y + h - 30, 5, (20, 20, 20))
    cv.circle(tx + 60, y + h - 30, 5, (20, 20, 20))


def scene_mine(cv, x, y, w, h):
    # desert, mountains, open pit, truck, blast
    for i in range(h - 22):
        t = i / max(1, h - 23)
        cv.hline(x, y + i, w, (int(238 - 20 * t), int(214 - 30 * t),
                               int(170 - 20 * t)))
    cv.circle(x + w - 48, y + 24, 14, (244, 206, 110))
    cv.poly([(x, y + 78), (x + 60, y + 30), (x + 120, y + 78)], (150, 110, 74))
    cv.poly([(x + 90, y + 78), (x + 160, y + 22), (x + 230, y + 78)],
            (132, 96, 64))
    cv.poly([(x + 200, y + 78), (x + 260, y + 40), (x + w, y + 78)],
            (150, 110, 74))
    # open pit terraces
    px, py = x + w // 2 - 78, y + 82
    for i, wd in enumerate((156, 128, 100, 72)):
        cv.rect(px + (156 - wd) // 2, py + i * 12, wd, 11, (120 + i * 14,
                84 + i * 10, 52 + i * 6))
    # haul truck
    tx, ty = x + 26, y + h - 52
    cv.rect(tx, ty, 46, 20, (210, 160, 40))
    cv.rect(tx + 34, ty - 12, 16, 12, (200, 60, 40))
    cv.circle(tx + 12, ty + 22, 6, (30, 30, 30))
    cv.circle(tx + 36, ty + 22, 6, (30, 30, 30))
    # blast burst
    import math
    bx, by = x + w - 66, y + h - 66
    for ang in range(0, 360, 30):
        r1 = 26 if ang % 60 == 0 else 15
        x1 = bx + int(r1 * math.cos(math.radians(ang)))
        y1 = by + int(r1 * math.sin(math.radians(ang)))
        cv.line(bx, by, x1, y1, (240, 120, 30), 3)
    cv.circle(bx, by, 10, (250, 190, 60))
    cv.circle(bx, by, 5, (255, 240, 180))


def scene_gaza(cv, x, y, w, h):
    # grey sky, rain, tents, puddle
    cv.rect(x, y, w, h - 22, (150, 158, 168))
    cv.rect(x, y, w, 34, (120, 130, 142))
    for i in range(0, w, 26):
        cv.line(x + i, y + 8, x + i - 8, y + 40, (90, 100, 112), 1)
    cv.rect(x, y + h - 56, w, 34, (120, 100, 74))
    cv.rect(x, y + h - 56, w, 3, (90, 76, 56))
    # puddle
    cv.poly([(x + 18, y + h - 34), (x + 70, y + h - 38), (x + 120, y + h - 34),
             (x + 110, y + h - 26), (x + 30, y + h - 26)], (96, 130, 168))
    # tents
    for (tx, tw, th, col) in [(6, 52, 30, (226, 220, 204)),
                              (50, 48, 24, (200, 190, 168)),
                              (94, 52, 28, (214, 206, 188))]:
        cv.poly([(x + tx, y + h - 56), (x + tx + tw // 2, y + h - 56 - th),
                 (x + tx + tw, y + h - 56)], col)
        cv.line(x + tx + tw // 2, y + h - 56 - th, x + tx + tw // 2,
                y + h - 56, (120, 112, 96), 1)
    # rain streaks
    for i in range(6, w, 22):
        cv.line(x + i, y + 46, x + i - 5, y + 66, (220, 228, 236), 1)
        cv.line(x + i + 10, y + 70, x + i + 5, y + 90, (220, 228, 236), 1)


def scene_space(cv, x, y, w, h):
    # black space, stars, earth arc, satellite, beam
    cv.rect(x, y, w, h - 22, (8, 10, 24))
    for (sx, sy, r) in [(14, 16, 2), (44, 40, 1), (70, 12, 2), (100, 30, 1),
                        (130, 18, 2), (24, 62, 1), (90, 58, 1), (120, 48, 2),
                        (52, 70, 1), (140, 66, 1)]:
        cv.circle(x + sx, y + sy, r, WHITE)
    # earth arc along the bottom, clipped to the scene (flat top edge)
    import math
    cx, cy, r = x + w // 2, y + h + 40, 92
    arc = []
    for deg in range(205, 336, 5):
        a = math.radians(deg)
        arc.append((cx + int(r * math.cos(a)), cy + int(r * math.sin(a))))
    top = y + h - 22
    arc.append((cx + int(r * math.cos(math.radians(335))), top))
    arc.append((cx + int(r * math.cos(math.radians(205))), top))
    cv.poly(arc, (52, 110, 180))
    cv.poly([(x + 30, y + h - 40), (x + 70, y + h - 46), (x + 96, y + h - 30),
             (x + 60, y + h - 24)], (70, 140, 90))
    # satellite
    sx, sy = x + w // 2 - 20, y + 34
    cv.rect(sx - 26, sy + 2, 20, 8, (40, 90, 160))
    cv.rect(sx + 26, sy + 2, 20, 8, (40, 90, 160))
    cv.rect(sx, sy - 4, 40, 20, (190, 195, 205))
    cv.rect(sx + 8, sy + 2, 10, 8, (220, 80, 40))
    cv.circle(sx + 46, sy + 6, 4, (230, 230, 230))
    # beam down to earth
    cv.line(sx + 20, sy + 16, x + w // 2 + 10, y + h - 40, (255, 120, 60), 2)
    cv.line(sx + 24, sy + 16, x + w // 2 + 16, y + h - 40, (255, 200, 100), 1)
    cv.circle(x + w // 2 + 12, y + h - 40, 5, (255, 200, 100))


def scene_golf(cv, x, y, w, h):
    # sky, green, flag, ball, golfer
    cv.rect(x, y, w, h - 22, (178, 214, 232))
    cv.circle(x + w - 30, y + 22, 12, (248, 220, 130))
    cv.rect(x, y + 62, w, h - 84, GREEN)
    cv.rect(x, y + 62, w, 4, (70, 140, 84))
    # fairway stripes
    for i in range(0, w, 36):
        cv.rect(x + i, y + 66, 18, h - 88, (52, 118, 68))
    # hole + flag
    hx = x + w - 46
    cv.vline(hx, y + 74, 52, WHITE, 2)
    cv.poly([(hx + 2, y + 74), (hx + 26, y + 82), (hx + 2, y + 90)], RED)
    cv.circle(hx - 8, y + 126, 5, (20, 20, 20))
    cv.circle(hx - 8, y + 126, 7, (200, 200, 200))
    # golfer silhouette
    gx, gy = x + 34, y + 96
    cv.circle(gx + 6, gy - 14, 6, (40, 40, 44))
    cv.line(gx + 6, gy - 8, gx + 2, gy + 12, (40, 40, 44), 4)
    cv.line(gx + 2, gy + 12, gx - 6, gy + 34, (40, 40, 44), 3)
    cv.line(gx + 2, gy + 12, gx + 12, gy + 34, (40, 40, 44), 3)
    cv.line(gx + 6, gy - 6, gx + 22, gy - 18, (40, 40, 44), 3)
    cv.line(gx + 22, gy - 18, gx + 34, gy - 30, (40, 40, 44), 2)
    # ball mid-flight
    cv.circle(x + 96, y + 52, 4, WHITE)
    cv.circle(x + 96, y + 52, 5, (180, 180, 180))


# ---------------------------------------------------------------- world map
EURASIA = [(-10, 36), (-9, 43), (-2, 44), (-4, 48), (0, 50), (5, 53),
           (8, 57), (10, 59), (5, 60), (5, 62), (10, 64), (18, 69),
           (25, 71), (30, 70), (40, 68), (50, 68), (60, 69), (68, 73),
           (80, 73), (100, 77), (110, 74), (130, 72), (150, 70), (170, 67),
           (178, 65), (170, 60), (162, 60), (158, 52), (150, 59), (142, 55),
           (140, 50), (135, 45), (130, 42), (127, 40), (122, 38), (120, 34),
           (115, 32), (110, 30), (108, 25), (105, 20), (103, 15), (100, 10),
           (98, 8), (95, 15), (92, 21), (90, 22), (86, 20), (82, 17),
           (80, 13), (77, 8), (73, 15), (70, 20), (66, 25), (62, 25),
           (58, 25), (56, 27), (54, 26), (52, 28), (50, 29), (48, 30),
           (44, 29), (40, 30), (36, 36), (33, 36), (30, 36), (27, 37),
           (23, 36), (22, 38), (19, 40), (15, 40), (12, 42), (10, 44),
           (8, 44), (3, 43), (0, 40), (-2, 37), (-6, 36), (-10, 36)]
N_AMERICA = [(-168, 66), (-140, 70), (-125, 72), (-110, 73), (-95, 80),
             (-85, 80), (-80, 73), (-75, 72), (-65, 62), (-55, 52),
             (-60, 46), (-70, 42), (-75, 35), (-80, 26), (-85, 20),
             (-90, 15), (-95, 16), (-100, 18), (-105, 22), (-110, 25),
             (-115, 30), (-120, 34), (-125, 40), (-125, 48), (-130, 55),
             (-140, 60), (-155, 58), (-165, 60), (-168, 66)]
GREENLAND = [(-55, 60), (-45, 60), (-40, 65), (-30, 68), (-25, 70),
             (-35, 76), (-55, 76), (-60, 74), (-58, 68), (-55, 60)]
S_AMERICA = [(-80, 9), (-75, 11), (-70, 12), (-62, 10), (-55, 6), (-50, 0),
             (-44, -3), (-35, -8), (-38, -15), (-40, -22), (-48, -28),
             (-52, -33), (-58, -38), (-65, -41), (-68, -50), (-70, -54),
             (-73, -50), (-73, -40), (-72, -30), (-70, -20), (-75, -15),
             (-80, -6), (-81, 0), (-80, 9)]
AFRICA = [(-17, 15), (-15, 27), (-10, 31), (-5, 35), (0, 36), (10, 37),
          (20, 32), (30, 31), (35, 28), (43, 12), (48, 11), (51, 10),
          (44, 0), (40, -10), (35, -18), (32, -26), (28, -33), (20, -35),
          (15, -30), (12, -18), (9, -1), (9, 4), (-8, 4), (-13, 8),
          (-17, 15)]
AUSTRALIA = [(113, -22), (114, -30), (115, -35), (120, -34), (124, -33),
             (129, -32), (132, -32), (135, -35), (138, -35), (140, -38),
             (145, -38), (150, -37), (153, -32), (153, -27), (150, -23),
             (146, -19), (142, -15), (142, -11), (137, -12), (135, -15),
             (132, -12), (130, -13), (126, -14), (122, -17), (118, -20),
             (113, -22)]
UK = [(-5, 50), (-3, 53), (-5, 56), (-3, 58), (-1, 57), (0, 53), (1, 51),
      (-5, 50)]
JAPAN = [(130, 31), (132, 33), (135, 34), (137, 35), (139, 37), (141, 39),
         (141, 41), (143, 42), (145, 44), (142, 44), (140, 40), (139, 38),
         (137, 37), (134, 35), (131, 33), (130, 31)]
INDONESIA = [(95, 5), (98, 3), (100, 0), (104, -2), (106, -6), (110, -7),
             (114, -8), (118, -9), (122, -10), (126, -9), (130, -4),
             (132, -1), (136, -2), (138, -4), (141, -8), (140, -8),
             (136, -7), (132, -6), (128, -6), (124, -9), (120, -10),
             (115, -9), (110, -7), (105, -5), (100, -1), (96, 3), (95, 5)]
NEW_GUINEA = [(131, -1), (136, -2), (141, -3), (146, -6), (150, -8),
              (147, -9), (143, -8), (138, -8), (134, -4), (131, -1)]

CONTINENTS = [EURASIA, N_AMERICA, GREENLAND, S_AMERICA, AFRICA,
              AUSTRALIA, UK, JAPAN, INDONESIA, NEW_GUINEA]

# (lon, lat, label, label dx, label dy)
MARKERS = [(-97.8, 31.1, "TEXAS", -34, -12),
           (56.5, 26.5, "HORMUZ", 6, -12),
           (119.0, 26.0, "FUJIAN", 6, 2),
           (62.5, 29.0, "REKO DIQ", 6, 10),
           (34.5, 31.5, "GAZA", -34, 6),
           (46.7, 24.6, "RIYADH", -8, 14),
           (30.5, 50.4, "KYIV", 6, -12),
           (-47.9, -15.8, "BRASILIA", -52, 4),
           (-0.1, 51.5, "LONDON", -40, -12),
           (-77.4, 25.0, "BAHAMAS", 6, 10)]


def draw_map(cv, x, y, w, h):
    cv.rect(x, y, w, h, (214, 228, 238))
    cv.rect(x, y, w, 20, NAVY)
    cv.text(x + 8, y + 6, "WHERE THE NEWS HAPPENED", 1, WHITE)
    mx, my, mw, mh = x + 4, y + 24, w - 8, h - 28

    def proj(lon, lat):
        px = mx + (lon + 180) / 360 * mw
        py = my + (85 - lat) / 145 * mh
        return int(px), int(py)

    for cont in CONTINENTS:
        cv.poly([proj(lon, lat) for lon, lat in cont], (196, 184, 150))
    for lon, lat, label, dx, dy in MARKERS:
        px, py = proj(lon, lat)
        cv.circle(px, py, 4, RED)
        cv.circle(px, py, 2, WHITE)
        cv.text(px + dx, py + dy, label, 1, INK)


# ------------------------------------------------------------------- briefs
# (headline, detail with source). Facts checked against AP, AFP, Reuters,
# CNN, WSJ, Arab News and LiveScore reporting available 6 Dec 2026, 10:00 JST.
BRIEFS = [
    ("FIRING SQUAD EXECUTES FORT HOOD GUNMAN",
     "First since 1961 for US military (AP)"),
    ("TUNNEL FIRE IN CHINA KILLS 26 PEOPLE",
     "Truck blaze traps bus in Fujian (AFP)"),
    ("F-16 DOWN NEAR STRAIT OF HORMUZ",
     "Pilot rescued by US drone boat (WSJ)"),
    ("GUNMEN STORM PAKISTAN GOLD MINE",
     "Eight hostages killed at Reko Diq (CNN)"),
    ("TRUMP DEFENDS IRAN WAR, TARIFFS",
     "Seeks $1.5 trillion defence budget (AP)"),
    ("MI6: 600,000 RUSSIANS KILLED IN UKRAINE",
     "1.6m casualties, spy chief says (AP)"),
    ("SAUDI COALITION HITS BACK AT HOUTHIS",
     "Response after port attack (Arab News)"),
    ("LULA HAS CANCEROUS LESION REMOVED",
     "Brazil leader, 81, back Monday (AFP)"),
    ("CHINA TESTED SATELLITE-FIRED WEAPON",
     "October test alarms US admiral (Reuters)"),
    ("GAZA FLOODS SWAMP TENT CAMPS",
     "WHO: meningitis cases quadruple (AP)"),
    ("MAN UTD BEAT COVENTRY 3-1",
     "Pochettino's first league win (Reuters)"),
    ("BARCELONA THRASH CELTA VIGO 4-1",
     "Chelsea beat Liverpool 3-0 (LiveScore)"),
    ("NAPOLI STUNNED 0-1 BY LECCE",
     "Inter draw 4-4 at Frosinone (LiveScore)"),
    ("WOODS SHOOTS 73 IN COMEBACK",
     "Best round of his week in Bahamas (AFP)"),
    ("ENGLAND WOMEN BOOK WORLD CUP SPOT",
     "Lionesses beat Ukraine 3-0 (AFP)"),
    ("JAPAN EYES $18.8BN HOUSEHOLD SUPPORT",
     "Help up to $18.8bn a year (Reuters)"),
    ("FED SET TO RAISE RATES ON DECEMBER 9",
     "Hike to 4.00-4.25 percent (Reuters)"),
    ("FLU SURGING ACROSS THE UNITED STATES",
     "Holiday gatherings fuel spread (AP)"),
    ("PENNSYLVANIA MEASLES CASES HIT 1,771",
     "Outbreak up 64 in a week (Reuters)"),
    ("NVIDIA ADMITS CONTROL FAILURES",
     "Trump defends chief Jensen Huang (AFP)"),
    ("US SNUBS IMF, WORLD BANK AT G20",
     "Heads not invited to Miami (Reuters)"),
    ("KIM RETURNS AFTER CHINA TRIP",
     "Leader back in Pyongyang (AFP)"),
    ("FIVE DEAD AT RUSSIAN NUCLEAR CENTRE",
     "Munitions blast, authorities say (AFP)"),
    ("US AGENT SHOOTS MAN IN TEXAS",
     "Immigration agent injures man (AP)"),
    ("JAPAN COURT BACKS SAME-SEX MARRIAGE",
     "Landmark ruling recognises unions (AFP)"),
    ("CORGIS IN CHRISTMAS JUMPERS IN LONDON",
     "Honours late Queen Elizabeth II (AFP)"),
    ("DEMOCRATS PRESS LEVERAGE ON IRAN WAR",
     "Shutdown talks test war powers (AP)"),
    ("CHINA HACKERS USED AI ON US AGENCIES",
     "Cyber intrusions reported (Reuters)"),
    ("JAPAN MOON SAMPLE MISSION LAUNCHES",
     "Bid to bring home Mars moon rocks (AFP)"),
    ("INDONESIA TO CUT STATE FIRMS TO 70",
     "1,000 firms to close by 2027 (Reuters)"),
]


def build():
    cv = Canvas(W, H, PAPER)
    # ---- header
    cv.rect(0, 0, W, 96, INK)
    cv.text_center(0, 10, W, "THE WORLD TODAY", 5, WHITE)
    cv.hline(16, 58, W - 32, RED, 3)
    cv.text_center(0, 66, W, "SUNDAY 6 DECEMBER 2026", 3, (250, 210, 90))
    # ---- top scenes
    top_y, top_h = 104, 150
    sw = (W - 32 - 16) // 3
    scenes = [(scene_hormuz, "STRAIT OF HORMUZ: F-16 DOWN, PILOT SAVED"),
              (scene_tunnel, "FUJIAN: TUNNEL FIRE KILLS 26"),
              (scene_mine, "REKO DIQ: GUNMEN STORM GOLD MINE")]
    for i, (fn, title) in enumerate(scenes):
        x = 16 + i * (sw + 8)
        fn(cv, x, top_y, sw, top_h)
        scene_frame(cv, x, top_y, sw, top_h, title, RED)
    # ---- briefs: two columns, 15 each, headline + detail
    bx0, bx1 = 16, 520
    col_w = 488
    by = 262
    row_h = 34
    cv.text(bx0, by - 2, "THE DAY IN BRIEF", 2, RED)
    cv.text(bx1, by - 2, "THE DAY IN BRIEF, CONTINUED", 2, RED)
    cv.hline(bx0, by + 14, col_w, RULE, 2)
    cv.hline(bx1, by + 14, col_w, RULE, 2)
    y0 = by + 22
    for col in range(2):
        for r in range(15):
            head, det = BRIEFS[col * 15 + r]
            yy = y0 + r * row_h
            cv.rect(bx0 + col * 504 - 8 if col else bx0 - 8, yy + 2, 4, 24, RED)
            hl = wrap(head.upper(), 40)
            dl = wrap(det.upper(), 40)
            cv.text(bx0 + col * 504, yy, hl[0], 2, INK)
            if len(hl) > 1:
                cv.text(bx0 + col * 504, yy + 15, hl[1], 2, INK)
            cv.text(bx0 + col * 504, yy + 15 if len(hl) == 1 else yy + 30,
                    dl[0], 2, GREY)
            cv.hline(bx0 + col * 504, yy + 32, col_w, LIGHT, 1)
    # ---- bottom band: world map + three small scenes
    band_y, band_h = 800, 176
    draw_map(cv, 16, band_y, 500, band_h)
    small = [(scene_gaza, "GAZA: RAIN ON TENTS"),
             (scene_space, "SPACE WEAPON TEST"),
             (scene_golf, "WOODS' COMEBACK")]
    sw2 = 152
    for i, (fn, title) in enumerate(small):
        x = 528 + i * (sw2 + 8)
        fn(cv, x, band_y, sw2, band_h)
        scene_frame(cv, x, band_y, sw2, band_h, title, NAVY)
    # ---- footer
    cv.hline(16, 986, W - 32, RULE, 2)
    cv.text_center(0, 994, W,
                   "SOURCES: AP - AFP - REUTERS - CNN - WSJ - ARAB NEWS - LIVESCORE",
                   1, GREY)
    cv.text_center(0, 1006, W,
                   "30 STORIES - 6 SCENES - DRAWN 6 DECEMBER 2026 - ALL FACTS AS REPORTED THAT DAY",
                   1, GREY)
    return cv


def main():
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR") or os.getcwd()
    os.makedirs(out_dir, exist_ok=True)
    cv = build()
    path = os.path.join(out_dir, "entry.png")
    size = write_png(cv, path)
    print("wrote %s (%d bytes)" % (path, size))


if __name__ == "__main__":
    main()
