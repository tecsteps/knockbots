// The layer made with OpenAI Sound (../library/generated, clips: tools/make_generated.py). It changes the finished mix and nothing depends on it:
//   GENERATED=0 node tools/build.mjs            the mix from free recordings only
//   GENERATED=fist,guard node tools/build.mjs   only these families (for comparisons); "fist+" keeps the old takes and adds the new ones to them
// ON lists what won against the recordings with the neutral questions of ../ear/compare.py (3 of 4 answers). Nothing else ships. Jab, heavy, tearing, last blow and the robots' bodies were
// a draw or lost; the parry won 6 of 6, but only three moments with a parry were heard and the rule asks for four.
export const ON = ['guard', 'parry']
const n = (k, c) => Array.from({ length: c }, (_, i) => `mix/gen/${k}_${i + 1}`)
//           family: [clips it replaces, new clips, dB]
const SWAP = {
  fist: [/^mix\/hit\/fist_/, n('fist', 12), 0], hard: [/^impacts\/contact\/hard_/, n('hard', 9), 0], sole: [/^impacts\/contact\/sole_/, n('sole', 8), 0], mass: [/^mix\/hit\/mass_/, n('mass', 9), 1.5],
  guard: [/^mix\/hit\/guard_/, n('guard', 8), 0], parry: [/^mix\/hit\/parry_/, n('parry', 8), 0], tear: [/^mix\/tamed\/impacts_shear_big_/, n('tear', 6), 0], ko: [/^mix\/tamed\/impacts_ko_/, n('ko', 3), 1.5] }
// The robots' own bodies.
const N = { titan: { hit: 8, step: 7, effort: 4 }, echo: { hit: 10, step: 8 }, volt: { hit: 10, step: 9, effort: 6 }, brass: { hit: 10, step: 10, effort: 9 }, frost: { hit: 6 }, anubis: { hit: 5 }, onyx: { hit: 6, effort: 4 } }
for (const [r, p] of Object.entries(N)) for (const [k, c] of Object.entries(p)) SWAP[`${r}_${k}`] = [{ hit: RegExp(`(^robots/|/robots_)${r}[/_](light|heavy)_`), step: RegExp(`^mix/bot/${r}_step_`), effort: RegExp(`^(mix/bot/${r}_|${r}/)(effort|heave)_`) }[k], n(`${r}_${k}`, c), 0]
export function generated(c, want = process.env.GENERATED) {
  const keys = Object.keys(SWAP), hits = keys.filter((k) => !k.includes('_')), on = want === undefined ? ON : (want || '0').split(',').flatMap((k) => k === '0' || k.startsWith('music') ? [] : k === 'all' ? keys : k === 'hits' ? hits : [k])
  for (const f of on) {
    const k = f.replace('+', ''), [old, fresh, db] = SWAP[k]; let hit = 0
    for (const s of Object.values(c.sounds)) for (const l of s.layers) for (const [o, i] of Array.isArray(l.clips) ? [[l, 'clips']] : Object.keys(l.clips).map((m) => [l.clips, m])) if (old.test(o[i][0])) { o[i] = f.endsWith('+') ? [...o[i], ...fresh] : fresh; l.gain = (l.gain ?? 0) + db; hit++ }
    if (!hit) throw Error(`generated: nothing to replace for ${k}`)
  }
  // Titan's and Echo's victory moves use generated takes; without them their own machine sounds play on the same beats.
  if (want === '0') for (const [r, own] of Object.entries({ titan: { rev: 'effort', cough: 'effort', clang: 'land', boom: 'push', thud: 'land', winch_up: 'effort', winch_down: 'joint', relay: 'latch', grip: 'latch', hiss: 'joint', sigh: 'joint' }, echo: { spring: 'jump', clap: 'latch', rubber: 'push', bump: 'land', pop: 'latch', creak: 'joint', flop: 'joint' } })) {
    for (const [b, l] of Object.entries(c.robots[r].victory.on)) c.robots[r].victory.on[b] = l.map((x) => { const k = x.play.split('.').at(-1); return x.play.startsWith('win.') ? own[k] && { ...x, play: `${r}.${own[k]}` } : x }).filter(Boolean)
    for (const id of Object.keys(c.sounds)) if (id.startsWith(`win.${r}.`)) delete c.sounds[id]
  }
  if (on.length) Object.assign(c.clips, { 'mix/gen/*': { kbps: 48 }, 'mix/gen/mass*': { kbps: 32 }, 'mix/gen/parry*': { kbps: 54 } })
  return on
}

// Themes, by arena: "music" in GENERATED means all of them, "music_ironworks" one. THEMES lists what ships.
export const THEMES = []
export function themes({ music, clips }, want = process.env.GENERATED) {
  const names = Object.keys(music).filter((k) => !/_(win|lose|draw)$/.test(k)), on = want === undefined ? THEMES : names.filter((k) => want.split(',').some((w) => w === 'music' || w === 'all' || w === `music_${k}`)), mine = (k) => on.some((n_) => k === n_ || k.startsWith(n_ + '_') || k.startsWith(`music/${n_}/`))
  const pick = (o) => Object.fromEntries(Object.entries(o).filter(([k]) => mine(k))); return { music: pick(music), clips: pick(clips) }
}
