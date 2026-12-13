# In This Town video production manual

This repository is a self-contained local production pipeline for vertical, blocky 3D
"In This Town" story videos. Whenever the user supplies an "In This Town" premise,
rough idea, or finished script, automatically execute the full workflow end-to-end
without waiting for extra direction unless a missing creative choice would materially
change the result.

## Runtime and fixed format

- Work from this repository root.
- Use the search browser for web searches and browser-based tasks whenever available.
- All credentials and secrets are stored in the vault; retrieve them only through approved vault mechanisms, and never hardcode or commit them.
- Use `.venv/bin/python` for Python (`edge-tts`, `Pillow`, `requests`), local `blender` (Blender 5.3 EEVEE via `scripts/render_blender.py` + `scripts/render_blender_assets.py`), and `node` (`scripts/render_video.js`, `scripts/snapshot.js`). Only Blender is used for rendering.
- Final deliverable format: `1080x1920` portrait, `30 fps`, H.264 video (`libx264`), AAC audio (`192k`), `yuv420p`.
- Target story duration: up to `120 seconds` (**max 2 minutes**; typical range `25–120 seconds`).
- Keep scene choreography in `scene_plan.json`, narration text in `script.txt`, intermediate files (`voiceover.mp3`, `captions.ass`, `inspection/*.png`) in `output/`, and the final deliverable at `output/final_video.mp4`.
- Zero paid APIs or API keys. `edge-tts` is key-free and uses Microsoft's public speech service; if network speech synthesis is unavailable, report that clearly and preserve all other generated artifacts.

If dependencies or local assets ever need bootstrapping on macOS:

```sh
brew install --cask blender && brew install ffmpeg-full && python3 -m venv .venv && .venv/bin/python -m pip install edge-tts pillow requests && .venv/bin/python scripts/setup_assets.py
```

The renderer uses **Blender EEVEE only** (`scripts/render_blender.py`, with BlenderMCP addon installed in Blender 5.3 and workspace plugin at `.agents/plugins/blender-mcp/`) and prefers Homebrew's
`/opt/homebrew/opt/ffmpeg-full/bin/ffmpeg` for `libass` karaoke subtitle burn-in.

## Local asset library

- **3D Town & Vehicle Models (`assets/models/town/*.glb`)**: Kenney CC0 City Kit (Commercial & Roads) and Car Kit models (`building-a.glb`..`building-n.glb`, `building-skyscraper-a.glb`..`e.glb`, `road-crossroad.glb`, `road-crossing.glb`, `light-curved.glb`, `traffic-light.glb`, `sedan.glb`, `taxi.glb`, `police.glb`, `ambulance.glb`, `delivery.glb`, `box.glb`, `construction-cone.glb`, etc.), backed by automatic procedural Blender buildings, roads, crosswalks, trees, interiors, space, and custom props.
- **3D Blocky Characters**: Procedural articulated blocky characters built in `scripts/render_blender.py` with customizable `color`, `pants`, `skin`, `hair`, `hairStyle`, `capColor`, `glasses`, `headphones`, `robloxHead`, and role hats (`mayor`, `chef`/`waiter`, `mail`/`police`, `tourist`/`kid`, `dog`).
- **Face Expression Decals (`assets/faces/*.png`)**: Transparent 512x512 decals: `neutral`, `happy`, `shocked`, `panicked`, and `angry`.
- **SFX & Background Loop**:
  - `assets/sfx/whoosh.wav` (fast scene cuts)
  - `assets/sfx/pop.wav` (spawns/openings)
  - `assets/sfx/boom.wav` (plot twists/punchlines)
  - `assets/sfx/ding.wav` (ideas/payoffs)
  - `assets/music/bg_loop.wav` (Default background music for all videos: **"Numbers" by TEMPOREX (Instrumental)**, pre-calibrated at `-14.5dB` from `assets/music/temporex_numbers_instrumental.mp3` so it sits warmly under narration without competing with speech)

## Automatic production workflow

Whenever given an "In This Town" idea or script, execute these 4 steps in order:

### 1. Story pass (`script.txt`)

Write a fast, punchy spoken script (roughly 75–340 words, yielding up to **120 seconds max / 2 minutes** at `+15%` rate; ~85 words ≈ 30 seconds):

