// The second half of bodies.py: body.glb clips.glb <folder of webp> out.glb '{name, clips, key}'. Whole robots only: no wounds, no caps.
import fs from 'fs'; import path from 'path'; import { pathToFileURL } from 'url'; import { createRequire } from 'module'
const req = createRequire(path.join(process.env.GLTF_TOOLS || '.', 'x.js')), lib = async n => import(pathToFileURL(req.resolve(n)))
const { NodeIO } = await lib('@gltf-transform/core'), { ALL_EXTENSIONS, EXTTextureWebP } = await lib('@gltf-transform/extensions'), { meshopt, prune, resample, mergeDocuments, dedup } = await lib('@gltf-transform/functions'), { MeshoptEncoder, MeshoptDecoder } = await lib('meshoptimizer')
await MeshoptEncoder.ready
const [body, clips, dir, out, json] = process.argv.slice(2), { name, clips: want, key } = JSON.parse(json)
const io = new NodeIO().registerExtensions(ALL_EXTENSIONS).registerDependencies({ 'meshopt.encoder': MeshoptEncoder, 'meshopt.decoder': MeshoptDecoder }), doc = await io.read(body), moves = await io.read(clips), R = doc.getRoot()
for (const n of R.listNodes()) if (/_(cap|wound)_/.test(n.getName()) && n.getMesh()) n.dispose()
const nodes = new Map(R.listNodes().map(n => [n.getName(), n])); for (const a of moves.getRoot().listAnimations()) if (!want.includes(a.getName())) { for (const s of a.listSamplers()) s.dispose(); a.listChannels().forEach(c => c.dispose()); a.dispose() }
const scenes = R.listScenes().length, mine = new Set(R.listNodes()); mergeDocuments(doc, moves); let lost = new Set()
for (const a of R.listAnimations()) for (const c of a.listChannels()) { const t = nodes.get(c.getTargetNode().getName()); if (t) c.setTargetNode(t); else { lost.add(c.getTargetNode().getName()); c.dispose() } }
for (const n of R.listNodes()) if (!mine.has(n)) n.dispose(); R.listScenes().slice(scenes).forEach(s => s.dispose()); if (lost.size) console.log('no bone for', [...lost].join(' '))
for (const t of R.listTextures()) t.setImage(fs.readFileSync(path.join(dir, t.getName() + '.webp'))).setMimeType('image/webp')
for (const m of R.listMaterials()) { const f = path.join(dir, m.getName() + '_em.webp'); if (/_[ab]$/.test(m.getName()) && fs.existsSync(f)) m.setEmissiveTexture(doc.createTexture(m.getName() + '_em').setImage(fs.readFileSync(f)).setMimeType('image/webp')).setEmissiveFactor([1, 1, 1]) }      // light on the body itself (Brass)
doc.createExtension(EXTTextureWebP).setRequired(true); R.setDefaultScene(R.listScenes()[0]); R.listScenes()[0].setExtras({ key })
// clips: every second key (the menus play them at half speed), turns in 16 bit. Tangents: three.js works them out
for (const m of R.listMeshes()) for (const q of m.listPrimitives()) q.setAttribute('TANGENT', null)
for (const a of R.listAnimations()) for (const s of a.listSamplers()) { const t = s.getInput(), v = s.getOutput(), T = t.getArray(), V = v.getArray(), k = v.getElementSize(), keep = [...T.keys()].filter(i => !(i % 2) || i === T.length - 1), pick = keep.flatMap(i => [...V.subarray(i * k, i * k + k)])
  s.setInput(null); s.setOutput(null); s.setInput(doc.createAccessor().setType('SCALAR').setArray(new Float32Array(keep.map(i => T[i])))); s.setOutput(doc.createAccessor().setType(v.getType()).setArray(new Float32Array(pick))) }
for (const x of R.listAccessors()) if (x.listParents().every(p => p === R)) x.dispose()
const b = R.listBuffers(); for (const a of R.listAccessors()) a.setBuffer(b[0]); b.slice(1).forEach(x => x.dispose())
await doc.transform(prune({ keepLeaves: true, keepAttributes: false }), dedup(), resample({ tolerance: 4e-4 }), meshopt({ encoder: MeshoptEncoder, level: 'medium', quantizePosition: 14, quantizeNormal: 10, quantizeTexcoord: 13 }))
for (const a of R.listAnimations()) for (const s of a.listSamplers()) { const v = s.getOutput(); if (v.getElementSize() === 4 && v.getArray() instanceof Float32Array) v.setArray(Int16Array.from(v.getArray(), x => Math.round(Math.max(-1, Math.min(1, x)) * 4095) * 8)).setNormalized(true) }
await io.write(out, doc); console.log(name, (fs.statSync(out).size / 1e6).toFixed(2), 'MB', R.listAnimations().map(a => a.getName()).join(' '))
