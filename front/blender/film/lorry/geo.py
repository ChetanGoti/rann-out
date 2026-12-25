# Shape helpers for the film lorry. Model space: l = forward, w = left, h = up (metres). Blender: x = w, y = -l, z = h.
import bpy, bmesh, math
import numpy as np
from mathutils import Vector, Matrix, kdtree
from mathutils.bvhtree import BVHTree
pi = math.pi; MAT = {}; PARTS = []; INST = []; HOLD = [None]
def P(l, w, h): return Vector((w, -l, h))
def T(l, w, h): return Matrix.Translation(P(l, w, h))
def lin(a, b, n): return [a + (b - a) * i / (n - 1) for i in range(n)]
def lerp(a, b, t): return a + (b - a) * t
def sm(a, b, x): t = max(0, min(1, (x - a) / (b - a))); return t * t * (3 - 2 * t)
def srgb(c): return tuple(x / 12.92 if x <= .04045 else ((x + .055) / 1.055) ** 2.4 for x in c)
def interp(tab, x):
    for (a, p), (b, q) in zip(tab, tab[1:]):
        if x <= b: return lerp(p, q, max(0, min(1, (x - a) / (b - a))))
    return tab[-1][1]
def spl(p, n=8, closed=False):
    p = [np.array(q, float) for q in p]; m = len(p); out = []
    for i in range(m if closed else m - 1):
        q = [p[(i + k) % m] if closed else p[max(0, min(m - 1, i + k))] for k in (-1, 0, 1, 2)]
        for t in np.arange(n) / n: out.append(tuple(.5 * (2 * q[1] + (q[2] - q[0]) * t + (2 * q[0] - 5 * q[1] + 4 * q[2] - q[3]) * t * t + (3 * q[1] - q[0] - 3 * q[2] + q[3]) * t ** 3)))
    if not closed: out.append(tuple(p[-1]))
    return out


def fattr(o, n, vals=None, default=.05):
    a = o.data.attributes.get(n) or o.data.attributes.new(n, 'FLOAT', 'POINT'); a.data.foreach_set('value', np.full(len(o.data.vertices), default, np.float32) if vals is None else np.asarray(vals, np.float32)); return o
def tint(o, c):
    a = o.data.color_attributes.get('tint') or o.data.color_attributes.new('tint', 'FLOAT_COLOR', 'POINT'); n = len(o.data.vertices); v = np.ones((n, 4), np.float32); v[:, :3] = np.asarray(srgb(c)); a.data.foreach_set('color', v.ravel()); return o
SEED = [0]
def met(o, along=None):
    """Box-mapped metres; x runs along the grain."""
    me = o.data; SEED[0] += 1; r = np.random.default_rng(SEED[0]).random(2) * 7; nl = len(me.loops); co = np.empty(len(me.vertices) * 3); me.vertices.foreach_get('co', co); co = co.reshape(-1, 3); L = np.stack([-co[:, 1], co[:, 0], co[:, 2]], 1); vi = np.empty(nl, int); me.loops.foreach_get('vertex_index', vi); no = np.empty(len(me.polygons) * 3); me.polygons.foreach_get('normal', no); no = np.abs(no.reshape(-1, 3))[:, [1, 0, 2]]; tot = np.empty(len(me.polygons), int); me.polygons.foreach_get('loop_total', tot); ax = np.repeat(no.argmax(1), tot)
    if along is None: along = int(np.ptp(L, 0).argmax())
    b0, b1, b2 = [(k != along) for k in range(3)]; first = np.where(ax == along, (along + 1) % 3, along); second = 3 - ax - first; Lv = L[vi]; i = np.arange(nl); uv = np.stack([Lv[i, first] + r[0], Lv[i, second] + r[1] + ax * .37], 1); lay = me.uv_layers.get('MET') or me.uv_layers.new(name='MET'); lay.data.foreach_set('uv', uv.astype(np.float32).ravel()); return o
