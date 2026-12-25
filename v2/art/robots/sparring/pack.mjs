// Adds the dents (morph targets) and compresses the practice robot.
//   GLTF_TOOLS=<folder with node_modules: @gltf-transform/core extensions functions, meshoptimizer> node v2/art/robots/sparring/pack.mjs
// in:  export/raw.glb, export/sparring.json      out: export/sparring.glb (plain, for Blender), v2/ui/app/assets/sparring.glb and sparring.json
import fs from 'fs'; import os from 'os'; import path from 'path'; import { execFileSync } from 'child_process'; import { fileURLToPath, pathToFileURL } from 'url'; import { createRequire } from 'module'
const here = path.dirname(fileURLToPath(import.meta.url)), ui = path.join(here, '../../../ui/app/assets')
const req = createRequire(path.join(process.env.GLTF_TOOLS || here, 'x.js')), lib = async n => import(pathToFileURL(req.resolve(n)))
const { NodeIO } = await lib('@gltf-transform/core'), { ALL_EXTENSIONS, EXTTextureWebP } = await lib('@gltf-transform/extensions'), { meshopt } = await lib('@gltf-transform/functions'), { MeshoptEncoder, MeshoptDecoder } = await lib('meshoptimizer')
await MeshoptEncoder.ready
const io = new NodeIO().registerExtensions(ALL_EXTENSIONS).registerDependencies({ 'meshopt.encoder': MeshoptEncoder, 'meshopt.decoder': MeshoptDecoder })
const doc = await io.read(path.join(here, 'export/raw.glb')), info = JSON.parse(fs.readFileSync(path.join(here, 'export/sparring.json'))), buf = doc.getRoot().listBuffers()[0]
const sub = (a, b) => [a[0] - b[0], a[1] - b[1], a[2] - b[2]], dot = (a, b) => a[0] * b[0] + a[1] * b[1] + a[2] * b[2], len = a => Math.hypot(...a), norm = a => { const l = len(a) || 1; return a.map(x => x / l) }
const cross = (a, b) => [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]]
// The dent: a flat-bottomed bowl with radial creases, a raised rim and sheet metal that is drawn in around it.
function field(d) {
  const n = norm(d.push), x = norm(cross(n, Math.abs(n[1]) < .9 ? [0, 1, 0] : [1, 0, 0])), y = cross(n, x)
  return p => { const q = sub(p, d.c), a = dot(q, x), b = dot(q, y), h = dot(q, n), r = Math.hypot(a, b) / d.r, w = Math.atan2(b, a)
    if (r > 1.55 || Math.abs(h) > d.r * 1.35) return [0, 0, 0]
    const crease = Math.abs(((w / (2 * Math.PI) * d.creases + .23 * Math.sin(w * 2 + 1)) % 1 + 1) % 1 - .5) * 2, k = r * (1 + .20 * (crease - .5))
    const bowl = k < 1 ? Math.pow(1 - k * k, 1.35) * (1 - .10 * Math.exp(-r * r * 12)) : 0, rim = -.085 * Math.exp(-(((k - 1.08) / .16) ** 2)), fold = .10 * (crease - .5) * Math.exp(-(((k - .62) / .22) ** 2))
    const fall = 1 - Math.min(1, Math.max(0, Math.abs(h) / (d.r * 1.35) - .55) / .45), s = d.depth * (bowl + rim + fold) * fall, pull = -.12 * d.depth * Math.exp(-(((k - .9) / .35) ** 2)) * fall
    return [0, 1, 2].map(i => n[i] * s + (x[i] * a + y[i] * b) / (r * d.r + 1e-6) * pull) } }
let count = {}
for (const node of doc.getRoot().listNodes()) { const mesh = node.getMesh(); if (!mesh) continue
  const names = Object.keys(info.dents).filter(k => info.dents[k].meshes.includes(node.getName().replace('spar_', '')))
  if (!names.length) continue
  for (const prim of mesh.listPrimitives()) { const P = prim.getAttribute('POSITION').getArray(), N = prim.getAttribute('NORMAL').getArray(), nv = P.length / 3
    for (const k of names) { const f = field(info.dents[k]), dp = new Float32Array(P.length), dn = new Float32Array(P.length), e = .0015; let hit = 0
      for (let i = 0; i < nv; i++) { const p = [P[3 * i], P[3 * i + 1], P[3 * i + 2]], n = [N[3 * i], N[3 * i + 1], N[3 * i + 2]], v = f(p); if (len(v) < 1e-7) continue; hit++
        // normal through the inverse transpose of the field's Jacobian: tangents move, normal follows
        const t = norm(cross(n, Math.abs(n[1]) < .9 ? [0, 1, 0] : [1, 0, 0])), b = cross(n, t), go = q => { const g = f(p.map((c, j) => c + q[j] * e)), g2 = f(p.map((c, j) => c - q[j] * e)); return q.map((c, j) => c + (g[j] - g2[j]) / (2 * e)) }
        const m = norm(cross(go(t), go(b))); for (let j = 0; j < 3; j++) { dp[3 * i + j] = v[j]; dn[3 * i + j] = m[j] - n[j] } }
      count[k] = (count[k] || 0) + hit
      const acc = a => doc.createAccessor().setType('VEC3').setArray(a).setBuffer(buf)
      prim.addTarget(doc.createPrimitiveTarget(k).setAttribute('POSITION', acc(dp)).setAttribute('NORMAL', acc(dn))) } }
  mesh.setWeights(names.map(() => 0)); mesh.setExtras({ ...mesh.getExtras(), targetNames: names }) }
console.log('dented vertices', count)
await io.write(path.join(here, 'export/sparring.glb'), doc)
const tmp = fs.mkdtempSync(path.join(os.tmpdir(), 'spar-'))
for (const t of doc.getRoot().listTextures()) { const n = t.getName() || t.getURI(), a = path.join(tmp, 'a.png'), b = path.join(tmp, 'b.webp'); fs.writeFileSync(a, t.getImage())
  execFileSync('cwebp', ['-quiet', '-m', '6', '-q', /nm/.test(n) ? '86' : /orm/.test(n) ? '78' : /eyes|mouth/.test(n) ? '90' : '86', '-alpha_q', '90', '-sharp_yuv', a, '-o', b]); t.setImage(fs.readFileSync(b)).setMimeType('image/webp'); console.log(n, t.getSize(), t.getImage().length) }
doc.createExtension(EXTTextureWebP).setRequired(true)
await doc.transform(meshopt({ encoder: MeshoptEncoder, level: 'medium', quantizePosition: 14, quantizeNormal: 10, quantizeTexcoord: 13 }))
const out = path.join(ui, 'sparring.glb'); await io.write(out, doc); fs.copyFileSync(path.join(here, 'export/sparring.json'), path.join(ui, 'sparring.json')); fs.copyFileSync(path.join(here, 'face.js'), path.join(ui, 'sparring-face.js'))
console.log(out, (fs.statSync(out).size / 1e6).toFixed(2), 'MB')
