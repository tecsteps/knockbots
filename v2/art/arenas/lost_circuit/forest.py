"""The trees of trees.py, grown in Blender from single leaves and rendered in Cycles under the sun of the arena: 16 of them on one picture with alpha.
    v2/tools/blender.sh v2/art/arenas/lost_circuit/forest.py WORK_DIR [draft] [cells=3,5]      writes WORK_DIR/textures/grove_bc.png
A picture stands upright and faces the road, the sun comes from the left: jungle.py never turns one round."""
import math, os, sys
import bpy, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import skylight, trees                                    # noqa: E402
argv = sys.argv[sys.argv.index('--') + 1:]; OUT, DRAFT = argv[0], 'draft' in argv; ONLY = [int(q) for a in argv if a.startswith('cells=') for q in a[6:].split(',')]; N = 512; OVER = 1 if DRAFT else 2; os.makedirs(f'{OUT}/textures/cells', exist_ok=True)
B = lambda P: np.stack([P[..., 0], -P[..., 2], P[..., 1]], -1)
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene
sc.render.engine = 'CYCLES'; sc.cycles.samples = 24 if DRAFT else 128; sc.cycles.use_denoising = False; sc.cycles.max_bounces = 6; sc.cycles.transmission_bounces = 4; sc.cycles.diffuse_bounces = 3; sc.cycles.pixel_filter_type = 'BLACKMAN_HARRIS'; sc.render.film_transparent = True; sc.render.resolution_x = sc.render.resolution_y = N * OVER; sc.render.image_settings.file_format = 'OPEN_EXR'; sc.render.image_settings.color_mode = 'RGBA'; sc.view_settings.view_transform = 'Raw'
cam = bpy.data.cameras.new('c'); cam.type = 'ORTHO'; cam.ortho_scale = 1.0; co = bpy.data.objects.new('c', cam); co.location = (0, -5, .5 - .012); co.rotation_euler = (math.pi / 2, 0, 0); sc.collection.objects.link(co); sc.camera = co
sun = bpy.data.lights.new('s', 'SUN'); sun.energy = 9.0; sun.color = (1, .88, .66); sun.angle = .012; so = bpy.data.objects.new('s', sun); from mathutils import Vector; so.rotation_euler = Vector(B(skylight.SUN[None])[0]).to_track_quat('Z', 'Y').to_euler(); sc.collection.objects.link(so)
w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; w.node_tree.nodes['Background'].inputs[0].default_value = (.40, .50, .50, 1); w.node_tree.nodes['Background'].inputs[1].default_value = .34


def material(name, through, rough):
    m = bpy.data.materials.new(name); m.use_nodes = True; t = m.node_tree; t.nodes.clear(); a = t.nodes.new('ShaderNodeAttribute'); a.attribute_name = 'col'; d = t.nodes.new('ShaderNodeBsdfDiffuse'); t.links.new(a.outputs['Color'], d.inputs[0]); o = t.nodes.new('ShaderNodeOutputMaterial'); last = d.outputs[0]
    if through:
        tr = t.nodes.new('ShaderNodeBsdfTranslucent'); k = t.nodes.new('ShaderNodeMix'); k.data_type = 'RGBA'; k.blend_type = 'MULTIPLY'; k.inputs['Factor'].default_value = 1; t.links.new(a.outputs['Color'], k.inputs['A']); k.inputs['B'].default_value = (1.9, 1.7, .55, 1); t.links.new(k.outputs['Result'], tr.inputs[0]); x = t.nodes.new('ShaderNodeMixShader'); x.inputs[0].default_value = through; t.links.new(last, x.inputs[1]); t.links.new(tr.outputs[0], x.inputs[2]); last = x.outputs[0]
        g = t.nodes.new('ShaderNodeBsdfGlossy'); g.inputs['Roughness'].default_value = rough; y = t.nodes.new('ShaderNodeMixShader'); y.inputs[0].default_value = .012; t.links.new(last, y.inputs[1]); t.links.new(g.outputs[0], y.inputs[2]); last = y.outputs[0]
    t.links.new(last, o.inputs[0]); return m