1. **Hook**: Open immediately with **"In this town..."** and the strange rule.
2. **Escalation**: Show **4 escalating, distinct, visually obvious absurd examples**.
3. **Twist / Seamless Loop**: Finish with a twist that reframes the rule and flows naturally back into (or ends one beat before) the opening line `"In this town..."`.

Write for speech: short sentences, vivid verbs, zero setup padding, and no protected brand names.

### 2. Scene planning (`scene_plan.json`)

Break the story into **8–36 rapid-cut scenes** (`1.5s–3.5s` each, scaled to the narration length up to **120 seconds max**) with contiguous `start` times whose final scene end matches root `duration` (`<= 120`):

```json
{
  "title": "Short title",
  "duration": 30,
  "background": "#6fd6ff",
  "scenes": [
    {
      "start": 0,
      "duration": 2.8,
      "camera": "wide_town",
      "environment": "town",
      "sfx": "pop",
      "shake": 0,
      "zoom": 1,
      "props": [
        { "model": "assets/models/town/taxi.glb", "position": [2.4, 0.14, -6], "scale": 1.85, "rotation": 0 }
      ],
      "actors": [
        {
          "id": "mayor",
          "role": "mayor",
          "color": "#ff3b62",
          "pants": "#1e293b",
          "skin": "#f3bd83",
          "hair": "#1c1917",
          "hairStyle": "short",
          "face": "panicked",
          "position": [0, 0, 0],
          "rotation": 0,
          "animation": "panic"
        }
      ]
    }
  ]
}
```

- **Camera presets**: `wide_town` (`wideTown`), `medium_follow` (`street`), `closeup_face` (`closeUp`), `dramatic_zoom` (`dramaticZoom`), `shake`, `lowAngle`, `overhead`, `interior`, `space`. Optional `cameraPosition` and `cameraTarget` override presets.
- **Environments**: `town` (default), `interior`, `space`.
- **Animations**: `idle`, `walk`, `run`, `jump`, `panic`, `fall`, `point`, `spin`, `launch` (`moveDirection: -1` reverses `walk`/`run` travel).
- **Faces**: `neutral`, `happy`, `shocked`, `panicked`, `angry`.
- **SFX**: `whoosh`, `pop`, `boom`, `ding`, `none`, or `sfxEvents: [{ "type": "ding", "offset": 0.8, "volume": 0.25 }]`.
- Keep recurring characters visually consistent across cuts, and keep key action centered and clear of the lower karaoke caption zone.
- **Always use procedural blocky characters** (omit `"model"` on actors and style them via `color`, `pants`, `skin`, `hair`, `hairStyle`, `capColor`, `glasses`, `headphones`, `robloxHead`, etc., as in `scripts/build_elm_signal_story.py`). Never pass `assets/models/characters/character-*.glb` in `scene_plan.json`—Kenney GLBs have pre-baked costumes/makeup (geisha, zombie, etc.) that clash with skin/face patches.
- All owner-named cast members (`Ram`, `Rhyu`, `Mjay`, `Kurt`, `Emer`, `RK`) are **male**—always use `he/him/his` pronouns and male styling/roles for them. If a story includes female or other additional characters, generate randomized names for them.

### 3. Audio, karaoke captions, video render, and organic reach package

Generate the voiceover, top 2.6s `--hook` scroll-stopper banner, and platform-safe `.ass` karaoke subtitles, render `output/final_video.mp4`, then build the platform-specific metadata and cover images:

```sh
.venv/bin/python scripts/generate_audio.py script.txt --voice en-US-GuyNeural --rate +15% --hook "YOUR SHORT HOOK" --output output/voiceover.mp3 --captions output/captions.ass
node scripts/render_video.js --scene scene_plan.json --audio output/voiceover.mp3 --captions output/captions.ass --output output/final_video.mp4 --inspect
.venv/bin/python scripts/build_publish_package.py --script script.txt --scene scene_plan.json --video output/final_video.mp4 --out-dir output
```

(`en-US-AnaNeural` is also supported. Target `42–65s` for maximum organic completion & loop rate when possible; keep narration dominant so `bg_loop.wav` and SFX stay subtle under the voice.)

