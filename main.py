"""Wordless Christmas Eve picture: a giant reindeer caught napping.

Pure standard library. Draws the scene with span fills on a supersampled
canvas, box-downsamples to 1024x1024 and writes a PNG by hand
(zlib + struct), so it runs on a stock python3 with no packages.
"""

import binascii
import math
import os
import struct
import zlib

SS = 2                      # supersample factor for smooth edges
W = 1024 * SS
H = 1024 * SS

# Palette (warm picture-book night)
SKY_TOP = (16, 42, 82)
SKY_LOW = (38, 96, 118)
MOON = (250, 238, 196)
SNOW = (238, 246, 252)
SNOW_SHADE = (196, 220, 240)
PINE = (18, 74, 62)
PINE_DARK = (12, 54, 48)
TRUNK = (92, 58, 36)
FUR = (166, 106, 62)
FUR_DARK = (128, 76, 42)
FUR_LIGHT = (222, 178, 128)
CREAM = (246, 226, 190)
OUTLINE = (74, 44, 28)
NOSE = (214, 40, 48)
PINK = (240, 130, 150)
RED = (196, 34, 44)
RED_DARK = (148, 24, 36)
GREEN = (34, 122, 74)
GOLD = (244, 186, 64)
GOLD_DARK = (198, 140, 36)
SKIN = (248, 196, 160)
WHITE = (252, 250, 246)
BLACK = (34, 30, 34)
BUBBLE = (196, 228, 246)
BULBS = [(244, 80, 80), (250, 200, 80), (90, 210, 140),
         (90, 170, 250), (250, 140, 200)]


class Canvas:
    def __init__(self):
        self.buf = bytearray(W * H * 3)

    def span(self, y, x0, x1, col):
        if y < 0 or y >= H:
            return
        x0 = max(0, x0)
        x1 = min(W - 1, x1)
        if x1 < x0:
            return
        i = (y * W + x0) * 3
        self.buf[i:i + (x1 - x0 + 1) * 3] = bytes(col) * (x1 - x0 + 1)

    def blend_span(self, y, x0, x1, col, alpha):
        if y < 0 or y >= H:
            return
        x0 = max(0, x0)
        x1 = min(W - 1, x1)
        for x in range(x0, x1 + 1):
            i = (y * W + x) * 3
            for c in range(3):
                self.buf[i + c] = int(self.buf[i + c] * (1 - alpha)
                                       + col[c] * alpha)

    def rect(self, x, y, w, h, col):
        for yy in range(int(y * SS), int((y + h) * SS)):
            self.span(yy, int(x * SS), int((x + w) * SS) - 1, col)

    def ellipse(self, cx, cy, rx, ry, col, outline=None, ow=5):
        if outline is not None:
            self.ellipse(cx, cy, rx + ow, ry + ow, outline)
        cx, cy, rx, ry = cx * SS, cy * SS, rx * SS, ry * SS
        for yy in range(int(cy - ry), int(cy + ry) + 1):
            t = (yy - cy) / ry
            if abs(t) >= 1:
                continue
            dx = rx * math.sqrt(1 - t * t)
            self.span(yy, int(cx - dx), int(cx + dx), col)

    def glow(self, cx, cy, r, col, alpha):
        cx, cy, r = cx * SS, cy * SS, r * SS
        for yy in range(int(cy - r), int(cy + r) + 1):
            t = (yy - cy) / r
            if abs(t) >= 1:
                continue
            dx = r * math.sqrt(1 - t * t)
            fade = alpha * (1 - abs(t))
            self.blend_span(yy, int(cx - dx), int(cx + dx), col, fade)

    def circle(self, cx, cy, r, col, outline=None, ow=5):
        self.ellipse(cx, cy, r, r, col, outline, ow)

    def poly_spans(self, pts):
        p = [(x * SS, y * SS) for x, y in pts]
        ys = [q[1] for q in p]
        for yy in range(int(min(ys)), int(max(ys)) + 1):
            xs = []
            for i in range(len(p)):
                x0, y0 = p[i]
                x1, y1 = p[(i + 1) % len(p)]
                if y0 == y1:
                    continue
                if min(y0, y1) <= yy < max(y0, y1):
                    xs.append(x0 + (yy - y0) * (x1 - x0) / (y1 - y0))
            xs.sort()
            for i in range(0, len(xs) - 1, 2):
                yield yy, int(xs[i]), int(xs[i + 1])

    def poly(self, pts, col, outline=None, ow=6):
        for yy, x0, x1 in self.poly_spans(pts):
            self.span(yy, x0, x1, col)
        if outline is not None:
            self.line(list(pts) + [pts[0]], ow, outline)

    def stamp(self, cx, cy, r, col):
        self.ellipse(cx, cy, r, r, col)

    def line(self, pts, width, col):
        r = width / 2
        for i in range(len(pts) - 1):
            x0, y0 = pts[i]
            x1, y1 = pts[i + 1]
            dist = math.hypot(x1 - x0, y1 - y0)
            steps = max(1, int(dist / max(1.5, r * 0.55)))
            for s in range(steps + 1):
                t = s / steps
                self.stamp(x0 + (x1 - x0) * t, y0 + (y1 - y0) * t, r, col)

    def arc(self, cx, cy, rx, ry, a0, a1, width, col):
        steps = max(8, int(abs(a1 - a0) * max(rx, ry) / 4))
        pts = []
        for s in range(steps + 1):
            a = a0 + (a1 - a0) * s / steps
            pts.append((cx + rx * math.cos(a), cy + ry * math.sin(a)))
        self.line(pts, width, col)

    def ring(self, cx, cy, rx, ry, width, col):
        self.arc(cx, cy, rx, ry, 0, math.tau, width, col)


