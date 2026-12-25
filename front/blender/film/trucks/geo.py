# Geometry helpers for the film trucks: twisted ropes, wires, welds, bolts, clean normals after cutting.
# Space as in lib.py: l forward, w left/right, h up. (l, w, h) is right handed.
from lib import *
from mathutils.bvhtree import BVHTree
RNG = np.random.default_rng(11)
def nV(a): a = np.asarray(a, float); return np.stack([a[..., 1], -a[..., 0], a[..., 2]], -1)
def mesh(name, V, F, m=None, uv=None, hot=None, smooth=True, sharp=None):
    me = bpy.data.meshes.new(name); me.from_pydata(nV(V).tolist(), [], F if isinstance(F, list) else F.tolist()); o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o)
    if m: me.materials.append(MATS[m] if isinstance(m, str) else m)
    if uv is not None:
        uv = np.asarray(uv, np.float32); vi = np.empty(len(me.loops), np.int32); me.loops.foreach_get('vertex_index', vi); lay = me.uv_layers.new(name='UVMap'); lay.uv.foreach_set('vector', uv[vi].ravel())
    if hot is not None: at = me.attributes.new('hot', 'FLOAT', 'POINT'); at.data.foreach_set('value', np.asarray(hot, np.float32).ravel())
    me.polygons.foreach_set('use_smooth', [bool(smooth)] * len(me.polygons))
    if sharp: me.set_sharp_from_angle(angle=math.radians(sharp))
    return o
def quads(nu, nv, closed=False):
    i = np.arange(nu - 1)[:, None]; j = np.arange(nv if closed else nv - 1)[None]; k = (j + 1) % nv
    a, b, c, d = i * nv + j, i * nv + k, (i + 1) * nv + k, (i + 1) * nv + j; return np.stack(np.broadcast_arrays(a, b, c, d), -1).reshape(-1, 4)
def sheet(name, fn, us, vs, m=None, uvf=None, flip=False, hot=None):
    """Vectorised patch. fn(U, V) gives (l, w, h) arrays."""
    U, W = np.meshgrid(np.asarray(us, float), np.asarray(vs, float), indexing='ij'); q = np.stack([np.broadcast_to(np.asarray(x, float), U.shape) for x in fn(U, W)], -1).reshape(-1, 3); F = quads(len(us), len(vs)); F = F[:, ::-1] if flip else F
    uv = np.stack([np.broadcast_to(x, U.shape) for x in uvf(U, W)], -1).reshape(-1, 2) if uvf else np.stack([U, W], -1).reshape(-1, 2)
    return mesh(name, q, F, m, uv, None if hot is None else np.broadcast_to(hot(U, W), U.shape))
def thick(o, t, off=-1): return mod(o, 'SOLIDIFY', thickness=t, offset=off, use_even_offset=False)
def smoothpath(p, n=0, closed=False):
    p = np.asarray(p, float)
    for _ in range(n):
        a, b = (p, np.roll(p, -1, 0)) if closed else (p[:-1], p[1:]); q = np.stack([a * .75 + b * .25, a * .25 + b * .75], 1).reshape(-1, 3); p = q if closed else np.concatenate([p[:1], q, p[-1:]])
    return p
def even(p, step, closed=False):
    p = np.asarray(p, float); p = np.concatenate([p, p[:1]]) if closed else p; d = np.linalg.norm(np.diff(p, axis=0), axis=1); s = np.concatenate([[0], np.cumsum(d)]); n = max(2, int(round(s[-1] / step)) + 1); t = np.linspace(0, s[-1], n); q = np.stack([np.interp(t, s, p[:, k]) for k in range(3)], 1); return (q[:-1], t[:-1], s[-1]) if closed else (q, t, s[-1])
def frames(p, closed=False):
    t = (np.roll(p, -1, 0) - np.roll(p, 1, 0)) if closed else np.gradient(p, axis=0); t /= np.linalg.norm(t, axis=1, keepdims=True) + 1e-12; a = np.zeros_like(p); u = np.array([0, 0, 1.]) if abs(t[0, 2]) < .9 else np.array([1., 0, 0])
    for i in range(len(p)): u = u - t[i] * (u @ t[i]); u /= np.linalg.norm(u) + 1e-12; a[i] = u
    return t, a, np.cross(t, a)
def wire(name, pts, r, m, seg=12, step=None, smooth=0, rad=None, closed=False, cap=True, hot=None, uvs=None, flat=1.):
    """A pipe with a uv of (metres along, turn). rad(s, th) scales the radius: ropes, welds, hoses."""
    p = smoothpath(pts, smooth, closed)
    if step: p, s, L = even(p, step, closed)
    else: d = np.linalg.norm(np.diff(p, axis=0), axis=1); s = np.concatenate([[0], np.cumsum(d)]); L = s[-1]
    t, a, b = frames(p, closed); th = np.arange(seg) / seg * 2 * pi; S, H = np.meshgrid(s, th, indexing='ij'); R = r * (rad(S, H) if rad else np.ones_like(S))
    V = p[:, None] + (R * np.cos(H))[..., None] * a[:, None] + (R * np.sin(H) * flat)[..., None] * b[:, None]; n = len(p); F = quads(n + (1 if closed else 0), seg, True)
    if closed: F = F % (n * seg)
    F = F.tolist(); uv = np.stack([S if uvs is None else np.full_like(S, uvs), H / (2 * pi)], -1).reshape(-1, 2)
    if cap and not closed: F += [tuple(range(seg - 1, -1, -1)), tuple((n - 1) * seg + j for j in range(seg))]
    return mesh(name, V.reshape(-1, 3), F, m, uv, None if hot is None else np.full(n * seg, hot), sharp=50)
