// Robot motion clips for the docs: replays body poses recorded from the MuJoCo simulation in 3D.
//
//   <div class="robot-clip" data-robot="r1" data-clips="dance1:Dance1,kungfu:KungFu"></div>
//
// data-clips: comma-separated "file[:label]" (files in assets/clips/<robot>/<file>.clip). Several clips
// get a picker. Drag to rotate, double-click to reset the view.
//
//   | `Hello()` <span class="clip-open" data-robot="go2" data-clips="hello:Hello"></span> | ... |
//
// marks a table row: clicking the row opens the player in a popup dialog.
import * as THREE from './vendor/three.module.min.js';
import { RoomEnvironment } from './vendor/RoomEnvironment.js';

const BASE = new URL('./', import.meta.url);
const SPIN_HZ = 1.5;                 // lidar dome revolutions per second (visual)
const FRONT_AZ = -0.6;               // start view: in front of the robot, a bit to its right (rad)
const _pos = new THREE.Vector3(), _quat = new THREE.Quaternion();   // interpolation scratch
const VIEW = {                       // per robot: orbit target height, distance, elevation
  r1: { z: 0.62, dist: 2.9, el: 0.22 },
  g1: { z: 0.66, dist: 3.0, el: 0.22 },
  go2: { z: 0.28, dist: 1.9, el: 0.30 },
  as2: { z: 0.30, dist: 2.0, el: 0.30 },
  h2: { z: 0.92, dist: 3.8, el: 0.20 },
};

let renderer = null, envMap = null;
const packs = {}, clips = {}, scenes = {};

function getRenderer() {
  if (renderer) return renderer;
  renderer = new THREE.WebGLRenderer({ antialias: true, alpha: false, preserveDrawingBuffer: true });
  renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 2));
  renderer.shadowMap.enabled = true;
  renderer.shadowMap.type = THREE.PCFSoftShadowMap;
  renderer.toneMapping = THREE.ACESFilmicToneMapping;
  renderer.toneMappingExposure = 0.9;
  renderer.outputColorSpace = THREE.SRGBColorSpace;
  const pmrem = new THREE.PMREMGenerator(renderer);
  envMap = pmrem.fromScene(new RoomEnvironment(), 0.04).texture;
  return renderer;
}

// Surface finishes of the robot paint (unitree-mujoco-web palettes), as MeshPhysicalMaterial parameters.
const FINISH = {
  gloss:    { roughness: 0.25, metalness: 0.0,  clearcoat: 1.0,  clearcoatRoughness: 0.08 },
  satin:    { roughness: 0.4,  metalness: 0.0,  clearcoat: 0.45, clearcoatRoughness: 0.3 },
  matte:    { roughness: 0.62, metalness: 0.0,  clearcoat: 0.0,  clearcoatRoughness: 0.5 },
  rubber:   { roughness: 0.85, metalness: 0.0,  clearcoat: 0.0,  clearcoatRoughness: 0.5 },
  metal:    { roughness: 0.42, metalness: 0.9,  clearcoat: 0.0,  clearcoatRoughness: 0.3 },
  gunmetal: { roughness: 0.38, metalness: 0.6,  clearcoat: 0.3,  clearcoatRoughness: 0.3 },
  anodised: { roughness: 0.5,  metalness: 0.35, clearcoat: 0.15, clearcoatRoughness: 0.4 },
  pearl:    { roughness: 0.42, metalness: 0.35, clearcoat: 0.35, clearcoatRoughness: 0.3 },
  mirror:   { roughness: 0.08, metalness: 0.6,  clearcoat: 1.0,  clearcoatRoughness: 0.03,
              iridescence: 1.0, iridescenceIOR: 1.8, iridescenceThicknessRange: [300, 520] },
};

