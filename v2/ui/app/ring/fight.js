// A fight in the engine, seen by the page: the rules (fight2.wasm) and the fighting mind step here, kb.wasm draws, the score strip, the lettering
// and the subtitles are HTML. Phases, also as data-phase on <body>: card (loading), fight, ko (the winner performs), end (the result), stop (it cannot start).
import { rival, FIGHTERS, LEVELS, MOVES, STYLES, ANSWERS, SIGNS } from '../data.js'
import { Fight, FIGURE, shown, wrong } from '../fight.js'
import { WORDS } from '../rules.js'
import { Host } from './host.js'
import { flash, warning } from './lights.js'
import { glass, Touch } from './touch.js'
import { sign } from './wide.js'
import { Sound, VOLUMES } from './sound.js'
import { lights, Reach, show, Signs, Steps } from './signs.js'
import { bitOf } from '../keymap.js'
import { guard } from '../guard.js'
import { Online, QUIET } from '../net/ring.js'
import { Opponent } from '/ai/opponent.js'
import * as MIND from '/ai/step.js'
import { TELLS } from '/ai/tells.js'
const $ = (s, r = document) => r.querySelector(s), cap = s => s[0].toUpperCase() + s.slice(1)
// the engine's events (src/fight/match.h) as names for sound and voice
const EVENTS = ['hit', 'blocked', 'clash', 'slam', 'land', 'jump', 'act', 'partLost', 'ko', 'winner'], PARTS = ['Left arm off', 'Right arm off', 'Shin plates off', 'Head off', 'Front leg off', 'Back leg off'], PART = ['arm_L', 'arm_R', 'shins', 'head', 'leg_L', 'leg_R']
const FEEDBACK = ['', 'Perfect guard', 'Punish', 'Anti-air', 'Guard broken', 'Counter', 'Clash']

export class Ring extends Fight {
  constructor(o) { // o: go, fightUrl, resultUrl, selectUrl, calm, route, size, prefs, bus(name, data), lights(on)
    super(o); this.dev = matchMedia('(pointer: coarse)').matches ? 'touch' : 'keys'; this.phase = ''; this.showStats = new URLSearchParams(location.search).has('stats'); this.run = 0; this.ms = 1000; this.host = new Host({ words: WORDS, prefs: o.prefs, calm: o.calm, sample: c => { this.w.reset(c.p1.n, c.p2.n, 0, 1); return this.g.slice() }, step: (k, heap, at) => { if (this.tick(k) === false) return false; heap.set(this.g, at); return true }, on: (n, d) => this.heard(n, d), busy: () => !!this.sound.key && this.sound.key !== this.sound.done })
    this.sound = new Sound(o.prefs); this.held = false
    this.glass = new Touch({ prefs: o.prefs, on: () => this.live && this.phase === 'fight' && !this.paused && !this.held && !this.quiet, first: () => { this.dev = 'touch'; this.skip() }, tap: k => { this.tap |= k } })
    addEventListener('kb-victory', e => { if (!this.live) return; const d = e.detail; if (d.at === 'start') this.victory = { t: 0, seconds: d.seconds, move: d.move, side: d.side }; this.bus('victory', d) })
    addEventListener('pointerdown', e => { if (this.phase === 'ko' && !e.target.closest('a')) this.hurry() })
  }
  set(phase) { this.phase = phase; document.body.dataset.phase = phase; this.changed?.() }
  // The phone is being turned: everything waits as in a pause, without its page
  hold(v) { if (v === this.held) return; this.held = v; if (v) this.release() }
  release() { super.release(); this.glass?.release(); this.net?.input(0) }
  cast(r) { return { p1: r.p1, p2: r.p2, arena: r.arena.id } }

