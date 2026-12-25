# What stands outside the houses: cot, water pots, firewood, clay stove, a line of quilts. huts.py builds and saves them.
from hut_kit import *
rg = np.random.default_rng(21); QUILTS = [(.01, .505, .24, .745), (.26, .505, .49, .745), (.51, .505, .74, .745), (.76, .505, .99, .745)]; MEDAL = (.005, .755, .495, .995); STRIPE = (.505, .755, .995, .995); BAND = (0, .02, 1, .23)
def pad(l, w, h, t, r, tint=(1, 1, 1), n=7):
    """A folded quilt: a soft block of cloth with its layers showing at the edge."""
    a, b = np.linspace(-1, 1, n), np.linspace(-1, 1, n); X, Y = np.meshgrid(a, b, indexing='ij'); e = (1 - np.abs(X) ** 6) * (1 - np.abs(Y) ** 6); top = np.stack([X * l / 2, Y * w / 2, h + t * (.62 + .38 * e) + .008 * nz(np.stack([X, Y, X * 0 + h * 9], -1), 2)], -1); o = [cloth_uv('q', top, r, tint)]; face_out(o[0], (0, 0, -9)); k = 4; ring = [(x * l / 2, -w / 2) for x in a] + [(l / 2, y * w / 2) for y in b[1:]] + [(x * l / 2, w / 2) for x in a[::-1][1:]] + [(-l / 2, y * w / 2) for y in b[::-1][1:]]; ring = A(ring); q = np.stack([np.stack([ring[:, 0] * (1 + .03 * math.sin(j * pi)), ring[:, 1] * (1 + .03 * math.sin(j * pi)), 0 * ring[:, 0] + h + t * .62 * j / k], -1) for j in range(k + 1)], 1); s = cloth_uv('q', q, (STRIPE[0], STRIPE[1], STRIPE[2], STRIPE[1] + .12), tint); face_out(s, (0, 0, h), 2); return o + [s]
def cot(quilt=True):
    p = []; L, W, H = 1.80, .84, .40
    for a in (-1, 1):
        for b in (-1, 1): p.append(spin([(.026, 0), (.034, .05), (.026, .10), (.040, .20), (.030, .30), (.044, .38), (.044, .47), (.030, .52), (.001, .53)], 7, WOODV, (1, .92, .86), at=(a * L / 2, b * W / 2, 0)))
    for b in (-1, 1): p.append(pole((-L / 2, b * W / 2, H + .02), (L / 2, b * W / 2, H + .02), .030, n=6, bend=.004, taper=1, k=4))
    for a in (-1, 1): p.append(pole((a * L / 2, -W / 2, H + .04), (a * L / 2, W / 2, H + .04), .028, n=6, bend=.003, taper=1, k=2))
    for i in range(2):  # the rope webbing, sagging where people sit
        l = np.linspace(-L / 2 + i * L / 2, i * L / 2, 6); w = np.linspace(-W / 2, W / 2, 7); X, Y = np.meshgrid(l, w, indexing='ij'); Z = H + .045 - .055 * np.cos(X / L * pi) * np.cos(Y / W * pi); u = np.stack([1700 + (X - l[0]) / (L / 2) * 216, 1348 + (Y / W + .5) * 216], -1); a = surf('w', np.stack([X, Y, Z], -1), u); face_out(a, (0, 0, -5)); b = surf('w', np.stack([X, Y, Z - .008], -1), u, tint=(.5, .46, .42)); face_out(b, (0, 0, 9)); p += [a, b]
    for i in range(9): x = L / 2 - .02; w = -W / 2 + .06 + i * .09; p.append(rope([(x, w, H + .04), (x - .16, w + .045 * (-1) ** i, H + .035)], .006, 3))
    if quilt: q = pad(.56, .74, H + .03, .10, QUILTS[0]) + pad(.50, .70, H + .115, .085, MEDAL, (.95, .95, .95)); [place(x, -.56, 0, 0, .05) for x in q]; p += q
    return p
