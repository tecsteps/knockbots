// Store only game controls and combat events. No network or raw keyboard data.
const fightLog = (() => {
  const key = 'knockbots.fights.v1'
  const history = []
  const offline = location.protocol === 'file:'
  let current, lastInput, pending
  try {
    const saved = offline && JSON.parse(localStorage.getItem(key))
    if (Array.isArray(saved)) history.push(...saved.slice(-20))
  } catch {}
  function begin(seed) {
    lastInput = -1
    pending = [null, null]
    current = {
      build: window.knockbotsBuild || 'dev', seed, stage, diff, fighters: [...picks],
      names: picks.map(i => roster[i][0]), difficulty: names[diff + 1],
      ticks: 0, inputs: [], attacks: [],
    }
  }
  function record(bits) {
    if (!current) return
    const t = current.ticks++
    if (bits !== lastInput) current.inputs.push([t, bits])
    lastInput = bits
    for (let i = 0; i < 2; i++) {
      const actor = i ? cpu : p
      const action = actor[4]
      const prev = pending[i]
      // A late Back input upgrades the same kick during startup.
      if (prev?.action === 6 && action === 27 && actor[5] <= 3) prev.action = action
      if (prev && prev.action !== action && !(eventId !== g[3] && g[7] === i)) {
        prev.result = action === 11 || action === 12 || action === 30 ? 'interrupted' : 'miss'
        pending[i] = null
      }
      if (!pending[i] && (action >= 5 && action <= 10 || action === 15 || action === 16 || (action >= 26 && action <= 29))
          && (actor[5] === 0 || (action === 10 || action === 26) && actor[5] <= 8)) {
        const attack = {t, side:i, action, range: +Math.abs(p[0]-cpu[0]).toFixed(3)}
        current.attacks.push(attack)
        pending[i] = attack
      }
      const move = pending[i]
      if (!move) continue
      if (actor[5] === 5 && (action === 5 || action === 8)) {
        move.contactRange = +Math.abs(p[0]-cpu[0]).toFixed(3)
        move.targetAction = (i ? p : cpu)[4]
      }
      if (eventId !== g[3] && g[7] === i) {
        move.result = g[6] === 1 ? 'blocked' : 'hit'
        move.contact = t
        move.hp = [p[3], cpu[3]]
        pending[i] = null
      }
    }
    if (g[2]) save()
  }
  function save() {
    if (!current || !current.ticks) return
    current.outcome = ['unfinished','win','loss','draw'][g[2]]
    current.hp = [p[3], cpu[3]]
    current.wear = Array.from(g.subarray(55,61))
    history.push(current)
    current = null
    if (history.length > 20) history.shift()
    try { if (offline) localStorage.setItem(key, JSON.stringify(history)) } catch {}
  }
  function download() {
    if (!history.length) return alert('No fights recorded yet. Play a match first.')
    const link = document.createElement('a')
    link.href = URL.createObjectURL(new Blob([JSON.stringify({hz:60, fights:history})], {type:'application/json'}))
    link.download = 'knockbots-fights.json'
    link.click()
    setTimeout(() => URL.revokeObjectURL(link.href), 5000)
  }
  addEventListener('pagehide', e => { if (!e.persisted) save() })
  return {begin, record, save, download}
})()
