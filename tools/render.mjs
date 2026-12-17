// Render an episode to a vertical MP4 (1080x1920, 30 fps) with its voice-over.
//   node tools/render.mjs 001-desert-ice                 full video -> out/001-desert-ice.mp4
//   node tools/render.mjs 001-desert-ice --stills 1,5,12 PNG stills at those seconds -> out/stills/
//   add --bl to use the Blender frames as the picture (blender/run.py renders them first)
//   node tools/render.mjs 001-desert-ice --from 10 --to 20   partial (no audio offset handling: preview only)
// Options: --page <file.html> (render another page, e.g. channel art), --size WxH, --name <out name>
import fs from 'node:fs';
import path from 'node:path';
import { spawn } from 'node:child_process';
import { fileURLToPath } from 'node:url';
import puppeteer from 'puppeteer-core';
import { serve } from './serve.mjs';

const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const args = process.argv.slice(2);
const ep = args[0];
const opt = (name, def) => { const i = args.indexOf('--' + name); return i >= 0 ? args[i + 1] : def; };
const CHROME = process.env.CHROME_PATH || '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome';
const PORT = 4300 + Math.floor(Math.random() * 400);

const [W, H] = (opt('size', '1080x1920')).split('x').map(Number);
const server = await serve(PORT);
const browser = await puppeteer.launch({
  executablePath: CHROME, headless: true,
  // in a Linux cloud container Chrome runs as root, which needs --no-sandbox
  args: ['--use-angle=metal', '--enable-gpu', '--ignore-gpu-blocklist', '--enable-webgl', '--hide-scrollbars', '--mute-audio', '--force-color-profile=srgb', `--window-size=${W},${H}`,
    ...(process.platform === 'linux' && process.getuid?.() === 0 ? ['--no-sandbox'] : [])],
  defaultViewport: { width: W, height: H, deviceScaleFactor: 1 },
});
const page = await browser.newPage();
page.on('console', (m) => { if (m.type() === 'error' || m.type() === 'warning') console.log('[page]', m.text()); });
page.on('pageerror', (e) => console.log('[pageerror]', e.message));
page.on('response', (r) => { if (r.status() >= 400) console.log('[http]', r.status(), r.url().replace(/^https?:\/\/[^/]+/, '')); });

const pageFile = opt('page', null);
const url = pageFile ? `http://127.0.0.1:${PORT}/${pageFile}` : `http://127.0.0.1:${PORT}/engine/index.html?ep=${ep}&capture&ss=${opt('ss', '1')}${args.includes('--bl') ? '&bg' : ''}`;
await page.goto(url, { waitUntil: 'load' });
await page.waitForFunction('window.__ready === true', { timeout: 60000 });
fs.mkdirSync(path.join(ROOT, 'out', 'stills'), { recursive: true });

try {
  if (pageFile) {
    const out = path.join(ROOT, opt('name', 'out/page.png'));
    await page.screenshot({ path: out, type: 'png' });
    console.log('wrote', out);
  } else if (opt('stills', null)) {
    for (const s of opt('stills').split(',')) {
      const t = Number(s);
      await page.evaluate((t) => window.__renderAt(t), t);
      const out = path.join(ROOT, 'out', 'stills', `${ep}-${t.toFixed(2).padStart(6, '0')}.jpg`);
      await page.screenshot({ path: out, type: 'jpeg', quality: 88 });
      console.log('wrote', out);
    }
  } else {
    const meta = await page.evaluate(() => window.__meta);
    const from = Math.round(Number(opt('from', 0)) * meta.fps);
    const to = Math.min(meta.frames, Math.round(Number(opt('to', meta.duration)) * meta.fps));
    const out = path.join(ROOT, 'out', opt('name', `${ep}.mp4`));
    const voice = path.join(ROOT, 'episodes', ep, 'build', 'voice.wav');
    const partial = from > 0 || to < meta.frames;
    const ff = spawn('ffmpeg', [
      '-y', '-loglevel', 'error', '-f', 'image2pipe', '-framerate', String(meta.fps), '-c:v', 'mjpeg', '-i', '-',
      ...(partial ? ['-ss', String(from / meta.fps), '-t', String((to - from) / meta.fps)] : []), '-i', voice,
      '-map', '0:v', '-map', '1:a', '-c:v', 'libx264', '-preset', 'medium', '-crf', '17', '-pix_fmt', 'yuv420p',
      '-color_primaries', 'bt709', '-color_trc', 'bt709', '-colorspace', 'bt709',
      '-af', 'loudnorm=I=-15:TP=-1.5:LRA=11', '-c:a', 'aac', '-b:a', '192k', '-ar', '48000', '-t', String((to - from) / meta.fps), '-movflags', '+faststart', out,
    ], { stdio: ['pipe', 'inherit', 'inherit'] });
    const done = new Promise((res, rej) => ff.on('close', (c) => (c === 0 ? res() : rej(new Error('ffmpeg exit ' + c)))));
    const t0 = Date.now();
    for (let i = from; i < to; i++) {
      await page.evaluate((i) => window.__render(i), i);
      const buf = await page.screenshot({ type: 'jpeg', quality: 95, optimizeForSpeed: true });
      if (!ff.stdin.write(buf)) await new Promise((r) => ff.stdin.once('drain', r));
      if ((i - from) % 150 === 0) console.log(`frame ${i}/${to}  ${(((i - from) / Math.max(1, (Date.now() - t0) / 1000))).toFixed(1)} fps`);
    }
    ff.stdin.end();
    await done;
    console.log('wrote', out, `in ${((Date.now() - t0) / 1000).toFixed(0)}s`);
  }
} finally {
  await browser.close();
  server.close();
}
