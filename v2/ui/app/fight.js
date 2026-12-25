// The rules of version 2 (engine/rules/fight2.cpp, /gen/fight2.wasm) at 30 ticks a second, the clip choice of the v2 director, and the score strip on top.
import { FIGHTERS, LEVELS, MOVES } from './data.js'
import { WORDS, RULES } from './rules.js'
import { Turn } from './turn.js'
import { Leap } from './leap.js'
import { bitOf, caps } from './keymap.js'
import { cap, closer, Reach, strained } from './ring/signs.js'
const $ = (s, r = document) => r.querySelector(s), $$ = (s, r = document) => r.querySelectorAll(s), clamp = (x, a, b) => Math.max(a, Math.min(b, x)), smooth = x => (x = clamp(x, 0, 1), x * x * (3 - 2 * x))
const SPEED = 30
// Seen from the front, so the robot's left side is on the right.
const FIG = [['head', 'M17 2h10l3 5v6l-3 3H17l-3-3V7z'], ['torso', 'M12 19h20l1 6-3 12-3 3H17l-3-3-3-12z'], ['armR', 'M2 20h7v7l-1 9H2l-1-9zM1 38h7l1 10-2 4H1z'], ['armL', 'M42 20h-7v7l1 9h6l1-9zM43 38h-7l-1 10 2 4h6z'], ['legR', 'M13 42h8v10h-8zM12 54h9v10H10l1-4z'], ['legL', 'M31 42h-8v10h8zM32 54h-9v10h11l-1-4z']]
export const FIGURE = '<svg class="body" viewBox="0 0 44 65" aria-hidden="true">' + FIG.map(([k, d]) => `<path data-m="${k}" d="${d}"/>`).join('') + '</svg>'

