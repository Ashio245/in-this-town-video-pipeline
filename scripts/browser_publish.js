#!/usr/bin/env node
/* Persistent web-UI publisher. Log in once per platform in this profile. */
const fs = require('fs');
const path = require('path');
const puppeteer = require('puppeteer');

const ROOT = path.resolve(__dirname, '..');
const PROFILE = path.join(ROOT, 'output', 'playwright', 'blockclip-profile');
const video = path.resolve(process.argv[2]);
const fallbackTitle = process.argv[3] || 'In This Town';
const fallbackDescription = process.argv[4] || '';
const requested = (process.argv[5] || 'youtube,facebook,instagram,tiktok').split(',').map((x) => x.trim()).filter(Boolean);
const pkgCandidates = [
  path.join(path.dirname(video), 'publish_package.json'),
  path.join(ROOT, 'output', 'publish_package.json'),
];
const pkgPath = pkgCandidates.find((p) => fs.existsSync(p));
const pkg = pkgPath ? JSON.parse(fs.readFileSync(pkgPath, 'utf8')) : null;
const coverFile = (() => {
  if (!pkg) return null;
  const rel = pkg.cover_with_hook || pkg.cover_clean;
  const candidates = [
    path.join(path.dirname(pkgPath), path.basename(rel || 'cover_text.png')),
    path.join(ROOT, rel || 'output/cover_text.png'),
  ];
  return candidates.find((p) => fs.existsSync(p)) || null;
})();
const sleep = (ms) => new Promise((resolve) => setTimeout(resolve, ms));

function executablePath() {
  return [
    process.env.BLOCKCLIP_BROWSER_EXECUTABLE,
    '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',
    '/Applications/Brave Browser.app/Contents/MacOS/Brave Browser',
    '/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge',
  ].filter(Boolean).find((candidate) => fs.existsSync(candidate));
}

async function firstVisible(page, selectors, timeout = 7000) {
  for (const selector of selectors) {
    try { return await page.waitForSelector(selector, { visible: true, timeout }); } catch (_) {}
  }
  return null;
}

async function clickText(page, labels) {
  const wanted = labels.map((x) => x.toLowerCase());
  const clicked = await page.evaluate((wanted) => {
    const nodes = [...document.querySelectorAll('button, [role="button"], a, [role="menuitem"]')];
    const node = nodes.find((el) => {
      const text = (el.innerText || el.getAttribute('aria-label') || el.getAttribute('title') || '').trim().toLowerCase();
      return wanted.some((label) => text === label || text.includes(label));
    });
    if (!node) return false;
    node.click();
    return true;
  }, wanted);
  if (!clicked) throw new Error(`Could not find button: ${labels.join(' / ')}`);
}

async function uploadInput(page) {
  const input = await firstVisible(page, ['input[type=file]'], 12000);
  if (!input) throw new Error('Upload input not found; account may be logged out or UI changed');
  await input.uploadFile(video);
}

async function fillFirst(page, selectors, value) {
  const field = await firstVisible(page, selectors, 12000);
  if (!field) throw new Error(`Field not found: ${selectors.join(' / ')}`);
  await field.click({ clickCount: 3 });
  await page.keyboard.type(value);
}

function platformCopy(platform) {
  const entry = pkg && pkg.platforms ? pkg.platforms[platform] || {} : {};
  return {
    title: entry.title || fallbackTitle,
    description: entry.description || entry.caption || fallbackDescription,
  };
}

async function tryUploadCover(page, buttonLabels) {
  if (!coverFile) return;
  try {
    await clickText(page, buttonLabels);
    await sleep(600);
    const inputs = await page.$$('input[type=file][accept*="image"], input[type=file]');
    if (inputs.length) {
      await inputs[inputs.length - 1].uploadFile(coverFile);
      await sleep(800);
    }
  } catch (_) {}
}

async function publishYouTube(page) {
  const { title, description } = platformCopy('youtube');
  await page.goto('https://studio.youtube.com/', { waitUntil: 'domcontentloaded' });
  await sleep(2500);
  if (page.url().includes('accounts.google.com')) throw new Error('YouTube session is not logged in');
  try { await clickText(page, ['create']); } catch (_) {}
  try { await clickText(page, ['upload videos']); } catch (_) {}
  await uploadInput(page);
  await fillFirst(page, ['#textbox[aria-label*="title"]', 'ytcp-video-title #textbox', '[contenteditable="true"][aria-label*="title"]'], title);
  await fillFirst(page, ['#textbox[aria-label*="description"]', 'ytcp-video-description #textbox'], description);
  await tryUploadCover(page, ['upload file', 'upload thumbnail']);
  for (let i = 0; i < 3; i += 1) { try { await clickText(page, ['next']); } catch (_) {} await sleep(500); }
  try { await clickText(page, ['public']); } catch (_) {}
  await clickText(page, ['publish', 'save']);
  return { platform: 'youtube', status: 'published', detail: 'submitted through YouTube Studio', url: page.url() };
}

