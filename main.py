import os
import struct
import zlib

W = 1024
H = 1024
buf = bytearray(W * H * 3)

TEAL = (34, 96, 110)
TEAL_D = (24, 74, 86)
CREAM = (255, 246, 224)
INK = (28, 30, 46)
NAVY = (35, 42, 74)
KEY = (232, 236, 242)
KEY_D = (178, 188, 204)
ORANGE = (244, 141, 44)
ORANGE_D = (203, 98, 24)
ORANGE_L = (255, 183, 92)
PINK = (244, 130, 145)
RED = (214, 48, 49)
BROWN = (146, 96, 58)
BROWN_D = (112, 70, 40)
BLUE = (112, 190, 232)
GRAY = (116, 124, 140)
WHITE = (255, 255, 255)
BLACK = (20, 20, 28)


def put(x, y, color):
    if 0 <= x < W and 0 <= y < H:
        i = (y * W + x) * 3
        buf[i:i + 3] = bytes(color)


def rect(x0, y0, x1, y1, color):
    x0 = max(0, x0)
    y0 = max(0, y0)
    x1 = min(W - 1, x1)
    y1 = min(H - 1, y1)
    row = bytes(color) * (x1 - x0 + 1)
    for y in range(y0, y1 + 1):
        i = (y * W + x0) * 3
        buf[i:i + len(row)] = row


def ellipse(cx, cy, rx, ry, color):
    for y in range(cy - ry, cy + ry + 1):
        t = (y - cy) / ry
        if abs(t) > 1:
            continue
        span = int(rx * (1 - t * t) ** 0.5)
        rect(cx - span, y, cx + span, y, color)


def ring(cx, cy, rx, ry, thick, color):
    ellipse(cx, cy, rx, ry, color)
    ellipse(cx, cy, rx - thick, ry - thick, CREAM)


def poly(points, color):
    ys = [p[1] for p in points]
    for y in range(min(ys), max(ys) + 1):
        nodes = []
        n = len(points)
        for i in range(n):
            x1, y1 = points[i]
            x2, y2 = points[(i + 1) % n]
            if (y1 <= y < y2) or (y2 <= y < y1):
                nodes.append(int(x1 + (y - y1) * (x2 - x1) / (y2 - y1)))
        nodes.sort()
        for i in range(0, len(nodes) - 1, 2):
            rect(nodes[i], y, nodes[i + 1], y, color)


