"""Track vendor pose, dark wipe frames, mouth openness, and broth/pot metrics for fb_1CSwAb4Rtw."""
from pathlib import Path
import json
import cv2
import numpy as np
import mediapipe as mp
from mediapipe.tasks.python import vision

ROOT = Path(__file__).resolve().parents[1]
P = ROOT / "input/fb_1CSwAb4Rtw"

pose_opt = vision.PoseLandmarkerOptions(
    base_options=mp.tasks.BaseOptions(
        model_asset_path=str(ROOT / "input/fb_1LSrtN2BUn/pose_landmarker_full.task")
    ),
    running_mode=vision.RunningMode.IMAGE,
    num_poses=1,
    min_pose_detection_confidence=0.25,
    min_pose_presence_confidence=0.25,
)

cap = cv2.VideoCapture(str(P / "source_h264.mp4"))
fps = cap.get(cv2.CAP_PROP_FPS) or 30.0
rows = []

with vision.PoseLandmarker.create_from_options(pose_opt) as det:
    i = 0
    while True:
        ok, fr = cap.read()
        if not ok:
            break
        t = i / fps
        small = cv2.resize(fr, (540, 960))
        luma = float(np.mean(small))
        rgb = cv2.cvtColor(small, cv2.COLOR_BGR2RGB)
        res = det.detect(mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb))
        pose = None
        world = None
        if res.pose_landmarks:
            p = res.pose_landmarks[0]
            w = res.pose_world_landmarks[0]
            pose = [[v.x, v.y, v.z, v.visibility] for v in p]
            world = [[v.x, v.y, v.z] for v in w]

        # Measure dark-brown broth fraction in the center-lower pot region (useful for 40-53s)
        # HSV in OpenCV: H 0..179, S 0..255, V 0..255. Dark brown broth: H in [10,28], S > 110, V in [35,135]
        roi = small[520:860, 80:460]
        hsv = cv2.cvtColor(roi, cv2.COLOR_BGR2HSV)
        broth_mask = (hsv[:, :, 0] >= 10) & (hsv[:, :, 0] <= 28) & (hsv[:, :, 1] >= 115) & (hsv[:, :, 2] >= 35) & (hsv[:, :, 2] <= 135)
        broth_frac = float(np.mean(broth_mask))

        # Measure bright yellow bowl centroid in lower half (useful for 31.5-39.5s)
        y_mask = (hsv[:, :, 0] >= 18) & (hsv[:, :, 0] <= 34) & (hsv[:, :, 1] >= 140) & (hsv[:, :, 2] >= 145)
        ys, xs = np.where(y_mask)
        if len(xs) > 120:
            ybowl = [float((np.mean(xs) + 80) / 540.0), float((np.mean(ys) + 520) / 960.0), int(len(xs))]
        else:
            ybowl = None

        rows.append({
            "frame": i,
            "t": round(t, 4),
            "luma": round(luma, 2),
            "observed": pose is not None,
            "pose": pose,
            "world": world,
            "broth_frac": round(broth_frac, 4),
            "ybowl": ybowl,
        })
        i += 1
        if i % 200 == 0:
            print(f"tracked {i} frames (t={t:.1f}s)", flush=True)

cap.release()

# Identify dark frames
dark = [(r["frame"], r["t"], r["luma"]) for r in rows if r["luma"] < 25]
print("Dark frames (luma < 25):", dark[:20], f"total={len(dark)}")

obs_count = sum(1 for r in rows if r["observed"])
print(f"Total frames: {len(rows)}, pose observed: {obs_count} ({100*obs_count/len(rows):.1f}%)")

(P / "motion_raw.json").write_text(json.dumps({"fps": fps, "frames": rows}))

