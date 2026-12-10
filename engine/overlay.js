// overlay.js — everything typographic: captions, "the ___" title cards,
// small labels, stamps and arrows. Immediate-mode: call tag() every frame
// for whatever should be visible; anything not called is hidden.
import * as THREE from 'three';
import { clamp01, ease, pop } from './kit.js';

const v = new THREE.Vector3();

export const ICON = {
  x: `<svg width="110" height="110" viewBox="0 0 100 100"><g stroke-linecap="round" fill="none"><path d="M24 24 L76 76 M76 24 L24 76" stroke="#fff" stroke-width="30"/><path d="M24 24 L76 76 M76 24 L24 76" stroke="#e8343f" stroke-width="18"/></g></svg>`,
  check: `<svg width="120" height="110" viewBox="0 0 110 100"><g stroke-linecap="round" stroke-linejoin="round" fill="none"><path d="M22 54 L46 76 L90 26" stroke="#fff" stroke-width="30"/><path d="M22 54 L46 76 L90 26" stroke="#3cc24f" stroke-width="18"/></g></svg>`,
  arrow: (color = '#ff6b3d', wav = 1) => `<svg width="92" height="196" viewBox="0 0 70 150"><g fill="none" stroke-linecap="round" stroke-linejoin="round"><path d="M35 142 C${35 - 22 * wav} 112, ${35 + 22 * wav} 88, 35 58 L35 30" stroke="#fff" stroke-width="20"/><path d="M14 44 L35 12 L56 44" stroke="#fff" stroke-width="20"/><path d="M35 142 C${35 - 22 * wav} 112, ${35 + 22 * wav} 88, 35 58 L35 30" stroke="${color}" stroke-width="11"/><path d="M14 44 L35 12 L56 44" stroke="${color}" stroke-width="11"/></g></svg>`,
  loop: `<svg width="760" height="760" viewBox="0 0 200 200"><g fill="none" stroke-linecap="round" stroke-linejoin="round">
    <g stroke="#2e2218" stroke-width="9"><path d="M100 14 A86 86 0 0 1 181 72"/><path d="M186 108 A86 86 0 0 1 60 176"/><path d="M34 156 A86 86 0 0 1 62 23"/><path d="M168 62 L182 74 L188 56"/><path d="M76 180 L58 177 L66 160"/><path d="M48 20 L64 22 L60 38"/></g>
    <g stroke="#fff" stroke-width="5"><path d="M100 14 A86 86 0 0 1 181 72"/><path d="M186 108 A86 86 0 0 1 60 176"/><path d="M34 156 A86 86 0 0 1 62 23"/><path d="M168 62 L182 74 L188 56"/><path d="M76 180 L58 177 L66 160"/><path d="M48 20 L64 22 L60 38"/></g></g></svg>`,
};

export class Overlay {
  constructor(root, W, H, camera) {
    this.root = root; this.W = W; this.H = H; this.camera = camera;
    this.tags = new Map();
    this.cap = el('div', 'caption', root);
    this.title = el('div', 'title', root);
    this.titleThe = el('div', 'the', this.title);
    this.titleBig = el('div', 'big', this.title);
    this._titleKey = '';
  }

  begin() { for (const t of this.tags.values()) t.used = false; }
  end() { for (const t of this.tags.values()) if (!t.used && t.shown) { t.node.style.display = 'none'; t.shown = false; } }

  /** world [x,y,z] -> screen px */
  project(p) {
    v.set(p[0], p[1], p[2]).project(this.camera);
    return [(v.x * 0.5 + 0.5) * this.W, (-v.y * 0.5 + 0.5) * this.H, v.z < 1];
  }

