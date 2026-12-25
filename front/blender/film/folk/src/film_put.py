# The film version of the people, part 4: from arrays to a Blender scene.
import bpy, math, os, pickle
import numpy as np
import film_moves as FM
from film_moves import C, V
from mathutils import Matrix, Vector

pi = math.pi
lin = lambda c: np.where(np.asarray(c) <= .04045, np.asarray(c) / 12.92, ((np.maximum(np.asarray(c), 0) + .055) / 1.055) ** 2.4)


def skin(v, w, D, H, h):
    """Points v (n, 3) with weights w moved by world turns D (bones, 3, 3) and joint places H, for one moment. All in Blender axes."""
    R = np.einsum('ab,nbc,dc->nad', C.T, D, C.T)          # C.T @ D @ C
    T = (H - np.einsum('nij,nj->ni', D, h)) @ C
    M = np.concatenate([R, T[:, :, None]], 2).reshape(len(D), 12)
    q = (w @ M).reshape(-1, 3, 4)
    return np.einsum('nij,nj->ni', q[:, :, :3], v) + q[:, :, 3]


def new_mesh(name, v, f, corner=None, smooth=True, mats=(), mi=None):
    """corner: {name: (faces, 4, 2)} pictures. f may hold -1 as a fourth corner."""
    me = bpy.data.meshes.new(name)
    f = np.asarray(f)
    ok = f >= 0
    n = ok.sum(1)
    me.vertices.add(len(v))
    me.vertices.foreach_set('co', np.asarray(v, np.float32).ravel())
    me.loops.add(int(n.sum()))
    me.loops.foreach_set('vertex_index', f[ok].astype(np.int32))
    me.polygons.add(len(f))
    me.polygons.foreach_set('loop_start', np.concatenate([[0], np.cumsum(n)[:-1]]).astype(np.int32))
    if mi is not None:
        me.polygons.foreach_set('material_index', np.asarray(mi, np.int32))
    for k, u in (corner or {}).items():
        l = me.uv_layers.new(name=k)
        l.data.foreach_set('uv', np.asarray(u, np.float32)[ok].ravel())
    for m in mats:
        me.materials.append(m)
    me.update(calc_edges=True)
    me.validate(clean_customdata=False)
    if smooth:
        me.polygons.foreach_set('use_smooth', np.ones(len(me.polygons), bool))
    return me


def point_attr(me, name, x):
    x = np.asarray(x, np.float32)
    kind, slot = {1: ('FLOAT', 'value'), 2: ('FLOAT_VECTOR', 'vector')}[x.ndim]
    a = me.attributes.new(name, kind, 'POINT')
    a.data.foreach_set(slot, x.ravel())


def groups(o, bones, w):
    for j, b in enumerate(bones):
        i = np.nonzero(w[:, j] > 1e-4)[0]
        if len(i):
            g = o.vertex_groups.new(name=b)
            x = w[i, j]
            for val in np.unique(np.round(x, 3)):
                g.add(i[np.round(x, 3) == val].tolist(), float(val), 'REPLACE')


def strip(d, mv, neutral, path, at):
    c, r, D, H, Q, L, note = FM.solve(d, mv, neutral)
    strip2(d, dict(D=D, H=H, h=r.h, cloth={}), path, at)


def strip2(d, s, path, at):
    """Quick grey picture of the whole person, no materials."""
    D, H, h, cl = s['D'], s['H'], s['h'], s['cloth']
    sc = bpy.data.scenes.new('s')
    W = 1.5
    k = 0
    for row, yaw in enumerate((0, 70)):
        for i, f in enumerate(at):
            j = int(round(f)) + FM.LEAD
            R = np.array(Matrix.Rotation(math.radians(yaw), 3, 'Z'))
            for ip, p in enumerate(d['parts']):
                if p['kind'] == 'strands' or p['name'] in ('stitch', 'gums', 'teeth'):
                    continue
                v = cl[ip][j] if ip in cl else p['v'] if p.get('ground') else skin(p['v'], p['w'], D[j], H[j], h)
                me = new_mesh('m', v @ R.T + [i * W, 0, -row * 2.35], p['f'])
                col = p['col'].mean(0) if p['kind'] == 'solid' else {'skin': (.45, .28, .2), 'hair': (.04, .03, .03), 'shoe': (.4, .36, .3)}.get(p['cls'], (.62, .12, .10) if p['name'] in ('skirt', 'odhni', 'sash', 'sashend', 'turban', 'dupatta', 'scarf', 'veil') else (.62, .60, .55))
                a = me.color_attributes.new('Col', 'FLOAT_COLOR', 'POINT')
                a.data.foreach_set('color', np.tile(np.float32([*lin(col), 1]), len(v)))
                o = bpy.data.objects.new('m', me)
                sc.collection.objects.link(o)
    n = len(at)
    cam = bpy.data.cameras.new('c')
    cam.type = 'ORTHO'
    cam.ortho_scale = max(n * W, 2 * 2.35)
    co = bpy.data.objects.new('c', cam)
    co.location = ((n - 1) * W / 2, -12, -.18)
    co.rotation_euler = (math.radians(90), 0, 0)
    sc.collection.objects.link(co)
    sc.camera = co
    sc.render.engine = 'BLENDER_WORKBENCH'
    sh = sc.display.shading
    sh.light, sh.color_type, sh.show_cavity, sh.cavity_type, sh.show_shadows, sh.shadow_intensity = 'STUDIO', 'VERTEX', True, 'BOTH', True, .4
    sc.display.render_aa = '8'
    sh.background_type = 'VIEWPORT'
    sh.background_color = (.8, .8, .82)
    sc.render.resolution_x, sc.render.resolution_y = 1900, int(1900 * 2 * 2.35 / (n * W))
    sc.render.filepath = path
    sc.view_settings.view_transform = 'Standard'
    bpy.ops.render.render(write_still=True, scene=sc.name)
    print('STRIP', path, flush=True)
    bpy.data.scenes.remove(sc)


