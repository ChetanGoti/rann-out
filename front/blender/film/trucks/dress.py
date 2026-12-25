# Cloth and load: rolled quilts, ropes, cans, trunk, garland, pennants, saddle blanket.
from front import *
from body import tassel
UVQ = {'cloth': 1}
def quilt(l, w, h, r, ln, m='cloth', yaw=0., uvr=(.5, .75), seed=0, ties=True, sag=.10, axis=None):
    """A rolled patchwork quilt: puffed patches, folds at the ropes, the layers of the roll seen at each end."""
    xt = ln * .22; xs = np.concatenate([np.linspace(-ln / 2, ln / 2, int(ln / .0102))]); nt = 120; th = np.linspace(0, 2 * pi, nt + 1); X, T = np.meshgrid(xs, th, indexing='ij'); d = np.minimum(np.abs(X - xt), np.abs(X + xt)); pin = np.exp(-(d / .024) ** 2); near = np.exp(-(d / .085) ** 1.3)
    U = (X / ln + .5) * .9 + .05; vv = np.abs((T / (2 * pi) - .5)) * 2 * .96 + .02; V = uvr[0] + (uvr[1] - uvr[0]) * vv; px, py = np.abs(np.sin(U * 16 * pi)), np.abs(np.sin((V - .5) * 16 * pi))
    puff = .0075 * (px * py) ** .45; fold = .0055 * near * np.sin(T * 17 + 3 * vnoise(X * 9, T, 1, seed) + seed) * (1 - pin) + .004 * near * np.sin(T * 31 + seed * 2.1) * (1 - pin); lump = .010 * vnoise(X * 7 + seed, T * 1.6, 1., seed + 3) * np.minimum(1, np.minimum(T, 2 * pi - T) * 2) + .004 * vnoise(X * 26, T * 5, 1., seed + 5) * np.minimum(1, np.minimum(T, 2 * pi - T) * 3)
    e = np.clip((ln / 2 - np.abs(X)) / .035, 0, 1); rnd = 1 - .16 * (1 - np.sqrt(1 - (1 - e) ** 2)); seam = .012 * np.exp(-((np.minimum(np.abs(T - 5.2), 9)) / .035) ** 2); R = (r * (1 - .15 * pin) + puff + fold + lump - seam) * rnd; Zs = R * np.sin(T); Zs = np.where(Zs < 0, Zs * (1 - sag * 1.6), Zs * (1 - sag * .3)); Q = np.stack([R * np.cos(T) * (1 + sag * .5), X, Zs], -1); out = []
    F = quads(len(xs), nt + 1)[:, ::-1]; out.append(mesh('quilt', Q.reshape(-1, 3), F, m, np.stack([U, V] if m == 'cloth' else [X * 1., T * r], -1).reshape(-1, 2)))
    for s in (1, -1):  # spiral ends
        rim = Q[-1 if s > 0 else 0]; k = 30; q = np.linspace(1, .02, k); A, TT = np.meshgrid(q, th, indexing='ij'); lay_ = 5.5; ph = A * lay_ - TT / (2 * pi) * 1.0; dep = np.abs(np.sin(pi * ph)) ** .55; bulge = .012 * (1 - A ** 2); E = np.stack([rim[None, :, 0] * A, s * (ln / 2 + (-.020 + .022 * dep) * np.clip((1 - A) * 14, 0, 1) + bulge), rim[None, :, 2] * A], -1); uv = np.stack([.52 + .46 * ((TT * A * r / .9) % 1) * .3, .76 + .23 * ((np.floor(ph) * .23) % 1) * .9 + .008 * dep], -1) if m == 'cloth' else np.stack([TT * A * r, A * r], -1)
        f = quads(k, nt + 1); f = f if s > 0 else f[:, ::-1]; o = mesh('qend', E.reshape(-1, 3), f, m, uv.reshape(-1, 2)); face_out(o, (0, 0, 0)); out.append(o)
    face_out(out[0], (0, 0, 0))
    if ties:
        for x in (-xt, xt):
            i = int(np.argmin(np.abs(xs - x)));
            for dx in (-.0065, .0065): p = Q[i, :-1:3].copy(); p[:, 1] = x + dx + .002 * np.sin(np.arange(len(p)) * .4); rr = np.linalg.norm(p[:, [0, 2]], axis=1); p[:, [0, 2]] *= ((rr + .0035) / rr)[:, None]; out.append(rope(p, .0062, 'rope', 0, closed=True))
            t0 = 1.1; c = np.array([(R[i].mean() + .010) * math.cos(t0), x, (R[i].mean() + .010) * math.sin(t0)]); out.append(wire('knot', [c + np.array([.012 * math.cos(a) * (1 + .3 * math.sin(3 * a)), .013 * math.sin(2 * a), .008 * math.sin(a)]) for a in np.linspace(0, 2 * pi, 22)[:-1]], .0065, 'rope', 10, closed=True))
            for sg in (1, -1): out.append(rope([c, c + [.012, sg * .02, .006], c + [.035, sg * .045, -.012], c + [.052, sg * .055, -.045]], .0052, 'rope', 2))
    o = join(out, 'quiltj'); o.data.transform(Matrix.Translation(P(l, w, h)) @ Matrix.Rotation(yaw, 4, 'Z')); return [o]
