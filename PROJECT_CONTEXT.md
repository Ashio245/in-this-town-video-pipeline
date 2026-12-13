# BlockClip project context

`AGENTS.md` is the authoritative entry point. This file records current
decisions and owner feedback; it does not report live queue, scheduler, or
publishing status. Check the filesystem and `pipeline.py status` when current
state matters.

## Current decisions

- Keep Blender EEVEE, FFmpeg, the existing vertical export, Edge TTS narration,
  burned-in ASS karaoke captions, technical QA, hash-bound story review, and
  the existing release gates.
- Edge TTS is key-free but online. Do not add an offline fallback or require a
  paid speech service.
- Routine production and release use the local pipeline and the existing API
  integrations. Do not replace or expand publishing integrations in a docs or
  authoring task.
- Keep the YouTube and Facebook integrations as currently implemented. Treat
  any platform list, credential state, or publication claim as live data only
  when read from current configuration or API results; never infer it from this
  document.
- TikTok Shop is a separate project. Its context is
  `context/UGC_TIKTOK_SHOP_PROJECT_PROMPT.md`; its rules, assets, credentials,
  queue, and publishing assumptions do not apply to BlockClip.

## Owner feedback: current quality rules

### Original episodes

The opening action must be understandable with audio muted. When narration
says an actor takes, pushes, breaks, opens, closes, drops, or otherwise uses
something, the shot must show the actor, the touched prop, the contact or
trigger, and the visible consequence.

Direct the performance: gaze toward the relevant subject, readable posture and
weight shift, purposeful hands, and a reaction that follows the consequence.
Use only existing renderer support: actor `hand_targets`, `motion`,
`keyframes`, `lookAtX`, camera presets/overrides, and prop tracks. Do not use
idle loops, random movement, or a zoom as a substitute for acting. Intentional
stillness is valid when it is part of the beat.

Concrete evidence names the actor and prop and describes the start state,
contact/trigger, and outcome. The power-core opening in
`queue/_done/005-bread-tomorrow-p1` is a documentation example only: Nova looks
at the core, reaches, makes contact, pulls away, and Rook visibly reacts to his
shadow moving. It is not authorization to edit that episode.

### Reference adaptations

For a supplied video, preserve the requested duration, sequence, recognizable
character and outfit designs, settings, props, interactions, movements,
expressions, framing, cuts, and timing in blocky form. Do not force an
adaptation into the original-episode template or add arbitrary motion merely to
make it look active. Preserve intentional stillness from the source.

### Rejection and release

When an unpublished output is rejected, repair the source, rerender or
regenerate what changed, and re-review it in the same run. Keep it blocked while
repairing. Do not invent approval to meet a posting deadline.

The final MP4 must be reviewed at actual before/contact/consequence moments for
key interactions. `prepare_story_review.py` samples 5%, 50%, and 90% of each
shot, so those stills are an aid, not proof that the action was captured. Use a
short playback segment when the stills are insufficient. Technical QA does not
approve acting, continuity, or story correspondence.

Keep hash-bound approval tied to the final video, copied source plan, and
script. Never overwrite, rerender over, or repost a published or partially
uploaded episode; use a separately authorized replacement process.

## Implemented contract references

- `scripts/render_blender.py` supports procedural blocky actors, animation and
  motion controls, `lookAtX`, world-space `hand_targets`, camera presets and
  position/target overrides, and story-stage prop transforms.
- `scripts/storyboard_checks.py` checks script hashes, contiguous narration
  ranges, supported story-stage shapes and `position`/`rotation`/`scale` tracks,
  evidence object references, and hash-bound release review fields. It does not
  judge whether an action looks correct.
- `scripts/generate_audio.py` uses online Edge TTS word boundaries and writes
  ASS karaoke captions. It does not provide an offline speech path.
- `scripts/prepare_story_review.py` extracts the documented 5%/50%/90% stills
  and writes a pending manifest; it does not approve an episode.

## Historical notes (non-authoritative)

The following are retained only to explain why current safeguards exist. They
must not be read as current queue counts, publication status, schedule state,
or approval state:

- Earlier December recovery work found that generic actor/prop loops and
  technical QA could pass while story actions were not visible.
- Earlier notes recorded repairs to old episodes and publication results. Those
  posts are immutable history; do not overwrite or repost them.
- Earlier notes described browser-based tasks, four-platform publishing, and
  scheduled agent IDs. Those notes are retired references, not instructions or
  live status. Use the current code and configuration instead.

For the real command sequence and release gates, read `WORKFLOW.md`. For episode
authoring, read `LUNA_AUTHORING_PROMPT.md` or `PROMPT_TEMPLATE.md`.
