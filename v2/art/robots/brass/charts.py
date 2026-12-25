"""UV charts for machine parts. Smart-project cuts plates and tubes into strips;
here a plate stays one chart with its folded rim and a tube becomes one ribbon.

1. edges sharper than SHARP split a part into smooth patches (plates: none),
2. a patch that is a tube is cut along the shortest line between its ends,
3. closed or strongly wrapped patches fall back to smart-project,
4. charts that come out folded are redone by smart-project."""
import heapq
import math
import bmesh
import bpy
import numpy as np
from kit import bake

SHARP, SOFT = math.radians(62), math.radians(38)


def _patches(bm):
    seen, out = [False] * len(bm.faces), []
    for f0 in bm.faces:
        if seen[f0.index]:
            continue
        seen[f0.index], st, isl = True, [f0], []
        while st:
            f = st.pop()
            isl.append(f)
            for e in f.edges:
                if e.seam or len(e.link_faces) != 2:
                    continue
                g = e.link_faces[0] if e.link_faces[1] is f else e.link_faces[1]
                if not seen[g.index]:
                    seen[g.index] = True
                    st.append(g)
        out.append(isl)
    return out


def _loops(isl):
    """Boundary vertex loops of a patch and its Euler characteristic."""
    fs = set(isl)
    es = {e for f in isl for e in f.edges}
    vs = {v for f in isl for v in f.verts}
    rim = [e for e in es if e.seam or len(e.link_faces) != 2 or not all(g in fs for g in e.link_faces)]
    adj = {}
    for e in rim:
        a, b = e.verts
        adj.setdefault(a, []).append(b)
        adj.setdefault(b, []).append(a)
    loops, done = [], set()
    for v in adj:
        if v in done:
            continue
        st, q = [v], set()
        while st:
            x = st.pop()
            if x in q:
                continue
            q.add(x)
            st += adj[x]
        done |= q
        loops.append(q)
    return loops, len(vs) - len(es) + len(isl), es


def _cut(isl, a, b, es):
    """Mark the shortest edge path between vertex sets a and b as seam."""
    dist, prev = {v: 0.0 for v in a}, {}
    heap = [(0.0, v.index, v) for v in a]
    heapq.heapify(heap)
    while heap:
        d, _, v = heapq.heappop(heap)
        if d > dist.get(v, 1e9):
            continue
        if v in b:
            while v in prev:
                e, v = prev[v]
                e.seam = True
            return
        for e in v.link_edges:
            if e in es:
                w = e.other_vert(v)
                q = d + e.calc_length()
                if q < dist.get(w, 1e9):
                    dist[w], prev[w] = q, (e, v)
                    heapq.heappush(heap, (q, w.index, w))


def _facing(isl):
    n = sum((f.normal * f.calc_area() for f in isl), start=isl[0].normal * 0)
    return n.length / max(sum(f.calc_area() for f in isl), 1e-12)


def seams(ob):
    """Mark seams; returns face indices that need smart-project."""
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    bm.faces.ensure_lookup_table()
    bm.verts.index_update()
    for e in bm.edges:
        e.seam = False
    left = set()
    for part in _patches(bm):
        loops, chi, es = _loops(part)
        if loops and _facing(part) > .42:          # plate, bracket face, panel: one chart with its rim
            if chi + len(loops) == 2:
                continue
        for f in part:
            for e in f.edges:
                if len(e.link_faces) == 2 and e.link_faces[0].normal.angle(e.link_faces[1].normal, 0) > SHARP:
                    e.seam = True
    for part in _patches(bm):                      # chamfered solids: open them along their chamfers
        if not _loops(part)[0]:
            for f in part:
                for e in f.edges:
                    if len(e.link_faces) == 2 and e.link_faces[0].normal.angle(e.link_faces[1].normal, 0) > SOFT:
                        e.seam = True
    for part in _patches(bm):
        loops, chi, es = _loops(part)
        if not loops or chi + len(loops) != 2:     # closed or with handles
            left |= {f.index for f in part}
            continue
        flat = _facing(part)
        if len(loops) == 1 and flat < .30:
            left |= {f.index for f in part}
        elif len(loops) >= 2 and flat < .55:
            big = sorted(loops, key=len)[::-1]
            _cut(part, big[0], big[1], es)
            if len(loops) > 2:
                left |= {f.index for f in part}
    bm.to_mesh(ob.data)
    bm.free()
    return left


