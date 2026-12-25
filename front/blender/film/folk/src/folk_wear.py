# The people of Kutch, part 2: clothes. Garments start from the body's own outline, are cut and widened, and then hang in
# Blender's cloth simulation, so the folds are where gravity puts them. Everything returns (light mesh, fine mesh).
import bpy, bmesh, math, os
import numpy as np
from folk_base import *

pi = math.pi


# ------------------------------------------------------------------ measuring the body
class Body:
    """Handy measurements of one human (dict from human())."""

    def __init__(s, H):
        s.H, s.J, s.bi, s.bones, s.nb = H, H['J'], H['bi'], H['bones'], len(H['bones'])
        s.full = H['full']
        s.skin = s.full.keep(H['body'])
        J = s.J
        s.hip = J['pelvis'][0][2]
        s.crotch = s.leg_top()
        s.waist = J['spine_01'][1][2]
        s.chest = J['spine_03'][0][2] + .07
        s.neck = J['neck_01'][0]
        s.sh = J['upperarm_l'][0]
        s.el = J['lowerarm_l'][0]
        s.wr = J['hand_l'][0]
        s.kn = J['calf_l'][0]
        s.an = J['foot_l'][0]
        s.top = s.skin.v[:, 2].max()
        s.arm = [s.bi[b] for b in s.bones if b.endswith(('_l', '_r')) and b[:4] in ('uppe', 'lowe', 'hand', 'inde', 'midd', 'ring', 'pink', 'thum')]
        s.leg = [s.bi[b] for b in s.bones if b[:5] in ('thigh', 'calf_', 'foot_', 'ball_')]
        s._b = None

    def leg_top(s):
        v = s.skin.v
        q = v[(np.abs(v[:, 0]) < .012) & (v[:, 2] < s.hip + .05) & (v[:, 2] > s.hip - .3)]
        return q[:, 2].min() if len(q) else s.hip - .08

    def armt(s, p):
        """Along the arm: 0 shoulder, 1 elbow, 2 wrist. Also angle round it and distance from it."""
        q = p * A([1, 1, 1.0])
        q = np.stack([np.abs(p[..., 0]), p[..., 1], p[..., 2]], -1)
        return along(q, [s.sh, s.el, s.wr])

    def legt(s, p):
        """Down the leg: 0 hip, 1 knee, 2 ankle."""
        q = np.stack([np.abs(p[..., 0]), p[..., 1], p[..., 2]], -1)
        return along(q, [s.J['thigh_l'][0], s.kn, s.an])

    def outline(s, z, ang, h=.03, extra=None):
        """How far the body reaches at height z, in each direction (its rounded hull), without the arms."""
        v = s.skin.v[s.skin.w[:, s.arm].sum(1) < .4]
        q = v[np.abs(v[:, 2] - z) < h]
        c = A([0, q[:, 1].mean() if len(q) else 0])
        d = np.stack([np.cos(ang), np.sin(ang)], 1)
        r = ((q[:, :2] - c) @ d.T).max(0)
        if extra is not None:
            e = extra[np.abs(extra[:, 2] - z) < h]
            if len(e):
                r = np.maximum(r, ((e[:, :2] - c) @ d.T).max(0))
        return r, c


def along(p, pts):
    """Place along a bent line: (t, angle, distance, length in metres)."""
    p = np.asarray(p, float)
    best = None
    tot = 0
    for i in range(len(pts) - 1):
        a, b = A(pts[i], float), A(pts[i + 1], float)
        d = b - a
        L = np.linalg.norm(d)
        d = d / L
        t = (p - a) @ d / L
        lo, hi = (0 if i else -9), (1 if i < len(pts) - 2 else 9)
        k = np.clip(t, lo, hi)
        q = p - a - (k * L)[..., None] * d
        r = np.linalg.norm(q, axis=-1)
        x = norm(np.cross(d, [0, 1, 0]))
        y = np.cross(d, x)
        an = np.arctan2(q @ y, q @ x)
        m = np.stack([i + k, an, r, tot + k * L], -1)
        best = m if best is None else np.where((r < best[..., 2])[..., None], m, best)
        tot += L
    return best


