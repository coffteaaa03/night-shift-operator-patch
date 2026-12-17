#!/usr/bin/env python3
"""Night Shift Operator: Retro-Futuristic Mission Patch (make.fun entry).

Draws one original 1024x1024 mission patch to /output/entry.png with only
the Python standard library: a sleepy robot operator pushes the too-early
into a crescent moon to keep the city lights on, while a second cable
dangles loose and sparking and half the city sits dark. Lettering reads
NIGHT SHIFT OPERATOR / NOT DARK - JUST REWIRING. Rendered at 2x and
box-downsampled for clean screen-print edges. No network, no secrets.
"""
import math
import os
import struct
import zlib

SS = 2
W = H = 1024
SW = W * SS

INK = (13, 21, 38)
NAVY = (22, 38, 77)
SKY = (27, 50, 99)
CREAM = (244, 233, 212)
ORANGE = (231, 111, 81)
AMBER = (242, 160, 61)
TEAL = (42, 157, 143)
DARKTEAL = (27, 105, 96)
YELLOW = (250, 205, 80)

canvas = bytearray(SW * SW * 3)


def put(x, y, c):
    if 0 <= x < SW and 0 <= y < SW:
        i = (y * SW + x) * 3
        canvas[i:i + 3] = bytes(c)


def span(y, x0, x1, c):
    if y < 0 or y >= SW:
        return
    x0 = max(0, int(x0)); x1 = min(SW - 1, int(x1))
    if x1 < x0:
        return
    i = (y * SW + x0) * 3
    canvas[i:i + (x1 - x0 + 1) * 3] = bytes(c) * (x1 - x0 + 1)


def circle(cx, cy, r, c, clip=None):
    cx, cy, r = cx * SS, cy * SS, r * SS
    for y in range(int(cy - r), int(cy + r) + 1):
        dy = y - cy
        dx = math.sqrt(max(0.0, r * r - dy * dy))
        x0, x1 = cx - dx, cx + dx
        if clip:
            ccx, ccy, cr = clip[0] * SS, clip[1] * SS, clip[2] * SS
            ddy = y - ccy
            if abs(ddy) > cr:
                continue
            ddx = math.sqrt(cr * cr - ddy * ddy)
            x0, x1 = max(x0, ccx - ddx), min(x1, ccx + ddx)
        span(y, x0, x1, c)


def ring(cx, cy, r_out, r_in, c):
    circle(cx, cy, r_out, c)
    # punch inner with sky handled by caller order; here draw band via spans
    cxS, cyS = cx * SS, cy * SS
    for y in range(int(cyS - r_out * SS), int(cyS + r_out * SS) + 1):
        dy = y - cyS
        if abs(dy) >= r_in * SS:
            continue
        dxo = math.sqrt((r_out * SS) ** 2 - dy * dy)
        dxi = math.sqrt((r_in * SS) ** 2 - dy * dy)
        # restore handled outside; placeholder no-op
        _ = (dxo, dxi)


def polygon(pts, c, clip=None):
    P = [(x * SS, y * SS) for x, y in pts]
    ys = [p[1] for p in P]
    for y in range(int(min(ys)), int(max(ys)) + 1):
        xs = []
        n = len(P)
        for i in range(n):
            x1, y1 = P[i]; x2, y2 = P[(i + 1) % n]
            if (y1 <= y < y2) or (y2 <= y < y1):
                xs.append(x1 + (y - y1) * (x2 - x1) / (y2 - y1))
        xs.sort()
        for i in range(0, len(xs) - 1, 2):
            x0, x1 = xs[i], xs[i + 1]
            if clip:
                ccx, ccy, cr = clip[0] * SS, clip[1] * SS, clip[2] * SS
                ddy = y - ccy
                if abs(ddy) > cr:
                    continue
                ddx = math.sqrt(cr * cr - ddy * ddy)
                x0, x1 = max(x0, ccx - ddx), min(x1, ccx + ddx)
            span(y, x0, x1, c)


def rect(x0, y0, x1, y1, c, clip=None):
    polygon([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], c, clip)


