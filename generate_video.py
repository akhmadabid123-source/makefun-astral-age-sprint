#!/usr/bin/env python3
"""Astral Age Sprint — generate the 60s vertical pilot video.

Original procedural video, made entirely by this script: no borrowed
clips, art, music or footage. Eight shots (7.5s each) of an 80s New Age
space-magic fantasy: a hooded traveller meets a glowing nebula, chrome
geometry and sigils, and returns in the last shot. Stills are rendered
with Pillow + numpy, animated with a slow zoom in ffmpeg, and the synth
pad soundtrack is synthesised here too (numpy -> WAV -> AAC).

Run:  python3 generate_video.py   (needs ffmpeg/ffprobe on PATH)
Out:  video.mp4 (1080x1920, H.264 + AAC, 60s), keyframes.jpg (sheet)
"""
import math
import os
import random
import struct
import subprocess
import sys
import wave

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

W, H = 1080, 1920
FPS = 24
SHOT = 7.5
DURATION = 60.0
SEED = 11
HERE = os.path.dirname(os.path.abspath(__file__))
FONT_BIG = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"


def nebula(rng, palette, n_blobs=46):
    """Dark cosmic sky: vertical gradient + blurred colour blobs + stars."""
    arr = np.zeros((H, W, 3), dtype=np.float32)
    top = np.array([5, 3, 18], dtype=np.float32)
    bot = np.array([20, 7, 38], dtype=np.float32)
    t = np.linspace(0, 1, H)[:, None, None]
    arr += top * (1 - t) + bot * t
    yy, xx = np.mgrid[0:H, 0:W]
    for _ in range(n_blobs):
        cx, cy = rng.uniform(0, W), rng.uniform(0, H)
        r = rng.uniform(150, 480)
        col = np.array(rng.choice(palette), dtype=np.float32)
        g = np.exp(-((xx - cx) ** 2 + (yy - cy) ** 2) / (2 * r * r))
        arr += g[:, :, None] * col * rng.uniform(0.10, 0.30)
    mx = float(arr.max())
    if mx > 175:  # keep the sky dark: nebula glows, never white-out
        arr *= 175.0 / mx
    img = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), "RGB")
    img = img.filter(ImageFilter.GaussianBlur(18))
    d = ImageDraw.Draw(img)
    for _ in range(900):  # stars
        x, y = rng.uniform(0, W), rng.uniform(0, H)
        s = rng.uniform(0.6, 2.6)
        b = int(rng.uniform(120, 255))
        warm = rng.random() < 0.25
        col = (b, int(b * 0.85), int(b * 0.7)) if warm else (b, b, min(255, b + 15))
        d.ellipse([x - s, y - s, x + s, y + s], fill=col)
    for _ in range(28):  # bright hero stars with cross sparkle
        x, y = rng.uniform(60, W - 60), rng.uniform(60, H - 60)
        r = rng.uniform(3, 7)
        d.line([x - r * 3, y, x + r * 3, y], fill=(255, 255, 255), width=2)
        d.line([x, y - r * 3, x, y + r * 3], fill=(255, 255, 255), width=2)
        d.ellipse([x - r, y - r, x + r, y + r], fill=(255, 255, 255))
    return img


def glow_layer(img, draw_fn, blur=14, alpha=255):
    """Draw shapes on a layer, blur it, composite as a glow."""
    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    draw_fn(ImageDraw.Draw(layer))
    layer = layer.filter(ImageFilter.GaussianBlur(blur))
    img.paste(Image.alpha_composite(img.convert("RGBA"), layer), (0, 0))
    return img.convert("RGB")


def ringed_planet(d, cx, cy, r, col=(255, 190, 120)):
    d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=col)
    d.ellipse([cx - r, cy - r, cx + r * 0.55, cy + r * 0.55],
              fill=(255, 230, 190))
    for k, wdt in ((2.1, 10), (1.7, 6)):
        d.ellipse([cx - r * k, cy - r * 0.32, cx + r * k, cy + r * 0.32],
                  outline=(200, 220, 255), width=wdt)


def chrome_pyramid(d, cx, base_y, hw, ht):
    pts = [(cx, base_y - ht), (cx - hw, base_y), (cx + hw, base_y)]
    d.polygon(pts, fill=(150, 160, 190))
    d.polygon([(cx, base_y - ht), (cx, base_y), (cx + hw, base_y)],
              fill=(210, 220, 240))
    d.polygon(pts, outline=(255, 255, 255), width=6)
    d.line([cx, base_y - ht, cx, base_y], fill=(255, 255, 255), width=4)