# ------------------------------------------------------------------ cutting
def cut(m, bones, planes):
    """planes: (point, normal, mask over points or None). What lies on the normal's side is cut away."""
    def fn(o):
        me = o.data
        bm = bmesh.new()
        bm.from_mesh(me)
        lay = bm.verts.layers.int.new('arm')
        for co, no, fmask in planes:
            bm.verts.ensure_lookup_table()
            if fmask is None:
                g = bm.verts[:] + bm.edges[:] + bm.faces[:]
            else:
                fs = [f for f in bm.faces if fmask(A(f.calc_center_median()[:]))]
                es = {e for f in fs for e in f.edges}
                g = list({v for f in fs for v in f.verts}) + list(es) + fs
            bmesh.ops.bisect_plane(bm, geom=g, plane_co=co, plane_no=no, clear_outer=True, dist=1e-4)
        bm.verts.layers.int.remove(lay)
        loose = [v for v in bm.verts if not v.link_faces]
        bmesh.ops.delete(bm, geom=loose, context='VERTS')
        bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 4])
        bm.to_mesh(me)
        bm.free()
    return through(m, fn, bones)


def biggest(m):
    """The largest connected piece."""
    p = np.arange(len(m.v))

    def root(x):
        while p[x] != x:
            p[x] = p[p[x]]
            x = p[x]
        return x
    for f in m.f.tolist():
        r = root(f[0])
        for i in f[1:]:
            if i >= 0:
                p[root(i)] = r
    r = A([root(f[0]) for f in m.f.tolist()])
    k = np.bincount(r).argmax()
    return m.keep(r == k)


# ------------------------------------------------------------------ hanging the cloth
def drape(m, obstacles, pin=None, frames=45, grow=.03, bend=.4, mass=.25, stiff=12, gap=.004, quality=6, air=1.0, self_hit=False, gravity=1.0, goal=.9):
    """Let the sheet m hang over the obstacles. pin: per point 0..1. grow: how much too large the cloth is cut."""
    if os.environ.get('DRY'):
        return m.copy()
    import hashlib
    hs = hashlib.md5(repr((frames, grow, bend, mass, stiff, gap, quality, air, self_hit, gravity, goal)).encode())
    for q in [m.v, m.f] + [o.v for o in obstacles] + ([] if pin is None else [np.asarray(pin)]):
        hs.update(np.round(np.asarray(q, float), 4).tobytes())
    keep = os.path.join(os.environ.get('W', '/tmp'), 'tmp', 'hung', hs.hexdigest() + '.npy')
    if os.path.exists(keep):
        r = m.copy()
        r.v = np.load(keep)
        return r
    sc = bpy.context.scene
    made = []
    for k, ob in enumerate(obstacles):
        o = to_obj(Mesh(ob.v, ob.f), 'hit%d' % k, uvs=False)
        md = o.modifiers.new('c', 'COLLISION')
        o.collision.thickness_outer = gap
        o.collision.thickness_inner = .02
        o.collision.cloth_friction = 12
        made.append(o)
    o = to_obj(Mesh(m.v, m.f), 'cloth', uvs=False)
    made.append(o)
    if pin is not None:
        vg = o.vertex_groups.new(name='pin')
        for i, x in enumerate(np.asarray(pin).tolist()):
            if x > .01:
                vg.add([i], float(x), 'REPLACE')
    md = o.modifiers.new('cloth', 'CLOTH')
    s = md.settings
    s.quality = quality
    s.mass = mass
    s.air_damping = air
    s.tension_stiffness = s.compression_stiffness = stiff
    s.shear_stiffness = stiff * .35
    s.bending_stiffness = bend
    s.tension_damping = s.compression_damping = 5
    s.shear_damping = 5
    s.bending_damping = .5
    s.shrink_min = -grow
    s.effector_weights.gravity = gravity
    if pin is not None:
        s.vertex_group_mass = 'pin'
        s.pin_stiffness = goal
    c = md.collision_settings
    c.distance_min = gap
    c.collision_quality = 3
    c.use_self_collision = self_hit
    c.self_distance_min = .003
    md.point_cache.frame_start, md.point_cache.frame_end = 1, frames
    sc.frame_start, sc.frame_end = 1, frames
    for f in range(1, frames + 1):
        sc.frame_set(f)
    dg = bpy.context.evaluated_depsgraph_get()
    ev = o.evaluated_get(dg)
    me = ev.to_mesh()
    v = np.empty(len(me.vertices) * 3, np.float32)
    me.vertices.foreach_get('co', v)
    v = v.reshape(-1, 3).astype(float)
    ev.to_mesh_clear()
    for x in made:
        d = x.data
        bpy.data.objects.remove(x)
        bpy.data.meshes.remove(d)
    sc.frame_set(1)
    if len(v) != len(m.v) or not np.isfinite(v).all() or np.abs(v - m.v).max() > .9:
        print('CLOTH FAILED', len(v), len(m.v), np.nanmax(np.abs(v - m.v)))
        return m.copy()
    r = m.copy()
    r.v = v
    os.makedirs(os.path.dirname(keep), exist_ok=True)
    np.save(keep, v)
    return r


