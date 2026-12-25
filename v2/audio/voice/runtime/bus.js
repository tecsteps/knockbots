// The way from his mouth to the speaker, the same everywhere: every line equally loud (clip.fit), quiet syllables lifted, consonants clear on small speakers, and a ceiling.
//   const b = speechBus(ctx, out); source.connect(gain).connect(b.in)      gain = fit(clip)      b.volume(v, seconds)   v = 0 to 1, the slider times the master
export const DEFAULT = .64 // slider and master as they come: 80 % of 80 %. There he has his full level
const EVEN = -18 // LUFS
export const fit = clip => 10 ** ((clip?.fit ?? (clip?.lufs ? Math.max(-3, Math.min(7, EVEN - clip.lufs)) : 0)) / 20)
// low, clear: dB below 300 Hz and around 2.7 kHz. Between blows a deep chest only pushes the compressor down
export const BLOWS = { low: -7, clear: 6.5 }
export function speechBus(ctx, out, { low = -2, clear = 4.5 } = {}) {
  const F = (type, frequency, gain = 0, q = .7) => { const f = ctx.createBiquadFilter(); f.type = type; f.frequency.value = frequency; f.gain.value = gain; f.Q.value = q; return f }, C = (threshold, knee, ratio, attack, release) => { const c = ctx.createDynamicsCompressor(); Object.entries({ threshold, knee, ratio, attack, release }).forEach(([k, v]) => { c[k].value = v }); return c }
  const first = F('highpass', 90), press = C(-26, 12, 3, .004, .16), vol = ctx.createGain(), top = C(-7, 2, 20, .001, .09), last = ctx.createGain(); last.gain.value = .8 // the browser adds make-up gain of its own to every compressor
  last.isVoice = first.isBus = true // for the measurements
  first.connect(F('lowshelf', 260, low)).connect(F('peaking', 2700, clear, .75)).connect(press).connect(vol).connect(top).connect(last).connect(out)
  return { in: first, out: last, volume(v, t = .015) { vol.gain.setTargetAtTime(v > 0 ? (v / DEFAULT) ** 1.6 : 0, ctx.currentTime, t) } }
}
