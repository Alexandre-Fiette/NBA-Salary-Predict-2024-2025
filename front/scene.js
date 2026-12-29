// Scènes 3D : le terrain de l'accueil et le panier du jeu.
// Source de static/scene.js, à reconstruire après un changement (voir README).
import * as T from 'three';

const TAU = Math.PI * 2, RIM = {y: 3.3, z: 1.75, r: .62}, BALL = .34;
const lerp = (a, b, t) => a + (b - a) * t;
const clamp = (v, a = 0, b = 1) => Math.min(Math.max(v, a), b);
const ease = t => t < .5 ? 4 * t ** 3 : 1 - (2 - 2 * t) ** 3 / 2;
const mobile = matchMedia('(pointer:coarse)').matches;

function canvas(w, h, draw) {
  const c = Object.assign(document.createElement('canvas'), {width: w, height: h});
  draw(c.getContext('2d'), w, h);
  const t = new T.CanvasTexture(c);
  t.colorSpace = T.SRGBColorSpace;
  t.anisotropy = 8;
  return t;
}

// --- Objets -----------------------------------------------------------------

function ballMesh() {
  const w = 1024, h = 512, color = document.createElement('canvas'), bump = document.createElement('canvas');
  color.width = bump.width = w; color.height = bump.height = h;
  const a = color.getContext('2d'), b = bump.getContext('2d'), ia = a.createImageData(w, h), ib = b.createImageData(w, h);
  for (let y = 0; y < h; y++) for (let x = 0; x < w; x++) {
    const lat = (y / h - .5) * Math.PI, lon = x / w * TAU, c = Math.cos(lat);
    const X = c * Math.cos(lon), Y = Math.sin(lat), Z = c * Math.sin(lon);
    const seam = Math.min(Math.abs(X), Math.abs(Y), Math.abs(Math.abs(X) - (.5 + .42 * Y * Y)) * .8);
    const k = clamp((seam - .014) / .012), grain = Math.sin(lon * 90 * Math.max(c, .2)) * Math.sin(lat * 90) * .5 + .5;
    const i = (y * w + x) * 4, shade = .93 + grain * .09;
    [[226, 116, 44], [24, 20, 20]].reduce((p, q) => p.map((v, j) => { ia.data[i + j] = lerp(q[j], v * shade, k); return v; }));
    ia.data[i + 3] = ib.data[i + 3] = 255;
    ib.data[i] = ib.data[i + 1] = ib.data[i + 2] = k * (150 + grain * 90);
  }
  a.putImageData(ia, 0, 0); b.putImageData(ib, 0, 0);
  const map = new T.CanvasTexture(color), bumpMap = new T.CanvasTexture(bump);
  map.colorSpace = T.SRGBColorSpace;
  map.anisotropy = 8;
  const mesh = new T.Mesh(new T.SphereGeometry(BALL, 48, 32), new T.MeshStandardMaterial({map, bumpMap, bumpScale: 1.6, roughness: .62}));
  mesh.castShadow = true;
  return mesh;
}

