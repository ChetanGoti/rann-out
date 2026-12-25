# The film version of the people, part 1: every piece rebuilt at full detail from the free MPFB human (output CC0).
# The recipes for who wears what stay in folk_who.py; here the pieces themselves are replaced: fine cloth, strands of hair,
# rings and beads of real metal, eyes with a cornea, teeth, leather with a thickness.
import bpy, math, os
import numpy as np
import folk_base, folk_wear, folk_paint, folk_body, folk_who
from folk_base import islands
from folk_body import *
from folk_who import *
from folk_who import WHO, P_, ids_top, ids_legs, st, armw, yaxis, hand_frame, on_surface, rot3, scalp, blur1

MODS = (folk_base, folk_wear, folk_paint, folk_body, folk_who)


def patch(name, fn=None):
    def go(f):
        old = None
        for m in MODS:
            if hasattr(m, name):
                old = old or getattr(m, name)
                setattr(m, name, f)
        globals()[name] = f
        f.old = old
        return f
    return go(fn) if fn else go


class Solid(Part):
    """A piece without a picture: one plain material and a colour for each point."""

    def __init__(s, name, m, cls, col, mirror=False, **kw):
        s.name, s.low, s.high, s.mirror, s.cls, s.far, s.kw = name, m, m, mirror, cls, 1, kw
        s.col = np.broadcast_to(np.asarray(col, float), (len(m.v), 3)).copy()
        s.free = np.zeros(len(m.v))
        s.paint = None


class Strands:
    """Hair: P (strands, points, 3). r: thickness at the root in metres. col, tip, grey: as in hair()."""

    def __init__(s, name, P, r, look, w=None, bone='head', mirror=False):
        s.name, s.P, s.r, s.look, s.w, s.bone, s.mirror = name, np.asarray(P, np.float32), r, look, w, bone, mirror


# ------------------------------------------------------------------ fine meshes everywhere
patch('decimate', lambda m, *a, **k: m)
patch('hem', lambda m, free, **k: (m, free))
hem = hem.old


def finer(B, m, n=1):
    def go(o):
        md = o.modifiers.new('s', 'SUBSURF')
        md.levels = md.render_levels = n
    r = through(m, go, B.bones)
    r.w = four(np.clip(r.w, 0, None))
    return r


@patch('finish_cloth')
def finish_cloth(B, m, hi, low, z0=None, fix=2):
    c = hi.at['c']
    hi.w = four(borrow(Mesh(m.at['c'], m.f), c, m.w))
    return hi, hi


def flat_out(m, ids, name):
    """Lay the pieces of a garment flat; of the ways Blender knows, the one that leaves no fold or pinch."""
    best = None
    for how in ('ANGLE_BASED', 'CONFORMAL', 'MINIMUM_STRETCH', None):
        try:
            chart(m, ids, how)
        except Exception as x:
            print('NOT FLAT', name, how, x)
            continue
        t, fi, c = m.tri
        u = m.uv[fi[:, None], c]
        P = m.v[t]
        a2 = np.cross(u[:, 1] - u[:, 0], u[:, 2] - u[:, 0])
        a3 = np.linalg.norm(np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0]), axis=1)
        isl = islands(m.f, m.uv)[fi]
        sg = np.sign(np.bincount(isl, a2))[isl]
        r = a2 * sg / np.maximum(a3, 1e-12)
        r = r / np.median(r)
        bad = float((a3 * ((r < .2) | (r > 6))).sum() / a3.sum())
        if best is None or bad < best[0]:
            best = bad, how, m.uv.copy()
        if bad < .002:
            break
    m.uv = best[2]
    left = pinched(m)
    for k in np.flatnonzero(left > .01):       # still pinched: roll the piece off the body like a label off a jar
        isl = islands(m.f, m.uv)
        f = isl == k
        P = m.v[np.maximum(m.f[f], 0)]
        q = P.reshape(-1, 3)
        c = A([0, m.v[:, 1].mean()])
        d = q[:, :2] - c
        mid = d.mean(0) / np.linalg.norm(d.mean(0))
        x, y = P[..., 0] - c[0], P[..., 1] - c[1]
        an = np.arctan2(mid[0] * y - mid[1] * x, mid[0] * x + mid[1] * y)
        m.uv[f] = np.stack([an * np.hypot(d[:, 0], d[:, 1]).mean() + 40 + 3 * k, P[..., 2]], -1)
    print('FLAT', name, best[1], round(best[0], 4), 'then', np.round(pinched(m).max(), 4), flush=True)


def pinched(m):
    """For each flat piece: the part of it that is folded over or squeezed."""
    t, fi, c = m.tri
    u = m.uv[fi[:, None], c]
    P = m.v[t]
    a2 = np.cross(u[:, 1] - u[:, 0], u[:, 2] - u[:, 0])
    a3 = np.linalg.norm(np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0]), axis=1)
    isl = islands(m.f, m.uv)[fi]
    n = isl.max() + 1
    A2, A3 = np.bincount(isl, a2, n), np.maximum(np.bincount(isl, a3, n), 1e-12)
    r = a2 / np.maximum(a3, 1e-12) / np.where(np.abs(A2) > 1e-12, A2 / A3, 1)[isl]
    return np.bincount(isl, a3 * ((r < .15) | (r > 6)), n) / A3 * (A3 > .02 * A3.sum())


@patch('cloth')
def cloth(B, name, lo, hi, paint, ids, dens=1.0, free=None, turned=True, far=1.0, reach=.035):
    flat_out(lo, ids(B, lo) if callable(ids) else ids, name)
    density(lo, 1)
    p = Part(name, lo, None, paint, dens=dens, free=None if free is None else free(lo.v))
    p.turned = turned
    return p


@patch('ring_skirt')
def ring_skirt(B, z_top, z_hem, r_hem, folds=16, depth=.05, cols=48, rows=9, gather=.6, r_top=None, seed=0, lift=0.0, shape=1.0, sit=None, thigh=.6, knee=.5, low=None, fine=6, tilt=0.0, wave=1.0, power=1.25):
    """The same gathered skirt, fine enough for a weaver: folds of uneven width and depth that are born at the waistband."""
    rng = np.random.default_rng(seed)
    ph = rng.random(12) * 2 * pi
    nc, nr = int(np.clip(folds * 17, 200, 420)), max(24, int((z_top - z_hem) / .0155))
    a = np.arange(nc) / nc * 2 * pi
    aw = a + .10 * np.sin(2 * a + ph[0]) + .06 * np.sin(3 * a + ph[1]) + .03 * np.sin(5 * a + ph[2])
    P, C, prev = [], [], None
    for t in np.linspace(0, 1, nr):
        z = z_top + (z_hem - z_top) * t
        h, c = B.outline(z, a, .035)
        h0, c0 = B.outline(z_top, a, .03)
        base = h0 + .017
        r = base + (r_hem - base.mean()) * (t ** power * shape)
        r = np.maximum(r, h + .014 + depth * .3 * t)
        r = r if prev is None else np.maximum(r, prev * .985)
        prev = r
        w = aw + .02 * np.sin(t * 3 + 2 * a + ph[3]) * t
        f = np.cos(folds * w)
        f = np.sign(f) * np.abs(f) ** .75
        more = np.cos(folds * 2 * w + ph[4]) * .35 * np.exp(-(t / .22) ** 2) + np.cos(folds * 3 * w + ph[5]) * .22 * np.exp(-(t / .10) ** 2)      # small gathers at the band, which run together lower down
        amp = 1 + .35 * np.sin(3 * a + ph[6]) + .25 * np.sin(5 * a + ph[7]) + .2 * np.sin(9 * a + ph[8])
        fd = depth * wave * ((gather * .22 + t ** 1.1) * amp * f + more * .35) * (.25 if t < .02 else 1)
        rr = np.maximum(r + fd, h + .008)
        P.append(np.stack([np.cos(a) * rr, c0[1] + tilt * t + np.sin(a) * rr, np.full(nc, z) + .006 * t * f], 1))
        C.append(np.stack([a, np.full(nc, t), a * 0], 1))
    P, C = A(P), A(C)
    m = grid(P, closed=True, flip=True)       # one closed tube; the picture gets its seam from the corners
    U = np.stack([m.uv[..., 0], 1 - m.uv[..., 1]], 2)
    m.uv = U * A([2 * pi * (r_hem * .8), z_top - z_hem])
    m.at['c'] = C.reshape(-1, 3)
    m.w = four(skirt_weights(B, m.v, z_top, knee=knee, thigh=thigh))
    m.tag = ('ring', nc, nr)
    return m, m


def ring_part(name, m, paint, dens, free, picture=None):
    p = Part(name, m, None, paint, dens=dens, free=free)
    p.ring, p.turned = True, True
    return p


