#!/usr/bin/env node
// Record stories from the running app as GIF or MP4, for sharing.
//
//   node record.mjs --url http://localhost:5173 --out media hello prompts status
//   node record.mjs --format png --seconds 4 status year        (stills: the last frame of each)
//   node record.mjs --format mp4 --reel my-year hello prompts:9 status "cast:16:tap@1.2,swipe@4,swipe@5.5"
//
// A story is  id[:seconds[:actions]]  where the id is the part after # in the address bar.
// Actions are tap@T (tap the middle of the screen at T seconds) and swipe@T (fling sideways),
// joined by commas. --reel NAME also joins every story into one file, in the order given.
//
// No npm packages: it drives a headless Chrome over the DevTools protocol with Node's built-in
// WebSocket (Node 22 or newer) and hands the frames to ffmpeg. Needs Chrome or Chromium and ffmpeg.

import { spawn, spawnSync } from 'node:child_process';
import { existsSync, mkdirSync, mkdtempSync, rmSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join, resolve } from 'node:path';

const W = 440, H = 956; // the stage the app draws, in CSS pixels

function parseArgs(argv) {
  const opt = { url: 'http://localhost:5173', out: 'media', format: 'gif', width: 360, fps: 15, seconds: 6, reel: '', stories: [] };
  for (let i = 0; i < argv.length; i++) {
    const a = argv[i];
    if (a === '--help' || a === '-h') { opt.help = true; continue; }
    if (a.startsWith('--')) {
      const key = a.slice(2);
      if (!(key in opt)) throw new Error(`unknown option ${a}`);
      const v = argv[++i];
      opt[key] = typeof opt[key] === 'number' ? Number(v) : v;
    } else opt.stories.push(a);
  }
  return opt;
}

function findChrome() {
  const fromEnv = process.env.CHROME_PATH;
  const guesses = [
    fromEnv,
    '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',
    '/Applications/Chromium.app/Contents/MacOS/Chromium',
    '/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge',
    '/Applications/Brave Browser.app/Contents/MacOS/Brave Browser',
    'C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe',
    'C:\\Program Files (x86)\\Microsoft\\Edge\\Application\\msedge.exe',
  ].filter(Boolean);
  for (const g of guesses) if (existsSync(g)) return g;
  for (const name of ['google-chrome', 'google-chrome-stable', 'chromium', 'chromium-browser']) {
    const r = spawnSync('which', [name], { encoding: 'utf8' });
    if (r.status === 0 && r.stdout.trim()) return r.stdout.trim();
  }
  throw new Error('No Chrome or Chromium found. Set CHROME_PATH to the browser binary.');
}

const sleep = ms => new Promise(r => setTimeout(r, ms));

async function connect(port) {
  for (let n = 0; n < 60; n++) {
    try {
      const pages = await (await fetch(`http://127.0.0.1:${port}/json/list`)).json();
      const page = pages.find(p => p.type === 'page');
      if (page) {
        const ws = new WebSocket(page.webSocketDebuggerUrl);
        await new Promise((ok, bad) => { ws.onopen = ok; ws.onerror = bad; });
        let id = 0;
        const waiting = new Map();
        ws.onmessage = e => {
          const msg = JSON.parse(e.data);
          const w = waiting.get(msg.id);
          if (!w) return;
          waiting.delete(msg.id);
          msg.error ? w.bad(new Error(msg.error.message)) : w.ok(msg.result);
        };
        const send = (method, params = {}) => new Promise((ok, bad) => { waiting.set(++id, { ok, bad }); ws.send(JSON.stringify({ id, method, params })); });
        return { send, close: () => ws.close() };
      }
    } catch { /* not up yet */ }
    await sleep(150);
  }
  throw new Error('Chrome did not start in time.');
}

function parseStory(spec, fallbackSeconds) {
  const [id, secs, acts] = spec.split(':');
  const actions = (acts || '').split(',').filter(Boolean).map(a => {
    const [kind, at] = a.split('@');
    if (!['tap', 'swipe'].includes(kind) || Number.isNaN(Number(at))) throw new Error(`bad action "${a}" in ${spec}`);
    return { kind, at: Number(at) * 1000, done: false };
  });
  return { id, ms: (Number(secs) || fallbackSeconds) * 1000, actions };
}

async function act(send, kind, box) {
  const x = box.x + box.w / 2, y = box.y + box.h * 0.48;
  const mouse = (type, px, py) => send('Input.dispatchMouseEvent', { type, x: px, y: py, button: 'left', buttons: type === 'mouseReleased' ? 0 : 1, clickCount: 1 });
  await mouse('mousePressed', x, y);
  if (kind === 'swipe') for (let k = 1; k <= 6; k++) { await mouse('mouseMoved', x + k * 30, y - k * 4); await sleep(12); }
  await mouse('mouseReleased', kind === 'swipe' ? x + 180 : x, kind === 'swipe' ? y - 24 : y);
}

