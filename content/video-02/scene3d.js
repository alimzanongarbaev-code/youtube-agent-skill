// The 3D part of the Shorts: mascot, books, desk, monitor. draw(state) renders one frame from plain numbers.
import * as THREE from 'three';
import { RoundedBoxGeometry } from 'three/examples/jsm/geometries/RoundedBoxGeometry.js';
import { RoomEnvironment } from 'three/examples/jsm/environments/RoomEnvironment.js';
const clamp = (x, a = 0, b = 1) => Math.min(b, Math.max(a, x)), ss = (x, a, b) => { x = clamp((x - a) / (b - a)); return x * x * (3 - 2 * x); };
const pop = x => { x = clamp(x); return 1 + 2.7 * (x - 1) ** 3 + 1.7 * (x - 1) ** 2; };
const n = (t, a, p = 0) => Math.sin(t * a + p) * .6 + Math.sin(t * a * 1.73 + p * 2 + 1) * .4;
const F = (px, w = 900) => `${w} ${px}px Inter`;
let R, S, cam, M = {}, set = {};
const phys = (c, o = {}) => new THREE.MeshPhysicalMaterial({ color: c, roughness: .32, clearcoat: .8, clearcoatRoughness: .2, ...o });
const mesh = (g, m, p, x = 0, y = 0, z = 0) => { const o = new THREE.Mesh(g, m); o.position.set(x, y, z); o.castShadow = o.receiveShadow = true; p.add(o); return o; };
const canvasTex = (w, h) => { const c = document.createElement('canvas'); c.width = w; c.height = h; const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 8; return { c, g: c.getContext('2d'), t }; };

