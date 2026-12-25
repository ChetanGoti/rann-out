# The people of Kutch, part 4: skin, face, eyes, hair, beards, plaits, turbans, shoes and small things they carry.
from folk_base import *
from folk_wear import *
from folk_paint import *


def asset(H, kind, path):
    """A stock MPFB piece (CC0) fitted to this human, as arrays with its own picture layout."""
    from bl_ext.user_default.mpfb.services.humanservice import HumanService
    o = HumanService.add_mhclo_asset(os.path.join(DATA, path), H['obj'], asset_type=kind, subdiv_levels=0, material_type='MAKESKIN')
    me = o.data
    bi = H['bi']
    m = from_mesh(me)
    w = np.zeros((len(me.vertices), len(bi)))
    gn = {g.index: bi.get(g.name) for g in o.vertex_groups}
    for i, v in enumerate(me.vertices):
        for g in v.groups:
            if gn.get(g.group) is not None:
                w[i, gn[g.group]] = g.weight
    m.w = four(w)
    m.v = m.v @ np.array(o.matrix_world.to_3x3()).T + np.array(o.matrix_world.translation)
    bpy.data.objects.remove(o)
    return m


def face_marks(B):
    H, v = B.H, B.full.v
    c, r = H['eye']
    L = H['lips']
    mid = np.abs(L[:, 0]) < .004
    s = B.skin.v
    nose = s[(np.abs(s[:, 0]) < .006) & (s[:, 2] < c[2]) & (s[:, 2] > c[2] - .06)]
    tip = nose[nose[:, 1].argmin()]
    corner = L[L[:, 0].argmax()]
    wing = s[(np.abs(s[:, 2] - tip[2]) < .008) & (s[:, 1] < tip[1] + .022) & (s[:, 0] > 0) & (s[:, 0] < .03)]
    chin = s[(np.abs(s[:, 0]) < .008) & (s[:, 1] < c[1] + .03) & (s[:, 2] < L[:, 2].min()) & (s[:, 2] > L[:, 2].min() - .06)]
    ez = c[2]
    return dict(ex=c[0], ey=c[1] - r, ez=ez, u=c[0], er=r, ec=c, tip=tip, nz=tip[2] - .008, nw=min(.02, wing[:, 0].max()), mw=corner[0], mz=corner[2], my=L[:, 1].min(), lt=L[:, 2].max(), lb=L[:, 2].min(),
                bz=ez + .017, chin=chin[:, 2].min() + .008, top=B.top, back=s[s[:, 2] > ez][:, 1].max())


def soft_group(B, name, n=2):
    x = np.zeros(len(B.full.v))
    x[B.H['grp'][name]] = 1
    return relax(x, B.full.f[B.H['body']], .5, n)


def beard_zone(F, kind='beard'):
    """How thickly face hair grows at each point, 0..1."""
    def g(P):
        x, y, z = np.abs(P[:, 0]), P[:, 1], P[:, 2]
        u = F['u']
        line = np.interp(x, [0, F['mw'] * 1.05, .050, .066, .074], [F['nz'] - .002, F['nz'] - .004, F['mz'] + .016, F['ez'] - .03, F['ez'] + .004])
        low = np.interp(x, [0, .03, .06, .08], [F['chin'] - .016, F['chin'] - .012, F['chin'] + .004, F['chin'] + .03])
        line = line + (fbm(P, 70, 2) - .5) * .012
        k = ss(line + .007, line - .013, z) * ss(low - .014, low + .010, z)
        k = k * ss(F['back'] - .060, F['back'] - .095, y)
        k = k * (.62 + .76 * fbm(P, 95, 2, 4.0)) * ss(0, .35, k)
        lip = ((x / (F['mw'] * 1.02)) ** 2 + ((z - (F['lt'] + F['lb']) / 2) / ((F['lt'] - F['lb']) * .62)) ** 2)
        k = k * ss(.85, 1.25, lip)
        mo = ss(F['mw'] * 1.30, F['mw'] * .95, x) * ss(F['nz'] + .001, F['nz'] - .004, z) * ss(F['mz'] - .004, F['mz'] + .003, z) * ss(.8, 1.1, lip)
        ch = ss(F['mw'] * .85, F['mw'] * .4, x) * ss(F['mz'], F['mz'] - .01, z)
        if kind == 'moustache':
            return mo
        if kind == 'goatee':
            return np.maximum(mo, k * ch)
        return np.maximum(k, mo)
    return g


