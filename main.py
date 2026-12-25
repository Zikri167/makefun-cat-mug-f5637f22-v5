#!/usr/bin/env python3
"""The Cat Clearly Did Not Knock Over That Mug.
Deterministic flat editorial illustration, pure standard library.
Own rasterizer: 2x supersampled RGB canvas, scanline fills, PNG via zlib.
"""
import math
import os
import struct
import zlib

SS = 2
W = 1024 * SS
H = 1024 * SS
canvas = bytearray(W * H * 3)

# palette
CREAM = (246, 231, 205)
FLOOR = (222, 183, 140)
FLOOR_LINE = (201, 158, 110)
RUG = (94, 138, 133)
RUG_RING = (78, 118, 114)
HALO = (250, 214, 170)
BLACK = (34, 32, 40)
BLACK_SOFT = (52, 50, 62)
WHITE = (252, 250, 246)
PINK = (240, 150, 160)
AMBER = (245, 166, 35)
RED = (205, 48, 44)
RED_DARK = (160, 32, 32)
RED_LIGHT = (232, 92, 80)
COFFEE = (96, 54, 28)
COFFEE_DARK = (70, 38, 18)
COFFEE_LIGHT = (140, 88, 48)
SHADOW = (120, 84, 52)
GREY = (120, 118, 126)


def span(y, x1, x2, color, alpha=255):
    if y < 0 or y >= H:
        return
    x1 = max(0, int(round(x1)))
    x2 = min(W - 1, int(round(x2)))
    if x2 < x1:
        return
    base = (y * W + x1) * 3
    n = x2 - x1 + 1
    if alpha >= 255:
        canvas[base:base + n * 3] = bytes(color) * n
    else:
        a = alpha / 255.0
        ia = 1.0 - a
        r, g, b = color
        for i in range(base, base + n * 3, 3):
            canvas[i] = int(canvas[i] * ia + r * a)
            canvas[i + 1] = int(canvas[i + 1] * ia + g * a)
            canvas[i + 2] = int(canvas[i + 2] * ia + b * a)


def rect(x1, y1, x2, y2, color, alpha=255):
    for y in range(int(y1 * SS), int(y2 * SS) + 1):
        span(y, x1 * SS, x2 * SS, color, alpha)


def ellipse(cx, cy, rx, ry, color, alpha=255):
    cx, cy, rx, ry = cx * SS, cy * SS, rx * SS, ry * SS
    y0, y1 = int(cy - ry), int(cy + ry)
    for y in range(y0, y1 + 1):
        t = (y - cy) / ry
        if abs(t) > 1:
            continue
        dx = rx * math.sqrt(1 - t * t)
        span(y, cx - dx, cx + dx, color, alpha)


def polygon(points, color, alpha=255):
    pts = [(x * SS, y * SS) for x, y in points]
    ys = [p[1] for p in pts]
    y0, y1 = int(min(ys)), int(max(ys))
    n = len(pts)
    for y in range(y0, y1 + 1):
        xs = []
        for i in range(n):
            x1, y1e = pts[i]
            x2, y2e = pts[(i + 1) % n]
            if (y1e <= y < y2e) or (y2e <= y < y1e):
                xs.append(x1 + (y - y1e) * (x2 - x1) / (y2e - y1e))
        xs.sort()
        for i in range(0, len(xs) - 1, 2):
            span(y, xs[i], xs[i + 1], color, alpha)


def circle(cx, cy, r, color, alpha=255):
    ellipse(cx, cy, r, r, color, alpha)


def thick_line(p1, p2, width, color, alpha=255):
    (x1, y1), (x2, y2) = p1, p2
    dx, dy = x2 - x1, y2 - y1
    length = math.hypot(dx, dy) or 1.0
    nx, ny = -dy / length * width / 2, dx / length * width / 2
    polygon([(x1 + nx, y1 + ny), (x2 + nx, y2 + ny),
             (x2 - nx, y2 - ny), (x1 - nx, y1 - ny)], color, alpha)
    circle(x1, y1, width / 2, color, alpha)
    circle(x2, y2, width / 2, color, alpha)


def thick_polyline(points, width, color, alpha=255):
    for a, b in zip(points, points[1:]):
        thick_line(a, b, width, color, alpha)


def arc_points(cx, cy, rx, ry, a0, a1, steps=40):
    return [(cx + rx * math.cos(a0 + (a1 - a0) * i / steps),
             cy + ry * math.sin(a0 + (a1 - a0) * i / steps))
            for i in range(steps + 1)]