def push_out(m, body, gap=.004, reach=.08, n=1):
    """Lift points that sank into the body back out of it."""
    b, t, fi, c = body.bvh()
    fnorm = norm(np.cross(body.v[t[:, 1]] - body.v[t[:, 0]], body.v[t[:, 2]] - body.v[t[:, 0]]))
    v = m.v.copy()
    k = 0
    for i, p in enumerate(v.tolist()):
        loc, no, idx, d = b.find_nearest(p)
        q = A(p) - A(loc[:])
        s = q @ fnorm[idx]
        if (s < 0 and d < reach) or (s >= 0 and d < gap):
            v[i] = A(loc[:]) + fnorm[idx] * gap
            k += 1
    r = m.copy()
    r.v = v
    return r


# ------------------------------------------------------------------ pictures: seams
def thin(m, uv):
    """For each picture island: its area in the picture against its area as cloth, relative to the middle one."""
    k = islands(m.f, uv)
    t, fi, c = m.tri
    a3 = np.linalg.norm(np.cross(m.v[t[:, 1]] - m.v[t[:, 0]], m.v[t[:, 2]] - m.v[t[:, 0]]), axis=1)
    u = uv[fi[:, None], c]
    e1, e2 = u[:, 1] - u[:, 0], u[:, 2] - u[:, 0]
    a2 = np.abs(e1[:, 0] * e2[:, 1] - e1[:, 1] * e2[:, 0])
    n = k.max() + 1
    A3, A2 = np.bincount(k[fi], a3, n), np.bincount(k[fi], a2, n)
    r = A2 / np.maximum(A3, 1e-12)
    ok = r > 1e-6
    mid = np.median(r[ok]) if ok.any() else 1.0
    return k, r / mid, A3, mid


def chart(m, ids, method=None):
    """Unwrap m with a seam wherever two neighbouring faces have different ids."""
    ids = np.asarray(ids, int)
    o = to_obj(Mesh(m.v, m.f), 'uv')
    me = o.data
    ed = {}
    for i, q in enumerate(m.f.tolist()):
        q = [x for x in q if x >= 0]
        for a, b in zip(q, q[1:] + q[:1]):
            ed.setdefault((min(a, b), max(a, b)), []).append(i)
    for e in me.edges:
        fs = ed.get((min(e.vertices), max(e.vertices)), [])
        if len(fs) == 2 and ids[fs[0]] != ids[fs[1]]:
            e.use_seam = True
    vl = bpy.context.view_layer
    for x in [q for q in vl.objects if q]:
        x.select_set(False)
    o.select_set(True)
    vl.objects.active = o
    bpy.ops.object.mode_set(mode='EDIT')
    bpy.ops.mesh.select_all(action='SELECT')
    # Blender only warns when it cannot flatten a piece and leaves it as one point: such a piece has no picture
    for how in ([method] if method else ['MINIMUM_STRETCH', 'ANGLE_BASED', 'CONFORMAL']):
        bpy.ops.uv.unwrap(method=how, margin=.002)
        bpy.ops.object.mode_set(mode='OBJECT')
        r = from_mesh(o.data)
        k, q, a, mid = thin(m, r.uv)
        bad = np.flatnonzero((q < .12) & (a > 2e-4))
        if not len(bad):
            break
        print('CHART', how, 'collapsed pieces', len(bad))
        bpy.ops.object.mode_set(mode='EDIT')
    if bpy.context.mode != 'OBJECT':
        bpy.ops.object.mode_set(mode='OBJECT')
    for j, b in enumerate(bad):      # last way: look at the piece straight on
        f = np.flatnonzero(k == b)
        p = m.v[np.maximum(m.f[f], 0)]
        w = np.linalg.svd((p.reshape(-1, 3) - p.reshape(-1, 3).mean(0)), full_matrices=False)[2]
        r.uv[f] = ((p - p.reshape(-1, 3).mean(0)) @ w[:2].T) * math.sqrt(mid) + A([3.0 + 2 * j, 0])
        print('CHART projected', len(f), 'faces')
    bpy.data.objects.remove(o)
    bpy.data.meshes.remove(me)
    m.uv = r.uv
    return m


