// Channel art for Mud & Genius (profile picture + banner), drawn as SVG in the videos' ink-outline look.
// avatar(): 800x800, must read inside a circle. banner(): 2560x1440; YouTube shows all of it on TV, the middle
// 2560x423 strip on desktop and only the centre 1546x423 (x 507..2053, y 508..931) on phones, so the name,
// tagline and bulb sit inside that centre area.
export const INK = '#33261c';
export const NAME = 'Mud &amp; Genius';
export const TAGLINE = 'simple stuff, clever systems';
const ink = (inner, sw = 7) => `<g stroke="${INK}" stroke-width="${sw}" stroke-linejoin="round" stroke-linecap="round">${inner}</g>`;
const rnd = (seed) => { let s = seed; return () => ((s = (s * 16807) % 2147483647) / 2147483647); };
const svg = (w, h, defs, body) => `<svg width="${w}" height="${h}" viewBox="0 0 ${w} ${h}" xmlns="http://www.w3.org/2000/svg"><defs>${defs}</defs>${body}</svg>`;
function title(text, x, y, size, fill, dark, anchor = 'middle', sw = 0.09) {
  const a = `x="${x}" text-anchor="${anchor}" font-family="Fredoka" font-weight="700" font-size="${size}" letter-spacing="${size * 0.01}"`;
  const st = `stroke="${INK}" stroke-width="${size * sw}" stroke-linejoin="round" paint-order="stroke"`;
  return `<text ${a} y="${y + size * 0.075}" fill="${dark}" ${st}>${text}</text><text ${a} y="${y}" fill="${fill}" ${st}>${text}</text>`;
}
function tagline(text, x, y, size, fill = '#fff', anchor = 'middle') {
  return `<text x="${x}" y="${y}" text-anchor="${anchor}" font-family="Poppins" font-weight="600" font-size="${size}" fill="${fill}" stroke="${INK}" stroke-width="${size * 0.16}" stroke-linejoin="round" paint-order="stroke">${text}</text>`;
}

/** the logo: a light bulb growing out of mud bricks, with a sprout for a filament */
function bulb(cx, cy, s = 1) {
  const rays = [-150, -120, -90, -60, -30].map((a) => { const r0 = 236, r1 = 292, t = (a * Math.PI) / 180; return `<path d="M${(Math.cos(t) * r0).toFixed(0)} ${(Math.sin(t) * r0 - 60).toFixed(0)} L${(Math.cos(t) * r1).toFixed(0)} ${(Math.sin(t) * r1 - 60).toFixed(0)}" stroke="${INK}" stroke-width="26" stroke-linecap="round"/><path d="M${(Math.cos(t) * r0).toFixed(0)} ${(Math.sin(t) * r0 - 60).toFixed(0)} L${(Math.cos(t) * r1).toFixed(0)} ${(Math.sin(t) * r1 - 60).toFixed(0)}" stroke="#fff3b8" stroke-width="13" stroke-linecap="round"/>`; }).join('');
  return `<g transform="translate(${cx} ${cy}) scale(${s})">${rays}` +
    `<circle cx="0" cy="-60" r="205" fill="#fff3b8" opacity="0.35"/>` +
    ink(`<path d="M-78 98 C-84 60 -170 20 -170 -64 A170 170 0 0 1 170 -64 C170 20 84 60 78 98 Z" fill="#ffe27a"/>`, 9) +
    `<path d="M-120 -96 A126 126 0 0 1 -40 -176" fill="none" stroke="#fff" stroke-width="20" stroke-linecap="round" opacity="0.85"/>` +
    // the filament is a sprout
    `<path d="M0 96 L0 -30" stroke="${INK}" stroke-width="20" stroke-linecap="round"/><path d="M0 96 L0 -30" stroke="#5fae4c" stroke-width="9" stroke-linecap="round"/>` +
    ink(`<path d="M0 -26 C-10 -92 -84 -96 -94 -74 C-86 -30 -30 -16 0 -26 Z" fill="#7cc05c"/><path d="M0 -36 C8 -90 68 -104 88 -86 C88 -44 34 -26 0 -36 Z" fill="#9fd97a"/>`, 8) +
    // the base is mud bricks
    ink(`<rect x="-96" y="96" width="192" height="52" rx="10" fill="#c98a55"/><rect x="-82" y="148" width="78" height="50" rx="8" fill="#b9794a"/><rect x="4" y="148" width="78" height="50" rx="8" fill="#a86a3e"/><rect x="-52" y="198" width="104" height="44" rx="10" fill="#b9794a"/>`, 9) +
    `</g>`;
}
function brickWall(w, h, seed) {
  const r = rnd(seed); let out = ''; const bw = 190, bh = 86;
  for (let row = 0; row * bh < h; row++) for (let col = -1; col * bw < w; col++) {
    const x = col * bw + (row % 2 ? bw / 2 : 0), y = row * bh, v = r();
    out += `<rect x="${x + 5}" y="${y + 5}" width="${bw - 10}" height="${bh - 10}" rx="10" fill="${v > 0.66 ? '#8a5532' : v > 0.33 ? '#93603a' : '#7f4d2c'}"/>`;
  }
  return out;
}
export const avatar = () => svg(800, 800, `<radialGradient id="t4" cx="0.5" cy="0.4" r="0.8"><stop offset="0" stop-color="#b9794a"/><stop offset="1" stop-color="#6f4226"/></radialGradient>`,
  `<rect width="800" height="800" fill="#7a4a2b"/>${brickWall(800, 800, 4)}<rect width="800" height="800" fill="url(#t4)" opacity="0.72"/>${bulb(400, 395, 1.32)}`);

export const banner = () => svg(2560, 1440, `<radialGradient id="t4b" cx="0.5" cy="0.5" r="0.75"><stop offset="0" stop-color="#b9794a"/><stop offset="1" stop-color="#5f381f"/></radialGradient>`,
  `<rect width="2560" height="1440" fill="#7a4a2b"/>${brickWall(2560, 1440, 9)}<rect width="2560" height="1440" fill="url(#t4b)" opacity="0.78"/>` +
  bulb(1870, 730, 0.66) + title(NAME, 1110, 745, 176, '#fff0cf', '#d79b63') + tagline(TAGLINE, 1110, 885, 58, '#ffd66b'));

export const FONTS = `
@font-face { font-family: Poppins; font-weight: 600; src: url(/node_modules/@fontsource/poppins/files/poppins-latin-600-normal.woff2) format('woff2'); }
@font-face { font-family: Fredoka; font-weight: 700; src: url(/node_modules/@fontsource/fredoka/files/fredoka-latin-700-normal.woff2) format('woff2'); }`;
