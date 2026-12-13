#!/usr/bin/env node
/* Open the persistent BlockClip browser profile for one-time manual sign-in. */
const fs = require('fs');
const path = require('path');
const puppeteer = require('puppeteer');

const root = path.resolve(__dirname, '..');
const profile = path.join(root, 'output', 'playwright', 'blockclip-profile');
const urls = [
  ['YouTube Studio', 'https://studio.youtube.com/'],
  ['Facebook Pages', 'https://www.facebook.com/pages/?category=your_pages'],
  ['Instagram', 'https://www.instagram.com/'],
  ['TikTok Studio', 'https://www.tiktok.com/tiktokstudio/upload'],
];
const executablePath = [
  process.env.BLOCKCLIP_BROWSER_EXECUTABLE,
  '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',
  '/Applications/Brave Browser.app/Contents/MacOS/Brave Browser',
].filter(Boolean).find((candidate) => fs.existsSync(candidate));

(async () => {
  fs.mkdirSync(profile, { recursive: true });
  const browser = await puppeteer.launch({
    headless: false, executablePath, userDataDir: profile,
    defaultViewport: { width: 1440, height: 1000 },
    args: ['--no-sandbox', '--disable-setuid-sandbox'],
  });
  for (const [name, url] of urls) {
    const page = await browser.newPage();
    await page.goto(url, { waitUntil: 'domcontentloaded' }).catch(() => {});
    console.log(`${name}: ${page.url()}`);
  }
  console.log('BlockClip browser profile is open. Log in to each site, then close this browser window.');
})();
