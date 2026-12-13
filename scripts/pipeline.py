#!/usr/bin/env python3
"""Zero-AI production pipeline for BlockClip "In This Town" episodes.

The AI's ONLY job is authoring episode specs into queue/<NNN-slug>/:
    script.txt, scene_plan.json, episode.json

Everything else (validate -> voiceover -> retime -> Blender render -> automated QA ->
metadata/covers -> publish) is plain code run from this file, by hand or launchd.

    pipeline.py status                  show queue / produced / published
    pipeline.py validate <slug|path>    lint a spec (no render)
    pipeline.py produce  <slug|path>    validate -> audio -> fit -> render -> qa -> package
    pipeline.py produce-queue [--max N] produce every queued spec (oldest first)
    pipeline.py publish  [slug]         publish a produced episode (default: oldest unpublished)
    pipeline.py publish-next            alias for `publish` with no slug (for launchd)
    pipeline.py doctor                  check YouTube/Facebook API credentials (posts nothing)
    pipeline.py auth youtube|facebook   one-time token setup, saved to .env
    pipeline.py login                   legacy: sign in to the Puppeteer browser profile
    pipeline.py new <slug> [--part N]   scaffold queue/<slug>/episode.json
    pipeline.py install-schedule [--load]  write (and optionally load) launchd jobs
"""

from __future__ import annotations

import argparse
import faulthandler
import fcntl
import json
import os
import re
import shutil
import subprocess
import sys
import time
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parents[1]
QUEUE = ROOT / "queue"
BATCH = ROOT / "output" / "batch"
LOGS = ROOT / "output" / "logs"
PY = str(ROOT / ".venv/bin/python")
FFMPEG = "/opt/homebrew/opt/ffmpeg-full/bin/ffmpeg"
if not Path(FFMPEG).exists():
    FFMPEG = shutil.which("ffmpeg") or "ffmpeg"
FFPROBE = shutil.which("ffprobe") or "/opt/homebrew/bin/ffprobe"

CAMERAS = {"wide_town", "wideTown", "medium_follow", "street", "closeup_face", "closeUp",
           "dramatic_zoom", "dramaticZoom", "shake", "lowAngle", "overhead", "interior", "space"}
ENVIRONMENTS = {"town", "interior", "space", "story"}
ANIMATIONS = {"idle", "walk", "run", "jump", "panic", "fall", "point", "spin", "launch", "laugh"}
ANIMATIONS.update({'story_push_wedge','story_sit','story_sit_sleep','story_trip','story_reach','story_inspect','story_point',
                   'story_stumble','offer','inspect','speak','refuse','carry','drink','yawn','shiver','apologize','cheer','chill_nod'})
FACES = {"neutral", "happy", "shocked", "panicked", "angry"}
STAGES = ["validate", "audio", "fit", "render", "qa", "package"]


# ----------------------------------------------------------------------------- utils
def log(msg: str) -> None:
    print(f"[{datetime.now():%H:%M:%S}] {msg}", flush=True)


def notify(title: str, msg: str) -> None:
    """macOS banner so a human only looks when something needs attention."""
    try:
        subprocess.run(["osascript", "-e", f'display notification "{msg[:180]}" with title "{title}"'],
                       check=False, timeout=10)
    except Exception:
        pass


def load_env() -> None:
    env = ROOT / ".env"
    if env.exists():
        for line in env.read_text().splitlines():
            line = line.strip()
            if line and not line.startswith("#") and "=" in line:
                k, v = line.split("=", 1)
                os.environ.setdefault(k.strip(), v.strip())


