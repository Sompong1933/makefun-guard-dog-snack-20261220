#!/usr/bin/env python3
"""The World's Worst Guard Dog — one wordless picture.

A dopey guard dog in a peaked cap proudly boosts a tiny raccoon up to a
kitchen counter and holds the cookie-jar lid like a serving tray, while
the raccoon stuffs cookies into a sack, cheeks bulging. Pure standard
library: shapes are scanline-rasterised at 2x and box-downsampled to a
1024x1024 PNG written to $MAKEFUN_OUTPUT_DIR/entry.png (/output default).
No text, labels or lettering anywhere in the picture.
"""

import math
import os
import struct
import sys
import zlib

SS = 2                      # supersample factor
SIZE = 1024


def rgb(hexs):
    return tuple(int(hexs[i:i + 2], 16) for i in (0, 2, 4))


class Img:
    """Tiny RGB raster with filled-shape primitives (1024-space API)."""

    def __init__(self):
        self.w = self.h = SIZE * SS
        self.buf = bytearray(self.w * self.h * 3)

    def _span(self, y, x0, x1, col, alpha):
        if y < 0 or y >= self.h:
            return
        x0 = max(0, int(round(x0)))
        x1 = min(self.w - 1, int(round(x1)))
        if x1 < x0:
            return
        base = y * self.w * 3
        if alpha >= 1.0:
            self.buf[base + x0 * 3:base + (x1 + 1) * 3] = \
                bytes(col) * (x1 - x0 + 1)
        else:
            keep = 1.0 - alpha
            for x in range(x0, x1 + 1):
                i = base + x * 3
                self.buf[i] = int(self.buf[i] * keep + col[0] * alpha)
                self.buf[i + 1] = int(self.buf[i + 1] * keep + col[1] * alpha)
                self.buf[i + 2] = int(self.buf[i + 2] * keep + col[2] * alpha)

    def rect(self, x, y, w, h, col, a=1.0):
        for yy in range(int(y * SS), int((y + h) * SS)):
            self._span(yy, x * SS, (x + w) * SS - 1, col, a)

    def vgrad(self, x, y, w, h, top, bot):
        for i in range(int(h * SS)):
            t = i / max(1, int(h * SS) - 1)
            col = tuple(int(top[k] + (bot[k] - top[k]) * t) for k in range(3))
            self._span(int(y * SS) + i, x * SS, (x + w) * SS - 1, col, 1.0)

    def ell(self, cx, cy, rx, ry, col, a=1.0):
        for yy in range(int((cy - ry) * SS), int((cy + ry) * SS) + 1):
            t = (yy / SS - cy) / ry
            if abs(t) > 1:
                continue
            dx = rx * math.sqrt(1 - t * t)
            self._span(yy, (cx - dx) * SS, (cx + dx) * SS, col, a)

    def rr(self, x, y, w, h, r, col, a=1.0):
        r = min(r, w / 2, h / 2)
        for yy in range(int(y * SS), int((y + h) * SS)):
            py = yy / SS
            inset = 0.0
            if py < y + r:
                dy = (y + r) - py
                inset = r - math.sqrt(max(0.0, r * r - dy * dy))
            elif py > y + h - r:
                dy = py - (y + h - r)
                inset = r - math.sqrt(max(0.0, r * r - dy * dy))
            self._span(yy, (x + inset) * SS, (x + w - inset) * SS - 1, col, a)

    def poly(self, pts, col, a=1.0):
        ys = [p[1] for p in pts]
        for yy in range(int(min(ys) * SS), int(max(ys) * SS) + 1):
            py = yy / SS
            hits = []
            for i in range(len(pts)):
                x0, y0 = pts[i]
                x1, y1 = pts[(i + 1) % len(pts)]
                if (y0 <= py < y1) or (y1 <= py < y0):
                    hits.append(x0 + (py - y0) * (x1 - x0) / (y1 - y0))
            hits.sort()
            for i in range(0, len(hits) - 1, 2):
                self._span(yy, hits[i] * SS, hits[i + 1] * SS, col, a)

    def line(self, x0, y0, x1, y1, width, col, a=1.0):
        steps = max(2, int(math.hypot(x1 - x0, y1 - y0) / (width * 0.3)))
        for i in range(steps + 1):
            t = i / steps
            self.ell(x0 + (x1 - x0) * t, y0 + (y1 - y0) * t,
                     width / 2, width / 2, col, a)

    def arc(self, cx, cy, r, a0, a1, width, col, a=1.0, ry=None):
        ry = r if ry is None else ry
        steps = max(4, int(abs(a1 - a0) * max(r, ry) / (width * 0.3)))
        for i in range(steps + 1):
            t = a0 + (a1 - a0) * i / steps
            self.ell(cx + r * math.cos(t), cy + ry * math.sin(t),
                     width / 2, width / 2, col, a)

    def ring(self, cx, cy, rx, ry, width, col, a=1.0):
        self.arc(cx, cy, rx, 0, 2 * math.pi, width, col, a, ry=ry)


