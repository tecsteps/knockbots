"""TITAN's leg (left side): short, thick, welded. Track shoes for soles, a spade at the heel."""
from forms import *

BRACE = Vector((-.165, .262, .070))


def thigh(r, S):
    b, F, L = 'thigh_L', S.frame('thigh_L'), S.length('thigh_L')
    C = F @ J
    r.add(lathe([(0, -.050), (.088, -.050, .004), (.092, -.040, .004), (.092, .040, .004), (.080, .054, .006), (0, .056)], 40), 'cast', b, xf=C)
    H = Hull([(.020, octo(.092, .078, .032, .004, -.012)), (.085, octo(.122, .096, .040, .008, -.014)), (.205, octo(.118, .098, .040, .010, -.012)), (.272, octo(.090, .084, .032, .006, -.004))], F)
    r.lofts['thigh'] = H
    r.add(H.core(.012, 'cast'), None, b)
    # armour: front, outside and the corner between; the inside stays open casting
    for j in (0, 4, 5, 6, 7):
        r.add(H.plate(1, j, .013, .002, .007), 'olive', b)
    for j in (0, 5, 6, 7):
        r.add(H.edge(1, j, True, .006), None, b)
    # sway plate on the outside, hung on two bolts, slightly crooked
    f = H.face(1, 5)
    r.add(plate(f, [(-.18, .10, .012), (-.18, .92, .012), (.80, .97, .010), (1.02, .78, .014), (1.02, .30, .014), (.80, .05, .010)], .012, .013, .0034), 'olive', b)
    r.add(bolts(f, [(.0, .28), (.0, .76), (.76, .28), (.76, .76)], .021, .025), None, b)
    g = H.face(1, 7)
    r.add(plate(g, rect(.16, .84, .10, .90, .010), .009, .0, .003), 'olive', b)
    r.add(bolts(g, [(.28, .24), (.28, .76), (.72, .24), (.72, .76)], .015, .009), None, b)
    # drive sprocket at the hip: he was built from what tanks leave behind
    m = 13
    a = np.arange(m * 4) * TAU / (m * 4)
    R_ = np.where(np.arange(m * 4) % 4 < 2, .128, .108)
    r.add(bracket([(q * math.cos(x), q * math.sin(x), .003) for q, x in zip(R_, a)], .020, .0036, [(0, 0, .050)]), 'steelw', b, xf=C @ M((0, 0, .112)))
    r.add(lathe([(0, .050), (.070, .050), (.074, .094, .004), (.090, .100, .004), (.090, .104), (.052, .118, .006), (.044, .130, .005), (0, .130)], 34), 'cast', b, xf=C)
    r.add(P.around(bolt(.017), 7, .074), None, b, xf=C @ M((0, 0, .120)))
    # grease nipple strip and hose at the back
    r.add(tube([F @ Vector((-.080, .040, .060)), F @ Vector((-.118, .046, .110)), F @ Vector((-.116, .044, .180)), F @ Vector((-.080, .036, .235))], .0115, 'rubber', 7), None, b)


