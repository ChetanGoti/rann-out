# The film version of the people, part 5: cloth that really hangs and swings. Every skirt, scarf, veil and kurta runs through
# Blender's cloth simulation over the dancing body, from the standing pose into the dance, and is kept as points for each frame.
import bpy, math, os, struct, time
import numpy as np
import film_moves as FM
from film_put import skin, new_mesh
from film_moves import C

PRE = 34          # frames from the standing pose into the first moment of the dance
ss = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((np.asarray(x, float) - a) / (b - a), 0, 1))


def qmat(q):
    w, x, y, z = np.moveaxis(q, -1, 0)
    return np.stack([np.stack([1 - 2 * (y * y + z * z), 2 * (x * y - w * z), 2 * (x * z + w * y)], -1), np.stack([2 * (x * y + w * z), 1 - 2 * (x * x + z * z), 2 * (y * z - w * x)], -1), np.stack([2 * (x * z - w * y), 2 * (y * z + w * x), 1 - 2 * (x * x + y * y)], -1)], -2)


def forward(r, Q, L):
    """Bone turns (frames, bones, 4) and the pelvis move back to world turns and places."""
    n, b = Q.shape[:2]
    D, H = np.zeros((n, b, 3, 3)), np.zeros((n, b, 3))
    M = qmat(Q)
    for k in range(b):
        p = r.parent[k]
        P = D[:, p] if p >= 0 else np.tile(np.eye(3), (n, 1, 1))
        D[:, k] = P @ (r.R[k] @ M[:, k] @ r.R[k].T)
        H[:, k] = r.h[k] if p < 0 else H[:, p] + np.einsum('nij,j->ni', D[:, p], r.h[k] - r.h[p])
        if k == r.i['pelvis']:
            H[:, k] = r.h[k] + L @ r.R[k].T
    return D, H


def run_up(r, Q, L):
    """The standing pose, eased into the first frame of the dance."""
    t = np.clip(np.arange(PRE) / (PRE - 3), 0, 1)
    t = t * t * (3 - 2 * t)
    q0 = np.zeros_like(Q[0])
    q0[:, 0] = 1
    q1 = np.where(Q[0][:, :1] < 0, -Q[0], Q[0])
    q = q0[None] * (1 - t)[:, None, None] + q1[None] * t[:, None, None]
    q /= np.linalg.norm(q, axis=-1, keepdims=True)
    return forward(r, q, L[0][None] * t[:, None])


def pc2(path, X):
    X = np.asarray(X, np.float32)
    with open(path, 'wb') as f:
        f.write(struct.pack('<12siiffi', b'POINTCACHE2\0', 1, X.shape[1], 1., 1., X.shape[0]))
        f.write(X.tobytes())


def moving(name, f, X, tmp):
    """A mesh that follows the points X (frames, n, 3), frame 1 first."""
    me = new_mesh(name, X[0], f)
    o = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(o)
    p = f'{tmp}/{name}.pc2'
    pc2(p, X)
    m = o.modifiers.new('move', 'MESH_CACHE')
    m.cache_format, m.filepath, m.frame_start = 'PC2', p, 1
    return o


def hang(name, f, X, pin, hits, tmp, frames=None, quality=9, mass=.22, stiff=14, bend=.35, air=1.2, gap=.004, own=0., shrink=0., goal=.98, wind=None, gravity=1., damp=5., rest=None, friction=8):
    """X: where the cloth would go if it were stuck to the body. pin (n): 1 stuck, 0 free. hits: [(faces, points per frame)]."""
    t0 = time.time()
    sc = bpy.context.scene
    n = frames or len(X)
    made = []
    for k, (hf, hx) in enumerate(hits):
        o = moving(f'hit{k}', hf, hx, tmp)
        o.modifiers.new('c', 'COLLISION')
        o.collision.thickness_outer, o.collision.thickness_inner, o.collision.cloth_friction = gap, .025, friction
        made.append(o)
    o = moving(name, f, X, tmp)
    made.append(o)
    g = o.vertex_groups.new(name='pin')
    q = np.round(np.clip(pin, 0, 1), 2)
    for v in np.unique(q):
        if v > 0:
            g.add(np.nonzero(q == v)[0].tolist(), float(v), 'REPLACE')
    m = o.modifiers.new('cloth', 'CLOTH')
    s = m.settings
    s.quality, s.mass, s.air_damping = quality, mass, air
    s.tension_stiffness = s.compression_stiffness = stiff
    s.shear_stiffness, s.bending_stiffness = stiff * .4, bend
    s.tension_damping = s.compression_damping = s.shear_damping = damp
    s.bending_damping, s.shrink_min = .5, shrink
    s.vertex_group_mass, s.pin_stiffness = 'pin', goal
    s.effector_weights.gravity = gravity
    c = m.collision_settings
    c.distance_min, c.collision_quality = gap, 4
    c.use_self_collision = own > 0
    if own > 0:
        c.self_distance_min, c.self_friction = own, 3
    m.point_cache.frame_start, m.point_cache.frame_end = 1, n
    sc.frame_start, sc.frame_end = 1, n
    out = np.zeros((n, X.shape[1], 3), np.float32)
    v = np.empty(X.shape[1] * 3, np.float32)
    for k in range(1, n + 1):
        if wind:              # an evening breeze: a sideways pull that comes and goes
            g = wind[1] * (.75 + .35 * math.sin(k * .21) + .2 * math.sin(k * .53 + 1)) * min(k / PRE, 1)
            sc.gravity = (wind[0][0] * g, wind[0][1] * g, -9.81 + wind[0][2] * g)
        sc.frame_set(k)
        e = o.evaluated_get(bpy.context.evaluated_depsgraph_get())
        e.data.vertices.foreach_get('co', v)
        out[k - 1] = v.reshape(-1, 3)
    sc.gravity = (0, 0, -9.81)
    for x in made:
        d = x.data
        bpy.data.objects.remove(x)
        if d:
            bpy.data.meshes.remove(d)
    for x in [f'hit{k}' for k in range(len(hits))] + [name]:
        os.remove(f'{tmp}/{x}.pc2')
    bad = ~np.isfinite(out).all((1, 2))
    far = np.abs(out - X[:n]).max((1, 2))
    print('HUNG', name, X.shape[1], 'points', n, 'frames', round(time.time() - t0, 1), 's; furthest from the body', round(float(far[-1]), 3), 'max', round(float(far.max()), 3), 'bad', int(bad.sum()), flush=True)
    return out


