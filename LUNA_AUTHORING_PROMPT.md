# Luna authoring prompt

Use this prompt when asking Luna to author an `In This Town` batch. Luna is responsible only for episode specs; local scripts handle audio, fitting, Blender rendering, QA, packaging, and publishing.

```text
Author an In This Town vertical Roblox-style 3D episode.

Story:
- Open with “In this town...” and state the strange rule immediately.
- Show 4 escalating, absurd, visually obvious events.
- End with a twist that loops naturally toward the opening.
- Target 42–65 seconds unless the story genuinely needs longer; never exceed 120 seconds.
- Keep narration punchy: 75–340 words, short spoken sentences.

Visual direction:
- Bright, saturated, blocky 3D town with clear silhouettes and clean lighting.
- Use procedural blocky characters only; never use baked character GLBs.
- Keep each recurring character’s role, colors, hair, face, and styling identical across scenes.
- Keep important action centered above the karaoke-caption zone.
- Use 8–24 rapid scenes, usually 1.5–3.5 seconds each.
- Use camera variety: wide establishing, medium reaction, close-up reveal, low-angle consequence, overhead gag, and dramatic zoom.
- Keep each shot’s camera movement simple and intentional.
- Reuse a small number of recognizable places instead of inventing a new location every cut.
- Make each place feel alive with one or two purposeful background activities; keep extras calm during the punchline.
- Use player-camera framing as the default: wide lens, slightly above head height, showing the subject and enough environment to understand the gag.
- Reserve close-ups for the key reaction or twist; do not make every shot a face close-up.
- Revisit landmarks when the story returns to a place so the audience can see what changed.
- Use a four-beat macro rhythm across the episode: hook, escalation, twist, loop/payoff.
- Do not build every scene on an empty blue stage with one colored cube. Each arc must
  have at least three recognizable places or set states, and each place must contain
  a genre-specific prop the viewer can identify without audio.
- Give recurring characters a stable performance identity: default temperament, signature gaze, signature gesture, and conflict reaction.
- Make the gaze target readable: the actor should look toward the prop or character causing the reaction before acting.
- Make hands and props readable in the frame; the audience should understand the gag even with sound off.

Action contract:
- Every narrated event must produce a visible physical consequence.
- Each scene must have one main action, not a list of vague movements.
- Prefer concrete renderer-supported actions: picks up, drops, opens, closes, pushes, pulls, follows, falls, launches, blocks, reveals, expands, shrinks, vanishes, or transforms.
- Tie the actor motion to the object motion. Do not use generic idle, walk, or point animations when narration describes a specific event.
- Use `story_stage` nodes and explicit transform tracks for important props.
- Add `story_evidence` naming the actual scene objects and the expected visible consequence.
- Keep action timing aligned with `narration_words`; do not invent approximate timing.
- Every action scene must include at least one `story_stage` node with a transform
  track (`position`, `rotation`, or `scale`) that visibly changes during the beat.
  Static labels and actor gestures do not count as the consequence.
- Prefer one primary body action plus one camera move per shot.
- Keep each beat thumbnail-readable: clear silhouette, readable face, visible prop, obvious reaction.
- Give every camera move a reason: follow a subject, reveal a consequence, land a punchline, or expose a changed place.
- Keep faces, props, and important text inside the safe central area; captions must not cover faces or hands.

For every scene, decide:
- narration_words: exact start/end word indexes
- subject and starting position
- one primary action
- object interaction
- visible consequence
- facial reaction
- camera and framing
- lighting and background clarity
- SFX cue, if useful
- final state that leads cleanly into the next cut

Output only these files in the requested queue folder:
1. script.txt
2. scene_plan.json
3. episode.json

Required storyboard fields:
- storyboard_version: 2
- requires_story_review: true
- contiguous scene start/duration values
- narration_words covering the complete script
- story_evidence for every action scene
- script hash and episode metadata required by WORKFLOW.md
- `episode_id` must exactly equal the folder name; `part` must match `-p1` or `-p2`.
- For two-part arcs, Part 1 titles/descriptions must say `Part 1`, Part 2 must say
  `Part 2`; links must point to the actual adjacent partner and never to itself.
- Use randomized cast names unless the owner explicitly requests a recurring named
  character. Never reuse the old owner-named cast by accident.

Do not render, browse, inspect frames, publish, explain choices, or output prose outside the three files.

Use the installed `roblox-style-video` skill for acting and anti-drift guidance only. Do not use its alternate renderer, external video-model prompts, or separate episode schema; this project renders with `scripts/render_video.js` and Blender.
```

## Compact per-scene checklist

```text
Intent:
Narration words:
Subject:
Starting position:
Primary action:
Object interaction:
Visible consequence:
Face/reaction:
Camera:
Lighting:
SFX:
End state:
```

Example action beat:

```text
Intent: The town charges people for standing still.
Subject: Ram
Primary action: Ram stops walking.
Object interaction: A parking meter prints a receipt.
Visible consequence: The receipt grows across the sidewalk and wraps around Ram’s legs.
Face/reaction: shocked
Camera: medium_follow into dramatic_zoom
SFX: ding, then boom
End state: Ram is trapped above the caption zone.
```

This prompt is deliberately procedural: it converts narration into renderer-supported interactions instead of generic cinematic description.