def traveller(d, cx, feet_y, scale=1.0, rim=(140, 220, 255), staff=True):
    """Hooded traveller silhouette, dark cloak with a glowing rim."""
    s = scale
    body = (20, 16, 44)
    hood_cx, hood_cy, hr = cx, feet_y - 430 * s, 78 * s
    d.polygon([(cx - 150 * s, feet_y), (cx - 95 * s, feet_y - 330 * s),
               (cx - 60 * s, hood_cy - 40 * s), (cx + 60 * s, hood_cy - 40 * s),
               (cx + 95 * s, feet_y - 330 * s), (cx + 150 * s, feet_y)],
              fill=body)
    d.polygon([(cx - hr, hood_cy + 10 * s), (cx - hr * 0.55, hood_cy - hr * 1.25),
               (cx + hr * 0.55, hood_cy - hr * 1.25), (cx + hr, hood_cy + 10 * s)],
              fill=body)
    d.ellipse([cx - hr * 0.72, hood_cy - hr * 0.55, cx + hr * 0.72,
               hood_cy + hr * 0.75], fill=(4, 3, 10))  # face shadow
    # rim light on the cloak's right edge
    d.line([cx + 60 * s, hood_cy - 40 * s, cx + 95 * s, feet_y - 330 * s,
            cx + 150 * s, feet_y], fill=rim, width=7)
    d.arc([cx - hr, hood_cy - hr * 1.25, cx + hr, hood_cy + hr],
          start=300, end=60, fill=rim, width=6)
    if staff:
        sx = cx + 185 * s
        d.line([sx, feet_y, sx, feet_y - 560 * s], fill=(60, 50, 80), width=10)
        d.ellipse([sx - 34 * s, feet_y - 610 * s, sx + 34 * s, feet_y - 542 * s],
                  fill=(180, 240, 255))
        d.ellipse([sx - 18 * s, feet_y - 594 * s, sx + 18 * s, feet_y - 558 * s],
                  fill=(255, 255, 255))


def sigil(d, cx, cy, r, col=(120, 240, 255)):
    d.ellipse([cx - r, cy - r, cx + r, cy + r], outline=col, width=5)
    d.ellipse([cx - r * 0.72, cy - r * 0.72, cx + r * 0.72, cy + r * 0.72],
              outline=col, width=3)
    for k in range(8):
        a = math.pi * k / 4
        x1, y1 = cx + math.cos(a) * r * 0.72, cy + math.sin(a) * r * 0.72
        x2, y2 = cx + math.cos(a) * r, cy + math.sin(a) * r
        d.line([x1, y1, x2, y2], fill=col, width=4)
    for k in range(5):
        a = math.pi * (k * 2 + 1) / 5 - math.pi / 2
        x, y = cx + math.cos(a) * r * 0.5, cy + math.sin(a) * r * 0.5
        d.ellipse([x - 10, y - 10, x + 10, y + 10], fill=col)


def title_text(img, text, y, size=110, col=(235, 240, 255)):
    d = ImageDraw.Draw(img)
    f = ImageFont.truetype(FONT_BIG, size)
    bb = d.textbbox((0, 0), text, font=f)
    d.text(((W - (bb[2] - bb[0])) / 2, y), text, font=f, fill=col,
           stroke_width=2, stroke_fill=(20, 10, 40))
    return img


