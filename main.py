"""Cutest Dog Picture Showdown -- entry program (pass 1).

Draws one 1024x1024 PNG of a cute cartoon puppy tangled in a ball of
yarn, using only the Python standard library. The picture is painted
with a tiny hand-rolled rasterizer (circles, ellipses, polygons and
thick curves) and written out with a hand-rolled PNG encoder
(zlib + struct, no Pillow, no network). Fully deterministic: the same
bytes come out of every run.
"""

import math
import os
import struct
import zlib

W = 1024
H = 1024

# ---------------------------------------------------------------- canvas

buf = bytearray(W * H * 3)


def _idx(x, y):
    return (y * W + x) * 3


def put(x, y, c):
    """Set one opaque pixel (clipped)."""
    if 0 <= x < W and 0 <= y < H:
        i = _idx(x, y)
        buf[i] = c[0]
        buf[i + 1] = c[1]
        buf[i + 2] = c[2]


def blend(x, y, c, a):
    """Blend colour c over the pixel at (x, y) with opacity a (0..1)."""
    if a <= 0.0 or not (0 <= x < W and 0 <= y < H):
        return
    if a >= 1.0:
        put(x, y, c)
        return
    i = _idx(x, y)
    buf[i] = int(buf[i] * (1.0 - a) + c[0] * a)
    buf[i + 1] = int(buf[i + 1] * (1.0 - a) + c[1] * a)
    buf[i + 2] = int(buf[i + 2] * (1.0 - a) + c[2] * a)


def mix(c1, c2, t):
    return (
        int(c1[0] * (1.0 - t) + c2[0] * t),
        int(c1[1] * (1.0 - t) + c2[1] * t),
        int(c1[2] * (1.0 - t) + c2[2] * t),
    )


def vgrad(top, bottom):
    """Fill the whole canvas with a vertical gradient."""
    for y in range(H):
        t = y / (H - 1)
        c = mix(top, bottom, t)
        row = bytes(c) * W
        buf[y * W * 3:(y + 1) * W * 3] = row


def hspan(y, x0, x1, c, a=1.0):
    """Fill one horizontal span of a row (clipped)."""
    if y < 0 or y >= H:
        return
    x0 = max(0, int(x0))
    x1 = min(W - 1, int(x1))
    if x1 < x0:
        return
    if a >= 1.0:
        n = x1 - x0 + 1
        buf[_idx(x0, y):_idx(x0, y) + n * 3] = bytes(c) * n
    else:
        for x in range(x0, x1 + 1):
            blend(x, y, c, a)


def ellipse(cx, cy, rx, ry, c, a=1.0, shade=0.0):
    """Filled ellipse; shade darkens the colour toward the bottom."""
    dark = (int(c[0] * (1.0 - shade)), int(c[1] * (1.0 - shade)),
            int(c[2] * (1.0 - shade)))
    y0 = max(0, int(cy - ry))
    y1 = min(H - 1, int(cy + ry))
    for y in range(y0, y1 + 1):
        dy = (y - cy) / ry
        dx = math.sqrt(max(0.0, 1.0 - dy * dy)) * rx
        col = c if shade == 0.0 else mix(c, dark, max(0.0, dy) * 0.9)
        hspan(y, cx - dx, cx + dx, col, a)


def circle(cx, cy, r, c, a=1.0, shade=0.0):
    ellipse(cx, cy, r, r, c, a, shade)


def poly(points, c, a=1.0):
    """Filled polygon (even-odd scanline)."""
    ys = [p[1] for p in points]
    y0 = max(0, int(min(ys)))
    y1 = min(H - 1, int(max(ys)))
    n = len(points)
    for y in range(y0, y1 + 1):
        xs = []
        for i in range(n):
            x0, y0p = points[i]
            x1, y1p = points[(i + 1) % n]
            if (y0p <= y < y1p) or (y1p <= y < y0p):
                t = (y - y0p) / (y1p - y0p)
                xs.append(x0 + t * (x1 - x0))
        xs.sort()
        for j in range(0, len(xs) - 1, 2):
            hspan(y, xs[j], xs[j + 1], c, a)


def disc(x, y, r, c, a=1.0):
    """Small filled disc used by the thick-line sampler."""
    r = int(r)
    for yy in range(y - r, y + r + 1):
        dy = yy - y
        dx = int(math.sqrt(max(0, r * r - dy * dy)))
        hspan(yy, x - dx, x + dx, c, a)


def thick_line(x0, y0, x1, y1, w, c, a=1.0):
    steps = int(max(abs(x1 - x0), abs(y1 - y0)) * 2) + 1
    for i in range(steps + 1):
        t = i / steps
        disc(int(x0 + (x1 - x0) * t), int(y0 + (y1 - y0) * t),
             w / 2.0, c, a)


def curve(points, w, c, a=1.0):
    """Smooth-ish polyline through points, drawn thick."""
    for i in range(len(points) - 1):
        thick_line(points[i][0], points[i][1],
                   points[i + 1][0], points[i + 1][1], w, c, a)


