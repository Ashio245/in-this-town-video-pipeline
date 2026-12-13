#!/usr/bin/env node
'use strict';

const os = require('os');
const fs = require('fs');
const path = require('path');
const { spawnSync } = require('child_process');

const ROOT = path.resolve(__dirname, '..');
const BLENDER_CANDIDATES = [
  process.env.BLENDER_PATH,
  '/opt/homebrew/bin/blender',
  '/Applications/Blender.app/Contents/MacOS/Blender',
  'blender'
].filter(Boolean);
const FFMPEG_CANDIDATES = [
  process.env.FFMPEG_PATH,
  '/opt/homebrew/opt/ffmpeg-full/bin/ffmpeg',
  '/usr/local/opt/ffmpeg-full/bin/ffmpeg'
].filter(Boolean);
const FFMPEG = FFMPEG_CANDIDATES.find(p => fs.existsSync(p)) || 'ffmpeg';
const FFPROBE = process.env.FFPROBE_PATH || (path.isAbsolute(FFMPEG)
  ? path.join(path.dirname(FFMPEG), 'ffprobe')
  : 'ffprobe');

function parseArgs(argv) {
  const out = { fps: 30, inspect: false, noCaptions: false, noMusic: false, noSfx: false };
  for (let i = 0; i < argv.length; i++) {
    const arg = argv[i];
    if (arg === '--inspect') out.inspect = true;
    else if (arg === '--no-captions') out.noCaptions = true;
    else if (arg === '--no-music') out.noMusic = true;
    else if (arg === '--no-sfx') out.noSfx = true;
    else if (arg.startsWith('--')) out[arg.slice(2)] = argv[++i];
  }
  return out;
}

function requireFile(file, label) {
  const absolute = path.resolve(ROOT, file);
  if (!fs.existsSync(absolute)) throw new Error(`${label} not found: ${absolute}`);
  return absolute;
}