def shin(r, S):
    t, F, L = 'thigh_L', S.frame('thigh_L'), S.length('thigh_L')
    s, G, LS, k = 'shin_L', S.frame('shin_L'), S.length('shin_L'), 'shin_L'
    # knee: fork of the thigh over the drum of the shin
    C = G @ J
    r.add(lathe([(0, -.066), (.070, -.066, .003), (.070, .066, .003), (0, .066)], 36), 'steelw', s, xf=C)
    for q in (1, -1):
        r.add(bracket([(-.062, L * .70, .010), (.062, L * .70, .010), (.076, L * .92, .020), (.064, L + .052, .040), (0, L + .078, .040), (-.064, L + .052, .040), (-.076, L * .92, .020)], .022, .004).xf(XZ), 'cast', t, xf=F @ M((0, q * .080, 0)))
        r.add(lathe([(0, 0), (.044, 0, .003), (.044, .012, .004), (.026, .018, .004), (0, .018)], 26), 'steelw', t, xf=F @ M((0, q * .090, L)) @ M(rot=(-90 * q, 0, 0)))
    r.add(ram(S, 'knee', .0230, .130, .130))
    r.add(P.lug(S.acts['knee'][0], F @ Vector((-.060, 0, L * .36)), .022, .018), None, t)
    r.add(P.lug(S.acts['knee'][1], G @ Vector((-.045, 0, LS * .24)), .022, .018), None, s)
    # knee cap: cut-down road wheel, rubber tyre half gone
    N = G @ look(Vector((.040, 0, .000)), (1, 0, -.08), (0, 0, 1))
    r.add(lathe([(0, .010), (.054, .010), (.058, .026, .003), (.052, .040, .004), (.040, .036, .003), (.034, .044, .004), (.020, .052, .004), (0, .052)], 40), 'steelw', 'kneecap_L', xf=N)
    r.add(lathe([(.056, .006), (.078, .006, .006), (.082, .020, .008), (.076, .036, .008), (.056, .038)], 40), 'rubber', 'kneecap_L', xf=N)
    r.add(P.around(bolt(.012), 6, .046), None, 'kneecap_L', xf=N @ M((0, 0, .037)))
    # core of the shin: cast box, complete without its armour
    H = Hull([(.045, octo(.066, .062, .024, -.004)), (.100, octo(.082, .078, .028, -.004)), (.225, octo(.076, .074, .028, -.004)), (.300, octo(.052, .060, .022, -.002))], G)
    r.add(H.core(.0, 'cast'), None, s)
    f = H.face(1, 7)
    r.add(plate(f, rect(.12, .88, .10, .90, .008), .009, .0, .003), 'scale', s)
    r.add(bolts(f, [(.24, .25), (.24, .75), (.76, .25), (.76, .75)], .014, .009), None, s)
    r.add(tube([G @ Vector((.030, .070, .070)), G @ Vector((.044, .092, .120)), G @ Vector((.040, .090, .200)), G @ Vector((.020, .064, .262))], .0105, 'rubber', 7), None, s)
    r.add(tube([G @ Vector((.030, -.070, .070)), G @ Vector((.044, -.090, .120)), G @ Vector((.040, -.088, .200)), G @ Vector((.020, -.062, .262))], .0085, 'pipew', 7), None, s)
    # armour: a welded skirt that widens to the boot, track links bolted to its front
    A = Hull([(.052, octo(.100, .098, .040, .010)), (.110, octo(.122, .116, .046, .014)), (.206, octo(.131, .125, .049, .018)), (.247, octo(.140, .134, .052, .022))], G)
    r.lofts['greave'] = A
    for j in (0, 4, 5, 6, 7):
        r.add(A.plate(1, j, .014, .002, .006), 'olive', s, k)
        r.add(A.plate(0, j, .013, .002, .008), 'olive', s, k)
        r.add(A.plate(2, j, .013, .002, .008), 'olive', s, k)
    for j in (0, 5, 6, 7):
        r.add(A.edge(1, j, True, .006), None, s, k)
    for j in (0, 4, 5, 6, 7):
        r.add(A.edge(1, j, False, .008, r=.0046), None, s, k)
        r.add(A.edge(2, j, False, .008, r=.0046), None, s, k)
    r.add(A.plate(1, 1, .012, .002, .006, o=rect(0, 1, 0, .55, .010)), 'olive', s, k)
    f = A.face(1, 7)
    for i in range(2):
        r.add(link(.108, .046, .024), None, s, k, xf=f.frame(.27 + i * .47, .5, .014) @ M(rot=(0, 180, 0)))
    r.add(bolts(f, [(.02, .10), (.02, .90), (.98, .10), (.98, .90)], .016, .0), None, s, k)
    o = A.face(1, 5)
    r.add(plate(o, [(.10, .16, .010), (.10, .84, .010), (.90, .84, .010), (.90, .16, .010)], .010, .0, .003), 'olive', s, k)
    r.add(bolts(o, [(.22, .27), (.22, .73), (.78, .27), (.78, .73)], .019, .010), None, s, k)