function loadPack(robot) {
  if (!packs[robot]) {
    packs[robot] = Promise.all([
      fetch(new URL(`${robot}.json`, BASE)).then(r => r.json()),
      fetch(new URL(`${robot}.bin`, BASE)).then(r => r.arrayBuffer()),
    ]).then(([index, bin]) => {
      const meshes = {};
      for (const [name, m] of Object.entries(index.meshes)) {
        meshes[name] = m.parts.map(pt => {
          const q = new Uint16Array(bin, pt.v, pt.nv * 3), pos = new Float32Array(pt.nv * 3);
          for (let i = 0; i < pt.nv * 3; i++) {
            const k = i % 3;
            pos[i] = pt.min[k] + (q[i] / 65535) * (pt.max[k] - pt.min[k]);
          }
          const g = new THREE.BufferGeometry();
          g.setAttribute('position', new THREE.BufferAttribute(pos, 3));
          g.setIndex(new THREE.BufferAttribute(pt.i32 ? new Uint32Array(bin, pt.i, pt.ni) : new Uint16Array(bin, pt.i, pt.ni), 1));
          g.computeVertexNormals();
          return { geometry: g, color: pt.color, finish: pt.finish, hidden: pt.hidden, spin: pt.spin };
        });
      }
      return { index, meshes };
    });
  }
  return packs[robot];
}

function loadClip(robot, file) {
  const key = robot + '/' + file;
  if (!clips[key]) {
    clips[key] = fetch(new URL(`${robot}/${file}.clip`, BASE)).then(r => {
      if (!r.ok) throw new Error(`${key}: ${r.status}`);
      return r.arrayBuffer();
    }).then(buf => {
      const n = new DataView(buf).getUint32(0, true);
      const head = JSON.parse(new TextDecoder().decode(new Uint8Array(buf, 4, n)));
      const off = 4 + n;
      const data = new Int16Array(buf.slice(off, off + head.frames * head.nbody * 7 * 2));
      return { ...head, data };
    });
  }
  return clips[key];
}

async function getScene(robot) {
  if (scenes[robot]) return scenes[robot];
  const { index, meshes } = await loadPack(robot);
  const scene = new THREE.Scene();
  scene.environment = envMap;
  scene.environmentIntensity = 0.5;
  const hemi = new THREE.HemisphereLight(0xffffff, 0x445566, 0.3);
  hemi.position.set(0, 0, 1);
  scene.add(hemi);
  const sun = new THREE.DirectionalLight(0xffffff, 1.0);
  sun.position.set(2.5, -2.0, 4.0);
  sun.castShadow = true;
  sun.shadow.mapSize.set(1024, 1024);
  Object.assign(sun.shadow.camera, { left: -2, right: 2, top: 2, bottom: -2, near: 0.5, far: 12 });
  scene.add(sun, sun.target);

  const floorMat = new THREE.MeshStandardMaterial({ color: 0xffffff, roughness: 0.95, metalness: 0 });
  const floor = new THREE.Mesh(new THREE.PlaneGeometry(60, 60), floorMat);
  floor.receiveShadow = true;
  scene.add(floor);
  const grid = new THREE.GridHelper(60, 120, 0x000000, 0x000000);
  grid.rotation.x = Math.PI / 2;
  grid.material.transparent = true;
  grid.material.opacity = 0.08;
  grid.position.z = 0.001;
  scene.add(grid);

  const bodies = {};                                   // body name -> node
  const spinners = [];
  for (const g of index.geoms) {
    const node = bodies[g.body] || (bodies[g.body] = new THREE.Group());
    const holder = new THREE.Group();
    holder.position.fromArray(g.pos);
    holder.quaternion.set(g.quat[1], g.quat[2], g.quat[3], g.quat[0]);
    for (const part of meshes[g.mesh] || []) {
      if (part.hidden) continue;
      const mat = part.color === null
        ? new THREE.MeshStandardMaterial({ color: new THREE.Color(g.rgba[0], g.rgba[1], g.rgba[2]),
                                           roughness: 0.6, metalness: 0.05, side: THREE.DoubleSide })
        : new THREE.MeshPhysicalMaterial({ color: part.color, side: THREE.DoubleSide, ...FINISH[part.finish] });
      const mesh = new THREE.Mesh(part.geometry, mat);
      mesh.castShadow = true;
      if (part.spin) {                               // rotating part (Go2 L1 lidar dome)
        const pivot = new THREE.Group();
        pivot.position.fromArray(part.spin.c);
        mesh.position.set(-part.spin.c[0], -part.spin.c[1], -part.spin.c[2]);
        pivot.add(mesh);
        holder.add(pivot);
        spinners.push({ pivot, axis: new THREE.Vector3().fromArray(part.spin.axis).normalize() });
      } else {
        holder.add(mesh);
      }
    }
    node.add(holder);
  }
  for (const node of Object.values(bodies)) scene.add(node);
  scenes[robot] = { scene, bodies, spinners, sun, floorMat, grid };
  return scenes[robot];
}

