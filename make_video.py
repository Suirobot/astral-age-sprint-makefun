#!/usr/bin/env python3
"""Astral Age Sprint — generator for a 60s vertical 80s New Age space-magic pilot.

Renders 8 original painted-style scenes with PIL (procedural art only, no
borrowed assets), animates each with a slow zoom/pan via ffmpeg, synthesises
an original ambient synthwave/New Age score with ffmpeg sine oscillators,
and muxes everything into video.mp4 (H.264 + AAC, 720x1280, 60 s).
"""
import math
import os
import random
import subprocess
import sys

from PIL import Image, ImageDraw, ImageFilter

W, H = 1080, 1920
HERE = os.path.dirname(os.path.abspath(__file__))
WORK = os.path.join(HERE, "_work")
os.makedirs(WORK, exist_ok=True)

# 80s New Age palette: deep indigo, magenta, peach, gold, teal
INDIGO = (16, 10, 46)
VIOLET = (58, 24, 110)
MAGENTA = (196, 62, 143)
PEACH = (255, 170, 110)
GOLD = (255, 205, 92)
TEAL = (64, 224, 208)
CREAM = (255, 240, 214)


def lerp(a, b, t):
    return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))


def sky(top, bottom):
    img = Image.new("RGB", (W, H), top)
    d = ImageDraw.Draw(img)
    for y in range(H):
        d.line([(0, y), (W, y)], fill=lerp(top, bottom, y / H))
    return img


