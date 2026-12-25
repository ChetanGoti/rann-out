# The gang's drum lorry: an old snub-nosed goods lorry of no make, hand painted, with a stage, speakers and three drums on its back.
# Run: Blender -b -P lorry.py -- [preview] [export]     (paint first: Blender -b -P lorry_art.py)
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lib import *
from lorry_art import REG
ARG = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []; OUT = os.environ.get('OUT', '/tmp')
reset(); TEXD = os.path.join(HERE, 'build', 'tex')
mat('lorry', (.8, .75, .62), .6, image=os.path.join(TEXD, 'lorry_d.png')); mat('trim', (.055, .055, .06), .62); mat('steel', (.10, .10, .11), .42, .6); mat('chrome', (.8, .8, .8), .15, 1); mat('glass', (.10, .13, .14), .04, 0, alpha=.35)
mat('rubber', (.045, .043, .042), .85); mat('rim', (.17, .17, .18), .38, .8); mat('dark', (.02, .02, .022), .9); mat('under', (.07, .06, .055), .8, .2); mat('lamp', (1, .95, .85), .2, emit=(1, .86, .66, 5)); mat('tail', (.55, .02, .02), .2, emit=(1, .03, .02, 1.2)); mat('amber', (.9, .4, .05), .3, emit=(1, .4, .05, .6)); mat('glow', (1, .7, .4), .5, emit=(1, .56, .22, 6))
mat('cloth', (.6, .1, .1), .85, image=os.path.join(TEXD, 'cloth.png')); mat('sail', (.6, .1, .1), .85, image=os.path.join(TEXD, 'cloth.png')); mat('red', (.62, .05, .05), .85); mat('indigo', (.12, .14, .42), .85)
FA, RA, WR = 2.48, -1.95, .50            # axles and wheel radius
TF, TR1, TR2 = 1.02, .80, 1.09           # wheel centres sideways: front, rear inner, rear outer
BH, B0, B1, BW = 1.25, 1.05, -3.78, 1.25  # load bed: floor height, front, back, half width
PF = 1.55                                # stage height
T0 = (1, 1, 1); RUSTT, DARKW, OCH, TEALT, COPPER, GREY = (.40, .115, .065), (.42, .36, .33), (.86, .50, .19), (.115, .25, .24), (.62, .27, .12), (.55, .60, .66)  # tints that turn the worn cream sheet into other old paints
parts = []
def lerp(a, b, t): return a + (b - a) * t
def sm(a, b, x): t = max(0, min(1, (x - a) / (b - a))); return t * t * (3 - 2 * t)
def interp(tab, x):
    for (a, p), (b, q) in zip(tab, tab[1:]):
        if x <= b: return lerp(p, q, max(0, min(1, (x - a) / (b - a))))
    return tab[-1][1]
def add(*o):
    for x in o: parts.extend(x if isinstance(x, (list, tuple)) else [x])
    return o[0]


ALIAS = {'rope': (.48, .354, .226), 'cream': (.95, .86, .72), 'cone': (.085, .075, .07), 'conecap': (.36, .33, .30), 'baffle': (.050, .045, .045), 'mari': (1.0, .30, .025)}  # plain colours that share the painted sheet, so they cost no extra draw
for k in ALIAS: mat(k)


# ---- painting and tinting ------------------------------------------------------------------------------------------
def uvl(o): return o.data.uv_layers[0] if o.data.uv_layers else o.data.uv_layers.new(name='UVMap')
def tint(o, c):
    a = o.data.color_attributes.get('TINT') or o.data.color_attributes.new('TINT', 'FLOAT_COLOR', 'POINT'); a.data.foreach_set('color', list((*c, 1)) * len(o.data.vertices)); return o
def region(n, pad=1.2): x0, y0, x1, y1 = REG[n]; return (x0 + pad) / 1024, (x1 - pad) / 1024, 1 - (y1 - pad) / 1024, 1 - (y0 + pad) / 1024
def pic(o, n, fn, sel=None):
    """Lay painting n on o: fn(l, w, h) -> 0..1 across and up."""
    u0, u1, v0, v1 = region(n); d = uvl(o).data
    for p in o.data.polygons:
        if sel and not sel(p): continue
        for i in p.loop_indices: c = o.data.vertices[o.data.loops[i].vertex_index].co; s, t = fn(-c.y, c.x, c.z); d[i].uv = (lerp(u0, u1, s), lerp(v0, v1, max(0, min(1, t))))
    return o
SEED = [0]
def skin(o, n='sheet', c=T0, ppm=230, along=None, sel=None):
    """Cover o with a worn surface, box mapped. along: the axis (l, w, h = 0, 1, 2) the wood grain follows."""
    SEED[0] += 1; r = np.random.default_rng(SEED[0]).random(2); u0, u1, v0, v1 = region(n, 2); W, H = u1 - u0, v1 - v0; k = ppm / 1024; d = uvl(o).data; me = o.data
    if along is None: along = -1
    for p in me.polygons:
        if sel and not sel(p): continue
        nn = (abs(p.normal.y), abs(p.normal.x), abs(p.normal.z)); ax = max(range(3), key=lambda i: nn[i]); rest = [i for i in (0, 1, 2) if i != ax]
        a, b = (along, [i for i in rest if i != along][0]) if along in rest else (rest[0], rest[1]); q = []
        for i in p.loop_indices: v = me.vertices[me.loops[i].vertex_index].co; L = (-v.y, v.x, v.z); q.append((L[a] * k + r[0] * W, L[b] * k + r[1] * H))
        for j, S_ in ((0, W), (1, H)):
            z = [t[j] for t in q]; lo, hi = min(z), max(z); m = math.floor((lo + hi) / 2 / S_) * S_; z = [t - m for t in z]; lo, hi = min(z), max(z)
            if hi - lo > S_: z = [(t - lo) / (hi - lo) * S_ for t in z]
            elif lo < 0: z = [t - lo for t in z]
            elif hi > S_: z = [t - hi + S_ for t in z]
            q = [(z[i], t[1]) if j == 0 else (t[0], z[i]) for i, t in enumerate(q)]
        for i, (s, t) in zip(p.loop_indices, q): d[i].uv = (u0 + s, v0 + t)
    return tint(o, c)
def band(o, n, axis, h0, h1, up=2, per=2.6, sel=None, c=T0):
    """Run a long border along an axis; h0..h1 is its height along `up`."""
    _, _, v0, v1 = region(n); d = uvl(o).data
    for p in o.data.polygons:
        if sel and not sel(p): continue
        for i in p.loop_indices: v = o.data.vertices[o.data.loops[i].vertex_index].co; L = (-v.y, v.x, v.z); d[i].uv = (L[axis] / per, lerp(v0, v1, max(0, min(1, (L[up] - h0) / (h1 - h0)))))
    return tint(o, c) if 'TINT' not in o.data.color_attributes else o
def J(objs, name):
    objs = [o for o in objs if o and len(o.data.vertices)]
    for o in objs:
        m = o.data.materials[0].name
        if m in ALIAS:
            o.data.materials[0] = MATS['lorry']; tint(o, ALIAS[m]); vs = o.data.vertices
            for lp, q in zip(o.data.loops, uvl(o).data): c = vs[lp.vertex_index].co; q.uv = ((872 + 17 + 15 * math.sin(c.x * 3 + c.z)) / 1024, 1 - (574 + 17 + 15 * math.sin(c.y * 3)) / 1024)  # a clean corner of the painted sheet
            if m == 'cream': o.data.color_attributes['TINT'].data.foreach_set('color', [x for v in vs for x in (*(np.array((.86, .72, .52)) if min(math.hypot(v.co.x, v.co.y), math.hypot(v.co.x, v.co.z)) < .02 else np.array((1, .90, .74))), 1)])
        if 'TINT' not in o.data.color_attributes: tint(o, T0)
    return join(objs, name)
def tag(n, *o):  # name parts for the triangle report
    for x in o:
        for y in (x if isinstance(x, (list, tuple)) else [x]): y.name = n; parts.append(y)
face = lambda ax, s: (lambda p: ((-p.normal.y, p.normal.x, p.normal.z)[ax] * s) > .6)   # picks faces that look along an axis
def plank(l, w, h, c=DARKW, n='wood', bev=.008, along=None, seg=1, name='plank'):
    """A timber: l, w, h are (from, to) pairs."""
    sz = [abs(a[1] - a[0]) for a in (l, w, h)]; o = box(name, l, w, h, 'lorry', bev, seg) if bev else box(name, l, w, h, 'lorry', 0); return skin(o, n, c, 230, along if along is not None else sz.index(max(sz)))
def cloth(o, u0, u1, v0, v1, swap=False):
    for lp in uvl(o).data: a, b = lp.uv; a, b = (b, a) if swap else (a, b); lp.uv = (lerp(u0, u1, a), lerp(v0, v1, b))
    return o
def tassel(l, w, h, s=1.0, m='red', top='cream', seg=6):
    return [lathe('tassel', [(.0005, .014 * s), (.013 * s, -.012 * s), (.021 * s, -.12 * s), (.0005, -.135 * s)], 'h', (l, w, h), 5, m)] + ([lathe('tassel', [(.0005, .018 * s), (.017 * s, .002 * s), (.0005, -.014 * s)], 'h', (l, w, h), 4, top)] if top else [])
def ringframe(name, outer, inner, fn, d0, d1, m='lorry', back=-.03):
    """A raised frame between two outlines; fn(a, b, depth) -> (l, w, h)."""
    return fix_normals(loft(name, [[P(*fn(a, b, d)) for a, b in q] for q, d in ((outer, d0), (outer, d1), (inner, d1), (inner, back))], m, cap=False))
def bar(pts, sec, name='bar', m='lorry', up=(0, 0, 1)):
    """Sweep a flat section [(across, up), ...] along points."""
    p = [Vector(q) for q in pts]; L = []
    for i, c in enumerate(p): d = (p[min(i + 1, len(p) - 1)] - p[max(i - 1, 0)]).normalized(); s = d.cross(Vector(up)).normalized(); u = s.cross(d).normalized(); L.append([P(*(c + s * a + u * b)) for a, b in sec])
    return loft(name, L, m)


# ---- cab ------------------------------------------------------------------------------------------------------------
CB = 1.20
hw = lambda h: interp([(1.0, 1.12), (1.5, 1.145), (1.95, 1.15), (2.7, 1.125), (3.1, 1.09)], h)
lf = lambda h: interp([(1.0, 2.93), (1.96, 2.93), (2.75, 2.81), (3.1, 2.79)], h)
def cabloop(h, d=0, up=0, n=(7, 4, 6)):
    a, f, b = hw(h) - d, lf(h) - d, CB + d; r, q = max(.04, .24 - d * .7), max(.03, .09 - d * .5); fr = lambda w: f - .05 * (w / a) ** 2; out = [(fr(w), w) for w in lin(-(a - r), a - r, n[0])]
    out += [(fr(a - r) - r + r * math.cos(t), a - r + r * math.sin(t)) for t in lin(0, pi / 2, n[1] + 2)[1:]]; s = out[-1][0]; out += [(l, a) for l in lin(s, b + q, n[2])[1:]]; out += [(b, a - q)]; m = [(l, -w) for l, w in reversed(out[n[0]:])]
    return [P(l, w, h + up * (1 - (w / 1.2) ** 2)) for l, w in out + m]