### 4. Required visual quality check

Before declaring completion, visually inspect the extracted PNG frames in `output/inspection/` (`frame-1.png`, `frame-2.png`, `frame-3.png`) and confirm:

- Lighting is bright, saturated, and free of blank/corrupted renders;
- Characters are fully visible, grounded cleanly, and not clipping into buildings, props, or the street;
- Active subjects are well-framed at phone size and faces are not covered by captions;
- Cuts show clear visual variety across scenes.

If any issue appears, adjust `scene_plan.json` (or the renderer), rerender, and re-inspect before reporting `output/final_video.mp4`, duration, resolution/fps, and voice used.

## Token-lean mode (preferred for batch / scheduled production)

Story-quality requirement after the rejected shadow episode: each narrated event
must have an actual renderer-supported interaction and visible consequence. Never
cycle generic animations or assume `shot_intent` prose creates animation. Preserve
cast and Part 1/Part 2 continuity. New weekly plans must use the version-2 narration
and review contract documented in WORKFLOW.md (`storyboard_version: 2`, exact
`narration_words`, script hash, actual object evidence, `requires_story_review: true`).
The `story_stage` object graph and explicit transform tracks are supported by the
Blender renderer. Keep audited episodes held until final rendered actions are
visually reviewed. Automated technical QA cannot approve story correspondence.
Never run the retired `scripts/correct_weekly_arcs.py` generator.

See `WORKFLOW.md`. In this mode the AI only authors `queue/<NNN-slug>/{script.txt,scene_plan.json,episode.json}`
following steps 1-2 above, then stops. Steps 3-4 (audio, render, QA, packaging, publishing) are run by
`scripts/pipeline.py` with no AI and no browser control; step 4's visual check is replaced by the automated
`qa_report.json` unless a failure is reported. Do not open a browser or view frames unless the user asks.
For version-2 storyboards, the final-video story review gate above supersedes the
old automated-only approval rule: authored specs and technical QA alone are not
publish-ready. The owner's request to correct these 14 episodes authorizes their
visual quality investigation; the weekly authoring job must leave unreviewed
episodes held rather than claiming they are ready.

Holds are publishing-only: valid held plans may render and package at 20:00.
The 22:30 Asia/Manila nightly review is explicitly authorized to inspect final
video frames, repair unpublished defects, rerender, and approve only after every
scene passes. It may then remove that episode's hold. It never uploads; the
00:30/06:00 API publisher checks approval and episode order independently.

Owner correction: WHEN ANY OUTPUT IS REJECTED, FIX IT IMMEDIATELY in the same run.
This includes scripts, storyboards, videos, captions and publish packages. Do not
postpone repairs to the next schedule or wait for the owner to ask again. A findings
report alone is not completion. Repair the affected source/renderer, rerender,
and inspect again until it passes. Prioritize the next midnight episode and its
6 AM continuation. Only an actual external blocker may leave repairs unfinished;
never stop merely because several scenes need work or rendering takes time.
Keep unapproved material blocked throughout repair; never invent approval.

Owner animation feedback (2026-12-10): Characters must NOT look stiff. Avoid long
static holds or rigid stock poses. Add fluid, lively body/torso/head/arm/leg
movements (multi-keyframe `hand_targets`, weight shifts, expressive gestures,
walks/turns, and shorter ~2–5s cuts) directly matched to the movements and
actions in the source video or narration, enhancing `scripts/render_blender.py`
animation curves whenever needed.

**OWNER SOURCE-REPLICATION CORRECTION (2026-12-10):** For reel-to-Roblox conversions, reproduce the entire supplied video's content and sequence, recognizable character/outfit designs, settings, props, interactions, movements, expressions, camera framing/cuts and timing in blocky Roblox form. Fluid animation must be appropriate to the source action; do not add arbitrary dancing, swaying, fighting or generic gesture loops just to make a shot move. Preserve intentional stillness. Map every source shot/action to implemented choreography and verify the rendered action against the source, including hand/prop contact and visible consequences. A topic-level retelling, generic animated illustration or technical QA pass is not proof of full replication. Preserve the full source duration when the owner requests the whole video; the short-story duration defaults do not truncate such adaptations.
