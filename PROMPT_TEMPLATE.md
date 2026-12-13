# BlockClip episode-authoring prompt template

Use this template for a new series or batch. `AGENTS.md` remains authoritative;
`WORKFLOW.md` documents the implemented commands and release gates.

## CONFIG (edit this section)

```text
SERIES_NAME:      {{SERIES_NAME}}
TOPIC_NICHE:      {{TOPIC_NICHE}}
MODE:             original | reference_adaptation
FORMAT:           vertical 1080x1920
TARGET_DURATION:  {{TARGET_DURATION}}       # never over 120s
SCENE_COUNT:      {{SCENE_COUNT}}            # 8–36
VOICE:            en-US-GuyNeural | en-US-AnaNeural
RATE:             +15%
WORD_COUNT:       {{WORD_COUNT}}             # 75–340
HOOK_LINE:        In this town...
CLOSER_RULE:      {{CLOSER_RULE}}
STORY_SHAPE:      {{STORY_SHAPE}}
SETTING:          {{SETTING}}
PALETTE:          {{PALETTE}}
TONE:             {{TONE}}
CAST:             {{CAST}}
REFERENCE_NOTES:  {{REFERENCE_NOTES}}
```

## MASTER PROMPT

> You are authoring one episode for **{{SERIES_NAME}}**, a vertical blocky 3D
> story series about **{{TOPIC_NICHE}}**. Work from the repository root. Write
> only `script.txt`, `scene_plan.json`, and `episode.json` in the requested
> queue folder. Do not render, inspect frames, browse, publish, or output prose.
>
> Runtime and schema are fixed by this repository. Use the existing Blender
> scene-plan schema and `WORKFLOW.md`; do not invent JSON fields, use an
> alternate renderer, or create a separate episode schema. The output is
> 1080x1920 portrait, 30 fps, H.264/AAC, with a hard 120-second maximum.
>
> **If MODE is `original`:** open with “In this town...” and the strange rule.
> The first action must read clearly with audio muted. Show four escalating,
> distinct, visually obvious consequences and finish with {{CLOSER_RULE}}. Use
> short spoken sentences and {{WORD_COUNT}} words. Every narrated physical
> action must show the named actor, the touched prop or character, the starting
> state, the contact or trigger, and the visible outcome. Direct gaze, posture,
> weight shift, hands, and reaction toward the action. Do not use idle loops,
> random movement, or zooms as substitutes for acting; preserve intentional
> stillness.
>
> **If MODE is `reference_adaptation`:** follow {{REFERENCE_NOTES}} and
> reproduce the requested duration, complete sequence, recognizable
> character/outfit designs, settings, props, interactions, movements,
> expressions, camera framing, cuts, and timing in blocky form. Do not force the
> reference into the original-story hook/escalation template or add arbitrary
> movement.
>
> Use procedural blocky actors and keep each recurring character consistent.
> Existing renderer controls include actor `hand_targets`, `motion`,
> `keyframes`, and `lookAtX`; camera presets/overrides; and story-stage prop
> tracks on `position`, `rotation`, and `scale`. Confirm fields in
> `scripts/render_blender.py` before authoring them.
>
> Use {{SCENE_COUNT}} contiguous 1.5–3.5-second scenes when appropriate. Give
> each scene one subject, one main action, a reasoned camera, a readable face
> and gaze, a visible prop consequence, and an end state leading into the next
> cut. Keep important action above the karaoke caption zone and reuse
> recognizable places.
>
> For each action scene, add existing-schema `story_evidence` that names the
> actual actor and prop and states the starting state, trigger/contact, and
> visible outcome. A `shot_intent` sentence alone is insufficient. The power
> core in `queue/_done/005-bread-tomorrow-p1` is a documentation example only:
> Nova looks at the core, reaches, contacts it, pulls away, and Rook reacts to
> his shadow moving. Do not edit that episode because of this example.
>
> The plan must include `storyboard_version: 2`,
> `requires_story_review: true`, exact contiguous `narration_words`, the script
> hash, and valid episode metadata. For two-part arcs preserve cast, clothing,
> places, consequences, and actual adjacent-part links; use the correct Part 1
> or Part 2 marker and do not advertise a nonexistent next part.

## Per-scene worksheet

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

## Filled CONFIG example

```text
SERIES_NAME: In This Town
TOPIC_NICHE: absurd town rules
MODE: original
TARGET_DURATION: 45s
SCENE_COUNT: 14
VOICE: en-US-GuyNeural
RATE: +15%
WORD_COUNT: 130
HOOK_LINE: In this town...
CLOSER_RULE: the rule reveals who created it and loops back to the opening
STORY_SHAPE: hook > four escalating actions > twist > loop
SETTING: town
PALETTE: #6fd6ff bright daytime
TONE: deadpan absurd
CAST: two randomized procedural blocky characters
REFERENCE_NOTES: none
```