def jerry(l, w, h, m):
    p = R_([(-.17, -.23), (.17, -.23), (.17, .15), (.09, .23), (-.17, .23)], [.03, .03, .03, .03, .03]); o = prism('jc', p, 'w', -.0825, .0825, m); X = []
    for s in (1, -1): X += [wire('emb', [(-.11, s * .083, -.17), (.11, s * .083, .11)], .010, m, 12), wire('emb', [(.11, s * .083, -.17), (-.11, s * .083, .11)], .010, m, 12), wire('emb', [(-.13, s * .082, -.19), (.13, s * .082, -.19), (.13, s * .082, .12), (.075, s * .082, .19), (-.13, s * .082, .19)], .0065, m, 12, .01, 2, closed=True)]
    soft(o, 30, .014, 5); q = [o] + X + [wire('jseam', [(a, 0, b) for a, b in offset(p, .001)], .004, m, 8, closed=True)] + [wire('jh', [(-.12, x, .225), (-.115, x, .275), (.02, x, .275), (.03, x, .225)], .0095, m, 16, .008, 3) for x in (-.045, 0, .045)] + [turn('spout', [(.026, 0), (.026, .035), (.031, .038), (.031, .052), (.024, .056), (.0002, .056)], 'h', (.115, 0, .185), 40, 'steel', .002), wire('jcl', [(.115, -.03, .215), (.125, -.036, .245), (.125, .036, .245), (.115, .03, .215)], .003, 'chrome', 10)]; o = join(q, 'jerry'); move(o, l, w, h); return [o]
def trunk(l, w, h, L=.52, W=.80, H=.34, m='green'):
    q = [box('tk', L, W, H, m, .012, 4, None, (0, 0, 0)), box('tl', L + .014, W + .014, .075, m, .012, 4, None, (0, 0, H / 2 + .025))]; e = L / 2 + .001
    for s in (1, -1): q += [slab(.004, W * .98, .012, 'tin', .001, 1, at=(s * (L / 2 + .001), 0, -H / 2 + .02))] + [slab(.010, .004, H - .03, 'tin', .001, 1, at=(s * (L / 2 - .02), k * (W / 2 + .001), -.005)) for k in (1, -1)] + [slab(.035, .035, .05, 'tin', .006, 3, at=(s * (L / 2 - .012), k * (W / 2 - .012), z)) for k in (1, -1) for z in (-H / 2 + .022, H / 2 + .045)] + [wire('th', [(-.05, s * (W / 2 + .006), .05), (-.05, s * (W / 2 + .03), .0), (.05, s * (W / 2 + .03), .0), (.05, s * (W / 2 + .006), .05)], .006, 'steel', 12, None, 2)]
    for k in (-1, 1): q += [slab(.012, .05, .075, 'tin', .003, 2, at=(-L / 2 - .010, k * W * .28, H / 2 - .02)), wire('hs', ringpts((-L / 2 - .018, k * W * .28, H / 2 - .055), .015, 'l', 24), .0032, 'bolt', 10, closed=True)]
    q += [slab(.02, .035, .032, 'lockb', .004, 3, at=(-L / 2 - .02, -W * .28, H / 2 - .085))]
    for k in (-.26, 0, .26):  # hand-painted flowers on the lid and back
        for ax in (0, 1):
            c = (k * W, .0) ; pet = []
            for i in range(8): a = i * pi / 4; pet.append((c[0] + .032 * math.cos(a), .032 * math.sin(a)))
            for i, (a, b) in enumerate(pet): o = turn('pt', [(.0002, .0009), (.0165, .0007), (.017, -.001)], 'h', (0, 0, 0), 20, ('red', 'cream')[i % 2], 0); o.data.transform(Matrix.Translation(P(b, a, H / 2 + .0632)) if ax == 0 else Matrix.Translation(P(-L / 2 - .0005, a, b - .02)) @ Matrix.Rotation(pi / 2, 4, 'X')); q.append(o)
            o = turn('pc', [(.0002, .0014), (.014, .0012), (.0145, -.001)], 'h', (0, 0, 0), 24, 'ochre', 0); o.data.transform(Matrix.Translation(P(0, c[0], H / 2 + .0635)) if ax == 0 else Matrix.Translation(P(-L / 2 - .001, c[0], -.02)) @ Matrix.Rotation(pi / 2, 4, 'X')); q.append(o)
    o = join(q, 'trunk'); move(o, l, w, h); return [o]