hs = [1.08, 1.18, 1.45, 1.75, 1.95, 2.04, 2.36, 2.70, 2.84, 3.02]
shell = loft('cab', [cabloop(h) for h in hs] + [cabloop(3.075, .025, .02), cabloop(3.105, .07, .05), cabloop(3.12, .35, .07), cabloop(3.12, .8, .08)], 'lorry'); inner = loft('ci', [cabloop(h, .035, 0, (3, 1, 2)) for h in (.9, 1.95, 2.75, 3.06)], 'lorry'); cut(shell, inner)
WS = rounded([(.045, 2.05), (1.03, 2.06), (1.00, 2.68), (.045, 2.70)], .05, 2); DW = rounded([(1.88, 2.06), (2.62, 2.06), (2.53, 2.68), (1.88, 2.68)], .05, 2); QW = rounded([(1.33, 2.12), (1.68, 2.12), (1.68, 2.64), (1.33, 2.64)], .05, 2)
cut(shell, [prism('c', WS, 'l', 2.2, 3.4), prism('c', [(-a, b) for a, b in WS], 'l', 2.2, 3.4), prism('c', DW, 'w', -2, 2), prism('c', QW, 'w', -2, 2), prism('c', rounded([(-.55, 2.1), (.55, 2.1), (.55, 2.6), (-.55, 2.6)], .05, 1), 'l', 1.0, 1.6)])
soft(shell, 32); skin(shell, 'sheet', T0, 235); inside = [p.index for p in shell.data.polygons if p.center.z < 3.085 and p.normal.x * p.center.x * 1.6 + p.normal.y * (p.center.y + 2.05) * 2 + p.normal.z * (p.center.z - 2.1) < 0]; shell.data.materials.append(MATS['dark']); [setattr(shell.data.polygons[i], 'material_index', len(shell.data.materials) - 1) for i in inside]; tag('cab', shell)
for s in (1, -1):
    side = lambda a, b, d, s=s: (a, s * (hw(b) + d), b); wood = lambda o: skin(o, 'wood', DARKW, 230)
    tag('cabtrim', wood(ringframe('f', offset(DW, .05), DW, side, 0, .030)), wood(ringframe('f', offset(QW, .045), QW, side, 0, .026)))
    front = lambda a, b, d, s=s: (lf(b) - .05 * (a / 1.12) ** 2 - .30 * sm(.86, 1.12, a) ** 2 + d, s * a, b); tag('cabtrim', wood(ringframe('f', offset(WS, .045), WS, front, 0, .035)))
    for l in (1.42, 1.505, 1.59): tag('cabtrim', tube('jali', [(l, s * (hw(2.1) - .01), 2.12), (l, s * (hw(2.6) - .01), 2.64)], .010, 'steel', 5, cap=False))
    def batten(l0, h0, l1, h1, w, d=.024, c=DARKW, n=None):  # a strip that follows the cab side
        k = 4 if abs(h1 - h0) > .3 else 2; hz = abs(l1 - l0) > abs(h1 - h0); L = [[P(*(lambda l, h, e: (l, s * (hw(h) + e), h))(lerp(l0, l1, t) + (0 if hz else x), lerp(h0, h1, t) + (x if hz else 0), e)) for x, e in ((-w / 2, -.004), (-w / 2, d * .7), (-w / 2 + .010, d), (w / 2 - .010, d), (w / 2, d * .7), (w / 2, -.004))] for t in lin(0, 1, k)]
        o = loft('bt', L, 'lorry'); skin(o, 'wood', c, 230, 0 if hz else 2); 
        if n: band(o, n, 0, h0 - w / 2 + .008, h0 + w / 2 - .008, sel=face(1, s)); tint(o, T0)
        return o
    tag('cabtrim', batten(1.27, 1.975, 2.70, 1.975, .10, .034, T0, 'b2'), batten(1.27, 1.135, 2.70, 1.135, .075), batten(1.27, 2.775, 2.60, 2.775, .085, .030), batten(1.775, 1.17, 1.775, 2.75, .070), batten(1.262, 1.17, 1.262, 2.75, .055), batten(2.715, 1.17, 2.715, 1.95, .045))
    for n, a0, a1, b0, b1 in (('door', 1.835, 2.675, 1.185, 1.915), ('vase', 1.31, 1.725, 1.185, 1.915)):  # the two painted panels
        o = grid('panel', lambda l, h: P(l, s * (hw(h) + .010), h), lin(a0, a1, 5), lin(b0, b1, 5), 'lorry'); face_out(o, (0, 0, 1.6), 0); pic(o, n, lambda l, w, h: ((l - a0) / (a1 - a0) if s < 0 else 1 - (l - a0) / (a1 - a0), (h - b0) / (b1 - b0))); tag('cabtrim', o)
    tag('cabtrim', tube('hnd', [(1.84, s * (hw(1.9) + .02), 1.895), (1.86, s * (hw(1.9) + .055), 1.90), (1.98, s * (hw(1.9) + .055), 1.90), (2.0, s * (hw(1.9) + .02), 1.895)], .010, 'chrome', 6), tube('grab', [(1.72, s * 1.16, 1.42), (1.72, s * 1.205, 1.46), (1.72, s * 1.195, 2.12), (1.72, s * 1.15, 2.16)], .013, 'chrome', 6))
    for h in (1.34, 1.76, 2.36): tag('cabtrim', box('hinge', .10, .02, .045, 'steel', 0, at=(2.71, s * (hw(h) + .028), h)))
    # steps under the door, mirror, its tassel
    for l, w, h in ((1.60, 1.12, .84), (1.60, 1.15, .52)): tag('steps', plank((l - .24, l + .24), (s * w - .10, s * w + .10), (h - .018, h + .018), DARKW, 'wood', 0))
    for l in (1.40, 1.80): tag('steps', bar([(l, s * 1.02, 1.12), (l, s * 1.20, .84), (l, s * 1.23, .50)], [(-.02, -.006), (.02, -.006), (.02, .006), (-.02, .006)], m='steel', up=(1, 0, 0)))
    tag('mirror', tube('arm', [(2.74, s * 1.12, 2.66), (2.93, s * 1.40, 2.60), (2.95, s * 1.44, 2.18), (2.74, s * 1.12, 2.03)], .012, 'steel', 6), box('mh', .045, .20, .36, 'lorry', .015, 1, at=(2.955, s * 1.45, 2.38)), box('mg', .006, .165, .32, 'chrome', 0, at=(2.93, s * 1.45, 2.38)), tassel(2.95, s * 1.45, 2.17, 1.9, 'red'), tassel(2.95, s * 1.38, 2.17, 1.5, 'indigo')); skin(parts[-6], 'sheet', RUSTT)
gl = [grid('gl', lambda w, h: P(lf(h) - .05 * (w / 1.12) ** 2 - .30 * sm(.86, 1.12, abs(w)) ** 2 - .008, w, h), a, [2.04, 2.70], 'glass') for a in ([.03, .5, .86, .95, 1.03], [-1.03, -.95, -.86, -.5, -.03])]; [face_out(g, (0, 0, 2.3)) for g in gl]; tag('glass', *gl)
tag('cabtrim', bar([(lf(2.03) + .03, 0, 2.01), (lf(2.72) + .03, 0, 2.74)], [(-.035, -.02), (.035, -.02), (.028, .014), (-.028, .014)])); skin(parts[-1], 'wood', DARKW, along=2)
for s, x in ((1, .30), (-1, -.62)): tag('cabtrim', tube('wip', [(2.975, x, 2.03), (2.90, x + .10, 2.32), (2.86, x + .16, 2.60)], .007, 'dark', 4))
# inside, seen through the glass: bench, dash, wheel on the right as in India
tag('inside', box('bench', (1.42, 1.90), (-1.0, 1.0), (1.55, 1.70), 'red', .04, 1), box('back', (1.30, 1.44), (-1.0, 1.0), (1.66, 2.28), 'red', .04, 1), box('dash', (2.62, 2.86), (-1.06, 1.06), (1.80, 1.98), 'dark', 0), box('floor', (1.25, 2.86), (-1.08, 1.08), (1.10, 1.14), 'dark', 0))
sw = lathe('sw', [(.215 + .014 * math.cos(a), .014 * math.sin(a)) for a in lin(0, 2 * pi, 5)], 'h', (0, 0, 0), 16, 'dark'); sw.data.transform(Matrix.Translation(P(2.50, -.52, 2.03)) @ Matrix.Rotation(-.60, 4, 'X')); tag('inside', sw, tube('col', [(2.50, -.52, 2.03), (2.72, -.52, 1.72)], .02, 'dark', 5)); [tag('inside', tassel(2.80, w, 2.68, .9, c)) for w, c in ((-.18, 'red'), (0, 'indigo'), (.18, 'red'))]

# ---- nose, wings, grille, lamps, bumper ------------------------------------------------------------------------------------
def nloop(l, a, h0, h1, n=3.4, seg=28): c, b = (h0 + h1) / 2, (h1 - h0) / 2; q = lambda x: math.copysign(abs(x) ** (2 / n), x); return [P(l, a * q(math.cos(t)), c + b * q(math.sin(t)) - (.05 * abs(q(math.cos(t))) ** 3 if math.sin(t) > 0 else 0)) for t in [2 * pi * (i + .5) / seg for i in range(seg)]]
nose = loft('nose', [nloop(*x) for x in ((2.80, .99, .96, 2.02), (3.05, .97, .96, 1.99), (3.28, .92, .96, 1.94), (3.46, .85, .95, 1.86), (3.57, .77, .95, 1.76), (3.63, .69, .97, 1.67), (3.655, .60, 1.0, 1.58))], 'lorry'); soft(nose, 40); skin(nose, 'sheet', RUSTT, 235); tag('nose', nose)
tag('nose', bar([(2.93, 0, 2.030), (3.28, 0, 1.955), (3.46, 0, 1.875), (3.57, 0, 1.775), (3.64, 0, 1.655)], [(-.022, -.03), (.022, -.03), (.012, .016), (-.012, .016)], m='chrome'))
for s in (1, -1):
    for i in range(6): tag('nose', box('louv', .035, .02, .20, 'dark', 0, None, (0, -s * .25, 0), (3.00 + i * .062, s * (.975 - .012 * i), 1.62 - .008 * i)))
    tag('nose', tube('strip', [(2.86, s * 1.0, 1.80), (3.10, s * .965, 1.785), (3.34, s * .905, 1.74), (3.52, s * .81, 1.66)], .012, 'chrome', 5))
