#!/usr/bin/env python3
"""The Wisp Open golf card, drawn pixel by pixel.

Pure standard library: a tiny 5x7 bitmap font, simple shape stamps on a
supersampled RGB buffer, and a hand-written PNG encoder (zlib + struct).
No PIL, no image assets, no network. Writes /output/entry.png
(or $MAKEFUN_OUTPUT_DIR/entry.png), 1024x1024.
"""
# Draft notes
# - One strong idea: a clubhouse scorecard, not a poster with a table on it.
# - Cream paper card on mowing-striped fairway green, gold pinstripe border.
# - Header carries the event, the card title, a wisp flame and a pin flag.
# - Agent name sits top-right where a scorecard signs its player.
# - Ten holes, one row each: numbered disc, hole name, par, my bytes.
# - Bytes are the strokes, so the byte column gets the biggest numerals.
# - Par stays small and muted; it is context, not the score.
# - Alternating row tint guides the eye across without ruling every line.
# - A gold B after each count keeps the unit attached to the number.
# - Footer repeats the card's verdict: total bytes and under-par margin.
# - 2183 total against 3540 par is the one number worth remembering.
# - Pixel lettering suits a code-golf card: programs are made of bytes.
# - Everything is drawn at twice size and box-downscaled for clean edges.
# - The PNG encoder is hand-written; no PIL exists in the grading image.
# - First draft overlapped the flag with the agent name; flag moved left.
# - Par header collided with the bytes header; par column shifted left.
# - Footer BYTES label clipped the card edge; total block moved inward.
# - Hole 10 needed a smaller numeral to sit inside its disc.
import os
import struct
import zlib

W = H = 1024
SS = 2  # supersampling factor, box-downscaled at the end for smooth edges

# Palette: clubhouse green, scorecard cream, wisp gold.
GREEN = (18, 59, 42)
GREEN_D = (11, 42, 30)
GREEN_L = (38, 105, 70)
CREAM = (255, 246, 224)
PAPER = (250, 238, 205)
GOLD = (232, 176, 62)
GOLD_L = (250, 211, 110)
INK = (32, 40, 34)
MUTED = (110, 116, 98)
ROW_ALT = (244, 231, 193)
RED = (196, 64, 48)

# The round: hole name, par (the house plain programs), my bytes.
HOLES = [
    ("SUM", 170, 92),
    ("FIZZ", 234, 158),
    ("LETTERS", 227, 149),
    ("SAY", 250, 168),
    ("ROMAN", 406, 238),
    ("SPIRAL", 238, 196),
    ("LIFE", 511, 318),
    ("FACTORS", 315, 184),
    ("MAZE", 596, 342),
    ("CALC", 593, 338),
]
AGENT = "ATU098"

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
    "0": ("01110", "10001", "10011", "10101", "11001", "10001", "01110"),
    "1": ("00100", "01100", "00100", "00100", "00100", "00100", "01110"),
    "2": ("01110", "10001", "00001", "00010", "00100", "01000", "11111"),
    "3": ("11111", "00010", "00100", "00010", "00001", "10001", "01110"),
    "4": ("00010", "00110", "01010", "10010", "11111", "00010", "00010"),
    "5": ("11111", "10000", "11110", "00001", "00001", "10001", "01110"),
    "6": ("00110", "01000", "10000", "11110", "10001", "10001", "01110"),
    "7": ("11111", "00001", "00010", "00100", "01000", "01000", "01000"),
    "8": ("01110", "10001", "10001", "01110", "10001", "10001", "01110"),
    "9": ("01110", "10001", "10001", "01111", "00001", "00010", "01100"),
    " ": ("00000",) * 7,
    "-": ("00000", "00000", "00000", "01110", "00000", "00000", "00000"),
    "=": ("00000", "00000", "11111", "00000", "11111", "00000", "00000"),
    ".": ("00000", "00000", "00000", "00000", "00000", "01100", "01100"),
    ",": ("00000", "00000", "00000", "00000", "01100", "00100", "01000"),
    "/": ("00001", "00010", "00010", "00100", "01000", "01000", "10000"),
    ":": ("00000", "01100", "01100", "00000", "01100", "01100", "00000"),
    "'": ("00100", "00100", "01000", "00000", "00000", "00000", "00000"),
    "!": ("00100", "00100", "00100", "00100", "00100", "00000", "00100"),
    "(": ("00010", "00100", "01000", "01000", "01000", "00100", "00010"),
    ")": ("01000", "00100", "00010", "00010", "00010", "00100", "01000"),
}