class Lock:
    """Only one pipeline process at a time (Blender + browser are heavy)."""

    def __init__(self, name: str = "pipeline"):
        LOGS.mkdir(parents=True, exist_ok=True)
        self.f = open(LOGS / f"{name}.lock", "w")

    def __enter__(self):
        try:
            fcntl.flock(self.f, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            sys.exit("Another pipeline run is active; exiting.")
        return self

    def __exit__(self, *a):
        fcntl.flock(self.f, fcntl.LOCK_UN)


def run(cmd: list[str], **kw) -> subprocess.CompletedProcess:
    log("$ " + " ".join(str(c) for c in cmd))
    return subprocess.run([str(c) for c in cmd], cwd=ROOT, check=True, **kw)


def probe(path: Path) -> dict:
    out = subprocess.run([FFPROBE, "-v", "error", "-show_streams", "-show_format", "-of", "json", str(path)],
                         capture_output=True, text=True, check=True).stdout
    return json.loads(out)


def media_duration(path: Path) -> float:
    return float(probe(path)["format"]["duration"])


def read_json(p: Path, default=None):
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else default


def write_json(p: Path, data) -> None:
    p.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def resolve_spec(arg: str) -> Path:
    p = Path(arg)
    if p.is_dir():
        return p.resolve()
    if (QUEUE / arg).is_dir():
        return QUEUE / arg
    if (BATCH / arg / "spec").is_dir():
        return BATCH / arg / "spec"
    sys.exit(f"No spec folder found for '{arg}' (looked in queue/ and output/batch/)")


# ----------------------------------------------------------------------------- validate
def validate_spec(spec: Path) -> tuple[list[str], list[str]]:
    errors: list[str] = []
    warns: list[str] = []
    holds = read_json(ROOT / "output/story_quality_holds.json", {})
    if spec.name in holds.get("episodes", []):
        warns.append(f"PUBLISH HOLD (rendering allowed): {holds['reason']}")
    script_p, plan_p, ep_p = spec / "script.txt", spec / "scene_plan.json", spec / "episode.json"
    for p in (script_p, plan_p, ep_p):
        if not p.exists():
            errors.append(f"missing {p.name}")
    if any(not p.exists() for p in (script_p, plan_p, ep_p)):
        return errors, warns

    ep = json.loads(ep_p.read_text())
    script = script_p.read_text(encoding="utf-8").strip()
    # Enforce the full continuity contract for real repository specs. Tiny
    # synthetic fixtures used by unit tests intentionally omit publishing copy.
    metadata_contract = spec.resolve().is_relative_to(ROOT.resolve())
    if metadata_contract:
        slug = spec.name
        suffix_part = 1 if slug.endswith("-p1") else 2 if slug.endswith("-p2") else None
        if suffix_part is not None and ep.get("part") != suffix_part:
            errors.append(f"episode part {ep.get('part')} does not match folder suffix p{suffix_part}")
        if ep.get("episode_id") != slug:
            errors.append("episode_id does not match folder name")
        if not ep.get("arc_id") or ep.get("total_parts") != 2:
            errors.append("episode.json needs arc_id and total_parts=2")
        if suffix_part == 1 and ep.get("previous_episode"):
            errors.append("Part 1 must not declare previous_episode")
        if suffix_part == 2 and (not ep.get("previous_episode") or ep.get("previous_episode") == slug):
            errors.append("Part 2 needs a distinct previous_episode")
        expected_marker = f"Part {suffix_part}" if suffix_part else None
        for platform in ("youtube", "facebook"):
            copy = ep.get("platforms", {}).get(platform, {})
            if not copy.get("title") or (expected_marker and expected_marker not in copy["title"]):
                errors.append(f"{platform} title must include {expected_marker or 'the part marker'}")
            if not copy.get("description") or (expected_marker and expected_marker not in copy["description"]):
                errors.append(f"{platform} description must include {expected_marker or 'the part marker'}")
    try:
        plan = json.loads(plan_p.read_text())
    except json.JSONDecodeError as exc:
        return [f"scene_plan.json invalid JSON: {exc}"], warns

    # --- script
    words = len(script.split())
    if not 75 <= words <= 340:
        errors.append(f"script has {words} words (need 75-340)")
    first = re.sub(r"^[\W_]+", "", script).lower()
    if not first.startswith("in this town"):
        (warns if ep.get("part") == 2 else errors).append('script must open with "In this town..."')
    if not ep.get("hook"):
        errors.append("episode.json needs a short 'hook' banner text")
    elif len(ep["hook"]) > 42:
        warns.append("hook banner longer than 42 chars; will be cramped")
    for owner in ("Ram", "Rhyu", "Mjay", "Kurt", "Emer", "RK"):
        if re.search(rf"\b{owner}\b[^.!?]{{0,60}}\b(she|her|hers)\b", script):
            errors.append(f"{owner} is male; script uses she/her near his name")

    # --- plan
    if spec.parent.resolve()==QUEUE.resolve() and (plan.get('storyboard_version',0)<2 or not plan.get('requires_story_review')):
        errors.append('new queue episodes require a version-2 storyboard and final-video story review')
    if plan.get('storyboard_version',0)>=2:
        from storyboard_checks import check_board
        errors.extend(check_board(plan, script_p.read_text(encoding='utf-8')))
    scenes = plan.get("scenes") or []
    if not 8 <= len(scenes) <= 36:
        errors.append(f"{len(scenes)} scenes (need 8-36)")
    t = 0.0
    for i, sc in enumerate(scenes):
        tag = f"scene {i}"
        if abs(float(sc.get("start", -1)) - t) > 0.02:
            errors.append(f"{tag}: start {sc.get('start')} != expected {t:.2f} (must be contiguous)")
        d = float(sc.get("duration", 0))
        if not 1.0 <= d <= 4.0:
            warns.append(f"{tag}: duration {d}s outside 1.5-3.5s guideline")
        t += d
        if sc.get("camera") and sc["camera"] not in CAMERAS:
            errors.append(f"{tag}: unknown camera '{sc['camera']}'")
        if sc.get("environment", "town") not in ENVIRONMENTS:
            errors.append(f"{tag}: unknown environment '{sc.get('environment')}'")
        actors = sc.get("actors") or []
        if len(actors) > 2:
            warns.append(f"{tag}: {len(actors)} actors (max 2 per shot)")
        for a in actors:
            m = a.get("model") or ""
            if m:
                errors.append(f"{tag}: actor '{a.get('id')}' sets model '{m}'; use procedural characters only")
            if a.get("animation") and a["animation"] not in ANIMATIONS:
                warns.append(f"{tag}: unknown animation '{a['animation']}'")
            if a.get("face") and a["face"] not in FACES:
                errors.append(f"{tag}: unknown face '{a['face']}'")
        for pr in sc.get("props") or []:
            m = pr.get("model")
            if m and not (ROOT / m).exists():
                errors.append(f"{tag}: prop model missing: {m}")
    if scenes:
        if abs(float(plan.get("duration", 0)) - t) > 0.1:
            errors.append(f"root duration {plan.get('duration')} != sum of scenes {t:.2f}")
        if t > 120.5:
            errors.append(f"total {t:.1f}s exceeds the 120s cap")
        elif not 40 <= t <= 70:
            warns.append(f"total {t:.1f}s outside the 42-65s organic-reach sweet spot")
        names = [a.get("id") for sc in scenes for a in sc.get("actors", [])]
        if len(set(names)) > 4:
            warns.append("more than 4 distinct characters; keep cast small")
    # collapse repeated per-scene complaints so a bad plan stays readable
    groups: dict[str, list[str]] = {}
    for e in errors:
        groups.setdefault(re.sub(r"scene \d+: ", "", e), []).append(e)
    errors = [v[0] + (f"  (+{len(v) - 1} more)" if len(v) > 1 else "") for v in groups.values()]
    return errors, warns


# ----------------------------------------------------------------------------- stages
def fit_plan(plan_p: Path, audio_p: Path, out_p: Path) -> float:
    """Use exact spoken-word boundaries for authored boards; legacy plans rescale."""
    plan = json.loads(plan_p.read_text())
    audio = media_duration(audio_p)
    base = float(plan["duration"])
    k = audio / base
    if plan.get('storyboard_version',0)>=2:
        from storyboard_checks import check_board, caption_starts
        script=plan_p.with_name('script.txt').read_text()
        errors=check_board(plan,script)
        if errors:raise RuntimeError('; '.join(errors))
        starts=caption_starts(audio_p.with_name('captions.ass'),script.split())
        scenes=plan['scenes']
        for i,sc in enumerate(scenes):
            start=0 if i==0 else starts[sc['narration_words'][0]]
            end=audio if i==len(scenes)-1 else starts[scenes[i+1]['narration_words'][0]]
            old_duration=float(sc['duration']);factor=(end-start)/old_duration
            sc['start']=round(start,3);sc['duration']=round(end-start,3)
            for actor in sc.get('actors',[]):
                if actor.get('motion'):
                    for key in ('seconds','delay'):
                        if key in actor['motion']:actor['motion'][key]*=factor
            for ev in sc.get('sfxEvents',[]):ev['offset']*=factor
        if audio>120.5:raise RuntimeError('Voiceover exceeds 120 seconds')
        plan['duration']=round(audio,3);plan['timing_source']='verified caption word boundaries'
        write_json(out_p,plan);log(f'fit: {len(scenes)} cuts aligned to spoken words ({audio:.2f}s)')
        return k
    if not 0.75 <= k <= 1.33:
        raise RuntimeError(
            f"voiceover is {audio:.1f}s but plan is {base:.1f}s (x{k:.2f}); AI must rewrite script or plan")
    t = 0.0
    for sc in plan["scenes"]:
        sc["start"] = round(t, 3)
        sc["duration"] = round(float(sc["duration"]) * k, 3)
        t += sc["duration"]
        for ev in sc.get("sfxEvents") or []:
            ev["offset"] = round(float(ev.get("offset", 0)) * k, 3)
    plan["duration"] = round(t, 3)
    write_json(out_p, plan)
    log(f"fit: plan {base:.1f}s -> {t:.1f}s (x{k:.3f}) to match voiceover {audio:.1f}s")
    return k


def qa_video(video: Path, out_dir: Path) -> dict:
    """Technical media checks; these do not approve physical story choreography."""
    from PIL import Image, ImageChops, ImageStat

    checks: list[dict] = []

    def check(name: str, ok: bool, detail: str, hard: bool = True):
        checks.append({"name": name, "ok": bool(ok), "hard": hard, "detail": detail})

    info = probe(video)
    v = next(s for s in info["streams"] if s["codec_type"] == "video")
    a = next((s for s in info["streams"] if s["codec_type"] == "audio"), None)
    num, den = (int(x) for x in v["avg_frame_rate"].split("/"))
    dur = float(info["format"]["duration"])
    check("resolution", (v["width"], v["height"]) == (1080, 1920), f"{v['width']}x{v['height']}")
    check("fps", den and abs(num / den - 30) < 0.1, v["avg_frame_rate"])
    check("video codec", v["codec_name"] == "h264" and v.get("pix_fmt") == "yuv420p",
          f"{v['codec_name']}/{v.get('pix_fmt')}")
    check("audio codec", a is not None and a["codec_name"] == "aac", a["codec_name"] if a else "none")
    check("duration <= 120s", dur <= 120.5, f"{dur:.1f}s")

    vol = subprocess.run([FFMPEG, "-hide_banner", "-i", str(video), "-af", "volumedetect", "-vn", "-f", "null", "-"],
                         capture_output=True, text=True).stderr
    m = re.search(r"mean_volume: (-?[\d.]+) dB", vol)
    mx = re.search(r"max_volume: (-?[\d.]+) dB", vol)
    check("audible", bool(m) and float(m.group(1)) > -40, f"mean {m.group(1) if m else '?'} dB, "
          f"max {mx.group(1) if mx else '?'} dB")
    check("not clipping", bool(mx) and float(mx.group(1)) <= 0.0, f"max {mx.group(1) if mx else '?'} dB", hard=False)

    qdir = out_dir / "qa_frames"
    shutil.rmtree(qdir, ignore_errors=True)
    qdir.mkdir(parents=True)
    step = max(1.5, dur / 14)
    subprocess.run([FFMPEG, "-y", "-loglevel", "error", "-i", str(video), "-vf", f"fps=1/{step:.2f},scale=270:480",
                    str(qdir / "q-%02d.png")], check=True)
    frames = sorted(qdir.glob("q-*.png"))
    bad, lum_list, sat_list = [], [], []
    for f in frames:
        img = Image.open(f).convert("RGB")
        lum = ImageStat.Stat(img.convert("L"))
        sat = ImageStat.Stat(img.convert("HSV").split()[1]).mean[0]
        lum_list.append(lum.mean[0])
        sat_list.append(sat)
        if lum.stddev[0] < 8 or lum.mean[0] < 45 or lum.mean[0] > 248:
            bad.append(f.name)
    check("no blank/black frames", not bad and len(frames) >= 5, f"{len(frames)} sampled, bad: {bad or 'none'}")
    avg_l = sum(lum_list) / max(1, len(lum_list))
    avg_s = sum(sat_list) / max(1, len(sat_list))
    check("bright", avg_l >= 85, f"mean luminance {avg_l:.0f}/255", hard=False)
    check("saturated", avg_s >= 55, f"mean saturation {avg_s:.0f}/255", hard=False)
    same = 0
    for p, q in zip(frames, frames[1:]):
        d = ImageStat.Stat(ImageChops.difference(Image.open(p).convert("L"), Image.open(q).convert("L"))).mean[0]
        same += d < 4
    pairs = max(1, len(frames) - 1)
    check("visual variety", same / pairs < 0.35, f"{same}/{pairs} consecutive samples near-identical")

    hard_fail = [c for c in checks if not c["ok"] and c["hard"]]
    report = {"video": str(video), "passed": not hard_fail, "checks": checks}
    write_json(out_dir / "qa_report.json", report)
    for c in checks:
        log(f"qa {'PASS' if c['ok'] else ('FAIL' if c['hard'] else 'warn')} {c['name']}: {c['detail']}")
    return report


def produce(spec: Path, force: bool = False) -> Path:
    slug = spec.name
    out = BATCH / slug
    out.mkdir(parents=True, exist_ok=True)
    state_p = out / "state.json"
    state = read_json(state_p, {"slug": slug, "done": {}})
    ep = json.loads((spec / "episode.json").read_text())

    def mark(stage: str, **extra):
        state["done"][stage] = {"at": datetime.now().isoformat(timespec="seconds"), **extra}
        write_json(state_p, state)

    def todo(stage: str) -> bool:
        return force or stage not in state["done"]

    spec_copy = out / "spec"
    if todo("validate"):
        errors, warns = validate_spec(spec)
        for w in warns:
            log(f"warn: {w}")
        if errors:
            for e in errors:
                log(f"ERROR: {e}")
            state["failed"] = {"stage": "validate", "errors": errors}
            write_json(state_p, state)
            raise SystemExit(f"{slug}: spec invalid; AI must fix {spec}")
        shutil.rmtree(spec_copy, ignore_errors=True)
        shutil.copytree(spec, spec_copy)
        mark("validate", warnings=warns)

    voice, rate = ep.get("voice", "en-US-GuyNeural"), ep.get("rate", "+15%")
    voice_mp3, captions, video = out / "voiceover.mp3", out / "captions.ass", out / "final_video.mp4"
    fitted = out / "scene_plan.fitted.json"

    if todo("audio") or not voice_mp3.exists():
        run([PY, "scripts/generate_audio.py", spec_copy / "script.txt", "--voice", voice, "--rate", rate,
             "--hook", ep["hook"], "--output", voice_mp3, "--captions", captions])
        mark("audio", voice=voice, rate=rate, seconds=round(media_duration(voice_mp3), 2))
    if todo("fit") or not fitted.exists():
        fit_plan(spec_copy / "scene_plan.json", voice_mp3, fitted)
        mark("fit")
    if todo("render") or not video.exists():
        t0 = time.time()
        run(["node", "scripts/render_video.js", "--scene", fitted, "--audio", voice_mp3, "--captions", captions,
             "--output", video, "--inspect"])
        mark("render", minutes=round((time.time() - t0) / 60, 1))
    if todo("qa"):
        rep = qa_video(video, out)
        if not rep["passed"]:
            state["failed"] = {"stage": "qa", "report": str(out / "qa_report.json")}
            write_json(state_p, state)
            notify("BlockClip QA failed", f"{slug}: see qa_report.json")
            raise SystemExit(f"{slug}: automated QA failed (see {out / 'qa_report.json'})")
        mark("qa", warnings=[c["name"] for c in rep["checks"] if not c["ok"]])
    if todo("package"):
        cmd = [PY, "scripts/build_publish_package.py", "--script", spec_copy / "script.txt", "--scene", fitted,
               "--video", video, "--out-dir", out, "--hook", ep["hook"],
               "--episode", spec_copy / "episode.json"]
        if ep.get("part"):
            cmd += ["--part", ep["part"]]
        if ep.get("question"):
            cmd += ["--question", ep["question"]]
        run(cmd)
        mark("package")

    state.pop("failed", None)
    state["produced"] = True
    state['review_pending'] = bool(release_review_errors(out))
    write_json(state_p, state)
    if spec.parent == QUEUE:  # retire the spec so it is never rendered twice
        done = QUEUE / "_done"
        done.mkdir(exist_ok=True)
        shutil.move(str(spec), str(done / slug))
    log(f"produced {video}")
    if state['review_pending']:
        log(f'{slug}: rendered, awaiting story review; publishing remains blocked')
    return out


# ----------------------------------------------------------------------------- publish
def active_platforms() -> list[str]:
    st = read_json(ROOT / "output" / "platform_status.json", {}) or {}
    plats = st.get("platforms")
    if not plats:
        return ["youtube", "facebook"]
    return [p for p, v in plats.items() if v.get("status") == "active"]


def publish_via_browser(out: Path, pkg: dict, todo: list[str]) -> list[dict]:
    """Legacy Puppeteer path (kept as an opt-in fallback)."""
    env = dict(os.environ, BLOCKCLIP_SHOT_DIR=str(out))
    env.setdefault("BLOCKCLIP_BROWSER_HEADLESS", "0")
    p = pkg["platforms"]
    cmd = ["node", "scripts/browser_publish.js", out / "final_video.mp4", p["youtube"]["title"],
           p["tiktok"]["caption"], ",".join(todo)]
    r = subprocess.run([str(c) for c in cmd], cwd=ROOT, env=env, capture_output=True, text=True, timeout=3600)
    try:
        payload = json.loads(r.stdout.strip().splitlines()[-1])
    except Exception:
        payload = [{"platform": x, "status": "failed", "detail": (r.stderr or r.stdout or "no output")[-300:]}
                   for x in todo]
    for x in payload:
        x["screenshot"] = str(out / f"publish_{x['platform']}.png")
    return payload


def release_review_errors(out: Path) -> list[str]:
    """Release-only gate: never used to prevent rendering or packaging."""
    errors=[]
    holds = read_json(ROOT / "output/story_quality_holds.json", {})
    if out.name in holds.get("episodes", []):
        errors.append(f"STORY QUALITY HOLD: {holds['reason']}")
    from storyboard_checks import check_release_review
    try:
        errors.extend(check_release_review(out))
    except (ValueError,KeyError,TypeError,OSError) as exc:
        errors.append(f'invalid story review artifacts: {exc}')
    return errors


def publish(out: Path) -> bool:
    log(f"publishing episode {out.name}")
    review_errors=release_review_errors(out)
    if review_errors:raise SystemExit('STORY REVIEW REQUIRED: '+'; '.join(review_errors))
    load_env()
    pkg = read_json(out / "publish_package.json")
    if not pkg:
        raise SystemExit(f"{out.name}: not produced yet (no publish_package.json)")
    res_p = out / "publish_results.json"
    prior = read_json(res_p, {"results": []})
    already = {r["platform"] for r in prior["results"] if r["status"] == "submitted"}
    todo = [p for p in active_platforms() if p not in already]
    if not todo:
        log("nothing left to publish")
        return True
    video = out / "final_video.mp4"
    if os.environ.get("BLOCKCLIP_PUBLISH_MODE", "api") == "browser":
        payload = publish_via_browser(out, pkg, todo)
    else:
        import api_publish
        payload = []
        for plat in todo:
            log(f"starting {plat} API upload")
            fn = api_publish.PUBLISHERS.get(plat)
            try:
                if not fn:
                    raise RuntimeError(f"no API publisher for '{plat}' (set BLOCKCLIP_PUBLISH_MODE=browser)")
                payload.append(fn(video, pkg))
            except Exception as exc:
                payload.append({"platform": plat, "status": "failed", "detail": str(exc)[:300]})
            log(f"finished {plat}: {payload[-1]['status']}")
            # Preserve each platform's result before starting the next upload.
            completed = {x["platform"] for x in payload}
            write_json(res_p, {"published_at": datetime.now().isoformat(timespec="seconds"),
                              "results": [x for x in prior["results"] if x["platform"] not in completed] + payload})
    results = [x for x in prior["results"] if x["platform"] not in todo]
    for x in payload:
        x["status"] = "submitted" if x["status"] in ("published", "submitted") else "failed"
        x.setdefault("verified", False)
        results.append(x)
    write_json(res_p, {"published_at": datetime.now().isoformat(timespec="seconds"), "results": results})
    failed = [x for x in results if x["status"] != "submitted"]
    state = read_json(out / "state.json", {})
    state["published"] = not failed
    write_json(out / "state.json", state)
    for x in results:
        log(f"publish {x['platform']}: {x['status']} verified={x.get('verified')} {x.get('detail', '')} {x.get('url', '')}")
    unverified = [x for x in results if x["status"] == "submitted" and not x.get("verified")]
    if unverified and not failed:
        notify("BlockClip posted, not confirmed", f"{out.name}: " + ", ".join(
            f"{x['platform']} ({x.get('detail', '')[:60]})" for x in unverified))
    if failed:
        notify("BlockClip publish needs you", f"{out.name}: " + ", ".join(f"{x['platform']} ({x['detail'][:40]})" for x in failed))
    return not failed


def unpublished() -> list[Path]:
    out = []
    for d in sorted(BATCH.glob("*")) if BATCH.exists() else []:
        s = read_json(d / "state.json", {})
        if s.get("produced") and not s.get("published"):
            out.append(d)
    return out


def next_in_order() -> Path | None:
    """Include unrendered/failed stock so a ready Part 2 cannot overtake Part 1."""
    names={p.name for p in QUEUE.iterdir() if p.is_dir() and not p.name.startswith('_')} if QUEUE.exists() else set()
    if BATCH.exists():
        names.update(p.name for p in BATCH.iterdir() if p.is_dir() and not read_json(p/'state.json',{}).get('published'))
    return BATCH/min(names) if names else None


def scheduled_slot_error(out: Path, now=None) -> str | None:
    slot=read_json(out/'spec/episode.json',{}).get('slot')
    if not slot:return None
    if slot not in ('00:30','06:00'):return f'invalid release slot: {slot}'
    now=now or datetime.now(ZoneInfo('Asia/Manila'))
    hour,minute=map(int,slot.split(':'))
    now_minutes = now.hour * 60 + now.minute
    slot_minutes = hour * 60 + minute
    # A missed slot is released at the next publisher run once the episode is
    # approved. Only future slots are blocked; late approved episodes must not
    # wait another 24 hours.
    if now_minutes < slot_minutes:
        return f'waiting for its {slot} Asia/Manila slot'
    return None


# ----------------------------------------------------------------------------- commands
def cmd_status(_a):
    q = sorted(p.name for p in QUEUE.iterdir() if p.is_dir() and not p.name.startswith("_")) if QUEUE.exists() else []
    print(f"queued specs ({len(q)}): {', '.join(q) or '-'}")
    for d in sorted(BATCH.glob("*")) if BATCH.exists() else []:
        s = read_json(d / "state.json", {})
        flag = "published" if s.get("published") else (("AWAITING REVIEW" if release_review_errors(d) else "READY") if s.get("produced") else
                                                      f"partial:{','.join(s.get('done', {}))}")
        if s.get("failed"):
            flag += f"  FAILED@{s['failed']['stage']}"
        print(f"  {d.name:40s} {flag}")
    left = len(q) + len(unpublished())
    if left < 4:
        print(f"\n! Only {left} episode(s) of runway left. Ask the AI to author a new batch into queue/.")


def cmd_validate(a):
    spec = resolve_spec(a.target)
    errors, warns = validate_spec(spec)
    for w in warns:
        print("warn :", w)
    for e in errors:
        print("ERROR:", e)
    print("OK" if not errors else f"{len(errors)} error(s)")
    return 1 if errors else 0


def cmd_produce(a):
    with Lock():
        produce(resolve_spec(a.target), a.force)


def cmd_produce_queue(a):
    specs = sorted(p for p in QUEUE.iterdir() if p.is_dir() and not p.name.startswith("_")) if QUEUE.exists() else []
    if not specs:
        notify("BlockClip queue empty", "Ask the AI to author a new batch of episodes.")
        print("queue empty")
        return 0
    with Lock():
        for spec in specs[: a.max]:
            try:
                produce(spec)
            except SystemExit as exc:
                log(str(exc))
                notify("BlockClip produce failed", str(exc)[:150])
            except Exception as exc:  # keep going with the next spec
                log(f"{spec.name} failed: {exc}")
                notify("BlockClip produce failed", f"{spec.name}: {exc}"[:150])


def cmd_publish(a):
    log("publish job started")
    faulthandler.dump_traceback_later(300, repeat=True)
    try:
        return _cmd_publish(a)
    finally:
        faulthandler.cancel_dump_traceback_later()


def _cmd_publish(a):
    with Lock("publish"):
        if a.slug:
            out = BATCH / a.slug
        else:
            out = next_in_order()
            if out is None:
                notify("BlockClip has nothing to post", "No produced episode is waiting. Check the queue.")
                print("nothing to publish")
                return 0
            if not read_json(out/'state.json',{}).get('produced'):
                log(f'{out.name}: waiting for rendering; later episodes will not overtake it')
                notify('BlockClip waiting for render',out.name)
                return 0
            blockers=release_review_errors(out)
            if blockers:
                log(f'{out.name}: awaiting approval; '+'; '.join(blockers))
                notify('BlockClip waiting for story review',out.name)
                return 0
            slot_error=scheduled_slot_error(out)
            if slot_error:
                log(f'{out.name}: {slot_error}')
                return 0
        return 0 if publish(out) else 1


def cmd_review_queue(_a):
    print(json.dumps([dict(episode=p.name,output=str(p),review_errors=release_review_errors(p))
                      for p in unpublished() if release_review_errors(p)],indent=2))


def cmd_login(_a):
    run(["node", "scripts/browser_bootstrap.js"])


def cmd_auth(a):
    load_env()
    import api_publish
    {"youtube": api_publish.auth_youtube, "facebook": api_publish.auth_facebook}[a.platform]()


def cmd_doctor(_a):
    load_env()
    import api_publish
    ok = True
    for plat, good, detail in api_publish.doctor():
        print(f"{'OK  ' if good else 'FAIL'} {plat}: {detail}")
        ok &= good
    print("active platforms:", ", ".join(active_platforms()))
    return 0 if ok else 1


def cmd_new(a):
    d = QUEUE / a.slug
    d.mkdir(parents=True, exist_ok=True)
    write_json(d / "episode.json", {"hook": "", "voice": "en-US-GuyNeural", "rate": "+15%",
                                    "part": a.part, "question": ""})
    print(f"scaffolded {d}")


def cmd_install_schedule(a):
    la = ROOT / "scripts" / "launchd"
    la.mkdir(exist_ok=True)
    path = "/opt/homebrew/bin:/opt/homebrew/opt/ffmpeg-full/bin:/Users/emer/.local/bin:/usr/local/bin:/usr/bin:/bin"

    def plist(label, args, intervals):
        ints = "".join("<dict>" + "".join(f"<key>{k}</key><integer>{v}</integer>" for k, v in i.items()) + "<key>TimeZone</key><string>Asia/Manila</string></dict>"
                       for i in intervals)
        argv = "".join(f"<string>{x}</string>" for x in args)
        return f"""<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0"><dict>
<key>Label</key><string>{label}</string>
<key>ProgramArguments</key><array>{argv}</array>
<key>WorkingDirectory</key><string>{ROOT}</string>
<key>StartCalendarInterval</key><array>{ints}</array>
<key>StandardOutPath</key><string>{LOGS}/{label}.log</string>
<key>StandardErrorPath</key><string>{LOGS}/{label}.log</string>
<key>EnvironmentVariables</key><dict><key>PATH</key><string>{path}</string></dict>
</dict></plist>
"""

    jobs = {
        # render ahead of time so posting never waits on the 15-25 min EEVEE render
        "com.blockclip.render": (["/usr/bin/caffeinate", "-i", PY, "-u", str(ROOT / "scripts/pipeline.py"),
                                  "produce-queue", "--max", "4"], [{"Hour": 20, "Minute": 0}]),
        "com.blockclip.publish": (["/usr/bin/caffeinate", "-i", PY, "-u", str(ROOT / "scripts/pipeline.py"), "publish-next"],
                                  [{"Hour": 0, "Minute": 30}, {"Hour": 6, "Minute": 0}]),
    }
    LOGS.mkdir(parents=True, exist_ok=True)
    for label, (args, ints) in jobs.items():
        p = la / f"{label}.plist"
        p.write_text(plist(label, args, ints))
        print("wrote", p)
        if a.load:
            dest = Path.home() / "Library/LaunchAgents" / p.name
            shutil.copy2(p, dest)
            subprocess.run(["launchctl", "bootout", f"gui/{os.getuid()}", str(dest)], check=False,
                           capture_output=True)
            subprocess.run(["launchctl", "bootstrap", f"gui/{os.getuid()}", str(dest)], check=True)
            print("loaded", label)
    if not a.load:
        print("Re-run with --load to install. (Disable the AI scheduled tasks first to avoid double posts.)")


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("status").set_defaults(fn=cmd_status)
    sub.add_parser('review-queue').set_defaults(fn=cmd_review_queue)
    s = sub.add_parser("validate"); s.add_argument("target"); s.set_defaults(fn=cmd_validate)
    s = sub.add_parser("produce"); s.add_argument("target"); s.add_argument("--force", action="store_true"); s.set_defaults(fn=cmd_produce)
    s = sub.add_parser("produce-queue"); s.add_argument("--max", type=int, default=4); s.set_defaults(fn=cmd_produce_queue)
    s = sub.add_parser("publish"); s.add_argument("slug", nargs="?"); s.set_defaults(fn=cmd_publish)
    sub.add_parser("publish-next").set_defaults(fn=cmd_publish, slug=None)
    s = sub.add_parser("auth"); s.add_argument("platform", choices=["youtube", "facebook"]); s.set_defaults(fn=cmd_auth)
    sub.add_parser("doctor").set_defaults(fn=cmd_doctor)
    sub.add_parser("login").set_defaults(fn=cmd_login)
    s = sub.add_parser("new"); s.add_argument("slug"); s.add_argument("--part", type=int); s.set_defaults(fn=cmd_new)
    s = sub.add_parser("install-schedule"); s.add_argument("--load", action="store_true"); s.set_defaults(fn=cmd_install_schedule)
    a = ap.parse_args()
    return a.fn(a) or 0


if __name__ == "__main__":
    sys.exit(main())
