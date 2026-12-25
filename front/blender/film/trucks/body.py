# The body of the Oont and of every friend's truck: same shape and size as the game's truck, with real panels, lamps, glass, winch and cabin.
from geo import *
from fx import FA, RA, WR, TW
AR, AH = .545, .47
parts = []
def add(*o):
    for q in o: parts.extend(q) if isinstance(q, (list, tuple)) else parts.append(q)
_side = spline([(.40, .81), (.44, .835), (.56, .889), (.74, .918), (.90, .923), (1.0, .930), (1.07, .930), (1.14, .917), (1.22, .888), (1.30, .855)])
def side(l, h):
    l, h = np.asarray(l, float), np.asarray(h, float); w = _side(h) + .0085 * np.exp(-((h - 1.036) / .015) ** 2) - .006 * np.exp(-((h - .992) / .022) ** 2) + .003 * np.exp(-((h - .60) / .02) ** 2)
    return w - .115 * (np.maximum(l - 1.75, 0) / .85) ** 2.1 - .018 * (np.maximum(-2.2 - l, 0) / .4) ** 2
def hood(l, w):
    a = np.abs(w); h = 1.262 - .075 * sm(1.0, 2.5, l) - .055 * np.maximum(0, (l - 1.85) / .6) ** 3 - .035 * (a / .75) ** 2.4
    return h + .024 * (1 - sm(.30, .40, a)) * sm(1.05, 1.3, l) * (1 - sm(2.15, 2.42, l))
EL = 2.172  # where the wing ends and the nose piece begins
def edge(h): return side(EL, h)
def nose(w): return 2.50 - .27 * (np.abs(w) / .9) ** 2.6
def bake(ref, name='o'):
    o = dup(ref, name); return o
def cutter(c, r, a, b, n=96): return turn('c', [(r, a), (r, b)], 'w', c, n, None, 0, cap=True)
arch = lambda l: cutter((l, 0, AH), AR, .3, 1.2, 128)
def hs_(h0, h1, d=.0125):  # rows, closer together on the crease
    f = np.linspace(1.000, 1.072, 21); return np.array(sorted(set(np.round(np.concatenate([np.linspace(h0, .996, int((.996 - h0) / d) + 2), f, np.linspace(1.077, h1, max(2, int((h1 - 1.077) / d) + 1))]), 5))))
def panel(name, l0, l1, h0, h1, slant=(0, 0), cuts=(), fn=None, us=None, vs=None, cups=()):
    f = fn or (lambda U, H: (lambda l: (l, side(l, H), H))(lerp(l0 + slant[0] * (H - h0), l1 + slant[1] * (H - h0), U)))
    ref = sheet('ref', f, us if us is not None else np.linspace(0, 1, int((l1 - l0) / .018) + 2), vs if vs is not None else hs_(h0, h1), 'paint', flip=True); face_out(ref, (0, 0, .5), 0); o = dup(ref, name); thick(o, .024)
    for c in cuts: cut(o, c)
    soft(o, 32, .0032, 3); o = skin(o, ref, inside='dark')
    for l, h in cups:  # the hollow behind a handle is painted like the door
        for p in o.data.polygons:
            q = p.center
            if abs(-q.y - l) < .086 and abs(q.z - h) < .034 and abs(q.x) > float(side(l, h)) - .0225: p.material_index = 0
    return o
HT = 1.197
def cup(l, h, ln=.082, hh=.030, d=.020):  # the hollow behind a door handle
    bpy.ops.mesh.primitive_uv_sphere_add(segments=48, ring_count=24); o = bpy.context.object; o.data.transform(Matrix.Translation(P(l, float(side(l, h)) + .006, h)) @ Matrix.Diagonal((d + .006, ln, hh, 1))); return o