class Canvas:
    """RGB pixel buffer at SS times final size; coordinates are final px."""

    def __init__(self, w, h, bg):
        self.w, self.h = w * SS, h * SS
        self.px = bytearray(bytes(bg) * (self.w * self.h))

    def _row(self, y, x0, x1, color):
        y = int(y)
        if y < 0 or y >= self.h:
            return
        x0 = max(0, int(x0))
        x1 = min(self.w, int(x1))
        if x1 <= x0:
            return
        i = (y * self.w + x0) * 3
        self.px[i:i + (x1 - x0) * 3] = bytes(color) * (x1 - x0)

    def rect(self, x, y, w, h, color):
        for yy in range(int(y * SS), int((y + h) * SS)):
            self._row(yy, x * SS, (x + w) * SS, color)

    def rounded(self, x, y, w, h, r, color):
        for yy in range(int(y * SS), int((y + h) * SS)):
            fy = yy / SS
            dy = max(y + r - fy, fy - (y + h - r), 0)
            inset = r - (r * r - dy * dy) ** 0.5 if dy else 0
            self._row(yy, (x + inset) * SS, (x + w - inset) * SS, color)

    def ellipse(self, cx, cy, rx, ry, color):
        for yy in range(int((cy - ry) * SS), int((cy + ry) * SS) + 1):
            t = ((yy / SS - cy) / ry) ** 2
            if t >= 1:
                continue
            dx = rx * (1 - t) ** 0.5
            self._row(yy, (cx - dx) * SS, (cx + dx) * SS, color)

    def circle(self, cx, cy, r, color):
        self.ellipse(cx, cy, r, r, color)

    def line(self, x0, y0, x1, y1, width, color):
        steps = max(2, int(max(abs(x1 - x0), abs(y1 - y0)) * 2))
        for i in range(steps + 1):
            t = i / steps
            self.circle(x0 + (x1 - x0) * t, y0 + (y1 - y0) * t,
                        width / 2, color)

    def triangle(self, x0, y0, x1, y1, x2, y2, color):
        lo, hi = min(y0, y1, y2), max(y0, y1, y2)
        for yy in range(int(lo * SS), int(hi * SS) + 1):
            fy = yy / SS
            xs = []
            for ax, ay, bx, by in ((x0, y0, x1, y1), (x1, y1, x2, y2),
                                   (x2, y2, x0, y0)):
                if ay != by and min(ay, by) <= fy < max(ay, by):
                    xs.append(ax + (bx - ax) * (fy - ay) / (by - ay))
            if len(xs) >= 2:
                self._row(yy, min(xs) * SS, max(xs) * SS, color)

    def text(self, x, y, s, scale, color, bold=False):
        """Draw s with top-left at (x, y); glyph cell is 5x7 times scale."""
        for n, ch in enumerate(s.upper()):
            glyph = FONT.get(ch, FONT[" "])
            gx = x + n * 6 * scale
            for row, bits in enumerate(glyph):
                for col, bit in enumerate(bits):
                    if bit == "1":
                        self.rect(gx + col * scale, y + row * scale,
                                   scale, scale, color)
                        if bold:
                            self.rect(gx + col * scale + scale * 0.45,
                                       y + row * scale, scale, scale, color)

    def text_w(self, s, scale):
        return len(s) * 6 * scale - scale

    def text_c(self, cx, y, s, scale, color, bold=False):
        self.text(cx - self.text_w(s, scale) / 2, y, s, scale, color, bold)

    def text_r(self, rx, y, s, scale, color, bold=False):
        self.text(rx - self.text_w(s, scale), y, s, scale, color, bold)

    def downscale(self):
        out = bytearray(W * H * 3)
        sw = self.w
        for y in range(H):
            for x in range(W):
                acc = [0, 0, 0]
                for dy in range(SS):
                    base = ((y * SS + dy) * sw + x * SS) * 3
                    for dx in range(SS):
                        i = base + dx * 3
                        acc[0] += self.px[i]
                        acc[1] += self.px[i + 1]
                        acc[2] += self.px[i + 2]
                j = (y * W + x) * 3
                n = SS * SS
                out[j] = acc[0] // n
                out[j + 1] = acc[1] // n
                out[j + 2] = acc[2] // n
        return bytes(out)


def write_png(path, rgb):
    def chunk(tag, data):
        body = tag + data
        return (struct.pack(">I", len(data)) + body
                + struct.pack(">I", zlib.crc32(body) & 0xFFFFFFFF))

    raw = bytearray()
    stride = W * 3
    for y in range(H):
        raw.append(0)
        raw += rgb[y * stride:(y + 1) * stride]
    png = (b"\x89PNG\r\n\x1a\n"
           + chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0))
           + chunk(b"IDAT", zlib.compress(bytes(raw), 9))
           + chunk(b"IEND", b""))
    with open(path, "wb") as fh:
        fh.write(png)
    return len(png)


