// The choice page, /solo/<you>/<them>/<arena>: first your robot, then the opponent, then Start fight. Nobody has to find a button for the opponent: as soon as a robot is chosen the page goes on by itself.
// Every step has its address: (nothing) your robot, ?pick=opponent, ?pick=ready both are chosen. Each half of the picture is one big link back to its own step; the half whose turn it is shoves its robot instead.
// Left and Right in the row try robots on without going on (data-try), a click, a tap or Enter chooses and goes on (href).
import { FIGHTERS, LEVELS, MODES, ground } from '../data.js'
const $ = (s, r = document) => r.querySelector(s), $$ = (s, r = document) => [...r.querySelectorAll(s)]
const DOWN = '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M12 3v17M5 13l7 7 7-7"/></svg>'
export const STEP = ['', 'opponent', 'ready'] // ?pick=
// page: what main.js lends: { go, same, fightUrl, remember, versus, mark, move, back, keys, T, calm, stage, cast, size }
export function choose(page) {
  const { go, same, fightUrl, mark, T } = page, turn = r => r.step === 2 ? -1 : r.step // whose turn: 0 you, 1 the opponent, -1 nobody
  let life = null, r0 = null // the living part comes later and may stay away (pick/life.js)
  const tell = (n, d) => { try { life?.[n]?.(d) } catch (e) { console.warn('choice page:', e); life = null } }
  const V = {
    title: r => r.step === 2 ? `${r.p1.name} against ${r.p2.name}` : r.step ? 'Choose your opponent' : 'Choose your robot',
    html: () => `<h1 class="sr" id="turn"></h1><p class="sr" role="status" id="told"></p>
      ${page.back('/')}
      ${[0, 1].map(i => `<a class="seat ${'lr'[i]} who" data-nav data-side="${i}" data-act="side" draggable="false"><small>${['You', 'Opponent'][i]}</small><span class="tab"><b></b>${DOWN}</span></a><section class="info ${'lr'[i]}" data-info="p${i + 1}"></section>`).join('')}
      <div class="roster" role="listbox">${FIGHTERS.map(f => `<a role="option" class="chip" data-nav data-f="${f.id}" draggable="false" style="--c:${ground(f)};--k:${f.ink}"><img alt="" draggable="false" src="/assets/faces/${f.id}.webp"><b>${f.name}</b><i></i></a>`).join('')}</div>
      <p class="how"></p><div class="set"><a class="arena" data-nav data-act="arena"><span class="pic"></span><span class="t"><small>Arena</small><b></b></span></a>
      <div class="level" role="radiogroup" aria-label="Difficulty"><small>Difficulty</small>${LEVELS.map(l => `<a role="radio" data-nav data-level="${l.id}">${l.name}</a>`).join('')}</div>
      <div class="level mode" role="radiogroup" aria-label="Damage" aria-describedby="does"><small>Damage <span id="does"></span></small>${MODES.map(m => `<a role="radio" data-nav data-parts="${m.id}">${m.name}</a>`).join('')}</div>
      <a class="start" data-nav data-act="start"><b>Start fight</b><kbd class="hint">Enter</kbd></a></div><a class="trial l" data-nav data-trial="0"></a>`,
    enter() { V.was = null },
    show(r, fresh) {
      page.remember(r); r0 = r; const ui = $('#ui'), pair = [r.p1, r.p2], on = turn(r), t = T(fresh ? .9 : .6), was = V.was
      ui.dataset.turn = ['you', 'them', 'ready'][r.step]
      page.versus(r, $('.roster').getBoundingClientRect().top, on, t, fresh)
      // words
      $('#turn').textContent = V.title(r)
      if (!was || was.step !== r.step || was.pair.some((f, i) => f !== pair[i])) $('#told').textContent = fresh ? '' : `${r.step === 2 ? 'Ready.' : V.title(r) + '.'} You: ${r.p1.name}. Opponent: ${r.p2.name}.`
      pair.forEach((f, i) => { const e = $(`[data-info=p${i + 1}]`); if (e.dataset.k === f.id) return; e.dataset.k = f.id
        e.innerHTML = `<b>${f.style}</b><p class="story">${f.story}</p><p class="motto">${f.line}</p>`; if (T(1)) e.animate({ opacity: [0, 1], transform: ['translateY(14px)', 'none'] }, { duration: 340, easing: 'cubic-bezier(.2,.8,.1,1)', delay: 60, fill: 'backwards' }) })
      $$('[data-trial]').forEach((e, i) => { e.href = `/practice/${pair[i].id}/jab`; e.textContent = `Practice with ${pair[i].name}` })
      $('.how').textContent = pair[r.pick].line // phones: the line of the robot that is being chosen
      $$('.who').forEach((e, i) => { const mine = i === on; e.href = same(r, { pick: i }); e.classList.toggle('on', mine); $('.tab b', e).textContent = mine ? ['Choose your robot', 'Choose your opponent'][i] : ['Change robot', 'Change opponent'][i]; e.setAttribute('aria-label', mine ? `${$('.tab b', e).textContent}. Now ${pair[i].name}` : `${$('.tab b', e).textContent}, now ${pair[i].name}`); mine ? e.setAttribute('aria-current', 'step') : e.removeAttribute('aria-current') })
      $('.roster').setAttribute('aria-label', r.pick ? 'Opponents' : 'Your robot')
      $$('.chip').forEach((e, i) => { const f = FIGHTERS[i], mine = f === r.p1 ? f === r.p2 ? 'Both' : 'You' : f === r.p2 ? 'Opponent' : '', cur = f === pair[r.pick], side = r.pick ? 'p2' : 'p1'
        e.href = same(r, { [side]: f.id, pick: r.pick + 1 }); e.dataset.try = same(r, { [side]: f.id }); e.lastChild.textContent = mine; e.className = 'chip' + (mine ? ' held' : '') + (cur ? ' cur' : ''); e.setAttribute('aria-selected', cur); e.setAttribute('aria-label', f.name + (mine ? ', ' + { You: 'your robot', Opponent: 'your opponent', Both: 'on both sides' }[mine] : '')) })
      const cur = $('.chip.cur'); if (!fresh && document.activeElement.dataset.f && document.activeElement !== cur) mark(cur, page.keys())
      const ar = $('.arena'); ar.href = same(r, { sub: '/arena' }); $('b', ar).textContent = r.arena.name; $('.pic', ar).style.cssText = r.arena.ready ? `background-image:url(${r.arena.pic || '/assets/plate_low.webp'})` : `background:linear-gradient(90deg,${r.arena.a} 62%,${r.arena.b} 62%)`
      $$('[data-level]').forEach(e => { const on = e.dataset.level === r.level.id; e.href = same(r, { level: e.dataset.level }); e.classList.toggle('on', on); e.setAttribute('aria-checked', on) })
      $('#does').textContent = r.parts.does; $$('[data-parts]').forEach(e => { const on = e.dataset.parts === r.parts.id; e.href = same(r, { parts: e.dataset.parts }); e.classList.toggle('on', on); e.setAttribute('aria-checked', on) })
      V.stops(); $('.start').href = fightUrl(r); if (fresh) mark(cur, true); V.was = { pair, step: r.step }
      if (page.stage().ready) { const news = { r, fresh, pair, was: was?.pair, on, stepped: !was || was.step !== r.step }; life ? tell('show', news) : V.wake(news) }
    },
    wake(news) { V.late = news; if (V.coming) return; V.coming = import('./life.js').then(async m => { life = await m.alive({ ...page, route: () => r0, here: () => !!$('.roster') }); if ($('.roster')) tell('show', { ...V.late, fresh: true, was: null }) }).catch(e => console.warn('the robots stand still today', e)) },
    // Robots, difficulty and damage are one stop of the Tab key each: the chosen one, or the one that has the focus
    stops() { $$('.roster,.level').forEach(g => { const all = $$('[data-nav]', g), stop = all.find(e => e === document.activeElement) || all.find(e => e.matches('.cur,.on')); all.forEach(e => { e.tabIndex = e === stop ? 0 : -1 }) }) },
    focus(el) { V.stops(); tell('focus', el) }, // the focus alone never chooses a robot, only Left and Right in the row do (main.js, move), a click or Enter
    // The choice goes into this step's address, then the next step gets its own: Back always leads one step back, with the robot that was chosen
    pick(id, r) { const side = r.pick ? 'p2' : 'p1', here = same(r, { [side]: id }); history.replaceState(history.state, '', here); go(same(r, { [side]: id, pick: r.pick + 1 }), r.step === 2, r.step === 2); tell('chosen', { id, side: r.pick }) },
    next(r) { V.pick((r.pick ? r.p2 : r.p1).id, r); mark(r.pick ? $('.start') : $('.chip.cur'), true) },
    click(a, e, r) {
      if (a.dataset.f) { V.pick(a.dataset.f, r); if (r.pick) mark($('.start'), true); return true }
      if (a.dataset.act === 'side') { const i = +a.dataset.side; if (i === turn(r)) { if (e.detail) tell('poke', { side: i, e }); else mark($('.chip.cur'), true) } else { go(a.getAttribute('href')); if (!e.detail) mark($('.chip.cur'), true) } return true }
    },
    key(e, r) { const k = e.code, at = document.activeElement
      if (k === 'KeyQ' || k === 'KeyE') { go(same(r, { sub: '/arena' })); return true }
      if (k === 'KeyD') { go(same(r, { level: LEVELS[(LEVELS.indexOf(r.level) + 1) % 4].id }), true); return true }
      if (k === 'KeyB') { go(same(r, { parts: MODES[1 - MODES.indexOf(r.parts)].id }), true); return true }
      if (k === 'Space' && at.matches('[role=radio],[role=option],.who')) { e.preventDefault(); if (at.dataset.f) V.next(r); else at.click(); return true }
      if (k === 'Enter' && at.dataset.f) { e.preventDefault(); if (!e.repeat) V.next(r); return true } },
    tick(dt) { tell('tick', dt) },
    leave(r, next) { delete $('#ui').dataset.turn; tell('leave', next) },
    esc: r => r.step ? same(r, { pick: r.step - 1 }) : '/',
  }
  return V
}