pr = lambda poly, ax='w', a=.4, b=1.2, r=0: prism('c', rounded(poly, r, 6) if r else poly, ax, a, b)
def sides():
    fd = panel('fdoor', .012, 1.035, .50, HT, (0, .03), [cup(.16, 1.10)], cups=[(.16, 1.10)]); rd = panel('rdoor', -.83, 0., .50, HT, (0, 0), [arch(RA), cup(-.70, 1.10)], cups=[(-.70, 1.10)])
    def fen(L, V):
        k = np.clip((V - .7) / .3, 0, 1); end = lerp(EL, nose(.765) - .016, sm(0., 1., k)); L = np.where(L > 1.75, 1.75 + (L - 1.75) / (2.238 - 1.75) * (end - 1.75), L)
        H = lerp(.50, 1.09, np.minimum(V / .7, 1)); t = np.clip((V - .7) / .3, 0, 1); s = side(L, 1.09); w = np.where(V <= .7, side(L, H), (1 - t) ** 2 * s + 2 * t * (1 - t) * (s - .004) + t * t * .765); h = np.where(V <= .7, H, (1 - t) ** 2 * 1.09 + 2 * t * (1 - t) * (hood(L, .80) - .008) + t * t * hood(L, .765)); return L, w, h
    fe = panel('fender', 0, 1, 0, 1, (0, 0), [arch(FA), pr([(2.0, .3), (2.6, .3), (2.6, .82), (2.0, .82)])], fen, np.linspace(1.047, 2.238, 80), np.concatenate([(hs_(.50, 1.09) - .50) / .59 * .7, np.linspace(.7, 1, 26)[1:]]))
    FL = rounded([(-1.18, .965), (-1.18, 1.135), (-1.01, 1.135), (-1.01, .965)], .03, 8); ring = prism('fr', offset(FL, .0028), 'w', .8, 1.1); cut(ring, prism('fi', offset(FL, -.0028), 'w', .7, 1.2))
    B = [arch(RA), pr([(-1.98, .3), (-2.9, .3), (-2.9, .60), (-1.98, .60)]), pr([(-2.44, .3), (-2.9, .3), (-2.9, .742), (-2.44, .742)]), pr([(-2.492, .796), (-2.9, .796), (-2.9, 1.208), (-2.492, 1.208)])]
    bd = panel('bed', -2.60, -.875, .52, 1.225, (0, 0), B)
    fl = dup(ring, 'flap'); skinw = sheet('fg', lambda U, H: (U, side(U, H) + .0006, H), np.linspace(-1.2, -.99, 30), np.linspace(.94, 1.16, 30), 'dark', flip=True); face_out(skinw, (0, 0, .5), 0); thick(skinw, .006); cut(fl, skinw, 'INTERSECT'); fl.data.materials.clear(); fl.data.materials.append(MATS['dark'])
    add(fl, bolts([((-1.012, float(side(-1.012, h)) + .001, h), (0, 1, 0), .0045) for h in (1.0, 1.10)], 'bolt', RIV), slab(.012, .010, .055, 'steel', .003, at=(-1.006, float(side(-1.0, 1.05)) + .003, 1.05)))  # fuel flap, one side only
    kill(ring)
    for o in (fd, rd, fe, bd): add(both(o))
    # dark jambs and rubber behind every gap
    for l0, l1 in ((-.90, -.80), (-.03, .04), (1.0, 1.09)): j = sheet('jamb', lambda U, H: (U, side(U, H) - .030, H), np.linspace(l0, l1, 3), np.linspace(.50, 1.21, 40), 'rubber', flip=True); add(both(face_out(j, (0, 0, .5), 0)))
    for l in (-.836, .004, 1.052): add(both(wire('wstrip', [(l + (.03 * (h - .5) if l > 1 else 0), float(side(l, h)) - .020, h) for h in np.linspace(.51, 1.20, 40)], .0065, 'rubber', 10)))
    gut = sheet('gut', lambda L, W: (L, W, hood(L, W) - .030), np.linspace(1.05, 2.20, 40), np.linspace(.735, .79, 4), 'dark'); add(both(face_out(gut, (1.7, .76, 0))))
    add(both(wire('hseal', [(l, .7585, float(hood(l, .7585)) - .012) for l in np.linspace(1.08, 2.36, 50)], .005, 'rubber', 8)))
    for l0, l1 in ((.03, 1.03), (-.60, -.015)):  # a rubbing strip along the doors
        s = np.linspace(l0, l1, 60); e = np.minimum(1, np.minimum(s - l0, l1 - s) / .012 + .15); lp = [[P(l, float(side(l, .70 + dh * k)) + dw * k - .001, .70 + dh * k) for dw, dh in ((0, -.019), (.006, -.0185), (.0095, -.013), (.0100, -.003), (.0088, 0), (.0100, .003), (.0095, .013), (.006, .0185), (0, .019))] for l, k in zip(s, e)]; o = loft('mould', lp, 'trim'); o.data.set_sharp_from_angle(angle=.6); add(both(o))
    bl = np.linspace(-.868, 1.062, 120); g_ = [[P(l, float(side(min(l, 1.0), 1.199)) + d, 1.199 + z) for d, z in ((-.012, -.0085), (.001, -.0085), (.0042, -.006), (.0055, 0), (.0042, .006), (.001, .0085), (-.012, .0085))] for l in bl]; o = loft('belt', g_, 'trim'); o.data.set_sharp_from_angle(angle=.7); add(both(o))
    for l in (.16, -.70):  # handles: a pull bar on two posts, a lock beside it
        w = lambda h, x=l: float(side(x, h)); g_ = [[(lambda e: P(l + x, w(1.10) + .017 + d * e - .012 * (x / .078) ** 4, 1.102 + z * e))(min(1., (1.0004 - (x / .078) ** 2) * 4) ** .5) for d, z in ((-.006, -.012), (.004, -.0125), (.009, -.006), (.0095, .004), (.006, .011), (-.004, .0125), (-.008, .006), (-.008, -.006))] for x in np.linspace(-.078, .078, 41)]; o = loft('handle', g_, 'trim'); add(both(soft(o, 50)))
        add(both(turn('lock', [(.0002, .004), (.0055, .004), (.0065, .003), (.0095, .003), (.0105, .001), (.0105, -.006)], 'w', (l + (-.105 if l > 0 else .105), w(1.10), 1.10), 32, 'chrome', .0008)), both(slab(.0012, .003, .006, 'dark', 0, at=(l + (-.105 if l > 0 else .105), w(1.10) + .0035, 1.10))))
    for l, hs in ((1.046, (.68, .98)), (-.004, (.68, .98))):  # hinge knuckles in the gap ahead of each door
        for h in hs: add(both(wire('hinge', [(l, float(side(l, h)) - .004, h - .028), (l, float(side(l, h)) - .004, h + .028)], .0062, 'steel', 14)), both(wire('hinge2', [(l, float(side(l, h)) - .0035, h - .006), (l, float(side(l, h)) - .0035, h + .006)], .0074, 'bolt', 14)))
    m = turn('sm', [(.0002, .012), (.018, .011), (.024, .007), (.026, 0)], 'w', (0, 0, 0), 48, 'lensamber', .002); m.data.transform(Matrix.Translation(P(1.97 + .11, float(side(2.08, .99)), .985)) @ Matrix.Diagonal((1, 1.7, 1, 1))); add(both(m)); add(both(sheetdisc((2.08, float(side(2.08, .985)) + .001, .985), .044, .0265, 'amber', .5)))
