#!/usr/bin/env bash
# verify_video.sh — ffprobe audit of 07_output/coffee_ad_1080p24.mp4 -> verify/ffprobe.txt + verify/video_report.txt
set -uo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
MP4="$ROOT/07_output/coffee_ad_1080p24.mp4"
mkdir -p "$ROOT/verify"
if ! command -v ffprobe >/dev/null 2>&1; then echo "ffprobe not found"; exit 2; fi
ffprobe -v error -show_format -show_streams -of json "$MP4" > "$ROOT/verify/ffprobe.txt" || { echo "ffprobe failed"; exit 2; }
python3 - "$ROOT" <<'PY'
import json, sys, os
root = sys.argv[1]
d = json.load(open(os.path.join(root, "verify", "ffprobe.txt"), encoding="utf-8"))
fmt = d["format"]
streams = d["streams"]
v = [s for s in streams if s["codec_type"] == "video"][0]
a = [s for s in streams if s["codec_type"] == "audio"][0]
dur = float(fmt["duration"])
checks = []
def chk(name, cond, detail=""):
    checks.append((name, bool(cond), detail))
chk("container format contains mp4", "mp4" in fmt["format_name"].lower(), fmt["format_name"])
chk("duration == 18.00 s (±0.05)", abs(dur - 18.0) <= 0.05, f"{dur:.3f} s")
chk("video codec h264", v["codec_name"] == "h264", v["codec_name"])
chk("resolution 1920x1080", (v["width"], v["height"]) == (1920, 1080), f"{v['width']}x{v['height']}")
chk("frame rate 24/1", v["r_frame_rate"] == "24/1" and v["avg_frame_rate"] == "24/1", f"{v['r_frame_rate']} / {v['avg_frame_rate']}")
chk("pixel format yuv420p", v["pix_fmt"] == "yuv420p", v["pix_fmt"])
nb = int(v.get("nb_frames", 0))
chk("frame count == 432", nb == 432, f"{nb} frames")
chk("video bitrate reasonable (>4 Mbps)", int(fmt.get("bit_rate", 0)) > 4_000_000, f"{int(fmt.get('bit_rate',0))/1e6:.2f} Mb/s total")
chk("audio codec aac", a["codec_name"] == "aac", a["codec_name"])
chk("audio 48000 Hz stereo", int(a["sample_rate"]) == 48000 and int(a["channels"]) == 2, f"{a['sample_rate']} Hz / {a['channels']} ch")
chk("audio track length ~18 s", abs(float(a.get("duration", dur)) - 18.0) <= 0.08, a.get("duration", "?"))
lines = ["=== verify_video.sh :: 07_output/coffee_ad_1080p24.mp4 ==="]
for n, ok, det in checks:
    lines.append(f"[{'PASS' if ok else 'FAIL'}] {n}" + (f" :: {det}" if det else ""))
lines.append(f"SUMMARY: {sum(1 for _,ok,_ in checks if ok)} passed, {sum(1 for _,ok,_ in checks if not ok)} failed")
open(os.path.join(root, "verify", "video_report.txt"), "w", encoding="utf-8").write("\n".join(lines) + "\n")
print("\n".join(lines))
sys.exit(0 if all(ok for _, ok, _ in checks) else 1)
PY