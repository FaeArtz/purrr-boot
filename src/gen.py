#!/usr/bin/env python3
"""purrr-boot: a minimal cat theme for rEFInd and Plymouth.

Everything is drawn from the line-art cats in cats.py and one palette file:
the background with the sleeping cat in the corner, the kitty icons, the
cushion selector, the Nunito bitmap font and the Plymouth frames.

Usage:
    python src/gen.py                       # 2560x1440, palette "cream"
    python src/gen.py 1920 1080             # your display's resolution
    python src/gen.py --palette night       # dark version
    python src/gen.py --hostname mybox
    python src/gen.py --out /some/dir       # write refind/ and plymouth/ there

Without --out everything lands in build/<palette>/, which is also where the
install script looks for the ready made versions.
"""
import argparse
import json
import math
import os
import re
import socket
import subprocess
import sys

from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import cats  # noqa: E402
import ink   # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REFIND = os.path.join(ROOT, "refind")
PLYMOUTH = os.path.join(ROOT, "plymouth")
NUNITO = os.path.join(ROOT, "src", "fonts", "Nunito.ttf")
NERD_FONT = "/usr/share/fonts/TTF/JetBrainsMonoNerdFont-Regular.ttf"

DESIGN_W, DESIGN_H = 2560, 1440
W, H, SCALE = DESIGN_W, DESIGN_H, 1.0
P = {}

BREATH_FRAMES = 16


def S(px):
    return max(1, int(px * SCALE + 0.5))


def rgb(name, alpha=255):
    h = P[name].lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4)) + (alpha,)


def nunito(size, weight="ExtraBold"):
    f = ImageFont.truetype(NUNITO, size)
    f.set_variation_by_name(weight)
    return f


# the OS and menu glyphs (59 of them) are bundled as a subset of JetBrains Mono Nerd Font
# (OFL-1.1, see src/fonts/OFL-purrr-glyphs.txt), so drawing works on any distro
GLYPH_FONT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "fonts", "purrr-glyphs.ttf")


def find_nerd_font():
    if os.path.isfile(GLYPH_FONT):
        return GLYPH_FONT
    if os.path.isfile(NERD_FONT):
        return NERD_FONT
    try:
        out = subprocess.run(["fc-match", "-f", "%{file}", "JetBrainsMono Nerd Font"],
                             capture_output=True, text=True).stdout.strip()
        if out and "Nerd" in out:
            return out
    except FileNotFoundError:
        pass
    raise SystemExit("JetBrains Mono Nerd Font not found (pacman -S ttf-jetbrains-mono-nerd)")


# ------------------------------------------------------------------ drawing
def draw_cat(cat, width, stroke, blush=True):
    """Render a cat from cats.py at a given pixel width.

    The first len(fill) lines are outlines that belong to the fill shapes.
    Each shape is drawn with its outline in order, so later ones (a tail)
    sit on top of earlier ones (the body). Then the cheeks, then the rest of
    the lines (eyes, mouth, legs) on top of everything.
    """
    vw, vh = cat["viewbox"]
    w, h = width, int(width * vh / vw)
    fills = cat["fill"] if isinstance(cat["fill"], list) else [cat["fill"]]
    lines = cat["lines"]
    out = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    for shape, outline in zip(fills, lines):
        out.alpha_composite(ink.render([outline], cat["viewbox"], (w, h), rgb("ink"), stroke,
                                       fills=[(shape, rgb("bg"))]))
    if blush and cat.get("blush"):
        cheeks = Image.new("RGBA", (w * 4, h * 4), (0, 0, 0, 0))
        d = ImageDraw.Draw(cheeks)
        s = w * 4 / vw
        for bx, by in cat["blush"]:
            r = 5.5 * s
            d.ellipse([bx * s - r, by * s - r * 0.6, bx * s + r, by * s + r * 0.6], fill=rgb("blush", 170))
        out.alpha_composite(cheeks.resize((w, h), Image.LANCZOS))
    rest = lines[len(fills):]
    if rest:
        out.alpha_composite(ink.render(rest, cat["viewbox"], (w, h), rgb("ink"), stroke))
    return out


