#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""make_previews_from_mp4.py — build 08_preview deliverables from the final MP4 alone
(plus optional source PNGs for the same-frame comparison), for machines where the
432-frame 16-bit PNG sequence is not unpacked locally.

Usage:
  python3 verify/make_previews_from_mp4.py <final.mp4> <out_preview_dir> [<src_png_root>]

<src_png_root> should contain shot_01/frame_0060.png, shot_02/frame_0220.png, shot_03/frame_0400.png.
Outputs into <out_preview_dir>: contact_sheet_S01/02/03.png, contact_sheet_all.png,
same_frame_compare.png, preview_S01/02/03.mp4, previews_report.txt
"""
import os
import sys
import subprocess
import tempfile
from PIL import Image, ImageDraw, ImageFont, ImageChops, ImageStat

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


def shot_of(f):
    return "shot_01" if f <= 120 else ("shot_02" if f <= 288 else "shot_03")


def extract_frame(mp4, f, path, width=None):
    t = (f - 1) / FPS
    cmd = ["ffmpeg", "-y", "-loglevel", "error", "-ss", f"{t:.4f}", "-i", mp4, "-frames:v", "1"]
    if width:
        cmd += ["-vf", f"scale={width}:-2:flags=lanczos"]
    cmd += [path]
    subprocess.run(cmd, check=True)


def contact_sheet(mp4, outdir, shot, frames, cols, rows, tw, th, title):
    W = cols * tw + (cols + 1) * 12
    H = 54 + rows * (th + 30) + 12
    sheet = Image.new("RGB", (W, H), (18, 16, 14))
    d = ImageDraw.Draw(sheet)
    d.text((14, 12), title, fill=(240, 222, 190), font=font(24))
    with tempfile.TemporaryDirectory() as td:
        for i, f in enumerate(frames):
            r, c = divmod(i, cols)
            x = 12 + c * (tw + 12)
            y = 54 + r * (th + 30)
            tmp = os.path.join(td, f"f{f:04d}.png")
            extract_frame(mp4, f, tmp, width=tw)
            im = Image.open(tmp).convert("RGB").resize((tw, th), Image.LANCZOS)
            sheet.paste(im, (x, y))
            sd = shot if shot != "ALL" else shot_of(f)
            d.text((x + 2, y + th + 4), f"{sd}  frame {f:03d}  t={(f-1)/FPS:.2f}s", fill=(200, 186, 160), font=font(15))
    out = os.path.join(outdir, f"contact_sheet_{'all' if shot == 'ALL' else shot}.png")
    sheet.save(out)
    log(f"wrote {os.path.relpath(out, outdir)}  {sheet.size}")


def same_frame_compare(mp4, outdir, srcdir, frames):
    tw, th = 960, 540
    rows = len(frames)
    W, H = tw * 2 + 36, rows * (th + 44) + 16
    canvas = Image.new("RGB", (W, H), (18, 16, 14))
    d = ImageDraw.Draw(canvas)
    with tempfile.TemporaryDirectory() as td:
        for i, f in enumerate(frames):
            y = 16 + i * (th + 44)
            sd = shot_of(f)
            src_path = os.path.join(srcdir, sd, f"frame_{f:04d}.png") if srcdir else None
            if not src_path or not os.path.exists(src_path):
                msg = f"frame {f:03d}: source PNG not present locally; skipped"
                d.text((14, y + 2), msg, fill=(230, 214, 186), font=font(16))
                log("WARN " + msg)
                continue
            src = Image.open(src_path).convert("RGB").resize((tw, th), Image.LANCZOS)
            mp4_path = os.path.join(td, f"mp4_{f}.png")
            extract_frame(mp4, f, mp4_path, width=1920)
            dec = Image.open(mp4_path).convert("RGB").resize((tw, th), Image.LANCZOS)
            canvas.paste(src, (12, y + 26))
            canvas.paste(dec, (24 + tw, y + 26))
            diff = ImageChops.difference(src, dec)
            mean_abs = sum(ImageStat.Stat(diff).mean) / 3.0
            d.text((14, y + 2), f"frame {f:03d} (t={(f-1)/FPS:.2f}s)  |  LEFT: 04_render/{sd}/frame_{f:04d}.png (16-bit PNG source)   RIGHT: 07_output/coffee_ad_1080p24.mp4 decoded frame   mean|delta|={mean_abs:.2f}/255",
                   fill=(230, 214, 186), font=font(16))
            log(f"same-frame frame {f:03d} ({sd}): source-vs-mp4 mean|delta| = {mean_abs:.2f}/255")
    out = os.path.join(outdir, "same_frame_compare.png")
    canvas.save(out)
    log(f"wrote {os.path.relpath(out, outdir)}  {canvas.size}")


def preview_clip(mp4, outdir, shot, f0, f1):
    t0 = (f0 - 1) / FPS
    dur = (f1 - f0 + 1) / FPS
    out = os.path.join(outdir, f"preview_{shot}.mp4")
    cmd = ["ffmpeg", "-y", "-loglevel", "error", "-ss", f"{t0:.4f}", "-t", f"{dur:.4f}", "-i", mp4,
           "-vf", "scale=960:540:flags=lanczos", "-c:v", "libx264", "-preset", "veryfast", "-crf", "30", "-pix_fmt", "yuv420p",
           "-c:a", "aac", "-b:a", "96k", "-movflags", "+faststart", out]
    subprocess.run(cmd, check=True)
    log(f"wrote {os.path.relpath(out, outdir)}  {os.path.getsize(out)/1e6:.2f} MB  ({dur:.2f}s)")


def main():
    if len(sys.argv) < 3:
        print(__doc__)
        sys.exit(2)
    mp4 = os.path.abspath(sys.argv[1])
    outdir = os.path.abspath(sys.argv[2])
    srcdir = os.path.abspath(sys.argv[3]) if len(sys.argv) > 3 and sys.argv[3] else None
    os.makedirs(outdir, exist_ok=True)
    log(f"source mp4: {mp4}  ({os.path.getsize(mp4)} bytes)")
    for shot, sd, f0, f1 in SHOTS:
        n = 9
        frames = sorted(set(round(f0 + k * (f1 - f0) / (n - 1)) for k in range(n)))
        contact_sheet(mp4, outdir, shot, frames, 3, 3, 608, 342, f"MORNROAST  |  {shot}  frames {f0}-{f1}  ({(f1-f0+1)/FPS:.2f}s)")
    all_frames = sorted(set(round(1 + k * 431 / 11) for k in range(12)))
    contact_sheet(mp4, outdir, "ALL", all_frames, 4, 3, 456, 256, "MORNROAST  |  FULL FILM 18.0 s  |  12-frame overview")
    same_frame_compare(mp4, outdir, srcdir, [60, 220, 400])
    for shot, sd, f0, f1 in SHOTS:
        preview_clip(mp4, outdir, shot, f0, f1)
    with open(os.path.join(outdir, "previews_report.txt"), "w", encoding="utf-8") as fh:
        fh.write("\n".join(REPORT) + "\n")


if __name__ == "__main__":
    main()