// His shadow. The robot is drawn once more as seen from the lamp, flat white; what is enclosed by him is filled (a gap between arm and body is no hole in a shadow), the edge is blurred twice (firm and soft),
// and floor and wall look it up. So the shadow is one closed, soft shape at every pixel density, firm at his feet and softer on the wall.
import * as THREE from 'three'
import { mix, smooth } from './math.js'
const N = 1024, SPAN = 3.5, LAYER = 3, G = 128 // G = size of the coarse grid on which the way out is searched
const VERT = 'varying vec2 u;void main(){u=uv;gl_Position=vec4(position.xy,0.,1.);}'
const pass = (frag, uni = {}) => new THREE.ShaderMaterial({ vertexShader: VERT, fragmentShader: 'varying vec2 u;uniform sampler2D t;uniform vec2 d;' + frag, uniforms: { t: { value: null }, d: { value: new THREE.Vector2() }, ...uni }, depthTest: false, depthWrite: false })
export class Shade {
  constructor(stage, bot) {
    this.st = stage; const rt = () => new THREE.WebGLRenderTarget(N, N, { minFilter: THREE.LinearFilter, magFilter: THREE.LinearFilter, depthBuffer: false }); this.a = new THREE.WebGLRenderTarget(N, N, { minFilter: THREE.LinearFilter, magFilter: THREE.LinearFilter }); this.b = rt(); this.firm = rt(); this.soft = rt()
    this.cam = new THREE.OrthographicCamera(-SPAN / 2, SPAN / 2, SPAN / 2, -SPAN / 2, .1, 14); this.cam.layers.set(LAYER); this.white = new THREE.MeshBasicMaterial({ color: '#fff', side: THREE.DoubleSide, toneMapped: false })
    bot.root.traverse(o => { if (o.isMesh && o.castShadow) o.layers.enable(LAYER) })
    const disc = m => `void main(){float v=${m ? '0.' : '1.'};for(int i=0;i<24;i++){float a=float(i)*2.39996,r=sqrt((float(i)+.5)/24.);v=${m ? 'max' : 'min'}(v,texture2D(t,u+vec2(cos(a),sin(a))*r*d).r);}gl_FragColor=vec4(v);}`
    this.grow = pass(disc(true)); this.shrink = pass(disc(false)); this.blur = pass('void main(){float s=0.,w=0.;for(int i=-8;i<=8;i++){float x=float(i)/8.,g=exp(-x*x*4.);s+=texture2D(t,u+d*x).r*g;w+=g;}gl_FragColor=vec4(s/w);}')
    // The way out: from every free cell of a coarse grid, look in eight directions; whoever sees the open or a cell that has already found it, is outside.
    // Three rounds go round every corner a robot can make. What never finds a way out is enclosed. Filling and opening fade over a fifth of a second.
    const near = () => new THREE.WebGLRenderTarget(G, G, { minFilter: THREE.NearestFilter, magFilter: THREE.NearestFilter, depthBuffer: false }); this.g0 = near(); this.g1 = near(); this.h0 = new THREE.WebGLRenderTarget(256, 256, { depthBuffer: false }); this.h1 = this.h0.clone(); this.c0 = this.h0.clone(); this.c1 = this.h0.clone()
    this.coarse = pass(`void main(){float v=0.;for(int i=0;i<9;i++)v=max(v,texture2D(t,u+(vec2(float(i%3),float(i/3))-1.)*.33/${G}.).r);gl_FragColor=vec4(step(.5,v),0.,0.,1.);}`)
    this.out = pass(`uniform float turn;void main(){vec4 c=texture2D(t,u);if(c.r>.5||c.g>.5){gl_FragColor=c;return;}float free=0.;for(int k=0;k<8&&free<.5;k++){float a=(float(k)+turn)*.7853982;vec2 s=vec2(cos(a),sin(a))/${G}.,p=u;free=1.;for(int i=0;i<44;i++){p+=s;if(p.x<0.||p.y<0.||p.x>1.||p.y>1.)break;vec4 q=texture2D(t,p);if(q.r>.5){free=0.;break;}if(q.g>.5)break;}}gl_FragColor=vec4(0.,free,0.,1.);}`, { turn: { value: 0 } })
    this.keep = pass(`uniform sampler2D old;uniform float k;void main(){float o=0.;for(int i=0;i<9;i++)o=max(o,texture2D(t,u+(vec2(float(i%3),float(i/3))-1.)/${G}.).g);gl_FragColor=vec4(mix(texture2D(old,u).r,1.-o,k));}`, { old: { value: null }, k: { value: 1 } })
    this.fill = pass('uniform sampler2D h,c;void main(){gl_FragColor=vec4(max(texture2D(t,u).r,max(texture2D(h,u).r,smoothstep(.35,.75,texture2D(c,u).r))));}', { h: { value: null }, c: { value: this.c0.texture } })
    this.quad = new THREE.Mesh(new THREE.PlaneGeometry(2, 2), this.blur); this.quad.frustumCulled = false; this.qs = new THREE.Scene(); this.qs.add(this.quad); this.qc = new THREE.Camera()
    this.u = { firm: { value: this.firm.texture }, soft: { value: this.soft.texture }, toLamp: { value: new THREE.Matrix4() }, mid: { value: new THREE.Vector3() }, lampDir: { value: new THREE.Vector3() } }
  }
  run(m, from, to, x, y) { m.uniforms.t.value = from.texture; m.uniforms.d.value.set(x / N * (this.k ?? 1), y / N * (this.k ?? 1)); this.quad.material = m; this.st.r.setRenderTarget(to); this.st.r.render(this.qs, this.qc) }
  // at = middle of the body on the stage; caps = [[from, to, radius] ...], his limbs: all of him has to fit into the picture the lamp takes, or his shadow ends in a straight cut.
  // Lying he is longer than he is high, so the picture is taken from lower down and gets as wide as he needs. The blur keeps its size on the stage
  render(scene, at, time = 0, caps = []) {
    const r = this.st.r, c = this.cam, k = this.st.key.position, d = this.u.lampDir.value.copy(k).normalize(); this.u.mid.value.set(at[0], mix(.95, .35, smooth((.80 - (at[1] || 9)) / .5)), at[2]); c.position.copy(this.u.mid.value).addScaledVector(d, 6); c.up.set(0, 1, 0); c.lookAt(this.u.mid.value); c.updateMatrixWorld(); let need = SPAN / 2; const e = c.matrixWorld.elements, M = this.u.mid.value; for (const [a, b, w] of caps) for (const p of [a, b]) for (const o of [0, 4]) need = Math.max(need, Math.abs((p[0] - M.x) * e[o] + (p[1] - M.y) * e[o + 1] + (p[2] - M.z) * e[o + 2]) + w + .20); this.k = SPAN / 2 / need; if (c.right !== need) { c.left = c.bottom = -need; c.right = c.top = need; c.updateProjectionMatrix() } this.u.toLamp.value.multiplyMatrices(c.projectionMatrix, c.matrixWorldInverse)
    const was = r.getRenderTarget(), auto = r.shadowMap.autoUpdate, tone = r.toneMapping, env = scene.environment; r.shadowMap.autoUpdate = false; scene.overrideMaterial = this.white; r.toneMapping = THREE.NoToneMapping; scene.environment = null
    r.setRenderTarget(this.a); r.clear(); r.render(scene, c); scene.overrideMaterial = null; scene.environment = env
    const dt = time - (this.was ?? -9); this.was = time; this.run(this.coarse, this.a, this.g0, 0, 0); for (let i = 0; i < 3; i++) { this.out.uniforms.turn.value = i * .33; this.run(this.out, this.g0, this.g1, 0, 0); [this.g0, this.g1] = [this.g1, this.g0] }
    this.keep.uniforms.old.value = this.h0.texture; this.keep.uniforms.k.value = dt < 0 || dt > .3 ? 1 : 1 - Math.exp(-dt * 9); this.run(this.keep, this.g0, this.h1, 0, 0); [this.h0, this.h1] = [this.h1, this.h0]; this.fill.uniforms.h.value = this.h0.texture
    // narrow bays (behind a letter they look like holes) are closed as well: a body, not a filigree
    this.run(this.grow, this.a, this.c1, 40, 40); this.run(this.shrink, this.c1, this.c0, 41, 41);
    this.run(this.fill, this.a, this.firm, 0, 0)
    this.run(this.grow, this.firm, this.b, 13, 13); this.run(this.shrink, this.b, this.a, 11, 11); this.run(this.blur, this.a, this.b, 5, 0); this.run(this.blur, this.b, this.firm, 0, 5); this.run(this.blur, this.firm, this.b, 17, 0); this.run(this.blur, this.b, this.soft, 0, 17)
    r.setRenderTarget(was); r.toneMapping = tone; r.shadowMap.autoUpdate = auto
  }
}
