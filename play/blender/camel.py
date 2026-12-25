# Camel, step 3 of 3: the animal put together. Both halves, eyes, lashes and loose tufts of hair, the festival dress, a far version, 34 bones
# and four clips: walk (a pace, 0.80 m/s), trot (4.6 m/s), idle, sit. Feet are placed by a solver, so they stay where they are put down.
# Run: Blender -b -P camel.py -- [preview] [export]     (first camel_body.py, then camel_coat.py; both only when the shape or coat changes)
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from camel_coat import *
from sdf import armature
from mathutils.bvhtree import BVHTree
ARG = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []; OUT = os.environ.get('OUT', os.path.join(HERE, 'build')); reset(); MATS.clear()
def W(x, y, z): return np.array([HEAD['o'][0] + HS * (x * CP + z * SP), HS * y, HEAD['o'][1] + HS * (-x * SP + z * CP)])

# ---------------------------------------------------------------- bones (l, w, h)
SHO, ELB, KNE, FET, _ = [np.array(q) for q in FORE]; HIP, STI, HOC, HFT, _ = [np.array(q) for q in HIND]; SHO = np.array([.655, .135, 1.365]); TOP = np.array([.400, .115, 1.80])
BONES = {'root': ((0, 0, 1.50), (.35, 0, 1.50), None), 'chest': ((.12, 0, 1.52), (.60, 0, 1.52), 'root'), 'hip': ((-.12, 0, 1.55), (-.85, 0, 1.55), 'root'), 'hump': ((-.10, 0, 1.86), (-.11, 0, 2.2), 'root'), 'belly': ((-.05, 0, 1.38), (-.05, 0, 1.10), 'root'),
         'neck1': ((.66, 0, 1.49), (1.04, 0, 1.375), 'chest'), 'neck2': ((1.04, 0, 1.375), (1.31, 0, 1.58), 'neck1'), 'neck3': ((1.31, 0, 1.58), (1.42, 0, 1.95), 'neck2'), 'neck4': ((1.42, 0, 1.95), (1.45, 0, 2.27), 'neck3'),
         'head': ((1.45, 0, 2.30), tuple(W(46, 0, -4)), 'neck4'), 'jaw': (tuple(W(9, 0, -4)), tuple(W(44, 0, -10)), 'head'), 'lid': (tuple(W(EYE[0], 0, EYE[2])), tuple(W(EYE[0] + 6, 0, EYE[2])), 'head'),
         'tail1': ((-.97, 0, 1.57), (-1.08, 0, 1.34), 'hip'), 'tail2': ((-1.08, 0, 1.34), (-1.09, 0, .95), 'tail1')}
for s, k in (('.L', 1), ('.R', -1)):
    m = lambda q: (q[0], q[1] * k, q[2])
    BONES.update({'ear' + s: (m(W(2.6, 4.8, 3.4)), m(W(-1, 9.1, 7.5)), 'head'), 'sh' + s: (m(TOP), m(SHO), 'chest'), 'fu' + s: (m(SHO), m(ELB), 'sh' + s), 'fa' + s: (m(ELB), m(KNE), 'fu' + s), 'fc' + s: (m(KNE), m(FET), 'fa' + s), 'ff' + s: (m(FET), m((.60, .168, .03)), 'fc' + s),
                  'hu' + s: (m(HIP), m(STI), 'hip'), 'ha' + s: (m(STI), m(HOC), 'hu' + s), 'hc' + s: (m(HOC), m(HFT), 'ha' + s), 'hf' + s: (m(HFT), m((-.64, .165, .03)), 'hc' + s)})
NB = list(BONES); assert len(NB) <= 34, len(NB); arm = armature('rig', BONES); IX = {n: i for i, n in enumerate(NB)}