def fin(o, mat='enamel', c=(1, 1, 1), along=None, ang=35, ed=None, smooth=True, keep=True):
    """Finish a part: material, colour, edge attribute, metric map, crisp edges. keep: it goes on the lorry."""
    me = o.data; me.materials.clear(); me.materials.append(MAT[mat]); tint(o, c)
    if ed is not None or 'ed' not in me.attributes: fattr(o, 'ed', ed)
    if 'rad' not in me.attributes: fattr(o, 'rad', None, .5)
    if 'lu' not in me.attributes: fattr(o, 'lu', None, 0.)
    if 'MET' not in me.uv_layers: met(o, along)
    if 'ART' not in me.uv_layers: me.uv_layers.new(name='ART')
    if smooth: me.polygons.foreach_set('use_smooth', [True] * len(me.polygons)); me.set_sharp_from_angle(angle=math.radians(ang))
    if keep: (HOLD[0] if HOLD[0] is not None else PARTS).append(o)
    return o
class hold:
    """with hold() as q: parts made inside go to q and not on the lorry."""
    def __enter__(s): s.old = HOLD[0]; HOLD[0] = []; return HOLD[0]
    def __exit__(s, *a): HOLD[0] = s.old
def obj(verts, faces, name='p'):
    me = bpy.data.meshes.new(name); me.from_pydata([tuple(v) for v in verts], [], faces); o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o); return o
def kill(o):
    me = o.data; bpy.data.objects.remove(o)
    if me and me.users == 0: bpy.data.meshes.remove(me)
def dup(o, m=None):
    c = o.copy(); c.data = o.data.copy(); bpy.context.scene.collection.objects.link(c)
    if m is not None: c.data.transform(m)
    return c
def fixn(o):
    bm = bmesh.new(); bm.from_mesh(o.data); bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-6); bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    if all(e.is_manifold for e in bm.edges) and bm.calc_volume(signed=True) < 0: bmesh.ops.reverse_faces(bm, faces=bm.faces)
    bm.to_mesh(o.data); bm.free(); return o
def mod(o, kind, **kw):
    md = o.modifiers.new(kind, kind); [setattr(md, k, v) for k, v in kw.items()]; dg = bpy.context.evaluated_depsgraph_get(); dg.update(); me = bpy.data.meshes.new_from_object(o.evaluated_get(dg), preserve_all_data_layers=True, depsgraph=dg); old = o.data; o.modifiers.clear(); o.data = me; bpy.data.meshes.remove(old) if old.users == 0 else None; return o
def cut(o, cs, op='DIFFERENCE'):
    for c in cs if isinstance(cs, (list, tuple)) else [cs]: mod(o, 'BOOLEAN', object=c, operation=op, solver='EXACT'); kill(c)
    return o
def edkd(o, ang=28, cap=.03, step=.008):
    """Distance from every vertex to the nearest sharp edge, for worn edges on dense curved shells."""
    bm = bmesh.new(); bm.from_mesh(o.data); a = math.radians(ang); pts = []
    for e in bm.edges:
        if len(e.link_faces) != 2 or e.calc_face_angle(0) > a: p, q = e.verts[0].co, e.verts[1].co; n = max(1, int((q - p).length / step)); pts += [p.lerp(q, i / n) for i in range(n + 1)]
    bm.free(); n = len(o.data.vertices)
    if not pts: return fattr(o, 'ed', None)
    kd = kdtree.KDTree(len(pts)); [kd.insert(p, i) for i, p in enumerate(pts)]; kd.balance(); return fattr(o, 'ed', [min(cap, kd.find(v.co)[2]) for v in o.data.vertices])


# ---------------------------------------------------------------- solids
def block(l, w, h, mat='enamel', c=(1, 1, 1), bev=.004, seg=2, along=None, wear=.022, rot=None, at=None, keep=True, m=None):
    """A bevelled block with a support loop on each face, so wear stays at its edges. l, w, h: (from, to); or sizes with at."""
    if at is not None: l, w, h = [(-x / 2, x / 2) for x in (l, w, h)]
    l, w, h = [tuple(sorted(x)) for x in (l, w, h)]; sz = [x[1] - x[0] for x in (l, w, h)]; al = along if along is not None else int(np.argmax(sz)); bm = bmesh.new(); v = [bm.verts.new(P(a, b, d)) for a in l for b in w for d in h]; [bm.faces.new([v[i] for i in f]) for f in ((0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3))]; bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bev = min(bev, min(sz) * .3); lay = bm.verts.layers.float.new('ed')
    big = list(bm.faces)
    if bev > 0: r = bmesh.ops.bevel(bm, geom=list(bm.edges), offset=bev, segments=seg, profile=.5, affect='EDGES'); big = sorted(bm.faces, key=lambda f: -f.calc_area())[:6]
    for f in big:
        t = min(wear, .42 * min((e.calc_length() for e in f.edges))); old = set(f.verts); q = bmesh.ops.inset_individual(bm, faces=[f], thickness=t, use_even_offset=True)
        for x in f.verts: x[lay] = t
    me = bpy.data.meshes.new('b'); bm.to_mesh(me); bm.free(); o = bpy.data.objects.new('b', me); bpy.context.scene.collection.objects.link(o); met(o, al)
    if rot is not None: me.transform(Matrix.Rotation(rot[1], 4, 'X') @ Matrix.Rotation(-rot[0], 4, 'Y') @ Matrix.Rotation(rot[2], 4, 'Z'))
    if at is not None: me.transform(T(*at))
    if m is not None: me.transform(m)
    return fin(o, mat, c, keep=keep)