@patch('lady_skirt')
def lady_skirt(B, F, base, hem_z, r, border, rows=(), folds=16, depth=.045, seed=0, thigh=.55, cols=46, rowsn=9, dens=1.0, waist=.02, free=1.0, name='skirt', power=1.25, knee=.45):
    zt = B.waist + waist
    m, _ = ring_skirt(B, zt, hem_z, r, folds=int(folds * 1.35), depth=depth, seed=seed, thigh=thigh, power=power, knee=knee)
    return ring_part(name, m, skirt_paint(base, zt - hem_z, border, r, rows), dens, ss(.12, 1, m.at['c'][:, 1]) * free)


# rings are drawn from their corners: the angle must not jump back at the closing column
@patch('ribbon')
def ribbon(path, normal, width, n_across=5, fine=4, folds=3, depth=.008, taper=None, thick=.0, bones=None, B=None, src=None, seed=0, curl=0.0):
    p, nn = np.asarray(path, float), norm(np.asarray(normal, float))
    L = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))])
    k = np.linspace(0, L[-1], max(len(p), int(L[-1] / .011)))
    wd = np.broadcast_to(np.asarray(width, float), (len(p),)) * (1 if taper is None else taper(L / L[-1]))
    p, nn, wd = np.stack([np.interp(k, L, p[:, i]) for i in range(3)], 1), norm(np.stack([np.interp(k, L, nn[:, i]) for i in range(3)], 1)), np.interp(k, L, wd)
    t = norm(np.gradient(p, axis=0))
    s = norm(np.cross(nn, t))
    ph = np.random.default_rng(seed).random(4) * 6.28
    na = max(18, int(wd.max() / .0062))
    x = np.linspace(0, 1, na)
    P, C = [], []
    for j in range(len(p)):
        f = np.cos(x * folds * 2 * pi + ph[0] + .8 * np.sin(k[j] * 5 + ph[1])) * depth * (1 + .4 * np.sin(k[j] * 9 + ph[2] + x * 7)) + np.cos(x * folds * 5 * pi + ph[3] + np.sin(k[j] * 11)) * depth * .28
        P.append(p[j] + s[j] * ((x - .5) * wd[j])[:, None] + nn[j] * (f + depth * 1.2 - curl * (2 * x - 1) ** 2)[:, None])
        C.append(np.stack([np.full(na, k[j]), x, x * 0], 1))
    P, C = A(P), A(C)
    uv = np.stack([C[..., 1] * wd.max(), C[..., 0]], -1)
    m = grid(P, uv=uv)
    if (m.normals() * np.repeat(nn, na, 0)).sum() < 0:
        m = grid(P, uv=uv, flip=True)
    m.at['c'] = C.reshape(-1, 3)
    m.tag = ('band', len(p), na)
    return m, m


# ------------------------------------------------------------------ colour: folds are real now, so none are painted
@patch('fabric')
def fabric(d, col, wear=.10, tex=.05, cav=.55, bump=.0003, grain=900, dust=.0, dust_z=.35):
    P = d['P']
    n = fbm(P, 5, 3)
    slub = noise(P * A([1, 1, .12]), 420) * .5 + noise(P * A([.12, .12, 1]), 420, 2.) * .5 - .5
    col = np.clip(col, 0, 1) ** 1.06 * (1 + (n - .5)[:, None] * wear * 1.3 + slub[:, None] * .16)
    if dust:
        col = over(col, A([.62, .55, .48]), np.clip(ss(dust_z * .7, .0, P[:, 2]) * dust * .35 * (.2 + 1.2 * n), 0, .6))
    d['bump'] = d.get('bump', 0) + slub * .00012
    return col


@patch('kutchi')
def kutchi(row, s, t):
    v0, vh, u0, uw = dict(band=(0, .25, 0, 1), flag=(.25, .25, 0, 1), patch=(.5, .25, 0, 1), medal=(.75, .25, 0, .5), stripe=(.75, .25, .5, .5))[row]
    c, n = cloth_img()
    uv = np.stack([u0 + uw * (fr(s) if row != 'medal' else np.clip(s, .004, .996)), v0 + vh * np.clip(t, .006, .994)], 1)
    a, b = sample(c, uv)[:, :3], sample(n, uv)[:, :3]
    m = ss(.45, .6, b[:, 2])
    return np.clip(a * A([.92, .95, .95]), 0, 1), b[:, 0] * .0011, m


# ------------------------------------------------------------------ skin
@patch('hands')
def hands(B, spec, tris=420, sleeve=1.9, pose=None):
    m = B.full.copy()
    m.at['nail'] = soft_group(B, 'fingernails', 0)
    a = B.armt(m.v)[:, 0]
    fm = B.H['body'] & ((m.v[:, 0] > 0) & (m.w[:, B.arm].sum(1) > .5) & (a > sleeve))[m.f].all(1)
    lo = finer(B, m.keep(fm), 1)
    base = skin(**{k: x for k, x in spec['skin'].items() if k in ('tone', 'src', 'age', 'soft', 'detail')})
    tone = A(spec['skin']['tone'])

    def paint(d):
        c = base(d)
        k = ss(.35, .8, d['nail'])
        c = over(c, np.clip(tone * A([1.30, 1.22, 1.22]), 0, 1), k * .75)
        # knuckles and creases are a little darker
        d['gloss'] = np.maximum(d['gloss'], k * .55)
        return c
    return Part('hands', lo, None, paint, dens=max(1.3, spec.get('hand_dens', 1.3)), mirror=True)


@patch('feet')
def feet(B, spec, z=.16, tris=260, dens=.7, z1=None, name='feet'):
    m = B.full
    z = max(z, .62) if name == 'feet' else z          # a skirt that flies up shows the leg to the knee
    fm = B.H['body'] & ((m.v[:, 0] > 0) & (m.v[:, 2] < z) & (m.w[:, B.leg].sum(1) > .5))[m.f].all(1)
    if z1 is not None:
        fm &= (m.v[:, 2] > z1)[m.f].all(1)
    lo = finer(B, m.keep(fm), 1)
    return Part(name, lo, None, skin(**{k: x for k, x in spec['skin'].items() if k in ('tone', 'src', 'age', 'soft', 'detail')}), dens=dens, mirror=True)


@patch('head')
def head(B, F, spec, cover=None, neck_z=None, tris=1900, scalp_open=False, brow='eyebrow001', brow_k=1.0):
    H, grp = B.H, B.H['grp']
    m = B.full.copy()
    m.at['scalp'], m.at['lips'], m.at['ears'] = soft_group(B, 'scalp', 3), soft_group(B, 'lips', 1), soft_group(B, 'ears', 2)
    lash = B.full.v[np.concatenate([grp['helper-l-eyelashes-1'], grp['helper-l-eyelashes-2'], grp['helper-r-eyelashes-1'], grp['helper-r-eyelashes-2']])]
    c, r = H['eye']
    q = np.abs(lash[:, :1]) * [1, 0, 0] + lash * [0, 1, 1]
    dist = np.linalg.norm(q - c, axis=1)
    root = lash[dist < np.percentile(dist, 40)]
    near = np.linalg.norm(m.v - np.sign(m.v[:, :1]) * [c[0], 0, 0] - [0, c[1], c[2]], axis=1) < .035
    lid = np.full(len(m.v), .05)
    lid[near] = np.sqrt(((m.v[near][:, None] - root[None]) ** 2).sum(2).min(1))
    m.at['lid'] = lid
    arm = m.w[:, B.arm].sum(1)
    nz = B.neck[2] + .02 if neck_z is None else neck_z
    zz = (lambda P: P[:, 2] - nz) if np.isscalar(nz) else nz
    c3 = m.v[m.f].mean(1)
    fm = H['body'] & (zz(c3) > 0) & (arm[m.f].max(1) < .5)
    if cover is not None:
        fm &= ~(cover(c3) if callable(cover) else cover)
    lo = finer(B, m.keep(fm), 1)
    bm = asset(H, 'Eyebrows', f'eyebrows/{brow}/{brow}.mhclo')
    rd = brow_attr(B, bm, os.path.join(DATA, 'eyebrows', brow, brow + '.png'), 1.6)
    grow = spec.get('grow')
    sk = dict(spec['skin'])
    sk['under'] = sk.get('under', .25) * .7
    sk['brow_k'] = .45                         # the rest of the brow is hair
    base = skin(**{**sk, 'F': F, 'brow': brow})

    def paint(d):
        d['brow'] = rd(d)
        if grow is not None:
            d['grow'] = grow(d['P'])
        return base(d)
    p = Part('head', lo, None, paint, dens=spec.get('face_dens', 3.2))
    p.extra = [brows(B, F, lo, rd, spec), mouth(B, F, spec)]
    return p


def scatter(m, n, rng, weight=None):
    """n random points on a mesh: places, normals."""
    t = m.tri[0]
    a = np.linalg.norm(np.cross(m.v[t[:, 1]] - m.v[t[:, 0]], m.v[t[:, 2]] - m.v[t[:, 0]]), axis=1)
    if weight is not None:
        a = a * np.clip(weight[t].mean(1), 0, None)
    i = rng.choice(len(t), n, p=a / a.sum())
    b = rng.dirichlet((1, 1, 1), n)
    return (m.v[t[i]] * b[..., None]).sum(1), norm((m.normals()[t[i]] * b[..., None]).sum(1))


