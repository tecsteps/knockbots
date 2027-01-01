import { FIGHTERS, ARENAS, LEVELS, MODES, MOVES, WINBOX, by, rival, ground } from './data.js'
import { guard } from './guard.js'
import { Stage, ease } from './stage.js'
import { STILL } from './bodies.js'
import { TypeLayer, cuts, fit, stack, vs } from './type.js'
import { Ring } from './ring/fight.js'
import { VOLUMES } from './ring/sound.js'
import LEGAL from './legal.js'
import { flash } from './ring/lights.js'
import { Wide, coarse } from './ring/wide.js'
import { credits, github } from './credits.js'
import { Home } from './alive/view.js'
import { training } from './dojo/view.js'
import { choose, STEP } from './pick/view.js'
import { init as initKeys, action, label } from './keymap.js'
import { controls } from './controls.js'
import { count } from './count.js'
import { Online as Client } from './net/client.js'
import { Online as Rules } from './net/ring.js'
import * as net from './net/view.js'
const $ = (s, r = document) => r.querySelector(s), $$ = (s, r = document) => [...r.querySelectorAll(s)], root = document.documentElement
const ui = $('#ui'), about = $('#about'), clamp = (x, a, b) => Math.max(a, Math.min(b, x)), pad = n => String(n).padStart(2, '0')
const store = { get: k => { try { return JSON.parse(localStorage.getItem('knockbots2.' + k)) } catch { return null } }, set: (k, v) => { try { localStorage.setItem('knockbots2.' + k, JSON.stringify(v)) } catch {} } }
const last = { p1: 'volt', p2: 'ronin', arena: 'neon_heights', level: 'normal', parts: 'break', ...store.get('solo') }
if (!ARENAS.some(a => a.id === last.arena && a.ready)) last.arena = 'neon_heights'
const saved = store.get('settings') || {}, prefs = { ...VOLUMES, muted: false, ...(saved.impacts >= 0 && { effects: saved.impacts }), quality: 'auto', hints: true, buzz: true, fps: false, calm: matchMedia('(prefers-reduced-motion:reduce)').matches, ...saved }; for (const k of ['machines', 'impacts', 'ambience', 'ui']) delete prefs[k] // four sliders of before are one now
let resizing = false; const calm = () => prefs.calm || resizing, T = t => calm() ? 0 : t
let stage, type, fight, wide, home, route, view, W, H, seam = null, clock = 0, lost = false