def weights(p):
    """Bone weights for points on the left half, painted by rule: (n, bones)."""
    l, w, h = p.T; w = np.abs(w); x, y, z = hl(p); A = np.zeros((len(p), len(NB))); put = lambda n, v: A.__setitem__((slice(None), IX[n]), v)
    def seg(a, b): d = b - a; t = np.clip((p - a) @ d / (d @ d), 0, 1); return np.linalg.norm(p - a - t[:, None] * d, axis=1)
    def past(j, a, b, r):  # 0 before joint j, 1 after it, along the mean direction of the bones a-j-b
        d = (j - a) / np.linalg.norm(j - a) + (b - j) / np.linalg.norm(b - j); return S(-r, r, (p - j) @ (d / np.linalg.norm(d)))
    # trunk
    fr = S(.02, .52, l); re = S(-.05, -.55, l); base = np.stack([1 - fr - re, fr, re], 1).clip(0, 1); hump = S(1.80, 2.04, h) * S(.50, .20, np.abs(l + .10)) * .95; bel = S(1.42, 1.14, h) * S(.52, .20, np.abs(l + .06)) * .75; T = np.zeros_like(A); T[:, IX['root']], T[:, IX['chest']], T[:, IX['hip']] = (base * (1 - hump - bel)[:, None]).T; T[:, IX['hump']] = hump; T[:, IX['belly']] = bel
    # neck and head
    nk, nt = near([(a, 0, b) for a, b in NECK], p, (0, 2)); q = nt * 6; js = {'neck1': 0.55, 'neck2': 2.0, 'neck3': 3.35, 'neck4': 4.8}; up = [S(c - .75, c + .75, q) for c in js.values()]; isn = S(.60, .95, l + (1.45 - h) * .15) * up[0]; hd = S(-.045, .055, (p[:, 0] - 1.45) * .25 + (p[:, 2] - 2.265) * .97) * (l > 1.2); N = np.zeros_like(A)
    for i, n in enumerate(js): N[:, IX[n]] = (up[i] - (up[i + 1] if i < 3 else 0)).clip(0) * (1 - hd)
    N[:, IX['head']] = hd; N /= N.sum(1)[:, None] + 1e-9; lipz = np.interp(x, [9, 28.5, 31.5, 36, 41, 45, 50], [-4, -6.3, -7.15, -7.95, -8.35, -8.55, -8.9]); wd = np.interp(x, [8, 26, 30, 32], [3.5, 1.6, .5, .12]); jaw = S(wd, -wd, z - lipz) * S(9, 16, x) * hd
    et, ed = ear_t(p); ear = S(.02, .32, et) * (ed < 4) * hd * (h > 2.3); e = eye_d(p); lid = S(4.7, 3.3, e) * S(-.05, .75, z - EYE[2] - (x - EYE[0]) * -.10) * hd * (y > EYE[1]) * .95
    for v, n in ((jaw, 'jaw'), (ear, 'ear.L'), (lid, 'lid')): N *= (1 - v)[:, None]; N[:, IX[n]] += v
    A = T * (1 - isn)[:, None] + N * isn[:, None]
    # tail
    tl = S(.10, .055, seg(np.array([-1.0, 0, 1.56]), np.array([-1.08, 0, 1.34]))) * S(-.97, -1.04, l); tl = np.maximum(tl, (l < -1.045) * (h < 1.45) * (w < .08)); t2 = S(1.42, 1.26, h); A = A * (1 - tl)[:, None]; A[:, IX['tail1']] += tl * (1 - t2); A[:, IX['tail2']] += tl * t2
    # fore leg: shoulder blade and upper arm slide under the skin, the rest is the leg
    f = (l > .1) & (l < .95) & (h < 1.9); low = S(1.04, .96, h) * S(np.interp(h, [.3, .9], [.01, .075]), np.interp(h, [.3, .9], [.04, .115]), w) * f; sh = S(.20, .06, seg(TOP, SHO)) * S(.06, .14, w) * .70 * f; fu = np.maximum(S(.19, .07, seg(SHO, ELB)) * S(.075, .135, w) * .88 * f, S(1.14, 1.02, h) * S(.085, .13, w) * S(.24, .30, l) * f); fu = np.maximum(fu, low); a = past(ELB, SHO, KNE, .07) * S(1.12, 1.0, h); a = np.maximum(a, S(.98, .90, h)); k = past(KNE, ELB, FET, .055); t = past(FET, KNE, np.array([.53, .168, .06]), .035)
    A *= (1 - sh * (1 - fu))[:, None]; A[:, IX['sh.L']] += sh * (1 - fu); A *= (1 - fu)[:, None]; A[:, IX['fu.L']] += fu * (1 - a); A[:, IX['fa.L']] += fu * a * (1 - k); A[:, IX['fc.L']] += fu * a * k * (1 - t); A[:, IX['ff.L']] += fu * a * k * t
    # hind leg
    b = (l < -.30) & (h < 1.75) & (l > -1.04); low = S(1.15, 1.02, h) * S(np.interp(h, [.3, .9], [.01, .05]), np.interp(h, [.3, .9], [.04, .09]), w) * b; hu = S(.25, .10, seg(HIP, STI + np.array([-.03, 0, 0]))) * S(.03, .11, w) * .92 * b; hu = np.maximum(hu, low); a = past(STI, HIP, HOC, .085); k = past(HOC, STI, HFT, .055); t = past(HFT, HOC, np.array([-.70, .165, .06]), .035)
    A *= (1 - hu)[:, None]; A[:, IX['hu.L']] += hu * (1 - a); A[:, IX['ha.L']] += hu * a * (1 - k); A[:, IX['hc.L']] += hu * a * k * (1 - t); A[:, IX['hf.L']] += hu * a * k * t; return A / A.sum(1)[:, None]
