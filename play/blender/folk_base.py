# The people of Kutch, part 1: the human from MPFB (output CC0), plain numpy meshes, and the baker that paints an atlas
# from a fine mesh onto a light one. Used by folk.py. Blender space here: x = left, -y = forward, z = up, metres.
import bpy, bmesh, math, os, gzip
import numpy as np
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree

DATA = os.environ.get('DATA', '')
MD = None   # MPFB's own data folder, found in human()
A = np.array


def norm(v, ax=-1):
    return v / (np.linalg.norm(v, axis=ax, keepdims=True) + 1e-12)


def ss(a, b, x):
    t = np.clip((np.asarray(x, float) - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def mix(a, b, k):
    k = np.asarray(k)
    if k.ndim and np.ndim(a) > k.ndim or (k.ndim and np.ndim(b) == 1):
        k = k[..., None]
    return a * (1 - k) + b * k


# ------------------------------------------------------------------ images
IMG = {}


def image(path, linear_scale=1):
    """A picture as floats, rows bottom-up, straight file values."""
    if path in IMG:
        return IMG[path]
    im = bpy.data.images.load(path)
    im.colorspace_settings.name = 'Non-Color'
    w, h = im.size
    a = np.empty(w * h * 4, np.float32)
    im.pixels.foreach_get(a)
    bpy.data.images.remove(im)
    IMG[path] = a.reshape(h, w, 4)
    return IMG[path]


def save_image(path, rgb):
    h, w = rgb.shape[:2]
    im = bpy.data.images.new('out', w, h, alpha=False)
    im.colorspace_settings.name = 'Non-Color'
    px = np.ones((h, w, 4), np.float32)
    px[..., :3] = np.clip(rgb, 0, 1)
    im.pixels.foreach_set(px.ravel())
    im.filepath_raw = path
    im.file_format = 'PNG'
    im.save()
    bpy.data.images.remove(im)


def sample(img, uv, wrap=True):
    """Bilinear."""
    h, w = img.shape[:2]
    x, y = uv[..., 0] * w - .5, uv[..., 1] * h - .5
    i, j = np.floor(x).astype(int), np.floor(y).astype(int)
    a, b = (x - i)[..., None], (y - j)[..., None]
    if wrap:
        i0, i1, j0, j1 = i % w, (i + 1) % w, j % h, (j + 1) % h
    else:
        i0, i1, j0, j1 = [np.clip(q, 0, n - 1) for q, n in ((i, w), (i + 1, w), (j, h), (j + 1, h))]
    return (img[j0, i0] * (1 - a) + img[j0, i1] * a) * (1 - b) + (img[j1, i0] * (1 - a) + img[j1, i1] * a) * b


def blur(img, r):
    """Three box blurs: close to a gauss of radius r."""
    a = np.asarray(img, np.float32)
    for _ in range(3):
        for ax in (0, 1):
            n = max(1, int(r))
            p = np.concatenate([np.repeat(np.take(a, [0], ax), n + 1, ax), a, np.repeat(np.take(a, [-1], ax), n, ax)], ax)
            c = np.cumsum(p, ax, dtype=np.float64)
            m = a.shape[ax]
            a = ((np.take(c, np.arange(m) + 2 * n + 1, ax) - np.take(c, np.arange(m), ax)) / (2 * n + 1)).astype(np.float32)
    return a


# ------------------------------------------------------------------ noise on any points
_G = np.random.default_rng(11).random((64, 64, 64)).astype(np.float32)


def noise(p, f=1.0, off=0.0):
    """Smooth value noise, 0..1, at points p (n, 3) with f waves a metre (f may be a triple)."""
    q = np.asarray(p, float) * f + off
    i = np.floor(q).astype(int)
    t = q - i
    t = t * t * (3 - 2 * t)
    out = 0
    for dx in (0, 1):
        for dy in (0, 1):
            for dz in (0, 1):
                w = (t[..., 0] if dx else 1 - t[..., 0]) * (t[..., 1] if dy else 1 - t[..., 1]) * (t[..., 2] if dz else 1 - t[..., 2])
                out = out + w * _G[(i[..., 0] + dx) & 63, (i[..., 1] + dy) & 63, (i[..., 2] + dz) & 63]
    return out


def fbm(p, f, n=4, off=0.0):
    a, s, t = .5, 0, 0
    for k in range(n):
        s = s + a * noise(p, np.asarray(f) * 2.03 ** k, off + 7.7 * k)
        t += a
        a *= .5
    return s / t


# ------------------------------------------------------------------ meshes: arrays only
class Mesh:
    """v (n, 3) points; f (m, 4) faces, last index -1 in a triangle; uv (m, 4, 2); w (n, bones); at: per-point extras."""

    def __init__(s, v, f, uv=None, w=None, at=None, tag=None):
        s.v = np.asarray(v, float).reshape(-1, 3)
        if isinstance(f, np.ndarray) and f.ndim == 2:
            s.f = f.astype(int) if f.shape[1] == 4 else np.hstack([f, -np.ones((len(f), 1), int)]).astype(int)
        else:
            s.f = A([list(q) + [-1] * (4 - len(q)) for q in f], int).reshape(-1, 4)
        s.uv = np.zeros((len(s.f), 4, 2)) if uv is None else np.asarray(uv, float)
        s.w = w
        s.at = dict(at or {})
        s.tag = tag

    def copy(s):
        return Mesh(s.v.copy(), s.f.copy(), s.uv.copy(), None if s.w is None else s.w.copy(), {k: x.copy() for k, x in s.at.items()}, s.tag)

    @property
    def tri(s):
        """(triangles, face index of each, corner numbers of each)."""
        q = s.f[:, 3] >= 0
        i = np.arange(len(s.f))
        t = np.vstack([s.f[:, :3], s.f[q][:, [0, 2, 3]]])
        c = np.vstack([np.tile([0, 1, 2], (len(s.f), 1)), np.tile([0, 2, 3], (int(q.sum()), 1))])
        return t, np.concatenate([i, i[q]]), c

    def ntri(s):
        return len(s.f) + int((s.f[:, 3] >= 0).sum())

    def normals(s):
        t = s.tri[0]
        n = np.cross(s.v[t[:, 1]] - s.v[t[:, 0]], s.v[t[:, 2]] - s.v[t[:, 0]])
        o = np.zeros_like(s.v)
        for k in range(3):
            np.add.at(o, t[:, k], n)
        return norm(o)

    def keep(s, fm):
        """Only the faces in mask fm, and the points they use."""
        f = s.f[fm]
        used = np.unique(f[f >= 0])
        mp = -np.ones(len(s.v) + 1, int)
        mp[used] = np.arange(len(used))
        return Mesh(s.v[used], np.where(f >= 0, mp[f], -1), s.uv[fm], None if s.w is None else s.w[used], {k: x[used] for k, x in s.at.items()}, s.tag)

    def mirrored(s, swap):
        """The same thing on the other side. swap: bone order with _l and _r exchanged."""
        o = s.copy()
        o.v[:, 0] *= -1
        q = o.f[:, 3] >= 0
        f, u = o.f.copy(), o.uv.copy()
        o.f[q], o.uv[q] = f[q][:, ::-1], u[q][:, ::-1]
        o.f[~q, :3], o.uv[~q, :3] = f[~q][:, [2, 1, 0]], u[~q][:, [2, 1, 0]]
        if o.w is not None:
            o.w = o.w[:, swap]
        return o

    def edges(s):
        """Border edges, in the winding of their face."""
        seen = {}
        for q in s.f.tolist():
            q = [i for i in q if i >= 0]
            for a, b in zip(q, q[1:] + q[:1]):
                if (b, a) in seen:
                    del seen[(b, a)]
                else:
                    seen[(a, b)] = 1
        return list(seen)

    def loops(s):
        """Border loops as ordered point lists."""
        nx = {}
        for a, b in s.edges():
            nx.setdefault(a, []).append(b)
        out = []
        while nx:
            a = next(iter(nx))
            lp = [a]
            while lp[-1] in nx:
                b = nx[lp[-1]].pop()
                if not nx[lp[-1]]:
                    del nx[lp[-1]]
                if b == lp[0]:
                    break
                lp.append(b)
            out.append(lp)
        return sorted(out, key=len, reverse=True)

    def bvh(s):
        t, fi, c = s.tri
        return BVHTree.FromPolygons(s.v.tolist(), t.tolist()), t, fi, c


def joined(ms):
    ms = [m for m in ms if m is not None and len(m.f)]
    v, f, uv, w, n = [], [], [], [], 0
    for m in ms:
        v.append(m.v)
        f.append(np.where(m.f >= 0, m.f + n, -1))
        uv.append(m.uv)
        w.append(m.w)
        n += len(m.v)
    keys = set.intersection(*[set(m.at) for m in ms])
    return Mesh(np.vstack(v), np.vstack(f), np.vstack(uv), None if any(x is None for x in w) else np.vstack(w), {k: np.concatenate([m.at[k] for m in ms]) for k in keys})


def weld(m, d=1e-5):
    """Join points that lie on each other (averaging nothing: the first one wins)."""
    key = np.round(m.v / d).astype(np.int64)
    _, first, inv = np.unique(key, axis=0, return_index=True, return_inverse=True)
    inv = inv.ravel()
    return Mesh(m.v[first], np.where(m.f >= 0, inv[m.f], -1), m.uv, None if m.w is None else m.w[first], {k: x[first] for k, x in m.at.items()}, m.tag)


def to_obj(m, name='m', groups=None, uvs=True):
    me = bpy.data.meshes.new(name)
    me.from_pydata(m.v.tolist(), [], [[i for i in q if i >= 0] for q in m.f.tolist()])
    if uvs:
        lay = me.uv_layers.new(name='UVMap')
        q = m.f >= 0
        lay.data.foreach_set('uv', m.uv[q].astype(np.float32).ravel())
    for k, x in m.at.items():
        a = me.attributes.new(k, 'FLOAT' if x.ndim == 1 else 'FLOAT_VECTOR', 'POINT')
        a.data.foreach_set('value' if x.ndim == 1 else 'vector', x.astype(np.float32).ravel())
    me.polygons.foreach_set('use_smooth', [True] * len(me.polygons))
    me.update()
    o = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(o)
    if groups and m.w is not None:
        for j, g in enumerate(groups):
            idx = np.nonzero(m.w[:, j] > 1e-4)[0]
            vg = o.vertex_groups.new(name=g)
            for i in idx.tolist():
                vg.add([i], float(m.w[i, j]), 'REPLACE')
    return o


def from_mesh(me, keys=None, nb=0):
    n = len(me.vertices)
    v = np.empty(n * 3, np.float32)
    me.vertices.foreach_get('co', v)
    f, uv = [], []
    ul = me.uv_layers.active
    ua = None
    if ul:
        ua = np.empty(len(me.loops) * 2, np.float32)
        ul.data.foreach_get('uv', ua)
        ua = ua.reshape(-1, 2)
    big = False
    for p in me.polygons:
        q = list(p.vertices)
        if len(q) > 4:
            big = True
        f.append(q)
        uv.append((p.loop_start, len(q)))
    if big:
        bm = bmesh.new()
        bm.from_mesh(me)
        bmesh.ops.triangulate(bm, faces=[x for x in bm.faces if len(x.verts) > 4])
        bm.to_mesh(me)
        bm.free()
        return from_mesh(me, keys, nb)
    F = A([q + [-1] * (4 - len(q)) for q in f], int).reshape(-1, 4)
    U = np.zeros((len(f), 4, 2))
    if ua is not None:
        for i, (s, k) in enumerate(uv):
            U[i, :k] = ua[s:s + k]
    at = {}
    for a in me.attributes:
        if a.domain == 'POINT' and not a.name.startswith('.') and a.name != 'position':
            if a.data_type == 'FLOAT':
                x = np.empty(n, np.float32)
                a.data.foreach_get('value', x)
                at[a.name] = x.astype(float)
            elif a.data_type == 'FLOAT_VECTOR':
                x = np.empty(n * 3, np.float32)
                a.data.foreach_get('vector', x)
                at[a.name] = x.reshape(-1, 3).astype(float)
    w = None
    if nb:
        w = np.zeros((n, nb))
        for i, vv in enumerate(me.vertices):
            for g in vv.groups:
                if g.group < nb:
                    w[i, g.group] = g.weight
    return Mesh(v.reshape(-1, 3), F, U, w, at)


def through(m, fn, bones=None):
    """Send a mesh through Blender: fn(object) adds modifiers; the result comes back as arrays."""
    o = to_obj(m, 'tmp', bones)
    fn(o)
    dg = bpy.context.evaluated_depsgraph_get()
    dg.update()
    me = bpy.data.meshes.new_from_object(o.evaluated_get(dg), preserve_all_data_layers=True, depsgraph=dg)
    r = from_mesh(me, None, len(bones) if bones else 0)
    od = o.data
    bpy.data.objects.remove(o)
    bpy.data.meshes.remove(od)
    bpy.data.meshes.remove(me)
    r.tag = m.tag
    return r


def subdivide(m, n=1, simple=False):
    def go(o):
        md = o.modifiers.new('s', 'SUBSURF')
        md.levels = md.render_levels = n
        md.subdivision_type = 'SIMPLE' if simple else 'CATMULL_CLARK'
    return through(m, go)


def decimate(m, tris, bones=None, keep=None, sym=False):
    """Fewer triangles. keep: per point 0..1, where detail must stay."""
    n = m.ntri()
    if n <= tris:
        return m
    m = m.copy()
    for k in list(m.at):
        if k != 'g':
            del m.at[k]

    def go(o):
        if keep is not None:
            vg = o.vertex_groups.new(name='_keep')
            for i, x in enumerate(np.asarray(keep).tolist()):
                vg.add([i], float(1 - x), 'REPLACE')
        md = o.modifiers.new('d', 'DECIMATE')
        md.ratio = tris / n
        md.use_symmetry = sym
        md.symmetry_axis = 'X'
        if keep is not None:
            md.vertex_group = '_keep'
            md.vertex_group_factor = 1.0
    r = through(m, go, bones)
    if r.w is not None:
        r.w = np.clip(r.w, 0, None)
        r.w /= r.w.sum(1, keepdims=True) + 1e-9
    return r


def relax(v, f, k=.5, n=1, fix=None):
    """Laplace smoothing over the edges of faces f."""
    e = []
    for a, b in ((0, 1), (1, 2), (2, 3), (3, 0), (2, 0)):
        x, y = f[:, a], f[:, b]
        ok = (x >= 0) & (y >= 0) & (((a, b) != (2, 0)) | (f[:, 3] < 0)) & (((a, b) != (2, 3)) & ((a, b) != (3, 0)) | (f[:, 3] >= 0))
        e.append(np.stack([x[ok], y[ok]], 1))
    e = np.unique(np.sort(np.vstack(e), 1), axis=0)
    v = v.copy()
    c = np.zeros(len(v))
    np.add.at(c, e[:, 0], 1)
    np.add.at(c, e[:, 1], 1)
    for _ in range(n):
        s = np.zeros_like(v)
        np.add.at(s, e[:, 0], v[e[:, 1]])
        np.add.at(s, e[:, 1], v[e[:, 0]])
        t = s / np.maximum(c, 1).reshape(-1, *[1] * (v.ndim - 1))
        d = (t - v) * k
        if fix is not None:
            d[fix] = 0
        v = v + d
    return v


def nearest(src, pts):
    """For each point: (triangle index, barycentric (n, 3), triangles) on mesh src."""
    b, t, fi, c = src.bvh()
    fn = b.find_nearest
    loc = np.empty((len(pts), 3))
    idx = np.empty(len(pts), int)
    for i, p in enumerate(np.asarray(pts).tolist()):
        r = fn(p)
        loc[i], idx[i] = r[0], r[2]
    return idx, bary(src.v, t[idx], loc), (t, fi, c)


def bary(v, t, p):
    a, b, c = v[t[:, 0]], v[t[:, 1]], v[t[:, 2]]
    v0, v1, v2 = b - a, c - a, p - a
    d00, d01, d11, d20, d21 = [(x * y).sum(1) for x, y in ((v0, v0), (v0, v1), (v1, v1), (v2, v0), (v2, v1))]
    dn = d00 * d11 - d01 * d01 + 1e-18
    y, z = (d11 * d20 - d01 * d21) / dn, (d00 * d21 - d01 * d20) / dn
    r = np.clip(np.stack([1 - y - z, y, z], 1), 0, 1)
    return r / r.sum(1, keepdims=True)


def borrow(src, pts, val):
    """Values val (per point of src) read at the nearest place to pts."""
    i, b, (t, _, _) = nearest(src, pts)
    q = val[t[i]]
    return (q * b.reshape(len(b), 3, *[1] * (q.ndim - 2))).sum(1)


def trim(m, g):
    """Cut the mesh along the line where the per-point value g is zero: a clean edge. Keeps g > 0."""
    t = m.tri[0]
    new, n, F = {}, len(m.v), []
    ga = g.tolist()
    pa, pb, pk = [], [], []

    def mid(a, b):
        q = (min(a, b), max(a, b))
        if q not in new:
            new[q] = n + len(new)
            k = ga[q[0]] / (ga[q[0]] - ga[q[1]])
            pa.append(q[0]); pb.append(q[1]); pk.append(k)
        return new[q]
    for q in t.tolist():
        s = [ga[i] > 0 for i in q]
        if all(s):
            F.append(q)
        elif any(s):
            o = []
            for i in range(3):
                a, b = q[i], q[(i + 1) % 3]
                if s[i]:
                    o.append(a)
                if s[i] != s[(i + 1) % 3]:
                    o.append(mid(a, b))
            F.append(o)
    if pa:
        a, b, k = A(pa), A(pb), np.clip(A(pk), .02, .98)
        lerp = lambda x: np.concatenate([x, x[a] * (1 - k).reshape(-1, *[1] * (x.ndim - 1)) + x[b] * k.reshape(-1, *[1] * (x.ndim - 1))])
    else:
        lerp = lambda x: x
    r = Mesh(lerp(m.v), F, None, None if m.w is None else lerp(m.w), {q: lerp(x) for q, x in m.at.items()}, m.tag)
    return r.keep(np.ones(len(r.f), bool))


# ------------------------------------------------------------------ the human
def human(spec):
    """spec: macro (dict), race (asian, caucasian, african), face {target: weight}. Everything comes back as arrays."""
    global MD
    from bl_ext.user_default.mpfb.services.humanservice import HumanService
    from bl_ext.user_default.mpfb.services.targetservice import TargetService
    from bl_ext.user_default.mpfb.services.locationservice import LocationService
    MD = LocationService.get_mpfb_data('targets')
    m = TargetService.get_default_macro_info_dict()
    m.update(spec['macro'])
    r = spec['race']
    m['race'] = dict(asian=r[0], caucasian=r[1], african=r[2])
    h = HumanService.create_human(macro_detail_dict=m, feet_on_ground=True)
    find = {}
    for root, _, fs in os.walk(MD):
        for x in fs:
            if x.endswith('.target.gz') and '/african' not in root and '/asian' not in root:
                find[x[:-10]] = os.path.join(root, x)
    for k, x in spec['face'].items():
        names = [k] if k in find else [q for q in ('l-' + k, 'r-' + k, k.replace('*', 'left'), k.replace('*', 'right')) if q in find]
        if not names:
            raise KeyError('no such target ' + k)
        for q in names:
            TargetService.load_target(h, find[q], weight=x, name='t_' + q)
    a = HumanService.add_builtin_rig(h, 'game_engine')
    bpy.context.view_layer.update()
    n = len(h.data.vertices)
    kb = h.data.shape_keys.key_blocks

    def get(k):
        x = np.empty(n * 3, np.float32)
        k.data.foreach_get('co', x)
        return x.reshape(-1, 3).astype(float)
    base = get(kb[0])
    v = base.copy()
    for k in kb[1:]:
        if k.value and not k.mute:
            v += (get(k) - base) * k.value
    bones = [b.name for b in a.data.bones]
    gi = {g.index: g.name for g in h.vertex_groups}
    bi = {b: i for i, b in enumerate(bones)}
    w = np.zeros((n, len(bones)))
    grp = {}
    for i, vv in enumerate(h.data.vertices):
        for g in vv.groups:
            q = gi[g.group]
            if q in bi:
                w[i, bi[q]] = g.weight
            elif g.weight > .01 and not q.startswith('joint'):
                grp.setdefault(q, []).append(i)
    big = np.argsort(-w, 1)[:, :4]
    k4 = np.zeros_like(w)
    np.put_along_axis(k4, big, np.take_along_axis(w, big, 1), 1)
    w = k4 / (k4.sum(1, keepdims=True) + 1e-9)
    me = h.data
    F = A([list(p.vertices) for p in me.polygons], int)
    ua = np.empty(len(me.loops) * 2, np.float32)
    me.uv_layers.active.data.foreach_get('uv', ua)
    U = ua.reshape(-1, 4, 2).astype(float)
    grp = {k: A(x) for k, x in grp.items()}
    J = {b.name: (A(b.head_local[:]), A(b.tail_local[:])) for b in a.data.bones}
    full = Mesh(v, F, U, w)

    def part(name):
        s = np.zeros(n, bool)
        s[grp[name]] = True
        return s, s[F].all(1)
    _, fb = part('body')
    # leave out the inside of the mouth and the eye sockets: they are islands of their own in the picture
    isl = islands(F, U)
    c = np.stack([np.bincount(isl, U[..., k].mean(1)) / np.maximum(np.bincount(isl), 1) for k in (0, 1)], 1)
    inner = ((c[:, 0] < .18) & (c[:, 1] > .52) & (c[:, 1] < .66)) | ((c[:, 0] > .74) & (c[:, 1] < .14)) | ((c[:, 0] > .24) & (c[:, 0] < .52) & (c[:, 1] > .14) & (c[:, 1] < .37))
    outer = fb & ~inner[isl]
    H = dict(full=full, bones=bones, bi=bi, J=J, grp=grp, body=outer, tights=part('helper-tights')[1], rig=a, obj=h, swap=[bi[b[:-2] + ('_r' if b.endswith('_l') else '_l')] if b[-2:] in ('_l', '_r') else i for b, i in bi.items()])
    e = v[grp['helper-l-eye']]
    H['eye'] = ((e.max(0) + e.min(0)) / 2, (e.max(0) - e.min(0)).max() / 2)
    H['lips'] = v[grp['lips']]
    return H


def islands(F, U):
    """Which picture island each face belongs to."""
    k = np.round(U.reshape(-1, 2) * 65536).astype(np.int64)
    k = np.stack([F.ravel(), k[:, 0], k[:, 1]], 1)
    k[F.ravel() < 0] = -1
    _, inv = np.unique(k, axis=0, return_inverse=True)
    inv = inv.reshape(F.shape)
    p = np.arange(inv.max() + 1)

    def root(x):
        while p[x] != x:
            p[x] = p[p[x]]
            x = p[x]
        return x
    for q, f in zip(inv.tolist(), F.tolist()):
        r = root(q[0])
        for x, i in zip(q[1:], f[1:]):
            if i >= 0:
                p[root(x)] = r
    r = A([root(q[0]) for q in inv.tolist()])
    return np.unique(r, return_inverse=True)[1].ravel()


# ------------------------------------------------------------------ layout and baking
class Part:
    """One piece of a person. low: the light mesh with pictures coordinates; high: the fine one it is painted from.
    paint(d) gets the arrays of the texels and returns colour (sRGB) and may fill d['gloss'], d['bump'] (metres).
    dens: how sharp the picture is, against 1 for the average. free: green, 0..1 per point. two: seen from both sides."""

    def __init__(s, name, low, high, paint, dens=1.0, free=None, mirror=False, reach=.03, nmap=None, far=1.0):
        s.name, s.low, s.high, s.paint, s.dens, s.mirror, s.reach, s.nmap, s.far = name, low, high or low, paint, dens, mirror, reach, nmap, far
        s.free = np.zeros(len(low.v)) if free is None else np.broadcast_to(np.asarray(free, float), (len(low.v),)).copy()


def layout(parts, margin=.004):
    """Pack the picture islands of all parts into one square, each as sharp as it asks."""
    ms = []
    for p in parts:
        m = p.low
        t, fi, c = m.tri
        a3 = np.linalg.norm(np.cross(m.v[t[:, 1]] - m.v[t[:, 0]], m.v[t[:, 2]] - m.v[t[:, 0]]), axis=1).sum()
        u = m.uv[fi[:, None], c]
        e1, e2 = u[:, 1] - u[:, 0], u[:, 2] - u[:, 0]
        a2 = np.abs(e1[:, 0] * e2[:, 1] - e1[:, 1] * e2[:, 0]).sum()
        m.uv = m.uv * math.sqrt(a3 / max(a2, 1e-12)) * p.dens
        ms.append(m)
    allm = joined([Mesh(m.v, m.f, m.uv) for m in ms])
    for shape in ('CONCAVE', 'CONVEX', 'AABB'):
        r = packed(allm, margin, shape)
        bad = overlap(r)
        print('PACK', shape, 'overlap', round(bad, 4))
        if bad < .002:
            break
    n = 0
    fill = []
    for p, m in zip(parts, ms):
        m.uv = r.uv[n:n + len(m.f)]
        n += len(m.f)
        t, fi, c = m.tri
        u = m.uv[fi[:, None], c]
        e1, e2 = u[:, 1] - u[:, 0], u[:, 2] - u[:, 0]
        fill.append((p.name, round(float(np.abs(e1[:, 0] * e2[:, 1] - e1[:, 1] * e2[:, 0]).sum() / 2), 3)))
    return fill


def overlap(m, N=700):
    """Share of the picture where two islands lie on each other."""
    isl = islands(m.f, m.uv)
    t, fi, c = m.tri
    r = raster(m, N, True)
    key = (r[0] * N + r[1]).astype(np.int64) * 100000 + isl[fi[r[2]]]
    k = np.unique(key) // 100000
    return float((np.unique(k, return_counts=True)[1] > 1).sum()) / (N * N)


def packed(allm, margin, shape):
    o = to_obj(allm, 'pack')
    vl = bpy.context.view_layer
    for x in [q for q in vl.objects if q]:
        x.select_set(False)
    o.select_set(True)
    vl.objects.active = o
    bpy.ops.object.mode_set(mode='EDIT')
    bpy.ops.mesh.select_all(action='SELECT')
    bpy.ops.uv.select_all(action='SELECT')
    bpy.ops.uv.pack_islands(rotate=True, scale=True, margin_method='FRACTION', margin=margin, shape_method=shape, merge_overlap=False)
    bpy.ops.object.mode_set(mode='OBJECT')
    r = from_mesh(o.data)
    bpy.data.objects.remove(o)
    return r


def raster(m, N, every=False):
    """Every texel the mesh covers: (row, column, triangle, barycentric)."""
    t, fi, c = m.tri
    u = m.uv[fi[:, None], c] * N - .5
    R, Cc, T, Bb = [], [], [], []
    for k, (a, b, d) in enumerate(u):
        x0, y0 = np.floor(np.minimum(np.minimum(a, b), d)).astype(int)
        x1, y1 = np.ceil(np.maximum(np.maximum(a, b), d)).astype(int)
        x0, y0, x1, y1 = max(x0, 0), max(y0, 0), min(x1, N - 1), min(y1, N - 1)
        if x1 < x0 or y1 < y0:
            continue
        yy, xx = np.mgrid[y0:y1 + 1, x0:x1 + 1]
        de = (b[0] - a[0]) * (d[1] - a[1]) - (d[0] - a[0]) * (b[1] - a[1])
        if abs(de) < 1e-9:
            continue
        s = ((xx - a[0]) * (d[1] - a[1]) - (d[0] - a[0]) * (yy - a[1])) / de
        q = ((b[0] - a[0]) * (yy - a[1]) - (xx - a[0]) * (b[1] - a[1])) / de
        e = 1.0 / max(1.0, abs(de) ** .5)
        ok = (s >= -e) & (q >= -e) & (s + q <= 1 + e)
        if ok.any():
            R.append(yy[ok]); Cc.append(xx[ok]); T.append(np.full(int(ok.sum()), k)); Bb.append(np.stack([1 - s[ok] - q[ok], s[ok], q[ok]], 1))
    if not R:
        return None
    r, c2, tt, bb = np.concatenate(R), np.concatenate(Cc), np.concatenate(T), np.vstack(Bb)
    if every:
        k = bb.min(1) > .04
        return r[k], c2[k], tt[k], bb[k]
    # a texel on two triangles belongs to the one it lies deepest in
    key = r * N + c2
    order = np.lexsort((-bb.min(1), key))
    first = np.ones(len(order), bool)
    first[1:] = key[order][1:] != key[order][:-1]
    k = order[first]
    return r[k], c2[k], tt[k], bb[k]


def bake(parts, size=1024, over=2, ao=None):
    """Colour, normal and gloss for all parts. Returns (colour, normal picture)."""
    N = size * over
    col = np.zeros((N, N, 3), np.float32)
    nrm = np.zeros((N, N, 3), np.float32)
    nrm[..., :2] = .5
    hit = np.zeros((N, N), bool)
    for p in parts:
        lo, hi = p.low, p.high
        r = raster(lo, N)
        if r is None:
            continue
        rr, cc, tt, bb = r
        t, fi, c = lo.tri
        ln = lo.normals()
        P = (lo.v[t[tt]] * bb[..., None]).sum(1)
        Nn = norm((ln[t[tt]] * bb[..., None]).sum(1))
        same = hi is lo
        if same:
            idx, hb, (ht, hf, hc) = tt, np.clip(bb, 0, 1), lo.tri
            hb = hb / hb.sum(1, keepdims=True)
        else:
            b, ht, hf, hc = hi.bvh()
            ray, near, q = b.ray_cast, b.find_nearest, p.reach
            loc, idx = np.empty((len(P), 3)), np.empty(len(P), int)
            hnF = norm(np.cross(hi.v[ht[:, 1]] - hi.v[ht[:, 0]], hi.v[ht[:, 2]] - hi.v[ht[:, 0]])).tolist()
            for i, (a, d) in enumerate(zip(P.tolist(), Nn.tolist())):
                best = ray((a[0] + d[0] * q, a[1] + d[1] * q, a[2] + d[2] * q), (-d[0], -d[1], -d[2]), q * 2.2)     # from outside in: the outermost layer
                if best[2] is None or sum(m * n for m, n in zip(hnF[best[2]], d)) <= 0:
                    best = None
                if best is None:
                    best = near(a)
                loc[i], idx[i] = best[0], best[2]
            hb = bary(hi.v, ht[idx], loc)
        d = dict(P=(hi.v[ht[idx]] * hb[..., None]).sum(1), uv=(hi.uv[hf[idx][:, None], hc[idx]] * hb[..., None]).sum(1), low=P, person=p)
        hn = hi.normals()
        d['N'] = norm((hn[ht[idx]] * hb[..., None]).sum(1))
        for k, x in hi.at.items():
            q = x[ht[idx]]
            d[k] = (q * hb.reshape(len(hb), 3, *[1] * (q.ndim - 2))).sum(1)
        if p.nmap:   # a ready-made normal picture in the fine mesh's own layout
            q = sample(image(p.nmap), d['uv'])[:, :3] * 2 - 1
            hu = hi.uv[hf[:, None], hc]
            a1, a2_ = hi.v[ht[:, 1]] - hi.v[ht[:, 0]], hi.v[ht[:, 2]] - hi.v[ht[:, 0]]
            b1, b2 = hu[:, 1] - hu[:, 0], hu[:, 2] - hu[:, 0]
            X, Y = np.cross(a2_[idx], d['N']), np.cross(d['N'], a1[idx])
            T0, B0 = norm(X * b1[idx][:, :1] + Y * b2[idx][:, :1]), norm(X * b1[idx][:, 1:] + Y * b2[idx][:, 1:])
            d['N'] = norm(T0 * q[:, :1] + B0 * q[:, 1:2] + d['N'] * np.maximum(q[:, 2:], .2))
        # directions of the picture on the surface, the way three.js finds them (v runs down there)
        u = lo.uv[fi[:, None], c] * A([1, -1])
        e1, e2 = lo.v[t[:, 1]] - lo.v[t[:, 0]], lo.v[t[:, 2]] - lo.v[t[:, 0]]
        d1, d2 = u[:, 1] - u[:, 0], u[:, 2] - u[:, 0]
        X, Y = np.cross(e2[tt], Nn), np.cross(Nn, e1[tt])
        Tn = X * d1[tt][:, :1] + Y * d2[tt][:, :1]
        Bn = X * d1[tt][:, 1:] + Y * d2[tt][:, 1:]
        sc = 1 / np.sqrt(np.maximum((Tn * Tn).sum(1), (Bn * Bn).sum(1)) + 1e-30)[:, None]
        Tn, Bn = Tn * sc, Bn * sc
        d['px'] = np.abs(u[:, 1] - u[:, 0]).max() if len(u) else 1
        rgb = p.paint(d)
        nn = d['N']
        img = np.zeros((N, N, 3), np.float32)
        if d.get('bump') is not None:   # fine relief in metres, from the picture itself
            hb2 = np.zeros((N, N), np.float32)
            ok = np.zeros((N, N), bool)
            hb2[rr, cc] = d['bump']
            ok[rr, cc] = True
            gx = np.where(np.roll(ok, -1, 1) & np.roll(ok, 1, 1), (np.roll(hb2, -1, 1) - np.roll(hb2, 1, 1)) * .5, 0)[rr, cc]
            gy = np.where(np.roll(ok, -1, 0) & np.roll(ok, 1, 0), (np.roll(hb2, -1, 0) - np.roll(hb2, 1, 0)) * .5, 0)[rr, cc]
            # texel size in metres along the picture directions
            a3 = np.linalg.norm(np.cross(e1, e2), axis=1)
            a2 = np.abs(d1[:, 0] * d2[:, 1] - d1[:, 1] * d2[:, 0]) * N * N
            mpt = np.sqrt(a3 / np.maximum(a2, 1e-12))[tt]
            nn = norm(nn - Tn * (gx / mpt)[:, None] + Bn * (gy / mpt)[:, None])
        M = np.stack([Tn, Bn, Nn], 2)
        try:
            s = np.linalg.solve(M + np.eye(3) * 1e-9, nn[..., None])[..., 0]
        except np.linalg.LinAlgError:
            s = np.tile([0, 0, 1.0], (len(nn), 1))
        s[:, 2] = np.maximum(s[:, 2], .25)
        s = norm(s)
        xy = np.clip(s[:, :2], -.9, .9)
        col[rr, cc] = np.clip(rgb, 0, 1)
        nrm[rr, cc, :2] = xy * .5 + .5
        nrm[rr, cc, 2] = np.clip(np.broadcast_to(d.get('gloss', 0.0), (len(rr),)), 0, 1)
        hit[rr, cc] = True
    def down(a):
        return a.reshape(size, over, size, over, -1).mean((1, 3))
    w = down(hit.astype(np.float32))
    c, n = down(col * hit[..., None]), down(nrm * hit[..., None])
    ok = w[..., 0] > 0
    c[ok] /= w[ok]
    n[ok] /= w[ok]
    # let the colours run over the edges, so nothing bleeds in from outside when the picture is drawn small
    for _ in range(24):
        if ok.all():
            break
        s, q = np.zeros((size, size, 6), np.float32), np.zeros((size, size, 1), np.float32)
        both = np.concatenate([c, n], 2) * ok[..., None]
        for dy, dx in ((0, 1), (0, -1), (1, 0), (-1, 0), (1, 1), (-1, -1), (1, -1), (-1, 1)):
            s += np.roll(both, (dy, dx), (0, 1))
            q += np.roll(ok[..., None].astype(np.float32), (dy, dx), (0, 1))
        new = ~ok & (q[..., 0] > 0)
        c[new], n[new] = s[new][:, :3] / q[new], s[new][:, 3:] / q[new]
        ok = ok | new
    if not ok.all():
        c[~ok], n[~ok] = c[ok].mean(0), [.5, .5, 0]
    return c, n


# ------------------------------------------------------------------ grids and simple solids
def grid(P, closed=False, flip=False, uv=None):
    """P (rows, columns, 3): a sheet; closed joins the last column to the first."""
    P = np.asarray(P, float)
    n, k = P.shape[:2]
    j = np.arange(k if closed else k - 1)
    f, u = [], []
    U = uv
    if U is None:
        U = np.stack(np.meshgrid(np.linspace(0, 1, k + 1 if closed else k), np.linspace(0, 1, n)), 2)
    for i in range(n - 1):
        a, b = i * k + j, i * k + (j + 1) % k
        q = np.stack([a, b, b + k, a + k], 1)
        t = np.stack([U[i, j], U[i, j + 1], U[i + 1, j + 1], U[i + 1, j]], 1)
        f.append(q[:, ::-1] if flip else q)
        u.append(t[:, ::-1] if flip else t)
    return Mesh(P.reshape(-1, 3), np.vstack(f), np.vstack(u))


def frame(path, up=(0, 0, 1)):
    """Directions along a path: (tangent, side, up) for each point, without twisting."""
    p = np.asarray(path, float)
    t = norm(np.gradient(p, axis=0))
    u = np.zeros_like(p)
    q = A(up, float)
    if abs(t[0] @ q) > .95:
        q = A([1., 0, 0])
    for i in range(len(p)):
        q = q - t[i] * (q @ t[i])
        q = q / (np.linalg.norm(q) + 1e-9)
        u[i] = q
    return t, np.cross(t, u), u


def sweep(path, r, seg=8, cap=True, up=(0, 0, 1), shape=None):
    """A tube along a path. r: radius, one per point or (a, b) pairs; shape(angle, i) may change the radius."""
    p = np.asarray(path, float)
    t, s, u = frame(p, up)
    r = np.broadcast_to(np.asarray(r, float).reshape(-1, 1) if np.ndim(r) < 2 else np.asarray(r, float), (len(p), 1 if np.ndim(r) < 2 else 2))
    a = np.arange(seg) / seg * 2 * np.pi
    ra, rb = r[:, :1], r[:, -1:]
    k = np.ones((len(p), seg)) if shape is None else np.stack([shape(a, i) for i in range(len(p))])
    P = p[:, None] + (s[:, None] * (np.cos(a)[None, :, None] * ra[..., None]) + u[:, None] * (np.sin(a)[None, :, None] * rb[..., None])) * k[..., None]
    m = grid(P, closed=True)
    if cap:
        n = len(m.v)
        v = np.vstack([m.v, p[:1], p[-1:]])
        j = np.arange(seg)
        b = (len(p) - 1) * seg
        f0 = np.stack([(j + 1) % seg, j, np.full(seg, n), np.full(seg, -1)], 1)
        f1 = np.stack([b + j, b + (j + 1) % seg, np.full(seg, n + 1), np.full(seg, -1)], 1)
        u0 = np.zeros((2 * seg, 4, 2)) + A([0, 0])
        ang = np.stack([np.cos(a), np.sin(a)], 1) * .08
        u0[:seg, 0], u0[:seg, 1] = ang[(j + 1) % seg] + [.1, -.12], ang + [.1, -.12]
        u0[:seg, 2] = [.1, -.12]
        u0[seg:, 0], u0[seg:, 1] = ang + [.3, -.12], ang[(j + 1) % seg] + [.3, -.12]
        u0[seg:, 2] = [.3, -.12]
        m = Mesh(v, np.vstack([m.f, f0, f1]), np.vstack([m.uv, u0]))
    return m


def lathe(prof, seg=16, at=(0, 0, 0), axis=(0, 0, 1), a0=0.0):
    """Spin (radius, height) pairs round an axis; profile from bottom to top gives an outside surface."""
    z = norm(A(axis, float))
    x = norm(np.cross([0, 1, 0] if abs(z[1]) < .9 else [1, 0, 0], z))
    y = np.cross(z, x)
    a = np.arange(seg) / seg * 2 * np.pi + a0
    P = [A(at, float) + z * h + (np.cos(a)[:, None] * x + np.sin(a)[:, None] * y) * r for r, h in prof]
    return grid(A(P), closed=True)


def bez(pts, n):
    """A smooth line through points (Catmull-Rom), n samples."""
    p = np.asarray(pts, float)
    q = np.vstack([2 * p[0] - p[1], p, 2 * p[-1] - p[-2]])
    t = np.linspace(0, len(p) - 1 - 1e-9, n)
    i = t.astype(int)
    f = (t - i)[:, None]
    a, b, c, d = q[i], q[i + 1], q[i + 2], q[i + 3]
    return .5 * (2 * b + (c - a) * f + (2 * a - 5 * b + 4 * c - d) * f * f + (3 * b - a - 3 * c + d) * f ** 3)