# ------------------------------------------------------------------ a finished person
import film_mats as X
from film_moves import LEAD
import moves as M

KEYS = range(FM.F0, FM.F1 + 1, 2)


def rim(p, V_, N_=None, r=.0011):
    """A turned and stitched edge: a thin rolled hem along every open edge of the cloth. Returns what never changes; hem_points gives the points."""
    f = p['f']
    e, own = [], []
    for k in range(4):
        a, b = f[:, k], np.where((k == 3) | (f[:, min(k + 1, 3)] < 0), f[:, 0], f[:, (k + 1) % 4])
        ok = a >= 0
        e.append(np.stack([a, b], 1)[ok])
        own.append(np.stack([np.nonzero(ok)[0], np.full(ok.sum(), k)], 1))
    e, own = np.concatenate(e), np.concatenate(own)
    n = len(V_)
    key, rev = e[:, 0].astype(np.int64) * n + e[:, 1], e[:, 1].astype(np.int64) * n + e[:, 0]
    q = ~np.isin(key, rev)
    e, own = e[q], own[q]
    return e, own


def vnormals(v, f):
    t = np.concatenate([f[:, :3], f[f[:, 3] >= 0][:, [0, 2, 3]]])
    n = np.cross(v[t[:, 1]] - v[t[:, 0]], v[t[:, 2]] - v[t[:, 0]])
    out = np.stack([np.bincount(t.ravel(), np.repeat(n[:, i], 3), len(v)) for i in range(3)], 1)
    return out / np.maximum(np.linalg.norm(out, axis=1, keepdims=True), 1e-20)


def hem_points(v, f, e, r):
    """Rings of four points round each edge point of the cloth."""
    idx, inv = np.unique(e, return_inverse=True)
    inv = inv.reshape(e.shape)
    t = np.zeros((len(idx), 3))
    d = v[e[:, 1]] - v[e[:, 0]]
    d /= np.maximum(np.linalg.norm(d, axis=1, keepdims=True), 1e-9)
    for k in (0, 1):
        for i in range(3):
            t[:, i] += np.bincount(inv[:, k], d[:, i], len(idx))
    t /= np.maximum(np.linalg.norm(t, axis=1, keepdims=True), 1e-9)
    n = vnormals(v, f)[idx]
    o = np.cross(n, t)
    a = np.arange(4) / 4 * 2 * pi
    return (v[idx][:, None] + r * (np.cos(a)[None, :, None] * o[:, None] + np.sin(a)[None, :, None] * n[:, None])).reshape(-1, 3), idx, inv


def with_hem(p, r):
    """The part again, with its rolled edges as part of the mesh: arrays, and a function for moved points."""
    e, own = rim(p, p['v'])
    f = p['f']
    if not len(e):
        return p, lambda v: v
    h, idx, inv = hem_points(p['v'].astype(float), f, e, r)
    n = len(p['v'])
    a, b = inv[:, 0] * 4 + n, inv[:, 1] * 4 + n
    k = np.arange(4)
    F = np.stack([a[:, None] + k, b[:, None] + k, b[:, None] + (k + 1) % 4, a[:, None] + (k + 1) % 4], 2).reshape(-1, 4)
    F = F[:, ::-1]
    q = dict(p)
    q['v'], q['f'], q['w'] = np.concatenate([p['v'], h]).astype(np.float32), np.concatenate([f, F]).astype(np.int32), np.concatenate([p['w'], np.repeat(p['w'][idx], 4, 0)])
    nx = np.where((own[:, 1] == 3) | ((own[:, 1] == 2) & (f[own[:, 0], 3] < 0)), 0, own[:, 1] + 1)
    for u in ('uv', 'm'):
        A_, B_ = p[u][own[:, 0], own[:, 1]], p[u][own[:, 0], nx]
        # the picture just inside the edge, so the hem keeps the colour of the border
        w = np.stack([B_, A_, A_, B_], 1)[:, None].repeat(4, 1).reshape(-1, 4, 2)
        w = w[:, ::-1][:, [1, 2, 3, 0]] * 1.
        q[u] = np.concatenate([p[u], w]).astype(np.float32)
    q['at'] = {}
    return q, lambda v: np.concatenate([v, hem_points(np.asarray(v, float), f, e, r)[0]])


