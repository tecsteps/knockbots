// The robots with a body of their own, in the menus. A body is ~4 MB (tool/bodies.py) and comes when a page shows it; until then,
// and on phones for good, a still picture of it stands there (tool/stills.mjs). At most KEEP bodies stay; none while a fight is drawn.
import * as THREE from 'three'
import { clone } from 'three/addons/utils/SkeletonUtils.js'
const KEEP = 3, PX = 2.7 // height of a still picture in metres; it is as wide as it is high and the feet stand 1/12 above its edge
export const STILL = { h: PX, foot: PX / 12, frame: { select: 22, win_b: 149 } }

// Behaves like a Bot that never moves
export class Still {
  constructor(tex, pose) { this.still = pose; this.act = {}; this.bones = {}; this.lost = new Set(); this.cur = null; this.dots = []
    const m = this.mesh = new THREE.Mesh(new THREE.PlaneGeometry(PX, PX), new THREE.MeshBasicMaterial({ map: tex, transparent: true, alphaTest: .02, toneMapped: false, side: THREE.DoubleSide })); m.castShadow = true; m.position.y = PX / 2 - STILL.foot
    m.customDepthMaterial = new THREE.MeshDepthMaterial({ depthPacking: THREE.RGBADepthPacking, map: tex, alphaTest: .5 }); this.root = new THREE.Group(); this.root.add(m) }
  len() { return 0 } pose(name) { this.cur = name } setLost() {} setFace() {} settle() {} aim() {}
  free() { this.mesh.geometry.dispose(); this.mesh.material.map.dispose(); this.mesh.material.dispose(); this.mesh.customDepthMaterial.dispose() }
}

export class Bodies {
  // load(url) -> gltf, make(model, clips, prefix) -> Bot with dots, put into the scene; ready(id): a body has come, draw the page again
  constructor(stage, load, make) { this.stage = stage; this.load = load; this.make = make; this.body = new Map(); this.pics = new Map(); this.ready = null }
  get small() { const q = this.stage.want; return q === 'low' || q !== 'high' && matchMedia('(pointer: coarse)').matches } // phones and slow machines keep the pictures
  get(f, pose = 'select', side = 0) {
    const alt = !!f.alt && f.paint === f.alt.paint, e = this.small ? null : this.fetch(f.id); if (e?.bots) { e.used = performance.now(); return this.bot(e, alt, f) }
    const k = `${f.id}_${pose === 'win_b' ? 'win' : side ? 'r' : 'l'}${alt ? '2' : ''}`; let s = this.pics.get(k)
    if (!s) { const t = new THREE.TextureLoader().load(`/assets/stills/${k}.webp`); t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 4; s = new Still(t, pose); s.of = [f, pose, side]; this.pics.set(k, s); s.root.visible = false; this.stage.scene.add(s.root) }
    return s }
  swap() { const was = [], S = this.stage; for (const l of S.bots) { if (!l.bot.still) continue; const pose = l.bot.still, b = this.get(...l.bot.of); if (b.still) continue; l.bot.root.visible = false; l.bot = b; b.root.visible = true; was.push([l.slot, pose]) } return was }
  bot(e, alt, f) { const i = alt ? 1 : 0; if (!e.bots[i]) { const root = clone(e.gltf.scene); e.bots[i] = this.make(root, e.gltf.animations, e.id + '_'); e.bots[i].paint = this.repaint(root, e.key); e.bots[i].paint(alt ? f.paint : '') } return e.bots[i] }
  fetch(id) {
    let e = this.body.get(id); if (e) return e; e = { id, used: performance.now() }; this.body.set(id, e)
    e.done = this.load(`/assets/${id}.glb`).then(async g => {
      e.gltf = g; e.key = g.scene.userData.key || g.parser.json.scenes[0].extras?.key || [.5, .5, .5]; const tex = new Set()
      g.scene.traverse(o => { if (!o.isMesh) return; for (const t of ['map', 'normalMap', 'roughnessMap', 'emissiveMap']) if (o.material[t]) { tex.add(o.material[t]); if (t !== 'emissiveMap') o.material[t].anisotropy = 8 } })
      for (const t of tex) { this.stage.r.initTexture(t); await new Promise(ok => setTimeout(ok)) } // one a frame, so that the page keeps moving
      if (this.body.get(id) !== e) return this.free(e); e.tex = tex; e.bots = []; this.bot(e, false); this.trim(); this.ready?.(id)
    }).catch(x => { console.warn('no body for ' + id, x); e.gone = true }) // the picture stays
    return e }
  has(id) { return !!this.body.get(id)?.bots }
  async whole(f) { let e = this.fetch(f.id); if (e.gone) { this.body.delete(f.id); e = this.fetch(f.id) } await e.done; if (!e.bots) throw Error('no body for ' + f.id); e.used = performance.now(); return this.bot(e, false) } // the practice room: always the real one, also on phones
  trim(keep = this.keep || KEEP) { const l = [...this.body.values()].filter(e => e.bots && !e.bots.some(b => b?.root.visible)).sort((a, b) => a.used - b.used), n = [...this.body.values()].filter(e => e.bots).length; for (const e of l.slice(0, Math.max(0, n - keep))) { this.body.delete(e.id); this.free(e) } }
  free(e) { for (const b of e.bots || []) if (b) { this.stage.scene.remove(b.root, ...b.dots); b.mixer.uncacheRoot(b.mixer.getRoot()); b.root.traverse(o => { if (o.isMesh) o.material.dispose(); if (o.isSkinnedMesh) o.skeleton.dispose() }); b.dots.forEach(d => (d.geometry.dispose(), d.material.dispose())) }
    e.gltf?.scene.traverse(o => { if (o.isMesh) { o.geometry.dispose(); o.material.dispose() } }); for (const t of e.tex || []) { t.dispose(); t.image?.close?.() } e.bots = null }
  clear() { for (const [id, e] of this.body) { this.body.delete(id); if (e.bots) this.free(e) } for (const [k, s] of this.pics) { this.pics.delete(k); this.stage.scene.remove(s.root); s.free() } }
  all() { return [...[...this.body.values()].flatMap(e => e.bots || []).filter(Boolean), ...this.pics.values()] }
  // The second paint: the alpha of the colour map says where (tool/bodies.py), brightness and dirt of the first paint stay
  repaint(root, key) { const u = { to: { value: new THREE.Color() }, on: { value: 0 }, k: { value: key[0] * .2126 + key[1] * .7152 + key[2] * .0722 } }
    root.traverse(o => { if (!o.isMesh || !o.material.map) return; const m = o.material = o.material.clone(); m.onBeforeCompile = s => { s.uniforms.paintTo = u.to; s.uniforms.paintOn = u.on; s.uniforms.paintKey = u.k
      s.fragmentShader = s.fragmentShader.replace('#include <common>', '#include <common>\nuniform vec3 paintTo;uniform float paintOn,paintKey;').replace('#include <map_fragment>', `#include <map_fragment>
        { vec3 c=diffuseColor.rgb; diffuseColor.rgb=mix(c,paintTo*min(dot(c,vec3(.2126,.7152,.0722))/paintKey,1.5),clamp(diffuseColor.a*2.-1.,0.,1.)*paintOn); diffuseColor.a=1.; }`) }; m.customProgramCacheKey = () => 'body' })
    return hex => { u.on.value = hex ? 1 : 0; if (hex) u.to.value.set(hex) } }
}
