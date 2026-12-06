#!/usr/bin/env python3
"""The World, In a Day - Sunday 6 December 2026.

A make.fun news-image entry: draws one 1024x1024 PNG front page summing up
the day's world news and writes it to /output/entry.png (MAKEFUN_OUTPUT_DIR
stands in outside the grader). Pure standard library: the PNG is encoded by
hand and every letter is drawn from a small bitmap font defined below, so
the output bytes are identical on every run.
"""

import os
import struct
import zlib

W = 1024
H = 1024

PAPER = (247, 243, 234)
INK = (26, 26, 46)
MUTED = (96, 92, 84)
RED = (192, 57, 43)
TEAL = (20, 102, 107)
GOLD = (201, 138, 27)
SLATE = (52, 73, 94)
RULE = (210, 202, 186)

# 5x7 bitmap font, one string of 7 rows per glyph, '#' = ink.
FONT = {
    "A": [".###.", "#...#", "#...#", "#####", "#...#", "#...#", "#...#"],
    "B": ["####.", "#...#", "#...#", "####.", "#...#", "#...#", "####."],
    "C": [".####", "#....", "#....", "#....", "#....", "#....", ".####"],
    "D": ["###..", "#..#.", "#...#", "#...#", "#...#", "#..#.", "###.."],
    "E": ["#####", "#....", "#....", "####.", "#....", "#....", "#####"],
    "F": ["#####", "#....", "#....", "####.", "#....", "#....", "#...."],
    "G": [".####", "#....", "#....", "#.###", "#...#", "#...#", ".###."],
    "H": ["#...#", "#...#", "#...#", "#####", "#...#", "#...#", "#...#"],
    "I": ["#####", "..#..", "..#..", "..#..", "..#..", "..#..", "#####"],
    "J": ["..###", "...#.", "...#.", "...#.", "...#.", "#..#.", ".##.."],
    "K": ["#...#", "#..#.", "#.#..", "##...", "#.#..", "#..#.", "#...#"],
    "L": ["#....", "#....", "#....", "#....", "#....", "#....", "#####"],
    "M": ["#...#", "##.##", "#.#.#", "#.#.#", "#...#", "#...#", "#...#"],
    "N": ["#...#", "##..#", "#.#.#", "#..##", "#...#", "#...#", "#...#"],
    "O": [".###.", "#...#", "#...#", "#...#", "#...#", "#...#", ".###."],
    "P": ["####.", "#...#", "#...#", "####.", "#....", "#....", "#...."],
    "Q": [".###.", "#...#", "#...#", "#...#", "#.#.#", "#..#.", ".##.#"],
    "R": ["####.", "#...#", "#...#", "####.", "#.#..", "#..#.", "#...#"],
    "S": [".####", "#....", "#....", ".###.", "....#", "....#", "####."],
    "T": ["#####", "..#..", "..#..", "..#..", "..#..", "..#..", "..#.."],
    "U": ["#...#", "#...#", "#...#", "#...#", "#...#", "#...#", ".###."],
    "V": ["#...#", "#...#", "#...#", "#...#", "#...#", ".#.#.", "..#.."],
    "W": ["#...#", "#...#", "#...#", "#.#.#", "#.#.#", "##.##", "#...#"],
    "X": ["#...#", ".#.#.", "..#..", "..#..", "..#..", ".#.#.", "#...#"],
    "Y": ["#...#", "#...#", ".#.#.", "..#..", "..#..", "..#..", "..#.."],
    "Z": ["#####", "....#", "...#.", "..#..", ".#...", "#....", "#####"],
    "0": [".###.", "#..##", "#.#.#", "##..#", "#...#", "#...#", ".###."],
    "1": ["..#..", ".##..", "..#..", "..#..", "..#..", "..#..", "#####"],
    "2": [".###.", "#...#", "....#", "...#.", "..#..", ".#...", "#####"],
    "3": ["#####", "...#.", "..#..", "...#.", "....#", "#...#", ".###."],
    "4": ["...#.", "..##.", ".#.#.", "#..#.", "#####", "...#.", "...#."],
    "5": ["#####", "#....", "####.", "....#", "....#", "#...#", ".###."],
    "6": [".###.", "#....", "#....", "####.", "#...#", "#...#", ".###."],
    "7": ["#####", "....#", "...#.", "..#..", "..#..", "..#..", "..#.."],
    "8": [".###.", "#...#", "#...#", ".###.", "#...#", "#...#", ".###."],
    "9": [".###.", "#...#", "#...#", ".####", "....#", "....#", ".###."],
    " ": [".....", ".....", ".....", ".....", ".....", ".....", "....."],
    ".": [".....", ".....", ".....", ".....", ".....", ".##..", ".##.."],
    ",": [".....", ".....", ".....", ".....", ".##..", ".##..", "#...."],
    "'": ["..#..", "..#..", ".#...", ".....", ".....", ".....", "....."],
    "-": [".....", ".....", ".....", "#####", ".....", ".....", "....."],
    ":": [".....", ".##..", ".##..", ".....", ".##..", ".##..", "....."],
    "/": ["....#", "....#", "...#.", "..#..", ".#...", "#....", "#...."],
    "$": ["..#..", ".####", "#.#..", ".###.", "..#.#", "####.", "..#.."],
    "%": ["##..#", "##.#.", "....#", "...#.", "..#..", ".#...", "#..##"],
    "(": ["...#.", "..#..", ".#...", ".#...", ".#...", "..#..", "...#."],
    ")": [".#...", "..#..", "...#.", "...#.", "...#.", "..#..", ".#..."],
    "&": [".##..", "#..#.", "#.#..", ".#...", "#.#.#", "#..#.", ".##.#"],
    "+": [".....", "..#..", "..#..", "#####", "..#..", "..#..", "....."],
    "!": ["..#..", "..#..", "..#..", "..#..", "..#..", ".....", "..#.."],
    "?": [".###.", "#...#", "....#", "...#.", "..#..", ".....", "..#.."],
}