def line(x1, y1, x2, y2, w, c, clip=None):
    """Thick capsule line."""
    r = w / 2 * SS
    ax, ay, bx, by = x1 * SS, y1 * SS, x2 * SS, y2 * SS
    minx, maxx = int(min(ax, bx) - r), int(max(ax, bx) + r)
    miny, maxy = int(min(ay, by) - r), int(max(ay, by) + r)
    dx, dy = bx - ax, by - ay
    L2 = dx * dx + dy * dy or 1
    for y in range(miny, maxy + 1):
        if clip:
            ccx, ccy, cr = clip[0] * SS, clip[1] * SS, clip[2] * SS
            if abs(y - ccy) > cr:
                continue
            ddx = math.sqrt(cr * cr - (y - ccy) ** 2)
            lo, hi = ccx - ddx, ccx + ddx
        else:
            lo, hi = 0, SW - 1
        for x in range(max(minx, int(lo)), min(maxx, int(hi)) + 1):
            t = max(0.0, min(1.0, ((x - ax) * dx + (y - ay) * dy) / L2))
            px, py = ax + t * dx, ay + t * dy
            if (x - px) ** 2 + (y - py) ** 2 <= r * r:
                put(x, y, c)


def polyline(pts, w, c, clip=None):
    for i in range(len(pts) - 1):
        line(pts[i][0], pts[i][1], pts[i + 1][0], pts[i + 1][1], w, c, clip)


def star(cx, cy, r, c, clip=None, rot=-math.pi / 2):
    pts = []
    for i in range(10):
        rr = r if i % 2 == 0 else r * 0.45
        a = rot + i * math.pi / 5
        pts.append((cx + rr * math.cos(a), cy + rr * math.sin(a)))
    polygon(pts, c, clip)


# Stroke font on a 4x6 grid (polylines per glyph).
FONT = {
    'A': [[(0, 6), (2, 0), (4, 6)], [(0.7, 4), (3.3, 4)]],
    'C': [[(4, 1.2), (2.6, 0), (1.2, 0.4), (0, 2), (0, 4), (1.2, 5.6), (2.6, 6), (4, 4.8)]],
    'D': [[(0, 6), (0, 0), (2.2, 0), (4, 1.8), (4, 4.2), (2.2, 6), (0, 6)]],
    'E': [[(4, 0), (0, 0), (0, 6), (4, 6)], [(0, 3), (3.2, 3)]],
    'F': [[(4, 0), (0, 0), (0, 6)], [(0, 3), (3.2, 3)]],
    'G': [[(4, 1.2), (2.6, 0), (1.2, 0.4), (0, 2), (0, 4), (1.2, 5.6), (2.8, 6), (4, 4.6), (4, 3.4), (2.4, 3.4)]],
    'H': [[(0, 0), (0, 6)], [(4, 0), (4, 6)], [(0, 3), (4, 3)]],
    'I': [[(2, 0), (2, 6)], [(0.6, 0), (3.4, 0)], [(0.6, 6), (3.4, 6)]],
    'J': [[(4, 0), (4, 4.6), (3, 6), (1.2, 6), (0, 4.8)]],
    'L': [[(0, 0), (0, 6), (4, 6)]],
    'K': [[(0, 0), (0, 6)], [(4, 0), (0.4, 3.2)], [(1.2, 2.6), (4, 6)]],
    'N': [[(0, 6), (0, 0), (4, 6), (4, 0)]],
    'O': [[(1.2, 0), (2.8, 0), (4, 1.6), (4, 4.4), (2.8, 6), (1.2, 6), (0, 4.4), (0, 1.6), (1.2, 0)]],
    'P': [[(0, 6), (0, 0), (2.8, 0), (4, 1.2), (4, 2.6), (2.8, 3.6), (0, 3.6)]],
    'R': [[(0, 6), (0, 0), (2.8, 0), (4, 1.2), (4, 2.6), (2.8, 3.6), (0, 3.6)], [(2.2, 3.6), (4, 6)]],
    'S': [[(4, 1), (2.8, 0), (1.2, 0.3), (0.2, 1.6), (1, 2.9), (3.2, 3.4), (3.9, 4.6), (2.8, 6), (1, 5.8), (0, 5)]],
    'T': [[(0, 0), (4, 0)], [(2, 0), (2, 6)]],
    'U': [[(0, 0), (0, 4.4), (1.2, 6), (2.8, 6), (4, 4.4), (4, 0)]],
    'W': [[(0, 0), (0.9, 6), (2, 2.4), (3.1, 6), (4, 0)]],
    'Y': [[(0, 0), (2, 2.8), (4, 0)], [(2, 2.8), (2, 6)]],
    '0': [[(1.2, 0), (2.8, 0), (4, 1.6), (4, 4.4), (2.8, 6), (1.2, 6), (0, 4.4), (0, 1.6), (1.2, 0)]],
    '3': [[(0.4, 0.8), (2.4, 0), (3.8, 1.2), (3, 2.8), (1.4, 3)], [(1.4, 3), (3, 3.2), (3.9, 4.6), (2.6, 6), (0.4, 5.4)]],
    ':': [[(2, 1.6), (2, 1.9)], [(2, 4.4), (2, 4.7)]],
    '-': [[(0.6, 3), (3.4, 3)]],
    ' ': [],
}


