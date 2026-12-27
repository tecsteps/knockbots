// The pages of online play. Every step has its address:
//   /online                     name or recovery code; signed in: rating, ranked fight, private fight, open fights, top 100
//   /online/code                sign in with a recovery code            /online/profile, /online/profile/delete   code, sign out, delete
//   /online/ranked, /friend     robot and arena (?robot= &arena=)       /online/waiting/<id>   listed, or the link for a friend
//   /online/join/<id>           an open fight                           /online/invite/<id>    the link that a friend has sent
//   /online/fight/<id>          the fight; /leave asks, /lights warns of the strobe, /result
import { FIGHTERS, ARENAS, MODES, by, ground } from '../data.js'
const $ = (s, r = document) => r.querySelector(s), ID = /^[a-f0-9]{32}$/, NAME = /^[a-zA-Z0-9][a-zA-Z0-9 _-]{1,15}$/, stageOf = r => ARENAS.indexOf(r.arena)
const COPY = '<svg viewBox="0 0 20 20" aria-hidden="true"><path d="M7 7V3h10v10h-4M3 7h10v10H3z"/></svg>'

// address -> what is asked for. o: the connection, last: the choice of the last solo fight
export function parse(s, q, r, o, last) {
  r.name = 'online'; r.page = s[1] || 'home'; r.id = ID.test(s[2]) ? s[2] : null; const want = o.store.get('online') || last; r.robot = by(FIGHTERS, q.get('robot') || want.robot || last.p1); r.arena = by(ARENAS, q.get('arena') || want.arena || last.arena); r.public = q.get('listed') !== '0'
  if (r.page === 'fight') {
    if (!r.id) return { redirect: '/online' }
    if (s[3] === 'result') { const robot = k => FIGHTERS.find(f => f.id === q.get(k)), n = (k, a, b) => Math.max(a, Math.min(b, parseInt(q.get(k)) || 0)), p1 = robot('you'), p2 = robot('them'); if (!p1 || !p2) return { redirect: '/online' }
      return Object.assign(r, { name: 'result', online: true, p1, p2, parts: MODES[0], level: { id: 'online', name: NAME.test(q.get('foe') || '') ? q.get('foe') : 'Opponent' }, won: ['1', '2', 'draw'].includes(q.get('won')) ? q.get('won') : 'draw', left: n('left', 0, 90), hp: n('hp', 0, 100), combo: n('combo', 0, 99), off: n('off', 0, 6), rating: n('rating', 0, 9999), change: n('change', -99, 99), forfeit: q.get('forfeit') === '1' }) }
    const m = o.match; if (m?.id !== r.id || m.result && !m.showing) return m?.result || o.state === 'in' && !o.playing ? { redirect: '/online' } : Object.assign(r, { page: 'return' })
    r.sub = { leave: 'pause', lights: 'lights' }[s[3]] || null; return Object.assign(r, { name: 'fight', net: m, p1: FIGHTERS[m.fighters[m.me]], p2: FIGHTERS[m.fighters[m.foe]], arena: ARENAS[m.stage], parts: MODES[0], level: { id: 'online', name: m.names[m.foe] }, step: 0, pick: 0 })
  }
  if (r.page === 'profile') { r.ask = s[2] === 'delete'; return r }
  if (['join', 'invite', 'waiting'].includes(r.page) ? !r.id : !['home', 'code', 'ranked', 'friend'].includes(r.page)) return { redirect: '/online' }
  return r
}
export const BETA = ' <i class="beta">Beta</i>' // online play is new: the mark in the menu and in the headings
export const fightUrl = (r, sub = '', more = '') => `/online/fight/${r.net.id}${sub.replace('/pause', '/leave').replace('/arena', '/leave')}${more.includes('upright') || r.q?.get('upright') ? '?upright=1' : ''}`
export const resultUrl = (r, won, left, { hp, combo, off } = {}, m = r.net.result) => `/online/fight/${r.net.id}/result?you=${r.p1.id}&them=${r.p2.id}&foe=${encodeURIComponent(r.level.name)}&won=${won}&left=${left}${hp ? '&hp=' + hp : ''}${combo > 1 ? '&combo=' + combo : ''}${off ? '&off=' + off : ''}${m ? `&rating=${m.elo}&change=${m.change}` : ''}${m?.forfeit ? '&forfeit=1' : ''}`