def tube(P, r, seg=14, ends=True):
    """A round bar along the points P, radius r (one or for each point)."""
    P = np.asarray(P, float)
    r = np.broadcast_to(np.asarray(r, float), (len(P),))
    t = np.gradient(P, axis=0)
    t /= np.linalg.norm(t, axis=1, keepdims=True)
    u = np.array([0, 0, 1.]) if abs(t[0, 2]) < .8 else np.array([1., 0, 0])
    s = np.cross(t, u)
    s /= np.linalg.norm(s, axis=1, keepdims=True)
    w = np.cross(s, t)
    a = np.arange(seg) / seg * 2 * pi
    v = P[:, None] + r[:, None, None] * (np.cos(a)[None, :, None] * s[:, None] + np.sin(a)[None, :, None] * w[:, None])
    v = v.reshape(-1, 3)
    i, j = np.arange(len(P) - 1)[:, None] * seg, np.arange(seg)
    k = (j + 1) % seg
    f = np.stack([i + j, i + seg + j, i + seg + k, i + k], 2).reshape(-1, 4)
    if ends:
        n = len(v)
        v = np.concatenate([v, P[:1], P[-1:]])
        l = (len(P) - 1) * seg
        f = np.concatenate([f, np.stack([np.full(seg, n), j, k, j * 0 - 1], 1), np.stack([np.full(seg, n + 1), l + k, l + j, j * 0 - 1], 1)])
    return v, f


def bar(p0, d, prof, seg=16):
    """A turned stick: prof (distance along d, radius)."""
    prof = np.asarray(prof, float)
    return tube(np.asarray(p0) + np.asarray(d)[None] * prof[:, :1], prof[:, 1], seg)


def solid(name, cls, v, f, col, w):
    return dict(kind='solid', cls=cls, name=name, v=np.asarray(v, np.float32), f=np.asarray(f, np.int32), w=w, col=np.broadcast_to(np.asarray(col, np.float32), (len(v), 3)), at={}, ground=False)


def hand_frame(s, q):
    """Palm, fingers, out of the palm, towards the thumb, in the standing pose and Blender's axes."""
    F, N = s['hd'][q], s['pn'][q]
    T = np.cross(F, N) * (1 if q == 'r' else -1)
    return s['palm'][q] @ C, F @ C, N @ C, T @ C