  html(r) {
    const side = (f, s, who) => `<div class="side ${s}" style="--c:${f.paint};--k:${f.ink}"><div class="plate"><b>${f.name}</b><small>${who}</small></div><div class="mods">${FIGURE}</div><div class="cols"><div class="hp"><i class="lost"></i><i class="now"></i></div><div class="sig"><i></i>${lights(f)}<span></span></div></div></div>`
    const habits = [...SIGNS[r.p2.id].map(s => [s.see, s.answer]), ...Object.entries(TELLS).filter(([, t]) => t.robot === r.p2.id).map(([k, t]) => [t.see, ANSWERS[k]])]
    return `<h1 class="sr">${r.p1.name} against ${r.p2.name}</h1><div class="bug wait" role="group" aria-label="Score">${side(r.p1, 'a', 'You')}<div class="clock" role="timer">90</div>${side(rival(r.p1, r.p2), 'b', r.level.name)}</div>
    <div class="note a"></div><div class="note b"></div><p class="sr" aria-live="polite" id="say"></p><div class="word" aria-hidden="true"></div>
    <p class="step" hidden aria-hidden="true"><span class="in"></span><i></i></p><p class="tell" hidden><b></b><span></span><i></i></p><p class="busy" hidden>Restoring the picture</p>
    <a class="pauseBtn" href="${this.fightUrl(r, '/pause')}" aria-label="${r.net ? 'Leave the fight' : 'Pause'}"><svg viewBox="0 0 20 20" aria-hidden="true"><path d="${r.net ? 'M4 4l12 12M16 4 4 16' : 'M6 3v14M14 3v14'}"/></svg></a>
    ${glass}
    <section class="card" aria-label="Loading"><a class="back" href="${this.selectUrl(r)}" data-nav><svg viewBox="0 0 20 20" aria-hidden="true"><path d="M12 3 5 10l7 7"/></svg>${r.net ? 'Leave' : 'Fighters'}</a><section class="info l"><b>${r.p1.style}</b><span class="sg">${r.p1.sig}</span><p class="choice">${r.p1.move}</p></section><section class="info r"><b>${r.p2.style}</b><p class="choice">${STYLES[r.p2.id]}</p>${SIGNS[r.p2.id].slice(0, 1).map(s => `<p>${cap(s.see)}?<br>${s.answer}.</p>`).join('')}</section>
    <div class="bar"><i></i><span class="pic"></span><b>${r.arena.name}<small>${r.arena.place}</small></b><span role="status">Loading</span></div></section>
    ${sign(r, this.fightUrl(r, '', r.q.get('upright') ? '' : '&upright=1'), this.net ? this.fightUrl(r, '/pause') : this.selectUrl(r))}
    ${warning(r.arena, this.selectUrl(r), this.selectUrl(r, '/arena'))}
    <section class="halt" hidden><h2></h2><p></p><nav></nav></section>
    ${r.net ? Online.ask(r, this) : `<section class="pause" hidden aria-label="Paused" role="dialog"><h2>Paused</h2><p class="rule">${r.parts.rule}</p><nav><a class="cell" data-nav data-act="resume" href="${this.fightUrl(r)}"><b>Resume</b></a><a class="cell" data-nav data-act="again" href="${this.fightUrl(r)}"><b>Start again</b></a>${r.arena.lights ? `<a class="cell" data-nav href="${this.fightUrl(r, '/lights')}"><b>Lights</b></a>` : ''}<a class="cell" data-nav href="/settings/sound?from=${encodeURIComponent(this.fightUrl(r, '/pause'))}"><b>Settings</b></a><a class="cell" data-nav href="${this.selectUrl(r)}"><b>Leave the fight</b></a></nav>
    <h3>${r.p1.sig}</h3><p class="choice">${r.p1.move}</p><a class="trial" data-nav href="/practice/${r.p1.id}/${r.p1.lesson}">Practice with ${r.p1.name}</a>
    ${habits.length ? `<h3>What ${r.p2.name} gives away</h3><ul class="habits">${habits.map(([see, answer]) => `<li><b>${cap(see)}</b><span>${answer}</span></li>`).join('')}</ul>` : ''}
    <dl>${MOVES.map(m => `<div><dt>${m.id === 'signature' ? r.p1.sig : m.name}</dt><dd class="k" data-keys="${m.keys}"></dd><dd class="tch">${m.touch}</dd></div>`).join('')}</dl></section>`}`
  }
  // the page's part of a new fight: always the same elements, so the strip never jumps
  start(r) {
    const run = ++this.run; this.anew = false; this.r = r; this.net = r.net || null; this.quiet = false; this.live = false; this.release(); this.victory = null; this.wish = false; this.done = false; this.paused = !!r.sub && !this.net; this.waiting = false; this.frozen = false; this.wire()
    if (this.old || MIND.WORDS !== WORDS) return this.halt(this.old || wrong(`the page knows ${WORDS} words of the fight, the minds ${MIND.WORDS ?? 75}`))
    if (!this.host.supported) return this.halt({ gpu: true })
    if (this.host.ready(this.cast(r))) return this.begin()
    this.set('card'); this.lights(true); this.count(); Promise.all([this.want(r), Promise.race([this.sound.ready, new Promise(ok => setTimeout(ok, 9000))])]).then(() => { if (run === this.run && this.r) this.begin() }, e => { if (run === this.run && this.r) this.halt(e) })
  }
  // the elements of the page answer to this fight
  wire() { $('[data-act=again]')?.addEventListener('click', e => { e.preventDefault(); e.stopPropagation(); this.again() }) }
  // Out of the pause into Settings and back: the fight stands still behind them and is still there afterwards. from: the address Settings lead back to
  keeps(from) { return !!this.r && this.live && this.phase === 'fight' && !this.g[2] && from === this.fightUrl(this.r, '/pause') }
  back(r) { this.r = r; this.told = ''; this.shownWord = undefined; this.wire(); $('[data-act=resume] b').textContent = this.unplayed ? 'Start' : 'Resume'; $('[data-act=again]').hidden = this.unplayed; this.hud(); this.host.retier() } // new elements for the same fight; another picture quality takes effect now
  // picture and sound of one fight
  want(r) { const c = this.cast(r); this.sound.want({ p1: r.p1, p2: r.p2, arena: c.arena }); return this.host.want(c) }
  again() { this.anew = true; this.resume(this.fightUrl(this.r)) }
  count() { const e = $('.card'); if (!e) return; const p = Math.round(this.host.progress() * 100); if (p !== this.shown) { this.shown = p; $('i', e).style.transform = `scaleX(${p / 100})`; for (const t of [$('[role=status]', e), $('.turn .load')]) t.textContent = `Loading ${p} %` } }
  // The notice about flashing light. Before a fight nothing moves until the player has chosen.
  ask(on) {
    const e = $('.ask'); if (!e) return; e.hidden = !on || this.phase === 'stop'
    if (on) { flash.show(e, this.prefs, this.live); $('[data-flash=soft]', e).focus({ focusVisible: true }) } else if (this.waiting) this.begin()
  }
  lamps() { const m = this.host.E?.m; if (m?._kb_lights) flash.apply(m, this.prefs, this.r?.arena) }
  begin() {
    if (this.r.sub === 'lights') { this.waiting = true; return this.set('card') } if (this.net && !this.net.on) return Online.loaded(this) /* the other one is still loading: both begin at the same moment */
    this.waiting = false; this.lamps(); this.host.track?.restart()
    const r = this.r, n = f => FIGHTERS.indexOf(f), level = LEVELS.indexOf(r.level) - 1, q = r.q.get('seed'), seed = q ? +q : crypto.getRandomValues(new Uint32Array(1))[0], intro = r.q.get('intro') !== '0' && r.sub !== 'pause'
    if (this.net) { this.net.view(this.g); this.foe = QUIET } else { this.w.reset(n(r.p1), n(r.p2), level, seed) } this.whole = r.parts.id === 'whole'; if (!this.net) this.foe = new Opponent(this.w, { level, seed, whole: this.whole }); this.prev = [this.snap(0), this.snap(1)]; this.now = this.prev; this.signs = new Signs(r, true); this.steps = new Steps(r.p1.id, r.p1.sig); this.reach = new Reach(); this.age = 100; this.event = 0; this.best = [0, 0]; this.loss = [150, 150]; this.lossHold = [0, 0]; this.callT = [0, 0]; this.told = ''; this.tellFor = 0; this.victory = null; this.wish = false; this.done = false; this.since = 0; this.cd0 = this.cd1 = 1
    const E = this.host.E; this.still = null; this.ms = Math.max(this.ms, 1000); this.host.size(); E.begin(this.g, intro); if (this.net) Online.begin(this); this.delay = E.m._kb_clock(0); this.sound.begin(this.cast(r), this.g); this.live = true; this.host.sharpen(true); this.set('fight'); this.shown = -1
    const v = $('#view'), was = v.hidden; E.m._kb_frame(this.ms); v.hidden = false; if (was) this.lights(false, v); this.hud(); this.bus('begin', { you: r.p1.id, them: r.p2.id, arena: r.arena.id, level: r.level.id })
    if (this.net) return // nothing here can wait
    $('[data-act=resume] b').textContent = r.sub === 'pause' ? 'Start' : 'Resume' // opened paused, by reload or address: nothing to go back to, the fight begins
    $('[data-act=again]').hidden = r.sub === 'pause'; this.unplayed = r.sub === 'pause'; if (r.sub === 'pause') { this.pause(true); this.began() }
  }
  // It cannot start: say why, and offer what works
  halt(e) {
    const two = e.name === 'VersionError'
    this.live = false; this.set('stop'); const b = $('.halt'), r = this.r; if (!b) return; b.hidden = false; console.warn('fight:', e.message || 'no WebGPU'); this.bus('halt', { why: e.gpu ? 'gpu' : two ? 'version' : 'files' })
    $('h2', b).textContent = e.gpu ? 'This browser cannot show the fights' : two ? 'Reload the page' : 'Loading stopped'; $('p', b).textContent = e.gpu ? `They need WebGPU${isSecureContext ? '' : ' and an address that starts with https'}. Open Knockbots in a current Chrome, Edge or Safari with hardware acceleration switched on.` : two ? 'Your browser kept parts of an older Knockbots, and they do not fit the new ones. Reload to get everything new.' : 'The files for this fight did not arrive. Check your connection.'
    $('nav', b).innerHTML = (e.gpu ? '<a class="btn" data-nav href="/practice/volt/jab">Practice with Volt</a>' : `<a class="btn" data-nav href="${this.fightUrl(r)}" data-act="retry">${two ? 'Reload' : 'Try again'}</a>`) + '<a class="btn second" data-nav href="/">Home</a>'
    $('[data-act=retry]', b)?.addEventListener('click', x => { x.preventDefault(); x.stopPropagation(); if (e.reload || two) return location.reload() /* a module that did not arrive is only asked for again by a new page */; b.hidden = true; this.start(this.r) }); this.lights(true); this.word(''); $('[data-nav]', b).focus({ focusVisible: false })
  }
  // leaving: the picture goes; the engine itself stays only while the player is still around the fights
  stop(keep) { this.host.track?.pause(true); this.run++; this.live = false; this.r = null; this.victory = null; this.release(); this.net = null; this.quiet = false; this.set(''); this.sound.stop(); this.bus('leave', {}); delete document.body.dataset.phase; const v = $('#view'); if (v) v.hidden = true; if (!keep) { this.host.release(); this.sound.release() } this.lights(true) }
  pause(v) { if (this.net) { if (v && !this.quiet) this.release(); this.quiet = !!v; return } if (!v) { this.unplayed = false; const a = $('[data-act=resume] b'); if (a) { a.textContent = 'Resume'; $('[data-act=again]').hidden = false } } if (!this.live || this.g[2]) return void (this.paused = !!v); super.pause(v); this.bus('pause', { on: v }) }
  frameNow() { this.host.size() }