def four(A):
    i = np.argsort(-A, axis=1)[:, 4:]; A = A.copy(); np.put_along_axis(A, i, 0, 1); A[A < .012] = 0; return A / A.sum(1)[:, None]
SWAP = [IX[n[:-1] + ('R' if n.endswith('.L') else 'L')] if n[-2:] in ('.L', '.R') else IX[n] for n in NB]


# ---------------------------------------------------------------- parts: arrays first, one mesh at the end
class Part:
    """Vertices (l, w, h), triangles, corner UVs, vertex normals, colour and weights."""
    def __init__(self, v, f, uv, n, c, w): self.v, self.f, self.uv, self.n, self.c, self.w = [np.asarray(a) for a in (v, f, uv, n, c, w)]
    def mirror(self): return Part(self.v * [1, -1, 1], self.f[:, ::-1], self.uv[:, ::-1], self.n * [1, -1, 1], self.c, self.w[:, SWAP])
    def __add__(self, o): return Part(np.vstack([self.v, o.v]), np.vstack([self.f, o.f + len(self.v)]), np.vstack([self.uv, o.uv]), np.vstack([self.n, o.n]), np.vstack([self.c, o.c]), np.vstack([self.w, o.w]))
    def weld(self):
        """Join the two halves along the middle line."""
        mid = np.nonzero(np.abs(self.v[:, 1]) < 1e-6)[0]; key = {}; m = np.arange(len(self.v))
        for i in mid: m[i] = key.setdefault(tuple(np.round(self.v[i], 5)), i)
        for i in mid: j = m[i]; self.n[j, 1] = 0; self.w[j] = (self.w[j] + self.w[j][SWAP]) / 2 if i == j else self.w[j]
        f = m[self.f]; ok = (f[:, 0] != f[:, 1]) & (f[:, 1] != f[:, 2]) & (f[:, 0] != f[:, 2]); f, self.uv = f[ok], self.uv[ok]; used = np.unique(f); r = np.zeros(len(self.v), int); r[used] = np.arange(len(used)); self.f = r[f]; self.v, self.n, self.c, self.w = self.v[used], self.n[used], self.c[used], self.w[used]; return self
def build(name, parts):
    """parts: [(material, Part)] -> one skinned object."""
    ms, a = [], None
    for m, q in parts: ms += [m] * len(q.f); a = q if a is None else a + q
    o = mesh_of(name, a.v, a.f); me = o.data; assert len(me.polygons) == len(a.f); me.uv_layers.new(name='UVMap').data.foreach_set('uv', a.uv.astype(np.float32).ravel()); names = list(dict.fromkeys(ms)); [me.materials.append(MATS[m]) for m in names]; me.polygons.foreach_set('material_index', [names.index(m) for m in ms])
    c = me.color_attributes.new('Col', 'FLOAT_COLOR', 'POINT'); c.data.foreach_set('color', np.concatenate([a.c, np.ones((len(a.c), 1))], 1).astype(np.float32).ravel()); me.color_attributes.active_color = c; me.color_attributes.render_color_index = 0
    nn = a.n / (np.linalg.norm(a.n, axis=1)[:, None] + 1e-9); me.normals_split_custom_set_from_vertices(np.stack([nn[:, 1], -nn[:, 0], nn[:, 2]], 1).tolist()); w = four(a.w)
    for i, n in enumerate(NB):
        g = o.vertex_groups.new(name=n); ids = np.nonzero(w[:, i])[0]
        for j in ids: g.add([int(j)], float(w[j, i]), 'REPLACE')
    o.parent = arm; md = o.modifiers.new('Armature', 'ARMATURE'); md.object = arm; print('PART', name, 'tris', len(a.f), 'verts', len(a.v)); return o