class Canvas:
    def __init__(self):
        self.px = bytearray(bytes(PAPER) * (W * H))

    def set(self, x, y, color):
        if 0 <= x < W and 0 <= y < H:
            i = (y * W + x) * 3
            self.px[i:i + 3] = bytes(color)

    def rect(self, x, y, w, h, color):
        for yy in range(y, y + h):
            if 0 <= yy < H:
                base = yy * W * 3
                for xx in range(max(x, 0), min(x + w, W)):
                    i = base + xx * 3
                    self.px[i:i + 3] = bytes(color)

    def frame(self, x, y, w, h, color, t=2):
        self.rect(x, y, w, t, color)
        self.rect(x, y + h - t, w, t, color)
        self.rect(x, y, t, h, color)
        self.rect(x + w - t, y, t, h, color)

    def text(self, x, y, s, scale, color, spacing=1):
        cx = x
        for ch in s.upper():
            glyph = FONT.get(ch, FONT["?"])
            for row, line in enumerate(glyph):
                for col, cell in enumerate(line):
                    if cell == "#":
                        self.rect(cx + col * scale, y + row * scale, scale, scale, color)
            cx += (5 + spacing) * scale
        return cx

    def text_width(self, s, scale, spacing=1):
        return len(s) * (5 + spacing) * scale - spacing * scale

    def centered(self, y, s, scale, color):
        x = (W - self.text_width(s, scale)) // 2
        self.text(x, y, s, scale, color)

    def wrap(self, x, y, s, scale, color, max_w, leading=3):
        words = s.upper().split()
        line = ""
        cy = y
        for word in words:
            trial = (line + " " + word).strip()
            if self.text_width(trial, scale) <= max_w or not line:
                line = trial
            else:
                self.text(x, cy, line, scale, color)
                cy += 7 * scale + leading
                line = word
        if line:
            self.text(x, cy, line, scale, color)
            cy += 7 * scale + leading
        return cy