def sheetdisc(c, rl, rh, m, hot):  # a small flat plate behind a marker lens
    n = 40; a = np.arange(n) / n * 2 * pi; V = np.concatenate([[[c[0], c[1] + .0015, c[2]]], np.stack([c[0] + rl * np.cos(a), np.full(n, c[1]) - .06 * np.maximum(rl * np.cos(a), 0) * .3, c[2] + rh * np.sin(a)], 1)]); F = [(0, 1 + (i + 1) % n, 1 + i) for i in range(n)]; return mesh('sd', V, F, m, None, [1.] + [hot] * n)
def bonnet():
    fn = lambda L, W: (lambda l: (l, W, hood(L, W) - .050 * np.maximum(0, (L - 2.42) / .08) ** 2.2))(L + (nose(W) - 2.5 - .035) * sm(1.9, 2.5, L)); ref = sheet('ref', fn, np.concatenate([np.linspace(1.09, 2.40, 80), np.linspace(2.40, 2.5, 18)[1:]]), np.linspace(-.752, .752, 121), 'paint'); face_out(ref, (1.7, 0, .4)); o = dup(ref, 'hood'); thick(o, .02); soft(o, 40, .004, 3); add(skin(o, ref, inside='dark'))
    for s in (1, -1): add(turn('jet', [(.0002, .007), (.004, .007), (.007, .003), (.009, -.004)], 'h', (1.22, s * .34, float(hood(1.22, .34))), 24, 'trim', .001))
    # cowl with louvres
    cf = lambda W, V: (lerp(1.13, .98, V) - .13 * (np.abs(W) / .9) ** 2.3 * V - .05 * (np.abs(W) / .8) ** 2 * (1 - V), W, lerp(1.222, 1.232, V) - .03 * (np.abs(W) / .8) ** 2); c = sheet('cowl', cf, np.linspace(-.80, .80, 90), np.linspace(0, 1, 8), 'trim'); face_out(c, (1.05, 0, 0)); thick(c, .012); add(soft(c, 40, .002, 2))
    pl = []
    for w in np.linspace(-.62, .62, 74):
        if abs(w) < .05 or abs(abs(w) - .33) < .03: continue
        q = [np.array(cf(w, v), float) for v in (.22, .62)]; add(wire('lv', [q[0] + [0, 0, .0015], q[1] + [0, 0, .0015]], .0042, 'dark', 6, flat=.5))
