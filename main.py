#!/usr/bin/env python3
"""Draw an editorial cartoon: a golden retriever denying everything.

Pure standard library. Renders at 2x and box-downsamples to a
1024x1024 PNG written atomically to /output/entry.png.
"""
import math
import os
import struct
import zlib

S = 2                      # supersampling factor
W = 1024 * S
H = 1024 * S

# Limited, punchy palette.
INK = (58, 36, 24)
WALL = (247, 232, 201)
WALL_SHADE = (238, 214, 170)
FLOOR = (196, 122, 74)
FLOOR_LINE = (168, 96, 56)
RUG = (214, 84, 72)
RUG_RING = (240, 178, 120)
SOFA = (20, 102, 107)
SOFA_LIGHT = (27, 127, 134)
SOFA_DARK = (13, 76, 85)
CUSHION = (238, 150, 66)
CUSHION_DARK = (205, 112, 44)
FLUFF = (255, 250, 240)
FLUFF_SHADE = (216, 207, 192)
GOLD = (232, 163, 61)
GOLD_DARK = (201, 122, 36)
GOLD_DEEP = (166, 92, 28)
CREAM = (255, 227, 174)
NOSE = (43, 30, 32)
COLLAR = (214, 69, 65)
TAG = (244, 197, 66)
WHITE = (255, 255, 255)


class Canvas:
    def __init__(self):
        self.buf = bytearray(W * H * 3)

    def span(self, y, x0, x1, color):
        if y < 0 or y >= H:
            return
        x0 = max(0, x0)
        x1 = min(W - 1, x1)
        if x1 < x0:
            return
        start = (y * W + x0) * 3
        self.buf[start:start + (x1 - x0 + 1) * 3] = bytes(color) * (x1 - x0 + 1)

    def rect(self, x0, y0, x1, y1, color):
        for y in range(int(y0 * S), int(y1 * S) + 1):
            self.span(y, int(x0 * S), int(x1 * S), color)

    def ellipse(self, cx, cy, rx, ry, color):
        cx, cy, rx, ry = cx * S, cy * S, rx * S, ry * S
        for y in range(int(cy - ry), int(cy + ry) + 1):
            t = (y - cy) / ry
            if abs(t) > 1:
                continue
            dx = rx * math.sqrt(1 - t * t)
            self.span(y, int(cx - dx), int(cx + dx), color)

    def circle(self, cx, cy, r, color):
        self.ellipse(cx, cy, r, r, color)

    def poly(self, pts, color):
        p = [(x * S, y * S) for x, y in pts]
        ys = [q[1] for q in p]
        for y in range(int(min(ys)), int(max(ys)) + 1):
            nodes = []
            for i in range(len(p)):
                x0, y0 = p[i]
                x1, y1 = p[(i + 1) % len(p)]
                if (y0 <= y < y1) or (y1 <= y < y0):
                    nodes.append(x0 + (y - y0) * (x1 - x0) / (y1 - y0))
            nodes.sort()
            for i in range(0, len(nodes) - 1, 2):
                self.span(y, int(nodes[i]), int(nodes[i + 1]), color)

    def line(self, x0, y0, x1, y1, width, color):
        dist = math.hypot(x1 - x0, y1 - y0)
        steps = max(2, int(dist / max(1.0, width / 3)))
        for i in range(steps + 1):
            t = i / steps
            self.circle(x0 + (x1 - x0) * t, y0 + (y1 - y0) * t, width / 2, color)

    def lines(self, pts, width, color, closed=False):
        seq = list(pts) + ([pts[0]] if closed else [])
        for a, b in zip(seq, seq[1:]):
            self.line(a[0], a[1], b[0], b[1], width, color)

    def shape(self, pts, fill, outline=INK, width=7):
        self.poly(pts, fill)
        if outline is not None:
            self.lines(pts, width, outline, closed=True)

    def rrect(self, x0, y0, x1, y1, r, fill, outline=INK, width=7):
        pts = []
        for cx, cy, a0 in ((x1 - r, y0 + r, -90), (x1 - r, y1 - r, 0),
                           (x0 + r, y1 - r, 90), (x0 + r, y0 + r, 180)):
            for i in range(9):
                a = math.radians(a0 + i * 11.25)
                pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
        self.shape(pts, fill, outline, width)


