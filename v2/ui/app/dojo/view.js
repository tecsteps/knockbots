// The Moves page as a playable training room: the list on the left answers to what the fighter does, the pressed keys show live, the move's name is the giant type.
import { band } from './band.js'
import { Room } from './room.js'
import { listFor, GROUPS, move } from './list.js'
import { FIGHTERS } from '../data.js'
import { FWD, BWD } from './master.js'
import { ID as COILED, COIL } from './course.js'
import { fit, stack } from '../type.js'
import { glass, Touch } from '../ring/touch.js'
import { ACTIONS, BIT, bitOf as bitOfKey, nameOf, text } from '../keymap.js'
const page = document.getElementById('ui'), $ = (s, r = page) => r.querySelector(s), $$ = (s, r = page) => [...r.querySelectorAll(s)] // only in the page itself: while the colours change, a copy of the old one lies over it (sweep.js)
const ORDER = [128, 4, 8, 1, 2, 16, 32, 64, 256]
const NAME = { pad: { 1: '←', 2: '→', 4: '↑', 8: '↓', 16: 'X', 32: 'A', 64: 'B', 128: 'RB', 256: 'Y' }, touch: { 1: 'Left', 2: 'Right', 4: 'Jump', 8: 'Down', 16: 'Jab', 32: 'Kick', 64: 'Throw', 128: 'Guard', 256: 'Special' } }
const link = document.createElement('link'); link.rel = 'stylesheet'; link.href = '/dojo/dojo.css'; document.head.append(link)