def brow_attr(B, bm, path, thick=1.0):
    """Paint-time reader for the stock brow picture laid over the face."""
    img = image(path)
    b, t, fi, c = bm.bvh()

    def read(d):
        P = d['P']
        k = np.zeros(len(P))
        lo, hi = bm.v.min(0) - .004, bm.v.max(0) + .004
        near = np.nonzero(((P > lo) & (P < hi)).all(1))[0]
        for i in near.tolist():
            r = b.find_nearest(P[i].tolist(), .006)
            if r[0] is None:
                continue
            off = A(P[i]) - A(r[0][:])
            if np.linalg.norm(off - A(r[1][:]) * (off @ A(r[1][:]))) > .0005:      # beside the brow, not under it
                continue
            f = r[2]
            q = bary(bm.v, t[f:f + 1], A(r[0][:])[None])[0]
            uv = (bm.uv[fi[f]][c[f]] * q[:, None]).sum(0)
            k[i] = f + 0
            d.setdefault('_bu', {})[i] = uv
        if '_bu' in d:
            ids = A(list(d['_bu']))
            uv = A(list(d['_bu'].values()))
            k[:] = 0
            k[ids] = np.clip(sample(img, uv)[:, 3] * thick, 0, 1)
        return k
    return read


def skin_piece(B, mask, tris, keep=None, sym=False):
    """Bare skin for the faces of the body in mask: (light, fine)."""
    hi = B.full.keep(mask)
    return hi


def head(B, F, spec, cover=None, neck_z=None, tris=1900, scalp_open=False, brow='eyebrow001', brow_k=1.0):
    """Face, ears and neck down to the collar. cover(P): True where hair or cloth hides the skin for good."""
    H = B.H
    m = B.full.copy()
    m.at['scalp'], m.at['lips'], m.at['ears'] = soft_group(B, 'scalp', 3), soft_group(B, 'lips', 1), soft_group(B, 'ears', 2)
    lash = B.full.v[np.concatenate([H['grp']['helper-l-eyelashes-1'], H['grp']['helper-l-eyelashes-2'], H['grp']['helper-r-eyelashes-1'], H['grp']['helper-r-eyelashes-2']])]
    # the lash roots lie nearest to the eye
    c, r = H['eye']
    q = np.abs(lash[:, :1]) * [1, 0, 0] + lash * [0, 1, 1]
    dist = np.linalg.norm(q - c, axis=1)
    root = lash[dist < np.percentile(dist, 40)]
    near = np.linalg.norm(m.v - np.sign(m.v[:, :1]) * [c[0], 0, 0] - [0, c[1], c[2]], axis=1) < .035
    lid = np.full(len(m.v), .05)
    lid[near] = np.sqrt(((m.v[near][:, None] - root[None]) ** 2).sum(2).min(1))
    m.at['lid'] = lid
    z = m.v[:, 2]
    arm = m.w[:, B.arm].sum(1)
    nz = B.neck[2] + .02 if neck_z is None else neck_z
    zz = (lambda P: P[:, 2] - nz) if np.isscalar(nz) else nz
    c3 = m.v[m.f].mean(1)
    fm = H['body'] & (zz(c3) > 0) & (arm[m.f].max(1) < .5)
    if cover is not None:
        fm &= ~(cover(c3) if callable(cover) else cover)
    hi = m.keep(fm)
    lo = hi.copy()
    fr_ = np.zeros(len(lo.v))
    ex, ez, u = F['ex'], F['ez'], F['u']
    x = np.abs(lo.v[:, 0])
    front = lo.v[:, 1] < F['ey'] + .045
    fr_ = np.maximum(fr_, .85 * np.exp(-((np.hypot((x - ex) / 1.3, lo.v[:, 2] - ez) / (u * .75)) ** 4)) * front)
    fr_ = np.maximum(fr_, .75 * np.exp(-((np.hypot(x / 1.5, lo.v[:, 2] - F['mz']) / .017) ** 4)) * front)
    fr_ = np.maximum(fr_, .7 * np.exp(-((np.hypot(x, lo.v[:, 2] - F['nz'] - .006) / .020) ** 4)) * front)
    fr_ = np.maximum(fr_, .25 * front)
    fr_ = np.maximum(fr_, .45 * np.clip(hi.at['ears'], 0, 1))
    lo.at = {}
    lo = decimate(lo, tris, B.bones, fr_)
    lo.w = four(lo.w)
    hi2 = subdivide(hi, 1)
    if brow:
        bm = asset(H, 'Eyebrows', f'eyebrows/{brow}/{brow}.mhclo')
        rd = brow_attr(B, bm, os.path.join(DATA, 'eyebrows', brow, brow + '.png'), 1.6)
    grow = spec.get('grow')

    base = skin(**{**spec['skin'], 'F': F, 'brow': brow})

    def paint(d):
        if brow:
            d['brow'] = rd(d)
        if grow is not None:
            d['grow'] = grow(d['P'])
        return base(d)
    return Part('head', lo, hi2, paint, dens=spec.get('face_dens', 3.7), reach=.012, far=1.6)