def density(m, k):
    """Same sharpness on every picture island of m: scale each island by its true size (k: per-island factor or 1)."""
    isl = islands(m.f, m.uv)
    t, fi, c = m.tri
    a3 = np.linalg.norm(np.cross(m.v[t[:, 1]] - m.v[t[:, 0]], m.v[t[:, 2]] - m.v[t[:, 0]]), axis=1)
    u = m.uv[fi[:, None], c]
    e1, e2 = u[:, 1] - u[:, 0], u[:, 2] - u[:, 0]
    a2 = np.abs(e1[:, 0] * e2[:, 1] - e1[:, 1] * e2[:, 0])
    s = np.sqrt(np.bincount(isl[fi], a3) / np.maximum(np.bincount(isl[fi], a2), 1e-12))
    m.uv = m.uv * s[isl][:, None, None] * k + (isl * 3.0)[:, None, None]
    return m


def fc(m):
    """Middle of each face."""
    q = (m.f >= 0)[..., None]
    return (m.v[m.f] * q).sum(1) / q.sum(1)


def hem(m, free, depth=.014, thick=.006, only=None):
    """Turn the open edges in, so the cloth has a thickness. Returns (mesh, free)."""
    n = m.normals()
    v, f, uv, w = [m.v], [m.f], [m.uv], [m.w]
    fr = [free]
    k = len(m.v)
    # direction into the cloth, along it, at each border point
    e = m.edges()
    if not e:
        return m, free
    look = {}
    fcent = fc(m)
    for i, q in enumerate(m.f.tolist()):
        q = [x for x in q if x >= 0]
        for a, b in zip(q, q[1:] + q[:1]):
            look[(a, b)] = i
    ins = {}
    for a, b in e:
        i = look[(a, b)]
        for x in (a, b):
            ins.setdefault(x, []).append(fcent[i] - (m.v[a] + m.v[b]) / 2)
    ids = sorted(ins) if only is None else sorted(x for x in ins if only(m.v[x]))
    mp = {x: k + j for j, x in enumerate(ids)}
    d = norm(A([np.mean(ins[x], 0) for x in ids]))
    nn = n[ids]
    d = norm(d - nn * (d * nn).sum(1, keepdims=True))
    v.append(m.v[ids] - nn * thick + d * depth)
    w.append(m.w[ids])
    fr.append(free[ids])
    q, u = [], []
    for a, b in e:
        if a in mp and b in mp:
            q.append([b, a, mp[a], mp[b]])
            i = look[(a, b)]
            fl = m.f[i].tolist()
            ua, ub = m.uv[i, fl.index(a)], m.uv[i, fl.index(b)]
            cen = m.uv[i, [z for z in range(4) if fl[z] >= 0]].mean(0)
            u.append([ub, ua, ua + (cen - ua) * .25, ub + (cen - ub) * .25])
    if q:
        f.append(A(q))
        uv.append(A(u))
    return Mesh(np.vstack(v), np.vstack(f), np.vstack(uv), np.vstack(w), None, m.tag), np.concatenate(fr)


# ------------------------------------------------------------------ garments on the body
def skirt_weights(B, p, top, knee=.5, thigh=.75, stiffc=.13):
    """Loose cloth below the hips: it follows both thighs, more the lower it hangs, and the shins only a little."""
    w = np.zeros((len(p), B.nb))
    z = p[:, 2]
    k = ss(top, top - (top - B.kn[2]) * .8, z) * thigh
    l = ss(-stiffc, stiffc, p[:, 0])
    c = ss(B.kn[2] + .10, B.kn[2] - .22, z) * knee
    for s, q in (('l', l), ('r', 1 - l)):
        w[:, B.bi['thigh_' + s]] = k * q * (1 - c)
        w[:, B.bi['calf_' + s]] = k * q * c
    w[:, B.bi['pelvis']] = 1 - k
    return w


