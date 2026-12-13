# BlockClip project context

## Current authoritative workflow (supersedes legacy notes below)

**OWNER SOURCE-REPLICATION CORRECTION (2026-12-10):** For reel-to-Roblox conversions, reproduce the entire supplied video's content and sequence, recognizable character/outfit designs, settings, props, interactions, movements, expressions, camera framing/cuts and timing in blocky Roblox form. Fluid animation must be appropriate to the source action; do not add arbitrary dancing, swaying, fighting or generic gesture loops just to make a shot move. Preserve intentional stillness. Map every source shot/action to implemented choreography and verify the rendered action against the source, including hand/prop contact and visible consequences. A topic-level retelling, generic animated illustration or technical QA pass is not proof of full replication. Preserve the full source duration when the owner requests the whole video; the short-story duration defaults do not truncate such adaptations.

**OWNER RULE: WHEN YOU REJECT AN OUTPUT, FIX IT IMMEDIATELY.**
This applies to scripts, storyboards, rendered videos, captions and publish
packages. Continue in the same run: repair the defect, rerender or regenerate
what changed, inspect again, and repeat until it passes. Do not finish with only
a rejection report, postpone the repair to the next scheduled job, or wait for
the owner to ask again. Keep failed material blocked while repairing it; never
invent approval to meet a posting deadline. Only a genuine external blocker may
leave work unfinished, and that blocker must be stated precisely.

**OWNER FEEDBACK (2026-12-10): ELIMINATE STIFF CHARACTER ANIMATION — ADD FLUID, VIDEO-MATCHED MOVEMENTS.**
Do not let characters stand stiffly in static poses or hold one looped pose across long 10–20s scenes. For all future episodes and reel-to-Roblox adaptations:
- **Match movements to the source video / narration**: Break beats into shorter, dynamic shots (~2–5s) that mirror the actual physical actions, turns, gestures, walks, reactions, and camera cuts happening in the reference video or script.
- **Keep characters alive and non-stiff**: Combine fluid torso lean/weight-shift, head turns/nods, expressive arm gestures, locomotion (`motion`), and multi-keyframe `hand_targets` (`keys` / `arc`) rather than static `idle` or single-angle `speak` holds. Upgrade `scripts/render_blender.py` animation routines whenever needed so arms, torso, head, and legs move naturally and expressively instead of rigidly.

December 5 recovery: repaired episode 003 was visually approved after inspecting
all 20 final-video scenes and action samples, then the scheduled publisher ran at
00:30. YouTube `7DO-JWi_PAc` was verified public at 00:30:21; Facebook reel
`1103099646110126` was verified ready/complete at 00:31:10, with starter comments.
Do not overwrite or rerender the published 003 artifacts. Read
`output/active_repair_state.json` and current pipeline status for remaining repairs;
historical hold counts below are not live status.

December 5, 01:00 recovery update: episode 004 final video has passed every-scene
visual review after the wedge and office-foundation repairs. Its hash-bound
`story_review.json` is approved, its publishing hold is removed, and release
checks are clear for the scheduled 06:00 publisher.

December 5, 01:30 recovery update: all four known rejected episodes 003–006 are
now repaired and visually approved. The bakery pair 005/006 passed every-scene
review, including immediate extra repairs to the obscured old signature and
recipe-card handoff. Their final hashes match approval records, holds are
removed, and release checks are clear. They wait for the following 00:30/06:00
pair after 004; no premature uploads were performed. Ten later authored episodes
007–016 remain unrendered and held for their scheduled render and story review.

Repair tools: world-space actor hand targets now provide visible prop contact.
`scripts/render_repaired_episode.py` reuses unchanged narration and rerenders an
unpublished episode; `scripts/patch_rendered_scene.py` can rerender one changed
scene while verifying all others are unchanged, preserving frame count and exact
audio, then running QA and rebuilding review frames. Neither tool approves or
publishes. Both refuse published or partially uploaded episodes. Set
`lazyScenes: true` on new story plans to load only the active scene; static stage
nodes no longer invalidate render caches every frame. Quality settings are
unchanged, and an original/optimized smoke frame matched pixel-for-pixel.

OWNER CORRECTION after the December 4 nightly review: rejection MUST trigger
repairs, rerendering and another visual review in the same run. Do not stop after
writing needs_changes findings. The original 22:30 run recorded defects in 003–006
without repairing them; that was incomplete work, even though its task status
said succeeded. Tonight's 003/004 pair is being physically repaired first, then
005/006. Approval must come from the repaired final-video hashes and every-scene
review, never from the scheduler's success status. This requirement is also saved
in the nightly task prompt and AGENTS.md. Do not publish unfinished repairs.