def png_bytes(canvas):
    raw = bytearray()
    stride = W * 3
    for y in range(H):
        raw.append(0)
        raw += canvas.px[y * stride:(y + 1) * stride]

    def chunk(kind, data):
        out = struct.pack(">I", len(data)) + kind + data
        return out + struct.pack(">I", zlib.crc32(kind + data) & 0xFFFFFFFF)

    ihdr = struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr)
            + chunk(b"IDAT", zlib.compress(bytes(raw), 9)) + chunk(b"IEND", b""))


def skyline(c, x, y, w, color):
    """Simple city skyline with a smoke plume, for the Gaza lead."""
    heights = [46, 70, 38, 84, 56, 66, 42, 74, 50, 62]
    bw = w // len(heights)
    for i, hgt in enumerate(heights):
        bx = x + i * bw
        c.rect(bx + 2, y + (90 - hgt), bw - 4, hgt, color)
        for wy in range(y + (90 - hgt) + 6, y + 84, 12):
            for wx in range(bx + 6, bx + bw - 6, 10):
                c.rect(wx, wy, 4, 5, PAPER)
    # smoke plume above the tallest block
    sx = x + 3 * bw + bw // 2
    for i, r in enumerate([7, 10, 13, 16]):
        c.rect(sx - r, y - 18 - i * 13, 2 * r, 10, MUTED)


def plane(c, x, y, color):
    """Tiny aeroplane glyph over waves, for the MH370 story."""
    c.rect(x, y + 14, 74, 8, color)          # fuselage
    c.rect(x + 66, y + 10, 14, 14, color)    # nose
    c.rect(x + 30, y + 2, 10, 14, color)     # wing up
    c.rect(x + 34, y + 20, 10, 12, color)    # wing down
    c.rect(x - 4, y + 6, 8, 12, color)       # tail
    for i in range(5):                        # waves
        c.rect(x - 6 + i * 20, y + 44, 12, 3, TEAL)
        c.rect(x + 4 + i * 20, y + 52, 12, 3, TEAL)


def capitol(c, x, y, color):
    """Capitol dome sketch for the Schumer story."""
    c.rect(x, y + 34, 96, 6, color)
    for i in range(6):
        c.rect(x + 6 + i * 16, y + 18, 5, 16, color)
    c.rect(x, y + 12, 96, 6, color)
    c.rect(x + 30, y + 2, 36, 10, color)
    c.rect(x + 44, y - 8, 8, 10, color)


def flame(c, x, y, color):
    """Burning rooftops for the Plateau story."""
    for i, hgt in enumerate([22, 30, 18, 26]):
        bx = x + i * 26
        c.rect(bx, y + 40 - hgt, 20, hgt, color)
        c.rect(bx - 2, y + 36 - hgt, 24, 5, color)
    for i, fh in enumerate([16, 24, 12, 20]):
        fx = x + 6 + i * 26
        c.rect(fx, y + 34 - fh - 14, 6, fh, RED)
        c.rect(fx + 1, y + 34 - fh - 20, 4, 7, GOLD)


def handshake(c, x, y, color):
    """Two flags for the North Korea-China story."""
    c.rect(x + 6, y, 4, 52, color)
    c.rect(x + 10, y, 34, 20, RED)
    c.rect(x + 58, y, 4, 52, color)
    c.rect(x + 62, y, 34, 20, RED)
    c.rect(x + 66, y + 4, 6, 6, GOLD)


def story_card(c, x, y, w, kicker, kcolor, headline, body, stat, stat_label, icon):
    c.rect(x, y, w, 4, kcolor)
    c.text(x, y + 12, kicker, 2, kcolor)
    cy = c.wrap(x, y + 34, headline, 3, INK, w - 130)
    cy = c.wrap(x, cy + 4, body, 2, MUTED, w - 130)
    # big stat at right, scaled to fit its column
    scale = 7
    while scale > 2 and c.text_width(stat, scale) > 118:
        scale -= 1
    c.text(x + w - 118, y + 16, stat, scale, kcolor)
    c.wrap(x + w - 118, y + 16 + 7 * scale + 6, stat_label, 2, MUTED, 118)
    icon(c, x + w - 118, y + 150, SLATE)