def over(objs, a, b, ha, hb, r=.0072, n=110, m='rope'):
    """A taut rope over a load: finds the top of the load below the line a-b and stretches the rope over its high points."""
    V, F, k = [], [], 0
    for o in objs: V += [v.co for v in o.data.vertices]; F += [tuple(i + k for i in p.vertices) for p in o.data.polygons]; k += len(o.data.vertices)
    T_ = BVHTree.FromPolygons(V, F); q = [(0., ha)]
    for t in np.linspace(.015, .985, n): h = T_.ray_cast(P(lerp(a[0], b[0], t), lerp(a[1], b[1], t), 5.), Vector((0, 0, -1)))[0]; q += [(t, h.z + r * .75)] if h is not None and h.z > min(ha, hb) else []
    q.append((1., hb)); H = []
    for p in q:
        while len(H) > 1 and (H[-1][0] - H[-2][0]) * (p[1] - H[-2][1]) - (H[-1][1] - H[-2][1]) * (p[0] - H[-2][0]) >= 0: H.pop()
        H.append(p)
    return rope([(lerp(a[0], b[0], t), lerp(a[1], b[1], t), h) for t, h in H], r, m, 1)
def lash(pts, r=.0075): return rope(pts, r, 'rope', 2)
def garland(pts, n, s=1., every=2, m='qindigo'):
    p, _, _ = even(smoothpath(pts, 1), .004); out = [wire('gar', p, .0135 * s, 'tindigo', 16, None, 0, lambda S, H: .86 + .16 * np.abs(np.cos(2 * (H - S * 170.))) ** .7), wire('gar2', p + [0, 0, .017 * s], .0062 * s, 'tcream', 10, None, 0, lambda S, H: .8 + .24 * np.abs(np.cos(H - S * 300.)))]; idx = np.linspace(0, len(p) - 1, n + 1).astype(int)
    for i, k in enumerate(idx[1:-1]):
        q = p[k]; fx = 1 if q[0] > 2 else -1 if q[0] < -2 else 0
        if i % every == 0: out.append(tassel(q + [0, 0, -.012 * s], s, ('tred', 'tindigo', 'tochre')[(i // every) % 3], 'tcream', 170, (RNG.normal(-.004, .004), RNG.normal(0, .006))))
        else: c = (q[0] + .012 * fx, q[1], q[2]); ax = 'l' if fx else 'w'; sg = fx or 1; out += [turn('md', [(.0002, sg * .0035), (.0115 * s, sg * .0034), (.0118 * s, 0)], ax, c, 32, 'mirror', 0), wire('mr', ringpts(c, .0138 * s, ax, 40), .0032 * s, 'tochre', 10, closed=True), wire('mr2', ringpts(c, .0182 * s, ax, 40), .0026 * s, 'tred', 8, closed=True)]
    return out
def pennants(fn, n, h, cells=(0, 8), ts=.55, nu=13, nv=22):
    out = []
    for i in range(n):
        a, b = i / n, (i + 1) / n; c = cells[0] + i % (cells[1] - cells[0]); V, uv = [], []
        for j in range(nv):
            t = j / (nv - 1); w = 1 - max(0, (t - .45) / .55) * .97
            for k in np.linspace(-.5, .5, nu): q = (a + b) / 2 + k * w * (b - a) * .97; p = np.array(fn(q, t * h, i), float); V.append(p); uv.append(((c + .5 + k * w * .955) / 8, .5 - .004 - t * .242))
        o = mesh('pen', V, quads(nv, nu), 'cloth', uv); face_out(o, (-1.0 if abs(V[0][0]) > .9 and abs(V[0][1]) > .7 else -.1, 0, 1.0)); G_ = np.array(V).reshape(nv, nu, 3); thick(o, .0022, 0); out.append(o); hem = np.concatenate([G_[:, 0], G_[::-1, -1]]); out.append(wire('hem', hem, .0024, ('tcream', 'tochre')[i % 2], 6, .004, 0, lambda S, H: .8 + .25 * np.abs(np.cos(H - S * 700.)))); out.append(tassel(tuple(G_[-1, nu // 2] - [0, 0, .004]), ts, ('tindigo', 'tred')[c % 2], 'tcream', 56, (RNG.normal(0, .006), RNG.normal(0, .006))))
    top = np.array([fn(q, -.002, 0) for q in np.linspace(0, 1, 90)], float); out.append(wire('band', top, .0055, 'tochre', 10, None, 0, lambda S, H: .82 + .22 * np.abs(np.cos(1.5 * (H - S * 240.))))); return out
def blanket():
    def bl(U, V):
        w = lerp(-.50, .50, U); s = V * .62; a = np.clip((s - .12) / .08, 0, 1) * pi / 2; hang = np.maximum(s - .20, 0); wave = (.006 * np.sin(w * 17 + .6) + .004 * np.sin(w * 31)) * hang / .42; l = np.where(s < .12, -2.47 - s / .12 * .09, np.where(s < .20, -2.56 - .122 * np.sin(a), -2.684 - wave)); h = np.where(s < .12, 1.262 + .006 * np.sin(np.clip(s / .12, 0, 1) * pi), np.where(s < .20, 1.262 - .05 * (1 - np.cos(a)), 1.212 - hang)); return l, w * (1 + .02 * hang), h
    o = sheet('blanket', bl, np.linspace(0, 1, 140), np.linspace(0, 1, 110), 'cloth', lambda U, V: (.5 * (.01 + .98 * (1 - U)), .995 - .242 * np.maximum(0, (V * .62 - .13) / .49))); face_out(o, (-2.0, 0, .9), 1); thick(o, .004, 0); q = [o]; e = lambda us, vs: np.stack([np.asarray(x, float) * np.ones(60) for x in bl(us * np.ones(60), vs * np.ones(60))], 1); s_ = np.linspace(0, 1, 60)
    for p in (e(0. * s_, s_), e(0. * s_ + 1, s_), e(s_, 0. * s_ + 1)): q.append(wire('edge', p, .0048, 'tochre', 10, .003, 0, lambda S, H: .82 + .22 * np.abs(np.cos(1.5 * (H - S * 260.)))))
    for i, w in enumerate(np.linspace(-.49, .49, 24)): q.append(tassel((-2.686 - .006 * math.sin(w * 17 + .6), w, .790), .60, ('tred', 'tindigo', 'tochre')[i % 3], 'tcream', 60, (RNG.normal(0, .006), RNG.normal(0, .008))))
    return q
def oont_load():
    j = jerry(-1.14, -.655, 1.05, 'indigo') + jerry(-1.14, -.465, 1.05, 'red'); j.append(over(j, (-1.14, -.755), (-1.14, -.36), .86, .86, .0065))
    b = trunk(-2.05, -.28, .985) + quilt(-1.93, -.30, 1.325, .15, .98, 'cloth', .05, seed=1) + quilt(-2.22, -.26, 1.30, .125, .92, 'cloth', -.06, (.76, .99), 2) + quilt(-1.72, -.34, 1.235, .12, .88, 'qred', .02, seed=3); b += [over(b, (-2.46, w), (-1.50, w), .84, .84) for w in (-.03, -.58)]
    r = quilt(-.42, -.10, RZ + .13, .125, 1.0, 'cloth', .03, seed=4) + quilt(-.14, .02, RZ + .12, .11, .96, 'qindigo', -.04, seed=5) + quilt(-.28, -.04, RZ + .30, .10, .9, 'cloth', 0., (.76, .99), 6); r += [over(r, (-.612, w), (.032, w), RZ + .004, RZ + .004, .0068) for w in (-.33, .22)]; return j + b + r
def oont_dress():
    d = garland([(float(nose(w)) + .035, w, 1.150 - .012 * (abs(w) / .8) ** 2 - (0 if i % 2 == 0 else .045)) for i, w in enumerate(lin(-.80, .80, 9))], 32)
    for s in (1, -1): d += pennants(lambda q, k, i, s=s: (lerp(-2.52, -.98, q), s * (float(side(lerp(-2.52, -.98, q), 1.2 - k * .8)) + .018 + .062 * sm(.02, .13, k) * math.exp(-((lerp(-2.52, -.98, q) - RA) / .43) ** 6) + .012 * math.sin(i * 2.1) * k / .17 + .003 * math.sin(q * 160) * k / .1), 1.236 - k), 11, .165)
    d += pennants(lambda q, k, i: (.478 + .02 * k + .003 * math.sin(q * 90) * k / .1, lerp(.50, -.50, q), RZ + .006 - k * .62), 9, .13); d += blanket()
    for s in (1, -1): d += [tassel((.86, s * 1.045, 1.262), 1.5, 'tred', 'tcream', 260), tassel((.34, s * .655, RZ - .02), 1.3, 'tindigo', 'tcream', 150), tassel((-.66, s * .645, RZ - .02), 1.3, 'tred', 'tcream', 150)]
    return d