// Maillot : un tube de tissu à section ovale ; col et emmanchures sont découpés par la transparence de la texture.
function jerseyMesh(p) {
  const cloth = text => canvas(1024, 512, (c, w, h) => {
    const trim = p.accent === p.color ? '#ffffff' : p.accent;
    c.fillStyle = p.color; c.fillRect(0, 0, w, h);
    c.fillStyle = trim; c.fillRect(0, h - 34, w, 12);
    const hole = (x, rx, ry) => {
      c.beginPath(); c.ellipse(x, 0, rx, ry, 0, 0, TAU);
      c.strokeStyle = trim; c.lineWidth = 26; c.stroke();
      c.globalCompositeOperation = 'destination-out'; c.fill(); c.globalCompositeOperation = 'source-over';
    };
    hole(0, 74, 205); hole(w, 74, 205); hole(w / 2, 74, 205);  // bras
    hole(w / 4, 66, 120); hole(w * 3 / 4, 66, 62);             // cou, devant puis dos
    if (!text) return;
    c.fillStyle = '#fff'; c.textAlign = 'center';
    c.font = "700 190px 'Barlow Condensed', sans-serif";
    for (const x of [w / 4, w * 3 / 4]) {
      c.save(); c.translate(x, 345); c.scale(.76, 1);  // le tissu étire le texte en largeur
      c.fillText(p.team, 0, 0); c.restore();
    }
  });
  const g = new T.CylinderGeometry(1, 1, 2, 72, 28, true), pos = g.attributes.position;
  for (let i = 0; i < pos.count; i++) {
    const v = (1 - pos.getY(i)) / 2, th = g.attributes.uv.getX(i) * TAU;  // v : 0 aux épaules, 1 en bas
    const close = Math.sqrt(clamp(v / .2)), wide = .78 + .06 * Math.sin(v * 3) + .04 * v;
    const fold = 1 + .035 * v * Math.sin(th * 9 + 1) * Math.sin(v * 5);
    // u = 1/4 regarde vers la caméra (+z)
    pos.setXYZ(i, -Math.cos(th) * wide * fold, (1 - v) * 1.9 - (1 - close) * .12, Math.sin(th) * .4 * close * fold);
  }
  g.computeVertexNormals();
  const mat = (text, side) => new T.MeshStandardMaterial({map: cloth(text), side, alphaTest: .5, alphaToCoverage: true, roughness: .75});
  const mesh = new T.Mesh(g, mat(true, T.FrontSide));
  mesh.add(new T.Mesh(g, mat(false, T.BackSide)));  // l'envers du tissu, visible par le col, n'a pas de lettres
  mesh.castShadow = true;
  return mesh;
}

function floorMesh() {
  const W = 1200, H = 1128;
  const map = canvas(W, H, c => {
    for (let x = 0; x < W; x += 24) for (let y = -((x * 37) % 190); y < H; y += 190) {
      const n = Math.abs(Math.sin(x * 12.9 + y * 78.2) * 43758) % 1;
      c.fillStyle = `hsl(${30 + n * 4} ${58 + n * 8}% ${62 + n * 7}%)`; c.fillRect(x, y, 24, 190);
      c.fillStyle = 'rgba(110,60,15,.22)'; c.fillRect(x, y, 1, 190); c.fillRect(x, y, 24, 1);
    }
    c.scale(W / 500, H / 470);
    c.fillStyle = '#1b3a8f'; c.fillRect(170, 0, 160, 190);
    c.strokeStyle = '#fff'; c.lineWidth = 4.5;
    const line = (d, dash = []) => { c.setLineDash(dash); c.stroke(new Path2D(d)); };
    line('M3 3H497V467H3Z'); line('M170 0V190H330V0'); line('M190 190A60 60 0 0 0 310 190');
    line('M190 190A60 60 0 0 1 310 190', [12, 11]); line('M30 0V142A237.5 237.5 0 0 0 470 142V0');
    line('M190 470A60 60 0 0 1 310 470'); line('M210 52A40 40 0 0 0 290 52');
  });
  const side = new T.MeshStandardMaterial({color: '#8a5528', roughness: .7});
  const mesh = new T.Mesh(new T.BoxGeometry(15, .35, 14.1), [side, side, new T.MeshStandardMaterial({map, roughness: .42}), side, side, side]);
  mesh.position.set(0, -.175, 7.05);
  mesh.receiveShadow = true;
  return mesh;
}