def stars(img, n=260, seed=7, ymax=None):
    rnd = random.Random(seed)
    d = ImageDraw.Draw(img, "RGBA")
    ymax = ymax or H
    for _ in range(n):
        x, y = rnd.uniform(0, W), rnd.uniform(0, ymax)
        r = rnd.uniform(0.8, 3.2)
        a = rnd.randint(90, 255)
        d.ellipse([x - r, y - r, x + r, y + r], fill=(255, 246, 220, a))
        if r > 2.4:  # sparkle cross
            d.line([x - r * 3, y, x + r * 3, y], fill=(255, 246, 220, a // 2))
            d.line([x, y - r * 3, x, y + r * 3], fill=(255, 246, 220, a // 2))
    return img


def glow(img, cx, cy, radius, color, peak=170):
    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    steps = 24
    for i in range(steps, 0, -1):
        r = radius * i / steps
        a = int(peak * (1 - i / steps) ** 2)
        d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=color + (a,))
    return Image.alpha_composite(img.convert("RGBA"), layer)


def planet(img, cx, cy, r, c1, c2, rings=True, ring_color=(255, 205, 92)):
    d = ImageDraw.Draw(img, "RGBA")
    for yy in range(-r, r, 6):
        t = (yy + r) / (2 * r)
        half = int(math.sqrt(max(r * r - yy * yy, 0)))
        d.line([cx - half, cy + yy, cx + half, cy + yy], fill=lerp(c1, c2, t) + (255,), width=6)
    # terminator shadow
    sh = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ds = ImageDraw.Draw(sh)
    ds.ellipse([cx - r * 0.2, cy - r, cx + r * 1.4, cy + r], fill=(10, 4, 30, 110))
    sh = sh.filter(ImageFilter.GaussianBlur(30))
    img.alpha_composite(sh)
    d = ImageDraw.Draw(img, "RGBA")
    if rings:
        for k, rr in enumerate((1.55, 1.8, 2.05)):
            d.ellipse([cx - r * rr, cy - r * rr * 0.30, cx + r * rr, cy + r * rr * 0.30],
                      outline=ring_color + (190 - k * 45,), width=10 - k * 2)
    return img


def traveller(d, cx, base, s, color=(8, 4, 20, 255)):
    """Hooded traveller silhouette: cloak, hood, staff. s = height px."""
    w = s * 0.34
    d.polygon([(cx - w, base), (cx - w * 0.42, base - s * 0.62), (cx, base - s),
               (cx + w * 0.42, base - s * 0.62), (cx + w, base)], fill=color)
    d.ellipse([cx - s * 0.13, base - s * 1.16, cx + s * 0.13, base - s * 0.90], fill=color)
    d.polygon([(cx - s * 0.13, base - s * 0.92), (cx + s * 0.13, base - s * 0.92),
               (cx, base - s * 0.74)], fill=color)  # hood point drape
    sx = cx + w * 0.72
    d.line([sx, base, sx, base - s * 1.18], fill=color, width=max(6, int(s * 0.03)))
    return sx, base - s * 1.18


def crystal(d, x, y, s, color=GOLD):
    d.polygon([(x, y - s), (x + s * 0.36, y), (x, y + s), (x - s * 0.36, y)], fill=color + (255,))
    d.polygon([(x, y - s), (x + s * 0.36, y), (x, y, ), (x - s * 0.36, y)], fill=(255, 255, 255, 120))


def ridge(d, base, amp, color, seed):
    rnd = random.Random(seed)
    pts = [(0, H)]
    x = 0
    while x <= W:
        pts.append((x, base - rnd.uniform(0, amp)))
        x += rnd.randint(60, 150)
    pts.append((W, H))
    d.polygon(pts, fill=color)


def scene1():
    img = sky(INDIGO, VIOLET).convert("RGBA")
    stars(img, 320, 11)
    img = planet(img, 700, 470, 250, PEACH, MAGENTA)
    img = glow(img, 700, 470, 420, MAGENTA, 90)
    d = ImageDraw.Draw(img, "RGBA")
    ridge(d, 1560, 130, (30, 14, 66, 255), 3)
    ridge(d, 1700, 90, (14, 7, 34, 255), 4)
    sx, sy = traveller(d, 470, 1760, 430)
    crystal(d, sx, sy, 44)
    img = glow(img, sx, sy, 130, GOLD, 160)
    return img.convert("RGB")


def scene2():
    img = sky(VIOLET, (110, 30, 120)).convert("RGBA")
    stars(img, 300, 22)
    img = glow(img, 540, 500, 520, TEAL, 110)
    d = ImageDraw.Draw(img, "RGBA")
    # rising beam: tapered shaft of light from the crystal up to the halo rings
    d.polygon([(571, 1225), (599, 1225), (566, 452), (514, 452)], fill=(140, 240, 225, 70))
    d.polygon([(578, 1225), (592, 1225), (552, 452), (528, 452)], fill=(215, 255, 248, 100))
    for r in (120, 210, 300):
        d.ellipse([540 - r, 430 - r * 0.42, 540 + r, 430 + r * 0.42], outline=TEAL + (200,), width=8)
    ridge(d, 1620, 110, (22, 10, 52, 255), 5)
    tx, ty = traveller(d, 470, 1780, 470)
    crystal(d, tx, ty, 52)
    img = glow(img, tx, ty, 170, TEAL, 190)
    d = ImageDraw.Draw(img, "RGBA")
    for a in range(0, 360, 30):  # starburst
        rad = math.radians(a)
        d.line([tx, ty, tx + 120 * math.cos(rad), ty + 120 * math.sin(rad)], fill=(220, 255, 248, 200), width=5)
    return img.convert("RGB")


def scene3():
    img = sky((10, 16, 58), (36, 90, 140)).convert("RGBA")
    stars(img, 240, 33, ymax=900)
    img = planet(img, 180, 300, 110, TEAL, (40, 110, 160), rings=False)
    d = ImageDraw.Draw(img, "RGBA")
    # celestial whale: body, tail, fins — drawn as smooth polygons
    body = [(120, 900), (300, 790), (560, 740), (800, 790), (950, 900),
            (820, 990), (520, 1030), (280, 990)]
    d.polygon(body, fill=(52, 84, 168, 255))
    # moonlit gradient bands, masked to the body silhouette so they never spill
    bands = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    db = ImageDraw.Draw(bands)
    for i, yy in enumerate(range(770, 1010, 40)):
        db.line([120, yy + 60, 950, yy], fill=(120, 170, 255, 60 - i * 6), width=22)
    mask = Image.new("L", (W, H), 0)
    ImageDraw.Draw(mask).polygon(body, fill=255)
    img.paste(Image.alpha_composite(img, bands), (0, 0), mask)
    d = ImageDraw.Draw(img, "RGBA")
    d.line([(300, 792), (560, 742), (800, 792)], fill=(190, 225, 255, 220), width=6)
    d.polygon([(950, 900), (1060, 790), (1052, 950), (1070, 1080), (940, 985)], fill=(44, 72, 148, 255))
    d.polygon([(420, 1000), (500, 1180), (580, 1015)], fill=(38, 62, 128, 255))
    for i in range(9):  # glowing belly runes
        x = 260 + i * 70
        d.ellipse([x, 950, x + 16, 966], fill=GOLD + (230,))
    d.ellipse([250, 850, 278, 878], fill=(255, 255, 255, 255))
    # cloud bands: soft blurred puffs on their own layer
    clouds = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    dc = ImageDraw.Draw(clouds)
    rnd = random.Random(99)
    for y, a in ((1230, 80), (1400, 100), (1600, 120)):
        for _ in range(16):
            x = rnd.uniform(-120, W - 120)
            wdt = rnd.uniform(220, 420)
            dc.ellipse([x, y + rnd.uniform(-24, 24), x + wdt, y + rnd.uniform(70, 110)],
                       fill=(190, 200, 255, a))
    img.alpha_composite(clouds.filter(ImageFilter.GaussianBlur(18)))
    d = ImageDraw.Draw(img, "RGBA")
    img = glow(img, 300, 880, 200, GOLD, 70)
    return img.convert("RGB")


def scene4():
    img = sky(INDIGO, (84, 32, 120)).convert("RGBA")
    stars(img, 300, 44)
    img = glow(img, 540, 620, 460, GOLD, 120)
    d = ImageDraw.Draw(img, "RGBA")
    # floating island
    d.polygon([(240, 1080), (840, 1080), (660, 1420), (540, 1560), (420, 1420)], fill=(26, 14, 58, 255))
    d.ellipse([200, 1020, 880, 1140], fill=(40, 22, 84, 255))
    # crystal lighthouse
    d.polygon([(470, 1080), (610, 1080), (575, 700), (505, 700)], fill=(52, 30, 100, 255))
    crystal(d, 540, 610, 130, GOLD)
    for r in (190, 260):
        d.ellipse([540 - r, 610 - r * 0.4, 540 + r, 610 + r * 0.4], outline=GOLD + (170,), width=7)
    for fx, fy, fs in ((300, 1180, 60), (790, 1220, 46), (620, 1300, 38)):
        crystal(d, fx, fy, fs, TEAL)
    return img.convert("RGB")


def scene5():
    img = sky((24, 8, 54), MAGENTA).convert("RGBA")
    stars(img, 280, 55)
    img = planet(img, 880, 260, 130, GOLD, PEACH, rings=True)
    img = planet(img, 150, 520, 74, TEAL, VIOLET, rings=False)
    img = glow(img, 540, 760, 430, MAGENTA, 120)
    d = ImageDraw.Draw(img, "RGBA")
    cx, base, s = 540, 1720, 900
    # sorceress: gown, head, halo rings, raised arms
    d.polygon([(cx - 300, base), (cx - 60, base - s * 0.55), (cx + 60, base - s * 0.55), (cx + 300, base)], fill=(20, 8, 44, 255))
    d.ellipse([cx - 78, base - s * 0.86, cx + 78, base - s * 0.62], fill=(16, 6, 36, 255))
    for r in (150, 205):
        d.ellipse([cx - r, base - s * 0.74 - r * 0.36, cx + r, base - s * 0.74 + r * 0.36], outline=GOLD + (220,), width=9)
    d.line([cx - 60, base - s * 0.5, cx - 300, base - s * 0.78], fill=(16, 6, 36, 255), width=44)
    d.line([cx + 60, base - s * 0.5, cx + 300, base - s * 0.78], fill=(16, 6, 36, 255), width=44)
    crystal(d, cx - 310, base - s * 0.82, 40, TEAL)
    crystal(d, cx + 310, base - s * 0.82, 40, TEAL)
    crystal(d, cx, base - s * 0.42, 54)
    ridge(d, 1800, 60, (12, 5, 30, 255), 6)
    return img.convert("RGB")


def scene6():
    img = sky((8, 20, 54), (24, 70, 110)).convert("RGBA")
    stars(img, 340, 66)
    d = ImageDraw.Draw(img, "RGBA")
    # constellation stag: bright points joined by lines
    pts = [(240, 1180), (330, 980), (470, 900), (640, 930), (760, 800), (830, 620),
           (760, 470), (880, 380), (960, 520), (900, 700), (700, 1080), (690, 1330),
           (560, 1100), (430, 1340), (400, 1090)]
    for i in range(len(pts) - 1):
        d.line([pts[i], pts[i + 1]], fill=(170, 230, 255, 170), width=5)
    for (x, y) in pts:
        r = 13
        d.ellipse([x - r, y - r, x + r, y + r], fill=(235, 250, 255, 255))
        d.line([x - 34, y, x + 34, y], fill=(235, 250, 255, 160), width=4)
        d.line([x, y - 34, x, y + 34], fill=(235, 250, 255, 160), width=4)
    img = glow(img, 640, 860, 480, TEAL, 80)
    d = ImageDraw.Draw(img, "RGBA")
    ridge(d, 1700, 120, (10, 16, 40, 255), 8)
    sx, sy = traveller(d, 300, 1800, 300)
    crystal(d, sx, sy, 32)
    return img.convert("RGB")


def scene7():
    img = sky((6, 4, 26), (70, 16, 84)).convert("RGBA")
    stars(img, 260, 77)
    img = glow(img, 540, 860, 620, GOLD, 150)
    d = ImageDraw.Draw(img, "RGBA")
    # eclipse portal: gold ring, dark disc, rays
    for r, a, wdt in ((430, 120, 26), (360, 190, 20), (295, 255, 16)):
        d.ellipse([540 - r, 860 - r, 540 + r, 860 + r], outline=GOLD + (a,), width=wdt)
    d.ellipse([540 - 250, 860 - 250, 540 + 250, 860 + 250], fill=(8, 4, 22, 255))
    for a in range(0, 360, 15):
        rad = math.radians(a)
        d.line([540 + 470 * math.cos(rad), 860 + 470 * math.sin(rad),
                540 + 560 * math.cos(rad), 860 + 560 * math.sin(rad)], fill=GOLD + (190,), width=7)
    crystal(d, 540, 860, 90, TEAL)
    ridge(d, 1680, 100, (12, 6, 30, 255), 9)
    sx, sy = traveller(d, 540, 1820, 380)
    crystal(d, sx, sy, 38)
    return img.convert("RGB")


def scene8():
    img = sky((40, 16, 74), PEACH).convert("RGBA")
    # dawn bands
    d = ImageDraw.Draw(img, "RGBA")
    for i, col in enumerate((MAGENTA, PEACH, GOLD)):
        y = 1050 + i * 130
        d.rectangle([0, y, W, y + 130], fill=col + (70,))
    stars(img, 160, 88, ymax=700)
    img = glow(img, 540, 1080, 520, GOLD, 170)
    d = ImageDraw.Draw(img, "RGBA")
    d.ellipse([540 - 190, 890, 540 + 190, 1270], fill=(255, 226, 150, 255))  # rising sun-moon
    for r in (280, 350):
        d.ellipse([540 - r, 1080 - r * 0.5, 540 + r, 1080 + r * 0.5], outline=(255, 240, 200, 200), width=8)
    ridge(d, 1580, 110, (34, 14, 54, 255), 10)
    ridge(d, 1740, 80, (16, 7, 34, 255), 11)
    sx, sy = traveller(d, 540, 1800, 460)
    crystal(d, sx, sy, 48)
    img = glow(img, sx, sy, 150, GOLD, 170)
    # crystal bell above traveller
    d = ImageDraw.Draw(img, "RGBA")
    crystal(d, 700, 1330, 56, TEAL)
    return img.convert("RGB")


SCENES = [scene1, scene2, scene3, scene4, scene5, scene6, scene7, scene8]
DUR = 7.5  # seconds per scene -> 60 s total


def run(cmd):
    print("+", " ".join(cmd[:6]), "...")
    subprocess.run(cmd, check=True)


def main():
    clips = []
    for i, fn in enumerate(SCENES):
        png = os.path.join(WORK, f"scene{i}.png")
        fn().save(png)
        clip = os.path.join(WORK, f"clip{i}.mp4")
        zoom = "zoompan=z='min(zoom+0.0009,1.14)':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d=225:s=720x1280:fps=30"
        if i % 2 == 1:
            zoom = "zoompan=z='1.14-0.0009*on':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d=225:s=720x1280:fps=30"
        run(["ffmpeg", "-v", "error", "-y", "-loop", "1", "-i", png,
             "-vf", zoom, "-t", str(DUR), "-c:v", "libx264", "-pix_fmt", "yuv420p", clip])
        clips.append(clip)
    listf = os.path.join(WORK, "list.txt")
    with open(listf, "w") as f:
        for c in clips:
            f.write(f"file '{c}'\n")
    silent = os.path.join(WORK, "silent.mp4")
    run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", listf,
         "-c:v", "libx264", "-pix_fmt", "yuv420p", silent])
    # Original score: slow New Age pad chords (Am - F - C - G roots + fifths + shimmer)
    chords = [(220.0, 261.63, 329.63), (174.61, 220.0, 261.63),
              (130.81, 164.81, 196.0), (196.0, 246.94, 293.66)]
    inputs, filters, labels = [], [], []
    for ci, chord in enumerate(chords):
        for fi, freq in enumerate(chord):
            inputs += ["-f", "lavfi", "-i", f"sine=frequency={freq}:duration=15"]
            idx = ci * 3 + fi
            filters.append(f"[{idx}:a]volume=0.16,afade=t=in:st=0:d=2,afade=t=out:st=13:d=2,adelay={ci*15000}|{ci*15000}[c{idx}]")
            labels.append(f"[c{idx}]")
    # shimmer arpeggio sparkle
    inputs += ["-f", "lavfi", "-i", "sine=frequency=1318.5:duration=60"]
    n = len(labels)
    filters.append(f"[{n}:a]volume=0.015,tremolo=f=0.25:d=0.9[sh]")
    labels.append("[sh]")
    filters.append("".join(labels) + f"amix=inputs={len(labels)}:normalize=0,alimiter=limit=0.9[a]")
    audio = os.path.join(WORK, "score.m4a")
    run(["ffmpeg", "-v", "error", "-y"] + inputs + ["-filter_complex", ";".join(filters),
         "-map", "[a]", "-c:a", "aac", audio])
    out = os.path.join(HERE, "video.mp4")
    run(["ffmpeg", "-v", "error", "-y", "-i", silent, "-i", audio,
         "-c:v", "copy", "-c:a", "aac", "-shortest", out])
    print(out)


if __name__ == "__main__":
    sys.exit(main())