def brows(B, F, lo, rd, spec):
    rng = np.random.default_rng(3)
    z, x = lo.v[:, 2], np.abs(lo.v[:, 0])
    k = (z > F['ez'] + .004) & (z < F['ez'] + .042) & (x < .054) & (lo.v[:, 1] < F['ey'] + .045)
    p, n = scatter(lo, 5200, rng, k.astype(float))
    d = dict(P=p)
    keep = rng.random(len(p)) < rd(d) * 1.1
    p, n = p[keep], n[keep]
    s = np.sign(p[:, :1])
    x = np.abs(p[:, :1])
    way = np.concatenate([s, np.zeros_like(s), np.interp(x, [.008, .020, .045], [1.5, .42, -.12])], 1)
    way = norm(way - n * (way * n).sum(1, keepdims=True) + rng.normal(0, .16, p.shape))
    L = (.0085 * rng.uniform(.6, 1.2, len(p)))[:, None]
    t = np.linspace(0, 1, 5)[None, :, None]
    P = p[:, None] + way[:, None] * L[:, None] * t + n[:, None] * (.0002 + .0022 * np.sin(t * 2.4) * L[:, None] / .0085)
    sk = spec['skin']
    return Strands('brows', P, .00011, dict(col=sk.get('brow_col', (.05, .035, .03)), tip=sk.get('brow_col', (.05, .035, .03)), grey=.4 if sk.get('age', 0) > .8 else 0))


def mouth(B, F, spec):
    """Teeth and the dark behind them, so a smile can open."""
    H, m, out = B.H, B.full, []
    c3 = m.v[m.f].mean(1)
    lz = (F['lt'] + F['lb']) / 2
    ing = np.zeros(len(m.v), bool)
    ing[H['grp']['body']] = True
    fm = ing[m.f].all(1) & ~H['body'] & (np.abs(c3[:, 0]) < .045) & (np.abs(c3[:, 2] - lz) < .05)
    if fm.any():
        out.append(Solid('gums', m.keep(fm), 'skinplain', (.30, .075, .07)))
    for q, kk in (('helper-upper-teeth', 1), ('helper-lower-teeth', 0)):
        g = np.zeros(len(m.v), bool)
        g[H['grp'][q]] = True
        t = m.keep(g[m.f].all(1))
        t = subdivide(Mesh(t.v, t.f), 2)
        rigid(B, t, 'head')
        a = np.arctan2(t.v[:, 0], -(t.v[:, 1] - F['my'] - .035))
        gap = np.exp(-((np.abs(fr(a / .235 + .5 * 0) - .5) - .5) / .06) ** 2)
        t.v = t.v - norm(t.normals()) * (gap * .0007)[:, None]
        out.append(Solid('teeth', t, 'teeth', A([.80, .75, .66]) * (1 - .35 * gap)[:, None]))
    return out


@patch('eyes')
def eyes(B, F, look=(0, 0), iris=(.20, .095, .04)):
    """A whole ball with the bulge of the cornea; its picture is worked out in the material from the direction 'c'."""
    c, r = B.H['eye']
    n, k = 30, 48
    a = np.concatenate([np.linspace(0, .62, 16)[1:], np.linspace(.62, 1.75, n - 15)[1:]])
    t = np.arange(k) / k * 2 * pi
    C = np.concatenate([[[0, -1., 0]], np.stack([np.sin(a)[:, None] * np.cos(t), -np.cos(a)[:, None] * np.ones(k), np.sin(a)[:, None] * np.sin(t)], 2).reshape(-1, 3)])
    f = [[0, 1 + (j + 1) % k, 1 + j, -1] for j in range(k)] + [[1 + i * k + j, 1 + i * k + (j + 1) % k, 1 + (i + 1) * k + (j + 1) % k, 1 + (i + 1) * k + j] for i in range(len(a) - 1) for j in range(k)]
    ang = np.arccos(np.clip(-C[:, 1], -1, 1))
    R = r * (1 + .085 * np.clip(1 - (ang / .50) ** 2, 0, 1) ** 1.2)
    m = Mesh(C * R[:, None] + c, A(f), None, at={'c': C})
    if (m.normals() * C).sum() < 0:
        q = m.f[:, 3] >= 0
        m.f[q] = m.f[q][:, ::-1]
        m.f[~q, :3] = m.f[~q][:, [2, 1, 0]]
    rigid(B, m, 'head')
    return Solid('eyes', m, 'eye', iris, mirror=True)


@patch('lashes')
def lashes(B, F, thick=1.0, col=(.03, .022, .02)):
    rng = np.random.default_rng(8)
    g = B.full.keep(np.isin(B.full.f, np.concatenate([B.H['grp']['helper-l-eyelashes-1'], B.H['grp']['helper-l-eyelashes-2']])).all(1))
    c, r = B.H['eye']
    v = g.v
    d = np.linalg.norm(v - c, axis=1)
    up = v[:, 2] > np.median(v[:, 2])
    out = []
    for hi, n, L in ((True, 95, .0088), (False, 45, .0045)):
        q = up if hi else ~up
        base = v[q & (d < np.percentile(d[q], 45))]
        p = base[np.argsort(base[:, 0])]
        path = bez(p[np.unique(np.linspace(0, len(p) - 1, 7).astype(int))], n)
        o = norm(path - c)
        side = np.linspace(-1, 1, n)
        t = np.linspace(0, 1, 6)[None, :, None]
        ll = (L * thick * (.55 + .45 * np.sin(np.linspace(.35, 2.9, n))) * rng.uniform(.8, 1.15, n))[:, None, None]
        P = path[:, None] + (o[:, None] + A([1., 0, 0]) * (side * .55)[:, None, None]) * t * ll + A([0, 0, 1. if hi else -.7]) * t ** 2 * ll * .62 + rng.normal(0, .00012, (n, 1, 3))
        out.append(P)
    return Strands('lashes', np.concatenate(out), .00013, dict(col=(.02, .015, .014), tip=(.02, .015, .014), grey=0), mirror=True)


# ------------------------------------------------------------------ hair
_hair = folk_paint.hair


@patch('hair')
def hair(col=(.050, .037, .032), tip=(.17, .112, .078), grey=0.0, fine=.55, gloss=.24, sheen=.0, bumpk=.0018, grey_col=(.62, .59, .56)):
    f = _hair(col, tip, grey, fine, gloss, sheen, bumpk, grey_col)

    def paint(d):
        c = f(d) * .62
        d['gloss'] = d['gloss'] * .6
        return c
    paint.look = dict(col=col, tip=tip, grey=grey, grey_col=grey_col)
    return paint


BLACK = dict(col=(.050, .037, .032), tip=(.17, .112, .078), grey=0, grey_col=(.62, .59, .56))


def march(S, p, n, way, steps, ds, lift, rng, jit=.10):
    """Lines that run over the surface S from the roots p. way(p, n, i, total length) says where to; lift(i / steps) how far off."""
    b = S.bvh()[0].find_nearest
    out, q, m = [p + n * lift(0.)[:, None]], p.copy(), n.copy()
    own = rng.normal(0, jit, p.shape)
    for i in range(1, steps):
        d = way(q, m, i) + own
        d = norm(d - m * (d * m).sum(1, keepdims=True))
        q = q + d * np.broadcast_to(ds, (len(p),))[:, None]
        for j, x in enumerate(q.tolist()):
            r = b(x)
            q[j], m[j] = r[0], r[1]
        out.append(q + m * lift(i / (steps - 1))[:, None])
    return np.stack(out, 1)


def bun_at(F, r=.034):
    return A([0, F['back'] + .012, F['ez'] - .012])


