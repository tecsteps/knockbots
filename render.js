const gl = screen3d.getContext('webgl2', { alpha: true, antialias: true, premultipliedAlpha: false })
if (!gl) throw Error('WebGL 2 required')
const { sin, cos, PI, atan2, hypot, min, max, pow } = Math
const prog = gl.createProgram()
function shader(type, src) {
  const s = gl.createShader(type)
  gl.shaderSource(s, '#version 300 es\n' + src)
  gl.compileShader(s)
  if (!gl.getShaderParameter(s, gl.COMPILE_STATUS)) throw Error(gl.getShaderInfoLog(s))
  gl.attachShader(prog, s)
}
shader(
  gl.VERTEX_SHADER,
  `
layout(location=0) in vec3 p;
layout(location=1) in vec3 n;
layout(location=2) in mat4 model;
layout(location=6) in vec4 color;
uniform vec4 cam;
uniform float tilt,yaw;
out vec3 N,P,V,Q;
out vec4 C;
void main(){
 Q=p;
 P=(model*vec4(p,1.)).xyz;
 N=mat3(model)*(n/vec3(dot(model[0],model[0]),dot(model[1],model[1]),dot(model[2],model[2])));
 C=color;
 vec3 forward=vec3(sin(yaw),0.,cos(yaw));
 V=vec3(cam.x,cam.y+tilt*7.,0.)+7.*forward-P;
 float z=dot(V,forward),d=z+tilt*V.y;
 gl_Position=vec4(dot(V,vec3(-forward.z,0.,forward.x))*cam.z/cam.w,(-V.y+tilt*z)*cam.z,d*1.01-.5,d);
}`,
)
shader(
  gl.FRAGMENT_SHADER,
  `
precision highp float;
in vec3 N,P,V,Q;
uniform vec4 floorInfo,blast;
in vec4 C;
uniform vec3 rim;
out vec4 frag;
float hash(vec2 p){return fract(sin(dot(p,vec2(123.4,79.7)))*4375.71);}
float noise(vec2 p){
 vec2 a=floor(p),b=fract(p);b=b*b*(3.-2.*b);
 return mix(mix(hash(a),hash(a+vec2(1,0)),b.x),mix(hash(a+vec2(0,1)),hash(a+vec2(1,1)),b.x),b.y);
}
void main(){
 if(C.a<=-2.){
  vec2 q=Q.xy*2.,p=q*2.7+P.xy*4.;
  float cloud=.61*noise(p)+.26*noise(p*2.4)+.13*noise(p*6.);
  float a=1.-smoothstep(.0,.96,length(q)+.55*(.49-cloud));
  frag=vec4(C.rgb*(.62+cloud*.62+q.y*.22),a*(-C.a-2.));
  return;
 }
 if(C.a>=3.){
  float r=length(Q.xy)*2.;
  float halo=pow(max(0.,1.-r),3.)+.39*exp(-abs(Q.y)*63.)*max(0.,1.-r);
  frag=vec4(C.rgb*halo*(C.a-3.),0.);
  return;
 }
 vec3 n=normalize(N),v=normalize(V),r=reflect(-v,n);
 float edge=pow(1.-abs(clamp(dot(n,v),-1.,1.)),3.);
 vec3 col=C.rgb;
 vec3 q=abs(Q);
 float seam=max(min(q.x,q.y),min(max(q.x,q.y),q.z));
 float grain=fract(52.982*fract(dot(floor(Q.xy*280.+Q.z*200.),vec2(.06711,.00583))));
 float wear=smoothstep(.415,.5,seam)*smoothstep(.72,.93,grain);
 float bevelLight=pow(max(0.,dot(r,normalize(vec3(-.5,.75,.3)))),14.);

 float key=dot(n,normalize(vec3(-.6,.9,.45)));
 float light=.48+.36*n.y+.49*max(0.,key)+.14*smoothstep(.22,.26,key);
 vec3 spec=vec3(.75,.87,1.)*(.46*smoothstep(.47,.52,r.y)+.43*smoothstep(.91,.935,r.y)+.25*smoothstep(.97,.98,abs(r.x)));
 spec+=rim*.54*smoothstep(.68,.72,-r.y);
 vec3 lit=col*light+vec3(.009,.013,.028)+spec*(.115+.54*col)+edge*(rim*.52+.28)+rim*pow(max(0.,dot(n,normalize(vec3(.8,.6,-.5)))),5.)*.46;
 lit*=.85+.27*Q.y+.031*grain;
 float fresnel=1.-abs(dot(n,v));
 vec3 bounce=vec3(.39,.52,1.)*smoothstep(.72,.86,-r.y);
 lit+=bounce*(.07+.21*fresnel);
 lit+=vec3(.97,.58,.35)*pow(max(0.,dot(r,normalize(vec3(.85,.21,-.51)))),18.)*.56;
 lit+=vec3(.72,.88,1.)*smoothstep(.62,.95,fresnel)*(.28+.31*max(0.,n.y));
 lit+=vec3(.88,.9,1.)*.22*smoothstep(.86,.94,r.z)*smoothstep(.21,.24,r.y);
 lit=mix(vec3(dot(lit,vec3(.21,.72,.07))),lit,1.11);
 float strip=pow(max(0.,dot(r,normalize(vec3(.74,.61,.23)))),32.);
 lit+=strip*(rim*.43+.27);
 lit+=vec3(.69,.87,1.)*pow(max(0.,dot(r,normalize(vec3(-.69,.67,-.23)))),55.)*.81;
 lit+=rim*.24*pow(1.-abs(n.z),4.)*max(.0,n.y+.3);
 lit*=.92+.19*smoothstep(-.4,.33,Q.z);

 lit+=vec3(.69,.85,1.)*(.44*bevelLight+wear*.19);
 lit+=vec3(1.,.74,.51)*smoothstep(.1,.13,r.y)*(1.-smoothstep(.18,.24,r.y))*.154;
 lit*=1.-smoothstep(.325,.465,seam)*.17;
 if(P.y<.01&&n.y>.95){
  float panel=abs(fract(P.x/1.35+.5)-.5);
  float circle=abs(length(P.xz)-1.44);
  float band=1.-smoothstep(.009,.021,circle);
  float paint=step(.437,panel)*step(.89,abs(P.z))*step(abs(P.z),1.52);
  float mark=max(band,paint);
  float grit=fract(sin(dot(floor(P.xz*154.),vec2(12.9898,78.233)))*43758.55);
  lit=col*(.54+.12*grit)+rim*.12;
  lit+=vec3(.6,.69,.8)*mark*(.18+.16*grit);
  lit+=rim*(.4*exp(-abs(abs(P.z)-1.8)*7.)+.22*exp(-abs(P.z+2.6)*6.));
  lit*=1.-.52*exp(-min(abs(P.x-floorInfo.x),abs(P.x-floorInfo.y))*2.-abs(P.z)*1.3);
  lit+=rim*.15*sin(3.*P.x+P.z*.7)*sin(3.*P.x+P.z*.7);
 }

 // Local-space scars remain fixed on articulated armor when it moves.
 if(C.a>.01 && C.a<1.){
   vec2 uv=Q.xy+Q.z*vec2(.74,-.45);
   float dent=length((uv-vec2(.17,.13))*vec2(1.,1.62));
   float dip=1.-smoothstep(.025,.17,dent);
   float cut=abs(fract(dot(uv,vec2(2.2,-4.8))+.05*grain)-.5);
   float lines=(1.-smoothstep(.015,.048,cut))*smoothstep(.11,.34,uv.x+uv.y);
   float chips=smoothstep(.33,.51,seam)*smoothstep(.53,1.,grain);
   float scar=clamp((chips*1.46+lines+dip*.57)*C.a*1.6,0.,1.);
   lit=mix(lit,vec3(.25,.31,.39)+spec*.56+grain*.14,scar);
   lit*=1.-C.a*(.46*dip+.18*lines);
   lit+=C.a*vec3(.31,.38,.45)*(1.-smoothstep(.003,.017,abs(dent-.115)))*max(0.,-uv.y+.2);
 }
 vec3 toLight=blast.xyz-P;
 lit+=mix(vec3(1.,.58,.23),rim,step(blast.z,0.))*blast.w*(.27+.73*max(0.,dot(n,normalize(toLight))))/(.32+dot(toLight,toLight)*3.);
 float ao=smoothstep(.04,.31,P.y);
 if(P.y>.013)lit*=.67+.33*ao;
 if(C.a>=1.)lit=col*C.a;
 if(C.a<0.)lit=col;
 frag=vec4(lit,C.a<0.?-C.a:1.);
}`,
)
gl.linkProgram(prog)
if (!gl.getProgramParameter(prog, gl.LINK_STATUS)) throw Error(gl.getProgramInfoLog(prog))
gl.useProgram(prog)
gl.enable(gl.DEPTH_TEST)
const uniform = (k) => gl.getUniformLocation(prog, k),
  camera = uniform('cam'),
  tint = uniform('rim'),
  impact = uniform('blast'),
  orbit = uniform('yaw'),
  pitch = uniform('tilt'),
  floorInfo = uniform('floorInfo')