function ffmpegFilterPath(file) {
  return file.replace(/\\/g, '/').replace(/:/g, '\\:').replace(/'/g, "'\\''");
}

function probeDuration(file) {
  const result = spawnSync(
    FFPROBE,
    ['-v', 'error', '-show_entries', 'format=duration', '-of', 'default=nw=1:nk=1', file],
    { encoding: 'utf8' }
  );
  if (result.status !== 0) throw new Error(`ffprobe failed: ${result.stderr}`);
  return Number(result.stdout.trim());
}

function resolveSfxPath(name) {
  if (!name || name === 'none') return null;
  const candidate = name.endsWith('.wav')
    ? path.resolve(ROOT, name.includes('/') ? name : path.join('assets/sfx', name))
    : path.join(ROOT, 'assets/sfx', `${name}.wav`);
  return fs.existsSync(candidate) ? candidate : null;
}

function collectSfxCues(plan, duration) {
  const cues = [];
  const pushCue = (type, timeSec, volume = 0.25) => {
    const file = resolveSfxPath(type);
    if (!file) return;
    const clamped = Math.max(0, Number(timeSec) || 0);
    if (clamped >= duration - 0.04) return;
    cues.push({ file, time: clamped, volume: Math.max(0.05, Math.min(0.8, Number(volume) || 0.25)) });
  };

  if (Array.isArray(plan.sfx)) {
    for (const ev of plan.sfx) {
      if (ev && ev.type) pushCue(ev.type, ev.time ?? 0, ev.volume ?? 0.26);
    }
  }

  (plan.scenes || []).forEach((scene, index) => {
    const start = Number(scene.start) || 0;
    if (scene.sfx === 'none') return;

    if (typeof scene.sfx === 'string') {
      pushCue(scene.sfx, scene.sfxTime ?? start, scene.sfxVolume ?? 0.26);
    } else if (Array.isArray(scene.sfx)) {
      scene.sfx.forEach(item => {
        if (typeof item === 'string') pushCue(item, start, 0.25);
        else if (item && item.type) pushCue(item.type, item.time ?? start, item.volume ?? 0.26);
      });
    } else if (Array.isArray(scene.sfxEvents)) {
      scene.sfxEvents.forEach(ev => {
        if (ev && ev.type) pushCue(ev.type, start + (Number(ev.offset ?? ev.time) || 0), ev.volume ?? 0.26);
      });
    } else {
      // Subtle automatic comedic cut/twist cues under narration
      if (index === 0) {
        pushCue('pop', 0.04, 0.20);
      } else if ((scene.shake || 0) >= 0.6 || scene.camera === 'dramatic_zoom' || scene.camera === 'dramaticZoom') {
        pushCue('boom', start, 0.24);
      } else {
        pushCue('whoosh', Math.max(0, start - 0.04), 0.20);
      }
    }
  });

  return cues.slice(0, 64);
}

function findBlenderBinary() {
  for (const cand of BLENDER_CANDIDATES) {
    if (path.isAbsolute(cand)) {
      if (fs.existsSync(cand)) return cand;
    } else {
      const res = spawnSync('which', [cand], { encoding: 'utf8' });
      if (res.status === 0 && res.stdout.trim()) return res.stdout.trim();
    }
  }
  return null;
}

function renderWithBlender(scenePath, duration, fps, tmpDir, samples = 12) {
  const blenderBin = findBlenderBinary();
  if (!blenderBin) throw new Error('Blender binary not found. Install Blender (e.g. brew install --cask blender).');
  const pythonBin = fs.existsSync(path.join(ROOT, '.venv/bin/python'))
    ? path.join(ROOT, '.venv/bin/python')
    : 'python3';
  const texDir = path.join(tmpDir, 'tex');
  const rawVideo = path.join(tmpDir, 'blender_raw.mp4');

  const assetRes = spawnSync(
    pythonBin,
    [path.join(ROOT, 'scripts/render_blender_assets.py'), '--scene', scenePath, '--out-dir', texDir],
    { cwd: ROOT, stdio: 'inherit' }
  );
  if (assetRes.status !== 0) {
    throw new Error(`render_blender_assets.py failed with exit code ${assetRes.status}`);
  }

  const blArgs = [
    '-b',
    '-P', path.join(ROOT, 'scripts/render_blender.py'),
    '--',
    '--scene', scenePath,
    '--tex-dir', texDir,
    '--output', rawVideo,
    '--duration', String(duration),
    '--fps', String(fps),
    '--samples', String(samples)
  ];
  const blEnv = fs.existsSync('/tmp') ? { ...process.env, TMPDIR: '/tmp' } : process.env;
  const blRes = spawnSync(blenderBin, blArgs, { cwd: ROOT, env: blEnv, stdio: 'inherit' });
  if (blRes.status !== 0 || !fs.existsSync(rawVideo)) {
    throw new Error(`Blender render failed with exit code ${blRes.status}`);
  }
  return rawVideo;
}

async function main() {
  const args = parseArgs(process.argv.slice(2));
  if (!args.scene || !args.audio || !args.output) {
    throw new Error(
      'Usage: render_video.js --scene scene_plan.json --audio output/voiceover.mp3 [--captions output/captions.ass] --output output/final_video.mp4 [--duration 2] [--samples 6] [--inspect] [--no-captions]'
    );
  }

  const engine = (args.engine || process.env.BLOCKCLIP_ENGINE || 'blender').toLowerCase();
  if (engine !== 'blender') {
    throw new Error(`Unsupported render engine "${engine}". Only Blender is supported.`);
  }

  const scenePath = requireFile(args.scene, 'Scene plan');
  const audioPath = requireFile(args.audio, 'Audio');
  const outputPath = path.resolve(ROOT, args.output);
  const plan = JSON.parse(fs.readFileSync(scenePath, 'utf8'));
  const fps = Number(args.fps || 30);
  const duration = Number(args.duration || probeDuration(audioPath) || plan.duration);
  if (!Number.isFinite(duration) || duration <= 0) throw new Error('Duration must be positive.');

  const captionsPath = (!args.noCaptions && args.captions) ? requireFile(args.captions, 'Captions') : null;
  fs.mkdirSync(path.dirname(outputPath), { recursive: true });

  if (captionsPath) {
    const filters = spawnSync(FFMPEG, ['-hide_banner', '-filters'], { encoding: 'utf8' });
    if (filters.status !== 0 || !/\bsubtitles\b/.test(filters.stdout)) {
      throw new Error(
        'This FFmpeg lacks the libass subtitles filter. On macOS run: brew install ffmpeg-full\n' +
        'The renderer automatically uses /opt/homebrew/opt/ffmpeg-full/bin/ffmpeg when present.'
      );
    }
  }

  const bgLoopPath = args.music
    ? requireFile(args.music, 'Background music')
    : path.join(ROOT, 'assets/music/bg_loop.wav');
  const musicVol = Number(args['music-volume'] ?? 1.0);
  const useBgLoop = !args.noMusic && fs.existsSync(bgLoopPath);
  const sfxCues = args.noSfx ? [] : collectSfxCues(plan, duration);

  const tmpDir = fs.mkdtempSync(path.join(os.tmpdir(), 'blockclip-blender-'));
  try {
    const samples = Number(args.samples || 6);
    console.log(`Rendering with Blender EEVEE (${samples} samples)...`);
    const blenderRawVideo = renderWithBlender(scenePath, duration, fps, tmpDir, samples);

    const ffmpegArgs = [
      '-y', '-loglevel', 'warning',
      '-i', blenderRawVideo,
      '-i', audioPath
    ];

    let nextInputIdx = 2;
    let bgInputIdx = -1;
    if (useBgLoop) {
      ffmpegArgs.push('-stream_loop', '-1', '-i', bgLoopPath);
      bgInputIdx = nextInputIdx++;
    }
    const sfxInputStart = nextInputIdx;
    for (const cue of sfxCues) {
      ffmpegArgs.push('-i', cue.file);
      nextInputIdx++;
    }

    const videoFilters = captionsPath ? `subtitles='${ffmpegFilterPath(captionsPath)}'` : 'null';
    const filterParts = [
      `[0:v]${videoFilters}[v]`,
      `[1:a]aresample=48000,aformat=channel_layouts=stereo,apad,atrim=0:${duration.toFixed(3)}[voice]`
    ];
    const mixLabels = ['[voice]'];

    if (bgInputIdx >= 0) {
      // bg_loop.wav ("Numbers" by TEMPOREX instrumental) is pre-calibrated at -14.5dB under narration
      filterParts.push(
        `[${bgInputIdx}:a]aresample=48000,aformat=channel_layouts=stereo,atrim=0:${duration.toFixed(3)},volume=${musicVol.toFixed(3)}[bg]`
      );
      mixLabels.push('[bg]');
    }

    sfxCues.forEach((cue, i) => {
      const idx = sfxInputStart + i;
      const delayMs = Math.round(cue.time * 1000);
      const label = `sfx${i}`;
      filterParts.push(
        `[${idx}:a]aresample=48000,aformat=channel_layouts=stereo,volume=${cue.volume.toFixed(3)},adelay=${delayMs}|${delayMs}[${label}]`
      );
      mixLabels.push(`[${label}]`);
    });

    if (mixLabels.length === 1) {
      filterParts.push(`[voice]alimiter=limit=0.96[a]`);
    } else {
      filterParts.push(
        `${mixLabels.join('')}amix=inputs=${mixLabels.length}:duration=first:dropout_transition=0:normalize=0,alimiter=limit=0.96[a]`
      );
    }

    ffmpegArgs.push(
      '-filter_complex', filterParts.join(';'),
      '-map', '[v]', '-map', '[a]', '-t', duration.toFixed(3),
      '-c:v', 'libx264', '-preset', 'medium', '-crf', '18', '-pix_fmt', 'yuv420p', '-r', String(fps),
      '-c:a', 'aac', '-b:a', '192k', '-movflags', '+faststart', outputPath
    );

    const ffRes = spawnSync(FFMPEG, ffmpegArgs, { stdio: 'inherit' });
    if (ffRes.status !== 0) throw new Error(`FFmpeg mux/burn-in exited with ${ffRes.status}`);
  } finally {
    if (tmpDir && fs.existsSync(tmpDir)) {
      fs.rmSync(tmpDir, { recursive: true, force: true });
    }
  }

  if (args.inspect) {
    const inspectDir = path.join(path.dirname(outputPath), 'inspection');
    fs.mkdirSync(inspectDir, { recursive: true });
    const times = [
      Math.max(0.05, duration * 0.15),
      Math.max(0.10, duration * 0.50),
      Math.min(Math.max(0.15, duration - 0.08), duration * 0.85)
    ];
    for (let i = 0; i < times.length; i++) {
      const target = path.join(inspectDir, `frame-${i + 1}.png`);
      const result = spawnSync(FFMPEG, [
        '-y', '-loglevel', 'error',
        '-ss', times[i].toFixed(3),
        '-i', outputPath,
        '-frames:v', '1',
        target
      ]);
      if (result.status !== 0) {
        throw new Error(`Inspection frame extraction failed at ${times[i].toFixed(2)}s.`);
      }
    }
    console.log(`Inspection frames saved to: ${inspectDir}`);
  }

  console.log(`Wrote ${outputPath} (${duration.toFixed(2)}s, 1080x1920, ${fps}fps).`);
}

main().catch(error => {
  console.error(error.stack || error.message);
  process.exitCode = 1;
});