function mascot() {                              // feet stand on y = 0, about 2 units tall
  const root = new THREE.Group(), b = new THREE.Group(), teal = phys('#00a99c'); root.add(b); b.position.y = 1.12; teal.sheen = .4;
  const body = mesh(new THREE.SphereGeometry(1, 64, 48), teal, b); body.scale.set(1.02, .95, .86);
  const tail = mesh(new THREE.ConeGeometry(.3, .75, 32), teal, b, -.74, -.7, .05); tail.rotation.z = 2.35; tail.scale.z = .7;
  const dark = phys('#0b1016', { roughness: .1, clearcoat: 1 }), white = new THREE.MeshBasicMaterial({ color: '#ffffff' });
  M.eyes = [-1, 1].map(k => { const e = new THREE.Group(); e.position.set(.31 * k, .2, .765); e.rotation.y = .3 * k; b.add(e);
    mesh(new THREE.SphereGeometry(1, 32, 24), dark, e).scale.set(.135, .235, .07); mesh(new THREE.SphereGeometry(1, 16, 12), white, e, -.035, .1, .062).scale.set(.042, .056, .02);
    mesh(new THREE.SphereGeometry(1, 16, 12), white, e, .045, -.09, .06).scale.set(.02, .026, .012); return e; });
  const lid = phys('#0b5f59'); M.lids = [-1, 1].map(k => { const l = mesh(new THREE.TorusGeometry(.13, .02, 10, 24, Math.PI), lid, b, .31 * k, .24, .8); l.rotation.set(-.2, .3 * k, Math.PI); return l; });
  M.brows = [-1, 1].map(k => { const l = mesh(new THREE.CapsuleGeometry(.027, .17, 6, 12), lid, b, .32 * k, .56, .7); l.rotation.set(-.5, .3 * k, Math.PI / 2); return l; });
  M.mt = canvasTex(256, 256); const mp = new THREE.SphereGeometry(1.004, 48, 48, Math.PI * .28, Math.PI * .44, Math.PI * .42, Math.PI * .32), pos = mp.attributes.position, uv = mp.attributes.uv;
  for (let i = 0; i < pos.count; i++) uv.setXY(i, pos.getX(i) / .9 + .5, (pos.getY(i) + .26) / .9 + .5);
  const mouth = mesh(mp, new THREE.MeshPhysicalMaterial({ map: M.mt.t, transparent: true, roughness: .4 }), b); mouth.scale.copy(body.scale); mouth.castShadow = false;
  const limb = (x, y, z, r, l) => { const p = new THREE.Group(); p.position.set(x, y, z); b.add(p); const a = mesh(new THREE.CapsuleGeometry(r, l, 12, 24), teal, p, 0, -l / 2 - r * .4, 0); return p; };
  M.arms = [limb(-.93, -.12, .12, .15, .34), limb(.93, -.12, .12, .15, .34)];
  M.feet = [-1, 1].map(k => { const f = mesh(new THREE.SphereGeometry(1, 32, 24), teal, root, .34 * k, .16, .08); f.scale.set(.2, .17, .27); return f; });
  const st = new THREE.Shape(); for (let i = 0; i < 8; i++) { const a = i * Math.PI / 4, r = i % 2 ? .13 : .36; i ? st.lineTo(Math.sin(a) * r, Math.cos(a) * r) : st.moveTo(0, r); } st.closePath();
  M.star = mesh(new THREE.ExtrudeGeometry(st, { depth: .06, bevelEnabled: true, bevelSize: .05, bevelThickness: .05, bevelSegments: 5 }), phys('#ffc52e', { emissive: '#b86a00', emissiveIntensity: .35 }), b, .78, .82, .1);
  // paper slip hangs from the right hand
  M.pt = canvasTex(520, 640); M.slip = new THREE.Group(); M.slip.position.set(0, -.56, .5); M.arms[1].add(M.slip);
  const pg = new THREE.PlaneGeometry(1.25, 1.54, 12, 12); pg.translate(.42, -.68, 0); M.paper = mesh(pg, new THREE.MeshStandardMaterial({ map: M.pt.t, alphaTest: .5, side: 2, roughness: .9, emissive: '#ffffff', emissiveMap: M.pt.t, emissiveIntensity: .38 }), M.slip); M.pz = pg.attributes.position;
  M.root = root; M.body = b; return root;
}
function mouthDraw(o, rd = 1) {
  const g = M.mt.g; g.clearRect(0, 0, 256, 256); g.lineCap = 'round';
  if (o < .1) { g.strokeStyle = '#0a4f4b'; g.lineWidth = 13; g.beginPath(); g.arc(128, 96, 40, .45, Math.PI - .45); g.stroke(); }
  else { const w = (40 + 14 * o) * rd, h = 12 + 62 * o; g.save(); g.beginPath(); g.moveTo(128 - w, 108); g.quadraticCurveTo(128, 96, 128 + w, 108); g.bezierCurveTo(128 + w, 108 + h * 1.25, 128 - w, 108 + h * 1.25, 128 - w, 108); g.closePath(); g.fillStyle = '#35101c'; g.fill(); g.clip();
    g.fillStyle = '#f0626e'; g.beginPath(); g.ellipse(128, 112 + h * 1.0, w * .72, h * .5, 0, 0, 7); g.fill(); g.restore(); }
  M.mt.t.needsUpdate = true;
}
function slipDraw(a, b, red, count) {
  const g = M.pt.g; g.clearRect(0, 0, 520, 640); g.fillStyle = '#fbfaf4'; g.beginPath(); g.moveTo(0, 0); g.lineTo(520, 0); g.lineTo(520, 605); for (let i = 0; i <= 20; i++) g.lineTo(520 - i * 26, i % 2 ? 636 : 606); g.closePath(); g.fill();
  g.textAlign = 'center'; g.textBaseline = 'middle'; g.fillStyle = red ? '#e5484d' : '#12b3a6'; g.beginPath(); g.arc(260, 150, 92, 0, 7); g.fill(); g.strokeStyle = '#fff'; g.lineWidth = 26; g.lineCap = g.lineJoin = 'round'; g.beginPath();
  if (red) { g.moveTo(224, 114); g.lineTo(296, 186); g.moveTo(296, 114); g.lineTo(224, 186); } else { g.moveTo(216, 154); g.lineTo(248, 186); g.lineTo(306, 118); } g.stroke();
  const fit = (t, y, px, c) => { g.font = F(px); while (g.measureText(t).width > 460) g.font = F(--px); g.fillStyle = c; g.fillText(t, 260, y); };
  fit(a, 326, 100, '#161c30'); g.setLineDash([18, 14]); g.strokeStyle = '#a9a9a9'; g.lineWidth = 6; g.beginPath(); g.moveTo(40, 400); g.lineTo(480, 400); g.stroke(); g.setLineDash([]); fit(b, 495, 104, red ? '#d3262c' : '#0c8f7d'); M.pt.t.needsUpdate = true;
}
function book(w, h, d, col, x, y, z, ry, p) {
  const g = new THREE.Group(); g.position.set(x, y + h / 2, z); g.rotation.y = ry; p.add(g); const c = phys(col, { roughness: .55, clearcoat: .25 });
  const pg = mesh(new RoundedBoxGeometry(w - .12, h - .1, d - .12, 3, .03), new THREE.MeshStandardMaterial({ color: '#e9dcc0', roughness: .9 }), g, .04, 0, -.05);
  mesh(new RoundedBoxGeometry(w, .06, d, 3, .025), c, g, 0, h / 2 - .03, 0); mesh(new RoundedBoxGeometry(w, .06, d, 3, .025), c, g, 0, -h / 2 + .03, 0); mesh(new RoundedBoxGeometry(w, h, .1, 4, .045), c, g, 0, 0, d / 2 - .03);
  const gold = new THREE.MeshStandardMaterial({ color: '#d9a441', metalness: .7, roughness: .35 }); for (const k of [-.4, .4]) mesh(new THREE.BoxGeometry(.05, h * .99, .105), gold, g, w * k, 0, d / 2 - .026); return g;
}
function wood() {
  const { c, g, t } = canvasTex(1024, 1024); g.fillStyle = '#5b3320'; g.fillRect(0, 0, 1024, 1024); let s = 7; const r = () => (s = s * 16807 % 2147483647) / 2147483647;
  for (let i = 0; i < 900; i++) { const y = r() * 1024, a = r(); g.strokeStyle = a > .5 ? `rgba(30,14,8,${.05 + r() * .16})` : `rgba(150,92,56,${.03 + r() * .1})`; g.lineWidth = .6 + r() * 3; g.beginPath(); g.moveTo(0, y); g.bezierCurveTo(340, y + r() * 16 - 8, 680, y + r() * 16 - 8, 1024, y + r() * 8 - 4); g.stroke(); }
  t.wrapS = t.wrapT = THREE.RepeatWrapping; t.repeat.set(1.6, 2.4); return t;
}
window.init = async (bgUrl) => {
  R = new THREE.WebGLRenderer({ antialias: true, alpha: true, preserveDrawingBuffer: true }); R.shadowMap.enabled = true; R.shadowMap.type = THREE.PCFSoftShadowMap; R.toneMapping = THREE.ACESFilmicToneMapping; R.toneMappingExposure = 1.0; document.body.append(R.domElement);
  S = new THREE.Scene(); S.environment = new THREE.PMREMGenerator(R).fromScene(new RoomEnvironment(), .04).texture; S.environmentIntensity = .32; cam = new THREE.PerspectiveCamera(30, 9 / 16, .1, 100);
  const key = new THREE.SpotLight('#ffb067', 260, 0, .8, .7); key.position.set(-6, 7.5, 6); key.castShadow = true; key.shadow.mapSize.set(1024, 1024); key.shadow.bias = -.0006; key.shadow.normalBias = .03; key.shadow.radius = 6; S.add(key, key.target); set.key = key;
  const rim = new THREE.DirectionalLight('#4d86ff', 2.6); rim.position.set(6, 4, -4); S.add(rim); const fill = new THREE.DirectionalLight('#a9c4ff', .55); fill.position.set(3, 3, 8); S.add(fill);
  set.glow = new THREE.PointLight('#9db6ff', 0, 12); set.glow.position.set(0, 3.2, .4); S.add(set.glow);
  S.add(mascot());
  const w = set.world = new THREE.Group(); S.add(w); const tx = await new THREE.TextureLoader().loadAsync(bgUrl); tx.colorSpace = THREE.SRGBColorSpace;
  set.bg = mesh(new THREE.PlaneGeometry(9 * 1.7, 16 * 1.7), new THREE.MeshBasicMaterial({ map: tx, toneMapped: false }), w, 0, 4, -9); set.bg.castShadow = set.bg.receiveShadow = false;
  const desk = mesh(new RoundedBoxGeometry(22, .5, 18, 3, .08), phys('#ffffff', { map: wood(), roughness: .42, clearcoat: .35 }), w, 0, -.25, 4.8);
  const cols = ['#1f4f86', '#e8dfcf', '#8b1e2f', '#1e6b4a', '#c9772b', '#2a2f63'];
  set.stack = new THREE.Group(); w.add(set.stack); cols.forEach((c, i) => book(2.75 - (i % 2) * .16, .5, 2.3, c, (i % 3 - 1) * .07, i * .5, 0, (i % 2 ? 1 : -1) * .05 + i * .012, set.stack));
  set.side = new THREE.Group(); w.add(set.side); [3, 0, 4, 2, 5].forEach((c, i) => book(1.9, .42, 1.6, cols[c], (i % 2) * .08, i * .42, 0, .12 * (i % 2 ? 1 : -1), set.side)); set.side.position.set(-2.3, 0, -3);
  const mon = set.mon = new THREE.Group(); w.add(mon); mon.position.set(0, 0, -1.4); const blk = phys('#12141c', { roughness: .45 });
  mesh(new RoundedBoxGeometry(5.1, 3.2, .18, 4, .07), blk, mon, 0, 3.05, 0); mesh(new RoundedBoxGeometry(.5, 1.6, .16, 3, .05), blk, mon, 0, .85, -.12); mesh(new RoundedBoxGeometry(1.8, .1, 1, 3, .04), blk, mon, 0, .06, 0);
  set.scr = canvasTex(1536, 928); const sc = mesh(new THREE.PlaneGeometry(4.86, 2.94), new THREE.MeshBasicMaterial({ map: set.scr.t, toneMapped: false }), mon, 0, 3.05, .096); sc.castShadow = false;
  const kb = set.kb = new THREE.Group(); w.add(kb); kb.position.set(1.05, 0, 1.55); kb.rotation.y = -.06; mesh(new RoundedBoxGeometry(2.7, .14, 1.05, 3, .05), blk, kb, 0, .08, 0); const km = phys('#2b2f3d', { roughness: .5 }), kg = new RoundedBoxGeometry(.17, .08, .16, 2, .025);
  for (let r = 0; r < 5; r++) for (let c = 0; c < 13; c++) if (r < 4 || c < 3 || c > 8) mesh(kg, km, kb, -1.2 + c * .2, .18, -.4 + r * .2); mesh(new RoundedBoxGeometry(1.16, .08, .16, 2, .025), km, kb, 0, .18, .4);
};
const G = () => set.scr.g, text = (t, x, y, px, c, al = 'left', w = 900) => { const g = G(); g.font = F(px, w); g.textAlign = al; g.textBaseline = 'middle'; g.fillStyle = c; g.fillText(t, x, y); };
const box = (x, y, w, h, r, c, st) => { const g = G(); g.beginPath(); g.roundRect(x, y, w, h, r); if (c) { g.fillStyle = c; g.fill(); } if (st) { g.strokeStyle = st; g.lineWidth = 8; g.stroke(); } };
function screen(kind, on, k, w = [], v = -9) {                   // k = seconds since the shot's key words
  const g = G(), W = 1536, H = 928; g.fillStyle = '#05070d'; g.fillRect(0, 0, W, H); if (on > 0) { g.save(); const h = H * ss(on, 0, .22); g.beginPath(); g.rect(0, H / 2 - h / 2, W, h); g.clip(); g.fillStyle = '#f3f5ff'; g.fillRect(0, 0, W, H);
    if (kind === 'guess') {
      text('Аспан түсі…', 110, 150, 124, '#161c30'); [['көк', 92, '#12b3a6'], ['сұр', 6, '#8b93ad'], ['қызыл', 2, '#8b93ad']].forEach(([w, p, c], i) => { const a = pop((k - .1 - i * .16) / .3); if (k < .1 + i * .16) return; const y = 340 + i * 190, q = ss(k, .3 + i * .16, 1.2 + i * .1);
        box(110, y - 70, 1316, 140, 34, '#e2e6f5'); box(110, y - 70, Math.max(70, 1316 * p / 100 * q * .98), 140, 34, c); text(w, 160, y, 96 * a, p > 50 || i ? (p > 50 ? '#fff' : '#161c30') : '#161c30'); text(Math.round(p * q) + '%', 1380, y, 96 * a, p > 50 ? '#fff' : '#161c30', 'right'); });
      if (k > 1.35) box(96, 256, 1344, 168, 44, null, '#ff9f1c');
    } else if (kind === 'book') {
      text('Маған кітап ұсын', 1426, 110, 72, '#5a6382', 'right', 800); box(110, 190, 1316, 630, 50, '#ffffff'); g.save(); g.translate(330, 505); g.scale(pop(k / .3), pop(k / .3)); g.rotate(-.05); g.fillStyle = '#8b1e2f'; g.beginPath(); g.roundRect(-150, -225, 300, 450, 18); g.fill(); g.fillStyle = '#d9a441'; g.fillRect(-122, -225, 12, 450); g.textAlign = 'center'; g.font = F(130); g.fillText('?', 14, 20); g.restore();
      const tt = '«Көк түйенің арманы»', c1 = Math.floor(clamp(k / .8) * tt.length); g.font = F(80); text(tt.slice(0, 5).slice(0, c1), 560, 330, 92, '#161c30'); text(tt.slice(5).slice(0, Math.max(0, c1 - 5)), 560, 440, 92, '#161c30'); if (k > .8) { text('1987 жыл, 214 бет', 560, 570, 66, '#5a6382', 'left', 700); text('★★★★★', 560, 670, 72, '#ffb020'); }
      if (k > 1.55) { const a = 1 + 1.6 * (1 - ss(k, 1.55, 1.72)); g.save(); g.translate(800, 520); g.rotate(-.16); g.scale(a, a); g.globalAlpha = ss(k, 1.55, 1.66); g.fillStyle = 'rgba(255,244,244,.93)'; g.strokeStyle = '#d3262c'; g.lineWidth = 20; g.beginPath(); g.roundRect(-600, -120, 1200, 240, 34); g.fill(); g.stroke(); g.fillStyle = '#d3262c'; g.font = F(100); g.textAlign = 'center'; g.textBaseline = 'middle'; g.fillText('МҰНДАЙ КІТАП ЖОҚ', 0, 6); g.restore(); }
    } else if (kind === 'work') {                // one row fills up for every job that is named
      text('Менің тізімім', 110, 120, 88, '#161c30'); [['Мәтін жазу', 0, 1], ['Аудару', 2, 2], ['Кесте жасау', 3, 4]].forEach(([nm, i], r) => { const y = 310 + r * 215, a = w[i], q = ss(a, 0, .75); box(110, y - 82, 1316, 164, 40, '#e2e6f5'); if (q > 0) box(110, y - 82, Math.max(80, 1316 * q), 164, 40, '#12b3a6'); text(nm, 170, y, 98, q > .45 ? '#fff' : '#161c30');
        if (a > .7) { const z = pop((a - .7) / .25); g.save(); g.translate(1330, y); g.scale(z, z); g.fillStyle = '#fff'; g.beginPath(); g.arc(0, 0, 58, 0, 7); g.fill(); g.strokeStyle = '#12b3a6'; g.lineWidth = 17; g.lineCap = g.lineJoin = 'round'; g.beginPath(); g.moveTo(-26, 2); g.lineTo(-7, 22); g.lineTo(28, -20); g.stroke(); g.restore(); } });
    } else if (kind === 'voice') {               // one voice is copied into a second, false one
      const wave = (y, c, q, sh) => { for (let i = 0; i < 44; i++) { if (i / 44 > q) break; const h = 24 + 120 * Math.abs(Math.sin(i * 1.7 + sh) * Math.sin(i * .43 + 1)) * (.75 + .25 * Math.sin(k * 9 + i)); box(130 + i * 29, y - h / 2, 17, h, 8, c); } };
      box(80, 60, 1376, 350, 50, '#fff'); text('Анамның даусы', 130, 130, 76, '#161c30'); wave(280, '#12b3a6', ss(k, 0, .9), 0);
      if (k > 1.1) { const a = pop((k - 1.1) / .3); g.save(); g.translate(768, 680); g.scale(a, a); g.translate(-768, -680); box(80, 505, 1376, 350, 50, '#fff', '#d3262c'); text('AI көшірмесі', 130, 575, 76, '#d3262c'); wave(725, '#e5484d', ss(k, 1.3, 2.2), 0); g.restore(); }
      if (k > 2.2) { const a = pop((k - 2.2) / .25); g.save(); g.translate(1210, 575); g.scale(a, a); box(-190, -58, 380, 116, 30, '#d3262c'); text('ЖАЛҒАН', 0, 4, 72, '#fff', 'center'); g.restore(); }
    } else if (kind === 'call') {                 // hang up, then dial the number you know
      const two = v > 0, a = two ? pop(v / .3) : 1, c = two ? '#12b3a6' : '#e5484d', dn = !two && k > .5; g.save(); g.translate(768, 464); g.scale(a, a); g.translate(-768, -464); box(90, 70, 1356, 790, 60, '#fff');
      g.fillStyle = two ? '#c9f1ec' : '#e2e6f5'; g.beginPath(); g.arc(330, 330, 150, 0, 7); g.fill(); text(two ? 'А' : '?', 330, 340, 170, two ? '#0c8f7d' : '#5a6382', 'center'); text(two ? 'Анам' : 'Бөтен нөмір', 540, 270, 118, '#161c30'); text(two ? 'Өзіңіз қоңырау шалыңыз' : dn ? 'Қоңырау аяқталды' : 'Қоңырау келді…', 540, 400, two ? 62 : 72, two ? '#0c8f7d' : dn ? '#d3262c' : '#5a6382', 'left', 800);
      const r = 105 * (dn ? .92 : 1 + .06 * Math.sin(k * 11)); if (two) for (let i = 0; i < 3; i++) { const q = (v * .9 + i / 3) % 1; g.globalAlpha = .35 * (1 - q); g.fillStyle = c; g.beginPath(); g.arc(768, 680, 105 + 130 * q, 0, 7); g.fill(); g.globalAlpha = 1; }
      g.fillStyle = c; g.beginPath(); g.arc(768, 680, r, 0, 7); g.fill(); g.save(); g.translate(768, two ? 684 : 696); g.rotate(two ? -2.3 : 0); g.strokeStyle = '#fff'; g.lineCap = 'butt'; g.lineWidth = 26; g.beginPath(); g.arc(0, 42, 62, Math.PI * 1.15, Math.PI * 1.85); g.stroke(); g.fillStyle = '#fff'; for (const z of [-1, 1]) { g.save(); g.translate(56 * z, 16); g.rotate(.45 * z); g.beginPath(); g.roundRect(-21, -20, 42, 42, 9); g.fill(); g.restore(); } g.restore(); g.restore();
    } else if (kind === 'lock') {                 // family password shuts the lock, then the SMS code is hidden
      if (v < 0) { const sh = 1 - pop((k - 1.2) / .3), c = k > 1.2 ? '#12b3a6' : '#8b93ad'; g.save(); g.translate(400, 450 - 70 * sh); g.strokeStyle = c; g.lineWidth = 48; g.beginPath(); g.moveTo(-115, 60); g.lineTo(-115, -110); g.arc(0, -110, 115, Math.PI, 0); g.lineTo(115, sh > .4 ? -60 : 60); g.stroke(); g.restore(); box(210, 460, 380, 310, 56, c); g.fillStyle = '#fff'; g.beginPath(); g.arc(400, 590, 40, 0, 7); g.fill(); g.fillRect(384, 600, 32, 85);
        text('Отбасылық', 690, 330, 98, '#161c30'); text('құпия сөз', 690, 445, 98, '#161c30'); box(690, 545, 710, 165, 40, '#fff', c); for (let i = 0; i < 6; i++) if (k > .25 + i * .15) { g.fillStyle = '#161c30'; g.beginPath(); g.arc(775 + i * 108, 628, 27, 0, 7); g.fill(); }
      } else { const a = pop(v / .25); g.save(); g.translate(768, 464); g.scale(a, a); box(-640, -330, 1280, 400, 60, '#fff'); text('SMS', -570, -245, 72, '#5a6382', 'left', 800); text('Растау коды:', -570, -110, 100, '#161c30'); box(150, -185, 420, 150, 34, v > .7 ? '#161c30' : '#e2e6f5'); text(v > .7 ? '••••' : '4821', 360, -106, 110, v > .7 ? '#fff' : '#161c30', 'center');
        if (v > .8) { const z = 1 + 1.4 * (1 - ss(v, .8, .98)); g.translate(0, 210); g.rotate(-.05); g.scale(z, z); box(-560, -105, 1120, 210, 34, '#fff4f4'); g.strokeStyle = '#d3262c'; g.lineWidth = 18; g.stroke(); text('ЕШКІМГЕ АЙТПА!', 0, 6, 108, '#d3262c', 'center'); } g.restore(); }
    } else if (kind === 'try') {
      const q = 'Клиентке хат жазып бер', c = Math.floor(clamp(k / 1.2) * q.length), v = w[5] ?? -9; box(250, 80, 1190, 160, 60, '#12b3a6'); text(q.slice(0, c), 310, 162, 78, '#fff'); if (k > 1.4) { box(96, 300, 1180, 540, 50, '#fff'); [980, 1040, 860, 1010, 620].forEach((L, i) => { const z = ss(k, 1.5 + i * .22, 1.8 + i * .22); if (z > 0) box(160, 360 + i * 88, L * z, 40, 20, i === 2 && v > .1 ? '#ffcf8a' : '#cfd5ea'); }); }
      if (v > .1) { const a = 1 + 1.4 * (1 - ss(v, .1, .28)); g.save(); g.translate(800, 590); g.rotate(-.12); g.scale(a, a); g.fillStyle = 'rgba(255,248,236,.95)'; g.strokeStyle = '#ff8a00'; g.lineWidth = 20; g.beginPath(); g.roundRect(-520, -115, 1040, 230, 34); g.fill(); g.stroke(); g.fillStyle = '#e67400'; g.font = F(112); g.textAlign = 'center'; g.textBaseline = 'middle'; g.fillText('ӨЗІҢ ТЕКСЕР!', 0, 6); g.restore(); }
    } else {
      const q = 'Қай жеріне сенімді емессің?', c = Math.floor(clamp((k + .1) / 1.1) * q.length); box(330, 90, 1110, 250, 60, '#12b3a6'); text(q.slice(0, 11).slice(0, c), 390, 165, 92, '#fff'); text(q.slice(11).slice(0, Math.max(0, c - 11)), 390, 265, 92, '#fff');
      if (k > 1.5) { const a = pop((k - 1.5) / .3); g.save(); g.translate(96, 640); g.scale(a, a); box(0, -220, 1130, 440, 60, '#fff'); text('Мына жерін тексер:', 60, -130, 80, '#161c30'); [['жылы', 0], ['авторы', 1], ['саны', 2]].forEach(([w, i]) => { if (k < 1.9 + i * .28) return; const y = -20 + i * 88; g.fillStyle = '#ff9f1c'; g.beginPath(); g.arc(95, y, 30, 0, 7); g.fill(); text('!', 95, y + 2, 48, '#fff', 'center'); text(w, 155, y, 76, '#161c30'); }); g.restore(); }
    } g.restore(); }
  set.scr.t.needsUpdate = true; set.glow.intensity = on > .1 ? 16 : 0;
}
const look = (x, y, z, tx, ty, tz, fov) => { cam.fov = fov; cam.position.set(x, y, z); cam.lookAt(tx, ty, tz); cam.updateProjectionMatrix(); };
// s: {w,h,shot,t,age,o,beat,blink,slip:[a,b,red,age],drop,on,kind,k,listen,wave}
window.draw = (s) => {
  if (s.panel) { screen(s.kind, 1, s.k, s.words, s.second); return set.scr.c.toDataURL('image/jpeg', .94); }   // only the drawing on the screen
  const { t, age, o, beat } = s, base = s.shot === 'perch', scr = s.shot === 'screen'; R.setSize(s.w, s.h, false); cam.aspect = s.w / s.h; set.world.visible = !base; set.stack.visible = s.shot === 'mascot'; set.side.visible = set.mon.visible = set.kb.visible = scr; R.setClearColor(0, 0);
  let px = 0, py = 0, pz = 0, sq = .02 * n(t, 2.6) - .05 * beat, lean = 3 * n(t, 1.4) + 9 * n(t, 3.6, 1) * beat, turn = .1 * n(t, .9), hop = Math.abs(Math.sin(t * 6.2)) * .22 * beat;
  let la = -.55 - .15 * n(t, 2) - beat * (.7 + .8 * n(t, 5.1)), ra = .55 + .15 * n(t, 2.2, 1) + beat * (.7 + .8 * n(t, 4.7, 2));
  if (base) { look(0, 1.5, 9.4, 0, 1.13, 0, 19); turn = -.42 + .08 * n(t, .8); if (s.wave) { ra = 2.5 + .5 * Math.sin(t * 13); lean += 4; turn = -.1; } }
  if (!scr) set.glow.intensity = 0;
  if (s.shot === 'mascot') {
    py = 3.0; pz = .35; ra = 1.12 + .12 * n(t, 2.4) + .3 * beat * n(t, 5); turn = -.1 + .1 * n(t, 1); if (s.drop) { const j = clamp(age / .5); hop += .3 * Math.sin(j * Math.PI); if (j < 1) { la = -2.4; ra = 2.0; } else sq -= .16 * Math.exp(-(age - .5) * 8) * Math.cos((age - .5) * 20); }
    const z = 14.6 - .3 * age; look(.95 + .1 * n(t, .7), 4.7 + .05 * n(t, .8, 2), z, .74, 4.1, 0, 30); set.bg.position.set(0, 5.4, -9);
  }
  if (scr) {
    const j = s.jump ? clamp((age - .05) / .5) : 1, land = age - .55; px = -1.35 - 3.6 * (1 - j); pz = 1.75; hop += 3.1 * (1 - j) + 1.7 * Math.sin(j * Math.PI); if (s.jump && land > 0 && land < .4) sq -= .22 * Math.exp(-land * 9) * Math.cos(land * 22); if (j < 1) { lean = -22 * (1 - j) - 8; la = -2.3; ra = 2.3; }
    turn += .22; ra += .55 + .5 * ss(s.k, -.2, .2) * (1 - ss(s.k, 1.2, 1.6)); const p = s.push || 0; look(.1 + .08 * n(t, .6), 3.9 + .1 * p, 17.6 - .5 * p - .06 * age, .02, 2.5 + .15 * p, 0, 30); set.bg.position.set(0, 4.2, -9); screen(s.kind, s.on, s.k, s.words, s.second);
  }
  set.key.target.position.set(px, py + 1, pz); set.key.position.set(-6, 7.5 + py, 6 + pz);
  const r = M.root; r.position.set(px, py + hop, pz); r.rotation.y = turn; r.scale.setScalar(scr ? .92 : 1); M.body.scale.set(1 - sq * .6, 1 + sq, 1 - sq * .6); M.body.position.y = 1.12 + .03 * n(t, 2.6); M.body.rotation.z = -lean * Math.PI / 180; M.body.rotation.x = .04 + .1 * beat * n(t, 4);
  const op = Math.max(0, 1 - s.blink); M.eyes.forEach((e, i) => { e.visible = op > .12; e.scale.y = Math.max(.1, op) * (1 + .1 * beat); e.position.x = .31 * (i ? 1 : -1) + .025 * n(t, .7); }); M.lids.forEach(l => l.visible = op <= .12);
  M.brows.forEach((l, i) => { l.position.y = .55 + .1 * beat + .02 * n(t, 1.1); l.rotation.z = Math.PI / 2 + (i ? -1 : 1) * (.18 * n(t, 1.3) + .1); });
  M.arms[0].rotation.z = la; M.arms[1].rotation.z = ra; M.arms[0].rotation.x = -.3; M.arms[1].rotation.x = -.35; M.feet.forEach((f, i) => { f.rotation.x = hop * 1.2; f.position.x = .34 * (i ? 1 : -1); });
  M.star.rotation.z = .25 * n(t, 2.1); M.star.scale.setScalar(1 + .12 * n(t, 3.3) + .15 * beat); mouthDraw(s.o, s.rd);
  M.slip.visible = !!s.slip; if (s.slip) { const [a, b, red, sa] = s.slip; slipDraw(a, b, red); const sw = .3 * Math.exp(-sa * 3) * Math.cos(sa * 11) + .05 * n(t, 2.7); M.slip.rotation.set(.35, 0, -ra + sw); M.slip.scale.setScalar(.6 + .4 * pop(sa / .25)); for (let i = 0; i < M.pz.count; i++) M.pz.setZ(i, .06 * Math.sin(M.pz.getY(i) * 2.4 + t * 4)); M.pz.needsUpdate = true; }
  R.render(S, cam); return R.domElement.toDataURL(base ? 'image/png' : 'image/jpeg', .94);
};