def sky(c):
    for y in range(760):
        t = y / 760
        col = tuple(int(SKY_TOP[i] + (SKY_LOW[i] - SKY_TOP[i]) * t)
                    for i in range(3))
        c.rect(0, y, 1024, 1, col)
    # stars, deterministic scatter
    for i in range(170):
        x = (i * 613 + 97) % 1024
        y = (i * 389 + 41) % 560
        r = 2.2 if i % 5 else 3.6
        c.circle(x, y, r, (240, 244, 220) if i % 3 else (190, 220, 250))
    c.glow(128, 128, 150, (250, 238, 180), 0.30)
    c.circle(128, 128, 66, MOON, (226, 208, 160), 4)
    for cx, cy, r in [(104, 108, 13), (150, 148, 10), (138, 96, 7)]:
        c.circle(cx, cy, r, (232, 216, 172))
    # sleepy crescent eyelid on the moon
    c.arc(128, 122, 34, 20, 0.15 * math.pi, 0.85 * math.pi, 6, (150, 128, 92))


def pine(c, x, base, h, col=PINE):
    w = h * 0.34
    c.rect(x - 9, base - 26, 18, 30, TRUNK)
    for i in range(4):
        ty = base - 20 - i * h * 0.22
        tw = w * (1 - i * 0.2)
        c.poly([(x - tw, ty), (x + tw, ty), (x, ty - h * 0.34)], col)
        c.line([(x - tw * 0.72, ty - h * 0.1), (x, ty - h * 0.3),
                (x + tw * 0.72, ty - h * 0.1)], 7, SNOW_SHADE)
    for i in range(9):
        bx = x + ((i * 53) % int(w * 1.1)) - w * 0.55
        by = base - 50 - (i * 37) % int(h * 0.62)
        c.circle(bx, by, 6, BULBS[i % len(BULBS)])