  /* input: base class; the engine keeps the last tap until its next tick */
  key(e, r) { if (bitOf(e.code)) this.dev = 'keys'; if (this.phase === 'ko') { if (!e.repeat) this.hurry(); e.preventDefault(); return true } if (this.phase !== 'fight') return false; return super.key(e, r) }
  pad(k) { if (k) this.dev = 'pad'; if (this.phase === 'ko') { if (k & ~this.padKeys) this.hurry(); this.padKeys = k; return } super.pad(k) }
  skip() { if (this.net) return; if (this.phase === 'fight' && this.delay > 51) { this.host.E.resume(this.g, 51, 0); this.delay = 51 } }

  /* one engine tick, called by the engine */
  tick(k) {
    const g = this.g, p = this.p, before = [p[0][3], p[1][3]], steps = this.steps, on = steps.on; 
    if (this.net) { if (!Online.tick(this, k)) return false } else this.foe.step(k)
    this.age++; this.prev = this.now; guard(() => this.sound.tick(g)); this.now = [this.snap(0), this.snap(1)]; guard(() => this.cue()); guard(() => this.sign())
    this.reach.tick(this); if (this.prefs.hints) { steps.tick(this, k, !!this.foe.tell || !!this.told && this.told !== 'style'); if (steps.on !== on && /coil|ready/.test(steps.on)) $('#say').textContent = steps.spoken(this) }
    for (const n of [0, 1]) { this.best[1 - n] = Math.max(this.best[1 - n], p[n][9]) /* the robot that is hit counts */; if (p[n][3] < before[n]) this.lossHold[n] = 12; else if (this.lossHold[n]) this.lossHold[n]--; else this.loss[n] = Math.max(p[n][3], this.loss[n] - 1.6); if (this.callT[n] > 0 && !--this.callT[n]) $('.note.' + 'ab'[n])?.classList.remove('on') }
    if (g[2] && this.phase === 'fight') { this.bus('over', { won: g[2] === 3 ? 'draw' : g[2] === 1 ? 'you' : 'them', how: g[0] ? 'ko' : 'time' }); this.set('ko'); this.since = 0; this.told = ''; this.hide() }
  }
  // what the engine reports: calls on the strip, and names for sound and voice
  heard(n, d) {
    if (n === 'event') { const [type, side, act, x, y, strength, feedback, part] = d, name = EVENTS[type], combo = Math.max(this.p[0][9], this.p[1][9]); this.bus(name, { source: 'fight', side, act, x, y, strength, feedback, part: PART[part], combo })
      if (name === 'partLost' && part !== 2) this.call(1 - side, PARTS[part]); else if (name === 'hit' || name === 'blocked' || name === 'clash') { const t = feedback === 1 && this.p[side][4] === 16 ? 'Turned aside' /* Ronin, sword half drawn */ : FEEDBACK[feedback] || (name === 'blocked' ? '' : act === 9 ? 'Knocked down' : act === 7 ? 'Throw' : combo > 1 ? combo + ' hits' : ''); if (t) this.call(feedback === 1 ? side : 1 - side, t) } }
    else if (n === 'life') { this.bus('life', d); dispatchEvent(new CustomEvent('kb-life', { detail: d })) }
    else if (n === 'lost') { const e = $('.busy'); if (e) e.hidden = false; if (d !== 'tier') this.bus('deviceLost', {}) }
    else if (n === 'back') { const e = $('.busy'); if (e) e.hidden = true; if (!this.r) return; const E = this.host.E; this.still = null; E.resume(this.g, d[0], d[1]); E.m._kb_frame(this.ms); $('#view').hidden = false; this.bus('deviceBack', {}) }
    else if (n === 'failed') { if (this.r) { this.live = false; if (this.net && this.phase !== 'end') return Online.failed(this); if (this.phase === 'end') this.go('/', true); else this.halt(d) } }
    else if (n === 'gpuError') (window.kbErrors ??= []).push(d)
  }
  call(side, text) { if ($('.note.a')) super.call(side, text) }
  // subtitles for what the robot gives away: as long as the tell lasts, and long enough to be read
  cue() {
    const t = this.foe.tell, e = $('.tell'); if (t && t.name !== this.told) { const x = TELLS[t.name]; this.told = t.name; this.bus('tell', { robot: x.robot, name: t.name, ticks: t.of, after: !!x.after, hear: x.hear }); if (e && this.prefs.hints) { e.hidden = false; e.className = 'tell' + (x.after ? ' open' : ''); $('b', e).textContent = cap(x.see); $('span', e).textContent = ANSWERS[t.name]; $('#say').textContent = x.see + '. ' + ANSWERS[t.name] } }
    if (!e || !this.told) return; if (t) { this.tellFor = 45; $('i', e).style.transform = `scaleX(${t.left / t.of})` } else { $('i', e).style.transform = 'scaleX(0)'; if (this.tellFor-- <= 0) this.hide(); else if (this.tellFor < 43) this.told = '-' } // the same tell again starts a new subtitle
  }
  // the signs of his signature: the same line, only when nothing else is being told
  sign() { const n = this.signs, e = $('.tell'), up = n.ready(this); if (up) $('#say').textContent = up; const s = n.tick(this, !!this.told || !!this.foe.tell || !this.prefs.hints || this.steps.live); if (!s || !e) return; this.told = 'sign'; this.tellFor = 70; e.hidden = false; e.className = 'tell sign'; $('b', e).textContent = cap(s.see); $('span', e).textContent = s.answer; $('i', e).style.transform = 'scaleX(0)'; $('#say').textContent = s.see + '. ' + s.answer }
  hide() { this.told = ''; const e = $('.tell'); if (e) e.hidden = true }
  // the second step of the own signature, wide (signs.js, Steps). The words change only when the state does, so nothing flickers
  second() { const e = $('.step'); if (!e) return; const h = this.prefs.hints && this.phase === 'fight' ? this.steps.line(this) : ''; if (h && e.dataset.h !== h) $('.in', e).innerHTML = e.dataset.h = h; if (e.hidden === !!h) e.hidden = !h; e.classList.toggle('live', this.steps.live); $('i', e).style.transform = `scaleX(${this.steps.bar})` }
  style() { const e = $('.tell'); if (!e || !this.prefs.hints) return; e.hidden = false; e.className = 'tell style'; $('b', e).textContent = this.r.p2.name; $('span', e).textContent = STYLES[this.r.p2.id]; this.told = 'style' }