const batches = []
function soften(vertices, factor) {
  const normals = new Map()
  const key = (i) =>
    vertices
      .slice(i, i + 3)
      .map((v) => Math.round(v * 1000))
      .join(',')
  for (let i = 0; i < vertices.length; i += 6) {
    const k = key(i),
      n = normals.get(k) || [0, 0, 0],
      l = hypot(...vertices.slice(i + 3, i + 6)) || 1
    for (let j = 0; j < 3; j++) n[j] += vertices[i + 3 + j] / l
    normals.set(k, n)
  }
  for (let i = 0; i < vertices.length; i += 6) {
    const n = normals.get(key(i)),
      l = hypot(...n) || 1,
      d = hypot(...vertices.slice(i + 3, i + 6)) || 1
    for (let j = 0; j < 3; j++)
      vertices[i + 3 + j] = (vertices[i + 3 + j] / d) * (1 - factor) + (factor * n[j]) / l
  }
  return vertices
}
function mesh(vertices) {
  const vao = gl.createVertexArray()
  gl.bindVertexArray(vao)
  gl.bindBuffer(gl.ARRAY_BUFFER, gl.createBuffer())
  gl.bufferData(gl.ARRAY_BUFFER, new Float32Array(vertices), gl.STATIC_DRAW)
  for (let i = 0; i < 2; i++) {
    gl.enableVertexAttribArray(i)
    gl.vertexAttribPointer(i, 3, gl.FLOAT, false, 24, i * 12)
  }
  const buf = gl.createBuffer(),
    data = new Float32Array(20 * 2048)
  gl.bindBuffer(gl.ARRAY_BUFFER, buf)
  gl.bufferData(gl.ARRAY_BUFFER, data.byteLength, gl.DYNAMIC_DRAW)
  for (let i = 0; i < 5; i++) {
    gl.enableVertexAttribArray(i + 2)
    gl.vertexAttribPointer(i + 2, 4, gl.FLOAT, false, 80, i * 16)
    gl.vertexAttribDivisor(i + 2, 1)
  }
  return batches.push({ vao, buf, data, count: 0, len: vertices.length / 6 }) - 1
}
function bevel(b) {
  const verts = [],
    sign = [-1, 1]
  function face(n, ...points) {
    for (const i of points.length == 4 ? [0, 1, 2, 2, 3, 0] : [0, 1, 2]) verts.push(...points[i], ...n)
  }
  for (let i = 0; i < 3; i++)
    for (let s of sign) {
      const pt = (x, y, z) => (i == 0 ? [x, y, z] : i == 1 ? [z, x, y] : [y, z, x]),
        h = 0.5 - b
      face(pt(s, 0, 0), pt(0.5 * s, h, h), pt(0.5 * s, -h, h), pt(0.5 * s, -h, -h), pt(0.5 * s, h, -h))
      for (let t of sign)
        face(
          pt(s, t, 0),
          pt(0.5 * s, h * t, h),
          pt(h * s, 0.5 * t, h),
          pt(h * s, 0.5 * t, -h),
          pt(0.5 * s, h * t, -h),
        )
    }
  for (let x of sign)
    for (let y of sign)
      for (let z of sign) {
        let h = 0.5 - b
        face([x, y, z], [x * 0.5, y * h, z * h], [x * h, y * 0.5, z * h], [x * h, y * h, z * 0.5])
      }
  return mesh(soften(verts, b > 0.05 ? 0.19 : 0.035))
}
function lathe(profile, sides) {
  const v = []
  for (let i = 0; i < sides; i++)
    for (let j = 1; j < profile.length; j++) {
      const [a, y] = profile[j - 1],
        [b, z] = profile[j],
        t = ((i + 0.5) * 2 * PI) / sides
      for (let k of [0, 1, 2, 2, 3, 0]) {
        let u = ((i + (k == 1 || k == 2)) * 2 * PI) / sides,
          r = k < 2 ? a : b
        v.push(r * cos(u), k < 2 ? y : z, r * sin(u), (z - y) * cos(t), a - b, (z - y) * sin(t))
      }
    }
  return mesh(soften(v, profile.length > 7 ? 0.98 : 0.31))
}
const kasa = lathe(
    [
      [0, -0.5],
      [0.5, -0.5],
      [0.078, 0.5],
      [0, 0.5],
    ],
    24,
  ),
  box = bevel(0.09),
  plate = bevel(0.024),
  tube = lathe(
    [
      [0, -0.5],
      [0.42, -0.5],
      [0.5, -0.4],
      [0.5, 0.4],
      [0.42, 0.5],
      [0, 0.5],
    ],
    16,
  ),
  orb = lathe(
    Array.from({ length: 9 }, (_, i) => [sin((i * PI) / 8) / 2, -cos((i * PI) / 8) / 2]),
    14,
  ),
  horn = lathe(
    [
      [0, -0.5],
      [0.5, -0.5],
      [0, 0.5],
    ],
    7,
  ),
  ring = lathe(
    [
      [0.36, -0.5],
      [0.5, -0.5],
      [0.5, 0.5],
      [0.36, 0.5],
      [0.36, -0.5],
    ],
    20,
  )
