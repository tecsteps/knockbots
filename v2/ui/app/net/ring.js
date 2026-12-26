// What a fight does differently online (ring/fight.js asks here): the keys go to the server, its frames move the fight, and the clock of the picture follows the net.
const $ = (s, r = document) => r.querySelector(s)
export const QUIET = { tell: null, mood: 'calm', fidget: 0, step() {} } // a person sits there: no mind that announces its moves
const FREE = .97 // how far the picture may run on after the last frame
export const Online = {
  o: null, // the connection (net/client.js), set by main.js
  ask: (r, f) => `<section class="pause" hidden aria-label="Leave the fight" role="dialog"><h2>Leave?</h2><p class="rule stakes">${r.net.public ? `The fight goes on. If you leave, ${r.level.name} wins and your rating falls.` : `The fight goes on. If you leave, ${r.level.name} wins.`}</p><nav><a class="cell" data-nav data-act="resume" href="${f.fightUrl(r)}"><b>Keep fighting</b></a><a class="cell" data-nav data-quit href="/online"><b>Leave the fight</b></a></nav></section>`,
  // everything is on the graphics card
  loaded(f) { const n = f.net; f.set('card'); if (!n.loaded) this.o.ready(n); this.wait(f) },
  wait(f) { const e = $('.card [role=status]'); if (e && f.net?.loaded && f.phase === 'card') { e.textContent = f.net.away ? `${f.r.level.name} is coming back` : `${f.r.level.name} is still loading`; $('.card .bar i').style.transform = 'scaleX(1)' } },
  begin(f) { const n = f.net, E = f.host.E; f.side = 0; f.marked = 150; f.acc = 0; f.shift = 0; if (n.resumed || n.tick) E.resume(f.g, -30, 0); f.ptr = null },
  // one tick of the engine; own: the keys that are down
  tick(f, own) {
    const n = f.net, m = f.host.E.m; if (!n.step(own)) { f.acc = .1; f.plan = null; return false } /* the engine was a hair ahead of the sum below: they agree again */ n.view(f.g); const on = n.predict(); f.guessed = on
    if (on) { if (f.ptrOf !== f.host.E) { f.ptr = m._malloc(n.ahead.byteLength); f.ptrOf = f.host.E } m.HEAPF32.set(n.ahead, f.ptr >> 2); m._kb_predict(f.ptr) } else m._kb_predict(0); return true
  },
  // the time of the picture: never past the last frame of the server, a little faster while frames pile up. The same sum as in App::frame (engine/src/app/app.cpp)
  time(f, dt) {
    const n = f.net, d = f.delay; if (!f.quiet) n.input(f.keys | f.touch | f.padKeys | f.tap); else n.input(0)
    if (n.result && !n.g[2] && !n.frames.length && performance.now() - (n.late ??= performance.now()) > 1500) return this.o.changed('late', n) // the server has a result and this page has none: the server is right
    if (n.ready > 45 && n.ready < 1e9) return this.jump(f)
    if (f.plan && d <= 0 && f.age !== f.plan.age) f.acc = f.plan.acc; f.plan = null // the engine was busy and has left out that time
    let ms = Math.min(100, dt * 1000 * (d <= 1 ? n.rate : 1)); const may = Math.max(0, d - 1) + n.ready + FREE - f.acc; const full = ms; ms = Math.min(ms, Math.max(0, may / .03)); if (d <= 0) { n.stats.stood = (n.stats.stood || 0) + full - ms; if (full - ms > 4) n.room = Math.min(90, n.room + (full - ms) / 2); f.plan = { age: f.age + Math.floor(f.acc + ms * .03), acc: f.acc } } f.acc += ms * .03; f.acc -= Math.floor(f.acc); f.ms += ms; this.word(f); this.mark(f)
  },
  // "You" over the own robot: at the start, after the two have changed places, and all the time when both have chosen the same one
  mark(f) {
    if (!$('.bug')) return; let e = $('.mine'); if (!e) e = $('.bug').insertAdjacentElement('afterend', Object.assign(document.createElement('div'), { className: 'mine', textContent: 'You' })); const [a, b] = f.p, side = Math.sign(a[0] - b[0]) || 1
    if (side !== f.side) { f.side = side; f.marked = Math.max(f.marked, 45) } if (f.marked > 0) f.marked -= f.net.g[0] < 5400 || f.delay < 60 ? 1 : 0; const on = f.phase === 'fight' && f.delay < 100 && (f.marked > 0 || a[11] === b[11]); e.classList.toggle('on', on); if (!on) return
    const { eye, target, fovy } = f.host.E.audio().camera, d = target.map((x, i) => x - eye[i]), l = Math.hypot(...d), n = d.map(x => x / l), h = Math.hypot(n[0], n[2]), r = [-n[2] / h, 0, n[0] / h], u = [r[1] * n[2] - r[2] * n[1], r[2] * n[0] - r[0] * n[2], r[0] * n[1] - r[1] * n[0]], v = [a[0] - eye[0], a[1] + 2.12 - eye[1], -eye[2]], dot = (x, y) => x[0] * y[0] + x[1] * y[1] + x[2] * y[2], z = dot(v, n) * Math.tan(fovy / 2), [w, H] = f.size()
    e.style.transform = `translate(${(w / 2 + dot(v, r) / z * H / 2).toFixed(1)}px,${Math.max(H < 480 ? 80 : 140, H / 2 - dot(v, u) / z * H / 2).toFixed(1)}px)`
  },
  // the tab was in the background: everything that has happened since at once, without its picture
  jump(f) { const n = f.net; n.stats.jumps++; while (n.ready > 2 && n.ready < 1e9 && n.step(0)); n.view(f.g); f.now = f.prev = [f.snap(0), f.snap(1)]; f.loss = [f.p[0][3], f.p[1][3]]; f.event = f.g[3]; f.host.E.m._kb_predict(0); f.host.E.resume(f.g, -30, 0); f.acc = 0; f.delay = -30; if (f.g[2]) { f.set('ko'); f.since = 0; f.told = '' } },
  // what is wrong right now, over the picture
  word(f) { const e = $('.busy'), n = f.net; if (!e) return; const t = n.g[2] || n.result ? '' : n.gone ? 'Your connection was lost. Coming back' : n.away ? `${f.r.level.name} has lost the connection` : n.held ? 'Going on in a moment' : ''; if (e.dataset.t !== t) { e.dataset.t = t; e.textContent = t || 'Restoring the picture'; e.hidden = !t } },
  back(f) { f.now = f.prev = null; f.net.view(f.g); f.now = f.prev = [f.snap(0), f.snap(1)]; f.loss = [f.p[0][3], f.p[1][3]]; f.host.E?.m && (f.host.E.m._kb_predict(0), f.host.E.resume(f.g, -30, 0)); f.acc = 0; f.delay = -30 }, // the state of the server after a lost connection
  failed(f) { this.o.send({ type: 'leave' }); this.o.match = null; this.o.notice = 'The graphics card stopped, so the fight ended.'; f.go('/online', true) },
}