// Props recorded with a clip (header "props": {body: [{box: half-sizes, pos, quat, rgba}]}, e.g. a chair).
// Built once per robot scene and shown only while a clip that carries them is drawn.
function propNode(s, name, geoms) {
  if (!s.props) s.props = {};
  if (!s.props[name]) {
    const g = new THREE.Group();
    for (const p of geoms) {
      const mesh = new THREE.Mesh(new THREE.BoxGeometry(2 * p.box[0], 2 * p.box[1], 2 * p.box[2]),
        new THREE.MeshStandardMaterial({ color: new THREE.Color(p.rgba[0], p.rgba[1], p.rgba[2]), roughness: 0.7 }));
      mesh.position.fromArray(p.pos);
      mesh.quaternion.set(p.quat[1], p.quat[2], p.quat[3], p.quat[0]);
      mesh.castShadow = mesh.receiveShadow = true;
      g.add(mesh);
    }
    g.visible = false;
    s.scene.add(g);
    s.props[name] = g;
  }
  return s.props[name];
}

function themeColors() {
  const dark = document.body.getAttribute('data-md-color-scheme') === 'slate';
  return dark ? { bg: 0x1a2028, floor: 0x252d38, grid: 0xffffff } : { bg: 0xeef3f5, floor: 0xf7fafb, grid: 0x000000 };
}

class ClipPlayer {
  constructor(el) {
    this.el = el;
    this.robot = el.dataset.robot || 'r1';
    this.items = (el.dataset.clips || '').split(',').map(s => s.trim()).filter(Boolean).map(s => {
      const [file, label] = s.split(':');
      return { file, label: label || file };
    });
    const v = VIEW[this.robot] || VIEW.r1;
    this.az0 = FRONT_AZ;
    this.view = { az: this.az0, el: v.el, dist: v.dist, z: v.z };
    this.target = new THREE.Vector3(0, 0, v.z);
    this.lastDt = 1 / 60;
    this.camera = new THREE.PerspectiveCamera(35, 16 / 9, 0.05, 100);
    this.camera.up.set(0, 0, 1);
    this.playing = true;
    this.t = 0;
    this.clip = null;
    this.visible = false;
    this.build();
  }

  build() {
    const el = this.el;
    el.innerHTML = '';
    this.canvas = document.createElement('canvas');
    this.canvas.className = 'robot-clip__canvas';
    this.ctx = this.canvas.getContext('2d');
    this.status = document.createElement('div');
    this.status.className = 'robot-clip__status';
    this.status.textContent = 'Loading…';
    const stage = document.createElement('div');
    stage.className = 'robot-clip__stage';
    stage.append(this.canvas, this.status);
    const hint = document.createElement('div');
    hint.className = 'robot-clip__hint';
    hint.textContent = 'drag to rotate';
    stage.append(hint);

    const bar = document.createElement('div');
    bar.className = 'robot-clip__bar';
    this.btn = document.createElement('button');
    this.btn.className = 'robot-clip__play';
    this.btn.type = 'button';
    this.btn.setAttribute('aria-label', 'Play / pause');
    this.btn.onclick = () => this.toggle();
    this.seek = document.createElement('input');
    Object.assign(this.seek, { type: 'range', min: 0, max: 1000, value: 0, className: 'robot-clip__seek' });
    this.seek.oninput = () => {
      if (!this.clip) return;
      this.t = (this.seek.value / 1000) * this.duration();
      this.playing = false;
      this.updateButton();
    };
    this.time = document.createElement('span');
    this.time.className = 'robot-clip__time';
    bar.append(this.btn, this.seek, this.time);

    el.append(stage, bar);
    if (this.items.length > 1) {
      const pick = document.createElement('div');
      pick.className = 'robot-clip__picker';
      this.pickButtons = this.items.map((it, i) => {
        const b = document.createElement('button');
        b.type = 'button';
        b.textContent = it.label;
        b.onclick = () => this.select(i);
        pick.append(b);
        return b;
      });
      el.append(pick);
    }
    this.updateButton();
    this.bindDrag(stage);
  }