export function pages(page) { // page: { o, go, back, sheet, mark, keys(), T, want(robot, arena) }
  const { o, go, back, mark } = page; let shown = '', body = '', asked = '', copied = 0
  const url = (r, p, x = {}) => { const robot = x.robot || r.robot.id, arena = x.arena || r.arena.id; return `/online/${p}?robot=${robot}${/ranked|friend/.test(p) ? '&arena=' + arena : ''}` }
  const face = (f, small) => `<i class="face${small ? ' small' : ''}" style="--c:${ground(f)}"><img alt="" src="/assets/faces/${f.id}.webp"></i>`
  const problem = () => { const p = o.problem?.message || ''; return `<p class="problem" role="alert"${p ? '' : ' hidden'}>${p}</p>` }
  const notice = () => o.notice ? `<p class="notice" role="status">${o.notice}</p>` : ''
  const invite = id => `${location.origin}/online/invite/${id}`
  // the state of the connection decides, before the address does
  const gate = r => !page.supported() ? 'gpu' : o.state === 'elsewhere' ? 'elsewhere' : o.state === 'in' ? null : o.state === 'connecting' ? 'wait' : o.state === 'lost' ? 'lost' : o.code ? 'wait' : r.page === 'code' ? 'code' : 'sign'
  const SHEETS = {
    gpu: () => `<h1>Play online${BETA}</h1><p>This browser cannot show the fights. They need WebGPU: open Knockbots in a current Chrome, Edge or Safari with hardware acceleration switched on.</p><div class="acts2"><a class="btn" data-nav href="/practice/volt/jab">Practice with Volt</a><a class="btn second" data-nav href="/">Home</a></div>`,
    wait: r => `<h1>Play online${BETA}</h1><p role="status">${r.page === 'return' ? 'Going back into your fight.' : 'Connecting.'}</p>`,
    lost: r => `<h1>Play online${BETA}</h1>${problem()}<div class="acts2"><button class="btn" data-nav data-do="again">${o.problem?.code === 'old' ? 'Reload the page' : 'Try again'}</button><a class="btn second" data-nav href="/">Home</a></div>`,
    elsewhere: () => `<h1>Play online${BETA}</h1>${problem()}<div class="acts2"><button class="btn" data-nav data-do="again">Play here</button><a class="btn second" data-nav href="/">Home</a></div>`,
    sign: r => `<h1>${/invite|join/.test(r.page) ? 'A fight is waiting' : 'Play online'}${BETA}</h1>${notice()}<p>Choose a player name. Everybody who plays online can see it, so do not use your real name.</p>
      <form data-form="name"><label><b>Player name</b><input name="who" data-nav maxlength="16" autocomplete="off" autocapitalize="words" spellcheck="false" enterkeyhint="go" required></label>${problem()}<div class="acts2"><button class="btn" data-nav>Play</button><a class="link" data-nav href="/online/code${/invite|join/.test(r.page) ? '?to=' + r.page + '/' + r.id : ''}">I have a recovery code</a></div></form>`,
    code: () => `<h1>Recovery code</h1><p>With the code of your profile you get your name and rating back on this device.</p>
      <form data-form="code"><label><b>Recovery code</b><input name="who" data-nav maxlength="40" autocomplete="off" autocapitalize="off" spellcheck="false" enterkeyhint="go" required></label>${problem()}<div class="acts2"><button class="btn" data-nav>Sign in</button><a class="link" data-nav href="/online">New player name</a></div></form>`,
    home: r => `<h1>Play online${BETA}</h1><div class="me"><b>${o.me.name}</b><span>Rating ${o.me.elo}</span><a class="link" data-nav href="/online/profile">Profile</a></div>${o.stored === false ? '<p class="notice">This browser does not keep your profile. Note the recovery code under Profile.</p>' : ''}${notice()}${problem()}
      <div class="duo"><section><div class="acts2 start2"><a class="btn" data-nav href="${url(r, 'ranked')}">Ranked fight</a><a class="btn second" data-nav href="${url(r, 'friend')}">Fight a friend</a></div>
      <h2>Open fights</h2>${o.rooms.length ? `<ul class="rooms">${o.rooms.map(x => { const f = FIGHTERS[x.fighter]; return `<li>${face(f, true)}<span><b>${x.name}</b><small>Rating ${x.elo}. ${f.name}, ${ARENAS[x.stage].name}</small></span><a class="btn small" data-nav href="${url(r, 'join/' + x.id)}" aria-label="Fight ${x.name}">Fight</a></li>` }).join('')}</ul>` : '<p class="none">Nobody is waiting right now. Start a ranked fight and you will be listed here.</p>'}</section>
      <section class="top"><h2>Top 100</h2>${o.board.length ? `<table><thead><tr><th>#</th><th>Name</th><th>Won</th><th>Rating</th></tr></thead><tbody>${o.board.map((x, i) => `<tr${x.name === o.me.name ? ' class="mine"' : ''}><td>${i + 1}</td><td>${x.name}</td><td>${x.wins} of ${x.played}</td><td>${x.elo}</td></tr>`).join('')}</tbody></table>` : '<p class="none">No ranked fight has been played yet.</p>'}</section></div>`,
    choose: r => { const join = /join|invite/.test(r.page), x = join && o.rooms_.get(r.id); if (join && x === undefined) return `<h1>A fight is waiting${BETA}</h1><p role="status">Looking for it.</p>`
      if (join && !x) return `<h1>This fight is not open</h1><p>${r.page === 'invite' ? 'Your friend is not waiting any more, or somebody else was faster. Ask for a new link, or try again when your friend is back on the waiting page.' : 'Somebody else was faster, or it was closed.'}</p>${problem()}<div class="acts2"><button class="btn" data-nav data-do="peek">Try again</button><a class="btn second" data-nav href="/online">Lobby</a></div>`
      return `<h1>${join ? `Fight ${x.name}` : r.page === 'ranked' ? 'Ranked fight' : 'Fight a friend'}</h1><p>${join ? `${x.name} has a rating of ${x.elo} and fights with ${FIGHTERS[x.fighter].name} in ${ARENAS[x.stage].name}. ${x.public ? 'The result changes your rating.' : 'Your rating does not change.'}` : r.page === 'ranked' ? 'Everybody in the lobby can take this fight. The result changes your rating.' : 'You get a link for your friend. Your rating does not change.'}</p>
      <h2 id="q1">Your robot</h2><div class="picks" role="radiogroup" aria-labelledby="q1">${FIGHTERS.map(f => `<a role="radio" data-nav data-swap aria-checked="${f === r.robot}" class="${f === r.robot ? 'on' : ''}" href="${url(r, r.page + (r.id ? '/' + r.id : ''), { robot: f.id })}" style="--c:${ground(f)};--k:${f.ink}"><img alt="" src="/assets/faces/${f.id}.webp"><b>${f.name}</b></a>`).join('')}</div>
      ${join ? '' : `<h2 id="q2">Arena</h2><div class="picks places" role="radiogroup" aria-labelledby="q2">${ARENAS.map(a => `<a role="radio" data-nav data-swap aria-checked="${a === r.arena}" class="${a === r.arena ? 'on' : ''}" href="${url(r, r.page, { arena: a.id })}"><img alt="" src="/assets/thumb_${a.id}.webp"><b>${a.name}</b></a>`).join('')}</div>`}
      ${problem()}<div class="acts2 stay"><button class="btn" data-nav data-do="${join ? 'join' : 'create'}">${join ? 'Fight' : r.page === 'ranked' ? 'Look for an opponent' : 'Make the link'}</button><a class="btn second" data-nav href="/online">Lobby</a></div>` },
    waiting: r => { const w = o.room, link = invite(r.id); return `<h1>${r.public ? 'Waiting for an opponent' : 'Waiting for your friend'}</h1><div class="pair">${face(r.robot)}<span><b>${r.robot.name}</b><small>${r.arena.name}</small></span></div>
      ${r.public ? '<p>Your fight is in the list of the lobby. It starts by itself as soon as somebody takes it. Keep this page open.</p>' : `<p>Send this link to your friend. The fight starts by itself as soon as your friend has chosen a robot. Keep this page open.</p><label class="copy"><b>Link for your friend</b><input readonly data-nav value="${link}"></label>`}
      ${w ? '' : '<p role="status">Connecting.</p>'}${problem()}<div class="acts2">${r.public ? '' : `<button class="btn" data-nav data-do="copy">${COPY}<span>${copied > performance.now() ? 'Copied' : 'Copy the link'}</span></button>${navigator.share && matchMedia('(pointer: coarse)').matches ? '<button class="btn second" data-nav data-do="share">Send</button>' : ''}`}<a class="btn second" data-nav href="/online">Cancel</a></div>` },
    profile: r => r.ask ? `<h1>Delete this profile?</h1><p>${o.me.name}, the rating of ${o.me.elo} and the place in the top 100 are gone for good.</p><div class="acts2"><button class="btn danger" data-nav data-do="delete">Delete profile</button><a class="btn second" data-nav href="/online/profile">Keep it</a></div>`
      : `<h1>Profile</h1><div class="me"><b>${o.me.name}</b><span>Rating ${o.me.elo}</span></div><p>The recovery code is the only way back to this profile, on another device or when the data of this browser is cleared. Whoever has it can play under your name.</p><label class="copy"><b>Recovery code</b><input readonly data-nav value="${o.code}"></label>
      <div class="acts2"><button class="btn" data-nav data-do="copy">${COPY}<span>${copied > performance.now() ? 'Copied' : 'Copy the code'}</span></button><button class="btn second" data-nav data-do="out">Sign out</button><a class="link" data-nav href="/online/profile/delete">Delete profile</a></div><p class="none">Signing out does not delete the profile. Copy the code first.</p>`,
  }
  const which = r => gate(r) || ({ home: 'home', code: 'home', return: 'wait', ranked: 'choose', friend: 'choose', join: 'choose', invite: 'choose', waiting: 'waiting', profile: 'profile' })[r.page]
  const V = {
    title: r => ({ home: 'Play online', code: 'Recovery code', ranked: 'Ranked fight', friend: 'Fight a friend', join: 'Fight', invite: 'Invitation', waiting: 'Waiting for an opponent', profile: 'Profile', return: 'Back into the fight' })[r.page],
    html: () => `${back('/')}<section class="sheet online"></section>`,
    enter() { shown = body = asked = ''; o.asking = false },
    show(r, fresh) {
      if (page.supported()) if (o.state === 'off' && o.code || o.state === 'lost' && fresh && o.problem?.code !== 'old' || o.state === 'elsewhere' && fresh) o.connect()
      o.asking = r.page === 'code'; if (o.state === 'in' && (r.page === 'code' || r.page === 'return' && !o.playing)) { const to = /^(invite|join)\/[a-f0-9]{32}$/.exec(r.q.get('to') || ''); return go(to ? '/online/' + to[0] : '/online', true) }
      if (o.playing) return go(`/online/fight/${o.playing.id}`, true)
      if (o.state === 'in') { // what this address needs from the server
        if (o.room && (r.page !== 'waiting' || o.room.id !== r.id)) { o.send({ type: 'leave' }); o.room = null }
        if (r.page === 'waiting' && o.room?.id !== r.id && asked !== 'w' + r.id) { asked = 'w' + r.id; o.send({ type: 'create', id: r.id, public: r.public, fighter: FIGHTERS.indexOf(r.robot), stage: stageOf(r) }) } // after a reload or a lost connection: the same fight is opened again
        if (/join|invite/.test(r.page) && asked !== r.id) { asked = r.id; o.rooms_.delete(r.id); o.send({ type: 'peek', id: r.id }) }
        if (/ranked|friend|join|invite|waiting/.test(r.page)) { const x = o.rooms_.get(r.id); page.want(r.robot, x ? FIGHTERS[x.fighter] : null, x ? ARENAS[x.stage] : r.arena); o.store.set('online', { robot: r.robot.id, arena: r.arena.id }) }
        if (r.page === 'home' && !fresh && shown && !/^home/.test(shown)) o.send({ type: 'list' })
      }
      const w = which(r), key = [w, r.page, r.id, r.ask].join(), html = `<div class="body">${SHEETS[w](r)}</div>`, sheet = $('.sheet.online'); if (!sheet) return
      if (html !== body) { // only when something has changed; what is being typed and the focus stay
        const at = document.activeElement, mine = sheet.contains(at), was = mine && (at.getAttribute('href') || at.dataset.do || at.name), typed = $('input[name=who]', sheet)?.value, top = $('.body', sheet)?.scrollTop, side = $('.top', sheet)?.scrollTop; sheet.innerHTML = body = html; sheet.classList.toggle('broad', w === 'home'); const same = key === shown
        if (same && typed) { const i = $('input[name=who]', sheet); if (i) i.value = typed } if (same) { $('.body', sheet).scrollTop = top || 0; if ($('.top', sheet)) $('.top', sheet).scrollTop = side || 0 }
        const again = same && was && [...sheet.querySelectorAll('[data-nav]')].find(e => (e.getAttribute('href') || e.dataset.do || e.name) === was); if (again) again.focus({ preventScroll: true, focusVisible: page.keys() }); else if (!same) mark($('input[name=who]', sheet) && matchMedia('(pointer: coarse)').matches ? null : $('.picks .on', sheet) || $('.btn', sheet) || $('[data-nav]', sheet), true)
      }
      const moved = key !== shown; shown = key; page.sheet('ONLINE', fresh || moved)
    },
    refresh(r) { if ($('.sheet.online')) V.show(r, false) },
    submit(form, r) {
      const v = form.elements.who.value.trim(), code = form.dataset.form === 'code'; o.notice = null
      if (code) { const c = v.toLowerCase().replace(/[^a-f0-9]/g, ''); if (c.length !== 32) { o.problem = { code: 'code', message: 'This is not a recovery code. It has 32 letters and numbers.' }; return V.refresh(r) } return o.connect({ code: c }) }
      if (!NAME.test(v)) { o.problem = { code: 'name', message: 'Use 2 to 16 letters, numbers, spaces, dashes or underscores.' }; return V.refresh(r) } o.connect({ name: v })
    },
    click(a, e, r) {
      const d = a.dataset.do; if (a.dataset.swap !== undefined) { go(a.getAttribute('href'), true); return true } if (!d) { o.problem = o.state === 'in' || o.state === 'off' ? null : o.problem; o.notice = null; return false }
      if (d === 'again') { if (o.problem?.code === 'old') location.reload(); else { o.state = 'off'; o.connect() } }
      if (d === 'create') { const id = crypto.randomUUID().replaceAll('-', ''); o.problem = null; go(`/online/waiting/${id}?robot=${r.robot.id}&arena=${r.arena.id}${r.page === 'friend' ? '&listed=0' : ''}`) }
      if (d === 'join') { o.problem = null; o.send({ type: 'join', id: r.id, fighter: FIGHTERS.indexOf(r.robot) }) }
      if (d === 'peek') { o.problem = null; asked = ''; V.refresh(r) }
      if (d === 'copy') { const i = $('.copy input'); navigator.clipboard?.writeText(i.value).then(() => { copied = performance.now() + 2500; V.refresh(r); setTimeout(() => V.refresh(r), 2600) }, () => i.select()) }
      if (d === 'share') navigator.share({ title: 'Knockbots', text: 'Fight me in Knockbots', url: $('.copy input').value }).catch(() => {})
      if (d === 'out') { o.forget(); go('/online') }
      if (d === 'delete') { o.send({ type: 'delete' }); go('/online', true) }
      return true
    },
    news(what, r) { // what === 'error': a room that was gone in the moment of joining
      if (what === 'error' && o.problem?.code === 'room') { o.rooms_.set(r.id, null); o.problem = null } if (what === 'error' && o.problem?.code === 'wait') setTimeout(() => { asked = ''; o.problem = null; V.refresh(r) }, 1100); if (what === 'state' && o.state !== 'in') asked = ''; V.refresh(r)
    },
    leave(r, next) { if (next.name === 'fight' || next.name === 'result' || o.playing) return; if (o.room) { o.send({ type: 'leave' }); o.room = null } o.rest() },
    esc: r => r.page === 'home' || gate(r) && r.page !== 'code' ? '/' : r.ask ? '/online/profile' : '/online',
  }
  return V
}
