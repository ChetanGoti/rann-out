# The plain drum lorry: the same cab, bed and wheels, with a small wall of loudspeakers, a stage, one great standing drum, two dhols, luggage, poles and canopies.
from body import *
import body
PF, SPL, COPPER = 1.55, .70, (.62, .22, .08); SPT = BH + .06 + 2 * .84; NG = (-2.36, 0, PF + .78); DH_ = (-.72, .85, PF + .96); CH = 4.06
POLES = [(.93, 1.17, 5.50), (.93, -1.17, 5.35), (-3.70, 1.17, 5.25), (-3.70, -1.17, 5.45)]
lean = lambda l, w, h: (l + (-.10 if l < 0 else .06) * ((h - 1.25) / 4.2) ** 2, w + math.copysign(.12, w) * ((h - 1.25) / 4.2) ** 2, h)
def sheet(fn, nu, nv, mat, art, met, ang=180):
    """A cloth: fn(u, v) -> (l, w, h), art(u, v) and met(u, v) for the picture and the weave."""
    o = obj([P(*fn(u, v)) for u in lin(0, 1, nu) for v in lin(0, 1, nv)], [(a * nv + b, a * nv + b + 1, (a + 1) * nv + b + 1, (a + 1) * nv + b) for a in range(nu - 1) for b in range(nv - 1)]); vi = [x.vertex_index for x in o.data.loops]
    for n, f in (('ART', art), ('MET', met)): q = [f(u, v) for u in lin(0, 1, nu) for v in lin(0, 1, nv)]; o.data.uv_layers.new(name=n).data.foreach_set('uv', [z for k in vi for z in q[k]])
    return fin(o, mat, ang=ang)
def hide(r, h, up=1):
    """A drum skin: goat hide, pale, worn dark in the middle where it is struck."""
    lathe([(r, 0), (r * .985, .012 * up), (r * .9, .020 * up), (r * .5, .024 * up), (.001, .026 * up)], *h, 112, 'hide', rad=1 / r)
def nagara(r=.60):
    with hold() as q:
        lathe(spl([(r, -.01), (r * 1.015, -.05), (r * 1.0, -.22), (r * .90, -.42), (r * .70, -.60), (r * .42, -.73), (.001, -.78)], 7), 'h', seg=144, mat='enamel', c=COPPER, ang=60); hide(r * .99, ('h', (0, 0, .004)))
        [lathe([(r * 1.022 + .014 * math.cos(t), z + .014 * math.sin(t)) for t in lin(0, 2 * pi, 13)], 'h', seg=144, mat='rope') for z in (.004, -.022)]; [bolts([(((r * k) * math.cos(a), (r * k) * math.sin(a), z), (math.cos(a), math.sin(a), -s)) for a in lin(0, 2 * pi, 37)[:-1]], .006, 'brass') for k, z, s in ((.905, -.42, .5), (.71, -.60, .9))]
        sheet(lambda u, v: ((r * 1.045 + .008 * math.sin(u * 2 * pi * 40) * v + .012 * v) * math.cos(u * 2 * pi), (r * 1.045 + .008 * math.sin(u * 2 * pi * 40) * v + .012 * v) * math.sin(u * 2 * pi), -.050 - .185 * v), 321, 9, 'cloth', lambda u, v: (u * 2.45, .242 - v * .234), lambda u, v: (u * 3.8, v * .19)); n = 24; z = []
        for i in range(n * 2 + 1): a = i / (n * 2) * 2 * pi; rr, h = (r * 1.055, -.03) if i % 2 == 0 else (r * .84, -.50); z += [(rr * math.cos(a), rr * math.sin(a), h)] + ([(r * 1.075 * math.cos(a + pi / n / 2), r * 1.075 * math.sin(a + pi / n / 2), -.245)] if i < n * 2 else [])
        tube(z, .0062, 'rope', seg=8, cs=4); lathe([(r * .845 + .013 * math.cos(t), -.505 + .013 * math.sin(t)) for t in lin(0, 2 * pi, 13)], 'h', seg=128, mat='rope')
    return merge(q, 'nagara')