def rsec(w, h, r=.004, seg=3):
    """Rounded rectangle section with support points: [(across, up)], [edge distance]."""
    r = min(r, .45 * w, .45 * h); a, b = w / 2, h / 2; p, e = [], []
    for cx, cy, a0 in ((a - r, b - r, 0), (-a + r, b - r, pi / 2), (-a + r, -b + r, pi), (a - r, -b + r, 3 * pi / 2)):
        for i in range(seg + 1): t = a0 + i / seg * pi / 2; p.append((cx + r * math.cos(t), cy + r * math.sin(t))); e.append(0.)
        ln = (2 * (a - r) if a0 in (0, pi) else 2 * (b - r)); d = (-1, 0) if a0 == 0 else (0, -1) if a0 == pi / 2 else (1, 0) if a0 == pi else (0, 1); s = p[-1]; k = min(.012, ln * .3)
        if ln > .004: [(p.append((s[0] + d[0] * x, s[1] + d[1] * x)), e.append(min(x, ln - x))) for x in (k, ln / 2, ln - k)]
    return p, e
def loft(loops, mat='enamel', c=(1, 1, 1), cap=True, closed=True, ed=None, along=None, ang=35, keep=True, fix=True, ring=False):
    """Skin a list of equal loops of Vectors. ed: edge distance per point of a loop. ring: joins the last loop to the first."""
    n = len(loops[0]); m = len(loops); f = [(i * n + j, i * n + (j + 1) % n, ((i + 1) % m) * n + (j + 1) % n, ((i + 1) % m) * n + j) for i in range(m if ring else m - 1) for j in range(n if closed else n - 1)]
    if cap and closed and not ring: f += [tuple(range(n - 1, -1, -1)), tuple((m - 1) * n + j for j in range(n))]
    o = obj([p for lp in loops for p in lp], f)
    if ed is not None: fattr(o, 'ed', list(ed) * m)
    if fix: bm = bmesh.new(); bm.from_mesh(o.data); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(o.data); bm.free()
    return fin(o, mat, c, along, ang, keep=keep)
def frames(pts, up=(0, 0, 1), closed=False):
    p = [Vector(q) for q in pts]; n = len(p); u = Vector(up); out = []
    for i, c in enumerate(p):
        d = (p[(i + 1) % n] - p[i - 1]) if closed else (p[min(i + 1, n - 1)] - p[max(i - 1, 0)]); d.normalize(); s = d.cross(u)
        if s.length < 1e-4: s = d.cross(Vector((1, 0, 0)) if abs(d.x) < .9 else Vector((0, 1, 0)))
        s.normalize(); u = s.cross(d).normalized(); out.append((c, d, s, u))
    return out
def sweep(pts, sec, mat='enamel', c=(1, 1, 1), up=(0, 0, 1), closed=False, along=None, keep=True, cap=True, fixed=False):
    """Run a section (from rsec) along points (l, w, h). fixed: keep `up` steady instead of carrying it along."""
    s_, e = sec if isinstance(sec, tuple) else (sec, None); L = []
    for c_, d, s, u in frames(pts, up, closed):
        if fixed: s = d.cross(Vector(up)).normalized(); u = s.cross(d).normalized()
        L.append([P(*(c_ + s * a + u * b)) for a, b in s_])
    return loft(L, mat, c, cap, ed=e, along=along, keep=keep, ring=closed)
