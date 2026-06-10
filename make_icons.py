#!/usr/bin/env python3
"""Generate FinTrack app icons (gradient + bar-chart glyph) as PNGs. Pure stdlib."""
import zlib, struct

def write_png(path, w, h, rgba):
    def chunk(typ, data):
        return (struct.pack('>I', len(data)) + typ + data +
                struct.pack('>I', zlib.crc32(typ + data) & 0xffffffff))
    sig = b'\x89PNG\r\n\x1a\n'
    ihdr = struct.pack('>IIBBBBB', w, h, 8, 6, 0, 0, 0)  # 8-bit RGBA
    raw = bytearray()
    row = w * 4
    for y in range(h):
        raw.append(0)               # filter type 0
        raw.extend(rgba[y*row:(y+1)*row])
    idat = zlib.compress(bytes(raw), 9)
    with open(path, 'wb') as f:
        f.write(sig + chunk(b'IHDR', ihdr) + chunk(b'IDAT', idat) + chunk(b'IEND', b''))

def lerp(a, b, t):
    return int(a + (b - a) * t + 0.5)

def rounded_rect_alpha(x, y, x0, y0, x1, y1, r):
    """Return coverage 0..1 for point (x,y) inside rounded rect [x0,x1]x[y0,y1]."""
    if x < x0 or x > x1 or y < y0 or y > y1:
        return 0.0
    # nearest corner center
    cx = x0 + r if x < x0 + r else (x1 - r if x > x1 - r else x)
    cy = y0 + r if y < y0 + r else (y1 - r if y > y1 - r else y)
    dx, dy = x - cx, y - cy
    dist = (dx*dx + dy*dy) ** 0.5
    if dist <= r - 1:
        return 1.0
    if dist >= r + 1:
        return 0.0
    return (r + 1 - dist) / 2.0   # ~1px antialias band

def make(size):
    c0 = (59, 130, 246)    # blue
    c1 = (168, 85, 247)    # purple
    buf = bytearray(size * size * 4)
    s = size / 512.0
    # three ascending bars (x, top), shared bottom; coords in 512-space then scaled
    bars = [(99, 250), (217, 190), (335, 120)]
    bw = 78 * s
    bottom = 405 * s
    br = 16 * s
    bars = [(bx * s, btop * s) for bx, btop in bars]
    for y in range(size):
        for x in range(size):
            t = (x + y) / (2.0 * (size - 1))
            r = lerp(c0[0], c1[0], t)
            g = lerp(c0[1], c1[1], t)
            b = lerp(c0[2], c1[2], t)
            # bar coverage (white)
            cov = 0.0
            for bx, btop in bars:
                cov = max(cov, rounded_rect_alpha(x, y, bx, btop, bx + bw, bottom, br))
                if cov >= 1.0:
                    break
            if cov > 0:
                wa = 0.97 * cov
                r = lerp(r, 255, wa)
                g = lerp(g, 255, wa)
                b = lerp(b, 255, wa)
            i = (y * size + x) * 4
            buf[i] = r; buf[i+1] = g; buf[i+2] = b; buf[i+3] = 255
    write_png(f'icon-{size}.png', size, size, buf)
    print(f'wrote icon-{size}.png')

for sz in (512, 192, 180):
    make(sz)