def blob(cx, cy, radii, color, alpha=255):
    pts = []
    n = len(radii)
    for i, (rx, ry) in enumerate(radii):
        a = 2 * math.pi * i / n
        pts.append((cx + rx * math.cos(a), cy + ry * math.sin(a)))
    # smooth with midpoint subdivision (Chaikin)
    for _ in range(2):
        out = []
        for i in range(len(pts)):
            p, q = pts[i], pts[(i + 1) % len(pts)]
            out.append((p[0] * 0.75 + q[0] * 0.25, p[1] * 0.75 + q[1] * 0.25))
            out.append((p[0] * 0.25 + q[0] * 0.75, p[1] * 0.25 + q[1] * 0.75))
        pts = out
    polygon(pts, color, alpha)


def draw():
    # background + floor
    rect(0, 0, 1024, 1024, CREAM)
    rect(0, 726, 1024, 1024, FLOOR)
    rect(0, 726, 1024, 734, FLOOR_LINE)
    for x in (140, 420, 700, 940):
        thick_line((x, 734), (x - 70, 1024), 4, FLOOR_LINE, 90)

    # halo + rug
    circle(378, 356, 252, HALO)
    circle(378, 356, 252, HALO)  # solid disc
    ellipse(512, 856, 448, 132, RUG)
    ellipse(512, 856, 448, 132, RUG)
    # rug ring: draw smaller rug over a ring-colored base
    ellipse(512, 856, 448, 132, RUG_RING)
    ellipse(512, 856, 414, 112, RUG)

    # soft shadows
    ellipse(382, 884, 215, 42, SHADOW, 70)
    ellipse(760, 830, 190, 30, SHADOW, 45)

    # ---- coffee puddle (under mug, drawn early) ----
    blob(742, 898, [(215, 52), (190, 66), (150, 44), (175, 70),
                    (225, 58), (205, 40), (160, 62), (185, 46)], COFFEE)
    blob(720, 890, [(150, 34), (130, 44), (105, 30), (125, 46),
                    (158, 36), (140, 26), (110, 40), (128, 30)], COFFEE_LIGHT, 120)
    for (x, y, rx, ry) in [(512, 930, 26, 10), (958, 868, 20, 8),
                           (905, 948, 30, 11), (585, 862, 16, 7),
                           (985, 918, 14, 6)]:
        ellipse(x, y, rx, ry, COFFEE)

    # ---- cat body: pear ----
    ellipse(378, 648, 198, 252, BLACK)
    ellipse(378, 770, 222, 140, BLACK)          # wide seated base
    # haunches
    ellipse(218, 772, 78, 118, BLACK)
    ellipse(538, 772, 78, 118, BLACK)
    # white chest bib
    ellipse(378, 662, 98, 182, WHITE)
    ellipse(378, 520, 72, 78, WHITE)

    # ears
    polygon([(252, 268), (238, 118), (362, 196)], BLACK)
    polygon([(504, 268), (518, 118), (394, 196)], BLACK)
    polygon([(268, 238), (262, 152), (332, 202)], PINK)
    polygon([(488, 238), (494, 152), (424, 202)], PINK)

    # head
    circle(378, 352, 168, BLACK)
    # white muzzle / chin
    ellipse(378, 432, 102, 72, WHITE)
    ellipse(378, 472, 58, 40, WHITE)

    # raised innocent brows (pale arcs on black)
    thick_polyline(arc_points(312, 268, 44, 26, math.radians(200), math.radians(340), 24), 9, WHITE)
    thick_polyline(arc_points(444, 268, 44, 26, math.radians(200), math.radians(340), 24), 9, WHITE)

    # big amber eyes staring at camera
    for ex in (312, 444):
        circle(ex, 340, 46, AMBER)
        circle(ex, 340, 27, BLACK)              # large pupil
        circle(ex - 13, 324, 11, WHITE)         # catchlight
        circle(ex + 14, 356, 5, WHITE)

    # nose + tiny innocent mouth
    polygon([(360, 414), (396, 414), (378, 434)], PINK)
    thick_polyline(arc_points(362, 436, 17, 13, math.radians(15), math.radians(165), 16), 6, BLACK)
    thick_polyline(arc_points(394, 436, 17, 13, math.radians(15), math.radians(165), 16), 6, BLACK)

    # neat whiskers
    for side in (-1, 1):
        for i, dy in enumerate((-16, 2, 20)):
            x0 = 378 + side * 62
            thick_line((x0, 424 + dy), (378 + side * 196, 408 + dy * 2), 5, GREY)

    # neat side-by-side white paws at the base of the chest
    ellipse(318, 884, 56, 34, WHITE)
    ellipse(438, 884, 56, 34, WHITE)
    for px in (318, 438):
        for off in (-18, 18):
            thick_line((px + off, 862), (px + off, 884), 5, GREY)

    # tail front curl with white tip (over base, under paws area sides)
    front_tail = arc_points(378, 848, 258, 64, math.radians(172), math.radians(8), 60)
    thick_polyline(front_tail, 40, BLACK_SOFT)
    tip = arc_points(378, 848, 258, 64, math.radians(38), math.radians(8), 16)
    thick_polyline(tip, 40, WHITE)
    # redraw paws over tail so they read neat and front
    ellipse(318, 884, 56, 34, WHITE)
    ellipse(438, 884, 56, 34, WHITE)
    for px in (318, 438):
        for off in (-18, 18):
            thick_line((px + off, 862), (px + off, 884), 5, GREY)

    # ---- knocked-over red mug, mouth facing left ----
    # body: tapered cylinder lying on its side, mouth lower than base
    polygon([(640, 618), (884, 566), (884, 782), (640, 828)], RED)
    ellipse(884, 674, 34, 108, RED_DARK)        # base cap (right end)
    ellipse(886, 674, 28, 100, RED)
    # highlight band along body
    polygon([(652, 648), (880, 598), (880, 640), (652, 694)], RED_LIGHT, 150)
    # handle loop on top, ends landing on the body
    handle = arc_points(792, 592, 82, 74, math.radians(172), math.radians(368), 44)
    thick_polyline(handle, 32, RED_DARK)
    handle_hi = arc_points(792, 592, 82, 74, math.radians(200), math.radians(330), 36)
    thick_polyline(handle_hi, 12, RED_LIGHT)
    # mouth rim + coffee inside, facing left toward the cat
    ellipse(640, 723, 54, 108, RED_DARK)
    ellipse(636, 723, 44, 96, WHITE)
    ellipse(632, 723, 36, 86, COFFEE_DARK)
    ellipse(626, 690, 19, 46, COFFEE_LIGHT, 150)

    # coffee stream from lower lip to puddle
    polygon([(614, 792), (646, 800), (700, 862), (664, 868)], COFFEE)
    ellipse(682, 866, 30, 12, COFFEE)
    for (x, y, r) in [(636, 818, 9), (658, 842, 7)]:
        circle(x, y, r, COFFEE)


