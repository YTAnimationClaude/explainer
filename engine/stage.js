// stage.js — renderer with the house look: flat pastel shading + ink outlines.
// Outlines are drawn in a post pass from an "object id + normal" buffer, so
// every mesh gets a clean silhouette and crease lines without modelling them.
import * as THREE from 'three';
import { clamp01, lerp, ease } from './kit.js';

THREE.ColorManagement.enabled = false; // colours are authored exactly as they should appear

const ID_VS = `varying vec3 vN; void main(){ vN = normalize(normalMatrix * normal); gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0); }`;
const ID_FS = `uniform float oid; varying vec3 vN; void main(){ vec3 n = normalize(vN); if(!gl_FrontFacing) n = -n; gl_FragColor = vec4(n * 0.5 + 0.5, oid); }`;

const SKY_VS = `varying vec2 vUv; void main(){ vUv = position.xy * 0.5 + 0.5; gl_Position = vec4(position.xy, 1.0, 1.0); }`;
const SKY_FS = `
uniform vec3 top; uniform vec3 horizon; uniform float stars; uniform float horizonY; uniform float aspect;
varying vec2 vUv;
float hash(vec2 p){ return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453); }
void main(){
  float k = smoothstep(horizonY - 0.05, 1.02, vUv.y);
  vec3 c = mix(horizon, top, pow(k, 0.8));
  if (stars > 0.001) {
    vec2 g = vec2(vUv.x * aspect, vUv.y) * 46.0;
    vec2 cell = floor(g); vec2 f = fract(g) - 0.5;
    float h = hash(cell);
    vec2 off = (vec2(hash(cell + 3.1), hash(cell + 7.7)) - 0.5) * 0.6;
    float d = length(f - off);
    float s = step(0.86, h) * smoothstep(0.16 * (0.5 + h * 0.6), 0.0, d);
    c += vec3(1.0, 0.97, 0.85) * s * stars * smoothstep(horizonY, horizonY + 0.2, vUv.y);
  }
  gl_FragColor = vec4(c, 1.0);
}`;

const POST_VS = `varying vec2 vUv; void main(){ vUv = position.xy * 0.5 + 0.5; gl_Position = vec4(position.xy, 0.0, 1.0); }`;
const POST_FS = `
uniform sampler2D tColor; uniform sampler2D tId; uniform vec2 px; uniform vec3 ink; uniform float thick; uniform float strength;
uniform vec3 tint; uniform float tintAmt; uniform float vignette;
varying vec2 vUv;
void main(){
  vec4 col = texture2D(tColor, vUv);
  vec4 c = texture2D(tId, vUv);
  vec3 cn = c.rgb * 2.0 - 1.0;
  float e = 0.0;
  for (int i = 0; i < 12; i++) {
    float a = float(i) * 0.5235988;
    float r = (mod(float(i), 2.0) < 0.5) ? thick : thick * 0.55;
    vec4 s = texture2D(tId, vUv + vec2(cos(a), sin(a)) * px * r);
    float d = step(0.2, abs(s.a - c.a));
    vec3 sn = s.rgb * 2.0 - 1.0;
    d = max(d, smoothstep(0.3, 0.55, 1.0 - dot(cn, sn)) * step(0.5, c.a) * step(0.5, s.a) * step(fract(c.a), 0.25));
    e += d;
  }
  e = smoothstep(0.4, 2.6, e);
  vec3 outc = mix(col.rgb, ink, e * strength);
  outc = mix(outc, outc * tint, tintAmt);
  vec2 q = vUv - 0.5;
  outc *= 1.0 - vignette * dot(q, q);
  outc += (fract(sin(dot(floor(vUv / px / 1.5), vec2(12.9898, 78.233))) * 43758.5453) - 0.5) * 0.018; // paper grain
  gl_FragColor = vec4(outc, 1.0);
}`;