def tube(pts, r, mat='steel', c=(1, 1, 1), seg=14, cs=0, taper=None, cap=True, closed=False, keep=True, along=None):
    p = spl(pts, cs, closed) if cs else pts; L = []; fr = frames(p, (0, 0, 1), closed); n = len(fr)
    for i, (c_, d, s, u) in enumerate(fr): rr = r * (taper(i / (n - 1)) if taper else 1); L.append([P(*(c_ + (s * math.cos(2 * pi * k / seg) + u * math.sin(2 * pi * k / seg)) * rr)) for k in range(seg)])
    return loft(L, mat, c, cap, along=along, keep=keep, ring=closed, fix=False)
def lathe(prof, axis='l', at=(0, 0, 0), seg=96, mat='chrome', c=(1, 1, 1), keep=True, ang=40, rad=None, ed=None, cap=False, m=None):
    """Spin (radius, offset). rad: scale for the 'rad' attribute (1/R for lenses, 1 for metres)."""
    L, R = [], []
    for r, d in prof:
        for i in range(seg):
            a = 2 * pi * i / seg; x, y = r * math.cos(a), r * math.sin(a); L.append(P(at[0] + d, at[1] + x, at[2] + y) if axis == 'l' else P(at[0] + x, at[1] + d, at[2] + y) if axis == 'w' else P(at[0] + x, at[1] + y, at[2] + d)); R.append(r)
    n = seg; f = [(i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j) for i in range(len(prof) - 1) for j in range(n)]
    if cap: f += [tuple(range(n - 1, -1, -1)), tuple((len(prof) - 1) * n + j for j in range(n))]
    o = obj(L, f); 
    if rad: fattr(o, 'rad', np.array(R) * rad); fattr(o, 'lu', [v.co.x - at[1] for v in o.data.vertices])
    if ed is not None: fattr(o, 'ed', np.repeat(ed, n))
    if m is not None: o.data.transform(m)
    return fin(o, mat, c, ang=ang, keep=keep)
def curve(prof, n=5): return spl(prof, n)
def rounded(poly, r, seg=5):
    out, n = [], len(poly)
    for i in range(n):
        p0, p1, p2 = [np.array(poly[k % n], float) for k in (i - 1, i, i + 1)]; rr = r[i] if isinstance(r, (list, tuple)) else r; a, b = p0 - p1, p2 - p1; la, lb = np.linalg.norm(a), np.linalg.norm(b); a, b = a / la, b / lb; t = min(rr / math.tan(math.acos(max(-1, min(1, float(a @ b)))) / 2), la * .48, lb * .48); s, e = p1 + a * t, p1 + b * t
        for k in range(seg + 1): u = k / seg; out.append(tuple((1 - u) ** 2 * s + 2 * u * (1 - u) * p1 + u * u * e))
    return out
def offset(poly, d):
    n = len(poly); area = sum(poly[i][0] * poly[(i + 1) % n][1] - poly[(i + 1) % n][0] * poly[i][1] for i in range(n)); s = 1 if area > 0 else -1; out = []
    for i in range(n):
        p0, p1, p2 = [np.array(poly[k % n], float) for k in (i - 1, i, i + 1)]; e1, e2 = p1 - p0, p2 - p1; n1 = np.array([e1[1], -e1[0]]) / (np.linalg.norm(e1) + 1e-9) * s; n2 = np.array([e2[1], -e2[0]]) / (np.linalg.norm(e2) + 1e-9) * s; k = n1 + n2; k = k / (k @ k + 1e-9) * 2
        if np.linalg.norm(k) > 3: k = k / np.linalg.norm(k) * 3
        out.append(tuple(p1 + k * d))
    return out
def dense(a, b, mx=.05):
    """Split the long sides of two matching outlines the same way."""
    x, y, n = [], [], len(a)
    for i in range(n):
        p, q, r, s = [np.array(z, float) for z in (a[i], a[(i + 1) % n], b[i], b[(i + 1) % n])]; k = max(1, int(np.linalg.norm(q - p) / mx))
        for j in range(k): x.append(tuple(p + (q - p) * j / k)); y.append(tuple(r + (s - r) * j / k))
    return x, y