def things(d, s, move):
    """What the hands hold."""
    out = []
    nb = len(d['bones'])

    def held(q, n):
        w = np.zeros((n, nb), np.float32)
        w[:, d['bones'].index('hand_' + q)] = 1
        return w
    lift = 0
    if s['sticks']:
        for q in 'lr':
            P, F, N, T = hand_frame(s, q)
            o = P + N * .002
            pr = [(-.105, .002), (-.104, .0085), (-.098, .0115), (-.09, .0118), (.0, .0112), (.27, .0098), (.300, .0095), (.312, .0075), (.3145, .002)]
            x = np.array(pr)
            k = np.linspace(-.105, .3145, 90)
            prof = np.stack([k, np.interp(k, x[:, 0], x[:, 1])], 1)
            v, f = bar(o, T, prof)
            z = np.append(np.repeat(k, 16), [k[0], k[-1]])
            col = np.tile(np.float32([.42, .045, .035]), (len(v), 1))
            for a, b, c in ((-.10, -.082, (.70, .50, .18)), (-.060, -.056, (.70, .50, .18)), (.10, .118, (.70, .50, .18)), (.124, .128, (.07, .16, .12)), (.225, .243, (.70, .50, .18)), (.249, .253, (.07, .16, .12)), (.288, .32, (.70, .50, .18))):
                col[(z >= a) & (z <= b)] = c
            out.append(solid('stick', 'bangle', v, f, col, held(q, len(v))))
    if s['phone']:
        q = s['phone']
        P, F, N, T = hand_frame(s, q)
        # long side towards the fingers, its back against the palm's fingers
        o, u, v_, n = P + N * .012 + F * .030, F, T, N
        a, b, h = .076, .037, .0042
        t = np.arange(64) / 64 * 2 * pi
        e = 5.
        x, y = np.sign(np.cos(t)) * np.abs(np.cos(t)) ** (2 / e) * a, np.sign(np.sin(t)) * np.abs(np.sin(t)) ** (2 / e) * b
        rows = []
        for k, z in ((.0, -h), (.95, -h), (.985, -h * .8), (1., -h * .4), (1., h * .4), (.985, h * .8), (.95, h), (0., h)):
            rows.append(o + u * (x * k)[:, None] + v_ * (y * k)[:, None] + n * z)
        V_ = np.concatenate(rows)
        i, j = np.arange(len(rows) - 1)[:, None] * 64, np.arange(64)
        f = np.stack([i + j, i + (j + 1) % 64, i + 64 + (j + 1) % 64, i + 64 + j], 2).reshape(-1, 4)
        out.append(solid('phone', 'gloss', V_, f, (.03, .032, .036), held(q, len(V_))))
        for (cx, cy) in ((.052, .018), (.052, .000)):       # two camera eyes on the back
            vv, ff = tube([o + u * cx + v_ * cy - n * h, o + u * cx + v_ * cy - n * (h + .0016)], .0068, 24)
            out.append(solid('phone', 'lens', vv, ff, (.012, .012, .016), held(q, len(vv))))
    if s['drum'] is not None:
        at, k = s['drum']
        o = np.asarray(at) @ C
        x = np.array([1., 0, 0])
        L, R0, R1 = .295 * k, .195 * k, .232 * k
        z = np.linspace(-L, L, 41)
        rr = R0 + (R1 - R0) * (1 - (z / L) ** 2) ** .8
        v, f = tube(o + x * z[:, None], rr, 72)
        root = np.zeros((1, nb), np.float32)
        base = np.tile(np.float32([.40, .12, .045]), (len(v), 1))
        G_ = lambda name, cls, v, f, c: out.append({**solid(name, cls, v, f, c, np.repeat(root, len(v), 0)), 'ground': True})
        G_('drum', 'wood', v, f, base)
        a = np.arange(73) / 72 * 2 * pi
        ring = lambda x0, r: np.stack([np.full(len(a), o[0] + x0), o[1] + np.cos(a) * r, o[2] + np.sin(a) * r], 1)
        for sgn in (-1, 1):
            G_('drum rim', 'thread', *tube(ring(sgn * (L - .004), R0 + .012), .012, 12, False), (.62, .48, .30))
            G_('drum rim', 'steel', *tube(ring(sgn * (L - .040), R0 + .016), .004, 8, False), (.55, .50, .44))
            q = np.linspace(0, 1, 14)
            hv = np.concatenate([np.stack([np.full(72, o[0] + sgn * (L + .003 + .004 * (1 - t * t))), o[1] + np.cos(a[:-1]) * (R0 + .008) * t, o[2] + np.sin(a[:-1]) * (R0 + .008) * t], 1) for t in q])
            i, j = np.arange(13)[:, None] * 72, np.arange(72)
            hf = np.stack([i + j, i + (j + 1) % 72, i + 72 + (j + 1) % 72, i + 72 + j], 2).reshape(-1, 4)
            t = np.repeat(q, 72)
            hc = np.float32([.70, .58, .42]) * (1 - .45 * np.exp(-((t - .1) / .32) ** 2))[:, None]
            G_('drum skin', 'hide', hv, hf if sgn < 0 else hf[:, ::-1], hc)
        zig = []           # the cords that hold both skins tight
        n = 14
        for j in range(n * 2 + 1):
            an = j / (n * 2) * 2 * pi
            zig.append(o + np.array([(-1 if j % 2 else 1) * (L - .035), math.cos(an) * (R0 + .017), math.sin(an) * (R0 + .017)]))
        zig = np.array(zig)
        pts = []
        for p0, p1 in zip(zig[:-1], zig[1:]):
            q = np.linspace(0, 1, 13)[:-1, None]
            l = p0 + (p1 - p0) * q
            y = l - o
            rad = np.hypot(y[:, 1], y[:, 2])
            need = R0 + (R1 - R0) * (1 - (y[:, 0] / L) ** 2).clip(0) ** .8 + .004
            l[:, 1:] = o[1:] + y[:, 1:] * (need / rad)[:, None]
            pts.append(l)
        G_('drum cord', 'thread', *tube(np.concatenate(pts), .0032, 6), (.66, .56, .40))
        st_ = math.radians(M.STICK)
        for q in 'lr':
            P, F, N, T = hand_frame(s, q)
            dr = math.cos(st_) * T + math.sin(st_) * F
            o_ = P + N * .012
            pr = [(-.08, .002), (-.079, .0085), (-.05, .0095), (.1, .0085), (.28, .0075), (.300, .010), (.318, .0095), (M.GRIP, .002)] if q == 'r' else [(-.08, .002), (-.079, .0055), (.0, .0055), (.2, .0042), (.315, .0032), (M.GRIP, .0012)]
            v, f = bar(o_, dr, pr, 14)
            out.append(solid('drumstick', 'wood', v, f, (.52, .32, .15), held(q, len(v))))
    return out