Owner-confirmed daily schedule — all times Asia/Manila:

| Time | Automatic action | Release requirement |
|---|---|---|
| 20:00 (8 PM) | Local Blender pipeline renders up to four queued episodes, including valid held episodes. | Holds must never prevent rendering, audio, technical QA or packaging. |
| 22:30 (10:30 PM) | T3 AI reviews the finished videos against their narration, actions, captions and continuity; repairs and rerenders unpublished defects when needed. | Inspect every final-video scene and action; approve only matching artifact hashes, then clear only that episode's hold. |
| 00:30 (12:30 AM) | YouTube and Facebook APIs publish the next approved Part 1. | Finished render, technical QA, final-video approval, numerical order and declared slot must all pass. |
| 06:00 (6 AM) | APIs publish the matching approved Part 2. | Same release checks; never overtake Part 1. |

Keep the Mac awake and logged in, with T3 running/available for the review job.
If rendering or review is incomplete, keep the episode blocked and report why;
never promise that night's release merely because these jobs are scheduled.
Routine rendering and publishing use local code and APIs without browser control.
Each episode retains its own script, cast, Part links and platform captions.
Do not remove the review gate or reinstate generic animation cycles to save tokens.

Nightly review task: `scheduled-task:command:mcp:91dac080-36e3-49be-b16e-67afa547ee91:schedule-task:blockclip-nightly-final-video-review-20261204`.
Weekly authoring remains Sunday 07:00; count valid queued and produced unpublished
episodes as authored inventory so pending review does not trigger duplicate stories.

Setup fixed 2026-12-04: story holds now block publishing only, allowing the daily
20:00 render job to produce valid held episodes. A new T3 review job runs daily at
22:30 Asia/Manila, first on December 4, using `pipeline.py review-queue` and
`scripts/prepare_story_review.py` to inspect final-video action frames. It approves
only visually verified, hash-matched episodes and clears only their individual
holds; it never publishes. Local API posting remains 00:30 and 06:00. Automatic
posting waits for the oldest episode and respects its declared slot, so failures
cannot cause Part 2 to overtake Part 1 or move a midnight Part 1 into the 06:00 slot.
The 14 current holds remain; no finished episode was approved by this setup fix.

Storyboards rewritten 2026-12-04 at the owner's request: all 14 queued episodes
003–016 now use explicit physical story objects and choreography; scripts and
episode.json files are unchanged. `output/storyboard_rewrite_report.json` records
source hashes and backup. All holds remain pending final-video visual review.
`output/storyboard_checks/` contains reduced-resolution before/after storyboard
stills only, never release approval. New version-2 cuts align to verified karaoke
word starts. `pipeline.py publish` also requires a hash-bound approved review of
every final-video scene, independently of the hold list. See WORKFLOW.md for fields.

Quality incident 2026-12-04: `002-shadows-have-jobs` was rejected because generic actor/prop loops did not stage its narration. User authorized rebuilding and replacing its exact YouTube/Facebook posts. Replacement artifacts and audit receipts live in `output/replacements/002-shadows-story-fix/`. The next 14 queued storyboards were also affected; they have since been rewritten and remain blocked from publishing by `output/story_quality_holds.json` pending final-video visual review. A technical QA pass is not a story-quality approval.

Replacement completed 2026-12-04: rebuilt 19 narration-timed shots, inspected every shot and action-pair samples, technical QA passed. New public YouTube video `ufFWtJpHXvE` and Facebook reel `1664266695380565` are verified live with starter comments. Rejected YouTube video `aGAB32UrDDM` is private (recoverable); rejected Facebook reel `1030391906779314` was deleted after both replacements were confirmed. Local original artifacts remain in output/batch/002-shadows-have-jobs. The retired template generator must not be used; Sunday's authoring task now explicitly requires causal story choreography and repair of held stock.

Publish through official APIs using `scripts/pipeline.py` and `scripts/api_publish.py`: YouTube **Ashio245** and Facebook Page **BlockClip**, API Page ID `1533206906542764`. TikTok and Instagram are disabled. Credentials remain private. Routine browser control, Arc uploads, the old daily templates and daily AI comment replies are retired. The browser tasks listed below are historical references and must stay disabled.

Weekly AI authoring runs Sunday 07:00 Asia/Manila and creates 14 episode specs. Local `com.blockclip.render` renders up to four queued episodes daily at 20:00. Local `com.blockclip.publish` runs `pipeline.py publish-next` at 00:30 and 06:00. The Mac must be awake and logged in. Verify READY output before promising a release; scripts alone are not finished videos.