def _select_faces(obs, sel):
    """sel: {object: bool array}; leaves edit mode on with only those faces selected."""
    bake._select(obs)
    for o in obs:
        me = o.data
        me.vertices.foreach_set('select', np.zeros(len(me.vertices), bool))
        me.edges.foreach_set('select', np.zeros(len(me.edges), bool))
        me.polygons.foreach_set('select', sel[o])
    bpy.context.scene.tool_settings.mesh_select_mode = (False, False, True)
    bpy.ops.object.mode_set(mode='EDIT')
    bpy.context.scene.tool_settings.use_uv_select_sync = True


def _smart(obs, sel):
    if not any(s.any() for s in sel.values()):
        return
    _select_faces(obs, sel)
    bpy.ops.uv.smart_project(angle_limit=math.radians(66), island_margin=0, area_weight=0, correct_aspect=False)
    bpy.ops.object.mode_set(mode='OBJECT')


def signed(o):
    uv = np.empty(len(o.data.loops) * 2, 'f')
    o.data.uv_layers.active.data.foreach_get('uv', uv)
    u = uv.reshape(-1, 3, 2)
    p, q = u[:, 1] - u[:, 0], u[:, 2] - u[:, 0]
    return (p[:, 0] * q[:, 1] - p[:, 1] * q[:, 0]) / 2


def islands(o):
    """Island id per triangle from shared UV corners."""
    n = len(o.data.polygons)
    uv, vi = np.empty(n * 6, 'f'), np.empty(n * 3, 'i')
    o.data.uv_layers.active.data.foreach_get('uv', uv)
    o.data.loops.foreach_get('vertex_index', vi)
    key = np.c_[vi, np.round(uv.reshape(-1, 2) * 1e5).astype(np.int64)]
    _, inv = np.unique(key, axis=0, return_inverse=True)
    par = np.arange(inv.max() + 1)
    t = inv.reshape(-1, 3)

    def find(x):
        while par[x] != x:
            par[x] = par[par[x]]
            x = par[x]
        return x
    for a, b, c in t:
        ra, rb, rc = find(a), find(b), find(c)
        par[rb] = ra
        par[rc] = ra
    return np.array([find(a) for a in t[:, 0]])


def unwrap(obs):
    for o in obs:
        if not o.data.uv_layers:
            o.data.uv_layers.new(name='UVMap')
    left = {o: seams(o) for o in obs}
    sel = {}
    for o in obs:
        s = np.ones(len(o.data.polygons), bool)
        s[list(left[o])] = False
        sel[o] = s
    _select_faces(obs, sel)
    bpy.ops.uv.unwrap(method='ANGLE_BASED', fill_holes=False, margin=0)
    bpy.ops.object.mode_set(mode='OBJECT')
    # charts with flipped or badly stretched triangles go to smart-project
    bad = {}
    for o in obs:
        a, isl = signed(o), islands(o)
        co, vi = np.empty(len(o.data.vertices) * 3, 'f'), np.empty(len(o.data.loops), 'i')
        o.data.vertices.foreach_get('co', co)
        o.data.loops.foreach_get('vertex_index', vi)
        p = co.reshape(-1, 3)[vi].reshape(-1, 3, 3)
        w = np.linalg.norm(np.cross(p[:, 1] - p[:, 0], p[:, 2] - p[:, 0]), axis=1) / 2
        A, W, neg = (np.bincount(isl, x) for x in (np.abs(a), w, np.where(a < 0, np.abs(a), 0)))
        A2 = np.bincount(isl, np.abs(a) ** 2 / np.maximum(w, 1e-12))
        flip = np.minimum(neg, A - neg) / np.maximum(A, 1e-20)
        spread = A2 * W / np.maximum(A, 1e-20) ** 2             # 1 = even scale over the chart
        b = ((flip > .004) | (spread > 1.75))[isl] & sel[o]
        bad[o] = b | ~sel[o]
        o['charts'] = [int(len(np.unique(isl))), int(b.sum()), int((~sel[o]).sum())]
    _smart(obs, bad)
    for o in obs:
        o.data.polygons.foreach_set('select', np.ones(len(o.data.polygons), bool))
    print('CHARTS {object: [charts, folded triangles redone, smart triangles]}', {o.name: list(o['charts']) for o in obs}, flush=True)
    for o in obs:
        del o['charts']