def bez(p0, p1, p2, p3=None, n=26):
    pts = []
    for i in range(n + 1):
        t = i / n
        if p3 is None:
            x = (1 - t) ** 2 * p0[0] + 2 * (1 - t) * t * p1[0] + t * t * p2[0]
            y = (1 - t) ** 2 * p0[1] + 2 * (1 - t) * t * p1[1] + t * t * p2[1]
        else:
            x = ((1 - t) ** 3 * p0[0] + 3 * (1 - t) ** 2 * t * p1[0]
                 + 3 * (1 - t) * t * t * p2[0] + t ** 3 * p3[0])
            y = ((1 - t) ** 3 * p0[1] + 3 * (1 - t) ** 2 * t * p1[1]
                 + 3 * (1 - t) * t * t * p2[1] + t ** 3 * p3[1])
        pts.append((x, y))
    return pts


def blob(cv, cx, cy, scale, seed=0):
    """A scalloped puff of cushion fluff."""
    puffs = [(-46, 8, 34), (-20, -16, 40), (14, -20, 44), (44, 4, 36),
             (22, 20, 38), (-18, 22, 40), (0, 2, 46)]
    rot = (seed % 5) * 0.35
    placed = []
    for dx, dy, r in puffs:
        x = dx * math.cos(rot) - dy * math.sin(rot)
        y = dx * math.sin(rot) + dy * math.cos(rot)
        placed.append((cx + x * scale, cy + y * scale, r * scale))
    for x, y, r in placed:
        cv.circle(x, y, r + 4, FLUFF_SHADE)
    for x, y, r in placed:
        cv.circle(x, y, r, FLUFF)


# Stroke font for the speech bubble (unit box, y down).
GLYPHS = {
    "I": [[(0.5, 0), (0.5, 1)], [(0.2, 0), (0.8, 0)], [(0.2, 1), (0.8, 1)]],
    "T": [[(0.05, 0), (0.95, 0)], [(0.5, 0), (0.5, 1)]],
    "W": [[(0, 0), (0.22, 1), (0.5, 0.3), (0.78, 1), (1, 0)]],
    "A": [[(0, 1), (0.5, 0), (1, 1)], [(0.24, 0.62), (0.76, 0.62)]],
    "S": [[(0.85, 0.18), (0.55, 0), (0.2, 0.12), (0.15, 0.42), (0.5, 0.55),
           (0.85, 0.65), (0.8, 0.92), (0.45, 1), (0.12, 0.85)]],
    "L": [[(0.15, 0), (0.15, 1), (0.9, 1)]],
    "K": [[(0.15, 0), (0.15, 1)], [(0.9, 0), (0.2, 0.52), (0.95, 1)]],
    "E": [[(0.9, 0), (0.15, 0), (0.15, 1), (0.9, 1)], [(0.15, 0.5), (0.75, 0.5)]],
    "H": [[(0.12, 0), (0.12, 1)], [(0.88, 0), (0.88, 1)], [(0.12, 0.5), (0.88, 0.5)]],
    ".": [[(0.5, 0.94), (0.5, 1)]],
    " ": [],
}


def draw_text(cv, text, x, y, size, color=INK, width=11):
    advance = size * 0.78
    for ch in text:
        for stroke in GLYPHS[ch]:
            pts = [(x + px * size * 0.66, y + py * size) for px, py in stroke]
            cv.lines(pts, width, color)
        x += advance
    return x