  /* one picture */
  frame(dt) { guard(() => this.picture(dt)); const [w, h] = this.size(); guard(() => this.sound.frame(dt, w / h, !!(!this.net && (this.paused || this.frozen || this.held) || this.net?.held || this.host.state === 'loading'), this.live && this.host.E)) } // the sound has its turn even if the picture failed
  picture(dt) {
    const h = this.host, E = h.E; if (this.phase === 'card') return this.count(); if (!this.live || !E?.m || E.dead || h.state !== 'ready') return
    const still = !this.net && (this.paused || this.frozen || this.held), music = this.host.track;
    if (music) { music.level(this.prefs.muted ? 0 : .35 * (this.prefs.master / VOLUMES.master * this.prefs.music / VOLUMES.music) ** 2); if (music.paused !== !!still) music.pause(!!still); if (this.g[2]) music.call('ko'); else if (this.g[0] && this.g[0] <= 600) music.call('last'); E.m._kb_show(...music.tick(dt)) }
    if (still !== this.still) { this.still = still; E.m._kb_pause(still ? 1 : 0) }
    this.touch = this.glass.read(); E.m._kb_input(this.keys | this.touch | this.padKeys, this.tap); if (this.net) Online.time(this, dt); else this.ms += dt * 1000; this.tap = 0; E.m._kb_frame(this.ms); const was = this.delay; this.delay = E.m._kb_clock(0)
    if (this.delay > 60 && !this.told) this.style(); if (this.delay <= 14 && this.told === 'style') this.hide()
    this.hud(); this.lettering(was); if (this.phase === 'ko' && !still) this.close(dt)
  }
  stats() { if (!this.showStats) return; const e = this.box ??= document.body.appendChild(Object.assign(document.createElement('pre'), { id: 'stats' })), i = this.host.E.info(), t = this.times ??= []; t.push(performance.now()); while (t[0] < t.at(-1) - 1000) t.shift(); e.textContent = `${t.length - 1} pictures/s   ${i.width}x${i.height}   scale ${i.scale}   gpu span ${i.gpuSpanMs.toFixed(1)} ms   cpu ${i.cpuMs} ms   tier ${i.tier}` }
  hud() { super.hud(); this.second(); show(this, this.r, $('.bug')); this.stats(); $('.bug')?.classList.toggle('done', this.phase === 'ko' && this.p[0][5] > 40) }
  lettering(was) {
    const g = this.g, d = this.delay, since = this.p[0][5], t = g[2] ? (since >= 7 && since < 44 ? g[0] ? 'K.O.' : 'TIME' : '') : /* the blow first, then the word */ d > 14 && d <= 51 ? 'READY' : d <= 14 && d > -16 && this.phase === 'fight' ? 'FIGHT' : ''; if (t && t !== this.shownWord) this.bus('word', { text: t }); this.word(t)
  }
  word(t) { const e = $('.word'); if (!e || t === this.shownWord && e.dataset.t === t) return; this.shownWord = e.dataset.t = t; if (t) { const w = this.g[2]; e.innerHTML = `<b>${t}</b><b>${t}</b>`; e.className = 'word ' + (t === 'READY' || t === 'TIME' || w === 3 ? 'plain' : w === 1 ? 'one' : w === 2 ? 'two' : 'both'); void e.offsetWidth } e.classList.toggle('on', !!t) }
  // The winner performs first, undisturbed. Then the result, or earlier with any key.
  close(dt) {
    this.since += dt; const v = this.victory; if (v) v.t += dt; const over = this.host.E.m._kb_clock(1)
    if (v ? v.t > (this.wish ? .9 : v.seconds + .3) : over && this.since > (this.g[2] === 3 ? 2 : 7)) this.finish()
  }
  hurry() { if (this.victory) this.wish = true } // a key too early is kept, not lost; blows hammered before the move do not count
  finish() { if (this.done) return; this.done = true; this.sound.calm(); const g = this.g; this.set('end'); this.word(''); this.go(this.resultUrl(this.r, g[2] === 3 ? 'draw' : g[2], Math.ceil(g[0] / 60), this.facts(g[2] - 1)), true) }
  // what the result says about the winner: health in percent, longest combo, parts he knocked off
  facts(w) { return this.p[w] ? { hp: Math.max(1, Math.round(shown(this.p[w][3]) / 1.5)), combo: this.best[w], off: this.lost()[1 - w].length } : {} }
}