def ground(c):
    c.rect(0, 742, 1024, 282, SNOW)
    for cx, cy, rx, ry in [(150, 770, 330, 70), (560, 800, 420, 80),
                           (930, 772, 300, 66), (330, 960, 520, 110),
                           (860, 975, 420, 100)]:
        c.ellipse(cx, cy, rx, ry, SNOW)
    for cx, cy, rx, ry in [(210, 900, 260, 44), (760, 930, 300, 48)]:
        c.ellipse(cx, cy, rx, ry, SNOW_SHADE)
    # sparkle + hoofprints wandering in from the left
    for i in range(90):
        x = (i * 449 + 61) % 1024
        y = 770 + (i * 271) % 240
        c.circle(x, y, 2.4, WHITE)
    for i in range(6):
        x = 36 + i * 52
        y = 952 - (i % 2) * 26
        c.ellipse(x, y, 15, 9, SNOW_SHADE)
        c.ellipse(x + 8, y + 3, 9, 6, (168, 200, 228))


def string_lights(c):
    pts = []
    for i in range(41):
        x = i * 1024 / 40
        y = 34 + 58 * abs(math.sin(i / 40 * math.pi * 2.5))
        pts.append((x, y))
    c.line(pts, 4, (24, 40, 52))
    for i in range(1, 40, 2):
        x, y = pts[i]
        col = BULBS[i % len(BULBS)]
        c.glow(x, y + 16, 30, col, 0.35)
        c.rect(x - 4, y, 8, 12, (52, 52, 58))
        c.circle(x, y + 20, 10, col, (120, 90, 40), 2)
        c.circle(x - 3, y + 16, 3, WHITE)


def gift(c, x, y, w, h, col, ribbon):
    c.rect(x, y, w, h, col)
    c.line([(x, y), (x + w, y), (x + w, y + h), (x, y + h), (x, y)],
           5, OUTLINE)
    c.rect(x + w / 2 - 7, y, 14, h, ribbon)
    c.rect(x, y + h / 2 - 6, w, 12, ribbon)
    c.ellipse(x + w / 2 - 16, y - 8, 17, 10, ribbon, OUTLINE, 3)
    c.ellipse(x + w / 2 + 16, y - 8, 17, 10, ribbon, OUTLINE, 3)


def sleigh(c):
    # runners + curls, raised so the whole sleigh reads behind Santa
    c.line([(566, 592), (872, 592)], 13, GOLD_DARK)
    c.arc(884, 566, 30, 30, -0.4 * math.pi, 1.15 * math.pi, 13, GOLD_DARK)
    c.arc(556, 570, 24, 24, 0.9 * math.pi, 2.3 * math.pi, 12, GOLD_DARK)
    for x in (620, 700, 790):
        c.line([(x, 534), (x - 8, 590)], 11, GOLD_DARK)
    # body: deep red tub with gold trim
    c.poly([(574, 426), (884, 426), (852, 540), (606, 540)], RED, RED_DARK, 7)
    c.ellipse(729, 540, 124, 30, RED)
    c.line([(574, 426), (884, 426)], 16, GOLD)
    c.arc(729, 474, 118, 52, 0.08 * math.pi, 0.92 * math.pi, 8, GOLD)
    for x in (640, 729, 818):
        c.circle(x, 486, 11, GOLD, GOLD_DARK, 3)
    # piled gifts + sack spilling over the back
    c.ellipse(640, 408, 74, 62, (122, 82, 52), OUTLINE, 5)
    c.poly([(600, 362), (648, 330), (676, 372), (622, 388)],
           (150, 104, 64), OUTLINE, 5)
    gift(c, 688, 356, 104, 92, GREEN, GOLD)
    gift(c, 782, 386, 92, 72, (66, 110, 190), (250, 220, 120))
    gift(c, 716, 292, 84, 70, (150, 60, 160), PINK)
    gift(c, 806, 318, 70, 60, RED, WHITE)
    c.circle(664, 330, 17, GOLD, GOLD_DARK, 3)
    c.circle(880, 430, 15, (90, 210, 140), OUTLINE, 3)


