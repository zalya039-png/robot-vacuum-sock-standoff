#!/usr/bin/env python3
"""Wordless Standoff: Robot Vacuum vs. One Stubborn Sock.

A single wordless cartoon drawn entirely with Python's standard library.
Writes entry.png (1024x1024) to $MAKEFUN_OUTPUT_DIR, /output, or ./output.
"""
import math
import os
import struct
import zlib

SS = 2                      # supersampling factor for smooth edges
W = H = 1024
SW, SH = W * SS, H * SS

# palette
INK = (38, 30, 34)
WALL_TOP = (250, 231, 199)
WALL_BOT = (243, 205, 160)
FLOOR = (176, 116, 72)
FLOOR_D = (146, 90, 54)
RUG_D = (122, 44, 40)
RUG = (178, 66, 52)
RUG_L = (196, 84, 60)
CREAM = (252, 240, 214)
TEAL = (24, 96, 104)
TEAL_L = (44, 140, 146)
CHAR = (34, 42, 50)
RED = (208, 48, 48)
BROWN = (122, 74, 40)
BROWN_D = (88, 50, 28)
TAN = (214, 164, 104)
AMBER = (255, 176, 64)
DUST = (246, 226, 190)


class Canvas:
    def __init__(self):
        self.buf = bytearray(SW * SH * 3)

    def span(self, y, x1, x2, color, alpha=1.0):
        if y < 0 or y >= SH:
            return
        x1 = max(0, int(x1)); x2 = min(SW - 1, int(x2))
        if x2 < x1:
            return
        base = (y * SW + x1) * 3
        n = x2 - x1 + 1
        if alpha >= 1.0:
            self.buf[base:base + n * 3] = bytes(color) * n
        else:
            r, g, b = color
            ia = 1.0 - alpha
            buf = self.buf
            for i in range(base, base + n * 3, 3):
                buf[i] = int(r * alpha + buf[i] * ia)
                buf[i + 1] = int(g * alpha + buf[i + 1] * ia)
                buf[i + 2] = int(b * alpha + buf[i + 2] * ia)

    def rect(self, x, y, w, h, color, alpha=1.0):
        for yy in range(int(y * SS), int((y + h) * SS)):
            self.span(yy, x * SS, (x + w) * SS - 1, color, alpha)

    def ellipse(self, cx, cy, rx, ry, color, alpha=1.0):
        y0, y1 = int((cy - ry) * SS), int((cy + ry) * SS)
        for yy in range(y0, y1 + 1):
            t = ((yy / SS) - cy) / ry
            if abs(t) > 1:
                continue
            dx = rx * math.sqrt(1 - t * t)
            self.span(yy, (cx - dx) * SS, (cx + dx) * SS, color, alpha)

    def circle(self, cx, cy, r, color, alpha=1.0):
        self.ellipse(cx, cy, r, r, color, alpha)

    def polygon(self, pts, color, alpha=1.0):
        ys = [p[1] for p in pts]
        y0, y1 = int(min(ys) * SS), int(max(ys) * SS)
        n = len(pts)
        for yy in range(y0, y1 + 1):
            y = yy / SS
            xs = []
            for i in range(n):
                x1, y1p = pts[i]
                x2, y2p = pts[(i + 1) % n]
                if (y1p <= y < y2p) or (y2p <= y < y1p):
                    xs.append(x1 + (y - y1p) * (x2 - x1) / (y2p - y1p))
            xs.sort()
            for i in range(0, len(xs) - 1, 2):
                self.span(yy, xs[i] * SS, xs[i + 1] * SS, color, alpha)

    def line(self, x1, y1, x2, y2, width, color, alpha=1.0):
        dist = math.hypot(x2 - x1, y2 - y1)
        steps = max(1, int(dist * SS / max(1.0, width * SS * 0.35)))
        for i in range(steps + 1):
            t = i / steps
            self.circle(x1 + (x2 - x1) * t, y1 + (y2 - y1) * t,
                        width / 2, color, alpha)

    def polyline(self, pts, width, color, alpha=1.0, close=False):
        seq = list(pts) + ([pts[0]] if close else [])
        for a, b in zip(seq, seq[1:]):
            self.line(a[0], a[1], b[0], b[1], width, color, alpha)

    def rot_ellipse(self, cx, cy, rx, ry, deg, color, alpha=1.0):
        a = math.radians(deg)
        pts = []
        for i in range(56):
            t = 2 * math.pi * i / 56
            ex, ey = rx * math.cos(t), ry * math.sin(t)
            pts.append((cx + ex * math.cos(a) - ey * math.sin(a),
                        cy + ex * math.sin(a) + ey * math.cos(a)))
        self.polygon(pts, color, alpha)

    def arc(self, cx, cy, rx, ry, a0, a1, width, color, alpha=1.0):
        steps = max(8, int(abs(a1 - a0) * max(rx, ry) / 4))
        prev = None
        for i in range(steps + 1):
            t = math.radians(a0 + (a1 - a0) * i / steps)
            p = (cx + rx * math.cos(t), cy + ry * math.sin(t))
            if prev:
                self.line(prev[0], prev[1], p[0], p[1], width, color, alpha)
            prev = p

    def outlined_ellipse(self, cx, cy, rx, ry, fill, ow=7):
        self.ellipse(cx, cy, rx + ow, ry + ow, INK)
        self.ellipse(cx, cy, rx, ry, fill)

    def outlined_circle(self, cx, cy, r, fill, ow=6):
        self.outlined_ellipse(cx, cy, r, r, fill, ow)