Author seven connected two-part arcs per week: Part 1 at 00:30 ends on a cliffhanger; Part 2 at 06:00 continues the exact incident with consistent cast/clothes/sets and resolves it. 42–65 seconds is a preference, not a limit. Use 65–100 seconds when warranted and never exceed 120 seconds. Each folder owns its script, scenes and YouTube/Facebook captions in episode.json; include episode_id, arc_id, part, total_parts, previous/next episode links and slot. Keep pairs consecutive. Finales must not advertise a nonexistent Part 3.

Artifacts and copied source specs live in `output/batch/<slug>/`. Publish each video with its own package and record verified API results. Automated QA does not prove continuity or physical staging. Browser replies and pinning are not automated. Preserve local artifacts of the rejected `002-shadows-have-jobs` release; its public posts are superseded only after the rebuilt replacement is verified live. Queued arcs remain held until their choreography is corrected. Preserve replaced specs in dated queue_backups folders.

## Legacy notes (historical; use the current workflow above)

API comments update: `scripts/api_comments.py collect/apply/doctor` implements daily reply processing. The responder task is API-only; never restore its legacy browser prompt. Starter comments use each video's own package, and replies use output/comment_inbox.json plus comment_api_ledger.json. AI may draft replies to actual new comments; a daily empty check still has small session overhead. Unknown authors and own comments are skipped. Pending sends require reconciliation before retries. Facebook comment access is now verified with pages_manage_engagement and pages_read_user_content; video publishing remains independently configured.

BlockClip is a short-form vertical story-video project built around rapid-cut,
blocky 3D **In This Town** episodes.

## Browser-search preference

Use browser search for research and lookups in all future project work, as
requested by the owner. Use local tools when needed to read or edit project
files, process assets, and render videos.

## Publishing destinations

Every finished episode is intended for the connected BlockClip accounts on:

- YouTube
- Facebook
- TikTok
- Instagram

The current account handles are `@blockclip_2026` on TikTok and Instagram, plus
the Facebook Page named **BlockClip**. YouTube is part of the publishing plan and
should be enabled when its channel/session is connected.

## Cadence

Generate **2 episodes every day** (`00:30` and `06:00` Asia/Manila), each targeting the **`42–65 seconds` organic-reach sweet spot** (never over 2 minutes; tighter 42–65s stories maximize completion rate and rewatch loops across Shorts, Reels, and TikTok, while unhinged multi-chapter arcs split cleanly into a `"Part 1"` cliffhanger at `00:30` and `"Part 2"` payoff at `06:00`). Always open with an immediate “In this town...” hook, escalating absurdity, and either a cliffhanger or twist/seamless loop ending. The local workflow helper is `scripts/daily_workflow.py`.

```sh
.venv/bin/python scripts/daily_workflow.py
```

