// A model's page: the part in 3D. The stage follows the xiangqi site's model studio (its stage, light rig and
// controls): the part is an object on the page, a clear canvas with only its shadow on a catcher at its foot; the key
// light stands high at the viewer's upper left, a little behind, wherever the part is turned, so the shadow falls down
// and to the right as it does in every render (site/render.py uses the same rig).
//
// The models are Draco-compressed glTF from site/render.py: the part's mesh named after its STL, and nodes "contents"
// (stand-ins for what it holds, meshes "contents-*") and "magnets" ("magnet-*"). The page's #part-data (site/build.py)
// says which sizes there are, where a stacked copy sits, and the colours. Until WebGL draws, the 3/4 render stands in.
import * as THREE from "three";
import { OrbitControls } from "three/addons/controls/OrbitControls.js";
import { GLTFLoader } from "three/addons/loaders/GLTFLoader.js";
import { DRACOLoader } from "three/addons/loaders/DRACOLoader.js";
import { RoomEnvironment } from "three/addons/environments/RoomEnvironment.js";

const $ = id => document.getElementById(id);
const data = JSON.parse($("part-data").textContent);
const stageEl = $("stage"), loadingEl = $("loading");
const reduced = matchMedia("(prefers-reduced-motion: reduce)").matches;
const MM = 0.001;
// each light's [bearing from the camera's, height] in radians, and its intensity, and the room's (xiangqi's RIG)
const RIG = { key: [-2.45, 1.18, 0.8], fill: [0.9, 0.25, 0.28], rim: [2.6, 0.45, 0.42], room: 0.6 };
const VIEW = { az: THREE.MathUtils.degToRad(26), el: THREE.MathUtils.degToRad(38) };  // the renders' 3/4 camera

const say = t => { loadingEl.textContent = t; };
let renderer = null;
try {
  renderer = new THREE.WebGLRenderer({ antialias: true, alpha: true, premultipliedAlpha: true });
} catch (e) { /* no WebGL: the picture stays */ }
if (!renderer) {
  say("This browser can't show the 3D model; the picture shows it instead.");
} else {
  const obs = new IntersectionObserver(es => { if (es.some(e => e.isIntersecting)) { obs.disconnect(); start(); } }, { rootMargin: "200px" });
  obs.observe(stageEl);
}

