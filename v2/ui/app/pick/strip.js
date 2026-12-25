// The row of ten, alive: small bodies (assets/pick, tool/pick.mjs) in a canvas of their own that lies behind the ten links; each link is a window onto its robot. Comes after everything else has loaded; until then, and on phones,
// with a data saver, reduced motion or low quality, the pictures stay (life.js, pick.css).
import * as THREE from 'three'
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js'
import { MeshoptDecoder } from 'three/addons/libs/meshopt_decoder.module.js'
import { Actor } from './actor.js'
import { ACTS } from './acts.js'
import { Steam } from '../alive/steam.js'
import { rng } from '../alive/math.js'
import { FIGHTERS, ground } from '../data.js'
// how he stands in his window: height of the picture in metres, how far his head's joint lies below the top (0 to 1), which way he is turned (degrees, + to the viewer's right)
const FRAME = { volt: [.80, .46, 16], ronin: [.74, .52, -14], halo: [.78, .52, 14], titan: [1.12, .46, 14], viper: [.72, .50, -14], echo: [.80, .62, 16], frost: [.94, .46, -12], anubis: [.80, .60, 14], brass: [1.04, .54, 12], onyx: [1.02, .46, -16] }
const LIFT = { anubis: .36, viper: .28, ronin: .12, frost: .16, titan: .12, halo: .04 } // in the row only the upper half of him is seen: his hands come up that much, in arm lengths
const v = new THREE.Vector3(), D = Math.PI / 180
export class Strip {
  constructor(sound) { this.sound = sound; this.on = false; this.bots = new Map(); this.half = 0; this.passes = {}; this.hot = null; this.since = 0; this.wait = 3 }
  async load(live) { // live(): is the page still there? One robot after the other, so that nothing stutters
    const c = this.canvas = document.createElement('canvas'); c.className = 'stripe'; c.setAttribute('aria-hidden', 'true'); const r = this.r = new THREE.WebGLRenderer({ canvas: c, antialias: true, alpha: false, preserveDrawingBuffer: true, powerPreference: 'low-power' })
    r.toneMapping = THREE.ACESFilmicToneMapping; r.toneMappingExposure = 1.02; r.autoClear = false; r.setScissorTest(true); c.addEventListener('webglcontextlost', () => { this.dead = true; this.detach() })
    const s = this.scene = new THREE.Scene(), key = new THREE.DirectionalLight('#fff3df', 3.6), a = new THREE.DirectionalLight('#fff', 3), b = new THREE.DirectionalLight('#fff', 2.2), h = this.hemi = new THREE.HemisphereLight('#fff', '#888', 1.1); key.position.set(-3, 3.4, 5); a.position.set(-4, 3, -4); b.position.set(4, 3, -4); s.add(key, a, b, h)
    { const g = new THREE.PMREMGenerator(r), e = new THREE.Scene(); e.background = new THREE.Color('#15130f'); for (const [c, i, x, y, z, w, h] of [['#fff6e8', 10, -4.5, 4.6, 4, 2.2, 3.6], ['#ffffff', 5, 0, 7, .5, 6, 1.6], ['#ffffff', 7, 5.5, 2.4, -2.6, 1.1, 5], ['#ffffff', 6, -5.8, 2.4, -2.8, 1, 5], ['#fff0dd', 1.4, 5, 1.5, 4.5, 3, 3]]) { const m = new THREE.Mesh(new THREE.PlaneGeometry(w, h), new THREE.MeshBasicMaterial({ color: new THREE.Color(c).multiplyScalar(i), side: 2 })); m.position.set(x, y, z); m.lookAt(0, 1, 0); e.add(m) } s.environment = g.fromScene(e, .015).texture; s.environmentIntensity = .8; g.dispose() }
    this.cam = new THREE.PerspectiveCamera(10, 1, .5, 20); this.steam = new Steam(s, rng(7)); this.steam.m.visible = false
    const L = new GLTFLoader().setMeshoptDecoder(MeshoptDecoder)
    for (const f of FIGHTERS) { if (!live() || this.dead) return false
      const g = await L.loadAsync(`/assets/pick/${f.id}.glb`), root = new THREE.Group(), pose = g.parser.json.scenes[0].extras.pose, rest = new Map(), eyes = [], tex = new Set(); root.add(g.scene)
      g.scene.traverse(o => { if (o.isBone) rest.set(o, { p: o.position.toArray(), q: o.quaternion.toArray() }); if (o.isMesh) { o.frustumCulled = false; const m = o.material; for (const t of ['map', 'normalMap', 'roughnessMap', 'emissiveMap']) if (m[t]) { tex.add(m[t]); m[t].anisotropy = 4 } if (/_head|decal_head/.test(o.name) && (m.emissiveMap || m.emissive?.getHex())) { o.material = m.clone(); eyes.push([o.material, m.emissiveIntensity]) } } })
      for (const [b] of rest) { const p = pose[b.name]; if (p?.r) b.quaternion.fromArray(p.r); if (p?.t) b.position.fromArray(p.t) }
      for (const t of tex) { r.initTexture(t); await new Promise(ok => setTimeout(ok)) }
      root.visible = false; s.add(root); const act = new Actor(f.id, { root, rest }, { legs: false }), e = { id: f.id, f, root, act, eyes, col: new THREE.Color(ground(f)), at: null, blink: 1 + Math.random() * 4, head: g.scene.getObjectByName('head') }; e.root.updateMatrixWorld(true); e.root.rotation.y = -Math.PI / 2 + FRAME[f.id][2] * D; e.root.updateMatrixWorld(true); e.y = e.head.getWorldPosition(v).y; e.hx = v.x; this.bots.set(f.id, e)
      root.visible = true; r.compile(s, this.cam); root.visible = false; await new Promise(ok => setTimeout(ok, 30)) }
    return this.ready = true }
  attach(row) { this.row = row; row.prepend(this.canvas); this.size = ''; this.draw(0, true); row.classList.add('live'); this.on = true }
  detach() { this.row?.classList.remove('live'); this.canvas.remove(); this.on = false; this.row = null; this.hot = null }
  free() { this.detach(); this.scene.traverse(o => { if (o.isMesh || o.isPoints) { o.geometry.dispose(); for (const t of ['map', 'normalMap', 'roughnessMap', 'emissiveMap']) o.material[t]?.dispose?.(); o.material.dispose() } }); this.scene.environment.dispose(); this.r.dispose(); this.r.forceContextLoss(); this.bots.clear(); this.ready = false }
  // the pointer or the focus is on this one now (null: on none)
  over(id) { if (id === this.hot) return; const was = this.bots.get(this.hot); this.hot = id; this.since = 0; this.begged = false
    if (was && this.stayed) { const n = this.passes[was.id] = (this.passes[was.id] || 0) + 1; if (n >= 3) { this.passes[was.id] = 0; was.act.play('pass'); this.sound?.say(was.id, 'pass', { chip: true }) } else if (ACTS[was.id].after) was.act.play('after') } this.stayed = false }
  chosen(id, was) { this.passes[id] = 0; this.stayed = false; this.stare = { id, t: 2 }; const e = this.bots.get(id); if (e?.act.busy) e.act.stop() }
  // look: () => { pointer: {x, y} or null, up: x of the large robot whose turn it is, y } in pixels of the page
  frame(dt, look) { if (!this.on || this.dead) return
    this.since += dt; if (this.hot && this.since > .1) { const e = this.bots.get(this.hot); this.stayed ||= this.since > .3; if (e && !e.act.busy) { if (this.begged && this.since < this.again) ; else { const a = e.act.play('beg'); this.again = this.since + a.len + 1.2 + Math.random() * 1.6; if (this.begged || this.since > .1) this.sound?.say(this.hot, 'beg', { chip: true, after: .55 }); this.begged = true } } }
    if ((this.wait -= dt) < 0) { this.wait = 2.5 + Math.random() * 4.5; const l = [...this.bots.values()].filter(e => !e.act.busy && e.id !== this.hot); l[Math.random() * l.length | 0]?.act.play('idle') }
    if (this.stare && (this.stare.t -= dt) < 0) this.stare = null
    this.steam.tick(dt); this.draw(dt, false, look()) }
  draw(dt, still, look) {
    const row = this.row.getBoundingClientRect(), pr = Math.min(devicePixelRatio || 1, 2), key = [row.width, row.height, pr].join(), r = this.r, H = row.height; const anew = key !== this.size; if (anew) { this.size = key; r.setPixelRatio(pr); r.setSize(row.width, H, false) }
    const list = [...this.row.querySelectorAll('.chip')].map(c => { const e = this.bots.get(c.dataset.f), b = c.getBoundingClientRect(); e.was = e.at; e.at = { x: b.left - row.left, w: b.width, y: b.top - row.top, h: b.height, px: b.left, py: b.top }; return e })
    // who only stands there and breathes has his turn in every third picture, unless the windows themselves are moving
    const all = still || anew || !look || list.some(e => !e.was || Math.abs(e.was.w - e.at.w) + Math.abs(e.was.x - e.at.x) > .2) || list.some(e => e.act.act?.o.over), n = this.turn = (this.turn || 0) + 1; list.forEach((e, i) => { e.owed = Math.min(.1, (e.owed || 0) + dt); e.due = all || e.act.busy || e.id === this.hot || (e.after = (e.after || 0) - 1) > 0 || (n + i) % 3 === 0; if (e.act.busy) e.after = 20 })
    for (const e of list) { if (!e.due) continue; const dt = e.owed; e.owed = 0; const [tall, top, yaw] = FRAME[e.id], a = e.at, ppm = e.ppm = a.h / tall, wide = a.w > a.h * 1.35; e.cx = a.x + a.w * (wide ? .66 : .56); e.cy = a.y + a.h * top // where the head's joint is drawn
      const u = e.act.step(dt, n => this.sound?.small(e.id, n, (a.px + a.w / 2) / innerWidth)), head = [0, e.y, 0], k = u.look; for (const s of 'LR') if (u[s] && u[s].p[2] < .5) u[s].p = e.id === 'onyx' ? [u[s].p[0] * .75, u[s].p[1] - .25, u[s].p[2] + .85] : [u[s].p[0], u[s].p[1], Math.min(.62, u[s].p[2] + (LIFT[e.id] ?? .1))] /* Onyx crouches: his up is the page's forward */;  let t = [0, 0, 3]
      if (k === 'away') t = [Math.sign(yaw) * 3, .5, .8]; else if (k === 'down') t = [0, -.8, 1.4]; else if (k === 'up') t = [0, 1.2, 1.5]; else if (k !== 'you' && look) { const s = this.stare && this.stare.id !== e.id && this.bots.get(this.stare.id), p = s ? { x: s.at.px + s.at.w / 2, y: s.at.py + 40 } : look.pointer || look.up; t = [(p.x - row.left - e.cx) / ppm, (row.top + e.cy - p.y) / ppm, 1.5] }
      const spin = -Math.PI / 2 + yaw * D; e.root.rotation.y = spin; e.root.position.set((u.side ? 0 : 0) + u.z, u.y, u.x); const co = Math.cos(-spin), si = Math.sin(-spin), eye = [t[0] * co + t[2] * si, head[1] + t[1], t[2] * co - t[0] * si]
      if (!still || !e.posed) { e.act.body.frame(still ? .03 : dt, u, eye); e.posed = true }
      e.root.updateMatrixWorld(true)
      e.blink -= dt; if (e.id !== 'onyx') { const b = e.blink < 0 ? Math.min(1, Math.abs(e.blink + .07) / .07) : 1; for (const [m, i] of e.eyes) m.emissiveIntensity = i * (.06 + .94 * b); if (e.blink < -.14) e.blink = Math.random() < .2 ? .12 : 1.6 + Math.random() * 4 }
      const st = e.act.act?.o.steam; if (st && e.act.act.t > st[0] && e.act.act.t < st[1] && !e.puff) { e.puff = true; const pipe = e.root.getObjectByName('x_stack_R') || e.head; this.steam.jet(() => { pipe.getWorldPosition(v); return [[v.x, v.y + .12, v.z], [0, 1, 0]] }, st[1] - st[0], { speed: 1.5, size: .09, rate: 30, a: .8 }) } if (!st) e.puff = false }
    // windows; who leans into his neighbour's is drawn there once more
    const cam = this.cam, dist = 7; for (const e of list) if (e.due) this.window(e, e.at, cam, dist, true)
    for (const e of list) { if (!e.act.act?.o.over || Math.abs(e.act.u.z) < .02) continue; const n = list[list.indexOf(e) + Math.sign(e.act.u.z)]; if (n && Math.abs(n.at.y - e.at.y) < 2) this.window(e, n.at, cam, dist, false, n) } }
  window(e, w, cam, dist, clear) { const r = this.r, H = this.row.clientHeight, ppm = e.ppm, fov = 2 * Math.atan(w.h / 2 / ppm / dist); cam.fov = fov / D; cam.aspect = w.w / w.h; cam.position.set(0, e.y, dist); cam.rotation.set(0, 0, 0); cam.setViewOffset(w.w, w.h, w.w / 2 - (e.cx - w.x) + e.hx * ppm, w.h / 2 - (e.cy - w.y), w.w, w.h); cam.updateProjectionMatrix(); cam.updateMatrixWorld()
    const y = H - w.y - w.h; r.setViewport(w.x, y, w.w, w.h); r.setScissor(w.x, y, w.w, w.h); if (clear) { r.setClearColor(e.col, 1); r.clear() } else r.clearDepth(); this.hemi.groundColor.copy(e.col); e.root.visible = true; this.steam.m.visible = e.id === 'brass' && this.steam.p.some(q => q.t < q.life); this.steam.u.f.value = ppm * dist * r.getPixelRatio(); r.render(this.scene, cam); e.root.visible = false }
}