def santa(c):
    # boots + coat
    c.ellipse(856, 918, 42, 20, BLACK)
    c.ellipse(948, 918, 42, 20, BLACK)
    c.poly([(838, 612), (962, 612), (986, 912), (814, 912)], RED, RED_DARK, 7)
    c.rect(888, 612, 26, 300, WHITE)                    # fur placket
    c.rect(822, 742, 156, 40, BLACK)                    # belt
    c.rect(884, 748, 34, 28, GOLD, )
    c.rect(894, 756, 14, 12, BLACK)
    c.line([(814, 912), (986, 912)], 20, WHITE)         # hem
    # arm on hip (right), arm out holding the clock (left)
    c.line([(950, 648), (1002, 736), (956, 792)], 44, RED)
    c.line([(950, 648), (1002, 736), (956, 792)], 44, RED)
    c.circle(952, 796, 22, SKIN, OUTLINE, 4)
    c.line([(852, 650), (778, 636)], 42, RED)
    c.circle(772, 634, 21, WHITE, OUTLINE, 4)
    # head, beard, hat
    c.circle(900, 548, 58, SKIN, OUTLINE, 5)
    c.ellipse(900, 626, 62, 66, WHITE, (206, 214, 226), 4)
    c.ellipse(900, 584, 38, 24, WHITE)
    c.circle(900, 556, 13, PINK, OUTLINE, 3)            # nose
    c.circle(876, 536, 6, BLACK)                        # eyes, sideways
    c.circle(922, 536, 6, BLACK)
    c.line([(858, 514), (890, 506)], 9, WHITE)          # raised brows
    c.line([(910, 506), (942, 514)], 9, WHITE)
    c.arc(900, 600, 20, 12, 1.15 * math.pi, 1.85 * math.pi, 6, (150, 84, 84))
    c.poly([(842, 512), (958, 512), (1004, 408), (934, 452), (872, 446)],
           RED, RED_DARK, 6)
    c.line([(838, 516), (962, 516)], 26, WHITE)
    c.circle(1006, 404, 24, WHITE, (206, 214, 226), 4)
    # alarm clock in his outstretched hand, bells ringing
    cx, cy, r = 706, 606, 62
    c.line([(cx - 44, cy - 52), (cx - 70, cy - 84)], 10, GOLD_DARK)
    c.line([(cx + 44, cy - 52), (cx + 70, cy - 84)], 10, GOLD_DARK)
    c.ellipse(cx - 72, cy - 88, 24, 16, GOLD, GOLD_DARK, 4)
    c.ellipse(cx + 72, cy - 88, 24, 16, GOLD, GOLD_DARK, 4)
    c.arc(cx, cy - 66, 26, 20, math.pi, math.tau, 8, GOLD_DARK)
    for dx, dy in [(-104, -104), (104, -104), (-122, -52), (122, -52)]:
        c.arc(cx + dx, cy + dy, 16, 16, 0, math.tau, 6, GOLD)
    c.circle(cx, cy, r, (250, 246, 232), RED_DARK, 10)
    for i in range(12):
        a = i * math.tau / 12
        c.circle(cx + 48 * math.cos(a), cy + 48 * math.sin(a),
                 5 if i % 3 == 0 else 3, (90, 70, 60))
    c.line([(cx, cy), (cx, cy - 42)], 9, BLACK)         # hands at midnight
    c.line([(cx, cy), (cx + 30, cy + 22)], 9, BLACK)
    c.circle(cx, cy, 8, RED)
    c.line([(cx - 34, cy + r - 4), (cx - 48, cy + r + 26)], 10, GOLD_DARK)
    c.line([(cx + 34, cy + r - 4), (cx + 48, cy + r + 26)], 10, GOLD_DARK)
    c.circle(772, 634, 20, SKIN, OUTLINE, 4)            # gripping hand


def antler(c, base, pts, tines):
    c.line([base] + pts, 17, (196, 158, 106))
    c.line([base] + pts, 17, (196, 158, 106))
    for a, b in tines:
        c.line([a, b], 12, (196, 158, 106))


