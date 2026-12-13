# BlockClip workflow

`AGENTS.md` is the short authoritative rulebook. This file documents the
implemented pipeline and the release contract. It does not claim that a local
queue, launchd job, credential, or post is currently live; inspect current state
when that matters.

## 1. Author an episode

An episode folder contains only the authoring inputs:

```text
queue/<slug>/script.txt
queue/<slug>/scene_plan.json
queue/<slug>/episode.json
```

In token-lean mode, AI writes those files and stops. Original episodes must
open with a mute-readable action and give each narrated physical action a
visible causal chain: actor, touched prop, contact/trigger, and consequence.
Reference adaptations instead preserve the supplied video's requested timing,
sequence, designs, framing, and actions.

Use the v2 storyboard contract already checked by the repository:

- `storyboard_version: 2`
- `requires_story_review: true`
- contiguous `narration_words` covering the full script
- the script hash and episode metadata
- `story_evidence` naming actual scene objects and expected consequences

Do not invent schema fields. Confirm renderer behavior in
`scripts/render_blender.py` before authoring a field. The renderer currently
supports actor `hand_targets` (`from`/`to`, `keys`, or `arc`), actor `motion`
and `keyframes`, `lookAtX`, camera presets/overrides, and story-stage prop
tracks on `position`, `rotation`, and `scale`.

Validate an authored folder without rendering:

```sh
.venv/bin/python scripts/pipeline.py validate queue/<slug>
```

## 2. Produce locally

The production stages are resumable and write to
`output/batch/<slug>/`:

```sh
.venv/bin/python scripts/pipeline.py produce queue/<slug>
# or, for a controlled repair of an unpublished episode:
.venv/bin/python scripts/pipeline.py produce queue/<slug> --force
```

The pipeline runs the existing stages in order:

1. validate and copy the source spec;
2. call online, key-free Edge TTS through `scripts/generate_audio.py`;
3. fit scene cuts to measured word boundaries;
4. render with Blender EEVEE through `scripts/render_video.js`;
5. run technical media QA;
6. build covers, captions, and platform metadata.

The existing export remains 1080x1920, 30 fps, H.264/AAC, `yuv420p`, with a
hard maximum of 120 seconds. FFmpeg remains part of the existing audio/video
and inspection path. There is no offline speech fallback in this workflow.

Render a bounded queue batch with:

```sh
.venv/bin/python scripts/pipeline.py produce-queue --max 4
```

`qa_report.json` is technical QA only. It checks media properties, audio,
brightness/saturation, blank frames, and coarse visual variety. It does not
approve acting, physical contact, continuity, or story/action correspondence.

## 3. Review the final video

Inspect the final MP4, not just the source plan or a technical report. The
review preparation tool is useful for extracting stills:

```sh
.venv/bin/python scripts/prepare_story_review.py output/batch/<slug>
.venv/bin/python scripts/pipeline.py review-queue
```

The current tool samples 5%, 50%, and 90% of every fitted shot and creates
`story_inspection/<scene>-05.png`, `-50.png`, `-90.png`, contact sheets, and a
pending manifest. These samples can miss a brief reach, contact, pull-away, or
reaction. The reviewer must additionally locate and inspect the actual
before/contact/consequence moments in the final MP4 for every key interaction.
Use a short playback segment when stills cannot establish timing or contact.
This is a human/AI review procedure, not a feature the extractor performs.

Pass review only when:

- the mute opening is readable;
- the named actor touches the named prop or character as narrated;
- the starting state, trigger/contact, and visible consequence are clear;
- gaze, posture, hands, reactions, framing, and continuity support the action;
- reference adaptations match their requested source sequence and timing; and
- lighting, grounding, captions, and camera framing are acceptable.

Technical QA alone never supplies story approval.

The hash-bound review record must have `status: approved`, the current
`video_sha256`, `plan_sha256`, and `script_sha256`, every zero-based scene in
`reviewed_scenes`, and `action_frames_reviewed: true`. The release checker in
`scripts/storyboard_checks.py` invalidates approval when those artifacts change.

## 4. Repair rejected unpublished work

Rejection is an intermediate state. Repair the source or renderer, rerender or
regenerate what changed, prepare fresh review material, and review again in the
same run. Keep the episode held while repairing. Never clear a hold or invent
approval to meet a slot.

Published or partially uploaded episodes are protected: do not overwrite,
rerender over, or repost them. A replacement requires a separate explicit
workflow and new release authorization.

## 5. Release through the existing APIs

The current code exposes these commands:

```sh
.venv/bin/python scripts/pipeline.py status
.venv/bin/python scripts/pipeline.py doctor
.venv/bin/python scripts/pipeline.py publish <slug>
.venv/bin/python scripts/pipeline.py publish-next
```

Publishing checks production state, final-video review hashes, episode order,
declared release slot, and API verification. It uses the existing configured
YouTube and Facebook integrations. Do not change integrations, schedules,
credentials, or publishing settings in a documentation or authoring task.

The repository can generate/install launchd definitions with:

```sh
.venv/bin/python scripts/pipeline.py install-schedule --load
```

That command changes machine scheduling and is outside a docs-only task. When
current scheduling matters, inspect the installed jobs and their logs instead
of relying on historical notes.

## 6. Artifact locations

Per-episode output is under `output/batch/<slug>/`, including the final MP4,
voiceover, ASS captions, covers, `qa_report.json`, `publish_package.json`,
`state.json`, and—after review—`story_review.json`. The authoritative source
files remain in the queue episode folder. Generated output does not replace
the source plan.