def lerp(a, b, t):
    return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))


def draw_room(c):
    # wall gradient
    for y in range(0, 565, 4):
        c.rect(0, y, W, 4, lerp(WALL_TOP, WALL_BOT, y / 565))
    # sun rays slanting from the window
    for pts in [[(420, 320), (560, 320), (760, 700), (560, 700)],
                [(580, 320), (650, 320), (920, 660), (800, 700)]]:
        c.polygon(pts, (255, 226, 160), alpha=0.35)
    # window, centre top: sunset over little hills
    c.rect(392, 52, 240, 282, BROWN_D)
    c.rect(406, 66, 212, 254, (255, 196, 110))
    for y in range(66, 320, 4):
        c.rect(406, y, 212, 4, lerp((255, 214, 140), (250, 150, 92),
                                   (y - 66) / 254))
    c.circle(512, 215, 52, (255, 236, 170))
    c.polygon([(406, 320), (406, 268), (480, 238), (545, 282), (618, 252),
               (618, 320)], (176, 96, 70))
    c.rect(504, 66, 16, 254, BROWN_D)
    c.rect(406, 184, 212, 14, BROWN_D)
    c.rect(380, 330, 264, 18, BROWN)
    # little cactus picture on the left wall (western flavour, no words)
    c.rect(84, 96, 128, 160, BROWN_D)
    c.rect(96, 108, 104, 136, (252, 238, 205))
    c.line(148, 232, 148, 150, 26, (62, 140, 92))
    c.line(148, 188, 122, 188, 18, (62, 140, 92))
    c.line(122, 188, 122, 162, 18, (62, 140, 92))
    c.line(148, 176, 176, 176, 18, (62, 140, 92))
    c.line(176, 176, 176, 148, 18, (62, 140, 92))
    c.circle(148, 140, 9, RED)
    c.arc(902, 196, 46, 58, -215, 35, 17, BROWN_D)
    c.arc(902, 196, 46, 58, -215, 35, 9, TAN)
    for ang in (-190, -140, -90, -40, 10):
        t = math.radians(ang)
        c.circle(902 + 46 * math.cos(t), 196 + 58 * math.sin(t), 5, INK)
    # baseboard + wooden floor
    c.rect(0, 548, W, 22, (238, 214, 176))
    c.rect(0, 570, W, H - 570, FLOOR)
    for i, y in enumerate(range(600, H, 56)):
        c.rect(0, y, W, 5, FLOOR_D)
        for x in range((i * 173) % 340, W, 340):
            c.rect(x, y - 51, 5, 51, FLOOR_D)
    c.rect(0, 566, W, 6, INK)


def draw_rug(c):
    cx, cy = 512, 716
    c.ellipse(cx, cy + 10, 452, 218, (90, 52, 40), alpha=0.55)
    c.outlined_ellipse(cx, cy, 446, 212, RUG_D, ow=8)
    c.ellipse(cx, cy, 424, 195, RUG)
    c.ellipse(cx, cy, 392, 172, CREAM)
    c.ellipse(cx, cy, 378, 161, RUG_L)
    c.ellipse(cx, cy, 300, 120, RUG)
    # diamond motifs around the border ring
    for i in range(18):
        t = 2 * math.pi * i / 18
        x, y = cx + 408 * math.cos(t), cy + 184 * math.sin(t)
        if y > cy + 150 and abs(x - cx) < 120:
            continue
        c.polygon([(x, y - 13), (x + 11, y), (x, y + 13), (x - 11, y)], CREAM)
    # the duel line down the middle of the arena
    for y in range(580, 856, 44):
        c.line(512, y, 512, y + 24, 7, CREAM, alpha=0.85)


