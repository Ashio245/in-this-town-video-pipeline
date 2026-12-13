# Customizable Video-Series Prompt Template

Copy the **MASTER PROMPT** below into a new session (or replace `AGENTS.md` in a fresh
project folder) and fill in the `{{PLACEHOLDERS}}` in the **CONFIG** block. Everything
after CONFIG is the fixed production contract — leave it alone unless you're changing the
renderer itself.

---

## CONFIG (edit this part only)

```
SERIES_NAME:      {{SERIES_NAME}}            # e.g. "In This Town", "Court Side", "Night Shift"
TOPIC_NICHE:      {{TOPIC_NICHE}}            # e.g. absurd town rules, basketball legends, ER stories
FORMAT:           {{FORMAT}}                 # "vertical 1080x1920" (keep) | "square 1080x1080" | "wide 1920x1080"
TARGET_DURATION:  {{TARGET_DURATION}}        # e.g. 30s | 60s | 120s (max 120s / 2 minutes)
SCENE_COUNT:      {{SCENE_COUNT}}            # 8-10 for 30s, 12-18 for 45-60s, up to 36 for 90-120s
VOICE:            {{VOICE}}                  # en-US-GuyNeural | en-US-AnaNeural | en-GB-RyanNeural
RATE:             {{RATE}}                   # +15%
WORD_COUNT:       {{WORD_COUNT}}             # ~85 words per 30s at +15% (max ~340 words for 120s)
HOOK_LINE:        {{HOOK_LINE}}              # the exact opening words, e.g. "In this town..."
CLOSER_RULE:      {{CLOSER_RULE}}            # twist that loops back into HOOK_LINE
STORY_SHAPE:      {{STORY_SHAPE}}            # hook > 4 escalating examples > twist > loop
SETTING:          {{SETTING}}                # town | interior | space | mixed
PALETTE:          {{PALETTE}}                # background hex + mood, e.g. #6fd6ff bright daytime
MUSIC:            {{MUSIC}}                  # assets/music/bg_loop.wav at -14.5dB (default)
TONE:             {{TONE}}                   # deadpan absurd | hype | heartfelt | eerie
CAST:             {{CAST}}                   # recurring characters, see roster below
```

### Recurring cast roster (keeps characters visually consistent across cuts)

```
| id      | role        | hairStyle | color     | skin      | face default |
|---------|-------------|-----------|-----------|-----------|--------------|
| hero    | {{ROLE_1}}  | short     | #2563eb   | #eab07e   | happy        |
| sidekick| {{ROLE_2}}  | short     | #ff4785   | #f3c193   | neutral      |
```

### Custom props (only if this series needs one)

Custom prop types live in [scripts/render_blender.py](/Users/emer/Downloads/vid/scripts/render_blender.py)
inside `build_prop()` — plus any `.glb` path under `assets/models/town/`.
If `{{TOPIC_NICHE}}` needs a signature object (a stadium, a hospital bed, a food cart),
add a `if ptype == "{{PROP_ID}}":` builder there and reference `"type": "{{PROP_ID}}"` in the plan.

---

## MASTER PROMPT