LEAF, WOOD = material('leaf', .40, .55), material('wood', 0, 1)
def add(V, F, col, mat):
    me = bpy.data.meshes.new('m'); V, F = np.asarray(V, 'f4'), np.asarray(F, 'i4'); me.vertices.add(len(V)); me.vertices.foreach_set('co', B(V).ravel()); me.loops.add(F.size); me.loops.foreach_set('vertex_index', F.ravel()); me.polygons.add(len(F)); me.polygons.foreach_set('loop_start', np.arange(len(F)) * F.shape[1]); me.update(); a = me.color_attributes.new('col', 'FLOAT_COLOR', 'POINT'); a.data.foreach_set('color', np.c_[np.asarray(col, 'f4'), np.ones(len(V), 'f4')].ravel()); me.materials.append(mat); o = bpy.data.objects.new('m', me); sc.collection.objects.link(o); return o


def leaves(P, D, L, wide, col, r, seg=1, face=None):
    """Folded blades at each point, open like a book along D. seg = 1: two triangles; more: a real outline, bent. face: direction the upper side looks to."""
    n = len(P); D = D / np.linalg.norm(D, axis=1, keepdims=True); q = r.normal(size=(n, 3)) if face is None else np.cross(D, face + r.normal(size=(n, 3)) * .45); S = np.cross(D, q) if face is None else q; S /= np.linalg.norm(S, axis=1, keepdims=True); U = np.cross(S, D); L = L[:, None]
    if seg == 1: V = np.stack([P, P + D * L * .45 + S * L * wide + U * L * .10, P + D * L - U * L * .08, P + D * L * .45 - S * L * wide + U * L * .10], 1).reshape(-1, 3); k = np.arange(n)[:, None] * 4; F = np.concatenate([k + [0, 1, 2], k + [0, 2, 3]], 0); add(V, F, np.repeat(col, 4, 0), LEAF); return
    V = []; T = np.linspace(0, 1, seg + 1); W = np.sin(np.pi * T ** .72) ** .85 * (1 - T ** 7); sag = r.uniform(.05, .30, (n, 1))
    for t, w in zip(T, W): m = P + D * L * t - U * L * sag * t * t; V += [m + S * L * wide * w + U * L * .16 * w * wide * 2, m, m - S * L * wide * w + U * L * .16 * w * wide * 2]
    V = np.stack(V, 1).reshape(-1, 3); K = 3 * (seg + 1); k = np.arange(n)[:, None] * K; F = np.concatenate([k + np.array(f) + 3 * j for j in range(seg) for f in ((0, 1, 4, 3), (1, 2, 5, 4))], 0); c = np.repeat(col, K, 0) * np.tile(np.array([1, 1.45, 1] * (seg + 1)), n)[:, None]; add(V, F, c, LEAF)


def spray(i):
    """The four sprays of the plants close by, each hangs from the middle of the upper edge: ficus, feathers, palm frond, climber (cells as in jungle.py: CELL)."""
    r = np.random.default_rng(70 + i); G = np.array([.045, .095, .022]); up = np.array([-.35, .55, .9]); bark = np.array([.10, .075, .045]); jit = lambda n, a=.28: np.exp(r.normal(0, a, (n, 1))) * (1 + r.uniform(-1, 1, (n, 1)) * np.array([[.30, .04, -.10]]))
    if i == 2:
        rib = np.stack([0 * (T := np.linspace(0, 1, 30)), .985 - .95 * T, .03 * np.sin(3 * T)], 1); tube(rib, .0065 * (1 - .8 * T), np.array([.14, .15, .05]), r, 6); f = np.repeat(np.linspace(.03, .985, 78), 2); sg = np.tile([-1, 1], 78); P = np.stack([0 * f, .985 - .95 * f, .03 * np.sin(3 * f)], 1); D = np.stack([sg * (1.0 - .55 * f), -.32 - .95 * f, r.uniform(-.25, .10, len(f))], 1); leaves(P, D, .455 * np.sin(np.pi * np.minimum(1, .17 + .85 * f)) ** .7 * r.uniform(.88, 1.08, len(f)), .034, G * .95 * jit(len(f), .20), r, 7, up); return
    P, D, L = [], [], []; many = {0: 9, 1: 15, 3: 4}[i]
    for b in range(many):
        a = (b - (many - 1) / 2) / many * {0: 2.1, 1: 2.3, 3: .9}[i] + r.uniform(-.08, .08); v = np.array([math.sin(a), -math.cos(a), r.uniform(-.25, .5)]); ln = r.uniform(.62, .92) * (1 - .22 * abs(a)); p = np.array([a * .03, .985, r.uniform(-.05, .05)]); N = {0: 18, 1: 34, 3: 13}[i]; Q = [p.copy()]
        for k in range(N):
            p = p + v * ln / N; v = v + np.array([-.25 * v[0] / N * 4, -.10, 0]) * .5 + r.normal(size=3) * .035; v /= np.linalg.norm(v); Q.append(p.copy()); f = k / N; sd = np.cross(v, up); sd /= np.linalg.norm(sd)
            for sg in (-1, 1):
                if abs(p[0]) > .44 or p[1] < .06 or (i != 1 and r.random() < .12): continue
                P.append(p.copy()); D.append(sd * sg * {0: .9, 1: 1.0, 3: .75}[i] + v * {0: .7, 1: .35, 3: .8}[i] + np.array([0, -.25, .1])); L.append({0: .115, 1: .070 * math.sin(.5 + 2.3 * f), 3: .19 * (1 - .45 * f)}[i] * r.uniform(.8, 1.2))
        tube(Q, np.linspace(.0055, .0015, len(Q)), bark if i != 3 else np.array([.10, .13, .05]), r, 5)
    leaves(np.array(P), np.array(D), np.array(L), {0: .27, 1: .19, 3: .40}[i], G * jit(len(P)), r, 6, up)


