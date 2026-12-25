# The camel's festival dress, run from camel.py: a carpet over a patchwork quilt with an opening for the hump and a padded ring round it,
# girths, a worked collar with tassels and mirrors, a halter with a lead rope, knee bands. Everything is laid on the sculpt by casting rays.
def fit(p):
    """Weights taken from the skin nearest to each point."""
    p = np.asarray(p, float); w = WB[nearest(p * [1, 0, 1] + np.abs(p) * [0, 1, 0])].copy(); m = p[:, 1] < 0; w[m] = w[m][:, SWAP]; return w
def part(v, f, uv=None, w=None, c=None, out=None):
    """A Part with normals worked out from its triangles; out: a point the faces must look away from."""
    v, f = np.asarray(v, float), np.asarray(f, int); tn = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]])
    if out is not None and (tn * (v[f].mean(1) - np.asarray(out, float))).sum() < 0: f = f[:, ::-1]; tn = -tn; uv = None if uv is None else np.asarray(uv)[:, ::-1]
    n = np.zeros_like(v); [np.add.at(n, f[:, k], tn) for k in range(3)]; return Part(v, f, np.zeros((len(f), 3, 2)) if uv is None else uv, n, np.full((len(v), 3), .92) if c is None else c, fit(v) if w is None else w)
def sheet(V, U, **k):
    """A grid of points V[i][j] with corner texture places U[i][j]."""
    V, U = np.asarray(V, float), np.asarray(U, float); a, b = V.shape[:2]; f, u = [], []
    for i in range(a - 1):
        for j in range(b - 1): q = [(i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1)]; t = [i_ * b + j_ for i_, j_ in q]; x = [U[c] for c in q]; f += [(t[0], t[1], t[2]), (t[0], t[2], t[3])]; u += [(x[0], x[1], x[2]), (x[0], x[2], x[3])]
    return part(V.reshape(-1, 3), f, u, **k)
def pipe(pts, r, seg=6, closed=False, w=None, uv=(0, 0), c=None):
    p = np.asarray(pts, float); n = len(p); V = []; up = np.array([0, 0, 1.0])
    for i in range(n):
        d = (p[(i + 1) % n] - p[i - 1]) if closed else p[min(i + 1, n - 1)] - p[max(i - 1, 0)]; d /= np.linalg.norm(d); s = np.cross(d, up if abs(d[2]) < .95 else np.array([1.0, 0, 0])); s /= np.linalg.norm(s); e = np.cross(s, d); R = r if np.isscalar(r) else r[i]
        V += [p[i] + (s * math.cos(a) + e * math.sin(a)) * R for a in lin(0, 2 * pi, seg + 1)[:-1]]
    f = [t for i in range(n if closed else n - 1) for j in range(seg) for a, b, g, h in [(i * seg + j, i * seg + (j + 1) % seg, (i + 1) % n * seg + (j + 1) % seg, (i + 1) % n * seg + j)] for t in ((a, g, b), (a, h, g))]; V = np.array(V); q = part(V, f, np.tile(uv, (len(f), 3, 1)), w=w, c=c)
    m = np.repeat(p, seg, 0); 
    if ((V - m) * q.n).sum() < 0: q.f = q.f[:, ::-1]; q.n = -q.n
    return q
def disc(c, n, r, w): n = np.asarray(n, float) / np.linalg.norm(n); a = np.cross(n, [0, 0, 1.0]); a /= np.linalg.norm(a) + 1e-9; b = np.cross(n, a); v = np.array([c + n * .004] + [c + (a * math.cos(t) + b * math.sin(t)) * r for t in lin(0, 2 * pi, 8)[:-1]]); return part(v, [(0, 1 + i, 1 + (i + 1) % 7) for i in range(7)], w=np.repeat(w, 8, 0), out=c - n)
def tassel(p, s, col):
    """A knot and a skirt of thread; it hangs from p and moves with the skin there."""
    p = np.asarray(p, float); w = fit([p]); k = pipe([p + [0, 0, .004], p - [0, 0, .010 * s], p - [0, 0, .022 * s]], [.003, .012 * s, .008 * s], 5, w=np.repeat(w, 15, 0)); t = pipe([p - [0, 0, .020 * s], p - [0, 0, .036 * s], p - [0, 0, .110 * s], p - [0, 0, .118 * s]], [.008 * s, .016 * s, .022 * s, .004], 5, w=np.repeat(w, 20, 0)); return [('cream', k), (col, t)]