const identity = [1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1]
function tr(m, x = 0, y = 0, z = 0, rz = 0, ry = 0, rx = 0) {
  const a = cos(rz),
    b = sin(rz),
    c = cos(ry),
    d = sin(ry),
    e = cos(rx),
    f = sin(rx)
  const o = identity.slice()
  for (let i = 0; i < 3; i++) {
    const u = m[i],
      v = m[4 + i],
      w = m[8 + i],
      l = a * u + b * v,
      h = -b * u + a * v,
      k = d * l + c * w
    o[i] = c * l - d * w
    o[i + 4] = e * h + f * k
    o[i + 8] = -f * h + e * k
    o[i + 12] = x * u + y * v + z * w + m[i + 12]
  }
  return o
}
const flare = mesh([
  -0.5, -0.5, 0, 0, 0, 1, 0.5, -0.5, 0, 0, 0, 1, 0.5, 0.5, 0, 0, 0, 1, -0.5, -0.5, 0, 0, 0, 1, -0.5, 0.5, 0,
  0, 0, 1, 0.5, 0.5, 0, 0, 0, 1,
])
const vapor = mesh([
  -0.5, -0.5, 0, 0, 0, 1, 0.5, -0.5, 0, 0, 0, 1, 0.5, 0.5, 0, 0, 0, 1, -0.5, -0.5, 0, 0, 0, 1, -0.5, 0.5, 0,
  0, 0, 1, 0.5, 0.5, 0, 0, 0, 1,
])
function smoke(m, x, y, z, t, s, power = 1, color = 0xc4d2e7) {
  for (let i = 0; i < 13; i++) {
    const u = (t * 1.12 + i / 13 + s * 0.15 + 1) % 1,
      angle = t * 2 + u * 5 + s
    const p = tr(
      m,
      x - u * u * 0.36 + 0.069 * sin(angle) * u,
      y + 0.664 * u * power,
      z + 0.056 * cos(angle) * u,
    )
    const size = (0.132 + u * 0.415) * power
    draw(
      vapor,
      identity,
      color,
      size,
      size * 1.24,
      1,
      p[12],
      p[13],
      p[14],
      angle,
      0,
      0,
      -2 - 0.48 * (1 - u) ** 1.4,
    )
  }
}
function aura(x, y, z, color, size, energy = 1) {
  draw(flare, identity, color, size, size, 1, x, y, z, 0, 0, 0, 3 + energy)
}
let scuff = 0, flash = 0,
  emit = false