@patch('parted')
def parted(B, F, t=.010, tris=620, paint=None, dens=1.8, bun=.0):
    p = parted.old(B, F, t * .85, tris, paint, dens, bun)
    rng = np.random.default_rng(17)
    S = p.low
    look = getattr(paint, 'look', None) or BLACK
    K = bun_at(F) + A([0, -.022, .0])
    n = 9000
    q, m = scatter(S, n, rng, (S.v[:, 1] < K[1] + .02).astype(float) * (.35 + ss(F['back'], F['ey'], S.v[:, 1])))
    q[: n // 3, 0] *= rng.uniform(.0, 1, n // 3)        # more of them start at the parting
    D = np.linalg.norm(q - K, axis=1)

    def way(x, m, i):
        to = K - x
        d = np.linalg.norm(to, axis=1, keepdims=True)
        side = np.exp(-np.abs(x[:, :1]) / .035) * np.sign(x[:, :1] + 1e-6)
        front = ss(K[1] - .05, F['ey'], x[:, 1])[:, None]
        return to / d + np.concatenate([side, 0 * side, -.35 * np.abs(side) * 0 - .30 * front], 1) * front * 1.5
    lock = noise(np.stack([q[:, 0] * 1.0, np.arctan2(q[:, 2] - F['ez'], q[:, 1] - K[1]) * .05, q[:, 0] * 0], 1), 210)         # strands lie in combed locks, with dark gaps between them
    lay = rng.uniform(.0002, .0016, n) + .0034 * np.clip(lock - .35, 0, .5)
    wisp = rng.random(n) < .012
    P = march(S, q, m, way, 15, D * 1.12 / 14, lambda k: lay * (.35 + .65 * math.sin(min(k * 1.3, 1) * pi * .5)) + wisp * (.0015 + .0045 * math.sin(k * 2.6)), rng, .07)
    end = np.linalg.norm(P - K, axis=2)
    P = np.where((end < .018)[..., None], K + (P - K) * (.018 / np.maximum(end, 1e-6))[..., None], P)
    p.extra = [Strands('hair', P, .00012, look), baby(B, F, S, look, rng)]
    p.cls = 'hair'
    return p


def baby(B, F, S, look, rng, n=170):
    """Short fine hairs along the brow line and in front of the ears: nobody's hairline is a cut edge."""
    e = sorted({i for a in S.edges() for i in a})
    v = S.v[e]
    k = v[:, 1] < F['ec'][1] + .10
    v = v[k][rng.integers(0, k.sum(), n)] + rng.normal(0, .0018, (n, 3))
    c = A([0, F['ec'][1] + .085, F['ez'] + .02])
    nn = norm(v - c)
    d = norm(A([[0, .8, .35]]) + rng.normal(0, .42, (n, 3)) + np.sign(v[:, :1]) * A([[.15, 0, -.3]]))
    d = norm(d - nn * (d * nn).sum(1, keepdims=True))
    L = rng.uniform(.008, .024, n)[:, None, None]
    t = np.linspace(0, 1, 7)[None, :, None]
    return Strands('baby', v[:, None] - nn[:, None] * .001 + d[:, None] * t * L + nn[:, None] * (np.sin(t * 2.2) * L * rng.uniform(.05, .4, (n, 1, 1))), .00007, look)


def short_hair(B, F, S, look, L, up, n, seed=5, forward=.6, curl=.0, clump=.35, r=.00017):
    """Cropped hair: every strand grows from the scalp, lies along the comb and lifts towards its tip."""
    rng = np.random.default_rng(seed)
    p, m = scatter(S, n, rng)
    k = A([.012, F['ec'][1] + .125, F['top'] + .01])
    # locks: roots share the direction of a leader
    lead, _ = scatter(S, max(30, n // 26), rng)
    i = np.concatenate([((x[:, None] - lead[None]) ** 2).sum(2).argmin(1) for x in np.array_split(p, 20)])
    lw = rng.normal(0, .42, (len(lead), 3))[i] * clump
    lift = rng.uniform(.6, 1.35, len(lead))[i] * rng.uniform(.8, 1.2, n)
    topk = ss(F['ez'] + .015, F['top'] - .015, p[:, 2])
    ln = L * (.32 + .68 * topk) * rng.uniform(.7, 1.15, n)
    d = norm(p - k) + A([0, -forward, .0]) * topk[:, None] + A([0, .35, -.35]) * (1 - topk)[:, None] + lw + rng.normal(0, .12, p.shape)
    d = norm(d - m * (d * m).sum(1, keepdims=True) * .85)
    t = np.linspace(0, 1, 7)[None, :, None]
    side = np.cross(d, m)
    a = (rng.uniform(-1, 1, len(lead))[i] * curl)[:, None, None]
    P = p[:, None] - m[:, None] * .0025 + d[:, None] * (t * ln[:, None, None]) + m[:, None] * (np.sin(t * 1.9) * (up * lift * (.25 + .75 * topk))[:, None, None]) - A([0, 0, 1.]) * (t ** 2.4 * ln[:, None, None] * .30) + side[:, None] * (t ** 2 * ln[:, None, None] * a)
    # tips of one lock draw together
    tip = np.zeros((len(lead), 7, 3))
    np.add.at(tip, i, P)
    cnt = np.maximum(np.bincount(i, minlength=len(lead)), 1)[:, None, None]
    P = P + ((tip / cnt)[i] - P) * (t ** 1.5 * .55)
    return Strands('hair', P, r, look)


@patch('crop')
def crop(B, F, t=.016, front=.010, tris=620, paint=None, amp=.005, clump=(.005, .05), dens=1.8, back=.010, maxz=9.0):
    p = crop.old(B, F, t * .55, front * .4, tris, paint, amp * .5, clump, dens, back * .5, maxz)
    look = getattr(paint, 'look', None) or BLACK
    p.extra = [short_hair(B, F, p.low, look, .016 + t * 1.5, t * .75 + front * .3, 6200 if maxz > 8 else 3200, forward=.9)]
    p.cls = 'hair'
    return p


@patch('swept')
def swept(B, F, n=30, seed=3, paint=None, length=.024, width=.0052):
    return None


@patch('locks')
def locks(B, F, n, length, width, seed=0, where='all', paint=None, forward=.5, curl=.5):
    """Longer locks over the top and the brow."""
    look = getattr(paint, 'look', None) or BLACK
    m = B.full.keep(B.H['body'] & scalp(B, .6))
    c = fc(m)
    m = m.keep(c[:, 2] > F['ez'] + .064)
    m = Mesh(m.v + m.normals() * .007, m.f)
    s = short_hair(B, F, m, look, length * 1.35, .013, n * 42, seed, forward=.55, curl=curl, clump=.55)
    s.name = 'locks'
    return s


@patch('beard')
def beard(B, F, t=.010, kind='beard', tris=260, paint=None, name='beard', dens=.9, amp=.002, k=.5, chin=0.0):
    g = beard_zone(F, kind)
    m = B.full.keep(B.H['body'] & (fc(B.full)[:, 2] < F['ez'] + .01) & (fc(B.full)[:, 2] > F['chin'] - .05) & (fc(B.full)[:, 1] < F['back'] - .04) & (np.abs(fc(B.full)[:, 0]) < .09))
    m = subdivide(Mesh(m.v, m.f), 1)
    return face_hair(F, m, g, getattr(paint, 'look', None) or BLACK, t * .95, 6500, chin)


def face_hair(F, m, g, look, L, n, chin=0., seed=6):
    rng = np.random.default_rng(seed)
    p, nn = scatter(m, n * 2, rng, np.clip(g(m.v), 0, 1))
    z = np.clip(g(p), 0, 1)
    k = rng.random(len(p)) < z ** .6
    p, nn, z = p[k][:n], nn[k][:n], z[k][:n]
    ch = np.exp(-((p[:, 0] / .035) ** 2 + ((p[:, 2] - F['chin']) / .03) ** 2))
    ln = L * (.35 + .65 * z) * (1 + chin * ch) * rng.uniform(.6, 1.2, len(p))
    d = A([0, -.10, -1.]) + np.sign(p[:, :1]) * A([[-.22, 0, 0]]) * ch[:, None] + rng.normal(0, .30, p.shape)
    d = norm(d - nn * (d * nn).sum(1, keepdims=True) * .75)
    side = np.cross(d, nn)
    t = np.linspace(0, 1, 6)[None, :, None]
    l3 = ln[:, None, None]
    P = p[:, None] - nn[:, None] * .0004 + d[:, None] * t * l3 + nn[:, None] * np.sin(t * 2.3) * l3 * .42 + side[:, None] * np.sin(t * 5 + rng.uniform(0, 6, (len(p), 1, 1))) * l3 * .10
    return Strands('beard', P, .00016, look)


@patch('whiskers')
def whiskers(B, F, t=.007, droop=.012, wide=1.25, paint=None, tris=200, thick=.0062, curl=0.0):
    rng = np.random.default_rng(12)
    look = getattr(paint, 'look', None) or BLACK
    s = B.skin
    b = s.bvh()[0]
    w = F['mw'] * wide
    n = 1500
    x0 = rng.uniform(-1, 1, n)
    x0 = np.sign(x0) * np.abs(x0) ** 1.15 * .86
    band = rng.uniform(0, 1, n) ** .8
    zt, zb = F['nz'] - .0035, F['lt'] + .0002
    zm = lambda x: zb + (zt - zb) * np.where(np.abs(x) < .12, .82, 1) - droop * .55 * np.abs(x) ** 1.8
    z0 = zb + (zm(x0) - zb) * band - droop * .35 * np.abs(x0) ** 1.8
    p, nn = [], []
    for a, q in zip(x0, z0):
        r = b.ray_cast((a * w, F['ey'] - .12, q), (0, 1, 0))
        p.append(r[0][:] if r[0] is not None else [a * w, F['ey'], q])
        nn.append(r[1][:] if r[0] is not None else [0, -1, 0])
    p, nn = A(p), A(nn)
    sg = np.sign(x0)
    L = (.0125 + .007 * (1 - np.abs(x0))) * rng.uniform(.7, 1.1, n) * wide
    tt = np.linspace(0, 1, 8)
    P = []
    for i, k in enumerate(tt):
        dz = -(.55 - .25 * np.abs(x0)) * k ** 1.2 * .8 * L * (1 if not curl else .55) + (curl * 1.6) * k ** 3 * np.abs(x0) ** 1.5 * .75
        q = p + np.stack([sg * L * k * .95, 0 * k * L, dz], 1)
        off = .0012 + thick * .62 * np.sin(min(1., k * 1.15 + .12) * pi * .62) * (1 - .35 * np.abs(x0))
        for j, v in enumerate(q.tolist()):
            r = b.find_nearest(v)
            q[j] = A(r[0][:]) + A(r[1][:]) * off[j]
        P.append(q)
    P = np.stack(P, 1) + rng.normal(0, .0003, (n, 1, 3))
    return Strands('moustache', P, .00019, look)


@patch('plait')
def plait(B, path, r0, r1, turns=7, seg=6, paint=None, weights=None, tris=420, tail=.05, free=None, name='plait'):
    """Three woven strands, each of many hairs that follow it, a tie of red thread and a loose tail."""
    look = getattr(paint, 'look', None) or BLACK
    rng = np.random.default_rng(4)
    n = 110
    p = bez(path, n)
    t, s, u = frame(p, (0, 1, 0))
    L = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))])
    x = L / L[-1]
    end = .90
    R = (r0 + (r1 - r0) * x) * (1 - .45 * np.exp(-((x - end) / .022) ** 2))
    amp = np.where(x > end, np.exp(-(x - end) / .02), 1)
    ms, H = [], []
    for k in range(3):
        a = x * turns * 2 * pi + k * 2 * pi / 3
        off = s * (np.sin(a) * R * .60 * amp)[:, None] + u * (np.sin(2 * a) * R * .36 * amp)[:, None]
        c = p + off
        q = sweep(c, np.stack([R * .54, R * .44], 1), 14)
        q.at['c'] = np.concatenate([np.stack([np.tile(np.arange(14) * 2.2, n) + k * 40, np.repeat(L / .03, 14), np.zeros(14 * n)], 1), np.zeros((2, 3))])
        ms.append(q)
        tt, s2, u2 = frame(c, (0, 1, 0))
        m = 130
        ang, rad = rng.uniform(0, 2 * pi, m), np.sqrt(rng.uniform(.62, 1.12, m))
        tw = ang[:, None] + x[None] * 5 + .25 * np.sin(x[None] * 40 + ang[:, None])
        wide = 1 + ss(end, 1, x) * .9
        H.append(c[None] + s2[None] * (np.cos(tw) * R * .56 * wide * rad[:, None])[..., None] + u2[None] * (np.sin(tw) * R * .46 * wide * rad[:, None])[..., None] + rng.normal(0, .0005, (m, n, 3)))
    lo = joined(ms)
    lo.w = weights(lo.v)
    P = np.concatenate(H)
    pt = Part(name, lo, None, paint or hair(), dens=.7, free=None if free is None else free(lo.v))
    pt.cls = 'hair'
    i = int(np.argmin(np.abs(x - end)))
    tie = sweep(p[i - 2:i + 3], R[i - 2:i + 3] * 1.05 + .0022, 24, shape=lambda b, j: 1 + .05 * np.sin(b * 12 + j * 2))
    tie.w = weights(tie.v)
    pt.extra = [Strands('plait', P, .00018, look, w=weights(P.reshape(-1, 3))), Solid('tie', tie, 'thread', (.50, .04, .05))]
    pt.rope = (p, R)
    return pt