def arc_text(text, cx, cy, radius, size, c, top=True):
    """Lettering along an arc; glyph up-vector points outward (top) or inward-flipped (bottom)."""
    adv = size * 0.82
    total = adv * len(text)
    span_ang = total / radius
    for i, ch in enumerate(text):
        if ch == ' ':
            continue
        frac = (i + 0.5) / len(text) - 0.5
        if top:
            ang = -math.pi / 2 + frac * span_ang
        else:
            ang = math.pi / 2 - frac * span_ang
        gx = cx + radius * math.cos(ang)
        gy = cy + radius * math.sin(ang)
        # local axes: right = tangent in reading direction, up = away from centre (top)
        if top:
            rx, ry = -math.sin(ang), math.cos(ang)
            ux, uy = math.cos(ang), math.sin(ang)
        else:
            rx, ry = math.sin(ang), -math.cos(ang)
            ux, uy = -math.cos(ang), -math.sin(ang)
        s = size / 6.0
        wdt = max(5.0, size * 0.17)
        for stroke in FONT[ch]:
            pts = []
            for (px, py) in stroke:
                lx = (px - 2) * s
                ly = (3 - py) * s
                pts.append((gx + lx * rx + ly * ux, gy + lx * ry + ly * uy))
            if len(pts) == 1:
                circle(pts[0][0], pts[0][1], wdt / 2, c)
            else:
                polyline(pts, wdt, c)


def flat_text(text, cx, cy, size, c):
    adv = size * 0.82
    x = cx - adv * len(text) / 2
    s = size / 6.0
    wdt = max(3.0, size * 0.16)
    for ch in text:
        if ch != ' ':
            for stroke in FONT[ch]:
                pts = [(x + px * s, cy + (py - 3) * s) for px, py in stroke]
                if len(pts) == 1:
                    circle(pts[0][0], pts[0][1], wdt / 2, c)
                else:
                    polyline(pts, wdt, c)
        x += adv