def role(p, d):
    """How each hanging piece is held: (weights of the pin, what it lies on, settings) or None if it only follows the skin."""
    if p['kind'] != 'pic':
        return None
    n, m, v = p['name'], d['measure'], p['v']
    c = p['at'].get('c')
    if n in ('skirt', 'smock', 'lungi'):
        t = c[:, 1]
        big = n == 'skirt'
        return ss(.05, .012, t), ('legs', 'trousers'), dict(mass=.16 if big else .20, stiff=18, bend=.9 if big else 4., own=.0032, air=1.1, quality=8)
    if n in ('odhni', 'dupatta') and p['tag'] and p['tag'][0] == 'band':
        s = c[:, 0]
        top = ss(m['sh'][2] - .055, m['sh'][2] + .012, v[:, 2])
        pin = top
        if n == 'odhni':
            pin = np.maximum(pin, ss(.06, .01, s))
            pin = np.maximum(pin, .10 * ss(.0, .1, v[:, 2] - m['waist']) * (v[:, 1] < m['neck'][1]))
        else:
            pin = np.maximum(pin, .10 * (v[:, 1] < m['neck'][1]))
        return pin, ('body', 'blouse', 'kurta', 'skirt'), dict(mass=.12, stiff=9, bend=.12, air=1.6, own=0, quality=7, gap=.005)
    if n == 'odhni':        # a veil, held on the head
        k = ss(d['marks']['chin'] - .03, d['marks']['chin'] + .03, v[:, 2])
        return np.maximum(k, .06), ('body', 'blouse', 'skirt'), dict(mass=.13, stiff=10, bend=.15, air=1.6, own=0, quality=7, gap=.006)
    if n in ('sashend', 'end0', 'end1'):
        return ss(.07, .015, c[:, 0]), ('body', 'kurta', 'smock', 'legs'), dict(mass=.16, stiff=10, bend=.3, own=0, quality=6, gap=.005)
    if n in ('kurta', 'shirt', 'hoodie') and v[:, 2].min() < m['crotch'] + .08:
        arm = p['w'][:, [i for i, b in enumerate(d['bones']) if b[:5] in ('upper', 'lower', 'hand_')]].sum(1)
        k = ss(m['waist'] - .06, m['chest'] - .02, v[:, 2])
        return np.maximum(k, ss(.1, .5, arm)), ('legs', 'trousers', 'jeans', 'cargo'), dict(mass=.20, stiff=16, bend=.6 if n == 'kurta' else 3., own=0, air=1.0, quality=8)
    return None


def spline(x, k, n, wrap=False):
    """Curves through x, given at the places k (along axis 0) of n."""
    k = np.asarray(k)
    if wrap:
        x, k = np.concatenate([x[-2:], x, x[:3]]), np.concatenate([k[-2:] - n, k, k[:3] + n])
    q = np.arange(n)
    i = np.clip(np.searchsorted(k, q, 'right') - 1, 0, len(k) - 2)
    a, b = np.clip(i - 1, 0, None), np.clip(i + 2, None, len(k) - 1)
    h = (k[i + 1] - k[i]).astype(float)
    t = ((q - k[i]) / h).reshape(-1, *[1] * (x.ndim - 1))
    s0 = (x[i + 1] - x[a]) * (h / (k[i + 1] - k[a])).reshape(t.shape)
    s1 = (x[b] - x[i]) * (h / (k[b] - k[i])).reshape(t.shape)
    return x[i] * (1 + 2 * t) * (1 - t) ** 2 + s0 * t * (1 - t) ** 2 + x[i + 1] * t * t * (3 - 2 * t) + s1 * t * t * (t - 1)


