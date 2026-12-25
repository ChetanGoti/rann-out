# The painted cab: shell, windows, doors, nose, wings, lamps, bumper, visor board, roof rack and bedding.
from geo import *
import random
CREAM, RED, TEAL, OCH, WOOD, DARKW, IVORY, MAROON, GREY = (.82, .64, .36), (.50, .052, .024), (.018, .24, .27), (.86, .45, .045), (.66, .46, .30), (.42, .30, .22), (.94, .86, .66), (.30, .03, .04), (.30, .40, .42)
FA, RA, WR = 2.48, -1.95, .50; TF, TR1, TR2 = 1.02, .80, 1.09; BH, B0, B1, BW = 1.25, 1.05, -3.78, 1.25; CB = 1.20
def soft(tab, k=.045): return lambda h: sum(interp(tab, h + k * (i - 3) / 3) for i in range(7)) / 7
hw = soft([(1.0, 1.12), (1.5, 1.145), (1.95, 1.15), (2.7, 1.125), (3.1, 1.09)], .10); lf = soft([(1.0, 2.93), (1.96, 2.93), (2.75, 2.81), (3.1, 2.79)], .035)
T_ = {}   # shared small pieces, built once


# ---------------------------------------------------------------- small pieces used all over
STR = {'red': (.68, .02, .03), 'indigo': (.09, .11, .50), 'cream': (.93, .84, .62), 'ochre': (.95, .52, .06), 'green': (.05, .36, .16), 'black': (.03, .03, .03)}
def strands(paths, r=.0011, c='red', keep=True, sides=3):
    v, f = [], []
    for p in paths:
        q = len(v); n = len(p); a = Vector(p[-1]) - Vector(p[0]); s = a.cross(Vector((.3, 1, .2))).normalized(); u = s.cross(a).normalized()
        for i, x in enumerate(p): rr = r * (1 if i < n - 1 else .5); v += [Vector(x) + (s * math.cos(2 * pi * k / sides) + u * math.sin(2 * pi * k / sides)) * rr for k in range(sides)]
        f += [(q + i * sides + k, q + i * sides + (k + 1) % sides, q + (i + 1) * sides + (k + 1) % sides, q + (i + 1) * sides + k) for i in range(n - 1) for k in range(sides)]
    return fin(obj([P(*x) for x in v], f), 'thread', STR.get(c, c), ang=180, keep=keep)
def tassel(kind='red', top='cream', var=0):
    """A real tassel: cord, wound head, a skirt of loose threads. Hangs from the origin; .135 long at scale 1."""
    k = ('tassel', kind, top, var)
    if k not in T_:
        R = random.Random(var * 9 + len(kind)); ps = []
        for i in range(84):
            a = R.uniform(0, 2 * pi); e = R.uniform(.25, 1) ** .6; r1 = .0205 * e; ln = R.uniform(.088, .112); w = R.uniform(-.5, .5); ps.append([((.0075 * e * (1 - t) + r1 * min(1, t * 1.5) ** .7 + .0016 * math.sin(t * 9 + i)) * math.cos(a + w * t), (.0075 * e * (1 - t) + r1 * min(1, t * 1.5) ** .7) * math.sin(a + w * t), -.026 - ln * t) for t in (0, .12, .3, .55, .8, 1)])
        with hold() as q: strands(ps, .00125, kind); hp = [(.0112 * math.sin(t) ** .8 + .0004, -.012 + .0120 * math.cos(t)) for t in lin(.12, pi - .3, 7)]; [strands([[(r * math.cos(a + .5 * j / 6), r * math.sin(a + .5 * j / 6), z) for j, (r, z) in enumerate(hp)] for a in lin(0, 2 * pi, 31)[:-1]], .00105, kind)]; lathe([(.001, -.001)] + [(.0105 * math.sin(t) ** .8 + .0002, -.012 - .0115 * -math.cos(t) * -1) for t in lin(.15, pi - .3, 9)], 'h', seg=20, mat='thread', c=STR[kind]); [lathe([(.0078 + .0016 * math.cos(t), -.0265 - z + .0016 * math.sin(t)) for t in lin(0, 2 * pi, 7)], 'h', seg=18, mat='thread', c=STR[top or 'ochre']) for z in (-.0028, 0, .0028, .0056)]; tube([(0, 0, .012), (0, 0, -.004)], .0016, 'thread', STR[top or 'cream'], 6)
        T_[k] = merge(q, 'tassel_' + kind)
    return T_[k]
R_ = random.Random(5)
def hang(l, w, h, s=1., kind='red', top='cream', sway=.10): inst(tassel(kind, top, R_.randrange(3)), T(l, w, h) @ Matrix.Rotation(R_.uniform(0, 6), 4, 'Z') @ Matrix.Rotation(R_.uniform(-sway, sway), 4, 'X') @ Matrix.Scale(s, 4))
def marigold(c, var=0):
    k = ('mari', c, var)
    if k not in T_:
        R = random.Random(var + 3); v, f = [], []
        for ring, (n, el, r) in enumerate(((12, -1.0, .024), (16, -.66, .0275), (18, -.33, .029), (18, .0, .0295), (18, .32, .029), (15, .62, .0275), (12, .92, .025), (8, 1.2, .0225), (4, 1.45, .020))):
            for i in range(n):  # each petal a small ruffled spoon, notched at the tip
                a = 2 * pi * (i + .5 * (ring % 2)) / n + R.uniform(-.16, .16); e = el + R.uniform(-.16, .16); r_ = r * R.uniform(.86, 1.08); d = Vector((math.cos(a) * math.cos(e), math.sin(a) * math.cos(e), math.sin(e))); s = Vector((-math.sin(a), math.cos(a), 0)); u = s.cross(d); w = r * .31; q = len(v); cu = R.uniform(-.35, .55); ro = R.uniform(-.5, .5); s = (s * math.cos(ro) + u * math.sin(ro)); u = s.cross(d)
                for t, ww in ((.30, .35), (.68, .95), (.90, 1.1), (1.0, .85)): v += [d * r_ * (t - (.07 if t == 1 and x in (0, -1, 1) else 0)) + s * w * ww * x + u * r * (cu * max(0, t - .55) ** 1.3 + .10 * abs(x) + (.055 * math.sin(x * 6 + i) if t > .8 else 0)) for x in (-1, -.5, 0, .5, 1)]
                f += [(q + j * 5 + x, q + j * 5 + x + 1, q + j * 5 + x + 6, q + j * 5 + x + 5) for j in range(3) for x in range(4)]
        T_[k] = fin(obj(v, f), 'petal', c, ang=50, keep=False)
    return T_[k]