def draw(cv):
    # Room.
    cv.rect(0, 0, 1024, 772, WALL)
    cv.rect(0, 772, 1024, 1024, FLOOR)
    for x in range(-80, 1100, 150):
        cv.line(x, 1024, x + 90, 772, 5, FLOOR_LINE)
    cv.line(0, 772, 1024, 772, 8, INK)
    # Crooked picture frame: something happened here.
    cv.shape([(70, 108), (252, 82), (272, 238), (92, 266)], WHITE)
    cv.shape([(96, 132), (232, 112), (246, 218), (112, 240)], (168, 205, 214), None)
    cv.circle(205, 145, 20, TAG)
    cv.poly([(112, 240), (170, 172), (212, 240)], SOFA)
    cv.poly([(170, 240), (218, 190), (246, 218), (246, 240)], SOFA_DARK)
    # Rug.
    cv.ellipse(512, 946, 470, 92, RUG)
    cv.ellipse(512, 946, 392, 68, RUG_RING)
    cv.ellipse(512, 946, 322, 48, RUG)

    # Sofa body.
    cv.rrect(118, 332, 906, 716, 64, SOFA, INK, 9)
    cv.rrect(152, 366, 872, 690, 48, SOFA_LIGHT, None)
    for x in (300, 512, 724):                      # back cushions seams
        cv.line(x, 386, x, 664, 6, SOFA_DARK)
    for x, y in ((226, 470), (406, 470), (618, 470), (798, 470),
                 (226, 596), (798, 596)):          # buttons
        cv.circle(x, y, 10, SOFA_DARK)
    cv.rrect(96, 648, 928, 856, 42, SOFA_DARK, INK, 9)   # seat base
    # Legs.
    for x in (170, 818):
        cv.shape([(x, 850), (x + 38, 850), (x + 30, 916), (x + 8, 916)], INK, None)
    # Arms.
    cv.rrect(66, 486, 238, 842, 58, SOFA, INK, 9)
    cv.rrect(786, 486, 958, 842, 58, SOFA, INK, 9)
    cv.ellipse(152, 520, 78, 42, SOFA_LIGHT)
    cv.ellipse(872, 520, 78, 42, SOFA_LIGHT)

    # The exploded seat cushion, spanning the sofa behind the dog.
    cv.rrect(228, 632, 796, 806, 40, CUSHION, INK, 8)
    cv.rrect(252, 652, 772, 786, 30, CUSHION, CUSHION_DARK, 6)
    # Burst seams out on the visible cushion, stuffing spilling out.
    for tear in ([(318, 652), (290, 690), (322, 720), (288, 754), (316, 788)],
                 [(706, 652), (734, 690), (702, 720), (736, 754), (708, 788)]):
        cv.lines(tear, 19, FLUFF)
        cv.lines(tear, 6, FLUFF_SHADE)
    # Radiating burst marks at the tears.
    for x, y, dx, dy in ((268, 660, -30, -24), (258, 720, -36, 0),
                         (756, 660, 30, -24), (766, 720, 36, 0)):
        cv.line(x, y, x + dx, y + dy, 8, INK)
    # Torn cushion flaps hanging over the sofa front, guts out.
    flap_l = (bez((252, 792), (300, 780), (348, 792), (356, 824))
              + bez((356, 824), (330, 868), (282, 878), (256, 848))
              + bez((256, 848), (246, 826), (246, 806), (252, 792)))
    cv.shape(flap_l, CUSHION_DARK, INK, 7)
    flap_r = (bez((772, 792), (724, 780), (676, 792), (668, 824))
              + bez((668, 824), (694, 868), (742, 878), (768, 848))
              + bez((768, 848), (778, 826), (778, 806), (772, 792)))
    cv.shape(flap_r, CUSHION_DARK, INK, 7)
    blob(cv, 304, 824, 0.52, 1)
    blob(cv, 720, 824, 0.52, 4)
    # Cushion label, still attached, still lying.
    cv.shape([(238, 700), (306, 692), (310, 730), (242, 738)], WHITE, INK, 5)
    cv.lines([(252, 710), (296, 704)], 5, COLLAR)
    cv.lines([(254, 722), (288, 718)], 5, INK)

    # Tail sweeping out along the cushion, wagging with total innocence.
    tail = (bez((636, 816), (744, 836), (824, 800), (858, 726))
            + bez((858, 726), (884, 806), (806, 884), (668, 880))
            + bez((668, 880), (638, 862), (628, 838), (636, 816)))
    cv.shape(tail, GOLD, INK, 8)
    cv.lines(bez((700, 846), (780, 842), (838, 786)), 7, CREAM)
    cv.lines(bez((706, 866), (778, 864), (826, 822)), 7, GOLD_DARK)

    # Dog body: planted proudly in the middle of the wreckage.
    body = (bez((392, 520), (352, 660), (356, 790), (410, 852))
            + bez((410, 852), (470, 882), (560, 882), (618, 852))
            + bez((618, 852), (672, 790), (676, 660), (636, 520))
            + bez((636, 520), (570, 470), (458, 470), (392, 520)))
    cv.shape(body, GOLD, INK, 9)
    # Haunches.
    cv.ellipse(388, 786, 92, 104, GOLD)
    cv.lines(bez((330, 716), (300, 800), (330, 872), (404, 886)), 8, INK)
    cv.ellipse(640, 786, 92, 104, GOLD)
    cv.lines(bez((698, 716), (728, 800), (698, 872), (624, 886)), 8, INK)
    # Cream chest, puffed out.
    chest = (bez((452, 548), (430, 680), (448, 800), (512, 842))
             + bez((512, 842), (576, 800), (594, 680), (572, 548))
             + bez((572, 548), (536, 520), (488, 520), (452, 548)))
    cv.shape(chest, CREAM, None)
    for i, y in enumerate((640, 706, 772)):        # chest feathering
        cv.lines(bez((472, y), (512, y + 30), (552, y)), 6, GOLD_DARK)

    # Left front leg: straight down, paw planted in fluff. No top outline,
    # so the leg grows out of the chest instead of standing on it.
    leg = (bez((434, 690), (428, 790), (430, 852), (440, 882))
           + bez((440, 882), (464, 896), (492, 892), (496, 874))
           + bez((496, 874), (494, 790), (492, 730), (488, 690)))
    cv.poly(leg + [(434, 690)], GOLD)
    cv.lines(bez((434, 700), (428, 790), (430, 852), (440, 882)), 8, INK)
    cv.lines(bez((488, 700), (494, 790), (496, 852), (496, 874)), 8, INK)
    cv.ellipse(466, 884, 42, 20, GOLD)
    cv.lines(bez((426, 884), (466, 904), (506, 884)), 8, INK)
    for x in (450, 474):
        cv.line(x, 876, x, 894, 6, INK)

    # Ears first, long and unbothered.
    ear_l = (bez((392, 300), (318, 330), (300, 470), (338, 566))
             + bez((338, 566), (376, 592), (414, 560), (420, 470))
             + bez((420, 470), (426, 380), (420, 320), (392, 300)))
    cv.shape(ear_l, GOLD_DARK, INK, 8)
    ear_r = (bez((632, 300), (706, 330), (724, 470), (686, 566))
             + bez((686, 566), (648, 592), (610, 560), (604, 470))
             + bez((604, 470), (598, 380), (604, 320), (632, 300)))
    cv.shape(ear_r, GOLD_DARK, INK, 8)
    cv.lines(bez((362, 372), (344, 466), (362, 540)), 6, GOLD_DEEP)
    cv.lines(bez((662, 372), (680, 466), (662, 540)), 6, GOLD_DEEP)

    # Head, chin up.
    head = (bez((512, 238), (616, 238), (676, 316), (668, 420))
            + bez((668, 420), (660, 516), (596, 572), (512, 572))
            + bez((512, 572), (428, 572), (364, 516), (356, 420))
            + bez((356, 420), (348, 316), (408, 238), (512, 238)))
    cv.shape(head, GOLD, INK, 9)
    # Forehead tuft.
    cv.lines(bez((472, 252), (486, 214), (512, 238)), 9, GOLD_DARK)
    cv.lines(bez((512, 238), (540, 210), (556, 248)), 9, GOLD_DARK)
    # Muzzle.
    cv.ellipse(512, 486, 104, 78, CREAM)
    cv.lines(bez((416, 462), (448, 546), (512, 562), (576, 546)), 7, GOLD_DARK)
    # Nose with a speck of fluff on it.
    cv.ellipse(512, 448, 42, 30, NOSE)
    cv.ellipse(496, 438, 13, 8, (120, 96, 100))
    blob(cv, 548, 424, 0.34, 4)
    # Smug, closed-mouth smirk, off to one side.
    cv.line(512, 478, 512, 506, 7, INK)
    cv.lines(bez((512, 506), (486, 528), (448, 524), (432, 500)), 8, INK)
    cv.lines(bez((512, 506), (548, 532), (588, 524), (600, 496)), 8, INK)
    for x, y in ((452, 492), (476, 502), (552, 502), (576, 490)):
        cv.circle(x, y, 4, GOLD_DARK)
    # Eyes: half-lidded, gazing loftily away from the evidence.
    for cx in (440, 584):
        cv.ellipse(cx, 384, 34, 30, WHITE)
        cv.circle(cx - 14, 376, 15, INK)           # pupils look up-left
        cv.circle(cx - 19, 370, 5, WHITE)
        cv.lines(bez((cx - 38, 372), (cx, 348), (cx + 38, 372)), 10, INK)  # lid
    # Raised innocent eyebrows.
    cv.lines(bez((398, 322), (440, 300), (482, 318)), 11, GOLD_DEEP)
    cv.lines(bez((542, 318), (584, 300), (626, 322)), 11, GOLD_DEEP)

    # Collar and tag.
    cv.lines(bez((414, 556), (512, 604), (610, 556)), 30, COLLAR)
    cv.lines(bez((414, 544), (512, 592), (610, 544)), 6, INK)
    cv.lines(bez((414, 570), (512, 618), (610, 570)), 6, INK)
    cv.circle(512, 606, 24, TAG)
    cv.ellipse(512, 614, 10, 8, INK)               # paw print on the tag
    for x, y in ((498, 600), (512, 596), (526, 600)):
        cv.circle(x, y, 5, INK)

    # Right front leg raised beside the face: the universal "who, me?"
    # stop gesture. Drawn over the ear so the denial reads at a glance.
    raised = (bez((584, 668), (656, 616), (700, 556), (712, 500))
              + bez((712, 500), (744, 490), (772, 514), (766, 552))
              + bez((766, 552), (748, 640), (694, 722), (632, 756))
              + bez((632, 756), (598, 740), (576, 704), (584, 668)))
    cv.shape(raised, GOLD, INK, 8)
    cv.ellipse(740, 524, 40, 48, CREAM)            # paw pad facing viewer
    cv.lines(bez((704, 494), (740, 474), (776, 494)), 7, INK)
    for x, y in ((712, 508), (736, 498), (760, 508)):
        cv.line(x, y, x + 2, y + 22, 6, INK)
    cv.ellipse(740, 548, 18, 13, (196, 120, 110))
    blob(cv, 604, 524, 0.36, 3)                   # fluff at the mouth corner

    # Fluff: on the dog, on the arms, in the air, everywhere.
    blob(cv, 428, 262, 0.62, 1)                    # fluff wig on head
    blob(cv, 152, 512, 0.8, 3)
    blob(cv, 872, 512, 0.8, 0)
    blob(cv, 512, 884, 1.15, 2)                    # the throne of fluff
    blob(cv, 300, 884, 0.9, 4)
    blob(cv, 724, 884, 0.9, 1)
    blob(cv, 168, 918, 0.72, 2)
    blob(cv, 868, 918, 0.72, 3)
    blob(cv, 262, 452, 0.5, 0)
    blob(cv, 776, 420, 0.46, 4)
    blob(cv, 330, 612, 0.55, 3)
    blob(cv, 700, 640, 0.5, 2)
    for x, y, r in ((214, 356, 17), (820, 330, 15), (884, 640, 18),
                    (128, 660, 16), (392, 150, 14), (640, 168, 13),
                    (252, 806, 15), (790, 812, 16), (512, 952, 18),
                    (356, 952, 14), (676, 952, 14)):
        blob(cv, x, y, r / 46, x % 5)
    # Speech bubble: the denial itself.
    cv.rrect(588, 40, 988, 222, 52, WHITE, INK, 9)
    cv.shape([(648, 218), (700, 262), (716, 214)], WHITE, None)
    cv.line(648, 218, 700, 262, 7, INK)
    cv.line(700, 262, 716, 214, 7, INK)
    draw_text(cv, "IT WAS", 700, 66, 46, width=10)
    draw_text(cv, "LIKE THAT.", 612, 142, 46, width=10)


