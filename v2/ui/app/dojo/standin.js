// A plain stand-in for the practice robot with the agreed bones and part names, used while /assets/sparring.glb is missing. Same rest pose, simple forms.
import * as THREE from 'three'
const REST = { hips: [0, .32, 0], spine: [0, .42, 0, 'hips'], chest: [0, .56, 0, 'spine'], neck: [0, .80, 0, 'chest'], head: [0, .90, 0, 'neck'], antenna: [-.01, 1.235, 0, 'head'] }
for (const [s, k] of [['L', -1], ['R', 1]]) Object.assign(REST, { ['arm_' + s]: [0, .68, .25 * k, 'chest'], ['fore_' + s]: [.015, .625, .345 * k, 'arm_' + s], ['hand_' + s]: [.05, .53, .39 * k, 'fore_' + s], ['thigh_' + s]: [0, .32, .11 * k, 'hips'], ['shin_' + s]: [0, .22, .112 * k, 'thigh_' + s], ['foot_' + s]: [-.01, .12, .115 * k, 'shin_' + s] })
export function standin() {
  const root = new THREE.Group(), bones = { root }, M = (c, r = .45, m = .1, e = 0) => new THREE.MeshStandardMaterial({ color: c, roughness: r, metalness: m, emissive: e ? c : 0, emissiveIntensity: e }); root.name = 'root'
  const blue = M('#3f8fb4', .38), red = M('#a92a22', .5), cream = M('#e6dcc0', .5), dark = M('#26282d', .6, .4), rubber = M('#1d1d20', .8), hot = M('#ff8a30', .5, 0, 1.6), steel = M('#b9bec4', .3, .9)
  for (const [n, [x, y, z, p]] of Object.entries(REST)) { const o = bones[n] = new THREE.Bone(); o.name = n; const q = p ? REST[p] : [0, 0, 0]; o.position.set(x - q[0], y - q[1], z - q[2]); (p ? bones[p] : root).add(o) }
  const at = (name, bone, geo, mat, x, y, z, f) => { const m = new THREE.Mesh(geo, mat), b = REST[bone]; m.name = 'spar_' + name; m.position.set(x - b[0], y - b[1], z - b[2]); f?.(m); bones[bone].add(m); return m }
  const ball = (rx, ry, rz) => new THREE.SphereGeometry(1, 40, 28).scale(rx, ry, rz), lathe = (pts, n = 40) => new THREE.LatheGeometry(pts.map(p => new THREE.Vector2(...p)), n)
  // egg-shaped barrel in two colours; the dents are morph targets
  const egg = (y0, y1) => { const p = [[0, y0]]; for (let i = 0; i <= 22; i++) { const y = y0 + (y1 - y0) * i / 22, u = (y - .16) / .68, r = .262 * Math.pow(Math.max(0, 1 - Math.abs(u * 2 - .9) ** 2.7), .42) * (1 - .1 * u); p.push([Math.max(.001, r), y - .56]) } p[0][1] -= .56; p.push([0, y1 - .56]); return lathe(p, 48).scale(.94, 1, 1) }
  const dent = (g, name, cx, cy, cz, R, deep) => { const a = g.attributes.position, d = new Float32Array(a.count * 3); for (let i = 0; i < a.count; i++) { const l = Math.hypot(a.getX(i) - cx, a.getY(i) - cy, a.getZ(i) - cz), k = Math.max(0, 1 - l / R); d[i * 3] = -deep * k * k * (3 - 2 * k) } g.morphTargetsRelative = true; g.morphAttributes.position = [Object.assign(new THREE.Float32BufferAttribute(d, 3), { name })]; return g }
  const low = at('core', 'chest', dent(egg(.16, .50), 'dent_belly', .24, -.12, .03, .19, .10), red, 0, .56, 0), top = at('core', 'chest', dent(egg(.50, .84), 'dent_chest', .23, .06, -.04, .2, .10), blue, 0, .56, 0); low.name = 'spar_core_low'
  at('core_belt', 'chest', new THREE.TorusGeometry(.250, .018, 12, 48).rotateX(Math.PI / 2).scale(.94, 1, 1), rubber, 0, .50, 0)
  const plate = (n, s, m) => { const g = new THREE.SphereGeometry(.272, 24, 16, Math.PI - .55, 1.1, 1.05, .62).scale(.94, 1.02, 1); if (s < 0) g.rotateY(Math.PI); return at(n, 'chest', g, m, 0, .585, 0) }
  plate('chest_plate', 1, cream); plate('back_plate', -1, dark)
  at('core_mark', 'chest', new THREE.TorusGeometry(.04, .012, 8, 28).rotateY(Math.PI / 2), red, .262, .655, 0)
  const coil = new THREE.TubeGeometry(new THREE.CatmullRomCurve3(Array.from({ length: 66 }, (_, i) => { const t = i / 65; return new THREE.Vector3(Math.cos(t * 26) * .05, t * .13, Math.sin(t * 26) * .05) })), 160, .0105, 7); at('neck', 'neck', coil, steel, 0, .79, 0)
  const hd = new THREE.SphereGeometry(1, 48, 32), hp = hd.attributes.position; for (let i = 0; i < hp.count; i++) { const v = [hp.getX(i), hp.getY(i), hp.getZ(i)], l = (Math.abs(v[0]) ** 3 + Math.abs(v[1]) ** 3 + Math.abs(v[2]) ** 3) ** (1 / 3); hp.setXYZ(i, v[0] / l * .175, v[1] / l * .165, v[2] / l * .205) } hd.computeVertexNormals()
  at('head', 'head', dent(hd, 'dent_head', .15, .08, .13, .17, .085), blue, 0, 1.068, 0); at('head_band', 'head', new THREE.TorusGeometry(.192, .022, 12, 48).rotateX(Math.PI / 2).scale(.93, 1.3, 1.06), red, 0, 1.17, 0)
  const pane = (w, h, r) => { const s = new THREE.Shape(), x = -w / 2, y = -h / 2; s.moveTo(x + r, y); s.lineTo(x + w - r, y); s.quadraticCurveTo(x + w, y, x + w, y + r); s.lineTo(x + w, y + h - r); s.quadraticCurveTo(x + w, y + h, x + w - r, y + h); s.lineTo(x + r, y + h); s.quadraticCurveTo(x, y + h, x, y + h - r); s.lineTo(x, y + r); s.quadraticCurveTo(x, y, x + r, y); const g = new THREE.ShapeGeometry(s, 10), u = g.attributes.uv, p = g.attributes.position; for (let i = 0; i < u.count; i++) u.setXY(i, (p.getX(i) - x) / w, (p.getY(i) - y) / h); return g.rotateY(Math.PI / 2) }
  const face = c => new THREE.MeshBasicMaterial({ color: c, transparent: true, toneMapped: false })
  at('visor', 'head', pane(.31, .19, .05), new THREE.MeshStandardMaterial({ color: '#131418', roughness: .25 }), .1765, 1.052, 0); at('face', 'head', pane(.16, .07, .01), face('#fff'), .1785, .985, 0)
  at('eye_L', 'head', pane(.105, .105, .03), face('#fff'), .179, 1.075, -.074); at('eye_R', 'head', pane(.105, .105, .03), face('#fff'), .179, 1.075, .074)
  for (const k of [-1, 1]) at('head_ear' + (k < 0 ? 'L' : 'R'), 'head', new THREE.CylinderGeometry(.052, .058, .03, 28).rotateX(Math.PI / 2), red, 0, 1.06, .212 * k)
  at('antenna', 'antenna', lathe([[.007, 0], [.006, .085], [.004, .09]], 10), steel, -.01, 1.225, 0); at('antenna_tip', 'antenna', ball(.024, .024, .024), red, -.01, 1.33, 0)
  const tube = (p, q, r, bone, n, m) => { const a = new THREE.Vector3(...p), b = new THREE.Vector3(...q), d = b.clone().sub(a), g = new THREE.CapsuleGeometry(r, d.length(), 6, 16); g.applyQuaternion(new THREE.Quaternion().setFromUnitVectors(new THREE.Vector3(0, 1, 0), d.clone().normalize())); const c = a.add(b).multiplyScalar(.5); return at(n, bone, g, m, c.x, c.y, c.z) }
  for (const [s, k] of [['L', -1], ['R', 1]]) {
    const R = n => REST[n + '_' + s]; tube(R('arm'), R('fore'), .03, 'arm_' + s, 'arm_' + s, rubber); at('arm_' + s + '_cap', 'arm_' + s, ball(.056, .056, .056), blue, 0, .68, .25 * k); tube(R('fore'), R('hand'), .03, 'fore_' + s, 'arm_' + s + '_fore', rubber)
    at('arm_' + s + '_pad', 'hand_' + s, new THREE.CylinderGeometry(.088, .096, .056, 36).rotateZ(-Math.PI / 2), red, .062, .50, .40 * k); at('arm_' + s + '_dot', 'hand_' + s, new THREE.CylinderGeometry(.045, .045, .006, 28).rotateZ(-Math.PI / 2), cream, .092, .50, .40 * k)
    tube(R('thigh'), R('shin'), .046, 'thigh_' + s, 'leg_' + s, rubber); tube(R('shin'), R('foot'), .046, 'shin_' + s, 'leg_' + s + '_shin', dark)
    at('leg_' + s + '_shoe', 'foot_' + s, ball(.118, .075, .078), red, .03, .062, .117 * k, m => m.scale.set(1, .85, 1)); at('leg_' + s + '_sole', 'foot_' + s, new THREE.CylinderGeometry(1, 1, .024, 40).scale(.12, 1, .08), rubber, .03, .013, .117 * k)
    const W = (n, b, x, y, z, a) => { const m = at('wound_' + n, b, new THREE.CylinderGeometry(.038, .044, .03, 20), dark, x, y, z, a), c = new THREE.Mesh(new THREE.CylinderGeometry(.018, .018, .034, 12), hot); m.add(c); m.visible = false }
    W('arm_' + s, 'chest', 0, .68, .245 * k, m => m.rotation.x = Math.PI / 2); W('leg_' + s, 'hips', 0, .30, .11 * k)
  }
  const w = at('wound_head', 'chest', new THREE.CylinderGeometry(.05, .06, .03, 24), dark, 0, .82, 0); w.visible = false; w.add(new THREE.Mesh(new THREE.CylinderGeometry(.024, .024, .034, 12), hot))
  at('bolt', 'chest', new THREE.CylinderGeometry(.02, .02, .05, 6).rotateZ(1), steel, 0, .6, 0); at('spring', 'chest', coil.clone().scale(.5, .6, .5), steel, 0, .58, 0)
  root.updateMatrixWorld(true); return root
}