def ringframe(outer, inner, fn, d0, d1, mat='wood', c=(1, 1, 1), back=-.03, r=.006, mx=.05, along=None, keep=True):
    """A raised frame between two outlines with rounded shoulders; fn(a, b, depth) -> (l, w, h)."""
    a, b = dense(outer, inner, mx); w = float(np.median([math.dist(p, q) for p, q in zip(a, b)])); k = min(.3, r / w); S = [(0, d0), (0, d1 - r), (k * .3, d1 - r * .3), (k, d1), (.5, d1), (1 - k, d1), (1 - k * .3, d1 - r * .3), (1, d1 - r), (1, back)]; E = [.02, 0, 0, 0, w / 2, 0, 0, 0, .02]
    L = [[P(*fn(lerp(p[0], q[0], t), lerp(p[1], q[1], t), d)) for (t, d) in S] for p, q in zip(a, b)]; return loft(L, mat, c, cap=False, closed=False, ed=E, ring=True, along=along, keep=keep)
def prism(poly, axis, lo, hi):
    q = (lambda a, b, d: P(a, d, b)) if axis == 'w' else (lambda a, b, d: P(d, a, b)) if axis == 'l' else (lambda a, b, d: P(a, b, d)); n = len(poly); return fixn(obj([q(a, b, lo) for a, b in poly] + [q(a, b, hi) for a, b in poly], [tuple(range(n)), tuple(range(2 * n - 1, n - 1, -1))] + [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)]))
def slab(outer, holes, m, th=.004, bev=.0008, mat='steel', c=(1, 1, 1), keep=True, res=1, wear=False):
    """A flat plate with real holes. Outlines are 2D; m puts the plate (x, y, face at z = 0, body behind) in place."""
    cu = bpy.data.curves.new('c', 'CURVE'); cu.dimensions = '2D'; cu.fill_mode = 'BOTH'; cu.extrude = max(1e-5, th / 2 - bev); cu.bevel_depth = bev; cu.bevel_resolution = res; cu.offset = -bev
    for poly in [outer] + list(holes): s = cu.splines.new('POLY'); s.points.add(len(poly) - 1); s.use_cyclic_u = True; [setattr(p, 'co', (x, y, 0, 1)) for p, (x, y) in zip(s.points, poly)]
    o = bpy.data.objects.new('c', cu); bpy.context.scene.collection.objects.link(o); dg = bpy.context.evaluated_depsgraph_get(); dg.update(); me = bpy.data.meshes.new_from_object(o.evaluated_get(dg)); bpy.data.objects.remove(o); bpy.data.curves.remove(cu); me.transform(m @ Matrix.Translation((0, 0, -th / 2))); [me.uv_layers.remove(u) for u in list(me.uv_layers)]; q = bpy.data.objects.new('s', me); bpy.context.scene.collection.objects.link(q); return fin(q, mat, c, keep=keep)
def ring2(r, n=48, c=(0, 0), a0=0): return [(c[0] + r * math.cos(a0 + 2 * pi * i / n), c[1] + r * math.sin(a0 + 2 * pi * i / n)) for i in range(n)]
FACE = lambda l, w, h, yaw=0: T(l, w, h) @ Matrix.Rotation(yaw, 4, 'Z') @ Matrix.Rotation(pi / 2, 4, 'X')   # plate plane looks along +l at yaw 0; plate x = w
def patch(fn, us, vs, mat='enamel', c=(1, 1, 1), art=None, keep=True, off=None, ang=35, swap=False, sup=.018):
    """A sheet: fn(u, v) -> (l, w, h), u and v in metres; art(u, v) -> 0..1 in the painting."""
    def add(q, s=sup):
        a, b = q[0], q[-1]; d = abs(b - a); x = sorted(set([round(z, 6) for z in q] + ([round(a + (b - a) * k / d, 6) for k in (s, d - s)] if d > 4 * s else [])), reverse=b < a); return x
    if sup: us, vs = add(us), add(vs)
    nu, nv = len(us), len(vs); SEED[0] += 1; r = np.random.default_rng(SEED[0]).random(2) * 7 if off is None else off; o = obj([P(*fn(u, v)) for u in us for v in vs], [(i * nv + j, i * nv + j + 1, (i + 1) * nv + j + 1, (i + 1) * nv + j) for i in range(nu - 1) for j in range(nv - 1)]); vi = np.empty(len(o.data.loops), int); o.data.loops.foreach_get('vertex_index', vi); UV = np.array([((v, u) if swap else (u, v)) for u in us for v in vs], np.float32) + r; o.data.uv_layers.new(name='MET').data.foreach_set('uv', UV[vi].astype(np.float32).ravel())
    if art: A = np.array([art(u, v) for u in us for v in vs], np.float32); o.data.uv_layers.new(name='ART').data.foreach_set('uv', A[vi].ravel())
    ed = [max(0., min(abs(u - us[0]), abs(u - us[-1]), abs(v - vs[0]), abs(v - vs[-1]), .03)) for u in us for v in vs]; return fin(o, mat, c, ed=ed, keep=keep, ang=ang)