def strap(d, s):
    """The drum's strap: from one end of the drum over the neck to the other, for each frame."""
    at, k = s['drum']
    o = np.asarray(at) @ C
    ms = d['measure']
    nk, ch = np.asarray(ms['neck']), ms['chest']
    i, ic = d['bones'].index('spine_03'), d['bones'].index('spine_03')
    sh = np.asarray(ms['sh'])
    pts = np.array([[.075, nk[1] - .055, nk[2] - .055], [.082, nk[1] + .012, nk[2] + .010], [.0, nk[1] + .062, nk[2] + .012]])
    pts = np.concatenate([pts, pts[:2][::-1] * [-1, 1, 1]])
    w = np.zeros((5, len(d['bones'])))
    w[:, i] = 1

    from mathutils.bvhtree import BVHTree
    on = [p for p in d['parts'] if p['name'] in ('shirt', 'collar', 'head')]
    sv, sw = np.concatenate([p['v'] for p in on]), np.concatenate([p['w'] for p in on])
    k0 = np.cumsum([0] + [len(p['v']) for p in on])
    sf = [[int(x) + int(k_) for x in q if x >= 0] for p, k_ in zip(on, k0) for q in p['f']]

    def rest(L, tree, up):
        """Off the shirt, wherever the line is in it or nearly touches it."""
        N = np.zeros_like(L)
        L = L.copy()
        for m, x in enumerate(L):
            at_, nn, _, dist = tree.find_nearest(Vector(x))
            if at_ is None:
                continue
            at_, nn = np.array(at_), np.array(nn)
            side = float((x - at_) @ nn)
            if side < up and dist < .16:
                L[m] = at_ + nn * up
            if side < .03:
                N[m] = nn * (1 - max(side, 0) / .03)
        return L, N

    def go(j):
        up = [0, 0, d['lift']]
        q = skin(pts, w, s['D'][j], s['H'][j], s['h']) + up
        tree = BVHTree.FromPolygons((skin(sv, sw, s['D'][j], s['H'][j], s['h']) + up).tolist(), sf)
        a, b = o + [.27 * k, .02, .20 * k], o + [-.27 * k, .02, .20 * k]
        P = np.stack([a, a * .5 + q[0] * .5 + [0, -.012, .0], *q, b * .5 + q[4] * .5 + [0, -.012, .0], b])
        t = np.arange(len(P))
        from film_sim import spline
        L = spline(P, t * 9, 9 * (len(P) - 1) + 1)
        for _ in range(5):
            L, N = rest(L, tree, .008)
            L[1:-1] = L[1:-1] * .5 + (L[2:] + L[:-2]) * .25
        L, N = rest(L, tree, .008)
        g = np.gradient(L, axis=0)
        g /= np.linalg.norm(g, axis=1, keepdims=True)
        c = q.mean(0) - [0, 0, .12]
        out = (L - c) * [.25, 1.5, .7]          # it lies flat on the chest and faces the front
        out = out / np.linalg.norm(out, axis=1, keepdims=True) * .25 + N
        for _ in range(4):
            out[1:-1] = out[1:-1] * .5 + (out[2:] + out[:-2]) * .25
        out -= g * (out * g).sum(1, keepdims=True)
        out /= np.linalg.norm(out, axis=1, keepdims=True)
        sd = np.cross(g, out)
        x = np.array([(-1, 0), (-.95, 1), (.95, 1), (1, 0), (.95, -1), (-.95, -1)])
        return (L[:, None] + sd[:, None] * (x[:, :1] * .021)[None] + out[:, None] * (x[:, 1:] * .0022)[None]).reshape(-1, 3)
    n = 9 * 6 + 1
    a, b = np.arange(n - 1)[:, None] * 6, np.arange(6)
    f = np.stack([a + b, a + (b + 1) % 6, a + 6 + (b + 1) % 6, a + 6 + b], 2).reshape(-1, 4)
    return go, f


def keyed(id_, action, path, frames, X_, group=None):
    """One curve for each column of X_, straight lines between frames. Works with layered actions."""
    X_ = np.asarray(X_, float).reshape(len(frames), -1)
    for k in range(X_.shape[1]):
        c = action.fcurve_ensure_for_datablock(id_, path, index=k) if hasattr(action, 'fcurve_ensure_for_datablock') else action.fcurves.new(path, index=k)
        c.keyframe_points.add(len(frames))
        c.keyframe_points.foreach_set('co', np.stack([frames, X_[:, k]], 1).ravel())
        for p in c.keyframe_points:
            p.interpolation = 'LINEAR'
        c.update()


