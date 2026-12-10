// main.js — boots an episode. Two modes:
//   preview:  /engine/index.html?ep=001-desert-ice          (plays with audio, scrubbable)
//   capture:  ...&capture   -> tools/render.mjs calls window.__render(frame)
import { Stage } from './stage.js';
import { Overlay, buildCaptions } from './overlay.js';
import { clamp01, ramp, ease } from './kit.js';

const q = new URLSearchParams(location.search);
const EP = q.get('ep') || '001-desert-ice';
const CAPTURE = q.has('capture');
const W = 1080, H = 1920, FPS = 30;
if (CAPTURE) document.body.classList.add('capture');
// bg mode: the picture comes from Blender frames; this page only draws captions, titles and labels on top,
// using the camera path Blender exported (build/camera.json) so labels stick to the right spots.
const BG = q.has('bg');
let camPath = null, bgImg = null;
if (BG) {
  camPath = await (await fetch(`/episodes/${EP}/build/camera.json`)).json();
  bgImg = new Image();
  bgImg.style.cssText = 'position:absolute;inset:0;width:1080px;height:1920px;display:block';
  const c = document.getElementById('c');
  c.parentNode.insertBefore(bgImg, c);
  c.style.display = 'none';
}
function blenderCamera(t) {
  const F = camPath.frames, x = Math.min(F.length - 1, Math.max(0, t * camPath.fps));
  const i = Math.min(F.length - 2, Math.floor(x)), k = x - i, a = F[i], b = F[i + 1];
  const v = a.map((n, j) => n + (b[j] - n) * k);
  const cam = stage.camera;
  cam.position.set(v[0], v[1], v[2]);
  cam.fov = v[6];
  cam.lookAt(v[3], v[4], v[5]);
  cam.updateProjectionMatrix();
  cam.updateMatrixWorld();
}

const timing = await (await fetch(`/episodes/${EP}/build/timing.json`)).json();
const stage = new Stage(document.getElementById('c'), W, H, { supersample: Number(q.get('ss') || 1) });
const ui = new Overlay(document.getElementById('ui'), W, H, stage.camera);

// cue lookup: T('hook') = line start, T('hook', 'ice') = when that word is spoken
const byId = Object.fromEntries(timing.lines.map((l) => [l.id, l]));
function T(id, word, nth = 0) {
  const l = byId[id];
  if (!l) throw new Error('no line ' + id);
  if (!word) return l.start;
  const hits = l.words.filter((w) => w.w.startsWith(word.toLowerCase()));
  if (!hits.length) throw new Error(`no word "${word}" in ${id}`);
  return hits[Math.min(nth, hits.length - 1)].start;
}
T.end = (id) => byId[id].end;
T.duration = timing.duration;

const mod = await import(`/episodes/${EP}/scene.js`);
const episode = mod.build({ stage, ui, T, timing });
const captionAt = buildCaptions(timing);

// title cards come straight from the script ("title" on a line)
const cards = timing.lines.filter((l) => l.title).map((l) => {
  const first = l.title.split(' ')[0];
  const w = l.words.find((x) => x.w.startsWith(first)) || l.words[0];
  const hasThe = l.words.some((x) => x.w === 'the');
  const style = (episode.titles && episode.titles[l.title]) || {};
  return { text: l.title, the: hasThe ? 'the' : '', t0: w.start - 0.35, t1: l.end + 1.1, type: Math.max(0.5, l.end - w.start), color: style.color || '#5ec46a', dark: style.dark || '#2f7d3c' };
});

function frame(t) {
  ui.begin();
  stage.update(t);
  if (BG) blenderCamera(t);
  episode.update(t);
  ui.caption(captionAt(t));
  let card = null;
  for (const c of cards) {
    if (t >= c.t0 && t < c.t1 + 0.3) card = { ...c, k: clamp01((t - c.t0 - 0.1) / c.type), a: Math.min(ramp(t, c.t0, 0.25, ease.out), 1 - ramp(t, c.t1, 0.3, ease.in)) };
  }
  ui.titleCard(card);
  if (!BG) stage.render();
  ui.end();
}

await Promise.all(['600 58px Poppins', '700 30px Poppins', '700 132px Fredoka', '600 50px Fredoka'].map((f) => document.fonts.load(f)));
await document.fonts.ready;

const duration = timing.duration;
window.__meta = { duration, fps: FPS, frames: Math.round(duration * FPS), W, H };
const showBg = async (src) => { if (BG) { bgImg.src = src; await bgImg.decode(); } return true; };
window.__render = (i) => { frame(i / FPS); return showBg(`/episodes/${EP}/build/bl/f_${String(i).padStart(5, '0')}.jpg`); };
window.__renderAt = (t) => { frame(t); return showBg(`/out/bl/${EP}-${t.toFixed(2).padStart(6, '0')}.jpg`); };

if (!CAPTURE) {
  const fit = () => { const s = Math.min(innerWidth / W, (innerHeight - 40) / H); document.getElementById('frame').style.transform = `translate(${(innerWidth - W * s) / 2}px, 0) scale(${s})`; };
  addEventListener('resize', fit); fit();
  const audio = new Audio(`/episodes/${EP}/build/voice.wav`);
  const scrub = document.getElementById('scrub'), clock = document.getElementById('clock'), play = document.getElementById('play');
  scrub.max = duration;
  let t = Number(q.get('t') || 0);
  scrub.value = t;
  play.onclick = () => { if (audio.paused) { audio.currentTime = t; audio.play(); } else audio.pause(); };
  scrub.oninput = () => { t = Number(scrub.value); audio.currentTime = t; };
  const tick = () => {
    if (!audio.paused) { t = audio.currentTime; scrub.value = t; }
    clock.textContent = t.toFixed(2) + ' / ' + duration.toFixed(1);
    frame(t);
    requestAnimationFrame(tick);
  };
  tick();
} else {
  frame(0);
}
window.__ready = true;