@patch('bun')
def bun(B, F, r=.034, paint=None):
    look = getattr(paint, 'look', None) or BLACK
    p = bun.old(B, F, r * .93, paint)
    c = bun_at(F)
    rng = np.random.default_rng(9)
    n, k = 900, 40
    ax = norm(A([0, .8, .1]))
    e1 = norm(np.cross([0, 0, 1.], ax))
    e2 = np.cross(ax, e1)
    lat0 = rng.uniform(-.5, 1.35, n)
    a0 = rng.uniform(0, 2 * pi, n)
    t = np.linspace(0, 1, k)[None]
    a = a0[:, None] + t * 4.6
    lat = lat0[:, None] + t * .55 * np.sin(a0[:, None] * 2) + .16 * np.sin(a * 2 + 1)
    band = 1 + .055 * np.cos(lat * 7 + a * .9)              # the coil shows in ropes
    rr = r * band * rng.uniform(.95, 1.04, (n, 1))
    P = c + (e1 * (np.cos(a) * np.cos(lat) * rr)[..., None] + e2 * (np.sin(a) * np.cos(lat) * rr)[..., None] + ax * (np.sin(lat) * rr * .82)[..., None])
    p.extra = [Strands('bunhair', P, .00018, look)]
    p.cls = 'hair'
    return p


@patch('tufts')
def tufts(*a, **k):
    return None


# ------------------------------------------------------------------ metal, glass and leather
def torus(P, r, seg=10, flat=1.0):
    """A closed ring through the points P."""
    P = np.asarray(P, float)
    t = norm(np.roll(P, -1, 0) - np.roll(P, 1, 0))
    c = P.mean(0)
    o = norm(P - c)
    o = norm(o - t * (o * t).sum(1, keepdims=True))
    u = np.cross(t, o)
    a = np.arange(seg) / seg * 2 * pi
    Q = P[:, None] + o[:, None] * (np.cos(a) * r)[None, :, None] + u[:, None] * (np.sin(a) * r * flat)[None, :, None]
    m = grid(np.concatenate([Q, Q[:1]]), closed=True)
    n = len(P)
    m.f = np.where(m.f >= n * seg, m.f - n * seg, m.f)
    m.v = m.v[:n * seg]
    if (m.normals() * (m.v - np.repeat(P, seg, 0))).sum() < 0:
        m.f = m.f[:, ::-1]
    return m


_BALL = None


def ball(at, r, squash=(1, 1, 1)):
    global _BALL
    if _BALL is None:
        import bmesh
        bm = bmesh.new()
        bmesh.ops.create_icosphere(bm, subdivisions=2, radius=1)
        _BALL = A([v.co[:] for v in bm.verts]), A([[v.index for v in f.verts] for f in bm.faces])
        bm.free()
    return Mesh(_BALL[0] * r * A(squash) + A(at), _BALL[1])


@patch('ringed')
def ringed(col, col2=None, k=1.0, gloss=.5):
    f = lambda d: None
    f.col, f.col2, f.gloss = A(col, float), None if col2 is None else A(col2, float), gloss
    return f


def one_weight(B, m, at=None, src=None):
    """All of a small stiff thing moves as one: the weights of the place it sits on."""
    q = Mesh(m.v.mean(0)[None] if at is None else A(at)[None], A([[0, 0, 0, -1]]))
    w = borrow(src or B.skin, q.v, (src or B.skin).w)
    m.w = np.repeat(four(w), len(m.v), 0)
    return m


_bracelet = folk_who.bracelet


@patch('bracelet')
def bracelet(B, joint, t0, t1, n, paint, r=.004, side=1, limb='arm', name='bangles', gap=.003, seg=12, grow=.004, dens=.8, mirror=True, bone=None):
    if not hasattr(paint, 'col'):       # a sleeve, not rings: the shaft of a boot
        p = _bracelet(B, joint, t0, t1, n, paint, r, side, limb, name, gap, seg, grow, dens, mirror, bone)
        p.low = p.high = finer(B, p.low, 2)
        p.free = np.zeros(len(p.low.v))
        return p
    pts = [B.sh, B.el, B.wr] if limb == 'arm' else [B.J['thigh_l'][0], B.kn, B.an]
    i = min(int((t0 + t1) / 2), 1)
    a, b = pts[i], pts[i + 1]
    d, L = norm(b - a), np.linalg.norm(b - a)
    x = norm(np.cross(d, [0, 1, 0]))
    y = np.cross(d, x)
    v = B.skin.v[B.skin.v[:, 0] > 0]
    an = np.arange(56) / 56 * 2 * pi
    rng = np.random.default_rng(n)
    zs = np.linspace(t0 - i, t1 - i, max(2, n))
    tube = min(.0044, max(.0016, (zs[1] - zs[0]) * L * .44))
    silver = paint.gloss > .9
    out = []
    lim = 'lowerarm_l' if i and limb == 'arm' else 'upperarm_l' if limb == 'arm' else 'calf_l'
    for j, q in enumerate(zs):
        c = a + (b - a) * q
        s = v[np.abs((v - c) @ d) < .012]
        s = s[np.linalg.norm(s - c, axis=1) < .11]
        k = A([max(((s - c) @ (x * math.cos(z) + y * math.sin(z))).max(), .02) for z in an]) + grow * .9 + tube
        k = k * .35 + k.mean() * .65
        slip = rng.normal(0, .0016, 2)
        lean = rng.normal(0, .07, 2)
        P = c + x * (np.cos(an) * k + slip[0])[:, None] + y * (np.sin(an) * k + slip[1])[:, None] + d * (np.cos(an) * k * lean[0] + np.sin(an) * k * lean[1])[:, None]
        if silver:      # beaten silver: a heavy ring with knots
            m = torus(P, tube, 10)
            f = 1 + .22 * np.repeat(np.cos(an * 14) > .55, 10)
            m.v = np.repeat(P, 10, 0) + (m.v - np.repeat(P, 10, 0)) * f[:, None]
            col, cls = paint.col, 'silver' if paint.col[2] > .5 else 'gold'
        else:
            m = torus(P, tube, 9, 1.0 if j % 3 else .8)
            col, cls = paint.col, 'bangle'
            if paint.col2 is not None and j % 3 == 1:
                col = paint.col2
            elif j % 4 == 3:
                col, cls = A([.80, .60, .28]), 'gold'
        m.w = np.zeros((len(m.v), B.nb))
        m.w[:, B.bi[bone or lim]] = 1
        out.append(Solid(name, m, cls, col, mirror=mirror))
    return out