mat('camel', (.70, .54, .36), .95, image=os.path.join(TEX, 'camel_d.png')); mat('eye', (.4, .35, .3), .06, vcol='Col'); CL = os.path.join(TEX, 'cloth.png'); mat('cloth', (.6, .1, .1), .85, image=CL); mat('red', (.62, .05, .05), .85); mat('indigo', (.12, .14, .42), .85); mat('cream', (.86, .80, .68), .8); mat('mirror', (.95, .97, 1), .05, 1); mat('rope', (.62, .50, .34), .9)
z = np.load(os.path.join(TMP, 'low.npz')); LV, LF, LUV, LAB = z['v'], z['f'], z['uv'], z['lab'].astype(int); strip = LAB == 9; RECT = (LUV[strip].reshape(-1, 2).min(0), LUV[strip].reshape(-1, 2).max(0)); q = LV[LF[strip].ravel()]; quv = LUV[strip].reshape(-1, 2)
MLU = np.linalg.lstsq(np.stack([q[:, 0] - 3, q[:, 1], np.ones(len(q))], 1), quv, rcond=None)[0]                     # strip metres -> uv
LF, LUV = LF[~strip], LUV[~strip]; used = np.unique(LF); r = np.zeros(len(LV), int); r[used] = np.arange(len(used)); LV, LF = LV[used].astype(float), r[LF]
hv, hf = load(); HT = BVHTree.FromPolygons([tuple(p) for p in hv.tolist()], [tuple(i for i in f if i >= 0) for f in hf.tolist()]); tmp = mesh_of('t', hv, hf); HN = nrm(tmp); kill(tmp)
from mathutils.kdtree import KDTree
KD = KDTree(len(hv)); [KD.insert(p, i) for i, p in enumerate(hv.tolist())]; KD.balance()
def skin_n(p): return np.array([HN[[i for _, i, _ in KD.find_n(q, 5)]].mean(0) for q in p.tolist()])
LN = skin_n(LV); LN[np.abs(LV[:, 1]) < 1e-6, 1] = 0; WB = weights(LV)


def ao(v, f, dist=.7, n=160, seed=3):
    """Shade from the body on itself: how much sky each point sees, both halves and the ground counted."""
    t = BVHTree.FromPolygons([tuple(q) for q in np.vstack([v, v * [1, -1, 1]]).tolist()] , [tuple(q) for q in np.vstack([f, f[:, ::-1] + len(v)]).tolist()]); r = np.random.default_rng(seed); d = r.normal(size=(n, 3)); d /= np.linalg.norm(d, axis=1)[:, None]; out = np.zeros(len(v))
    for i, (p, m) in enumerate(zip(v, LN if len(v) == len(LN) else skin_n(v))):
        k = d * np.where(d @ m > 0, 1, -1)[:, None]; c = k @ m; hit = np.zeros(n); o = Vector(p + m * .006)
        for j in range(n):
            a = t.ray_cast(o, Vector(k[j]), dist)
            if a[0] is not None: hit[j] = 1 - (a[3] / dist) ** 1.5
            elif k[j][2] < 0: hit[j] = .30 * max(0, 1 - o.z / 1.6) * -k[j][2]
        out[i] = 1 - (hit * c).sum() / c.sum()
    return out
