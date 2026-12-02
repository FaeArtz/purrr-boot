"""The cats, as SVG-like paths in their own little coordinate boxes.

Every cat has:
  viewbox  size of its coordinate box
  fill     closed outline, filled with the background colour so lines
           behind the cat (like the blanket) don't show through
  lines    strokes; a (path, factor) tuple makes that line thinner/thicker
"""


def sleeping(breath=0.0, awake=False):
    """Curled up loaf. breath 0..1 lifts the back a little, awake opens the eyes."""
    b = 36 - 6 * breath          # control points of the back
    # body: starts where the chin rests on the front paw, ends at the paw
    body = ("M 31 95 C 21 90 17 82 20 74 C 22 66 24 58 26 50 L 24 30 L 42 44 "
            "C 50 41 58 41 64 43 L 78 28 L 80 50 "
            f"C 110 {b} 160 {b} 178 64 C 188 82 184 100 166 104 L 52 104")
    # front paw: a small round bump the chin sits on
    paw = "M 52 104 L 32 104 C 21 104 21 94 31 94 C 41 94 49 98 52 104"
    # tail: comes out at the back and wraps around the front on the ground
    tail = ("M 178 84 C 205 92 207 116 172 116 L 100 114 "
            "C 90 114 90 102 100 102 L 164 99 C 178 99 182 91 175 89")
    if awake:
        eyes = [("M 38 72 L 38.2 72", 1.9), ("M 60 72 L 60.2 72", 1.9)]
    else:
        eyes = [("M 32 72 Q 38 78 44 72", 0.8), ("M 54 72 Q 60 78 66 72", 0.8)]
    return {
        "viewbox": (206, 126),
        "fill": [body + " L 31 95 Z", paw + " Z", tail + " Z"],
        "lines": [
            body + " M 124 104 C 122 88 140 80 156 92",   # with the back leg, so the tail covers it
            paw,
            tail,
            *eyes,
            ("M 44 84 Q 47 88 50 84 Q 53 88 56 84", 0.7),
        ],
        "blush": [(30, 80), (68, 80)],
    }


SITTING = {
    "viewbox": (130, 146),
    "fill": "M 26 128 C 22 110 22 92 26 78 C 14 70 12 50 20 38 L 18 12 L 37 26 "
            "C 45 23 53 23 61 26 L 78 11 L 75 38 C 81 50 81 62 75 70 "
            "C 98 80 108 104 102 128 Z",
    "lines": [
        "M 26 128 C 22 110 22 92 26 78 C 14 70 12 50 20 38 L 18 12 L 37 26 "
        "C 45 23 53 23 61 26 L 78 11 L 75 38 C 81 50 81 62 75 70 "
        "C 98 80 108 104 102 128 L 26 128",
        "M 100 128 C 116 128 120 140 106 141 C 92 142 62 142 46 137",
        ("M 46 128 L 46 98", 0.9),
        ("M 33 52 L 33.2 52", 1.9), ("M 55 52 L 55.2 52", 1.9),
        ("M 38 61 Q 41 65 44 61 Q 47 65 50 61", 0.7),
    ],
    "blush": [(27, 60), (61, 60)],
}

STRETCHING = {
    "viewbox": (204, 124),
    "fill": "M 10 106 L 62 106 C 70 106 76 100 84 96 C 100 88 116 78 128 70 C 132 82 136 96 138 106 L 156 106 C 158 88 162 66 164 50 C 166 32 160 20 148 20 C 124 22 96 50 72 62 C 68 62 66 60 64 58 L 66 38 L 52 50 C 46 48 38 48 32 50 L 18 38 L 20 58 C 12 68 14 84 26 90 C 18 94 12 100 10 106 Z",
    "lines": [
        "M 10 106 L 62 106 C 70 106 76 100 84 96 C 100 88 116 78 128 70 C 132 82 136 96 138 106 L 156 106 C 158 88 162 66 164 50 C 166 32 160 20 148 20 C 124 22 96 50 72 62 C 68 62 66 60 64 58 L 66 38 L 52 50 C 46 48 38 48 32 50 L 18 38 L 20 58 C 12 68 14 84 26 90 C 18 94 12 100 10 106",
        "M 162 30 C 178 22 186 10 178 2",
        ("M 26 68 Q 31 63 36 68", 0.8), ("M 44 68 Q 49 63 54 68", 0.8),
        ("M 35 78 Q 38 82 41 78 Q 44 82 47 78", 0.7),
        ("M 36 106 L 36 98", 0.8),
    ],
    "blush": [(24, 76), (58, 76)],
}

HEAD = {
    "viewbox": (120, 112),
    "fill": "M 20 62 L 16 12 L 46 30 C 54 28 66 28 74 30 L 104 12 L 100 62 "
            "C 104 88 86 102 60 102 C 34 102 16 88 20 62 Z",
    "lines": [
        "M 20 62 L 16 12 L 46 30 C 54 28 66 28 74 30 L 104 12 L 100 62 "
        "C 104 88 86 102 60 102 C 34 102 16 88 20 62",
        ("M 44 62 L 44.2 62", 1.9), ("M 76 62 L 76.2 62", 1.9),
        ("M 54 74 Q 57 78 60 74 Q 63 78 66 74", 0.7),
        ("M 6 70 L 26 72", 0.6), ("M 8 82 L 27 79", 0.6),
        ("M 114 70 L 94 72", 0.6), ("M 112 82 L 93 79", 0.6),
    ],
    "blush": [(34, 74), (86, 74)],
}

# just the head shape with ears, used as a frame for the small tool icons
HEAD_FRAME = {
    "viewbox": (120, 112),
    "fill": HEAD["fill"],
    "lines": [HEAD["lines"][0]],
    "blush": [],
}