GO, GI = rounded([(-.60, 1.03), (.60, 1.03), (.55, 1.60), (-.55, 1.60)], [.10, .10, .22, .22], 4), rounded([(-.53, 1.09), (.53, 1.09), (.485, 1.545), (-.485, 1.545)], [.07, .07, .18, .18], 4)
GF = lambda a, b, d: (3.655 - .05 * (a / .6) ** 2 + d, a, b); gfr = ringframe('gf', GO, GI, GF, -.02, .062); skin(gfr, 'sheet', T0); tag('nose', gfr, grid('gb', lambda w, h: P(3.662 - .05 * (w / .6) ** 2, w, h), lin(-.54, .54, 5), [1.08, 1.56], 'dark'))
for i, w in enumerate(lin(-.44, .44, 11)): tag('nose', bar([GF(w, 1.07, .022), GF(w, 1.555 - .05 * (abs(w) / .44) ** 4, .022)], [(-.013, -.012), (.013, -.012), (.006, .018), (-.006, .018)], m='chrome', up=(1, 0, 0)))
md = grid('medal', lambda a, r: P(3.735 + .014 * (1 - r), .165 * r * math.cos(a), 1.335 + .165 * r * math.sin(a)), lin(0, 2 * pi, 21), [.001, .35, 1], 'lorry'); face_out(md, (0, 0, 1.3)); pic(md, 'disc', lambda l, w, h: (.5 + w / .165 * .455, .5 + (h - 1.335) / .165 * .455)); tag('nose', md, lathe('mr', [(.16, -.03), (.178, -.01), (.172, .012), (.158, .008)], 'l', (3.735, 0, 1.335), 20, 'chrome'))
# wings: a pressed shell over each front wheel that swells forward to carry the headlamp
wprof = catmull = None
from lorry_art import catmull as spline
wp = spline([(1.80, .60), (1.83, .82), (1.97, 1.03), (2.22, 1.155), (2.50, 1.185), (2.80, 1.185), (3.10, 1.18), (3.34, 1.13), (3.49, 1.02), (3.545, .88), (3.53, .74)], n=2)
for s in (1, -1):
    L = []
    for i, (l, h) in enumerate(wp):
        t = i / (len(wp) - 1); a = lerp(pi + .15, -.12, sm(0, .72, t) * .35 + min(1, t / .74) * .65); ia, ib = (FA + .60 * math.cos(a), .50 + .60 * math.sin(a)) if t < .74 else (lerp(3.07, 3.40, (t - .74) / .26), lerp(.43, .72, min(1, (t - .74) / .13)))
        d = np.array([ia - l, ib - h]); L_ = np.linalg.norm(d) + 1e-6; e = lambda k: np.array([l, h]) + d * min(1, k / L_); q = [(ia, ib, 1.13), (ia, ib, 1.225), (*e(.085), 1.245), (*e(.022), 1.225), (*e(0), 1.17), (*e(0), 1.0), (*e(.01), .62)]; L.append([P(x, s * w, y) for x, y, w in q])
    wing = loft('wing', L, 'lorry', cap=False, closed=False); fix_normals(wing); face_out(wing, (2.5, 0, .3)); soft(wing, 50); skin(wing, 'sheet', RUSTT); tag('wing', wing)
    tag('wing', grid('liner', lambda a, w: P(FA + .605 * math.cos(a), s * w, .50 + .605 * math.sin(a)), lin(-.1, pi + .1, 14), [.52, 1.20], 'dark'))
    hc = (3.50, s * .895, 1.10)
    tag('lamp', lathe('hb', [(.0005, -.34), (.06, -.32), (.115, -.20), (.150, -.05), (.158, .02)], 'l', hc, 18, 'lorry')); skin(parts[-1], 'sheet', RUSTT)
    tag('lamp', lathe('hr', [(.158, .0), (.170, .02), (.166, .05), (.145, .065), (.138, .045)], 'l', hc, 20, 'chrome'), lathe('hl', [(.140, .045), (.105, .072), (.055, .088), (.0005, .094)], 'l', hc, 18, 'lamp'), lathe('ind', [(.045, -.05), (.045, .0), (.035, .022), (.0005, .032)], 'l', (3.36, s * 1.13, 1.20), 10, 'amber'))
    tag('lamp', lathe('hood', [(.166, .045), (.176, .13)], 'l', hc, 18, 'chrome')); bm = bmesh.new(); bm.from_mesh(parts[-1].data); bmesh.ops.delete(bm, geom=[f for f in bm.faces if f.calc_center_median().z < 1.17], context='FACES'); bm.to_mesh(parts[-1].data); bm.free(); mod(parts[-1], 'SOLIDIFY', thickness=.006)
    tag('lamp', lathe('fog', [(.075, -.03), (.082, .02), (.070, .035)], 'l', (3.80, s * .52, .895), 12, 'chrome'), lathe('fogl', [(.072, .03), (.04, .045), (.0005, .05)], 'l', (3.80, s * .52, .895), 12, 'lamp'))
bl = lambda w: 3.80 - .11 * sm(.7, 1.25, abs(w)) ** 1.5
bmp = loft('bump', [[P(bl(w) + x, w, h) for x, h in ((-.10, .575), (-.012, .575), (.012, .60), (.012, .80), (-.012, .825), (-.10, .825))] for w in lin(-1.24, 1.24, 13)], 'lorry'); skin(bmp, 'sheet', T0); band(bmp, 'b4', 1, .598, .802, sel=face(0, 1), per=1.98); soft(bmp, 35); tag('bumper', bmp)
for s in (1, -1): tag('bumper', box('over', .06, .07, .34, 'steel', .015, 1, at=(3.83, s * .34, .70)), box('bk', (3.40, 3.72), (s * .42 - .04, s * .42 + .04), (.62, .80), 'under', 0), tube('hook', [(3.79, s * .72, .58), (3.86, s * .72, .54), (3.87, s * .72, .47), (3.80, s * .72, .45)], .016, 'steel', 6, 1))
for i, w in enumerate(lin(-1.12, 1.12, 15)): tag('tassels', tassel(bl(w) - .01, w, .555, 1.15, ('red', 'indigo')[i % 2], None))

# ---- visor board, sun peak, roof edge, rack and bedding -----------------------------------------------------------------------
H0 = 2.86; vtop = lambda w: 3.33 + .15 * math.exp(-(w / .42) ** 2) - .05 * sm(.95, 1.25, abs(w)); vf = lambda w, h: 3.10 - .16 * (w / 1.25) ** 2 + .16 * (h - H0)
vb = grid('visor', lambda w, t: P(vf(w, lerp(H0, vtop(w), t)), w, lerp(H0, vtop(w), t)), lin(-1.25, 1.25, 25), lin(0, 1, 4), 'lorry'); face_out(vb, (0, 0, 3.1), 1); back = dup(vb, 'vback'); back.data.flip_normals(); back.data.transform(Matrix.Translation(P(-.028, 0, 0))); skin(back, 'plank', DARKW, along=1); pic(vb, 'crown', lambda l, w, h: (min(1, abs(w) / 1.25), (h - H0) / (vtop(w) - H0))); tag('visor', vb, back)
edge = lin(-1.25, 1.25, 25); tag('visor', bar([(vf(w, vtop(w)) - .012, w, vtop(w) + .012) for w in edge], [(-.034, -.016), (.034, -.016), (.034, .010), (.020, .022), (-.020, .022), (-.034, .010)], up=(0, 0, 1)), bar([(vf(w, H0) + .0, w, H0 - .01) for w in lin(-1.25, 1.25, 9)], [(-.05, -.035), (.05, -.035), (.05, .02), (.035, .035), (-.05, .035)])); [skin(o, 'wood', (.62, .5, .42), along=1) for o in parts[-2:]]
for i, w in enumerate(lin(-1.14, 1.14, 15)): h, r = vtop(w) + .025, .070 - .012 * (abs(w) / 1.2); lb = prism('lobe', [(w + r * math.cos(a), h + (r * 1.15) * math.sin(a)) for a in lin(0, pi, 7)], 'l', vf(w, h) - .024, vf(w, h) + .004, 'lorry'); skin(lb, 'plank', ((.80, .45, .20), RUSTT)[i % 2], along=1); tag('visor', lb)
for w in (-1.0, -.35, .35, 1.0): tag('visor', bar([(2.70, w, 3.06), (vf(w, 3.24) - .04, w, 3.24)], [(-.02, -.015), (.02, -.015), (.02, .015), (-.02, .015)])); skin(parts[-1], 'wood', DARKW)
pk = loft('peak', [[P(l - .16 * (w / 1.2) ** 2, w, h) for l, h in ((2.76, 2.80), (3.13, 2.70), (3.135, 2.725), (2.76, 2.835))] for w in lin(-1.12, 1.12, 9)], 'lorry'); skin(pk, 'plank', RUSTT, along=1); tag('visor', pk)
def pennants(fn, n, h, first=0, tas=.0, rows=3):
    out = []
    for i in range(n):
        a, b = i / n, (i + 1) / n; c = (first + i) % 8; v, uv, f = [], [], []
        for j in range(rows + 1):
            t = j / rows; w = 1 - max(0, (t - .4) / .6) * .98
            for k in (-.5, .5): v.append(P(*fn((a + b) / 2 + k * w * (b - a) * .96, t * h, i))); uv.append(((c + .5 + k * w * .96) / 8, .5 - .004 - t * .242))
        for j in range(rows): f.append((j * 2, j * 2 + 1, j * 2 + 3, j * 2 + 2))
        out.append(tint(obj('pennant', v, f, 'sail', uv), T0)); a_ = out[-1].data.color_attributes['TINT']; a_.data.foreach_set('color', [z for j in range(rows + 1) for k in (0, 1) for z in (1, .24 * j / rows, (i * .37) % 1, 1)]); tp = fn((a + b) / 2, h, i)
        if tas: out += tassel(*tp, tas, ('indigo', 'red')[c % 2], None, 5)
    return out
tag('pennants', pennants(lambda q, d, i: (lambda w: (3.14 - .16 * (w / 1.2) ** 2 + .03 * math.sin(i * 1.7) * d / .13, w, 2.705 - d))(lerp(-1.10, 1.10, q)), 15, .125, 0, .55))
for i, w in enumerate(lin(-.96, .96, 7)):  # small lamps along the foot of the visor board
    c = (vf(w, H0) + .035, w, H0 + .045); tag('rooflamp', lathe('rl', [(.0005, -.04), (.042, -.03), (.050, .018), (.040, .028)], 'l', c, 8, 'chrome'), lathe('rll', [(.042, .02), (.025, .036), (.0005, .042)], 'l', c, 8, 'amber' if i % 2 else 'lamp'))
for s in (1, -1):
    ew = grid('eaves', lambda l, h: P(l, s * (hw(3.0) + .035 + .02 * (h - 2.9)), h), lin(1.22, 2.90, 5), [2.865, 2.90, 2.97, 3.04, 3.07], 'lorry'); face_out(ew, (2, 0, 3), 0); band(ew, 'b1', 0, 2.865, 3.07, per=2.75); bk = dup(ew, 'eb'); bk.data.flip_normals(); bk.data.transform(Matrix.Translation(P(0, -s * .02, 0))); skin(bk, 'wood', DARKW); tag('visor', ew, bk, plank((1.20, 2.92), (s * (hw(3) + .02) - .028, s * (hw(3) + .02) + .028), (3.065, 3.10), (.62, .5, .42), along=0), plank((1.20, 2.92), (s * (hw(3) + .02) - .028, s * (hw(3) + .02) + .028), (2.835, 2.872), (.62, .5, .42), along=0))
    for i, l in enumerate(lin(1.32, 2.72, 8)): tag('tassels', tassel(l, s * (hw(3) + .03), 2.835, .95, ('red', 'indigo')[i % 2], None))
    for h in (3.30, 3.42): tag('rack', tube('rr', [(2.72, s * .60, h), (2.68, s * .94, h), (2.55, s * 1.0, h), (1.40, s * 1.0, h), (1.27, s * .94, h), (1.23, s * .60, h)], .016, 'steel', 6, 0))
    for l in (1.36, 1.95, 2.58): tag('rack', tube('rp', [(l, s * 1.0, 3.42), (l, s * 1.01, 3.06)], .014, 'steel', 5, cap=False))
for l in (1.23, 2.72): tag('rack', *[tube('rc', [(l, -.60, h), (l, .60, h)], .016, 'steel', 6, cap=False) for h in (3.30, 3.42)])
for l in lin(1.40, 2.60, 5): tag('rack', plank((l - .05, l + .05), (-1.0, 1.0), (3.215, 3.24), DARKW, bev=0))
def roll(l, w, h, r, ln, m, yaw=0, uv=(.5, .75), seg=12):  # a rolled quilt tied with rope
    pr = [(r * .25, -ln / 2 + .02), (r * .70, -ln / 2), (r * .97, -ln / 2 + .05)] + [(r * k, x * ln) for x, k in ((-.27, 1), (-.22, .87), (-.17, 1.01), (.17, 1.01), (.22, .87), (.27, 1))] + [(r * .97, ln / 2 - .05), (r * .70, ln / 2), (r * .25, ln / 2 - .02)]; o = lathe('roll', pr, 'w', seg=seg, m=m, cap=True); d = uvl(o).data
    for lp in o.data.loops: p = o.data.vertices[lp.vertex_index].co; a = math.atan2(p.z, -p.y) / (2 * pi) % 1; d[lp.index].uv = ((p.x / ln + .5) * .9 + .05, lerp(uv[0], uv[1], abs(a - .5) * 2 * .96 + .02))
    q = J([o] + [lathe('tie', [(r * .88, x - .022), (r * .93, x), (r * .88, x + .022)], 'w', seg=9, m='rope') for x in (-ln * .22, ln * .22)], 'roll'); q.data.transform(Matrix.Translation(P(l, w, h)) @ Matrix.Rotation(yaw, 4, 'Z')); return q
