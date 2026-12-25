"""First round: three characters as quick blockouts beside Volt.

    v2/tools/blender.sh v2/art/robots/sparring/sketch.py OUT [lineup,sil,a,b,c]
"""
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from forms import *
from kit import render as R
import bpy

HERE = os.path.dirname(os.path.abspath(__file__))
out, shots = args()[0], (args()[1].split(',') if len(args()) > 1 else ['lineup', 'sil', 'a', 'b', 'c'])
reset()
hx = MT = materials.hexc
materials.palette('sk', blue=materials.paint(hx('#3f8fb4'), .34, wear=.35), mint=materials.paint(hx('#7fb9a0'), .36, wear=.35), cream=materials.paint(hx('#e6dcc0'), .45, wear=.3),
                  red=materials.paint(hx('#a92a22'), .45, wear=.3), leather=materials.solid(hx('#8e2a22'), .5, grain=.6), tan=materials.solid(hx('#93512c'), .5, grain=.6), tape=materials.solid(hx('#ddd3bb'), .8),
                  white=materials.solid((.8, .78, .70), .25, grime=0), ink=materials.solid((.012, .012, .014), .2, grime=0), shine=materials.glow((1, 1, 1), 2))
T = Group


def eye(g, F, r, look_=(0, 0)):
    g.add(lathe([(0, -.03), (r * 1.22, -.03), (r * 1.24, .012, .006), (r * 1.05, .02, .004), (r * 1.0, .008)]), 'dark', xf=F)
    k = r * 1.0
    g.add(lathe([(k, .006), (k * .8, .018, .02), (k * .4, .026, .02), (0, .028)]), 'white', xf=F)
    m = F @ M((look_[0], look_[1], .0245))
    g.add(lathe([(k * .56, .0), (k * .3, .006), (0, .007)], rounded=False), 'ink', xf=m)
    g.add(lathe([(k * .16, .0), (0, .003)], rounded=False), 'shine', xf=m @ M((-k * .2, k * .2, .006)))


def smile(g, F, w, bend, r=.007):
    q = [(x, bend * (x / w * 2) ** 2, .004) for x in np.linspace(-w / 2, w / 2, 14)]
    g.add(sweep(q, ngon(8, r)), 'ink', xf=F)


def face(S, u, v, tilt=.5):
    """Mount frame between the surface normal and straight ahead; Y up."""
    n = Vector(S.normal(u, v)) * (1 - tilt) + Vector((1, 0, 0)) * tilt
    return look(S.point(u, v), n, Vector((0, 1, 0)))


def feet(g, y=.12, top=.32, shoe='leather', leg='rubber'):
    for s in (1, -1):
        for i in range(5):
            g.add(torus(.040, .022, .017), leg, xf=M((0, s * y, .13 + (top - .13) * i / 4)))
        g.add(lathe([(0, 0), (.055, 0), (.055, .05, .02), (0, .05)]), 'blue' if shoe != 'blue' else 'dark', xf=M((-.01, s * y, .095)))
        B = Shell([(.02, .012, .018, .03), (.105, .066, .022, .03), (.118, .074, .045, .03), (.105, .068, .078, .022), (.06, .05, .108, -.005), (.02, .02, .115, -.01)], 2.5, M((0, s * (y + .005), 0), (0, 0, s * 9)))
        g.add(body(B), shoe)
        g.add(lathe([(0, 0), (1, 0), (1, .02, .005), (0, .02)]).xf(Matrix.Diagonal((.118, .076, 1, 1))), 'rubber', xf=M((.03, s * (y + .005), .002), (0, 0, s * 9)))


def neck(g, z0, z1, r=.05):
    g.add(P.spring(r, z1 - z0, 4, .012), xf=M((0, 0, z0)))