# Interpolate and lightly smooth pose for observed periods
good = [i for i, r in enumerate(rows) if r["observed"]]
if good:
    for field in ["pose", "world"]:
        arr = np.array([rows[i][field] for i in good], dtype=np.float32)
        flat = arr.reshape(len(good), -1)
        interp = np.stack(
            [np.interp(np.arange(len(rows)), good, flat[:, k]) for k in range(flat.shape[1])],
            axis=1,
        ).reshape((len(rows),) + arr.shape[1:])
        # Gentle 3-frame median + [0.2, 0.6, 0.2] temporal filter to remove jitter without dulling quick gestures
        med = np.stack(
            [np.median(interp[max(0, k - 1):min(len(interp), k + 2)], axis=0) for k in range(len(interp))],
            axis=0,
        )
        sm = med.copy()
        sm[1:-1] = med[:-2] * 0.2 + med[1:-1] * 0.6 + med[2:] * 0.2
        for k, r in enumerate(rows):
            r[field] = sm[k].tolist()

# Measure mouth openness from source pixels around lip landmarks
cap = cv2.VideoCapture(str(P / "source_h264.mp4"))
for r in rows:
    ok, fr = cap.read()
    if not ok:
        break
    gray = cv2.cvtColor(cv2.resize(fr, (540, 960)), cv2.COLOR_BGR2GRAY)
    H, W = gray.shape
    p = r["pose"]
    if r["observed"]:
        mx = 0.5 * (p[9][0] + p[10][0])
        my = 0.5 * (p[9][1] + p[10][1])
        ear_d = float(np.linalg.norm((np.array(p[7][:2]) - np.array(p[8][:2])) * np.array([W, H])))
        rad = max(3, int(ear_d * 0.28))
        xx, yy = int(mx * W), int(my * H)
        patch = gray[max(0, yy - rad):min(H, yy + rad + 1), max(0, xx - rad):min(W, xx + rad + 1)]
        val = float(np.mean(patch < 75)) if patch.size else 0.0
        r["mouth"] = round(min(0.85, max(0.05, val * 1.6)), 3)
    else:
        r["mouth"] = 0.08
cap.release()

# Smooth mouth slightly
m_arr = np.array([r["mouth"] for r in rows], dtype=np.float32)
m_arr = np.convolve(np.pad(m_arr, (2, 2), mode="edge"), [0.1, 0.2, 0.4, 0.2, 0.1], mode="valid")
for r, v in zip(rows, m_arr):
    r["mouth"] = round(float(v), 3)

(P / "motion.json").write_text(json.dumps({"fps": fps, "frames": rows}))
print("Saved motion.json")

# Write tracking verification overlay contact sheet (every 2 seconds)
cap = cv2.VideoCapture(str(P / "source_h264.mp4"))
cols, rws = 8, 4
sheet = np.zeros((rws * 320, cols * 180, 3), dtype=np.uint8)
for idx, t_sec in enumerate(range(0, 62, 2)):
    fi = min(len(rows) - 1, round(t_sec * fps))
    cap.set(cv2.CAP_PROP_POS_FRAMES, fi)
    ok, fr = cap.read()
    if not ok:
        continue
    fr = cv2.resize(fr, (180, 320))
    row = rows[fi]
    if row["observed"]:
        p = row["pose"]
        for a, b in [(11, 13), (13, 15), (12, 14), (14, 16), (11, 12), (11, 23), (12, 24), (7, 8)]:
            cv2.line(fr, (int(p[a][0] * 180), int(p[a][1] * 320)), (int(p[b][0] * 180), int(p[b][1] * 320)), (0, 255, 255), 2)
        cv2.circle(fr, (int(p[0][0] * 180), int(p[0][1] * 320)), 3, (0, 128, 255), -1)
    cv2.putText(fr, f"{t_sec}s {'OK' if row['observed'] else 'NO'}", (4, 18), cv2.FONT_HERSHEY_SIMPLEX, 0.48, (255, 255, 255), 1)
    rr, cc = idx // cols, idx % cols
    sheet[rr * 320:(rr + 1) * 320, cc * 180:(cc + 1) * 180] = fr
cap.release()
cv2.imwrite(str(P / "tracking_check.jpg"), sheet)
print("Saved tracking_check.jpg")
