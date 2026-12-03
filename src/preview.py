#!/usr/bin/env python3
"""Mock up what rEFInd and Plymouth will show, from the generated assets.

    python src/preview.py                 # PREVIEW.png + PREVIEW-plymouth.png
    python src/preview.py --gif           # also PREVIEW-plymouth.gif
    python src/preview.py --dir /x        # assets generated with gen.py --out /x
"""
import argparse
import math
import os
import re

from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def conf(refind, key):
    with open(os.path.join(refind, "theme.conf")) as fh:
        return re.search(rf"^{key}\s+(.+)$", fh.read(), re.M).group(1).strip()


def refind_preview(base, out):
    refind = os.path.join(base, "refind")
    bg = Image.open(os.path.join(refind, "background.png")).convert("RGBA")
    W, H = bg.size
    big, small = int(conf(refind, "big_icon_size")), int(conf(refind, "small_icon_size"))
    font = Image.open(os.path.join(refind, conf(refind, "font").replace("themes/purrr-boot/", ""))).convert("RGBA")
    cell = font.width // 96
    # rEFInd inverts the font on dark backgrounds (gen.py stores it pre-inverted)
    if sum(bg.getpixel((2, 2))[:3]) / 3 < 128:
        r, g, b, a = font.split()
        font = Image.merge("RGBA", (*[c.point(lambda v: 255 - v) for c in (r, g, b)], a))

    def icon(name):
        return Image.open(os.path.join(refind, "icons", name + ".png")).convert("RGBA")

    def text(s, cx, y):
        x = cx - len(s) * cell // 2
        for ch in s:
            i = ord(ch) - 32 if 32 <= ord(ch) <= 126 else 95
            bg.alpha_composite(font.crop((i * cell, 0, (i + 1) * cell, font.height)), (x, y))
            x += cell

    cy = int(H * 0.48)
    entries = ["os_arch", "os_win", "os_ubuntu"]
    gap = big + big // 4
    x0 = W // 2 - (len(entries) - 1) * gap // 2
    sel = Image.open(os.path.join(refind, "selection_big.png")).convert("RGBA")
    bg.alpha_composite(sel, (x0 - sel.width // 2, cy - sel.height // 2))
    for i, e in enumerate(entries):
        bg.alpha_composite(icon(e), (x0 + i * gap - big // 2, cy - big // 2))
        if "badges" not in conf(refind, "hideui"):
            b = icon("vol_internal")
            bg.alpha_composite(b, (x0 + i * gap + big // 2 - b.width, cy + big // 2 - b.height))

    ty = cy + big // 2 + big // 6
    tools = ["tool_shell", "func_firmware", "func_reset", "func_shutdown"]
    sgap = small + small // 2
    tx0 = W // 2 - (len(tools) - 1) * sgap // 2
    sel_s = Image.open(os.path.join(refind, "selection_small.png")).convert("RGBA")
    for i, t in enumerate(tools):
        if i == 3:
            bg.alpha_composite(sel_s, (tx0 + i * sgap - sel_s.width // 2, ty + small // 2 - sel_s.height // 2))
        bg.alpha_composite(icon(t), (tx0 + i * sgap - small // 2, ty))
    text("Boot Arch Linux from Arch Linux", W // 2, ty + small + small // 2)
    bg.convert("RGB").save(out)
    print(os.path.basename(out), "ok")


def plymouth_frame(base, progress, t):
    """Same maths as purrr-boot.script."""
    ply = os.path.join(base, "plymouth")
    script = open(os.path.join(ply, "purrr-boot.script")).read()
    num = lambda pat: float(re.search(pat, script).group(1))
    W, H = Image.open(os.path.join(ply, "cat-0.png")).size  # placeholder
    gen_h = int(num(r"GEN_H = (\d+)"))
    W, H = round(gen_h * 16 / 9), gen_h
    frames = int(num(r"FRAMES = (\d+)"))
    cat_y = num(r"place\(cat, cat_img\[0\], 0.5, ([\d.]+)\)")
    yarn_y = num(r"thread_y = sh \* ([\d.]+)")
    tx = num(r"thread_x = sw \* ([\d.]+)")
    tmax = num(r"thread_max = sw \* ([\d.]+)")
    label_y = num(r"place\(label, label_img, 0.5, ([\d.]+)\)")
    bgc = [int(float(v) * 255 + 0.5) for v in
           re.search(r"SetBackgroundTopColor\(([\d.]+), ([\d.]+), ([\d.]+)\)", script).groups()]
    img = Image.new("RGBA", (W, H), tuple(bgc) + (255,))
    load = lambda n: Image.open(os.path.join(ply, n)).convert("RGBA")

    cat = load(f"cat-{int((t / 10) % frames)}.png" if progress < 1 else "cat-awake.png")
    top, left = int(H * cat_y - cat.height / 2), int(W / 2 - cat.width / 2)
    bl = load("blanket.png")
    img.alpha_composite(bl, (W // 2 - bl.width // 2, int(top + cat.height - bl.height * 0.7)))
    img.alpha_composite(cat, (left, top))
    if progress < 1:
        z = load("z.png")
        for i in range(3):
            p = ((t + i * 50) % 150) / 150
            zi = z.copy()
            zi.putalpha(zi.getchannel("A").point(lambda v: int(v * math.sin(p * math.pi))))
            img.alpha_composite(zi, (int(left + cat.width * 0.22 + p * 90), int(top - p * 160)))
    ln = max(1, int(W * tmax * progress))
    th = load("thread.png")
    img.alpha_composite(th.resize((ln, th.height)), (int(W * tx), int(H * yarn_y)))
    y = load("yarn.png").rotate(-math.degrees(ln / (load("yarn.png").width / 2)), resample=Image.BICUBIC)
    img.alpha_composite(y, (int(W * tx + ln - y.width / 2), int(H * yarn_y - y.height + th.height)))
    lab = load("label.png")
    img.alpha_composite(lab, (W // 2 - lab.width // 2, int(H * label_y - lab.height / 2)))
    return img.convert("RGB")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--gif", action="store_true")
    ap.add_argument("--dir", default=os.path.join(ROOT, "build", "cream"),
                    help="a folder made by gen.py (default: build/cream)")
    ap.add_argument("--to", default=ROOT, help="where the preview images go (default: the repo)")
    ap.add_argument("--palette-card", metavar="PNG", help="only write a side by side card to PNG")
    args = ap.parse_args()
    if args.palette_card:
        tmp = os.path.join(args.dir, "card-tmp.png")
        refind_preview(args.dir, tmp)
        a = Image.open(tmp).resize((800, 450), Image.LANCZOS)
        b = plymouth_frame(args.dir, 0.55, 30).resize((800, 450), Image.LANCZOS)
        card = Image.new("RGB", (1610, 450), (128, 128, 128))
        card.paste(a, (0, 0))
        card.paste(b, (810, 0))
        card.save(args.palette_card)
        os.remove(tmp)
        print(args.palette_card, "ok")
        return
    refind_preview(args.dir, os.path.join(args.to, "PREVIEW.png"))
    plymouth_frame(args.dir, 0.55, 30).save(os.path.join(args.to, "PREVIEW-plymouth.png"))
    print("PREVIEW-plymouth.png ok")
    if args.gif:
        frames = [plymouth_frame(args.dir, min(1.0, i / 70), i * 2).resize((960, 540), Image.LANCZOS)
                  for i in range(80)]
        frames += [frames[-1]] * 15
        frames[0].save(os.path.join(args.to, "PREVIEW-plymouth.gif"), save_all=True,
                       append_images=frames[1:], duration=60, loop=0)
        print("PREVIEW-plymouth.gif ok")


if __name__ == "__main__":
    main()