  /**
   * tag(key, html, where, opts) — where is a world point [x,y,z] or a screen
   * fraction {x, y}. opts: cls, s (scale), o (opacity), rot (deg), dx, dy (px)
   */
  tag(key, html, where, { cls = 'small', s = 1, o = 1, rot = 0, dx = 0, dy = 0 } = {}) {
    if (s <= 0.002 || o <= 0.002) return;
    let t = this.tags.get(key);
    if (!t) { t = { node: el('div', 'tag', this.root), html: null, cls: null, shown: false, used: false }; this.tags.set(key, t); }
    if (t.html !== html) { t.node.innerHTML = html; t.html = html; }
    if (t.cls !== cls) { t.node.className = 'tag ' + cls; t.cls = cls; }
    let x, y;
    if (Array.isArray(where)) { const p = this.project(where); if (!p[2]) return; x = p[0]; y = p[1]; }
    else { x = where.x * this.W; y = where.y * this.H; }
    t.node.style.transform = `translate(${(x + dx).toFixed(2)}px, ${(y + dy).toFixed(2)}px) translate(-50%, -50%) rotate(${rot}deg) scale(${s.toFixed(4)})`;
    t.node.style.opacity = o.toFixed(3);
    if (!t.shown) { t.node.style.display = 'block'; t.shown = true; }
    t.used = true;
  }

  caption(text) {
    if (this._cap === text) return;
    this._cap = text;
    this.cap.textContent = text || '';
    this.cap.style.display = text ? 'block' : 'none';
  }

  /** typed-on title card. k = letters progress 0..1, a = presence 0..1 */
  titleCard(card) {
    if (!card || card.a <= 0.002) { this.title.style.display = 'none'; this._titleKey = ''; return; }
    const key = card.text + '|' + card.color;
    if (key !== this._titleKey) {
      this._titleKey = key;
      this.titleThe.textContent = card.the || '';
      this.titleThe.style.display = card.the ? 'block' : 'none';
      this.titleBig.innerHTML = '';
      this.titleBig.style.setProperty('--c', card.color);
      this.titleBig.style.setProperty('--d', card.dark);
      this.letters = [...card.text].map((ch) => { const s = el('span', '', this.titleBig); s.textContent = ch === ' ' ? ' ' : ch; return s; });
    }
    this.title.style.display = 'block';
    this.title.style.opacity = clamp01(card.a * 1.5).toFixed(3);
    this.title.style.transform = `translate(-50%, 0) scale(${(0.9 + 0.1 * ease.out(clamp01(card.a))).toFixed(4)})`;
    this.titleThe.style.opacity = clamp01(card.k * 8).toFixed(3);
    const n = this.letters.length;
    this.letters.forEach((s, i) => {
      const lk = pop(card.k * (n + 1.5), i + 0.3, 1.5);
      s.style.transform = `translateY(${((1 - Math.min(1, lk)) * 26).toFixed(2)}px) scale(${lk.toFixed(4)})`;
      s.style.opacity = lk > 0.02 ? 1 : 0;
    });
  }
}

function el(tag, cls, parent) { const n = document.createElement(tag); if (cls) n.className = cls; parent.appendChild(n); return n; }

/** Split narration into 1–2 word captions that build up word by word. */
export function buildCaptions(timing) {
  const chunks = [];
  for (const line of timing.lines) {
    const raw = line.text.split(/\s+/).filter((w) => w.replace(/[.,;:!?"()]/g, '').length);
    let cur = null;
    line.words.forEach((w, i) => {
      const src = raw[i] || w.w;
      const text = src.replace(/[.,;:!?"()]/g, '');
      const brk = /[.,;:!?]$/.test(src);
      if (!cur) { cur = { words: [], start: w.start, end: w.end }; chunks.push(cur); }
      cur.words.push({ text, start: w.start });
      cur.end = w.end;
      const len = cur.words.map((x) => x.text).join(' ').length;
      if (brk || cur.words.length >= 2 || len >= 13) cur = null;
    });
  }
  for (let i = 0; i < chunks.length; i++) {
    const next = chunks[i + 1];
    chunks[i].until = next ? Math.min(next.start, chunks[i].end + 0.45) : chunks[i].end + 0.3;
  }
  return (t) => {
    for (const c of chunks) {
      if (t >= c.start - 0.02 && t < c.until) return c.words.filter((w) => t >= w.start - 0.02).map((w) => w.text).join(' ');
    }
    return '';
  };
}