def rope(pts, r=.007, m='rope', smooth=1, twist=None, closed=False, lay=3, seg=9):
    tw = twist or 1 / (r * 8.5); return wire('rope', pts, r, m, seg, r * .80, smooth, lambda s, h: .80 + .24 * np.abs(np.cos(lay / 2 * (h - 2 * pi * s * tw))) ** .8, closed)
def weld(pts, r=.005, closed=False, smooth=0, m='weld'): return wire('weld', pts, r, m, 7, r * .40, smooth, lambda s, h: .82 + .26 * np.abs(np.sin(pi * s / (r * 1.25))) ** .6, closed)
def ringpts(c, r, axis, n=40, r2=None):
    a = np.arange(n) / n * 2 * pi; x, y = r * np.cos(a), (r2 or r) * np.sin(a); z = 0 * a; q = {'l': (z, x, y), 'w': (x, z, y), 'h': (x, y, z)}[axis]; return np.stack(q, 1) + np.asarray(c, float)
def fillet(prof, r=.001, n=3):  # round the corners of an open 2D line
    p = [np.array(q, float) for q in prof]; out = [tuple(p[0])]
    for a, b, c in zip(p, p[1:], p[2:]):
        u, v = a - b, c - b; lu, lv = np.linalg.norm(u) + 1e-9, np.linalg.norm(v) + 1e-9
        if abs(np.cross(np.append(u / lu, 0), np.append(v / lv, 0))[2]) < .15: out.append(tuple(b)); continue
        d = min(r * 1.6, lu * .45, lv * .45); s, e = b + u / lu * d, b + v / lv * d
        for k in range(n + 1): t = k / n; out.append(tuple((1 - t) ** 2 * s + 2 * t * (1 - t) * b + t * t * e))
    return out + [tuple(p[-1])]
def turn(name, prof, axis, at, seg, m, r=.0012, n=3, cap=False, sharp=38, hot=None):
    o = lathe(name, fillet(prof, r, n) if r else prof, axis, at, seg, m, cap)
    o.data.set_sharp_from_angle(angle=math.radians(sharp))
    if hot is not None: at_ = o.data.attributes.new('hot', 'FLOAT', 'POINT'); at_.data.foreach_set('value', np.full(len(o.data.vertices), hot, np.float32))
    return o
def tilt(o, at, l=0, w=0, h=0):  # turn a finished part about a point, radians about l, w, h
    M = Matrix.Translation(P(*at)); o.data.transform(M @ Matrix.Rotation(h, 4, 'Z') @ Matrix.Rotation(w, 4, 'X') @ Matrix.Rotation(-l, 4, 'Y') @ M.inverted()); return o
def move(o, l, w, h): o.data.transform(Matrix.Translation(P(l, w, h))); return o
# ---- stamped small parts ------------------------------------------------------------------------------
def stackup(loops, cap0=False, cap1=True):
    n = len(loops[0]); V = np.concatenate([np.asarray(q, float) for q in loops]); F = quads(len(loops), n, True).tolist()
    if cap0: F.append(list(range(n - 1, -1, -1)))
    if cap1: F.append([(len(loops) - 1) * n + j for j in range(n)])
    return V, F
def circ(r, z, n=18, hexr=0.): a = np.arange(n) / n * 2 * pi; k = r if not hexr else r * (math.cos(pi / 6) / np.cos((a + pi / 6) % (pi / 3) - pi / 6)) * hexr + r * (1 - hexr); return np.stack([k * np.cos(a), k * np.sin(a), np.full(n, z)], 1)
def merge(*ts):
    V, F, k = [], [], 0
    for v, f in ts: V.append(v); F += [[i + k for i in q] for q in f]; k += len(v)
    return np.concatenate(V), F
HEX = merge(stackup([circ(1.75, 0), circ(1.75, .16), circ(1.66, .24), circ(1.0, .25)], cap1=False), stackup([circ(1.12, .2, 18, 1), circ(1.12, .98, 18, 1), circ(1.02, 1.1, 18, .7), circ(.86, 1.14), circ(.80, 1.10)]))
BTN = stackup([circ(1.35, 0), circ(1.35, .12), circ(1.30, .20), circ(1.05, .22), circ(1.0, .35), circ(.92, .55), circ(.74, .70), circ(.56, .74, 18, 1), circ(.52, .70, 18, 1), circ(.50, .30, 18, 1)])
RIV = stackup([circ(1., 0, 14), circ(.98, .2, 14), circ(.8, .5, 14), circ(.45, .7, 14)])
def look(pos, nrm, s, spin=0.):
    n = np.asarray(nrm, float); n = n / np.linalg.norm(n); a = np.cross([0, 0, 1.] if abs(n[2]) < .9 else [1., 0, 0], n); a /= np.linalg.norm(a); b = np.cross(n, a); c, d = math.cos(spin), math.sin(spin); return np.stack([(a * c + b * d) * s, (b * c - a * d) * s, n * s], 1), np.asarray(pos, float)