def waterpots():
    p = [place(box_uv(box('s', (-.30, .30), (-.62, .62), (-.03, .20), None, .05, 2), RAWR, 230, (.95, .9, .86), up=1))]
    for w, r in ((-.36, .215), (.08, .235), (.44, .155)): p.append(pot(.02, w, .19, r, MATKA, False, (.62, .33, .22), 12, .03)); p.append(rope([(.02 + math.cos(t) * r * .62, w + math.sin(t) * r * .62, .20) for t in np.linspace(0, 2 * pi, 9)[:-1]], .022, 3, True))
    p.append(pot(.02, -.36, .19 + .215 * 1.52, .145, LOTA, True, n=11)); p.append(pot(.02, .08, .19 + .235 * 1.52, .165, MATKA_S, False, (.42, .27, .21), 12, .03)); p.append(pot(.02, .08, .19 + .235 * 1.52 + .165 * 1.5, .085, LOTA_S, True, n=9)); p.append(pot(.38, .30, 0, .12, LOTA_S, True, n=10)); return p
def firewood():
    p = []
    for q in (-1, 1): p += [pole((-.30, q * .62, 0), (-.27, q * .66, .74), .024, (.8, .72, .66), 4, .01, k=2), pole((.28, q * .62, 0), (.26, q * .67, .66), .022, (.8, .72, .66), 4, .01, k=2)]
    for i in range(44): h = .03 + .60 * (i / 44) ** .85; r = rg.uniform(.010, .028) * (1.25 - .5 * i / 44); x = rg.uniform(-.24, .24) * (1 - .3 * i / 44); a = rg.normal(0, .06); L = rg.uniform(.75, 1.0); p.append(pole((x - a, -L + rg.normal(0, .06), h + rg.normal(0, .02)), (x + a, L * rg.uniform(.7, 1), h + rg.normal(0, .03)), r, A((.86, .76, .68)) * rg.uniform(.6, 1.1), 4, .018, .7, 2, R=PLANK if i % 3 else WOODV))
    for i in range(70): b = A([rg.uniform(-.28, .28), rg.uniform(-.95, .95), rg.uniform(.15, .72)]); d = rg.normal(0, 1, 3) * (.5, 1, .45) + (0, 0, .35); d /= np.linalg.norm(d); p.append(pole(b, b + d * rg.uniform(.14, .38), .0055, (.62, .53, .46), 3, .012, .4, 2))
    return p
def chulha(R1=.25):
    p = []; t = np.linspace(.62, 2 * pi - .62, 17); sec = [(.075, -.03), (.085, .10), (.070, .205), (.025, .235), (-.03, .235), (-.07, .20), (-.075, .10), (-.075, 0)]; Q = np.array([[(math.cos(a) * (R1 + x * (1 + .1 * nz(A([a * 2, y, 0.]), 1))), math.sin(a) * (R1 + x), y + .035 * (abs(math.sin(a * 1.5 + .3)) ** 6) * (y > .15) + .010 * nz(A([a * 3, y * 4, 1.]), 1)) for x, y in sec] for a in t]); s = surf('c', Q, np.array([[(1926 + (i % 9) * 13, 1350 + j * 18) for j in range(len(sec))] for i in range(len(t))]), tint=(.60, .43, .31)); m = lwh(s).mean(0); face_out(s, (0, 0, .1)); bm = bmesh.new(); bm.from_mesh(s.data); bmesh.ops.holes_fill(bm, edges=[e for e in bm.edges if e.is_boundary], sides=8); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(s.data); bm.free(); times(s, lambda l, w, h: 1 - .72 * np.exp(-((np.hypot(l, w) - R1 + .06) / .05) ** 2) * (h > .05)); p.append(s)
    p.append(pot(0, 0, .235, .20, [(.001, -.08), (.55, 0), (.92, .25), (1, .62), (.86, 1.0), (.74, 1.06), (.86, 1.14), (.84, 1.17), (.66, 1.08), (.001, 1.0)], False, (.10, .085, .078), 14, .02)); p.append(spin([(.175, 0), (.11, .015), (.05, .045), (.001, .055)], 12, BRASS, at=(0, 0, .235 + .222)))
    for i, w in enumerate((-.07, .0, .08)): p.append(pole((.02, w * .5, .05), (.62 + .06 * i, w * 1.6, .03), .020, (.62, .52, .46), 5, .008, .9, 2, cap=True))
    p.append(spin([(.33, -.02), (.24, .012), (.10, .030), (.001, .034)], 12, CLAY, (.30, .27, .25), at=(.06, 0, 0))); g = spin([(.13, .035), (.09, .062), (.001, .075)], 9, m='hutglow'); corners(g, lambda q, n: np.tile(A([[1240., 180.]]), (len(q), 1)) + q[:, :2] * 200); p.append(g); p.append(pot(.10, .48, 0, .10, LOTA_S, True, n=9)); p.append(place(timber((-.11, .11), (-.16, .16), (.0, .07), (.8, .7, .62), .0, R=PLANK), .52, .44, 0, .4)); return p