@patch('necklace')
def necklace(B, src, drop=.10, r=.006, paint=None, half=.075, name='necklace', n=26, seg=6):
    """Silver beads on a thread, with small drops along the front."""
    a = np.linspace(-.25 * pi, 1.25 * pi, 90)
    c = B.neck + A([0, 0, -.005])
    p = np.stack([np.cos(a) * half * -1, c[1] - np.maximum(np.sin(a), -.6) * .07, c[2] + .02 - np.maximum(np.sin(a), 0) * drop + np.maximum(-np.sin(a), 0) * .03], 1)
    q, nn = on_surface(src, p, r * .95, 4)
    L = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(q, axis=0), axis=1))])
    k = np.arange(0, L[-1], r * 1.75)
    at = np.stack([np.interp(k, L, q[:, i]) for i in range(3)], 1)
    no = norm(np.stack([np.interp(k, L, nn[:, i]) for i in range(3)], 1))
    ms = []
    mid = k / L[-1]
    S = joined([Mesh(s.v, s.f, None, s.w) for s in src])
    W = four(borrow(S, at, S.w))
    for j, (x, o) in enumerate(zip(at, no)):
        big = 1 + .25 * (j % 3 == 0)
        b = [ball(x, r * .82 * big)]
        if abs(mid[j] - .5) < .27 and j % 2 == 0:
            h = r * (1.6 + 1.5 * math.cos((mid[j] - .5) * 5.4))
            b += [lathe([(r * .1, h * .5), (r * .35, h * .42), (r * .95, -h * .25), (r * .60, -h * .45), (.0001, -h * .5)], 12, x + A([0, 0, -h * .62 - r * .5]) + o * r * .35), ball(x + A([0, 0, -h * 1.28 - r * .5]) + o * r * .35, r * .30)]
        m = joined([Mesh(z.v, z.f) for z in b])
        m.w = np.repeat(W[j:j + 1], len(m.v), 0)
        ms.append(m)
    cord = sweep(q[::2], r * .28, 6)
    cord.w = four(borrow(S, cord.v, S.w))
    m = joined([Mesh(z.v, z.f, None, z.w) for z in ms + [cord]])
    return Solid(name, m, 'silver', (.78, .77, .75))


@patch('earrings')
def earrings(B, F, r=.011):
    s = B.full.v[B.H['grp']['ears']]
    s = s[s[:, 0] > 0]
    p = s[s[:, 2].argmin()] + A([.0035, -.001, .004])
    a = np.arange(28) / 28 * 2 * pi
    k = r / .011
    ms = [ball(p + A([.0015, 0, 0]), .0034 * k, (.6, 1, 1)), torus(p + np.stack([a * 0, np.sin(a) * .0036, -.0045 + np.cos(a) * .0040], 1), .0006, 6),
          lathe([(.0008, .0), (.0022, -.0006), (.0062 * k, -.0062 * k), (.0072 * k, -.0088 * k), (.0060 * k, -.0088 * k), (.0008, -.004)], 28, p + A([0, 0, -.0085]))]
    c = p + A([0, 0, -.0085 - .0098 * k])
    for j in range(14):
        t = j / 14 * 2 * pi
        ms.append(ball(c + A([math.cos(t), math.sin(t), 0]) * .0066 * k, .0011 * k))
    ms.append(ball(p + A([0, 0, -.0085 - .0125 * k]), .0019 * k))
    m = joined([Mesh(z.v, z.f) for z in ms])
    rigid(B, m, 'head')
    return Solid('earrings', m, 'gold', (.86, .64, .30), mirror=True)


@patch('glasses')
def glasses(B, F, up=0.0, back=0.0, turn=0.0, lens=(.03, .025, .025), frame_col=(.05, .03, .025), wide=1.0):
    e, y = F['ex'] * 1.05, F['tip'][1] + .010
    fr_, le = [], []
    a = np.arange(56) / 56 * 2 * pi
    for s in (-1, 1):
        q = np.stack([s * e + np.cos(a) * .0255, y + .004 + np.abs(np.cos(a) * .0255 * s + e) * .16, F['ez'] - .002 + np.sin(a) * (.020 + .002 * np.cos(a * 2))], 1)
        fr_.append(torus(q, .0017, 10, 1.35))
        c = q.mean(0)
        rows = [c + (q - c) * k + A([0, -.0030 * (1 - k * k), 0]) for k in (.98, .75, .5, .25, .02)]
        g = grid(A(rows), closed=True)
        if g.normals()[:, 1].sum() > 0:
            g.f = g.f[:, ::-1]
        le.append(g)
        for z in (-1, 1):       # little pads at the nose
            pass
    hw = np.abs(B.full.v[(np.abs(B.full.v[:, 2] - F['ez']) < .02) & (B.full.v[:, 1] < F['ec'][1] + .11) & (np.arange(len(B.full.v)) < 13380), 0]).max() * .93
    fr_.append(sweep(bez([(-e + .024, y + .003, F['ez'] + .004), (0, y - .001, F['ez'] + .008), (e - .024, y + .003, F['ez'] + .004)], 14), .0014, 8))
    for s in (-1, 1):
        fr_.append(sweep(bez([(s * (e + .024), y + .012, F['ez'] + .006), (s * (hw - .002), y + .017, F['ez'] + .0065), (s * hw, F['ec'][1] + .02, F['ez'] + .006), (s * hw, F['ec'][1] + .10, F['ez'] + .004), (s * hw * .97, F['ec'][1] + .118, F['ez'] - .014)], 26), np.stack([np.full(26, .0011), np.full(26, .0021)], 1), 8))
    out = []
    for ms, cls, col in ((fr_, 'gloss', frame_col), (le, 'lens', lens)):
        m = joined([Mesh(z.v, z.f) for z in ms])
        if up or turn:
            piv = A([0, F['ec'][1] + .08, F['ez'] + .01])
            R = A(rot3((1, 0, 0), turn))
            w = 1.05 - .20 * ss(-.085, -.01, m.v[:, 1] - piv[1])           # pushed up into the hair the arms close in
            m.v = (m.v - piv) * np.stack([w, w * 0 + 1, w * 0 + 1], 1) @ R.T * A([1, 1.24, 1.24]) + piv + A([0, back, up])
        rigid(B, m, 'head')
        out.append(Solid('glasses', m, cls, col))
    return out