def boiler():
    g = T()
    B = Shell(egg(.235, .275, .27, .555, 2.35, .16), 2.1)
    um = B.u_at(.44)
    g.add(cap_of(B, .0, um), 'red')
    g.add(cap_of(B, um, 1), 'blue')
    g.add(hoop(B, um, .026, .022), 'rubber')
    for r0, r1, m in ((0, .135, 'cream'), (.085, .112, 'red'), (.0, .045, 'red')):
        g.add(ring(B, B.u_at(.60), 0, r0, r1, .0012 if m == 'cream' else .002), m)
    feet(g, .12, .32)
    neck(g, .80, .90, .055)
    H = Shell(egg(.185, .215, .175, 1.065, 2.6, .10), 2.35)
    g.add(cap_of(H, 0, 1), 'blue')
    for o in (rect(.66, .84, -.23, .23, .03), rect(.80, .985, -.09, .09, .02), rect(.28, .80, .17, .33, .03), rect(.28, .80, .67, .83, .03), rect(.35, .84, .34, .66, .03), rect(.10, .32, .10, .22, .025), rect(.10, .32, .78, .90, .025)):
        g.add(pad(H, o, .030), 'leather')
    for s in (1, -1):
        eye(g, face(H, .50, s * .075, .6), .055, (0, 0))
    smile(g, face(H, .30, 0, .5), .07, .012)
    g.add(sweep(curve([(0, 0, 1.24), (-.01, 0, 1.33)], 6), ngon(8, .007)), 'steel')
    g.add(lathe([(0, 0), (.012, 0), (.034, .035, .03), (.030, .075, .02), (0, .085)]), 'leather', xf=M((-.01, 0, 1.32)))
    for s in (1, -1):
        g.add(lathe([(0, -.03), (.055, -.03), (.055, .03, .02), (0, .03)]), 'dark', xf=look((0, s * .25, .68), (0, s, 0)))
        q = curve([(0, s * .26, .68), (.01, s * .33, .64), (.03, s * .38, .56)], 8)
        g.add(sweep(q, ngon(14, .030)), 'rubber')
        F = look((.05, s * .40, .52), (.75, s * .45, .35), (0, 1, 0))
        g.add(lathe([(0, -.03), (.092, -.03, .028), (.10, 0, .03), (.092, .028, .028), (0, .032)]), 'leather', xf=F)
        g.add(lathe([(.060, .0325), (0, .034)], rounded=False), 'cream', xf=F)
    return g


def vending():
    g = T()
    B = Loft([box8(.30, .36, .44, .22, .02), box8(.86, .36, .44, .22, .02)], None, .02)
    g.add(body(B, bevel=.03), 'mint')
    g.add(plate(B, rect(.34, .92, -.085, .055, .02), .012, 0, .004, recess=(.014, .006)), 'cream')
    g.add(plate(B, rect(.40, .87, -.07, .04, .012), .003, .008, .001), 'ink')
    for i in range(3):
        for k in range(3):
            g.add(lathe([(0, 0), (.014, 0), (.014, .045, .004), (0, .045)]), ('red', 'blue', 'cream')[(i + k) % 3], xf=M((.194, -.075 + k * .038, .54 + i * .075)))
    g.add(plate(B, rect(.10, .24, -.09, .09, .01), .010, 0, .003, recess=(.012, .006)), 'dark')
    for i in range(3):
        g.add(lathe([(0, 0), (.010, 0), (.010, .01, .004), (0, .01)]), 'red', xf=look((.18, .135, .60 + i * .04), (1, 0, 0)))
    g.add(tape(B, .22, .13, .05, .22, 38, .001), 'tape')
    g.add(tape(B, .82, -.12, .05, .20, -35, .012), 'tape')
    feet(g, .12, .33, 'blue')
    neck(g, .86, .93, .05)
    H = Shell(egg(.15, .20, .14, 1.06, 3.2, .06), 3.0)
    g.add(cap_of(H, 0, 1), 'mint')
    g.add(plate(H, rect(.24, .76, -.17, .17, .04), .008, 0, .003), 'ink')
    for s in (1, -1):
        eye(g, face(H, .54, s * .085, .8), .045)
    smile(g, face(H, .33, 0, .5) @ M((0, 0, .012)), .06, .010)
    g.add(tape(H, .86, .06, .04, .16, 30, .001), 'tape')
    for s in (1, -1):
        q = curve([(0, s * .22, .72), (.01, s * .30, .66), (.03, s * .34, .55)], 8)
        g.add(sweep(q, ngon(14, .026)), 'rubber')
        g.add(lathe([(0, 0), (.04, 0), (.055, .05, .02), (.05, .09, .02), (0, .09)]), 'cream', xf=look((.028, s * .335, .56), (.1, s * .15, -1)))
    return g