AOF = os.path.join(TMP, 'ao.npz')
if os.path.exists(AOF) and len(np.load(AOF)['a']) == len(LV) and os.path.getmtime(AOF) > os.path.getmtime(os.path.join(TMP, 'low.npz')): LAO = np.load(AOF)['a']
else: LAO = ao(LV, LF); np.savez(AOF, a=LAO)
LAO = np.clip(LAO, 0, 1); shade = lambda a: np.repeat((.24 + .76 * np.clip(a * 1.12, 0, 1) ** 1.25)[:, None], 3, 1); LC = shade(LAO)
KL = KDTree(len(LV)); [KL.insert(p, i) for i, p in enumerate(LV.tolist())]; KL.balance()
def nearest(p): return np.array([KL.find(q)[1] for q in np.asarray(p).tolist()])

# ---- hair that stands off the body: a few hundred leaf-shaped locks on hump, mane, throat, shoulders, jaw, crown and tail
def ribbons(root, d, n, L, wd, col, wt, ao_, r, curl=.35, segs=2, twist=1.0):
    """Each lock is a tapering strip: segs quads and a point. It takes its light from the skin under it."""
    V, F, U, N, Cc, Wt = [], [], [], [], [], []; s = np.cross(n, d)
    for i in range(len(root)):
        a = r.uniform(-1.15, 1.15) * twist; side = s[i] * math.cos(a) + n[i] * math.sin(a); b0 = len(V); u0, v0 = r.uniform(.02, .14), r.uniform(.02, .15 - min(.12, wd[i])); sc = min(1.0, (.34 - u0) / L[i]); up = r.uniform(.10, .32); sw = r.uniform(-.25, .25)
        for j in range(segs + 1):
            t = j / (segs + .9); c = root[i] - n[i] * .004 + d[i] * L[i] * t + n[i] * L[i] * (up * math.sin(t * 1.9) - curl * .3 * t * t) + side * L[i] * sw * t * t + np.array([0, 0, -1]) * L[i] * curl * t * t; q = wd[i] * (.62, 1, .66, .4)[j]
            for e in (-.5, .5): V.append(c + side * q * e); N.append(n[i] + d[i] * .25 + side * e * .5); Cc.append(col[i] * ao_[i] * (.80 + .20 * t)); Wt.append(wt[i])
        c = root[i] + d[i] * L[i] + n[i] * L[i] * (up * math.sin(1.9) - curl * .3) + side * L[i] * sw + np.array([0, 0, -1]) * L[i] * curl; V.append(c); N.append(n[i] + d[i] * .3); Cc.append(col[i] * ao_[i]); Wt.append(wt[i])
        uv = lambda k: np.array([u0 + L[i] * sc * (min(k // 2, segs + 1) / (segs + .9) if k < 2 * segs + 2 else 1), v0 + (wd[i] * ((k % 2)) if k < 2 * segs + 2 else wd[i] * .5), 1]) @ MLU
        for j in range(segs): k = 2 * j; F += [(b0 + k, b0 + k + 1, b0 + k + 3), (b0 + k, b0 + k + 3, b0 + k + 2)]; U += [(uv(k), uv(k + 1), uv(k + 3)), (uv(k), uv(k + 3), uv(k + 2))]
        k = 2 * segs; F.append((b0 + k, b0 + k + 1, b0 + k + 2)); U.append((uv(k), uv(k + 1), uv(k + 2)))
    return Part(V, F, U, N, np.clip(Cc, 0, 1), Wt)
STRIP = lin_rgb(np.array([.80, .66, .49])) * .80
def tufts(seed=11):
    r = np.random.default_rng(seed); a, b, c = LV[LF[:, 0]], LV[LF[:, 1]], LV[LF[:, 2]]; ar = np.linalg.norm(np.cross(b - a, c - a), axis=1) * .5; m = (a + b + c) / 3; l, w, h = m.T; x, y, z = hl(m); nn = LN[LF].mean(1); nk, nt = near([(q, 0, e) for q, e in NECK], m, (0, 2)); cl, ch = np.interp(nt, np.linspace(0, 1, 7), np.array(NECK)[:, 0]), np.interp(nt, np.linspace(0, 1, 7), np.array(NECK)[:, 1]); neck = (l > .82) * (l < 1.52) * (h < 2.27) * (x < 9); parts = []
    spots = [  # name, how many on this half, where (weight), length, width, curl
        ('hump', 63, S(2.07, 2.15, h) * S(.24, .10, np.abs(l + .11)), (.060, .105), .014, .30),
        ('throat', 92, neck * S(.06, .10, (l - cl) * .75 - (h - ch) * .75) * S(.050, .015, w) * S(.80, .95, l), (.045, .170), .015, .55), ('nape', 34, neck * S(.05, .09, (cl - l) * .8 + (h - ch) * .6) * S(.032, .008, w), (.05, .09), .010, .35), ('crown', 11, (h > 2.4) * S(9, 4, x) * S(5, 2.5, y) * S(2, 5, z), (.030, .050), .009, .10),
        ('arm', 26, np.exp(-(((l - .37) / .06) ** 2 + ((h - 1.04) / .13) ** 2)) * (w > .10) * (nn[:, 0] < -.25), (.06, .10), .011, .45), ('brisket', 12, S(1.16, 1.04, h) * (l > .55) * (l < .80) * (w < .09), (.05, .08), .012, .5),
        ('ear', 9, (ear_t(m)[0] > .55) * (ear_t(m)[1] < 4) * (h > 2.38), (.010, .017), .0055, .1), ('tail', 26, (l < -1.055) * S(1.26, 1.10, h), (.13, .23), .018, .35)]
    for nm, k, wgt, (L0, L1), wd, curl in spots:
        pr = ar * wgt; pr = pr / pr.sum(); i = r.choice(len(LF), k, p=pr); u1, u2 = r.random(k), r.random(k); g = u1 + u2 > 1; u1, u2 = np.where(g, 1 - u1, u1), np.where(g, 1 - u2, u2); p = a[i] + (b[i] - a[i]) * u1[:, None] + (c[i] - a[i]) * u2[:, None]; n = nn[i]; d, _, _, C = coat(p, n)
        if nm == 'throat': d = d * .55 + np.array([.15, 0, -.9]); n = n * .7 + np.array([.4, 0, 0])
        if nm == 'hump': d = d * .8 + np.stack([np.zeros(k), n[:, 1] * .5, np.full(k, .30)], 1)
        if nm == 'beard': d = np.tile([-.35, .05, -.9], (k, 1))
        if nm == 'tail': d = np.tile([-.10, 0, -1.0], (k, 1)) + n * .10
        if nm == 'ear': d = d * .6 + n * .5
        if nm == 'crown': d = d * .6 + np.array([-.3, .2, .55])
        n = n / np.linalg.norm(n, axis=1)[:, None]; d = d - n * np.minimum(0, (d * n).sum(1))[:, None]; d /= np.linalg.norm(d, axis=1)[:, None]; j = nearest(p); col = np.clip(lin_rgb(C) * r.uniform(*((.78, 1.30) if nm in ('throat', 'nape', 'beard') else (1.0, 1.5)), (k, 1)) / STRIP, 0, 1); parts.append(ribbons(p, d, n, r.uniform(L0, L1, k), wd * r.uniform(.8, 1.3, k), col, WB[j], shade(np.maximum(LAO[j], .55))[:, 0], r, curl))
    out = parts[0]
    for q in parts[1:]: out = out + q
    return out
def lashes(seed=2):
    """Long, thick, dark: a double row on the upper lid, a short one below."""
    r = np.random.default_rng(seed); V = []; ex, ey, ez = EYE; root, d, n, L, ww = [], [], [], [], []
    for up in (1,):
        K = 21
        for i in range(K):
            t = (i + .5) / K; u = -2.15 + 4.2 * t + r.uniform(-.1, .1); R = EYE_R + .30; top = math.sqrt(max(0, 2.55 ** 2 - (u + .05) ** 2)) - 1.05 - u * .10 if up else 1.95 - math.sqrt(3.35 ** 2 - (u + .05) ** 2) - u * .10; yy = math.sqrt(max(.3, R * R - u * u - top * top)); root.append(W(ex + u, ey + .05 + yy, ez + top + (.10 if up else -.05))); a = W(ex + u * (1.45 if up else 1.2), ey + yy + 1.7, ez + top + (-.35 + .55 * r.random() if up else -1.0)); d.append((a - root[-1]) / np.linalg.norm(a - root[-1])); n.append((W(ex, ey, ez + 1) - W(ex, ey, ez)) / HS); L.append((r.uniform(.019, .027) if up else r.uniform(.010, .015))); ww.append(.0023 if up else .0024)
    root, d, n = np.array(root), np.array(d), np.array(n); k = len(root); w = np.zeros((k, len(NB))); w[:, IX['head']] = 1; w[:, IX['head']] = .05; w[:, IX['lid']] = .95
    q = ribbons(root, d, n, np.array(L), np.array(ww), np.full((k, 3), .035), w, np.ones(k), r, .55, 2, .25); return q
def eyeball(seg=16, ring=7):
    """Dark brown, a wide pupil lying flat, a clear bulge in front."""
    V, C, N, F = [], [], [], []; c = W(*EYE); ax = np.array([.17, .985, .05]); ax /= np.linalg.norm(ax); u = W(1, 0, 0) - W(0, 0, 0); u = u / np.linalg.norm(u); u -= ax * (u @ ax); u /= np.linalg.norm(u); v = np.cross(u, ax); v *= np.sign(v[2]); R = EYE_R * HS
    for i in range(ring + 1):
        t = i / ring * 1.62; rr = R * (1 + .035 * math.exp(-(t / .55) ** 2))
        for j in range(seg):
            a = 2 * pi * j / seg; d = ax * math.cos(t) + (u * math.cos(a) + v * math.sin(a)) * math.sin(t); V.append(c + d * rr); N.append(d); q = math.hypot(math.sin(t) * math.cos(a) / .50, math.sin(t) * math.sin(a) / .27); ir = math.sin(t) / .80
            C.append((.010, .008, .008) if q < 1.02 else np.array([.075, .030, .011]) * (1.2 - .7 * min(1, ir)) if ir < 1 else (.030, .017, .012))
    for i in range(ring):
        for j in range(seg): k = (j + 1) % seg; a, b, e, g = i * seg + j, i * seg + k, (i + 1) * seg + k, (i + 1) * seg + j; F += [(a, g, e), (a, e, b)] if i else [(a, g, e)]
    V, F = np.array(V), np.array(F); tn = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]); g = (tn * np.array(N)[F].mean(1)).sum(1) < 0; F[g] = F[g][:, ::-1]; w = np.zeros((len(V), len(NB))); w[:, IX['head']] = 1; return Part(V, F, np.zeros((len(F), 3, 2)), N, C, w)
half = Part(LV, LF, LUV, LN, LC, WB); body = (half + half.mirror()).weld(); t1, t2 = tufts(11), tufts(23).mirror(); la = lashes(); ey = eyeball()
animal = build('camel_body', [('camel', body), ('camel', t1), ('camel', t2), ('camel', la), ('camel', la.mirror()), ('eye', ey), ('eye', ey.mirror())])

# ---- the far one: same coat, same bones, a twelfth of the cost
z = np.load(os.path.join(TMP, 'far.npz')); FV, FF, FUV = z['v'].astype(float), z['f'], z['uv']; j = nearest(FV); mid = np.abs(FV[:, 1]) < 1e-6; fn = LN[j].copy(); fn[mid, 1] = 0
far = Part(FV, FF, FUV, fn, LC[j], weights(FV)); far = (far + far.mirror()).weld(); dark = LUV[np.argmin(np.linalg.norm(LV[LF].mean(1) - W(EYE[0], EYE[1] + 3.2, EYE[2] + .6), axis=1))].mean(0)
def dot(): c = W(EYE[0], EYE[1] + 1.35, EYE[2]); a = np.array([W(EYE[0] + 2.1 * math.cos(t), EYE[1] + 1.35, EYE[2] + 1.5 * math.sin(t)) for t in lin(0, 2 * pi, 7)[:6]]); v = np.vstack([a, [W(EYE[0], EYE[1] + 2.72, EYE[2])]]); f = np.array([(i, (i + 1) % 6, 6) for i in range(6)]); tn = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]]); f = np.where((tn[:, 1] < 0)[:, None], f[:, ::-1], f); w = np.zeros((7, len(NB))); w[:, IX['head']] = 1; return Part(v, f, np.tile(dark, (6, 3, 1)), np.tile([.1, 1, .1], (7, 1)), np.full((7, 3), .10), w)
def some(q, k, seed):  # a few of the locks, larger, for the outline
    r = np.random.default_rng(seed); n = len(q.f) // 5; g = r.choice(n, k, replace=False); fi = (g[:, None] * 5 + np.arange(5)).ravel(); f = q.f[fi]; used = np.unique(f); m = np.zeros(len(q.v), int); m[used] = np.arange(len(used)); return Part(q.v[used], m[f], q.uv[fi], q.n[used], q.c[used], q.w[used])