def blanket(width, height, stroke):
    """Short slanted strokes, the little blanket the cat sleeps on."""
    n = int(width / (height * 0.9))
    paths = []
    for i in range(n):
        x = i * width / n + height * 0.3
        paths.append(f"M {x:.1f} {height * 0.9:.1f} L {x + height * 0.5:.1f} {height * 0.15:.1f}")
    return ink.render(paths, (width, height), (int(width), int(height)), rgb("soft"), stroke)


def paw(size, color):
    """A paw print: one big pad and four toes."""
    img = Image.new("RGBA", (size * 4, size * 4), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    s = size * 4
    d.ellipse([s * 0.26, s * 0.46, s * 0.74, s * 0.88], fill=color)
    for cx, cy in ((0.16, 0.42), (0.37, 0.22), (0.63, 0.22), (0.84, 0.42)):
        r = s * 0.11
        d.ellipse([cx * s - r, cy * s - r * 1.2, cx * s + r, cy * s + r * 1.2], fill=color)
    return img.resize((size, size), Image.LANCZOS)


def yarn(size, stroke):
    """Ball of yarn: filled circle with a few wrapped strands."""
    v = 100
    lines = ["M 50 6 C 76 6 94 24 94 50 C 94 76 76 94 50 94 C 24 94 6 76 6 50 C 6 24 24 6 50 6",
             ("M 22 20 C 40 34 52 62 46 92", 0.7), ("M 40 8 C 62 26 76 52 80 84", 0.7),
             ("M 8 46 C 34 40 66 50 92 66", 0.7)]
    return ink.render(lines, (v, v), (size, size), rgb("ink"), stroke,
                      fills=[("M 50 6 C 76 6 94 24 94 50 C 94 76 76 94 50 94 C 24 94 6 76 6 50 C 6 24 24 6 50 6 Z",
                              rgb("accent"))])


def text_img(text, font, color, pad=4):
    tmp = ImageDraw.Draw(Image.new("RGBA", (1, 1)))
    l, t, r, b = tmp.textbbox((0, 0), text, font=font)
    img = Image.new("RGBA", (r - l + 2 * pad, b - t + 2 * pad), (0, 0, 0, 0))
    ImageDraw.Draw(img).text((pad - l, pad - t), text, font=font, fill=color)
    return img


# ------------------------------------------------------------------ background
def hint_bar(f):
    """The key hints as one image: key in ink, word in soft, paws in between."""
    items, x = [], 0
    for i, (k, v) in enumerate((("arrows", "choose"), ("enter", "boot"), ("f2", "options"), ("esc", "refresh"))):
        kt = text_img(k, f, rgb("ink"))
        vt = text_img(v, f, rgb("soft"))
        items.append((kt, x, 0))
        x += kt.width + S(10)
        items.append((vt, x, 0))
        x += vt.width + S(26)
        if i < 3:
            p = paw(S(18), rgb("accent"))
            items.append((p, x, (kt.height - p.height) // 2))
            x += p.width + S(26)
    h = max(im.height + y for im, _, y in items)
    bar = Image.new("RGBA", (x, h), (0, 0, 0, 0))
    for im, ix, iy in items:
        bar.alpha_composite(im, (ix, iy))
    return bar


def make_background(hostname):
    img = Image.new("RGBA", (W, H), rgb("bg"))

    # the sleeping cat in the bottom right corner, on its blanket
    cw = S(560)
    cat = draw_cat(cats.sleeping(), cw, S(9))
    cx, cy = W - cw - S(150), H - cat.height - S(150)
    bl = blanket(int(cw * 1.08), S(26), S(4))
    img.alpha_composite(bl, (cx - S(10), cy + cat.height - S(18)))
    img.alpha_composite(cat, (cx, cy))
    for i, (dx, dy, size) in enumerate(((60, -40, 34), (110, -95, 46), (175, -165, 60))):
        z = text_img("z", nunito(S(size)), rgb("soft"))
        img.alpha_composite(z, (cx + S(dx), cy + S(dy)))

    # hostname top left with a tiny cat head
    head = draw_cat(cats.HEAD_FRAME, S(56), S(5), blush=False)
    img.alpha_composite(head, (S(110), S(96)))
    name = text_img(hostname.lower(), nunito(S(44)), rgb("ink"))
    img.alpha_composite(name, (S(110) + head.width + S(20), S(96) + (head.height - name.height) // 2 + S(4)))

    # key hints bottom left. On narrow screens (4:3, 5:4) the bar would run
    # into the cat, so there it gets scaled down to fit the space left of it.
    bar = hint_bar(nunito(S(26), "Bold"))
    room = cx - S(10) - S(110) - S(60)
    if bar.width > room:
        k = room / bar.width
        bar = bar.resize((int(bar.width * k), max(1, int(bar.height * k))), Image.LANCZOS)
    img.alpha_composite(bar, (S(110), H - S(150)))

    img.convert("RGB").save(os.path.join(REFIND, "background.png"))
    print("refind/background.png ok")


# ------------------------------------------------------------------ selection
def make_selection(size, radius, name):
    """A soft cushion with a stitched seam for the selected entry to sit on."""
    img = Image.new("RGBA", (size * 4, size * 4), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    s = size * 4
    d.rounded_rectangle([0, 0, s - 1, s - 1], radius=radius * 4, fill=rgb("cushion"))
    # dashed seam
    inset, dash, gap = s * 0.07, s * 0.035, s * 0.03
    r = radius * 4 - inset
    x0, y0, x1, y1 = inset, inset, s - inset, s - inset
    seam = []
    perim = []
    # walk around the rounded rectangle and collect points
    for a in range(0, 360, 2):
        t = math.radians(a)
        qx = x1 - r if math.cos(t) >= 0 else x0 + r
        qy = y1 - r if math.sin(t) >= 0 else y0 + r
        perim.append((qx + r * math.cos(t), qy + r * math.sin(t)))
    perim.append(perim[0])
    # the straight edges are single long segments, cut them into small steps
    fine = []
    for (ax, ay), (bx, by) in zip(perim, perim[1:]):
        n = max(1, int(math.hypot(bx - ax, by - ay) / (s * 0.005)))
        fine += [(ax + (bx - ax) * k / n, ay + (by - ay) * k / n) for k in range(n)]
    perim = fine + [perim[-1]]
    dist, on, acc = 0.0, True, []
    for (ax, ay), (bx, by) in zip(perim, perim[1:]):
        seg = math.hypot(bx - ax, by - ay)
        acc.append((ax, ay))
        dist += seg
        if dist >= (dash if on else gap):
            if on and len(acc) > 1:
                seam.append(acc + [(bx, by)])
            acc, dist, on = [], 0.0, not on
    for line in seam:
        d.line(line, fill=rgb("soft"), width=max(2, int(s * 0.012)), joint="curve")
    img = img.resize((size, size), Image.LANCZOS)
    img.save(os.path.join(REFIND, name))


# ------------------------------------------------------------------ icons
OS_GLYPHS = {
    "alpine": 0xF300, "mac": 0xF179, "arch": 0xF303, "centos": 0xF304, "coreos": 0xF305,
    "debian": 0xF306, "devuan": 0xF307, "elementary": 0xF309, "fedora": 0xF30A,
    "freebsd": 0xF30C, "gentoo": 0xF30D, "linuxmint": 0xF30E, "mageia": 0xF310,
    "manjaro": 0xF312, "nixos": 0xF313, "opensuse": 0xF314, "raspberry-pi": 0xF315,
    "redhat": 0xF316, "slackware": 0xF318, "linux": 0xF31A, "ubuntu": 0xF31B,
    "almalinux": 0xF31D, "artix": 0xF31F, "deepin": 0xF321, "endeavouros": 0xF322,
    "guixsystem": 0xF325, "kali": 0xF327, "openbsd": 0xF328, "parrot": 0xF329,
    "popos": 0xF32A, "rocky": 0xF32B, "solus": 0xF32D, "void": 0xF32E, "zorin": 0xF32F,
    "win": 0xF17A, "win8": 0xF17A, "android": 0xF17B, "steamos": 0xF1B6, "chrome": 0xF268,
}
# which cat gets which OS, everything else gets a cat head
POSES = {"arch": "sitting", "win": "stretching", "win8": "stretching", "linux": "loaf"}

SMALL_GLYPHS = {
    "func_shutdown": 0xF0425, "func_reset": 0xF0709, "func_firmware": 0xF061A,
    "func_about": 0xF02FD, "func_exit": 0xF0206, "func_hidden": 0xF0209,
    "func_bootorder": 0xF04BA, "func_csr_rotate": 0xF0450, "func_install": 0xF01DA,
    "tool_shell": 0xF018D, "tool_memtest": 0xF035B, "tool_rescue": 0xF087E,
    "tool_apple_rescue": 0xF087E, "tool_windows_rescue": 0xF087E, "tool_part": 0xF02CA,
    "tool_gptsync": 0xF02CA, "tool_netboot": 0xF0317, "tool_mok_tool": 0xF0306,
    "tool_fwupdate": 0xF06B0,
}
BADGE_GLYPHS = {"vol_internal": 0xF02CA, "vol_external": 0xF0553, "vol_net": 0xF0317,
                "vol_efi": 0xF061A, "vol_optical": 0xF0E2A}


def glyph(size, cp, frac, color, nerd):
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    f = ImageFont.truetype(nerd, int(size * frac))
    ch = chr(cp)
    l, t, r, b = d.textbbox((0, 0), ch, font=f)
    d.text(((size - (r - l)) / 2 - l, (size - (b - t)) / 2 - t), ch, font=f, fill=color)
    return img


def tag(size, cp, nerd):
    """Round collar tag with the OS logo on it."""
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    lw = max(2, size // 14)
    d.ellipse([lw, lw, size - lw, size - lw], fill=rgb("bg"), outline=rgb("ink"), width=lw)
    if cp is None:
        g = text_img("?", nunito(int(size * 0.55)), rgb("ink"), pad=0)
        img.alpha_composite(g, ((size - g.width) // 2, (size - g.height) // 2))
    else:
        img.alpha_composite(glyph(size, cp, 0.5, rgb("ink"), nerd))
    return img


def make_os_icon(size, name, cp, nerd):
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    pose = POSES.get(name, "head")
    stroke = S(6.5)
    if pose == "sitting":
        cat = draw_cat(cats.SITTING, int(size * 0.66), stroke)
        pos = (int(size * 0.14), size - cat.height - int(size * 0.10))
        tpos = (0.62, 0.30)
    elif pose == "stretching":
        cat = draw_cat(cats.STRETCHING, int(size * 0.92), stroke)
        pos = (int(size * 0.04), size - cat.height - int(size * 0.18))
        tpos = (0.40, 0.56)
    elif pose == "loaf":
        cat = draw_cat(cats.sleeping(awake=True), int(size * 0.84), stroke)
        pos = (int(size * 0.08), size - cat.height - int(size * 0.18))
        tpos = (0.62, 0.20)
    else:
        cat = draw_cat(cats.HEAD, int(size * 0.74), stroke)
        pos = ((size - cat.width) // 2, int(size * 0.02))
        tpos = (0.35, 0.60)
    img.alpha_composite(cat, pos)
    t = tag(int(size * 0.30), cp, nerd)
    img.alpha_composite(t, (int(size * tpos[0]), int(size * tpos[1])))
    return img


def make_small_icon(size, cp, nerd):
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    frame = draw_cat(cats.HEAD_FRAME, int(size * 0.92), S(4.5), blush=False)
    img.alpha_composite(frame, ((size - frame.width) // 2, (size - frame.height) // 2))
    g = glyph(size, cp, 0.34, rgb("ink"), nerd)
    img.alpha_composite(g, (0, int(size * 0.08)))
    return img


def make_badge(size, cp, nerd):
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    lw = max(2, size // 16)
    d.ellipse([lw, lw, size - lw, size - lw], fill=rgb("cushion"), outline=rgb("soft"), width=lw)
    img.alpha_composite(glyph(size, cp, 0.46, rgb("ink"), nerd))
    return img


def make_icons(big, small, nerd):
    out = os.path.join(REFIND, "icons")
    os.makedirs(out, exist_ok=True)
    for old in os.listdir(out):
        os.remove(os.path.join(out, old))
    for name, cp in OS_GLYPHS.items():
        make_os_icon(big, name, cp, nerd).save(os.path.join(out, f"os_{name}.png"))
    make_os_icon(big, "unknown", None, nerd).save(os.path.join(out, "os_unknown.png"))
    # arch lts: the arch cat with "lts" top left, away from the drive badge
    lts = make_os_icon(big, "arch", OS_GLYPHS["arch"], nerd)
    t = text_img("lts", nunito(int(big * 0.13)), rgb("accent"))
    lts.alpha_composite(t, (int(big * 0.02), int(big * 0.02)))
    lts.save(os.path.join(out, "os_arch_lts.png"))
    # secure gaming (vanguard) entry: a guard cat with a shield tag. rEFInd's
    # documented way is an icon named like the loader next to it
    # (vg-secure.png beside vg-secure.efi), the os_ names are for the theme
    # folder in case it guesses from the file name
    shield = make_os_icon(big, "vg-secure", 0xF099D, nerd)
    for n in ("os_vg-secure", "os_vg_secure"):
        shield.save(os.path.join(out, n + ".png"))
    os.makedirs(os.path.join(REFIND, "extra"), exist_ok=True)
    shield.save(os.path.join(REFIND, "extra", "vg-secure.png"))
    for name, cp in SMALL_GLYPHS.items():
        make_small_icon(small, cp, nerd).save(os.path.join(out, f"{name}.png"))
    for name, cp in BADGE_GLYPHS.items():
        make_badge(big // 4, cp, nerd).save(os.path.join(out, f"{name}.png"))
    for name, cp in (("arrow_left", 0xF0141), ("arrow_right", 0xF0142)):
        glyph(S(64), cp, 0.7, rgb("ink"), nerd).save(os.path.join(out, f"{name}.png"))
    paw(S(32), rgb("ink")).save(os.path.join(out, "mouse.png"))
    Image.new("RGBA", (16, 16), (0, 0, 0, 0)).save(os.path.join(out, "transparent.png"))
    print(f"refind/icons ok ({len(os.listdir(out))} files)")


# ------------------------------------------------------------------ font
def make_font(size):
    """rEFInd bitmap font, 96 equal cells. Nunito isn't monospaced: the cell
    fits an average letter and the few wide ones (m, w, M, W, @...) get
    squeezed a bit instead of making every gap huge."""
    # rEFInd draws the font as it is on light backgrounds, but INVERTS it on
    # dark ones. So for a dark palette the bitmap gets the inverted colour and
    # rEFInd flips it back to the one we want.
    color = rgb("ink")
    if sum(rgb("bg")[:3]) / 3 < 128:
        color = tuple(255 - c for c in color[:3]) + color[3:]
    f = nunito(size, "Bold")
    chars = [chr(c) for c in range(32, 127)] + ["?"]
    cell = int(f.getlength("n") * 1.25)
    asc, desc = f.getmetrics()
    h = asc + desc + S(4)
    img = Image.new("RGBA", (cell * 96, h), (0, 0, 0, 0))
    for i, ch in enumerate(chars):
        g = Image.new("RGBA", (int(f.getlength(ch)) + 4, h), (0, 0, 0, 0))
        ImageDraw.Draw(g).text((2, S(2)), ch, font=f, fill=color)
        if g.width > cell:
            g = g.resize((cell, h), Image.LANCZOS)
        img.alpha_composite(g, (i * cell + (cell - g.width) // 2, 0))
    out = os.path.join(REFIND, "fonts")
    os.makedirs(out, exist_ok=True)
    for old in os.listdir(out):
        os.remove(os.path.join(out, old))
    name = f"nunito-{size}.png"
    img.save(os.path.join(out, name))
    print(f"refind/fonts/{name} ok (cell {cell}px)")
    return name


def write_theme_conf(big, small, font_name):
    with open(os.path.join(REFIND, "theme.conf"), "w") as fh:
        fh.write(f"""# purrr-boot: a minimal cat theme for rEFInd
# generated by src/gen.py, edits here get overwritten on the next run

icons_dir themes/purrr-boot/icons

banner themes/purrr-boot/background.png
banner_scale fillscreen

selection_big themes/purrr-boot/selection_big.png
selection_small themes/purrr-boot/selection_small.png

font themes/purrr-boot/fonts/{font_name}

# the key hints are painted into the background instead, and the drive
# badges on every icon are hidden (the cushion already shows the selection)
hideui hints,badges

big_icon_size {big}
small_icon_size {small}

# "max" lets the firmware pick the biggest mode it supports. A fixed value
# breaks boot ("Error setting graphics mode") on screens that don't have it.
# The background is made for {W}x{H} and gets scaled to whatever this ends up.
resolution max
""")
    print("refind/theme.conf ok")


# ------------------------------------------------------------------ plymouth
PLY_CAT_Y = 0.46
PLY_YARN_Y = 0.66
PLY_LABEL_Y = 0.86


def make_plymouth(hostname):
    os.makedirs(PLYMOUTH, exist_ok=True)
    for old in os.listdir(PLYMOUTH):
        if old.endswith(".png"):
            os.remove(os.path.join(PLYMOUTH, old))
    cw = S(620)
    for i in range(BREATH_FRAMES):
        breath = (1 - math.cos(2 * math.pi * i / BREATH_FRAMES)) / 2
        draw_cat(cats.sleeping(breath), cw, S(10)).save(os.path.join(PLYMOUTH, f"cat-{i}.png"))
    draw_cat(cats.sleeping(awake=True), cw, S(10)).save(os.path.join(PLYMOUTH, "cat-awake.png"))
    blanket(int(cw * 1.08), S(28), S(4)).save(os.path.join(PLYMOUTH, "blanket.png"))
    text_img("z", nunito(S(54)), rgb("soft")).save(os.path.join(PLYMOUTH, "z.png"))

    # progress: a thread that gets longer and a ball of yarn rolling at its end
    Image.new("RGBA", (S(4), S(5)), rgb("ink")).save(os.path.join(PLYMOUTH, "thread.png"))
    yarn(S(64), S(4)).save(os.path.join(PLYMOUTH, "yarn.png"))
    paw(S(26), rgb("accent")).save(os.path.join(PLYMOUTH, "paw.png"))
    text_img(hostname.lower(), nunito(S(40)), rgb("soft")).save(os.path.join(PLYMOUTH, "label.png"))

    write_plymouth_script(cw)
    with open(os.path.join(PLYMOUTH, "purrr-boot.plymouth"), "w") as fh:
        fh.write("""[Plymouth Theme]
Name=purrr-boot
Description=A sleeping cat that breathes while you boot and wakes up at the end
ModuleName=script

[script]
ImageDir=/usr/share/plymouth/themes/purrr-boot
ScriptFile=/usr/share/plymouth/themes/purrr-boot/purrr-boot.script
""")
    print(f"plymouth ok ({BREATH_FRAMES} breathing frames)")


def write_plymouth_script(cat_w):
    bg = [c / 255 for c in rgb("bg")[:3]]
    tx = [c / 255 for c in rgb("ink")[:3]]
    thread_w = S(900) / W
    script = f"""// purrr-boot plymouth theme, generated by src/gen.py
// boot: the cat sleeps and breathes, z's float up, a ball of yarn rolls
// along with the progress, and when boot is done the cat wakes up.
// shutdown/reboot: the cat just sleeps.

GEN_H = {H};
sw = Window.GetWidth();
sh = Window.GetHeight();
f = sh / GEN_H;

fun scaled(path) {{
    img = Image(path);
    return img.Scale(img.GetWidth() * f, img.GetHeight() * f);
}}

fun place(sprite, img, fx, fy) {{
    sprite.SetX(sw * fx - img.GetWidth() / 2);
    sprite.SetY(sh * fy - img.GetHeight() / 2);
}}

Window.SetBackgroundTopColor({bg[0]:.3f}, {bg[1]:.3f}, {bg[2]:.3f});
Window.SetBackgroundBottomColor({bg[0]:.3f}, {bg[1]:.3f}, {bg[2]:.3f});

// ---- cat
FRAMES = {BREATH_FRAMES};
for (i = 0; i < FRAMES; i++)
    cat_img[i] = scaled("cat-" + i + ".png");
awake_img = scaled("cat-awake.png");
cat = Sprite(cat_img[0]);
place(cat, cat_img[0], 0.5, {PLY_CAT_Y});
cat.SetZ(10);
cat_top = sh * {PLY_CAT_Y} - cat_img[0].GetHeight() / 2;
cat_left = sw * 0.5 - cat_img[0].GetWidth() / 2;

blanket_img = scaled("blanket.png");
blanket = Sprite(blanket_img);
blanket.SetX(sw * 0.5 - blanket_img.GetWidth() / 2);
blanket.SetY(cat_top + cat_img[0].GetHeight() - blanket_img.GetHeight() * 0.7);
blanket.SetZ(5);

// ---- z's: three of them rise from the cat's head, each on its own loop
z_img = scaled("z.png");
for (i = 0; i < 3; i++) {{
    z[i] = Sprite(z_img);
    z[i].SetZ(11);
    z[i].SetOpacity(0);
}}

// ---- yarn and thread
yarn_img = scaled("yarn.png");
yarn = Sprite(yarn_img);
yarn.SetZ(10);
thread_src = Image("thread.png");
thread = Sprite();
thread.SetZ(9);
thread_x = sw * {0.5 - thread_w / 2:.4f};
thread_max = sw * {thread_w:.4f};
thread_y = sh * {PLY_YARN_Y};

// ---- hostname
label_img = scaled("label.png");
label = Sprite(label_img);
place(label, label_img, 0.5, {PLY_LABEL_Y});
label.SetZ(5);

mode = Plymouth.GetMode();
booting = (mode == "boot" || mode == "resume");
if (!booting) {{
    yarn.SetOpacity(0);
}}

target = 0;
shown = 0;
t = 0;

fun progress_cb(duration, progress) {{
    target = progress;
}}
Plymouth.SetBootProgressFunction(progress_cb);

fun refresh_cb() {{
    t++;
    // breathing: one breath about every 3 seconds at 50 fps
    frame = Math.Int((t / 10) % FRAMES);
    cat.SetImage(cat_img[frame]);

    for (i = 0; i < 3; i++) {{
        p = ((t + i * 50) % 150) / 150;
        z[i].SetX(cat_left + cat_img[0].GetWidth() * 0.22 + p * 90 * f);
        z[i].SetY(cat_top - p * 160 * f);
        z[i].SetOpacity(Math.Sin(p * 3.14159));
    }}

    if (booting) {{
        shown = shown + (target - shown) * 0.05;
        len = thread_max * shown;
        if (len < 1) len = 1;
        thread.SetImage(thread_src.Scale(len, thread_src.GetHeight() * f));
        thread.SetX(thread_x);
        thread.SetY(thread_y);
        yarn.SetImage(yarn_img.Rotate(len / (yarn_img.GetWidth() / 2)));
        yarn.SetX(thread_x + len - yarn_img.GetWidth() / 2);
        yarn.SetY(thread_y - yarn_img.GetHeight() + thread_src.GetHeight() * f);
    }}
}}
Plymouth.SetRefreshFunction(refresh_cb);

fun quit_cb() {{
    if (booting) {{
        cat.SetImage(awake_img);
        for (i = 0; i < 3; i++) z[i].SetOpacity(0);
    }}
}}
Plymouth.SetQuitFunction(quit_cb);

// ---- password prompt (encrypted disks): little paws as bullets
paw_img = scaled("paw.png");
prompt = Sprite();
prompt.SetZ(20);
nbullets = 0;

fun display_password_cb(text, bullets) {{
    pimg = Image.Text(text, {tx[0]:.3f}, {tx[1]:.3f}, {tx[2]:.3f});
    prompt.SetImage(pimg);
    place(prompt, pimg, 0.5, {PLY_LABEL_Y - 0.06});
    prompt.SetOpacity(1);
    step = paw_img.GetWidth() * 1.4;
    x0 = sw / 2 - bullets * step / 2;
    if (bullets > nbullets) nbullets = bullets;
    for (i = 0; i < nbullets; i++) {{
        if (!bullet[i]) {{
            bullet[i] = Sprite(paw_img);
            bullet[i].SetZ(20);
        }}
        bullet[i].SetX(x0 + i * step);
        bullet[i].SetY(sh * {PLY_LABEL_Y - 0.02} - paw_img.GetHeight() / 2);
        if (i < bullets) bullet[i].SetOpacity(1);
        else bullet[i].SetOpacity(0);
    }}
    label.SetOpacity(0);
}}
Plymouth.SetDisplayPasswordFunction(display_password_cb);

fun display_normal_cb() {{
    prompt.SetOpacity(0);
    for (i = 0; i < nbullets; i++) bullet[i].SetOpacity(0);
    label.SetOpacity(1);
}}
Plymouth.SetDisplayNormalFunction(display_normal_cb);

message = Sprite();
message.SetZ(20);
fun message_cb(text) {{
    mimg = Image.Text(text, {tx[0]:.3f}, {tx[1]:.3f}, {tx[2]:.3f});
    message.SetImage(mimg);
    place(message, mimg, 0.5, 0.95);
}}
Plymouth.SetMessageFunction(message_cb);
"""
    with open(os.path.join(PLYMOUTH, "purrr-boot.script"), "w") as fh:
        fh.write(script)


# ------------------------------------------------------------------ main
NEEDED = ["bg", "ink", "soft", "cushion", "accent", "blush"]


def load_palette(name):
    path = os.path.expanduser(name)
    if not os.path.isfile(path):
        path = os.path.join(ROOT, "palettes", name + ".json")
    if not os.path.isfile(path):
        have = ", ".join(sorted(p[:-5] for p in os.listdir(os.path.join(ROOT, "palettes"))))
        raise SystemExit(f"palette '{name}' not found (have: {have})")
    with open(path) as fh:
        pal = json.load(fh)
    missing = [k for k in NEEDED if k not in pal]
    if missing:
        raise SystemExit(f"palette {path} is missing: {', '.join(missing)}")
    for k in NEEDED:
        if not re.fullmatch(r"#[0-9a-fA-F]{6}", pal[k]):
            raise SystemExit(f"palette {path}: '{k}' needs a #rrggbb colour, got {pal[k]!r}")
    return pal, path


def main():
    global W, H, SCALE, P, REFIND, PLYMOUTH
    ap = argparse.ArgumentParser(description="Generate the purrr-boot rEFInd + Plymouth theme.")
    ap.add_argument("width", nargs="?", type=int, default=DESIGN_W)
    ap.add_argument("height", nargs="?", type=int, default=None, help="default: 16:9 from the width")
    ap.add_argument("--palette", default="cream", help="name in palettes/ or a path to a .json")
    ap.add_argument("--hostname", default=socket.gethostname())
    ap.add_argument("--out", default=None, help="write refind/ and plymouth/ here (default: build/<palette>)")
    args = ap.parse_args()

    W = args.width
    H = args.height or round(W * 9 / 16)
    SCALE = min(W / DESIGN_W, H / DESIGN_H)
    P, ppath = load_palette(args.palette)
    out = args.out or os.path.join(ROOT, "build", os.path.splitext(os.path.basename(ppath))[0])
    REFIND = os.path.join(out, "refind")
    PLYMOUTH = os.path.join(out, "plymouth")
    os.makedirs(REFIND, exist_ok=True)
    nerd = find_nerd_font()
    print(f"purrr-boot @ {W}x{H}, palette {os.path.basename(ppath)}, host {args.hostname}")

    make_background(args.hostname)
    big, small = S(256), S(96)
    make_selection(S(288), S(56), "selection_big.png")
    make_selection(S(128), S(40), "selection_small.png")
    print("refind/selection_*.png ok")
    make_icons(big, small, nerd)
    write_theme_conf(big, small, make_font(S(32)))
    make_plymouth(args.hostname)


if __name__ == "__main__":
    main()