export function training(app) { // app: what the page lends us, see main.js. who: whose list is shown. want: who was chosen last; list, letters and colour follow when he comes in
  let who = 'volt', want = 'volt', aim = '', LIST = listFor(who), waits = '', cueWas = '', sel = LIST.find(m => m.id === 'jab'), face = 1, dev = 'keys', chord = [], held = 0, shoutT = 0, sayT = 0, urlT = 0, urlWant = null, lay = null, rows = {}, glow = [], onText = '', seenAt = 0, this_all = false, before = '', rushing = false, missed = false
  const key = b => dev === 'keys' ? nameOf(b) : NAME[dev][b]
  const touchy = () => matchMedia('(pointer: coarse)').matches
  const room = new Room({ get stage() { return app.stage() }, get fight() { return app.fight() }, get type() { return app.type() }, calm: app.calm, T: app.T, size: app.size, bus: app.bus, layout: () => lay, touchy,
    onMove(id, o = {}) { if (o.soft) return light(id, true); pick(id, o) }, onKeys, onDefend, onStep, onCourse, onMaster, onWho, onWait, load: app.load, body: app.body, onLand, onMiss, onCount(n) { const e = rows[sel.id], c = e && $('em', e); if (!c) return; c.textContent = '×' + n; e.classList.remove('hit'); void e.offsetWidth; e.classList.add('hit') }, onDemo(id) { $('.room')?.classList.toggle('demo', !!id); held = 0; if (id) { sayT = 0; wipe(); pick(id, { quick: false, demo: true }) } } })
  const keycaps = m => m.show ? m.show.map(([k, n]) => `<kbd data-b="${BIT[k]}"></kbd>${n ? `<s>${+n ? '×' + n : n}</s>` : ''}`).join('<i>then</i>') : m.keys.split(/([+,])/).map(k => k === '+' ? '<u>+</u>' : k === ',' ? '<i>then</i>' : `<kbd data-b="${BIT[k]}"></kbd>`).join('')
  const word_ = b => dev === 'keys' ? nameOf(b) : NAME[dev][b], label = b => word_(bitOf(b))
  const caps = () => { for (const k of $$('.mv kbd, .steps kbd')) k.textContent = label(+k.dataset.b) } // forward and back trade places with the side he stands on
  const bitOf = b => face < 0 && b < 3 ? 3 - b : b
  addEventListener('kb-keys', () => { if (room.live) caps() })
  const change = id => { flush(); app.go(`/settings/controls${id ? '/' + id : ''}?from=${location.pathname}`) }

  const rowsOf = id => GROUPS.map(g => `<h2>${g}</h2><ul>${listFor(id).filter(m => m.group === g).map(m => `<li><a class="mv" data-move="${m.id}" href="/practice/${id}/${m.id}"><svg class="ok" viewBox="0 0 20 20" aria-hidden="true"><path d="m3 11 5 5L17 5"/></svg><b>${m.name}</b><em></em>${m.lesson ? '<i class="les">Lesson</i>' : `<span class="k">${keycaps(m)}</span><span class="tch">${m.touch === m.name ? '' : m.touch}</span>`}<span class="sr dn"></span></a></li>`).join('')}</ul>`).join('')
  // the ten, in a row: a click, a finger, a digit, the triggers of a gamepad
  const open = () => new URLSearchParams(location.search).get('robots') === 'open', fold = o => { const q = new URLSearchParams(location.search); q.delete('moves'); o ? q.set('robots', 'open') : q.delete('robots'); return `${location.pathname}${q.size ? '?' + q : ''}` } // the row is folded away: this page is for training. Open has an address of its own
  // under two thumbs the strikes are folded away as well: the picture belongs to the two robots, and the buttons to the fight
  const listing = () => touchy() && new URLSearchParams(location.search).get('moves') === 'open', unlist = o => { const q = new URLSearchParams(location.search); q.delete('robots'); o ? q.set('moves', 'open') : q.delete('moves'); return `${location.pathname}${q.size ? '?' + q : ''}` }
  const crew = id => `<nav class="crew" id="crew" aria-label="Robots">${FIGHTERS.map((f, i) => `<a data-who="${f.id}" href="/practice/${f.id}/${id}" aria-label="${f.name}" title="${f.name}" style="--c:${f.alt?.paint === f.paint ? f.paint : f.ground || f.paint};--k:${f.ink}"><img alt="" src="/assets/faces/${f.id}.webp"><b>${f.name}</b></a>`).join('')}</nav>`
  function html(r) { who = want = r.p1.id; aim = ''; LIST = listFor(who); return `<h1 class="sr">Practice with ${r.p1.name}</h1><a class="back" href="/" data-nav><svg viewBox="0 0 20 20" aria-hidden="true"><path d="M12 3 5 10l7 7"/></svg>Home</a><a class="back whos" href="?robots=open" data-nav aria-controls="crew"><b></b><svg viewBox="0 0 20 20" aria-hidden="true"><path d="m4 7 6 6 6-6"/></svg></a><a class="back mvb" href="?moves=open" data-nav aria-controls="mvs"><b></b><svg viewBox="0 0 20 20" aria-hidden="true"><path d="m4 7 6 6 6-6"/></svg></a><a class="back chg" href="/settings/controls" data-nav>Change keys</a>
    <div class="room"><nav class="mvs" id="mvs" aria-label="Strikes and defence">${rowsOf(who)}</nav>${crew('jab')}<div class="cue" aria-hidden="true" hidden></div>
    <section class="say"><p></p><small></small></section><div class="chord" aria-hidden="true"></div><div class="steps" aria-hidden="true">${[...Array(COIL).fill(16), 256, 256].map((b, i) => `${i === COIL || i === COIL + 1 ? '<i></i>' : ''}<kbd data-b="${b}"></kbd>`).join('')}</div><p class="sr" aria-live="polite" id="said"></p></div>
    ${glass}` }

  const stacked = () => { const [W, H] = app.size(); return H >= 480 && (W < H * .8 || W < 700) } // list under the picture; dojo.css follows this through the class
  // ---------- picture layout: numbers for the camera and the type
  function measure() {
    const [W, H] = app.size(), m = app.M(), list = $('.mvs'), say = $('.say'), tall = stacked(), short = !tall && app.short(), touch = touchy(); document.body.classList.toggle('stack', tall); if (tall) { const top = list.getBoundingClientRect().top; for (const e of [say, $('.chord')]) e.style.bottom = H - top + (W < 400 ? 4 : 10) + 'px' } else say.style.bottom = $('.chord').style.bottom = ''
    if (touch) return glassy(W, H, m, tall)
    const L = list.getBoundingClientRect(), st = $('.steps'), above = st.offsetWidth && (tall || touch); let S = say.getBoundingClientRect(); st.style.bottom = above ? H - S.top + 6 + 'px' : ''; st.style.left = above ? S.left + 'px' : ''; if (above) S = st.getBoundingClientRect() // the steps of the full coil: at the place of the keys, or in a line of their own above the text
    const x = tall ? m : Math.round(L.right) + m, w = W - m - x, top = tall ? Math.round($('.back').getBoundingClientRect().bottom) + 4 : short ? 12 : 26, bottom = Math.round(tall ? S.top - (W > 600 ? 26 : W < 400 ? 10 : 18) : S.top - (short ? 14 : 40)), acts = touch && short ? $('.acts').getBoundingClientRect() : null
    const h = bottom - top; lay = { x, w: acts ? Math.min(w, acts.left - x - 4) : w, tw: w, top, bottom, h, gap: tall || short ? 8 : 20, ppm: (h + (tall ? 0 : short ? 6 : 10)) / (tall ? 2.1 : 2.72), wall: h * (tall ? .52 : .64) }
    if (tall) { const e = Math.min(lay.ppm, W / 2.75); Object.assign(lay, { x: 0, w: W, tx: m, slim: W < 600, wall: h - e * 1.22, low: true }) } // upright: the figures use the whole width, the word stands right behind their shoulders
  }
  // under two thumbs: one line of buttons on top, the glass of the fight below, and between the two hands the robots as tall as the window lets them be
  function glassy(W, H, m, tall) {
    const box = e => $(e).getBoundingClientRect(), say = $('.say'), st = $('.steps'), mvb = $('.mvb'), head = Math.round(box('.back').bottom); page.style.setProperty('--head', head + 'px'); { const w = $('.whos'); w.style.right = 'auto'; w.style.left = Math.round(box('.back').right) + 8 + 'px'; const x = Math.round(box('.whos').right) + 8; mvb.style.left = x + 'px'; mvb.style.maxWidth = W - m - x + 'px' } const right = Math.round(box('.mvb').right), P = box('.touch .pad'), A = box('.acts'), hands = P.width ? Math.min(P.top, A.top) : H - 200
    if (tall) { say.style.left = m + 'px'; say.style.top = 'auto'; say.style.bottom = H - hands + 10 + 'px' } else { say.style.left = Math.min(right + 16, W - 230) + 'px'; say.style.top = '6px'; say.style.bottom = 'auto' }
    const S = say.getBoundingClientRect(); st.style.left = tall ? m + 'px' : S.left + 'px'; st.style.top = tall ? 'auto' : Math.max(head, Math.round(S.bottom)) + 4 + 'px'; st.style.bottom = tall ? H - S.top + 6 + 'px' : 'auto'; const over = st.offsetWidth && tall ? st.getBoundingClientRect().top : S.top
    const top = head + (tall ? 8 : 4), bottom = Math.round(tall ? over - 16 : H - Math.max(12, H * .045)), h = bottom - top, mid = tall || !P.width ? W / 2 : (P.right + A.left) / 2, half = Math.min(mid, W - mid), ppm = h / 2.06
    lay = { x: mid - half, w: 2 * half, tx: m, tw: W - 2 * m, top, bottom, h, gap: 8, ppm, wall: h * (tall ? .40 : .62), slim: tall && W < 600, low: true }; if (tall) lay.wall = Math.max(h * .30, h - Math.min(ppm, W / 2.3) * 1.30) }
  // short words run out of width: give them more of the wall instead of wide gaps between the letters
  const short3 = (w, l) => { let h = l.wall; while (h < (l.low ? l.wall : l.h * .84) && stack(w, l.tw, h, l.gap).some((c, i) => fit(w[i], l.tw, c).ls > c * .02)) h += 12; return h }
  // upright and low: two storeys would need gaps as wide as the letters, so the name takes one line there
  const inOne = l => l.low && sel.words.length > 1 && stack(sel.words, l.tw, l.wall, l.gap).some((c, i) => fit(sel.words[i], l.tw, c).ls > c * .05)
  function word(time, shout) { // one line as tall as the wall, or two storeys
    const l = lay, w = shout ? [shout.toUpperCase()] : inOne(l) ? [/ |-/.test(sel.name) ? sel.words.join('\u00a0') : sel.words.join('')] : sel.words, full = w.length > 1 ? short3(w, l) : 0, caps_ = w.length > 1 ? stack(w, l.tw, full, l.gap) : [fit(w[0], l.tw, l.wall).cap]; let y = l.top; const all = caps_.reduce((a, b) => a + b, 0) + (w.length - 1) * l.gap; y += Math.max(0, (l.wall - all) * (l.low ? .8 : .35))
    app.type().set(w.map((text, i) => { const o = { id: 'move', text, x: l.tx ?? l.x, y, w: l.tw, cap: caps_[i], ink: app.ink() }; y += caps_[i] + l.gap; return o }), time); room.word = shout ? '' : sel.id }

  // ---------- the list
  function light(id, soft) { // the row answers in the same frame
    for (const k in rows) { const on = k === id; rows[k].classList.toggle('on', on && !soft); rows[k].classList.toggle('soft', on && !!soft); if (on && !soft) rows[k].setAttribute('aria-current', 'true'); else if (!soft) rows[k].removeAttribute('aria-current'); if (!on && k !== sel.id && k !== before) rows[k].classList.remove('hit') }
    before = sel.id; if (soft) rows[sel.id]?.classList.add('on'); const e = rows[id], box = $('.mvs'); if (!e || box.scrollHeight <= box.clientHeight + 2) return; const y = e.offsetTop - box.offsetTop * (e.offsetParent === box ? 0 : 1), a = y - (box.clientHeight - e.offsetHeight) / 2; if (Math.abs(a - box.scrollTop) > 4) box.scrollTo({ top: a, behavior: app.calm() || performance.now() - seenAt < 400 ? 'auto' : 'smooth' }); seenAt = performance.now() }
  function pick(id, o = {}) {
    const m = move(id, who), same = m === sel && (room.word === m.id || shoutT > 0); if (m !== sel) { shoutT = sayT = 0; missed = false } sel = m; if (!room.swap) room.lesson?.choose(m.id); lessonOn(m.id === COILED); if (!room.swap) room.master?.choose(m.id); crewTo(m.id); light(m.id); const e = rows[m.id]
    if (!o.quiet) { e.classList.remove('hit'); void e.offsetWidth; e.classList.add('hit'); if (o.demo && !e.classList.contains('done')) { e.classList.add('shown'); $('.dn', e).textContent = ', shown' } { const n = Math.max((o.chain || 0) + 1, o.demo ? 0 : room.toy?.combo || 0); $('em', e).textContent = n > 1 ? '×' + n : '' } $('#said').textContent = m.name }
    if (!same) word(o.quick ? app.T(.17) : app.T(.32)); else if (!o.quiet) { room.letters?.bind(); if (!app.calm()) room.letters?.stamp(.8) }
    if (sayT <= 0) tip(tipOf()); if (aim && !o.quiet) aim = m.id; urlWant = '/practice/' + want + '/' + move(aim || m.id, want).id + location.search; document.title = title() + ' | Knockbots' }
  function onLand(id) { // it has touched him: now it counts
    const e = rows[id]; if (!e) return; if (missed) { missed = false; sayT = 0; tip(tipOf()) } if (!e.classList.contains('done')) room.emit('ticked', { strength: .4 }); e.classList.add('done'); e.classList.remove('shown'); $('.dn', e).textContent = ', done'; if (!this_all && LIST.every(x => room.done.has(x.id))) { this_all = true; room.allDone() } }
  function onMiss(id, why) { if (sel.id === COILED && id === 'signature') return; /* the course has its own words for that */ missed = true; tip(why); sayT = 2; $('#said').textContent = why }
  function onDefend(id, r) { // what became of the small one's swing
    const e = rows[id]; if (!e) return; const D = key(8), G = key(128); if (r.ok && r.own) { if (!e.classList.contains('done')) room.emit('ticked', { strength: .4 }); e.classList.add('done'); e.classList.remove('shown', 'hit'); void e.offsetWidth; e.classList.add('hit'); $('.dn', e).textContent = ', done'; if (!this_all && LIST.every(x => room.done.has(x.id))) { this_all = true; room.allDone() } }
    if (r.ok && r.perfect) { if (sel.id === id) { room.word = ''; shoutT = 1; word(app.T(.17), 'Perfect') } $('#said').textContent = 'Perfect' } else if (!r.ok && !r.stopped && sel.id === id) { room.word = ''; shoutT = .75; word(app.T(.12), 'Hit') } if (!r.own) return; const wait = id === 'duck' ? 'Duck at the last moment for a perfect dodge.' : 'Guard at the last moment for a perfect one.'
    tip(r.perfect ? id === 'duck' ? 'Perfect dodge.' : 'Perfect guard.' : r.ok ? (id === 'duck' ? 'Dodged. ' : 'Blocked. ') + wait : r.stopped ? `Blocked. To duck, hold ${D} alone.` : id === 'low-block' ? r.high ? `Low hits go under a high guard. Hold ${D} and ${G}.` : `Hold ${D} and ${G} before his boot lands.` : id === 'duck' ? `Hold ${D} before his mitt gets there.` : `Hold ${G} before his mitt lands.`); if (!r.perfect) $('#said').textContent = onText; sayT = Infinity } // it stays until the next result or another move: a text that changes while he swings is read by nobody
  // ---------- the full coil (course.js): five keys, the text of each step, and AGAIN in letters as tall as the wall while the second press counts
  function lessonOn(v) { const e = $('.room'), was = e?.classList.contains('course'); room.course?.choose(v ? COILED : sel.id); if (!e || v === was) return; e.classList.toggle('course', v); caps(); steps(); measure() }
  function steps() { const c = room.course, at = c?.at, n = c?.n || 0, won = at === 'finale' || at === 'done', gone = at === 'again' || won ? COIL + (won ? 2 : 1) : c?.act === 16 && c.armed ? COIL + 1 : n; $$('.steps kbd').forEach((k, i) => { k.classList.toggle('on', i < gone); k.classList.toggle('now', i === gone); k.classList.toggle('down', !!(held & +k.dataset.b) && i === gone) }) }
  const tipOf = () => { const M = room.master; if (M?.on && M.phase !== 'done') return M.text(names()); const c = room.course, n = c?.n || 0, S = key(256); return sel.id !== COILED ? sel.tip : n >= COIL ? `Coil full. Rush him: press ${S}.` : n ? n === 1 ? 'One lamp is lit. Two more jabs.' : 'Two lamps are lit. One more jab.' : sel.tip }
  function onStep(id) { const e = rows[id]; if (!e) return; const c = rows[sel.id]; c.classList.remove('hit'); void c.offsetWidth; c.classList.add('hit') }
  function onCourse(at, r) {
    steps(); const S = key(256), e = rows[COILED]; if (at === 'done' && e) { if (r.own) { if (!e.classList.contains('done')) room.emit('ticked', { strength: .4 }); e.classList.add('done'); e.classList.remove('shown'); $('.dn', e).textContent = ', done'; if (!this_all && LIST.every(x => room.done.has(x.id))) { this_all = true; room.allDone() } } else if (!e.classList.contains('done')) { e.classList.add('shown'); $('.dn', e).textContent = ', shown' } }
    if (!r.on || sel.id !== COILED) return; const hold = (t, s) => { tip(t); sayT = s }, say = t => { $('#said').textContent = t }
    if (at === 'jab') { sayT = 0; tip(tipOf()); if (r.n) say(tipOf()) } else if (at === 'full') { sayT = 0; tip(tipOf()); say(tipOf()) }
    else if (at === 'again') { hold(`Now! Press ${S} again.`, 3); say(`Press ${S} again`); room.word = ''; shoutT = 1; word(app.T(.12), 'Again') }
    else if (at === 'finale') { hold('And up he goes.', 3); if (shoutT > 0) shoutT = .02 } else if (at === 'done') { hold(r.own ? 'Full coil. He feels very light today.' : 'Full coil. Your turn.', 4.5); say('Full coil, done') }
    else if (at === 'early') { hold(`That was a rush without the coil. First jab ${COIL - r.n === 1 ? 'once more' : COIL - r.n === 2 ? 'twice more' : 'three times'}.`, 3.5); say(onText) }
    else if (at === 'missed') { hold('Past him, and the coil is empty. Jab three times again.', 3.5); say(onText) } else if (at === 'late') { hold(`Good rush. Press ${S} again while he shakes.`, 4); say(onText) } }
  // ---------- the lessons of the nine (master.js)
  const names = () => ({ S: key(256), J: key(16), K: key(32), T: key(64), G: key(128), U: key(4), F: key(bitOf(2)), B: key(bitOf(1)) })
  function onMaster(at, r) {
    const e = rows[sel.id], hold = (t, s) => { tip(t); sayT = s }, say = t => { $('#said').textContent = t }, shout = (t, s) => { room.word = ''; shoutT = s; word(app.T(.12), t) }; if (!e) return; step_()
    if (at === 'step') { sayT = 0; tip(tipOf()); say(tipOf()) } else if (at === 'good') { hold(r.say, 3); say(r.say); shout(r.word, 1.5); e.classList.remove('hit'); void e.offsetWidth; e.classList.add('hit') }
    else if (at === 'miss') { hold(r.why, 3.2); say(r.why) } else if (at === 'show') { sayT = 0; tip(tipOf()); say('Watch') } else if (at === 'turn') { hold('Your turn. ' + tipOf(), 5); say(onText) }
    else if (at === 'done') { hold('You have got it. ' + r.say, 5); say('Lesson done'); shout('Bravo', 2); if (!e.classList.contains('done')) room.emit('ticked', { strength: .4 }); e.classList.add('done'); e.classList.remove('shown'); $('.dn', e).textContent = ', done'; room.lessonDone(); if (!this_all && LIST.every(x => room.done.has(x.id))) { this_all = true; room.allDone() } } }
  function step_() { const M = room.master, on = !!M?.on; $('.room')?.classList.toggle('lesson', on); rule() }
  function cue() { // the key of this moment, big. It is pressed in while his finger is on it
    const c = room.live && !room.swap ? room.master?.cue : null, e = $('.cue'); if (!e) return; const bits = c ? ORDER.concat(FWD, BWD).filter(b => c.k & b).map(b => b === FWD ? bitOf(2) : b === BWD ? bitOf(1) : b) : [], t = c ? `${c.word}|${bits}|${!!c.now}|${dev}|${bits.map(b => +!!(held & b))}` : ''; if (t === cueWas) return; cueWas = t; { const m = c ? bits.reduce((a, b) => a | b, 0) : 0; for (const b of $$('.touch [data-key]')) { const on = !!(m & +b.dataset.key); b.classList.toggle('want', on); b.classList.toggle('want-now', on && !!c.now) } } /* fingers: the button itself says it */ e.hidden = !c; if (!c) return
    e.classList.toggle('now', !!c.now); e.classList.toggle('waits', c.word === 'Wait'); e.innerHTML = `<b>${text(c.word)}</b>${bits.map(b => `<kbd class="${held & b ? 'on' : ''}">${text(key(b))}</kbd>`).join('')}` }
  // ---------- another robot
  // who may be next is fetched while the row is open: the two beside him, and whoever the pointer or the focus rests on. Not on phones and not with a data saver: there a finger on the face is soon enough
  let wasOpen = false, restT = 0; const thrifty = () => touchy() || navigator.connection?.saveData, soon = (id, now) => { clearTimeout(restT); if (id && room.live && id !== want && (now || !thrifty())) restT = setTimeout(() => room.ahead(id), now ? 0 : 110) }
  const near = () => { const i = FIGHTERS.findIndex(f => f.id === want); if (room.live && !thrifty()) for (const d of [1, 9]) { const id = FIGHTERS[(i + d) % 10].id; if (id !== 'volt' || app.has(id)) room.ahead(id) } }
  const foldTo = () => { const o = open(), a = $('.whos'); if (!a) return; if (o && !wasOpen) setTimeout(near, 320); wasOpen = o; $('.room').classList.toggle('picking', o); a.setAttribute('aria-expanded', o); a.href = fold(!o); const n = FIGHTERS.find(f => f.id === want).name; $('b', a).textContent = n; a.setAttribute('aria-label', `${n}. ${o ? 'Close the list of robots' : 'Change robot'}`); a.title = o ? 'Close' : 'Change robot'; a.classList.toggle('wait', !!waits)
    const l = listing(), b = $('.mvb'), was = b.getAttribute('aria-expanded') === 'true'; $('.room').classList.toggle('listing', l); $('.touch').classList.toggle('off', l || o); b.setAttribute('aria-expanded', l); b.href = unlist(!l); $('b', b).textContent = sel.name; b.setAttribute('aria-label', `${sel.name}. ${l ? 'Close the list of moves' : 'Choose a move'}`); if (l && !was) rows[sel.id]?.scrollIntoView({ block: 'center' }) }
  const crewTo = id => { foldTo(); for (const a of $$('.crew a')) { a.setAttribute('href', `/practice/${a.dataset.who}/${move(id, a.dataset.who).id}`); const on = a.dataset.who === want; a.classList.toggle('on', on); a.classList.toggle('wait', a.dataset.who === waits); if (on) { a.setAttribute('aria-current', 'true'); const n = a.parentNode; if (n.scrollWidth > n.clientWidth) n.scrollLeft = a.offsetLeft - n.clientWidth / 2 + 46 } else a.removeAttribute('aria-current') } }
  function become(id) { // list, names and links of the other one
    const f = document.activeElement, back = f?.matches?.('.mv') && f.dataset.move; who = id; LIST = listFor(id); this_all = false; const top = $('.mvs').scrollTop; $('.mvs').innerHTML = rowsOf(id); $('.mvs').scrollTop = top; $('h1').textContent = 'Practice with ' + FIGHTERS.find(x => x.id === id).name; rows = Object.fromEntries($$('.mv').map(e => [e.dataset.move, e])); before = ''; caps(); for (const x of (room.live && room.id === id ? room.done : room.ticks_?.[id]) || []) if (rows[x]) { rows[x].classList.add('done'); $('.dn', rows[x]).textContent = ', done' } if (back) rows[move(back, id).id]?.focus({ preventScroll: true }) }
  function onWait(id, failed) { waits = id || ''; if (failed) { want = who; aim = ''; urlWant = `/practice/${who}/${sel.id}${location.search}`; tip('This robot did not arrive. Check your connection and choose another one.'); sayT = 5 } crewTo(sel.id) }
  function onWho(id, leaves) { // he comes in: from this picture on the page is his, behind the edge of the colour (sweep.js). Then, on his place, his lesson begins
    if (leaves) { waits = ''; app.dress(id, true); const m = move(aim || sel.id, id); aim = ''; become(id); shoutT = sayT = 0; pick(m.id, { quiet: true }); measure(); room.word = ''; word(0); room.letters.bind(); tip(sel.tip) }
    else { const m = sel; for (const x of room.done) rows[x]?.classList.add('done'); room.lesson.choose(m.id); room.course.choose(m.id); room.master.choose(m.id); lessonOn(m.id === COILED); step_(); tip(tipOf()) } }
  async function begin(r, m) { // the room opens with whoever is in the address. Not there yet: page and name stand, he comes as soon as he is loaded
    const id = who; if (!app.has(id)) { onWait(id); try { await room.prepare(id) } catch (e) { console.error(e); waits = ''; return tip('This robot did not arrive. Check your connection and choose another one.') } if (who !== id || !$('.mvs') || room.live) return; waits = '' }
    else if (id !== 'volt') { await room.prepare(id); if (who !== id || !$('.mvs') || room.live) return }
    room.start(r.q, id); wasOpen = false; foldTo(); pick(sel.id, { quiet: true }); room.fresh = true; for (const x of room.done) rows[x]?.classList.add('done'); caps(); rule(); measure() }
  const title = () => `Practice with ${FIGHTERS.find(f => f.id === want).name}: ${want === who ? sel.name : move(aim || sel.id, want).name}`
  const tip = t => { if (t !== onText) { onText = t; $('.say p').textContent = t } }
  function rule() { const e = document.activeElement, inList = e?.classList.contains('mv') && e.matches(':focus-visible'), t = inList ? 'Enter shows this move. The fight keys stay with your fighter.' : room.master?.on && room.master.phase !== 'done' ? room.master.phase === 'solo' || room.master.solo ? 'Last step' : `Step ${room.master.i + 1} of ${room.master.all + 1}${room.demo ? '. Watch' : ''}` : dev === 'pad' ? 'LB and LT show a move, RT brings another robot' : '', s = $('.say small'); if (s && s.textContent !== t) s.textContent = t }

  // ---------- pressed keys, live. The last chord stays until a new one starts
  function onKeys(mask, fresh) {
    const rel = b => bitOf(b); if (fresh) { if (!held) chord = []; if (fresh >= 16 && fresh !== 128) chord = ORDER.filter(b => mask & b && (b < 16 || b === 128 || b === fresh)); for (const b of ORDER) if (fresh & b && !chord.includes(b)) chord.push(b); chord = chord.filter(b => mask & b || fresh & b) } held = mask
    const box = $('.chord'); if (!box) return; const h = chord.map(b => `<kbd class="${mask & b ? 'on' : ''}">${text(word_(b))}</kbd>`).join(''); if (box.innerHTML !== h) box.innerHTML = h
    for (const k of $$('.mv kbd')) k.classList.toggle('down', !!(mask & rel(+k.dataset.b))); if (sel.id === COILED) steps() }
  const wipe = () => { chord = []; onKeys(0, 0) } // another move was chosen: the keys of the last one say nothing about it
  const setDev = d => { if (d !== dev) { dev = d; caps(); chord = []; rule() } }

  // ---------- touch
  let here = false; const hands = new Touch({ prefs: app.prefs, on: () => here && room.live && !open() && !listing(), first: () => setDev('touch'), change: k => room.touches(k) }) // the very glass of the fight (ring/touch.js)

  return {
    title, html, get who() { return FIGHTERS.find(f => f.id === (room.live ? room.id : who)) }, room, band,
    enter() {
      rows = Object.fromEntries($$('.mv').map(e => [e.dataset.move, e])); for (const id of room.done) rows[id]?.classList.add('done'); chord = []; held = 0; onText = ''; shoutT = sayT = 0; room.word = ''; face = 1; if (dev === 'keys' && touchy()) dev = 'touch' // the words of the buttons from the start
      const box = $('.mvs'); box.addEventListener('click', e => { const a = e.target.closest('.mv'); if (!a || e.metaKey || e.ctrlKey || e.shiftKey) return; e.preventDefault(); e.stopPropagation(); const k = dev === 'keys' && e.target.closest('kbd'); if (k) return change(ACTIONS.find(x => x.bit === bitOf(+k.dataset.b)).id); if (!room.live) return; room.show(a.dataset.move); if (listing()) { flush(); app.go(unlist(false), true) } if (!e.detail) a.focus(); else a.blur() })
      $('.crew').addEventListener('mousedown', e => e.preventDefault()); for (const [n, now] of [['pointerover', 0], ['focusin', 0], ['pointerdown', 1]]) $('.crew').addEventListener(n, e => soon(e.target.closest('a')?.dataset.who, now)); $('.crew').addEventListener('pointerleave', () => clearTimeout(restT)); $('.crew').addEventListener('click', e => { const a = e.target.closest('a'); if (!a || e.metaKey || e.ctrlKey || e.shiftKey) return; e.preventDefault(); e.stopPropagation(); call(a.dataset.who); if (e.detail) a.blur() })
      $('.chg').addEventListener('click', e => { if (e.metaKey || e.ctrlKey || e.shiftKey) return; e.preventDefault(); e.stopPropagation(); change() })
      box.addEventListener('mousedown', e => e.preventDefault()); box.addEventListener('focusin', rule); box.addEventListener('focusout', () => setTimeout(rule)); hands.release(); here = true },
    show(r, fresh) {
      const id = location.pathname.split('/')[3]; if (!fresh && r.p1.id !== want) { flush(); want = r.p1.id; if (!room.live || want === who) { aim = ''; if (want !== who) become(want) } } if (want !== who) aim = move(id, want).id; const m = move(id, who); app.dress(room.live ? room.id : who, !!room.sweep?.on); app.remember(want); foldTo(); measure()
      if (fresh) { document.activeElement?.blur?.(); sel = m; waits = ''; band.start(); pick(m.id, { quiet: true }); caps(); rule(); begin(r, m) }
      else if (want !== who) crewTo(sel.id) // the page is still the old one's; everything of the new one comes with him
      else if (m !== sel) { wipe(); pick(m.id, { quiet: true }) } else word(0)
      if (!fresh) { if (room.live) room.change(want); else if (room.wanted !== who) begin(r, m) }
      if (!fresh) room.fresh = true },
    leave() { here = false; hands.release(); flush(); document.body.classList.remove('stack'); room.stop(); band.stop(); app.type().set([], app.T(.2)) },
    tick(dt) { cue(); if (!room.live) return; hands.read(); const T = app.type(); room.tick(dt); if (T.still && this.busy) room.letters.bind(); this.busy = !T.still; if (shoutT > 0 && (shoutT -= dt) <= 0) word(app.T(.32)); if (sayT > 0 && (sayT -= dt) <= 0) { missed = false; tip(tipOf()) }; const f = room.now?.[0].face || 1; if (f !== face) { face = f; caps(); onKeys(held, 0) } { const v = room.course?.act === 16 && room.course.armed; if (v !== rushing) { rushing = v; if (sel.id === COILED) steps() } } if (urlWant && (urlT -= dt) <= 0) flush() },
    key(e) { const k = bitOfKey(e.code), n = !k && /^Digit(\d)$/.exec(e.code); if (n) { if (!e.repeat) call(FIGHTERS[(+n[1] + 9) % 10].id); return true } if (e.code === 'KeyP' && !e.repeat) { room.frozen = !room.frozen; return true } if (!k) return e.code === 'Enter' && document.activeElement === document.body; e.preventDefault(); if (e.repeat) return true; room.frozen = false; setDev('keys'); if (open() || listing()) { flush(); app.go(fold(false), true) } if (document.activeElement?.matches('.mv,.whos')) document.activeElement.blur(); room.press(k); return true },
    up(e) { const k = bitOfKey(e.code); if (k && room.live) room.release(k) }, blur() { if (room.live) { hands.release(); room.clear() } },
    pad(b, n) { // the same buttons as in a fight; the two left over walk through the list
      const k = (n.l ? 1 : 0) | (n.r ? 2 : 0) | (n.u ? 4 : 0) | (n.d ? 8 : 0) | (b(2) ? 16 : 0) | (b(0) ? 32 : 0) | (b(1) ? 64 : 0) | (b(5) ? 128 : 0) | (b(3) ? 256 : 0), s = b(4) ? -1 : b(6) ? 1 : 0; if (k || s) setDev('pad'); room.pad(k); if (s && s !== this.was) room.show(LIST[(LIST.indexOf(sel) + s + LIST.length) % LIST.length].id); this.was = s; { const w = b(7) ? 1 : b(8) ? -1 : 0; if (w && w !== this.whoWas) { setDev('pad'); const i = FIGHTERS.findIndex(f => f.id === want); call(FIGHTERS[(i + w + 10) % 10].id) } this.whoWas = w } if (n.start && !this.st) app.go('/'); this.st = n.start },
    esc: () => open() ? fold(false) : listing() ? unlist(false) : '/',
  }
  function call(id) { if (id === want) return; flush(); const u = `/practice/${id}/${move(sel.id, id).id}`, q = new URLSearchParams(location.search); q.delete('robots'); q.delete('moves'); app.go(u + (q.size ? '?' + q : '')) } // an address of its own: Back brings the last robot in again
  function flush() { if (!urlWant) return; if (urlWant !== location.pathname + location.search && location.pathname.startsWith('/practice/')) history.replaceState(null, '', urlWant); urlWant = null; urlT = .4 } // browsers allow only so many address changes a minute
}
