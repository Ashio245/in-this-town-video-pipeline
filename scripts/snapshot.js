#!/usr/bin/env node
'use strict';
// Quick preview: renders specific timestamps of a scene plan to PNG via Blender (no audio/captions).
// Usage: node scripts/snapshot.js --scene scene_plan.json --times 1.5,8,20 [--out output/inspection/snap]

const fs = require('fs');
const os = require('os');
const path = require('path');
const { spawnSync } = require('child_process');

const ROOT = path.resolve(__dirname, '..');

function arg(name, fallback) {
  const i = process.argv.indexOf(`--${name}`);
  return i >= 0 ? process.argv[i + 1] : fallback;
}

function findBlenderBinary() {
  for (const cand of [process.env.BLENDER_PATH, '/opt/homebrew/bin/blender', '/Applications/Blender.app/Contents/MacOS/Blender', 'blender'].filter(Boolean)) {
    if (path.isAbsolute(cand)) {
      if (fs.existsSync(cand)) return cand;
    } else {
      const res = spawnSync('which', [cand], { encoding: 'utf8' });
      if (res.status === 0 && res.stdout.trim()) return res.stdout.trim();
    }
  }
  return null;
}

async function main() {
  const sceneFile = path.resolve(ROOT, arg('scene', 'scene_plan.json'));
  const timesStr = String(arg('times', '1'));
  const outBase = path.resolve(ROOT, arg('out', 'output/inspection/snap'));
  fs.mkdirSync(path.dirname(outBase), { recursive: true });

  const blenderBin = findBlenderBinary();
  const engine = (arg('engine', process.env.BLOCKCLIP_ENGINE || 'blender')).toLowerCase();
  if (engine !== 'blender') {
    throw new Error(`Unsupported render engine "${engine}". Only Blender is supported.`);
  }
  if (!blenderBin) throw new Error('Blender binary not found.');
  const pythonBin = fs.existsSync(path.join(ROOT, '.venv/bin/python')) ? path.join(ROOT, '.venv/bin/python') : 'python3';
  const tmpDir = fs.mkdtempSync(path.join(os.tmpdir(), 'blockclip-snap-'));
  try {
    const texDir = path.join(tmpDir, 'tex');
    const r1 = spawnSync(pythonBin, [path.join(ROOT, 'scripts/render_blender_assets.py'), '--scene', sceneFile, '--out-dir', texDir], { cwd: ROOT, stdio: 'inherit' });
    if (r1.status !== 0) throw new Error('render_blender_assets.py failed');
    const blEnv = fs.existsSync('/tmp') ? { ...process.env, TMPDIR: '/tmp' } : process.env;
    const r2 = spawnSync(
      blenderBin,
      ['-b', '-P', path.join(ROOT, 'scripts/render_blender.py'), '--', '--scene', sceneFile, '--tex-dir', texDir, '--times', timesStr, '--out-prefix', outBase],
      { cwd: ROOT, env: blEnv, stdio: 'inherit' }
    );
    if (r2.status !== 0) throw new Error('render_blender.py failed');
  } finally {
    fs.rmSync(tmpDir, { recursive: true, force: true });
  }
}

main().catch(e => { console.error(e); process.exitCode = 1; });
