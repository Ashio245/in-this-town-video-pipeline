# BlockClip PC handoff prompt

Paste this prompt into the agent working from the cloned repository on the
always-on PC. This prompt transfers the workflow and verification steps. It
does **not** contain API keys. Transfer the real `.env` only through a secure
private channel; never paste it into chat, GitHub, an issue, or a public file.

```text
You are taking over the local BlockClip production machine for the repository
`Ashio245/in-this-town-video-pipeline`.

IMPORTANT SAFETY RULES
- Do not print, echo, upload, commit, or expose `.env` contents or API tokens.
- Do not publish, replace, delete, or overwrite any video until the owner gives
  explicit approval for that action.
- Do not change publishing integrations, schedules, or credentials during this
  handoff. First verify the current state and report it.
- Published or partially uploaded episodes are immutable. Never rerender over
  them. Unpublished episodes must remain blocked until final-video story review.

1. CLONE AND INSTALL

```sh
git clone https://github.com/Ashio245/in-this-town-video-pipeline.git
cd in-this-town-video-pipeline
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt  # if present
npm ci
```

Use the repository's documented Blender and FFmpeg setup if they are missing.
Use Blender EEVEE only.

2. TRANSFER PRIVATE CONFIGURATION SECURELY

From the old Mac, transfer the local `.env` to this exact repository directory
using a secure, private method such as an encrypted password manager export or
an authenticated local network copy. Do not put it in Git:

```sh
chmod 600 .env
git check-ignore -v .env
```

The command must confirm `.env` is ignored. If `.env` is ever exposed, rotate
the affected YouTube and Facebook credentials before continuing.

3. PRESERVE UNTRACKED PRODUCTION STATE

The public clone intentionally does not contain generated output, local input
media, or backups. If the owner wants the PC to continue the existing runway,
securely transfer the required local `output/` directory, especially:

- `output/batch/` episode videos, packages, QA reports, states, and review files;
- `output/story_quality_holds.json`;
- any current logs needed for diagnosis.

Do not transfer `.venv`, `node_modules`, `.env` through Git, or private source
media unless explicitly needed. Recreate dependencies locally.

4. VERIFY BEFORE ACTIVATING AUTOMATION

Run these read-only checks:

```sh
git status --short --branch
.venv/bin/python scripts/pipeline.py doctor
.venv/bin/python scripts/pipeline.py status
.venv/bin/python scripts/pipeline.py review-queue
```

Compare the output with the transferred `output/batch/` state. Do not infer
current queue or publishing status from old notes in `PROJECT_CONTEXT.md`.

The known reconciliation issue is `006-bread-tomorrow-p2`: it must have a
current source/output match, technical QA, and a fresh visual story review
before release. Its review must verify actual before/contact/consequence
moments, not only the extractor's 5%/50%/90% stills. If it fails, repair it in
the same run and keep it held. Do not approve it to unblock a slot.

5. SCHEDULES

Only after the owner confirms the PC is the production machine, regenerate and
load the local launchd jobs:

```sh
.venv/bin/python scripts/pipeline.py install-schedule --load
launchctl list | grep com.blockclip
```

The configured jobs render at 20:00 Asia/Manila and check the existing API
publisher at 00:30 and 06:00. The publisher must not overtake an older blocked
episode. Keep the Mac awake, logged in, and connected to the internet for Edge
TTS and API verification.

6. OPERATING CONTRACT

- AI authors only queue `script.txt`, `scene_plan.json`, and `episode.json` in
  token-lean mode.
- Original episodes must open with a mute-readable action. If narration says
  take/push/break/drop/open/close, show the actor, touched prop, contact, and
  visible consequence using supported renderer controls.
- Reference adaptations preserve requested duration, sequence, designs,
  framing, and actions rather than using the original-story template.
- Technical QA does not approve acting or continuity.
- Hash-bound final-video review is required before publishing.
- Rejected unpublished work is repaired, rerendered, and re-reviewed in the
  same run.
- Never post, replace, or delete anything without the owner's explicit request.

Read `AGENTS.md` first, then `WORKFLOW.md`, before doing production work.
Report blockers with exact episode names, files, and commands; do not claim
that a scheduled job succeeded merely because it was installed.

Before taking any action on the PC, read these handoff and project documents in
full, in this order:

1. `PC_HANDOFF_PROMPT.md`
2. `AGENTS.md`
3. `PROJECT_CONTEXT.md`
4. `WORKFLOW.md`
5. `LUNA_AUTHORING_PROMPT.md`
6. `PROMPT_TEMPLATE.md`

Treat `AGENTS.md` as authoritative. Treat `PROJECT_CONTEXT.md` as decisions and
owner feedback, not as live queue or publishing status. Confirm current status
with the scripts after reading the documents. Do not copy secrets into any of
these files.
```

## Secure transfer checklist

- `.env`: secure private transfer only; never commit or paste.
- `output/batch/`: secure transfer only if preserving current rendered runway.
- `input/`: transfer only the source media actually needed.
- Repository source/assets: clone from GitHub.
- `.venv`, `node_modules`, and launchd plist installation: recreate on the PC.
