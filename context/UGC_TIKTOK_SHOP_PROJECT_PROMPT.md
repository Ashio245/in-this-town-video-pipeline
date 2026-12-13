# Master prompt: set up a TikTok Shop UGC video project

Copy this prompt into a new project repository or coding-agent session. It is a
setup and production contract for a separate project; it must not inherit the
blocky 3D, Roblox-like, or `In This Town` assumptions from the current repository.

## Project brief

You are setting up a local, reusable production pipeline for authentic-looking,
vertical UGC ads that showcase one product for TikTok Shop. Videos should feel
like native creator content recorded on a phone, not like Roblox, a game trailer,
a 3D animation, a polished television commercial, or a slideshow.

The default deliverable is a 30–60 second, 1080x1920, 30 fps, H.264/AAC MP4.
The project must support fast iteration: one product, several creative angles,
multiple hooks, and repeatable renders from a structured brief.

## First task: create the context folder

From the repository root, create this structure:

```text
context/
  PROJECT_CONTEXT.md       # stable project rules and toolchain
  PRODUCT_BRIEF.md         # product facts, audience, offer, approved claims
  CREATIVE_SYSTEM.md       # UGC formats, hook library, shot grammar
  COMPLIANCE_CHECKLIST.md  # TikTok Shop and advertising safety checks
  RESEARCH_NOTES.md        # dated sources and observations
  assets/
    product/               # product photos, pack shots, logos, packaging
    creator/               # creator footage, profile, wardrobe references
    broll/                 # hands, room, lifestyle, before/after evidence
    audio/                 # licensed music and sound effects
  examples/                # approved scripts, briefs, and shot lists
  outputs/                 # generated previews and final exports
```

Keep product facts and approvals in `PRODUCT_BRIEF.md`; never invent a feature,
price, discount, review, result, certification, scarcity claim, or medical claim.
If a fact is missing, mark it `[NEEDS CONFIRMATION]` and stop that claim from
appearing in the script.

## Toolchain setup

Inspect the machine first and use local tools where available. Do not add paid
APIs, secret keys, or vendor lock-in.

Required:

- Python virtual environment at `.venv/` with `Pillow`, `requests`, and any
  small local media helpers needed by the scripts.
- Node project with local dependencies for media orchestration and validation.
- `ffmpeg` and `ffprobe` for encoding, muxing, loudness checks, frame extraction,
  and final validation. Prefer the existing Homebrew full build on macOS when
  available.
- A local browser automation option only if it is needed for inspecting a
  TikTok Shop preview or a local HTML review page. Do not automate publishing or
  login flows without explicit approval.
- A deterministic local render path that works with user-provided video, image,
  audio, and text assets. Generated visuals are optional; real creator footage
  and a physical product demonstration are the default.

Create setup and validation commands such as:

```sh
python3 -m venv .venv
.venv/bin/python -m pip install pillow requests
npm install
ffmpeg -version
ffprobe -version
```

Add a `package.json`, `.gitignore`, and a concise `README.md`. Never commit
`.venv/`, raw customer data, private creator information, login state, API keys,
or unlicensed media.

## Required project files and scripts

Build the smallest reliable local pipeline with these interfaces:

```text
scripts/
  setup_project.py       # create folders and report missing dependencies
  validate_brief.py      # reject missing or unapproved product facts
  build_script.py        # turn PRODUCT_BRIEF + angle into script.json/script.txt
  build_shotlist.py      # turn script into timed shot_list.json
  render_video.py/js     # assemble footage, overlays, captions, music, CTA
  validate_video.py      # ffprobe + visual/audio/content checks
```

Use structured JSON for machine-readable data. At minimum support:

```json
{
  "product": "Product name",
  "audience": "Specific buyer",
  "angle": "Problem/solution, demo, review, unboxing, comparison, or routine",
  "duration_seconds": 45,
  "hook": "Exact first spoken/on-screen line",
  "approved_claims": [],
  "offer": {"price": null, "discount": null, "expires": null},
  "shots": []
}
```

The renderer must preserve a safe area for TikTok UI and captions, allow caption
style changes, keep the product legible on a phone, and produce an inspection
contact sheet or at least representative frames from the opening, demonstration,
proof, and CTA.

## Creative rules for every video

Use one product and one primary promise per video. Write for spoken delivery,
not a brochure. The default story spine is:

1. **0–3 seconds — hook:** open with a problem, surprising observation,
   question, result, or visual interruption. Show the creator and/or product
   immediately. Do not begin with a logo animation or greeting.
2. **3–10 seconds — relatable problem:** make the viewer recognize the use case
   and why the old way is annoying, slow, expensive, messy, or ineffective.
3. **10–35 seconds — proof-led demo:** show the physical product in real hands,
   from useful angles, in a believable room or routine. Demonstrate the exact
   feature while saying the matching benefit. Include close-up detail plus a
   wider context shot.
4. **35–50 seconds — objection handling:** address one likely doubt such as
   setup, size, comfort, mess, durability, compatibility, or value. Use only
   evidence available in the brief.
5. **Final 5–10 seconds — CTA:** say exactly what to do in TikTok Shop, point or
   gesture toward the product link when natural, and mention a verified offer
   only when the current listing confirms it.

Required UGC feel:

- real-world setting: bedroom, kitchen, desk, bathroom, car, gym, or another
  product-relevant space;