function draw(shape, m, color, w, h, d, x = 0, y = 0, z = 0, rz = 0, ry = 0, rx = 0, glow = 0) {
  const batch = batches[shape],
    data = batch.data
  let j = batch.count++ * 20
  if (x || y || z || rz || ry || rx) m = tr(m, x, y, z, rz, ry, rx)
  if (emit && glow >= 1.16 && glow < 3 && shape != flare) {
    const scale = hypot(m[0], m[1], m[2]) * max(w, h, d)
    aura(m[12], m[13], m[14] + scale * 0.48, color, min(0.79, scale * 2.72), color === 0x61e3ff ? 0.37 : 0.64)
  }
  for (let i = 0; i < 12; i++) data[j++] = m[i] * (i < 4 ? w : i < 8 ? h : d)
  data[j++] = m[12]
  data[j++] = m[13]
  data[j++] = m[14]
  data[j++] = 1
  data[j++] = (color >> 16) / 255 + flash
  data[j++] = ((color >> 8) & 255) / 255 + flash
  data[j++] = (color & 255) / 255 + flash
  data[j] = emit && glow===0 ? scuff : glow
}
function flush() {
  for (let b of batches)
    if (b.count && b !== batches[flare] && b !== batches[vapor]) {
      gl.bindVertexArray(b.vao)
      gl.bindBuffer(gl.ARRAY_BUFFER, b.buf)
      gl.bufferSubData(gl.ARRAY_BUFFER, 0, b.data, 0, b.count * 20)
      gl.drawArraysInstanced(gl.TRIANGLES, 0, b.len, b.count)
      b.count = 0
    }
}
function highlights() {
  const fog = batches[vapor]
  if (fog.count) {
    gl.enable(gl.BLEND)
    gl.blendFuncSeparate(gl.SRC_ALPHA, gl.ONE_MINUS_SRC_ALPHA, gl.ONE, gl.ONE_MINUS_SRC_ALPHA)
    gl.depthMask(false)
    gl.bindVertexArray(fog.vao)
    gl.bindBuffer(gl.ARRAY_BUFFER, fog.buf)
    gl.bufferSubData(gl.ARRAY_BUFFER, 0, fog.data, 0, fog.count * 20)
    gl.drawArraysInstanced(gl.TRIANGLES, 0, fog.len, fog.count)
    fog.count = 0
    gl.depthMask(true)
    gl.disable(gl.BLEND)
  }
  const b = batches[flare]
  if (!b.count) return
  gl.enable(gl.BLEND)
  gl.blendFuncSeparate(gl.ONE, gl.ONE, gl.ONE, gl.ONE)
  gl.depthMask(false)
  gl.bindVertexArray(b.vao)
  gl.bindBuffer(gl.ARRAY_BUFFER, b.buf)
  gl.bufferSubData(gl.ARRAY_BUFFER, 0, b.data, 0, b.count * 20)
  gl.drawArraysInstanced(gl.TRIANGLES, 0, b.len, b.count)
  b.count = 0
  gl.depthMask(true)
  gl.disable(gl.BLEND)
}
// Reduce fill cost only after sustained misses. Keep simulation, HUD and controls at native rates.
class RenderBudget {
  scale = 1
  samples = 0
  misses = 0
  stable = 0
  recovery = 6

