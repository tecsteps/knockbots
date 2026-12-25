// Volt's lens for the living screen: a real optical block behind the front ring. Every layer sits at its own depth and is found by following the
// view ray into the barrel, so the iris, the blades and the glowing core shift against each other when he or the camera moves.
import * as THREE from 'three'
export class Eye {
  constructor(bot) {
    this.head = bot.bones.head; this.lidA = bot.bones.x_shutter_01; this.lidB = bot.bones.x_shutter_02; this.a0 = this.lidA.position.clone(); this.b0 = this.lidB.position.clone(); this.qa = this.lidA.quaternion.clone(); this.qb = this.lidB.quaternion.clone()
    const u = this.u = { look: { value: new THREE.Vector2() }, iris: { value: .5 }, focus: { value: 0 }, heat: { value: 0 }, shut: { value: new THREE.Vector2() }, glow: { value: 1 }, time: { value: 0 }, dead: { value: 0 }, cursor: { value: new THREE.Vector3(9, 9, 0) }, key: { value: new THREE.Vector3(-.5, .6, .6) }, spiral: { value: 0 }, near: { value: 0 }, flare: { value: 0 } }
    const m = new THREE.ShaderMaterial({ uniforms: u, vertexShader: `varying vec2 p;varying vec3 v;void main(){p=position.xy/${R};vec4 w=modelMatrix*vec4(position,1.);vec3 e=cameraPosition-w.xyz;mat3 m=mat3(modelMatrix);v=vec3(dot(e,normalize(m[0])),dot(e,normalize(m[1])),dot(e,normalize(m[2])));gl_Position=projectionMatrix*viewMatrix*w;}`, fragmentShader: FRAG })
    const g = new THREE.CircleGeometry(R, 72); this.disc = new THREE.Mesh(g, m); this.disc.position.set(0, C[0], C[1]); this.disc.renderOrder = 1; this.head.add(this.disc)
    // front element: a shallow dome that only adds reflections
    const dome = new THREE.SphereGeometry(.112, 48, 20, 0, Math.PI * 2, 0, .50); dome.rotateX(Math.PI / 2); dome.translate(0, 0, -.112 * Math.cos(.50))
    this.glass = new THREE.Mesh(dome, new THREE.MeshPhysicalMaterial({ color: 0, roughness: .03, metalness: 0, ior: 2.1, clearcoat: 1, clearcoatRoughness: .02, transparent: true, blending: THREE.CustomBlending, blendSrc: THREE.OneFactor, blendDst: THREE.OneFactor, blendSrcAlpha: THREE.ZeroFactor, blendDstAlpha: THREE.OneFactor, depthWrite: false, envMapIntensity: 1.5 }))
    this.glass.position.set(0, C[0], C[1] + .004); this.glass.renderOrder = 3; this.head.add(this.glass)
    // the round plates at his temples: in the second duel one of them flares in place of the lens
    this.temple = [1, -1].map(q => { const m = new THREE.ShaderMaterial({ uniforms: { k: { value: 0 } }, transparent: true, depthWrite: false, depthTest: false, side: THREE.DoubleSide, vertexShader: 'varying vec2 p;void main(){p=position.xy/.112;gl_Position=projectionMatrix*(viewMatrix*modelMatrix*vec4(0.,0.,0.,1.)+vec4(position.xy,.06,0.));}', fragmentShader: 'varying vec2 p;uniform float k;void main(){float r=length(p),c=smoothstep(.46,.40,r),h=smoothstep(1.,.3,r);vec3 o=mix(vec3(1.,.16,.02),mix(vec3(1.,.62,.16),vec3(1.,.97,.84),smoothstep(.36,.16,r)),c);gl_FragColor=vec4(o,max(c,h*h*.85)*k);\n#include <colorspace_fragment>\n}' }), o = new THREE.Mesh(new THREE.CircleGeometry(.112, 40), m); o.position.set(q * .098, .105, .035); o.frustumCulled = false; o.visible = false; o.renderOrder = 4; this.head.add(o); return o })
    bot.root.traverse(o => { if (o.isMesh && /^volt_head_glass/.test(o.name)) (this.old ??= []).push(o) })
  }
  on(v) { this.disc.visible = this.glass.visible = v; for (const o of this.old || []) o.visible = !v; for (const o of this.temple) o.visible = false; if (!v) { this.lidA.position.copy(this.a0); this.lidB.position.copy(this.b0); this.lidA.quaternion.copy(this.qa); this.lidB.quaternion.copy(this.qb) } }
  set(b, t, extra = {}) { // b: the performer
    const E = b.eye, u = this.u, l = E.lid.x, s = E.shut, up = Math.min(1, Math.max(l[0], s)), low = Math.min(1, Math.max(l[1], s * .9)), h = E.heat.x[0]
    u.look.value.set(b.look.eye.x[0], b.look.eye.x[1]); u.iris.value = E.iris.x[0]; u.focus.value = E.focus.x[0]; u.heat.value = h; u.shut.value.set(up, low); u.glow.value = E.glow * (1 - .75 * E.dead); u.time.value = t; u.dead.value = E.dead; Object.assign(this, extra); if (extra.cursor) u.cursor.value.set(...extra.cursor); if (extra.spiral != null) u.spiral.value = extra.spiral
    // every hit he took in the duel stays on him: the light flickers, the upper shutter has come loose
    const wear = this.wear = (this.wear || 0) + ((E.wear || 0) - (this.wear || 0)) * .12, n = Math.sin(t * 13.1) * Math.sin(t * 7.3 + 1) + .6 * Math.sin(t * 31), drop = wear > .2 && n > 1.25 - .22 * wear ? .35 : 1; u.glow.value *= drop * (1 - .06 * wear); this.fl = (this.fl || 0) + ((E.flare || 0) - (this.fl || 0)) * .5; u.flare.value = this.fl
    this.temple.forEach((o, i) => { const m = o.material.uniforms.k, on = Math.sign(E.cheek || 0) === (i ? -1 : 1) ? 1 : 0; m.value += (on - m.value) * (on ? .92 : .5); o.visible = m.value > .02; o.scale.setScalar(.9 + .12 * Math.sin(t * 40) * on) })
    { const c = Math.max(...this.temple.map(o => o.material.uniforms.k.value)), g = this.glass.material; g.specularIntensity = g.clearcoat = 1 - .85 * c; u.glow.value *= 1 - .45 * c } // and the lens steps back meanwhile: only one thing shines
    // the outer shutters are his brows
    const y = (up - .34) * .050, tilt = (l[2] - 7.5 * wear - (wear > .5 ? 1.2 * Math.sin(t * 23) * Math.max(0, n - .6) : 0)) * Math.PI / 180; this.lidA.position.set(this.a0.x, this.a0.y - y - .003 * wear, this.a0.z); this.lidA.quaternion.copy(this.qa).multiply(Q.setFromAxisAngle(Z, -tilt)); this.lidB.position.set(this.b0.x, this.b0.y + (low - .05) * .024, this.b0.z); this.lidB.quaternion.copy(this.qb).multiply(Q.setFromAxisAngle(Z, tilt * .4)) }
}
const R = .0525, C = [.097, .1535], Z = new THREE.Vector3(0, 0, 1), Q = new THREE.Quaternion()
const FRAG = `
varying vec2 p;varying vec3 v;uniform vec2 look,shut;uniform float iris,focus,heat,glow,time,dead,spiral,flare;uniform vec3 cursor,key;
#define PI 3.14159265
float h1(float n){return fract(sin(n*91.7)*4375.5);} float ss(float a,float b,float x){float t=clamp((x-a)/(b-a),0.,1.);return t*t*(3.-2.*t);}
float ns(vec2 q){vec2 i=floor(q),f=fract(q);f=f*f*(3.-2.*f);float n=i.x+i.y*57.;return mix(mix(h1(n),h1(n+1.),f.x),mix(h1(n+57.),h1(n+58.),f.x),f.y);}
float tri(vec2 q,vec2 a,vec2 b){vec2 e=b-a;return (e.x*(q.y-a.y)-e.y*(q.x-a.x))/length(e);} // > 0 on the left of an edge
void main(){
  vec3 d=normalize(v);vec2 k=-d.xy/max(d.z,.25);float px=length(vec2(dFdx(length(p)),dFdy(length(p))))*1.2+1e-4;
  vec3 cool=vec3(.05,.42,1.),ice=vec3(.36,.86,1.);vec3 warm=vec3(1.,.10,.01),amb=vec3(1.,.55,.12);vec3 A=mix(cool,warm,heat),B=mix(ice,amb,heat);
  float g=glow;vec3 col=vec3(0.);
  // the whole block turns with the gaze: nearer layers move further
  vec2 eye=vec2(look.x,-look.y)*1.05;
  // 1 barrel wall, seen at an angle, with fine threads
  float r=length(p),an=atan(p.y,p.x);vec2 q=p+k*.42-eye*.42;float rq=length(q);
  float wall=ss(.80,1.02,r);vec2 n=normalize(p+1e-4);float lit=.5+.5*dot(-n,normalize(key.xy));float thr=.5+.5*sin(r*150.);
  vec3 metal=vec3(.030,.031,.036)*(1.+1.6*lit*lit)+vec3(.10,.10,.11)*pow(lit,10.)*thr;metal*=.55;metal+=A*.020*ss(1.,.72,r)*g;
  // 2 ring of light segments, set back a little
  float seg=12.,aq=atan(q.y,q.x)/(2.*PI)*seg+focus*.35;float cell=abs(fract(aq)-.5),gap=ss(.455,.455-px*seg/(2.*PI*max(rq,.2)),cell);
  float ring=ss(.735,.735-px,rq)*ss(.60,.60+px,rq)*gap;float halo=exp(-pow((rq-.665)/.085,2.));
  float run=.86+.14*sin(floor(aq)*2.1+time*1.3);
  col+=metal*mix(.75,1.,wall);col*=1.-.55*ss(.80,.70,rq);
  col=mix(col,(B*.62+A*.55)*run*(1.05*g),ring);col+=A*halo*.26*g;
  // 3 iris blades
  vec2 c=p+k*.70-eye*.78;float rc=length(c),ac=atan(c.y,c.x),ap=mix(.125,.44,clamp(iris,0.,1.));
  float N=9.,tw=.55+iris*.5,edge=1e3,id=0.;for(float i=0.;i<9.;i++){float a=(i/N)*2.*PI+tw;vec2 m=vec2(cos(a),sin(a));float e=dot(c,m);if(-e+ap<edge){edge=-e+ap;id=i;}}
  float open=ss(-px,px,edge);
  float inr=ss(.575,.575-px*1.5,rc);
  float sw=ac*N/(2.*PI)+rc*2.2+tw,bl=fract(sw);vec3 blade=vec3(.020,.022,.027)+vec3(.075,.08,.09)*pow(1.-bl,3.)*(.35+.65*lit);blade+=vec3(.13)*ss(.05,.0,abs(bl-.03))*.35;blade+=B*.42*g*exp(edge*13.)*(1.-open);
  // 4 deep behind the blades: fresnel rings, filaments, a hot core
  vec2 w=p+k*1.45-eye*1.12;float rw=length(w),aw=atan(w.y,w.x);
  float fib=.55+.45*ns(vec2(aw*16.,rw*5.-time*.12)),fres=.5+.5*sin(rw*74.-focus*9.);
  vec3 deep=A*(.22+.75*exp(-rw*2.6))*(.62+.38*fib)*g+B*.30*fres*exp(-rw*4.5)*g;
  float core=.105+.030*iris+.012*focus+.20*flare;deep+=(B*1.5+.35)*exp(-pow(max(0.,rw-core)/.075,1.3))*g;deep=mix(deep,mix(vec3(.90,.985,1.),vec3(1.,.93,.72),heat)*1.35*g,ss(core+px*2.,core-px*2.,rw));
  float sp=ss(.25,-.25,abs(fract(aw/(2.*PI)+rw*2.6-time*1.6)-.5)*2.-.5);deep=mix(deep,mix(vec3(.004,.02,.05),B*1.3,sp),spiral);
  // shade of the blades on what lies behind them
  deep*=.45+.55*ss(-.02,.13,edge);
  col=mix(col,mix(blade,deep,open),inr);col=mix(col,vec3(.006),ss(px*1.5,0.,abs(rc-.585))*.8);
  // 5 inner lids, close under the glass: two steel shells
  vec2 l=p+k*.10;float bend=.20*(1.-l.x*l.x);float yu=mix(1.10,-.03,shut.x)+bend*(1.-shut.x*1.2),yl=mix(-1.10,-.03,shut.y)-bend*(1.-shut.y*1.2);
  float U=ss(-px,px,l.y-yu),Lw=ss(-px,px,yl-l.y),cov=max(U,Lw);float sh=max(ss(-.20,.02,l.y-yu),ss(-.20,.02,yl-l.y));col*=1.-.62*sh*(1.-cov);
  float dl=U>.5?l.y-yu:yl-l.y;vec3 lid=vec3(.045,.046,.052)*(.75+.9*lit)+vec3(.05)*ns(l*vec2(9.,60.))*.35;lid+=vec3(.42,.43,.45)*ss(.045,.0,abs(dl-.022))*(.25+.75*max(0.,key.y*.5+.5));lid*=.55+.45*ss(0.,.03,dl);lid*=1.-.6*ss(px*2.,0.,abs(dl-.19));lid+=A*.10*g*exp(-dl*22.);
  col=mix(col,lid,cov);
  // 6 the pointer, mirrored small in the glass
  if(cursor.z>.001){vec2 a=(p-cursor.xy)/.17;a.x=-a.x;float w=px/.17*1.4,in1=min(min(a.x,tri(a,vec2(0.,-1.),vec2(.27,-.74))),tri(a,vec2(.27,-.74),vec2(0.))),in2=min(min(tri(a,vec2(0.),vec2(.27,-.74)),tri(a,vec2(.27,-.74),vec2(.72,-.72))),tri(a,vec2(.72,-.72),vec2(0.)));
    float arrow=max(ss(-w,w,in1+.01),ss(-w,w,in2+.01)),o=1.-ss(.6,1.,length(p)),aura=exp(-dot(a-vec2(.25,-.45),a-vec2(.25,-.45))*2.2);col+=(B*.10*aura+vec3(.95,.98,1.)*arrow*.75)*cursor.z*o*(1.-cov*.7);}
  col+=flare*(vec3(1.,.80,.45)*(.55*halo+.9*exp(-rq*rq*3.2))+vec3(1.,.55,.2)*ring*.8)*(1.-cov);
  col*=mix(1.,.8,ss(.86,1.,r));
  gl_FragColor=vec4(col,1.);
  #include <tonemapping_fragment>
  #include <colorspace_fragment>
}`