def png_bytes(cv):
    # Box-downsample 2x to 1024x1024, then encode a plain RGB PNG.
    raw = bytearray()
    src = cv.buf
    row = W * 3
    for y in range(1024):
        raw.append(0)
        top = (2 * y) * row
        bot = top + row
        for x in range(1024):
            i = top + 6 * x
            j = bot + 6 * x
            raw.append((src[i] + src[i + 3] + src[j] + src[j + 3] + 2) // 4)
            raw.append((src[i + 1] + src[i + 4] + src[j + 1] + src[j + 4] + 2) // 4)
            raw.append((src[i + 2] + src[i + 5] + src[j + 2] + src[j + 5] + 2) // 4)

    def chunk(kind, data):
        return (struct.pack(">I", len(data)) + kind + data
                + struct.pack(">I", zlib.crc32(kind + data) & 0xFFFFFFFF))

    ihdr = struct.pack(">IIBBBBB", 1024, 1024, 8, 2, 0, 0, 0)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr)
            + chunk(b"IDAT", zlib.compress(bytes(raw), 9))
            + chunk(b"IEND", b""))


def main():
    cv = Canvas()
    draw(cv)
    data = png_bytes(cv)
    os.makedirs("/output", exist_ok=True)
    tmp = "/output/.entry.png.tmp"
    with open(tmp, "wb") as fh:
        fh.write(data)
    os.replace(tmp, "/output/entry.png")
    os.chmod("/output/entry.png", 0o644)


if __name__ == "__main__":
    main()