async function recordStory(send, opt, story, dir) {
  const base = opt.url.replace(/\/$/, '');
  await send('Page.navigate', { url: 'about:blank' });
  await send('Page.navigate', { url: `${base}/?still&rec=${Date.now()}#${story.id}` });
  // wait for the stage and the web fonts, so the first frame is already in the right type
  let box = null;
  for (let n = 0; n < 80 && !box; n++) {
    await sleep(100);
    const r = await send('Runtime.evaluate', {
      returnByValue: true,
      expression: `(() => { const s = document.querySelector('.stage'); if (!s || document.fonts.status !== 'loaded') return null;
        const r = s.getBoundingClientRect(); return { x: r.left, y: r.top, w: r.width, h: r.height, hash: location.hash }; })()`,
    });
    box = r.result.value;
  }
  if (!box) throw new Error(`the app did not load at ${base}. Is the dev server running?`);
  if (box.hash !== `#${story.id}`) throw new Error(`no story with the id "${story.id}"`);
  // start the story again so the capture begins on its first frame
  await send('Runtime.evaluate', { expression: `window.dispatchEvent(new KeyboardEvent('keydown', { key: 'r' }))` });

  const frames = [];
  const t0 = performance.now();
  const gap = 1000 / opt.fps;
  while (performance.now() - t0 < story.ms) {
    const now = performance.now() - t0;
    for (const a of story.actions) if (!a.done && now >= a.at) { a.done = true; await act(send, a.kind, box); }
    const shot = await send('Page.captureScreenshot', {
      format: 'jpeg', quality: 92, clip: { x: box.x, y: box.y, width: box.w, height: box.h, scale: 1 },
    });
    const file = join(dir, `${story.id}-${String(frames.length).padStart(5, '0')}.jpg`);
    writeFileSync(file, Buffer.from(shot.data, 'base64'));
    frames.push({ file, at: now });
    const wait = gap - (performance.now() - t0 - now);
    if (wait > 0) await sleep(wait);
  }
  return frames.map((f, n) => ({ file: f.file, dur: ((frames[n + 1]?.at ?? story.ms) - f.at) / 1000 }));
}

function encode(frames, dest, opt) {
  if (opt.format === 'png') {   // a still: the last frame, at twice the width
    const r = spawnSync('ffmpeg', ['-y', '-loglevel', 'error', '-i', frames.at(-1).file, '-vf', `scale=${opt.width * 2}:-2:flags=lanczos`, dest], { stdio: 'inherit' });
    if (r.status !== 0) throw new Error(r.error?.code === 'ENOENT' ? 'ffmpeg is not installed' : `ffmpeg failed on ${dest}`);
    return;
  }
  const list = `${dest}.txt`;
  // ffmpeg's concat reader wants the last file named twice for its duration to count
  const lines = frames.flatMap(f => [`file '${f.file}'`, `duration ${f.dur.toFixed(4)}`]).concat(`file '${frames.at(-1).file}'`);
  writeFileSync(list, `ffconcat version 1.0\n${lines.join('\n')}\n`);
  const scale = `fps=${opt.fps},scale=${opt.width}:-2:flags=lanczos`;
  const args = opt.format === 'mp4'
    ? ['-vf', `fps=30,scale=${opt.width * 2}:-2:flags=lanczos`, '-c:v', 'libx264', '-pix_fmt', 'yuv420p', '-crf', '20', '-movflags', '+faststart']
    : ['-filter_complex', `${scale},split[a][b];[a]palettegen=max_colors=160:stats_mode=diff[p];[b][p]paletteuse=dither=bayer:bayer_scale=4:diff_mode=rectangle`, '-loop', '0'];
  const r = spawnSync('ffmpeg', ['-y', '-loglevel', 'error', '-f', 'concat', '-safe', '0', '-i', list, ...args, dest], { stdio: 'inherit' });
  rmSync(list, { force: true });
  if (r.status !== 0) throw new Error(r.error?.code === 'ENOENT' ? 'ffmpeg is not installed' : `ffmpeg failed on ${dest}`);
}

async function main() {
  const opt = parseArgs(process.argv.slice(2));
  if (opt.help || !opt.stories.length) {
    console.log('usage: node record.mjs [--url URL] [--out DIR] [--format gif|mp4|png] [--width 360] [--fps 15] [--seconds 6] [--reel NAME] story[:seconds[:actions]] ...');
    process.exit(opt.help ? 0 : 1);
  }
  if (typeof WebSocket === 'undefined') throw new Error('This script needs Node 22 or newer.');
  const stories = opt.stories.map(s => parseStory(s, opt.seconds));
  const out = resolve(opt.out);
  mkdirSync(out, { recursive: true });
  const work = mkdtempSync(join(tmpdir(), 'year-in-code-'));
  const port = 9300 + Math.floor(Math.random() * 500);
  const scale = Math.max(1, Math.min(3, Math.ceil((opt.format === 'gif' ? opt.width : opt.width * 2) / W)));
  const chrome = spawn(findChrome(), [
    '--headless=new', `--remote-debugging-port=${port}`, `--user-data-dir=${join(work, 'profile')}`, '--no-first-run',
    '--hide-scrollbars', '--mute-audio', `--window-size=${W},${H + 16}`, `--force-device-scale-factor=${scale}`, 'about:blank',
  ], { stdio: 'ignore' });
  try {
    const { send, close } = await connect(port);
    await send('Page.enable');
    await send('Emulation.setDeviceMetricsOverride', { width: W, height: H + 16, deviceScaleFactor: scale, mobile: false });
    const all = [];
    for (const story of stories) {
      const frames = await recordStory(send, opt, story, work);
      const dest = join(out, `${story.id}.${opt.format}`);
      encode(frames, dest, opt);
      console.log(`${dest}  ${(story.ms / 1000).toFixed(1)} s, ${frames.length} frames`);
      all.push(...frames);
    }
    if (opt.reel && opt.format !== 'png') {
      const dest = join(out, `${opt.reel}.${opt.format}`);
      encode(all, dest, opt);
      console.log(`${dest}  reel of ${stories.length} stories`);
    }
    close();
  } finally {
    chrome.kill();
    await sleep(200);
    rmSync(work, { recursive: true, force: true });
  }
}

main().catch(err => { console.error(`record: ${err.message}`); process.exit(1); });