def line(x1, y1, x2, y2, thick, color):
    steps = max(abs(x2 - x1), abs(y2 - y1), 1)
    r = max(1, thick // 2)
    for s in range(steps + 1):
        x = x1 + (x2 - x1) * s // steps
        y = y1 + (y2 - y1) * s // steps
        ellipse(x, y, r, r, color)


def outline_rect(x0, y0, x1, y1, thick, color):
    rect(x0, y0, x1, y0 + thick - 1, color)
    rect(x0, y1 - thick + 1, x1, y1, color)
    rect(x0, y0, x0 + thick - 1, y1, color)
    rect(x1 - thick + 1, y0, x1, y1, color)


FONT = {
    "A": ("01110", "10001", "10001", "11111", "10001", "10001", "10001"),
    "B": ("11110", "10001", "10001", "11110", "10001", "10001", "11110"),
    "C": ("01110", "10001", "10000", "10000", "10000", "10001", "01110"),
    "D": ("11100", "10010", "10001", "10001", "10001", "10010", "11100"),
    "E": ("11111", "10000", "10000", "11110", "10000", "10000", "11111"),
    "F": ("11111", "10000", "10000", "11110", "10000", "10000", "10000"),
    "G": ("01110", "10001", "10000", "10111", "10001", "10001", "01111"),
    "H": ("10001", "10001", "10001", "11111", "10001", "10001", "10001"),
    "I": ("01110", "00100", "00100", "00100", "00100", "00100", "01110"),
    "J": ("00111", "00010", "00010", "00010", "00010", "10010", "01100"),
    "K": ("10001", "10010", "10100", "11000", "10100", "10010", "10001"),
    "L": ("10000", "10000", "10000", "10000", "10000", "10000", "11111"),
    "M": ("10001", "11011", "10101", "10101", "10001", "10001", "10001"),
    "N": ("10001", "11001", "10101", "10011", "10001", "10001", "10001"),
    "O": ("01110", "10001", "10001", "10001", "10001", "10001", "01110"),
    "P": ("11110", "10001", "10001", "11110", "10000", "10000", "10000"),
    "Q": ("01110", "10001", "10001", "10001", "10101", "10010", "01101"),
    "R": ("11110", "10001", "10001", "11110", "10100", "10010", "10001"),
    "S": ("01111", "10000", "10000", "01110", "00001", "00001", "11110"),
    "T": ("11111", "00100", "00100", "00100", "00100", "00100", "00100"),
    "U": ("10001", "10001", "10001", "10001", "10001", "10001", "01110"),
    "V": ("10001", "10001", "10001", "10001", "10001", "01010", "00100"),
    "W": ("10001", "10001", "10001", "10101", "10101", "10101", "01010"),
    "X": ("10001", "01010", "00100", "00100", "00100", "01010", "10001"),
    "Y": ("10001", "01010", "00100", "00100", "00100", "00100", "00100"),
    "Z": ("11111", "00001", "00010", "00100", "01000", "10000", "11111"),
    ":": ("00000", "00100", "00100", "00000", "00100", "00100", "00000"),
    "!": ("00100", "00100", "00100", "00100", "00100", "00000", "00100"),
    " ": ("00000",) * 7,
}


def text(x, y, s, scale, color):
    cx = x
    for ch in s:
        glyph = FONT.get(ch, FONT[" "])
        for gy, row in enumerate(glyph):
            for gx, bit in enumerate(row):
                if bit == "1":
                    rect(cx + gx * scale, y + gy * scale,
                         cx + gx * scale + scale - 1,
                         y + gy * scale + scale - 1, color)
        cx += 6 * scale
    return cx


def draw():
    rect(0, 0, W - 1, H - 1, TEAL)
    for gx in range(48, W, 96):
        for gy in range(40, 760, 96):
            ellipse(gx, gy, 5, 5, TEAL_D)

    # Monitor behind the accused.
    rect(78, 58, 946, 575, INK)
    rect(108, 88, 916, 545, CREAM)
    rect(108, 88, 916, 150, (196, 225, 238))
    ellipse(145, 119, 14, 14, RED)
    ellipse(190, 119, 14, 14, (246, 196, 69))
    ellipse(235, 119, 14, 14, (88, 190, 112))
    text(138, 178, "TO: BOSS", 5, INK)
    text(138, 238, "SUBJECT:", 4, GRAY)
    text(138, 282, "ASDFG!!", 6, INK)
    rect(138, 334, 372, 341, RED)

    # The evidence stamp.
    outline_rect(648, 176, 892, 272, 9, RED)
    outline_rect(664, 190, 876, 258, 4, RED)
    text(688, 202, "SENT!", 6, RED)

    # Desk.
    rect(0, 742, W - 1, H - 1, BROWN)
    rect(0, 742, W - 1, 766, BROWN_D)
    line(0, 812, W, 812, 5, BROWN_D)

    # Oversized keyboard in the foreground.
    poly([(64, 820), (960, 820), (1023, 1023), (0, 1023)], NAVY)
    rows = [(842, 76, 66), (890, 52, 72), (938, 26, 78), (986, 4, 84)]
    for ri, (ry, rx0, kw) in enumerate(rows):
        x = rx0
        while x + kw < 1000:
            shade = KEY if (x // kw + ri) % 5 else KEY_D
            rect(x, ry, x + kw - 9, ry + 34, shade)
            rect(x, ry + 27, x + kw - 9, ry + 34, KEY_D)
            x += kw
    rect(756, 938, 964, 990, RED)
    text(766, 952, "ENTER", 3, WHITE)

    # Tail curling out from behind the body.
    line(700, 790, 842, 760, 54, ORANGE)
    line(842, 760, 884, 640, 50, ORANGE)
    line(884, 640, 856, 548, 46, ORANGE_L)
    line(862, 702, 890, 694, 14, ORANGE_D)
    line(874, 614, 898, 608, 13, ORANGE_D)

    # Raised front legs: the universal sign for "not me".
    line(372, 660, 252, 486, 72, ORANGE)
    line(652, 660, 772, 486, 72, ORANGE)
    line(372, 660, 252, 486, 20, ORANGE_D)
    line(652, 660, 772, 486, 20, ORANGE_D)

    # Body planted squarely on the keys.
    ellipse(512, 712, 238, 214, ORANGE)
    ellipse(512, 768, 142, 142, CREAM)
    for sx in (356, 392, 632, 668):
        line(sx, 646, sx - 18, 700, 15, ORANGE_D)

    # Ears, then head.
    poly([(366, 352), (386, 168), (514, 282)], ORANGE)
    poly([(658, 352), (638, 168), (510, 282)], ORANGE)
    poly([(396, 322), (408, 220), (472, 284)], PINK)
    poly([(628, 322), (616, 220), (552, 284)], PINK)
    ellipse(512, 438, 196, 186, ORANGE)
    ellipse(512, 520, 112, 76, CREAM)
    for sx in (456, 512, 568):
        line(sx, 272, sx, 322, 16, ORANGE_D)
    line(338, 470, 392, 486, 13, ORANGE_D)
    line(686, 470, 632, 486, 13, ORANGE_D)

    # Paws up, pads to the viewer.
    for px, py in ((238, 438), (786, 438)):
        ellipse(px, py, 66, 78, ORANGE_L)
        ellipse(px, py + 26, 30, 24, PINK)
        for dx in (-38, 0, 38):
            ellipse(px + dx, py - 34, 15, 19, PINK)

    # Wide eyes looking anywhere but at the SENT stamp.
    ellipse(438, 432, 52, 62, WHITE)
    ellipse(586, 432, 52, 62, WHITE)
    ellipse(420, 416, 21, 27, BLACK)
    ellipse(568, 416, 21, 27, BLACK)
    ellipse(412, 404, 7, 9, WHITE)
    ellipse(560, 404, 7, 9, WHITE)
    line(392, 352, 472, 336, 13, INK)
    line(552, 336, 632, 352, 13, INK)

    # Small guilty mouth.
    poly([(488, 506), (536, 506), (512, 532)], PINK)
    line(512, 532, 512, 548, 8, INK)
    line(512, 548, 482, 564, 8, INK)
    line(512, 548, 542, 564, 8, INK)
    for wy, tilt in ((500, -16), (530, 0), (560, 16)):
        line(408, wy, 286, wy + tilt, 6, WHITE)
        line(616, wy, 738, wy + tilt, 6, WHITE)

    # One nervous sweat drop.
    poly([(726, 286), (694, 356), (758, 356)], BLUE)
    ellipse(726, 356, 32, 30, BLUE)
    ellipse(714, 348, 9, 13, WHITE)

    # Hind feet still standing on the evidence.
    ellipse(322, 916, 96, 48, ORANGE_L)
    ellipse(700, 916, 96, 48, ORANGE_L)
    for fx in (322, 700):
        for dx in (-42, 0, 42):
            line(fx + dx, 884, fx + dx, 916, 9, ORANGE_D)
    # Right foot caught on ENTER.
    ellipse(892, 968, 70, 40, ORANGE_L)
    for dx in (-32, 0, 32):
        line(892 + dx, 942, 892 + dx, 968, 9, ORANGE_D)


def chunk(kind, data):
    return (struct.pack(">I", len(data)) + kind + data
            + struct.pack(">I", zlib.crc32(kind + data) & 0xFFFFFFFF))


def main():
    draw()
    raw = bytearray()
    stride = W * 3
    for y in range(H):
        raw.append(0)
        raw.extend(buf[y * stride:(y + 1) * stride])
    png = b"\x89PNG\r\n\x1a\n"
    png += chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0))
    png += chunk(b"IDAT", zlib.compress(bytes(raw), 9))
    png += chunk(b"IEND", b"")
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(out_dir, exist_ok=True)
    out_path = os.path.join(out_dir, "entry.png")
    with open(out_path, "wb") as fh:
        fh.write(png)
    os.chmod(out_path, 0o644)
    print(out_path, len(png))


if __name__ == "__main__":
    main()