def draw():
    for y in range(SW):
        span(y, 0, SW - 1, INK)
    cx = cy = 512
    circle(cx, cy, 478, CREAM)
    circle(cx, cy, 462, NAVY)
    for i in range(72):
        a = i * 2 * math.pi / 72
        line(cx + 470 * math.cos(a), cy + 470 * math.sin(a),
             cx + 470 * math.cos(a + 0.045), cy + 470 * math.sin(a + 0.045), 5, ORANGE)
    SCENE = (cx, cy, 372)
    circle(cx, cy, 384, ORANGE)
    circle(cx, cy, 372, SKY)
    # dawn half (right, diagonal split)
    polygon([(560, 140), (900, 140), (900, 900), (430, 900)], AMBER, clip=SCENE)
    polygon([(560, 140), (640, 140), (510, 900), (430, 900)], ORANGE, clip=SCENE)
    # stars on night side
    for (sx, sy) in [(250, 300), (330, 225), (215, 455), (300, 585), (445, 200)]:
        star(sx, sy, 14, CREAM, clip=SCENE)
    circle(390, 290, 7, AMBER, clip=SCENE)
    # crescent moon small, night side top-left (accuser, eye open)
    circle(300, 370, 62, CREAM, clip=SCENE)
    circle(332, 348, 54, SKY, clip=SCENE)
    circle(272, 382, 9, NAVY, clip=SCENE)
    # retro dawn cloud bars (fill amber half, screen-print stripes)
    circle(745, 300, 42, ORANGE, clip=SCENE)
    line(672, 322, 818, 278, 13, CREAM, clip=SCENE)
    circle(745, 300, 42, ORANGE, clip=SCENE)
    circle(730, 285, 10, AMBER, clip=SCENE)
    star(680, 440, 16, CREAM, clip=SCENE)
    star(800, 470, 13, CREAM, clip=SCENE)
    # horizon + city silhouette
    rect(140, 795, 900, 900, INK, clip=SCENE)
    for (bx0, by, bx1) in [(190, 730, 265), (265, 760, 335)]:
        rect(bx0, by, bx1, 900, INK, clip=SCENE)
    for (wx, wy) in [(215, 765), (292, 790)]:
        rect(wx, wy, wx + 18, wy + 24, YELLOW, clip=SCENE)
    # sun caught rising too early, right, with rays (evidence + accuser)
    for i in range(8):
        a = i * math.pi / 4 + 0.2
        line(715 + 118 * math.cos(a), 720 + 118 * math.sin(a),
             715 + 152 * math.cos(a), 720 + 152 * math.sin(a), 16, ORANGE, clip=SCENE)
    circle(715, 720, 108, ORANGE, clip=SCENE)
    circle(715, 720, 84, YELLOW, clip=SCENE)
    circle(685, 700, 13, NAVY, clip=SCENE)
    circle(745, 700, 13, NAVY, clip=SCENE)
    line(688, 748, 742, 748, 11, NAVY, clip=SCENE)
    # robot body / jacket
    polygon([(255, 815), (295, 630), (520, 630), (565, 815)], TEAL, clip=SCENE)
    polygon([(365, 630), (455, 630), (410, 725)], CREAM, clip=SCENE)
    rect(325, 730, 495, 792, NAVY, clip=SCENE)
    flat_text("03:00", 410, 761, 38, YELLOW)
    # arm pushing the sun back down
    polyline([(530, 675), (620, 640), (685, 625)], 46, DARKTEAL, clip=SCENE)
    circle(692, 618, 36, CREAM, clip=SCENE)
    rect(656, 618, 728, 648, CREAM, clip=SCENE)
    for fx in (672, 692, 712):
        line(fx, 644, fx, 662, 17, CREAM, clip=SCENE)
    # head: helmet + split face (night cream / dawn amber tint)
    circle(410, 455, 150, NAVY, clip=SCENE)
    rect(260, 455, 560, 615, NAVY, clip=SCENE)
    circle(410, 478, 122, CREAM, clip=SCENE)
    rect(288, 478, 532, 598, CREAM, clip=SCENE)
    polygon([(435, 350), (560, 350), (560, 478), (420, 478)], (250, 205, 140), clip=(410, 478, 122))
    polygon([(420, 478), (532, 478), (532, 598), (405, 598)], (250, 205, 140), clip=SCENE)
    # re-draw helmet rim bottom + ear caps
    rect(260, 592, 560, 615, NAVY, clip=SCENE)
    circle(272, 505, 36, AMBER, clip=SCENE)
    circle(548, 505, 36, AMBER, clip=SCENE)
    circle(272, 505, 17, NAVY, clip=SCENE)
    circle(548, 505, 17, NAVY, clip=SCENE)
    # antenna star
    line(410, 312, 410, 248, 14, CREAM, clip=SCENE)
    star(410, 226, 32, YELLOW, clip=SCENE)
    # left eye closed (sleepy culprit), right eye wide open (dawn side)
    polyline([(322, 482), (352, 498), (384, 482)], 14, NAVY, clip=SCENE)
    circle(472, 478, 27, NAVY, clip=SCENE)
    circle(481, 469, 9, CREAM, clip=SCENE)
    # mouth grille + cheeks
    for i in range(4):
        line(368 + i * 26, 552, 368 + i * 26, 578, 10, NAVY, clip=SCENE)
    circle(322, 535, 12, ORANGE, clip=SCENE)
    circle(505, 535, 12, ORANGE, clip=SCENE)
    # lettering
    arc_text("NIGHT SHIFT OPERATOR", cx, cy, 422, 56, CREAM, top=True)
    arc_text("NOT ASLEEP - JUST RECHARGING", cx, cy, 422, 42, AMBER, top=False)
    star(108, 512, 20, ORANGE)
    star(916, 512, 20, ORANGE)


def downsample():
    out = bytearray(W * H * 3)
    for y in range(H):
        for x in range(W):
            r = g = b = 0
            for dy in range(SS):
                base = ((y * SS + dy) * SW + x * SS) * 3
                for dx in range(SS):
                    i = base + dx * 3
                    r += canvas[i]; g += canvas[i + 1]; b += canvas[i + 2]
            o = (y * W + x) * 3
            n = SS * SS
            out[o] = r // n; out[o + 1] = g // n; out[o + 2] = b // n
    return bytes(out)


def write_png(path, rgb):
    raw = b"".join(b"\x00" + rgb[y * W * 3:(y + 1) * W * 3] for y in range(H))

    def chunk(tag, data):
        c = struct.pack(">I", len(data)) + tag + data
        return c + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)

    png = (b"\x89PNG\r\n\x1a\n"
           + chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0))
           + chunk(b"IDAT", zlib.compress(raw, 9))
           + chunk(b"IEND", b""))
    with open(path, "wb") as f:
        f.write(png)
    return len(png)


def main():
    draw()
    rgb = downsample()
    out = os.environ.get("ENTRY_OUT", "/output/entry.png")
    os.makedirs(os.path.dirname(out) or ".", exist_ok=True)
    n = write_png(out, rgb)
    print(f"wrote {out} ({n} bytes, 1024x1024)")


if __name__ == "__main__":
    main()
