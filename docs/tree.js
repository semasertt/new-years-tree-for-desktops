// The desktop app's 3D tree, drawn live on a canvas.
// Axes: x right, y up, z towards the viewer. The tree is 1 unit tall.
(() => {
const { PI, sin, cos, sqrt, min, max, hypot, floor } = Math, TAU = PI * 2, GOLDEN = 2.39996;
const TILT = 11 * PI / 180, CT = cos(TILT), ST = sin(TILT);

function random(seed) {                       // small seeded generator
  return () => { seed = seed + 0x6D2B79F5 | 0; let t = Math.imul(seed ^ seed >>> 15, 1 | seed);
    t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296; };
}
const rnd = random(7), uni = (a, b) => a + (b - a) * rnd();
const gauss = () => sqrt(-2 * Math.log(rnd() + 1e-9)) * cos(TAU * rnd());
const reach = t => (.37 * (1 - t) ** .9 + .012) * (1.10 - .24 * ((t * 6.5) % 1));

// ---- needles as a point cloud
const BRANCHES = 2100, NEEDLES = 14, DOTS = 6, CORE = 26000;
const COUNT = BRANCHES * NEEDLES * DOTS + CORE;
const NP = new Float32Array(COUNT * 3), NC = new Float32Array(COUNT * 3);
const traits = new Float32Array(BRANCHES * NEEDLES * 3);    // per needle: brightness, place on the branch, chance of snow
let P = NP, C = NC, count = COUNT, style = 'classic';
{
  let n = 0, w = 0;
  const dot = (x, y, z) => { NP[n++] = x; NP[n++] = y; NP[n++] = z; };
  for (let i = 0; i < CORE; i++) {
    const t = 1 - sqrt(rnd()), a = rnd() * TAU, r = reach(t) * .62;
    dot(cos(a) * r, .11 + .80 * t, sin(a) * r);
  }
  for (let i = 0; i < BRANCHES; i++) {
    const t = 1 - sqrt(rnd()), a = i * GOLDEN, len = reach(t) * uni(.85, 1.08), ca = cos(a), sa = sin(a);
    for (let j = 0; j < NEEDLES; j++) {
      const k = uni(.35, 1), dx = gauss() * .017, dy = gauss() * .017, dz = gauss() * .017;
      const y = .13 + .80 * t - .16 * len * k * k;
      traits[w++] = min(1, ((k - .35) / .65) ** 1.5 * uni(.6, 1.15)); traits[w++] = k; traits[w++] = rnd();
      for (let d = 0; d < DOTS; d++) {
        const u = d / (DOTS - 1), r = len * k + u * .014;
        dot(ca * r + dx * u, y + dy * u, sa * r + dz * u);
      }
    }
  }
}
// Tree styles: dark and bright needle color, core color, snow on a needle at k
const STYLES = {
  classic: [[9, 50, 24], [75, 196, 74], [8, 40, 20], k => .07 * k * 1.5],
  snowy: [[12, 54, 32], [80, 176, 98], [8, 40, 24], k => .85 * k ** 2.2],
  white: [[128, 146, 176], [246, 249, 255], [96, 112, 142], () => 0],
  midnight: [[10, 26, 74], [82, 138, 242], [8, 18, 48], k => .15 * k],
  lights: null,                              // no needles, only strings of light
};
let strings;
function lightStrings() {
  const N = 2 * 26000 + 5000, p = new Float32Array(N * 3), c = new Float32Array(N * 3); let n = 0;
  for (const [turn, color, amount] of [[0, [255, 214, 120], 26000], [.5, [255, 240, 205], 26000], [null, [255, 226, 160], 5000]])
    for (let i = 0; i < amount; i++) {
      const t = 1 - sqrt(rnd()), loose = turn === null, a = loose ? rnd() * TAU : (t * 7.5 + turn) * TAU;
      const r = (.36 * (1 - t) ** .95 + .008) * (loose ? uni(.3, 1.04) : 1), l = uni(.72, 1);
      p.set([cos(a) * r + gauss() * .0028, .10 + .83 * t + gauss() * .0028, sin(a) * r + gauss() * .0028], n);
      c.set([color[0] * l, color[1] * l, color[2] * l], n); n += 3;
    }
  return [p, c, N];
}
function setStyle(name) {
  style = name;
  if (!STYLES[name]) { [P, C, count] = strings || (strings = lightStrings()); return; }
  P = NP; C = NC; count = COUNT;
  const [dark, bright, core, snow] = STYLES[name]; let n = 0;
  while (n < CORE * 3) { C[n++] = core[0]; C[n++] = core[1]; C[n++] = core[2]; }
  for (let w = 0; w < traits.length; w += 3) {
    const l = traits[w], q = traits[w + 2] < snow(traits[w + 1]) ? [226, 238, 250] : dark.map((v, i) => v + (bright[i] - v) * l);
    for (let d = 0; d < DOTS; d++) { C[n++] = q[0]; C[n++] = q[1]; C[n++] = q[2]; }
  }
}
setStyle('classic');

// ---- ornaments
const COLORS = ['#ff4d4d', '#ffd24d', '#4dc3ff', '#ff7ad9', '#7dff8a'];
const items = [];
for (let i = 0; i < 120; i++) {
  const t = 1 - .95 * sqrt(1 - (i + .5) / 120 * .985), r = reach(t), a = i * GOLDEN + uni(-.2, .2);
  let type = i % 3 ? 'light' : 'ball';
  if (i < 106) type = { 4: 'cookie', 8: 'bow' }[i % 10] || type;
  items.push({ x: cos(a) * r, y: .13 + .80 * t - .16 * r + uni(-.01, .01), z: sin(a) * r, type, i,
    color: type === 'cookie' ? '#e63946' : type === 'bow' ? '#e11d2e' : COLORS[floor(rnd() * 5)] });
}
const gifts = [[.3, .27, .105, .10, '#d62839', '#ffe08a'], [1.15, .30, .085, .075, '#2f6fde', '#f4f6ff'],
  [2.75, .27, .10, .12, '#f29f05', '#c1121f'], [3.6, .28, .11, .085, '#7b3fe4', '#ffd6f5'],
  [4.4, .27, .09, .11, '#12a594', '#fff1b8'], [5.3, .28, .105, .085, '#e64593', '#ffffff']];
// Color themes: ornaments, bows, skirt, gift boxes, gift ribbons
const THEMES = {
  colorful: [COLORS, '#e11d2e', '#c1121f', gifts.map(q => q[4]), gifts.map(q => q[5])],
  red: [['#d90429', '#ffc53d', '#ef233c', '#ffe3a3'], '#c1121f', '#a30f1c', ['#c1121f', '#e0a526', '#8f0d18', '#f1d08a', '#c1121f', '#e0a526'], ['#ffe08a', '#a30f1c']],
  ice: [['#9bdcff', '#ffffff', '#4aa8ff', '#cfe9ff'], '#5bb5f5', '#24589c', ['#2f7fd6', '#dcefff', '#5bb5f5', '#24589c', '#a9d8fa', '#3d6fb8'], ['#ffffff', '#5bb5f5']],
  gold: [['#ffcf5c', '#fff6e0', '#f0b429', '#ffe7a8'], '#e0a526', '#f3e7cf', ['#e0a526', '#fff3d6', '#c98f1b', '#f7dfa5', '#e0a526', '#fff3d6'], ['#fffaf0', '#e0a526']],
  candy: [['#ff8fc4', '#ffffff', '#ff5fa2', '#c9a7ff'], '#ff6fb5', '#e0508f', ['#ff6fb5', '#b48cff', '#ffc2de', '#ff8fa3', '#9ad8ff', '#ff6fb5'], ['#ffffff']],
};
let cloth = '#c1121f';
function setTheme(name) {
  const [set, bows, skirt, boxes, ribbons] = THEMES[name], pick = random(11);
  cloth = skirt;
  for (const q of items) { const c = set[floor(pick() * set.length)]; q.color = q.type === 'bow' ? bows : q.type === 'cookie' ? set[0] : c; }
  gifts.forEach((q, i) => { q[4] = boxes[i]; q[5] = ribbons[i % ribbons.length]; });
}
const BEAR = 1.95;
const sparks = Array.from({ length: 16 }, () => [uni(.03, .97), uni(.03, .8), uni(0, 6), uni(.010, .020)]);

const rgb = {};
const parse = h => rgb[h] || (rgb[h] = [1, 3, 5].map(i => parseInt(h.slice(i, i + 2), 16)));
const css = (c, a = 1) => `rgba(${c[0] | 0},${c[1] | 0},${c[2] | 0},${a})`;
const lift = (h, k) => css(parse(h).map(v => v + (255 - v) * k));
const dim = (h, k) => css(parse(h).map(v => v * k));

window.createTree = canvas => {
  const g = canvas.getContext('2d'), layer = document.createElement('canvas'), lg = layer.getContext('2d');
  let W, H, S, image, pixels, depth, pt = [0, 0, 0];

  function resize(cssWidth) {
    const ratio = max(2, min(3, window.devicePixelRatio || 1));
    W = canvas.width = layer.width = Math.round(min(1150, cssWidth * ratio));
    H = canvas.height = layer.height = Math.round(W * 1.18 / 1.08);
    S = W / 1.08; image = lg.createImageData(W, H);
    pixels = new Uint32Array(image.data.buffer); depth = new Float32Array(W * H);
  }
  function project(x, y, z, ca, sa) {
    const x1 = x * ca + z * sa, z1 = z * ca - x * sa, y2 = y * CT - z1 * ST, z2 = y * ST + z1 * CT, k = 1 + z2 * .22;
    return [W / 2 + x1 * k * S, H - S * (.105 + y2 * k * .98), z2];
  }
  function needles(ca, sa) {
    pixels.fill(0); depth.fill(-9);
    const size = W > 900 ? 2 : 1, hw = W / 2, base = H - S * .105;
    const lit = style === 'lights';
    for (let q = 0; q < count * 3; q += 3) {
      const x = P[q], y = P[q + 1], z = P[q + 2], x1 = x * ca + z * sa, z1 = z * ca - x * sa;
      const z2 = y * ST + z1 * CT, k = 1 + z2 * .22;
      const px = hw + x1 * k * S | 0, py = base - (y * CT - z1 * ST) * k * .98 * S | 0;
      if (px < 0 || py < 0 || px >= W - size || py >= H - size) continue;
      const at = py * W + px;
      let l = .84 + z2 - x1 * .5; l = lit ? min(1.05, max(.45, .85 + z2 * .6)) : l < .34 ? .34 : l > 1.32 ? 1.32 : l;
      const r = min(255, C[q] * l), gr = min(255, C[q + 1] * l), b = min(255, C[q + 2] * l);
      const v = 0xFF000000 | b << 16 | gr << 8 | r;
      for (let j = 0; j <= size - 1; j++) for (let i = 0; i <= size - 1; i++) {
        const o = at + j * W + i; if (z2 > depth[o]) { depth[o] = z2; pixels[o] = v; }
      }
    }
    lg.putImageData(image, 0, 0);
  }

  const circle = (x, y, r) => { g.beginPath(); g.arc(x, y, r, 0, TAU); g.fill(); };
  const poly = p => { g.beginPath(); p.forEach((q, i) => i ? g.lineTo(q[0], q[1]) : g.moveTo(q[0], q[1])); g.closePath(); };
  function ball(x, y, r, color, matte) {
    const f = g.createRadialGradient(x - r * .35, y - r * .4, 0, x - r * .35, y - r * .4, r * 1.5);
    f.addColorStop(0, lift(color, matte ? .28 : .8)); f.addColorStop(.35, color); f.addColorStop(1, dim(color, .36));
    g.fillStyle = f; circle(x, y, r);
  }
  function glow(x, y, r, color, a) {
    const c = parse(color), f = g.createRadialGradient(x, y, 0, x, y, r);
    f.addColorStop(0, css(c, min(1, .8 * a))); f.addColorStop(.45, css(c, .2 * a)); f.addColorStop(1, css(c, 0));
    g.fillStyle = f; circle(x, y, r);
  }
  function skirt(ca, sa) {
    const ring = (r, w) => Array.from({ length: 168 }, (_, i) => { const f = TAU * i / 168, q = r + w * cos(f * 14);
      return project(cos(f) * q, 0, sin(f) * q, ca, sa); });
    const edge = ring(.425, .014), mid = project(0, .02, 0, ca, sa);
    g.lineJoin = 'round'; g.save(); g.translate(0, S * .007); poly(edge); g.lineWidth = S * .036; g.strokeStyle = '#c9d5e3'; g.stroke(); g.restore();
    poly(edge); g.lineWidth = S * .028; g.strokeStyle = '#fff'; g.stroke();
    const f = g.createRadialGradient(mid[0], mid[1], 0, mid[0], mid[1], S * .46);
    f.addColorStop(0, dim(cloth, .65)); f.addColorStop(1, lift(cloth, .05)); g.fillStyle = f; g.fill();
    g.fillStyle = css(parse(cloth).map(v => v * .45), .42);
    for (let i = 0; i < 14; i++) { poly([mid, edge[(i * 12 + 4) % 168], edge[(i * 12 + 6) % 168], edge[(i * 12 + 8) % 168]]); g.fill(); }
    poly(ring(.375, .012)); g.lineWidth = max(1, S * .0045); g.strokeStyle = '#f3cd78'; g.stroke();
  }
  function gift([at, far, w, h, color, ribbon], ca, sa) {
    const mx = cos(at) * far, mz = sin(at) * far, e = w / 2, c = cos(at * 1.7), s = sin(at * 1.7);
    const p = (u, y, v) => project(mx + (u * c - v * s) * e, y * h, mz + (u * s + v * c) * e, ca, sa);
    const face = (f, l) => { for (const [a, b, col] of [[-1, 1, color], [-.17, .17, ribbon]]) {
      g.fillStyle = dim(col, l); poly([f(a, 0), f(b, 0), f(b, 1), f(a, 1)]); g.fill(); } };
    for (const [nu, nv, f] of [[0, 1, (u, v) => p(u, v, 1)], [0, -1, (u, v) => p(-u, v, -1)], [1, 0, (u, v) => p(1, v, -u)], [-1, 0, (u, v) => p(-1, v, u)]]) {
      const nx = nu * c - nv * s, nz = nu * s + nv * c, ex = nx * ca + nz * sa, ez = nz * ca - nx * sa;
      if (ez > 0) face(f, min(1, .55 + .35 * ez - .25 * ex));
    }
    face((u, v) => p(u, 1, v * 2 - 1), 1);
    g.fillStyle = ribbon; poly([p(-1, 1, -.17), p(1, 1, -.17), p(1, 1, .17), p(-1, 1, .17)]); g.fill();
    const m = p(0, 1, 0), b = S * w * .25; g.strokeStyle = dim(ribbon, .72); g.lineWidth = max(1, S * .0022);
    for (const d of [-1, 1]) { g.beginPath(); g.moveTo(m[0], m[1]); g.bezierCurveTo(m[0] + d * b * .6, m[1] - b * 1.5, m[0] + d * b * 2, m[1] - b * .9, m[0], m[1]); g.fill(); g.stroke(); }
    circle(m[0], m[1], b * .28); g.stroke();
  }
  function bear(ca, sa) {
    const c = cos(BEAR), s = sin(BEAR), B = '#b5763a', K = '#e8c08c', D = '#1d1310', R = '#d62839';
    [[0, .055, 0, .05, B], [0, .055, .022, .034, K], [0, .132, .005, .041, B], [-.032, .168, 0, .016, B], [.032, .168, 0, .016, B],
     [-.032, .168, .008, .01, K], [.032, .168, .008, .01, K], [0, .121, .036, .018, K], [0, .127, .053, .006, D],
     [-.015, .142, .04, .0052, D], [.015, .142, .04, .0052, D], [-.05, .078, .012, .018, B], [.05, .078, .012, .018, B],
     [-.032, .018, .035, .021, B], [.032, .018, .035, .021, B], [-.032, .019, .052, .011, K], [.032, .019, .052, .011, K],
     [-.013, .094, .04, .009, R], [.013, .094, .04, .009, R]].map(([w, y, f, r, col]) => {
      const d = .31 + f; return [...project(c * d - s * w, y, s * d + c * w, ca, sa), r * S, col];
    }).sort((a, b) => a[2] - b[2]).forEach(q => ball(q[0], q[1], q[3], q[4], true));
  }
  function bow(color) {
    const b = S * .036; g.strokeStyle = dim(color, .55); g.lineWidth = max(.8, b * .06); g.lineJoin = 'round';
    for (const d of [-1, 1]) {
      g.fillStyle = dim(color, .8); poly([[0, 0], [d * b * .55, b * 1.25], [d * b * .75, b * .98], [d * b * 1.05, b * 1.05]]); g.fill(); g.stroke();
      g.beginPath(); g.moveTo(0, 0); g.bezierCurveTo(d * b * .5, -b * .95, d * b * 1.35, -b * .85, d * b * 1.2, 0);
      g.bezierCurveTo(d * b * 1.3, b * .6, d * b * .5, b * .45, 0, 0);
      const f = g.createLinearGradient(0, -b * .8, 0, b * .5); f.addColorStop(0, lift(color, .22)); f.addColorStop(1, dim(color, .85));
      g.fillStyle = f; g.fill(); g.stroke();
      g.fillStyle = dim(color, .55); g.beginPath(); g.ellipse(d * b * .78, -b * .1, b * .2, b * .24, 0, 0, TAU); g.fill();
    }
    g.fillStyle = lift(color, .18); g.beginPath(); g.ellipse(0, 0, b * .27, b * .3, 0, 0, TAU); g.fill(); g.stroke();
  }
  function cookie(color) {
    const b = S * .046, line = (x1, y1, x2, y2) => { g.beginPath(); g.moveTo(x1 * b, y1 * b); g.lineTo(x2 * b, y2 * b); g.stroke(); };
    g.lineCap = 'round';
    for (const [tone, w] of [['#6f3d17', .5], ['#c27a3a', .38]]) {
      g.strokeStyle = g.fillStyle = tone; g.lineWidth = b * w;
      line(-.55, -.02, .55, -.02); line(0, 0, -.32, .78); line(0, 0, .32, .78); line(0, 0, 0, .3); circle(0, -b * .55, b * (.36 + w * .2));
    }
    g.strokeStyle = g.fillStyle = '#fffaf0'; g.lineWidth = max(1, b * .085);
    for (const d of [-1, 1]) { line(d * .55, -.17, d * .55, .13); line(d * .16, .76, d * .44, .64); circle(d * b * .15, -b * .64, b * .065); }
    g.beginPath(); g.arc(0, -b * .55, b * .2, .35, PI - .35); g.stroke();
    g.fillStyle = color; circle(0, -b * .02, b * .1); circle(0, b * .26, b * .1);
  }
  function star(ca, sa, t) {
    const [cx, cy] = project(0, .945, 0, ca, sa), R = S * .066;
    glow(cx, cy, R * 1.75, '#ffd84d', .75 + .25 * sin(t * 1.5));
    for (const side of [1, -1]) for (let i = 0; i < 10; i++) {
      const corner = j => { const r = j % 2 ? R * .43 : R; return [sin(j * PI / 5) * r, -cos(j * PI / 5) * r, 0]; };
      const q = [corner(i), corner(i + 1), [0, 0, side * R * .32]].map(([x, y, z]) => [x * ca + z * sa, y, z * ca - x * sa]);
      const a = q[1].map((v, k) => v - q[0][k]), b = q[2].map((v, k) => v - q[0][k]);
      let m = [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]]; const l = hypot(...m) || 1;
      m = m.map(v => v * side / l); if (m[2] <= 0) continue;
      const f = max(0, -.45 * m[0] - .55 * m[1] + .7 * m[2]);
      g.fillStyle = g.strokeStyle = `rgb(255,${150 + 85 * f | 0},${25 + 120 * f * f | 0})`; g.lineWidth = .6;
      poly(q.map(v => [cx + v[0], cy + v[1]])); g.fill(); g.stroke();
    }
  }

  function draw(angle, t) {
    const ca = cos(angle), sa = sin(angle); g.globalAlpha = 1; g.clearRect(0, 0, W, H);
    skirt(ca, sa);
    const [bx, by] = project(0, 0, 0, ca, sa), f = g.createLinearGradient(bx - S * .032, 0, bx + S * .032, 0);
    f.addColorStop(0, '#7a4d2e'); f.addColorStop(1, '#3b2212'); g.fillStyle = f; if (style !== 'lights') g.fillRect(bx - S * .032, by - S * .2, S * .064, S * .21);
    const ground = gifts.map(q => [project(cos(q[0]) * q[1], 0, sin(q[0]) * q[1], ca, sa)[2], () => gift(q, ca, sa)]);
    ground.push([project(cos(BEAR) * .31, 0, sin(BEAR) * .31, ca, sa)[2], () => bear(ca, sa)]); ground.sort((a, b) => a[0] - b[0]);
    for (const [z, paint] of ground) if (z < 0) paint();
    needles(ca, sa); g.drawImage(layer, 0, 0);
    items.map(q => [project(q.x, q.y, q.z, ca, sa), q]).filter(q => q[0][2] > -.05)
      .sort((a, b) => (a[1].type === 'cookie' || a[1].type === 'bow') - (b[1].type === 'cookie' || b[1].type === 'bow') || a[0][2] - b[0][2])
      .forEach(([[x, y, z], q]) => {
        const front = z - (H - y) / S * .19 + .04, show = min(1, max(0, front / .07)); if (show <= 0) return;
        g.globalAlpha = show;
        if (q.type === 'ball') ball(x, y, S * .0165, q.color);
        else if (q.type === 'light') {
          const p = (.35 + .65 * (sin(t * 2.4 + q.i * 1.9) * .5 + .5)) * show;
          glow(x, y, S * .026, q.color, p); g.fillStyle = lift(q.color, .35 + .5 * p); circle(x, y, S * .0074);
        } else {
          g.save(); g.translate(x, y); g.rotate(8 * PI / 180 * sin(q.i));
          g.scale(max(.4, min(1, front / max(.05, hypot(q.x, q.z)) + .35)), 1); (q.type === 'bow' ? bow : cookie)(q.color); g.restore();
        }
        g.globalAlpha = 1;
      });
    for (const [z, paint] of ground) if (z >= 0) paint();
    star(ca, sa, t);
    for (const [x, y, phase, size] of sparks) {
      const p = max(0, sin(t * 1.4 + phase)) ** 3; if (p < .05) continue; const r = size * S * p;
      g.fillStyle = `rgba(225,240,255,${.9 * p})`;
      poly(Array.from({ length: 8 }, (_, i) => [x * W + sin(i * PI / 4) * (i % 2 ? r * .2 : r), y * H - cos(i * PI / 4) * (i % 2 ? r * .2 : r)])); g.fill();
    }
  }
  return { resize, draw, setStyle, setTheme };
};
})();