def shot(i, rng):
    palettes = [
        [(150, 60, 200), (60, 120, 255), (255, 90, 160)],
        [(60, 200, 220), (120, 80, 255), (255, 170, 90)],
        [(255, 120, 180), (90, 60, 220), (60, 220, 190)],
        [(140, 90, 255), (255, 200, 110), (70, 160, 255)],
    ]
    img = nebula(rng, palettes[i % len(palettes)])
    d = ImageDraw.Draw(img)
    if i == 0:  # opening: traveller + ringed planet + title
        ringed_planet(d, 540, 520, 210)
        img = glow_layer(img, lambda g: g.ellipse(
            [330, 310, 750, 730], outline=(255, 200, 140), width=10), blur=20)
        traveller(ImageDraw.Draw(img), 540, 1560, scale=1.15)
        title_text(img, "ASTRAL AGE", 240)
        title_text(img, "one minute of star magic", 380, size=44,
                   col=(190, 210, 255))
    elif i == 1:  # chrome pyramid + sigil, traveller walking in
        chrome_pyramid(d, 540, 1250, 380, 620)
        img = glow_layer(img, lambda g: sigil(g, 540, 620, 210), blur=16)
        traveller(ImageDraw.Draw(img), 300, 1620, scale=0.8)
    elif i == 2:  # crystal cluster under a bright star
        for cx, ch, cw in ((300, 700, 130), (540, 950, 170), (790, 760, 120)):
            d.polygon([(cx - cw, 1500), (cx - cw * 0.45, 1500 - ch),
                       (cx + cw * 0.45, 1500 - ch), (cx + cw, 1500)],
                      fill=(120, 200, 230), outline=(230, 250, 255), width=5)
            d.polygon([(cx, 1500 - ch), (cx + cw * 0.45, 1500 - ch),
                       (cx + cw, 1500)], fill=(190, 235, 255))
        img = glow_layer(img, lambda g: g.ellipse(
            [440, 300, 640, 500], fill=(255, 240, 200)), blur=30)
    elif i == 3:  # staff raised, sigil burst
        img = glow_layer(img, lambda g: sigil(g, 540, 700, 330,
                                              (170, 240, 255)), blur=18)
        traveller(ImageDraw.Draw(img), 540, 1580, scale=1.1)
        img = glow_layer(img, lambda g: g.ellipse(
            [700, 880, 800, 980], fill=(200, 245, 255)), blur=22)
    elif i == 4:  # chrome torus tunnel
        for r in (560, 430, 300, 190):
            d.ellipse([540 - r, 860 - r * 0.62, 540 + r, 860 + r * 0.62],
                      outline=(180, 220, 255), width=10)
        d.ellipse([540 - 120, 860 - 75, 540 + 120, 860 + 75],
                  fill=(230, 240, 255))
        traveller(ImageDraw.Draw(img), 540, 1560, scale=0.9)
    elif i == 5:  # constellation sigils, traveller reaching
        for cx, cy, r in ((300, 480, 130), (760, 620, 160), (520, 980, 110),
                          (820, 1150, 90)):
            sigil(d, cx, cy, r, (150, 230, 255))
        d.line([300, 480, 760, 620, 520, 980, 820, 1150],
               fill=(200, 220, 255), width=4)
        traveller(ImageDraw.Draw(img), 420, 1620, scale=0.95)
    elif i == 6:  # ridge at nebula sunrise
        d.polygon([(0, 1920), (0, 1450), (380, 1280), (700, 1420),
                   (1080, 1300), (1080, 1920)], fill=(14, 10, 34))
        img = glow_layer(img, lambda g: g.ellipse(
            [340, 900, 740, 1300], fill=(255, 190, 130)), blur=34)
        traveller(ImageDraw.Draw(img), 540, 1470, scale=1.0)
    else:  # closing: traveller returns before the great portal sigil
        img = glow_layer(img, lambda g: sigil(g, 540, 780, 430,
                                              (190, 220, 255)), blur=20)
        ringed_planet(d, 540, 780, 150, col=(255, 210, 150))
        traveller(ImageDraw.Draw(img), 540, 1600, scale=1.2)
        title_text(img, "ASTRAL AGE", 1680, size=72, col=(210, 225, 255))
    return img.convert("RGB")


