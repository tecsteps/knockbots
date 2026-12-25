// Fetches a KTX2 file, transcodes it off the main thread and returns mip data.
importScripts(new URL('gen/basis.js', self.location.href).href)
const ready = KBBasis({ locateFile: (f) => new URL('gen/' + f, self.location.href).href })
// kind: 0 colour, 1 normal (RRRG), 2 data, 3 hdr. caps: 1 BC, 2 ASTC.
// Formats: [basis id, WebGPU name, block edge, bytes per block].
function pick(kind, caps, srgb, source, w, h) {
  const s = srgb ? '-srgb' : ''
  if (kind === 3) return caps & 1 ? [22, 'bc6h-rgb-ufloat', 4, 16] : [26, 'rgb9e5ufloat', 1, 4]
  const list = []
  if (caps & 2) list.push(source === SIX ? [31, 'astc-6x6-unorm' + s, 6, 16] : [10, 'astc-4x4-unorm' + s, 4, 16])
  if (caps & 1) list.push([6, 'bc7-rgba-unorm' + s, 4, 16])
  // WebGPU accepts block formats only when the first mip is a whole number of blocks.
  return list.find((f) => w % f[2] === 0 && h % f[2] === 0) || [13, 'rgba8unorm' + s, 1, 4]
}
const SIX = 9                                          // basis_tex_format::cXUASTC_LDR_6x6
// Mips are stored smallest first, so a size cap needs only the front of the file.
// Returns { src, wire, skip }: a full-length buffer whose unread tail is zero.
const kept = new Map()                                 // the front of files that come back for their largest level: only the tail is fetched then
async function load(url, cap, how) {
  const k = kept.get(url); kept.delete(url)
  if (k && !cap) {
    const q = await fetch(url, { headers: { Range: `bytes=${k.front.length}-${k.total - 1}` } }); if (q.status !== 206) return { src: await q.arrayBuffer().then((b) => new Uint8Array(b)), wire: k.total }
    const src = new Uint8Array(k.total); src.set(k.front); src.set(new Uint8Array(await q.arrayBuffer()), k.front.length); return { src, wire: k.total - k.front.length }
  }
  const all = async (r) => { if (!r.ok) throw Error(url + ' ' + r.status); const src = new Uint8Array(await r.arrayBuffer()); return { src, wire: src.length } }
  if (!cap) return all(await fetch(url, how))
  const r = await fetch(url, { headers: { Range: 'bytes=0-2047' } })
  if (r.status !== 206) return all(r)                       // a server without ranges sends everything
  const head = new Uint8Array(await r.arrayBuffer()), v = new DataView(head.buffer), total = Number(r.headers.get('content-range').split('/')[1])
  const skip = skipFor(v.getUint32(20, true), v.getUint32(24, true), cap), entry = 80 + 24 * skip
  if (!skip || total <= head.length) return all(await fetch(url))
  const end = Number(v.getBigUint64(entry, true) + v.getBigUint64(entry + 8, true)), src = new Uint8Array(total)
  src.set(head)
  if (end > head.length) {
    const q = await fetch(url, { headers: { Range: `bytes=${head.length}-${end - 1}` } })
    if (q.status !== 206) return all(q)
    src.set(new Uint8Array(await q.arrayBuffer()), head.length)
  }
  if (how?.keep && end < total) kept.set(url, { front: src.slice(0, end), total })
  return { src, wire: end }
}
const skipFor = (w, h, cap) => { let s = 0; while (cap && Math.max(w, h) >> s > cap && Math.min(w, h) >> s > 128) s++; return s }
onmessage = async ({ data: { id, url, kind, caps, cap, how } }) => {
  try {
    const m = await ready
    const { src, wire } = await load(url, cap, how)
    const p = m._malloc(src.length)
    m.HEAPU8.set(src, p)
    const at = m._open_ktx2(p, src.length)
    if (!at) throw Error('not a readable KTX2 file: ' + url)
    const [w, h, levels, layers, faces, , , srgb, source] = m.HEAPU32.slice(at >> 2, (at >> 2) + 9)
    const skip = skipFor(w, h, cap)
    const [fmt, format, edge, bytes] = pick(kind, caps, srgb && kind === 0, source, Math.max(1, w >> skip), Math.max(1, h >> skip))
    const mips = []
    for (let l = skip; l < levels; l++) {
      const lw = Math.max(1, w >> l), lh = Math.max(1, h >> l)
      const n = m._level_bytes(l, fmt), out = m._malloc(n)
      if (!m._transcode_level(l, fmt, out)) throw Error('transcode failed: ' + url)
      mips.push({ w: lw, h: lh, row: Math.ceil(lw / edge) * bytes, rows: Math.ceil(lh / edge), data: m.HEAPU8.slice(out, out + n) })
      m._free(out)
    }
    m._free(p)
    postMessage({ id, w: Math.max(1, w >> skip), h: Math.max(1, h >> skip), layers, faces, format, edge, mips, full: Math.max(w, h), size: wire }, mips.map((x) => x.data.buffer))
  } catch (e) {
    postMessage({ id, error: String(e.message || e) })
  }
}