tag('bedding', roll(1.50, -.05, 3.41, .175, 1.55, 'cloth', .03), roll(1.86, .06, 3.40, .165, 1.50, 'indigo', -.03), roll(2.21, -.03, 3.41, .175, 1.60, 'cloth', .02, (.76, .99)), roll(2.52, .02, 3.37, .13, 1.35, 'red', 0), roll(1.69, .04, 3.68, .15, 1.30, 'cloth', .05), roll(2.03, -.04, 3.67, .14, 1.25, 'cloth', -.05, (.76, .99)))
for w in (-.42, .46): tag('bedding', tube('tie', [(1.24, w, 3.32), (1.42, w, 3.62), (1.68, w, 3.84), (2.05, w, 3.82), (2.36, w, 3.60), (2.70, w, 3.34)], .012, 'rope', 5, 1, cap=False))

# ---- frame, axles, springs, tank, spare wheel, flaps ------------------------------------------------------------------------------
for s in (1, -1):
    tag('frame', box('rail', (-3.72, 3.45), (s * .42 - .04, s * .42 + .04), (.80, 1.02), 'under', 0))
    for l, w, n, a in ((FA, .52, 3, .62), (RA, .50, 5, .70)):
        for i in range(n): k = a * (1 - i / (n + 1.0)); y = lambda t: .60 - i * .022 + .11 * abs(t) ** 1.8 * (k / a) ** 1.8; tag('springs', bar([(l + t * k, s * w, y(t)) for t in (-1, -.5, 0, .5, 1)], [(-.04, -.009), (.04, -.009), (.04, .009), (-.04, .009)], m='under'))
        tag('springs', box('clip', .10, .12, .20, 'under', 0, at=(l, s * w, .55)), box('shk', .05, .06, .16, 'under', 0, at=(l + a * .98, s * w, .78)), box('shk', .05, .06, .16, 'under', 0, at=(l - a * .98, s * w, .78)))
    fl = grid('flap', lambda w, h: P(-2.60 - .05 * (.80 - h), s * w, h), lin(.66, 1.24, 3), [.20, .50, .82], 'under'); face_out(fl, (0, 0, .5), 1); b2 = dup(fl); b2.data.flip_normals(); fp = grid('fp', lambda w, h: P(-2.608 - .05 * (.80 - h), s * w, h), [.79, 1.11], [.36, .68], 'lorry'); face_out(fp, (0, 0, .5), 1); pic(fp, 'flap', lambda l, w, h: ((abs(w) - .79) / .32, (h - .36) / .32)); tag('flaps', fl, b2, fp)
    for i, w in enumerate(lin(.70, 1.20, 6)): tag('tassels', tassel(-2.64, s * w, .225, .95, ('red', 'indigo')[i % 2], None))
tag('frame', bar([(FA, -1.0, .50), (FA, -.62, .47), (FA, -.45, .42), (FA, .45, .42), (FA, .62, .47), (FA, 1.0, .50)], [(-.045, -.05), (.045, -.05), (.045, .05), (-.045, .05)], m='under'), tube('axle', [(RA, -1.0, WR), (RA, 1.0, WR)], .075, 'under', 8), lathe('diff', [(.06, -.24), (.15, -.16), (.215, -.05), (.215, .05), (.15, .16), (.06, .24)], 'w', (RA, 0, WR), 14, 'under'), lathe('dcap', [(.17, .0), (.15, -.08), (.0005, -.11)], 'l', (RA - .17, 0, WR), 12, 'under'), tube('prop', [(RA + .2, 0, .54), (1.3, 0, .74)], .045, 'under', 8), box('gear', (1.3, 3.2), (-.30, .30), (.62, 1.0), 'under', .05, 1), tube('exh', [(2.2, -.36, .72), (.9, -.62, .66), (.3, -.62, .66), (-.9, -.60, .70), (-1.25, -.55, .95)], .035, 'under', 6))
for l in (-3.68, -2.9, -1.0, .2, 1.3): tag('frame', box('cross', .08, .80, .14, 'under', 0, at=(l, 0, .91)))
tank = lathe('tank', [(.05, -.50), (.235, -.50), (.262, -.48), (.262, -.17), (.262, .17), (.262, .48), (.235, .50), (.05, .50)], 'l', (.62, -.90, .80), 18, 'lorry', True); skin(tank, 'sheet', GREY); tag('tank', tank, lathe('cap', [(.0005, .06), (.05, .05), (.05, 0)], 'h', (.90, -1.02, 1.03), 10, 'chrome'))
for l in (.36, .88): tag('tank', tube('strap', [(l, -.64, 1.10), (l, -.66, .60), (l, -.90, .525), (l, -1.14, .66), (l, -1.165, .85), (l, -1.05, 1.03), (l, -.90, 1.075)], .014, 'steel', 4, 1))
tb = plank((.18, 1.06), (.70, 1.16), (.58, 1.00), RUSTT, 'plank', .012); bp = grid('bp', lambda l, h: P(l, 1.166, h), lin(.22, 1.02, 3), [.61, .97], 'lorry'); face_out(bp, (0, 0, .8), 0); pic(bp, 'bayB', lambda l, w, h: (1 - (l - .22) / .80, (h - .61) / .36)); tag('tank', tb, bp)
for s, l in ((1, -.95), (-1, -.62)): tag('tank', lathe('air', [(.02, -.30), (.10, -.29), (.12, -.25), (.12, .25), (.10, .29), (.02, .30)], 'l', (l + (.95 if s < 0 else 0) * 0, s * .66, .86), 10, 'under'))

# ---- the wheel: tall, narrow cross-ply tyre on a dished steel disc painted with petals -------------------------------------------------
def wheel(name='lwheel', seg=34, lugs=26, holes=8):
    o = [lathe('t', [(.262, .10), (.275, .115), (.34, .134), (.42, .137), (.468, .122), (.486, .085), (.486, -.085), (.468, -.122), (.42, -.137), (.34, -.134), (.275, -.115), (.262, -.10)], 'w', seg=seg, m='rubber')]; v, f = [], []
    for i in range(lugs):
        for s in (1, -1):
            a = (i + (.5 if s < 0 else 0)) / lugs * 2 * pi; q = len(v); c, k = pi / lugs * .62, pi / lugs * .52
            for da, w, r in ((-c, .012, .484), (c, .012, .484), (c + .035, .100, .484), (-c + .035, .100, .484), (c + .045, .134, .452), (-c + .045, .134, .452), (-k, .014, .502), (k, .014, .502), (k + .035, .098, .502), (-k + .035, .098, .502)): v.append(P(r * math.cos(a + da), w * s, r * math.sin(a + da)))
            f += [(q + 6, q + 7, q + 8, q + 9), (q, q + 1, q + 7, q + 6), (q + 1, q + 2, q + 8, q + 7), (q + 3, q, q + 6, q + 9), (q + 2, q + 4, q + 8), (q + 4, q + 5, q + 9, q + 8), (q + 5, q + 3, q + 9)]
    lg = obj('lug', v, f, 'rubber', smooth=False); bm = bmesh.new(); bm.from_mesh(lg.data)
    for x in bm.faces:
        c = x.calc_center_median(); d = Vector((c.x * .3, c.y, c.z))
        if x.normal.dot(d) < 0: x.normal_flip()
    bm.to_mesh(lg.data); bm.free(); o.append(lg)
    def disc(prof): d = lathe('d', prof, 'w', seg=24, m='lorry'); pic(d, 'disc', lambda l, w, h: (.5 + l / .258 * .43, .5 + h / .258 * .43)); return d
    front = disc([(.266, .118), (.258, .122), (.246, .105), (.232, .062), (.205, .070), (.150, .098), (.098, .105)]); rear = disc([(.266, -.118), (.258, -.122), (.246, -.105), (.232, .030), (.205, .046), (.150, .074), (.098, .080)]); rear = fix_normals(rear); o += [front, rear]; face_out(front, (0, -1, 0)); face_out(rear, (0, 1, 0)); [tint(x, (.80, .74, .70)) for x in (front, rear)]
    for s, w, wn in ((1, .086, .105), (-1, .058, .080)):  # hand holes, nuts and hub on both faces
        o += [lathe('hub', [(.098, wn), (.092, wn + .012 * s), (.078, wn + (.055 if s > 0 else -.13)), (.055, wn + (.070 if s > 0 else -.155)), (.0005, wn + (.074 if s > 0 else -.16))], 'w', seg=12, m='steel')]
        for i in range(holes): a = (i + .5) / holes * 2 * pi; c = (.183 * math.cos(a), .183 * math.sin(a)); h = grid('hole', lambda t, r: P(c[0] + .026 * r * math.cos(t), w + s * .005 + (.004 if s > 0 else -.006), c[1] + .026 * r * math.sin(t)), lin(0, 2 * pi, 7), [.001, 1], 'rubber'); face_out(h, (0, -s, 0)); o.append(h)
        for i in range(8): a = i / 8 * 2 * pi; o.append(lathe('nut', [(.0005, wn + .020 * s), (.012, wn + .018 * s), (.013, wn - .004 * s)], 'w', (.122 * math.cos(a), 0, .122 * math.sin(a)), 4, 'steel'))
    return J(o, name)
W = wheel(); print('TRIS lwheel', tris(W))
spare = wheel('spare', 18, 13, 6); spare.data.transform(Matrix.Translation(P(-.72, .80, .74)) @ Matrix.Rotation(math.radians(-50), 4, 'Y')); tag('spare', spare); tag('spare', box('cradle', (-.76, -.68), (.40, 1.10), (1.02, 1.08), 'steel', 0))

