#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""compare_frames.py — builds preview deliverables from the rendered frames + final MP4 (needs python3 + Pillow + ffmpeg).

Outputs (08_preview/):
  contact_sheet_S01.png / contact_sheet_S02.png / contact_sheet_S03.png  (3x3 per shot)
  contact_sheet_all.png                                                  (4x3 across the whole film)
  same_frame_compare.png                                                 (source 16-bit PNG vs decoded MP4 frame, 3 frames)
  preview_S01.mp4 / preview_S02.mp4 / preview_S03.mp4                    (960x540 low-bitrate per-shot review clips)
  previews_report.txt
Run from project root:  python3 verify/compare_frames.py
"""
import os
import subprocess
import tempfile
from PIL import Image, ImageDraw, ImageFont, ImageChops, ImageStat

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "08_preview")
MP4 = os.path.join(ROOT, "07_output", "coffee_ad_1080p24.mp4")
FPS = 24.0
SHOTS = [("S01", "shot_01", 1, 120), ("S02", "shot_02", 121, 288), ("S03", "shot_03", 289, 432)]
REPORT = []


def log(s):
    print(s)
    REPORT.append(s)


def font(size):
    for p in ("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"):
        if os.path.exists(p):
            return ImageFont.truetype(p, size)
    return ImageFont.load_default()


def frame_path(shot_dir, f):
    return os.path.join(ROOT, "04_render", shot_dir, f"frame_{f:04d}.png")


def resolve_frame(shot, shot_dir, f):
    if shot == "ALL":
        shot_dir = "shot_01" if f <= 120 else ("shot_02" if f <= 288 else "shot_03")
    return shot_dir, frame_path(shot_dir, f)


def contact_sheet(shot, shot_dir, f0, f1, frames, cols, rows, tw, th, title):
    W = cols * tw + (cols + 1) * 12
    H = 54 + rows * (th + 30) + 12
    sheet = Image.new("RGB", (W, H), (18, 16, 14))
    d = ImageDraw.Draw(sheet)
    d.text((14, 12), title, fill=(240, 222, 190), font=font(24))
    for i, f in enumerate(frames):
        r, c = divmod(i, cols)
        x = 12 + c * (tw + 12)
        y = 54 + r * (th + 30)
        try:
            sd, fp = resolve_frame(shot, shot_dir, f)
            im = Image.open(fp).convert("RGB").resize((tw, th), Image.LANCZOS)
        except Exception as e:
            sd = shot_dir
            im = Image.new("RGB", (tw, th), (60, 0, 0))
            log(f"WARN missing frame {shot} {f}: {e}")
        sheet.paste(im, (x, y))
        d.text((x + 2, y + th + 4), f"{sd[:6]}  frame {f:03d}  t={(f-1)/FPS:.2f}s", fill=(200, 186, 160), font=font(15))
    out = os.path.join(OUT, f"contact_sheet_{shot}.png")
    sheet.save(out)
    log(f"wrote {os.path.relpath(out, ROOT)}  {sheet.size}")


def extract_frame(f, path):
    t = (f - 1) / FPS
    cmd = ["ffmpeg", "-y", "-loglevel", "error", "-ss", f"{t:.4f}", "-i", MP4, "-frames:v", "1", "-q:v", "1", path]
    subprocess.run(cmd, check=True)


def same_frame_compare(frames):
    tw, th = 960, 540
    rows = len(frames)
    W, H = tw * 2 + 36, rows * (th + 44) + 16
    canvas = Image.new("RGB", (W, H), (18, 16, 14))
    d = ImageDraw.Draw(canvas)
    with tempfile.TemporaryDirectory() as td:
        for i, f in enumerate(frames):
            y = 16 + i * (th + 44)
            src = Image.open(frame_path("shot_01" if f <= 120 else ("shot_02" if f <= 288 else "shot_03"), f)).convert("RGB").resize((tw, th), Image.LANCZOS)
            mp4_path = os.path.join(td, f"mp4_{f}.png")
            extract_frame(f, mp4_path)
            dec = Image.open(mp4_path).convert("RGB").resize((tw, th), Image.LANCZOS)
            canvas.paste(src, (12, y + 26))
            canvas.paste(dec, (24 + tw, y + 26))
            diff = ImageChops.difference(src, dec)
            mean_abs = sum(ImageStat.Stat(diff).mean) / 3.0
            d.text((14, y + 2), f"frame {f:03d} (t={(f-1)/FPS:.2f}s)  |  LEFT: 04_render/{'shot_01' if f <= 120 else ('shot_02' if f <= 288 else 'shot_03')}/frame_{f:04d}.png (16-bit PNG source)   RIGHT: 07_output/coffee_ad_1080p24.mp4 decoded frame   mean|delta|={mean_abs:.2f}/255",
                   fill=(230, 214, 186), font=font(16))
    out = os.path.join(OUT, "same_frame_compare.png")
    canvas.save(out)
    log(f"wrote {os.path.relpath(out, ROOT)}  {canvas.size}")


def preview_clip(shot, f0, f1):
    t0 = (f0 - 1) / FPS
    dur = (f1 - f0 + 1) / FPS
    out = os.path.join(OUT, f"preview_{shot}.mp4")
    cmd = ["ffmpeg", "-y", "-loglevel", "error", "-ss", f"{t0:.4f}", "-t", f"{dur:.4f}", "-i", MP4,
           "-vf", "scale=960:540:flags=lanczos", "-c:v", "libx264", "-preset", "veryfast", "-crf", "30", "-pix_fmt", "yuv420p",
           "-c:a", "aac", "-b:a", "96k", "-movflags", "+faststart", out]
    subprocess.run(cmd, check=True)
    log(f"wrote {os.path.relpath(out, ROOT)}  {os.path.getsize(out)/1e6:.2f} MB  ({dur:.2f}s)")


def main():
    os.makedirs(OUT, exist_ok=True)
    for shot, sd, f0, f1 in SHOTS:
        n = 9
        frames = sorted(set(round(f0 + k * (f1 - f0) / (n - 1)) for k in range(n)))
        contact_sheet(shot, sd, f0, f1, frames, 3, 3, 608, 342, f"MORNROAST  |  {shot}  frames {f0}-{f1}  ({(f1-f0+1)/FPS:.2f}s)")
    all_frames = sorted(set(round(1 + k * 431 / 11) for k in range(12)))
    contact_sheet("ALL", "shot_01", 1, 432, all_frames, 4, 3, 456, 256, "MORNROAST  |  FULL FILM 18.0 s  |  12-frame overview")
    same_frame_compare([60, 220, 400])
    for shot, sd, f0, f1 in SHOTS:
        preview_clip(shot, f0, f1)
    with open(os.path.join(OUT, "previews_report.txt"), "w", encoding="utf-8") as fh:
        fh.write("\n".join(REPORT) + "\n")


if __name__ == "__main__":
    main()