def cast(c, d, one=False):  # skin seen from inside, along d; one: a leg, which has no twin across the middle
    if one: h = HT.ray_cast(Vector(c), Vector(d), 1.2); return None if h[0] is None else np.array(h[0])
    s = 1 if d[1] >= 0 else -1; h = HT.ray_cast(Vector((c[0], max(abs(c[1]), 1e-3), c[2])), Vector((d[0], abs(d[1]), d[2])), 1.2); return None if h[0] is None else np.array(h[0]) * [1, s, 1]
def hoop(c, ax, wd, off, n, uv, a0=0, a1=2 * pi, one=False):
    """A band round a limb: centre, axis, half width, how far off the skin, texture box (u0, v0, u1, v1)."""
    c = np.asarray(c, float); ax = np.asarray(ax, float) / np.linalg.norm(ax); s = np.array([0, 1.0, 0]); u = np.cross(ax, s); u /= np.linalg.norm(u); V, U, mid = [], [], []
    for i in range(n + 1):
        a = a0 + (a1 - a0) * i / n; d = s * math.cos(a) + u * math.sin(a); row, last = [], None
        for k in (-1, 1): q = cast(c + ax * wd * k, d, one); q = c + ax * wd * k + d * .1 if q is None else q; row.append(q + d * off)
        V.append(row); U.append([(uv[0] + (uv[2] - uv[0]) * i / n, uv[1]), (uv[0] + (uv[2] - uv[0]) * i / n, uv[3])]); mid.append((np.mean(row, 0), d))
    return sheet(V, U, out=c), mid

def drape(l, hc=1.62):
    """The line a cloth takes over the back at l: the outer hull of the body, then straight down. Returns points by length from the ridge."""
    q = [cast((l, 0, hc), (0, math.sin(a), math.cos(a))) for a in lin(1e-3, math.radians(112), 40)]; q = np.array([(x[1], x[2]) for x in q if x is not None]); q[0, 0] = 0; hull = []
    for p in q:
        while len(hull) > 1 and np.cross(np.append(hull[-1] - hull[-2], 0), np.append(p - hull[-2], 0))[2] >= 0: hull.pop()
        hull.append(p)
    hull = np.array(hull); k = np.argmax(hull[:, 0]); hull = np.vstack([hull[:k + 1], [hull[k] + (.02, -.9)]]); s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(hull, axis=0), axis=1))]); return lambda t: np.array([np.interp(t, s, hull[:, 0]), np.interp(t, s, hull[:, 1])])
def reach(d, h): t = np.linspace(.2, 1.7, 151); y = np.array([d(q)[1] for q in t]); return float(t[np.argmax(y <= h)])
def cloth(l0, l1, nl, s0, h1, ns, off, uvf, folds=.012, wave=0.0):  # h1: how high above the ground the hem hangs
    out = []
    for sd in (1, -1):
        V, U = [], []
        for i in range(nl):
            l = l0 + (l1 - l0) * i / (nl - 1); d = drape(l); a = s0(l) if callable(s0) else reach(d, s0); s1 = reach(d, h1 + .05 * math.cos((l + .13) / .47 * pi / 2)); row, ur = [], []
            for j in range(ns): t = a + (s1 - a) * j / (ns - 1); p = d(t); g = d(t + .01) - d(max(0, t - .01)); g /= np.linalg.norm(g) + 1e-9; f = folds * max(0, t / s1 - .35) ** 1.3 * (math.sin(l * 27 + sd) + .6 * math.sin(l * 51 + 2 * sd)); o = off + f; row.append((l, sd * (p[0] - g[1] * o), p[1] + g[0] * o)); ur.append(uvf((l - l0) / (l1 - l0), t / s1 if callable(s0) else j / (ns - 1), sd))
            V.append(row); U.append(ur)
        sh = np.repeat(np.clip(np.linspace(.80, 1, ns), 0, 1)[None], nl, 0).reshape(-1, 1) * np.ones(3) * .95; out.append(sheet(V, U, out=(-.12, 0, 1.45), c=sh))
    return out[0] + out[1], V