def top(B, sleeve=1.9, hem_z=None, ease=.02, sleeve_ease=.02, cuff_ease=None, flare=.04, neck=(.0, .03), slit=None, frames=45, grow=.03, bend=.4, obstacles=None,
        levels=2, belly=.0, thigh=.75, low=1400, back=0.0, hang=.75, sim=True, gap=.004, knee=.4):
    """Shirt, kurta, blouse: from the neck to hem_z with sleeves up to `sleeve` (0 shoulder .. 1 elbow .. 2 wrist)."""
    T = B.full.keep(B.H['tights'])
    t = min(sleeve, 1.97)
    i = int(t)
    a, b = [B.sh, B.el, B.wr][i], [B.sh, B.el, B.wr][i + 1]
    P = a + (b - a) * (t - i)
    N = norm(b - a)
    nz = B.neck[2]
    z0 = max(B.crotch + .045, hem_z if hem_z is not None else -9)
    arm = lambda s: lambda c: c[0] * s > B.sh[0] * .9 and c[2] > B.crotch - .1
    pl = [(P, N, arm(1)), (P * A([-1, 1, 1]), N * A([-1, 1, 1]), arm(-1)), ((0, B.neck[1] - .06, nz + neck[0]), norm(A([0, (neck[0] - neck[1]) / .13, 1.0])), lambda c: c[2] > B.sh[2] - .02 and abs(c[0]) < B.sh[0] * .8), ((0, 0, z0), (0, 0, -1), lambda c: abs(c[0]) < B.sh[0] * 1.35 and c[2] < B.waist)]
    m = biggest(cut(T, B.bones, pl))
    m.w = m.w / (m.w.sum(1, keepdims=True) + 1e-9)
    # widen
    n = relax(m.normals(), m.f, .5, 6)
    n = norm(n)
    at = B.armt(m.v)
    ar = m.w[:, [j for j in B.arm]].sum(1)
    cu = sleeve_ease if cuff_ease is None else cuff_ease
    es = sleeve_ease + (cu - sleeve_ease) * ss(.9, max(1.0, t), at[:, 0])
    es = es * ss(-.05, .45, at[:, 0])
    z = m.v[:, 2]
    et = ease * ss(B.sh[2] + .03, B.chest - .02, z) + .003 + (belly * np.exp(-((z - B.waist - .02) / .1) ** 2) * ss(.02, -.05, m.v[:, 1]))
    v = m.v + n * (et * (1 - ar) + (es + .003) * ar)[:, None]
    # below the chest the cloth hangs straight, not along the waist
    tz = ss(B.chest, B.waist + .04, z) * (1 - ar) * hang
    q = m.v[(np.abs(z - B.chest) < .05) & (ar < .3)]
    c = A([0, (q[:, 1].min() + q[:, 1].max()) / 2])
    ang = np.arctan2(v[:, 1] - c[1], v[:, 0])
    rad = np.hypot(v[:, 0], v[:, 1] - c[1])
    ax, ay = np.abs(q[:, 0]).max() + ease * .6, (q[:, 1].max() - q[:, 1].min()) / 2 + ease * .6
    want = 1 / np.sqrt((np.cos(ang) / ax) ** 2 + (np.sin(ang) / ay) ** 2) * .97
    rad2 = rad + np.maximum(want - rad, 0) * tz
    v[:, 0], v[:, 1] = np.cos(ang) * rad2 + v[:, 0] - np.cos(ang) * rad, c[1] + np.sin(ang) * rad2
    m.v = v
    # the part below the hips
    if hem_z is not None and hem_z < z0 - .02:
        lp = max(m.loops(), key=lambda l: -np.mean(m.v[l, 2]))
        lp = [i for i in lp]
        r0 = m.v[lp]
        r0[:, 2] = z0
        m.v[lp] = r0
        cc = r0.mean(0)
        an = np.arctan2(r0[:, 1] - cc[1], r0[:, 0])
        o = np.argsort(an)
        lp, r0, an = [lp[i] for i in o], r0[o], an[o]
        nr = max(2, int(round((z0 - hem_z) / .05)))
        rings = []
        R0 = np.hypot(r0[:, 0], r0[:, 1] - cc[1])
        for k in range(1, nr + 1):
            zz = z0 + (hem_z - z0) * k / nr
            h, c2 = B.outline(zz, an)
            h = h - (np.cos(an) * 0 + np.sin(an) * (cc[1] - c2[1]))
            fl = flare * (k / nr) * (1 + back * np.maximum(np.sin(an), 0))
            r = np.maximum(R0 * (1 - .02 * k / nr), h + .012) + fl
            rings.append(np.stack([np.cos(an) * r, cc[1] + np.sin(an) * r, np.full(len(an), zz)], 1))
        G = A(rings)
        K = len(lp)
        n0 = len(m.v)
        idx = np.vstack([A(lp)[None], n0 + np.arange(nr * K).reshape(nr, K)])
        V = [m.v, G.reshape(-1, 3)]
        cols = np.arange(K)
        F = []
        cut_c = {}
        if slit is not None:   # open sides: the front and the back hang on their own
            ks = min(range(nr + 1), key=lambda k: abs((z0 + (hem_z - z0) * k / nr) - slit))
            ks = max(ks, 0)
            for tgt in (0.0, pi):
                j = int(np.argmin(np.abs(np.angle(np.exp(1j * (an - tgt))))))
                extra = G[ks:, j] + 0
                e0 = n0 + nr * K + sum(len(x[1]) for x in cut_c.values())
                cut_c[j] = (e0, extra)
                V.append(extra)
        for k in range(nr):
            for j in cols:
                j2 = (j + 1) % K
                a_, b_, c_, d_ = idx[k, j], idx[k, j2], idx[k + 1, j2], idx[k + 1, j]
                if j in cut_c:   # this column's face takes its own copy of the slit points
                    e0, ex = cut_c[j]
                    if k + 1 > ks:
                        d_ = e0 + (k + 1 - ks - 1)
                    if k > ks:
                        a_ = e0 + (k - ks - 1)
                F.append([a_, d_, c_, b_])
        v2 = np.vstack(V)
        w2 = np.vstack([m.w, np.zeros((len(v2) - len(m.v), B.nb))])
        new = np.arange(len(v2)) >= len(m.v)
        w2[new] = skirt_weights(B, v2[new], z0 + .02, knee=knee, thigh=thigh)
        m = Mesh(v2, np.vstack([m.f, A(F)]), None, w2)
        # soften the join of the two kinds of weight
        zz = m.v[:, 2]
        near = ss(z0 + .14, z0, zz) * (m.w[:, B.arm].sum(1) < .2)
        sk = skirt_weights(B, m.v, z0 + .02, knee=knee, thigh=thigh)
        m.w = m.w * (1 - near[:, None]) + sk * near[:, None]
        # outward side out
        nn = m.normals()
        if (nn[n0:, :2] * (m.v[n0:, :2] - cc[:2])).sum() < 0:
            m.f[len(m.f) - len(F):] = m.f[len(m.f) - len(F):][:, ::-1]
    m.at['c'] = m.v.copy()
    hi = subdivide(m, levels)
    if sim:
        pin = ss(nz - .045, nz + .005, hi.at['c'][:, 2] + np.abs(hi.at['c'][:, 0]) * .15) * (np.abs(hi.at['c'][:, 0]) < B.sh[0])
        hi = drape(hi, obstacles or [B.skin], pin, frames, grow, bend, gap=gap)
    return finish_cloth(B, m, hi, low, z0)