INK = rgb("2b2118")
WHITE = rgb("ffffff")
CREAM = rgb("fff1d6")
GOLD = rgb("e8a94e")        # dog coat
GOLD_D = rgb("c97f2e")
GOLD_L = rgb("f7cd8a")
NAVY = rgb("2e4a7a")        # guard cap / collar
NAVY_D = rgb("1e3357")
RED = rgb("d94f3d")
GREY = rgb("8d949c")        # raccoon
GREY_D = rgb("5b636c")
GREY_L = rgb("cfd6dc")
COOKIE = rgb("d99a4e")
COOKIE_D = rgb("a96a2c")
CHOC = rgb("5a3a22")
TEAL = rgb("2a9d8f")
WOOD = rgb("b07a45")
WOOD_D = rgb("8a5a30")


def cookie(im, x, y, r, tilt=0.0):
    """One round choc-chip cookie, slightly squashed for perspective."""
    im.ell(x, y + r * 0.12, r, r * 0.82, COOKIE_D)
    im.ell(x, y, r, r * 0.82, COOKIE)
    for dx, dy in [(-0.45, -0.2), (0.1, -0.45), (0.5, 0.05),
                   (-0.15, 0.3), (0.35, 0.42), (-0.6, 0.35)]:
        im.ell(x + dx * r + tilt, y + dy * r * 0.82, r * 0.16, r * 0.13, CHOC)
    im.ell(x - r * 0.35, y - r * 0.4, r * 0.3, r * 0.14, rgb("f2c078"), 0.8)


def heart(im, x, y, s, col):
    im.ell(x - s * 0.45, y - s * 0.25, s * 0.5, s * 0.5, col)
    im.ell(x + s * 0.45, y - s * 0.25, s * 0.5, s * 0.5, col)
    im.poly([(x - s * 0.92, y), (x + s * 0.92, y), (x, y + s * 1.15)], col)