def dust_puff(c, cx, cy, r):
    for dx, dy, rr in [(-r * .7, r * .25, r * .62), (0, 0, r),
                       (r * .7, r * .25, r * .62), (0, r * .4, r * .8)]:
        c.circle(cx + dx, cy + dy, rr + 4, (206, 176, 138))
    for dx, dy, rr in [(-r * .7, r * .25, r * .62), (0, 0, r),
                       (r * .7, r * .25, r * .62), (0, r * .4, r * .8)]:
        c.circle(cx + dx, cy + dy, rr, DUST)


def draw_vacuum(c):
    # long dramatic shadow stretching away from the window light
    c.polygon([(150, 800), (420, 800), (300, 905), (60, 905)],
              (90, 40, 36), alpha=0.45)
    dust_puff(c, 92, 742, 34)
    dust_puff(c, 130, 786, 26)
    # wheels peeking under the body
    for x in (196, 382):
        c.outlined_ellipse(x, 792, 34, 26, CHAR, ow=6)
        c.circle(x, 792, 11, TAN)
    # body: dark side band, teal top deck
    c.outlined_ellipse(288, 688, 198, 122, CHAR, ow=9)
    c.ellipse(288, 664, 188, 112, TEAL)
    c.ellipse(288, 648, 162, 92, TEAL_L)
    c.ellipse(288, 640, 118, 64, TEAL)
    # front bumper arc + glowing sensor dots facing the sock
    c.arc(288, 672, 186, 112, -38, 52, 13, INK)
    for ang in (-24, -6, 12, 30):
        t = math.radians(ang)
        c.circle(288 + 172 * math.cos(t), 672 + 100 * math.sin(t), 9, AMBER)
    # deck details: power button + seam, so the top reads as a machine
    c.outlined_circle(368, 622, 17, CHAR, ow=5)
    c.circle(368, 622, 7, AMBER)
    c.arc(288, 648, 140, 78, 150, 330, 6, TEAL, alpha=0.8)
    # lidar turret with one furious red eye, glaring right
    c.outlined_circle(196, 584, 54, CHAR, ow=7)
    c.circle(196, 584, 40, TEAL)
    c.ellipse(212, 586, 25, 15, RED)
    c.circle(224, 586, 7, INK)
    c.circle(227, 581, 3, CREAM)
    c.line(180, 546, 238, 564, 11, INK)          # angry brow
    # side brush spun out like a gunslinger's hand, ready to draw
    hx, hy = 492, 738
    for ang in (-78, -46, -14, 18, 50, 82):
        t = math.radians(ang)
        c.line(hx, hy, hx + 72 * math.cos(t), hy + 72 * math.sin(t),
               13, AMBER)
        c.circle(hx + 72 * math.cos(t), hy + 72 * math.sin(t), 9, CREAM)
    c.outlined_circle(hx, hy, 22, (232, 120, 40), ow=6)
    # little cowboy hat sitting ON the deck, tipped at a menacing angle:
    # brim first, then crown and band on top of it so it reads as one hat
    c.rot_ellipse(364, 536, 122, 34, -9, INK)
    c.rot_ellipse(364, 532, 114, 29, -9, BROWN)
    crown = [(302, 528), (316, 444), (356, 420), (412, 432), (430, 520)]
    c.polyline(crown, 12, INK, close=True)
    c.polygon(crown, BROWN)
    c.polygon([(310, 496), (426, 488), (430, 520), (302, 528)], RED)
    c.arc(364, 438, 34, 14, 180, 360, 9, BROWN_D)   # crown crease


SOCK = [(722, 340), (824, 340), (830, 596), (856, 646), (848, 704),
        (818, 748), (668, 748), (628, 726), (622, 686), (652, 656),
        (720, 646), (716, 556)]