def stamp(name, tpl, places, m, hot=None, sharp=30):
    """places: (pos, normal, size) in l, w, h."""
    V, F = tpl; VV, FF = [], []
    for i, q in enumerate(places): M, p = look(*q[:3], q[3] if len(q) > 3 else RNG.uniform(0, 6)); VV.append(V @ M.T + p); k = i * len(V); FF += [[j + k for j in f] for f in F]
    return mesh(name, np.concatenate(VV), FF, m, sharp=sharp, hot=None if hot is None else np.full(len(V) * len(places), hot))
def bolts(places, m='bolt', kind=HEX): return stamp('bolts', kind, places, m)
def slab(l, w, h, m, b=.004, seg=3, at=None, rot=None): o = box('slab', l, w, h, m, b, seg, rot, at); o.data.set_sharp_from_angle(angle=math.radians(30)) if b < .012 else None; return o
def plate(poly, axis, lo, hi, m, b=.002, r=0): o = prism('plate', rounded(poly, r, 6) if r else poly, axis, lo, hi, m); return soft(o, 30, b, 2)
# ---- clean normals ------------------------------------------------------------------------------------
def skin(o, ref, tol=.0007, inside=None, deep=.012, kill_ref=True):
    """After cutting and bevelling, take shading normals back from the uncut surface, so reflections run true. Faces deep inside get another material."""
    rm = ref.data; rv = [v.co.copy() for v in rm.vertices]; rp = [tuple(p.vertices) for p in rm.polygons]; rn = [v.normal.copy() for v in rm.vertices]; T = BVHTree.FromPolygons(rv, rp); me = o.data; N = {}; D = {}
    for v in me.vertices:
        c, n, i, d = T.find_nearest(v.co); D[v.index] = d
        if d < tol: ids = rp[i]; w = [1 / ((rv[k] - v.co).length + 1e-7) ** 2 for k in ids]; q = Vector(); [q.__iadd__(rn[k] * a) for k, a in zip(ids, w)]; N[v.index] = q.normalized()
    cn = [c.vector.copy() for c in me.corner_normals]; out = []
    for p in me.polygons:
        for li in p.loop_indices: n = N.get(me.loops[li].vertex_index); out.append(n if n is not None and p.normal.dot(n) > .62 else cn[li])
    if inside:
        me.materials.append(MATS[inside]); k = len(me.materials) - 1
        for p in me.polygons:
            if min(D[v] for v in p.vertices) > deep: p.material_index = k
    me.normals_split_custom_set([tuple(n) for n in out])
    if kill_ref: kill(ref)
    return o
def spline(tab):  # natural cubic spline through a table, as a fast lookup
    x, y = np.array(tab, float).T; n = len(x); h = np.diff(x); A = np.eye(n); r = np.zeros(n)
    for i in range(1, n - 1): A[i, i - 1:i + 2] = h[i - 1], 2 * (h[i - 1] + h[i]), h[i]; r[i] = 6 * ((y[i + 1] - y[i]) / h[i] - (y[i] - y[i - 1]) / h[i - 1])
    M = np.linalg.solve(A, r); X = np.linspace(x[0], x[-1], 3000); i = np.clip(np.searchsorted(x, X) - 1, 0, n - 2); a, b = x[i + 1] - X, X - x[i]; Y = (M[i] * a ** 3 + M[i + 1] * b ** 3) / (6 * h[i]) + (y[i] / h[i] - M[i] * h[i] / 6) * a + (y[i + 1] / h[i] - M[i + 1] * h[i] / 6) * b; return lambda q: np.interp(q, X, Y)
def vnoise(x, y, f=1., seed=0):  # smooth value noise for folds and dents
    g = np.random.default_rng(int(abs(seed) * 10)).random((64, 64)); x, y = np.asarray(x) * f, np.asarray(y) * f; i, j = np.floor(x).astype(int), np.floor(y).astype(int); a, b = x - i, y - j; a, b = a * a * a * (a * (a * 6 - 15) + 10), b * b * b * (b * (b * 6 - 15) + 10); q = lambda m, n: g[m % 64, n % 64]
    return (q(i, j) * (1 - a) * (1 - b) + q(i + 1, j) * a * (1 - b) + q(i, j + 1) * (1 - a) * b + q(i + 1, j + 1) * a * b) * 2 - 1
def lerp(a, b, t): return a + (b - a) * t
def sm(a, b, x): t = np.clip((np.asarray(x, float) - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)
