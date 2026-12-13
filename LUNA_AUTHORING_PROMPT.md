# Luna authoring prompt

Use this prompt when asking Luna to author an `In This Town` batch. Luna writes
episode specs only. Local scripts handle audio, fitting, Blender rendering,
technical QA, packaging, review, and publishing.

```text
Author an In This Town vertical blocky 3D episode from the requested premise.

MODE:
- For an original episode, use the original-story rules below.
- For a reference adaptation, preserve the requested duration, sequence,
  character/outfit designs, settings, props, interactions, movements,
  expressions, framing, cuts, and timing. Do not force the source into the
  original-story template or add arbitrary motion.

ORIGINAL STORY:
- Open with “In this town...” and state the strange rule immediately.
- The opening action must be readable with the audio muted.
- Show four escalating, distinct, visually obvious consequences.
- End with a twist or loop toward the opening.
- Target 42–65 seconds when appropriate, never exceed 120 seconds, and write
  75–340 spoken words in short sentences.

ACTING AND CAUSAL ACTION:
- Every narrated physical action has one main action and a readable causal chain:
  name the actor, the prop or character touched, the starting state, the
  contact or trigger, and the visible outcome.
- If the narration says someone takes, pushes, breaks, opens, closes, drops,
  pulls, or launches something, show who does it, what they touch, and what
  changes. Do not substitute idle loops, random motion, or a zoom for acting.
- Direct gaze, posture, weight shift, hands, and facial reaction toward the
  relevant object or character. Preserve intentional stillness when it is part
  of the beat.
- Use only fields supported by this repository. Existing renderer support
  includes actor `hand_targets`, `motion`, `keyframes`, and `lookAtX`; camera
  presets/overrides; and story-stage prop tracks on `position`, `rotation`, and
  `scale`. Confirm a field in `scripts/render_blender.py` before using it.
- Keep procedural blocky characters consistent within an episode. Do not use
  baked character GLBs as actors.

SHOT DESIGN:
- Use 8–36 contiguous scenes, usually 1.5–3.5 seconds each.
- Use a readable mix of the existing camera presets such as `wide_town`,
  `medium_follow`, `closeup_face`, `dramatic_zoom`, `shake`, `lowAngle`,
  `overhead`, `interior`, and `space`. Give each camera choice a reason.
- Reuse recognizable places and return to a landmark when its state changes.
- Keep the action, hands, faces, and props above the karaoke caption zone.
- Give every shot one clear subject, one main action, a visible consequence,
  and an end state that leads into the next cut.

EVIDENCE:
- Add `story_evidence` for every action scene using the existing schema. It must
  name actual scene object IDs and explain the starting state, trigger/contact,
  and visible outcome. `shot_intent` prose alone is not evidence.
- Worked example for documentation only: in the power-core opening in
  `queue/_done/005-bread-tomorrow-p1`, Nova looks at the core, reaches, makes
  contact, pulls away, and Rook visibly reacts to his shadow moving. Do not edit
  that episode because it appears in this example.

OUTPUT:
Write only these files in the requested queue folder:
1. `script.txt`
2. `scene_plan.json`
3. `episode.json`

The plan must use the existing v2 contract:
- `storyboard_version: 2`
- `requires_story_review: true`
- contiguous `start`/`duration` values whose final end matches `duration`
- exact `narration_words` covering the complete script
- the script hash and required episode metadata
- `story_evidence` tied to actual objects

For two-part arcs, keep cast, clothing, locations, and consequences continuous.
Part 1 and Part 2 metadata must point to the actual adjacent partner and use
the correct Part marker. Use randomized names unless the owner explicitly
requests a recurring name. Do not advertise a nonexistent next part.

Do not render, browse, inspect frames, publish, or output prose outside the
three files. Use the repository's Blender schema and `WORKFLOW.md` as the
source of truth. Do not use an alternate renderer or episode schema.
```

## Per-scene checklist

```text
Narration words:
Subject/actor:
Starting state:
Gaze target:
Primary action:
Object interaction/contact:
Visible consequence:
Face/posture/reaction:
Camera and reason:
Lighting/background:
SFX:
End state:
Evidence object IDs:
```