OPEN = lambda l: .185 * math.sqrt(max(0, 1 - ((l + .105) / .235) ** 2)); L0, L1, HC, HQ = -.60, .33, 1.38, 1.13; near_, far_k = [], []
car, _ = cloth(L0, L1, 20, OPEN, HC, 9, .020, lambda a, t, s: (.246 + s * t * .236, .762 + .232 * a)); near_.append(('cloth', car))
qu, V = cloth(L0 - .07, L1 + .07, 22, HC + .14, HQ, 5, .011, lambda a, t, s: (.0 + a * .5, .748 - t * .187), folds=.016); near_.append(('cloth', qu))
for sd in (1, -1):
    for i in range(1, 22, 2): l, w, h = V[i][-1]; near_ += tassel((l, abs(w) * sd, h + .006), 1.05, ('red', 'indigo', 'red')[i // 2 % 3])
ring_ = []
for i in range(30): a = 2 * pi * i / 30; l = -.105 + .262 * math.cos(a); t = .205 * abs(math.sin(a)); p = drape(l)(t); g = drape(l)(t + .02) - drape(l)(max(0, t - .02)); g /= np.linalg.norm(g) + 1e-9; sg = 1 if math.sin(a) >= 0 else -1; ring_.append((l, sg * (p[0] - g[1] * .040), p[1] + g[0] * .040))
near_.append(('red', pipe(ring_, .036, 7, True)))
for i in range(0, 30, 3): p = np.array(ring_[i]); d = np.array(ring_[(i + 1) % 30]) - np.array(ring_[i - 1]); d /= np.linalg.norm(d); near_.append((('rope', 'cream')[i // 3 % 2], pipe([p - d * .009, p + d * .009], [.0395, .0395], 7, w=np.repeat(fit([p]), 14, 0))))
for l in (.235, -.40):  # girths, from under the quilt round the belly
    for sd in (1, -1):
        rows, us = [], []
        for i in range(9): a = math.radians(98 + 82 * i / 8); d = (0, sd * math.sin(a) + sd * 1e-4, math.cos(a)); q = [cast((l + k, 0, 1.50), d) for k in (-.028, .028)]; rows.append([x + np.array(d) * .008 for x in q]); us.append([(.5 + i * .05, .885), (.5 + i * .05, .945)])
        near_.append(('cloth', sheet(rows, us, out=(l, 0, 1.5))))
# collar: a broad worked band low on the neck with tassels and mirrors, a narrow one higher up
def band(at, ax, wd, n, uv, mirrors, tas, size): q, mid = hoop(at, ax, wd, .012, n, uv); near_.append(('cloth', q)); w = fit([m for m, _ in mid]); [near_.append(('mirror', disc(m + d * .003, d, .012, w[i:i + 1]))) for i, (m, d) in enumerate(mid[:-1]) if mirrors and i % mirrors == 0]; [near_.extend(tassel(m + d * .006 - np.array([0, 0, wd * .8]), size, ('red', 'indigo')[i % 2])) for i, (m, d) in enumerate(mid[:-1]) if tas and d[2] < .45 and i % tas == 0]; return q
co = band((1.045, 0, 1.385), (.94, 0, .10), .040, 24, (0, .012, .75, .243), 3, 2, 1.2); band((1.375, 0, 1.74), (.30, 0, .95), .017, 18, (.5, .77, 1.0, .85), 3, 0, .7)
# halter: noseband, brow band, cheek straps, lead rope along the left of the neck
hx = W(1, 0, 0) - W(0, 0, 0); nb, mid = hoop(W(32.5, 0, -5.0), hx, .010, .006, 18, (.5, .91, 1.0, .945)); nb.w[:] = 0; nb.w[:, IX['head']] = 1; near_.append(('cloth', nb)); bb, mb = hoop(W(13.2, 0, 0), hx, .012, .006, 12, (.5, .77, 1.0, .85), math.radians(-6), math.radians(186)); bb.w[:] = 0; bb.w[:, IX['head']] = 1
def ontop(x, z, off=.006): h = HT.ray_cast(Vector(W(x, 22, z)), Vector((0, -1, 0)), .3); return None if h[0] is None else np.array(h[0]) + [0, off, 0]
near_.append(('cloth', bb)); hw = np.zeros((1, len(NB))); hw[0, IX['head']] = 1
for i, (m, d) in enumerate(mb):
    if 2 <= i <= 10 and i % 2 == 0: near_.append(('mirror', disc(m + d * .003, d, .009, hw)))
for sd in (1, -1):
    q = [ontop(x, z, .007) for x, z in ((32.5, -4.6), (29, -5.2), (25, -5.6), (21, -5.7), (17, -4.9), (14.6, -3.0), (13.4, -.8))]; q = np.array([x for x in q if x is not None]) * [1, sd, 1]; near_.append(('rope', pipe(q, .0055, 5, w=np.repeat(hw, 5 * len(q), 0)))); near_ += tassel(q[-1] + [0, sd * .008, -.004], .75, 'red')
rp = [ontop(32.5, -5.5, .008)] + [np.array([l, w, h]) for l, w, h in ((1.66, .085, 2.14), (1.60, .115, 1.96), (1.53, .125, 1.78), (1.42, .140, 1.60), (1.24, .150, 1.50), (1.02, .175, 1.50), (.80, .225, 1.60), (.58, .245, 1.72), (.38, .235, 1.83), (.24, .20, 1.93))]; rp = spline(rp, 26); wr = fit(rp); wr[:4] = wr[:4] * np.linspace(0, .8, 4)[:, None] + hw * (1 - np.linspace(0, .8, 4))[:, None]; near_.append(('rope', pipe(rp, .0065, 5, w=np.repeat(wr, 5, 0))))
for sd in (1, -1):  # knee bands
    c = np.array([.482, .171, .735]); q, mid = hoop(c, (0, 0, 1), .017, .006, 14, (.5, .77, 1.0, .85), one=True); q.v = q.v * [1, sd, 1]; q.n = q.n * [1, sd, 1]; q.f = q.f if sd > 0 else q.f[:, ::-1]; q.uv = q.uv if sd > 0 else q.uv[:, ::-1]; q.w = fit(q.v); near_.append(('cloth', q)); [near_.extend(tassel((m + d * .006 - np.array([0, 0, .012])) * [1, sd, 1], .55, ('red', 'cream')[i // 2 % 2])) for i, (m, d) in enumerate(mid[:-1]) if d[1] > .2 and i % 2 == 0]
order = ['cloth', 'red', 'indigo', 'cream', 'mirror', 'rope']; near_ = [(m, sum((q for n, q in near_ if n == m and q is not first), first)) for m in order for first in [next(q for n, q in near_ if n == m)]]; kits.append(build('camel_kit', near_))
car, _ = cloth(L0 - .06, L1 + .06, 9, OPEN, HQ + .02, 5, .018, lambda a, t, s: (.246 + s * t * .236, .762 + .232 * a)); fr = pipe(ring_[::3], .040, 4, True, uv=(.24, .13)); cq, _ = hoop((1.045, 0, 1.385), (.94, 0, .10), .055, .014, 10, (0, .012, .75, .243)); kits.append(build('camel_kit_far', [('cloth', car + fr + cq)]))
