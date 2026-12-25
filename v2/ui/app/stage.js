// The 3D picture: one canvas, transparent in the menus so that the flat colour field and its type (HTML) sit behind the robots.
import * as THREE from 'three'
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js'
import { MeshoptDecoder } from 'three/addons/libs/meshopt_decoder.module.js'
import { clone } from 'three/addons/utils/SkeletonUtils.js'
import { Bodies } from './bodies.js'
import { clear } from './clear.js'
import { Loose } from './loose.js'

const V = () => new THREE.Vector3(), a = V(), b = V(), d = V(), up = V(), q = new THREE.Quaternion(), pq = new THREE.Quaternion()
export const ease = x => 1 - (1 - x) ** 4
const mix = (x, y, k) => x + (y - x) * k
const LOOPS = new Set(['idle', 'select', 'walk_f', 'walk_b', 'block', 'block_low', 'duck', 'win_a_hold', 'win_b_hold', 'jump_apex', 'jump_rise', 'jump_fall', 'one_leg_L', 'one_leg_R', 'no_legs', 'one_leg_L_f', 'one_leg_R_f', 'one_leg_L_b', 'one_leg_R_b', 'no_legs_f', 'no_legs_b'])

class Bot {
  constructor(model, clips, prefix) {
    this.root = new THREE.Group(); this.root.add(model); this.prefix = prefix; this.parts = []; this.rods = []; this.bones = {}; this.lost = new Set(); this.face = 1
    const isPart = o => o?.name.startsWith(prefix) && !o.name.startsWith(prefix + 'rig')
    this.rest = new Map(); model.traverse(o => { this.bones[o.name] ??= o; if (o.isBone) this.rest.set(o, { p: o.position.toArray(), q: o.quaternion.toArray() }); if (o.isMesh) { o.frustumCulled = false; o.castShadow = !/decal|glow|glass/.test(o.name); o.receiveShadow = true } })
    model.traverse(o => { if (isPart(o) && !isPart(o.parent)) this.parts.push(o) })
    for (const n in this.bones) if (/^act_.*_a$/.test(n)) { const o = this.bones[n.slice(0, -1) + 'b']; if (o) this.rods.push([this.bones[n], o], [o, this.bones[n]]) }
    this.mixer = new THREE.AnimationMixer(model); this.act = {}
    for (const c of clips) this.act[c.name] = this.mixer.clipAction(c)
    this.cur = null; this.old = null; this.k = 1; this.show()
  }
  show() {
    const p = this.prefix.length
    for (const o of this.parts) {
      const n = o.name.slice(p).replace(/_\d+$/, '').replace(/_glow$|_glass$/, ''), flip = n.startsWith('decal_flip'), m = n.replace(/^decal_(flip_)?/, '')
      const gone = [...this.lost].some(l => m === l || (l.startsWith('arm') && m === 'pauldron' + l.slice(3)) || (l.startsWith('leg') && m === 'shin' + l.slice(3)))
      o.visible = n.startsWith('wound_') ? this.lost.has(n.slice(6)) : !n.startsWith('cap_') && !(n.startsWith('decal') && flip === (this.face > 0)) && !gone
    }
  }
  setLost(list) { const s = list.join(); if (s !== [...this.lost].join()) { this.lost = new Set(list); this.show() } }
  setFace(f) { if (f !== this.face) { this.face = f; this.show() } this.root.scale.x = Math.abs(this.root.scale.x) * f }
  // clip at a given frame, cross-faded over `blend` seconds
  pose(name, frame, blend, dt, restart) {
    if (!this.act[name]) name = 'idle'
    if (name !== this.cur || restart) { if (this.old && this.old !== name) this.act[this.old].stop(); if (this.cur !== name) this.old = this.cur; this.cur = name; this.k = this.old && blend ? 0 : 1; this.act[name].reset().play() }
    this.k = blend ? Math.min(1, this.k + dt / blend) : 1
    const A = this.act[name], len = A.getClip().duration, w = this.k * this.k * (3 - 2 * this.k); let t = frame / 60
    A.loop = THREE.LoopRepeat; A.paused = true; A.time = LOOPS.has(name) ? ((t % len) + len) % len : Math.min(Math.max(t, 0), len - 1e-4); A.setEffectiveWeight(this.old ? w : 1)
    if (this.old) { this.act[this.old].paused = true; this.act[this.old].setEffectiveWeight(1 - w); if (w >= 1) { this.act[this.old].stop(); this.old = null } }
    this.mixer.update(0)
  }
  settle(dt) { const h = this.hold; if (!h) return; h.t += dt; const k = 1 - ease(Math.min(1, h.t / .5)); h.b.forEach((b, i) => b.quaternion.slerp(h.q[i], k)); if (k <= 0) this.hold = null } // coming from the living home screen: the last pose fades out
  len(name) { return (this.act[name]?.getClip().duration || 0) * 60 }
  // piston halves point at each other. Worked out in the parent's frame, which also holds for a mirrored robot.
  aim() { for (const [o, t] of this.rods) { t.getWorldPosition(b); o.parent.worldToLocal(b); d.subVectors(b, o.position).normalize(); up.set(0, 1, 0).applyQuaternion(o.quaternion); pq.setFromUnitVectors(up, d); o.quaternion.premultiply(pq); o.updateMatrixWorld(true) } }
}