def wobble():
    g = T()
    B = Shell([(.02, .02, .235), (.17, .19, .245), (.24, .265, .33), (.255, .28, .45), (.225, .245, .62), (.165, .18, .78), (.12, .13, .88), (.09, .095, .90), (.02, .02, .905)], 2.05)
    g.add(cap_of(B, 0, 1), 'tan')
    for a, b in ((.36, .43), (.47, .53)):
        g.add(sleeve(B, a, b, .002, .001, .0008), 'tape')
    g.add(hoop(B, B.u_at(.80), .02, .012), 'dark')
    for r0, r1, m in ((.075, .095, 'cream'), (0, .035, 'cream')):
        g.add(ring(B, B.u_at(.60), 0, r0, r1, .004), m)
    feet(g, .11, .29, 'red')
    neck(g, .89, .97, .045)
    H = Shell(egg(.155, .165, .135, 1.095, 2.2), 2.05)
    g.add(cap_of(H, 0, 1), 'cream')
    g.add(cap_of(H, .72, 1, .012), 'red')
    g.add(hoop(H, .72, .012, .018), 'red')
    for s in (1, -1):
        eye(g, face(H, .50, s * .085, .6), .042)
    smile(g, face(H, .30, 0, .4), .05, .010)
    for s in (1, -1):
        q = curve([(0, s * .19, .70), (.01, s * .27, .67), (.03, s * .33, .62)], 8)
        g.add(sweep(q, ngon(14, .024)), 'rubber')
        g.add(body(Shell(egg(.075, .06, .08, .0, 2.3), 2.2)), 'red', xf=M((.045, s * .36, .60)))
    return g


bots = []
with quality('draft'):
    for i, (f, y) in enumerate(((boiler, 0), (vending, 0), (wobble, 0))):
        g = f()
        o = obj(g, 'bot_' + 'abc'[i], 'steel')
        bots.append(o)
        print('SKETCH', o.name, g.items and sum(q.tris for q, _, _ in g.items), flush=True)
s = R.cycles(28, (1500, 950))
R.studio(1.9, backdrop=False)
bpy.context.scene.world.node_tree.nodes['Background'].inputs[1].default_value = 7
me = bpy.data.meshes.new('ground')
me.from_pydata([(-9, -9, 0), (9, -9, 0), (9, 9, 0), (-9, 9, 0)], [], [(0, 1, 2, 3)])
gr = bpy.data.objects.new('ground', me)
s.collection.objects.link(gr)
gr.is_shadow_catcher = True
s.render.film_transparent = True
place = lambda o, y, x=0, a=0: (setattr(o, 'location', (x, y, 0)), setattr(o, 'rotation_euler', (0, 0, math.radians(a))))


def comp(p, bg='#ffbb0e'):
    import subprocess
    subprocess.run(['magick', p, '-background', bg, '-flatten', p.replace('.png', '.jpg')], check=True)


if 'lineup' in shots or 'sil' in shots:
    bpy.ops.import_scene.gltf(filepath=os.path.join(HERE, '../volt/export/volt.glb'))
    new = [o for o in bpy.context.selected_objects]
    arm = next(o for o in new if o.type == 'ARMATURE')
    for o in new:
        if any(k in o.name for k in ('wound_', 'cap_', 'decal_flip')) or o.name.startswith('Icosphere'):
            o.hide_render = True
    sys.path.insert(0, os.path.join(HERE, '../volt'))
    import pose as PO
    PO.guard(arm)
    arm.location = (-.05, -1.25, 0)
    for o, y in zip(bots, (-.15, .55, 1.25)):
        place(o, y, .25)
    R.camera((7.5, -1.4, 1.25), (0, -.02, .92), 72)
    if 'lineup' in shots:
        R.shot(out + '/lineup.png'); comp(out + '/lineup.png')
    if 'sil' in shots:
        import subprocess
        subprocess.run(['magick', out + '/lineup.png', '-channel', 'A', '-threshold', '60%', '+channel', '-fill', '#17130a', '-colorize', '100', '-background', '#ffbb0e', '-flatten', '-resize', '50%', out + '/sil.jpg'], check=True)
    for o in new:
        o.hide_render = True
for k, o in zip('abc', bots):
    if k in shots:
        for q in bots:
            q.hide_render = q is not o
        place(o, 0)
        R.cycles(28, (720, 900))
        s.render.film_transparent = True
        R.orbit(-28, 1.36, elev=7)
        R.shot(f'{out}/{k}.png'); comp(f'{out}/{k}.png')