def thin_out(p, keep):
    """Only the faces with a point worth keeping."""
    f = p['f']
    ok = (keep[np.maximum(f, 0)] & (f >= 0)).any(1)
    use = np.unique(f[ok][f[ok] >= 0])
    new = np.full(len(keep) + 1, -1)
    new[use] = np.arange(len(use))
    p['f'] = new[f[ok]].astype(np.int32)
    p['v'], p['w'] = p['v'][use], p['w'][use]
    p['at'] = {k: x[use] for k, x in p['at'].items()}
    if 'col' in p:
        p['col'] = p['col'][use]
    for k in ('uv', 'm'):
        if k in p:
            p[k] = p[k][ok]


def skeleton(d, s, name, col):
    a = bpy.data.armatures.new(name)
    o = bpy.data.objects.new(name, a)
    col.objects.link(o)
    vl = bpy.context.view_layer
    vl.objects.active = o
    bpy.ops.object.mode_set(mode='EDIT')
    for i, b in enumerate(d['bones']):
        e = a.edit_bones.new(b)
        L = max(float(np.linalg.norm(d['tail'][i] - d['head'][i])), .01)
        e.head, e.tail = (0, 0, 0), (0, L, 0)
        m = Matrix(d['rot'][i].tolist()).to_4x4()
        m.translation = d['head'][i].tolist()
        e.matrix = m
        e.length = L
        if d['parent'][i] >= 0:
            e.parent = a.edit_bones[d['bones'][d['parent'][i]]]
    bpy.ops.object.mode_set(mode='OBJECT')
    act = bpy.data.actions.new(name)
    o.animation_data_create()
    o.animation_data.action = act
    fr = np.arange(FM.F0, FM.F1 + 1)
    Q, L = s['Q'][fr + LEAD], s['L'][fr + LEAD]
    for i, b in enumerate(d['bones']):
        o.pose.bones[b].rotation_mode = 'QUATERNION'
        q = Q[:, i].copy()
        for k in range(1, len(q)):
            if (q[k] * q[k - 1]).sum() < 0:
                q[k] = -q[k]
        keyed(o, act, f'pose.bones["{b}"].rotation_quaternion', fr, q)
    keyed(o, act, 'pose.bones["pelvis"].location', fr, L)
    return o


def hairs(name, P, r, mat, col, taper=.35):
    """Real strands, as Blender hair curves."""
    n, k, _ = P.shape
    c = bpy.data.hair_curves.new(name)
    c.add_curves([k] * n)
    c.attributes['position'].data.foreach_set('vector', P.astype(np.float32).ravel()) if 'position' in c.attributes else c.position_data.foreach_set('vector', P.astype(np.float32).ravel())
    t = np.linspace(0, 1, k)
    rad = np.tile(r * (1 - (1 - taper) * t ** 2.2), n).astype(np.float32)
    a = c.attributes.get('radius') or c.attributes.new('radius', 'FLOAT', 'POINT')
    a.data.foreach_set('value', rad)
    c.materials.append(mat)
    o = bpy.data.objects.new(name, c)
    col.objects.link(o)
    return o


THIN = {'odhni', 'dupatta', 'scarf', 'end0', 'end1'}