  bindDrag(stage) {
    let drag = null;
    stage.addEventListener('pointerdown', e => {
      drag = { x: e.clientX, y: e.clientY, az: this.view.az, el: this.view.el };
      stage.setPointerCapture(e.pointerId);
      stage.classList.add('is-dragging');
    });
    stage.addEventListener('pointermove', e => {
      if (!drag) return;
      this.view.az = drag.az - (e.clientX - drag.x) * 0.008;
      this.view.el = Math.min(1.4, Math.max(-0.05, drag.el + (e.clientY - drag.y) * 0.006));
    });
    const end = () => { drag = null; stage.classList.remove('is-dragging'); };
    stage.addEventListener('pointerup', end);
    stage.addEventListener('pointercancel', end);
    stage.addEventListener('dblclick', () => {
      const v = VIEW[this.robot] || VIEW.r1;
      Object.assign(this.view, { az: this.az0, el: v.el, dist: v.dist });
    });
  }

  duration() { return this.clip ? this.clip.frames / this.clip.fps : 0; }

  toggle() {
    if (!this.clip) return;
    if (!this.playing && this.t >= this.duration() - 1e-3) this.t = 0;
    this.playing = !this.playing;
    this.updateButton();
  }

  updateButton() {
    this.btn.innerHTML = this.playing
      ? '<svg viewBox="0 0 24 24"><path d="M6 5h4v14H6zm8 0h4v14h-4z"/></svg>'
      : '<svg viewBox="0 0 24 24"><path d="M8 5v14l11-7z"/></svg>';
  }

  async select(i) {
    this.index = i;
    if (this.pickButtons) this.pickButtons.forEach((b, k) => b.classList.toggle('is-active', k === i));
    this.status.textContent = 'Loading…';
    this.status.hidden = false;
    try {
      const [clip] = await Promise.all([loadClip(this.robot, this.items[i].file), getScene(this.robot)]);
      if (this.index !== i) return;
      this.clip = clip;
      this.t = 0;
      this.playing = true;
      this.updateButton();
      this.status.hidden = true;
      const p = this.pose(0, 1);
      this.target.set(p[0], p[1], this.view.z);
      this.az0 = this.heading() + FRONT_AZ;
      this.view.az = this.az0;
    } catch (e) {
      this.status.textContent = 'Clip not available';
      console.warn(e);
    }
  }

  // yaw of the robot base (body 1) at a frame: direction of its +x axis on the ground plane
  heading() {
    const c = this.clip, d = c.data;
    for (const frame of [0, c.frames - 1]) {
      const o = (frame * c.nbody + 1) * 7;
      const w = d[o + 3] / 32767, x = d[o + 4] / 32767, y = d[o + 5] / 32767, z = d[o + 6] / 32767;
      const fx = 1 - 2 * (y * y + z * z), fy = 2 * (x * y + w * z);     // body x axis in world
      if (Math.hypot(fx, fy) > 0.5) return Math.atan2(fy, fx);
    }
    return 0;
  }

  pose(frame, body) {
    const c = this.clip, o = (frame * c.nbody + body) * 7, d = c.data;
    return [d[o] / 1000, d[o + 1] / 1000, d[o + 2] / 1000];
  }

  start() {
    if (this.index === undefined) this.select(0);
    this.visible = true;
  }

  stop() { this.visible = false; }