def boot(r, S):
    s, G, LS = 'shin_L', S.frame('shin_L'), S.length('shin_L')
    A, f, t = S.head('foot_L'), 'foot_L', 'toe_L'
    y, bx, tl = A.y, S.p['toe_x'], S.p['toe_len']
    r.add(lathe([(0, -.074), (.054, -.086, .003), (.054, .086, .003), (0, .086)], 30), 'steelw', s, xf=M(A, (90, 0, 0)))
    r.add(ram(S, 'ankle', .0185, .120, .125))
    r.add(P.lug(S.acts['ankle'][0], G @ Vector((-.040, 0, LS * .44)), .018, .015), None, s)
    r.add(P.lug(S.acts['ankle'][1], A + Vector((-.095, 0, -.075)), .018, .015), None, f)
    for q in (1, -1):
        r.add(bracket([(-.086, -.078, .008), (.082, -.078, .008), (.060, .018, .034), (0, .062, .036), (-.060, .018, .034)], .026, .004).xf(XZ), 'cast', f, xf=M(A + Vector((0, q * .101, 0))))
        r.add(lathe([(0, 0), (.040, 0, .003), (.040, .010, .004), (0, .015)], 24), 'steelw', f, xf=M(A + Vector((0, q * .113, 0)), (-90 * q, 0, 0)))
    w = .262
    # foot: a welded box, nose sloping down like a hull
    sole = .034
    R = lambda x0, x1, w0, w1: [(x1, y + w1 / 2), (x0, y + w0 / 2), (x0, y - w0 / 2), (x1, y - w1 / 2)]
    B = Hull([(sole, R(-.166, bx - .006, w * .98, w)), (.074, R(-.174, bx - .006, w * 1.01, w * 1.02)), (.126, R(-.136, bx - .044, w * .88, w * .86))])
    r.lofts['foot'] = B
    r.add(B.core(.004, 'cast'), None, f)
    for i in (0, 1):
        for j in (0, 1, 2) + ((3,) if i else ()):
            r.add(B.plate(i, j, .012, .002, .006), 'olive' if i or j != 1 else 'cast', f)
    for j in (0, 1, 2, 3):
        r.add(B.edge(1, j, True, .005), None, f)
    for j in (0, 2):
        r.add(B.edge(1, j, False, .006, r=.0046), None, f)
    # instep plate, worn bright where the shin rubs
    r.add(bracket([(.050, -.092, .010), (bx - .028, -.108, .012), (bx - .028, .108, .012), (.050, .092, .010)], .014, .0034), 'steelw', f, xf=M((0, y, .131)))
    r.add(Group([q for x in (.078, .134) for v in (-.074, .074) for q in Group().add(bolt(.017), xf=M((x, y + v, .138))).items]), None, f)
    # soles: track shoes, the hinge line of the toe between two of them
    for i, x in enumerate((-.118, -.036, .046, .128)):
        r.add(link(w * (1.0 if i == 0 else 1.02), .084, .044), None, f, xf=M((x, y, .0435)))
    T = Hull([(sole, R(bx + .008, bx + tl * .98, w * 1.0, w * .78)), (.066, R(bx + .008, bx + tl * 1.02, w * 1.02, w * .80)), (.112, R(bx + .008, bx + tl * .50, w * .90, w * .74))])
    r.add(T.core(.004, 'cast'), None, t)
    for i in (0, 1):
        for j in (0, 2, 3):
            r.add(T.plate(i, j, .012, .002, .006), 'olive' if i else 'steelw', t)
    c, _ = T.cap(2, .012, .008, 0, .003)
    r.add(c, 'olive', t)
    for j in (0, 3):
        r.add(T.edge(1, j, True, .005), None, t)
        r.add(T.edge(0, j, True, .005), None, t)
    for j in (0, 2, 3):
        r.add(T.edge(1, j, False, .006, r=.0046), None, t)
    r.add(Group([q for v in (-.070, 0, .070) for q in Group().add(bolt(.018), xf=M((bx + .036, y + v, .1165))).items]), None, t)
    for i, x in enumerate((bx + .040, bx + .118)):
        r.add(link(w * (1.0, .84)[i], .080, .044), None, t, xf=M((x, y, .0435)))
    r.add(lathe([(0, -w * .49), (.017, -w * .49, .003), (.017, w * .49, .003), (0, w * .49)], 18), 'steelw', f, xf=M((bx, y, .070), (90, 0, 0)))
    # heel spade: folds down and digs in when he heaves
    k, o = 'x_brace_L', BRACE
    r.add(lathe([(0, -.078), (.014, -.078, .002), (.014, .078, .002), (0, .078)], 16), 'steelw', k, xf=M(o + Vector((0, 0, 0)), (90, 0, 0)))
    r.add(bracket([(-.074, -.012, .006), (.074, -.012, .006), (.088, .070, .008), (.060, .098, .006), (.036, .080, .006), (0, .100, .006), (-.036, .080, .006), (-.060, .098, .006), (-.088, .070, .008)], .014, .003), 'steelw', k,
          xf=M(o + Vector((-.012, 0, .004)), (0, 14, 0)) @ YZ)
    for v in (-.052, .052):
        r.add(slab([(-.030, -.016), (.012, -.016), (.012, .016), (-.030, .016)], .014, .003), 'cast', f, xf=M(o + Vector((.014, v, 0)), (90, 0, 0)))


def legs(r, S):
    thigh(r, S), shin(r, S), boot(r, S)