The active T3 scheduled agents run **twice daily**, plus one daily comment responder, using the connected search browser without routine user interaction:
- **Slot 1 (`00:30` Asia/Manila)** — Task ID: `scheduled-task:c38488d4-a420-4ac8-b92d-d6f02484a448`. Archives assets and saves verified results to `output/daily/YYYY-MM-DD/publish_results.json`. Can launch an unhinged **Part 1** cliffhanger or a standalone episode.
- **Slot 2 (`06:00` Asia/Manila)** — Task ID: `scheduled-task:255a6d7c-6e21-4083-8020-13c622f7b67a`. Archives assets and saves verified results to `output/daily/YYYY-MM-DD-0600/publish_results.json` (never colliding with Slot 1's folder). Checks `output/daily/YYYY-MM-DD/` first: if Slot 1 ended on a Part 1 cliffhanger, generates **Part 2** continuing that arc with `--part 2` in `build_publish_package.py`; otherwise creates a brand-new episode.
- **Auto-reply responder (once every 24 hours)** — Task ID: `scheduled-task:df34eb4c-1414-4ed2-8b4a-287a46726bed`. Autonomously replies to all unanswered non-spam viewer comments across all four accounts and logs them in `output/comment_replies.json`.

The old `com.blockclip.daily` LaunchAgent is disabled to prevent duplicate runs. Each publish agent must verify each platform's actual publication result and save its slot `publish_results.json`; never report opening upload pages as success. Login challenges or unavailable device access must be reported as blocked.

Legacy publisher adapters live in `scripts/publishers.py`; its browser handoff in
`scripts/arc_handoff.scpt` only opens pages and does not satisfy unattended
posting. The scheduled agent must use available computer-use tools to finish
submission in Arc. No Playwright/Chrome profile or API tokens are part of the
active workflow.

## Character variety

All owner-named cast members (`Ram`, `Rhyu`, `Mjay`, `Kurt`, `Emer`, `RK`) are **male**—always use `he/him/his` pronouns and male designs/styling for every one of them in scripts and scene plans. If a story includes female or other additional characters, assign them fresh randomized names (never assign an owner-named cast member's name to a female character).

Characters should receive different visual designs from video to video so the
series does not look repetitive. Vary colors, clothing, accessories, hairstyles,
body proportions, roles, and silhouettes between episodes, while keeping each
character visually consistent across the scenes of its own episode. Always use
procedural articulated blocky characters (omit `"model"` on actor specs and
specify `color`, `pants`, `skin`, `hair`, `hairStyle`, `capColor`, `glasses`,
`headphones`, `robloxHead`, etc., like `scripts/build_elm_signal_story.py`);
never use `assets/models/characters/character-*.glb`, which carry pre-baked
Kenney textures (like white face paint or zombie skin) that clash with face
decals and ignore outfit/hair settings.

## Story and shot-density direction

Use one clear, specific town rule per episode, followed by three visual
consequences and one twist. Keep the town and locations prominent through wide
establishing shots. Use no more than two visible characters in a shot; select a
small randomized subset of the named cast for each episode instead of placing
the full cast on screen at once. Scene props must visibly match the narration:
if the story names a door, market, school, vehicle, or unusual reveal, show that
specific object or location instead of substituting generic background scenery.

The generic street/prop versions were rejected by the owner. Labels alone do
not establish a location. Build physical sets and animate causes and results:
approach, interact, reveal, react, consequence. Cut on measured narration timings.
No unrelated flying cars, confetti, cycling actions, or arbitrary space scenes.
Use a small random subset from Ram, Rhyu, Mjay, Kurt, Emer, RK; the rest of the
supporting cast may be randomized. The current staging sample is built with
`scripts/build_story_sample.py` and its `bakery_story_set` renderer support.
The old v1/v2/v3 daily templates are not accepted visual-quality references.

## Current production defaults

- Renderer: **Blender 5.3 EEVEE only** (`scripts/render_blender.py` + `scripts/render_blender_assets.py`, invoked automatically by `scripts/render_video.js` and `scripts/snapshot.js`). Three.js has been removed; allow ~15–25 minutes for EEVEE to render a full 45–65s video. Interactive BlenderMCP addon (`blender_mcp`) is installed in Blender 5.3 and configured in `.agents/plugins/blender-mcp/`.
- 1080x1920 portrait, 30 fps, H.264/AAC
- Edge TTS `en-US-GuyNeural`, `+15%` rate, no paid API keys
- Background music and subtle SFX from the local asset library
- Final deliverable: `output/final_video.mp4`

## Organic reach playbook (zero paid ads)

1. **First 2.5s scroll-stopper**: Every episode must start with immediate character/camera motion on frame 1, an opening `pop`/`whoosh` SFX, and a bold `--hook` banner in `scripts/generate_audio.py` (`0.0s–2.6s` top safe zone) so muted scrollers stop immediately.
2. **Completion & loop rate (`42–65s`)**: Avoid padded scripts. Cut every 1.5–3.2s on spoken beats and close with a twist or `"Because in this town..."` loop so viewers rewatch the opening.
3. **Platform-safe kinetic captions**: `generate_audio.py` renders 2–3 word chunks at `MarginV=480, MarginR=140` clear of YouTube/TikTok/IG/FB bottom overlays and right-side action buttons.
4. **Fully autonomous metadata, covers, pinned comments & replies**: After rendering `output/final_video.mp4`, always run `.venv/bin/python scripts/build_publish_package.py` to generate `publish_package.json`, `post_copy.txt`, `cover.png`, and `cover_text.png`. The daily autonomous search-browser agent handles every growth action end-to-end with zero manual steps from the owner:
   - Uses each platform's tailored title/caption and clean 4–8 hashtag set from `publish_package.json` (never hashtag-stuff `#shorts` in the YouTube title; put `#shorts` in the description).
   - Uploads/selects `cover_text.png` as the Reel/Short cover image during upload wherever the platform UI supports custom covers.
   - Immediately posts (and pins where supported) the generated `pinned_comment` on each published post URL, and continuously checks all four platforms' comment tabs/recent posts to auto-reply to **all** unanswered non-spam viewer comments (logged in `output/comment_replies.json` to avoid duplicate replies).