  tick(dt) {
    if (!this.visible || !this.clip) return;
    this.lastDt = dt;
    const dur = this.duration();
    if (this.playing) {
      this.t += dt;
      if (this.t > dur + 0.8) this.t = 0;          // short hold on the last frame, then loop
    }
    const f = Math.min(this.clip.frames - 1, Math.min(this.t, dur) * this.clip.fps);   // fractional frame
    this.seek.value = String(Math.round((Math.min(this.t, dur) / Math.max(dur, 1e-6)) * 1000));
    this.time.textContent = `${Math.min(this.t, dur).toFixed(1)} / ${dur.toFixed(1)} s`;
    this.draw(f);
  }

  draw(f) {
    const s = scenes[this.robot];
    if (!s) return;
    const c = this.clip, d = c.data;
    if (this.mapFor !== c) {                 // clip body index -> scene node, by body name
      this.map = (c.bodies || []).map((n, i) => [i, s.bodies[n]]).filter(([, node]) => node);
      this.props = Object.entries(c.props || {}).map(([n, geoms]) => [(c.bodies || []).indexOf(n), propNode(s, n, geoms)])
        .filter(([i]) => i >= 0);
      this.map = this.map.concat(this.props);
      this.mapFor = c;
    }
    for (const node of Object.values(s.props || {})) node.visible = false;
    for (const [, node] of this.props) node.visible = true;
    // interpolate between the two nearest clip frames so motion stays smooth at any display rate
    const f0 = Math.floor(f), f1 = Math.min(c.frames - 1, f0 + 1), a = f - f0;
    for (const [b, node] of this.map) {
      const o0 = (f0 * c.nbody + b) * 7, o1 = (f1 * c.nbody + b) * 7;
      node.position.set(d[o0] / 1000, d[o0 + 1] / 1000, d[o0 + 2] / 1000);
      node.quaternion.set(d[o0 + 4] / 32767, d[o0 + 5] / 32767, d[o0 + 6] / 32767, d[o0 + 3] / 32767).normalize();
      if (a > 0 && f1 !== f0) {
        _pos.set(d[o1] / 1000, d[o1 + 1] / 1000, d[o1 + 2] / 1000);
        _quat.set(d[o1 + 4] / 32767, d[o1 + 5] / 32767, d[o1 + 6] / 32767, d[o1 + 3] / 32767).normalize();
        node.position.lerp(_pos, a);
        node.quaternion.slerp(_quat, a);
      }
    }
    const spinAngle = (performance.now() / 1000) * SPIN_HZ * 2 * Math.PI;
    for (const sp of s.spinners) sp.pivot.quaternion.setFromAxisAngle(sp.axis, spinAngle);
    // follow the robot base on the ground plane, smoothly (rate-independent easing)
    const p0 = this.pose(f0, 1), p1 = this.pose(f1, 1);
    const p = [p0[0] + (p1[0] - p0[0]) * a, p0[1] + (p1[1] - p0[1]) * a];
    const k = 1 - Math.exp(-this.lastDt * 5);
    this.target.x += (p[0] - this.target.x) * k;
    this.target.y += (p[1] - this.target.y) * k;
    const v = this.view, ce = Math.cos(v.el);
    this.camera.position.set(this.target.x + v.dist * ce * Math.cos(v.az),
                             this.target.y + v.dist * ce * Math.sin(v.az),
                             this.target.z + v.dist * Math.sin(v.el));
    this.camera.lookAt(this.target);
    s.sun.position.set(this.target.x + 2.5, this.target.y - 2.0, 4.0);
    s.sun.target.position.set(this.target.x, this.target.y, 0);

    const col = themeColors();
    s.scene.background = new THREE.Color(col.bg);
    s.scene.fog = new THREE.Fog(col.bg, 5, 11);
    s.floorMat.color.setHex(col.floor);
    s.grid.material.color.setHex(col.grid);

    const r = getRenderer();
    const w = this.canvas.clientWidth, h = this.canvas.clientHeight, dpr = r.getPixelRatio();
    if (!w || !h) return;
    if (this.canvas.width !== Math.round(w * dpr) || this.canvas.height !== Math.round(h * dpr)) {
      this.canvas.width = Math.round(w * dpr);
      this.canvas.height = Math.round(h * dpr);
    }
    r.setSize(w, h, false);
    this.camera.aspect = w / h;
    this.camera.updateProjectionMatrix();
    r.render(s.scene, this.camera);
    this.ctx.drawImage(r.domElement, 0, 0, this.canvas.width, this.canvas.height);
  }
}

