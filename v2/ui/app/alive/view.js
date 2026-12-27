// The screen side of the living home screen: loads the skeleton into the performer, draws him, the wall behind him and the letters, reads the pointer.
import * as THREE from 'three'
import { Rig } from './rig.js'
import { Body } from './body.js'
import { Eye } from './eye.js'
import { Letters } from './letters.js'
import { Brain } from './brain.js'
import { Fun } from '../setfun/fun.js'
import { Glass } from './glass.js'
import { Shade } from './shade.js'
import { Steam } from './steam.js'
import { Burst, photo } from './burst.js'
import { Power } from './power.js'
import { Nudge } from './nudge.js'
import { Fingers } from './fingers.js'
import { clamp, mix, smooth, smoother, rng, add, sub, mul, dot, len, cross, unit, rot, slerp, Spring } from './math.js'

const WALL = 1.0, FAR = 9, NEAR = 3.6, EYE = 1.25, STEP = 1 / 60
const CLIPS = ['idle', 'jab_L', 'jab_R', 'jab_hook_L', 'jab_hook_R', 'jab_over_L', 'jab_over_R', 'upper', 'upper_L', 'roundhouse', 'backfist_R', 'backfist_L', 'sig_circuit_breaker', 'boot_R', 'boot_L', 'headbutt', 'block', 'block_perfect', 'hit_high', 'hit_mid', 'hit_heavy', 'low_L', 'low_R', 'win_a', 'win_b', 'select', 'duck_in', 'walk_f', 'walk_b', 'guard_break']

export class Home {
  constructor(stage, moves, { calm, seed, step, bus }) {
    this.stage = stage; this.bot = stage.volt; this.calm = calm; this.active = false; this.fixed = step || 0; this.seed = seed ?? (Math.random() * 2 ** 31 | 0); this.rand = rng(this.seed); this.bus = bus || (() => {})
    const bones = this.bonesDef = []; this.bone = []; this.bot.root.traverse(o => { if (o.isBone) { bones.push({ name: o.name, parent: o.parent.isBone ? o.parent.name : null, ...this.bot.rest.get(o) }); this.bone.push(o) } })
    this.rig = new Rig(bones); this.eye = new Eye(this.bot); this.body = new Body(this.rig, this.bake(moves), this.rand); this.letters = null
    this.brain = new Brain(this.body, this.rand, { emit: (n, d) => this.event(n, d), world: this }); this.body.on = (n, d) => this.brain.heard(n, d); this.lead = this.brain; this.room = '' // room 'desk': beside the settings, with a head of its own (desk.js) on the same body
    this.mouse = { x: -1, y: -1, in: false, vx: 0, vy: 0, t: 0, type: 'mouse' }; this.near = 0; this.nearTo = 0; this.talk = 0; this.saying = 0; this.speaking = () => false; this.shake = new Spring([0, 0, 0], 9, .16); this.lift = new Spring([0], 1.7, .9); this.follow = new Spring([0, 0], 1.25, .85); this.time = 0; this.left = 0; this.shadowOf = null
    this.body.roof = p => this.cam && !this.flip ? this.point(0, 6, p[2])[1] + 1.5 * clamp(this.near * 3) : 9
    this.set(); this.glass = new Glass(this.rand); this.steam = new Steam(stage.scene, this.rand); this.burst = new Burst(this, this.rand); this.dark = { t: 9 }; this.power = new Power(this) // the switch in his chest
    this.nudge = new Nudge(this)
    this.fingers = new Fingers(this) // touch screens: swipes, pulling, shaking the phone
    // the picture can come back at any moment: while it lies in pieces, whatever the user does brings the home screen back, and does nothing else
    // the press that wakes the screen up is used up by that: the rest of the same press must not land on the menu behind it
    const back = e => { const stop = () => { e.preventDefault(); e.stopImmediatePropagation() }, down = e.type === 'pointerdown' || e.type === 'keydown' && !e.repeat; if (this.broken) { stop(); const y = e.clientY ?? (e.touches?.[0] || e.changedTouches?.[0])?.clientY; if (y != null && !e.type.startsWith('key') && y < this.l.bar) return; this.eat = true; this.mend() } // who hammers at him would click the dark away: outside the menu it always plays to its end
       else if (this.eat) { if (down) { this.eat = false; return } stop(); if (e.type === 'click' || e.type === 'keyup') this.eat = false } }
    for (const n of ['pointerdown', 'mousedown', 'touchstart', 'keydown', 'pointerup', 'mouseup', 'keyup', 'click']) window.addEventListener(n, back, { capture: true, passive: false })
  }
  bake(anims) { // clips of the game as plain numbers, one row per engine frame
    const out = {}; for (const c of anims) { if (!CLIPS.includes(c.name)) continue; const n = Math.round(c.duration * 60), Q = this.rig.names.map(() => null), hips = []; for (const t of c.tracks) { const [b, prop] = t.name.split('.'), k = this.rig.i[b]; if (k == null) continue; const f = t.createInterpolant(new (t.getValueSize() === 4 ? Float32Array : Float32Array)(t.getValueSize())), row = []; for (let i = 0; i <= n; i++) { const v = Array.from(f.evaluate(Math.min(i / 60, c.duration))); row.push(prop === 'position' ? rot(this.rig.B[0], v) : v) } if (prop === 'position') { if (b === 'hips') hips.push(...row) } else Q[k] = row } out[c.name] = { n, Q, hips } } return out }