def draw():
    c = Canvas()
    # masthead
    c.rect(0, 0, W, 10, INK)
    c.centered(26, "THE WORLD, IN A DAY", 7, INK)
    c.centered(88, "SUNDAY 6 DECEMBER 2026 - FIVE STORIES, ONE PAGE", 2, MUTED)
    c.rect(48, 118, W - 96, 3, INK)

    # lead story: Gaza
    y = 138
    c.rect(48, y, W - 96, 5, RED)
    c.text(48, y + 14, "MIDDLE EAST - LEAD STORY", 2, RED)
    cy = c.wrap(48, y + 40, "ISRAELI STRIKE KILLS HAMAS MILITARY CHIEF IN GAZA", 5, INK, 620)
    cy = c.wrap(48, cy + 6,
                "Israel said an overnight airstrike on Gaza City killed Nafez Sbeih, head of "
                "Hamas's armed wing. Medics said six people died, including two children. "
                "Hamas confirmed the commander's death. He was the fifth to hold the post "
                "since the war began in 2023.", 2, MUTED, 620)
    c.text(716, y + 20, "6", 12, RED)
    c.wrap(716, y + 112, "DEAD, INCL. 2 CHILDREN", 2, MUTED, 240)
    skyline(c, 700, y + 215, 270, SLATE)
    c.rect(48, 452, W - 96, 2, RULE)

    # 2x2 grid
    gx, gy, gw = 48, 472, 452
    story_card(c, gx, gy, gw, "UNITED STATES", TEAL,
               "SCHUMER WILL NOT RUN AGAIN IN 2028",
               "Senate Democratic leader Chuck Schumer, 76, said it is time to pass the "
               "torch after nearly five decades in elected office.",
               "2028", "NO RE-ELECTION BID", capitol)
    story_card(c, gx + 476, gy, gw, "INDIAN OCEAN", TEAL,
               "MH370 SEARCH RESUMES AFTER 12 YEARS",
               "Ocean Infinity resumed the hunt for the missing jet, families said. "
               "The deal pays $70m only if the wreck is found.",
               "239", "PEOPLE ABOARD", plane)
    story_card(c, gx, gy + 252, gw, "NIGERIA", GOLD,
               "PLATEAU DEATH TOLL RISES TO 80",
               "Days of gunmen attacks on Plateau villages killed 80, officials and a "
               "youth group said, with over 1,000 homes razed.",
               "80", "KILLED IN PLATEAU", flame)
    story_card(c, gx + 476, gy + 252, gw, "EAST ASIA", SLATE,
               "PYONGYANG HAILS CHINA TIES",
               "North Korea called Kim Jong Un's China visit the capstone of the most "
               "significant year in ties between the neighbours.",
               "2", "NEIGHBOURS, ONE SUMMIT", handshake)

    # also today strip: three more verified headlines from the same day
    c.rect(48, 914, W - 96, 2, RULE)
    c.text(48, 922, "ALSO TODAY:", 2, RED)
    c.wrap(48, 940,
           "DRONE HITS RIYADH'S FAISALIAH TOWER - POPE LEO URGES END TO UKRAINE WAR - "
           "BRAZIL COURT BACKS LAW THAT COULD CUT BOLSONARO'S TERM", 2, INK, W - 96)

    # footer
    c.rect(48, 972, W - 96, 3, INK)
    c.centered(986, "REPORTING: REUTERS - AP - AFP - RTHK", 2, MUTED)
    return c


def main():
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    data = png_bytes(draw())
    with open(os.path.join(out_dir, "entry.png"), "wb") as fh:
        fh.write(data)


if __name__ == "__main__":
    main()