def lattice(p):
    """A tube or a band is simulated on every second thread and drawn on all: (kept points, coarse faces, the way back) or None."""
    t = p['tag']
    if not t or t[0] not in ('ring', 'band') or len(p['v']) != t[1] * t[2]:
        return None
    # rings are stored row by row round the tube, bands along their length
    nr, nc = (t[2], t[1]) if t[0] == 'ring' else (t[1], t[2])
    ring = t[0] == 'ring'
    if nr * nc < 5000:
        return None
    pick = lambda n, last: np.unique(np.concatenate([np.arange(0, n - (0 if last else 1), 2), [n - 1] if last else []]).astype(int))
    I, J = pick(nr, True), pick(nc, not ring)
    ids = (I[:, None] * nc + J).ravel()
    a, b = len(I), len(J)
    g = np.arange(a * b).reshape(a, b)
    h = np.roll(g, -1, 1) if ring else g[:, 1:]
    g0 = g if ring else g[:, :-1]
    f = np.stack([g0[:-1], h[:-1], h[1:], g0[1:]], 2).reshape(-1, 4)

    def back(x):
        y = spline(x.reshape(a, b, 3).transpose(1, 0, 2), J, nc, ring).transpose(1, 0, 2)
        return spline(y, I, nr).reshape(-1, 3)
    return ids, f, back


n_low = lambda X: float(X[0, :, 2].min())
ORDER = ['skirt', 'smock', 'lungi', 'tee', 'shirt', 'hoodie', 'kurta', 'overshirt', 'sashend', 'end0', 'end1', 'odhni', 'dupatta']


def signature(p):
    """The cloth of one build only fits the body of the same build."""
    import hashlib
    return hashlib.md5(np.asarray(p['v'], np.float32).tobytes()).hexdigest()


def dress(d, move, neutral, tmp, wind=None, only=None):
    """All hanging pieces of a person in one move: {part number: points (frames, n, 3)} for film frames -LEAD .. F1."""
    os.makedirs(tmp, exist_ok=True)
    c, r, D, H, Q, L, note = FM.solve(d, move, neutral)
    D0, H0 = run_up(r, Q, L)
    DD, HH = np.concatenate([D0, D]), np.concatenate([H0, H])
    n = len(DD)
    follow = lambda v, w: np.stack([skin(v, w, DD[k], HH[k], r.h) for k in range(n)]).astype(np.float32)
    bv, bf, bw = d['body']
    body = follow(bv, bw)
    legs = [i for i, b in enumerate(d['bones']) if b[:5] in ('thigh', 'calf_', 'foot_', 'ball_', 'pelvi', 'spine')]
    lf = bf[(bw[:, legs].sum(1)[np.maximum(bf, 0)] > .5).all(1)]
    done, hit = {}, {}
    parts = d['parts']
    for i in sorted(range(len(parts)), key=lambda i: ORDER.index(parts[i]['name']) if parts[i]['name'] in ORDER else 99):
        p = parts[i]
        ro = role(p, d)
        if ro is None or (only and p['name'] not in only):
            continue
        pin, on, kw = ro
        X = follow(p['v'], p['w'])
        hs = []
        for o in on:
            if o in ('body', 'legs'):
                hs.append((bf if o == 'body' else lf, body))
            elif o in hit:
                hs.append(hit[o])
            else:
                for q in parts:
                    if q['name'] == o and q is not p and q['kind'] == 'pic' and not (o == 'kurta' and role(q, d)):
                        hit[o] = (q['f'], follow(q['v'], q['w']))
                        hs.append(hit[o])
                        break
        if n_low(X) < .25 - d['lift']:          # long enough to reach the ground
            g = np.float32([[-3, -3, 0], [3, -3, 0], [3, 3, 0], [-3, 3, 0]]) - [0, 0, d['lift'] - .003]
            hs.append((np.array([[0, 1, 2, 3]]), np.repeat(g[None], n, 0).astype(np.float32)))
        la = lattice(p)
        if la:
            ids, cf, back = la
            r0 = hang(p['name'], cf, X[:, ids], pin[ids], hs, tmp, wind=wind, **kw)
            # what the coarse threads cannot hold (small gathers at the band) is put back where the cloth is held
            res = np.stack([back(q) + (x - back(x[ids])) * ss(.0, .6, pin)[:, None] for q, x in zip(r0, X)]).astype(np.float32)
        else:
            res = hang(p['name'], p['f'], X, pin, hs, tmp, wind=wind, **kw)
        k = ss(.55, .98, pin)[:, None]          # what is held stays exactly where it is held
        res = (res * (1 - k) + X * k).astype(np.float32)
        hit[p['name']] = (p['f'], res)
        done[i] = res[PRE:]
    return dict(sig={i: signature(parts[i]) for i in done}, c=c, r=r, D=D, H=H, Q=Q, L=L, note=note, cloth=done)