export class Stage {
  constructor(canvas, W, H, { supersample = 1 } = {}) {
    this.W = W; this.H = H;
    const r = (this.renderer = new THREE.WebGLRenderer({ canvas, antialias: false, preserveDrawingBuffer: true, powerPreference: 'high-performance' }));
    r.outputColorSpace = THREE.LinearSRGBColorSpace;
    r.setPixelRatio(1);
    r.setSize(W, H, false);
    r.autoClear = true;
    const SW = Math.round(W * supersample), SH = Math.round(H * supersample);
    this.rtColor = new THREE.WebGLRenderTarget(SW, SH, { samples: 4 });
    this.rtId = new THREE.WebGLRenderTarget(SW, SH, { type: THREE.FloatType, minFilter: THREE.NearestFilter, magFilter: THREE.NearestFilter });

    this.scene = new THREE.Scene();
    this.camera = new THREE.PerspectiveCamera(30, W / H, 10, 1400);

    // lights: mostly ambient so colours stay flat, with a soft key for form
    this.hemi = new THREE.HemisphereLight(0xffffff, 0xf0e4d0, 0.78);
    this.key = new THREE.DirectionalLight(0xffffff, 0.42);
    this.key.position.set(-0.5, 1, 0.9);
    this.scene.add(this.hemi, this.key);

    // sky
    this.skyU = { top: { value: new THREE.Color('#86cdea') }, horizon: { value: new THREE.Color('#e9f6f4') }, stars: { value: 0 }, horizonY: { value: 0.45 }, aspect: { value: W / H } };
    const sky = new THREE.Mesh(new THREE.PlaneGeometry(2, 2), new THREE.ShaderMaterial({ vertexShader: SKY_VS, fragmentShader: SKY_FS, uniforms: this.skyU, depthTest: false, depthWrite: false }));
    sky.frustumCulled = false; sky.renderOrder = -1000; sky.userData.noOutline = true;
    this.scene.add(sky);

    // post
    this.postU = {
      tColor: { value: this.rtColor.texture }, tId: { value: this.rtId.texture },
      px: { value: new THREE.Vector2(1 / W, 1 / H) }, ink: { value: new THREE.Color('#241a13') },
      thick: { value: 2.0 }, strength: { value: 1.0 },
      tint: { value: new THREE.Color('#ffffff') }, tintAmt: { value: 0 }, vignette: { value: 0.1 },
    };
    this.postScene = new THREE.Scene();
    const quad = new THREE.Mesh(new THREE.PlaneGeometry(2, 2), new THREE.ShaderMaterial({ vertexShader: POST_VS, fragmentShader: POST_FS, uniforms: this.postU, depthTest: false, depthWrite: false }));
    quad.frustumCulled = false;
    this.postScene.add(quad);
    this.postCam = new THREE.OrthographicCamera(-1, 1, 1, -1, 0, 1);

    this._idMats = new Map();
    this._hidden = new THREE.MeshBasicMaterial({ colorWrite: false, depthWrite: false, depthTest: false });
    this._swap = [];
    this.camKeys = [];
    this._p = new THREE.Vector3(); this._l = new THREE.Vector3();
  }

  _idMat(o) {
    const id = (o.userData.oid || (o.id % 1000) + 1) + (o.userData.soft ? 0.5 : 0); // .5 = silhouette only, no crease lines
    const side = Array.isArray(o.material) ? THREE.FrontSide : o.material.side;
    const key = id + ':' + side;
    let m = this._idMats.get(key);
    if (!m) {
      m = new THREE.ShaderMaterial({ vertexShader: ID_VS, fragmentShader: ID_FS, uniforms: { oid: { value: id } }, side });
      this._idMats.set(key, m);
    }
    return m;
  }

  /** camera keys: {at, dur, p:[x,y,z], l:[x,y,z], fov} — move starts at `at`, lasts `dur` */
  setCamera(keys) { this.camKeys = keys.slice().sort((a, b) => a.at - b.at); }

  _applyCamera(t) {
    const K = this.camKeys;
    if (!K.length) return;
    let cur = { p: K[0].p, l: K[0].l, fov: K[0].fov || 30 };
    let px = cur.p.slice(), lx = cur.l.slice(), fov = cur.fov;
    for (let i = 1; i < K.length; i++) {
      const k = K[i];
      if (t < k.at) break;
      const e = (k.ease || ease.inOut)(clamp01((t - k.at) / (k.dur || 1.2)));
      const kf = k.fov || fov;
      px = [lerp(px[0], k.p[0], e), lerp(px[1], k.p[1], e), lerp(px[2], k.p[2], e)];
      lx = [lerp(lx[0], k.l[0], e), lerp(lx[1], k.l[1], e), lerp(lx[2], k.l[2], e)];
      fov = lerp(fov, kf, e);
    }
    // gentle hand-held life so a held shot never freezes
    const d = Math.hypot(px[0] - lx[0], px[1] - lx[1], px[2] - lx[2]);
    const sway = d * 0.006;
    this._p.set(px[0] + Math.sin(t * 0.55) * sway, px[1] + Math.sin(t * 0.41 + 1.3) * sway * 0.7, px[2]);
    this._l.set(lx[0], lx[1], lx[2]);
    this.camera.position.copy(this._p);
    this.camera.fov = fov;
    this.camera.lookAt(this._l);
    this.camera.updateProjectionMatrix();
    this.camera.updateMatrixWorld();
  }

  update(t) { this._applyCamera(t); }

  render() {
    const r = this.renderer, scene = this.scene;
    // 1) colour
    r.setRenderTarget(this.rtColor);
    r.setClearColor(0x000000, 1);
    r.clear();
    r.render(scene, this.camera);
    // 2) ids + normals
    const swap = this._swap; swap.length = 0;
    scene.traverse((o) => {
      if (!o.isMesh) return;
      swap.push(o, o.material);
      const m = o.material;
      const skip = o.userData.noOutline || (!Array.isArray(m) && (m.transparent || m.isShaderMaterial));
      o.material = skip ? this._hidden : this._idMat(o);
    });
    r.setRenderTarget(this.rtId);
    r.setClearColor(new THREE.Color(0.5, 0.5, 1.0), 0);
    r.clear();
    r.render(scene, this.camera);
    for (let i = 0; i < swap.length; i += 2) swap[i].material = swap[i + 1];
    // 3) composite
    r.setRenderTarget(null);
    r.render(this.postScene, this.postCam);
  }
}