async function publishInstagram(page) {
  const { description } = platformCopy('instagram');
  await page.goto('https://www.instagram.com/', { waitUntil: 'domcontentloaded' });
  await sleep(2000);
  if (page.url().includes('/accounts/login')) throw new Error('Instagram session is not logged in');
  try { await clickText(page, ['create']); } catch (_) {}
  await sleep(800);
  await uploadInput(page);
  await sleep(1800);
  try { await clickText(page, ['next']); } catch (_) {}
  await tryUploadCover(page, ['select from computer', 'cover']);
  try { await clickText(page, ['next']); } catch (_) {}
  await fillFirst(page, ['textarea[aria-label*="caption" i]', '[contenteditable="true"][aria-label*="caption" i]'], description);
  await clickText(page, ['share']);
  return { platform: 'instagram', status: 'published', detail: 'submitted through Instagram web', url: page.url() };
}

async function publishTikTok(page) {
  const { description } = platformCopy('tiktok');
  await page.goto('https://www.tiktok.com/tiktokstudio/upload', { waitUntil: 'domcontentloaded' });
  await sleep(2500);
  if (page.url().includes('/login')) throw new Error('TikTok session is not logged in');
  await uploadInput(page);
  await sleep(2500);
  await tryUploadCover(page, ['edit cover', 'upload cover']);
  try { await clickText(page, ['confirm']); } catch (_) {}
  await fillFirst(page, ['[contenteditable="true"]', 'textarea'], description);
  await clickText(page, ['post', 'publish']);
  return { platform: 'tiktok', status: 'published', detail: 'submitted through TikTok Studio', url: page.url() };
}

async function publishFacebook(page) {
  const { description } = platformCopy('facebook');
  await page.goto('https://www.facebook.com/pages/?category=your_pages', { waitUntil: 'domcontentloaded' });
  await sleep(2500);
  if (page.url().includes('/login')) throw new Error('Facebook session is not logged in');
  const pageLink = await page.evaluate(() => {
    const link = [...document.querySelectorAll('a[href]')].find((el) => (el.innerText || '').toLowerCase().includes('blockclip'));
    return link ? link.href : null;
  });
  if (!pageLink) throw new Error('Could not find the BlockClip Facebook Page');
  await page.goto(pageLink, { waitUntil: 'domcontentloaded' });
  try { await clickText(page, ['create reel', 'create video', 'create post']); } catch (_) {}
  await uploadInput(page);
  await sleep(1800);
  try { await fillFirst(page, ['textarea', '[contenteditable="true"]'], description); } catch (_) {}
  await clickText(page, ['post', 'publish', 'share now']);
  return { platform: 'facebook', status: 'published', detail: 'submitted through Facebook web', url: page.url() };
}

(async () => {
  if (!fs.existsSync(video)) throw new Error(`Video does not exist: ${video}`);
  fs.mkdirSync(PROFILE, { recursive: true });
  const browser = await puppeteer.launch({
    headless: process.env.BLOCKCLIP_BROWSER_HEADLESS === '1',
    executablePath: executablePath(), userDataDir: PROFILE,
    defaultViewport: { width: 1440, height: 1000 },
    args: ['--no-sandbox', '--disable-setuid-sandbox'],
  });
  const page = await browser.newPage();
  const actions = { youtube: publishYouTube, facebook: publishFacebook, instagram: publishInstagram, tiktok: publishTikTok };
  const results = [];
  for (const platform of requested) {
    try {
      if (!actions[platform]) throw new Error('unknown platform');
      results.push(await actions[platform](page));
    } catch (error) {
      results.push({ platform, status: 'failed', detail: error.message, url: page.url() });
    }
    // Evidence for the pipeline: final page state per platform (no AI needed to look unless a run fails).
    if (process.env.BLOCKCLIP_SHOT_DIR) {
      await sleep(2500);
      await page.screenshot({ path: path.join(process.env.BLOCKCLIP_SHOT_DIR, `publish_${platform}.png`) }).catch(() => {});
    }
  }
  await browser.close();
  process.stdout.write(`${JSON.stringify(results)}\n`);
})().catch((error) => { process.stderr.write(`${error.stack || error}\n`); process.exit(1); });
