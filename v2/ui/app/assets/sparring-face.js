// The practice robot's face, drawn live: soft changes between expressions, gaze, blinking.
//   import { Face } from '/assets/sparring-face.js'
//   const face = new Face(THREE, gltf.scene)      // finds spar_eye_L, spar_eye_R, spar_face
//   face.set('uhoh')                              // hopeful brave uhoh dizzy proud sleepy delighted neutral ouch shocked off wink sad knocked cheeky
//   face.aim = [[o, u], [o, u]]              // instead of look: left and right pupil by themselves, outward and up, 1 is the rim; set face.dirty with it
//   face.look(x, y)                               // -1..1, x to ITS left, y up
//   face.update(dt)                               // every frame, seconds; draws only when something moved
// Numbers: faces.json (this block is a copy, written by its generator). Without this file the GLB shows "hopeful" from its atlas.
const D = {eye:{p:0.52,x:0,y:0,t:1.2,ts:0,tc:-0.18,b:-1.2,bs:0,style:'open'},mouth:{w:0.36,c:0.12,o:0,up:0.25,tilt:0,wave:0,teeth:0,tongue:0,x:0,y:0},expressions:{hopeful:{eye:{p:0.55,x:-0.04,y:0.13,t:0.98,ts:-0.2,b:-0.98},mouth:{w:0.4,c:0.17}},brave:{eye:{p:0.44,x:-0.08,y:0.0,t:0.4,ts:0.44,tc:0,b:-0.86,bs:0.05},mouth:{w:0.36,c:-0.03,o:0.17,up:0.5,teeth:1,tilt:0.03}},uhoh:{eye:{p:0.32,x:-0.12,y:-0.04,t:1.15,ts:-0.3},mouth:{w:0.42,c:-0.1,wave:0.055}},dizzy:{eye:{style:'spiral',t:1.05},mouth:{w:0.34,c:0.02,o:0.18,wave:0.03,tongue:1}},proud:{eye:{p:0.47,x:0,y:0.02,t:0.26,ts:-0.04,tc:0,b:-0.7,bs:0.06},mouth:{w:0.44,c:0.22,tilt:0.05}},sleepy:{eye:{p:0.47,x:0,y:-0.3,t:-0.12,ts:-0.12,tc:0.05},mouth:{w:0.13,c:0,o:0.17,up:0.5}},delighted:{eye:{style:'happy'},mouth:{w:0.5,c:0.15,o:0.35,up:0.02,teeth:0.8,tongue:1,y:0.09}},neutral:{eye:{p:0.51,t:1.0,ts:-0.05},mouth:{w:0.3,c:0.09}},blink:{eye:{style:'closed'},mouth:{w:0.34,c:0.13}},ouch:{eye:{style:'squeeze'},mouth:{w:0.42,c:-0.08,o:0.27,up:0.5,teeth:1,wave:0.02}},shocked:{eye:{p:0.24,t:1.4},mouth:{w:0.19,c:0,o:0.44,up:0.5,tongue:0.6}},off:{eye:{style:'off'},mouth:{w:0.3,c:-0.02}},wink:{eye:{p:0.53,y:0.08,t:0.95,ts:-0.1},eye_R:{style:'happy'},mouth:{w:0.42,c:0.2,tilt:-0.07}},sad:{eye:{p:0.55,x:-0.05,y:-0.12,t:0.62,ts:-0.42,tc:0,b:-0.9},mouth:{w:0.34,c:-0.17}},knocked:{eye:{style:'cross'},mouth:{w:0.36,c:0.02,o:0.1,wave:0.04,tongue:1.7}},cheeky:{eye:{p:0.48,x:0.18,y:0.02,t:0.62,ts:0.1,tc:0,b:-0.8},mouth:{w:0.4,c:0.17,tilt:0.06,tongue:1.4}}}}
const CREAM = '#fdf8e9', INK = '#0b0909', LID = ['#2c80ab', '#1d5878'], W = 512, H = 288, S = 256
const mix = (a, b, k) => a + (b - a) * k
const full = n => { const e = D.expressions[n] || D.expressions.neutral, E = { ...D.eye, ...e.eye }; return { L: { ...E }, R: { ...E, ...(e.eye_R || {}) }, m: { ...D.mouth, ...e.mouth } } }

