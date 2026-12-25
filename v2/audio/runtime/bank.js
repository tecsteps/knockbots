// Fetches packs, decodes clips and keeps the AudioBuffers. Buffers do not belong
// to a context, so decoding starts before the first gesture and survives a new device.
import { RATE } from './core.js'

export class Bank {
  constructor(base, content, { fetch: get = (u) => fetch(u), rate = RATE } = {}) {
    this.base = base; this.content = content; this.get = get; this.rate = rate
    this.buffers = new Map(); this.packs = new Map(); this.single = new Map(); this.loops = new Map(); this.lead = 0; this.bytes = 0
  }
  decoder() { return (this.dec ??= new OfflineAudioContext(1, 1, this.rate)) }
  // A click at a known place, encoded like all clips: proves that the browser can
  // decode the format and measures how much silence its decoder leaves in front.
  async probe() {
    for (const [name, p] of Object.entries(this.content.codecs)) try {
      const b = await this.decoder().decodeAudioData(Uint8Array.from(atob(p.probe), (c) => c.charCodeAt(0)).buffer), d = b.getChannelData(0)
      let top = 0, at = 0; for (let i = 0; i < d.length; i++) if (Math.abs(d[i]) > top) { top = Math.abs(d[i]); at = i }
      if (top < 0.05) continue
      this.lead = at / b.sampleRate - p.click; this.codec = name; this.ext = p.ext; return name
    } catch {}
    throw Error('no codec of this sound pack can be decoded here')
  }
  async fetchBytes(url) {
    for (let i = 0; ; i++) try { const r = await this.get(this.base + url); if (!r.ok) throw Error(r.status + ' ' + url); const b = await r.arrayBuffer(); this.bytes += b.byteLength; return b } catch (e) { if (i === 2) throw e; await new Promise((y) => setTimeout(y, 400 * 3 ** i)) }
  }
  // Pack: "KBA1", header length (u32 LE), JSON { clip: [offset, length] }, clip files.
  load(name) {
    if (!this.content.packs[name]) return Promise.resolve(false)
    if (!this.packs.has(name)) this.packs.set(name, (async () => {
      const raw = await this.fetchBytes(this.content.packs[name][this.codec].file), v = new DataView(raw)
      if (v.getUint32(0) !== 0x4b424131) throw Error('not a sound pack: ' + name)
      const n = v.getUint32(4, true), index = JSON.parse(new TextDecoder().decode(new Uint8Array(raw, 8, n))), jobs = Object.entries(index)
      const work = async () => { for (let j; (j = jobs.pop()); ) { if (!this.packs.has(name)) return; const [id, [off, len]] = j; this.buffers.set(id, await this.decoder().decodeAudioData(raw.slice(8 + n + off, 8 + n + off + len))) } }
      await Promise.all([work(), work(), work(), work()])
      return true
    })().catch((e) => { this.packs.delete(name); throw e }))
    return this.packs.get(name)
  }
  // Only some clips of a pack, for places that need few of them.
  async some(name, ids) {
    const raw = await this.fetchBytes(this.content.packs[name][this.codec].file), n = new DataView(raw).getUint32(4, true), index = JSON.parse(new TextDecoder().decode(new Uint8Array(raw, 8, n)))
    for (const [id, [off, len]] of Object.entries(index)) if (ids.has(id)) this.buffers.set(id, await this.decoder().decodeAudioData(raw.slice(8 + n + off, 8 + n + off + len)))
  }
  // Long music segments are files of their own and are dropped after use.
  stream(id) {
    if (this.buffers.has(id)) return Promise.resolve(this.buffers.get(id))
    if (!this.single.has(id)) this.single.set(id, this.fetchBytes(this.content.clips[id].file[this.codec]).then((b) => this.decoder().decodeAudioData(b)).then((b) => { this.buffers.set(id, b); this.single.delete(id); return b }, (e) => { this.single.delete(id); throw e }))
    return this.single.get(id)
  }
  drop(id) { this.buffers.delete(id); this.loops.delete(id) }
  // Frees robots and arenas that are no longer in play.
  retain(names) { for (const n of [...this.packs.keys()]) if (!names.includes(n)) { this.packs.delete(n); for (const [id, c] of Object.entries(this.content.clips)) if (c.pack === n) this.drop(id) } }
  memory() { let n = 0; for (const b of this.buffers.values()) n += b.length * b.numberOfChannels * 4; for (const b of this.loops.values()) n += b.length * b.numberOfChannels * 4; return n }
  clip(id) { const buffer = this.buffers.get(id); if (!buffer) return null; const c = this.content.clips[id]; return { buffer, info: c, onset: Math.max(0, this.lead + (c.onset || 0)), end: Math.min(buffer.duration, this.lead + c.duration) } }
  // Any steady recording becomes a click-free loop: its end is laid over its start
  // where the waveforms agree best, with a fade law that suits how much they agree.
  loop(id, xfade = 0.2) {
    const have = this.loops.get(id); if (have) return have
    const c = this.clip(id); if (!c) return null
    const { buffer } = c, rate = buffer.sampleRate, from = Math.round(Math.max(0, this.lead) * rate), total = Math.min(buffer.length - from, Math.round(c.info.duration * rate))
    const X = Math.min(Math.round(xfade * rate), Math.floor(total / 3)), search = Math.min(Math.round(0.02 * rate), Math.floor(X / 2)), ref = buffer.getChannelData(0)
    let best = -2, cut = 0
    for (let s = 0; s < search; s += 2) { let xy = 0, xx = 1e-9, yy = 1e-9; for (let i = 0; i < X; i += 7) { const a = ref[from + i], b = ref[from + total - X - s + i]; xy += a * b; xx += a * a; yy += b * b } const r = xy / Math.sqrt(xx * yy); if (r > best) { best = r; cut = s } }
    const length = total - X - cut, out = this.decoder().createBuffer(buffer.numberOfChannels, length, rate), corr = Math.max(0, best)
    for (let ch = 0; ch < buffer.numberOfChannels; ch++) {
      const src = buffer.getChannelData(ch), d = out.getChannelData(ch); d.set(src.subarray(from, from + length))
      for (let i = 0; i < X; i++) { const u = (i + 0.5) / X, a = Math.sin((u * Math.PI) / 2), b = Math.cos((u * Math.PI) / 2), k = 1 / Math.sqrt(1 + 2 * a * b * corr); d[i] = k * (a * src[from + i] + b * src[from + length + i]) }
    }
    this.loops.set(id, out); return out
  }
}
