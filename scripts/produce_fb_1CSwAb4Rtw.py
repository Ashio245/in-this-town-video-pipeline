"""Render all 1,844 frames of fb_1CSwAb4Rtw in parallel EEVEE workers and mux original audio."""
from pathlib import Path
import concurrent.futures
import subprocess

ROOT = Path(__file__).resolve().parents[1]
O = ROOT / "output/fb_1CSwAb4Rtw_roblox"
SRC = ROOT / "input/fb_1CSwAb4Rtw/source.mp4"
FFMPEG = "/opt/homebrew/opt/ffmpeg-full/bin/ffmpeg"
BLENDER = "/opt/homebrew/bin/blender"
N_FRAMES = 1844
CHUNK = 308  # 6 segments covering frames 0..1843


def render_part(idx):
    start = idx * CHUNK
    end = min(N_FRAMES - 1, start + CHUNK - 1)
    out_mp4 = O / f"part{idx}.mp4"
    log_fp = O / f"part{idx}.log"
    cmd = [
        BLENDER, "-b", "-P", "scripts/render_fb_1CSwAb4Rtw.py", "--",
        "--scene", str(O / "scene_plan.json"),
        "--start-frame", str(start),
        "--end-frame", str(end),
        "--output", str(out_mp4),
        "--samples", "4",
    ]
    with open(log_fp, "w") as lf:
        subprocess.run(cmd, cwd=ROOT, stdout=lf, stderr=subprocess.STDOUT, check=True)
    print(f"Rendered segment {idx} (frames {start}..{end})", flush=True)


def main():
    n_parts = (N_FRAMES + CHUNK - 1) // CHUNK
    with concurrent.futures.ThreadPoolExecutor(max_workers=3) as pool:
        list(pool.map(render_part, range(n_parts)))

    concat_txt = O / "concat.txt"
    concat_txt.write_text("".join(f"file '{O / f'part{i}.mp4'}'\n" for i in range(n_parts)))

    final_mp4 = O / "final_video.mp4"
    subprocess.run([
        FFMPEG, "-y", "-v", "error",
        "-f", "concat", "-safe", "0", "-i", str(concat_txt),
        "-i", str(SRC),
        "-map", "0:v:0", "-map", "1:a:0",
        "-t", "61.466667",
        "-c:v", "libx264", "-preset", "fast", "-crf", "18",
        "-pix_fmt", "yuv420p", "-r", "30",
        "-c:a", "aac", "-b:a", "192k",
        "-movflags", "+faststart",
        str(final_mp4),
    ], check=True)
    print("Completed full video:", final_mp4, flush=True)


if __name__ == "__main__":
    main()