  // ---------- the set: one continuous sheet, so the shadow runs over the corner without a break
  set() {
    const s = this.stage, pts = [], r = .55; for (const z of [14, 6, 3, 1.5]) pts.push([z, 0]); for (let i = 0; i <= 14; i++) { const a = i / 14 * Math.PI / 2; pts.push([-WALL + r - Math.sin(a) * r, r - Math.cos(a) * r]) } for (const y of [1.2, 3, 8, 16]) pts.push([-WALL, y])
    const pos = [], nor = [], idx = []; pts.forEach(([z, y], i) => { const [z0, y0] = pts[Math.max(0, i - 1)], [z1, y1] = pts[Math.min(pts.length - 1, i + 1)], l = Math.hypot(z1 - z0, y1 - y0); for (const x of [-22, 22]) { pos.push(x, y, z); nor.push(0, (z0 - z1) / l, (y1 - y0) / l) } if (i) { const a = i * 2 - 2; idx.push(a, a + 1, a + 2, a + 1, a + 3, a + 2) } })
    const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3)); g.setAttribute('normal', new THREE.Float32BufferAttribute(nor, 3)); g.setIndex(idx)
    this.caps = [['hips', 'spine_03', .19], ['spine_03', 'neck', .27], ['head', 'head+', .15], ['upperarm_L', 'forearm_L', .13], ['forearm_L', 'hand_L', .105], ['upperarm_R', 'forearm_R', .13], ['forearm_R', 'hand_R', .105], ['hand_L', 'hand_L+', .10], ['hand_R', 'hand_R+', .10], ['thigh_L', 'shin_L', .11], ['shin_L', 'foot_L', .10], ['thigh_R', 'shin_R', .11], ['shin_R', 'foot_R', .10], ['foot_L', 'toe_L', .07], ['foot_R', 'toe_R', .07]]
    this.lamp = new Shade(s, this.bot); const u = this.su = { A: { value: this.caps.map(() => new THREE.Vector4()) }, B: { value: this.caps.map(() => new THREE.Vector3()) }, front: { value: new THREE.Vector3(0, 1.6, 6) }, amount: { value: new THREE.Vector3(.44, .16, .75) }, ...this.lamp.u }
    const m = this.mat = new THREE.ShaderMaterial({ transparent: true, depthWrite: false, toneMapped: false, uniforms: u, vertexShader: 'varying vec3 wp;void main(){vec4 w=modelMatrix*vec4(position,1.);wp=w.xyz;gl_Position=projectionMatrix*viewMatrix*w;}',
      fragmentShader: `varying vec3 wp;uniform vec4 A[${this.caps.length}];uniform vec3 B[${this.caps.length}],front,amount,mid,lampDir;uniform sampler2D firm,soft;uniform mat4 toLamp;
      // how much of a round lamp at L is hidden by the limbs, seen from p; size = its radius seen from one metre
      float hide(vec3 p,vec3 L,float size){vec3 d=L-p;float far=length(d);d/=far;float o=1.;for(int i=0;i<${this.caps.length};i++){vec3 a=A[i].xyz,b=B[i],u=b-a,w=p-a;float r=A[i].w,uu=dot(u,u),ud=dot(u,d),uw=dot(u,w),dw=dot(d,w),k=max(uu-ud*ud,1e-5*uu),s=clamp((uw-ud*dw)/k,0.,1.),t=max(s*ud-dw,0.);s=clamp((uw+t*ud)/uu,0.,1.);t=max(s*ud-dw,0.);float e=length(w+d*t-u*s),pen=max(size*mix(max(.5*ud-dw,0.),t,smoothstep(0.,.15,k/uu)),.012);/* a limb that points at the lamp: which end of it is the nearest changes from one pixel to the next, so there its middle counts */o*=1.-smoothstep(pen,-pen*.8,e-r)*smoothstep(0.,.05,t);}return 1.-o;}
      void main(){vec3 q=(toLamp*vec4(wp,1.)).xyz*.5+.5;float in1=smoothstep(0.,.03,q.x)*smoothstep(0.,.03,1.-q.x)*smoothstep(0.,.03,q.y)*smoothstep(0.,.03,1.-q.y),away=dot(mid-wp,lampDir);
      float thrown=in1*mix(texture2D(firm,q.xy).r,texture2D(soft,q.xy).r,smoothstep(.1,1.7,away));
      float halo=hide(wp,front,.10),foot=hide(wp,wp+vec3(.02,1.,.12)*.6,.55)*smoothstep(.30,.0,wp.y);
      float o=1.-(1.-amount.x*thrown)*(1.-amount.y*halo)*(1.-amount.z*foot*foot);o+=(fract(sin(dot(gl_FragCoord.xy,vec2(12.99,78.23)))*43758.5)-.5)/255.*step(.002,o);gl_FragColor=vec4(.0105,.0036,0.,o);
      #include <colorspace_fragment>
      }` })
    this.sheet = new THREE.Mesh(g, m); this.sheet.renderOrder = -5; this.sheet.visible = false; this.sheet.frustumCulled = false; s.scene.add(this.sheet)
  }
  // ---------- in and out
  enter(l) { // l: {W, H, bar, ppm, x, lines, room}
    const first = !this.active; if (first && (this.room = l.room || '')) { this.quietCaps = null; this.desk ??= new Fun(this.body, rng(this.seed + 7), { emit: (n, d) => this.event(n, d), world: this }); this.desk.seen = this.lead.seen; this.desk.t = this.since = this.time; this.brain = this.desk } this.active = true; this.l = l; const s = this.stage, F = l.ppm * (FAR - .22); this.wallS = F / (FAR + WALL); this.wx = l.x; const E = EYE; this.wy = l.bar - 9 - E * F * (1 / (FAR - .50) - 1 / (FAR + WALL))
    const want = Math.min(l.bar / .37, l.W / .33); this.closePpm = want; const Fn = this.wallS * (NEAR + WALL), dist = Fn / want, y = 1.40, S = this.wallS
    this.close = { cz: NEAR, z: NEAR - dist, y, cy: (this.wy - l.bar * .44 - want * y) / (S - want), x: 0 }; this.close.cx = (l.W * .5 - this.wx - 0) / (S - want); this.close.x = 0
    this.glass.size(l.W, l.H); this.swap(true); this.solid = null; if (this.prop) this.unthrow(); if (this.broken) this.mend(); if (this.wrong) this.tint(this.wrong); if (first) { this.left = 0; this.fresh(); s.r.shadowMap.needsUpdate = true; this.cam || this.camera(); if (this.power.enter()) return this.type && this.bindLetters(); this.brain.begin(); this.room ? this.event('room', { name: this.room }) : this.event('home', { name: l.lost ? 'lost' : '' }) }
    else this.power.size()
    if (this.type) this.bindLetters()
  }
  leave() { if (!this.active) return; this.flip = null; this.bot.root.rotation.set(0, this.bot.root.rotation.y, 0); this.power.leave(); this.nudge.clear(); this.event('leave'); this.prop?.clear(); if (this.broken) this.whole(); if (this.dark.t < this.dark.time) { this.dark.t = 9; this.veil.style.opacity = 0 } this.tint(null); this.front(false); this.steam.clear(); this.point0(); this.glass.clear(); this.shade = null; this.active = false; this.brain.end(); this.leftAt = this.time; if (this.room) { this.lead.t += this.time - this.since; this.brain = this.lead; this.room = '' } this.fresh(); this.swap(false); this.unbind(); this.stage.canvas.style.transform = ''; this.bot.hold = { t: 0, b: this.bone, q: this.bone.map(b => b.quaternion.clone()) } }
  fresh() { this.near = this.nearTo = 0; this.nearRate = .3; this.follow.set([0, 0]); this.lift.set([0]); this.shake.set([0, 0, 0]); for (const m of ['spine_03', 'neck', 'clavicle_L', 'clavicle_R']) this.bot.bones[m]?.scale.setScalar(1); const L = this.stage; L.rimA.intensity = 3.4; L.rimB.intensity = 2.6; L.rimA.color.set('#ffffff'); L.rimB.color.set('#ffffff') }
  swap(on) { const s = this.stage; this.sheet.visible = on; s.ground.visible = s.wall.visible = !on; if (!on && s.now === 'neon') s.wall.visible = false; this.eye.on(on); for (const m of this.bot.dots) m.visible = false }
  // ---------- letters: the title's own glyphs, moved by numbers
  bindLetters() { if (this.l.small) { this.unbind(); this.glyphs = null; this.letters = null; return } this.halves(); const list = this.type.glyphs(this.room ? 'sheet' : 'home'); if (this.glyphs?.[0]?.e === list[0]?.e && this.glyphs?.length === list.length) { this.glyphs = list; return } this.glyphs = list; this.letters = new Letters(list.length, this.rand); this.letters.on = (n, d) => this.brain.heard(n, d) }
  unbind() { this.halves(); for (const g of this.glyphs || []) { g.e.style.transform = g.e.style.webkitTextStroke = g.e.style.zIndex = g.e.style.position = '' } this.glyphs = null; this.letters = null }
  whole1(g) { if (!g.half) return; for (const e of [g.half, ...g.edges]) e.remove(); g.half = g.edges = null; g.e.style.clipPath = '' }
  halves() { for (const g of this.glyphs || []) this.whole1(g); this.wasMoving = true }
  // a letter in two pieces: the glyph shows one side of the break, a copy of it the other. Behind each piece lies a yellow copy that is a little wider at the break, so the edge goes all the way round
  half(g, l) {
    if (!l.g) { this.whole1(g); return }
    if (!g.half) { const w = g.w, c = g.cap, t = g.top, J = [[.62, -.1], [.60, 0], [.45, .30], [.57, .46], [.39, .72], [.46, 1], [.46, 1.1]], tear = d => J.map(([x, y]) => `${(x * w + d * c).toFixed(1)}px ${(t + y * c).toFixed(1)}px`), far = x => [`${x * w}px ${t + 1.1 * c}px`, `${x * w}px ${t - .1 * c}px`], copy = (d, f, paint) => { const h = g.e.cloneNode(true); h.dataset.copy = ''; h.setAttribute('aria-hidden', 'true'); Object.assign(h.style, { position: 'absolute', left: g.e.offsetLeft + 'px', top: g.e.offsetTop + 'px', margin: 0, pointerEvents: 'none', color: paint ? 'var(--paint)' : '', clipPath: `polygon(${[...tear(d), ...far(f)].join(',')})` }); return h }; g.half = copy(0, 1.3); g.edges = [copy(.045, -.3, true), copy(-.045, 1.3, true)]; g.e.before(g.edges[0]); g.e.after(g.edges[1], g.half); g.e.style.clipPath = `polygon(${[...tear(0), ...far(-.3)].join(',')})` }
    const T = g.e.style.transform, c = g.cap, k = l.g; for (const p of ['transformOrigin', 'webkitTextStroke', 'paintOrder', 'zIndex']) for (const h of [g.half, ...g.edges]) h.style[p] = g.e.style[p]; g.half.style.transform = `${T} translate(${(k * .13 * c).toFixed(1)}px,${(k * .05 * c).toFixed(1)}px) rotate(${(k * 13).toFixed(2)}deg)`; g.e.style.transform = `${T} translate(${(-k * .04 * c).toFixed(1)}px,0) rotate(${(-k * 6).toFixed(2)}deg)`; g.edges[0].style.transform = g.e.style.transform; g.edges[1].style.transform = g.half.style.transform }
  drawLetters(dt) {
    const L = this.letters; if (!L || !this.glyphs) return; L.tick(dt); if (!L.moving && !this.wasMoving) return; this.wasMoving = L.moving
    L.l.forEach((l, i) => { const g = this.glyphs[i]; if (!g) return; const c = g.cap; const out = l.mode === 'fall' || l.mode === 'lift' || l.mode === 'roll' || l.mode === 'hang' && Math.abs(l.r) > 12; if (l.out !== out) { l.out = out; g.e.style.webkitTextStroke = out ? `${(c * .075).toFixed(1)}px var(--paint)` : ''; g.e.style.paintOrder = out ? 'stroke fill' : ''; g.e.style.position = out ? 'relative' : ''; g.e.style.zIndex = out ? 1 : '' } /* without a position the z-index does nothing, and the line below covers the letter and its yellow edge */ g.e.style.transformOrigin = `${l.px * 100}% ${g.top + l.py * c}px`; g.e.style.transform = Math.abs(l.x) + Math.abs(l.y) + Math.abs(l.r) + Math.abs(l.q) + Math.abs(l.s) < 1e-4 ? '' : `translate(${(l.x * c).toFixed(2)}px,${(l.y * c).toFixed(2)}px)${l.s ? ` perspective(${c * 3}px) rotateY(${l.s.toFixed(2)}deg)` : ''} rotate(${l.r.toFixed(3)}deg) scale(${(1 + l.q * .5).toFixed(4)},${(1 - l.q).toFixed(4)})`; this.half(g, l) })
  }
  // what the performer may ask about the wall. Letter nearest to a point on it, and a spot of solid black near that point
  wallPx(x, y) { return [this.wx + x * this.wallS, this.wy - y * this.wallS] }
  letterNear(x, y) { if (!this.glyphs?.length) return null; const [px, py] = this.wallPx(x, y); let best, bd = 1e9; this.glyphs.forEach((g, i) => { const dx = Math.max(g.x - px, px - g.x - g.w, 0), dy = Math.max(g.y - py, py - g.y - g.cap, 0), d = Math.hypot(dx, dy); if (d < bd) { bd = d; best = i } }); return this.letterAt(best) }
  letterAt(i) { const g = this.glyphs[i]; return { i, x: (g.x + g.w / 2 - this.wx) / this.wallS, y: (this.wy - g.y - g.cap / 2) / this.wallS, w: g.w / this.wallS, h: g.cap / this.wallS, z: -WALL, floor: (this.wy - g.y - g.cap) / g.cap - .02, ch: g.ch } }
  // ---------- the stage tricks: lettering in front, a wrong colour, steam, and the end of the picture
  front(on) { on = !!on; if (this.infront === on) return; this.infront = on; document.body.classList.toggle('behind', on) }
  // everything that uses the colour of the field changes in the same frame: page, menu, cells, light from below. null = the right one again
  tint(c, soft) {
    if (!c && !this.wrong) return; const d = document.documentElement, field = document.querySelectorAll('#field .half.a b'), was = this.right ??= getComputedStyle(d).getPropertyValue('--paint').trim(), now = c || was, st = this.stage; this.wrong = c || null
    d.style.setProperty('--mixing', soft ? '.7s' : '0s'); document.body.classList.toggle('mixing', !!soft); document.body.classList.toggle('cut', !soft); d.style.setProperty('--paint', now); for (const b of field) { b.style.transition = soft ? 'background .7s linear' : ''; b.style.background = now } if (!soft) { for (const c of document.querySelectorAll('.cell')) getComputedStyle(c).color; document.body.classList.remove('cut') } document.querySelector('meta[name=theme-color]').content = now
    st.hemi.groundColor.set(now); st.hemi.color.set(now).lerp(new THREE.Color('#fff'), .6); if (!c) this.right = null }
  breathe(kind, time) {
    const J = this.steam, r = this.rig, vent = (s, f = -.10, o = .22, u = .06, d = [-.5, .9, .35]) => () => [r.chestPoint([f, o, u], s), unit(this.body.turn('c', d, s))]; if (!kind) { J.jets.length = 0; return } if (this.calm()) return
    for (const s of 'LR') { if (kind === 'in') J.jet(vent(s), time * .5, { speed: .25, size: .035, rate: 7, a: .35 }); else if (kind === 'out') { J.jet(vent(s), time, { speed: 1.9, size: .085, rate: 38, a: .8 }); J.jet(vent(s, .16, .12, -.30, [1, .8, -.25]), time * .8, { speed: 1.2, size: .055, rate: 18, a: .55 }) } else if (kind === 'burst') { J.jet(vent(s), time, { speed: 2.8, size: .10, rate: 60, a: .85 }); J.jet(vent(s, .14, .10, -.28, [1, .9, 0]), time, { speed: 2, size: .07, rate: 40, a: .7 }) } else J.jet(vent(s), time, { speed: 1.5, size: .06, rate: 40, a: .7 }) } }
  puff(p) { if (!this.calm()) for (const s of [-1, 1]) this.steam.jet(() => [p, [s * .5, .8, .3]], .16, { speed: .7, size: .05, rate: 60, a: .75 }) }
  // while he speaks: the light in his lens (dimmer between the syllables), the iris, the jaw plate and small breaths from the vents go with the voice (level 0 to 1)
  voice({ level, puff, line }) { this.talk = this.body.talk = level ** 1.7; this.saying += ((line ? 1 : 0) - this.saying) * .3; if (puff && this.active && !this.calm()) for (const s of 'LR') this.steam.jet(() => [this.rig.chestPoint([-.10, .22, .06], s), unit(this.body.turn('c', [-.5, .9, .35], s))], .07, { speed: .8, size: .032, rate: 42, a: .5 }) }
  shatter(px, py) { this.boom = [px, py]; this.broken = { t: 0, calm: this.calm() } }
  // back to a picture in one piece, as if nothing had happened
  whole() { this.broken = null; this.boom = null; this.burst.stop(); document.body.classList.remove('broken'); this.glass.clear(); this.steam.clear(); if (this.letters) for (const l of this.letters.l) Object.assign(l, { mode: 'fix', lean: 0, split: 0, g: 0, hurt: 0, by: null, x: 0, y: 0, r: 0, s: 0, q: 0, vx: 0, vy: 0, vr: 0, vs: 0, vq: 0 }); this.wasMoving = true; const v = this.veil; if (v) v.style.opacity = 0 }
  // the letter he tears out and throws (throw.js) is back in its place, whatever he was doing with it
  unthrow() { const B = this.brain; this.prop.clear(); if (B.now === 'throw' && !this.broken) { const h = B.held; B.end(); this.body.root = [...this.body.home, this.body.base.yaw]; this.body.yaw = this.body.base.yaw; this.body.reset(); B.held = h; B.idleFor = 3 } }
  // after the dark the light comes back in one soft rise. Somebody who presses a key while the pieces are still bright does not get a black picture in between
  mend() { const b = this.broken, dark = !b ? 0 : b.calm || !this.burst.on ? 1 : clamp((this.burst.t - .5) / .7); this.whole(); this.fresh(); this.brain.reborn(); if (dark) this.veilTo(dark, 0, .7) }
  veilTo(a, b, time) { const v = this.veil ??= Object.assign(document.createElement('div'), { id: 'veil' }); if (!v.isConnected) { v.setAttribute('aria-hidden', 'true'); document.body.append(v) } v.style.opacity = a; this.dark = { a, b, t: 0, time } }
  // the edge of the picture at a depth, on the stage; the middle; places to hide behind the letters
  edge(side, z) { return this.point(side > 0 ? this.l.W : this.l.left || 0, this.l.H / 2, z)[0] }
  mid(z) { return this.point(this.l.W / 2, this.l.H / 2, z)[0] }
  get tall() { return this.l.W < this.l.H * .8 }
  places(z) { return (this.glyphs || []).map((g, i) => { const c = this.point(g.x + g.w / 2, g.y + g.cap / 2, z), l = this.point(g.x, 0, z)[0], r = this.point(g.x + g.w, 0, z)[0], ring = g.ch === 'O'; return { i, ch: g.ch, x: c[0], eye: c[1], at: () => this.point(g.x + g.w / 2, g.y + g.cap / 2, z), l, r, ring, thin: g.ch === 'T' } }).filter(p => (this.tall ? p.eye > .8 && p.eye < 2.05 : p.eye > (p.ring ? 1.05 : -9)) && p.x > this.edge(-1, z) + .3 && p.x < this.edge(1, z) - .3) }
  // ---------- pointer
  ray(px, py) { const c = this.cam, d = [(px + c.ox - this.l.W / 2) / c.F, (this.l.H / 2 - py - c.oy) / c.F, -1]; return { o: [c.x, c.y, c.z], d: unit(d) } }
  point(px, py, z) { const r = this.ray(px, py), t = (z - r.o[2]) / r.d[2]; return add(r.o, mul(r.d, t)) }
  screen(p) { const c = this.cam, k = c.F / (c.z - p[2]); return [this.l.W / 2 + (p[0] - c.x) * k - c.ox, this.l.H / 2 - (p[1] - c.y) * k - c.oy, k] }
  // the phone stands on its head (fingers.js): all of him turned by a round a point that was h above the floor and is now at height y. over = where a point of his is seen, under = the way back
  over(p) { const F = this.flip; if (!F) return p; const c = Math.cos(F.a), s = Math.sin(F.a), x = p[0] - F.x, y = p[1] - F.h; return [F.x + c * x - s * y, F.y + s * x + c * y, p[2]] }
  under(p) { const F = this.flip; if (!F) return p; const c = Math.cos(F.a), s = Math.sin(F.a), x = p[0] - F.x, y = p[1] - F.y; return [F.x + c * x + s * y, F.h - s * x + c * y, p[2]] }
  along(v) { const F = this.flip; return F ? [Math.cos(F.a) * v[0] + Math.sin(F.a) * v[1], Math.cos(F.a) * v[1] - Math.sin(F.a) * v[0]] : v }
  capsule(k) { const r = this.rig, [a, b, w] = this.caps[k], at = n => n.endsWith('+') ? add(r.at(n.slice(0, -1)), rot(r.G[r.i[n.slice(0, -1)]], n[0] === 'h' && n[1] === 'e' ? [0, .13, .04] : [0, .15, 0])) : r.at(n); return [this.over(at(a)), this.over(at(b)), w] }
  hit(px, py) { // body part under a pixel
    const { o, d } = this.ray(px, py), names = ['belly', 'chest', 'head', 'shoulder_L', 'arm_L', 'shoulder_R', 'arm_R', 'arm_L', 'arm_R', 'leg_L', 'leg_L', 'leg_R', 'leg_R', 'leg_L', 'leg_R'], pad = this.mouse.type === 'touch' ? 26 : 9; let best = null
    this.caps.forEach((c, i) => { const [a, b, r0] = this.capsule(i), u = sub(b, a), w = sub(o, a), uu = dot(u, u), ud = dot(u, d), uw = dot(u, w), dw = dot(d, w), k = uu - ud * ud; let s = clamp(k > 1e-5 ? (uw - ud * dw) / k : 0), t = s * ud - dw; s = clamp((uw + t * ud) / uu); t = dot(sub(add(a, mul(u, s)), o), d); const q = add(a, mul(u, s)), e = len(sub(add(o, mul(d, t)), q)), r = r0 + pad * t / this.cam.F; if (e < r) { const depth = t - Math.sqrt(Math.max(0, r * r - e * e)), score = e / r + t * .8; // the limb whose middle is nearest wins, the one in front counts more
      if (!best || score < best.score) best = { score, t: depth, part: names[i], p: add(o, mul(d, depth)), axis: q, off: e / r } } })
    if (best && this.flip) { best.p = this.under(best.p); best.axis = this.under(best.axis) } if (best?.part === 'head') { const e = this.screen(this.over(this.body.eyeAt)), k = e[2]; best.eye = Math.hypot(px - e[0], py - e[1]) < k * .062 } return best }
  // how far the pointer is from him as he stands there now, and from the place a part of him has when he stands quietly
  gap(caps, px, py) { let best = 9; for (const [a, b, w] of caps) { const p = this.screen(a), q = this.screen(b), dx = q[0] - p[0], dy = q[1] - p[1], u = clamp(((px - p[0]) * dx + (py - p[1]) * dy) / (dx * dx + dy * dy || 1)), k = mix(p[2], q[2], u); best = Math.min(best, Math.hypot(px - p[0] - dx * u, py - p[1] - dy * u) / k - w) } return Math.max(0, best) }
  seen(px, py) { return this.cam && this.body.eyeAt ? this.gap(this.caps.map((_, i) => this.capsule(i)), px, py) : 9 }
  partCaps(g) { return { head: [2], body: [0, 1], arm_L: [3, 4, 7], arm_R: [5, 6, 8], leg_L: [9, 10, 13], leg_R: [11, 12, 14] }[g] || [1] }
  reach(g, px, py) { const S = this.quietCaps; return S && this.cam ? this.gap(this.partCaps(g).map(i => S[i]), px, py) : 9 }
  homeOf(g) { const S = this.quietCaps || this.caps.map((_, i) => this.capsule(i)), [a, b] = S[this.partCaps(g)[g.startsWith('leg') ? 1 : 0]]; this.cam || this.camera(); return this.screen([0, 1, 2].map(k => mix(a[k], b[k], .6))) }
  // a small hand over him says that he can be touched
  hand(on) { if (this.handOn === on) return; this.handOn = on; document.body.classList.toggle('poke', on) }
  point0() { this.handOn = null; document.body.classList.remove('poke') }
  move(e) { const m = this.mouse; if (this.room && e.clientX === m.px && e.clientY === m.py && e.type === 'pointermove') return; m.px = e.clientX; m.py = e.clientY; /* the page moved under a mouse that lies still */ const t = performance.now(), dt = Math.max(8, t - m.t); if (m.in && dt < 120) { m.vx = mix(m.vx, (e.clientX - m.x) / dt, .5); m.vy = mix(m.vy, (e.clientY - m.y) / dt, .5) } else m.vx = m.vy = 0; m.x = e.clientX; m.y = e.clientY; m.t = t; m.in = true; m.type = e.pointerType || 'mouse'; m.moved = this.time }
  look(r) { const m = this.mouse; if (r?.width) Object.assign(m, { x: r.x + r.width / 2, y: r.y + r.height / 2, in: true, type: 'mouse', vx: 0, vy: 0, moved: this.time }) } // somebody works with keys only: the control in focus takes the place of the pointer
  menu(r, name) { this.menuAt = { x: r.x + r.width * .35, y: r.y + r.height * .4, t: this.time }; if (!this.power.off) this.brain.menu?.(name) }
  esc() { return !this.power.off && this.brain.leaveMe() }
  gone() { this.mouse.in = false }
  poke(e) { if (!this.active || !this.cam) return false; this.move(e); if (this.room && (e.button || e.target.closest?.('.sheet,a,button'))) return false; const n = this.nudge.at(e.clientX, e.clientY); if (n) return this.pokeAt(n[0], n[1], 0, 0); return this.fingers.down(e) || this.pokeAt(e.clientX, e.clientY) }
  pokeAt(x, y, vx = this.mouse.vx, vy = this.mouse.vy) { this.mouse.x = x; this.mouse.y = y; this.mouse.in = true; this.mouse.moved = this.time; const up = !this.power.off; if (!this.room && this.power.press(x, y)) { if (up) this.nudge.done(); return true } const h = this.hit(x, y); if (h && up) this.nudge.done(); this.event('touch', { part: h?.part, x, y }); if (this.infront || !h) this.letterPoke(x, y); this.brain.poke(h, this.along([clamp(vx / 2, -1, 1), clamp(-vy / 2, -1, 1)]), { x, y }); return !!h }
  letterPoke(x, y) { if (this.brain.close || !this.letters || !this.glyphs) return; const at = (g, k) => { const l = this.letters.l[k], X = x - l.x * g.cap, Y = y - l.y * g.cap; return X > g.x && X < g.x + g.w && Y > g.y && Y < g.y + g.cap }, down = this.glyphs.findIndex((g, k) => this.letters.l[k].mode === 'fall' && at(g, k)), i = down >= 0 ? down : this.glyphs.findIndex(at); if (i < 0) return; // one that has fallen lies in front
     const g = this.glyphs[i], l = this.letters.l[i]; const s = (x - g.x) / g.w - .5, did = this.letters.smash(i, s, this.letterAt(i).floor, this.time); if (!did) return; if (did === 'poke' && l.mode === 'fix' && !this.letters.leaning.length) { this.letters.crook(i, (s < 0 ? -1 : 1) * (/[OCS]/.test(g.ch) ? 9 : 5.5), 1.6) } /* the first click of a visit says it: these letters are loose */ this.event('letter', { what: did, i, strength: did === 'poke' ? .3 : .8 }); if (did !== 'poke') this.brain.vandal(i, did); const a = this.brain.att; a.what = 'around'; a.at = this.point(x, y, -WALL); a.until = this.time + this.rand.in(.8, 1.4) }
  pokePart(part, vx = 0, vy = 0) { // for checks: the middle of a body part, or the lens
    const n = ['belly', 'chest', 'head', 'shoulder_L', 'arm_L', 'shoulder_R', 'arm_R', 'hand_L', 'hand_R', 'leg_L', 'shin_L', 'leg_R', 'shin_R'], i = n.indexOf(part); this.camera(); let p; this.power.beside = part !== 'core'; if (part === 'core') p = this.power.core().at; else if (part === 'eye') p = this.body.eyeAt; else { const [a, b] = this.capsule(i < 0 ? 1 : i); p = [(a[0] + b[0]) / 2, (a[1] + b[1]) / 2, (a[2] + b[2]) / 2] } const s = this.screen(p); return this.pokeAt(s[0], s[1], vx, vy) }
  // his shadow as a second performer: it copies him until it is told to be itself
  shadow(on) { if (!on) { if (this.shade) { this.shade.copy = true; this.shade.leave = true } return null } const B = this.body, S = new Body(new Rig(this.bonesDef), B.clips, this.rand); S.on = () => {}; S.copy = true; S.k = 1; S.look.w = 0
    S.free = () => { S.posture = B.posture; S.base = B.base; S.root = [...B.root]; S.yaw = B.yaw; for (const k in B.s) { S.s[k].x = [...B.s[k].x]; S.s[k].v = [...B.s[k].v] } for (const s of 'LR') { S.hand[s].x = [...B.hand[s].x]; S.feet[s] = { ...B.feet[s] } } S.copy = false }
    return this.shade = S }
  // ---------- frame
  event(n, d = {}) {
    if (n === 'step' && d.strength > .3) { const k = d.strength * (.35 + 1.1 * this.near); this.shake.v[1] += 150 * k; this.shake.v[0] += this.rand.in(-50, 50) * k; this.shake.v[2] += this.rand.in(-6, 6) * k }
    if (n === 'shake') { this.shake.v[1] += 260 * d.strength; this.shake.v[0] += this.rand.in(-120, 120) * d.strength; this.shake.v[2] += this.rand.in(-9, 9) * d.strength }
    this.bus(n, d)
  }
  camera() { const k = smoother(this.near), L = this.l, c = this.close, f = this.follow.x, x = mix(0, c.cx, k) + f[0], y = mix(EYE, c.cy, k) + f[1] + this.lift.x[0] - .10 * Math.sin(Math.PI * clamp(k)) ** 2, z = mix(FAR, c.cz, k), F = this.wallS * (z + WALL), sh = this.shake.x; this.cam = { x, y, z, F, ox: L.W / 2 - this.wallS * x - this.wx - sh[0], oy: L.H / 2 + this.wallS * y - this.wy - sh[1] }; return { px: x, py: y, pz: z, tx: x, ty: y, tz: z - 1, fov: 2 * Math.atan(L.H / 2 / F) * 180 / Math.PI, ox: this.cam.ox, oy: this.cam.oy } }
  // Close up the camera goes along with his head, a little late and not all the way. The wall behind him stays where it is.
  chase(dt) { const e = this.body.eyeAt, c = this.close, w = .74 * smoother((this.near - .42) / .5); this.follow.step(e && w > 0 ? [clamp(e[0] * 1.15, -.42, .42) * w, clamp((e[1] - c.y) * 1.15, -.55, .5) * w] : [0, 0], dt)
    // on his way here the whole helmet stays in the picture, and when it has grown too big for that, the lens keeps its place in the middle
    let up = 0; if (e && this.near > 0 && this.cam) { const s = this.screen(e), k = s[2] - this.wallS, y0 = s[1] - this.lift.x[0] * k; up = clamp((Math.min(s[2] * .25, this.l.bar * .43) - y0) / Math.max(k, 40), 0, 1.2) * smooth(this.near / .22) } this.lift.step([up], dt) }
  tick(dt) { // one fixed step of life
    const D = this.dark; if (D.t < D.time) { D.t += dt; this.veil.style.opacity = mix(D.a, D.b, smooth(D.t / D.time)).toFixed(3) }
    if (this.broken) { const b = this.broken; b.t += dt; this.time += dt; this.brain.t += 0; if (b.calm) { if (!b.on) { b.on = true; this.veilTo(0, 1, .7) } if (b.t > 1.5) this.mend() } else if (this.burst.on ? this.burst.tick(dt) : b.t > 2.4) this.mend(); return }
    this.time += dt; this.near += clamp(this.nearTo - this.near, -dt * (this.nearRate || .3), dt * (this.nearRate || .3)); this.chase(dt); this.camera(); this.fingers.tick(dt); this.body.calm = this.calm(); if (this.power.tick(dt)) this.brain.t += dt; else { this.brain.tick(dt); this.body.tick(dt) } this.shake.step([0, 0, 0], dt); if (this.shade) { const S = this.shade; S.tick(dt); S.k = clamp(S.k + (S.copy ? dt : -dt) * 4); if (S.leave && S.k >= 1) this.shade = null } this.prop?.tick(dt); this.drawLetters(dt); this.glass.tick(dt); this.steam.tick(dt)
    if (!this.power.off && !this.brain.script && !this.brain.cues.length && !this.body.track && !this.near && this.body.posture === this.brain.stance && this.brain.settled && (this.capT = (this.capT || 0) - dt) < 0 || !this.quietCaps && this.body.eyeAt) { this.capT = .5; this.quietCaps = this.caps.map((_, i) => this.capsule(i)) } }
  advance(dt) { this.steps(dt); this.mouth?.() } // his voice looks at him once per picture, after he has moved
  steps(dt) { if (this.broken && this.pads()) { this.mend(); return } if (this.fixed) { this.tick(this.fixed); return } const late = this.brain.late?.(dt) || 0; this.left = Math.min(.1 + late, this.left + dt + late); let n = 0; while (this.left >= STEP / 2 && n < 4 + late / STEP) { const h = Math.min(STEP, this.left); this.tick(h); this.left -= h; n++ } }
  pads() { for (const p of navigator.getGamepads?.() || []) if (p?.buttons.some(b => b.pressed)) return true; return false }
  write(body, k = 0) { const M = this.body, o = k ? body.out.map((q, i) => slerp(q, M.out[i], smoother(k))) : body.out, r = body.rig, b = this.bone; for (let k = 0; k < b.length; k++) if (o[k]) { const q = o[k]; b[k].quaternion.set(q[0], q[1], q[2], q[3]) } const X = k ? body.rootNow.map((v, i) => mix(v, M.rootNow[i], k)) : body.rootNow, g = this.bot.root; g.position.set(...this.over([X[0], 0, X[1]])); g.rotation.set(0, X[2] * Math.PI / 180, 0); if (this.flip) g.quaternion.premultiply(TURN.setFromAxisAngle(AXIS, this.flip.a)); g.scale.setScalar(1); const h = rot([-r.B[0][0], -r.B[0][1], -r.B[0][2], r.B[0][3]], k ? body.hipsNow.map((v, i) => mix(v, M.hipsNow[i], k)) : body.hipsNow); b[r.i.hips].position.set(...h)
    for (const s of 'LR') { const a = this.bot.bones['x_antenna_' + s], v = body.ant[s].x; if (a) a.quaternion.setFromEuler(E.set(v[0], v[1], v[2])) } const B = this.bot.bones, p = 1 + .085 * clamp(body.puff || 0, -1, 1.3); if (B.spine_03) { B.spine_03.scale.setScalar(p); for (const n of ['neck', 'clavicle_L', 'clavicle_R']) B[n]?.scale.setScalar(1 / p) } g.updateMatrixWorld(true); this.bot.aim() }
  // called by the stage instead of its own picture while the screen lies in pieces
  shards() { if (!this.broken || this.broken.calm || !this.burst.on) return false; this.burst.render(this.stage.r); return true }
  explode() { const st = this.stage, [x, y] = this.boom; this.boom = null; if (this.broken.calm) return; const pic = photo(this, [st.canvas, this.glass.c]); document.body.classList.add('broken'); this.burst.start(pic, x, y); this.shards() }
  draw(cam, scene) { // called by the stage in place of its own bot loop
    const b = this.body, r = this.rig, st = this.stage
    if (this.shade && this.shade.k < 1) this.write(this.shade, this.shade.k); else this.write(b); { const S = this.shade && this.shade.k < 1 ? this.shade : null, keep = this.rig; if (S) this.rig = S.rig; const caps = this.caps.map((_, i) => this.capsule(i)); this.rig = keep; this.lamp.render(scene, S ? S.rootNow && [S.rootNow[0], 0, S.rootNow[1]] : this.power.middle() || [b.rootNow[0], 0, b.rootNow[1]], this.time, caps) } if (this.shade && this.shade.k < 1) this.write(b); this.capsules(r)
    this.su.amount.value.set(mix(.44, .36, this.near), mix(.16, 0, smoother(this.near * 1.6)), .75)
    const m = this.mouse, e = b.eyeAt; let cur = [9, 9, 0]; if (m.in && e && this.near > .5) { const p = this.screen(e), k = p[2] * .0525; cur = [clamp((m.x - p[0]) / k * .22, -.7, .7), clamp(-(m.y - p[1]) / k * .22, -.7, .7), smoother((this.near - .6) / .4) * (m.type === 'touch' ? 0 : 1)] }
    this.eye.set(b, this.time, { cursor: cur, spiral: this.brain.spiral || 0 }); { const u = this.eye.u, s = this.saying; u.glow.value *= 1 - .62 * s + (.62 * s + .3) * this.talk; u.iris.value = clamp(u.iris.value + s * (.30 * this.talk - .06)) } this.eye.u.key.value.set(.5, .6, .6)
    this.steam.u.f.value = this.cam.F * st.pr
    // seen from the side or from behind he needs a warm edge against the yellow
    const away = clamp((Math.sin((b.rootNow[2] || 0) * Math.PI / 180) + .55) / 1.3); st.rimA.intensity = 3.4 + 2.4 * away; st.rimB.intensity = 2.6 + 3.2 * away; st.rimA.color.setRGB(1, 1 - .06 * away, 1 - .20 * away); st.rimB.color.setRGB(1, 1 - .06 * away, 1 - .20 * away)
    this.power.draw(); this.nudge.draw(); this.hand(this.nudge.at(m.x, m.y) || (!this.room || m.x > (this.l.left || 0)) && !this.power.off && m.in && m.type !== 'touch' && (this.near > .9 ? !!this.brain.close : !!this.hit(m.x, m.y)))
    const sh = this.shake.x, T = this.typeEl; if (T) T.style.transform = Math.abs(sh[0]) + Math.abs(sh[1]) > .05 ? `translate(${sh[0].toFixed(2)}px,${sh[1].toFixed(2)}px)` : ''
  }
  capsules(r) { this.caps.forEach((c, i) => { const keep = this.rig; this.rig = r; const [a, b, w] = this.capsule(i); this.rig = keep; this.su.A.value[i].set(...a, w); this.su.B.value[i].set(...b) }) }
}
const E = new THREE.Euler(), TURN = new THREE.Quaternion(), AXIS = new THREE.Vector3(0, 0, 1)