def eyes(B, F, look=(0, 0), iris=(.20, .095, .04)):
    """Two caps that turn with the head; one small picture for both."""
    c, r = B.H['eye']
    out = []
    n, k = 4, 8
    rows = [np.array([0, 0, 0.])]
    P, C = [], []
    for i in range(1, n + 1):
        a = i / n * 1.25
        for j in range(k):
            t = j / k * 2 * pi
            C.append([math.sin(a) * math.cos(t), -math.cos(a), math.sin(a) * math.sin(t)])
    C = A([[0, -1.0, 0]] + C)
    f = [[0, 1 + (j + 1) % k, 1 + j, -1] for j in range(k)]
    for i in range(n - 1):
        for j in range(k):
            a, b = 1 + i * k + j, 1 + i * k + (j + 1) % k
            f.append([a, b, b + k, a + k])
    f = A(f)
    rad = np.arccos(np.clip(-C[:, 1], -1, 1)) / 1.25 * .5
    th = np.arctan2(C[:, 2], C[:, 0])
    uvp = np.stack([rad * np.cos(th), rad * np.sin(th)], 1) + .5
    m = Mesh(C * r * 1.0 + c, f, uvp[np.maximum(f, 0)], at={'c': C})
    nn = m.normals()
    if (nn * C).sum() < 0:
        q = f[:, 3] >= 0
        f[q] = f[q][:, ::-1]
        f[~q, :3] = f[~q][:, [2, 1, 0]]
        m = Mesh(m.v, f, uvp[np.maximum(f, 0)], at={'c': C})
    rigid(B, m, 'head')
    return Part('eyes', m, None, eye_paint(iris), dens=2.6, mirror=True, far=.8)


def lashes(B, F, thick=1.0, col=(.03, .022, .02)):
    """The upper lash line, one thin dark strip an eye."""
    g = B.full.keep(np.isin(B.full.f, np.concatenate([B.H['grp']['helper-l-eyelashes-1'], B.H['grp']['helper-l-eyelashes-2']])).all(1))
    c, r = B.H['eye']
    v = g.v
    d = np.linalg.norm(v - c, axis=1)
    up = v[:, 2] > np.median(v[:, 2])
    base = v[up & (d < np.percentile(d[up], 45))]
    o = np.argsort(base[:, 0])
    p = base[o]
    path = bez(p[np.unique(np.linspace(0, len(p) - 1, 7).astype(int))], 9)
    k = np.sin(np.linspace(.15, 1, 9) * pi * .80) + .2
    out = norm(path - c)
    tip = path + out * (.0042 * k * thick)[:, None] + A([0, -.0012, .0012])
    m = grid(np.stack([path - out * .0004 + A([0, 0, .0002]), tip], 0))
    rigid(B, m, 'head')
    return Part('lashes', m, None, plain(col), dens=.4, mirror=True, far=0)