- face-visible creator or clearly visible person using the physical product;
- natural delivery with small pauses, reactions, imperfections, and conversational
  language;
- handheld or lightly stabilized phone framing, varied shot sizes, and frequent
  visual changes without chaotic effects;
- burned-in captions that are concise, high contrast, and synchronized;
- product shown early, during the key proof, and again at the CTA;
- music and effects subordinate to speech; spoken words must remain intelligible.

Do not make it look like Roblox or a game: no voxel/block characters, low-poly
towns, Three.js scenes, game HUDs, cartoon physics, procedural buildings, avatar
faces, toy-like lighting, or synthetic camera moves. Do not use an AI avatar as a
substitute for the required product-and-person demonstration unless the platform
rules and the product brief explicitly permit it and a real physical demonstration
is still present.

## Creative angles to generate

For each product, generate 3–5 distinct versions using the same verified facts:

- problem/solution: “I stopped doing [painful old way] because…”
- honest first impression or review: “I did not expect this part…”
- unboxing-to-use: open, inspect, set up, and use it in one continuous journey;
- side-by-side test or comparison, only where the comparison is fair and
  substantiated;
- routine/tutorial: show the product integrated into a real daily action;
- objection killer: answer the question that would prevent purchase.

For each angle, write at least 3 alternate hooks. Keep the body and proof
compatible with the hook so the opening is not bait-and-switch.

## Shot-list contract

Create `shot_list.json` with contiguous timestamps. Each shot should include:

```json
{
  "start": 0.0,
  "duration": 2.2,
  "type": "talking_head|product_closeup|hands_demo|lifestyle|proof|cta",
  "source": "assets/creator/clip-01.mp4",
  "voiceover": "Exact spoken line or null",
  "on_screen_text": "Short readable overlay",
  "product_visible": true,
  "face_visible": true,
  "caption_safe": true,
  "notes": "What action proves the claim"
}
```

The final shot must end at the exact video duration. Reject plans with long
static frames, a product that is never physically shown, a face that is absent
from the complete video, captions covering the product or face, or a CTA with no
clear action.

## Compliance and trust gates

Before rendering, validate:

- the promoted product and price match the TikTok Shop listing supplied by the
  owner;
- all claims are supported by `approved_claims`;
- testimonials are genuine and not presented as universal results;
- before/after visuals are honest, comparable, and not digitally exaggerated;
- health, beauty, finance, safety, and performance claims receive extra review;
- paid, gifted, affiliate, or sponsored relationships are disclosed where
  required;
- discounts, dates, availability, scarcity, “only one left,” and exclusivity
  language are current and evidenced;
- no competitor logo, copyrighted music, private personal data, or unlicensed
  footage is used;
- the product is physically demonstrated rather than represented only by a
  still image, listing screenshot, animated mockup, or looping slideshow;
- captions and voiceover do not promise an outcome the product cannot prove.

If a gate fails, do not silently rewrite the claim. Report the exact issue and
render a safe draft only when the remaining content is still truthful.

## Quality-control checklist

After rendering, use `ffprobe` and inspect extracted frames at approximately 1s,
the first product demo, the proof moment, and the CTA. Confirm:

- 1080x1920, portrait, 30 fps, H.264, AAC, 192 kbps target, `yuv420p`;
- duration is 30–60 seconds unless the brief explicitly says otherwise;
- no black frames, frozen frames, corrupted media, abrupt audio gaps, or clipping;
- the first frame has a readable hook and visible human/product context;
- lighting is bright enough to see the product, with clean uncluttered framing;
- the product is shown from useful angles and used on camera;
- faces, hands, product, and captions are not hidden by TikTok safe zones;
- captions match the spoken words and remain readable on a phone;
- voice is dominant over music and effects;
- the CTA is visible, spoken, and factually current.

If any check fails, revise the brief, script, shot list, or edit and rerender.
Do not call the project complete until the final MP4 passes both metadata and
visual inspection.

## Research baseline

Use these official TikTok sources as the initial creative baseline, then record
the date and any new findings in `context/RESEARCH_NOTES.md`:

- TikTok Shop: Creating Good Quality TikTok Shop Videos
  https://seller-us.tiktok.com/university/essay?knowledge_id=1314959099512618
- TikTok Shop: Creating Shoppable Video
  https://seller-us.tiktok.com/university/course?content_id=7319548693186306&default_language=en
- TikTok for Business: How to Advertise a Product
  https://ads.tiktok.com/business/en/guides/product-advertising
- TikTok for Business: Video Advertising Guide for Small Businesses
  https://ads.tiktok.com/business/en/guides/video-advertising-guide?redirected=1
- TikTok Shop: Tips on Creating Quality Shoppable Videos
  https://seller-us.tiktok.com/university/course?content_id=4123214779467563&learning_id=5015540801488686

The practical inspiration to carry into the project is: hook immediately, show
the product in use, explain feature-to-benefit clearly, use varied real-world
shots, keep the delivery native and face-forward, and finish with a precise
shopping action. Treat any platform rule or product-policy detail as current
only after checking the live official source.

## Completion report

When setup is complete, report:

1. created files and folder structure;
2. installed/available tools and versions;
3. one example product brief and one 30–60 second shot list;
4. validation commands and their results;
5. any missing dependency, missing asset, or user decision that blocks a real
   final render.

Do not claim a final ad was produced if only the scaffold was created.