farm = build('camel_far', [('camel', far), ('camel', dot()), ('camel', dot().mirror()), ('camel', some(t1, 24, 1)), ('camel', some(t2, 24, 2))])
KIT = os.path.join(HERE, 'camel_kit.py'); kits = []
if os.path.exists(KIT) and 'nokit' not in ARG: exec(compile(open(KIT).read(), KIT, 'exec'))
exec(compile(open(os.path.join(HERE, 'camel_moves.py')).read(), 'camel_moves.py', 'exec'))
nm = [n for n in NB]; print('BONES', len(nm), 'heights: hump skin %.2f, with hair %.2f, head top %.2f, length %.2f' % (LV[np.abs(LV[:, 0] + .1) < .3][:, 2].max(), t1.v[np.abs(t1.v[:, 0] + .1) < .4][:, 2].max(), LV[:, 2].max(), np.ptp(LV[:, 0]))); far_ = [o for o in [farm] + kits if o.name.endswith('_far')]
if 'preview' in ARG:
    b = MATS['camel'].node_tree; N = b.nodes; t = N.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(os.path.join(TEX, 'camel_n.png')); t.image.colorspace_settings.name = 'Non-Color'; k = N.new('ShaderNodeNormalMap'); b.links.new(t.outputs[0], k.inputs['Color']); pb = next(n for n in N if n.type == 'BSDF_PRINCIPLED'); b.links.new(k.outputs[0], pb.inputs['Normal']); pb.inputs['Specular IOR Level'].default_value = .2
    at = N.new('ShaderNodeAttribute'); at.attribute_name = 'Col'; mx = N.new('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.blend_type = 'MULTIPLY'; mx.inputs[0].default_value = 1; im = next(n for n in N if n.type == 'TEX_IMAGE' and n.image.name.startswith('camel_d')); b.links.new(im.outputs[0], mx.inputs[6]); b.links.new(at.outputs[0], mx.inputs[7]); b.links.new(mx.outputs[2], pb.inputs['Base Color'])
    for o in far_: o.hide_render = True
    VIEW = {'side': ((.3, 8.0, 1.35), (.33, 0, 1.22), 55, (1.1, 28)), 'front': ((5.6, 2.6, 1.7), (.4, 0, 1.35), 55, (2.3, 24)), 'head': ((2.9, 1.35, 2.45), (1.62, 0, 2.33), 85, (2.2, 28)), 'headside': ((1.66, 2.4, 2.38), (1.64, 0, 2.31), 95, (1.5, 38)), 'headfront': ((3.4, .5, 2.35), (1.6, 0, 2.32), 110, (2.2, 34)), 'mid': ((1.6, 2.9, 1.9), (.35, 0, 1.45), 50, (1.9, 28)), 'back': ((-4.6, 3.0, 1.9), (0, 0, 1.3), 50, (.2, 25)), 'sit': ((3.4, 5.4, 1.2), (.25, 0, .8), 50, (2.0, 28)), 'legs': ((1.9, 3.2, .7), (.0, 0, .55), 45, (1.9, 28)), 'against': ((3.2, -5.6, 1.4), (.3, 0, 1.25), 55, (2.2, 9))}
    for q in os.environ.get('VIEWS', 'idle:0:side').split(','):
        c, f, k = q.split(':'); show(c, float(f)); cam, tg, ln, sun = VIEW[k]; preview(f"{os.environ.get('SHOTS', TMP)}/c-{c}-{f}-{k}.png", cam, tg, ln, (1120, 840), 32, sun=sun)
if 'export' in ARG:
    for o in far_: o.hide_render = False
    arm.animation_data.action = None; export(os.path.join(OUT, 'camel.glb'), [arm, animal, farm] + kits, anim=True)
