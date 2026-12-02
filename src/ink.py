"""Tiny line-art renderer: SVG-like paths drawn as thick round strokes.

Only absolute M, L, C, Q and Z are supported, which is all the cats need.
Drawing happens at 4x and gets scaled down, so the lines come out smooth.
"""
import re

from PIL import Image, ImageDraw

SS = 4  # supersampling


def _bezier(p0, p1, p2, p3, n=24):
    out = []
    for i in range(1, n + 1):
        t = i / n
        u = 1 - t
        out.append((u**3 * p0[0] + 3 * u * u * t * p1[0] + 3 * u * t * t * p2[0] + t**3 * p3[0],
                    u**3 * p0[1] + 3 * u * u * t * p1[1] + 3 * u * t * t * p2[1] + t**3 * p3[1]))
    return out


def parse(d):
    """Turn a path string into a list of polylines (lists of (x, y))."""
    tokens = re.findall(r"[MLCQZ]|-?\d*\.?\d+", d)
    lines, cur, start, i, cmd = [], [], None, 0, None
    num = lambda: float(tokens[i])
    while i < len(tokens):
        if tokens[i] in "MLCQZ":
            cmd = tokens[i]
            i += 1
            if cmd == "Z":
                if cur and start:
                    cur.append(start)
                continue
        if cmd == "M":
            if len(cur) > 1:
                lines.append(cur)
            start = (num(), float(tokens[i + 1]))
            cur = [start]
            i += 2
            cmd = "L"
        elif cmd == "L":
            cur.append((num(), float(tokens[i + 1])))
            i += 2
        elif cmd == "C":
            p = [(float(tokens[i + k]), float(tokens[i + k + 1])) for k in (0, 2, 4)]
            cur += _bezier(cur[-1], *p)
            i += 6
        elif cmd == "Q":
            c, e = (num(), float(tokens[i + 1])), (float(tokens[i + 2]), float(tokens[i + 3]))
            p0 = cur[-1]
            c1 = (p0[0] + 2 / 3 * (c[0] - p0[0]), p0[1] + 2 / 3 * (c[1] - p0[1]))
            c2 = (e[0] + 2 / 3 * (c[0] - e[0]), e[1] + 2 / 3 * (c[1] - e[1]))
            cur += _bezier(p0, c1, c2, e)
            i += 4
    if len(cur) > 1:
        lines.append(cur)
    return lines


def render(paths, viewbox, size, color, width, fills=()):
    """Draw paths (given in viewbox units) onto a transparent image.

    paths: list of path strings, or (path, width_factor) tuples.
    fills: list of (path, rgba) drawn as filled polygons underneath.
    size:  output (w, h) in pixels; width: stroke width in output pixels.
    """
    vw, vh = viewbox
    w, h = size
    sx, sy = w * SS / vw, h * SS / vh
    img = Image.new("RGBA", (w * SS, h * SS), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    for path, rgba in fills:
        for line in parse(path):
            d.polygon([(x * sx, y * sy) for x, y in line], fill=rgba)
    for item in paths:
        path, f = item if isinstance(item, tuple) else (item, 1.0)
        lw = max(1, int(width * f * SS))
        for line in parse(path):
            pts = [(x * sx, y * sy) for x, y in line]
            d.line(pts, fill=color, width=lw, joint="curve")
            r = lw / 2
            for x, y in (pts[0], pts[-1]):
                d.ellipse([x - r, y - r, x + r, y + r], fill=color)
    return img.resize((w, h), Image.LANCZOS)