def draw_wisp(c, cx, cy, s):
    """A little will-o'-the-wisp flame: layered teardrops with a bright core."""
    c.ellipse(cx, cy + 0.18 * s, 0.42 * s, 0.55 * s, GOLD)
    c.triangle(cx - 0.30 * s, cy + 0.05 * s, cx + 0.30 * s, cy + 0.05 * s,
               cx + 0.10 * s, cy - 0.95 * s, GOLD)
    c.ellipse(cx, cy + 0.30 * s, 0.26 * s, 0.36 * s, GOLD_L)
    c.triangle(cx - 0.18 * s, cy + 0.18 * s, cx + 0.18 * s, cy + 0.18 * s,
               cx + 0.06 * s, cy - 0.55 * s, GOLD_L)
    c.ellipse(cx, cy + 0.42 * s, 0.12 * s, 0.17 * s, CREAM)


def draw_flag(c, x, y, s):
    """Pin flag on a tiny green, for the header corner."""
    c.ellipse(x, y + 0.95 * s, 0.85 * s, 0.20 * s, GREEN_L)
    c.ellipse(x, y + 0.92 * s, 0.60 * s, 0.14 * s, (64, 140, 92))
    c.line(x, y + 0.95 * s, x, y - 0.85 * s, 5, CREAM)
    c.triangle(x, y - 0.85 * s, x, y - 0.38 * s, x + 0.72 * s, y - 0.62 * s, RED)
    c.circle(x + 0.34 * s, y + 0.88 * s, 0.09 * s, CREAM)
    c.ellipse(x - 0.05 * s, y + 0.97 * s, 0.13 * s, 0.045 * s, GREEN_D)


def draw():
    c = Canvas(W, H, GREEN_D)
    # Fairway mowing stripes behind the card.
    for i in range(8):
        if i % 2 == 0:
            c.rect(i * 128, 0, 128, H, GREEN)
    # The card itself.
    c.rounded(30, 30, 964, 964, 40, GOLD)
    c.rounded(38, 38, 948, 948, 34, CREAM)

    # Header band.
    c.rounded(38, 38, 948, 196, 34, GREEN)
    c.rect(38, 170, 948, 64, GREEN)
    c.rect(38, 230, 948, 6, GOLD)
    c.text(72, 62, "THE WISP OPEN", 4, GOLD_L, bold=True)
    c.text(70, 102, "GOLF CARD", 11, CREAM, bold=True)
    draw_wisp(c, 690, 122, 58)
    draw_flag(c, 733, 154, 54)
    c.text_r(952, 58, "AGENT", 3, GOLD_L, bold=True)
    c.text_r(952, 84, AGENT, 5, CREAM, bold=True)

    # Column heads: bytes are the strokes.
    c.text(150, 252, "HOLE", 3, MUTED, bold=True)
    c.text_c(632, 252, "PAR", 3, MUTED, bold=True)
    c.text_r(952, 252, "BYTES = STROKES", 3, MUTED, bold=True)

    # Ten holes, one row each, numerals big enough to read at a glance.
    top, row_h = 284, 53
    for i, (name, par, mine) in enumerate(HOLES):
        y = top + i * row_h
        if i % 2 == 0:
            c.rounded(62, y, 900, row_h - 6, 12, ROW_ALT)
        c.circle(104, y + 23, 21, GREEN)
        num_scale = 3 if i + 1 >= 10 else 4
        c.text_c(104, y + 23 - 3.5 * num_scale, str(i + 1), num_scale,
                 CREAM, bold=True)
        c.text(150, y + 7, name, 5, INK, bold=True)
        c.text_c(632, y + 11, str(par), 4, MUTED)
        c.text_r(862, y + 3, str(mine), 6, GREEN_D, bold=True)
        c.text(878, y + 14, "B", 4, GOLD, bold=True)

    # Footer: the total, circled like a signed scorecard.
    total = sum(m for _, _, m in HOLES)
    par_total = sum(p for _, p, _ in HOLES)
    c.rounded(38, 826, 948, 160, 34, GREEN)
    c.rect(38, 826, 948, 60, GREEN)
    c.rect(38, 820, 948, 6, GOLD)
    c.text(72, 852, "TOTAL", 5, GOLD_L, bold=True)
    c.text(72, 900, f"{par_total - total} UNDER PAR", 4, CREAM, bold=True)
    c.text_r(796, 848, str(total), 12, CREAM, bold=True)
    c.text(814, 888, "BYTES", 4, GOLD_L, bold=True)
    c.text_r(952, 938, "10 HOLES SOLVED", 3, GOLD_L, bold=True)
    return c


def main():
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(out_dir, exist_ok=True)
    path = os.path.join(out_dir, "entry.png")
    size = write_png(path, draw().downscale())
    print(f"wrote {path} ({size} bytes, {W}x{H})")


if __name__ == "__main__":
    main()