function hoop() {
  const group = new T.Group(), dark = new T.MeshStandardMaterial({color: '#20242e', roughness: .5, metalness: .4});
  const add = (geo, mat, x, y, z) => { const m = new T.Mesh(geo, mat); m.position.set(x, y, z); m.castShadow = true; group.add(m); return m; };
  const glass = canvas(512, 300, (c, w, h) => {
    c.fillStyle = 'rgba(235,243,255,.5)'; c.fillRect(0, 0, w, h);
    c.strokeStyle = '#fff'; c.lineWidth = 16; c.strokeRect(8, 8, w - 16, h - 16); c.strokeRect(w / 2 - 80, 118, 160, 118);
  });
  const board = add(new T.BoxGeometry(3.1, 1.85, .07), new T.MeshStandardMaterial({map: glass, transparent: true, roughness: .15}), 0, 3.95, .95);
  board.castShadow = false;
  add(new T.BoxGeometry(.26, 4.1, .26), dark, 0, 2.02, .15);
  add(new T.BoxGeometry(.2, .2, .9), dark, 0, 3.85, .5);
  add(new T.BoxGeometry(.34, .1, .3), dark, 0, RIM.y, 1.08);
  const rim = add(new T.TorusGeometry(RIM.r, .045, 12, 48), new T.MeshStandardMaterial({color: '#e2461b', roughness: .35, emissive: '#5a1200'}), 0, RIM.y, RIM.z);
  rim.rotation.x = Math.PI / 2;
  const pts = [], rows = 6, n = 14, at = (r, i) => {
    const a = (i + (r % 2) / 2) / n * TAU, rad = lerp(RIM.r, .36, Math.sqrt(r / rows));
    return [Math.cos(a) * rad, -r / rows * .95, Math.sin(a) * rad];
  };
  for (let r = 0; r < rows; r++) for (let i = 0; i < n; i++) pts.push(...at(r, i), ...at(r + 1, i), ...at(r, i), ...at(r + 1, r % 2 ? i + 1 : i - 1));
  const net = new T.LineSegments(new T.BufferGeometry().setAttribute('position', new T.Float32BufferAttribute(pts, 3)),
    new T.LineBasicMaterial({color: '#ffffff', transparent: true, opacity: .9}));
  net.position.set(0, RIM.y, RIM.z);
  group.add(net);
  let hit = -9;
  group.score = t => { hit = t; };
  group.tick = t => {
    const k = t - hit, wave = k < 1.2 ? Math.exp(-k * 4) * Math.sin(k * 22) : 0;
    net.scale.set(1 + wave * .3, 1 + wave * .45, 1 + wave * .3);
  };
  return group;
}

// --- Rendu ------------------------------------------------------------------

function stage(box, fov) {
  const renderer = new T.WebGLRenderer({alpha: true, antialias: true, powerPreference: 'high-performance'});
  renderer.setPixelRatio(Math.min(devicePixelRatio, 2));
  renderer.shadowMap.enabled = true;
  renderer.shadowMap.type = T.PCFSoftShadowMap;
  renderer.domElement.className = 'gl';
  renderer.domElement.setAttribute('aria-hidden', 'true');
  box.prepend(renderer.domElement);
  const scene = new T.Scene(), camera = new T.PerspectiveCamera(fov, 1, .1, 100);
  scene.add(new T.HemisphereLight('#ffffff', '#5a6fb5', 1.7));
  const sun = new T.DirectionalLight('#fff2dd', 2.6);
  sun.position.set(-7, 15, 12); sun.target.position.set(0, 0, 6);
  sun.castShadow = true;
  sun.shadow.mapSize.set(mobile ? 1024 : 2048, mobile ? 1024 : 2048);
  Object.assign(sun.shadow.camera, {left: -10, right: 10, top: 10, bottom: -10, far: 40});
  sun.shadow.normalBias = .04; sun.shadow.radius = 5;
  scene.add(sun, sun.target);
  const self = {renderer, scene, camera, time: 0, resize() {}, tick() {}};
  let last = 0, seen = true, over = false;
  const frame = now => {
    if (over) return;
    if (!box.isConnected) return self.dispose();
    if (!seen || document.hidden) { last = 0; return; }
    self.time += last ? Math.min((now - last) / 1000, .05) : 0;
    last = now;
    self.tick(self.time);
    renderer.render(scene, camera);
    requestAnimationFrame(frame);
  };
  const size = () => {
    const w = box.clientWidth, h = box.clientHeight;
    if (!w || !h) return;
    renderer.setSize(w, h, false);
    camera.aspect = w / h;
    self.resize(w, h);
    camera.updateProjectionMatrix();
    renderer.render(scene, camera);
  };
  const wake = () => { if (!last && !over) requestAnimationFrame(frame); };
  // Hors de l'écran, rien n'est calculé : le téléphone ne chauffe pas.
  const io = new IntersectionObserver(e => { seen = e.at(-1).isIntersecting; if (seen) wake(); });
  const ro = new ResizeObserver(size);
  document.addEventListener('visibilitychange', wake);
  self.start = () => { size(); ro.observe(box); io.observe(box); wake(); };
  self.dispose = () => {
    if (over) return;
    over = true; io.disconnect(); ro.disconnect(); document.removeEventListener('visibilitychange', wake);
    scene.traverse(o => { o.geometry?.dispose(); [o.material].flat().forEach(m => { m?.map?.dispose(); m?.bumpMap?.dispose(); m?.dispose(); }); });
    renderer.dispose(); renderer.forceContextLoss(); renderer.domElement.remove();
  };
  return self;
}

