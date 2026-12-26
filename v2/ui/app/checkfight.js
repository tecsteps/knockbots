// The real fight for /check/graphics: the same moment drawn by the engine, each time with another way of handing it its data.
// The changes are made between the engine and WebGPU, so they need no other build.
const whole = 'draws[v.id]'
// The way before the repair: a draw is a struct, loaded whole and handed on through functions
const OLD = `struct Draw { qmin: vec3f, bones: u32, qscale: vec3f, flags: u32, uvMin: vec2f, uvScale: vec2f, lightmap: i32, fighter: i32, mirror: f32, wear: f32, chan: u32, tint: u32, spare: vec2u }
@group(0) @binding(3) var<storage, read> draws: array<Draw>;
fn row(id: u32, k: u32) -> vec4u { let d = draws[id]; return rowOf(d, k); }
fn rowOf(d: Draw, k: u32) -> vec4u { switch k { case 0u: { return vec4u(bitcast<vec3u>(d.qmin), d.bones); } case 1u: { return vec4u(bitcast<vec3u>(d.qscale), d.flags); } case 2u: { return vec4u(bitcast<vec2u>(d.uvMin), bitcast<vec2u>(d.uvScale)); } case 3u: { return vec4u(bitcast<u32>(d.lightmap), bitcast<u32>(d.fighter), bitcast<u32>(d.mirror), bitcast<u32>(d.wear)); } default: { return vec4u(d.chan, d.tint, d.spare); } } }`
const old = c => { if (!c.includes('draws: array<vec4u>')) return c; const n = c.replace(/@group\(0\) @binding\(3\) var<storage, ?read> draws: ?array<vec4u>;/, () => '').replace(/fn row\(id: u32, k: u32\) -> vec4u \{[^}]*\}/, () => OLD).replace(/fn localPos\(id: u32, p: vec4f\) -> vec4f \{[^\n]*\}/, () => 'fn localOld(d: Draw, p: vec4f) -> vec4f { return vec4f(dentOld(d, d.qmin + p.xyz * d.qscale), 1.); }\nfn dentOld(d: Draw, p: vec3f) -> vec3f { return dent(d.fighter, p); }\nfn localPos(id: u32, p: vec4f) -> vec4f { let d = draws[id]; return localOld(d, p); }'); if (!n.includes('localOld') || !n.includes('rowOf')) throw Error('the old way could not be put back'); return n }
// tier: bit 17 makes the engine take its second way of numbering the draws (gpu.h, numbered)
export const ENGINES = { now: ['1. As the game draws', {}], numbers: ['2. With the second way of counting', { tier: 1 << 17 }], old: ['3. As before the repair', { code: old }] }

function bend({ code }) { const D = GPUDevice.prototype, was = D.createShaderModule; if (code) D.createShaderModule = function (d) { return was.call(this, { ...d, code: code(d.code) }) }; return () => { D.createShaderModule = was } }
const wait = ms => new Promise(ok => setTimeout(ok, ms))
export async function fight(name, note) {
  const back = bend(ENGINES[name][1]), c = document.createElement('canvas'); c.id = 'view'; document.body.append(c); let E
  try {
    const { Engine } = await import('/engine.js'), sim = (await WebAssembly.instantiateStreaming(fetch('/gen/fight2.wasm'))).instance.exports, words = 87, g = new Float32Array(sim.memory.buffer, sim.state(), words), m = await (await fetch('/assets/manifest.json')).json()
    sim.reset(0, 1, -1, 1); E = new Engine({ words, step: (k, heap, at) => { sim.step(k, 0); heap.set(g, at); return true }, gpuError: note }); await E.start(ENGINES[name][1].tier || 0)
    E.m._kb_resize(480, 216, 1); E.fighter(0, 0, 'volt', '/assets/' + m.fighters.volt); E.fighter(1, 1, 'ronin', '/assets/' + m.fighters.ronin); E.m._kb_life(1, 1, 0); E.arena('sunset_shrine', '/assets/' + m.arenas.sunset_shrine)
    const loaded = async f => { for (let t = performance.now(); !E.m[f]();) { if (performance.now() - t > 60000) throw Error('loading took too long'); await wait(50) } }
    await loaded('_kb_playable'); E.m._kb_manual(1); E.m._kb_scale(1); E.begin(g, false); E.m._kb_advance(90, 0)
    for (let i = 0; i < 6; i++) { E.m._kb_draw(1 / 60); await wait(60); await loaded('_kb_loaded') }
    const o = document.createElement('canvas'); o.width = 480; o.height = 216; E.m._kb_draw(1 / 60); o.getContext('2d').drawImage(c, 0, 0, 480, 216); return { url: o.toDataURL('image/jpeg', .8), info: E.info() }
  } finally { try { E?.stop() } catch {} back(); c.remove(); await wait(200) }
}