  sample(ms) {
    if (ms <= 0 || ms > 150) return
    this.samples++
    if (ms > 20) this.misses++
    if (this.samples < 45) return
    if (this.misses >= 5) {
      // If a recovery probe immediately failed, wait longer before trying again.
      if (this.stable === 0 && this.scale < 1) this.recovery = Math.min(24, this.recovery * 2)
      this.scale = Math.max(0.625, this.scale - 0.125)
      this.stable = 0
    } else if (this.misses <= 1) {
      if (++this.stable >= this.recovery) {
        this.scale = Math.min(1, this.scale + 0.125)
        this.stable = 0
        if (this.scale === 1) this.recovery = 6
      }
    } else this.stable = 0
    this.samples = this.misses = 0
  }
}
const renderBudget = new RenderBudget()

function begin(x, y, scale, tilt, rim, yaw = 0, thumbnail = 0) {
  gl.uniform1f(orbit, yaw)
  gl.uniform4f(impact, 0, 0, 0, 0)
  const ratio = min(devicePixelRatio, 1920 / innerWidth, 1200 / innerHeight) * renderBudget.scale
  let w = thumbnail || Math.round(innerWidth * ratio),
    h = thumbnail || Math.round(innerHeight * ratio)
  if (screen3d.width != w || screen3d.height != h) {
    screen3d.width = w
    screen3d.height = h
  }
  gl.viewport(0, 0, w, h)
  gl.clear(gl.COLOR_BUFFER_BIT | gl.DEPTH_BUFFER_BIT)
  gl.uniform4f(camera, x, y, scale, w / h)
  gl.uniform1f(pitch, tilt)
  gl.uniform3fv(tint, rim)
}
// Faceted armor shells built from cross-sections [height, xRadius, zRadius, forwardOffset].
function shell(sections, sides = 10) {
  const vertices = []
  const point = ([y, w, d, x = 0], i) => [
    x + w * cos(((i + 0.5) * 2 * PI) / sides),
    y,
    d * sin(((i + 0.5) * 2 * PI) / sides),
  ]
  for (let i = 0; i < sides; i++)
    for (let j = 1; j < sections.length; j++) {
      const a = point(sections[j - 1], i),
        b = point(sections[j - 1], i + 1),
        c = point(sections[j], i + 1),
        d = point(sections[j], i)
      const u = c.map((x, k) => x - a[k]),
        v = d.map((x, k) => x - b[k])
      const n = u.map((_, k) => u[(k + 2) % 3] * v[(k + 1) % 3] - u[(k + 1) % 3] * v[(k + 2) % 3])
      for (let pt of [a, b, c, a, c, d]) vertices.push(...pt, ...n)
    }
  return mesh(soften(vertices, sides >= 10 ? 0.78 : 0.54))
}
const armor = shell(
  [
    [-0.5, 0, 0],
    [-0.5, 0.34, 0.34],
    [-0.39, 0.45, 0.42],
    [0.22, 0.55, 0.5, 0.04],
    [0.42, 0.51, 0.47, 0.03],
    [0.5, 0.36, 0.33],
    [0.5, 0, 0],
  ],
  8,
)
const helm = shell(
  [
    [-0.5, 0, 0],
    [-0.5, 0.31, 0.32, 0.09],
    [-0.17, 0.48, 0.46],
    [0.23, 0.51, 0.5],
    [0.42, 0.4, 0.43, -0.033],
    [0.5, 0.22, 0.26],
    [0.5, 0, 0],
  ],
  12,
)
const skirt = shell(
  [
    [-0.5, 0, 0],
    [-0.5, 0.56, 0.52],
    [-0.27, 0.53, 0.49],
    [0.46, 0.34, 0.34, 0.06],
    [0.5, 0, 0],
  ],
  8,
)