def make_audio(path):
    """60s synth pad: Am9 - Fmaj7 - Cmaj7 - G6, sparkle arpeggio, drone."""
    sr = 22050
    n = int(DURATION * sr)
    t = np.arange(n) / sr
    chords = [  # (freqs, start)
        ([110.0, 164.81, 196.0, 246.94, 329.63], 0.0),
        ([87.31, 174.61, 220.0, 261.63, 329.63], 15.0),
        ([130.81, 164.81, 196.0, 246.94, 329.63], 30.0),
        ([98.0, 146.83, 196.0, 246.94, 293.66], 45.0),
    ]
    y = np.zeros(n)
    for freqs, start in chords:
        seg = np.zeros(n)
        for f in freqs:
            for det in (-1.003, 1.0, 1.004):
                seg += np.sin(2 * np.pi * f * det * t)
        env = np.clip((t - start) / 4.0, 0, 1) * np.clip(
            (start + 15.0 - t) / 4.0, 0, 1)
        env = np.where((t >= start) & (t < start + 15.0), env, 0)
        y += seg * env * 0.05
    y += 0.03 * np.sin(2 * np.pi * 55.0 * t)  # low drone
    rng = np.random.default_rng(7)
    penta = [440.0, 523.25, 587.33, 659.25, 783.99, 880.0, 1046.5]
    for k in range(48):  # sparkle notes
        st = rng.uniform(1.0, 58.0)
        f = float(rng.choice(penta))
        idx = (t >= st) & (t < st + 1.6)
        y[idx] += 0.12 * np.sin(2 * np.pi * f * t[idx]) * np.exp(
            -(t[idx] - st) * 2.2)
    y = np.clip(y / max(1.0, np.max(np.abs(y)) * 1.05), -0.95, 0.95)
    pcm = (y * 32767).astype(np.int16)
    with wave.open(path, "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sr)
        wf.writeframes(pcm.tobytes())


def run(cmd):
    print("+", " ".join(cmd), flush=True)
    subprocess.run(cmd, check=True)


def main():
    rng = random.Random(SEED)
    stills = []
    for i in range(8):
        p = os.path.join(HERE, f"shot-{i}.png")
        shot(i, rng).save(p)
        stills.append(p)
        print("shot", i, "->", p, flush=True)
    audio = os.path.join(HERE, "pad.wav")
    make_audio(audio)
    # Assemble one shot at a time (a single 8-way filter graph OOM-kills
    # this VM: ffmpeg died with SIGKILL). Each shot becomes a small
    # segment MP4 with a slow push-in; the segments are then concatenated
    # without re-encoding and muxed with the synth audio.
    nframes = int(SHOT * FPS)
    segs = []
    for i, p in enumerate(stills):
        seg = os.path.join(HERE, f"seg-{i}.mp4")
        vf = (f"scale=1296:2304,"
              f"crop=1080:1920:x='(in_w-out_w)*n/{nframes - 1}':"
              f"y='(in_h-out_h)*n/{nframes - 1}',format=yuv420p")
        if i == 0:
            vf += ",fade=t=in:st=0:d=0.6"
        if i == 7:
            vf += f",fade=t=out:st={SHOT - 0.6}:d=0.6"
        run(["ffmpeg", "-y", "-v", "error", "-loop", "1", "-framerate",
             str(FPS), "-t", str(SHOT), "-i", p, "-vf", vf, "-an",
             "-c:v", "libx264", "-pix_fmt", "yuv420p", "-r", str(FPS),
             seg])
        segs.append(seg)
    lst = os.path.join(HERE, "segments.txt")
    with open(lst, "w") as fh:
        for s in segs:
            fh.write(f"file '{s}'\n")
    tmp = os.path.join(HERE, "video-novideo.mp4")
    run(["ffmpeg", "-y", "-v", "error", "-f", "concat", "-safe", "0",
         "-i", lst, "-c", "copy", tmp])
    video = os.path.join(HERE, "video.mp4")
    run(["ffmpeg", "-y", "-v", "error", "-i", tmp, "-i", audio,
         "-map", "0:v", "-map", "1:a", "-c:v", "copy", "-c:a", "aac",
         "-b:a", "128k", "-shortest", "-movflags", "+faststart", video])
    for s in segs + [tmp, lst]:
        os.remove(s)
    # keyframes sheet, exactly per RULES.txt
    os.chdir(HERE)
    d = subprocess.check_output(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration",
         "-of", "csv=p=0", "video.mp4"], text=True).strip()
    print("duration:", d, flush=True)
    for i in range(8):
        tt = (i + 0.5) * float(d) / 8
        run(["ffmpeg", "-v", "error", "-y", "-ss", f"{tt:.3f}", "-i",
             "video.mp4", "-frames:v", "1", "-vf",
             "scale=248:441:force_original_aspect_ratio=decrease,"
             "pad=248:441:(ow-iw)/2:(oh-ih)/2:black", f"still-{i}.png"])
    run(["ffmpeg", "-v", "error", "-y", "-i", "still-%d.png", "-vf",
         "tile=4x2:padding=4:color=black", "-frames:v", "1", "-q:v", "3",
         "keyframes.jpg"])
    print("done:", video, "keyframes.jpg", flush=True)


if __name__ == "__main__":
    main()
