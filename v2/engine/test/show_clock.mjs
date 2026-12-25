// node test/show_clock.mjs [show.js]   music and light show stay together when the sound card's clock stands still
import { pathToFileURL } from 'url'; import { resolve } from 'path'
globalThis.matchMedia = () => ({ matches: false, addEventListener() {} }); globalThis.addEventListener = () => {}
Object.defineProperty(globalThis, 'navigator', { value: { userActivation: { hasBeenActive: true } }, configurable: true })
const sections = { in: 8, groove: 16, last: 16, ko: 8, after: 8 }, info = { bpm: 120, sections, files: Object.fromEntries(Object.keys(sections).map(k => [k, k])), order: ['in', 'groove', 'groove'], loop: 1 }
globalThis.fetch = async (u) => ({ json: async () => info, arrayBuffer: async () => String(u).split('/').pop() })
let all = []
class Gain { constructor() { this.log = []; this.gain = { value: 1, cancelScheduledValues: () => {}, setValueAtTime: (v, t) => this.log.push([v, t]), linearRampToValueAtTime: (v, t) => this.log.push([v, t]), setTargetAtTime() {} } } connect(x) { return x } }
globalThis.GainNode = Gain
globalThis.AudioBufferSourceNode = class { constructor(c, { buffer }) { this.c = c; this.name = buffer.name; this.duration = buffer.duration; all.push(this) } connect(g) { return g } start(when, off) { this.when = when; this.off = off } stop(t = this.c.currentTime) { this.end = Math.max(t, this.c.currentTime) } }
globalThis.AudioContext = class { constructor() { this.state = 'running'; this.currentTime = 0; this.baseLatency = 0.01 } async resume() {} close() {} async decodeAudioData(n) { return { name: n, duration: sections[n] * .5 } } }
const { Track } = await import(pathToFileURL(resolve(process.argv[2] || new URL('../web/show.js', import.meta.url).pathname)))
let bad = 0; const ok = (n, v, x = '') => { if (!v) bad++; console.log(v ? 'ok  ' : 'FAIL', n, x) }
// still(s): does the clock stand still at second s; at(s): something the fight calls for
async function run(still, secs = 20, calls = {}) {
  all = []; const t = new Track('/a/b.json'); await t.load(); await new Promise(r => setTimeout(r, 5)); let jump = 0, was = 0, off = 0; const dt = 1 / 60
  for (let k = 1; k <= secs * 60; k++) { const s = k * dt; if (!still(s)) t.ctx.currentTime += dt; if (calls[k]) t.call(calls[k]); t.tick(dt); jump = Math.max(jump, Math.abs(t.t - was - dt)); was = t.t
    // what the ear hears now against the show
    const h = t.ctx.currentTime - .01, on = all.filter(a => a.when <= h && !(a.end <= h) && h - a.when + a.off < a.duration); if (!still(s) && !still(s - .2) && s > .2) { const i = t.items[0]; if (!i.end) { const m = on.find(a => a.name === i.name); off = Math.max(off, m && on.length === 1 ? Math.abs(h - m.when + m.off - (t.t - i.start)) : 9) } } }
  return { t: t.t, jump, off, n: all.length }
}
let r = await run(() => false); ok('clock runs: together', r.off < .03 && r.jump < .01 && Math.abs(r.t - 20) < .05, JSON.stringify(r))
r = await run(s => s > .05); ok('clock never runs: the show goes on', Math.abs(r.t - 20) < .05 && r.jump < .01, JSON.stringify(r))
r = await run(s => s > 5 && s < 8); ok('stands still for 3 s: no jump, together again', r.off < .03 && r.jump < .01 && Math.abs(r.t - 20) < .1, JSON.stringify(r))
r = await run(s => s > 3 && s < 13); ok('stands still over two sections: the same', r.off < .03 && r.jump < .01, JSON.stringify(r))
r = await run(s => s > 5 && s < 5.1); ok('a short hitch: no jump', r.jump < .01 && r.off < .12, JSON.stringify(r))
r = await run(s => s > 6 && s < 9, 20, { 420: 'last' }); ok('the last seconds called meanwhile', r.off < .03 && r.jump < .01, JSON.stringify(r))
r = await run(s => s > 6 && s < 9, 11, { 420: 'ko' }); ok('knockout called meanwhile', r.off < .03 && r.jump < .01, JSON.stringify(r))
r = await run(s => s > 6.2 && s < 9, 20, { 368: 'last' }); ok('the last seconds called just before', r.off < .03 && r.jump < .01, JSON.stringify(r))
console.log(bad ? bad + ' FAIL' : 'all good'); process.exit(bad ? 1 : 0)