def finish_cloth(B, m, hi, low, z0=None, fix=2):
    """The light mesh: the cage laid on the hung cloth, thinned to `low` triangles."""
    s = relax(hi.v, hi.f, .5, 3)
    lo = m.copy()
    lo.v = s[:len(m.v)].copy()
    d = np.linalg.norm(hi.v[:len(m.v)] - m.v, axis=1)
    lo.at = {'c': m.at['c']}
    lo2 = decimate_c(lo, low, B.bones)
    return lo2, hi


def decimate_c(m, tris, bones, keep=None):
    """decimate, but keeps the resting place 'c'."""
    if m.ntri() <= tris:
        return m
    r = decimate(m, tris, bones, keep)
    if 'c' in m.at:
        r.at['c'] = borrow(m, r.v, m.at['c'])
    return r


def legs(B, waist=None, end=1.95, ease=.02, knee_ease=None, end_ease=None, extra=0.0, frames=40, grow=.03, bend=.4, low=1200, levels=2, sim=True, pinz=.05, obstacles=None, crotch=0.0, gap=.004):
    """Trousers: from the waist to `end` (1 knee .. 2 ankle). extra: cloth longer than the leg, which gathers at the ankle."""
    T = B.full.keep(B.H['tights'])
    waist = B.waist if waist is None else waist
    ax = [B.J['thigh_l'][0], B.kn, B.an]
    i = min(int(end), 1)
    d = norm(ax[i + 1] - ax[i])
    P = ax[i] + (ax[i + 1] - ax[i]) * (end - i)
    m = cut(T, B.bones, [((0, 0, waist), (0, 0, 1), None), (P, d, lambda c: c[0] > 0), (P * A([-1, 1, 1]), d * A([-1, 1, 1]), lambda c: c[0] < 0)])
    # the hands may hang lower than the waist cut
    m = m.keep(~((m.w[:, B.arm].sum(1) > .3)[m.f] & (m.f >= 0)).any(1))
    m = biggest(m)
    n = norm(relax(m.normals(), m.f, .5, 5))
    lt = B.legt(m.v)
    ke, ee = ease if knee_ease is None else knee_ease, ease if end_ease is None else end_ease
    t = lt[:, 0]
    e = np.where(t < 1, ease + (ke - ease) * ss(.1, 1, t), ke + (ee - ke) * ss(1, max(1.05, end), t))
    e = e * ss(waist + .005, waist - .09, m.v[:, 2]) + .004
    m.v = m.v + n * e[:, None]
    if crotch:
        k = np.exp(-(m.v[:, 0] / .07) ** 2) * np.exp(-((m.v[:, 2] - B.crotch) / .06) ** 2)
        m.v[:, 2] -= crotch * k
    if extra:   # too long: it will push up in rings above the foot
        k = ss(1.0, end, t)[:, None] * extra
        m.v = m.v + k * d * A([1, 1, 1]) * np.where(m.v[:, :1] < 0, A([[-1, 1, 1]]), 1)
    m.at['c'] = m.v.copy()
    hi = subdivide(m, levels)
    if sim:
        c = hi.at['c']
        pin = np.maximum(ss(waist - pinz, waist - .01, c[:, 2]), ss(end - .10, end - .01, B.legt(c)[:, 0]) * .9 * (1 if extra else 0))
        if extra:   # push the ends up to where the ankle is
            hi2 = hi.copy()
            k = ss(1.0, end, B.legt(c)[:, 0])[:, None] * extra
            hi2.v = hi.v - k * d * np.where(hi.v[:, :1] < 0, A([[-1, 1, 1]]), 1)
            hi = hi2
        hi = drape(hi, obstacles or [B.skin], pin, frames, grow + (extra * .8 if extra else 0), bend, gap=gap)
    return finish_cloth(B, m, hi, low)