def draw_sock(c):
    # long shadow + dust at its "boot"
    c.polygon([(640, 756), (850, 756), (962, 880), (760, 880)],
              (90, 40, 36), alpha=0.45)
    dust_puff(c, 884, 764, 26)
    # body: cream base, red stripes, thick outline
    c.polygon(SOCK, CREAM)
    for y in (392, 482, 572):                    # leg stripes
        c.rect(720, y, 108, 44, RED)
    for x in (688, 768):                         # foot stripes
        c.rect(x, 652, 38, 94, RED)
    c.ellipse(840, 684, 16, 36, RED)             # heel patch
    c.ellipse(642, 706, 19, 36, RED)             # toe patch
    c.polyline(SOCK, 13, INK, close=True)
    # yarn arms in front of the body: one hand hovering, ready to draw
    yarn = (168, 60, 54)
    c.line(732, 536, 682, 596, 17, yarn)
    c.line(682, 596, 628, 572, 15, yarn)
    for dx, dy in [(-30, -10), (-30, 12), (-16, 28)]:
        c.line(628, 572, 628 + dx, 572 + dy, 10, yarn)
    c.line(820, 536, 872, 596, 17, yarn)
    c.line(872, 596, 922, 578, 15, yarn)
    for dx, dy in [(28, -6), (24, 16), (10, 30)]:
        c.line(922, 578, 922 + dx, 578 + dy, 10, yarn)
    # ribbed cuff
    c.rect(708, 318, 130, 58, RED)
    c.polyline([(708, 318), (838, 318), (838, 376), (708, 376)], 12, INK,
               close=True)
    for x in range(728, 830, 20):
        c.line(x, 326, x, 368, 6, (160, 32, 36))
    # loose thread curling off the cuff
    c.arc(852, 330, 26, 20, -90, 200, 7, RED)
    c.circle(852, 306, 6, RED)
    # furious face, eyes locked left on the vacuum
    for x in (756, 798):
        c.outlined_circle(x, 452, 17, (255, 255, 255), ow=5)
        c.circle(x - 7, 454, 7, INK)
    c.line(736, 420, 772, 436, 10, INK)
    c.line(820, 420, 786, 436, 10, INK)
    c.arc(778, 512, 26, 14, 200, 340, 8, INK)    # grim mouth
    # lint dots: this sock has seen things
    for x, y in [(742, 626), (806, 618), (700, 700), (812, 724)]:
        c.circle(x, y, 5, (196, 170, 140))


def draw_tumbleweed(c):
    cx, cy, r = 545, 642, 44
    c.ellipse(cx, cy + 44, 52, 13, (90, 40, 36), alpha=0.5)
    for i in range(9):
        a = i * 40
        c.arc(cx, cy, r - (i % 3) * 9, r - ((i + 1) % 3) * 9,
              a, a + 210, 6, BROWN)
    for i, (dx, dy) in enumerate([(-30, -18), (26, -26), (34, 14),
                                  (-24, 26), (4, -36), (-38, 4)]):
        c.arc(cx + dx // 2, cy + dy // 2, r - 12, r - 16,
              i * 63, i * 63 + 190, 5, TAN)


def draw_tension(c):
    # short speed / tension strokes in the gap between the rivals
    for x, y, ln in [(478, 438, 46), (492, 478, 34), (566, 428, 42),
                     (556, 470, 30)]:
        c.line(x, y, x + ln, y, 8, INK, alpha=0.7)
    # soft dust drifting across the foreground of the arena
    for x, y, rx in [(372, 884, 58), (662, 878, 48), (516, 902, 66)]:
        c.ellipse(x, y, rx, 15, DUST, alpha=0.35)
    # a single bead of sweat on the sock: the standoff is real
    c.polygon([(700, 408), (688, 438), (712, 438)], (120, 200, 235))
    c.circle(700, 436, 12, (120, 200, 235))


def render():
    c = Canvas()
    draw_room(c)
    draw_rug(c)
    draw_vacuum(c)
    draw_sock(c)
    draw_tumbleweed(c)
    draw_tension(c)
    # downsample SS x SS -> 1024x1024
    out = bytearray(W * H * 3)
    buf = c.buf
    for y in range(H):
        r0 = (2 * y) * SW * 3
        r1 = (2 * y + 1) * SW * 3
        o = y * W * 3
        for x in range(W):
            i0 = r0 + 6 * x
            i1 = r1 + 6 * x
            out[o] = (buf[i0] + buf[i0 + 3] + buf[i1] + buf[i1 + 3]) >> 2
            out[o + 1] = (buf[i0 + 1] + buf[i0 + 4] + buf[i1 + 1]
                          + buf[i1 + 4]) >> 2
            out[o + 2] = (buf[i0 + 2] + buf[i0 + 5] + buf[i1 + 2]
                          + buf[i1 + 5]) >> 2
            o += 3
    return bytes(out)


def write_png(path, pixels):
    def chunk(tag, data):
        return (struct.pack(">I", len(data)) + tag + data
                + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF))
    raw = b"".join(b"\x00" + pixels[y * W * 3:(y + 1) * W * 3]
                   for y in range(H))
    png = (b"\x89PNG\r\n\x1a\n"
           + chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0))
           + chunk(b"IDAT", zlib.compress(raw, 9))
           + chunk(b"IEND", b""))
    with open(path, "wb") as f:
        f.write(png)


def main():
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR") or "/output"
    try:
        os.makedirs(out_dir, exist_ok=True)
    except OSError:
        out_dir = os.path.join(os.getcwd(), "output")
        os.makedirs(out_dir, exist_ok=True)
    path = os.path.join(out_dir, "entry.png")
    write_png(path, render())
    os.chmod(path, 0o644)
    print(path)


if __name__ == "__main__":
    main()