// Trajectoire en cloche entre deux points.
const arc = (out, a, b, h, t) => out.set(lerp(a.x, b.x, t), lerp(a.y, b.y, t) + 4 * h * t * (1 - t), lerp(a.z, b.z, t));

/* Accueil : le ballon passe de joueur en joueur, puis finit dans le panier.
   players : [{x, y (en % du terrain), team, color, accent, tag: élément HTML à placer sous le maillot}] dans l'ordre des passes. */
export async function court(box, players) {
  await document.fonts.load("700 40px 'Barlow Condensed'").catch(() => {});
  const s = stage(box, 30), basket = hoop(), ball = ballMesh();
  s.scene.add(floorMesh(), basket, ball);
  const men = players.map((p, i) => {
    const mesh = jerseyMesh(p), home = new T.Vector3((p.x / 100 - .5) * 15, .45, p.y / 100 * 14.1);
    mesh.position.copy(home); mesh.scale.setScalar(1.12);
    s.scene.add(mesh);
    return {mesh, home, tag: p.tag, hand: home.clone().add(new T.Vector3(0, 1.15, .75)), caught: -9, phase: i * 1.3};
  });
  const PASS = .62, SHOT = 1.15, REST = 3.2, START = 1.5, n = men.length;
  const goal = new T.Vector3(0, RIM.y, RIM.z), under = new T.Vector3(0, BALL, RIM.z + .2);
  const cycle = PASS * (n - 1) + SHOT + .75 + REST;
  let dist = 24, drag = 0, spin = 0, held = null, scored = -1, w = 1, h = 1;
  s.resize = (W, H) => { w = W; h = H; dist = 27.5 / Math.min(s.camera.aspect, 1.05); };
  const canvasEl = s.renderer.domElement;
  canvasEl.onpointerdown = e => { held = e.clientX; canvasEl.setPointerCapture(e.pointerId); };
  canvasEl.onpointermove = e => { if (held !== null) { drag = clamp(drag + (e.clientX - held) * .005, -.8, .8); held = e.clientX; } };
  canvasEl.onpointerup = canvasEl.onpointercancel = () => { held = null; };
  const look = new T.Vector3(), v = new T.Vector3();
  s.tick = t => {
    const enter = ease(clamp(t / 2.2));
    if (held === null) drag *= .97;
    spin = Math.sin(t * .35) * .1 * enter + drag + (1 - enter) * -1.25;
    const up = lerp(.16, w < 560 ? .74 : .6, enter), d = dist * lerp(.62, 1, enter);
    look.set(0, lerp(2.6, .4, enter), lerp(3, 6.6, enter));
    s.camera.position.set(look.x + Math.sin(spin) * Math.cos(up) * d, look.y + Math.sin(up) * d, look.z + Math.cos(spin) * Math.cos(up) * d);
    s.camera.lookAt(look);

    const run = t - START, turn = Math.floor(run / cycle);
    let k = run - turn * cycle, catcher = 0;
    if (run < 0) arc(ball.position, v.set(0, 9, 18), men[0].hand, 0, ease(clamp(t / START)));
    else if (k < PASS * (n - 1)) {
      const i = Math.floor(k / PASS), f = k / PASS - i;
      arc(ball.position, men[i].hand, men[i + 1].hand, .9, f);
      catcher = i;
    } else if ((k -= PASS * (n - 1)) < SHOT) {
      arc(ball.position, men[n - 1].hand, goal, 3.4, k / SHOT); catcher = n - 1;
    } else if ((k -= SHOT) < .75) {
      if (scored !== turn) { scored = turn; basket.score(t); }
      ball.position.set(0, lerp(RIM.y, BALL, (k / .75) ** 2), RIM.z); catcher = -1;
    } else {
      // Le ballon rebondit puis revient au premier joueur.
      const f = clamp((k - .75) / (REST - .4));
      arc(ball.position, under, men[0].hand, 0, f);
      if (f < 1) ball.position.y = lerp(BALL, men[0].hand.y, f ** 3) + Math.abs(Math.cos(f * Math.PI * 3.5 + Math.PI / 2)) * 2.1 * (1 - f);
      catcher = f >= 1 ? 0 : -1;
    }
    ball.rotation.x -= .09; ball.rotation.z += .02;
    basket.tick(t);
    men.forEach((m, i) => {
      if (run >= 0 && catcher === i && t - m.caught > 1.5) m.caught = t;
      const c = t - m.caught, hop = c < .55 ? Math.sin(c / .55 * Math.PI) : 0, drop = ease(clamp((t - .3 - i * .13) / .9));
      m.mesh.position.y = m.home.y + (1 - drop) * 9 + hop * .55 + Math.sin(t * 1.6 + m.phase) * .05;
      m.mesh.rotation.y = Math.sin(t * .8 + m.phase) * .22 + (c < .9 ? ease(c / .9) * TAU : 0) + spin * .6;
      if (!m.tag) return;
      v.copy(m.home); v.y = .1; v.z += .55; v.project(s.camera);
      m.tag.style.transform = `translate(-50%,0) translate(${clamp((v.x + 1) / 2 * w, m.half ??= m.tag.offsetWidth / 2 + 4, w - m.half).toFixed(1)}px,${((1 - v.y) / 2 * h).toFixed(1)}px)`;
      m.tag.classList.toggle('on', t > 1.9 + i * .12);
      m.tag.classList.toggle('hot', c < .6);
    });
  };
  s.start();
  return s;
}