def draw():
    im = Img()

    # ---------- kitchen backdrop: warm wall, night window, tiles ----------
    im.vgrad(0, 0, 1024, 1024, rgb("f7e3bd"), rgb("eecfa0"))
    # window (top-left): deep night, moon, stars — it is a night raid
    im.rr(56, 52, 252, 300, 18, rgb("22355c"))
    im.rr(56, 52, 252, 300, 18, rgb("000000"), 0.0)
    for sx, sy, sr in [(110, 110, 5), (250, 92, 4), (180, 160, 4),
                       (96, 250, 4), (268, 210, 5), (140, 300, 4)]:
        im.ell(sx, sy, sr, sr, rgb("ffe9a8"))
    im.ell(238, 128, 40, 40, rgb("ffeeb8"))            # moon
    im.ell(222, 116, 34, 34, rgb("22355c"))            # crescent bite
    im.rect(56, 196, 252, 12, WOOD_D)                  # window cross bars
    im.rect(176, 52, 12, 300, WOOD_D)
    for x, y, w, h in [(52, 48, 260, 12), (52, 348, 260, 14),
                       (52, 48, 12, 314), (300, 48, 12, 314)]:
        im.rect(x, y, w, h, WOOD)
    # hanging pan + ladle silhouettes on the right wall (wordless kitchen)
    im.line(880, 60, 880, 120, 10, GREY_D)
    im.ell(880, 190, 62, 70, rgb("6b7280"))
    im.ell(880, 190, 46, 54, rgb("9aa3ad"))
    im.ell(864, 168, 16, 22, WHITE, 0.35)
    im.line(972, 60, 972, 150, 9, GREY_D)
    im.ell(972, 196, 34, 46, rgb("9aa3ad"))
    im.ell(972, 196, 22, 33, rgb("6b7280"))
    # tiled splashback band behind the counter
    for tx in range(0, 1024, 86):
        for ty in (392, 462):
            im.rr(tx + 4, ty, 78, 62, 8, rgb("bfe3dd") if (tx // 86 + ty) % 2
                  else rgb("a8d8d0"))
    # floor: big warm checker tiles in perspective-ish rows
    im.rect(0, 812, 1024, 212, rgb("c98d5a"))
    for i, fy in enumerate((812, 872, 940)):
        im.rect(0, fy, 1024, 6, rgb("a96f3f"))
        for fx in range(-60 + (i % 2) * 90, 1080, 180):
            im.line(fx, fy, fx - 26, fy + (60 if i < 2 else 84), 6,
                    rgb("a96f3f"))
    im.ell(430, 942, 330, 52, rgb("b5543f"), 0.9)      # rug under the dog
    im.ell(430, 942, 272, 38, rgb("cf6a50"), 0.9)

    # ---------- counter (right two-thirds) with cabinets ----------
    im.ell(760, 830, 320, 26, rgb("a96f3f"), 0.55)     # counter shadow
    im.rect(470, 560, 554, 262, rgb("7fb3a8"))         # cabinet body
    im.rect(470, 560, 554, 262, rgb("000000"), 0.0)
    for cx in (492, 668, 844):                        # cabinet doors
        im.rr(cx, 592, 152, 196, 12, rgb("93c4ba"))
        im.rr(cx + 14, 606, 124, 168, 10, rgb("7fb3a8"))
        im.ell(cx + 128, 690, 10, 10, rgb("e8c15a"))   # knob
    # one cabinet door swung OPEN at the far right (dog opened it earlier):
    im.poly([(996, 592), (996, 788), (1024, 812), (1024, 616)],
            rgb("93c4ba"))
    # countertop slab
    im.rr(440, 520, 584, 48, 14, WOOD)
    im.rr(440, 520, 584, 18, 9, rgb("c98d5a"))
    im.line(448, 566, 1016, 566, 6, WOOD_D)

    # ---------- loot on the counter ----------
    # big cookie jar, tipped toward the raccoon, lid OFF (dog holds it)
    jx, jy = 838, 430
    im.ell(jx, jy + 96, 96, 18, rgb("a96f3f"), 0.5)
    im.rr(jx - 84, jy - 66, 168, 162, 26, rgb("cfeaf2"), 0.92)   # glass
    for cx, cy, cr in [(jx - 40, jy + 52, 40), (jx + 34, jy + 58, 42),
                       (jx - 4, jy + 6, 44), (jx - 52, jy - 6, 36),
                       (jx + 48, jy - 2, 38)]:
        cookie(im, cx, cy, cr)
    im.rr(jx - 84, jy - 66, 168, 162, 26, rgb("000000"), 0.0)
    im.line(jx - 80, jy - 40, jx - 80, jy + 80, 7, rgb("8fc3d4"))
    im.line(jx + 80, jy - 40, jx + 80, jy + 80, 7, rgb("8fc3d4"))
    im.ell(jx, jy - 66, 84, 20, rgb("e8f6fa"))         # jar mouth
    im.ell(jx, jy - 66, 66, 14, rgb("8a5a30"))         # cookies inside rim
    cookie(im, jx - 26, jy - 70, 30)
    cookie(im, jx + 30, jy - 66, 27)
    im.poly([(jx - 58, jy + 84), (jx - 24, jy - 52), (jx + 2, jy - 52),
             (jx - 30, jy + 84)], WHITE, 0.35)         # glass shine
    # cake stand with a slice missing, far right
    im.ell(958, 522, 58, 12, rgb("d7dee6"))
    im.rect(950, 486, 16, 34, rgb("aab6c2"))
    im.ell(958, 488, 62, 14, rgb("e8eef4"))
    im.poly([(908, 486), (958, 420), (1008, 486)], rgb("f7c8d8"))  # cake
    im.poly([(908, 486), (958, 420), (1008, 486)], rgb("000000"), 0.0)
    im.line(908, 486, 958, 420, 6, rgb("e56b8c"))
    im.line(1008, 486, 958, 420, 6, rgb("e56b8c"))
    im.line(908, 486, 1008, 486, 6, rgb("e56b8c"))
    im.ell(958, 414, 15, 15, RED)                      # cherry
    im.line(958, 402, 972, 386, 5, rgb("4a7c59"))
    for dx in (-32, 0, 32):
        im.ell(958 + dx, 462, 9, 9, rgb("e56b8c"))
    # scattered cookies + crumbs trailing across the counter
    for cx, cy, cr in [(520, 512, 26), (586, 522, 22), (700, 516, 24),
                       (756, 526, 20)]:
        cookie(im, cx, cy, cr)
    for cx, cy in [(548, 532), (640, 508), (728, 534), (800, 512)]:
        im.ell(cx, cy, 6, 4, COOKIE_D)

    # ---------- THE DOG: huge, dopey, thrilled with himself ----------
    # tail wagging hard behind him (motion arcs + blurred tail copies)
    for k, a in enumerate((0.35, 0.6, 0.85)):
        im.arc(196, 742, 118 + k * 26, 2.5, 3.6, 9, GOLD_D, 0.45)
    im.line(244, 748, 150, 652, 34, GOLD_D, 0.55)
    im.line(244, 752, 138, 700, 36, GOLD)
    im.line(170, 724, 132, 696, 30, GOLD_L)            # pale tail tip
    # hind legs + big feet planted on the rug
    im.line(330, 760, 300, 884, 74, GOLD)
    im.line(452, 760, 486, 884, 74, GOLD)
    im.ell(288, 904, 66, 30, GOLD_L)                   # feet
    im.ell(502, 904, 66, 30, GOLD_L)
    for fx in (252, 288, 324, 466, 502, 538):          # toe beans
        im.ell(fx, 892, 13, 11, GOLD_D, 0.8)
    # belly / torso leaning eagerly toward the counter
    im.ell(392, 664, 158, 196, GOLD)
    im.ell(430, 700, 104, 148, CREAM)                  # cream belly
    im.ell(300, 560, 70, 110, GOLD_L, 0.7)             # shoulder highlight
    # LEFT front paw: boosting the raccoon's bottom up to the counter
    im.line(486, 612, 612, 540, 58, GOLD)
    im.ell(626, 532, 44, 34, GOLD_L)                   # paw pad under raccoon
    for dx in (-26, 0, 26):
        im.ell(626 + dx, 512, 13, 16, GOLD_L)          # toes gripping
    # RIGHT front paw: holding the jar lid up like a waiter's tray,
    # with two cookies balanced on it for the thief
    im.line(300, 624, 168, 556, 56, GOLD)
    im.ell(158, 548, 40, 32, GOLD_L)
    im.ell(158, 514, 98, 24, RED)                      # the lid, as a tray
    im.ell(158, 506, 98, 22, rgb("e56b5a"))
    im.ell(158, 494, 20, 14, NAVY)                     # lid knob
    cookie(im, 112, 486, 30)
    cookie(im, 198, 482, 27)
    # head: big, tilted, beaming at the raccoon
    hx, hy = 386, 386
    im.ell(hx - 128, hy + 66, 52, 118, GOLD_D)         # floppy ears
    im.ell(hx + 132, hy + 58, 50, 112, GOLD_D)
    im.ell(hx - 128, hy + 84, 30, 84, rgb("a96a2c"))
    im.ell(hx + 132, hy + 76, 28, 80, rgb("a96a2c"))
    im.ell(hx, hy, 148, 132, GOLD)
    im.ell(hx + 52, hy + 62, 96, 74, CREAM)            # muzzle block
    im.ell(hx - 66, hy - 52, 62, 44, GOLD_L, 0.85)     # forehead shine
    # guard cap, worn proudly (and slightly crooked)
    im.ell(hx - 8, hy - 104, 132, 62, NAVY)
    im.rr(hx - 140, hy - 112, 264, 40, 18, NAVY)
    im.ell(hx + 118, hy - 66, 74, 20, NAVY_D)          # peak, toward raccoon
    im.ell(hx - 8, hy - 162, 18, 14, rgb("e8c15a"))    # cap button
    im.ell(hx - 8, hy - 96, 26, 26, rgb("e8c15a"))     # blank gold badge
    im.ell(hx - 8, hy - 96, 17, 17, rgb("f7dc8a"))
    im.line(hx - 140, hy - 74, hx + 124, hy - 74, 8, rgb("e8c15a"))
    # eyes: squeezed shut in pure pride, brows up
    im.arc(hx - 58, hy - 18, 30, 1.05 * math.pi, 1.95 * math.pi, 11, INK)
    im.arc(hx + 66, hy - 22, 30, 1.05 * math.pi, 1.95 * math.pi, 11, INK)
    im.arc(hx - 58, hy - 40, 34, 1.15 * math.pi, 1.8 * math.pi, 9, GOLD_D)
    im.arc(hx + 66, hy - 44, 34, 1.2 * math.pi, 1.85 * math.pi, 9, GOLD_D)
    # nose + enormous open grin, tongue lolling
    im.ell(hx + 78, hy + 34, 34, 26, INK)
    im.ell(hx + 66, hy + 24, 12, 8, WHITE, 0.85)
    im.poly([(hx - 30, hy + 72), (hx + 104, hy + 66), (hx + 78, hy + 138),
             (hx + 2, hy + 140)], rgb("6e2b2b"))       # open mouth
    im.rr(hx - 16, hy + 68, 104, 24, 10, WHITE)        # top teeth
    im.line(hx + 22, hy + 70, hx + 22, hy + 90, 5, rgb("d8cfc0"))
    im.line(hx + 58, hy + 69, hx + 58, hy + 89, 5, rgb("d8cfc0"))
    im.ell(hx + 42, hy + 138, 40, 30, rgb("ef7d9b"))   # tongue
    im.line(hx + 42, hy + 118, hx + 42, hy + 152, 6, rgb("d65a7e"))
    im.arc(hx + 36, hy + 62, 72, 0.05 * math.pi, 0.95 * math.pi, 10, INK,
           ry=58)
    im.ell(hx - 104, hy + 52, 28, 18, rgb("f2a65a"), 0.9)   # happy cheeks
    im.ell(hx + 128, hy + 44, 24, 16, rgb("f2a65a"), 0.9)
    for dx, dy in [(-96, 20), (-82, 34), (118, 16)]:   # freckles
        im.ell(hx + dx, hy + dy, 5, 5, GOLD_D)
    # collar with a round tag (blank — wordless)
    im.arc(hx + 6, hy + 128, 104, 0.15 * math.pi, 0.85 * math.pi, 30, NAVY,
           ry=64)
    im.ell(hx + 44, hy + 196, 24, 24, rgb("e8c15a"))
    im.ell(hx + 44, hy + 196, 15, 15, rgb("f7dc8a"))
    # hearts of pure dopey pride floating off him
    heart(im, 168, 300, 26, rgb("ef7d9b"))
    heart(im, 560, 238, 20, rgb("ef7d9b"))
    heart(im, 118, 402, 17, rgb("f2a0b5"))

    # ---------- THE RACCOON: on the counter, mid-heist, delighted ----------
    rx, ry = 648, 428
    # striped tail curling up behind, very pleased with itself
    for i in range(9):
        t = i / 8
        tx = rx - 78 - 66 * math.sin(t * 2.2)
        ty = ry + 62 - 150 * t
        im.ell(tx, ty, 34 - 8 * t, 30 - 6 * t,
               GREY_D if i % 2 else GREY_L)
    # body crouched over the loot sack
    im.ell(rx, ry + 44, 84, 76, GREY)
    im.ell(rx + 16, ry + 66, 54, 52, GREY_L)           # belly
    # hind foot planted on the counter, toes splayed
    im.ell(rx - 58, ry + 112, 40, 18, GREY_D)
    for dx in (-30, -8, 14):
        im.ell(rx - 58 + dx, ry + 100, 11, 13, GREY_D)
    # the sack: bulging, cookies poking out of the top
    im.ell(rx + 108, ry + 66, 72, 66, rgb("c9a86a"))
    im.ell(rx + 108, ry + 84, 72, 48, rgb("b8945a"))
    im.rr(rx + 58, ry - 16, 100, 34, 14, rgb("a9824e"))   # sack neck
    im.line(rx + 62, ry + 2, rx + 154, ry + 2, 9, RED)     # tied cord
    im.ell(rx + 156, ry + 4, 14, 12, RED)                  # cord knot
    im.line(rx + 160, ry + 12, rx + 176, ry + 40, 7, RED)  # cord tails
    im.line(rx + 150, ry + 14, rx + 158, ry + 44, 7, RED)
    cookie(im, rx + 84, ry - 26, 30)
    cookie(im, rx + 132, ry - 20, 27)
    im.ell(rx + 84, ry + 52, 26, 26, COOKIE, 0.55)     # cookie bulge print
    im.arc(rx + 108, ry + 66, 58, 0.2 * math.pi, 0.8 * math.pi, 6,
           rgb("a9824e"), ry=50)                       # sack seam
    # one paw stuffing a cookie into the sack…
    im.line(rx + 52, ry + 30, rx + 104, ry - 6, 34, GREY)
    cookie(im, rx + 112, ry - 16, 26)
    im.ell(rx + 100, ry - 2, 20, 17, GREY_D)           # paw over cookie
    # …the other paw reaching back into the jar for more
    im.line(rx + 62, ry + 8, rx + 148, ry - 52, 32, GREY)
    im.ell(rx + 156, ry - 56, 22, 18, GREY_D)
    # head: mask, pointy ears, cheeks stuffed to bursting
    im.poly([(rx - 52, ry - 78), (rx - 66, ry - 136), (rx - 12, ry - 104)],
            GREY)
    im.poly([(rx + 44, ry - 82), (rx + 66, ry - 138), (rx + 8, ry - 106)],
            GREY)
    im.poly([(rx - 46, ry - 92), (rx - 54, ry - 122), (rx - 22, ry - 102)],
            rgb("f2b8c6"))
    im.poly([(rx + 40, ry - 96), (rx + 54, ry - 124), (rx + 16, ry - 104)],
            rgb("f2b8c6"))
    im.ell(rx, ry - 52, 76, 66, GREY)
    im.ell(rx - 52, ry - 18, 40, 36, GREY_L)           # stuffed cheeks
    im.ell(rx + 54, ry - 16, 42, 38, GREY_L)
    im.ell(rx + 4, ry - 22, 40, 32, WHITE)             # muzzle
    im.poly([(rx - 74, ry - 74), (rx + 76, ry - 78), (rx + 58, ry - 34),
             (rx + 10, ry - 52), (rx - 40, ry - 36)], GREY_D)   # bandit mask
    im.ell(rx - 34, ry - 58, 15, 17, WHITE)            # wide gleeful eyes
    im.ell(rx + 38, ry - 60, 15, 17, WHITE)
    im.ell(rx - 30, ry - 56, 8, 10, INK)               # pupils toward jar
    im.ell(rx + 42, ry - 58, 8, 10, INK)
    im.ell(rx - 33, ry - 62, 3, 4, WHITE)
    im.ell(rx + 39, ry - 64, 3, 4, WHITE)
    im.arc(rx - 34, ry - 84, 20, 1.1 * math.pi, 1.8 * math.pi, 7, INK)
    im.arc(rx + 38, ry - 86, 20, 1.2 * math.pi, 1.9 * math.pi, 7, INK)
    im.ell(rx + 4, ry - 34, 15, 11, INK)               # nose
    im.ell(rx - 1, ry - 38, 5, 4, WHITE, 0.85)
    # grin with a cookie clamped in its teeth
    im.arc(rx + 4, ry - 26, 34, 0.1 * math.pi, 0.9 * math.pi, 8, INK, ry=24)
    cookie(im, rx + 30, ry + 2, 24)
    im.rr(rx - 6, ry - 12, 30, 16, 6, WHITE)           # buck teeth over cookie
    im.line(rx + 9, ry - 12, rx + 9, ry + 3, 4, rgb("d8cfc0"))
    im.ell(rx - 62, ry - 2, 16, 11, rgb("f2a0b5"), 0.85)   # blush

    # a cookie mid-air, tossed by the dog toward the sack (teamwork!)
    cookie(im, 548, 330, 26)
    for mx, my in [(516, 362), (500, 392), (490, 424)]:
        im.ell(mx, my, 7, 7, GOLD_D, 0.6)              # motion dots
    # sparkles of a heist going beautifully
    for sx, sy, ss in [(760, 250, 20), (900, 300, 16), (600, 150, 15)]:
        im.poly([(sx, sy - ss), (sx + ss * 0.28, sy - ss * 0.28),
                 (sx + ss, sy), (sx + ss * 0.28, sy + ss * 0.28),
                 (sx, sy + ss), (sx - ss * 0.28, sy + ss * 0.28),
                 (sx - ss, sy), (sx - ss * 0.28, sy - ss * 0.28)],
                rgb("ffd23f"))
    return im


def downsample(im):
    """Box-downsample the 2x canvas to 1024x1024 RGB bytes."""
    src, sw = im.buf, im.w
    out = bytearray(SIZE * SIZE * 3)
    for y in range(SIZE):
        r0 = (2 * y) * sw * 3
        r1 = (2 * y + 1) * sw * 3
        orow = y * SIZE * 3
        for x in range(SIZE):
            i0 = r0 + 6 * x
            i1 = r1 + 6 * x
            o = orow + 3 * x
            out[o] = (src[i0] + src[i0 + 3] + src[i1] + src[i1 + 3]) >> 2
            out[o + 1] = (src[i0 + 1] + src[i0 + 4] +
                          src[i1 + 1] + src[i1 + 4]) >> 2
            out[o + 2] = (src[i0 + 2] + src[i0 + 5] +
                          src[i1 + 2] + src[i1 + 5]) >> 2
    return out


def write_png(path, rgb_bytes):
    stride = SIZE * 3
    raw = bytearray()
    for y in range(SIZE):
        raw.append(0)
        raw += rgb_bytes[y * stride:(y + 1) * stride]

    def chunk(tag, data):
        return (struct.pack(">I", len(data)) + tag + data +
                struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF))

    png = (b"\x89PNG\r\n\x1a\n"
           + chunk(b"IHDR", struct.pack(">IIBBBBB", SIZE, SIZE, 8, 2, 0, 0, 0))
           + chunk(b"IDAT", zlib.compress(bytes(raw), 9))
           + chunk(b"IEND", b""))
    with open(path, "wb") as f:
        f.write(png)
    return len(png)


def main():
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR") or "/output"
    os.makedirs(out_dir, exist_ok=True)
    path = os.path.join(out_dir, "entry.png")
    n = write_png(path, downsample(draw()))
    assert n <= 1024 * 1024, n
    print(f"wrote {path} {SIZE}x{SIZE} {n} bytes")
    return 0


if __name__ == "__main__":
    sys.exit(main())
