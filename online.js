// Both browsers replay the same ordered input pairs. Only the server scores a round.
const multiplayer = (() => {
  const ui = Object.fromEntries([...lobby.querySelectorAll('[id]')].map((e) => [e.id, e]))
  const key = 'knockbots.guest.v1'
  let ws, guest, invite, lastKeys, saved
  try {
    saved = localStorage.getItem(key)
  } catch {}
  const send = (msg) => {
    if (ws?.readyState === 1) ws.send(JSON.stringify(msg))
  }
  const status = (text) => (ui.netStatus.textContent = text)
  const screen = (view) => {
    for (const id of ['profileForm', 'recoverForm', 'netHome', 'waitingRoom', 'reconnect'])
      ui[id].hidden = id !== view && !(view === 'profileForm' && id === 'recoverForm')
    lobby.scrollTop = 0
  }
  async function login(data) {
    const socket = ws
    const version =
      window.combatVersion ||
      Array.from(
        new Uint8Array(
          await crypto.subtle.digest(
            'SHA-256',
            Uint8Array.from(atob(binary), (c) => c.charCodeAt(0)),
          ),
        ).slice(0, 8),
        (n) => n.toString(16).padStart(2, '0'),
      ).join('')
    if (ws === socket) send({ type: 'hello', version, ...data })
  }
  const home = () => {
    screen('netHome')
    ui.identity.textContent = guest.name + ' · ' + guest.elo + ' Elo'
    ui.acceptRoom.hidden = !invite
    ui.secret.open = false
    status(saved ? '' : 'Browser storage unavailable. Save your recovery code before leaving.')
  }
  function list(m) {
    guest.elo = m.elo
    ui.identity.textContent = guest.name + ' · ' + m.elo + ' Elo'
    ui.netRooms.replaceChildren()
    if (!m.rooms.length) ui.netRooms.textContent = 'No open fights. Host one to be first.'
    for (const r of m.rooms) {
      const row = document.createElement('div')
      row.className = 'netRow'
      row.textContent = r.name + ' · ' + r.elo + ' Elo · ' + roster[r.fighter][0] + ' / ' + stages[r.stage][0]
      const b = document.createElement('button')
      b.textContent = 'Join'
      b.onclick = () => join(r.id, true)
      row.append(b)
      ui.netRooms.append(row)
    }
    ui.netBoard.replaceChildren()
    m.board.forEach((v, i) => {
      const row = ui.netBoard.insertRow()
      for (const field of [i + 1, v.name, v.wins, v.played, v.elo]) row.insertCell().textContent = field
    })
    if (!m.board.length) ui.netBoard.insertRow().insertCell().textContent = '—'
  }
  function enter(m) {
    hud.classList.add('online')
    versus = { ...m, frames: [], acks: [], pending: [], seq: 0, remote: 0, solo: [...picks, stage] }
    invite = null
    lobby.close()
    lastKeys = 0
    ;[picks[0], picks[1]] = m.fighters
    stage = m.stage
    refresh()
    start(false)
    game.reset(...picks, -1, m.seed)
    if (m.snapshot) {
      new Uint8Array(g.buffer,g.byteOffset,g.byteLength).set(m.snapshot)
      delay = -30
      eventId = g[3]
    }
    const shadow = new WebAssembly.Instance(combatModule).exports
    shadow.reset(...picks,-1,m.seed)
    versus.shadow = shadow
    versus.bytes = new Uint8Array(shadow.memory.buffer,shadow.state(),g.byteLength)
    const view = new Float32Array(shadow.memory.buffer,shadow.state(),g.length)
    versus.poses = [view.subarray(8,27),view.subarray(27,46)]
    name1.textContent = (m.side === 0 ? 'YOU · ' : '') + m.names[0]
    name2.textContent = m.names[1] + (m.side === 1 ? ' · YOU' : '')
    pauseHint.textContent = 'ESC　LEAVE'
    pauseBtn.textContent = '×'
    pauseBtn.setAttribute('aria-label', 'Leave match')
  }
  function end() {
    const r = versus.result
    if (!r) return
    mode = 'end'
    guide.hidden = true
    dialog.hidden = false
    message.textContent = r.winner === 3 ? 'Draw' : r.winner === versus.side + 1 ? 'Victory' : 'Defeat'
    again.textContent =
      'Lobby' +
      (r.forfeit ? ' · Forfeit' : '') +
      (versus.public ? ' · ' + r.elo + ' Elo (' + (r.change > 0 ? '+' : '') + r.change + ')' : '')
  }
  function receive(m) {
    switch (m.type) {
      case 'profile':
        guest = m
        ui.savedCode.value = m.code
        ui.recovery.value = ''
        try {
          localStorage.setItem(key, m.code)
          saved = m.code
        } catch {
          saved = null
        }
        home()
        break
      case 'list':
        list(m)
        break
      case 'error':
        if (!guest) screen('profileForm')
        status(m.message)
        break
      case 'waiting':
        screen('waitingRoom')
        ui.inviteBox.hidden = m.public
        ui.inviteURL.value = m.public ? '' : location.origin + location.pathname + '#room=' + m.id
        ui.copyRoom.textContent = 'Copy invite link'
        status(
          m.public ? 'Listed publicly · Waiting for a challenger…' : 'Unranked · Waiting for your friend…',
        )
        break
      case 'cancelled':
        if (versus) back()
        if (!lobby.open) lobby.showModal()
        home()
        status('Room closed. No rating change.')
        break
      case 'start':
        enter(m)
        break
      case 'frames':
        if (versus) {
          versus.frames.push(...m.frames)
          for(let i=0;i<m.frames.length;i+=2) versus.acks.push(m.ack[versus.side])
        }
        break
      case 'hold':
      case 'resume':
        if (versus) {
          versus.hold = m.type === 'hold'
          versus.pending.length = 0
          lastKeys = -1
        }
        break
      case 'result':
        if (!versus) break
        versus.result = m
        if (m.forfeit || mode === 'end') end()
        break
    }
  }
  function disconnect() {
    const old = ws
    ws = null
    old?.close()
    guest = null
    ui.savedCode.value = ''
  }
  const endpoint = (location.protocol === 'https:' ? 'wss://' : 'ws://') + (window.arenaHost || location.host)
  let viewer, retry
  function showWaiting(count) {
    challenge.hidden = !count
    waitingCount.textContent = count + (count === 1 ? ' player waiting' : ' players waiting')
    multiHint.textContent = count ? '● ' + count + ' waiting' : 'Ranked / Private'
  }
  function watchMenu() {
    clearTimeout(retry)
    if (menu.hidden || lobby.open || document.hidden || !/^https?:$/.test(location.protocol)) {
      viewer?.close()
      viewer = null
      showWaiting(0)
      return
    }
    if (viewer) return
    const feed = (viewer = new WebSocket(endpoint + '/api/waiting'))
    feed.onmessage = ({ data }) => {
      if (viewer !== feed) return
      const { waiting } = JSON.parse(data)
      if (Number.isInteger(waiting) && waiting >= 0) showWaiting(waiting)
    }
    feed.onclose = () => {
      if (viewer !== feed) return
      viewer = null
      showWaiting(0)
      retry = setTimeout(watchMenu, 15000 + Math.random() * 5000)
    }
  }
  const visibility = new MutationObserver(watchMenu)
  visibility.observe(menu, { attributes: true, attributeFilter: ['hidden'] })
  visibility.observe(lobby, { attributes: true, attributeFilter: ['open'] })
  document.addEventListener('visibilitychange', watchMenu)
  window.addEventListener('pageshow', watchMenu)
  challenge.onclick = () => {
    invite = null
    onlineBtn.click()
  }
  function connect() {
    disconnect()
    screen('')
    if (!/^https?:$/.test(location.protocol)) return status('Open knockbots.com to play online.')
    status('Connecting…')
    const socket = (ws = new WebSocket(endpoint + '/api/arena'))
    let connected = false
    socket.onopen = () => {
      connected = true
      if (socket !== ws) return
      if (saved) login({ code: saved })
      else {
        screen('profileForm')
        status(invite ? 'Private invitation · Choose a profile to join.' : '')
      }
    }
    socket.onmessage = (e) => {
      if (socket === ws) receive(JSON.parse(e.data))
    }
    socket.onclose = (event) => {
      if (socket !== ws) return
      disconnect()
      if (versus?.result) return
      const retryMatch = versus && !versus.snapshot && saved && delay <= 0
      if (versus) back()
      if (!lobby.open) lobby.showModal()
      if (retryMatch) {
        screen('')
        status('Reconnecting to match…')
        setTimeout(() => { if(lobby.open && !ws) connect() }, 350)
        return
      }
      screen('reconnect')
      status(
        event.code === 1013
          ? 'The lobby is full. Try again shortly.'
          : connected
            ? 'Arena disconnected. Reconnect to check your rating.'
            : 'Could not connect to the arena server. Try again shortly.',
      )
    }
  }
  function open() {
    ui.netBot.value = picks[0]
    ui.netStage.value = stage
    if (!lobby.open) lobby.showModal()
    if (guest) home()
    else connect()
  }
  function reset(returning) {
    ;[picks[0], picks[1], stage] = versus.solo
    versus = null
    hud.classList.remove('online')
    pauseBtn.textContent = 'Ⅱ'
    pauseBtn.setAttribute('aria-label', 'Pause')
    pauseHint.textContent = 'P　FREEZE　 ESC　MENU'
    if (mode === 'end' && !returning) disconnect()
  }
  function input(keys) {
    if (lastKeys === keys || versus.result || versus.hold) return
    lastKeys = keys
    const seq = ++versus.seq
    versus.pending.push({ seq, keys, at: performance.now() })
    if (versus.pending.length > 32) versus.pending.shift()
    send({ type: 'input', keys, seq })
  }
  function step() {
    const {frames,acks,pending,side} = versus
    const ack = acks.shift()
    while (pending.length && pending[0].seq <= ack) pending.shift()
    versus.remote = frames[1-side]
    game.step(frames.shift(),frames.shift())
  }
  // Rebuild local motion from confirmed state on each render. Only server
  // frames can trigger damage, sound, particles or a match result.
  function predict() {
    const {pending,shadow,bytes,side,remote,poses} = versus
    if (!pending.length || delay>0 || g[2] || versus.hold) return [p,cpu]
    bytes.set(new Uint8Array(g.buffer,g.byteOffset,g.byteLength))
    const elapsed = performance.now()-pending[0].at
    const count = Math.min(6,1+Math.floor(elapsed*.06))
    let j=0
    for(let i=0;i<count;i++){
      while(j+1<pending.length && pending[j+1].at-pending[0].at <= i*1000/60) j++
      const k = pending[j].keys
      if(side) shadow.step(remote,k)
      else shadow.step(k,remote)
    }
    const local = side ? cpu : p
    if(poses[side][3] !== local[3] || [11,12,13,14,30].includes(poses[side][4])) return [p,cpu]
    return side ? [p,poses[1]] : [poses[0],cpu]
  }
  function leave() {
    if (
      !versus.result &&
      confirm(versus.public ? 'Leave and forfeit this ranked match?' : 'Leave this friendly match?')
    )
      send({ type: 'leave' })
  }
  const host = (ranked) =>
    send({ type: 'create', public: ranked, fighter: +ui.netBot.value, stage: +ui.netStage.value })
  const join = (id, ranked) => send({ type: 'join', id, public: ranked, fighter: +ui.netBot.value })
  for (const [i, bot] of roster.entries()) ui.netBot.add(new Option(bot[0], i))
  for (const [i, s] of stages.entries()) ui.netStage.add(new Option(s[0], i))
  ui.profileForm.onsubmit = (e) => {
    e.preventDefault()
    login({ name: ui.nickname.value.trim() })
  }
  ui.recoverForm.onsubmit = (e) => {
    e.preventDefault()
    login({ code: ui.recovery.value.trim() })
  }
  ui.forget.onclick = () => {
    if (!confirm('Save your private recovery code first. Sign out on this browser?')) return
    try {
      localStorage.removeItem(key)
    } catch {}
    saved = null
    connect()
  }
  ui.acceptRoom.onclick = () => join(invite, false)
  ui.privateRoom.onclick = () => host(false)
  ui.publicRoom.onclick = () => host(true)
  ui.cancelRoom.onclick = () => send({ type: 'leave' })
  ui.copyRoom.onclick = async () => {
    try {
      await navigator.clipboard.writeText(ui.inviteURL.value)
      ui.copyRoom.textContent = 'Copied'
    } catch {
      ui.inviteURL.select()
      status('Copy the selected link to share.')
    }
  }
  ui.savedCode.onclick = () => ui.savedCode.select()
  ui.netClose.onclick = () => lobby.close()
  lobby.onclose = () => {
    if (!versus) disconnect()
  }
  ui.reconnect.onclick = connect
  onlineBtn.onclick = () => {
    enable()
    open()
  }
  function invitation() {
    const match = /^#room=([a-f0-9]{32})$/.exec(location.hash)
    if (!match || mode !== 'menu') return
    invite = match[1]
    history.replaceState(null, '', location.pathname + location.search)
    open()
  }
  window.addEventListener('hashchange', invitation)
  invitation()
  watchMenu()
  return { input, open, leave, reset, end, step, predict }
})()