def finish(d, s, move, folder, hem_r=.0011):
    """One person in one move, in a collection of its own called who/move."""
    who = d['who']
    from film_sim import signature
    for i, k in s['sig'].items():
        if signature(d['parts'][i]) != k:
            raise ValueError(f"the cloth of {who}/{move} ({d['parts'][i]['name']}) belongs to another build: simulate it again")
    nm = f'{who}/{move}'
    col = bpy.data.collections.new(nm)
    bpy.context.scene.collection.children.link(col)
    root = bpy.data.objects.new(nm, None)
    col.objects.link(root)
    root['asset'], root['person'], root['move'], root['first_frame'], root['last_frame'] = 'folk', who, move, FM.F0, FM.F1
    for k in 'dn':
        if f'{who}_{k}' not in bpy.data.images:
            im = bpy.data.images.load(f'{folder}/{who}_{k}.png')
            im.name = f'{who}_{k}'
            if k == 'n':
                im.colorspace_settings.name = 'Non-Color'
    ma = {}

    def mat(cls, thin=False):
        key = cls + ('t' if thin else '')
        if key not in ma:
            n = f'{who} ' + {'skin': 'skin', 'cloth': 'thin cloth' if thin else 'cloth', 'shoe': 'shoe', 'hair': 'scalp'}.get(cls, '?')
            ma[key] = bpy.data.materials.get(n) or ({'skin': X.skin_mat, 'shoe': X.shoe_mat, 'hair': X.scalp_mat}[cls](who) if cls in ('skin', 'shoe', 'hair') else X.cloth_mat(who, thin) if cls == 'cloth' else X.plain(cls))
        return ma[key]
    arm = skeleton(d, s, nm + ' rig', col)
    arm.parent, arm.location.z = root, d['lift']
    skirted = any(p['name'] == 'skirt' for p in d['parts'])
    for p in d['parts']:              # nobody sees the leg inside a trouser or the back of an eye
        if p['name'] == 'feet' and not skirted:
            thin_out(p, p['v'][:, 2] < .17)
        if p['name'] == 'eyes':
            thin_out(p, p['at']['c'][:, 1] < .22)
    parts = d['parts'] + things(d, s, move)
    fr = np.array(list(KEYS)) + LEAD
    joined_, hung = [], []
    for i, p in enumerate(parts):
        if p['kind'] == 'strands':
            continue
        cloth_ = p['kind'] == 'pic' and p['cls'] == 'cloth'
        q, again = with_hem(p, hem_r * (.7 if p['name'] in THIN else 1.)) if cloth_ else (p, None)
        if i in s['cloth']:
            hung.append((q, [again(s['cloth'][i][j]) for j in fr], mat('cloth', p['name'] in THIN)))
        elif p.get('on'):                # buttons ride on the cloth they are sewn to
            k = next((j for j in s['cloth'] if d['parts'][j]['name'] in (p['on'], 'kurta', 'shirt')), None)
            if k in s['cloth']:
                b = d['parts'][k]
                near = ((p['v'][:, None] - b['v'][None]) ** 2).sum(2).argmin(1)
                # one cloth point for each button
                isl = np.unique(np.round(p['v'][:, 2] / .02).astype(int), return_inverse=True)[1]
                for g_ in np.unique(isl):
                    near[isl == g_] = near[isl == g_][0]
                X_ = [skin(p['v'], p['w'], s['D'][j], s['H'][j], s['h']) for j in fr]
                Y_ = [skin(b['v'][near], b['w'][near], s['D'][j], s['H'][j], s['h']) for j in fr]
                hung.append((q, [x + s['cloth'][k][j][near] - y for x, y, j in zip(X_, Y_, fr)], mat(p['cls'])))
            else:
                joined_.append((q, mat(p['cls'])))
        else:
            joined_.append((q, mat(p['cls'], p['name'] in THIN)))
    if s['drum'] is not None:
        go, f = strap(d, s)
        X_ = [go(j) for j in fr]
        hung.append((solid('strap', 'leather', X_[0], f, (.20, .10, .05), None), X_, mat('leather')))

    def one(name, ps, ground):
        n0, V_, F_, U_, M_, W_, CO, CC, RE, MI, mats = 0, [], [], [], [], [], [], [], [], [], []
        for p, m in ps:
            n = len(p['v'])
            f = p['f']
            if m not in mats:
                mats.append(m)
            V_.append(p['v'])
            F_.append(np.where(f >= 0, f + n0, -1))
            U_.append(p.get('uv', np.zeros((len(f), 4, 2), np.float32)))
            M_.append(p.get('m', np.zeros((len(f), 4, 2), np.float32)))
            W_.append(p['w'])
            CO.append(lin(p['col']) if p['kind'] == 'solid' else np.ones((n, 3), np.float32))
            CC.append(p['at']['c'] if p['name'] == 'eyes' else np.zeros((n, 3), np.float32))
            MI.append(np.full(len(f), mats.index(m)))
            n0 += n
        V_ = np.concatenate(V_)
        me = new_mesh(name, V_, np.concatenate(F_), dict(UVMap=np.concatenate(U_), Cloth=np.concatenate(M_)), mats=mats, mi=np.concatenate(MI))
        if len(me.vertices) != len(V_):
            print('LOST POINTS', name)
        point_attr(me, 'Col', np.concatenate(CO))
        point_attr(me, 'c', np.concatenate(CC))
        point_attr(me, 'rest', V_)
        o = bpy.data.objects.new(name, me)
        col.objects.link(o)
        o.parent, o.location.z = root, 0 if ground else d['lift']
        if not ground:
            groups(o, d['bones'], np.concatenate(W_))
            md = o.modifiers.new('rig', 'ARMATURE')
            md.object = arm
            # sleeves and elbows: the skeleton alone pinches them like a bent hose
            soft = np.concatenate([np.full(len(p['v']), float(p['kind'] == 'pic' and p['cls'] == 'cloth' and p['name'] not in ('turban', 'cap', 'collar'))) for p, m in ps])
            if soft.any():
                g = o.vertex_groups.new(name='soft')
                g.add(np.nonzero(soft)[0].tolist(), 1., 'REPLACE')
                cs = o.modifiers.new('ease', 'CORRECTIVE_SMOOTH')
                cs.vertex_group, cs.factor, cs.iterations, cs.smooth_type, cs.use_pin_boundary = 'soft', .5, 14, 'LENGTH_WEIGHTED', False
        return o
    one(nm + ' body', [x for x in joined_ if not x[0].get('ground')], False)
    if any(x[0].get('ground') for x in joined_):
        one(nm + ' ground', [x for x in joined_ if x[0].get('ground')], True)
    for k, (p, X_, m) in enumerate(hung):
        p = {**p, 'v': np.asarray(X_[0], np.float32), 'w': np.zeros((len(X_[0]), 1))}
        rest = parts[[x['name'] for x in parts].index(p['name'])]['v'] if p['name'] in [x['name'] for x in parts] else p['v']
        me = new_mesh(f'{nm} {p["name"]}', p['v'], p['f'], dict(UVMap=p.get('uv', np.zeros((len(p['f']), 4, 2))), Cloth=p.get('m', np.zeros((len(p['f']), 4, 2)))), mats=[m])
        point_attr(me, 'Col', lin(p['col']) if p['kind'] == 'solid' else np.ones((len(p['v']), 3)))
        point_attr(me, 'rest', p['v'])
        o = bpy.data.objects.new(me.name, me)
        col.objects.link(o)
        o.parent, o.location.z = root, d['lift'] if p['name'] != 'strap' else 0
        for j, x in enumerate(X_):
            kb = o.shape_key_add(name=f'f{KEYS[j]}', from_mix=False)
            kb.data.foreach_set('co', np.asarray(x, np.float32).ravel())
            kb.interpolation = 'KEY_CARDINAL'
        ks = me.shape_keys
        ks.use_relative = False
        t = [kb.frame for kb in ks.key_blocks]
        act = bpy.data.actions.new(me.name)
        ks.animation_data_create()
        ks.animation_data.action = act
        keyed(ks, act, 'eval_time', [KEYS[0], KEYS[len(X_) - 1]], [[t[0]], [t[-1]]])
    hb = d['bones'].index('head')
    bone = arm.data.bones['head']
    for p in d['parts']:
        if p['kind'] != 'strands':
            continue
        m = X.hair_mat(who, p['look'])
        rigid = p['w'][:, hb].min() > .999
        if rigid:
            o = hairs(f'{nm} {p["name"]}', p['P'], p['r'], m, col)
            o.parent, o.parent_type, o.parent_bone = arm, 'BONE', 'head'
            o.matrix_parent_inverse = (bone.matrix_local @ Matrix.Translation((0, bone.length, 0))).inverted()
        else:
            n, k, _ = p['P'].shape
            me = bpy.data.meshes.new(f'{nm} {p["name"]}')
            i = np.arange(n * k).reshape(n, k)
            me.vertices.add(n * k)
            me.vertices.foreach_set('co', p['P'].ravel())
            me.edges.add(n * (k - 1))
            me.edges.foreach_set('vertices', np.stack([i[:, :-1], i[:, 1:]], 2).astype(np.int32).ravel())
            point_attr(me, 'thick', np.tile(p['r'] * (1 - .5 * np.linspace(0, 1, k) ** 3), n))
            me.materials.append(m)
            me.update()
            o = bpy.data.objects.new(me.name, me)
            col.objects.link(o)
            o.parent, o.location.z = root, d['lift']
            groups(o, d['bones'], p['w'])
            o.modifiers.new('rig', 'ARMATURE').object = arm
            o.modifiers.new('strands', 'NODES').node_group = strand_nodes(m)
    return col


def strand_nodes(m=None):
    """Edges into strands of hair."""
    name = 'edges to strands ' + (m.name if m else '')
    g = bpy.data.node_groups.get(name)
    if g:
        return g
    g = bpy.data.node_groups.new(name, 'GeometryNodeTree')
    g.interface.new_socket('Geometry', in_out='INPUT', socket_type='NodeSocketGeometry')
    g.interface.new_socket('Geometry', in_out='OUTPUT', socket_type='NodeSocketGeometry')
    n, l = g.nodes, g.links
    a, b, c, r, z, q = n.new('NodeGroupInput'), n.new('GeometryNodeMeshToCurve'), n.new('GeometryNodeSetCurveRadius'), n.new('GeometryNodeInputNamedAttribute'), n.new('NodeGroupOutput'), n.new('GeometryNodeSetMaterial')
    r.data_type = 'FLOAT'
    r.inputs[0].default_value = 'thick'
    q.inputs['Material'].default_value = m
    l.new(a.outputs[0], b.inputs[0])
    l.new(b.outputs[0], c.inputs[0])
    l.new(r.outputs[0], c.inputs['Radius'])
    l.new(c.outputs[0], q.inputs[0])
    l.new(q.outputs[0], z.inputs[0])
    return g