# ---- cab ----------------------------------------------------------------------------------------------------
Z0, Z1 = 1.20, 1.845
NC = 260
def cabring(h, inset=0.):
    t = (h - Z0) / (Z1 - Z0); lf, lr = lerp(1.075, .40, t) - inset * 1.25, lerp(-.86, -.765, t) + inset; hw = max(.02, .892 - .10 * t - .055 * t * t - inset); bow, rf, rr = .13, min(.14, hw * .4), min(.11, hw * .4)
    f = lambda w: lf - bow * (np.abs(w) / max(hw, .05)) ** 2.3 * (1 - .25 * t); b = lambda w: lr + .045 * (np.abs(w) / max(hw, .05)) ** 2.5; w = np.linspace(0, hw - rf, 60); p = [np.stack([f(w), w], 1)]
    c = (float(f(hw - rf)), hw - rf); e = (c[0] - rf * 1.25, hw); q = np.linspace(0, 1, 26)[1:-1]; p.append(np.stack([(1 - q) ** 2 * c[0] + 2 * q * (1 - q) * (c[0] - .02) + q * q * e[0], (1 - q) ** 2 * c[1] + 2 * q * (1 - q) * hw + q * q * hw], 1)); r0 = float(b(hw - rr)) + rr; p.append(np.array([[e[0], hw], [r0, hw]]))
    p.append(np.stack([(1 - q) ** 2 * r0 + 2 * q * (1 - q) * b(hw - rr) + q * q * b(hw - rr), (1 - q) ** 2 * hw + 2 * q * (1 - q) * hw + q * q * (hw - rr)], 1)); w = np.linspace(hw - rr, 0, 50); p.append(np.stack([b(w), w], 1)); p = np.concatenate(p); d = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]); s = np.linspace(0, d[-1], NC // 2 + 1); h_ = np.stack([np.interp(s, d, p[:, k]) for k in (0, 1)], 1); r = np.concatenate([h_, h_[-2:0:-1] * [1, -1]]); k = np.exp(-np.arange(-6, 7) ** 2 / (2 * 1.7 ** 2)); k /= k.sum()
    return sum(np.roll(r, i, 0) * k[i + 6] for i in range(-6, 7))
def rib(l, w): return .0065 * sum(np.exp(-((np.abs(w) - x) / .020) ** 4) for x in (.13, .37)) * sm(-.70, -.62, l) * (1 - sm(.12, .22, l)) - .0065 * np.exp(-(w / .055) ** 4) * 0
def cabshell(d, name, m, lo=Z0 + .0015, roof=True):
    L = [(cabring(h, d), h) for h in np.linspace(lo, Z1 - .045, 36)]
    if roof: L += [(cabring(Z1 - .045 + .058 * math.sin(a) - d * math.sin(a), d + .062 * (1 - math.cos(a))), Z1 - .045 + .058 * math.sin(a) - d * math.sin(a)) for a in np.linspace(0, pi / 2, 16)[1:]] + [(cabring(Z1 + .013, d + .062 + .64 * i), Z1 + .013 - d + .022 * math.sin(i * pi / 2)) for i in np.linspace(0, 1, 60)[1:]]
    V = [];
    for r, h in L: z = np.full(len(r), float(h)); z = z + (rib(r[:, 0], r[:, 1]) if h > Z1 - .001 else 0); V.append(np.stack([r[:, 0], r[:, 1], z], 1))
    n = NC; F = quads(len(L), n, True)[:, ::-1].tolist(); F += [list(range(n)), [(len(L) - 1) * n + j for j in range(n - 1, -1, -1)]]; o = mesh(name, np.concatenate(V), F, m)
    bm = bmesh.new(); bm.from_mesh(o.data)
    if bm.calc_volume(signed=True) < 0: bmesh.ops.reverse_faces(bm, faces=bm.faces)
    bm.to_mesh(o.data); bm.free(); return o
pil = lambda h, off: (1.075 - (1.075 - .40) * (h - Z0) / (Z1 - Z0)) - .13 - off
R_ = lambda p, r: rounded(p, r, 10)
FW = R_([(pil(1.265, .10), 1.262), (.075, 1.262), (.055, 1.785), (pil(1.785, .085), 1.785)], [.03, .035, .05, .06]); RW = R_([(-.045, 1.262), (-.62, 1.262), (-.70, 1.36), (-.655, 1.785), (-.045, 1.785)], [.035, .06, .10, .07, .05])
WS = R_([(-.735, 1.235), (.735, 1.235), (.615, 1.80), (-.615, 1.80)], [.06, .06, .08, .08]); BW = R_([(-.60, 1.31), (.60, 1.31), (.545, 1.755), (-.545, 1.755)], .07)
WINS = [(FW, 'w', .45, 1.2), (RW, 'w', .45, 1.2), (WS, 'l', .2, 1.5), (BW, 'l', -1.2, -.6)]
def pris(poly, ax, a, b):
    r = [prism('c', poly, ax, a, b)]
    return r + [prism('c', poly, ax, -b, -a)] if ax == 'w' else r
def inter(o, cs):  # keep only what lies inside any of the cutters
    c = cs[0] if len(cs) == 1 else join(cs, 'ring'); return cut(o, c, 'INTERSECT')
def cab():
    ref = cabshell(0, 'ref', 'paint'); sh = dup(ref, 'shell'); cut(sh, cabshell(.028, 'inner', None, Z0 - .2))
    for poly, ax, a, b in WINS:
        cut(sh, pris(poly, ax, a, b)); seal = cabshell(.0035, 'seal', 'rubber'); cut(seal, cabshell(.024, 'si', None, Z0 - .2)); inter(seal, pris(offset(poly, .002), ax, a, b)); cut(seal, pris(offset(poly, -.018), ax, a, b)); add(soft(seal, 40, .0025, 2))
        gl = cabshell(.0125, 'pane', 'glass'); cut(gl, cabshell(.0165, 'gi', None, Z0 - .2)); inter(gl, pris(offset(poly, -.006), ax, a, b)); gr = cabshell(.0125, 'gr', None); add(skin(soft(gl, 40), gr, .0009))
    FD = [(pil(1.19, .045), 1.0), (pil(1.19, .045), 1.19), (pil(1.825, .03), 1.825), (.008, 1.825), (.008, 1.0)]; RD = [(-.004, 1.0), (-.004, 1.825), (-.70, 1.825), (-.775, 1.40), (-.80, 1.0)]
    def shut(poly, o, i, a=.4): r = prism('o', offset(poly, o), 'w', a, 1.2); cut(r, prism('i', offset(poly, i), 'w', .3, 1.3)); return r
    for d in (FD, RD):
        r = shut(R_(d, .04), .0038, -.0038); cut(sh, [r, dup(r, mirror=True)]); st = cabshell(.010, 'strip', 'rubber'); cut(st, cabshell(.020, 'si', None, Z0 - .2)); r = shut(R_(d, .04), .012, -.012); inter(st, [r, dup(r, mirror=True)]); add(st)
    soft(sh, 32, .0026, 3); add(skin(sh, ref, inside='liner', deep=.02))
    # drip rails, wipers, mirrors, aerial
    k = NC // 2; n0, n1 = [int(np.argmin(np.abs(cabring(Z1 - .03)[:k, 0] - q))) for q in (.24, -.70)]; r = cabring(Z1 - .035, -.004); add(both(wire('drip', [(*r[i], Z1 - .035) for i in range(min(n0, n1), max(n0, n1), 2)], .0055, 'trim', 10, flat=.8)))
    ws = lambda w, h, o=.0: (float(np.interp(abs(w), *(lambda q: (q[:60, 1], q[:60, 0]))(cabring(h, -o)))), w, h)
    from fx import WIPE
    for (px, pz), ang in zip(WIPE, (2.93, 2.90)):
        q = lambda r, a: (px + r * math.cos(a), pz + r * math.sin(a) / 1.42); a0 = q(0, 0); w0, h0 = q(.33, ang); base = ws(px, 1.262, .012); add(turn('wpiv', [(.0002, .020), (.009, .020), (.011, .017), (.012, 0), (.016, -.002), (.016, -.02)], 'h', (base[0] + .035, px, 1.236), 28, 'trim')); mid = ws(w0, h0, .020); add(wire('warm', [(base[0] + .035, px, 1.250), (base[0] + .02, px - .05, 1.262), ws(*q(.16, ang), .026), mid], .0052, 'trim', 10, None, 2, flat=.7)); bl = [ws(*q(r_, ang), .0045) for r_ in np.linspace(.105, .55, 26)]
        add(wire('wblade', bl, .0035, 'rubber', 8)); add(wire('wback', [ws(*q(r_, ang), .012 + .006 * math.cos((r_ - .33) / .23 * pi / 2)) for r_ in np.linspace(.115, .54, 26)], .0042, 'trim', 8)); add(slab(.018, .035, .016, 'trim', .004, at=mid)); [add(wire('wclaw', [ws(*q(r_, ang), .016), ws(*q(r_, ang), .004)], .0046, 'trim', 8)) for r_ in (.12, .22, .44, .535)]
    mb = box('mir', .10, .20, .17, 'trim', .036, 8, at=(.86, 1.045, 1.36)); cut(mb, [box('mc', (.70, .824), (.955, 1.135), (1.288, 1.432), None, .012, 4)]); add(both(soft(mb, 40, .002, 2))); mg = sheet('mirg', lambda W, H: (.8225 - .003 * (1 - ((W - 1.045) / .09) ** 2), W, H), np.linspace(.9575, 1.1325, 12), np.linspace(1.2905, 1.4295, 10), 'mirror'); add(both(face_out(mg, (2, 1.0, 1.36))))
    add(both(wire('mira', [(.872, .885, 1.255), (.875, .93, 1.262), (.872, .985, 1.30), (.872, .995, 1.335)], .017, 'trim', 18, None, 3)), both(slab(.075, .016, .05, 'trim', .007, 4, at=(.872, .892, 1.250)))); rp = slab(.010, .10, .016, 'lensamber', .004, 3, at=(.911, 1.06, 1.33)); add(both(rp))
    add(wire('aer', [(1.02, -.84, 1.20), (1.0, -.842, 1.24), (.55, -.86, 2.02)], .0022, 'steel', 8), turn('aerb', [(.0002, .03), (.005, .03), (.007, .012), (.012, .006), (.014, 0)], 'h', (1.02, -.84, 1.185), 24, 'rubber'))
def cabin():
    ds = [(.62, 1.185), (.66, 1.205), (.80, 1.212), (1.0, 1.205), (1.0, .98), (.70, .98), (.66, 1.06)]; o = plate(ds, 'w', -.78, .78, 'seat', .016, .02); add(o, slab((-.8, 1.05), (-.78, .78), (.56, .60), 'dark', 0), slab((1.0, 1.05), (-.8, .8), (.5, 1.2), 'dark', 0), slab((-.86, -.81), (-.8, .8), (.5, 1.24), 'liner', .004))
    b = slab(.16, .42, .10, 'seat', .035, 6, at=(.70, -.38, 1.232)); add(b)
    for w, r in ((-.46, .042), (-.36, .042), (-.285, .02)): add(turn('dial', [(r + .006, .006), (r + .003, .010), (r, .004), (r, -.004)], 'l', (0, 0, 0), 40, 'chrome')); parts[-1].data.transform(Matrix.Translation(P(.617, w, 1.232)) @ Matrix.Rotation(pi, 4, 'Z')); add(turn('dialf', [(.0002, 0), (r, 0)], 'l', (.619, w, 1.232), 40, 'dial', 0))
    for w in (-.68, .04, .22, .66): add(slab(.02, .12, .055, 'dark', .006, 3, at=(.655, w, 1.13)), *[slab(.016, .116, .003, 'seat', .001, 1, at=(.645, w, 1.13 + z)) for z in (-.016, -.005, .006, .017)])
    add(slab(.02, .18, .05, 'dark', .004, 2, at=(.652, .13, 1.06)), slab(.004, .07, .014, 'dial', 0, at=(.641, .13, 1.064)), *[turn('knob', [(.0002, -.018), (.009, -.018), (.011, -.014), (.012, 0)], 'l', (.642, w, 1.058), 24, 'chrome') for w in (.065, .195)])
    add(wire('grab', [(.66, .46, 1.165), (.62, .47, 1.17), (.62, .67, 1.17), (.66, .68, 1.165)], .010, 'trim', 14, None, 2))
    sw = [wire('swr', ringpts((0, 0, 0), .185, 'l', 64), .0145, 'seat', 18, closed=True), turn('hub', [(.0002, -.03), (.045, -.03), (.055, -.02), (.055, .02), (.02, .04), (.02, .20)], 'l', (0, 0, 0), 40, 'trim')] + [wire('sp', [(0, .045 * math.cos(a), .045 * math.sin(a)), (0, .18 * math.cos(a), .18 * math.sin(a))], .012, 'trim', 12, flat=.5) for a in (-.25, pi + .25, -pi / 2)]; sw = join(sw, 'wheelr'); sw.data.transform(Matrix.Translation(P(.50, -.38, 1.225)) @ Matrix.Rotation(-.42, 4, 'X')); add(sw)
    for w in (-.38, .38):
        for l in (.08, -.66):
            r = (-.18 if l > 0 else -.10, 0, 0); q = [box('sb', .13, .47, .62, 'seat', .055, 8, r, (l, w, 1.13)), box('hr', .085, .25, .17, 'seat', .038, 8, None, (l - .07, w, 1.53)), box('sc', .48, .48, .17, 'seat', .055, 8, None, (l + .24, w, .82))]; add(q); tl = lambda x, z, r=r[0], l=l: (l + x * math.cos(r) + z * math.sin(r), 1.13 - x * math.sin(r) * 1 + z * math.cos(r))
            cv = sheet('cov', lambda U, V: (tl(.071 + .006 * np.sin(V * 9), .26 - .54 * V)[0], w + (U - .5) * .37, tl(.071, .26 - .54 * V)[1]), np.linspace(0, 1, 16), np.linspace(0, 1, 24), 'cloth', lambda U, V: (.52 + .46 * U, .76 + .22 * V)); add(face_out(cv, (l - 1, w, 1.13))); [add(wire('post', [(l - .06, w + s * .055, 1.40), (l - .07, w + s * .055, 1.50)], .006, 'chrome', 10)) for s in (1, -1)]; [add(wire('pipe', [(*tl(.074, .27 - .55 * v)[:1], w + s * .19, tl(.074, .27 - .55 * v)[1]) for v in np.linspace(0, 1, 16)], .004, 'cream', 8)) for s in (1, -1)]
    dc = sheet('dcov', lambda U, V: (.985 - .335 * np.minimum(V, .86) + .02 * np.maximum(V - .86, 0), lerp(-.10, .74, U), 1.2165 + .0015 * np.sin(U * 40) - .045 * np.maximum(V - .86, 0) / .14), np.linspace(0, 1, 60), np.linspace(0, 1, 24), 'cloth', lambda U, V: (U * .75, .004 + .242 * V)); add(face_out(dc, (.8, 0, 0)))
    add(box('rvm', .03, .24, .065, 'trim', .014, 5, None, (.36, 0, 1.715)), slab(.003, .22, .05, 'mirror', .001, 1, at=(.3445, 0, 1.715)), wire('rva', [(.385, 0, 1.73), (.42, 0, 1.79)], .008, 'trim', 10))
    for s in (1, -1): add(slab((.05, .98), (s * .80 - .012, s * .80 + .012), (.62, 1.21), 'liner', .01, 3), slab((-.80, -.04), (s * .80 - .012, s * .80 + .012), (.62, 1.21), 'liner', .01, 3), slab((.25, .60), (s * .77 - .03, s * .77 + .03), (1.0, 1.04), 'seat', .012, 4))
    for i, w in enumerate((-.045, 0, .045)): add(wire('hs', [(.352, w, 1.70), (.352, w * 1.2, 1.60 - .02 * (i == 1))], .0012, 'tcream', 6)); add(tassel((.352, w * 1.2, 1.60 - .02 * (i == 1)), .62, ('tred', 'tochre', 'tindigo')[i], 'tcream', 50))
    for i in range(17): u = i / 16; add(tassel((.478 - .075 * abs(u * 2 - 1) ** 2, lerp(-.55, .55, u), 1.772 - .012 * math.sin(u * pi)), .34, ('tred', 'tochre', 'tindigo', 'tcream')[i % 4], 'tcream', 26))
def tassel(c, s=1., m='tred', top='tcream', n=80, sway=(0., 0.), axis_seed=None):
    """A tassel tied from single threads."""
    c = np.array(c, float); h = sheet('th', lambda A, T: (c[0] + (lambda r: r * np.cos(A))((.0125 * np.sin(T) ** .7 + .0008) * s * (1 + .07 * np.abs(np.sin(A * 9)))), c[1] + (.0125 * np.sin(T) ** .7 + .0008) * s * (1 + .07 * np.abs(np.sin(A * 9))) * np.sin(A), c[2] + (-.002 + .0135 * np.cos(T)) * s), np.linspace(0, 2 * pi, 37), np.linspace(.03, pi - .03, 12), top, lambda A, T: (np.round(A * 5.7), T * .02), flip=True)
    o = [h] + [wire('tw', ringpts(c + [0, 0, -(.0135 + .0032 * k) * s], (.0085 + .0008 * (k == 1)) * s, 'h', 18), .0022 * s, m if k != 1 else 'tochre', 6, closed=True, uvs=float(k)) for k in range(3)]
    k = 5; th = RNG.uniform(0, 2 * pi, n); q = RNG.random(n) ** .5; ln = RNG.uniform(.108, .124, n) * s; z = np.linspace(0, 1, k); r0 = .0072 * s * q; r1 = .0235 * s * (.25 + .75 * q) * RNG.uniform(.8, 1.15, n); R = r0[:, None] + (r1 - r0)[:, None] * (1 - (1 - z) ** 2.2)[None] * (1 - .12 * z ** 4); tw = th[:, None] + RNG.normal(0, .22, n)[:, None] * z; X = np.stack([c[0] + R * np.cos(tw) + sway[0] * s * z ** 1.5, c[1] + R * np.sin(tw) + sway[1] * s * z ** 1.5, c[2] - .020 * s - ln[:, None] * z], -1); f = np.stack([np.cos(tw), np.sin(tw), 0 * tw], -1); g_ = np.stack([-np.sin(tw), np.cos(tw), 0 * tw], -1); rr = .00145 * s * (80 / n) ** .5
    a = np.arange(3) / 3 * 2 * pi; V = X[:, :, None] + (f[:, :, None] * np.cos(a)[None, None, :, None] + g_[:, :, None] * np.sin(a)[None, None, :, None]) * rr; F = (np.arange(n)[:, None, None] * k * 3 + quads(k, 3, True)[None, :, ::-1]).reshape(-1, 4); uv = np.stack([np.repeat(RNG.random(n) * 97, k * 3), np.tile(np.repeat(z, 3) * .12 * s, n)], 1); o.append(mesh('ts', V.reshape(-1, 3), F, m, uv)); return join(o, 'tassel')