def ring_skirt(B, z_top, z_hem, r_hem, folds=16, depth=.05, cols=48, rows=9, gather=.6, r_top=None, seed=0, lift=0.0, shape=1.0, sit=None, thigh=.6, knee=.5, low=None, fine=6, tilt=0.0, wave=1.0, power=1.25):
    """A gathered skirt: folds grow from the waist to the hem. Returns (light, fine) with at['c'] = (angle, 0..1 down, 0)."""
    rng = np.random.default_rng(seed)
    ph = rng.random(6) * 2 * pi

    def build(nc, nr):
        a = np.arange(nc) / nc * 2 * pi
        k = np.linspace(0, 1, nr)
        P, C = [], []
        # folds wander a little and are not all the same width
        aw = a + .10 * np.sin(2 * a + ph[0]) + .06 * np.sin(3 * a + ph[1]) + .03 * np.sin(5 * a + ph[2])
        fold = np.cos(folds * aw)
        fold = np.sign(fold) * np.abs(fold) ** .8
        amp = 1 + .35 * np.sin(3 * a + ph[3]) + .25 * np.sin(5 * a + ph[4])
        prev = None
        for t in k:
            z = z_top + (z_hem - z_top) * t
            h, c = B.outline(z, a, .035)
            h0, c0 = B.outline(z_top, a, .03)
            base = h0 + .017 if r_top is None else r_top
            r = base + (r_hem - base.mean()) * (t ** power * shape)
            r = np.maximum(r, h + .014 + depth * .3 * t)
            r = r if prev is None else np.maximum(r, prev * .985)
            prev = r
            fd = depth * (gather * .22 + t ** 1.1) * amp * fold * wave
            fd = fd * np.where(t < .02, .3, 1)
            rr = np.maximum(r + fd, h + .008)
            cy = c0[1] + tilt * t
            hemz = lift * np.cos(a * 2 + ph[5]) * t + .012 * t * fold
            P.append(np.stack([np.cos(a) * rr, cy + np.sin(a) * rr, z + hemz], 1))
            C.append(np.stack([a, np.full(nc, t), np.zeros(nc)], 1))
        return A(P), A(C)
    out = []
    for nc, nr in ((cols, rows), (cols * fine, rows * 4)):
        P, C = build(nc, nr)
        # an extra column so the picture runs once round without a jump
        P, C = np.concatenate([P, P[:, :1]], 1), np.concatenate([C, C[:, :1] + A([2 * pi, 0, 0])], 1)
        U = C[..., :2] * A([1 / (2 * pi), -1]) + A([0, 1])
        m = grid(P, uv=U, flip=True)
        m.at['c'] = C.reshape(-1, 3)
        m.w = skirt_weights(B, m.v, z_top, knee=knee, thigh=thigh)
        out.append(m)
    return out