def dhol():
    with hold() as q:
        lathe(spl([(.195, -.31), (.232, -.17), (.245, 0), (.232, .17), (.195, .31)], 7), 'l', seg=112, mat='wood', c=(1.0, .50, .30), ang=60); hide(.196, ('l', (.312, 0, 0))); hide(.196, ('l', (-.312, 0, 0)), -1); [lathe([(.204 + .010 * math.cos(t), s * .300 + .010 * math.sin(t)) for t in lin(0, 2 * pi, 11)], 'l', seg=96, mat='rope') for s in (1, -1)]
        sheet(lambda u, v: (.085 - .17 * v, .249 * math.cos(2 * pi * u) + .002 * math.sin(u * 200), .249 * math.sin(2 * pi * u)), 161, 5, 'cloth', lambda u, v: (u, .242 - v * .234), lambda u, v: (u * 1.56, v * .17)); n = 14; z = []
        for i in range(n * 2 + 1): a = i / (n * 2) * 2 * pi; s = 1 if i % 2 else -1; z += [(s * .294, .216 * math.cos(a), .216 * math.sin(a))] + ([(0, .257 * math.cos(a + pi / n / 2), .257 * math.sin(a + pi / n / 2))] if i < n * 2 else [])
        tube(z, .0048, 'rope', seg=8, cs=5); [lathe([(.010, -.012), (.0115, 0), (.010, .012)], 'l', (.10 if i % 2 else -.10, .246 * math.cos(a), .246 * math.sin(a)), 16, 'brass', cap=True) for i in range(n) for a in (i / n * 2 * pi,)]
    return merge(q, 'dhol')