# ------------------------------------------------------------------ hair
def comb_crown(F, crown=(0, .035, 0), width=.0022):
    k = A([crown[0], F['ec'][1] + .085 + crown[1], F['top'] + .01])

    def g(P):
        q = P - k
        a = np.arctan2(q[:, 0], -q[:, 1] + .001)
        a = a + .5 * np.sin(a * 2 + .7) * 0
        r = np.linalg.norm(q, axis=1)
        return np.stack([a * .07 / width, r / .03, np.zeros(len(P))], 1)
    return g


def comb_part(F, width=.0022, sweepb=.9, part=0.0):
    c = A([0, F['ec'][1] + .095, F['ez'] + .02])

    def g(P):
        al = np.arctan2(P[:, 2] - c[2], -(P[:, 1] - c[1]))
        s = np.abs(P[:, 0] - part)
        return np.stack([(al * .095 + sweepb * s * .8) / width, s / .03, np.zeros(len(P))], 1)
    return g


def shell(B, F, mask, thick, comb, tris, name='hair', noise_amp=.004, noise_f=26, paint=None, dens=1.0, rim=.0, sub=1, src=None, clump=None, bone='head', keep_low=None, far=1.0):
    """Hair as a thick skin over the head. mask(P) picks where it grows; thick(P) is how far it stands off."""
    m = (src or B.full).copy()
    m.at = {}
    c = fc(m)
    fm = (B.H['body'] if src is None else np.ones(len(m.f), bool)) & (mask(c) if callable(mask) else mask)
    m = biggest(m.keep(fm)) if name == 'hair' else m.keep(fm)
    m = subdivide(m, sub)
    # thickness falls to nothing at the edge
    e = sorted({i for a in m.edges() for i in a})
    ed = m.v[e]
    dist = np.sqrt(((m.v[:, None] - ed[None]) ** 2).sum(2)).min(1) if len(m.v) * len(ed) < 4e7 else np.full(len(m.v), 1.)
    n = norm(relax(m.normals(), m.f, .5, 8))
    t = thick(m.v)
    nz = (fbm(m.v, noise_f, 3) - .5) * 2 * noise_amp
    if clump:
        q = comb(m.v)
        nz = nz + (noise(np.stack([q[:, 0] * clump[1], q[:, 1] * .6, q[:, 0] * 0], 1), 1) - .5) * 2 * clump[0]
    k = ss(0, .016, dist)
    v0 = m.v.copy()
    m.v = m.v + n * ((t + nz) * k + (rim - .0015) * (1 - k))[:, None]
    m.at['c'] = comb(v0)
    lo = decimate(m, tris, None, None if keep_low is None else keep_low(m))
    ids = (np.arctan2(fc(lo)[:, 0], -(fc(lo)[:, 1] - F['ec'][1] - .09)) // (pi / 2)).astype(int) if name == 'hair' else np.zeros(len(lo.f), int)
    if name == 'hair':
        ids = (fc(lo)[:, 0] > 0).astype(int)
    chart(lo, ids)
    density(lo, 1)
    # skirts of the shell tuck in, no thickness needed
    if bone == 'skin':
        skin_weights(B, lo, 2)
    else:
        rigid(B, lo, bone)
    hi = m
    base = paint or hair()

    def pt(d):
        d['c'] = comb(d['P'] * 1.0) if False else d['c']
        return base(d)
    return Part(name, lo, hi, pt, dens=dens, reach=.02, far=far)


def tufts(B, F, roots, dirs, length, width, comb=None, paint=None, seed=0, curl=.5, name='tufts', lift=.002, seg=3):
    """Locks of hair: flat tapered blades standing on the shell."""
    rng = np.random.default_rng(seed)
    b = B.skin
    ms = []
    k6 = max(6, len(roots) // 6 * 6)
    roots, dirs = roots[:k6], dirs[:k6]
    i, ba, (t, _, _) = nearest(b, roots)
    nn = b.normals()
    N = norm((nn[t[i]] * ba[..., None]).sum(1))
    for p, d, n in zip(roots, dirs, N):
        d = norm(d - n * (d @ n) * .9 + rng.normal(0, .18, 3))
        L, W = length * rng.uniform(.65, 1.3), width * rng.uniform(.7, 1.25)
        s = norm(np.cross(d, n))
        x = np.linspace(0, 1, seg + 1)
        mid = p + n * lift + d * (x * L)[:, None] + n * (np.sin(x * pi * .8) * L * .12 * rng.uniform(.5, 1.4) - x ** 2 * L * curl * .4)[:, None] + s * ((x ** 2) * L * rng.uniform(-.35, .35))[:, None]
        w = W * (1 - x ** 3 * .85) * (.75 + .25 * np.sin(x * pi)) + .0004
        P = np.stack([mid - s * w[:, None] - n * (w * .5)[:, None], mid + n * (w * .25)[:, None], mid + s * w[:, None] - n * (w * .5)[:, None]], 1)
        m = grid(P)
        nm = m.normals().mean(0)
        if nm @ n < 0:
            m = grid(P, flip=True)
        q = rng.uniform(0, 90)
        m.at['c'] = np.stack([np.tile([0, 2.2, 4.4], seg + 1) + q, np.repeat(x * L / .03, 3), np.zeros(3 * (seg + 1))], 1)
        ms.append(m)
    # all locks share a few strips of picture
    for j, m in enumerate(ms):
        k = j % 6
        m.uv = m.uv * A([.02, .05]) + A([k * .023, 0])
        m.at['c'][:, 0] += -m.at['c'][0, 0] + k * 13
    m = joined(ms)
    rigid(B, m, 'head')
    p = Part(name, m, None, paint or hair(), dens=.8, far=.5)
    p.unique = 6 * seg * 2 if len(ms) > 6 else None
    return p


def plait(B, path, r0, r1, turns=7, seg=6, paint=None, weights=None, tris=420, tail=.05, free=None, name='plait'):
    """Three strands woven along a path; a thin tail below the tie."""
    p = bez(path, 72)
    t, s, u = frame(p, (0, 1, 0))
    L = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))])
    x = L / L[-1]
    R = r0 + (r1 - r0) * x
    ms = []
    for k in range(3):
        a = x * turns * 2 * pi + k * 2 * pi / 3
        off = s * (np.sin(a) * R * .62)[:, None] + u * (np.sin(2 * a) * R * .34)[:, None]
        q = sweep(p + off, np.stack([R * .60, R * .50], 1), 10)
        n = len(p) * 10
        an = np.tile(np.arange(10) / 10 * 26, len(p))
        c = np.zeros((len(q.v), 3))
        c[:n, 0], c[:n, 1] = an + k * 40, np.repeat(L / .03, 10)
        q.at['c'] = c
        ms.append(q)
    hi = joined(ms)
    lo = sweep(p[np.linspace(0, len(p) - 1, 26).astype(int)], 1, seg, cap=True)
    # the light one follows the outside of the weave
    pi_ = p[np.linspace(0, len(p) - 1, 26).astype(int)]
    ii = np.linspace(0, len(p) - 1, 26).astype(int)
    tt, s2, u2 = t[ii], s[ii], u[ii]
    a = np.arange(seg) / seg * 2 * pi
    wob = 1 + .10 * np.cos(x[ii] * turns * 2 * pi * 3 / 1.0)[:, None]
    P = pi_[:, None] + s2[:, None] * (np.cos(a)[None, :, None] * (R[ii] * 1.12)[:, None, None]) * wob[..., None] + u2[:, None] * (np.sin(a)[None, :, None] * (R[ii] * .80)[:, None, None])
    lo.v[:26 * seg] = P.reshape(-1, 3)
    lo.uv = lo.uv * A([2 * pi * r0, L[-1]])
    if weights is None:
        rigid(B, lo, 'head')
    else:
        lo.w = weights(lo.v)
    fr_ = np.zeros(len(lo.v)) if free is None else free(lo.v)
    pt = Part(name, lo, hi, paint or hair(), dens=.9, free=fr_, reach=.03, far=.8)
    return pt