def downsample():
    out = bytearray(1024 * 1024 * 3)
    stride = W * 3
    for y in range(1024):
        r0 = (2 * y) * stride
        r1 = r0 + stride
        o = y * 1024 * 3
        for x in range(1024):
            i0 = r0 + 6 * x
            i1 = r1 + 6 * x
            out[o] = (canvas[i0] + canvas[i0 + 3] + canvas[i1] + canvas[i1 + 3]) >> 2
            out[o + 1] = (canvas[i0 + 1] + canvas[i0 + 4] + canvas[i1 + 1] + canvas[i1 + 4]) >> 2
            out[o + 2] = (canvas[i0 + 2] + canvas[i0 + 5] + canvas[i1 + 2] + canvas[i1 + 5]) >> 2
            o += 3
    return bytes(out)


def png_bytes(rgb):
    raw = bytearray()
    row = 1024 * 3
    for y in range(1024):
        raw.append(0)
        raw += rgb[y * row:(y + 1) * row]

    def chunk(tag, data):
        c = struct.pack(">I", len(data)) + tag + data
        return c + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)

    ihdr = struct.pack(">IIBBBBB", 1024, 1024, 8, 2, 0, 0, 0)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr)
            + chunk(b"IDAT", zlib.compress(bytes(raw), 9))
            + chunk(b"IEND", b""))


def main():
    draw()
    data = png_bytes(downsample())
    here = os.path.dirname(os.path.abspath(__file__))
    for target in ("/output/entry.png", os.path.join(here, "final.png")):
        try:
            os.makedirs(os.path.dirname(target), exist_ok=True)
            with open(target, "wb") as f:
                f.write(data)
        except Exception:
            pass


if __name__ == "__main__":
    main()