export class Stage {
  constructor(canvas) {
    this.canvas = canvas; this.T = THREE
    const r = this.r = new THREE.WebGLRenderer({ canvas, antialias: true, alpha: true, premultipliedAlpha: true })
    r.toneMapping = THREE.ACESFilmicToneMapping; r.toneMappingExposure = 1.02; r.setClearColor(0, 0)
    r.shadowMap.enabled = true; r.shadowMap.type = THREE.PCFShadowMap
    this.scene = new THREE.Scene(); this.cam = new THREE.PerspectiveCamera(20, 1, .1, 120); this.bots = []; this.guests = [] // guests: drawn too, but on the way out (pick/life.js)
    this.view = null; this.from = null; this.to = null; this.t = 1; this.quality = 'high'; this.arenaOpen = 0
    this.envs(); this.lights(); this.floor()
  }
  envs() { // soft boxes seen only in reflections: a studio with black flags, and the roof's signs
    const g = new THREE.PMREMGenerator(this.r), make = (bg, ground, list) => {
      const s = new THREE.Scene(); s.background = new THREE.Color(bg)
      for (const [c, i, x, y, z, w, h] of list) { const m = new THREE.Mesh(new THREE.PlaneGeometry(w, h), new THREE.MeshBasicMaterial({ color: new THREE.Color(c).multiplyScalar(i), side: 2 })); m.position.set(x, y, z); m.lookAt(0, 1, 0); s.add(m) }
      const f = new THREE.Mesh(new THREE.CircleGeometry(12, 32), new THREE.MeshBasicMaterial({ color: ground })); f.rotation.x = -Math.PI / 2; s.add(f); return g.fromScene(s, .015).texture }
    this.env = {
      studio: make('#15130f', '#4a3c22', [['#fff6e8', 10, -4.5, 4.6, 4, 2.2, 3.6], ['#ffffff', 5, 0, 7, .5, 6, 1.6], ['#ffffff', 7, 5.5, 2.4, -2.6, 1.1, 5], ['#ffffff', 6, -5.8, 2.4, -2.8, 1, 5], ['#fff0dd', 1.4, 5, 1.5, 4.5, 3, 3]]),
      neon: make('#161c2e', '#14161c', [['#ffe3c0', 9, -4, 5, 4, 2.4, 2], ['#5fd8f2', 6, -6, 2.6, -3, 1.2, 4.5], ['#ff4fae', 4.5, 6, 2.4, -3, 1.2, 4.5], ['#7d8cc8', 1.6, 0, 7, 0, 7, 4], ['#8fa0d8', .9, 0, 2, 8, 6, 3]]),
    }
    this.scene.environment = this.env.studio
  }
  lights() {
    const s = this.scene, key = this.key = new THREE.DirectionalLight('#fff4e2', 4.2); key.castShadow = true
    Object.assign(key.shadow.camera, { left: -4.6, right: 4.6, top: 3.4, bottom: -2.4, near: 1, far: 22 }); key.shadow.bias = -.0005; key.shadow.normalBias = .014; key.shadow.radius = 3
    this.rimA = new THREE.DirectionalLight('#ffffff', 3); this.rimB = new THREE.DirectionalLight('#ffffff', 2); this.hemi = new THREE.HemisphereLight('#fff', '#a80', .5)
    this.rimA.position.set(-5, 3.6, -4.5); this.rimB.position.set(5, 3, -4.5)
    this.flash = new THREE.PointLight('#ffd9a0', 0, 6, 2); s.add(key, key.target, this.rimA, this.rimB, this.hemi, this.flash)
  }
  floor() {
    this.shadeMat = new THREE.ShadowMaterial({ color: '#a45a00', opacity: .85, transparent: true, depthWrite: false })
    // shadow on floor and back wall; each half of a split field has its own shadow colour
    this.split = { value: 1e9 }; this.shade2 = { value: new THREE.Color() }; this.op2 = { value: .44 }; this.past = { value: 0 } // past: so many pixels behind the split stay free of shadow
    this.shadeMat.onBeforeCompile = s => { s.uniforms.split = this.split; s.uniforms.shade2 = this.shade2; s.uniforms.op2 = this.op2; s.uniforms.past = this.past
      s.fragmentShader = s.fragmentShader.replace('uniform vec3 color;', 'uniform vec3 color;uniform vec3 shade2;uniform float split,op2,past;').replace('vec4( color, opacity', 'vec4( gl_FragCoord.x > split ? shade2 : color, (gl_FragCoord.x > split ? op2 * (past > 0. ? smoothstep(split + past * .9, split + past, gl_FragCoord.x) : 1.) : opacity)') }
    const f = this.ground = new THREE.Mesh(new THREE.PlaneGeometry(40, 20), this.shadeMat); f.rotation.x = -Math.PI / 2; f.receiveShadow = true; f.renderOrder = -5
    const w = this.wall = new THREE.Mesh(new THREE.PlaneGeometry(40, 14), this.shadeMat); w.position.set(0, 7, -1.15); w.receiveShadow = true; w.renderOrder = -5
    this.scene.add(f, w)
    // soft contact patches under the feet
    const c = document.createElement('canvas'); c.width = c.height = 128; const x = c.getContext('2d'), g = x.createRadialGradient(64, 64, 0, 64, 64, 64); g.addColorStop(0, 'rgba(0,0,0,.95)'); g.addColorStop(.45, 'rgba(0,0,0,.5)'); g.addColorStop(1, 'rgba(0,0,0,0)'); x.fillStyle = g; x.fillRect(0, 0, 128, 128)
    this.dotTex = new THREE.CanvasTexture(c)
  }
  async load(progress) {
    const got = {}, TOTAL = 8399476 + 1461756 // volt.glb, moves.glb
    const file = async u => { const r = await fetch(u); if (!r.ok) throw Error(u + ' ' + r.status); const parts = [], rd = r.body.getReader(); let n = 0
      for (;;) { const { done, value } = await rd.read(); if (done) break; parts.push(value); n += value.length; got[u] = n; progress(Math.min(.98, Object.values(got).reduce((x, y) => x + y, 0) / TOTAL)) } return new Blob(parts) }
    const L = this.prep(), glb = async u => L.parseAsync(await (await file(u)).arrayBuffer(), '')
    const [volt, moves] = await Promise.all([glb('/assets/volt.glb'), glb('/assets/moves.glb')])
    volt.scene.traverse(o => { if (o.isMesh) for (const t of ['map', 'normalMap', 'roughnessMap']) if (o.material[t]) o.material[t].anisotropy = 8 })
    clear(moves.animations, volt.scene); this.moves = moves.animations; this.volt = new Bot(volt.scene, moves.animations, 'volt_'); this.twin = new Bot(clone(volt.scene), moves.animations, 'volt_')
    for (const b of [this.volt, this.twin]) b.paint = this.repaint(b.root) // robots without a model of their own yet: Volt's body in their colour, as in the fight
    this.volt.root.traverse(o => { if (o.isMesh && /light/.test(o.material.name)) this.eye ??= o.material })
    this.enter(this.volt); this.enter(this.twin); progress(1); this.ready = true
  }
  prep() { // what every body needs. The practice room can begin with one of the nine, before Volt is here
    if (this.gltf) return this.gltf; const L = this.gltf = new GLTFLoader().setMeshoptDecoder(MeshoptDecoder)
    this.enter = x => { x.root.visible = false; x.dots = [0, 1].map(() => { const m = new THREE.Mesh(new THREE.PlaneGeometry(.62, .34), new THREE.MeshBasicMaterial({ map: this.dotTex, transparent: true, depthWrite: false, opacity: .7, toneMapped: false })); m.rotation.x = -Math.PI / 2; m.renderOrder = -4; this.scene.add(m); return m }); this.scene.add(x.root); return x }
    this.own = new Bodies(this, async u => { const x = await fetch(u); if (!x.ok) throw Error(u + ' ' + x.status); return L.parseAsync(await x.arrayBuffer(), '') }, (m, clips, prefix) => this.enter(new Bot(m, clips, prefix))); return L
  }
  // Yellow paint becomes the given colour; steel, rubber and dirt stay. The same rule as in engine/shaders/mesh.wgsl
  repaint(root) { const u = { to: { value: new THREE.Color('#ffbb0e') }, on: { value: 0 } }
    root.traverse(o => { if (!o.isMesh || !o.material.map) return; const m = o.material = o.material.clone(); m.onBeforeCompile = s => { s.uniforms.paintTo = u.to; s.uniforms.paintOn = u.on
      s.fragmentShader = s.fragmentShader.replace('#include <common>', '#include <common>\nuniform vec3 paintTo;uniform float paintOn;').replace('#include <metalnessmap_fragment>', `#include <metalnessmap_fragment>
        { vec3 c=diffuseColor.rgb; float hi=max(c.r,max(c.g,c.b)), y=smoothstep(.45,.8,(hi-c.b)/max(hi,.001))*smoothstep(.03,.12,hi)*smoothstep(.22,.42,c.g/max(c.r,.001))*(1.-smoothstep(.25,.6,metalnessFactor)); diffuseColor.rgb=mix(c,paintTo*min(hi*1.15,1.25),y*paintOn); }`) }; m.customProgramCacheKey = () => 'repaint' })
    return hex => { u.on.value = hex ? 1 : 0; if (hex) u.to.value.set(hex) } }
  // studio: flat field, hard key from the left. neon: the roof's floodlight, magenta and cyan rims.
  mood(m) {
    if (this.now === m) return; this.now = m; const n = m === 'neon', s = this.scene; s.environment = this.env[m]; s.environmentIntensity = n ? .8 : .72
    this.key.color.set(n ? '#ffe2c2' : '#fff3df'); this.key.intensity = n ? 2.5 : 4.4; this.key.position.set(...(n ? [-3.6, 5.6, 5.2] : [-5.4, 4.7, 6.2]))
    this.rimA.color.set(n ? '#4fd0f0' : '#ffffff'); this.rimA.intensity = n ? 3.2 : 3.4; this.rimB.color.set(n ? '#ff3f9e' : '#ffffff'); this.rimB.intensity = n ? 2.8 : 2.6; this.hemi.intensity = n ? .25 : .95
    this.wall.visible = !n; this.shadeMat.opacity = n ? .72 : .44
    if (n) { this.shadeKeep = this.shadeMat.color.clone(); this.shadeMat.color.set('#04050a'); this.shade2.value.set('#04050a'); this.op2.value = .72 }
  }
  get() { this.volt.paint(''); return this.volt }
  robot(slot, f, pose) { if (f.own) return this.own.get(f, pose, slot); const b = slot ? this.twin : this.volt; b.paint(f.ready && !f.other ? '' : f.paint); return b } // slot 0: the only one, or the left one
  everyone() { return [this.volt, this.twin, ...(this.own?.all() || [])].filter(Boolean) }
  // cast = [{bot, x, z, yaw, face, height}]
  cast(list) { const on = new Set(list.map(l => l.bot)); for (const x of this.everyone()) x.root.visible = on.has(x); this.bots = list; for (const l of list) l.bot.root.visible = true }
  size(w, h) { this.w = w; this.h = h; const dpr = window.devicePixelRatio || 1; this.pr = { low: Math.min(1, dpr) * .75, medium: Math.min(dpr, 1.5), high: Math.min(Math.max(dpr, 1.5), 2) }[this.quality]; this.r.setPixelRatio(this.pr); this.r.setSize(w, h, false)
    const n = { low: 1024, medium: 2048, high: 4096 }[this.quality]; if (this.key.shadow.mapSize.x !== n) { this.key.shadow.mapSize.set(n, n); this.key.shadow.map?.dispose(); this.key.shadow.map = null } }
  // A shot as numbers: camera and the lens shift that puts world (0,0,0) at a pixel.
  shot({ ppm, x, y, eye = 1.5, dist = 11, look = 1 }) {
    const f = 2 * Math.atan(this.h / 2 / (ppm * Math.hypot(dist, eye - look))), c = new THREE.PerspectiveCamera(f * 180 / Math.PI, this.w / this.h, .1, 100); c.position.set(0, eye, dist); c.lookAt(0, look, 0); c.updateMatrixWorld()
    const p = V().set(0, 0, 0).project(c); return { px: 0, py: eye, pz: dist, tx: 0, ty: look, tz: 0, fov: c.fov, ox: (p.x * .5 + .5) * this.w - x, oy: (.5 - p.y * .5) * this.h - y }
  }
  go(view, time = .9) { if (!this.view || !time) { this.view = { ...view }; this.t = 1; this.to = view } else { this.from = { ...this.view }; this.to = view; this.t = 0; this.time = time } }
  // what hangs and dangles on everybody in the picture (loose.js). Whoever was not in the last one begins at rest
  swing(dt, not) { this.n = (this.n || 0) + 1; this.swung = []; for (const l of [...this.bots, ...this.guests]) { const b = l.bot; if (b === not || b.still || this.swung.includes(b.loose)) continue; const s = b.loose ??= new Loose(b); if (s.seen !== this.n - 1) s.live = false; s.seen = this.n; s.step(dt, this.calm?.()); this.swung.push(s) } }
  // the last picture once more, for whoever wants to keep it (sweep.js)
  again() { for (const l of [...this.bots, ...this.guests]) l.bot.root.updateMatrixWorld(true); this.swing(0); this.r.render(this.scene, this.cam); for (const l of this.swung) l.undo() }
  frame(dt) {
    if (!this.to || !this.w) return
    if (this.t < 1) { this.t = Math.min(1, this.t + dt / this.time); const k = ease(this.t); for (const n in this.to) this.view[n] = mix(this.from[n] ?? this.to[n], this.to[n], k) } else Object.assign(this.view, this.to)
    if (this.alive?.active && this.alive.shards()) return
    if (this.alive?.active) { const live = this.alive.camera(); if (this.t < 1) this.to = live; else Object.assign(this.view, this.to = live) }
    const v = this.view, c = this.cam; c.position.set(v.px, v.py, v.pz); c.up.set(0, 1, 0); c.lookAt(v.tx, v.ty, v.tz); c.fov = v.fov; c.aspect = this.w / this.h; c.setViewOffset(this.w, this.h, v.ox, v.oy, this.w, this.h); c.updateProjectionMatrix()
    for (const x of this.everyone()) for (const m of x.dots) m.visible = false
    const alive = this.alive?.active ? this.alive : null;
    for (const l of [...this.bots, ...this.guests]) { if (alive && l.bot === alive.bot) continue; const r = l.bot.root; r.position.set(l.x || 0, l.y || 0, l.z || 0); r.scale.setScalar(l.s || 1); l.bot.setFace(l.face || 1); r.rotation.y = l.bot.still ? 0 : l.yaw || 0; l.bot.settle(dt); r.updateMatrixWorld(true); l.bot.aim()
      l.bot.dots.forEach((m, i) => { const f = l.bot.bones[i ? 'foot_R' : 'foot_L']; if (!f || l.bot.lost.has(i ? 'leg_R' : 'leg_L')) return; f.getWorldPosition(a); m.visible = true; m.position.set(a.x + .06 * (l.face || 1), .006, a.z); m.material.opacity = .75 * Math.max(0, 1 - Math.max(0, a.y - .13) * 2.4) }) }
    if (alive) alive.draw(c, this.scene)
    this.swing(dt, alive?.bot); this.r.render(this.scene, c); for (const l of this.swung) l.undo(); if (alive?.boom) alive.explode()
  }
}