def build_drum():
    for i, (w, y) in enumerate(((-.79, .16), (0, 0), (.79, -.16))):
        for r in (0, 1):
            o = body.CACHE[(r, bool((i + r) % 2 == 0), [k for (rw, g, k) in body.CACHE if rw == r and g == bool((i + r) % 2 == 0)][0])]; m = T(SPL, w * (1 - .01 * r), BH + .06 + r * .84) @ Matrix.Rotation(pi + y, 4, 'Z') @ Matrix.Scale(.84, 4); inst(o, m)
            for x, yy, rr in ([(0, .49, .375)] if r == 0 else [(0, .37, .275)] + [(x, .80, .115) for x in (-.24, 0, .24)]): inst(body.KIT[0][rr], m @ T(BF, x, yy)); inst(body.KIT[1][rr], m @ T(BF, x, yy))
            q = block((-.17, .135), (-.366, .366), (.004, .818), 'plank', (RED, TEAL)[(i + r) % 2], .004); q.data.transform(T(SPL, w * (1 - .01 * r), BH + .06 + r * .84) @ Matrix.Rotation(y, 4, 'Z') @ T(.115, 0, 0))
    for s in (1, -1):
        for r in (0, 1): o = patch(lambda l, h: (l, s * .3725, h), lin(-.18, .20, 6), lin(.035, .795, 10), 'vase', art=lambda l, h: ((l + .18) / .38, (h - .035) / .76)); o.data.transform(T(SPL, s * .79 * (1 - .01 * r), BH + .06 + r * .84) @ Matrix.Rotation(-s * .16, 4, 'Z'))
    H = body.HORNS
    for l, w, y, k in ((.62, -.60, pi - .10, 1), (.62, .60, pi + .10, 1), (.80, -.98, -pi / 2 - .25, 2), (.80, .98, pi / 2 + .25, 2)): inst(H[k], T(l, w, SPT + .23) @ Matrix.Rotation(y, 4, 'Z') @ Matrix.Rotation(.05, 4, 'X') @ Matrix.Scale(1.05, 4)); tube([(l, w, SPT - .02), (l, w, SPT + .17)], .012, 'steel', seg=14); lathe([(.05, 0), (.05, .008), (.02, .014)], 'h', (l, w, SPT), 28, 'steel')
    swag(lambda u: (SPL - .262 - .06 * (2 * u - 1) ** 2, lerp(-1.10, 1.10, u)), (-1, 0), 2.2, SPT + .012, 3)
    # stage, rug and drums
    S0, S1, SW = .33, -1.74, .62; planks(S1, S0, -SW, SW, PF - .035, PF, 9, c=(.74, .54, .36), seed=5); block((S1 + .02, S0 - .02), (-SW + .03, SW - .03), (BH, PF - .036), 'wood', DARKW, .006)
    for s in (1, -1): patch(lambda l, h: (l, s * (SW - .028), h), lin(S1 + .03, S0 - .03, 30), [BH + .02, PF - .045], 'b3', art=lambda l, h: (l / 3.0, .01 + .98 * (h - BH - .02) / (PF - BH - .065)), sup=0)
    patch(lambda w, h: (S1 + .018, w, h), lin(-SW + .03, SW - .03, 20), [BH + .02, PF - .045], 'b3', art=lambda w, h: (w / 3.0, .01 + .98 * (h - BH - .02) / (PF - BH - .065)), sup=0)
    g = lambda u, v: (lerp(S1 + .10, S0 - .10, u), lerp(-SW + .07, SW - .07, v), PF + .007 + .003 * math.sin(u * 14 + v * 5) + .004 * max(0, math.sin(u * 31 + v * 3)) ** 3); sheet(g, 121, 61, 'cloth', lambda u, v: (.015 + .47 * u, .755 + .24 * v), lambda u, v: (u * 1.9, v * 1.1)); [strands([[g(e, v), (g(e, v)[0] + (.05 if e else -.05), g(e, v)[1] + R_.uniform(-.006, .006), PF + .003)] for v in lin(0, 1, 170)], .0016, 'cream') for e in (0, 1)]
    inst(nagara(), T(*NG) @ Matrix.Rotation(-.17, 4, 'X'))
    for i in range(14): a = i / 14 * 2 * pi; hang(NG[0] + .65 * math.cos(a), .65 * math.sin(a), NG[2] - .24 - .11 * math.cos(a), 1., ('red', 'indigo')[i % 2], None)
    for i in range(4): a = pi / 4 + i * pi / 2; c, s = math.cos(a), math.sin(a); sweep([(NG[0] + .60 * c, .60 * s, BH), (NG[0] + .47 * c, .47 * s, BH + .50), (NG[0] + .52 * c, .52 * s, BH + .66)], rsec(.07, .07, .012), 'wood', (.80, .42, .20), up=(-s, c, 0))
    for h, k in ((BH + .16, .565), (BH + .50, .47)):
        for i in range(4): a, b = pi / 4 + i * pi / 2, pi / 4 + (i + 1) * pi / 2; sweep([(NG[0] + k * math.cos(a), k * math.sin(a), h), (NG[0] + k * math.cos(b), k * math.sin(b), h)], rsec(.036, .052, .008), 'wood', DARKW)
    d = dhol()
    for s in (1, -1):
        inst(d, T(DH_[0], s * DH_[1], DH_[2]) @ Matrix.Rotation(s * .06, 4, 'Y')); [hang(DH_[0] + x, s * DH_[1], DH_[2] - .21, 1.3, c, None) for x, c in ((-.29, 'red'), (.29, 'indigo'))]
        for l in (DH_[0] - .20, DH_[0] + .20): [sweep([(l + k * .012, s * DH_[1] + k * .23, BH), (l + k * .012, s * DH_[1] - k * .20, DH_[2] - .06)], rsec(.036, .044, .007), 'wood', (.80, .42, .20), up=(1, 0, 0)) for k in (1, -1)]; bolts([((l + .035, s * DH_[1] + .01, (BH + DH_[2]) / 2 - .02), (1, 0, 0))], .010)
        sweep([(DH_[0] - .20, s * DH_[1], BH + .56), (DH_[0] + .20, s * DH_[1], BH + .56)], rsec(.032, .04, .007), 'wood', DARKW)
    roll(-3.42, .72, 1.42, .165, .80, yaw=.1); roll(-3.44, -.70, 1.41, .155, .82, 'vinyl', (.05, .07, .36), -.08); roll(-3.10, .80, 1.40, .15, .62, yaw=.02, uv=(.76, .99))
    for l, w, k in ((-3.06, -.88, 1.0), (-3.12, -.60, .8)): lathe(spl([(.05 * k, 0), (.13 * k, .05 * k), (.155 * k, .13 * k), (.12 * k, .21 * k), (.07 * k, .245 * k), (.10 * k, .285 * k), (.104 * k, .290 * k), (.098 * k, .291 * k), (.066 * k, .245 * k), (.10 * k, .20 * k)], 6), 'h', (l, w, BH), 96, 'brass')
    # poles, canopies, strings
    for l, w, h in POLES:
        tube([lean(l, w, x) for x in lin(1.27, h, 14)], .034, 'wood', (.74, .46, .20), seg=24, taper=lambda t: 1 - .42 * t); [lathe([(.031 + .0035 * math.cos(t), z + .0045 * math.sin(t)) for t in lin(-pi / 2, pi / 2, 5)], 'h', (lean(l, w, x)[0], lean(l, w, x)[1], x), 28, 'thread', STR[('red', 'indigo')[i % 2]]) for i, x in enumerate((2.05, 2.75, 3.45, 4.15)) for z in [-.06 + .0085 * j for j in range(15)]]; lathe(spl([(.022, 0), (.026, .012), (.040, .030), (.043, .042), (.038, .054), (.016, .075), (.024, .105), (.010, .16), (.001, .205)], 4), 'h', lean(l, w, h), 48, 'brass')
    for l, h in ((.93, CH + .12), (-3.70, CH)): a, b = lean(l, -1.17, h), lean(l, 1.17, h); tube([(a[0], a[1] - .12, h), (b[0], b[1] + .12, h)], .022, 'wood', (.74, .46, .20), seg=20); [tube([(p[0] + .036 * math.cos(t), p[1] + .036 * math.sin(t), h + .010 * math.sin(t * 2 + k)) for t in lin(0, 2 * pi, 15)[:-1]], .006, 'rope', seg=8, closed=True) for p in (a, b) for k in (0, 1.6)]
    for i, (w, wd, uv, sag) in enumerate(((-.86, .50, (.505, .995, .755, .87), .20), (-.29, .46, (.02, .98, .505, .62), .26), (.29, .46, (.505, .995, .87, .995), .22), (.86, .50, (.02, .98, .625, .745), .28))):
        f = lambda u, v, w=w, wd=wd, sag=sag, i=i: (lerp(.95, -3.74, u), w + (v - .5) * wd * (1 - .10 * math.sin(u * pi)) + .03 * math.sin(u * 5 + i), lerp(CH + .15, CH + .03, u) - sag * 4 * u * (1 - u) * (1 + .12 * math.sin(i * 2)) - .05 * (1 - (2 * v - 1) ** 2) + .015 * math.sin(u * 23 + i * 2) + .006 * math.sin(u * 61 + v * 5 + i) + .008 * math.sin(v * 13 + i + u * 4) * math.sin(pi * u)); rep = 1 if uv[1] - uv[0] > .9 else 2
        sheet(f, 200, 25, 'sail', lambda u, v, uv=uv, rep=rep: (lerp(uv[0], uv[1], 1 - abs(u * rep * 1.0 % 2 - 1) if rep > 1 else u), lerp(uv[2], uv[3], v)), lambda u, v, wd=wd: (u * 4.7, v * wd)); [tube([f(u, v) for u in lin(0, 1, 110)], .004, 'thread', STR['ochre'], 6) for v in (0, 1)]; [hang(*f(1, k), 1.0, ('red', 'indigo')[i % 2], None) for k in (.12, .5, .88)]
    for s in (1, -1):
        string(lean(.93, s * 1.17, 4.75), lean(-3.70, s * 1.17, 4.65), .95, 17); string((3.105, s * 1.20, 3.36), lean(.93, s * 1.17, 4.55), .22, 7); A, B = lean(.93, s * 1.19, CH + .06), lean(-3.70, s * 1.19, CH - .04); f = lambda t, A=A, B=B: (lerp(A[0], B[0], t), lerp(A[1], B[1], t), lerp(A[2], B[2], t) - .24 * 4 * t * (1 - t)); tube([f(t) for t in lin(0, 1, 30)], .0035, 'rope', seg=8)
        pennants(lambda q, d, i: (lambda p: (p[0] - .10 * d * (1 + .5 * math.sin(i)), p[1] + s * .10 * d * math.sin(i * 1.9), p[2] - d))(f(q)), 17, .26, (0, s, 0), s > 0, 0., .014)
    string(lean(-3.70, -1.17, 4.70), lean(-3.70, 1.17, 4.70), .42, 9); f = lambda q: (lean(-3.70, 0, CH)[0] - .02, lerp(-1.12, 1.12, q), CH - .03); pennants(lambda q, d, i: (lambda p: (p[0] - .12 * d, p[1], p[2] - d))(f(q)), 8, .22, (-1, 0, 0), 1, 0., .014)
    [body.longflag(i, lean(l, w, h - .06), lean(l, w, h - .06)[:2]) for i, (l, w, h) in enumerate(POLES)]