def scatter(tv, tf, ms, mat='steel', c=(1, 1, 1), ang=40, keep=True, ed=None):
    """One light mesh copied at many places and merged."""
    if not ms: return
    tv = np.array([tuple(v) for v in tv]); n = len(tv); V = np.concatenate([tv @ np.array(m)[:3, :3].T + np.array(m)[:3, 3] for m in ms]); o = obj(V.tolist(), [tuple(i + k * n for i in f) for k in range(len(ms)) for f in tf]); return fin(o, mat, c, ang=ang, keep=keep)
def tpl(o): r = [v.co.copy() for v in o.data.vertices], [tuple(p.vertices) for p in o.data.polygons]; kill(o); return r
def onto(o, axis, sign, up=.0012):
    """Throws points onto a finished body, for painted lines and flowers. axis 'l', 'w' or 'h' is the way we look; returns f(a, b) -> (l, w, h)."""
    bv = BVHTree.FromPolygons([v.co.copy() for v in o.data.vertices], [tuple(p.vertices) for p in o.data.polygons]); d = P(*[{'l': (sign, 0, 0), 'w': (0, sign, 0), 'h': (0, 0, sign)}[axis]][0]).normalized()
    def f(a, b, up=up):
        p = P(*{'l': (0, a, b), 'w': (a, 0, b), 'h': (a, b, 0)}[axis]) + d * 9; hit, n, _, _ = bv.ray_cast(p, -d)
        if hit is None: hit, n, _, _ = bv.find_nearest(p - d * 8)
        q = hit + (n if n.dot(d) > 0 else -n) * up; return (-q.y, q.x, q.z)
    return f
def aim(p, n, spin=0., s=1.):
    """Matrix that puts local +z along n (both in l, w, h) at p."""
    d = P(*n).normalized(); return Matrix.Translation(P(*p)) @ d.to_track_quat('Z', 'Y').to_matrix().to_4x4() @ Matrix.Rotation(spin, 4, 'Z') @ Matrix.Scale(s, 4)
_T = {}
def _dome():
    if 'dome' not in _T: _T['dome'] = tpl(lathe([(1.0, 0), (.95, .28), (.72, .55), (.35, .70), (.001, .74)], 'h', seg=10, keep=False))
    return _T['dome']
def _bolt():
    if 'bolt' not in _T:
        a = lathe([(1.75, 0), (1.75, .18), (1.62, .26), (1.0, .26)], 'h', seg=20, keep=False); b = lathe([(1.0, .26), (1.0, .95), (.88, 1.08), (.001, 1.10)], 'h', seg=6, keep=False); av, af = tpl(a); bv, bf = tpl(b); _T['bolt'] = av + bv, af + [tuple(i + len(av) for i in f) for f in bf]
    return _T['bolt']
def rivets(q, r=.006, mat='steel', c=(1, 1, 1), keep=True): return scatter(*_dome(), [aim(p, n, 0, r) for p, n in q], mat, c, keep=keep)
def bolts(q, r=.007, mat='zinc', c=(1, 1, 1), keep=True): return scatter(*_bolt(), [aim(p, n, i * 1.7, r) for i, (p, n) in enumerate(q)], mat, c, ang=30, keep=keep)


# ---------------------------------------------------------------- gathering
def merge(objs, name):
    """Join parts into one mesh (many materials)."""
    objs = [o for o in objs if o and len(o.data.vertices)]
    for o in bpy.context.view_layer.objects: o.select_set(False)
    for o in objs: o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]; bpy.ops.object.join(); o = bpy.context.view_layer.objects.active; o.name = o.data.name = name; return o
def inst(o, m): INST.append((o, m))
def tris(me): me.calc_loop_triangles(); return len(me.loop_triangles)