def tube(P, W, col, r, seg=7):
    P = np.asarray(P, float); T = np.gradient(P, axis=0); T /= np.linalg.norm(T, axis=1, keepdims=True) + 1e-9; X = np.cross(T, [0.01, .02, 1.0]); X /= np.linalg.norm(X, axis=1, keepdims=True); Y = np.cross(T, X); a = np.linspace(0, 2 * math.pi, seg, False); V = (P[:, None] + W[:, None, None] * (np.cos(a)[None, :, None] * X[:, None] + np.sin(a)[None, :, None] * Y[:, None])).reshape(-1, 3); F = [(j * seg + i, j * seg + (i + 1) % seg, (j + 1) * seg + (i + 1) % seg, (j + 1) * seg + i) for j in range(len(P) - 1) for i in range(seg)]; add(V, F, np.asarray(col)[None] * r.uniform(.6, 1.35, (len(V), 1)), WOOD)


def grow(i):
    kind = trees.CELLS[i][0]; r = np.random.default_rng(1700 + i * 7); C, limbs, col, n, L = trees.shape(kind, r); hue = r.uniform(-1, 1); col = np.array(col) * (1.05 + .25 * r.uniform(-1, 1)) * np.array([1 + .28 * hue, 1, 1 - .15 * hue]) * 1.5; bark = np.array([.17, .15, .12]) if kind in ('giant', 'dead', 'umbrella') else np.array([.085, .068, .046])
    for P, wd in limbs: t = np.linspace(0, 1, 14)[:, None]; Q = (1 - t) ** 2 * P[0] + 2 * t * (1 - t) * P[1] + t * t * P[2]; Q += .006 * np.stack([np.sin(t[:, 0] * 9 + i), 0 * t[:, 0], np.cos(t[:, 0] * 7)], 1); tube(Q, wd * (1 - .55 * t[:, 0]) * .8, bark, r)
    if kind == 'palms':
        for x, h, s in (((-.17, .60, .9), (.15, .74, 1.0), (.0, .86, 1.05)) if i % 2 else ((-.10, .84, 1.0), (.17, .56, .85))):
            T = np.linspace(0, 1, 20); q = np.stack([x * (1 + .5 * T * T), h * T, .05 * T], 1); tube(q, .0085 - .002 * T, bark * 1.3, r)
            for a in np.linspace(0, 6.28, 19, False) + r.uniform(0, 6):
                p = q[-1].copy(); e = r.uniform(-.35, 1.1); v = np.array((math.cos(a), .2 + e, math.sin(a))); v /= np.linalg.norm(v); l = .25 * s * r.uniform(.85, 1.1); K = 44; pts, dirs, ln = [], [], []; rib = [p.copy()]
                for k in range(K):
                    f = k / K; p = p + v * l / K; v = v + np.array((0, -.034, 0)); v /= np.linalg.norm(v); rib.append(p.copy()); sd = np.cross(v, [0, 1, 0]); sd /= np.linalg.norm(sd) + 1e-9
                    for sg in (-1, 1): pts.append(p.copy()); dirs.append(sd * sg * .8 + v * .55 + np.array((0, -.35 - .3 * f, 0)) + r.normal(size=3) * .06); ln.append(l * .34 * math.sin(math.pi * min(1, .14 + .88 * f)) ** .7)
                tube(np.array(rib[::4]), np.full(len(rib[::4]), .0012), col * 1.4, r, 4); leaves(np.array(pts), np.array(dirs), np.array(ln), .045, col[None] * r.uniform(.7, 1.3, (len(pts), 1)), r)
        return
    c = []      # every cluster falls apart into twigs of its own: some reach out, some are missing, sky and shade between them
    for x, y, z, a, b in C:
        for q in range(17): v = r.normal(size=3); v[1] = v[1] * .8 + .2; v /= np.linalg.norm(v); t = r.uniform(.40, 1.15); s = r.uniform(.17, .36); c.append((x + v[0] * a * t, y + v[1] * b * t * 1.2, z + v[2] * a * t, a * s, max(b * s * .8, a * s * .38), x, y - b, z))
    c = np.array(c); c = c[(np.abs(c[:, 0]) + c[:, 3] < .470) & (c[:, 1] + c[:, 4] < .970)]
    for q in c[::2]: a, b = q[[5, 6, 7]], q[:3]; t = np.linspace(0, 1, 5)[:, None]; tube(a + (b - a) * t + np.array([0, .02, 0]) * np.sin(math.pi * t), .0022 - .0014 * t[:, 0], bark * .8, r, 4)
    n = int(n * (17 if kind != 'dead' else 12)); L = L * .38; wt = c[:, 3] * c[:, 4]; k = r.choice(len(c), n, p=wt / wt.sum()); v = r.normal(size=(n, 3)); v[:, 1] += .25; v /= np.linalg.norm(v, axis=1, keepdims=True); rr = np.stack([c[k, 3], c[k, 4], c[k, 3]], 1); P = c[k, :3] + v * rr * r.uniform(.35, 1.1, (n, 1)); D = v * .9 + r.normal(size=(n, 3)) * .55 + np.array([0, -.30, 0]); tint = r.uniform(.72, 1.30, len(c))[k, None] * r.uniform(.75, 1.3, (n, 1)); warm = np.clip(r.normal(0, .5, len(c)), -1, 1)[k, None]; cc = col[None] * tint * (1 + warm * np.array([[.30, .05, -.10]]))
    if kind == 'bloom': f = (r.uniform(0, 1, len(c))[k] > .55) & (r.random(n) < .55); cc[f] = np.array([.30, .15, .045]) * tint[f]
    leaves(P, D, L * r.uniform(.65, 1.25, n), .24, cc, r)


