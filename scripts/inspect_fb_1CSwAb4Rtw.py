"""Full-timeline technical verification and source-vs-Roblox comparison sheets for fb_1CSwAb4Rtw."""
from pathlib import Path
import hashlib
import json
import subprocess
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[1]
P = ROOT / "input/fb_1CSwAb4Rtw"
O = ROOT / "output/fb_1CSwAb4Rtw_roblox"
Q = O / "inspection"
Q.mkdir(exist_ok=True)
FFMPEG = "/opt/homebrew/opt/ffmpeg-full/bin/ffmpeg"
FFPROBE = "/opt/homebrew/opt/ffmpeg-full/bin/ffprobe"
V = O / "final_video.mp4"

probe = json.loads(
    subprocess.check_output([FFPROBE, "-v", "error", "-show_streams", "-show_format", "-of", "json", str(V)])
)
v = next(s for s in probe["streams"] if s["codec_type"] == "video")
a = next(s for s in probe["streams"] if s["codec_type"] == "audio")

assert (v["width"], v["height"], v["r_frame_rate"], v["pix_fmt"]) == (1080, 1920, "30/1", "yuv420p"), v
assert v["codec_name"] == "h264" and a["codec_name"] == "aac", (v["codec_name"], a["codec_name"])
nb_frames = int(v["nb_frames"])
dur = float(probe["format"]["duration"])
assert abs(dur - 61.466667) < 0.08, dur
assert abs(nb_frames - 1844) <= 2, nb_frames

# Extract 1 fps frames for source and Roblox final render
for tag, path in [("source", P / "source_h264.mp4"), ("roblox", V)]:
    subprocess.run([
        FFMPEG, "-y", "-v", "error", "-i", str(path),
        "-vf", "fps=1,scale=180:320",
        str(Q / f"{tag}-%03d.jpg"),
    ], check=True)

files = sorted(Q.glob("roblox-*.jpg"))
for page, start in enumerate(range(0, len(files), 30), 1):
    sub = files[start:start + 30]
    sheet = Image.new("RGB", (5 * 360, 6 * 344), "#18232b")
    d = ImageDraw.Draw(sheet)
    for n, fp in enumerate(sub):
        src = Q / fp.name.replace("roblox", "source")
        if not src.exists():
            continue
        x = (n % 5) * 360
        y = (n // 5) * 344
        sheet.paste(Image.open(src), (x, y))
        sheet.paste(Image.open(fp), (x + 180, y))
        d.text((x + 4, y + 323), f"{start + n:02d}s SOURCE | ROBLOX", fill="white")
    sheet.save(Q / f"comparison-{page}.jpg", quality=92)

# Required 3 inspection PNG frames
for n, t in enumerate([17.2, 34.0, 47.0], 1):
    subprocess.run([
        FFMPEG, "-y", "-v", "error", "-ss", str(t), "-i", str(V),
        "-frames:v", "1", str(Q / f"frame-{n}.png"),
    ], check=True)

# Side-by-side comparison MP4
subprocess.run([
    FFMPEG, "-y", "-v", "error",
    "-i", str(P / "source_h264.mp4"),
    "-i", str(V),
    "-filter_complex", "[0:v]scale=540:960,setsar=1[a];[1:v]scale=540:960,setsar=1[b];[a][b]hstack=inputs=2[v]",
    "-map", "[v]", "-map", "1:a:0",
    "-t", "61.466667", "-r", "30",
    "-c:v", "libx264", "-preset", "fast", "-crf", "21",
    "-pix_fmt", "yuv420p", "-c:a", "copy", "-movflags", "+faststart",
    str(O / "source_comparison.mp4"),
], check=True)

report = {
    "technical_pass": True,
    "duration": dur,
    "resolution": [1080, 1920],
    "fps": 30,
    "frames": nb_frames,
    "video": "H.264/yuv420p",
    "audio": "Original reel audio, AAC 192k",
    "source_sha256": hashlib.sha256((P / "source.mp4").read_bytes()).hexdigest(),
    "video_sha256": hashlib.sha256(V.read_bytes()).hexdigest(),
    "visual_story_review": "pending",
}
(O / "qa_report.json").write_text(json.dumps(report, indent=2))
print(json.dumps(report, indent=2))