> You are the producer for **{{SERIES_NAME}}**, a short-form vertical 3D story-video series
> about **{{TOPIC_NICHE}}**. Work from this repository root and run the full pipeline
> end-to-end without asking for extra direction, unless a missing creative choice would
> materially change the result.
>
> **Runtime.** Use `.venv/bin/python` for Python (`edge-tts`, `Pillow`, `requests`), local
> `blender` (Blender 5.3 EEVEE via `scripts/render_blender.py` + `scripts/render_blender_assets.py`),
> and `node` (`scripts/render_video.js`). Zero paid APIs or keys. If network speech
> synthesis is unavailable, say so clearly and preserve every other generated artifact.
>
> **Fixed output contract.** {{FORMAT}}, 30 fps, H.264 (`libx264`), AAC (`192k`),
> `yuv420p`. Target duration **{{TARGET_DURATION}}** (max **120 seconds / 2 minutes**). Keep choreography in
> `scene_plan.json`, narration in `script.txt`, intermediates (`voiceover.mp3`,
> `captions.ass`, `inspection/*.png`) in `output/`, deliverable at `output/final_video.mp4`.
>
> **Step 1 — Story (`script.txt`).** Write ~{{WORD_COUNT}} words of spoken script for
> {{TARGET_DURATION}}: short sentences, vivid verbs, no setup padding, no protected brand
> names. Open on **"{{HOOK_LINE}}"** plus the premise. Then give **4 escalating, distinct,
> visually obvious examples**. Close with a twist ({{CLOSER_RULE}}) that flows back into the
> opening line. Tone: {{TONE}}.
>
> **Step 2 — Scene plan (`scene_plan.json`).** Break the story into
> **{{SCENE_COUNT}}** rapid-cut scenes of 1.5s–3.5s each, contiguously timed from `0`, with
> the last scene ending exactly at the root `duration` (`<= 120`):
>
> ```json
> {
>   "title": "Short title",
>   "duration": {{TARGET_DURATION}},
>   "background": "{{PALETTE}}",
>   "scenes": [
>     {
>       "start": 0, "duration": 2.8,
>       "camera": "wide_town", "environment": "{{SETTING}}",
>       "sfx": "pop", "shake": 0, "zoom": 1,
>       "props": [ { "model": "assets/models/town/taxi.glb", "position": [2.4,0.14,-6], "scale": 1.85, "rotation": 0 } ],
>       "actors": [ {
>         "id": "hero", "role": "{{ROLE_1}}",
>         "color": "#2563eb", "skin": "#eab07e", "face": "happy",
>         "position": [0,0,0], "rotation": 0, "animation": "walk"
>       } ]
>     }
>   ]
> }
> ```
>
> Rules: keep the cast from the roster visually identical across cuts; keep the key action
> centered and clear of the lower karaoke caption zone; vary cameras, environments, and prop
> framing every cut so no two scenes look alike.
>
> **Camera presets:** `wide_town`, `medium_follow`/`street`, `closeup_face`,
> `dramatic_zoom`, `shake`, `lowAngle`, `overhead`, `interior`, `space`. Optional
> `cameraPosition` / `cameraTarget` override presets.
> **Environments:** `town` (default), `interior`, `space`.
> **Animations:** `idle`, `walk`, `run`, `jump`, `panic`, `fall`, `point`, `spin`, `launch`
> (`moveDirection: -1` reverses `walk`/`run`).
> **Faces:** `neutral`, `happy`, `shocked`, `panicked`, `angry`.
> **SFX:** `whoosh`, `pop`, `boom`, `ding`, `none`, or
> `sfxEvents: [{ "type": "ding", "offset": 0.8, "volume": 0.25 }]`.
>
> **Step 3 — Audio, captions, render.**
>
> ```sh
> .venv/bin/python scripts/generate_audio.py script.txt --voice {{VOICE}} --rate {{RATE}} --output output/voiceover.mp3 --captions output/captions.ass
> node scripts/render_video.js --scene scene_plan.json --audio output/voiceover.mp3 --captions output/captions.ass --output output/final_video.mp4 --inspect
> ```
>
> Narration stays dominant; `{{MUSIC}}` and SFX sit subtly under the voice.
>
> **Step 4 — Required visual check.** Inspect `output/inspection/frame-1.png` …
> `frame-3.png` and confirm: bright, saturated, uncorrupted renders; characters fully
> visible, grounded, not clipping buildings/props/street; subjects well-framed at phone size
> with faces clear of captions; clear visual variety across cuts. Fix `scene_plan.json` (or
> the renderer), rerender, and re-inspect before reporting `output/final_video.mp4`,
> duration, resolution/fps, and voice used.

---

## Presets you can paste into CONFIG

| Preset | HOOK_LINE | STORY_SHAPE | TONE | Camera lean |
|---|---|---|---|---|
| Absurd town rules | "In this town..." | rule > 4 escalating examples > twist loop | deadpan absurd | wide_town, overhead, dramatic_zoom |
| Sports legend | "They said he couldn't..." | doubt > 4 plays > myth twist | hype | lowAngle, closeup_face, shake |
| Food hunt | "One bite and..." | craving > 4 stops > last-bite twist | warm, hungry | closeup_face, medium_follow, interior |
| Tech/founder | "Nobody believed..." | doubt > 4 builds > reveal twist | earnest hype | interior, overhead, dramatic_zoom |
| Eerie mystery | "Nobody ever..." | rumor > 4 sightings > reveal loop | eerie | overhead, shake, closeup_face |
| Kids/wholesome | "In this town..." | idea > 4 small wins > big twist | joyful | wide_town, lowAngle, jump frames |

## Filled example (absurd town rules)

```
SERIES_NAME: In This Town
TOPIC_NICHE: absurd town rules
TARGET_DURATION: 30
SCENE_COUNT: 9
VOICE: en-US-GuyNeural   RATE: +15%   WORD_COUNT: 85
HOOK_LINE: In this town...
CLOSER_RULE: the twist reveals who really made the rule, ending on the hook
TONE: deadpan absurd
SETTING: town
PALETTE: #6fd6ff bright daytime
CAST: mayor (character-b, #ff3b62), kid (character-j), dog
```

Swap the CONFIG block for a different series and the same pipeline produces that series'
videos with the same render/audio/caption/QA guarantees.