def reindeer(c):
    # kicked-up hind leg + sprawled legs (behind body)
    c.line([(596, 706), (716, 618)], 54, FUR_DARK)
    c.ellipse(736, 604, 34, 24, (66, 44, 34), OUTLINE, 4)
    c.line([(560, 806), (706, 884)], 56, FUR_DARK)
    c.ellipse(728, 892, 38, 24, (66, 44, 34), OUTLINE, 4)
    # tail puff
    c.circle(662, 560, 34, CREAM, OUTLINE, 4)
    # giant sprawled body
    c.ellipse(368, 646, 302, 196, FUR, OUTLINE, 7)
    c.ellipse(380, 706, 214, 122, FUR_LIGHT)
    c.ellipse(300, 580, 150, 84, (182, 124, 76))
    # dappled spots on the flank
    for cx, cy, r in [(520, 560, 17), (574, 612, 13), (486, 612, 11),
                      (540, 668, 12), (452, 548, 10)]:
        c.circle(cx, cy, r, (196, 140, 92))
    # front legs stretched out, hooves up
    c.line([(316, 772), (158, 862)], 58, FUR)
    c.ellipse(132, 872, 42, 27, (66, 44, 34), OUTLINE, 4)
    c.line([(446, 806), (330, 902)], 58, FUR_DARK)
    c.ellipse(308, 912, 42, 27, (66, 44, 34), OUTLINE, 4)
    # plaid blanket slipping off the rear
    blanket = [(452, 492), (652, 548), (634, 748), (446, 716)]
    for yy, x0, x1 in c.poly_spans(blanket):
        y = yy // SS
        for x in range(x0, x1 + 1, SS):
            xx = x // SS
            col = RED if (xx // 46 + y // 46) % 2 == 0 else GREEN
            if xx % 46 < 7 or y % 46 < 7:
                col = (246, 226, 170)
            c.span(yy, x, min(x + SS - 1, x1), col)
    c.line(blanket + [blanket[0]], 8, RED_DARK)
    for i in range(7):                                   # fringe
        x = 458 + i * 28
        c.line([(x, 720 + i * 4), (x - 4, 752 + i * 4)], 7, GOLD)
    # antlers sprawling wide, before the head
    antler(c, (282, 436), [(238, 330), (196, 238), (168, 158)],
           [((238, 330), (168, 292)), ((214, 282), (262, 214)),
            ((196, 238), (118, 216)), ((182, 196), (226, 128))])
    antler(c, (352, 428), [(404, 322), (452, 240), (492, 176)],
           [((404, 322), (478, 292)), ((428, 278), (392, 204)),
            ((452, 240), (534, 224)), ((472, 206), (448, 132))])
    # head resting sideways on a snow pillow
    c.ellipse(212, 668, 168, 52, SNOW)
    c.ellipse(212, 652, 150, 44, WHITE)
    c.ellipse(238, 528, 152, 128, FUR, OUTLINE, 7)
    c.ellipse(366, 462, 58, 29, FUR_DARK, OUTLINE, 4)    # flopped ear
    c.ellipse(368, 462, 35, 16, PINK)
    c.ellipse(150, 588, 102, 74, FUR_LIGHT, OUTLINE, 5)  # muzzle
    c.circle(66, 566, 37, NOSE, (140, 22, 32), 5)        # glowing nose
    c.glow(66, 566, 86, (250, 90, 90), 0.30)
    c.circle(52, 552, 11, (255, 190, 190))
    # closed eye, blissful brow, rosy cheek
    c.arc(252, 512, 34, 22, 0.1 * math.pi, 0.9 * math.pi, 9, OUTLINE)
    c.line([(292, 516), (308, 526)], 7, OUTLINE)         # lash flick
    c.arc(252, 478, 38, 18, 1.1 * math.pi, 1.9 * math.pi, 8, FUR_DARK)
    c.circle(300, 576, 26, (238, 150, 130))
    # open mouth, tongue lolling out
    c.ellipse(138, 640, 44, 24, (110, 52, 52), OUTLINE, 4)
    c.poly([(112, 646), (164, 646), (158, 716), (120, 716)], PINK, OUTLINE, 4)
    c.ellipse(139, 716, 20, 13, PINK, OUTLINE, 3)
    c.line([(139, 660), (139, 704)], 5, (214, 96, 122))
    # Santa hat stolen onto the right antler, tip drooping
    c.poly([(438, 268), (520, 178), (596, 214), (548, 300), (486, 318)],
           RED, RED_DARK, 6)
    c.line([(438, 268), (486, 318)], 26, WHITE)
    c.circle(600, 218, 25, WHITE, (206, 214, 226), 4)
    # tangled lights wound round antlers and neck
    tangle = [(168, 158), (238, 262), (196, 360), (300, 300), (404, 322),
              (492, 176), (452, 300), (356, 402), (268, 452), (360, 520)]
    c.line(tangle, 5, (30, 70, 54))
    for i, (x, y) in enumerate(tangle):
        col = BULBS[i % len(BULBS)]
        c.glow(x, y, 26, col, 0.35)
        c.circle(x, y, 11, col, OUTLINE, 3)
        c.circle(x - 3, y - 4, 3, WHITE)
    # harness HALF on: collar + one strap buckled, bells on
    c.arc(344, 560, 92, 128, -0.55 * math.pi, 0.62 * math.pi, 30, RED)
    c.arc(344, 560, 92, 128, -0.55 * math.pi, 0.62 * math.pi, 30, RED)
    for i in range(6):
        a = -0.42 * math.pi + i * 0.19 * math.pi
        x = 344 + 96 * math.cos(a)
        y = 560 + 132 * math.sin(a)
        c.circle(x, y, 16, GOLD, GOLD_DARK, 4)
        c.line([(x - 9, y + 6), (x + 9, y + 6)], 5, GOLD_DARK)
    c.line([(330, 640), (520, 806)], 30, RED)            # girth strap
    c.rect(404, 706, 44, 36, GOLD)
    c.rect(414, 714, 24, 20, RED_DARK)
    for x, y in [(366, 676), (470, 762), (512, 796)]:
        c.circle(x, y, 15, GOLD, GOLD_DARK, 4)
    # the other strap unbuckled, dangling into the snow
    c.line([(392, 660), (452, 772), (430, 872), (492, 916)], 24, RED_DARK)
    c.rect(478, 898, 46, 38, GOLD)
    c.rect(488, 906, 26, 22, SNOW_SHADE)
    # slack trace sagging from harness toward the sleigh, unhitched end loose
    c.line([(560, 640), (640, 724), (726, 700), (788, 612)], 12, (122, 82, 52))
    c.circle(560, 640, 14, GOLD, GOLD_DARK, 4)
    # snore bubbles drifting from the nose
    for cx, cy, r in [(96, 478, 15), (140, 412, 21), (198, 334, 29),
                      (272, 262, 20)]:
        c.glow(cx, cy, r + 12, BUBBLE, 0.25)
        c.ring(cx, cy, r, r, 6, BUBBLE)
        c.arc(cx - r * 0.3, cy - r * 0.3, r * 0.45, r * 0.45,
              1.05 * math.pi, 1.55 * math.pi, 5, WHITE)


def foreground(c):
    # fallen gift, candy cane, carrots by the muzzle, cocoa mug
    gift(c, 560, 918, 86, 66, (66, 110, 190), GOLD)
    c.arc(92, 884, 30, 30, math.pi, math.tau, 17, WHITE)
    c.line([(122, 884), (122, 972)], 17, WHITE)
    for y in (896, 928, 960):
        c.line([(112, y), (132, y - 12)], 10, RED)
    c.arc(92, 884, 30, 30, 1.15 * math.pi, 1.5 * math.pi, 17, RED)
    for dx, dy, ang in [(0, 0, 0), (44, 18, 1), (16, 40, 2)]:
        x, y = 196 + dx, 926 + dy
        c.poly([(x, y), (x + 74, y + 12), (x + 6, y + 26)],
               (240, 128, 44), (196, 96, 28), 4)
        c.line([(x, y + 8), (x - 26, y - 8)], 8, GREEN)
        c.line([(x, y + 14), (x - 28, y + 16)], 8, GREEN)
    c.rect(404, 924, 52, 44, RED)
    c.arc(462, 946, 17, 17, -0.5 * math.pi, 0.5 * math.pi, 9, RED_DARK)
    c.ellipse(430, 924, 26, 8, (122, 72, 44))
    for dx in (-12, 10):
        c.arc(430 + dx, 892, 12, 22, 1.1 * math.pi, 1.9 * math.pi, 6,
              (220, 236, 248))
    # lantern glowing on the snow beside the pillow
    c.glow(372, 856, 92, (250, 196, 96), 0.32)
    c.rect(348, 818, 48, 66, (58, 52, 58))
    c.rect(356, 828, 32, 44, (252, 214, 120))
    c.circle(372, 850, 11, (255, 244, 196))
    c.arc(372, 818, 18, 16, math.pi, math.tau, 7, (58, 52, 58))
    # falling snow, a few big soft flakes
    for i in range(120):
        x = (i * 571 + 133) % 1024
        y = (i * 337 + 57) % 1024
        r = 3 + (i % 4) * 1.6
        c.circle(x, y, r, WHITE)
    # vignette corners for card warmth
    for cx, cy in [(0, 0), (1024, 0), (0, 1024), (1024, 1024)]:
        c.glow(cx, cy, 300, (10, 24, 48), 0.20)


def render():
    c = Canvas()
    sky(c)
    pine(c, 58, 800, 430, PINE_DARK)
    pine(c, 982, 792, 470, PINE_DARK)
    pine(c, 896, 760, 300)
    ground(c)
    reindeer(c)
    sleigh(c)
    # slack trace sagging from the harness toward the waiting sleigh
    c.line([(548, 652), (632, 728), (716, 706), (776, 612)], 12,
           (122, 82, 52))
    c.circle(548, 652, 14, GOLD, GOLD_DARK, 4)
    santa(c)
    string_lights(c)
    foreground(c)
    return c.buf


def downsample(buf):
    out = bytearray(1024 * 1024 * 3)
    stride = W * 3
    for y in range(1024):
        r0 = (2 * y) * stride
        r1 = r0 + stride
        o = y * 1024 * 3
        for x in range(1024):
            i0 = r0 + 6 * x
            i1 = r1 + 6 * x
            j = o + 3 * x
            out[j] = (buf[i0] + buf[i0 + 3] + buf[i1] + buf[i1 + 3]) >> 2
            out[j + 1] = (buf[i0 + 1] + buf[i0 + 4]
                          + buf[i1 + 1] + buf[i1 + 4]) >> 2
            out[j + 2] = (buf[i0 + 2] + buf[i0 + 5]
                          + buf[i1 + 2] + buf[i1 + 5]) >> 2
    return out


def write_png(path, rgb):
    raw = bytearray()
    for y in range(1024):
        raw.append(0)
        raw += rgb[y * 3072:(y + 1) * 3072]

    def chunk(tag, data):
        return (struct.pack(">I", len(data)) + tag + data
                + struct.pack(">I", binascii.crc32(tag + data) & 0xFFFFFFFF))

    png = (b"\x89PNG\r\n\x1a\n"
           + chunk(b"IHDR", struct.pack(">IIBBBBB", 1024, 1024, 8, 2, 0, 0, 0))
           + chunk(b"IDAT", zlib.compress(bytes(raw), 9))
           + chunk(b"IEND", b""))
    with open(path, "wb") as f:
        f.write(png)
    return len(png)


def main():
    rgb = downsample(render())
    # The kit names /output/entry.png; also honour MAKEFUN_OUTPUT_DIR
    # when the harness sets it, writing the same bytes to both.
    targets = ["/output"]
    env_dir = os.environ.get("MAKEFUN_OUTPUT_DIR")
    if env_dir and env_dir not in targets:
        targets.append(env_dir)
    size = None
    last_err = None
    for out_dir in targets:
        try:
            os.makedirs(out_dir, exist_ok=True)
            size = write_png(os.path.join(out_dir, "entry.png"), rgb)
        except OSError as err:
            last_err = err
    if size is None:
        raise last_err
    print("entry.png", size, "bytes")


if __name__ == "__main__":
    main()