/* ---------- addresses ---------- */
const ids = l => l.map(x => x.id)
function parse(path, query) {
  const s = path.split('/').filter(Boolean), q = new URLSearchParams(query), r = { name: 'home', q }
  // /solo/<you>/<them>/<arena>, .../arena   /fight/<you>/<them>/<arena>, .../pause, .../result   ?level= &parts=whole &pick=opponent, ready &won= &left= &hp= &combo= &off=
  const known = (l, id) => l.some(x => x.id === id), pair = () => { r.p1 = by(FIGHTERS, s[1]); r.p2 = by(FIGHTERS, s[2]); r.arena = by(ARENAS, s[3]); r.level = by(LEVELS, q.get('level') || last.level, 2); r.parts = by(MODES, q.get('parts')); r.step = Math.max(0, STEP.indexOf(q.get('pick') || '')); r.pick = r.step ? 1 : 0 /* step: your robot, the opponent, both chosen; pick: whose robot the row changes */ }
  if ((s[0] === 'solo' || s[0] === 'fight') && s[2] === 'vs') { // the old addresses
    const a = (q.get('arena') || 'neon_heights').replace('-', '_'); q.delete('arena'); return { redirect: `/${s[0]}/${s[1]}/${s[3]}/${a}${s[4] ? '/' + s[4] : ''}${q.size ? '?' + q : ''}` } }
  if (s[0] === 'solo' || s[0] === 'fight') { if (!known(FIGHTERS, s[1]) || !known(FIGHTERS, s[2])) return { redirect: soloUrl(known(FIGHTERS, s[1]) ? { p1: s[1], p2: last.p2 } : {}) }
    if (!known(ARENAS, s[3])) return { redirect: `/${s[0]}/${s[1]}/${s[2]}/${last.arena}${query}` }
    if (!by(ARENAS, s[3]).ready && !(s[0] === 'solo' && s[4] === 'arena')) return { redirect: `/solo/${s[1]}/${s[2]}/${s[3]}/arena${query}` } } // not built yet: its own page says so
  if (s[0] === 'solo') { pair(); r.name = s[4] === 'arena' ? 'arena' : 'select' }
  else if (s[0] === 'fight') { pair(); r.name = 'fight'; r.sub = s[4] === 'pause' || s[4] === 'lights' ? s[4] : null
    if (r.sub === 'lights' && !r.arena.lights) return { redirect: `/fight/${s[1]}/${s[2]}/${s[3]}${query}` } // only the arena with the strobe has this page
    if (s[4] !== 'result' && r.sub !== 'lights' && flash.open(prefs, q, r.arena)) return { redirect: `/fight/${s[1]}/${s[2]}/${s[3]}/lights${query}` } // flashing light: the player chooses first, whatever address led here
    if (s[4] === 'result') { r.name = 'result'; r.won = ['1', '2', 'draw'].includes(q.get('won')) ? q.get('won') : '1'; const n = (k, max) => clamp(parseInt(q.get(k)) || 0, 0, max); r.left = n('left', 90); r.hp = n('hp', 100); r.combo = n('combo', 99); r.off = n('off', 6) } }
  else if (s[0] === 'moves') return { redirect: '/' + ['practice', ...s.slice(1)].join('/') + query } // the old address
  else if (s[0] === 'practice') { r.name = 'moves'; r.p1 = by(FIGHTERS, s[1]); r.move = by(MOVES, s[2]); if (!s[1] || !s[2]) return { redirect: `/practice/${r.p1.id}/${r.move.id}` } }
  else if (s[0] === 'settings') { r.name = 'settings'; r.tab = ['sound', 'picture', 'controls'].includes(s[1]) ? s[1] : null; if (!r.tab) return { redirect: '/settings/sound' }
    { const f = q.get('from') || ''; r.over = /^\/fight\/[a-z]+\/[a-z]+\/[a-z_]+\/pause(\?[\w=&.%+-]*)?$/.test(f); r.from = r.over || /^\/practice\/[a-z]+\/[a-z-]+$/.test(f) ? f : ''; r.ask = r.from ? '?from=' + (r.over ? encodeURIComponent(f) : f) : '' } // over: opened from a pause
     if (s[2]) { if (r.tab !== 'controls' || !action(s[2])) return { redirect: `/settings/${r.tab}${query}` }; r.edit = s[2] } }
  else if (s[0] === 'legal') { r.name = 'legal'; r.page = LEGAL[s[1]] || s[1] === 'credits' ? s[1] : null; if (!r.page) return { redirect: '/legal/imprint' } }
  else if (s[0] === 'online') { const x = net.parse(s, q, r, online, last); return x.net && !x.sub && flash.open(prefs, q, x.arena) ? { redirect: fightUrl(x, '/lights') } : x }
  else if (s[0] === 'hall') r.name = 'hall'
  else if (s[0]) r.name = 'missing'
  return r
}
function soloUrl(o = {}) {
  const x = { p1: last.p1, p2: last.p2, arena: last.arena, level: last.level, parts: last.parts, pick: 0, sub: '', ...o }
  return `/solo/${x.p1}/${x.p2}/${x.arena}${x.sub}?level=${x.level}${x.parts === 'whole' ? '&parts=whole' : ''}${x.pick ? '&pick=' + STEP[Math.min(2, x.pick)] : ''}`
}
const same = (r, o = {}) => r.net || r.online ? '/online' : soloUrl({ p1: r.p1.id, p2: r.p2.id, arena: r.arena.id, level: r.level.id, parts: r.parts.id, pick: r.step, ...o })
// keeps what else came in with the address (victory, seed, quality ...); the choice of lights is remembered, not carried
const kept = r => { const q = new URLSearchParams(r.q); for (const k of ['level', 'parts', 'pick', 'won', 'left', 'hp', 'combo', 'off', 'lights']) q.delete(k); return q.size ? '&' + q : '' }
const fightUrl = (r, sub = '', more = '') => r.net ? net.fightUrl(r, sub, more) : `/fight/${r.p1.id}/${r.p2.id}/${r.arena.id}${sub}?level=${r.level.id}${r.parts.id === 'whole' ? '&parts=whole' : ''}${more}${kept(r)}`
let depth = history.state?.depth || 0 // how many addresses of ours lie behind this one
// home: into Settings from a pause or the practice room: how deep the page lies one came from, whatever tabs and keys were opened since
function go(url, replace, again) { if (url !== location.pathname + location.search + location.hash) { const at = history.state, here = location.pathname + location.search, set = /^\/settings\//.test(url), home = !set ? undefined : /^\/settings\//.test(here) ? at?.home : replace ? undefined : { depth, url: here }; if (!replace) depth++; history[replace ? 'replaceState' : 'pushState']({ depth, from: replace ? at?.from : here, home }, '', url) } render(again) }
// out of a pause the way one came in, so that Back never leads into an old pause
function resume(url) { const h = history.state?.home; if (h && h.depth < depth && !url.startsWith('/settings/') && h.url.split('?')[0] === url.split('?')[0]) return history.go(h.depth - depth); if (history.state?.from?.split('?')[0] === url.split('?')[0]) history.back(); else go(url, true) }
addEventListener('popstate', () => { depth = history.state?.depth || 0; const m = online.playing; if (m?.on && !location.pathname.startsWith('/online/fight/' + m.id)) { history.pushState({ depth: ++depth }, '', `/online/fight/${m.id}/leave`) } /* out of a running fight only after a question */ render() })
// online play: one connection for the whole visit; what the server says changes the page (net/client.js)
const online = Rules.o = new Client({ store, module: () => fight.module, version: async () => online.hash ??= [...new Uint8Array(await crypto.subtle.digest('SHA-256', fight.code))].slice(0, 8).map(b => b.toString(16).padStart(2, '0')).join(''), changed: news })
function news(what, m) {
  if (what === 'start') { m.showing = true; go(`/online/fight/${m.id}`, true, true); if (document.hidden) document.title = 'Your fight begins | Knockbots'; return }
  if (what === 'go' && fight.net === m) { if (fight.phase === 'card') fight.begin(); return }
  if (what === 'hold' && fight.net === m) return Rules.wait(fight)
  if (what === 'cut') return
  if (what === 'restored' && fight.net === m) { if (fight.live) Rules.back(fight); if (fight.live || fight.phase === 'card' && m.loaded) online.ready(m); return }
  if (what === 'over') { if (m && fight.net === m) fight.stop(true); if (m) return go('/online', true); return views.online.news('state', route) }
  if (what === 'result' || what === 'late') { if ((m.result.forfeit || what === 'late') && fight.net === m) { const r = fight.r, won = m.result.winner === m.side + 1 ? 1 : 2, u = net.resultUrl({ ...r, net: m }, won, Math.ceil(m.g[0] / 60)); m.showing = false; fight.stop(true); go(u, true) } return }
  if (what === 'again' && route?.name === 'result') return views.result.again(route)
  if (view === views.online) views.online.news(what, route)
}

/* ---------- colour field ---------- */
const field = { a: null, b: null }
function paint(side, f, dir = 'up', now) { // the next fighter's paint is rolled over the old one
  const el = $('#field .' + side); if (field[side] === f.id) return
  const e = document.createElement('b'); e.style.background = ground(f); el.append(e)
  const done = () => { while (el.children.length > 1 && el.firstChild !== e) el.firstChild.remove() }
  if (field[side] && T(1) && !now) e.animate({ clipPath: [dir === 'up' ? 'inset(100% 0 0 0)' : 'inset(0 100% 0 0)', 'inset(0)'] }, { duration: 420, easing: 'cubic-bezier(.2,.8,.1,1)' }).onfinish = done; else done()
  field[side] = f.id
}
function dress(f, g, tone = ground) { for (const [k, v] of Object.entries({ paint: tone(f), ink: f.ink, paint2: tone(g || f), ink2: (g || f).ink })) // tone: in a fight every sign has the robot's own paint, as the score strip; behind a robot lies its ground
    root.style.setProperty('--' + k, v)
  if (stage) { stage.shadeMat.color.set(f.shade).multiplyScalar(.1); stage.shade2.value.set((g || f).shade).multiplyScalar(.1); stage.op2.value = !g ? .44 : g.ink[1] < '3' ? .16 : .44; stage.hemi.groundColor.set(ground(f)); stage.hemi.color.set(ground(f)).lerp(stage.hemi.color.clone().set('#fff'), .6) }
  $('meta[name=theme-color]').content = tone(f) }
const own = f => f.paint
function setSeam(x, time) { if (seam === null || !time) seam = { x, from: x, to: x, t: 1 }; else seam = { x: seam.x, from: seam.x, to: x, t: 0, time }; drawSeam() }
function drawSeam() { root.style.setProperty('--seam', seam.x + 'px'); if (stage) stage.split.value = seam.x >= W - 1 ? 1e9 : seam.x * stage.pr }

/* ---------- robots ---------- */
const actors = {} // what each fighter on screen is doing in the menus
function act(slot, clip, blend = .25) { const a = actors[slot] ??= {}; if (a.clip !== clip || !/idle|select|hold/.test(clip)) Object.assign(a, { clip, f: 0, blend, fresh: true }) }
function animate(dt) {
  for (const l of [...stage.bots, ...stage.guests]) { const a = actors[l.slot]; if (!a) continue; const len = l.bot.len(a.clip)
    if (!calm() || a.fresh) a.f += dt * 30 * (a.speed || 1); const loop = /^(idle|select|walk|block|duck|win_[ab]_hold)/.test(a.clip) && !/hit|perfect/.test(a.clip)
    l.bot.pose(a.clip, calm() ? (a.still ?? a.f) : a.f, a.blend, dt, a.fresh && a.clip === l.bot.cur); a.fresh = false
    if (!loop && a.f >= len - 1) { if (a.next) act(l.slot, a.next, .3); else if (a.after) a.after(a) } }
}

/* ---------- views ---------- */
const NAV = [
  { id: 'solo', url: () => soloUrl(), name: 'Play solo', sub: () => `${by(FIGHTERS, last.p1).name} against ${by(FIGHTERS, last.p2).name}, ${by(ARENAS, last.arena).name}`, clip: 'select' },
  { id: 'online', url: () => '/online', name: 'Play online', beta: true, sub: () => { const n = online.waitingCount; return !online.hosted ? 'Not available right now' : n ? `${n} ${n > 1 ? 'players are' : 'player is'} waiting for a fight` : 'Ranked, or against a friend' }, clip: 'win_a' },
  { id: 'moves', url: () => `/practice/${last.p1}/jab`, name: 'Practice', sub: () => 'Try every strike on a practice robot', clip: 'upper' },
  { id: 'settings', url: () => '/settings/sound', name: 'Settings', sub: () => 'Sound, picture and controls', clip: 'intro' },
]
// the living robots: a place of its own, with its own server. Here is only the door to it, /hall. Where /hall/enter leads is known to tools/release.mjs
const LEGALNAV = `<nav class="legal" aria-label="Legal"><a href="/legal/imprint" data-nav>Imprint</a><a href="/legal/privacy" data-nav>Privacy</a><a href="/legal/terms" data-nav>Terms</a><a href="/legal/credits" data-nav>Credits</a></nav>`
const back = (url, name = 'Home') => `<a class="back" href="${url}" data-nav><svg viewBox="0 0 20 20" aria-hidden="true"><path d="M12 3 5 10l7 7"/></svg>${name}</a>`
const short = () => H < 480, tall = () => W < H * .8, M = () => tall() ? 16 : short() ? 20 : Math.round(W * .025)

// The title: KNOCK over BOTS, both as wide as the screen. The loading screen uses the same lines, so the picture never jumps.
function title(bar) {
  const m = M()
  let lines, robot
  if (tall()) { const w = W - 2 * m, c = w * .27, y = m - 4, e = Math.min(w * .46, bar * .30); lines = [['KNOCK', m, y, w, c], ['BOTS', m, y + c + 10, w, e]]; robot = { ppm: Math.min((bar - y - c * .72) / 1.98, W * .74), x: W * .535 } }
  else { const g = short() ? 8 : 24, y0 = short() ? 14 : m, h = bar - y0 - (short() ? 11 : 40), [c, e] = stack(['KNOCK', 'BOTS'], W - 2 * m, h, g); lines = [['KNOCK', m, y0, W - 2 * m, c], ['BOTS', m, y0 + c + g, W - 2 * m, e]]; robot = { ppm: short() ? (bar - 5) / 1.97 : (bar - m) / 1.98, x: W * .488 } }
  return { lines, robot }
}
// Two robots, their colours and their names above `top`: the selection, and the card while a fight loads
const WIDE = { titan: .94, onyx: .86, brass: .78, frost: .74, halo: .92, volt: .7 } // half the room a robot takes beside his feet, in metres
// turn: whose robot is being chosen, 0 or 1; -1 nobody's
function versus(r, top, turn, t, fresh, tone) {
  const m = M(), card = $('.card'), pick = turn === 1, side = !card && !tall() && !short() // side: the choice page on a wide screen: in both halves the words stand on the left and the robot on the right, so that no word lies on a shadow
  const a = card ? .56 : turn < 0 ? .5 : pick ? .46 : .54, x = Math.round(W * a), pair = [r.p1, rival(r.p1, r.p2)]
  paint('a', pair[0]); paint('b', pair[1]); dress(...pair, tone); setSeam(x, t)
  const head = tall() ? 60 : short() ? 54 : 92, gap = tall() ? 12 : short() ? 14 : 40
  const cap = tall() ? 74 : short() ? 78 : Math.min(300, (top - head) * (card ? .33 : .29)), y0 = head
  const flat = side && H < 660, near = (top - 76) / 1.66, room = i => flat ? 2 * (WIDE[pair[i].id] || .62) * near : 0 // a flat window: the robots stand beside their names
  const names = [r.p1.name.toUpperCase(), r.p2.name.toUpperCase()], wide = [x - m - gap - room(0), W - x - m - gap - room(1)], high = names.map((n, i) => fit(n, wide[i], cap).cap), one = Math.max(Math.min(...high), Math.max(...high) * .72) // both names equally high, unless one would fall apart into single letters
  type.set([{ id: 'p1', text: names[0], x: m, y: y0, w: wide[0], cap: one, ink: r.p1.ink }, { id: 'p2', text: names[1], x: x + gap, y: y0, w: wide[1], cap: one, ink: pair[1].ink, align: flat ? 'left' : 'right' }], t)
  let ppm = tall() ? card ? Math.min(158, (top - 60 - 74 - 40 - 90) / 1.98) : Math.min(.45 * W, .4 * W / Math.max(...pair.map(f => WIDE[f.id] || .62)), (top - 72 - y0 - one * .6) / 1.98) : (top - (short() ? 30 : head)) / (short() ? 2.12 : 2.24), y = top - (tall() ? card ? 196 : 72 : short() ? 8 : 30); const gx = f => (f - .5) * W / ppm
  const at = [tall() ? a * .5 : a * (short() ? .6 : pick ? .6 : .54), tall() ? a + (1 - a) * .5 : a + (1 - a) * (short() ? .4 : card ? .35 : .42)] // on the card before a fight his text is longer
  if (!card && !tall()) { // a robot covers no more than the lower part of its name, and stands where one letter ends and the next begins: all ten names can be read
    ppm = (top - (short() ? 8 : 30) - y0 - one * (short() ? .5 : .62)) / 1.98; const words = side ? parseFloat(getComputedStyle($('.info')).maxWidth) : 0
    if (side) { ppm = flat ? near : Math.min((top - y0 - one * .3) / 1.62, ...pair.map((f, i) => (W * .46 - [m, gap][i] - words - 14) / 1.86 / (WIDE[f.id] || .62))); y = Math.max(y, flat ? top + .3 * ppm : y0 + one * .3 + 1.98 * ppm) } // they stand close: the feet are behind the row, the head reaches into the name
    pair.forEach((f, i) => { const l = i ? x + gap : m, r1 = i ? W - m * .5 : x, half = (WIDE[f.id] || .62) * ppm, lo = flat ? r1 - half : l + words + half * (words ? .92 : 1.2), hi = r1 - half, mid = lo + Math.max(0, hi - lo) * (i ? .4 : .5), on = cuts(names[i], wide[i], one).map(c => c + l).filter(c => c > lo - half * .2 && c < hi); at[i] = (on.sort((a, b) => Math.abs(a - mid) - Math.abs(b - mid))[0] ?? Math.min(hi, mid)) / W })
    if (side) root.style.setProperty('--words2', x + gap + 'px'); if (stage) stage.past.value = Math.max(0, at[1] * W - .5 * ppm - x) * stage.pr } // no shadow between the seam and the right robot: the left one's ends at the seam, and no word lies on it
  else if (stage) stage.past.value = 0
  if (card) { const p = $('.pic', card); if (!p.style.backgroundImage) p.style.backgroundImage = `url(${performance.getEntriesByName(location.origin + (r.arena.pic || '/assets/plate_low.webp')).length ? r.arena.pic || '/assets/plate_low.webp' : `/assets/thumb_${r.arena.id}.webp`})` // the large picture only if the choice page has fetched it already
    if (!stage.ready) pair.forEach((f, i) => { const s = 'lr'[i], e = $('.bot.' + s, card) || card.insertBefore(Object.assign(new Image(), { className: 'bot ' + s, alt: '', src: `/assets/stills/${f.id}_${s}${f.other ? 2 : ''}.webp` }), card.firstChild), h = STILL.h * ppm; e.style.cssText = `width:${h}px;height:${h}px;left:${at[i] * W - h / 2}px;top:${y + STILL.foot * ppm - h}px` }) } // straight to a fight: pictures stand in for the bodies, at the same place
  if (!stage.ready) return
  stage.mood('studio'); stage.cast(pair.map((f, i) => ({ slot: 'ab'[i], bot: stage.robot(i, f), x: gx(at[i]), to: gx(at[i]), z: 0, yaw: i ? .55 : -.55, face: i ? -1 : 1 })))
  stage.go(stage.shot({ ppm, x: W / 2, y, eye: 1.45, dist: 12, look: 1.05 }), t)
  for (const s of 'ab') if (!actors[s]?.clip || /win|ko/.test(actors[s].clip)) act(s, 'select'); if (fresh) { act('a', 'select'); act('b', 'select'); actors.b.f = 60 }
}
const views = {
  home: {
    title: () => 'Knockbots', // the heading of this page is the one of #about, which lies beside #ui
    html: () => `<button class="switch" data-power>Switch Volt off</button>
      <nav class="third" aria-label="Main menu">${NAV.map((n, i) => `<a href="${n.url()}" data-nav data-i="${i}" class="cell"><b>${n.name}${n.beta ? net.BETA : ''}</b><span>${n.sub()}</span></a>`).join('')}</nav>
      <a class="door2" data-nav href="/hall"><b>Talk to the robots${net.BETA}</b><span><i>The hall: type anything, </i>they think and answer</span></a>
      <footer class="foot">${LEGALNAV.replace('">', '"><a href="/#about" data-nav>About<span> the game</span></a>').replace('</nav>', github(' data-nav') + '</nav>')}<button class="full" data-act="full" data-nav aria-label="Full screen"><svg viewBox="0 0 16 16" aria-hidden="true"><path d="M1.5 6V1.5H6M10 1.5h4.5V6M14.5 10v4.5H10M6 14.5H1.5V10"/></svg><span>Full screen</span></button></footer>`,
    enter() { const i = this.at ?? 0; mark($$('.cell')[i], this.been); this.been = true }, // coming back, the last used entry has the focus again
    show() {
      const me = star(), bar = $('.third').getBoundingClientRect().top
      paint('a', me); dress(me); setSeam(W, T(.7))
      const { lines, robot } = title(bar)
      type.set(lines.map(([text, x, y, w, cap]) => ({ id: 'home', text, x, y, w, cap, ink: me.ink })), T(.9))
      stage.mood('studio'); stage.cast([{ slot: 'a', bot: stage.get(0, 0, true), x: 0, z: 0, yaw: -.86, face: 1 }]); home.enter({ W, H, bar, ...robot, lost }); stage.go(home.camera(), T(.9)); this.ask()
    },
    ask() { clearTimeout(this.poll); if (view !== views.home) return; if (!document.hidden) online.count().then(n => { const e = $('.cell[data-i="1"] span'); if (n !== null && e && view === views.home) e.textContent = NAV[1].sub() }); this.poll = setTimeout(() => this.ask(), 60000) }, // who waits online
    leave() { clearTimeout(this.poll); home.leave() },
    focus(el) { if (!el.dataset.i) return; this.at = +el.dataset.i; home.menu(el.getBoundingClientRect(), ['play', 'online', 'moves', 'settings'][this.at]) },
    esc: () => open() ? resume('/') : void home.esc(),
  },

  // select: the choice page, pick/view.js (below)
  arena: {
    title: r => r.arena.name,
    html: r => `<h1 class="sr">Choose an arena</h1>${back(same(r, { arena: last.arena }), 'Fighters')}
      <div class="doors" role="listbox" aria-label="Arenas">${ARENAS.map(a => `<a role="option" class="door${a.ready ? '' : ' soon'}" data-nav data-arena="${a.id}" style="--a:${a.a};--b:${a.b};--at:${a.at[0]}%;--open:${a.at[1]}%;--y:${a.at[2]}%">${a.ready ? `<span class="pic"${a.pic ? ` style="background-image:url(${a.pic})"` : ''}></span>` : ''}<span class="cap"><b>${a.name}</b><span>${a.place}</span><em>${a.ready ? 'Choose this arena' : 'Coming'}</em></span></a>`).join('')}</div>
      <a class="btn instead" data-nav hidden><b></b></a>`,
    show(r, fresh) {
      type.set([], T(.4)); stage.cast([]); setSeam(W, T(.6)); $$('.door').forEach(e => { const on = e.dataset.arena === r.arena.id; e.href = same(r, { arena: e.dataset.arena, sub: '/arena' }); e.classList.toggle('on', on); e.setAttribute('aria-selected', on); e.setAttribute('aria-label', $('b', e).textContent + (e.matches('.soon') ? ', coming' : '')) })
      const b = $('.instead'), a = by(ARENAS, last.arena); b.hidden = r.arena.ready; b.href = same(r, { arena: a.id }); $('b', b).textContent = 'Fight in ' + a.name; if (fresh) mark($('.door.on'), true) },
    focus(el) { /* the door with the focus is the open one, always: Enter must never choose another */ if (el.dataset.arena && el.dataset.arena !== route.arena.id) go(el.getAttribute('href'), true) },
    hover: true, esc: r => same(r, { arena: last.arena }),
  },

  // online: net/view.js (below)
  hall: {
    title: () => 'The hall',
    html: () => `${back('/')}<section class="sheet wide hallpage"><div class="pic" role="img" aria-label="The robots in their hall"></div><div class="body"><h1>The hall${net.BETA}</h1><p>Ten robots live here, and they think for themselves. Write to them in plain English: ask Volt to dance, send Echo for the ball, start a fight, or just push them around. They see, answer, quarrel, and repair each other.</p>
      <p>${coarse.matches ? 'The hall needs a computer with a mouse and keyboard. Open knockbots.com there to visit the robots.' : 'It loads about 200 MB. What you write goes to AI services, so leave out personal details. <a class="link" data-nav href="/legal/privacy">Privacy</a>'}</p></div><div class="acts2">${coarse.matches ? '<a class="btn" data-nav href="/">Back to the game</a>' : '<a class="btn" data-nav data-out href="/hall/enter">Enter the hall</a>'}</div></section>`,
    show(r, fresh) { sheet('HALL', fresh); if (fresh) mark($('.sheet .btn'), true) }, esc: () => '/',
  },

  missing: {
    title: () => 'Page not found',
    html: () => `${back('/')}<section class="sheet"><h1>This page does not exist</h1><p>The address is wrong, or the page has moved. Everything in the game can be reached from the home screen.</p><a class="btn" data-nav href="/">Home</a></section>`,
    show(r, fresh) { sheet('404', fresh); if (fresh) mark($('.sheet .btn'), true) }, esc: () => '/',
  },

  settings: {
    title: r => r.edit ? 'Key for ' + action(r.edit).name : 'Settings',
    html: r => `${r.from ? back(r.from.replace(/&/g, '&amp;'), r.over ? 'Pause' : 'Practice').replace('<a ', '<a data-act="resume" ') : back('/')}<section class="sheet wide"><h1>Settings</h1><nav class="tabs" aria-label="Settings">${['sound', 'picture', 'controls'].map(t => `<a data-nav data-tab="${t}" href="/settings/${t}${r.ask}" ${t === r.tab ? 'class="on" aria-current="page"' : ''}>${t[0].toUpperCase() + t.slice(1)}</a>`).join('')}</nav>${keysPage.bar}<div class="body">${this_body(r.tab, r)}</div></section>`,
    show(r, fresh) { const same = r.tab === 'controls' && $('.keys'); if (!fresh) { $$('.tabs a').forEach(a => { const on = a.dataset.tab === r.tab; a.classList.toggle('on', on); on ? a.setAttribute('aria-current', 'page') : a.removeAttribute('aria-current') }); if (!same && !resizing) $('.sheet .body').innerHTML = this_body(r.tab, r) } sheet('SETTINGS', fresh, true); keysPage.show(r, fresh || !same) }, esc: r => keysPage.esc(r) ? null : r.from ? (resume(r.from), null) : '/',
    leave(r, next) { document.body.classList.remove('over'); home?.leave(); if (r.over && fight.keeps(r.from) && !(next.name === 'fight' && next.sub === 'pause' && fight.keeps(fightUrl(next, '/pause')))) fight.stop() },
    focus(el) { if (lastInput === 'keys' && home?.room) home.look(el.getBoundingClientRect()) },
  },

  legal: {
    title: r => ({ imprint: 'Imprint', privacy: 'Privacy', terms: 'Terms', credits: 'Sound credits' })[r.page],
    html: r => `${back('/')}<section class="sheet wide text"><h1>Legal</h1><nav class="tabs" aria-label="Legal pages">${[['imprint', 'Imprint'], ['privacy', 'Privacy'], ['terms', 'Terms'], ['credits', 'Credits']].map(([t, n]) => `<a data-nav href="/legal/${t}" ${t === r.page ? 'class="on" aria-current="page"' : ''}>${n}</a>`).join('')}</nav><div class="body" tabindex="0">${LEGAL[r.page] || '<p>Loading the list</p>'}</div></section>`,
    show(r, fresh) { if (!fresh) { $$('.tabs a').forEach(a => { const on = a.getAttribute('href').endsWith(r.page); a.classList.toggle('on', on); on ? a.setAttribute('aria-current', 'page') : a.removeAttribute('aria-current') }); const b = $('.sheet .body'); b.innerHTML = LEGAL[r.page] || '<p>Loading the list</p>'; b.scrollTop = 0 } if (r.page === 'credits') credits().then(x => { const b = $('.sheet .body'); if (route.page === 'credits' && b && !b.querySelector('.credits')) b.innerHTML = x; edge() }); sheet('LEGAL', fresh) }, esc: () => '/',
  },

  fight: {
    title: r => (r.sub === 'pause' ? 'Paused: ' : r.sub === 'lights' ? 'Strobe lights: ' : '') + `${r.p1.name} against ${r.p2.name}`,
    html: r => fight.html(r),
    show(r, fresh, again) {
      dress(r.p1, rival(r.p1, r.p2), own); const kept_ = fresh && r.sub === 'pause' && fight.keeps(fightUrl(r, '/pause')); if (kept_) fight.back(r); else if (fresh || again || !fight.r || fight.anew) fight.start(r); else fight.r = r
      fight.ask(r.sub === 'lights')
      if (fight.phase === 'card') versus(r, $('.card .bar').getBoundingClientRect().top, 0, T(fresh ? .7 : 0), fresh, own); else if (fight.phase === 'stop') { type.set([], 0); setSeam(W, 0); stage.ready && stage.cast([]) } else type.set([], T(.35))
      fight.pause(!!r.sub); const p = $('.pause'); p.hidden = r.sub !== 'pause' || /stop|card/.test(fight.phase) /* still loading: the panel comes with the fight (began) */; if (!p.hidden) mark($('.pause [data-nav]'), true); else if (fight.phase !== 'stop' && r.sub !== 'lights') document.activeElement.blur() },
    leave(r, next) { if (over(next)) return; if (next.name !== 'result' || fight.phase !== 'end') fight.stop(/select|arena/.test(next.name)) },
    click(a) { if (a.dataset.quit === undefined) return false; quit(); return true },
    key: (e, r) => fight.key(e, r), esc: r => r.net ? fight.phase === 'ko' ? null : r.sub === 'pause' ? (resume(fightUrl(r)), null) : fightUrl(r, '/pause') : r.sub === 'lights' ? (fight.live ? (resume(fightUrl(r, '/pause')), null) : same(r)) : fight.phase === 'ko' ? null : fight.phase === 'stop' || fight.phase === 'card' && r.sub !== 'pause' ? same(r) : r.sub === 'pause' ? (resume(fightUrl(r)), null) : fightUrl(r, '/pause'),
  },

  // Two backgrounds: the winner in the arena as he stands there after his move, or, opened from an address, the poster
  result: {
    title: r => r.won === 'draw' ? 'Draw' : (r.won === '1' ? r.p1 : r.p2).name + ' wins',
    html(r) { const live = fight.phase === 'end', w = r.won === '2' ? rival(r.p1, r.p2) : r.p1, how = r.forfeit ? '' : r.won === 'draw' ? r.left ? 'Both went down' : 'Time is up' : r.left ? `${r.left} seconds left` : 'On points, time is up', c = r.won === 'draw' ? { paint: '#0d0e12', ink: '#f7f2e6' } : w, whose = r.online ? `${r.forfeit ? r.won === '1' ? `${r.level.name} has left. ` : 'You have left. ' : ''}${r.won === 'draw' ? '' : r.won === '1' ? 'You win. ' : `${r.level.name} wins. `}${r.rating ? `Your rating: ${r.rating}${r.change ? ` (${r.change > 0 ? '+' : '−'}${Math.abs(r.change)})` : ''}. ` : ''}` : r.p1 !== r.p2 || r.won === 'draw' ? '' : r.won === '1' ? 'Yours. ' : 'The computer’s. ' // two of a kind: which one
      const facts = [r.hp && [r.hp + ' %', 'health left'], r.combo > 1 && [r.combo, 'hits in a row'], r.off && [r.off, r.off > 1 ? 'parts knocked off' : 'part knocked off'], r.left && [r.left, 'seconds left']].filter(Boolean).slice(0, 3), words = r.won === 'draw' ? ['DRAW'] : [w.name.toUpperCase(), 'WINS'], note = whose + (r.left ? r.won === 'draw' ? how : '' : how), list = facts.length ? `<ul>${facts.map(([n, t]) => `<li><b>${n}</b>${t}</li>`).join('')}</ul>` : ''
      const big = live ? `<div class="won" style="--c:${c.paint};--k:${c.ink}"><h1 aria-label="${this.title(r)}">${words.map(x => `<b data-t="${x}"><i>${x}</i></b>`).join('')}</h1>${note ? `<p>${note}</p>` : ''}${list}</div>` : ''
      return `${big}<section class="end${live ? ' live' : ''}${r.online ? ' net' : ''}" style="--c:${live ? c.paint : ground(c)};--k:${c.ink}">${live ? '' : `<h1><b>${this.title(r)}</b><small>${whose}${how}</small></h1>${list}`}<nav aria-label="After the fight">${r.online ? `<button data-nav class="cell" data-rematch hidden><b>Rematch</b></button><a data-nav class="cell" href="/online"><b>Lobby</b></a>` : `<a data-nav class="cell" href="${fightUrl(r)}"><b>Rematch</b></a><a data-nav class="cell" href="${same(r)}"><b>Change robot</b></a>`}<a data-nav class="cell" href="/"><b>Home</b></a></nav></section>` },
    enter(r) { this.at = performance.now(); if (r.online) this.again(r); mark($('.cell:not([hidden])'), true) },
    again(r) { // both have to want it (v2/net/league.mjs)
      const b = $('[data-rematch]'), m = online.match; if (!b) return; const gone = !m?.result || m.id !== r.id || m.result.forfeit || m.again === 'gone'; b.hidden = !!gone && !b.dataset.was; b.dataset.was = 1; b.disabled = gone || !!m?.asked; b.setAttribute('aria-disabled', b.disabled); const t = gone ? `${r.level.name} has gone` : m.asked ? `Waiting for ${r.level.name}` : m.again === 'foe' ? `${r.level.name} wants a rematch` : 'Rematch'; b.firstChild.textContent = t },
    click(a, e, r) { if (a.dataset.rematch === undefined) return false; const m = online.match; if (m && !m.asked) { m.asked = true; online.send({ type: 'rematch' }); this.again(r) } return true },
    big() { // the lettering over the picture: beside the winner, on a phone held upright above him; every line as wide as the plate
      const box = $('.won h1'); if (!box) return; const one = tall(), all = [...box.children], l = one ? [all[0]] : all; all.forEach((e, i) => { e.hidden = one && i > 0; e.firstChild.textContent = one ? all.map(x => x.dataset.t).join(' ') : e.dataset.t }); const p = one ? 12 : short() ? 12 : Math.round(W * .014), w = (one ? W - 2 * M() : W * (short() ? .32 : .31)) - 2 * p, cap = one ? W * .15 : H * (l.length > 1 ? .14 : .2), gap = p * .8
      box.parentNode.style.width = w + 2 * p + 'px'; box.style.padding = p + 'px'; box.style.gap = gap + 'px'
      l.forEach(e => { const z = fit(e.textContent, w, cap); Object.assign(e.style, { width: w + 'px', height: z.cap + 'px' }); Object.assign(e.firstChild.style, { fontSize: z.fs + 'px', letterSpacing: z.ls ? z.ls + 'px' : '0', fontVariationSettings: vs(z.ax), left: -z.l + 'px', top: z.cap - .834 * z.fs + 'px' }) })
    },
    show(r) {
      const w = r.won === '2' ? rival(r.p1, r.p2) : r.p1; if (fight.phase === 'end') { dress(w, null, own); type.set([], 0); this.big(); return } dress(w)
      const m = M(), bar = $('.end').getBoundingClientRect().top, g = short() ? 9 : 24, g0 = tall() ? 30 : m; paint('a', w); setSeam(W, T(.6)); stage.mood('studio')
      const all = bar - m - (short() ? 14 : 40), words = r.won === 'draw' ? ['DRAW'] : [w.name.toUpperCase(), 'WINS'], caps = tall() ? [W * .28, W * .28] : words[1] ? stack(words, W - 2 * m, all, g) : [all], c = caps[0]; type.set(words.map((text, i) => ({ id: 'res', text, x: m, y: g0 + i * (c + g), w: W - 2 * m, cap: caps[i], ink: w.ink })), T(.9))
      stage.cast([{ slot: 'a', bot: stage.robot(0, w, r.won === 'draw' ? 'select' : 'win_b'), x: 0, yaw: -.7, face: 1 }]); stage.bots[0].bot.setLost([]); const [l_, r_, up] = WINBOX[r.won === 'draw' ? 'draw' : w.id], foot = bar - (short() ? 8 : 26), ppm = Math.min((foot - (tall() ? g0 + c * .9 : H * .03)) / Math.max(up, 2.05), W * .94 / (r_ - l_)); stage.go(stage.shot({ ppm, x: tall() ? W / 2 - ppm * (l_ + r_) / 2 : W * .525, y: foot, eye: 1.2, dist: 9, look: 1.05 }), T(.9)); const win = w.own ? 'win_b' : 'win_a'; const strike = () => { act('a', r.won === 'draw' ? 'idle' : win, .3); actors.a.next = r.won === 'draw' ? null : win + '_hold'; actors.a.still = 90 }; strike(); fight.sound.poster(fight.cast(r), r.won === 'draw' ? 'draw' : r.won === '1' ? 'win' : 'lose', { who: w.id, bot: () => stage.bots[0]?.bot, again: () => { if (route === r) strike() } }) },
    key: e => ['Enter', 'Space'].includes(e.code) && performance.now() - views.result.at < 500, // the last blow of the fight is not an answer
    leave(r, next) { if (r.online && next.name !== 'fight' && online.match?.result) { online.send({ type: 'done' }); online.match = null; if (next.name !== 'online') online.rest() } if (next.name !== 'fight' && fight.phase) fight.stop(/select|arena/.test(next.name)); if (fight.sound.post) fight.sound.stop() },
    esc: r => same(r),
  },
}
views.select = choose({ go, same, fightUrl, versus, mark, back, T, calm, stage: () => stage, actors, act, size: () => [W, H], tall, short, prefs, keys: () => lastInput === 'keys', pointer: () => lastInput === 'mouse' ? pointer : null,
  remember: r => { Object.assign(last, { p1: r.p1.id, p2: r.p2.id, arena: r.arena.id, level: r.level.id, parts: r.parts.id }); store.set('solo', last) } })
views.moves = training({ prefs, stage: () => stage, fight: () => fight, type: () => type, route: () => route, size: () => [W, H], calm, T, M, tall, short, go, ink: () => views.moves.who.ink, dress(id, now) { const f = by(FIGHTERS, id); paint('a', f, 'up', now); dress(f); setSeam(W, T(.7)) }, bus: (n, d) => tell(n, d), // the training room
  has: id => id === 'volt' ? stage.ready : !!stage.own?.has(id), body: id => id === 'volt' ? stage.get() : stage.own.bot(stage.own.body.get(id), false), load: async id => { if (id !== 'volt') return stage.own.whole(by(FIGHTERS, id)); await base(); return stage.get() }, remember(id) { last.p1 = id; store.set('solo', last) } })
views.online = net.pages({ o: online, supported: () => fight.host.supported, go, back, sheet, mark, keys: () => lastInput === 'keys', T, want: (p1, p2, arena) => { if (fight.host.supported) { flash.level(prefs, arena); fight.want({ p1, p2: p2 || by(FIGHTERS, last.p2), arena }).catch(() => {}) } } }) // the fight loads while one chooses
const star = () => { const f = by(FIGHTERS, last.p1); return f.ready ? f : FIGHTERS[0] } // menu pages show your fighter, once it has its new model
const over = r => !!r.over && fight.keeps(r.from) // Settings above a fight that waits: it stays in the picture
function sheet(word, fresh, live) { // text pages: paper sheet on the field, the word runs up the free side
  document.body.classList.toggle('over', over(route)); if (over(route)) return type.set([], 0)
  const f = star(), m = M(), box = $('.sheet').getBoundingClientRect(), right = $('.sheet').offsetLeft + $('.sheet').offsetWidth; paint('a', f); dress(f); setSeam(W, T(.7)); stage.mood('studio')
  if (tall() || short()) { type.set([], T(.4)); if (!live) { home.leave(); return stage.cast([]) }
    const up = tall(), y = up ? box.top : H, ppm = up ? (y - 50) / .72 : (H - 56) / 1.16; stage.cast([{ slot: 'a', bot: stage.get(0, 0, true), x: 0, z: 0, yaw: -.86, face: 1 }]); home.enter({ W, H, bar: y + ppm * (up ? 1.30 : .86), ppm, x: up ? W * .72 : (right + W) / 2, left: up ? 0 : right, room: 'desk', small: true }); stage.go(home.camera(), 0); return } // phones: he looks over the edge of the page (setfun)
  const x = box.right + m, w = W - x - m; type.set([{ id: 'sheet', text: word, x, y: m, w, cap: 300, ink: f.ink }], T(.8))
  if (live) { stage.cast([{ slot: 'a', bot: stage.get(0, 0, true), x: 0, z: 0, yaw: -.86, face: 1 }]); const there = home.active; home.enter({ W, H, bar: H - m + 9, ppm: (H - m * 1.2) / 2.1, x: x + w * .52, left: right, room: 'desk' }); if (!there && pointer) home.move(pointer); stage.go(home.camera(), T(.9)); return } // he follows the pointer here, too (alive/desk.js)
  stage.cast([{ slot: 'a', bot: stage.get(0, 0, true), x: 0, yaw: -.75, face: 1 }]); stage.go(stage.shot({ ppm: (H - m * 1.2) / 2.1, x: x + w * .52, y: H - m, eye: 1.3, dist: 9, look: 1.05 }), T(.9)); if (fresh) act('a', 'select')
}
initKeys(prefs, () => save())
const keysPage = controls({ go, resume, route: () => route, mark: e => mark(e, true), typing: () => { lastInput = 'keys' }, padText: () => padText(), extra: () => coarse.matches && navigator.vibrate ? flip('buzz', 'Vibration', 'A short tick under the thumb in fights') : '', tell: (what, code, e) => { if (what === 'hand') return kb.voice?.touch(e); if (home?.room) home.brain.key(what, code) } })
const flip = (k, n, d) => `<div class="row"><span id="l-${k}"><b>${n}</b><small>${d}</small></span><button class="switch" role="switch" aria-checked="${!!prefs[k]}" aria-labelledby="l-${k}" data-flip="${k}" data-nav><i></i>${prefs[k] ? 'On' : 'Off'}</button></div>`
function this_body(tab, r) {
  const range = (k, n, d) => `<label class="row"><span><b>${n}</b><small>${d}</small></span><input type="range" min="0" max="100" step="5" value="${prefs[k]}" data-pref="${k}" data-nav style="--v:${prefs[k]}%"><output>${prefs[k]}</output></label>`
  if (tab === 'sound') return flip('muted', 'Mute', `No sound at all. Key ${label('KeyM')}, also in a fight`) + range('master', 'All sound', 'Everything together') + range('music', 'Music', 'In fights and in practice') + range('effects', 'Effects', 'Hits, motors, steps and the arena') + range('voice', 'Voice', 'When a robot speaks') + flip('subs', 'Subtitles', 'What Volt says on the home screen, as text') + '<div class="row"><span><b>What Volt remembers</b><small>That you have met, and which jokes you have heard. Only in this browser</small></span><button class="btn small" data-forget data-nav>Forget it</button></div>' + (r?.over ? '' : '<p class="note"><a href="/legal/credits" data-nav>Who recorded the sounds</a></p>')
  if (tab === 'picture') return `<div class="row"><span id="l-q"><b>Quality</b><small>Auto fits the device. Lower it when fights do not run smoothly</small></span><div class="seg" role="radiogroup" aria-labelledby="l-q">${['auto', 'low', 'medium', 'high'].map(q => `<button role="radio" data-nav data-quality="${q}" aria-checked="${prefs.quality === q}">${q[0].toUpperCase() + q.slice(1)}</button>`).join('')}</div></div>` + flip('hints', 'Hints in fights', 'What the opponent gives away and the answer to it, and the second step of your own special') + flip('calm', 'Reduce motion', 'No sweeping cameras or moving type in the menus') + flash.settings(prefs) + flip('fps', 'Show frame rate', 'Frames per second in the corner') + `<div class="row"><span><b>Full screen</b><small>Key ${label('KeyF')}</small></span><button class="btn small" data-act="full" data-nav>Switch</button></div>`
  return keysPage.html(r)
}
const padText = () => { const p = [...(navigator.getGamepads?.() || [])].find(Boolean); return p ? 'Gamepad connected.' : 'No gamepad found. Press a button on it to connect.' }

/* ---------- render ---------- */
// Leaves an online fight for good: before the first blow it is only called off, later it is lost
function quit(url = '/online') { const m = online.playing; if (m) { m.quit = true; online.send({ type: 'leave' }); if (!m.on || m.gone || m.away) { /* no answer to wait for */ m.lost = true; online.match = null } else return } if (fight.net) fight.stop(true); go(url, true) }
function render(again) {
  const r = parse(location.pathname, location.search); if (r.redirect) return go(r.redirect, true)
  { const m = online.playing; if (m && fight.net === m && !(r.name === 'fight' && r.net === m)) { if (m.on) return go(`/online/fight/${m.id}/leave`, true); m.quit = true; online.send({ type: 'leave' }); m.lost = true; online.match = null } } // still loading: leaving costs nothing
  const live = r.name === 'fight' || r.name === 'result' && fight.phase === 'end' || over(r)
  if (!live && !stage.ready) { if (r.name !== 'moves' || r.p1.id === 'volt' && !base.on && view !== views.moves) return void menus(); stage.prep(); if (W && !stage.bots) stage.cast([]); $('#boot').hidden = true } // the menus need their own robot; a fight does without it, and the practice room fetches its own (dojo/view.js)
  if (r.name === 'home' && view === views.home && about && about.classList.contains('open') !== (location.hash === '#about')) { route = r; return tell_(r) } // only the sheet opens or closes: he goes on with what he does
  if (view === views.result && r.name === 'fight') again = true
  if (/select|arena/.test(r.name) && fight.host.supported) fight.want({ ...r, arena: by(ARENAS, last.arena) }).catch(() => {}) // the fight loads while one chooses
  const v = views[r.name], cast = x => [x.p1?.id, x.p2?.id, x.arena?.id, x.level?.id, x.parts?.id, x.net?.id].join(), other = r.name === 'fight' && route?.name === 'fight' && cast(r) !== cast(route), fresh = view !== v || other || r.name === 'result' && [cast(r), r.won].join() !== [cast(route), route.won].join(); if (other) fight.stop(true) // another pair: another fight
  if (fresh && r.net) $('#boot').hidden = true // back in a fight while the menus are still loading
  if (fresh) { view?.leave?.(route, r); if (!/select|arena|fight|result|online/.test(r.name) && !over(r)) { fight.host.release(); fight.sound.release() } ui.innerHTML = v.html(r); document.body.dataset.view = r.name; $('#shroud').className = '' }
  if (fresh) lost = route?.name === 'result' && route.won === '2'; clearTimeout(ahead); if (r.name === 'home') ahead = setTimeout(() => fight.host.fetchAhead(last.arena), 4000)
  if (fresh && r.name === 'moves') tell('practice', { you: r.p1.id })
  route = r; view = v; document.title = r.name === 'home' ? HOMETITLE : v.title(r) + ' | Knockbots'; if (fresh) v.enter?.(r); v.show(r, fresh, again === true); edge(); tell_(r); wide.sync()
  if (fresh && T(1)) for (const e of $$('.third,.foot,.roster,.set,.sheet,.moves,.tip,.back,.seat small')) e.animate({ transform: [`translate${e.matches('.sheet,.moves') ? 'X(-60px)' : e.matches('.back,small') ? 'Y(-24px)' : 'Y(70px)'}`, 'none'], opacity: [0, 1] }, { duration: 460, easing: 'cubic-bezier(.16,.84,.2,1)', delay: 90, fill: 'backwards' })
}
let ahead = 0
// What the game is, in words: /#about, a sheet over the home page. The text comes with the page (ui/tool/pages.mjs), so it can be read without JavaScript, too. Other pages take it out: each has its own heading
const HOMETITLE = 'Knockbots: free 3D robot fighting game in your browser' // as in index.html and ui/tool/pages.mjs
const open = () => route?.name === 'home' && location.hash === '#about' && !!about
function tell_(r) {
  if (!about) return; if (r.name !== 'home') { ui.inert = false; about.classList.remove('open'); return about.remove() } if (!about.isConnected) ui.after(about)
  const on = open(), was = about.classList.contains('open'); if (on === was) return; about.classList.toggle('open', on); ui.inert = on; if (on) { about.scrollTop = 0; mark($('.shut', about), true) } else $('.foot a[href="/#about"]')?.focus({ preventScroll: true, focusVisible: lastInput === 'keys' })
}
// the list of a text page fades at its lower edge while there is more below
function edge() { const b = $('.sheet .body'); b?.classList.toggle('more', b.scrollHeight - b.clientHeight - b.scrollTop > 6) }
document.addEventListener('scroll', edge, { capture: true, passive: true })
function mark(el, focus) { if (!el) return; if (focus) el.focus({ preventScroll: false, focusVisible: lastInput === 'keys' }); if (el.matches('.cell')) $$('.cell').forEach(c => c.classList.toggle('on', c === el)); }
let lastInput = 'keys', pointer = null

/* ---------- input ---------- */
document.addEventListener('focusin', e => { const el = e.target.closest?.('[data-nav]'); if (!el || !view) return; mark(el); view.focus?.(el) })
// The mouse counts when it moves, not when the page moves under it: then the keys have the word
let spot = null, under = null
function hover(e) {
  if (e.pointerType !== 'mouse') return void (lastInput = e.pointerType); if (!spot && e.type !== 'pointermove') return
  const rests = spot && spot.x === e.clientX && spot.y === e.clientY; spot = { x: e.clientX, y: e.clientY }; if (rests) return; lastInput = 'mouse'
  const el = e.target.closest?.('[data-nav]'); if (el === under) return; under = el; if (!el || !view) return
  if (el.matches('.cell')) { mark(el); view.focus?.(el) } else if (view.hover && el.dataset.arena) el.focus({ preventScroll: true, focusVisible: false })
}
document.addEventListener('pointerover', hover); document.addEventListener('pointermove', hover, { passive: true })
document.addEventListener('pointerdown', e => { lastInput = e.pointerType; pointer = e; if (home?.room) home.poke(e); else if (home?.active && e.button === 0 && !e.target.closest('a,button,#about')) home.poke(e) })
document.addEventListener('mousedown', e => { if (home?.active && !e.target.closest('a,button,.sheet,#about')) e.preventDefault() }) // a shove takes the focus from no menu entry
addEventListener('pointermove', e => { pointer = e; if (home?.active) home.move(e) }, { passive: true }); document.documentElement.addEventListener('pointerleave', () => home?.gone()); addEventListener('blur', () => home?.gone())
document.addEventListener('click', e => {
  const a = e.target.closest('a,button'); if (!a) return
  if (a.dataset.act === 'full') { document.fullscreenElement ? document.exitFullscreen() : root.requestFullscreen?.().catch(() => {}); return }
  if (a.dataset.quality) { prefs.quality = a.dataset.quality; save(); $$('[data-quality]').forEach(b => b.setAttribute('aria-checked', b === a)); resize(); return }
  if (a.dataset.flash) { flash.choose(prefs, a.dataset.flash); save(); fight.lamps(); $$('.seg [data-flash]').forEach(b => b.setAttribute('aria-checked', b === a)); if (route.sub === 'lights') { const back = fight.live && fightUrl(route, '/pause'); back ? resume(back) : go(fightUrl(route), true) } return }
  if (a.dataset.flip) { const k = a.dataset.flip; prefs[k] = !prefs[k]; save(); a.setAttribute('aria-checked', prefs[k]); a.lastChild.textContent = prefs[k] ? 'On' : 'Off'; if (k === 'calm') { fight.lamps(); if (route.tab === 'picture') { $('.sheet .body').innerHTML = this_body('picture'); $('[data-flip=calm]').focus() } } return }
  if (a.dataset.out !== undefined) return
  if ((a.closest('.keys') || a.dataset.reset !== undefined) && !e.metaKey && !e.ctrlKey && !e.shiftKey) { e.preventDefault(); return keysPage.click(a, route) }
  if (!e.metaKey && !e.ctrlKey && !e.shiftKey && view.click?.(a, e, route)) return e.preventDefault()
  if (a.matches('a[href^="/"]') && !e.metaKey && !e.ctrlKey && !e.shiftKey) { e.preventDefault(); const u = a.getAttribute('href'); if (route.name === 'arena' && a.dataset.arena && by(ARENAS, a.dataset.arena).ready) return go(same(route, { arena: a.dataset.arena })); if (a.dataset.act === 'resume') return resume(u); go(u, route.name === 'result' && u.startsWith('/fight/')) }
})
document.addEventListener('submit', e => { e.preventDefault(); view.submit?.(e.target, route) })
document.addEventListener('input', e => { const k = e.target.dataset.pref; if (!k) return; prefs[k] = +e.target.value; e.target.style.setProperty('--v', prefs[k] + '%'); e.target.nextElementSibling.textContent = prefs[k]; save() })
let badgeT = 0
function badge(text) { const e = $('#badge') || document.body.appendChild(Object.assign(document.createElement('p'), { id: 'badge' })); e.setAttribute('role', 'status'); e.textContent = text; e.hidden = false; clearTimeout(badgeT); badgeT = setTimeout(() => { e.hidden = true }, 1200) }
function save() { store.set('settings', prefs); dispatchEvent(new Event('kb-volume')); $('#fps').hidden = !prefs.fps; root.classList.toggle('calm', prefs.calm); if (stage) stage.quality = stage.want = prefs.quality }
const GROUP = '.roster,.level', chosen = e => e.matches('.cur,.on') // on the choice page: many entries, one choice
function move(dx, dy) { // nearest control in that direction
  lastInput = 'keys'; const list = $$('[data-nav]', $('.ask:not([hidden])') || $('.pause:not([hidden])') || (open() ? about : ui)).filter(e => e.offsetParent && !e.disabled), cur = list.includes(document.activeElement) ? document.activeElement : $('.cell.on') || null
  if (!cur) return list[0]?.focus({ focusVisible: true }); if (document.activeElement !== cur) cur.focus({ focusVisible: true }); const c = cur.getBoundingClientRect(); let best, score = 1e9
  const group = cur.closest(GROUP), all = group && $$('[data-nav]', group), next = group && dx && all[all.indexOf(cur) + dx]; if (next) return next.dataset.f ? go(next.dataset.try, true) : next.focus({ focusVisible: true }) // inside a group Left and Right go one on; only here the arrows choose a robot
  for (const e of list) if (e !== cur && !group?.contains(e)) { const r = e.getBoundingClientRect(), x = dx ? (dx > 0 ? r.left - c.right : c.left - r.right) : Math.max(0, r.left - c.right, c.left - r.right), y = dy ? (dy > 0 ? r.top - c.bottom : c.top - r.bottom) : Math.max(0, r.top - c.bottom, c.top - r.bottom)
    if ((dx ? x : y) < -6) continue; const mid = dx ? Math.abs((r.top + r.bottom - c.top - c.bottom) / 2) : Math.abs((r.left + r.right - c.left - c.right) / 2), s = (dx ? x + y * 6 : y + x * 3) + mid * .25; if (s < score) { score = s; best = e } }
  const into = best?.closest(GROUP); if (into) best = $$('[data-nav]', into).find(chosen) || best // from outside always to what is chosen
  best?.focus({ focusVisible: true }); best?.scrollIntoView({ block: 'nearest' })
}
const ARROWS = { ArrowLeft: [-1, 0], ArrowRight: [1, 0], ArrowUp: [0, -1], ArrowDown: [0, 1] }
addEventListener('keydown', e => {
  if (!view || e.metaKey || e.ctrlKey || e.altKey) return; lastInput = 'keys'
  if (e.target.matches?.('input:not([type=range])') && !['Escape', 'ArrowUp', 'ArrowDown'].includes(e.code)) return // a name is being typed
  if (e.code === 'KeyM' && !e.repeat) { prefs.muted = !prefs.muted; save(); const b = $('[data-flip=muted]'); if (b) { b.setAttribute('aria-checked', prefs.muted); b.lastChild.textContent = prefs.muted ? 'On' : 'Off' } return void badge(prefs.muted ? 'Sound off' : 'Sound on') }
  if (view.key?.(e, route)) return
  if (e.code === 'KeyF' && !e.repeat) return void (document.fullscreenElement ? document.exitFullscreen() : root.requestFullscreen?.().catch(() => {}))
  if (e.code === 'Backquote') { prefs.fps = !prefs.fps; return save() }
  if (e.code === 'Escape' || e.code === 'Backspace') { const u = view.esc?.(route); if (u) { e.preventDefault(); go(u) } return }
  if (e.code === 'Enter' && route.name === 'home' && document.activeElement === document.body) return $('.cell.on').click()
  const d = ARROWS[e.code]; if (d && d[1] < 0 && route.name === 'home' && document.activeElement.closest('.foot')) { e.preventDefault(); return [...document.querySelectorAll('.third .cell')].at(-1)?.focus({ focusVisible: true }) } // up from the small links: back to the menu
  if (d && d[1] && open()) { e.preventDefault(); return about.scrollBy(0, d[1] * 90) }
  if (d && !(e.target.type === 'range' && d[0])) { e.preventDefault(); move(...d) }
})
addEventListener('keyup', e => { fight?.up(e); view?.up?.(e) }); addEventListener('blur', () => { fight?.release(); view?.blur?.(); rest() }); document.addEventListener('visibilitychange', () => document.hidden && rest())
function rest() { if (route?.net) return; /* online nothing waits */ if (view === views.fight && fight.phase === 'fight' && !route.sub) go(fightUrl(route, '/pause')) } // nobody looks: the fight waits
let held = {}
function gamepad() { const p = [...(navigator.getGamepads?.() || [])].find(Boolean), t = $('#pad'); if (t && t.textContent !== padText()) t.textContent = padText(); if (!p || !view) return
  const x = p.axes[0] || 0, y = p.axes[1] || 0, b = i => p.buttons[i]?.pressed, n = { l: b(14) || x < -.5, r: b(15) || x > .5, u: b(12) || y < -.5, d: b(13) || y > .5, ok: b(0), no: b(1), start: b(9) }, hit = k => n[k] && !held[k]
  if (view.pad) view.pad(b, n)
  else if (route.name === 'fight' && route.sub !== 'pause') { fight.pad((n.l ? 1 : 0) | (n.r ? 2 : 0) | (n.u ? 4 : 0) | (n.d ? 8 : 0) | (b(2) ? 16 : 0) | (b(0) ? 32 : 0) | (b(1) ? 64 : 0) | (b(5) ? 128 : 0) | (b(3) ? 256 : 0)); if (hit('start')) { const u = view.esc(route); if (u) go(u) } }
  else { if (hit('l')) move(-1, 0); if (hit('r')) move(1, 0); if (hit('u')) move(0, -1); if (hit('d')) move(0, 1); if (hit('ok') && !view.key?.({ code: 'Enter', key: 'Enter', preventDefault() {} }, route)) (document.activeElement.matches('[data-nav]') ? document.activeElement : $('.cell.on'))?.click(); if (hit('no') || hit('start') && route.name === 'fight') { const u = view.esc?.(route); if (u) go(u) } }
  held = n }

/* ---------- frame ---------- */
function resize() { W = innerWidth; H = innerHeight; type.W = W; stage.quality = prefs.quality === 'auto' ? 'high' : prefs.quality; stage.want = prefs.quality; if (!dark) stage.size(W, H); drawFont(); fight.frameNow(); if (view) { resizing = true; seam = null; try { view.show(route, false); edge() } finally { resizing = false } } wide.sync() }
function drawFont() { root.style.setProperty('--m', M() + 'px') }
let before = performance.now(), fpsN = 0, fpsT = 0
function frame(now) {
  requestAnimationFrame(frame); const dt = Math.min(.1, (now - before) / 1000); before = now; if (kb.hold || document.hidden) return; tick(dt)
  fpsN++; fpsT += dt; if (fpsT > .5) { if (prefs.fps) $('#fps').textContent = Math.round(fpsN / fpsT) + ' fps'; fpsN = fpsT = 0 }
}
function tick(dt) {
  clock += dt; gamepad(); fight.frame(dt); dt = Math.min(.05, dt); if (seam && seam.t < 1) { seam.t = Math.min(1, seam.t + dt / seam.time); seam.x = seam.from + (seam.to - seam.from) * ease(seam.t); drawSeam() }
  const lit = !dark && (stage.ready || view === views.moves); if (lit) animate(dt); view?.tick?.(dt); const busy = !type.still; type.frame(dt); if (home?.active) { if (busy && type.still) home.bindLetters(); home.advance(dt) } if (lit) stage.frame(dt) }
// Never two pictures at once: while the engine draws, the menus' canvas rests and gives its buffers back
let dark = false
function lights(on, view) {
  const c = $('#scene'); if (on) { if (dark) { dark = false; c.hidden = false; if (W) stage.size(W, H) } return }
  dark = true; const small = () => { if (!dark) return; c.hidden = true; stage.r.setPixelRatio(1); stage.r.setSize(2, 2, false); stage.key.shadow.map?.dispose(); stage.key.shadow.map = null; stage.own?.clear() }
  if (!T(1) || !view.animate) return small(); const x = seam ? seam.x : W / 2; view.animate({ clipPath: [`inset(0 ${W - x}px 0 ${x}px)`, 'inset(0)'] }, { duration: 620, easing: 'cubic-bezier(.2,.8,.1,1)' }).onfinish = small }
window.kb = { listeners: new Set(), get home() { return home }, get room() { return views.moves.room.live ? views.moves.room : null }, go, tick, ready: false, get route() { return route }, get dark() { return dark }, volume: k => prefs.muted ? 0 : prefs.master * (k ? prefs[k] : 100) / 1e4, // music, effects, voice
  get fight() { return fight }, get online() { return online }, get stage() { return stage }, prefs }
count(kb)

import('/audio/home/start.js').catch(e => console.warn('sound start', e)) // tries to sound at once; otherwise the first press starts everything (kb.awake, event kb-awake)
const tell = (n, d) => { for (const f of kb.listeners) guard(f, n, d) } // each on its own: one that fails stops neither the others nor the frame

/* ---------- start ---------- */
// The robot of the menus: loaded for the first page that shows it. The loading screen is the home screen without its robot.
let coming = null, told = null
const base = said => { if (said) told = said; if (!coming) { coming = begin(); coming.catch(() => { coming = null }) } return coming } // once, whoever asks first: a menu page, or Volt in the practice room
Object.defineProperty(base, 'on', { get: () => !!coming })
async function begin() {
  await stage.load(p => told?.(p))
  const q = new URLSearchParams(location.search), num = k => q.has(k) ? +q.get(k) : undefined
  home = stage.alive = new Home(stage, stage.moves, { calm, seed: num('seed'), step: num('step'), bus: tell }); home.type = type; home.fingers.buzz = ms => { if (prefs.buzz !== false && !document.hidden) try { navigator.vibrate?.(Math.round(ms)) } catch {} }; home.typeEl = $('#type'); home.test = { move: q.get('move'), mood: q.get('mood'), temper: q.get('temper'), sleep: q.has('sleep') || !q.has('seed') }
  import('./voice/page.js').then(m => m.connect({ home, prefs, opponent: () => last.p2 })).catch(e => console.warn('Volt has no voice today', e)) // v2/audio/voice/runtime
  import('/audio/home/home.js').then(m => m.connect({ home, kb })).catch(e => console.warn('no sound on the home page', e)) // v2/audio/home/runtime: clicks on Volt
  stage.own.ready = () => { for (const [slot, clip] of stage.own.swap()) if (actors[slot]?.clip === clip) actors[slot].f = STILL.frame[clip] } // the body goes on from the pose of its picture
}
async function menus() {
  const b = $('#boot'); b.hidden = false; ui.innerHTML = ''; if (view) { view.leave?.(route, { name: '' }); view = null } document.body.dataset.view = 'boot'; paint('a', star()); dress(star()); setSeam(W, 0); boot(0); let shown = 0
  try { await base(p => { if (p > shown && document.body.dataset.view === 'boot') boot(shown = p) }) } catch (e) { console.error(e); return sorry('Loading stopped', 'The game files did not arrive. Check your connection.') }
  resize(); render(); b.hidden = true; kb.ready = true
}
const boot = p => { W = type.W = innerWidth; H = innerHeight; drawFont(); const t = title($('#boot .third').getBoundingClientRect().top); type.set(t.lines.map(([text, x, y, w, cap]) => ({ id: 'home', text, x, y, w: w * (.34 + .66 * p), cap, ink: star().ink })), 0); $('#bootText').textContent = `Loading ${Math.round(p * 100)} %` }
function sorry(title, text) { type?.set([], 0); const b = $('#boot'); b.hidden = false; const h = document.createElement(about ? 'h2' : 'h1'), t = document.createElement('p'), r = document.createElement('button'); b.className = 'stop'; h.textContent = title; t.textContent = text; r.className = 'btn'; r.textContent = 'Try again'; r.onclick = () => location.reload(); b.replaceChildren(h, t, r); if (about && !/^\/legal/.test(location.pathname)) { if (!about.isConnected) ui.after(about); root.classList.remove('js'); root.classList.add('stopped') } /* no game: then at least the text about it */ r.focus() }
save()
document.fonts.load('900 100px Archivo').then(async () => {
  if (location.pathname.startsWith('/check/')) return import('/check.js').then(m => m.open()) // what the graphics card can do: a page of its own, without the game
  type = new TypeLayer($('#type')); paint('a', star()); dress(star()); root.style.setProperty('--seam', '100vw'); if (/^\/fight\/[^/]+\/[^/]+\/[^/]+(\/pause|\/lights)?$/.test(location.pathname)) $('#boot').hidden = true; else boot(0)
  try { stage = new Stage($('#scene')); stage.calm = () => prefs.calm; fight = new Ring({ go, resume, fightUrl, selectUrl: (r, sub) => same(r, sub && { sub }), resultUrl: (r, won, left, { hp, combo, off }) => r.net ? net.resultUrl(r, won, left, { hp, combo, off }) : fightUrl(r, '/result', `&won=${won}&left=${left}${hp ? '&hp=' + hp : ''}${combo > 1 ? '&combo=' + combo : ''}${off ? '&off=' + off : ''}`), calm, prefs, lights, began: () => { if (view === views.fight && route.sub === 'pause') view.show(route) }, route: () => route, size: () => [W, H], bus: (n, d) => tell(n, { source: 'fight', ...d }) }); wide = new Wide({ route: () => view && route, fight: () => fight, pause: rest }); fight.changed = () => wide.sync() } catch (e) { console.error(e); return sorry('This browser cannot show the game', 'Open Knockbots in a current version of Chrome, Edge or Safari and switch on hardware acceleration.') }
  try { await fight.load() } catch (e) { console.error(e); return sorry('Loading stopped', 'The game files did not arrive. Check your connection.') }
  if (/^\/online\/fight\/[a-f0-9]{32}$/.test(location.pathname) && online.code && fight.host.supported) online.connect() // reloaded in a fight: the other one waits only a few seconds, so first the connection, then the robot of the menus
  import('./voice/fight.js').then(m => m.createFightVoice({ kb, prefs })).then(v => { fight.voice = v }).catch(e => console.warn('Volt says nothing in fights today', e)) // v2/audio/voice/runtime
  resize(); render(); addEventListener('resize', resize); requestAnimationFrame(frame); if (stage.ready || view) { kb.ready = true; $('#boot').hidden = true }
})
