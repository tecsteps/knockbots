// A cooking pot, upside down: what one puts on after a hard day as a practice robot. Black iron, two big handles, far too large: it slips over the eyes; the antenna sticks out through a hole.
import * as THREE from 'three'
export function pot(R, group) {
  const o = new THREE.Group(), y0 = R.head[1] + .17, r = .292, h = .31; o.matrixAutoUpdate = false; o.matrixWorldAutoUpdate = false; o.visible = false; o.name = 'free_pot'; group.add(o)
  const enamel = new THREE.MeshStandardMaterial({ color: '#34373d', roughness: .36, metalness: .75, side: 2 }), rim = new THREE.MeshStandardMaterial({ color: '#5b5f67', roughness: .3, metalness: .9 }), steel = new THREE.MeshStandardMaterial({ color: '#b4b6ba', roughness: .3, metalness: 1 })
  const add = (g, m, x = 0, y = 0, z = 0) => { const k = new THREE.Mesh(g, m); k.position.set(x, y, z); k.castShadow = k.receiveShadow = true; k.frustumCulled = false; k.updateMatrix(); k.matrixAutoUpdate = false; o.add(k); return k }
  const side = []; for (const [a, b] of [[r + .004, 0], [r, .012], [r - .004, .06], [r - .008, h - .035], [r - .016, h - .014], [r - .036, h - .002], [r - .06, h], [.026, h], [.024, h - .008], [r - .045, h - .01], [r - .016, h - .04], [r - .010, .01], [r + .002, 0]]) side.push(new THREE.Vector2(a, b))
  add(new THREE.LatheGeometry(side, 48), enamel, 0, y0); const t = add(new THREE.TorusGeometry(r + .004, .013, 12, 64), rim, 0, y0 + .003); t.rotation.x = Math.PI / 2; t.updateMatrix(); const ring = add(new THREE.TorusGeometry(.03, .006, 8, 24), rim, 0, y0 + h); ring.rotation.x = Math.PI / 2; ring.updateMatrix()
  for (const s of [-1, 1]) { const c = new THREE.CatmullRomCurve3([[-.085, 0, 0], [-.082, 0, .055], [-.05, 0, .088], [.05, 0, .088], [.082, 0, .055], [.085, 0, 0]].map(v => new THREE.Vector3(v[0], v[1], v[2] * s))); add(new THREE.TubeGeometry(c, 24, .014, 10), steel, 0, y0 + .1, s * (r - .014)); for (const x of [-.085, .085]) add(new THREE.SphereGeometry(.021, 12, 10), steel, x, y0 + .1, s * (r - .012)) }
  return { o, c: [0, y0 + h / 2, 0], size: [r * 2, h, r * 2] }
}