def hung(l0, w0, l1, w1, h, drop, r, n=9, m=7, sag=0., seed=0, back=.55):
    """A quilt thrown over a line: front and shorter back, in soft folds."""
    d = A([l1 - l0, w1 - w0]); L = np.linalg.norm(d); d /= L; nn = A([-d[1], d[0]]); rows = [(-back * drop * (1 - k / 2), -.022) for k in range(2)] + [(0, 0)] + [(-drop * (k + 1) / m, .022) for k in range(m)]; g = np.random.default_rng(seed); ph, f = g.uniform(0, 6, 3), g.uniform(5, 9); Q = np.zeros((n, len(rows), 3))
    for i in range(n):
        t = i / (n - 1); hh = h - sag * 4 * t * (1 - t)
        for j, (y, o) in enumerate(rows): a = abs(y) / drop; q = o * (1 + a) + (.030 * math.sin(t * L * f + ph[0]) + .016 * math.sin(t * L * f * 2.3 + ph[1])) * a * (1 if o >= 0 else .6); x = t * L + (.5 - t) * .03 * a; Q[i, j] = (l0 + d[0] * x + nn[0] * q, w0 + d[1] * x + nn[1] * q, hh + y + .012 * math.sin(t * 7 + ph[2]) * a)
    return cloth_uv('hung', Q, r)
def quiltline():
    p = []; W, H, sag = 1.75, 1.78, .16
    for q in (-1, 1): p += [pole((.02, q * W, -.1), (-.03, q * (W + .05), H + .10), .045, (.92, .82, .74), 6, .012, .8, 4, cap=True), pole((-.03, q * (W + .02), H - .02), (.0, q * (W + .62), 0), .010, n=3, k=1, R=ROPE and WOODV), pole((-.10, q * (W + .0), H + .02), (.09, q * (W + .1), H + .16), .022, (.9, .8, .7), 4, k=1)]
    line = lambda w: H - sag * (1 - (w / W) ** 2); p.append(rope([(-.02, w, line(w)) for w in np.linspace(-W, W, 13)], .011, 4))
    for i, (a, b, drop, r) in enumerate(((-1.55, -.62, 1.12, MEDAL), (-.52, .40, 1.28, QUILTS[1]), (.52, 1.50, 1.05, STRIPE))): p.append(hung(-.02, a, -.02, b, (line(a) + line(b)) / 2 + .012, drop, r, 11, 7, .012, i))
    return p
def lantern(l, w, h, s=1.):
    g = spin([(.030 * s, .0), (.046 * s, .04 * s), (.046 * s, .08 * s), (.028 * s, .135 * s)], 9, m='hutglow'); corners(g, lambda q, n: np.tile(A([LIT]), (len(q), 1)) + (q[:, :2] - q[:, :2].mean(0)) * 20); place(g, l, w, h); d = (.40, .30, .22)
    return [g, spin([(.001, -.075 * s), (.062 * s, -.075 * s), (.066 * s, -.02 * s), (.036 * s, .0)], 10, BRASS, at=(l, w, h)), spin([(.032 * s, .13 * s), (.056 * s, .15 * s), (.030 * s, .20 * s), (.001, .215 * s)], 10, BRASS, at=(l, w, h)), rope([(l + .075 * s * math.cos(t), w, h + .03 * s + .24 * s * math.sin(t)) for t in np.linspace(-.35, pi + .35, 9)], .005 * s, 3, tint=d)]
LIT = [1700., 150.]
THINGS = {'cot': cot, 'waterpots': waterpots, 'firewood': firewood, 'chulha': chulha, 'quiltline': quiltline}