@patch('sandals')
def sandals(B, col=(.17, .10, .06), sole=.016, band=True, trim=None):
    """Two layers of leather, a stitched edge, a broad band and a toe ring with a real thickness."""
    c, o, a = foot_outline(B, .004, 96)
    n = len(o)
    ring = lambda k, z: np.c_[o * k + c * (1 - k), np.full(n, z)]
    prof = [(.955, -sole), (.985, -sole + .0012), (.992, -sole * .62), (.975, -sole * .54), (.975, -sole * .50), (.998, -sole * .42), (1., -.0022), (.985, -.0004), (.95, .0), (.6, .0006), (.02, .0008)]
    m = grid(A([ring(k, z) for k, z in prof]), closed=True)
    if (m.normals()[2 * n:3 * n, :2] * (o - c)).sum() < 0:
        m.f = m.f[:, ::-1]
    ms = [m]
    v = B.skin
    fl = v.keep((v.v[:, 0] > 0)[v.f].all(1) & (v.v[:, 2] < .16)[v.f].all(1))
    b = fl.bvh()[0]

    def strap(y, dy, w, lift=.0014, k=40, rows=9, thick=.0026):
        P = []
        for e in np.linspace(-.5, .5, rows):
            yy = y + e * w
            q = fl.v[(np.abs(fl.v[:, 1] - yy) < .012) & (fl.v[:, 2] < .06)][:, 0]
            x0, x1 = q.min() - .002, q.max() + .002
            mid = A([(x0 + x1) / 2, yy, .0])
            row = []
            for t in np.linspace(0, 1, k):
                an = pi - pi * t
                d = norm(A([math.cos(an), dy, math.sin(an) * .9 + .02]))
                r = b.ray_cast((mid + d * .15).tolist(), (-d).tolist())
                row.append(A(r[0][:]) if r[0] is not None else mid + d * .05)
            P.append(row)
        P = A(P)
        for _ in range(3):
            P[:, 1:-1] = (P[:, :-2] + 2 * P[:, 1:-1] + P[:, 2:]) / 4
        g = grid(P)
        nn = g.normals()
        if nn[:, 2].sum() < 0:
            nn = -nn
        nn = nn.reshape(rows, k, 3)
        e = np.linspace(-1, 1, rows)[:, None, None]
        top_, bot = P + nn * (lift + thick * (1 - .5 * np.abs(e) ** 6)), P + nn * lift * .2
        Q = np.concatenate([top_, bot[::-1]], 0)
        g = grid(np.swapaxes(Q, 0, 1), closed=True)
        mid = (top_ + bot).mean(0) / 2
        if (g.normals() * (g.v - np.repeat(mid, 2 * rows, 0))).sum() < 0:
            g.f = g.f[:, ::-1]
        return g, [top_[1], top_[-2]]
    by = B.J['ball_l'][0][1]
    lines = []
    for y, w in ((by + .002, .044), (by + .080, .020)):
        g, l = strap(y, 0., w)
        ms.append(g)
        lines += l
    lo = joined([Mesh(z.v, z.f) for z in ms])
    shoe_weights(B, lo)
    out = [Solid('sandals', lo, 'leather', col, mirror=True)]
    st_ = [sweep(l, .0011, 6) for l in lines] + [torus(np.c_[o * .985 + c * .015, np.full(n, .0002)], .0009, 6)]
    s = joined([Mesh(z.v, z.f) for z in st_])
    shoe_weights(B, s)
    out.append(Solid('stitch', s, 'thread', trim if trim is not None else np.clip(A(col) * 2.6, 0, .8), mirror=True))
    return out


@patch('stock_shoes')
def stock_shoes(B, name, paint, tris=520, dens=.6, reach=.01, shaft=None):
    p = stock_shoes.old(B, name, paint, tris, dens, reach, shaft)
    p.low = p.high = finer(B, p.low, 1)
    return p


@patch('stock')
def stock(B, suit, choose, paint, tris, dens=1.0, name='suit', ao=False, out=0.0, far=1.0, picture=None, free=None, src=None):
    p = stock.old(B, suit, choose, paint, tris, dens, name, ao, out, far, picture, free, src)
    p.low = p.high = finer(B, p.low, 1)
    p.turned, p.stock = True, True
    return p


@patch('cap_')
def cap_(B, F, paint, peak=.062, size=1.06, name='cap', high=.018, tilt=6):
    sk = B.skin.v[B.skin.v[:, 2] > F['bz'] + .026]
    ax, ay = np.abs(sk[:, 0]).max() + .0075, (sk[:, 1].max() - sk[:, 1].min()) / 2 + .0085
    ce = A([0, (sk[:, 1].max() + sk[:, 1].min()) / 2, F['bz'] + .026])
    h = F['top'] - ce[2] + high
    n = 120
    a = np.arange(n) / n * 2 * pi
    key = A([(.955, -.0062), (.985, -.0072), (1.0, -.005), (1.02, .02), (1.0, h * .45), (.88, h * .76), (.62, h * .94), (.3, h * 1.0), (.02, h * 1.01)])
    prof = np.concatenate([key[:3], bez(key[2:], 34)[1:]])
    seam = lambda z: 1 - .010 * np.exp(-((np.abs(fr(a / (2 * pi) * 6) - .5) - .5) / .010) ** 2) * (z > .012)
    P = A([np.stack([np.cos(a) * ax * r * seam(z), np.sin(a) * ay * r * seam(z), z + .0022 * np.sin(a * 3 + z * 40) * (z > .02)], 1) for r, z in prof])
    m = grid(P, closed=True)
    if (m.normals() * (m.v - A([0, 0, h * .3]))).sum() < 0:
        m.f = m.f[:, ::-1]
    q = m.v[np.maximum(m.f, 0)]
    r = np.repeat(np.linspace(0, 1, len(prof)), n)[np.maximum(m.f, 0)]
    an = np.arctan2(q[..., 1], q[..., 0])
    m.uv = np.stack([np.cos(an), np.sin(an)], 2) * (1.02 - r)[..., None] * .13
    k = 49
    b = np.linspace(-pi * .5 - .95, -pi * .5 + .95, k)
    c = np.stack([np.cos(b), np.sin(b)], 1)
    kk = np.clip(np.cos((b + pi / 2) / .95 * pi / 2), 0, 1) ** .6
    r0 = np.stack([c[:, 0] * ax, c[:, 1] * ay, np.zeros(k)], 1)
    r1 = r0 + np.stack([c[:, 0] * .010, -peak * kk, -.012 * kk - .16 * peak * (np.abs(c[:, 0]) ** 2)], 1)
    T = np.linspace(0, 1, 14)
    top_ = [r0 + (r1 - r0) * t + A([0, 0, .0018 + .005 * math.sin(t * pi) + .00045 * math.sin(t * 40)]) for t in T]
    bot = [r0 + (r1 - r0) * t + A([0, 0, -.0016 + .004 * math.sin(t * pi)]) for t in T[::-1]]
    g = grid(A(top_ + bot), uv=np.stack(np.meshgrid(np.linspace(0, .16, k), np.linspace(0, .13, 28)), 2) + A([.2, .0]))
    if g.normals()[:k * 14, 2].mean() < 0:
        g.f, g.uv = g.f[:, ::-1], g.uv[:, ::-1]
    m = joined([m, g])
    m.v = m.v @ rot3((1, 0, 0), tilt).T + ce
    m.at['c'] = m.v.copy()
    rigid(B, m, 'head')
    p = Part(name, m, None, paint, dens=.9)
    bt = ball(ce + A([0, 0, h * 1.01]) @ rot3((1, 0, 0), tilt).T, .006, (1, 1, .5))
    rigid(B, bt, 'head')
    p.extra = [Solid('button', bt, 'thread', (.36, .26, .16))]
    return p


@patch('turban')
def turban(B, F, bands, paint, tris=900, size=1.0, tail=None, name='turban', crown=.5, dens=1.0, base=(.0, .02), ridge=.18):
    """Cloth wound round the head turn by turn: each turn is a loose rope of long folds that pull towards where it crosses the last one."""
    ce = A([0, (F['ey'] + F['back']) / 2 + .004, F['bz'] + .035])
    ax, ay = .084 * size, (F['back'] - F['ey']) / 2 * 1.02 * size
    rng = np.random.default_rng(3)
    n, seg, ms = 120, 32, []
    top_h = F['top'] - ce[2] + .012

    def add(P, rad, off, k, squeeze=None, open_=False):
        t = norm(np.roll(P, -1, 0) - np.roll(P, 1, 0)) if not open_ else norm(np.gradient(P, axis=0))
        o = norm((P - ce) * A([1, 1, .25]))
        o = norm(o - t * (o * t).sum(1, keepdims=True))
        up = np.cross(o, t)
        up = up * np.sign(up[:, 2:3] + 1e-9)
        b = np.arange(seg) / seg * 2 * pi
        L = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))])
        x = np.arange(len(P)) / len(P) * 2 * pi
        ph = rng.uniform(0, 6.28, 6)
        tw = .9 * np.sin(x + ph[0]) + x * (1 if not open_ else .5)
        q = b[None] + tw[:, None]
        f = np.abs(np.sin(q * 2.5 + ph[1])) ** .7 * .55 + np.abs(np.sin(q * 5.5 + ph[2] + .8 * np.sin(x[:, None] * 2))) ** .8 * .30 + np.abs(np.sin(q * 11 + ph[3] + 1.5 * np.sin(x[:, None] * 3))) * .12
        lay = 1 + ridge * 1.5 * (f - .5) * (.75 + .25 * np.sin(x[:, None] * 3 + ph[4]))
        Q = P[:, None] + (o[:, None] * (np.cos(b)[None, :, None] * .72) + up[:, None] * (np.sin(b)[None, :, None] * 1.12)) * (rad[:, None] * lay)[..., None]
        m = grid(Q if open_ else np.concatenate([Q, Q[:1]]), closed=True)
        if not open_:
            m.f = np.where(m.f >= len(P) * seg, m.f - len(P) * seg, m.f)
            m.v = m.v[:len(P) * seg]
        if (m.normals() * (m.v - np.repeat(P, seg, 0))).sum() < 0:
            m.f, m.uv = m.f[:, ::-1], m.uv[:, ::-1]
        m.uv = m.uv * A([2 * pi * rad.mean(), L[-1]])
        ms.append(m)
    for k, (h, r, ts, tf, bulge, off) in enumerate(bands):
        a = np.linspace(0, 2 * pi, n, endpoint=False) + off
        ph = rng.uniform(0, 6.28, 3)
        rr = 1 + bulge
        P = np.stack([np.cos(a) * (ax * rr + r * .3), np.sin(a) * (ay * rr + r * .3), h + np.cos(a) * ts + np.sin(a) * tf], 1) + ce
        add(P, r * (1 + .12 * np.sin(a * 2 + ph[0]) + .08 * np.sin(a * 5 + ph[2])), off, k)
    # one turn goes over the others, from the side of the brow up to the crown
    a = np.linspace(-2.2, .9, 100)
    r = bands[1][1]
    P = np.stack([np.cos(a) * ax * 1.12, np.sin(a) * ay * 1.16, np.interp(a, [-2.2, -1.4, .9], [.018, .040, bands[-1][0] + .012])], 1) + ce
    add(P, r * .80 * np.sin(np.linspace(.25, 2.95, 100)) ** .5, 0, 9, open_=True)
    # crown
    a = np.linspace(0, 2 * pi, 120, endpoint=False)
    kp = bez([(1.0, -.03, 0), (1.02, .0, 0), (1.0, top_h * .45, 0), (.82, top_h * .82, 0), (.5, top_h * 1.02, 0), (.18, top_h * 1.08, 0), (.01, top_h * 1.09, 0)], 26)
    Q = A([[[math.cos(x) * ax * r * (1 + .035 * abs(math.sin(x * 9 + h * 60)) * (r > .1)), math.sin(x) * ay * r * (1 + .035 * abs(math.sin(x * 9 + h * 60)) * (r > .1)), h] for x in a] for r, h, _ in kp]) + ce
    m = grid(Q, closed=True)
    if (m.normals() * (m.v - ce)).sum() < 0:
        m.f, m.uv = m.f[:, ::-1], m.uv[:, ::-1]
    m.uv = m.uv * A([2 * pi * ax, .22])
    ms.append(m)
    for i, m in enumerate(ms):
        m.uv = m.uv + A([i * 2., 0])
    lo = joined([Mesh(m.v, m.f, m.uv) for m in ms])
    rigid(B, lo, 'head')
    p = Part(name, lo, None, paint, dens=dens * .8)
    return p