def clear():
    for o in list(sc.collection.objects):
        if o.name.startswith('m'): me = o.data; bpy.data.objects.remove(o); bpy.data.meshes.remove(me)


def shoot(name):
    f = f'{OUT}/textures/cells/{name}.exr'; sc.render.filepath = f; bpy.ops.render.render(write_still=True); im = bpy.data.images.load(f); a = np.empty(4 * (N * OVER) ** 2, 'f4'); im.pixels.foreach_get(a); bpy.data.images.remove(im); a = a.reshape(N, OVER, N, OVER, 4).mean((1, 3)); np.save(f'{OUT}/textures/cells/{name}.npy', a); os.remove(f); q = a[a[..., 3] > .5]; print('cell', name, 'filled', round(float((a[..., 3] > .4).mean()), 3), 'light', q[:, :3].mean(0).round(3) if len(q) else 0, flush=True)


for i in range(len(trees.CELLS)):
    if not ONLY or i in ONLY: clear(); grow(i); shoot(i)
co.location = (0, -5, .5); so.data.energy = 3.5; so.data.angle = .35; w.node_tree.nodes['Background'].inputs[1].default_value = 1.0      # close by the engine lights the leaves itself: here only their own soft shade
for i in range(4): clear(); spray(i); shoot(f'spray{i}')