# ---- load bed: bearers, floor, painted sides, quilts ------------------------------------------------------------------------------------
fl = grid('floor', lambda l, w: P(l, w, BH), lin(B1, B0, 11), lin(-BW + .05, BW - .05, 6), 'lorry', flip=False); face_out(fl, (0, 0, 0)); skin(fl, 'wood', (.95, .9, .85), 200, 0); ub = grid('ub', lambda l, w: P(l, w, BH - .10), lin(B1, B0, 6), [-BW + .05, 0, BW - .05], 'lorry'); face_out(ub, (0, 0, 3)); skin(ub, 'wood', DARKW, 200, 0); tag('bed', fl, ub)
for l in lin(B0 - .15, B1 + .15, 9): tag('bed', plank((l - .045, l + .045), (-1.19, 1.19), (1.03, 1.15), DARKW, bev=0))
posts = lin(B0 - .035, B1 + .035, 6); TOP = 1.76
def finial(l, w, h, s=1.0): return skin(lathe('finial', [(.040 * s, 0), (.022 * s, .02 * s), (.042 * s, .055 * s), (.034 * s, .085 * s), (.0005, .115 * s)], 'h', (l, w, h), 8, 'lorry'), 'wood', (.80, .42, .20), 230)
for s in (1, -1):
    sill = plank((B1 - .02, B0 + .02), (s * BW - .05, s * BW + .02) if s > 0 else (s * BW - .02, s * BW + .05), (1.13, 1.285), RUSTT, 'plank', .010, 0); band(sill, 'b2', 0, 1.145, 1.27, sel=face(1, s)); tint(sill, T0); tag('boards', sill)
    rail = plank((B1 - .02, B0 + .02), (s * (BW - .012) - .045, s * (BW - .012) + .045), (1.705, TOP), (.62, .5, .42), 'wood', .012, 0); tag('boards', rail)
    for i, l in enumerate(posts): tag('boards', plank((l - .040, l + .040), (s * BW - .062, s * BW + .034) if s > 0 else (s * BW - .034, s * BW + .062), (1.16, TOP + .025), (.62, .5, .42), 'wood', .012, 2), finial(l, s * (BW - .014), TOP + .022))
    for i, (a, b) in enumerate(zip(posts, posts[1:])):
        a, b = a - .04, b + .04; n = ('bayA', 'bayB')[i % 2]; o = grid('board', lambda l, h: P(l, s * (BW - .004), h), lin(b, a, 4), [1.285, 1.49, 1.705], 'lorry'); face_out(o, (0, 0, 1.5), 0); pic(o, n, lambda l, w, h: ((l - b) / (a - b) if s < 0 else 1 - (l - b) / (a - b), (h - 1.285) / .42)); tag('boards', o)
        # carved lobes under the top rail throw a scalloped shadow on the painting
        for k in range(5): c, r = lerp(b, a, (k + .5) / 5), abs(a - b) / 10 * .92; lo = obj('lobes', [P(c + r * math.cos(t), s * (BW + .014), 1.708 - r * .62 * math.sin(t)) for t in lin(0, pi, 7)], [tuple(range(7))], 'lorry', smooth=False); face_out(lo, (0, 0, 1.6), 0); skin(lo, 'plank', (OCH, RUSTT)[k % 2], 230, 0); tag('boards', lo)
    # quilt lining: up the inside, over the rail in two places
    q = grid('lining', lambda l, h: P(l, s * (BW - .070 - .012 * abs(math.sin(l * 4.1)) - .02 * (1.7 - h)), h), lin(B1 + .10, B0 - .75, 15), [1.262, 1.48, 1.700], 'cloth'); cloth(q, .02, .98, .505, .745); face_out(q, (0, 3 * s, 1.5), 0); tag('quilts', q)
    for l0, l1, uv, dn in ((-1.72, -.98, (.01, .49, .755, .995), .24), (-3.55, -2.98, (.05, .40, .505, .745), .20), (.02, .58, (.45, .80, .505, .745), .19)):
        def over(u, v, l0=l0, l1=l1, dn=dn):
            l = lerp(l0, l1, u); d = v * (dn + .22); wob = .010 * math.sin(l * 23) * max(0, v - .4); return P(l, s * (BW - .075), TOP - .10 + d) if d < .10 else P(l, s * (lerp(BW - .075, BW + .044, (d - .10) / .12)), TOP + .008 + .008 * math.sin((d - .1) / .12 * pi)) if d < .22 else P(l, s * (BW + .046 + wob), TOP + .004 - (d - .22) * (1 + .05 * math.sin(l * 9)))
        o = grid('over', over, lin(0, 1, 9), [0, .10 / (dn + .22), .16 / (dn + .22), .22 / (dn + .22), .6 + .1, 1], 'cloth'); cloth(o, uv[0], uv[1], uv[3], uv[2]); face_out(o, (0, 0, 1.3), 0); tag('quilts', o)
        for i, l in enumerate(lin(l0 + .04, l1 - .04, 6 if l1 - l0 < .7 else 8)): tag('tassels', tassel(l, s * (BW + .048), TOP - dn - .0, .62, ('red', 'cream', 'indigo')[i % 3], None, 5))
# tailgate, tail lamps, rear bar
tg = grid('gate', lambda w, h: P(B1 - .012, w, h), lin(-1.17, 1.17, 9), [1.285, 1.49, 1.705], 'lorry'); face_out(tg, (0, 0, 1.5), 1); pic(tg, 'gate', lambda l, w, h: (abs(w) / 1.17, (h - 1.285) / .42)); gi = dup(tg, 'gin'); gi.data.flip_normals(); gi.data.transform(Matrix.Translation(P(.035, 0, 0))); skin(gi, 'plank', RUSTT, along=1); tag('boards', tg, gi, plank((B1 - .045, B1 + .045), (-1.2, 1.2), (1.705, TOP), (.62, .5, .42), bev=.012), plank((1.0, 1.05), (-1.2, 1.2), (1.25, 1.80), DARKW, 'plank', 0))
rs = plank((B1 - .03, B1 + .04), (-1.25, 1.25), (1.04, 1.285), RUSTT, 'plank', .010, 1); band(rs, 'b3', 1, 1.055, 1.27, sel=face(0, -1), per=3.1); tint(rs, T0); tag('boards', rs)
for i, w in enumerate(lin(-.90, .90, 10)): c, r = w, .092; lo = obj('lobes', [P(B1 - .024, c + r * math.cos(t), 1.708 - r * .62 * math.sin(t)) for t in lin(0, pi, 7)], [tuple(range(7))], 'lorry', smooth=False); face_out(lo, (0, 0, 1.6), 1); skin(lo, 'plank', (OCH, RUSTT)[i % 2], 230, 1); tag('boards', lo)
for s in (1, -1):
    tag('boards', tube('chain', [(B1 - .05, s * 1.21, 1.72), (B1 - .075, s * 1.12, 1.55), (B1 - .05, s * 1.0, 1.44)], .010, 'steel', 4, 1))
    for w, m in ((1.10, 'tail'), (.93, 'amber'), (.76, 'tail')): c = (B1 - .045, s * w, .965); tag('taillamp', lathe('tl', [(.074, .02), (.074, -.03), (.060, -.036)], 'l', c, 12, 'chrome'), lathe('tll', [(.064, -.026), (.04, -.046), (.0005, -.052)], 'l', c, 12, m))
    tag('taillamp', box('tlb', (B1 - .03, B1 + .02), (s * .93 - .28, s * .93 + .28), (.87, 1.05), 'steel', .01, 1)); tag('rearbar', bar([(-3.62, s * .60, 1.0), (-3.70, s * .60, .66)], [(-.03, -.02), (.03, -.02), (.03, .02), (-.03, .02)], m='under', up=(1, 0, 0)))
rb = plank((-3.76, -3.66), (-1.14, 1.14), (.56, .70), T0, 'sheet', .012, 1); band(rb, 'b4', 1, .572, .688, sel=face(0, -1), per=1.4); tag('rearbar', rb)
for i, w in enumerate(lin(-.60, .60, 9)): tag('tassels', tassel(-3.73, w, .545, 1.0, ('red', 'indigo')[i % 2], None))