function start() {
  const canvas = renderer.domElement;
  renderer.setPixelRatio(Math.min(devicePixelRatio, 2));
  renderer.setClearColor(0x000000, 0);
  renderer.toneMapping = THREE.NeutralToneMapping;
  renderer.toneMappingExposure = 1.0;
  renderer.shadowMap.enabled = true;
  renderer.shadowMap.type = THREE.VSMShadowMap;
  canvas.setAttribute("role", "img");
  canvas.setAttribute("tabindex", "0");
  canvas.setAttribute("aria-label", "The model in 3D. " + $("stageKeys").textContent);
  canvas.setAttribute("aria-describedby", "stageKeys");
  canvas.style.touchAction = "pan-y";  // vertical swipes scroll the page; sideways drags and pinches turn and zoom
  stageEl.prepend(canvas);

  const scene = new THREE.Scene();
  const camera = new THREE.PerspectiveCamera(30, 1, 0.001, 20);
  const pmrem = new THREE.PMREMGenerator(renderer);
  scene.environment = pmrem.fromScene(new RoomEnvironment(), 0.04).texture;
  scene.environmentIntensity = RIG.room;
  const key = new THREE.DirectionalLight(0xffffff, RIG.key[2]), fill = new THREE.DirectionalLight(0xfff4ea, RIG.fill[2]),
    rim = new THREE.DirectionalLight(0xffffff, RIG.rim[2]);
  key.castShadow = true;
  key.shadow.mapSize.set(1024, 1024);
  key.shadow.radius = 10;
  key.shadow.blurSamples = 16;
  key.shadow.bias = -0.0004;
  scene.add(key, key.target, fill, fill.target, rim, rim.target);
  const catcher = new THREE.Mesh(new THREE.PlaneGeometry(1, 1),
    new THREE.ShadowMaterial({ color: 0x17212b, opacity: 0.32, transparent: true, depthWrite: false, toneMapped: false }));
  catcher.rotation.x = -Math.PI / 2;
  catcher.receiveShadow = true;
  catcher.renderOrder = -1;
  scene.add(catcher);
  const dark = matchMedia("(prefers-color-scheme: dark)");
  const shade = () => { catcher.material.opacity = dark.matches ? 0.55 : 0.32; dirty = true; };
  dark.addEventListener?.("change", shade);

  const controls = new OrbitControls(camera, canvas);
  controls.enableDamping = !reduced;
  controls.enablePan = false;
  controls.maxPolarAngle = Math.PI / 2 - 0.06;  // never under the table: Turn it over shows the underside

  const matPart = new THREE.MeshStandardMaterial({ color: data.look.part, roughness: 0.62, metalness: 0 });
  const matThing = new THREE.MeshStandardMaterial({ color: data.look.contents, roughness: 0.45, metalness: 0 });
  const draco = new DRACOLoader().setDecoderPath(data.draco);
  const loader = new GLTFLoader().setDRACOLoader(draco);
  const cache = new Map();
  const load = url => {
    if (!cache.has(url)) cache.set(url, new Promise((ok, fail) => loader.load(url, g => ok(g.scene), undefined, fail)));
    return cache.get(url);
  };

  // what's on the stage: turner (turns the part over about its middle) > lift (keeps it on the ground) > model
  const turner = new THREE.Group(), lift = new THREE.Group();
  turner.add(lift);
  scene.add(turner);
  let model = null, copy = null, variant = null, dirty = true, live = false, moved = false;
  const state = { contents: true, stack: false, explode: 0, explodeGoal: 0, turn: 0, turnGoal: 0 };
  const parts = { contents: [], magnets: [], part: [] };

  function dress(root) {
    parts.contents = []; parts.magnets = []; parts.part = [];
    root.traverse(o => {
      if (!o.isMesh) return;
      o.castShadow = true;
      o.receiveShadow = true;
      if (o.name.startsWith("contents-")) { o.material = matThing; parts.contents.push(o); } else if (o.name.startsWith("magnet-")) { o.material = matThing; parts.magnets.push(o); } else { o.material = matPart; parts.part.push(o); }
      o.userData.home = o.position.clone();
    });
  }

  const box = new THREE.Box3(), size = new THREE.Vector3(), centre = new THREE.Vector3();
  let height = 0.02;
  function place() {
    // the part's middle at the turner's origin, so turning it over keeps it in place; then onto the ground
    if (!model) return;
    lift.position.set(0, 0, 0);
    turner.position.set(0, 0, 0);
    turner.rotation.x = 0;
    turner.updateMatrixWorld(true);
    box.setFromObject(model);
    box.getCenter(centre);
    box.getSize(size);
    height = size.y;
    lift.position.set(-centre.x, -centre.y, -centre.z);
    turner.position.set(0, size.y / 2, 0);
    ground();
  }
  const seen = new THREE.Box3();
  function visibleBox(target) {
    target.makeEmpty();
    turner.updateMatrixWorld(true);
    turner.traverse(o => { if (o.isMesh && o.visible && isShown(o)) target.expandByObject(o); });
    return target;
  }
  const isShown = o => { for (let p = o; p; p = p.parent) if (!p.visible) return false; return true; };
  function ground() {
    // keep the lowest point on the table as the part turns over, and the shadow's catcher under it
    turner.updateMatrixWorld(true);
    visibleBox(seen);
    if (seen.isEmpty()) return;
    turner.position.y -= seen.min.y;
    turner.updateMatrixWorld(true);
    visibleBox(seen);
    const reach = Math.max(seen.max.x - seen.min.x, seen.max.z - seen.min.z, seen.max.y - seen.min.y);
    catcher.position.set((seen.min.x + seen.max.x) / 2, 0, (seen.min.z + seen.max.z) / 2);
    catcher.scale.set(reach * 4, reach * 4, 1);
    const c = key.shadow.camera;
    c.left = c.bottom = -reach * 1.2;
    c.right = c.top = reach * 1.2;
    c.near = reach * 0.1;
    c.far = reach * 10;
    c.updateProjectionMatrix();
    reachNow = reach;
    dirty = true;
  }
  let reachNow = 0.1;
  // the key keeps its place against the camera: its bearing from the camera's, at its height, aimed at the part
  function aimKey() {
    const tg = controls.target, o = camera.position.clone().sub(tg), base = Math.atan2(o.x, o.z), d = reachNow * 4;
    for (const [l, [a, e]] of [[key, RIG.key], [fill, RIG.fill], [rim, RIG.rim]]) {
      l.position.set(tg.x + d * Math.cos(e) * Math.sin(base + a), d * Math.sin(e), tg.z + d * Math.cos(e) * Math.cos(base + a));
      l.target.position.set(tg.x, 0, tg.z);
    }
  }

  // look at what's shown along `back` (from the target toward the camera), as close as fits its box at this aspect
  function fitFor(back, pad = 1.12) {
    visibleBox(seen);
    const c = seen.getCenter(new THREE.Vector3());
    const right = new THREE.Vector3().crossVectors(new THREE.Vector3(0, 1, 0), back).normalize();
    const up = new THREE.Vector3().crossVectors(back, right);
    const tv = Math.tan(THREE.MathUtils.degToRad(camera.fov) / 2), th = tv * camera.aspect;
    let dist = 0;
    for (const x of [seen.min.x, seen.max.x]) for (const y of [seen.min.y, seen.max.y]) for (const z of [seen.min.z, seen.max.z]) {
      const p = new THREE.Vector3(x, y, z).sub(c), along = p.dot(back);
      dist = Math.max(dist, along + Math.abs(p.dot(right)) * pad / th, along + Math.abs(p.dot(up)) * pad / tv);
    }
    return { target: c, dist, size: seen.getSize(new THREE.Vector3()).length() };
  }
  const front = () => new THREE.Vector3(Math.sin(VIEW.az) * Math.cos(VIEW.el), Math.sin(VIEW.el), Math.cos(VIEW.az) * Math.cos(VIEW.el));
  function frame(keepAngle) {
    const back = keepAngle ? camera.position.clone().sub(controls.target).normalize() : front();
    const { target, dist, size } = fitFor(back);
    controls.target.copy(target);
    camera.position.copy(target).addScaledVector(back, dist);
    camera.near = size / 100;
    camera.far = size * 30;
    camera.updateProjectionMatrix();
    controls.minDistance = dist * 0.35;
    controls.maxDistance = dist * 2.5;
    controls.update();
    dirty = true;
  }
  const fit = () => {
    const w = stageEl.clientWidth, h = stageEl.clientHeight;
    if (!w || !h) return;
    renderer.setSize(w, h, false);
    camera.aspect = w / h;
    camera.updateProjectionMatrix();
    if (model) frame(moved);
    dirty = true;
  };
  new ResizeObserver(fit).observe(stageEl);

  function apply() {
    // contents shown or not; exploded: stand-ins lifted clear of the part, magnets dropped below their feet
    const e = state.explode;
    for (const o of parts.contents) { o.visible = state.contents && state.turn < 0.5;  // turned over, nothing stays in it
      o.position.y = o.userData.home.y + e * (height * 0.9 + 0.01) / scaleOf(o); }
    for (const o of parts.magnets) { o.visible = e > 0.001 || state.turn > 0.5; o.position.y = o.userData.home.y - e * 0.014 / scaleOf(o); }
    if (copy) copy.visible = state.stack;
    turner.rotation.x = state.turn * Math.PI;
    ground();
  }
  // glTF nodes may carry a scale; a node's offset is in its parent's units
  const scaleOf = o => { const s = new THREE.Vector3(); (o.parent || o).getWorldScale(s); return s.y || 1; };

  async function show(id, first = false) {
    const v = data.variants.find(x => x.id === id);
    variant = v;
    say("Loading the 3D model");
    try {
      const src = await load(v.glb);
      if (variant !== v) return;
      if (model) lift.remove(model);
      if (copy) lift.remove(copy);
      model = src.clone(true);
      dress(model);
      lift.add(model);
      copy = null;
      if (v.stack) {  // a second one stacked on its lip: the part alone, at the stacking height
        copy = src.clone(true);
        copy.traverse(o => {
          if (/^(contents|magnets)$/.test(o.name) || /^(contents|magnet)-/.test(o.name)) o.visible = false;
          else if (o.isMesh) { o.material = matPart; o.castShadow = o.receiveShadow = true; }
        });
        copy.position.y += v.stack * MM;
        copy.visible = state.stack;
        lift.add(copy);
      }
      state.turn = state.turnGoal = 0;
      $("turnOver").setAttribute("aria-pressed", "false");
      place();
      apply();
      frame(!first && moved);
      say("");
      stageEl.dataset.state = "live";
      live = true;
      for (const b of stageEl.querySelectorAll("button")) b.disabled = false;
      for (const b of document.querySelectorAll(".controls button")) b.disabled = false;
    } catch (err) {
      say("The 3D model didn't load; the picture shows the part instead.");
      console.error(err);
    }
  }

  // --- the controls: sizes, contents, stacked, exploded, turn it over, and turning without a drag (WCAG 2.5.7)
  const tween = (prop, goal) => { state[prop + "Goal"] = goal; if (reduced) state[prop] = goal; dirty = true; };
  for (const b of document.querySelectorAll("[data-variant]")) {
    b.addEventListener("click", () => {
      for (const o of document.querySelectorAll("[data-variant][role=radio]")) o.setAttribute("aria-checked", String(o === b));
      for (const t of document.querySelectorAll(".titleblock")) t.hidden = t.dataset.variant !== b.dataset.variant;
      show(b.dataset.variant);
    });
  }
  for (const b of document.querySelectorAll(".controls [data-act]")) {
    b.disabled = true;
    b.addEventListener("click", () => {
      const on = b.getAttribute("aria-pressed") !== "true";
      b.setAttribute("aria-pressed", String(on));
      const act = b.dataset.act;
      if (act === "contents") { state.contents = on; apply(); }
      if (act === "stack") { state.stack = on; apply(); frame(moved); }
      if (act === "explode") { tween("explode", on ? 1 : 0); }
    });
  }
  $("turnOver").addEventListener("click", e => {
    const on = e.currentTarget.getAttribute("aria-pressed") !== "true";
    e.currentTarget.setAttribute("aria-pressed", String(on));
    tween("turn", on ? 1 : 0);
  });
  const STEP = THREE.MathUtils.degToRad(15), TILT = THREE.MathUtils.degToRad(10), sph = new THREE.Spherical();
  function orbit(dTheta, dPhi) {
    if (!live) return;
    sph.setFromVector3(camera.position.clone().sub(controls.target));
    sph.theta += dTheta;
    sph.phi = Math.min(controls.maxPolarAngle, Math.max(0.12, sph.phi + dPhi));
    camera.position.copy(controls.target).add(new THREE.Vector3().setFromSpherical(sph));
    camera.lookAt(controls.target);
    moved = true;
    dirty = true;
  }
  function zoom(f) {
    if (!live) return;
    const o = camera.position.clone().sub(controls.target);
    camera.position.copy(controls.target).add(o.setLength(Math.min(controls.maxDistance, Math.max(controls.minDistance, o.length() * f))));
    moved = true;
    dirty = true;
  }
  $("turnLeft").addEventListener("click", () => orbit(STEP * 2, 0));
  $("turnRight").addEventListener("click", () => orbit(-STEP * 2, 0));
  canvas.addEventListener("keydown", e => {
    if (e.altKey || e.ctrlKey || e.metaKey) return;
    const act = { ArrowLeft: () => orbit(STEP, 0), ArrowRight: () => orbit(-STEP, 0), ArrowUp: () => orbit(0, -TILT),
      ArrowDown: () => orbit(0, TILT), Home: () => { moved = false; frame(false); }, "+": () => zoom(0.88), "=": () => zoom(0.88),
      "-": () => zoom(1.14), PageUp: () => zoom(0.88), PageDown: () => zoom(1.14) }[e.key];
    if (!act) return;
    e.preventDefault();
    act();
  });
  controls.addEventListener("start", () => { moved = true; });
  controls.addEventListener("change", () => { dirty = true; });

  // draw only when something changed: a drag, damping settling, a toggle easing in
  const ease = (a, b, k) => Math.abs(b - a) < 0.002 ? b : a + (b - a) * k;
  renderer.setAnimationLoop(() => {
    let changed = false;
    for (const p of ["explode", "turn"]) {
      const g = state[p + "Goal"];
      if (state[p] !== g) { state[p] = ease(state[p], g, 0.16); changed = true; }
    }
    if (changed) { apply(); if (state.turn === state.turnGoal && state.explode === state.explodeGoal) frame(moved); }
    if (controls.update() || changed) dirty = true;
    if (!dirty) return;
    aimKey();
    renderer.render(scene, camera);
    dirty = false;
  });
  shade();
  fit();
  show(data.default, true);
}