def garland(pts, step=.034, s=1., cs=8, mix=((.98, .36, .01), (.99, .62, .02)), run=5):
    p = [Vector(q) for q in spl(pts, cs)]; d = 0; i = 0; tube([tuple(q) for q in p], .0016, 'thread', STR['cream'], 5)
    for a, b in zip(p, p[1:]):
        L = (b - a).length
        while d < L:
            c = a.lerp(b, d / L); kd = (b - a).normalized(); inst(marigold(mix[(i // run) % len(mix)], i % 4), Matrix.Translation(P(*c)) @ P(*(kd + Vector([R_.uniform(-.42, .42) for _ in range(3)]))).to_track_quat('Z', 'Y').to_matrix().to_4x4() @ Matrix.Rotation(i * 2.4, 4, 'Z') @ Matrix.Scale(s * R_.uniform(.9, 1.1), 4)); d += step * s; i += 1
        d -= L
def lampunit(R, depth=.75, grp='lamp', bez=.018, bulge=.35, fl=True):
    """A round lamp facing +l at the origin: chrome bezel, seal, polished bowl, bulb with cap, fluted glass."""
    k = ('lamp', R, grp, depth)
    if k in T_: return T_[k]
    with hold() as q:
        b = bez; lathe([(R + b * .75, -.030), (R + b * .95, -.006)] + [(R + b * (.35 + .65 * math.cos(t)), b * .9 * math.sin(t) + .002) for t in lin(0, pi * .92, 11)] + [(R - b * .35, -.004)], 'l', seg=128, mat='chrome'); lathe([(R - b * .28 + .0022 * math.cos(t), .0035 + .0022 * math.sin(t)) for t in lin(0, 2 * pi, 9)], 'l', seg=96, mat='rubber')
        lathe([(R * x, -R * depth * (1 - x * x) - .002) for x in (.99, .9, .8, .7, .6, .5, .4, .3, .2, .14)], 'l', seg=96, mat='lamp_bowl' if grp == 'lamp' else 'par_bowl', rad=1 / R)
        lathe([(.14 * R, -R * depth), (.14 * R, -R * depth + .10 * R), (.10 * R, -R * depth + .13 * R)], 'l', seg=32, mat='zinc'); lathe([(.10 * R, -R * depth + .12 * R)] + [(.105 * R * math.cos(t) + .002, -R * depth + (.30 + .16 * math.sin(t)) * R) for t in lin(-.5, pi / 2, 8)], 'l', seg=28, mat='lamp' if grp == 'lamp' else 'wire')
        if R > .06: lathe([(.13 * R, -R * depth + .52 * R), (.125 * R, -R * depth + .56 * R), (.001, -R * depth + .585 * R)], 'l', seg=28, mat='chrome'); [tube([(-R * depth + .54 * R, .12 * R * math.cos(a), .12 * R * math.sin(a)), (-R * depth * (1 - .3 ** 2), .30 * R * math.cos(a), .30 * R * math.sin(a))], .0014, 'zinc', seg=6) for a in (0, pi)]
        lathe([(R * .985 * x + .0002, .004 + R * bulge * (math.sqrt(max(0, 1.35 - x * x)) - math.sqrt(.35)) / (math.sqrt(1.35) - math.sqrt(.35))) for x in lin(1, 0, 15)], 'l', seg=112, mat='lamp_lens' if grp == 'lamp' else 'par_lens', rad=1 / R)
        if R > .06: tube([(.004, .008, -R - b * .9), (.004, -.008, -R - b * .9)], .003, 'zinc', seg=8); bolts([((.0, .011, -R - b * .9), (0, 1, 0))], .004)
    T_[k] = merge(q, 'lamp_%d' % (R * 1000)); return T_[k]
def coverlamp(R, mat, h=.35):
    """An indicator or tail lamp facing +l: chrome base, rubber foot, moulded coloured cover."""
    k = ('cover', R, mat)
    if k in T_: return T_[k]
    with hold() as q: lathe([(R * 1.20, -.012), (R * 1.22, -.004), (R * 1.16, .003), (R * 1.04, .004)], 'l', seg=64, mat='rubber'); lathe([(R * 1.10, -.002), (R * 1.13, .006), (R * 1.09, .012), (R * 1.0, .0125), (R * .98, .006)], 'l', seg=80, mat='chrome'); lathe([(R * 1.0 * x + .0001, .008 + R * h * (1 - x ** 3.2)) for x in lin(1, 0, 14)], 'l', seg=80, mat=mat, rad=1 / R); bolts([((.012, R * 1.05 * math.cos(a), R * 1.05 * math.sin(a)), (1, 0, 0)) for a in (.8, .8 + pi)], .0028)
    T_[k] = merge(q, 'cover_' + mat); return T_[k]


# ---------------------------------------------------------------- shell
def cabloop(h, d=0, up=0, n=(33, 14, 26)):
    a, f, b = hw(h) - d, lf(h) - d, CB + d; r, q = max(.04, .24 - d * .7), max(.02, .06 - d * .5); fr = lambda w: f - .05 * (w / a) ** 2; out = [(fr(w), w) for w in lin(-(a - r), a - r, n[0])]; out += [(fr(a - r) - r + r * math.cos(t), a - r + r * math.sin(t)) for t in lin(0, pi / 2, n[1] + 2)[1:]]; s = out[-1][0]; out += [(l, a) for l in lin(s, b + q, n[2])[1:]]; out += [(b + q - q * math.sin(t), a - q + q * math.cos(t)) for t in lin(0, pi / 2, 6)[1:]]; m = [(l, -w) for l, w in reversed(out[n[0]:])]; return [P(l, w, h + up * (1 - (w / 1.2) ** 2)) for l, w in out + m]
WS = rounded([(.045, 2.05), (1.03, 2.06), (1.00, 2.68), (.045, 2.70)], .05, 8); DW = rounded([(1.88, 2.06), (2.62, 2.06), (2.53, 2.68), (1.88, 2.68)], .05, 8); QW = rounded([(1.33, 2.12), (1.68, 2.12), (1.68, 2.64), (1.33, 2.64)], .05, 8); DOOR = rounded([(1.822, 1.17), (2.690, 1.17), (2.690, 2.10), (2.585, 2.745), (1.822, 2.745)], .035, 6)
FR = lambda a, b, d, s=1: (lf(b) - .05 * (a / 1.12) ** 2 - .30 * sm(.86, 1.12, a) ** 2 + d, s * a, b)
def cab():
    hs = lin(1.08, 3.02, 40); fold = [(3.02 + .10 * math.sin(t), .08 * (1 - math.cos(t)), .015 + .045 * (t / 1.57)) for t in lin(0, pi / 2, 9)[1:]]; loops = [cabloop(h) for h in hs] + [cabloop(h, d, u) for h, d, u in fold] + [cabloop(3.12, d, .06 + .02 * k) for d, k in ((.16, .3), (.3, .7), (.5, .9), (.75, 1.))]
    shell = loft(loops, 'cabpaint', CREAM, keep=False); inner = loft([cabloop(h, .035) for h in [.9] + lin(1.1, 3.06, 14)], 'cabpaint', keep=False); cut(shell, inner)
    cs = [prism(WS, 'l', 2.2, 3.4), prism([(-a, b) for a, b in reversed(WS)], 'l', 2.2, 3.4), prism(DW, 'w', -2, 2), prism(QW, 'w', -2, 2), prism(rounded([(-.55, 2.1), (.55, 2.1), (.55, 2.6), (-.55, 2.6)], .05, 5), 'l', 1.0, 1.6)]; cut(shell, cs)
    for s in (1, -1):  # the gap round each door, and a drip channel
        g = loft([[P(a, s * w, b) for w in (1.00, 1.30)] + [P(c, s * w, d) for w in (1.30, 1.00)] for (a, b), (c, d) in zip(*dense(DOOR, offset(DOOR, -.0065), .2))], keep=False, ring=True); cut(shell, fixn(g))
    me = shell.data; edkd(shell); shell.data.attributes['tint'].data if 'tint' in shell.data.attributes else tint(shell, CREAM); me.polygons.foreach_set('use_smooth', [True] * len(me.polygons)); me.set_sharp_from_angle(angle=math.radians(32)); met(shell, 2); md = shell.modifiers.new('wn', 'WEIGHTED_NORMAL'); md.keep_sharp = True; md.weight = 60; dg = bpy.context.evaluated_depsgraph_get(); dg.update(); nm = bpy.data.meshes.new_from_object(shell.evaluated_get(dg)); shell.modifiers.clear(); shell.data = nm
    me = shell.data; me.materials.append(MAT['vinyl']); [setattr(p, 'material_index', len(me.materials) - 1) for p in me.polygons if p.center.z < 3.085 and p.normal.x * p.center.x * 1.6 + p.normal.y * (p.center.y + 2.05) * 2 + p.normal.z * (p.center.z - 2.1) < 0]; PARTS.append(shell)
    rv = []
    for s in (1, -1):
        side = lambda a, b, d, s=s: (a, s * (hw(b) + d), b)
        ringframe(offset(DW, .05), DW, side, 0, .030, 'wood', WOOD); ringframe(offset(QW, .045), QW, side, 0, .026, 'wood', WOOD); fr = lambda a, b, d, s=s: FR(a, b, d, s); ringframe(offset(WS, .045), WS, fr, 0, .034, 'wood', WOOD)
        for q, f, r in ((DW, side, .008), (QW, side, .008), (WS, fr, .011)): p, _ = dense(offset(q, -.002), q, .06); sweep([f(a, b, -.002) for a, b in p], ([(r * math.cos(t), r * 1.2 * math.sin(t)) for t in lin(0, 2 * pi, 13)[:-1]], None), 'rubber', closed=True)
        for q, f, n in ((offset(DW, .026), side, 1), (offset(QW, .024), side, 1), (offset(WS, .023), fr, 0)): p, _ = dense(q, q, .11); rv += [(f(a, b, .034 if n == 0 else .0295 if q[0][0] > 1.8 else .0255), (0, s, 0) if n else (1, 0, 0)) for a, b in p[::2]]
        patch(lambda l, h: side(l, h, -.018), lin(1.32, 1.69, 6), lin(2.1, 2.66, 8), 'glass', art=lambda a, b: (a, b))
        g = patch(lambda l, h: side(l, h, -.016), lin(1.86, 2.64, 10), lin(2.04, 2.42, 8), 'glass', art=lambda a, b: (a, b)); sweep([side(l, 2.42, -.016) for l in lin(1.86, 2.60, 8)], rsec(.010, .012, .003), 'chrome')  # the door glass is wound half down
        for l in (1.42, 1.505, 1.59): tube([side(l, h, -.004) for h in lin(2.10, 2.66, 8)], .0085, 'chrome', seg=14)
        def batten(l0, h0, l1, h1, w, d=.024, c=WOOD, mat='wood', art=None):
            hz = abs(l1 - l0) > abs(h1 - h0); q = lin(0, 1, 26); sec, ed = rsec(w, d * 2, .006); pts = [side(lerp(l0, l1, t), lerp(h0, h1, t), 0) for t in q]; sweep(pts, (sec, ed), mat, c, up=(0, s, 0), fixed=True, along=0 if hz else 2)
            if art: patch(lambda u, v: side(lerp(l0, l1, u / abs(l1 - l0)), h0 + v, d + .0012), lin(0, abs(l1 - l0), 30), [-w / 2 + .010, w / 2 - .010], art, art=lambda u, v: (u / 2.6 * (1 if s < 0 else -1), .02 + .96 * (v + w / 2 - .010) / (w - .02)))
            rv.extend((side(lerp(l0, l1, t), lerp(h0, h1, t), d), (0, s, 0)) for t in lin(.02, .98, max(3, int((abs(l1 - l0) + abs(h1 - h0)) / .16))) if not art)
        batten(1.27, 1.975, 1.812, 1.975, .10, .034, art='b2'); batten(1.832, 1.975, 2.683, 1.975, .10, .034, art='b2'); batten(1.27, 1.135, 2.70, 1.135, .062); batten(1.27, 2.790, 2.60, 2.790, .075, .030); batten(1.777, 1.17, 1.777, 2.75, .066); batten(1.262, 1.17, 1.262, 2.75, .055); batten(2.716, 1.17, 2.716, 1.95, .040)
        for n, a0, a1, b0, b1 in (('door', 1.845, 2.668, 1.190, 1.915), ('vase', 1.300, 1.735, 1.175, 1.920)): patch(lambda l, h: side(l, h, .012), lin(a0, a1, 24), lin(b0, b1, 20), n, art=lambda l, h: ((l - a0) / (a1 - a0) if s < 0 else 1 - (l - a0) / (a1 - a0), (h - b0) / (b1 - b0))); ringframe([(a0 - .006, b0 - .006), (a1 + .006, b0 - .006), (a1 + .006, b1 + .006), (a0 - .006, b1 + .006)], [(a0 + .012, b0 + .012), (a1 - .012, b0 + .012), (a1 - .012, b1 - .012), (a0 + .012, b1 - .012)], side, 0, .020, 'plank', OCH, back=.010, r=.004)
        # handle on a chromed plate with a key hole, grab rail, hinges, drip gutter
        hy = lambda b, d: s * (hw(b) + d)
        slab(rounded([(-.075, -.022), (.075, -.022), (.075, .022), (-.075, .022)], .021, 6), [], Matrix.Translation(P(1.925, hy(1.895, .040), 1.895)) @ Matrix.Rotation(s * -pi / 2 + pi, 4, 'Z') @ Matrix.Rotation(pi / 2, 4, 'X') @ Matrix.Rotation(pi / 2, 4, 'Z') @ Matrix.Rotation(-pi / 2, 4, 'Z'), .006, .0015, 'chrome')
        tube([(1.868, hy(1.9, .036), 1.897), (1.870, hy(1.9, .075), 1.900), (1.90, hy(1.9, .088), 1.902), (1.965, hy(1.9, .086), 1.900), (2.000, hy(1.9, .078), 1.892)], .0095, 'chrome', seg=18, cs=6, taper=lambda t: 1.15 - .3 * t); lathe([(.016, .034), (.016, .050), (.010, .056), (.001, .056)], 'w' , (1.868, s * hw(1.9), 1.897), 28, 'chrome', m=None) if s > 0 else lathe([(.016, -.034), (.016, -.050), (.010, -.056), (.001, -.056)], 'w', (1.868, -hw(1.9), 1.897), 28, 'chrome')
        tube([(1.718, s * 1.165, 1.40), (1.718, s * 1.215, 1.43), (1.718, s * 1.222, 1.50), (1.718, s * 1.214, 2.05), (1.718, s * 1.205, 2.13), (1.718, s * 1.150, 2.16)], .0125, 'chrome', seg=20, cs=7); [lathe([(.026, .0), (.026, s * .006), (.017, s * .010)], 'w', (1.718, s * 1.162 if h < 2 else s * 1.150, h), 32, 'chrome') for h in (1.40, 2.16)]
        for h in (1.34, 1.76, 2.36):  # strap hinges bent to follow the turn of the pillar
            dl = -.042 if h > 2 else 0; ins = lambda l, h=h: .24 * (1 - math.sqrt(1 - min(.98, max(0, (l - lf(h) + .271) / .24)) ** 2)); q = lambda l, d, h=h, dl=dl: (l + dl, s * (hw(h) - ins(l + dl) + d), h)
            for l0, l1, d in ((2.640, 2.700, .026), (2.708, 2.760, .004)): loft([[P(*(lambda p: (p[0], p[1], p[2] + z))(q(l, e))) for z, e in ((-.024, d - .02), (-.024, d + .0045), (-.0225, d + .006), (.0225, d + .006), (.024, d + .0045), (.024, d - .02))] for l in lin(l0, l1, 7)], 'steel')
            for k in range(3): c = q(2.704, .022); lathe([(.0095, -.0075), (.0105, -.006), (.0105, .006), (.0095, .0075)], 'h', (c[0], c[1], h - .016 + .016 * k), 24, 'steel')
            bolts([((c[0], c[1], h + z), (0, s, 0)) for l, d in ((2.656, .032), (2.682, .032), (2.734, .010)) for z in (-.013, .013) for c in (q(l, d),)], .0045)
        sweep([side(l, 2.845 , .012) for l in lin(1.24, 2.74, 12)], rsec(.016, .016, .005), 'cabpaint', RED, up=(0, 0, 1))
        # steps: slatted timber treads in an iron frame
        for l, w, h in ((1.60, 1.12, .84), (1.60, 1.15, .52)):
            for k in range(3): block((l - .24, l + .24), (s * w - .098 + k * .068, s * w - .038 + k * .068), (h - .012, h + .016), 'wood', DARKW, .005)
            block((l - .255, l + .255), (s * w - .10, s * w + .10), (h - .022, h - .012), 'under', bev=.002); bolts([((l + x, s * w + y, h + .016), (0, 0, 1)) for x in (-.21, .21) for y in (-.068, 0, .068)], .006)
            [rivets([((l + x, s * w + y, h + .0165), (0, 0, 1)) for x in lin(-.17, .17, 9)], .004) for y in (-.068, 0, .068)]
        for l in (1.40, 1.80): sweep([(l, s * 1.02, 1.12), (l, s * 1.10, 1.02), (l, s * 1.215, .84), (l, s * 1.238, .66), (l, s * 1.245, .50)], rsec(.040, .012, .003), 'under', up=(1, 0, 0))
        # mirror: two bent arms, a pressed back, a rubber lip and real glass
        tube([(2.74, s * 1.12, 2.66), (2.90, s * 1.35, 2.625), (2.94, s * 1.44, 2.60), (2.955, s * 1.45, 2.54), (2.955, s * 1.45, 2.20), (2.94, s * 1.44, 2.16), (2.90, s * 1.35, 2.12), (2.74, s * 1.12, 2.03)], .0105, 'chrome', seg=16, cs=6); [lathe([(.020, -.012), (.022, 0), (.020, .012)], 'h', (2.955, s * 1.45, h), 24, 'steel', cap=True) for h in (2.46, 2.30)]
        mo = rounded([(-.10, -.18), (.10, -.18), (.10, .18), (-.10, .18)], .035, 7); MF = lambda x, y, d: (2.930 + d * .9, s * 1.45 + x, 2.38 + y); sc_ = lambda k: [(x * k, y * k) for x, y in mo]; loft([[P(*MF(x, y, d)) for x, y in sc_(k)] for d, k in ((-.004, .96), (-.002, 1), (.006, 1.02), (.018, .97), (.030, .84), (.038, .62), (.041, .35), (.042, .02))], 'enamel', RED, ang=60); sweep([MF(x, y, -.003) for x, y in mo], ([(.0042 * math.cos(t), .0042 * math.sin(t)) for t in lin(0, 2 * pi, 9)[:-1]], None), 'rubber', closed=True, up=(1, 0, 0)); loft([[P(*MF(x, y, d)) for x, y in sc_(k)] for d, k in ((-.0035, .96), (-.0045, .92), (-.0050, .6), (-.0052, .02))], 'mirror', ang=180)
        hang(2.955, s * 1.45, 2.165, 1.7, 'red'); hang(2.945, s * 1.39, 2.14, 1.35, 'indigo'); hang(2.93, s * 1.43, 2.15, 1.2, 'ochre')
    rivets(rv, .0048, 'brass')
    # windscreens
    for a in (lin(.03, 1.05, 44), lin(-1.05, -.03, 44)): patch(lambda w, h: (lf(h) - .05 * (w / 1.12) ** 2 - .30 * sm(.86, 1.12, abs(w)) ** 2 - .010, w, h), a, lin(2.03, 2.72, 16), 'screen', art=lambda u, v: (u, v), sup=0)
    sweep([(lf(h) + .028, 0, h) for h in lin(2.01, 2.74, 10)], rsec(.066, .036, .008), 'wood', WOOD, up=(1, 0, 0), along=2); rivets([((lf(h) + .048, 0, h), (1, 0, 0)) for h in lin(2.05, 2.70, 6)], .006, 'brass')
    for x, a in ((.30, 1.02), (-.62, .98)):  # wipers: pivot, sprung arm, claw and rubber blade lying on the glass
        g = lambda w, h, d: (lf(h) - .05 * (w / 1.12) ** 2 - .30 * sm(.86, 1.12, abs(w)) ** 2 + d, w, h); ca, sa = math.cos(a), math.sin(a); lathe([(.016, -.02), (.018, .02), (.012, .032), (.001, .034)], 'l', (2.945, x, 2.03), 28, 'black'); q = lambda r, o, d: g(x + r * ca * .55 + o * sa, 2.035 + r * sa, d)
        sweep([q(r, 0, .034 - .012 * r / .4) for r in lin(0, .36, 9)], rsec(.013, .005, .0015), 'black', up=(1, 0, 0)); tube([q(r, 0, .040) for r in lin(.05, .20, 24)], .0042, 'zinc', seg=8); sweep([q(r, .004 * math.sin((r - .12) * 40) * 0, .010 + .006 * math.sin((r - .10) / .52 * pi)) for r in lin(.10, .60, 14)], rsec(.008, .007, .001), 'black', up=(1, 0, 0)); sweep([q(r, 0, .003) for r in lin(.09, .61, 16)], rsec(.0035, .012, .0008), 'rubber', up=(1, 0, 0))
        [block((-.006, .006), (-.007, .007), (-.02, .02), 'black', bev=.001, m=Matrix.Translation(P(*q(r, 0, .014)))) for r in (.18, .36, .53)]


def cabin():
    """What can be seen through the glass: bench, dash, wheel on the right as in India, beads and tassels."""
    vin = (.52, .035, .045)
    for i in range(13): w = -1.0 + .076 + i * .1525; block((1.44, 1.93), (w - .076, w + .076), (1.55, 1.715), 'vinyl', vin if i % 4 else CREAM, .034, 5); block((1.29, 1.42), (w - .076, w + .076), (1.68, 2.26), 'vinyl', vin if i % 4 else CREAM, .034, 5)
    [tube([(1.93, -1.0, h), (1.93, 1.0, h)], .006, 'vinyl', CREAM, 10) for h in (1.71,)]; block((1.42, 1.92), (-1.0, 1.0), (1.14, 1.56), 'black', bev=.01); block((1.25, 2.86), (-1.08, 1.08), (1.10, 1.14), 'rubber', bev=.004)
    sec = [(2.60, 1.72), (2.585, 1.80), (2.60, 1.90), (2.65, 1.965), (2.74, 1.99), (2.875, 1.99), (2.875, 1.72)]; sec = rounded(sec, .02, 4); loft([[P(l, w, h) for l, h in sec] for w in lin(-1.06, 1.06, 9)], 'vinyl', (.10, .055, .035)); swag_ = [(2.60, w, 1.93) for w in lin(-1, 1, 5)]
    for w, r in ((-.52, .055), (-.40, .040), (-.64, .040), (-.30, .026)): lathe([(r * 1.06, .0), (r * 1.10, -.008), (r * .98, -.012), (r * .96, -.004)], 'l', (2.588, w, 1.855), 48, 'chrome'); lathe([(r * .97, -.004), (.001, -.004)], 'l', (2.588, w, 1.855), 40, 'plastic', IVORY); block((2.578, 2.580), (w - .0015, w + .0015), (1.855, 1.855 + r * .8), 'plastic', (.7, .05, .02), 0); [block((2.5815, 2.5825), (w + r * .82 * math.cos(a) - .002, w + r * .82 * math.cos(a) + .002), (1.855 + r * .82 * math.sin(a) - .004, 1.855 + r * .82 * math.sin(a) + .004), 'black', bev=0, wear=.001) for a in lin(-.6, pi + .6, 9)]
    [lathe([(.010, 0), (.010, -.012), (.006, -.018), (.001, -.018)], 'l', (2.588, w, 1.80), 20, 'plastic', c) for w, c in zip(lin(-.15, .35, 6), (IVORY, (.7, .05, .03), IVORY, (.05, .4, .12), IVORY, (.7, .05, .03)))]
    m = T(2.50, -.52, 2.03) @ Matrix.Rotation(-.60, 4, 'X')
    with hold() as q:
        lathe([(.215 + .0145 * math.cos(a), .0145 * math.sin(a)) for a in lin(0, 2 * pi, 15)], 'h', seg=96, mat='plastic', c=(.05, .03, .02)); [sweep([(.03 * math.cos(a), .03 * math.sin(a), -.018), (.11 * math.cos(a), .11 * math.sin(a), -.016), (.208 * math.cos(a), .208 * math.sin(a), 0)], rsec(.024, .006, .002), 'chrome') for a in (pi / 2, pi * 7 / 6, -pi / 6)]; lathe([(.001, .012), (.030, .008), (.042, -.006), (.045, -.030)], 'h', seg=48, mat='plastic', c=(.55, .04, .03)); [lathe([(.214 + .0165 * math.cos(t), .0165 * math.sin(t)) for t in lin(0, 2 * pi, 9)], 'h', seg=96, mat='vinyl', c=vin)] if False else None
    [o.data.transform(m) for o in q]; PARTS.extend(q); tube([(2.50, -.52, 2.02), (2.76, -.52, 1.66)], .022, 'black', seg=20); tube([(2.56, -.50, 1.95), (2.55, -.36, 1.99)], .005, 'chrome', seg=8); tube([(2.35, .05, 1.14), (2.32, .05, 1.45), (2.26, .02, 1.62)], .008, 'chrome', seg=12, cs=5); lathe([(.001, .024)] + [(.024 * math.cos(t), .024 * math.sin(t)) for t in lin(1.4, -1.2, 9)], 'h', (2.26, .02, 1.64), 24, 'plastic', (.6, .05, .04))
    for w, c, h in ((-.27, 'red', 2.66), (-.135, 'ochre', 2.68), (0, 'indigo', 2.68), (.135, 'ochre', 2.68), (.27, 'red', 2.66)): hang(2.775, w, h - .05, 1.0, c); [lathe([(.001, .009)] + [(.009 * math.cos(t), .009 * math.sin(t)) for t in lin(1.2, -1.2, 7)] + [(.001, -.009)], 'h', (2.775, w, h - .038 + .018 * k), 14, 'plastic', STR[('cream', 'red', 'green')[k % 3]]) for k in range(3)]
    garland([(2.72, -1.0, 2.70), (2.78, -.5, 2.60), (2.785, 0, 2.66), (2.78, .5, 2.60), (2.72, 1.0, 2.70)], .036, .9, 8); garland([(2.66, -.25, 2.0), (2.60, .1, 1.97), (2.60, .6, 1.96), (2.68, .95, 2.0)], .036, .9, 8); garland([(2.86, -.98, 2.10), (2.84, -1.0, 2.35), (2.79, -.99, 2.62)], .036, .8, 4); garland([(2.86, .98, 2.10), (2.84, 1.0, 2.35), (2.79, .99, 2.62)], .036, .8, 4)


# ---------------------------------------------------------------- nose
def nloop(l, a, h0, h1, n=3.4, seg=112): c, b = (h0 + h1) / 2, (h1 - h0) / 2; q = lambda x: math.copysign(abs(x) ** (2 / n), x); return [P(l, a * q(math.cos(t)), c + b * q(math.sin(t)) - (.05 * abs(q(math.cos(t))) ** 3 if math.sin(t) > 0 else 0)) for t in [2 * pi * (i + .5) / seg for i in range(seg)]]
NT = spl([(2.80, .99, .96, 2.02), (3.05, .97, .96, 1.99), (3.28, .92, .96, 1.94), (3.46, .85, .95, 1.86), (3.57, .77, .95, 1.76), (3.63, .69, .97, 1.67), (3.655, .60, 1.0, 1.58)], 8)
GO, GI = rounded([(-.60, 1.03), (.60, 1.03), (.55, 1.60), (-.55, 1.60)], [.10, .10, .22, .22], 14), rounded([(-.53, 1.09), (.53, 1.09), (.485, 1.545), (-.485, 1.545)], [.07, .07, .18, .18], 14); GF = lambda a, b, d: (3.655 - .05 * (a / .6) ** 2 + d, a, b)
DISC = lambda f, a, b, r, sy=1: patch(lambda t, q: f(a + q * math.cos(t), b + q * math.sin(t) * sy), lin(0, 2 * pi, 73), lin(.001, r, 9), 'disc', art=lambda t, q: (.5 + q / r * .455 * math.cos(t), .5 + q / r * .455 * math.sin(t)), sup=0)
def stripe(f, pts, w, c, n=40, up=.0010):
    """A line drawn with a liner brush: its width breathes a little, the ends run out thin."""
    p = [Vector((x, y, 0)) for x, y in spl(pts, max(2, n // (len(pts) - 1)))]; V = []; m = len(p)
    for i, x in enumerate(p): d = (p[min(m - 1, i + 1)] - p[max(0, i - 1)]).normalized(); e = Vector((-d.y, d.x, 0)); t = i / (m - 1); k = w / 2 * min(1, .15 + 9 * min(t, 1 - t)) * (1 + .13 * math.sin(i * .9) * math.sin(i * .37)); V += [P(*f(*(x + e * k * z).xy, up)) for z in (-1, 0, 1)]
    return fin(obj(V, [(i * 3 + j, i * 3 + j + 1, i * 3 + j + 4, i * 3 + j + 3) for i in range(m - 1) for j in (0, 1)]), 'enamel', c, ang=180, ed=[.03] * len(V))
def leaf(f, x, y, a, ln, c): 
    d = Vector((math.cos(a), math.sin(a))); e = Vector((-d.y, d.x)); V, F = [], []
    for i, t in enumerate(lin(0, 1, 13)): w = ln * .24 * math.sin(pi * t ** .8) * (1 - .25 * t); V += [P(*f(*(Vector((x, y)) + d * ln * t + e * (w * z + ln * .16 * t * t)), .0010)) for z in (-1, 0, 1)]
    fin(obj(V, [(i * 3 + j, i * 3 + j + 1, i * 3 + j + 4, i * 3 + j + 3) for i in range(12) for j in (0, 1)]), 'enamel', c, ang=180, ed=[.03] * len(V)); stripe(f, [(x, y), tuple(Vector((x, y)) + d * ln * .85 + e * ln * .12)], ln * .035, CREAM, 10, .0018)
GRN = (.06, .30, .12)
def lines(top, left, right):
    """Sign painter's work on the bonnet: a double line, a flower with leaves on each half, a scroll on the flanks."""
    for s in (1, -1):
        for o, w, c in ((0, .013, OCH), (.022, .005, CREAM)): stripe(top, [(2.99, s * (.075 + o)), (3.20, s * (.075 + o)), (3.42, s * (.070 + o)), (3.55, s * (.062 + o))], w, c); stripe(top, [(2.99, s * (.80 - o)), (3.15, s * (.78 - o)), (3.32, s * (.71 - o)), (3.45, s * (.58 - o)), (3.52, s * (.40 - o))], w, c)
        [leaf(top, 3.185 + .10 * math.cos(a), s * (.41 + .10 * math.sin(a)), s * a, .115, GRN if i % 2 else TEAL) for i, a in enumerate((.5, 1.25, pi - .5, pi - 1.25, -.5, -1.25, pi + .5, pi + 1.25))]; DISC(top, 3.185, s * .41, .115)
        f = left if s > 0 else right
        for o, w, c in ((0, .012, OCH), (.020, .005, CREAM)): stripe(f, [(2.93, 1.21 + o), (3.15, 1.21 + o), (3.36, 1.22 + o), (3.50, 1.25 + o)], w, c)
def nose():
    global NOSE; n = loft([nloop(*x) for x in NT], 'enamel', RED, keep=False); cut(n, prism(offset(GI, .008), 'l', 3.50, 3.9)); edkd(n, 35); fin(n, 'enamel', RED, ang=40); NOSE = onto(n, 'l', 1); lines(onto(n, 'h', 1), onto(n, 'w', 1), onto(n, 'w', -1))
    # centre strip, side strips, panel gap round the back of the bonnet, latches, louvres
    top = lambda l: interp([(x[0], x[3]) for x in NT], l); wid = lambda l: interp([(x[0], x[1]) for x in NT], l)
    sweep([(l, 0, top(l) + .004) for l in lin(2.945, 3.60, 24)] + [(3.638, 0, 1.655)], rsec(.034, .026, .008), 'chrome'); lathe([(.001, .05), (.012, .044), (.018, .02), (.017, -.01), (.022, -.03)], 'l', (3.33, 0, 1.965), 32, 'chrome')
    for s in (1, -1):
        def flank(l, h):  # a point on the side of the nose at height h
            x = np.array([interp([(q[0], q[k]) for q in NT], l) for k in (1, 2, 3)]); c, b = (x[1] + x[2]) / 2, (x[2] - x[1]) / 2; t = min(.999, abs((h + (.03 if h > c else 0) - c) / b)); return s * x[0] * (1 - t ** 3.4) ** (1 / 3.4)
        sweep([(l, flank(l, 1.80 - .16 * sm(2.9, 3.55, l)) + s * .003, 1.80 - .16 * sm(2.9, 3.55, l)) for l in lin(2.86, 3.52, 18)], rsec(.020, .012, .005), 'chrome', up=(0, 0, 1))
        for i in range(7):  # pressed louvres with a real slot behind the lip
            l = 2.985 + i * .062; h0, h1 = 1.50 - .006 * i, 1.705 - .010 * i; L = []
            for t in lin(0, 1, 13): h = lerp(h0, h1, t); w = flank(l, h); k = math.sin(pi * min(1, max(0, t))) ** .35; L.append([P(l + x, w + s * y * k, h) for x, y in ((-.026, -.003), (-.018, .004), (-.006, .013), (.006, .018), (.012, .017), (.010, .013), (.0, .009), (-.010, .003))])
            loft(L, 'enamel', RED, cap=False); w = flank(l + .016, (h0 + h1) / 2); L = [[P(l + x, flank(l + x, h) + s * .0016, h) for x in (.004, .012, .020)] for h in lin(h0 + .012, h1 - .012, 7)]; loft(L, 'void', cap=False, closed=False)
        for l in (3.02, 3.36): h = 1.42; w = flank(l, h); block((l - .012, l + .012), (w + s * .0, w + s * .012), (h - .055, h + .045), 'chrome', bev=.003); tube([(l, w + s * .012, h + .03), (l, w + s * .026, h), (l, w + s * .014, h - .04)], .005, 'chrome', seg=12, cs=5); bolts([((l, w + s * .012, h - .046), (0, s, 0)), ((l, w + s * .012, h + .038), (0, s, 0))], .004)
        L = [(2.945, s * w, h) for w, h in ((.985, 1.12), (.99, 1.40), (.985, 1.72), (.95, 1.90), (.80, 1.99), (.40, 2.012), (0, 2.016))]; tube(L, .009, 'rubber', seg=12, cs=6)
    # grille: painted surround, chrome bars, fan cowl and radiator core well behind them
    ringframe(GO, GI, GF, -.02, .062, 'enamel', CREAM, back=-.10, r=.018, mx=.06, along=1); p, _ = dense(offset(GO, .003), GO, .05); sweep([GF(a, b, .004) for a, b in p], ([(.007 * math.cos(t), .007 * math.sin(t)) for t in lin(0, 2 * pi, 11)[:-1]], None), 'rubber', closed=True, up=(1, 0, 0)); p, _ = dense(offset(GI, .018), GI, .05); sweep([GF(a, b, .064) for a, b in p], ([(.006 * math.cos(t), .006 * math.sin(t)) for t in lin(0, 2 * pi, 11)[:-1]], None), 'chrome', closed=True, up=(1, 0, 0)); q = offset(GO, -.034); q = [Vector(x) for x in q + q[:1]]; cl = np.cumsum([0] + [(b - a).length for a, b in zip(q, q[1:])]); bolts([(GF(float(np.interp(t, cl, [x[0] for x in q])), float(np.interp(t, cl, [x[1] for x in q])), .0615), (1, 0, 0)) for t in lin(0, cl[-1], 25)[:-1]], .0055, 'chrome')
    patch(lambda w, h: (3.515, w, h), lin(-.55, .55, 8), lin(1.07, 1.58, 6), 'radiator', sup=0); [block((3.515, 3.545), (s * .46, s * .55), (1.07, 1.58), 'under', bev=.004) for s in (1, -1)]; [block((3.52, 3.55), (-.55, .55), (h - .012, h + .012), 'under', bev=.003) for h in (1.10, 1.545)]
    for w in lin(-.44, .44, 11): hh = 1.555 - .05 * (abs(w) / .44) ** 4; sweep([GF(w, h, .024 + .010 * math.sin((h - 1.07) / (hh - 1.07) * pi)) for h in lin(1.07, hh, 14)], rsec(.015, .030, .007), 'chrome', up=(1, 0, 0))
    [tube([GF(w, h, .008) for w in lin(-.50, .50, 13)], .005, 'chrome', seg=12) for h in (1.215, 1.44)]
    a = [(0, r, t) for t in lin(0, 2 * pi, 65) for r in (.001,)]; patch(lambda t, r: (3.735 + .014 * (1 - (r / .165) ** 2), r * math.cos(t), 1.335 + r * math.sin(t)), lin(0, 2 * pi, 97), lin(.001, .165, 9), 'disc', art=lambda t, r: (.5 + r / .165 * .455 * math.cos(t), .5 + r / .165 * .455 * math.sin(t)), sup=0); lathe([(.158, -.045), (.182, -.040), (.186, -.012)] + [(.173 + .013 * math.cos(t), .010 * math.sin(t)) for t in lin(0, pi, 9)] + [(.160, -.004)], 'l', (3.735, 0, 1.335), 128, 'chrome'); [tube([(3.70, .17 * math.cos(t), 1.335 + .17 * math.sin(t)), (3.67, .27 * math.cos(t), 1.335 + .20 * math.sin(t))], .007, 'steel', seg=12) for t in (.4, pi - .4, pi + .4, -.4)]


def wings():
    wp = spl([(1.80, .60), (1.83, .82), (1.97, 1.03), (2.22, 1.155), (2.50, 1.185), (2.80, 1.185), (3.10, 1.18), (3.34, 1.13), (3.49, 1.02), (3.545, .88), (3.53, .74)], 5)
    for s in (1, -1):
        L = []; E = []
        for i, (l, h) in enumerate(wp):
            t = i / (len(wp) - 1); a = lerp(pi + .15, -.12, sm(0, .72, t) * .35 + min(1, t / .74) * .65); ia, ib = (FA + .60 * math.cos(a), .50 + .60 * math.sin(a)) if t < .74 else (lerp(3.07, 3.40, (t - .74) / .26), lerp(.43, .72, min(1, (t - .74) / .13))); d = np.array([ia - l, ib - h]); L_ = np.linalg.norm(d) + 1e-6; e = lambda k: np.array([l, h]) + d * min(1, k / L_)
            L.append([P(x, s * w, y) for x, y, w in [(ia, ib, 1.16), (ia, ib, 1.222), (*e(L_ - .012 if L_ > .02 else L_), 1.238), (*e(.60 * L_), 1.246), (*e(.085), 1.244), (*e(.045), 1.238), (*e(.016), 1.220), (*e(.003), 1.190), (*e(0), 1.14), (*e(0), 1.0), (*e(.004), .80), (*e(.01), .62)]])
        o = loft(L, 'enamel', RED, cap=False, closed=False, keep=False); mod(o, 'SUBSURF', levels=2, render_levels=2); [o.data.uv_layers.remove(u) for u in list(o.data.uv_layers)]; vals = []
        for v in o.data.vertices: l, w, h = -v.co.y, abs(v.co.x), v.co.z; r = math.hypot(l - FA, h - .5); vals.append(min(.03, abs(r - .60) if l < 3.08 else .03, max(0, 1.262 - w + .010) if w > 1.21 and h > .9 else .03))
        fin(o, 'enamel', RED, ang=60, ed=vals); fixn(o); bm = bmesh.new(); bm.from_mesh(o.data)   # open the wing where the headlamp shell sits in it
        rh = lambda l: interp([(3.16, .025), (3.19, .070), (3.30, .113), (3.43, .143), (3.50, .155), (3.60, .155)], l); near = lambda v: (abs(v.co.x) - .895) ** 2 + (v.co.z - 1.10) ** 2 < .24 ** 2 and -v.co.y > 3.12
        for _ in range(2): bmesh.ops.subdivide_edges(bm, edges=list({e for f_ in bm.faces if any(near(v) for v in f_.verts) for e in f_.edges}), cuts=1, use_grid_fill=True)
        bmesh.ops.delete(bm, geom=[f_ for f_ in bm.faces if all(near(v) and math.hypot(abs(v.co.x) - .895, v.co.z - 1.10) < rh(-v.co.y) for v in f_.verts)], context='FACES'); bm.to_mesh(o.data); bm.free(); f = onto(o, 'w', s)
        for r, w, c in ((.668, .014, OCH), (.690, .005, CREAM)): stripe(f, [(FA + r * math.cos(a), .5 + r * math.sin(a) * (1 if r < .7 else 1)) for a in lin(.36, pi - .30, 14)], w, c, 78)
        DISC(f, 3.285, .80, .098); [leaf(f, 3.285 + .092 * math.cos(a), .80 + .092 * math.sin(a), a, .080, GRN if i % 2 else TEAL) for i, a in enumerate((1.0, 1.75, 2.6, -1.0, -1.75, -2.5))]
        patch(lambda a, w: (FA + .604 * math.cos(a), s * w, .50 + .604 * math.sin(a)), lin(-.1, pi + .1, 40), lin(.50, 1.20, 4), 'under', sup=0); arc = [(FA + .605 * math.cos(a), s * 1.226, .5 + .605 * math.sin(a)) for a in lin(.05, pi + .1, 40)]; tube(arc, .009, 'rubber', seg=12); arc = [(*q, ) for q in wp]; tube([(l, s * 1.0, h + .004) for l, h in wp[8:-10]], .007, 'rubber', seg=10)
        bolts([((FA + .625 * math.cos(a), s * 1.246, .5 + .625 * math.sin(a)), (0, s, 0)) for a in lin(.35, pi - .2, 11)], .005)
        hc = (3.50, s * .895, 1.10); lathe([(.001, -.345)] + [(r, d) for r, d in spl([(.030, -.340), (.075, -.31), (.118, -.20), (.148, -.07), (.160, .0), (.163, .022)], 7)], 'l', hc, 112, 'enamel', RED, ed=None); inst(lampunit(.140), T(hc[0] + .030, *hc[1:])); lathe([(.163, .012), (.168, .020), (.163, .028)], 'l', hc, 112, 'rubber')
        L = [[P(hc[0] + x, hc[1] + (r + .001) * math.cos(t), hc[2] + (r + .001) * math.sin(t)) for x, r in ((.030, .1605), (.060, .166), (.090, .171), (.128, .176), (.130, .173), (.090, .168), (.060, .163), (.030, .157))] for t in lin(.42, pi - .42, 40)]; loft(L, 'chrome')  # the brow over each headlamp
        inst(coverlamp(.040, 'amber', .75), T(3.375, s * 1.13, 1.185)); lathe([(.050, -.06), (.052, -.01), (.050, .0)], 'l', (3.375, s * 1.13, 1.185), 40, 'enamel', RED)


BL = lambda w: 3.80 - .11 * sm(.7, 1.25, abs(w)) ** 1.5
def bumper():
    sec = rounded([(-.10, .575), (.012, .575), (.012, .825), (-.10, .825)], [.004, .022, .022, .004], 6); ed = [min(.03, min(math.dist(p, q) for q in ((.012, .60), (.012, .80)))) for p in sec]; s_, e_ = [], []
    for i, p in enumerate(sec): s_.append(p); e_.append(0 if p[0] > -.05 else .03); q = sec[(i + 1) % len(sec)]; d = math.dist(p, q); [(s_.append((lerp(p[0], q[0], k), lerp(p[1], q[1], k))), e_.append(min(.03, d * min(k, 1 - k)))) for k in (.1, .5, .9)] if d > .05 else None
    loft([[P(BL(w) + x, w, h) for x, h in s_] for w in lin(-1.24, 1.24, 61)], 'enamel', RED, ed=e_, along=1); patch(lambda w, h: (BL(w) + .0135, w, h), lin(-1.235, 1.235, 60), [.600, .800], 'b4', art=lambda w, h: (abs(w) / 1.98, .01 + .98 * (h - .600) / .2), sup=0)
    for s in (1, -1):
        block((3.80, 3.855), (s * .34 - .034, s * .34 + .034), (.53, .87), 'enamel', OCH, .012, 3); block((3.40, 3.72), (s * .42 - .04, s * .42 + .04), (.62, .80), 'under', bev=.006); bolts([((3.856, s * .34, h), (1, 0, 0)) for h in (.60, .80)], .010); tube([(3.76, s * .72, .59), (3.84, s * .72, .57), (3.885, s * .72, .52), (3.875, s * .72, .465), (3.82, s * .72, .45), (3.785, s * .72, .475)], .015, 'steel', seg=16, cs=6); lathe([(.028, .0), (.028, .010), (.016, .014)], 'l', (3.813, s * .72, .585), 28, 'steel')
        inst(lampunit(.066, .8), T(3.835, s * .52, .905)); lathe([(.001, -.060)] + [(r, d) for r, d in spl([(.02, -.058), (.050, -.040), (.070, -.010), (.078, .012)], 5)], 'l', (3.810, s * .52, .905), 72, 'black'); sweep([(3.79, s * .52, .82), (3.79, s * .52, .84)], rsec(.03, .012), 'steel'); tube([(3.76, s * .52, .90), (3.70, s * .50, .88), (3.60, s * .46, .92), (3.45, s * .44, .95)], .004, 'cable', seg=8, cs=5); inst(coverlamp(.024, 'amber', .3), T(BL(1.12) + .018, s * 1.12, .70))
    for i, w in enumerate(lin(-1.14, 1.14, 21)): hang(BL(w) - .012, w, .575, 1.15, ('red', 'indigo', 'ochre')[i % 3], None)
    # a lemon and seven chillies on a black thread, for luck
    tube([(3.86, .0, .60), (3.862, 0, .40)], .0012, 'thread', STR['black'], 6); lathe([(.001, .030)] + [(.021 * math.cos(t) + .0005, .027 * math.sin(t)) for t in lin(1.35, -1.35, 13)] + [(.001, -.031)], 'h', (3.862, 0, .405), 28, 'plastic', (.93, .78, .08)); [tube([(3.862, 0, .45 + .014 * i), (3.862 + .02 * math.cos(i * 1.9), .02 * math.sin(i * 1.9), .452 + .014 * i), (3.862 + .05 * math.cos(i * 1.9), .05 * math.sin(i * 1.9), .435 + .014 * i), (3.862 + .070 * math.cos(i * 1.9), .070 * math.sin(i * 1.9), .405 + .014 * i)], .0052, 'plastic', (.10, .42, .06), 10, 5, taper=lambda t: 1.05 - .95 * t ** 2) for i in range(7)]


# ---------------------------------------------------------------- visor board, eaves, rack, bedding
H0 = 2.86; vtop = lambda w: 3.33 + .15 * math.exp(-(w / .42) ** 2) - .05 * sm(.95, 1.25, abs(w)); vf = lambda w, h: 3.10 - .16 * (w / 1.25) ** 2 + .16 * (h - H0)
def pennants(fn, n, h, nrm, first=0, tas=0., wave=.012, along='q'):
    """Bunting: cloth with folds, a hem, corded edges and a small tassel at the point. fn(q, drop, i) -> (l, w, h); nrm: the way it can swing."""
    N = Vector(nrm)
    for i in range(n):
        a, b = i / n, (i + 1) / n; c = (first + i) % 8; ph = i * 2.3 + first; nx, ny = 11, 15; prof = lambda t: 1 - max(0, (t - .4) / .6) * .985; V, A, ME = [], [], []; wide = (Vector(fn(b, 0, i)) - Vector(fn(a, 0, i))).length
        def pt(k, t, i=i, a=a, b=b, ph=ph): p = Vector(fn((a + b) / 2 + k * prof(t) * (b - a) * .96, t * h, i)); return p + N * (wave * (t ** .8) * (math.sin(k * 7.5 + ph) + .6 * math.sin(k * 13 + ph * 1.7 + t * 2)) + .02 * t * t * math.sin(ph))
        for j in range(ny):
            t = j / (ny - 1)
            for x in range(nx): k = x / (nx - 1) - .5; V.append(P(*pt(k, t))); A.append(((c + .5 + k * prof(t) * .96) / 8, .496 - t * .242)); ME.append((k * prof(t) * wide, t * h))
        o = obj(V, [(j * nx + x, j * nx + x + 1, (j + 1) * nx + x + 1, (j + 1) * nx + x) for j in range(ny - 1) for x in range(nx - 1)]); vi = [l.vertex_index for l in o.data.loops]; o.data.uv_layers.new(name='ART').data.foreach_set('uv', [z for q in vi for z in A[q]]); o.data.uv_layers.new(name='MET').data.foreach_set('uv', [z for q in vi for z in ME[q]]); fin(o, 'sail', ang=180)
        for sg in (-.5, .5): tube([tuple(pt(sg, t)) for t in lin(0, 1, 13)], .0024, 'thread', STR['ochre'] if c % 2 else STR['cream'], 6)
        tube([tuple(pt(k, 0) + Vector((0, 0, .003))) for k in lin(-.5, .5, 5)], .0042, 'thread', STR['cream'], 6)
        if tas: hang(*pt(0, 1), tas, ('indigo', 'red')[c % 2], 'ochre', .2)
def visor():
    ws = lin(-1.25, 1.25, 121); patch(lambda w, t: (vf(w, lerp(H0, vtop(w), t)), w, lerp(H0, vtop(w), t)), ws, lin(0, 1, 14), 'crown', art=lambda w, t: (min(1, abs(w) / 1.25), t), sup=0)
    for i in range(3): t0, t1 = i / 3 + .004, (i + 1) / 3 - .004; loft([[P(vf(w, lerp(H0, vtop(w), t)) - d, w, lerp(H0, vtop(w), t)) for d, t in ((.0015, t0), (.0015, t1), (.028, t1), (.028, t0))] for w in lin(-1.25, 1.25, 41)], 'plank', MAROON, along=1)
    s1 = rsec(.070, .044, .012, 4); sweep([(vf(w, vtop(w)) - .012, w, vtop(w) + .008) for w in ws], s1, 'paintwood', RED, along=1); sweep([(vf(w, H0) + .004, w, H0 - .012) for w in lin(-1.255, 1.255, 41)], rsec(.10, .062, .014, 4), 'paintwood', RED, along=1); sweep([(vf(w, H0) + .044, w, H0 + .012) for w in lin(-1.25, 1.25, 41)], rsec(.010, .016, .004), 'paintwood', OCH, along=1); sweep([(vf(w, vtop(w)) + .020, w, vtop(w) - .016) for w in ws], rsec(.008, .014, .003), 'paintwood', OCH, along=1)
    for i, w in enumerate(lin(-1.16, 1.16, 17)):  # carved lobes along the top, each with a rim and a boss
        h, r = vtop(w) + .022, .066 - .010 * (abs(w) / 1.2); d = vf(w, h); col = (OCH, TEAL, OCH, RED)[i % 4]; arc = lambda k: [(w + r * k * math.cos(a), h + r * k * 1.15 * math.sin(a)) for a in lin(0, pi, 21)]
        loft([[P(d + x, a, b) for a, b in arc(k)] for x, k in ((-.026, .96), (-.024, 1), (.004, 1), (.010, .96), (.010, .84), (.003, .78), (.004, .6), (.008, .3), (.008, .02))], 'paintwood', col, ed=None); lathe([(.016, .006), (.014, .014), (.001, .017)], 'l', (d, w, h + r * .42), 24, 'paintwood', IVORY)
    for w in (-1.0, -.35, .35, 1.0): sweep([(2.70, w, 3.09), (vf(w, 3.24) - .04, w, 3.24)], rsec(.036, .030, .006), 'wood', DARKW)
    for sgn in (1, -1): sweep([(vf(1.25, h), sgn * 1.255, h) for h in lin(H0 - .03, vtop(1.25) + .02, 6)], rsec(.05, .034, .010), 'paintwood', RED, up=(1, 0, 0), along=2)
    loft([[P(l - .16 * (w / 1.2) ** 2, w, h) for l, h in rounded([(2.76, 2.79), (3.13, 2.695), (3.137, 2.722), (2.76, 2.835)], .006, 3)] for w in lin(-1.12, 1.12, 31)], 'enamel', RED, along=1); tube([(3.135 - .16 * (w / 1.2) ** 2, w, 2.709) for w in lin(-1.12, 1.12, 41)], .010, 'chrome', seg=14)
    pennants(lambda q, d, i: (lambda w: (3.142 - .16 * (w / 1.2) ** 2, w, 2.700 - d))(lerp(-1.10, 1.10, q)), 15, .125, (1, 0, 0), 0, .55, .006)
    for i, w in enumerate(lin(-.96, .96, 7)):
        c = (vf(w, H0) + .046, w, H0 + .052)
        if i % 2: inst(coverlamp(.040, 'amber', .5), T(*c))
        else: inst(lampunit(.0402, .55, bez=.010), T(c[0] + .012, *c[1:]))
        lathe([(.030, -.055), (.048, -.030), (.052, .004)], 'l', c, 48, 'chrome'); 
        if i: tube([(c[0] - .032, w - .035, c[2] - .03), (c[0] - .030, w - .16, c[2] - .040), (c[0] - .032, w - .285, c[2] - .03)], .0035, 'cable', seg=8, cs=6)
    for s in (1, -1):
        y = lambda h: s * (hw(3.0) + .035 + .02 * (h - 2.9)); patch(lambda l, h: (l, y(h), h), lin(1.215, 2.905, 40), lin(2.868, 3.068, 5), 'b1', art=lambda l, h: (l / 2.75 * -s, .01 + .98 * (h - 2.868) / .2), sup=0); block((1.21, 2.91), (y(2.9) - s * .006, y(2.9) - s * .026), (2.86, 3.07), 'plank', MAROON); block((1.20, 2.92), (s * (hw(3) + .02) - .030, s * (hw(3) + .02) + .030), (3.065, 3.100), 'paintwood', RED, .008, 3); block((1.20, 2.92), (s * (hw(3) + .02) - .030, s * (hw(3) + .02) + .030), (2.832, 2.870), 'paintwood', RED, .008, 3)
        for i, l in enumerate(lin(1.28, 2.78, 13)): hang(l, s * (hw(3) + .054), 2.838, .98, ('red', 'indigo', 'ochre')[i % 3], None)
        for h in (3.30, 3.42): tube([(2.72, s * .60, h), (2.71, s * .88, h), (2.65, s * .985, h), (2.50, s * 1.0, h), (1.45, s * 1.0, h), (1.30, s * .985, h), (1.24, s * .88, h), (1.23, s * .60, h)], .0155, 'chrome' if h > 3.4 else 'steel', seg=16, cs=6)
        for l in (1.36, 1.95, 2.58): tube([(l, s * 1.0, 3.42), (l, s * 1.0, 3.12), (l, s * 1.02, 3.06)], .013, 'steel', seg=14, cs=3); [lathe([(.021, -.012), (.022, 0), (.021, .012)], 'h', (l, s * 1.0, h), 20, 'steel', cap=True) for h in (3.30, 3.42)]; lathe([(.034, 0), (.034, .008), (.018, .012)], 'h', (l, s * 1.012, 3.098), 24, 'steel')
    for l in (1.23, 2.72): [tube([(l, -.60, h), (l, .60, h)], .0155, 'chrome' if h > 3.4 else 'steel', seg=16, cap=False) for h in (3.30, 3.42)]
    for l in lin(1.36, 2.62, 7): block((l - .055, l + .055), (-1.0, 1.0), (3.212, 3.240), 'wood', DARKW, .006); rivets([((l, w, 3.24), (0, 0, 1)) for w in (-.94, .94)], .006)


def roll(l, w, h, r, ln, mat='cloth', c=(1, 1, 1), yaw=0., uv=(.5, .75), turns=5, pinch=(-.22, .22)):
    """A quilt rolled up tight, its layers showing at the ends, tied with rope."""
    n = 40 * turns; ri = r * .12; q = lambda a, o: ri + (r - ri) * (a / (2 * pi * turns)) + o; th = (r - ri) / turns * .80; R = random.Random(int(l * 100 + r * 999)); xs = sorted(lin(-.5, .5, 61) + [p + e for p in pinch for e in (-.012, 0, .012)]); L, A, ME = [], [], []; a0 = R.uniform(2.6, 3.6)
    for x in xs:
        pk = min(abs(x - p) for p in pinch); sq = 1 - .17 * math.exp(-(pk / .022) ** 2) + .012 * math.sin(x * 31 + r * 50); endr = 1 - .06 * max(0, (abs(x) - .485) / .015); row, ua, me = [], [], []
        for side in (0, 1):
            for j in (range(n + 1) if side == 0 else range(n, -1, -1)): t = j / n * 2 * pi * turns; o_ = (th if side == 0 else 0); puff = (.0045 * abs(math.sin(x * 24)) * abs(math.sin(t * 6)) if side == 0 and j > n - 45 else 0); rr = (q(t, o_ - th) + puff) * (sq if j > n - 90 else 1) * endr; row.append((x * ln + .006 * math.sin(t * 1.3 + r * 77) * (abs(x) > .49), rr * math.cos(t + a0), rr * math.sin(t + a0))); ua.append(((x + .5) * min(1, ln / 1.9) + r, lerp(uv[0] + .004, uv[1] - .004, 1 - abs((j / n * turns * r / .062) % 2 - 1) if side == 0 else .5))); me.append((x * ln, t * r))
        L.append(row); A.append(ua); ME.append(me)
    m = len(L[0]); o = obj([(a, -b, d) for row in L for a, b, d in row], [(i * m + j, i * m + j + 1, (i + 1) * m + j + 1, (i + 1) * m + j) for i in range(len(L) - 1) for j in range(m - 1)] + [tuple(e * m + z for z in ((j, j + 1, m - 2 - j, m - 1 - j))) for e in (0, len(L) - 1) for j in range(n)]); vi = [x.vertex_index for x in o.data.loops]; fa = [x for a in A for x in a]; fm = [x for a in ME for x in a]; o.data.uv_layers.new(name='ART').data.foreach_set('uv', [z for i in vi for z in fa[i]]); o.data.uv_layers.new(name='MET').data.foreach_set('uv', [z for i in vi for z in fm[i]]); M_ = T(l, w, h) @ Matrix.Rotation(yaw, 4, 'Z'); o.data.transform(M_); fin(o, mat, c, ang=180)
    for p in pinch:
        for e in (-.006, .006): tube([(r * .87 * math.cos(t), p * ln + e + .002 * math.sin(3 * t), r * .87 * math.sin(t)) for t in lin(0, 2 * pi, 41)[:-1]], .0062, 'rope', seg=8, closed=True).data.transform(M_)
def bedding():
    roll(1.50, -.05, 3.425, .175, 1.55, yaw=.03); roll(1.86, .06, 3.415, .165, 1.50, 'vinyl', (.05, .07, .36), -.03); roll(2.21, -.03, 3.425, .175, 1.60, yaw=.02, uv=(.76, .99)); roll(2.52, .02, 3.375, .13, 1.35, 'vinyl', (.55, .03, .04), 0); roll(1.69, .04, 3.705, .15, 1.30, yaw=.05); roll(2.03, -.04, 3.695, .14, 1.25, yaw=-.05, uv=(.76, .99))
    pt = [(1.24, 3.32), (2.70, 3.33)] + [(l + (r + .008) * math.cos(t), h + (r + .008) * math.sin(t)) for l, h, r in ((1.50, 3.425, .175), (1.86, 3.415, .165), (2.21, 3.425, .175), (2.52, 3.375, .13), (1.69, 3.705, .15), (2.03, 3.695, .14)) for t in lin(0, 2 * pi, 49)[:-1]]; up = []   # the lashing lies taut over the whole stack: the upper outline of all the rolls
    for q in sorted(p for p in pt if 1.24 <= p[0] <= 2.70):
        while len(up) > 1 and (up[-1][0] - up[-2][0]) * (q[1] - up[-2][1]) - (up[-1][1] - up[-2][1]) * (q[0] - up[-2][0]) >= 0: up.pop()
        up.append(q)
    for w in (-.42, .46): tube([(l, w + .01 * math.sin(l * 7), h) for l, h in up], .0095, 'rope', seg=10); [tube([(l + .024 * math.cos(t), w + k, 3.42 + .024 * math.sin(t)) for t in lin(0, 2 * pi, 17)[:-1]], .0085, 'rope', seg=8, closed=True) for l in (1.235, 2.715) for k in (-.014, .004, .022)]
def build():
    cab(); cabin(); nose(); wings(); bumper(); visor(); bedding(); garland([(3.735, -.52, 1.52), (3.765, -.40, 1.455), (3.785, -.2, 1.425), (3.79, 0, 1.475), (3.785, .2, 1.425), (3.765, .40, 1.455), (3.735, .52, 1.52)], .030, 1., 8); garland([NOSE(w, h, .024) for w, h in spl([(-.66, 1.40), (-.615, 1.55), (-.50, 1.655), (-.25, 1.70), (0, 1.715), (.25, 1.70), (.50, 1.655), (.615, 1.55), (.66, 1.40)], 4)], .030, 1., 2); [hang(*NOSE(s * .665, 1.385, .02), 1.1, 'red', 'ochre') for s in (1, -1)]