# ------------------------------------------------------------------ turbans and head cloths
def turban(B, F, bands, paint, tris=900, size=1.0, tail=None, name='turban', crown=.5, dens=1.0, base=(.0, .02), ridge=.18):
    """Cloth wound round the head. bands: (height above the brow, radius of the roll, tilt side, tilt front, bulge, turns offset)."""
    ce = A([0, (F['ey'] + F['back']) / 2 + .004, F['bz'] + .035])
    ax, ay = .084 * size, (F['back'] - F['ey']) / 2 * 1.02 * size
    ms = []
    rng = np.random.default_rng(3)
    n = 96
    for k, (h, r, ts, tf, bulge, off) in enumerate(bands):
        a = np.linspace(0, 2 * pi, n, endpoint=False) + off
        rr = 1 + bulge
        P = np.stack([np.cos(a) * (ax * rr + r * .3), np.sin(a) * (ay * rr + r * .3), h + np.cos(a) * ts + np.sin(a) * tf], 1) + ce
        t = norm(np.roll(P, -1, 0) - np.roll(P, 1, 0))
        o = norm((P - ce) * A([1, 1, .25]))
        o = norm(o - t * (o * t).sum(1, keepdims=True))
        up = np.cross(o, t)
        up = up * np.sign(up[:, 2:3])
        seg = 26
        b = np.arange(seg) / seg * 2 * pi
        ph = rng.uniform(0, 6.28, 3)
        lay = 1 + ridge * np.sin(b[None] * 5 + ph[0] + 1.2 * np.sin(a[:, None] * 2 + ph[1])) * (.6 + .4 * np.sin(a[:, None] * 3 + ph[2])) + ridge * .55 * np.sin(b[None] * 9 + ph[1] + 1.6 * np.sin(a[:, None] * 3 + ph[2]))
        rad = r * (1 + .12 * np.sin(a * 2 + ph[0]) + .08 * np.sin(a * 5 + ph[2]))
        Q = P[:, None] + (o[:, None] * (np.cos(b)[None, :, None] * .72) + up[:, None] * (np.sin(b)[None, :, None] * 1.12)) * (rad[:, None] * lay)[..., None]
        m = grid(Q.reshape(n, seg, 3), closed=True)
        m2 = grid(np.stack([Q[-1], Q[0]]), closed=True)
        m = joined([m, m2])
        nn = m.normals()
        if (nn * (m.v - np.repeat(np.concatenate([P, P[-1:], P[:1]]), seg, 0))).sum() < 0:
            m.f = m.f[:, ::-1]
        m.at['c'] = np.concatenate([np.stack([np.repeat(a * ax, seg), np.tile(b / (2 * pi) * r * 6, n), np.full(n * seg, k + .5)], 1), np.stack([np.tile(b * 0, 2), np.tile(b / (2 * pi) * r * 6, 2), np.full(2 * seg, k + .5)], 1)])
        ms.append(m)
    # the crown under and between the rolls
    a = np.linspace(0, 2 * pi, 48, endpoint=False)
    top_h = F['top'] - ce[2] + .012
    prof = [(1.0, -.03), (1.02, .0), (1.0, top_h * .45), (.82, top_h * .82), (.5, top_h * 1.02), (.18, top_h * 1.08), (.01, top_h * 1.09)]
    Q = A([[[np.cos(x) * ax * r, np.sin(x) * ay * r, h] for x in a] for r, h in prof]) + ce
    m = grid(Q, closed=True)
    if (m.normals() * (m.v - ce)).sum() < 0:
        m.f = m.f[:, ::-1]
    m.at['c'] = np.concatenate([np.stack([a * ax, np.full(48, h), np.full(48, .5)], 1) for r, h in prof])
    ms.append(m)
    hi = joined(ms)
    # one skin over it all: the light mesh and the picture are made from this
    def go(o):
        md = o.modifiers.new('r', 'REMESH')
        md.mode = 'VOXEL'
        md.voxel_size = .0042
    sk = through(Mesh(hi.v, hi.f), go)
    sk = biggest(sk)
    sk.v = relax(sk.v, sk.f, .4, 1)
    c = fc(sk)
    # drop what faces the head inside
    nn = np.cross(sk.v[sk.f[:, 1]] - sk.v[sk.f[:, 0]], sk.v[sk.f[:, 2]] - sk.v[sk.f[:, 0]])
    ell = ((c - ce) / A([ax * .97, ay * .97, top_h * 1.0])) ** 2
    ins = ((nn * (c - ce)).sum(1) < 0) & (ell[:, :2].sum(1) < 1.05) & (c[:, 2] < ce[2] + top_h * .7)
    low_b = c[:, 2] < ce[2] - .03 + .001
    sk = biggest(sk.keep(~ins))
    lo = decimate(Mesh(sk.v, sk.f), tris)
    chart(lo, (np.arctan2(fc(lo)[:, 1] - ce[1], fc(lo)[:, 0]) > 0).astype(int) + 2 * (np.linalg.norm(((fc(lo) - ce) / A([ax, ay, 1]))[:, :2], axis=1) < .62))
    density(lo, 1)
    rigid(B, lo, 'head')
    return Part(name, lo, hi, paint, dens=dens, reach=.02, far=1.0)