// ---- page wiring ---------------------------------------------------------------------------------
let players = [], observer = null, last = 0, raf = null;

function loop(now) {
  const dt = last ? Math.min(0.1, (now - last) / 1000) : 0;
  last = now;
  for (const p of players) p.tick(dt);
  raf = requestAnimationFrame(loop);
}

// ---- popup player: table rows marked <span class="clip-open" data-robot data-clips> open a dialog ----
let dialog = null;

function getDialog() {
  if (dialog && document.body.contains(dialog)) return dialog;
  dialog = document.createElement('dialog');
  dialog.className = 'clip-dialog';
  dialog.innerHTML = '<div class="clip-dialog__head"><span class="clip-dialog__title"></span>' +
    '<button type="button" class="clip-dialog__close" aria-label="Close">&times;</button></div>' +
    '<div class="clip-dialog__body"></div>';
  dialog.querySelector('.clip-dialog__close').onclick = () => dialog.close();
  dialog.addEventListener('click', e => { if (e.target === dialog) dialog.close(); });   // backdrop
  dialog.addEventListener('close', () => {
    const p = dialog._player;
    if (p) { p.stop(); players = players.filter(x => x !== p); dialog._player = null; }
    dialog.querySelector('.clip-dialog__body').innerHTML = '';
  });
  document.body.append(dialog);
  return dialog;
}

function openClip(marker) {
  const d = getDialog();
  if (d.open) d.close();
  // title: the code in the marker's cell (API rows), else the next cell (FSM-state rows: the state name),
  // else the clip label (dance tables, where the next cell is just the duration)
  const cell = marker.closest('td'), code = cell.querySelector('code'), next = cell.nextElementSibling;
  const nextText = next ? next.textContent.trim() : '';
  d.querySelector('.clip-dialog__title').textContent =
    (code && code.textContent) || (/^[\d.\s]*$/.test(nextText) ? '' : nextText) ||
    (marker.dataset.clips || '').split(',')[0].split(':').pop() || '';
  const el = document.createElement('div');
  el.className = 'robot-clip';
  el.dataset.robot = marker.dataset.robot;
  el.dataset.clips = marker.dataset.clips;
  d.querySelector('.clip-dialog__body').append(el);
  getRenderer();
  const p = new ClipPlayer(el);
  d._player = p;
  players.push(p);
  d.showModal();
  p.start();
  if (!raf) raf = requestAnimationFrame(loop);
}

function wireMarkers() {
  document.querySelectorAll('.clip-open').forEach(m => {
    const row = m.closest('tr');
    if (!row || row._clipWired) return;
    row._clipWired = true;
    row.classList.add('has-clip');
    m.setAttribute('role', 'button');
    m.setAttribute('tabindex', '0');
    m.title = 'Play the animation';
    row.addEventListener('click', e => { if (!e.target.closest('a')) openClip(m); });
    m.addEventListener('keydown', e => { if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); openClip(m); } });
  });
}

function scan() {
  if (observer) observer.disconnect();
  players = [];
  if (dialog && dialog.open) dialog.close();
  wireMarkers();
  const els = document.querySelectorAll('.robot-clip');
  if (!els.length) return;
  getRenderer();
  observer = new IntersectionObserver(entries => {
    for (const e of entries) {
      const p = e.target._clipPlayer;
      if (e.isIntersecting) p.start(); else p.stop();
    }
  }, { rootMargin: '150px' });
  els.forEach(el => {
    const p = new ClipPlayer(el);
    el._clipPlayer = p;
    players.push(p);
    observer.observe(el);
  });
  if (!raf) raf = requestAnimationFrame(loop);
}

if (window.document$) window.document$.subscribe(scan);
else if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', scan);
else scan();