def arc(cx, cy, rx, ry, a0, a1, w, c, a=1.0):
    pts = []
    steps = 40
    for i in range(steps + 1):
        t = a0 + (a1 - a0) * i / steps
        pts.append((cx + rx * math.cos(t), cy + ry * math.sin(t)))
    curve(pts, w, c, a)


def heart(cx, cy, s, c, a=1.0):
    circle(cx - s * 0.45, cy - s * 0.25, s * 0.55, c, a)
    circle(cx + s * 0.45, cy - s * 0.25, s * 0.55, c, a)
    poly([(cx - s * 0.95, cy - s * 0.1), (cx + s * 0.95, cy - s * 0.1),
          (cx, cy + s * 1.05)], c, a)


def sparkle(cx, cy, s, c, a=0.85):
    poly([(cx, cy - s), (cx + s * 0.28, cy - s * 0.28), (cx + s, cy),
          (cx + s * 0.28, cy + s * 0.28), (cx, cy + s),
          (cx - s * 0.28, cy + s * 0.28), (cx - s, cy),
          (cx - s * 0.28, cy - s * 0.28)], c, a)


# ---------------------------------------------------------------- palette

CREAM_TOP = (255, 228, 186)
CREAM_BOT = (255, 200, 140)
GLOW = (255, 246, 218)
FLOOR = (232, 166, 108)
FLOOR_LINE = (205, 138, 82)
RUG = (247, 186, 140)
RUG_IN = (250, 206, 162)
FUR = (242, 193, 132)
FUR_DARK = (214, 158, 96)
EAR = (176, 122, 69)
EAR_IN = (205, 150, 95)
BELLY = (251, 227, 184)
YARN = (232, 93, 74)
YARN_DARK = (198, 66, 51)
YARN_LIGHT = (244, 141, 118)
DARK = (96, 62, 42)
PINK = (244, 130, 150)
PINK_SOFT = (248, 168, 182)
SHADOW = (120, 70, 40)

# ---------------------------------------------------------------- scene


def background():
    vgrad(CREAM_TOP, CREAM_BOT)
    # soft sun glow, top left: many faint concentric discs so the
    # edge fades instead of showing a hard ring
    for i in range(18):
        r = 480 - i * 26
        circle(210, 170, r, GLOW, 0.045)
    # faint wall dots
    for (x, y, r) in ((120, 300, 14), (880, 240, 18), (920, 420, 12),
                      (90, 560, 11), (840, 120, 10), (700, 90, 8)):
        circle(x, y, r, (255, 255, 255), 0.16)


def floor_and_rug():
    for y in range(830, H):
        hspan(y, 0, W - 1, FLOOR)
    for y in (880, 930, 985):
        hspan(y, 0, W - 1, FLOOR_LINE, 0.35)
    ellipse(512, 890, 440, 105, RUG)
    ellipse(512, 890, 385, 84, RUG_IN)
    ellipse(512, 890, 385, 84, RUG, 0.0)  # no-op, keeps rug edge crisp


def yarn_ball(cx, cy, r):
    ellipse(cx, cy + r + 12, r + 8, 24, SHADOW, 0.18)
    circle(cx, cy, r, YARN, shade=0.18)
    # wrapped strands: arcs around slightly shifted centres
    for (ox, oy, rr, a0, a1, col, w) in (
            (-18, -10, r - 12, 0.3, 2.6, YARN_DARK, 11),
            (14, 6, r - 22, 2.8, 5.6, YARN_DARK, 10),
            (-6, 18, r - 34, 3.6, 6.4, YARN_DARK, 9),
            (8, -26, r - 46, 0.9, 3.4, YARN_DARK, 9),
            (-24, 4, r - 8, 3.9, 5.9, YARN_LIGHT, 8),
            (20, -14, r - 30, 4.4, 6.9, YARN_LIGHT, 8),
            (0, 26, r - 58, 1.2, 4.0, YARN_LIGHT, 7)):
        arc(cx + ox, cy + oy, rr, rr * 0.96, a0, a1, w, col)
    # loose end curling off the top
    curve([(cx - 30, cy - r + 18), (cx - 90, cy - r - 30),
           (cx - 150, cy - r - 10), (cx - 190, cy - r + 40)], 11, YARN)