# ------------------------------------------------------------------ hands, feet, shoes
def hands(B, spec, tris=420, sleeve=1.9, pose=None):
    """Both hands (and the arm up to the sleeve) from one picture."""
    m = B.full
    a = B.armt(m.v)[:, 0]
    arm = m.w[:, B.arm].sum(1)
    fm = B.H['body'] & ((m.v[:, 0] > 0) & (arm > .5) & (a > sleeve))[m.f].all(1)
    hi = m.keep(fm)
    lo = hi.copy()
    hand = hi.w[:, [B.bi[b] for b in B.bones if b[:4] in ('hand', 'inde', 'midd', 'ring', 'pink', 'thum') and b.endswith('_l')]].sum(1)
    lo = decimate(lo, tris, B.bones, .55 * ss(.3, .9, hand))
    lo.w = four(lo.w)
    return Part('hands', lo, subdivide(hi, 1), skin(**{k: x for k, x in spec['skin'].items() if k in ('tone', 'src', 'age', 'soft', 'detail')}), dens=spec.get('hand_dens', 1.1), mirror=True, reach=.012, far=.75)


def feet(B, spec, z=.16, tris=260, dens=.7, z1=None, name='feet'):
    m = B.full
    fm = B.H['body'] & ((m.v[:, 0] > 0) & (m.v[:, 2] < z) & (m.w[:, B.leg].sum(1) > .5))[m.f].all(1)
    if z1 is not None:
        fm &= (m.v[:, 2] > z1)[m.f].all(1)
    hi = m.keep(fm)
    lo = decimate(hi, tris, B.bones)
    lo.w = four(lo.w)
    return Part(name, lo, hi, skin(**{k: x for k, x in spec['skin'].items() if k in ('tone', 'src', 'age', 'soft', 'detail')}), dens=dens, mirror=True, reach=.012, far=.8)