export class Face {
  constructor(THREE, root) {
    this.now = full('hopeful'); this.goal = full('hopeful'); this.name = 'hopeful'; this.gx = this.gy = this.tx = this.ty = 0; this.t = 0; this.next = 2; this.shut = 0; this.spin = 0; this.dirty = true
    const make = (name, w, h) => { const mesh = root.getObjectByName(name), c = document.createElement('canvas'); c.width = w; c.height = h
      const tex = new THREE.CanvasTexture(c); tex.colorSpace = THREE.SRGBColorSpace; tex.flipY = false; tex.anisotropy = 8; const mat = mesh.material = mesh.material.clone(); mat.map = mat.emissiveMap = tex; mat.needsUpdate = true; return { x: c.getContext('2d'), tex, mat } }
    this.L = make('spar_eye_L', S, S); this.R = make('spar_eye_R', S, S); this.M = make('spar_face', W, H); this.glow = this.L.mat.emissiveIntensity; this.draw()
  }
  set(name, quick = false) { if (name === this.name && !quick) return; this.name = name; this.goal = full(name); if (quick) { this.now = full(name); this.dirty = true } }
  look(x, y) { this.tx = Math.max(-1, Math.min(1, x)); this.ty = Math.max(-1, Math.min(1, y)) }
  blink() { this.shut = Math.max(this.shut, 1) }
  update(dt) {
    this.t += dt; const k = 1 - Math.exp(-dt * 16), kg = 1 - Math.exp(-dt * 22); let moved = this.dirty
    for (const p of ['L', 'R', 'm']) for (const n in this.goal[p]) { const a = this.now[p], b = this.goal[p][n]; if (typeof b === 'string') { if (a[n] !== b) { a[n] = b; moved = true } } else if (Math.abs(a[n] - b) > .002) { a[n] = mix(a[n], b, k); moved = true } }
    for (const [a, b] of [['gx', 'tx'], ['gy', 'ty']]) if (Math.abs(this[a] - this[b]) > .004) { this[a] = mix(this[a], this[b], kg); moved = true }
    if (this.t > this.next && this.name !== 'off') { this.blink(); this.next = this.t + (Math.random() < .18 ? .22 : 1.6 + Math.random() * 3.6) }
    if (this.shut > 0) { this.shut = Math.max(0, this.shut - dt / .17); moved = true }
    if (this.now.L.style === 'spiral') { this.spin += dt * 5; moved = true }
    if (moved) { this.dirty = false; this.draw() }
  }
  draw() { this.eye(this.L, this.now.L, 1); this.eye(this.R, this.now.R, -1); this.mouth(this.M.x, this.now.m); for (const o of [this.L, this.R, this.M]) o.mat.emissiveIntensity = this.name === 'off' ? 0 : this.glow; this.L.tex.needsUpdate = this.R.tex.needsUpdate = this.M.tex.needsUpdate = true }
  eye({ x: g }, e, side) { // outer side of the eye is +x; both meshes carry that already
    const r = S / 2; g.setTransform(1, 0, 0, 1, 0, 0); g.fillStyle = INK; g.fillRect(0, 0, S, S); g.setTransform(r, 0, 0, -r, r, r); g.lineCap = g.lineJoin = 'round'
    g.save(); g.beginPath(); g.arc(0, 0, .965, 0, 7); g.clip()
    const lid = () => { const q = g.createLinearGradient(0, 1, 0, -1); q.addColorStop(0, LID[0]); q.addColorStop(1, LID[1]); return q }
    const line = (pts, w = .19) => { g.strokeStyle = INK; g.lineWidth = w; g.beginPath(); pts.forEach((p, i) => i ? g.lineTo(...p) : g.moveTo(...p)); g.stroke() }
    if (e.style === 'open' || e.style === 'spiral') {
      const q = g.createRadialGradient(0, -.1, .2, 0, 0, 1); q.addColorStop(0, CREAM); q.addColorStop(.7, '#f3ecd6'); q.addColorStop(1, '#cfc5a6'); g.fillStyle = q; g.fillRect(-1, -1, 2, 2)
      if (e.style === 'spiral') { const p = []; for (let i = 0; i < 90; i++) { const a = i / 89 * 5.4 * Math.PI, s = .8 * i / 89; p.push([s * Math.cos(a - this.spin * side), s * Math.sin(a - this.spin * side)]) } line(p, .125) }
      else { const at = this.aim?.[side > 0 ? 0 : 1], far = at ? Math.min(.95, Math.hypot(at[0], at[1])) : 0, p = at ? Math.min(e.p, .5) * (1 - .1 * far) : e.p, room = Math.max(0, .86 - e.p), cx = at ? at[0] * .69 /* the rim holds the whole pupil */ : Math.max(-room, Math.min(room, e.x + this.gx * side * .42)), cy = at ? at[1] * .69 : Math.max(-room, Math.min(room, e.y + this.gy * .36)), turn = at ? Math.atan2(cy, cx) : 0, flat = Math.max(.74, Math.sqrt(1 - far * far)) /* a pupil on a ball: towards the rim it gets narrow */, d = (c, x, y, s, a = 1) => { g.save(); g.translate(cx, cy); g.rotate(turn); g.scale(flat, 1); g.rotate(-turn); g.globalAlpha = a; g.fillStyle = c; g.beginPath(); g.arc(x - cx, y - cy, s, 0, 7); g.fill(); g.restore() }
        if (at && e.t > .2) { const k = cx, o = cy + p * .8; e = { ...e, t: Math.max(e.t, o - e.ts * k - e.tc * k * k), b: Math.min(e.b, cy - p * .8 - e.bs * k - .12 * k * k) } } // the lids give way to the pupil
        d('#7a5534', cx, cy, p + .055, .85); d(INK, cx, cy, p); d('#3a251a', cx, cy - p * .30, p * .62, .55); d(INK, cx, cy, p * .62, .8); d('#fff', cx, cy + p * .4, p * .27); d('#fff', cx + p * .28, cy - p * .42, p * .11, .8) }
      const close = Math.sin(Math.min(1, this.shut) * Math.PI), t = mix(e.t, -1.02, close), ts = mix(e.ts, 0, close), n = 14
      for (const [f, s] of [[x => t + ts * x + e.tc * x * x, 1], [x => e.b + e.bs * x + .12 * x * x, -1]]) { const p = []; for (let i = 0; i <= n; i++) { const x = -1.1 + 2.2 * i / n; p.push([x, f(x)]) }
        if (s > 0) { g.save(); g.globalAlpha = .2; g.strokeStyle = '#1a1208'; g.lineWidth = .28; g.beginPath(); p.forEach((q, i) => i ? g.lineTo(...q) : g.moveTo(...q)); g.stroke(); g.restore() }
        g.fillStyle = lid(); g.beginPath(); p.forEach((q, i) => i ? g.lineTo(...q) : g.moveTo(...q)); g.lineTo(1.1, 1.4 * s); g.lineTo(-1.1, 1.4 * s); g.fill(); line(p, .085) }
    } else if (e.style === 'off') { g.fillStyle = '#0e0e10'; g.fillRect(-1, -1, 2, 2); g.strokeStyle = '#26262a'; g.lineWidth = .06; g.beginPath(); g.arc(0, 0, .5, 0, 7); g.stroke() }
    else { g.fillStyle = lid(); g.fillRect(-1, -1, 2, 2); const a = [...Array(17)].map((_, i) => i / 8 - 1)
      if (e.style === 'happy') line(a.map(x => [.62 * x, .30 - .52 * x * x])); if (e.style === 'closed') line(a.map(x => [.66 * x, -.22 + .26 * x * x])); if (e.style === 'squeeze') line([[.52, .44], [-.36, 0], [.52, -.44]]); if (e.style === 'cross') { line([[-.46, .46], [.46, -.46]]); line([[.46, .46], [-.46, -.46]]) } }
    g.restore(); const q = g.createRadialGradient(0, 0, .86, 0, 0, 1); q.addColorStop(0, 'rgba(8,6,6,0)'); q.addColorStop(1, 'rgba(8,6,6,.9)'); g.fillStyle = q; g.fillRect(-1, -1, 2, 2)
  }
  mouth(g, m) {
    const k = W / 2; g.setTransform(1, 0, 0, 1, 0, 0); const Q = g.createRadialGradient(k, H / 2, H * .2, k, H / 2, W * .56), off = this.name === 'off'; Q.addColorStop(0, off ? '#111113' : CREAM); Q.addColorStop(1, off ? '#0b0b0c' : '#cfc5a6'); g.fillStyle = Q; g.fillRect(0, 0, W, H)
    m = { ...m }; for (const n of ['w', 'c', 'o', 'wave', 'x', 'y']) m[n] *= 1.22
    g.setTransform(k, 0, 0, -k, k, H / 2); g.lineCap = g.lineJoin = 'round'
    const n = 40, U = [], L = []; for (let i = 0; i <= n; i++) { const q = i / n * 2 - 1, a = Math.max(0, 1 - q * q) ** .4, x = m.x + m.w * q, y = m.y + m.c * (q * q - .35) + m.tilt * q + m.wave * Math.sin(3 * Math.PI * q); U.push([x, y + m.o * m.up * a]); L.push([x, y - m.o * (1 - m.up) * a]) }
    const path = (...l) => { g.beginPath(); l.flat().forEach((p, i) => i ? g.lineTo(...p) : g.moveTo(...p)) }, low = Math.min(...L.map(p => p[1]))
    if (m.o > .02) { g.save(); path(U, [...L].reverse()); g.closePath(); g.fillStyle = '#380c0c'; g.fill(); g.clip()
      if (m.tongue > .3) { g.fillStyle = '#db5447'; g.beginPath(); g.ellipse(m.x, low, m.w * .62, m.o * .52, 0, 0, 7); g.fill() }
      if (m.teeth > .3) { g.fillStyle = '#f8f0d8'; if (m.teeth > .95) g.fillRect(-1, -1, 2, 2); else { path(U, U.map(p => [p[0], p[1] - m.o * .34]).reverse()); g.fill() }
        g.strokeStyle = 'rgba(110,90,75,.75)'; g.lineWidth = .014; for (let i = -3; i <= 3; i++) { const x = m.x + (i + .5) * m.w * .3; path([[x, 1], [x, m.teeth > .95 ? -1 : -.02 + m.y - m.o * .2]]); g.stroke() } if (m.teeth > .95) { path(U.map((p, i) => [p[0], (p[1] + L[i][1]) / 2])); g.stroke() } }
      g.restore() }
    g.strokeStyle = INK; g.lineWidth = .090; path(U); g.stroke(); path(L); g.stroke()
    if (m.tongue > 1.05) { const i = Math.round(n * .69), [x, y] = L[i], l = (m.tongue - 1) * .42; g.beginPath(); g.moveTo(x - .105, y); g.lineTo(x - .105, y - l * .5); g.arc(x, y - l * .5, .105, Math.PI, 2 * Math.PI); g.lineTo(x + .105, y); g.closePath(); g.fillStyle = '#db5447'; g.fill(); g.lineWidth = .05; g.stroke(); g.lineWidth = .02; g.strokeStyle = '#9e2e29'; path([[x, y - .02], [x, y - l * .6]]); g.stroke() }
    else if (m.c > .05) { g.lineWidth = .068; for (const [i, s] of [[0, -1], [n, 1]]) { const [x, y] = U[i]; path([[x - .03 * s, y + .035], [x + .028 * s, y - .012]]); g.stroke() } }
  }
}