def ribbon(path, normal, width, n_across=5, fine=4, folds=3, depth=.008, taper=None, thick=.0, bones=None, B=None, src=None, seed=0, curl=0.0):
    """A long cloth along a path (dense points) lying on a surface with the given normals. Returns (light, fine);
    at['c'] = (metres along, 0..1 across, 0)."""
    p = np.asarray(path, float)
    nn = norm(np.asarray(normal, float))
    t = norm(np.gradient(p, axis=0))
    s = norm(np.cross(nn, t))
    L = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))])
    wd = np.broadcast_to(np.asarray(width, float), (len(p),)) * (1 if taper is None else taper(L / L[-1]))
    rng = np.random.default_rng(seed)
    ph = rng.random(4) * 6.28
    out = []
    for na, st in ((n_across, max(1, int(round(len(p) / 26)))), (n_across * fine, 1)):
        i = np.unique(np.concatenate([np.arange(0, len(p), st), [len(p) - 1]]))
        x = np.linspace(0, 1, na)
        P, C = [], []
        for j in i:
            f = np.cos(x * folds * 2 * pi + ph[0] + .8 * np.sin(L[j] * 5 + ph[1])) * depth * (1 + .4 * np.sin(L[j] * 9 + ph[2] + x * 7))
            P.append(p[j] + s[j] * ((x - .5) * wd[j])[:, None] + nn[j] * (f + depth - curl * (2 * x - 1) ** 2)[:, None])
            C.append(np.stack([np.full(na, L[j]), x, np.zeros(na)], 1))
        P, C = A(P), A(C)
        m = grid(P, uv=np.stack([C[..., 1] * wd.max(), C[..., 0]], -1))
        if (m.normals() * np.repeat(nn[i], na, 0)).sum() < 0:
            m = grid(P, uv=np.stack([C[..., 1] * wd.max(), C[..., 0]], -1), flip=True)
        m.at['c'] = C.reshape(-1, 3)
        out.append(m)
    return out


def skin_weights(B, m, smooth=4, only=None, src=None):
    """Weights from the nearest skin (or from another garment src), softened."""
    s = src or B.skin
    if only is not None:
        s = s.keep(only(s))
    w = borrow(s, m.v, s.w)
    if smooth:
        w = relax(w, m.f, .6, smooth)
    m.w = four(w)
    return m


def four(w):
    big = np.argsort(-w, 1)[:, :4]
    k = np.zeros_like(w)
    np.put_along_axis(k, big, np.take_along_axis(w, big, 1), 1)
    k[k < .01] = 0
    return k / (k.sum(1, keepdims=True) + 1e-9)


def rigid(B, m, bone, k=1.0):
    m.w = np.zeros((len(m.v), B.nb))
    m.w[:, B.bi[bone]] = 1
    return m