/* Jeu : shoot(true) marque, shoot(false) rebondit sur le cercle ; fire(n) enflamme le ballon. */
export function shooter(box) {
  const s = stage(box, 40), basket = hoop(), ball = ballMesh();
  s.scene.add(floorMesh(), basket, ball);
  const home = new T.Vector3(0, .95, 4.9), goal = new T.Vector3(0, RIM.y, RIM.z), edge = new T.Vector3(.5, RIM.y + .2, RIM.z + .35);
  const away = new T.Vector3(4.2, 0, 6.5), v = new T.Vector3();
  let shot = null, heat = 0;

  // Confettis : un seul objet dessiné en plusieurs exemplaires.
  const N = 90, bits = new T.InstancedMesh(new T.PlaneGeometry(.13, .2), new T.MeshBasicMaterial({side: T.DoubleSide}), N), o = new T.Object3D();
  const colors = ['#ffffff', '#ffb52e', '#ff5a2b', '#5b8cff', '#33c9a7'].map(c => new T.Color(c));
  const seeds = Array.from({length: N}, (_, i) => { bits.setColorAt(i, colors[i % 5]); return [Math.random() * TAU, 1 + Math.random() * 3.2, 2 + Math.random() * 4.5, Math.random() * 9]; });
  bits.visible = false; bits.frustumCulled = false;
  let burst = -9;

  // Flammes : des points lumineux que le ballon laisse derrière lui.
  const F = 60, trail = new Float32Array(F * 3), life = new Float32Array(F), tint = new Float32Array(F * 3);
  const glow = canvas(64, 64, c => { const g = c.createRadialGradient(32, 32, 0, 32, 32, 32); g.addColorStop(0, '#fff'); g.addColorStop(1, 'rgba(255,255,255,0)'); c.fillStyle = g; c.fillRect(0, 0, 64, 64); });
  const flames = new T.Points(new T.BufferGeometry().setAttribute('position', new T.BufferAttribute(trail, 3)).setAttribute('color', new T.BufferAttribute(tint, 3)),
    new T.PointsMaterial({map: glow, size: 1.05, vertexColors: true, transparent: true, depthWrite: false, blending: T.AdditiveBlending}));
  flames.frustumCulled = false;
  s.scene.add(bits, flames);
  let next = 0;

  s.resize = () => {
    const d = s.camera.aspect < 1.9 ? 11.5 : 9.8;
    s.camera.position.set(0, 3.4, RIM.z + d); s.camera.lookAt(0, 2.95, RIM.z);
  };
  s.tick = t => {
    let resting = true;
    if (shot) {
      shot.at ??= t;
      const k = t - shot.at, fly = .62;
      resting = false;
      if (k < fly) arc(ball.position, home, shot.good ? goal : edge, 1.75, k / fly);
      else if (shot.good) {
        if (!shot.done) { shot.done = true; basket.score(t); burst = t; }
        ball.position.set(0, lerp(RIM.y, BALL, clamp((k - fly) / .42) ** 2), RIM.z);
      } else arc(ball.position, edge, away, 1.5, clamp((k - fly) / .7));
      if (k > 1.35) shot = null;
      ball.rotation.x -= .22;
    }
    if (resting) {
      ball.position.copy(home); ball.position.y = .5 + Math.abs(Math.sin(t * 3.4)) * .75;
      ball.rotation.y += .02; ball.rotation.x -= .012;
    }
    for (let j = 0; j < (heat ? 2 : 0); j++) {
      next = (next + 1) % F; life[next] = 1;
      trail.set([ball.position.x + (Math.random() - .5) * .45, ball.position.y + (Math.random() - .2) * .45, ball.position.z - .1], next * 3);
    }
    for (let i = 0; i < F; i++) {
      life[i] = Math.max(life[i] - .035, 0); trail[i * 3 + 1] += .022;
      tint.set([life[i] * .9, life[i] ** 2 * .42, life[i] ** 4 * .15], i * 3);
    }
    flames.geometry.attributes.position.needsUpdate = flames.geometry.attributes.color.needsUpdate = true;
    const b = t - burst;
    bits.visible = b < 1.7;
    if (bits.visible) {
      seeds.forEach(([a, r, up, z], i) => {
        o.position.set(Math.cos(a) * r * b * 1.5, RIM.y - .3 + up * b - 4.2 * b * b, RIM.z + .5 + Math.sin(a) * r * b);
        o.rotation.set(b * 7 + z, b * 5 + z, z); o.scale.setScalar(clamp(1.7 - b)); o.updateMatrix(); bits.setMatrixAt(i, o.matrix);
      });
      bits.instanceMatrix.needsUpdate = true;
    }
    basket.tick(t);
  };
  s.start();
  return Object.assign(s, {shoot(good) { shot = {good}; }, fire(on) { heat = on; }});
}