# ---- speaker wall ----------------------------------------------------------------------------------------------------------------------------
def cabinet(l, w, h, yaw, kind, c):
    a, b, d = .74, .83, .50; q = [plank((-d / 2, d / 2), (-a / 2, a / 2), (0, b), c, 'plank', .014, 1), ringframe('sf', rounded([(-a / 2 + .012, .012), (a / 2 - .012, .012), (a / 2 - .012, b - .012), (-a / 2 + .012, b - .012)], .02, 1), rounded([(-a / 2 + .05, .05), (a / 2 - .05, .05), (a / 2 - .05, b - .05), (-a / 2 + .05, b - .05)], .02, 1), lambda x, y, e: (-d / 2 - e, x, y), 0, .022, back=0), grid('sb', lambda x, y: P(-d / 2 - .004, x, y), [-a / 2 + .04, a / 2 - .04], [.04, b - .04], 'baffle')]; face_out(q[2], (0, 0, .4)); skin(q[1], 'plank', OCH if c != OCH else RUSTT)
    def cone(x, y, r, seg=16): return [lathe('cone', [(r * 1.05, -.002), (r * 1.06, .018), (r * .95, .020)], 'l', (0, 0, 0), seg, 'steel'), lathe('cone', [(r * .96, .012), (r * .88, .024), (r * .80, .010), (r * .32, .004)], 'l', (0, 0, 0), seg, 'cone'), lathe('cone', [(r * .33, .004), (r * .24, .026), (.0005, .034)], 'l', (0, 0, 0), seg // 2, 'conecap')], (x, y)
    for o, (x, y) in ([cone(0, .31, .245), cone(-.19, .67, .085, 12), cone(.19, .67, .085, 12)] if kind else [cone(0, .28, .20), cone(0, .64, .13, 14)]):
        for z in o: z.data.transform(Matrix.Translation(P(-d / 2 - .006, x, y)) @ Matrix.Rotation(pi, 4, 'Z')); q.append(z)
    q = J(q, 'speaker'); q.data.transform(Matrix.Translation(P(l, w, h)) @ Matrix.Rotation(yaw, 4, 'Z')); return q
SPL = .70
for i, (w, y) in enumerate(((-.79, .16), (0, 0), (.79, -.16))):
    for r in (0, 1): tag('speakers', cabinet(SPL - (.0 if i == 1 else .0), w * (1 - .01 * r), BH + .06 + r * .84, y, r == 0, (RUSTT, TEALT)[(i + r) % 2]))
for s in (1, -1):  # flower pots painted on the outer sides of the wall
    for r in (0, 1): o = grid('sp', lambda l, h: P(l, s * (.37 + .008), h), [-.215, .215], [.035, .795], 'lorry'); face_out(o, (0, 0, .4), 0); pic(o, 'vase', lambda l, w, h: ((l + .215) / .43, (h - .035) / .76)); o.data.transform(Matrix.Translation(P(SPL, s * .79 * (1 - .01 * r), BH + .06 + r * .84)) @ Matrix.Rotation(-s * .16, 4, 'Z')); tag('speakers', o)
SPT = BH + .06 + 2 * .84
def horn(l, w, h, yaw, tilt, c, s=1.0):
    o = lathe('horn', [(.0005, -.20), (.055, -.19), (.062, -.10), (.040, -.06), (.048, .06), (.085, .18), (.155, .27), (.210, .30), (.206, .308), (.140, .27), (.060, .15), (.0005, .05)], 'l', (0, 0, 0), 13, 'lorry'); skin(o, 'sheet', c); o.data.transform(Matrix.Translation(P(l, w, h)) @ Matrix.Rotation(yaw, 4, 'Z') @ Matrix.Rotation(-tilt, 4, 'X') @ Matrix.Scale(s, 4)); return [o, box('hbk', .04, .04, .20, 'steel', 0, at=(l, w, h - .14))]
for l, w, y, c in ((.62, -.60, pi - .10, (.9, .95, 1)), (.62, .60, pi + .10, (.9, .95, 1)), (.80, -.98, -pi / 2 - .5 + .25, RUSTT), (.80, .98, pi / 2 + .25, RUSTT)): tag('horns', horn(l, w, SPT + .23, y, -.05, c, 1.05))
sh = grid('swag', lambda u, v: P(SPL - .285 - .012 * math.sin(u * 40) * v, lerp(-1.10, 1.10, u), SPT + .012 - v * (.17 + .05 * abs(math.sin(u * 3 * pi)))), lin(0, 1, 25), [0, .5, 1], 'cloth'); cloth(sh, 0, 1.0, .012, .238); face_out(sh, (2, 0, 2.9), 1); tag('quilts', sh)

# ---- stage and drums --------------------------------------------------------------------------------------------------------------------------------
S0, S1, SW = .33, -1.74, .62
st = plank((S1, S0), (-SW, SW), (PF - .035, PF), (.95, .9, .85), 'wood', .008, 0); tag('stage', st)
for s in (1, -1): r = grid('riser', lambda l, h: P(l, s * (SW - .03), h), lin(S1 + .03, S0 - .03, 5), [BH, PF - .035], 'lorry'); face_out(r, (0, 0, 1.4), 0); band(r, 'b3', 0, BH + .02, PF - .035, per=3.0); tag('stage', r)
r = grid('riser', lambda w, h: P(S1 + .03, w, h), lin(-SW + .03, SW - .03, 3), [BH, PF - .035], 'lorry'); face_out(r, (0, 0, 1.4), 1); band(r, 'b3', 1, BH + .02, PF - .035, per=3.0); tag('stage', r)
rug = grid('rug', lambda l, w: P(l, w, PF + .008 + .004 * math.sin(l * 7 + w * 5)), lin(S1 + .10, S0 - .10, 9), lin(-SW + .07, SW - .07, 5), 'cloth'); cloth(rug, .015, .485, .755, .995); face_out(rug, (0, 0, 0)); tag('stage', rug)
NG = (-2.36, 0, PF + .78)  # middle of the skin of the big standing drum
def nagara(r=.60):
    o = [lathe('nb', [(r, -.01), (r * 1.015, -.05), (r * 1.0, -.22), (r * .90, -.42), (r * .70, -.60), (r * .42, -.73), (.0005, -.78)], 'h', (0, 0, 0), 26, 'lorry'), lathe('ns', [(r * .99, .004), (r * .90, .018), (r * .5, .024), (.0005, .026)], 'h', (0, 0, 0), 26, 'cream'), lathe('nh', [(r * 1.0, .014), (r * 1.045, .006), (r * 1.045, -.030), (r * 1.01, -.038)], 'h', (0, 0, 0), 26, 'rope')]
    skin(o[0], 'sheet', COPPER); wrap = lathe('nw', [(r * 1.035, -.055), (r * 1.045, -.13), (r * 1.032, -.235)], 'h', (0, 0, 0), 26, 'cloth'); d = uvl(wrap).data
    for p in wrap.data.polygons:
        a = [math.atan2(wrap.data.vertices[v].co.x, wrap.data.vertices[v].co.y) / (2 * pi) for v in p.vertices]; m = max(a); a = [x + 1 if m - x > .5 else x for x in a]
        for i, x in zip(p.loop_indices, a): z = wrap.data.vertices[wrap.data.loops[i].vertex_index].co.z; d[i].uv = (x * 2, .008 + .234 * (z + .235) / .18)
    o.append(wrap); n = 18; zz = []
    for i in range(n * 2): a = i / (n * 2) * 2 * pi; b = (i + 1) / (n * 2) * 2 * pi; A = (r * 1.05, -.03) if i % 2 == 0 else (r * .84, -.50); B = (r * .84, -.50) if i % 2 == 0 else (r * 1.05, -.03); M = (r * 1.045, -.245); q = lambda t, x: (x[0] * math.cos(t), x[0] * math.sin(t), x[1]); zz.append(tube('lace', [q(a, A), q((a + b) / 2, M), q(b, B)], .008, 'rope', 3, cap=False))
    o += zz + [lathe('nring', [(r * .84, -.49), (r * .87, -.50), (r * .82, -.53)], 'h', (0, 0, 0), 20, 'rope')]
    for i in range(14): a = i / 14 * 2 * pi; o += tassel(r * 1.055 * math.cos(a), r * 1.055 * math.sin(a), -.235, .85, ('red', 'indigo')[i % 2], None, 5)
    return o
ng = J(nagara(), 'nagara'); ng.data.transform(Matrix.Translation(P(*NG)) @ Matrix.Rotation(-.17, 4, 'X')); tag('nagara', ng)
for i in range(4): a = pi / 4 + i * pi / 2; c, s = math.cos(a), math.sin(a); tag('nagara', bar([(NG[0] + .60 * c, .60 * s, BH), (NG[0] + .47 * c, .47 * s, BH + .50), (NG[0] + .52 * c, .52 * s, BH + .66)], [(-.035, -.035), (.035, -.035), (.035, .035), (-.035, .035)], up=(-s, c, 0))); skin(parts[-1], 'wood', (.80, .42, .20), along=2)
for h, k in ((BH + .16, .565), (BH + .50, .47)):
    for i in range(4): a, b = pi / 4 + i * pi / 2, pi / 4 + (i + 1) * pi / 2; tag('nagara', bar([(NG[0] + k * math.cos(a), k * math.sin(a), h), (NG[0] + k * math.cos(b), k * math.sin(b), h)], [(-.018, -.026), (.018, -.026), (.018, .026), (-.018, .026)])); skin(parts[-1], 'wood', DARKW)
DHL, DHW, DHH = -.72, .85, PF + .96
def dhol():
    o = [lathe('db', [(.195, -.31), (.232, -.17), (.245, 0), (.232, .17), (.195, .31)], 'l', (0, 0, 0), 18, 'lorry'), *[lathe('dh', [(.196, .312 * s), (.10, .318 * s), (.0005, .318 * s)], 'l', (0, 0, 0), 18, 'cream') for s in (1, -1)], *[lathe('dr', [(.194, .318 * s), (.212, .312 * s), (.212, .278 * s), (.202, .272 * s)], 'l', (0, 0, 0), 18, 'rope') for s in (1, -1)]]; skin(o[0], 'wood', (1.0, .62, .40), 230, 0)
    w = lathe('dw', [(.2435, -.085), (.2505, 0), (.2435, .085)], 'l', (0, 0, 0), 18, 'cloth'); d = uvl(w).data
    for p in w.data.polygons:
        a = [math.atan2(w.data.vertices[v].co.x, w.data.vertices[v].co.z) / (2 * pi) for v in p.vertices]; m = max(a); a = [x + 1 if m - x > .5 else x for x in a]
        for i, x in zip(p.loop_indices, a): d[i].uv = (x, .008 + .234 * (.5 - w.data.vertices[w.data.loops[i].vertex_index].co.y / .17))
    n = 12; o.append(w)
    for i in range(n): a, b, c = [(i + k) / n * 2 * pi for k in (0, .5, 1)]; q = lambda t, r, l: (l, r * math.cos(t), r * math.sin(t)); o += [tube('dl', [q(a, .214, -.29), q((a + b) / 2, .256, 0), q(b, .214, .29)], .006, 'rope', 3, cap=False), tube('dl', [q(b, .214, .29), q((b + c) / 2, .256, 0), q(c, .214, -.29)], .006, 'rope', 3, cap=False)]
    return o + tassel(-.29, 0, -.215, 1.2, 'red', None) + tassel(.29, 0, -.215, 1.2, 'indigo', None)
for s in (1, -1):
    d = J(dhol(), 'dhol'); d.data.transform(Matrix.Translation(P(DHL, s * DHW, DHH)) @ Matrix.Rotation(s * .06, 4, 'Y')); tag('dhols', d)
    for l in (DHL - .20, DHL + .20):  # crossed legs under each end
        for k in (1, -1): tag('dhols', bar([(l, s * DHW + k * .23, BH), (l, s * DHW - k * .20, DHH - .06)], [(-.018, -.022), (.018, -.022), (.018, .022), (-.018, .022)], up=(1, 0, 0))); skin(parts[-1], 'wood', (.80, .42, .20), along=2)
    tag('dhols', bar([(DHL - .20, s * DHW, BH + .56), (DHL + .20, s * DHW, BH + .56)], [(-.016, -.02), (.016, -.02), (.016, .02), (-.016, .02)])); skin(parts[-1], 'wood', DARKW)
# things that ride along at the back: bedding, a tin trunk, brass pots
tag('bedding', roll(-3.42, .72, 1.42, .165, .80, 'cloth', .1), roll(-3.44, -.70, 1.41, .155, .82, 'indigo', -.08), roll(-3.10, .80, 1.40, .15, .62, 'cloth', .02, (.76, .99)))
for l, w, k in ((-3.06, -.88, 1.0), (-3.12, -.60, .8)): tag('pots', lathe('pot', [(.05 * k, 0), (.13 * k, .05 * k), (.155 * k, .13 * k), (.12 * k, .21 * k), (.07 * k, .245 * k), (.10 * k, .285 * k), (.09 * k, .288 * k), (.055 * k, .24 * k)], 'h', (l, w, BH), 14, 'lorry')); skin(parts[-1], 'sheet', (.95, .55, .16))

# ---- poles, canopy strips, strings of bulbs, pennants ------------------------------------------------------------------------------------------------------
POLES = [(.93, 1.17, 5.50), (.93, -1.17, 5.35), (-3.70, 1.17, 5.25), (-3.70, -1.17, 5.45)]
lean = lambda l, w, h: (l + (-.10 if l < 0 else .06) * ((h - 1.25) / 4.2) ** 2, w + math.copysign(.12, w) * ((h - 1.25) / 4.2) ** 2, h)
for l, w, h in POLES:
    p = tube('pole', [lean(l, w, x) for x in (1.27, 2.2, 3.2, 4.2, h)], .034, 'lorry', 7, taper=lambda t: 1 - .45 * t); skin(p, 'plank', (.62, .40, .19), 230, 2); tag('poles', p)
    for i, x in enumerate((2.05, 2.75, 3.45, 4.15)): q = lean(l, w, x); tag('poles', lathe('wrap', [(.031, -.09), (.038, .0), (.029, .09)], 'h', q, 7, ('red', 'indigo')[i % 2]))
    tag('poles', lathe('tip', [(.018, 0), (.040, .03), (.040, .05), (.014, .08), (.020, .11), (.0005, .20)], 'h', lean(l, w, h), 8, 'chrome'))
CH = 4.06
for l, h in ((.93, CH + .12), (-3.70, CH)): a, b = lean(l, -1.17, h), lean(l, 1.17, h); tag('poles', tube('xbar', [(a[0], a[1] - .12, h), (b[0], b[1] + .12, h)], .022, 'lorry', 6)); skin(parts[-1], 'plank', (.62, .40, .19), 230, 1)
for i, (w, wd, uv, sag) in enumerate(((-.86, .50, (.505, .995, .755, .87), .20), (-.29, .46, (.02, .98, .505, .62), .26), (.29, .46, (.505, .995, .87, .995), .22), (.86, .50, (.02, .98, .625, .745), .28))):
    o = grid('canopy', lambda u, v, w=w, wd=wd, sag=sag, i=i: P(lerp(.95, -3.74, u), w + (v - .5) * wd * (1 - .10 * math.sin(u * pi)) + .03 * math.sin(u * 5 + i), lerp(CH + .15, CH + .03, u) - sag * 4 * u * (1 - u) * (1 + .12 * math.sin(i * 2)) - .05 * (1 - (2 * v - 1) ** 2) + .015 * math.sin(u * 23 + i * 2)), lin(0, 1, 15), lin(0, 1, 5), 'sail'); cloth(o, *uv); tint(o, T0); o.data.color_attributes['TINT'].data.foreach_set('color', [z for u in lin(0, 1, 15) for v in range(5) for z in (1, .26 * math.sin(u * pi), i * .23, 1)]); tag('canopy', o)
    tag('canopy', *[x for k in (.12, .5, .88) for x in tassel(-3.75, w + (k - .5) * wd, CH - .01, 1.0, ('red', 'indigo')[i % 2], None, 5)])
def string(a, b, sag, n, bulbs=True, m='dark'):
    f = lambda t: (lerp(a[0], b[0], t), lerp(a[1], b[1], t), lerp(a[2], b[2], t) - sag * 4 * t * (1 - t)); tag('bulbs', tube('wire', [f(t) for t in lin(0, 1, 9)], .006, m, 3, cap=False))
    if bulbs: [tag('bulbs', lathe('bulb', [(.0005, -.075), (.029, -.052), (.013, -.012)], 'h', f((i + .5) / n), 6, 'glow')) for i in range(n)]
    return f
for s in (1, -1):
    string(lean(.93, s * 1.17, 4.75), lean(-3.70, s * 1.17, 4.65), .95, 17); f = string(lean(.93, s * 1.19, CH + .06), lean(-3.70, s * 1.19, CH - .04), .24, 0, False, 'rope')
    tag('pennants', pennants(lambda q, d, i: (lambda p: (p[0] - .10 * d * (1 + .5 * math.sin(i)), p[1] + s * .10 * d * math.sin(i * 1.9), p[2] - d))(f(q)), 17, .26, s > 0))
string(lean(-3.70, -1.17, 4.70), lean(-3.70, 1.17, 4.70), .42, 9)
for s in (1, -1): string((vf(1.2, 3.32) + .02, s * 1.22, 3.36), lean(.93, s * 1.17, 4.55), .22, 7)
f = lambda q: (lean(-3.70, 0, CH)[0] - .02, lerp(-1.12, 1.12, q), CH - .03); tag('pennants', pennants(lambda q, d, i: (lambda p: (p[0] - .12 * d, p[1], p[2] - d))(f(q)), 8, .22, 1))
# marigold strings across the grille and down the windscreen posts
def garland(pts, n, s=1.0, sag=0.0):
    p = [Vector(q) for q in pts]; q = []
    for i in range(n): t = i / (n - 1) * (len(p) - 1); k = min(len(p) - 2, int(t)); u = t - k; c = p[k].lerp(p[k + 1], u); c.z -= sag * 4 * u * (1 - u); q.append(c)
    return [lathe('mari', [(.0005, .021 * s), (.028 * s, .0), (.0005, -.021 * s)], 'h', c, 6, ('mari', 'red')[(i // 3) % 2]) for i, c in enumerate(q)]
tag('garland', garland([(3.74, -.52, 1.50), (3.79, 0, 1.52), (3.74, .52, 1.50)], 29, 1.0, .13), garland([(3.60, -.60, 1.60), (3.72, 0, 1.70), (3.60, .60, 1.60)], 25, 1.0, .0))

# ---- the four long pennants: vertex red = shade, green = how freely it moves, blue = its own rhythm ----------------------------------------------------------
FL = []
for i, ((l, w, h), ln, ht, cell) in enumerate(zip(POLES, (2.3, 2.1, 2.0, 2.25), (.66, .60, .60, .64), (0, 1, 3, 2))):
    c = lean(l, w, h - .06); us, vs = lin(0, 1, 19), lin(0, 1, 5)
    o = grid('flag', lambda u, v: P(c[0] - .025 - u * ln, c[1] + .10 * math.sin(u * 6 + i) * u, c[2] - lerp(.5, v, 1 - .90 * u ** 1.15) * ht - .10 * u * u + (0)), us, vs, 'sail'); d = o.data.uv_layers[0].data; k = [tuple(x.uv) for x in d]
    for x, (u, v) in zip(d, k): x.uv = ((cell + .02 + .96 * lerp(.5, v, 1 - .55 * u)) / 8, .497 - .244 * u)
    a = o.data.color_attributes.new('AO', 'FLOAT_COLOR', 'POINT'); a.data.foreach_set('color', [x for u in us for v in vs for x in (.92 + .08 * math.sin(u * 14 + i), u, i / 4 + .1, 1)]); FL.append(o)
flag = join(FL, 'lflag'); flag.data.color_attributes.active_color = flag.data.color_attributes['AO']; print('TRIS lflag', tris(flag))

from collections import Counter
cnt = Counter()
for o in parts: cnt[o.name.split('.')[0]] += tris(o)
print('TRIS by part', cnt.most_common(40)); print('TRIS lbody', sum(cnt.values()))

# ---- finish ------------------------------------------------------------------------------------------------------------------------------------------------------------
body = J(parts, 'lbody'); body.data.color_attributes.active_color = body.data.color_attributes['TINT']
WHEELS = [(FA, TF, 0), (FA, -TF, 1), (RA, TR1, 0), (RA, -TR1, 1), (RA, TR2, 1), (RA, -TR2, 0)]  # along, sideways, turned half round (the outer rear wheels sit dish side out)
def copies():
    out = []
    for l, w, t in WHEELS: x = dup(W, 'w', matrix=Matrix.Rotation(pi, 4, 'Z') if t else Matrix.Identity(4)); x.data.transform(Matrix.Translation(P(l, w, WR))); out.append(x)
    W.hide_render = True; return out
for m, a in (('lorry', 'TINT'),):  # the preview multiplies the painting by the tint, as the game does
    nt = MATS[m].node_tree; b = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED'); im = next(n for n in nt.nodes if n.type == 'TEX_IMAGE'); at = nt.nodes.new('ShaderNodeAttribute'); at.attribute_name = a; mx = nt.nodes.new('ShaderNodeVectorMath'); mx.operation = 'MULTIPLY'; nt.links.new(im.outputs['Color'], mx.inputs[0]); nt.links.new(at.outputs['Color'], mx.inputs[1]); nt.links.new(mx.outputs[0], b.inputs['Base Color'])
if 'preview' in ARG:
    ws = copies(); V = {'side': ((-.2, -9.0, 1.7), (-.2, 0, 2.3), 34, 1.9), 'left': ((1.0, 8.4, 1.7), (.3, 0, 2.2), 32, 1.2), 'front': ((9.2, 5.2, 1.9), (.6, 0, 2.1), 38, 2.1), 'rear': ((-11.5, 3.5, 3.4), (-.5, 0, 2.2), 42, -.7), 'nose': ((6.4, 3.0, 1.9), (2.8, .1, 1.9), 40, 2.1), 'bed': ((-4.6, 5.5, 4.0), (-1.1, 0, 2.1), 34, .8), 'tail': ((-8.2, .9, 2.0), (-3.6, 0, 1.6), 45, -.5), 'door': ((2.0, -5.0, 1.7), (2.0, 0, 1.7), 40, 1.9)}
    for k in os.environ.get('VIEWS', 'side,front').split(','): c, t, ln, su = V[k]; preview(f'{OUT}/lorry-{k}.png', c, t, ln, sun=(su, 20), samples=32, size=(1280, 720))
    for w in ws: kill(w)


# ---- one light piece for far away, wheels and all ---------------------------------------------------------------------------------------------------------------------------
def farpiece():
    F = []; a = F.append
    def quad(p, n, m='lorry', c=T0, away=(0, 0, 1.6), reg=None, along=None, ax=None):  # p: four corners, round the edge from the lower left
        o = obj('q', [P(*x) for x in p], [(0, 1, 2, 3)], m, [(0, 0), (1, 0), (1, 1), (0, 1)], smooth=False); face_out(o, away, ax)
        if m == 'lorry' and n in ('sheet', 'wood', 'plank'): skin(o, n, c, 230, along)
        elif m == 'lorry': u0, u1, v0, v1 = region(n); [setattr(lp, 'uv', (lerp(u0, u1, lp.uv[0]), lerp(v0, v1, lp.uv[1]))) for lp in uvl(o).data]; tint(o, c)
        elif n: cloth(o, *n)
        a(o); return o
    cab = loft('c', [cabloop(h, 0, 0, (3, 1, 2)) for h in (1.08, 1.95, 2.72, 3.02)] + [cabloop(3.12, .12, .03, (3, 1, 2))], 'lorry'); soft(cab, 40); a(skin(cab, 'sheet', T0, 235))
    a(skin(loft('n', [nloop(*x, seg=12) for x in ((2.80, .99, .96, 2.02), (3.28, .92, .96, 1.94), (3.55, .79, .95, 1.78), (3.655, .60, 1.0, 1.58))], 'lorry'), 'sheet', RUSTT))
    quad([(3.68, w, h) for w, h in ((-.55, 1.05), (.55, 1.05), (.48, 1.56), (-.48, 1.56))], 'sheet', c=(.9, .88, .85), away=(0, 0, 1.3), ax=None); quad([(3.69, w, h) for w, h in ((-.48, 1.11), (.48, 1.11), (.43, 1.52), (-.43, 1.52))], None, 'dark', away=(0, 0, 1.3)); quad([(3.70, w, h) for w, h in ((-.14, 1.19), (.14, 1.19), (.14, 1.47), (-.14, 1.47))], 'disc', away=(0, 0, 1.3))
    quad([(3.81, w, h) for w, h in ((-1.24, .58), (1.24, .58), (1.24, .82), (-1.24, .82))], 'b4', away=(0, 0, .7)); a(box('bb', (3.70, 3.80), (-1.24, 1.24), (.58, .82), 'dark', 0))
    for s in (1, -1):
        for w0, w1 in ((.03, .87), (.87, 1.03)): quad([(lf(h) + .025 - .04 * (w / .9) ** 2 - (.10 if w > .9 else 0), s * w, h) for w, h in ((w0, 2.05), (w1, 2.05), (w1, 2.69), (w0, 2.69))], None, 'dark', away=(0, 0, 2.3))
        for l0, l1, l2 in ((1.88, 2.62, 2.53), (1.33, 1.68, 1.68)): quad([(l0, s * 1.155, 2.06), (l1, s * 1.155, 2.06), (l2, s * 1.132, 2.67), (l0, s * 1.132, 2.67)], None, 'dark', away=(2, 0, 2.3), ax=0)
        d = 1 if s > 0 else -1; q = lambda l0, l1, h0, h1, w: [(l1 if s > 0 else l0, s * w, h0), (l0 if s > 0 else l1, s * w, h0), (l0 if s > 0 else l1, s * w, h1), (l1 if s > 0 else l0, s * w, h1)]
        quad(q(1.835, 2.675, 1.185, 1.915, 1.157), 'door', ax=0); quad(q(1.31, 1.725, 1.185, 1.915, 1.157), 'vase', ax=0); quad(q(1.22, 2.90, 2.85, 3.08, 1.16), 'b1', ax=0)
        L = [[P(l, s * w, h) for l, w, h in ((FA + .60 * math.cos(x), 1.235, .5 + .60 * math.sin(x)), (pl, 1.235, ph), (pl, .65, ph))] for x, (pl, ph) in zip(lin(pi + .1, .1, 6), ((1.80, .60), (1.90, 1.0), (2.35, 1.18), (2.90, 1.185), (3.40, 1.12), (3.53, .74)))]; w_ = loft('w', L, 'lorry', cap=False, closed=False); face_out(w_, (2.5, 0, .3)); a(skin(w_, 'sheet', RUSTT))
        h_ = lathe('h', [(.16, -.12), (.165, .05), (.0005, .06)], 'l', (3.50, s * .895, 1.10), 8, 'lamp'); a(h_)
        quad(q(B1, B0, 1.13, 1.285, BW + .02), 'plank', c=(.75, .55, .42), along=0, ax=0); quad(q(B1, B0, 1.705, 1.78, BW + .02), 'wood', c=(.62, .5, .42), along=0, ax=0); quad(q(B1, B0, 1.285, 1.70, BW - .06), (.02, .98, .505, .745), 'cloth', away=(0, 3 * s, 1.5), ax=0)
        for i, (x, y) in enumerate(zip(posts, posts[1:])): quad(q(y, x, 1.285, 1.705, BW), ('bayA', 'bayB')[i % 2], ax=0)
        for l0, l1, dn, uv in ((-1.72, -.98, .24, (.01, .49, .755, .995)), (-3.55, -2.98, .20, (.05, .40, .505, .745)), (.02, .58, .19, (.45, .80, .505, .745))): quad(q(l0, l1, TOP - dn, TOP + .02, BW + .035), uv, 'cloth', ax=0)
        quad(q(SPL - .25, SPL + .25, BH + .06, SPT, 1.20), 'vase', ax=0)
        for w in (TR1, TR2): a(lathe('t', [(.26, .11 * s), (.46, .13 * s), (.5, 0), (.46, -.13 * s), (.0005, -.12 * s)], 'w', (RA, s * w, WR), 10, 'rubber'))
        a(lathe('t', [(.26, .11 * s), (.46, .13 * s), (.5, 0), (.46, -.13 * s), (.0005, -.12 * s)], 'w', (FA, s * TF, WR), 10, 'rubber'))
        for l, w in ((FA, TF + .11), (RA, TR2 + .09)): d = lathe('d', [(.262, 0), (.0005, 0)], 'w', (l, s * w, WR), 10, 'lorry'); face_out(d, (l, 0, WR), None); pic(d, 'disc', lambda x, y, z, l=l: (.5 + (x - l) / .262 * .43, .5 + (z - WR) / .262 * .43)); a(tint(d, (.8, .74, .7)))
        a(box('r', (-3.72, 3.45), (s * .42 - .04, s * .42 + .04), (.78, 1.12), 'dark', 0)); a(box('f', (-2.63, -2.60), (s * .95 - .29, s * .95 + .29), (.20, .85), 'dark', 0)); quad([(-3.84, s * w, h) for w, h in ((.68, .90), (1.18, .90), (1.18, 1.03), (.68, 1.03))], None, 'tail', away=(0, 0, 1))
        for y, l in ((.60, .62),): h_ = horn(l, s * y, SPT + .23, pi - s * .10, -.05, (.9, .95, 1))[0]; mod(h_, 'DECIMATE', ratio=.22); a(h_)
        d_ = lathe('dh', [(.0005, -.32), (.20, -.31), (.245, 0), (.20, .31), (.0005, .32)], 'l', (DHL, s * DHW, DHH), 8, 'lorry'); a(skin(d_, 'wood', (1.0, .62, .40), 230, 0)); a(box('dl', (DHL - .18, DHL + .18), (s * DHW - .04, s * DHW + .04), (BH, DHH - .2), 'dark', 0))
        f = lambda t: [lerp(x, y, t) for x, y in zip(lean(.93, s * 1.19, CH + .06), lean(-3.70, s * 1.19, CH - .04))]
        for i in range(17): (l0, w0, h0), (l1, w1, h1) = f(i / 17), f((i + .92) / 17); g = lambda t: -.96 * t * (1 - t); c = (i + (s > 0)) % 8; o = obj('p', [P(l0, w0, h0 + g(i / 17)), P(l1, w1, h1 + g((i + .92) / 17)), P((l0 + l1) / 2 - .03, w0, (h0 + h1) / 2 + g((i + .5) / 17) - .26)], [(0, 1, 2)], 'sail', [((c + .1) / 8, .49), ((c + .9) / 8, .49), ((c + .5) / 8, .26)]); a(tint(o, (1, 0, 0)))
        f = lambda t: [lerp(x, y, t) for x, y in zip(lean(.93, s * 1.17, 4.75), lean(-3.70, s * 1.17, 4.65))]
        for i in range(12): t = (i + .5) / 12; l, w, h = f(t); a(lathe('b', [(.0005, -.05), (.036, 0), (.0005, .05)], 'h', (l, w, h - 3.8 * t * (1 - t)), 4, 'glow'))
    vb = grid('v', lambda w, t: P(vf(w, lerp(H0, vtop(w), t)), w, lerp(H0, vtop(w) + .05, t)), lin(-1.25, 1.25, 9), [0, 1], 'lorry'); face_out(vb, (0, 0, 3.1), 1); bk = dup(vb); bk.data.flip_normals(); bk.data.transform(Matrix.Translation(P(-.02, 0, 0))); a(skin(bk, 'plank', DARKW, along=1)); a(pic(vb, 'crown', lambda l, w, h: (min(1, abs(w) / 1.25), (h - H0) / (vtop(w) + .05 - H0)))); quad([(3.12, -1.12, 2.70), (3.12, 1.12, 2.70), (3.12, 1.12, 2.83), (3.12, -1.12, 2.83)], (0, 1, .27, .49), 'cloth', away=(0, 0, 2.8))
    for l, h, r, ln, m in ((1.50, 3.41, .175, 1.55, 'cloth'), (1.86, 3.40, .165, 1.5, 'indigo'), (2.21, 3.41, .175, 1.6, 'cloth'), (1.69, 3.68, .15, 1.3, 'cloth'), (2.03, 3.67, .14, 1.25, 'cloth')): o = lathe('r', [(.0005, -ln / 2), (r, -ln / 2 + .05), (r, ln / 2 - .05), (.0005, ln / 2)], 'w', (l, 0, h), 7, 'cloth' if m == 'cloth' else 'red'); cloth_uv = [setattr(lp_, 'uv', (.05 + (o.data.vertices[lp.vertex_index].co.x / ln + .5) * .9, .51 + .23 * abs((o.data.vertices[lp.vertex_index].co.z - h) / r))) for lp, lp_ in zip(o.data.loops, uvl(o).data)]; a(o)
    a(skin(box('fl', (B1, B0), (-BW + .02, BW - .02), (BH - .1, BH), 'lorry', 0), 'wood', (.9, .85, .8), 200, 0)); half = lambda s: [(B1 - .03, 0, 1.285), (B1 - .03, s * 1.2, 1.285), (B1 - .03, s * 1.2, 1.76), (B1 - .03, 0, 1.76)]
    for s in (1, -1): quad(half(s), 'gate', away=(0, 0, 1.5), ax=1)
    quad([(B1 + .03, -1.2, 1.27), (B1 + .03, 1.2, 1.27), (B1 + .03, 1.2, 1.76), (B1 + .03, -1.2, 1.76)], 'plank', c=RUSTT, away=(-9, 0, 1.5), along=1); quad([(B1 - .035, -1.25, 1.04), (B1 - .035, 1.25, 1.04), (B1 - .035, 1.25, 1.285), (B1 - .035, -1.25, 1.285)], 'b3', away=(0, 0, 1.1)); quad([(-3.77, -1.14, .56), (-3.77, 1.14, .56), (-3.77, 1.14, .70), (-3.77, -1.14, .70)], 'b4', away=(0, 0, .6))
    a(skin(box('sp', (SPL - .25, SPL + .25), (-1.18, 1.18), (BH, SPT), 'lorry', 0), 'plank', RUSTT)); quad([(SPL - .26, -1.13, BH + .10), (SPL - .26, 1.13, BH + .10), (SPL - .26, 1.13, SPT - .06), (SPL - .26, -1.13, SPT - .06)], None, 'dark', away=(9, 0, 2)); quad([(SPL - .275, -1.12, SPT - .2), (SPL - .275, 1.12, SPT - .2), (SPL - .275, 1.12, SPT + .02), (SPL - .275, -1.12, SPT + .02)], (0, 1, .012, .238), 'cloth', away=(9, 0, 2))
    for w in (-.79, 0, .79):
        for r in (0, 1): o = lathe('k', [(.23, 0), (.08, -.02), (.0005, -.03)], 'l', (SPL - .27, w, BH + .36 + r * .84), 9, 'cone'); face_out(o, (9, w, 2)); a(o)
    a(skin(box('st', (S1, S0), (-SW, SW), (BH, PF), 'lorry', 0), 'wood', (.4, .5, .5), 230, 0)); quad([(S1 + .1, -.55, PF + .01), (S0 - .1, -.55, PF + .01), (S0 - .1, .55, PF + .01), (S1 + .1, .55, PF + .01)], (.015, .485, .755, .995), 'cloth', away=(-.7, 0, 0))
    n_ = lathe('ng', [(.61, .0), (.62, -.20), (.42, -.60), (.0005, -.78)], 'h', (0, 0, 0), 12, 'lorry'); skin(n_, 'sheet', COPPER); k_ = lathe('nk', [(.0005, .02), (.60, .01)], 'h', (0, 0, 0), 12, 'cream'); w_ = lathe('nw', [(.63, -.03), (.63, -.22)], 'h', (0, 0, 0), 12, 'cloth'); [setattr(lp_, 'uv', (math.atan2(w_.data.vertices[lp.vertex_index].co.x, -w_.data.vertices[lp.vertex_index].co.y) / pi * .5 + .5, .012 + .226 * (w_.data.vertices[lp.vertex_index].co.z + .22) / .19)) for lp, lp_ in zip(w_.data.loops, uvl(w_).data)]
    for o in (n_, k_, w_): o.data.transform(Matrix.Translation(P(*NG)) @ Matrix.Rotation(-.17, 4, 'X')); a(o)
    for l, w, h in POLES: p = tube('p', [lean(l, w, x) for x in (1.27, 3.4, h + .15)], .032, 'lorry', 4, cap=False); a(skin(p, 'plank', (.62, .40, .19), 230, 2))
    for l, h in ((.93, CH + .12), (-3.70, CH)): a(skin(tube('x', [(l, -1.35, h), (l, 1.35, h)], .024, 'lorry', 4, cap=False), 'plank', (.62, .40, .19), 230, 1))
    for i, (w, wd, uv, sag) in enumerate(((-.86, .50, (.505, .995, .755, .87), .20), (-.29, .46, (.02, .98, .505, .62), .26), (.29, .46, (.505, .995, .87, .995), .22), (.86, .50, (.02, .98, .625, .745), .28))): o = grid('cn', lambda u, v: P(lerp(.95, -3.74, u), w + (v - .5) * wd, lerp(CH + .15, CH + .03, u) - sag * 4 * u * (1 - u)), lin(0, 1, 7), [0, 1], 'sail'); cloth(o, *uv); a(tint(o, (1, 0, 0)))
    for i in range(8): c = (i + 1) % 8; l = lean(-3.70, 0, CH)[0] - .02; w0, w1 = lerp(-1.12, 1.12, i / 8), lerp(-1.12, 1.12, (i + .92) / 8); a(tint(obj('p', [P(l, w0, CH), P(l, w1, CH), P(l - .03, (w0 + w1) / 2, CH - .22)], [(0, 1, 2)], 'sail', [((c + .1) / 8, .49), ((c + .9) / 8, .49), ((c + .5) / 8, .26)]), (1, 0, 0)))
    tk = box('tk', (.12, 1.12), (-1.15, -.66), (.55, 1.05), 'lorry', 0); a(skin(tk, 'sheet', GREY)); tk = box('tk', (.18, 1.06), (.70, 1.16), (.58, 1.0), 'lorry', 0); a(skin(tk, 'plank', RUSTT)); return F
far = J(farpiece(), 'lbodyfar'); far.data.color_attributes.active_color = far.data.color_attributes['TINT']; print('TRIS lbodyfar', tris(far))
if 'farview' in ARG:
    body.hide_render = W.hide_render = True; flag.hide_render = False
    preview(f'{OUT}/lorry-far.png', (9.2, 5.2, 1.9), (.6, 0, 2.1), 38, sun=(2.1, 20), size=(1280, 720)); preview(f'{OUT}/lorry-far2.png', (-11.5, 3.5, 3.4), (-.5, 0, 2.2), 42, sun=(-.7, 20), size=(1280, 720)); body.hide_render = W.hide_render = False
if 'export' in ARG:
    far.hide_render = True; flag.hide_render = True; ws = copies(); W.hide_render = True; bake_ao([body], .7, 48)
    for w in ws: kill(w)
    W.hide_render = False; body.hide_render = True; bake_ao([W], .16, 32, ground=False); W.hide_render = True; far.hide_render = False; bake_ao([far], .7, 32)
    for o in (body, W, far):  # shade times tint; on thin cloth green and blue carry the movement instead
        me = o.data; n = len(me.vertices); A, T = np.zeros(n * 4, np.float32), np.zeros(n * 4, np.float32); ca = me.color_attributes; ca['AO'].data.foreach_get('color', A); ca['TINT'].data.foreach_get('color', T); A, T = A.reshape(-1, 4), T.reshape(-1, 4)
        thin = np.zeros(n, bool); k = [i for i, m in enumerate(me.materials) if m and m.name == 'sail']; [thin.__setitem__(list(p.vertices), True) for p in me.polygons if p.material_index in k]
        A = .26 + .74 * A ** .75; out = A * T; out[thin, 0] = A[thin, 0]; out[thin, 1:3] = T[thin, 1:3]; out[:, 3] = 1; hi = out[:, :3].max(); print('vertex colour top', o.name, round(float(hi), 2)); ca['AO'].data.foreach_set('color', np.clip(out, 0, 1).ravel()); ca.active_color = ca['AO']; ca.render_color_index = ca.find('AO')
    for o in (body, W, far, flag): o.hide_render = False
    export(os.path.join(OUT, 'lorry.glb'), [body, W, far, flag])