const c0 = J => Math.round(J.L?.n || 0)
// Health is a fraction in the rules. Shown is a whole number, and nobody who still stands shows an empty bar.
export const shown = hp => hp > 0 ? Math.max(1, Math.round(hp)) : 0
// Page, rules, minds and picture engine read one block of memory. Parts of two versions would show a broken fight, so it does not begin (ring/fight.js, halt).
export const wrong = why => Object.assign(Error('parts of two versions: ' + why), { name: 'VersionError' })
export class Fight {
  constructor(o) { Object.assign(this, o); this.live = false; this.keys = this.tap = this.touch = this.padKeys = 0 }
  async load() { const r = await fetch('/gen/fight2.wasm'); if (!r.ok) throw Error('rules ' + r.status); this.w = (await WebAssembly.instantiate(await r.arrayBuffer())).instance.exports; if (!this.w.soft) this.old = wrong('these are the rules of version 1'); const s = this.w.state(); this.g = new Float32Array(this.w.memory.buffer, s, WORDS); this.i = new Int32Array(this.w.memory.buffer, s, WORDS); this.p = [this.g.subarray(8, 27), this.g.subarray(27, 46)] }
  html(r) {
    const side = (f, s, who) => `<div class="side ${s}" style="--c:${f.paint};--k:${f.ink}"><div class="plate"><b>${f.name}</b><small>${who}</small></div><div class="mods">${FIGURE}</div><div class="cols"><div class="hp"><i class="lost"></i><i class="now"></i></div><div class="sig"><i></i><span></span></div></div></div>`
    return `<h1 class="sr">${r.p1.name} against ${r.p2.name}</h1><div class="bug" role="group" aria-label="Score">${side(r.p1, 'a', 'You')}<div class="clock" role="timer">90</div>${side(r.p2, 'b', 'CPU')}</div>
    <div class="note a"></div><div class="note b"></div><p class="sr" aria-live="polite" id="say"></p>
    <a class="pauseBtn" href="${this.fightUrl(r, '/pause')}" aria-label="Pause"><svg viewBox="0 0 20 20" aria-hidden="true"><path d="M6 3v14M14 3v14"/></svg></a>
    <div class="touch"><div class="dpad"><button data-key="4" aria-label="Jump"><svg viewBox="0 0 20 20"><path d="m4 13 6-7 6 7"/></svg></button><button data-key="1" aria-label="Left"><svg viewBox="0 0 20 20"><path d="m13 4-7 6 7 6"/></svg></button><button data-key="2" aria-label="Right"><svg viewBox="0 0 20 20"><path d="m7 4 7 6-7 6"/></svg></button><button data-key="8" aria-label="Duck"><svg viewBox="0 0 20 20"><path d="m4 7 6 7 6-7"/></svg></button></div>
    <div class="acts"><button data-key="256">Special</button><button data-key="64">Throw</button><button data-key="128">Guard</button><button data-key="16">Jab</button><button data-key="32">Kick</button></div></div>
    <section class="pause" hidden aria-label="Paused" role="dialog"><h2>Paused</h2><nav><a class="cell" data-nav href="${this.fightUrl(r)}"><b>Resume</b></a><a class="cell" data-nav data-act="again" href="${this.fightUrl(r)}"><b>Start again</b></a><a class="cell" data-nav href="/solo/${r.p1.id}/vs/${r.p2.id}?arena=${r.arena.id}&level=${r.level.id}"><b>Leave the fight</b></a></nav>
    <dl>${MOVES.map(m => `<div><dt>${m.id === 'signature' ? r.p1.sig : m.name}</dt><dd class="k" data-keys="${m.keys}"></dd><dd class="tch">${m.touch}</dd></div>`).join('')}</dl></section>`
  }
  start(r, seam, time) {
    this.r = r; const pick = f => FIGHTERS.indexOf(f), q = r.q.get('seed'); this.w.reset(pick(r.p1), pick(r.p2), LEVELS.indexOf(r.level) - 1, q ? +q : crypto.getRandomValues(new Uint32Array(1))[0])
    this.live = true; this.paused = this.frozen = false; this.acc = 0; this.delay = 112; this.age = 100; this.event = 0; this.said = {}; this.want = 0; this.reach = new Reach(); this.koWait = 0; this.loss = [150, 150]; this.lossHold = [0, 0]; this.zoom = 3.92; this.focus = 0; this.prev = [this.snap(0), this.snap(1)]; this.now = [this.snap(0), this.snap(1)]; this.keys = this.tap = this.touch = 0; this.over = false; this.callT = [0, 0]; this.sparks ??= this.makeSparks()
    const st = this.stage; st.mood('neon'); this.slots = [r.p1, r.p2].map((f, i) => ({ slot: 'ab'[i], bot: st.get(i, i, f.ready), s: f.ready ? 1 : f.h / 1.98, z: 0, yaw: 0 })); this.d = [{ clip: '', idle: 0, phase: 0 }, { clip: '', idle: 40, phase: 0 }]
    st.cast(this.slots); for (const s of this.slots) s.bot.setLost([]); this.slots.forEach((s, i) => { s.turn = s.bot.turn ??= new Turn(s.bot); s.turn.style([r.p1, r.p2][i].id); s.turn.reset(); s.leap = s.bot.leap ??= new Leap(s.bot, s.turn); s.leap.reset() }); st.openArena(seam, time)
    this.first = true; const t = $('.touch'); if (t) for (const n of ['pointerdown', 'pointermove', 'pointerup', 'pointercancel']) t.addEventListener(n, e => this.finger(e)); this.fingers = new Map()
    $('[data-act=again]').addEventListener('click', e => { e.preventDefault(); e.stopPropagation(); this.live = false; this.go(this.fightUrl(this.r)) }); this.hud()
  }
  stop() { this.live = false; for (const s of this.slots || []) s.leap?.still(), s.turn?.undo(), s.leap?.undo(); for (const b of [this.stage.volt, ...this.stage.dummy]) b?.setLost([]); /* menus show whole robots */ this.stage.word.visible = false; if (this.sparks) this.sparks.visible = false; this.stage.flash.intensity = 0; this.stage.shutArena(); this.stage.time = 0 }
  pause(v) { if (!this.live) return; if (v && !this.paused) this.release(); this.paused = v; if (v) for (const e of document.querySelectorAll('[data-keys]')) e.innerHTML = caps(e.dataset.keys, this.p[0][2] < 0) }
  snap(i) { const b = this.p[i]; return { x: b[0], y: b[1], face: b[2], hp: b[3], act: b[4], frame: b[5], dur: b[6], vx: b[7], vy: b[8] } }
  /* input */
  key(e, r) { if (r.sub === 'pause') return false; const k = bitOf(e.code); if (e.code === 'KeyP' && !e.repeat) { this.frozen = !this.frozen; return true } if (!k) return ['Tab', 'Enter'].includes(e.code) ? (e.preventDefault(), this.skip(), true) : false; e.preventDefault(); if (!e.repeat) { this.keys |= k; this.tap |= k; if (this.delay > 30 && k >= 16) this.skip() } return true }
  skip() { if (this.delay > 30) this.delay = 30 }
  up(e) { const k = bitOf(e.code); if (k) this.keys &= ~k }
  pad(k) { this.tap |= k & ~this.padKeys; if (k >= 16) this.skip(); this.padKeys = k }
  release() { this.keys = this.tap = this.touch = this.padKeys = 0; this.fingers?.clear() }
  finger(e) { e.preventDefault(); const t = $('.touch'); if (e.type === 'pointerdown') { t.setPointerCapture(e.pointerId); this.skip() } else if (!this.fingers.has(e.pointerId)) return
    if (e.type === 'pointerup' || e.type === 'pointercancel') this.fingers.delete(e.pointerId); else { const o = document.elementFromPoint(e.clientX, e.clientY); let k = +o?.closest('[data-key]')?.dataset.key || 0; const d = $('.dpad').getBoundingClientRect(), x = (e.clientX - d.left) / d.width - .5, y = (e.clientY - d.top) / d.height - .5; if (Math.abs(x) < .62 && Math.abs(y) < .62) k = (x < -.13 ? 1 : x > .13 ? 2 : 0) | (y < -.13 ? 4 : y > .13 ? 8 : 0); this.fingers.set(e.pointerId, k) }
    const was = this.touch; this.touch = [...this.fingers.values()].reduce((a, b) => a | b, 0); this.tap |= this.touch & ~was; for (const b of t.querySelectorAll('button')) b.classList.toggle('on', !!(this.touch & b.dataset.key)) }
  /* one engine tick */
  step() {
    const g = this.g, p = this.p; for (const d of this.d) d.idle++
    if (g[2] && this.koWait > 0) { this.koWait--; return }
    if (--this.delay > 0) { if (this.delay > 5) this.tap = 0; return }
    this.prev = [this.snap(0), this.snap(1)]; const before = p.map(b => b[3]), k = this.keys | this.touch | this.padKeys | this.tap; this.age++
    if (this.tap & 256) this.want = 36; else if (this.want) this.want--
    this.w.step(k, -1); this.tap = 0; this.now = [this.snap(0), this.snap(1)]
    if (p[0][4] === 16) this.want = 0; this.reach.tick(this)
    for (const n of [0, 1]) { if (p[n][3] < before[n]) this.lossHold[n] = 12; else if (this.lossHold[n]) this.lossHold[n]--; else this.loss[n] = Math.max(p[n][3], this.loss[n] - 1.6) }
    if (g[2] && !this.over) { this.over = true; this.koWait = g[0] ? 7 : 0 }
    if (this.event !== g[3]) { this.event = g[3]; this.age = 0; this.hit() }
    const lost = this.lost(); for (const n of [0, 1]) { const s = lost[n].join(); if (s !== (this.said[n] || '')) { const add = lost[n].filter(x => !(this.said[n] || '').includes(x))[0]; this.said[n] = s; if (add) this.call(1 - n, { head: 'Head off', arm_L: 'Left arm off', arm_R: 'Right arm off', leg_L: 'Front leg off', leg_R: 'Back leg off' }[add]) } }
    if (g[2] && Math.max(p[0][5], p[1][5]) > 125 && !this.gone) { this.gone = true; const won = g[2] === 3 ? 'draw' : g[2]; setTimeout(() => { this.gone = false; if (this.live) this.go(this.fightUrl(this.r, '/result', `&won=${won}&left=${Math.ceil(g[0] / 60)}`), true) }) }
  }
  lost() { const g = this.g; return [0, 1].map(n => { const w = 55 + n * 3, m = 69 + n * 3, l = []; if (g[m] >= 32) l.push('head'); if (g[w] >= 28) l.push('arm_L'); if (g[w + 1] >= 28) l.push('arm_R'); if (g[m + 1] >= 32) l.push('leg_L'); if (g[m + 2] >= 32) l.push('leg_R'); return l }) }
  hit() { const g = this.g, by = g[7], block = g[6] === 1, combo = Math.max(this.p[0][9], this.p[1][9])
    const t = ['', 'Perfect guard', 'Punish', 'Anti-air', 'Guard broken', 'Counter', 'Clash'][g[46]] || (g[6] === 9 ? 'Knocked down' : g[6] === 7 ? 'Throw' : block ? '' : combo > 1 ? combo + ' hits' : ''); if (t) this.call(g[46] === 1 ? 1 - by : by, t)
    const s = this.sparks, n = block ? 8 : 18; s.visible = true; s.age = 0; s.n = n; for (let i = 0; i < 24; i++) { const a = (i * 2.399), v = .035 + (i * 37 % 10) * .008; s.v[i] = [Math.cos(a) * v * (block ? .7 : 1.2) + (this.p[by][2]) * .03, Math.sin(a) * v + .03, Math.sin(a * 3) * v * .6 + .02]; s.at[i] = [g[4], g[5], .28] } }
  call(side, text) { const e = $('.note.' + 'ab'[side]); if (!e) return; e.textContent = text; e.classList.add('on'); this.callT[side] = 21; $('#say').textContent = text }
  /* clip and frame for a robot, after v2/engine/src/anim/director.cpp */
  clip(i, alpha) {
    const g = this.g, b = this.p[i], foe = this.p[1 - i], ints = this.i.subarray(i ? 27 : 8), d = this.d[i], bot = this.slots[i].bot, J = bot.leap?.ok ? bot.leap : null, now = { y: b[1], face: b[2], act: b[4], vx: b[7], vy: b[8] }, act = b[4], t = b[5] + (this.over && this.koWait || this.delay > 0 ? 0 : alpha), fresh = d.act !== act || b[5] < (d.frame ?? 0) - .5; if (d.act !== act) d.was = d.act; d.act = act; d.frame = b[5]
    const gone = this.lost()[i], noL = gone.includes('leg_L'), noR = gone.includes('leg_R'), right = g[53 + i] > 0, armR = gone.includes('arm_R'), rest = noL && noR ? 'no_legs' : noL ? 'one_leg_R' : noR ? 'one_leg_L' : 'idle', idle = d.idle + alpha
    if (this.delay > 0) { const at = (i ? 76 : 112) - this.delay + alpha; return at >= 0 && at < bot.len('intro') - 1 ? ['intro', at, 8] : ['idle', idle, 8] }
    if (act !== 2 && J) { const c = J.down(now, rest === 'idle'); if (c && (act === 0 || act === 1) && c[2] !== null && (act === 1 || c[3])) d.idle = act ? b[7] * b[2] > 0 ? 0 : 13 : -c0(J) /* the stance starts where the landing ends, a walk with the boot that came down */; if (c?.[0]) return c.slice(0, 3); if (c) { const r = Fight.prototype.ground.call(this, i, alpha, act, t, fresh, rest, d.idle + alpha, noR, right, armR); return [r[0], r[1], c[2]] } }
    return Fight.prototype.ground.call(this, i, alpha, act, t, fresh, rest, idle, noR, right, armR, J && act === 2 ? J.air(now, alpha, fresh) : null)
  }
  ground(i, alpha, act, t, fresh, rest, idle, noR, right, armR, air) {
    const g = this.g, b = this.p[i], foe = this.p[1 - i], ints = this.i.subarray(i ? 27 : 8), d = this.d[i], bot = this.slots[i].bot
    switch (act) {
      case 1: { const f = b[7] * b[2] > 0; d.phase += 0; return [rest === 'idle' ? f ? 'walk_f' : 'walk_b' : rest + (f ? '_f' : '_b'), idle, 7] }
      case 2: return air || [b[8] > .03 ? 'jump_rise' : b[8] < -.03 ? 'jump_fall' : 'jump_apex', idle, 6]
      case 3: return t < bot.len('duck_in') - 1 && this.prev[i].act !== 8 && this.prev[i].act !== 9 && d.was !== 4 /* down there already */ ? ['duck_in', t, 4] : ['duck', idle, 5]
      case 4: { const low = ints[12] & 8; return b[6] > 2 ? [low ? 'block_low_hit' : 'block_hit', t, 2] : !low && t < bot.len('block_in') - 1 ? ['block_in', t, 3] /* shut at once, a short stop, then it settles */ : [low ? 'block_low' : 'block', idle, 5] }
      case 5: return [['jab_', 'jab_hook_', 'jab_over_'][clamp(ints[17], 0, 2)] + (right ? 'R' : 'L'), t, 3]
      case 6: return [noR ? 'boot_L' : 'boot_R', t, 4]; case 7: return foe[4] === 12 ? ['throw_lift', foe[5] + alpha, 4] : ['throw', t, 4]
      case 8: return [right ? 'low_R' : 'low_L', t, 3]; case 9: return ['sweep', t, 4]; case 10: return [noR ? 'dive_L' : 'dive_R', t, 4]
      case 11: { if (fresh) { const k = g[6], h = g[5] - b[1]; d.hit = b[1] > 0 || b[8] > 0 ? 'hit_launch' : g[46] === 4 ? 'guard_break' : k === 8 ? 'hit_low' : [5, 26, 28].includes(k) ? 'hit_high' : k === 10 || k === 6 && h < 1 ? 'hit_mid' : 'hit_heavy' } return [d.hit, t * (bot.len(d.hit) - 1) / Math.max(1, b[6]), 3] }
      case 12: return ['thrown', t, 4]; case 30: return ['tripped', t, 4]; case 13: return ['ko', t, 4]
      case 14: { const c = 'win_a'; return t < bot.len(c) - 1 ? [c, t, 12] : ['win_a_hold', t, 12] }
      case 15: return [armR ? 'upper_L' : 'upper', t, 4]; case 16: return ['sig_circuit_breaker', t, 4]; case 26: return [right ? 'airjab_R' : 'airjab_L', t, 3]
      case 27: return ['roundhouse', t, 5]; case 28: return ['headbutt', t, 4]; case 29: return [armR ? 'backfist_L' : 'backfist_R', t, 4]
      default: return [rest, idle, d.was === 4 ? 9 : 6] // the guard comes down slower than it went up
    }
  }
  frame(dt) {
    const run = !(this.paused || this.frozen); if (run) { this.acc += dt * SPEED; while (this.acc >= 1) { this.acc--; this.step(); if (!this.live) return } for (const n of [0, 1]) if (this.callT[n] > 0 && (this.callT[n] -= dt * SPEED) <= 0) $('.note.' + 'ab'[n])?.classList.remove('on') }
    this.draw(run ? dt : 0)
  }
  frameNow() { if (this.live) { this.first = true; this.draw(0) } }
  draw(dt) {
    const g = this.g, al = clamp(this.acc, 0, 1), st = this.stage, [w, h] = this.size(), lost = this.lost()
    this.slots.forEach((s, i) => { const a = this.prev[i], b = this.now[i], still = this.delay > 0 || g[2] && this.koWait; s.x = still ? b.x : a.x + (b.x - a.x) * al; s.y = still ? b.y : a.y + (b.y - a.y) * al; s.face = b.face || 1; s.bot.setLost(lost[i]); const calm = still || g[1] > 0 ? 0 : dt * SPEED; s.leap.next(b, calm); const turns = s.turn.stride(this.d[i], b), [c, f, bl] = this.clip(i, al), d = this.d[i], re = c === d.clip && f < d.at - 6 && !/idle|walk|duck$|block|jump|hold|leg/.test(c); s.leap.still(); s.turn.keep(); s.turn.undo(); s.leap.undo(); s.bot.pose(c, f, turns ? 0 : bl / SPEED, dt, re); s.leap.step({ x: s.x, y: s.y, face: s.face, s: s.s || 1, dt: calm, act: b.act, frame: b.frame + al, turns }); s.turn.step({ x: s.x, y: s.y, face: s.face, s: s.s || 1, dt: calm, air: b.y > 0, ...Turn.wait(b.act, b.frame + al, c, this.p[i][11]) }); s.bot.root.updateMatrixWorld(true); s.leap.sway(s, dt); d.clip = c; d.at = f })
    // camera: the gameplay framing of the contract; close shots before the bell and after the last hit
    const [p, c] = this.slots, r = w / h, dist = Math.abs(p.x - c.x), top = Math.max(p.y, c.y), k = 1 - Math.exp(-dt * 6), aim = Math.min(3.95, 14 * r / (dist + 2.26), 3.92 - top * 1.04), snap = this.first
    this.zoom = snap ? aim : this.zoom + (aim - this.zoom) * k; this.focus = snap ? (p.x + c.x) / 2 : this.focus + ((p.x + c.x) / 2 - this.focus) * k
    const ly = 1.23 + .44 * top - (r < 1 ? 1.95 / this.zoom : 0), tilt = Math.max((.49 - ly) / 7, .15), base = { px: this.focus, py: ly + 7 * tilt, pz: 7, tx: this.focus, ty: ly, tz: 0, fov: 2 * Math.atan(1 / this.zoom) * 57.2958, ox: 0, oy: 0 }
    let v = base, word = null; const close = (s, dir) => ({ px: s.x + dir * .9, py: 1.18, pz: 7, tx: s.x + dir * (r > 1 ? .34 : 0), ty: r > 1 ? 1.12 : .9, tz: 0, fov: r > 1 ? 19 : 34, ox: 0, oy: 0 })
    if (this.delay > 30 && !this.calm()) { const n = this.delay > 70 ? 0 : 1, f = n ? this.r.p2 : this.r.p1; v = close(this.slots[n], n ? -1 : 1); v.px += (n ? 1 : -1) * ((n ? 70 : 112) - this.delay + al) * .006; word = [f.name.toUpperCase(), f.paint, 1.5, this.slots[n].x + (n ? -.42 : .42), 1.42, 'expanded'] }
    else if (this.delay <= 9 && this.delay > -19 && !g[2]) word = ['FIGHT', '#f7f2e6', 1.36, this.focus, 1.62, 'expanded']
    else if (g[2] && this.age < 400) { const t = Math.max(this.p[0][5], this.p[1][5]), n = g[2] === 2 ? 1 : 0; word = t < 60 ? [g[0] ? 'K.O.' : 'TIME', '#f7f2e6', 1.5, this.focus, 1.6, 'expanded'] : null; if (g[2] !== 3) { const q = smooth((t - 30) / 60), z = close(this.slots[n], this.slots[n].face); for (const m in base) base[m] += (z[m] - base[m]) * q; v = base } }
    if (word) { st.setWord(word[0], word[1], word[5]); st.word.visible = true; const m = r < 1 ? Math.min(1, r * 1.5) : 1; st.word.scale.set(word[2] * m, word[2] * m, 1); st.word.position.set(word[3], word[4], -1.15) } else st.word.visible = false
    const cut = this.shotN !== undefined && this.shotN !== (this.delay > 70 ? 0 : this.delay > 30 ? 1 : 2) && this.delay > 30; this.shotN = this.delay > 70 ? 0 : this.delay > 30 ? 1 : 2
    if (snap) st.go(v, st.fresh ? .9 : 0), st.fresh = false; else if (st.t >= 1 || cut) { if (this.delay <= 30 && this.delay > 0 && !this.back) { this.back = true; st.go(v, 1) } else if (st.t >= 1 || cut) { st.t = 1; st.to = v } } else st.to = v
    if (this.delay > 30 || this.delay <= 0) this.back = false
    this.first = false; this.sparkle(dt); this.hud()
  }
  // sparks: short streaks, thick at the head, falling
  makeSparks() { const T = this.stage.T, n = 24, geo = new T.BufferGeometry(), idx = []; geo.setAttribute('position', new T.BufferAttribute(new Float32Array(n * 9), 3)); for (let i = 0; i < n; i++) idx.push(i * 3, i * 3 + 1, i * 3 + 2); geo.setIndex(idx)
    const m = new T.Mesh(geo, new T.MeshBasicMaterial({ color: '#ffcf7a', transparent: true, blending: T.AdditiveBlending, depthWrite: false, toneMapped: false, side: 2 })); m.frustumCulled = false; m.visible = false; m.v = []; m.at = []; m.age = 99; m.n = 0; this.stage.scene.add(m); return m }
  sparkle(dt) { const s = this.sparks; if (!s.visible) return; s.age += dt * SPEED; const a = s.geometry.attributes.position, f = s.age, b = Math.max(0, f - 1.5)
    for (let i = 0; i < 24; i++) { if (i >= s.n || !s.v[i]) { for (const k of [0, 1, 2]) a.setXYZ(i * 3 + k, 0, -9, 0); continue } const v = s.v[i], o = s.at[i], y = t => o[1] + v[1] * t - .0022 * t * t, hx = o[0] + v[0] * f, hy = y(f), z = o[2] + v[2] * f, tx = o[0] + v[0] * b, ty = y(b), l = Math.hypot(hx - tx, hy - ty) || 1, w = .0065 * (1 - f / 22), nx = -(hy - ty) / l * w, ny = (hx - tx) / l * w; a.setXYZ(i * 3, hx + nx, hy + ny, z); a.setXYZ(i * 3 + 1, hx - nx, hy - ny, z); a.setXYZ(i * 3 + 2, tx, ty, z) }
    a.needsUpdate = true; s.material.opacity = clamp(1.3 - f / 13, 0, 1); this.stage.flash.position.set(this.g[4], this.g[5], .9); this.stage.flash.intensity = Math.max(0, 9 - f * 1.6); if (f > 18) s.visible = false }
  hud() {
    const g = this.g, bug = $('.bug'); if (!bug) return; $('.clock').textContent = String(Math.ceil(g[0] / 60)).padStart(2, '0'); $('.clock').classList.toggle('low', g[0] > 0 && g[0] < 600); bug.classList.toggle('wait', this.delay > 30); bug.classList.toggle('done', !!g[2] && Math.max(this.p[0][5], this.p[1][5]) > 52); const lost = this.lost()
    ;[0, 1].forEach(i => { const b = this.p[i], e = $('.side.' + 'ab'[i]), w = 55 + i * 3, m = 69 + i * 3, id = b[11], f = FIGHTERS[id]
      $('.now', e).style.transform = `scaleX(${shown(b[3]) / 150})`; $('.lost', e).style.transform = `scaleX(${shown(this.loss[i]) / 150})`; e.classList.toggle('crit', b[3] <= 52.5)
      const arm = this.whole ? 12 : 13 /* where nothing comes off the arms stop short of 13 */, st = { head: [g[m], 32, 16], armL: [g[w], 28, arm], armR: [g[w + 1], 28, arm], legL: [Math.max(g[m + 1], g[w + 2] >= 26 ? 16 : 0), 32, 14], legR: [Math.max(g[m + 2], g[w + 2] >= 26 ? 16 : 0), 32, 14] }
      for (const n in st) { const c = st[n][0] >= st[n][1] ? 'gone' : st[n][0] >= st[n][2] ? 'hurt' : '', q = $(`[data-m=${n}]`, e); if (q.getAttribute('class') !== c) q.setAttribute('class', c) }
      const off = lost[i].includes('head') || ([4, 5].includes(id) ? g[w + 2] >= 26 : lost[i].includes('arm_L') && lost[i].includes('arm_R')), cd = b[18], s = Math.ceil(cd / 60), me = i === 0, far = Math.abs(this.p[0][0] - this.p[1][0]) > RULES.sigRange[id] + .02
      const text = off ? f.sig + ' lost' : me && this.reach?.left ? 'Too far away' : b[4] === 16 ? f.sig : g[61 + i] >= 32 ? strained(f) : g[65 + i] > 0 ? 'Slowed' : cd > 0 ? f.sig : me && far && innerWidth > 600 ? closer(f) : f.sig
      const next = me && !off && !this.reach?.left && this.prefs?.hints !== false && this.steps, more = next && next.strip(this), z = $('.sig', e), t = z.lastChild, max = this['cd' + i] = Math.max(this['cd' + i] || 1, cd, 1); if (!cd) this['cd' + i] = 1; const html = more || text + (me && !cd && !off ? ' ' + cap(256, this.dev) + (next && !far ? next.ready(this) : '') : cd > 0 ? ` <b>${s}</b>` : ''); if (t.dataset.h !== html) { t.dataset.h = html; t.innerHTML = html }
      z.firstChild.style.transform = `scaleX(${off ? 0 : 1 - cd / max})`; z.classList.toggle('ready', !off && !cd && !(me && far)); z.classList.toggle('off', off); z.classList.toggle('fire', b[4] === 16)
      if (me) { const sp = $('.acts [data-key="256"]'); if (sp) { const cue = next ? next.cues(this) : 0, how = cue & 256 ? next.list[0].how : ''; for (const x of $$('.touch button')) x.classList.toggle('cue', !!(cue & x.dataset.key)); sp.textContent = how || (off ? 'Off' : cd ? s + ' s' : 'Special'); sp.classList.toggle('dim', !(cue & 256) && (off || cd > 0)) } } })
  }
}