def foot_outline(B, grow=.006, n=22):
    v = B.skin.v
    q = v[(v[:, 0] > 0) & (v[:, 2] < .05) & (v[:, 2] > -.01)][:, :2]
    c = A([q[:, 0].mean(), (q[:, 1].min() + q[:, 1].max()) / 2])
    a = np.arange(n) / n * 2 * pi
    d = np.stack([np.cos(a), np.sin(a)], 1)
    out = []
    for x in d:
        s = (q - c) @ x
        w = np.abs((q - c) @ A([-x[1], x[0]]))
        k = w < .012
        out.append((s[k].max() if k.any() else s.max()) + grow)
    r = A(out)
    r = (np.roll(r, 1) + 2 * r + np.roll(r, -1)) / 4
    return c, c + d * r[:, None], a


def shoe_weights(B, m, side='l'):
    y = m.v[:, 1]
    by = B.J['ball_' + side][0][1]
    k = ss(by + .012, by - .012, y)
    m.w = np.zeros((len(m.v), B.nb))
    m.w[:, B.bi['foot_' + side]] = 1 - k
    m.w[:, B.bi['ball_' + side]] = k
    return m


def sandals(B, col=(.17, .10, .06), sole=.016, band=True, trim=None):
    """A leather sole with a broad band and a toe ring. Left foot; the right is its mirror."""
    c, o, a = foot_outline(B, .004)
    n = len(o)
    zb = 0.0
    P = A([np.c_[o * .985 + c * .015, np.full(n, zb - sole)], np.c_[o, np.full(n, zb - sole * .6)], np.c_[o, np.full(n, zb + .001)], np.c_[o * .9 + c * .1, np.full(n, zb + .003)], np.c_[o * .04 + c * .96, np.full(n, zb + .002)]])
    ms = [grid(P, closed=True, uv=np.stack(np.meshgrid(np.linspace(0, .62, n + 1), [0, .012, .03, .05, .09]), 2))]
    if (ms[0].normals()[n:2 * n, :2] * (o - c)).sum() < 0:
        ms[0].f, ms[0].uv = ms[0].f[:, ::-1], ms[0].uv[:, ::-1]
    v = B.skin
    fl = v.keep((v.v[:, 0] > 0)[v.f].all(1) & (v.v[:, 2] < .16)[v.f].all(1))
    b = fl.bvh()[0]

    def over_foot(y0, y1, w, lift=.003, k=9):
        rows = []
        for e in (-.5, .5):
            y = np.linspace(y0 + e * w, y1 + e * w, k)
            xs = v.v[(v.v[:, 0] > 0) & (v.v[:, 2] < .06)]
            row = []
            for i, yy in enumerate(y):
                q = xs[np.abs(xs[:, 1] - yy) < .012][:, 0]
                x0, x1 = q.min() - .001, q.max() + .001
                t = i / (k - 1)
                x = x0 + (x1 - x0) * t
                mid = A([(x0 + x1) / 2, yy, .0])
                an = pi - pi * t
                d = A([math.cos(an), 0, math.sin(an) * .9 + .02])
                r = b.ray_cast((mid + norm(d) * .15).tolist(), (-norm(d)).tolist())
                row.append(A(r[0][:]) + A(r[1][:]) * lift if r[0] is not None else mid + d * .05)
            rows.append(A(row))
        g = grid(A(rows), uv=np.stack(np.meshgrid(np.linspace(0, .16, k), [0, w]), 2) + A([.05, .16 + abs(y0) * 3]))
        if g.normals()[:, 2].sum() < 0:
            g.f, g.uv = g.f[:, ::-1], g.uv[:, ::-1]
        return g
    by = B.J['ball_l'][0][1]
    if band:
        ms += [over_foot(by - .004, by + .006, .042), over_foot(by + .075, by + .085, .020)]
    lo = joined(ms)
    shoe_weights(B, lo)

    def paint(d):
        z = d['P'][:, 2]
        col2 = np.tile(A(col, float), (len(z), 1))
        col2 = over(col2, A(col) * .55, ss(-.003, -.008, z))
        if trim is not None:
            col2 = over(col2, A(trim), (fr(d['P'][:, 0] * 90) < .5) * (z > .012) * .8)
        d['gloss'] = np.full(len(z), .22)
        return fabric(d, col2, wear=.22, tex=.10, dust=.55, dust_z=.05)
    return Part('sandals', lo, None, paint, dens=.45, mirror=True, far=.6)


def stock_shoes(B, name, paint, tris=520, dens=.6, reach=.01, shaft=None):
    m = asset(B.H, 'Clothes', f'clothes/{name}/{name}.mhclo')
    l = m.keep((m.v[:, 0] > 0)[m.f].all(1) | ((m.f < 0).any(1) & (m.v[m.f[:, 0], 0] > 0)))
    hi = l.copy()
    lo = decimate(l, tris, B.bones)
    lo.w = four(lo.w)
    d = os.path.join(DATA, 'clothes', name)
    nm = [x for x in os.listdir(d) if 'normal' in x]
    img = os.path.join(d, next(x for x in os.listdir(d) if 'diffuse' in x))
    return Part('shoes', lo, hi, paint(img), dens=dens, mirror=True, reach=reach, nmap=os.path.join(d, nm[0]) if nm else None, far=.6)


def ball_box(B, bone, size, at, rot=None):
    pass
