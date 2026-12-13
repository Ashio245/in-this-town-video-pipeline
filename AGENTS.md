# BlockClip agent instructions

This file is the short, authoritative entry point for work in this repository.
Follow it first. Use the other documents for their stated purpose; they must not
contradict this file.

## Scope and document boundaries

- `AGENTS.md`: current agent rules and non-negotiable quality gates.
- `PROJECT_CONTEXT.md`: current decisions, owner feedback, and clearly labelled
  historical context. It is not a live queue, scheduler, or publishing report.
- `WORKFLOW.md`: the implemented local pipeline, commands, gates, and limits.
- `LUNA_AUTHORING_PROMPT.md`: episode-spec authoring instructions for Luna.
- `PROMPT_TEMPLATE.md`: reusable prompt template for other series; keep its
  BlockClip contract aligned with this repository.
- `context/UGC_TIKTOK_SHOP_PROJECT_PROMPT.md`: a separate TikTok Shop project.
  Never apply its rules, queue, publishing assumptions, or credentials to
  BlockClip.

When a document conflicts with the code, describe the mismatch and make a
separate code task. Do not silently invent fields, renderer behavior, queue
status, or publication status.

## Runtime and output contract

- Work from the repository root. Internet access is allowed when research or
  online speech synthesis requires it.
- Use `.venv/bin/python`, Node, and the repository's local Blender EEVEE
  renderer. Blender is the rendering engine; FFmpeg is used by the existing
  video/audio pipeline.
- Preserve the existing export: 1080x1920 portrait, 30 fps, H.264 video,
  AAC 192k audio, and `yuv420p`. Maximum duration is 120 seconds.
- Keep narration in `script.txt`, choreography in `scene_plan.json`, and the
  generated media/package files in the episode output directory.
- Edge TTS is acceptable and key-free, but it is an online Microsoft speech
  service. Do not add an offline fallback or require a paid speech service.
- Secrets stay in the local secret mechanism or ignored `.env`; never print,
  hardcode, commit, or place credentials in prompts or public artifacts.

## Choose the correct story mode

### Original episode

Write a short, punchy spoken story beginning with “In this town...” and a
specific rule. Escalate through distinct, visible consequences and finish with
a twist or loop. The first action must be readable with audio muted.

For every narrated physical action, show:

1. the actor who acts;
2. the prop or character they touch;
3. the contact or trigger; and
4. the visible consequence.

Direct gaze, posture, weight shift, hands, and facial reaction toward the
relevant object or character. Use the renderer-supported `hand_targets`, actor
`motion`/`keyframes`, `lookAtX`, prop transform tracks, and camera controls when
they make the action clearer. Do not replace acting with an idle loop, random
motion, or a zoom. Preserve intentional stillness when the beat calls for it.

Keep blocky procedural characters visually consistent within an episode. Use
the existing actor schema and supported camera/environment values; do not add
new JSON fields just to describe an idea.

### Reference adaptation

When adapting a supplied video, preserve the requested duration, sequence,
character/outfit designs, settings, props, interactions, movements,
expressions, camera framing, cuts, and timing in blocky form. Match the source
action rather than forcing the clip into the original-episode hook/escalation
template. Do not add arbitrary dancing, fighting, swaying, or other motion.

## Storyboard and evidence rules

Use the existing v2 contract when authoring queued episodes:
`storyboard_version: 2`, `requires_story_review: true`, exact contiguous
`narration_words`, the script hash, episode metadata, and `story_evidence`.

Evidence must name the actual actor and prop, state the starting state, contact
or trigger, and visible outcome. A descriptive `shot_intent` alone is not
evidence. For example, the power-core opening in
`queue/_done/005-bread-tomorrow-p1` is a documentation example only: Nova looks
at the core, reaches, makes contact, pulls away, and Rook visibly reacts to his
shadow moving. Do not edit that episode merely because it appears here.

Use only renderer-supported geometry and transforms. The structural checker
accepts prop `tracks` on `position`, `rotation`, or `scale`; actor contact is
implemented through `hand_targets` using the forms supported in
`scripts/render_blender.py`. Confirm any proposed field in the code before
putting it in a plan.

## Production, review, and release

- In token-lean mode, AI authors only the three episode files in the queue and
  stops. Local scripts handle audio, fitting, Blender rendering, technical QA,
  packaging, and API publishing.
- Run structural validation before production. Technical QA checks media health;
  it does not approve acting, continuity, or story/action correspondence.
- `scripts/prepare_story_review.py` currently extracts stills at 5%, 50%, and
  90% of each shot. Those samples can miss the actual contact moment. The
  reviewer must inspect the final MP4 at before/contact/consequence moments for
  key interactions and use a short playback segment when stills are
  insufficient. This is a review procedure, not a claim about the extractor.
- Approve only after the final video, source plan, and script hashes match and
  every scene/action passes review. Keep hash-bound approval and the release
  gate. A rejected unpublished output must be repaired, rerendered, and
  re-reviewed in the same run; keep it blocked while repairing.
- Never overwrite, rerender over, or repost a published or partially uploaded
  episode. Published material needs a separate replacement workflow and
  explicit authorization.
- Preserve the existing YouTube and Facebook API integrations and their release
  checks. Do not change platforms, schedules, credentials, or publishing
  settings as part of documentation or episode authoring.

Before reporting completion, run the relevant checks, inspect the actual final
video when story quality is in scope, and report blockers precisely. Do not
claim that an old note proves current queue or publishing status.