@patch('headphones')
def headphones(B, F, src):
    c = B.neck + A([0, .010, .012])
    a = np.linspace(-.35, pi + .35, 60)
    q = np.stack([np.cos(a) * .074, c[1] + np.sin(a) * .072, c[2] + .012 + .010 * np.sin(a)], 1)
    dk, si = [sweep(q, np.stack([np.full(60, .0060), np.full(60, .0115)], 1), 18)], [sweep(q + A([0, 0, .0118]), .0013, 8)]
    for s in (0, -1):
        o = norm(A([1 if s == 0 else -1, -.55, 0]))
        at = q[s] + o * .004 + A([0, -.026, -.004])
        dk += [lathe([(.001, .0135), (.020, .0135), (.0225, .0150), (.0275, .0125), (.0312, .008), (.0325, .0), (.0325, -.004), (.030, -.0055)], 56, at, o), lathe([(.030, -.0060), (.0335, -.0085), (.0335, -.0135), (.029, -.0172), (.022, -.0160), (.018, -.012), (.001, -.012)], 56, at, o)]
        si += [torus(at + o * .0138 + 0.0205 * (np.cos(np.arange(48) / 48 * 2 * pi)[:, None] * norm(np.cross(o, [0, 0, 1.])) + np.sin(np.arange(48) / 48 * 2 * pi)[:, None] * A([0, 0, 1.])), .0011, 8)]
    out = []
    for ms, cls, col in ((dk, 'rubber', (.055, .05, .055)), (si, 'silver', (.75, .74, .73))):
        for m in ms:
            if (m.normals() * (m.v - m.v.mean(0))).sum() < 0 and len(m.v) < 60 * 18:
                pass
        m = joined([Mesh(z.v, z.f) for z in ms])
        m.w = np.zeros((len(m.v), B.nb))
        m.w[:, B.bi['spine_03']], m.w[:, B.bi['neck_01']] = .7, .3
        out.append(Solid('headphones', m, cls, col))
    return out


@patch('tiffin')
def tiffin(B, s='l'):
    """Three steel boxes, a frame and a wooden grip. It stands on the ground beside its owner while he claps."""
    ax, c = A([0, 0, -1.]), A([0, 0, .0885])
    pr = [(.001, .098), (.012, .098), (.013, .092), (.045, .0885), (.058, .083)]
    for k in range(3):
        z = .078 - k * .0545
        pr += [(.0605, z), (.0635, z - .001), (.0640, z - .0045), (.0618, z - .0070), (.0600, z - .0085), (.0600, z - .047), (.0585, z - .0505), (.0560, z - .0525)]
    pr += [(.05, -.0875), (.001, -.0885)]
    m = lathe(pr, 72, c, (0, 0, 1))
    if (m.normals() * (m.v - c)).sum() < 0:
        m.f = m.f[:, ::-1]
    x = A([1., 0, 0])
    bar = [sweep(bez([c + x * k * .0665 - A([0, 0, .080]), c + x * k * .0672 + A([0, 0, .07]), c + x * k * .062 + A([0, 0, .130]), c + x * k * .035 + A([0, 0, .152]), c + A([0, 0, .156])], 40), np.stack([np.full(40, .0045), np.full(40, .0016)], 1), 10, up=(0, 1, 0)) for k in (1, -1)]
    g = sweep(np.linspace(c + A([-.036, 0, .157]), c + A([.036, 0, .157]), 24), .0068 * (1 + .12 * np.cos(np.linspace(-3, 3, 24))), 18, up=(0, 0, 1))
    out = [Solid('tiffin', joined([Mesh(z.v, z.f) for z in [m] + bar]), 'steel', (.72, .72, .70)), Solid('tiffin', Mesh(g.v, g.f), 'wood', (.36, .19, .09))]
    for p in out:
        p.ground = True
        rigid(B, p.low, 'Root')
        p.low.v = p.low.v + A([.33, -.16, 0])
    return out


# buttons sewn on where the placket is
_kurta = folk_who.kurta


@patch('kurta')
def kurta(B, base, hem_z, *a, **k):
    ps, lo, hi = _kurta(B, base, hem_z, *a, **k)
    pl = k.get('borders', {}).get('placket')
    if pl:
        z = np.arange(math.ceil(pl[1] / .075 - .5) + .5, 99) * .075
        z = z[z < B.neck[2] - .012]
        c = lo.at['c']
        front = c[:, 1] < yaxis(B, c[:, 2])
        disc, dent = [], []
        for q in z:
            i = np.argmin(np.where(front, np.hypot(c[:, 0], c[:, 2] - q), 9))
            p, nn = lo.v[i], norm(relax(lo.normals(), lo.f, .5, 3)[i])
            b = lathe([(.0001, .0008), (.0036, .0008), (.0042, .0013), (.0052, .0013), (.0056, .0006), (.0054, -.0010), (.0001, -.0010)], 24, p + nn * .0022, nn)
            if (b.normals() * (b.v - p)).sum() < 0:
                b.f = b.f[:, ::-1]
            b.w = np.repeat(lo.w[i:i + 1], len(b.v), 0)
            b = Solid('buttons', b, 'gloss', (.62, .55, .42))
            b.on = ps[0].name, i, p + nn * .0022, nn
            disc.append(b)
        ps += disc
    return ps, lo, hi


# ------------------------------------------------------------------ faces that enjoy the party
JOY = dict(dance_a=.45, dance_b=.45, dance_c=.45, dj=.45, friend_a=.45, friend_b=.30, didi=.60, lelo=.45, mithi=.45, tank=.40, thepla=.45, worker_a=.50, worker_b=.45)


def spec_of(who):
    P = dict(WHO[who])
    f = dict(P['face'])
    f['mouth-corner-puller'] = min(1.0, f.get('mouth-corner-puller', 0) + JOY.get(who, 0))      # a broad closed smile that lifts the cheeks
    f['mouth-elevation'] = .18
    for q in ('left', 'right'):
        f[f'eye-{q}-slit'] = f.get(f'eye-{q}-slit', 0) + .22
        f[f'eyebrows-{q}-inner-up'] = f.get(f'eyebrows-{q}-inner-up', 0) + .40
        f[f'eyebrows-{q}-up'] = .15
    P['face'] = f
    return P


def flat_list(x):
    for p in x:
        if p is None:
            continue
        if isinstance(p, (list, tuple)):
            yield from flat_list(p)
        else:
            yield p
            yield from flat_list(getattr(p, 'extra', []) or [])


def make(who):
    P = spec_of(who)
    H = human(P)
    B = Body(H)
    F = face_marks(B)
    P['grow'] = beard_zone(F, P['beard']) if P.get('beard') else None
    ps = list(flat_list(P['make'](B, F, P)))
    return P, H, B, F, ps