def puppy():
    # tail: a small curl peeking out on the body's left side,
    # clear of the yarn ball so it never reads as an arm
    curve([(282, 852), (238, 832), (222, 792)], 30, FUR)
    circle(222, 788, 16, BELLY)
    # body, sitting
    ellipse(430, 730, 165, 185, FUR, shade=0.12)
    ellipse(430, 775, 105, 128, BELLY)
    # back feet
    ellipse(322, 898, 58, 30, BELLY)
    ellipse(538, 898, 58, 30, BELLY)
    thick_line(322, 884, 322, 906, 4, FUR_DARK, 0.7)
    thick_line(538, 884, 538, 906, 4, FUR_DARK, 0.7)
    # floppy ears, hanging beside the head
    ellipse(292, 480, 56, 112, EAR, shade=0.15)
    ellipse(568, 480, 56, 112, EAR, shade=0.15)
    ellipse(300, 500, 30, 72, EAR_IN)
    ellipse(560, 500, 30, 72, EAR_IN)
    # head
    circle(430, 430, 155, FUR, shade=0.08)
    # muzzle
    ellipse(430, 505, 96, 70, BELLY)
    # eyes: big, shiny, looking up at the viewer
    for ex in (372, 488):
        circle(ex, 415, 30, (255, 255, 255))
        circle(ex, 418, 17, DARK)
        circle(ex - 6, 408, 8, (255, 255, 255))
        circle(ex + 7, 424, 4, (255, 255, 255))
        # little lashes
        thick_line(ex - 22, 392, ex - 30, 382, 4, DARK)
        thick_line(ex + 22, 392, ex + 30, 382, 4, DARK)
    # eyebrows: short gentle arches, high above the eyes
    arc(372, 376, 24, 12, 3.6, 5.8, 5, FUR_DARK)
    arc(488, 376, 24, 12, 3.6, 5.8, 5, FUR_DARK)
    # blush
    ellipse(322, 492, 28, 16, PINK_SOFT, 0.55)
    ellipse(538, 492, 28, 16, PINK_SOFT, 0.55)
    # nose
    ellipse(430, 482, 30, 20, DARK)
    circle(421, 476, 6, (255, 255, 255), 0.8)
    # mouth + tongue sticking out to one side
    arc(430, 498, 34, 24, 0.25, 2.9, 6, DARK)
    ellipse(458, 548, 23, 30, PINK)
    thick_line(458, 530, 458, 566, 4, (214, 96, 118), 0.8)
    # front paws: left on the rug, right resting on the yarn ball
    ellipse(352, 872, 50, 38, BELLY)
    ellipse(588, 756, 50, 38, BELLY)
    thick_line(340, 852, 340, 878, 4, FUR_DARK, 0.7)
    thick_line(364, 852, 364, 878, 4, FUR_DARK, 0.7)
    thick_line(576, 736, 576, 762, 4, FUR_DARK, 0.7)
    thick_line(600, 736, 600, 762, 4, FUR_DARK, 0.7)


def yarn_tangle():
    # one loose strand draped over the puppy's head, hugging the
    # head's curve, then slipping down behind the left ear: the
    # "tangled" story, without ever crossing the face
    curve([(700, 560), (620, 420), (560, 335), (510, 300),
           (445, 282), (360, 292), (305, 335), (288, 420),
           (288, 490)], 10, YARN)
    # a second strand runs down the body's left edge to the paw
    curve([(292, 500), (300, 620), (322, 740), (344, 840)], 10,
          YARN_LIGHT)
    # a small loop of yarn caught on the right ear
    arc(568, 470, 60, 60, 0.5, 2.2, 9, YARN_DARK)


def decorations():
    heart(768, 372, 24, PINK, 0.95)
    heart(838, 486, 17, PINK_SOFT, 0.9)
    heart(176, 342, 19, PINK, 0.9)
    heart(250, 210, 14, PINK_SOFT, 0.85)
    sparkle(700, 250, 16, (255, 255, 255), 0.9)
    sparkle(150, 640, 13, (255, 255, 255), 0.8)
    sparkle(880, 640, 14, (255, 255, 255), 0.85)
    sparkle(920, 300, 11, (255, 255, 255), 0.8)
    # soft corner shading so the frame feels finished
    for (x, y, r) in ((0, 0, 260), (1024, 0, 260), (0, 1024, 260),
                      (1024, 1024, 260)):
        circle(x, y, r, (150, 90, 40), 0.05)


# ---------------------------------------------------------------- PNG out


def chunk(tag, data):
    body = tag + data
    return (struct.pack(">I", len(data)) + body +
            struct.pack(">I", zlib.crc32(body) & 0xFFFFFFFF))


def write_png(path):
    raw = b"".join(b"\x00" + bytes(buf[y * W * 3:(y + 1) * W * 3])
                   for y in range(H))
    png = b"\x89PNG\r\n\x1a\n"
    png += chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0))
    png += chunk(b"IDAT", zlib.compress(raw, 9))
    png += chunk(b"IEND", b"")
    with open(path, "wb") as f:
        f.write(png)
    return len(png)


def main():
    background()
    floor_and_rug()
    yarn_ball(700, 690, 150)
    puppy()
    yarn_tangle()
    decorations()
    os.makedirs("/output", exist_ok=True)
    size = write_png("/output/entry.png")
    print("wrote /output/entry.png (%d bytes, %dx%d)" % (size, W, H))


if __name__ == "__main__":
    main()
