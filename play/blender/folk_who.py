# The people of Kutch, part 6: who they are. Face, build, colours and clothes of the fifteen persons.
from folk_body import *

KHAKI, OLIVE, WHITE, RUST, SILVER, BRASS = [A(c) for c in ((.545, .465, .34), (.36, .37, .23), (.84, .81, .75), (.47, .21, .135), (.72, .71, .70), (.62, .47, .25))]


# ------------------------------------------------------------------ helpers
def yaxis(B, z):
    if not hasattr(B, '_ya'):
        zs = np.linspace(B.kn[2], B.neck[2], 14)
        v = B.skin.v[B.skin.w[:, B.arm].sum(1) < .3]
        ys = []
        for q in zs:
            s = v[np.abs(v[:, 2] - q) < .03]
            ys.append((s[:, 1].min() + s[:, 1].max()) / 2)
        B._ya = (zs, A(ys))
    return np.interp(z, *B._ya)


def armw(B, m):
    return m.w[:, B.arm].sum(1)


def ids_top(B, m):
    c = fc(m)
    q = m.f >= 0
    a = (armw(B, m)[m.f] * q).sum(1) / q.sum(1) > .55
    back = c[:, 1] > yaxis(B, c[:, 2])
    s = np.sin(B.armt(c)[:, 1]) > 0
    return np.where(a, 2 + (c[:, 0] > 0) * 2 + s, back.astype(int))


def ids_legs(B, m):
    c = fc(m)
    s = np.sin(B.legt(c)[:, 1]) > 0
    return (c[:, 0] > 0) * 2 + s


def st(B, d):
    """Where a texel of a top lies on the cut cloth: metres round, metres up (or down the sleeve), sleeve or not."""
    c = d['c']
    at = B.armt(c)
    arm = (at[:, 0] > .02) & (at[:, 2] < .13) & (np.abs(c[:, 0]) > B.sh[0] * .82) & (c[:, 2] > B.sh[2] - .9 * np.abs(c[:, 0]) - .06)
    dy = c[:, 1] - yaxis(B, c[:, 2])
    k = ss(B.chest + .02, B.sh[2] + .02, c[:, 2])        # over the shoulder the cloth lies flat: no fan round the neck
    dd = np.where(dy < 0, -1, 1) * (np.abs(dy) * (1 - k) + np.maximum(np.abs(dy), .105) * k)
    an = np.arctan2(dd, c[:, 0])
    s = np.where(arm, at[:, 1] * .055, an * .165)
    t = np.where(arm, -at[:, 3], c[:, 2] + np.maximum(.105 - np.abs(dy), 0) * .9 * k)
    return s, t, arm, at


def cloth(B, name, lo, hi, paint, ids, dens=1.0, free=None, turned=True, far=1.0, reach=.035):
    chart(lo, ids(B, lo) if callable(ids) else ids)
    density(lo, 1)
    f = np.zeros(len(lo.v)) if free is None else free(lo.v)
    if turned:
        lo, f = hem(lo, f)
    return Part(name, lo, hi, paint, dens=dens, free=f, reach=reach, far=far)


def swing(z0, z1, k=.6):
    return lambda v: ss(z0, z1, v[:, 2]) * k


def layer(m_lo, m_hi, pick, off, extra=None):
    """A second garment that lies on the first: same cloth, same weights, a little further out."""
    out = []
    for m in (m_lo, m_hi):
        n = norm(relax(m.normals(), m.f, .5, 2))
        q = m.copy()
        q.v = m.v + n * off
        f = pick(q)
        out.append(q.keep(f))
    return out


def garment(B, base, hem_z=None, hem_h=0.0, cuff=None, cuff_h=0.0, yoke=None, placket=None, collar=None, extra=None, z_down=None, neckline=0.0, **kw):
    """Paint for a top. base(s, t): colours. Borders, yoke and placket come from the game's embroidery."""
    def paint(d):
        s, t, arm, at = st(B, d)
        c = d['c']
        col = base(s, t)
        bump, gl = np.zeros(len(s)), np.zeros(len(s))

        def lay(k, q):
            nonlocal col, bump, gl
            a, b, m = q
            col = over(col, a, k)
            bump = bump * (1 - k) + b * k
            gl = np.maximum(gl * (1 - k), m * k)
        if yoke is not None:
            half, low, kind = yoke
            top_ = B.neck[2]
            z = c[:, 2]
            k = (np.abs(c[:, 0]) < half) & (z > low) & (c[:, 1] < yaxis(B, z)) & ~arm
            if kind == 'patch':
                q = kutchi('patch', c[:, 0] / .52 + .5, (z - low) / .13 % 1)
            else:
                q = kutchi('band', z / .30, (c[:, 0] / half * .5 + .5) * 3 % 1)
            lay(k.astype(float), q)
            e = np.maximum(np.abs(np.abs(c[:, 0]) - half), 0) < .004
            col = over(col, CREAM, (e & (z > low) & (c[:, 1] < yaxis(B, z)) & ~arm).astype(float))
        if hem_h:
            k = (~arm & (t < hem_z + hem_h)).astype(float)
            lay(k, kutchi('band', s / (8 * hem_h), (t - hem_z) / hem_h))
        if cuff_h:
            k = (arm & (at[:, 0] > 0) & (-t > cuff - cuff_h)).astype(float)
            lay(k, kutchi('band', s / (8 * cuff_h), (-t - cuff + cuff_h) / cuff_h))
        if placket is not None:
            pc, pz = placket
            k = ((np.abs(c[:, 0]) < .014) & (c[:, 1] < yaxis(B, c[:, 2])) & (c[:, 2] > pz) & ~arm).astype(float)
            col = over(col, pc, k * .85)
            e = np.exp(-((np.abs(c[:, 0]) - .014) / .0018) ** 2) * (c[:, 2] > pz) * (c[:, 1] < yaxis(B, c[:, 2])) * ~arm
            col = col * (1 - .45 * e[:, None])
            bt = np.hypot(c[:, 0], (fr(c[:, 2] / .075) - .5) * .075) < .0055
            col = over(col, A([.8, .74, .6]), bt * k * .9)
        if extra:
            col = extra(d, col, s, t, arm)
        d['bump'] = bump + d.get('bump', 0)
        d['gloss'] = np.maximum(gl, .04)
        return fabric(d, col, **kw)
    return paint


def flat(c):
    return lambda s, t: np.tile(A(c, float), (len(s), 1))


def skirt_paint(base, height, band=.10, r=.5, rows=(), top_band=0.0, folds_dark=.5):
    """at['c'] = (angle, 0..1 down). rows: (0..1 down, width in metres, row name) more borders."""
    def paint(d):
        a, t = d['c'][:, 0], d['c'][:, 1]
        s, z = a * r, (1 - t) * height
        col = base(s, z)
        bump, gl = np.zeros(len(s)), np.zeros(len(s))
        for zz, h, kind in [(0, band, 'band')] + list(rows):
            if not h:
                continue
            k = ((z >= zz) & (z < zz + h)).astype(float)
            n = max(1, round(2 * pi * r / (4 * h)))
            q, b, m = kutchi(kind, a / (2 * pi) * n, (z - zz) / h)
            col = over(col, q, k)
            bump = bump + b * k
            gl = np.maximum(gl, m * k)
        d['bump'], d['gloss'] = bump, np.maximum(gl, .04)
        return fabric(d, col, cav=.75 * folds_dark * 2 if folds_dark else .5)
    return paint


def metal(col, gloss=.96, lines=None):
    def paint(d):
        P = d['P']
        c = np.tile(A(col, float), (len(P), 1)) * (.94 + .12 * noise(P, 26))[:, None]
        if lines is not None:
            k = lines(d)
            c = c * (.45 + .55 * k)[:, None]
            d['bump'] = k * .0012
        d['gloss'] = np.full(len(P), gloss)
        return c
    return paint


def solid(col, gloss=.2):
    def paint(d):
        d['gloss'] = np.full(len(d['P']), gloss)
        return np.tile(A(col, float), (len(d['P']), 1)) * (.92 + .16 * noise(d['P'], 60))[:, None]
    return paint


def slab(size, r=.0):
    """A box centred at 0 with its own simple picture layout."""
    x, y, z = A(size) / 2
    v = A([[sx * x, sy * y, sz * z] for sz in (-1, 1) for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))])
    f = A([[3, 2, 1, 0], [4, 5, 6, 7], [0, 1, 5, 4], [1, 2, 6, 5], [2, 3, 7, 6], [3, 0, 4, 7]])
    uv = []
    ox = 0
    for q in f:
        p = v[q]
        a, b = np.linalg.norm(p[1] - p[0]), np.linalg.norm(p[2] - p[1])
        uv.append([[ox, 0], [ox + a, 0], [ox + a, b], [ox, b]])
        ox += a + .004
    return Mesh(v, f, A(uv))


def move(m, R, at):
    m.v = m.v @ np.asarray(R).T + A(at)
    if (np.linalg.det(np.asarray(R))) < 0:
        m.f = m.f[:, ::-1]
    return m


def hand_frame(B, s):
    """Palm centre and directions of a hand: fingers, towards the index, out of the palm."""
    J = B.J
    h, m, i, p = [J[q + '_' + s][0] for q in ('hand', 'middle_01', 'index_01', 'pinky_01')]
    f = norm(m - h)
    x = norm(i - p)
    x = norm(x - f * (x @ f))
    n = np.cross(f, x)
    side = 1 if s == 'l' else -1
    if n @ A([-side * .8, 0, -.6]) < 0:
        n = -n
    return h + (m - h) * .92, f, x, n


def held(B, s, ms, paint, dens=.6, name='prop', far=.5):
    m = joined(ms) if isinstance(ms, list) else ms
    rigid(B, m, 'hand_' + s)
    return Part(name, m, None, paint, dens=dens, far=far)


def scalp(B, k=.5, n=2, up=0.0):
    x = soft_group(B, 'scalp', n)
    return x[B.full.f].mean(1) > k


def deep(B):
    return scalp(B, .97, 14)


def neck_open(B, depth=.05, half=.075, base=.0):
    nz = B.neck[2]

    def g(P):
        front = ss(.0, -.05, P[:, 1] - B.neck[1])
        k = nz + base - depth * front
        return np.where(np.abs(P[:, 0]) < half + .03, P[:, 2] - k, P[:, 2] - nz - .03)
    return g


def collar(B, lo, h=.028, out=.004, gap=.0, name='collar', paint=None, dens=.8):
    """A standing band on the neck opening of the garment lo."""
    lp = max([l for l in lo.loops()], key=lambda l: lo.v[l, 2].mean())
    p = lo.v[lp]
    c = p.mean(0)
    an = np.arctan2(p[:, 1] - c[1], p[:, 0])
    a = np.linspace(-pi / 2 + gap, 1.5 * pi - gap, 25)
    o = np.argsort(an)
    f = lambda x: np.stack([np.interp((x + pi) % (2 * pi) - pi, an[o], p[o][:, k], period=2 * pi) for k in range(3)], 1)
    b = f(a)
    d = norm((b - c) * A([1, 1, 0]))
    up = A([0, .25, 1.0])
    rows = [b - up * .006 + d * out, b + up * h * .5 + d * (out - .003), b + up * h + d * (out - .008), b + up * h * .96 + d * (out - .014), b + up * h * .3 + d * (out - .016)]
    m = grid(A(rows), uv=np.stack(np.meshgrid(np.linspace(0, .42, 25), [0, .016, .03, .038, .055]), 2))
    if (m.normals()[25:50] * d).sum() < 0:
        m.f, m.uv = m.f[:, ::-1], m.uv[:, ::-1]
    skin_weights(B, m, 1, src=lo)
    m.at['c'] = m.v.copy()
    return Part(name, m, None, paint, dens=dens, far=.6)


def on_surface(meshes, pts, lift=.006, smooth=6):
    """Lay a line on the clothed body. Returns points and outward directions."""
    s = joined([Mesh(m.v, m.f) for m in meshes])
    p = np.asarray(pts, float)
    i, b, (t, _, _) = nearest(s, p)
    n = s.normals()
    q = (s.v[t[i]] * b[..., None]).sum(1)
    nn = norm((n[t[i]] * b[..., None]).sum(1))
    for _ in range(smooth):
        nn[1:-1] = norm(nn[:-2] + nn[1:-1] * 2 + nn[2:])
        q[1:-1] = (q[:-2] + q[1:-1] * 2 + q[2:]) / 4
    return q + nn * lift, nn


def sash(B, name, meshes, ctrl, width, paint, n=80, lift=.010, folds=3, depth=.007, taper=None, free=None, src=None, na=5, dens=.9, seed=1, project=True, smooth=8):
    p = bez(ctrl, n)
    if project:
        q, nn = on_surface(meshes, p, lift, smooth)
    else:
        q, nn = p, norm(np.stack([p[:, 0] * .3, p[:, 1] - B.neck[1], p[:, 2] * 0], 1))
    lo, hi = ribbon(q, nn, width, na, folds=folds, depth=depth, taper=taper, seed=seed)
    skin_weights(B, lo, 5, src=src)
    f = np.zeros(len(lo.v)) if free is None else free(lo.v, lo.at['c'])
    return Part(name, lo, hi, paint, dens=dens, free=f, reach=.03, far=.9)


def ribbon_paint(base, width, border=.02, bcol=OCHRE, length=2.0, ends=.05):
    def paint(d):
        s, x = d['c'][:, 0], d['c'][:, 1]
        col = base(s, x * width)
        e = np.minimum(x, 1 - x) * width
        col = over(col, bcol, ss(border, border * .85, e) * ss(border * .25, border * .4, e))
        if ends:
            k = np.minimum(s, length - s)
            col = over(col, CREAM, (fr(k / (ends * .5)) < .35) * (k < ends) * .8)
        return fabric(d, col, cav=.6)
    return paint


def neck_roll(B, r=.022, tilt=.05, up=.0, wide=1.0, paint=None, name='scarf', src=None, seg=9, wob=.25, dens=.8, drop=0.0):
    """Cloth wound loosely round the neck."""
    c = B.neck + A([0, .0, .0 + up])
    nr = .060 * wide

    def ring(n, sg, amp):
        a = np.arange(n) / n * 2 * pi
        p = np.stack([np.cos(a) * (nr + r * .9), np.sin(a) * (nr * 1.02 + r * .9), np.sin(a) * tilt + .012 * np.cos(2 * a) - drop * np.maximum(-np.sin(a), 0) ** 3], 1) + c
        o = norm((p - c) * A([1, 1, 0]))
        t = norm(np.roll(p, -1, 0) - np.roll(p, 1, 0))
        o = norm(o - t * (o * t).sum(1, keepdims=True))
        u = np.cross(o, t)
        u = u * np.sign(u[:, 2:])
        b = np.arange(sg) / sg * 2 * pi
        k = 1 + amp * np.sin(b[None] * 4 + 2 * np.sin(a[:, None] * 2) + 1) + amp * .6 * np.sin(b[None] * 7 + 3 * np.sin(a[:, None] * 3))
        rr = r * (1 + .2 * np.sin(a * 3 + 1))[:, None] * k
        Q = p[:, None] + o[:, None] * (np.cos(b)[None] * rr * .8)[..., None] + u[:, None] * (np.sin(b)[None] * rr)[..., None]
        Q = np.concatenate([Q, Q[:, :1]], 1)
        Q = np.concatenate([Q, Q[:1]], 0)
        U = np.stack(np.meshgrid(np.linspace(0, 2 * pi * r, sg + 1), np.linspace(0, 2 * pi * (nr + r), n + 1)), 2)
        m = grid(Q, uv=U)
        if (m.normals() * (m.v - np.repeat(np.concatenate([p, p[:1]]), sg + 1, 0))).sum() < 0:
            m.f, m.uv = m.f[:, ::-1], m.uv[:, ::-1]
        m.at['c'] = np.stack([U[..., 1].ravel(), U[..., 0].ravel(), np.zeros(U[..., 0].size)], 1)
        return m
    lo, hi = ring(20, seg, wob * .4), ring(90, 40, wob)
    skin_weights(B, lo, 3, src=src)
    return Part(name, lo, hi, paint, dens=dens, reach=.03, far=.6)


def bracelet(B, joint, t0, t1, n, paint, r=.004, side=1, limb='arm', name='bangles', gap=.003, seg=12, grow=.004, dens=.8, mirror=True, bone=None):
    """Rings on an arm or a leg, from t0 to t1 along the limb, drawn as one ridged sleeve."""
    pts = [B.sh, B.el, B.wr] if limb == 'arm' else [B.J['thigh_l'][0], B.kn, B.an]
    i = min(int((t0 + t1) / 2), 1)
    a, b = pts[i], pts[i + 1]
    d = norm(b - a)
    x = norm(np.cross(d, [0, 1, 0]))
    y = np.cross(d, x)
    sk = B.skin
    v = sk.v[sk.v[:, 0] > 0]
    an = np.arange(seg) / seg * 2 * pi
    rows = []
    zs = np.linspace(t0 - i, t1 - i, max(2, n))
    for q in zs:
        c = a + (b - a) * q
        s = v[np.abs((v - c) @ d) < .014]
        s = s[np.linalg.norm(s - c, axis=1) < .11]
        rr = np.array([max(((s - c) @ (x * math.cos(k) + y * math.sin(k))).max(), .02) for k in an]) + grow
        rr = rr * .4 + rr.mean() * .6
        rows.append(c + (x * np.cos(an)[:, None] + y * np.sin(an)[:, None]) * rr[:, None])
    R = [rows[0] - (rows[0] - rows[0].mean(0)) * .12] + rows + [rows[-1] - (rows[-1] - rows[-1].mean(0)) * .12]
    m = grid(A(R), closed=True)
    m.uv = m.uv * A([.2, np.linalg.norm(b - a) * (t1 - t0)])
    if (m.normals()[seg:2 * seg] * (R[1] - R[1].mean(0))).sum() < 0:
        m.f, m.uv = m.f[:, ::-1], m.uv[:, ::-1]
    L = np.repeat(np.linspace(0, 1, len(R)), seg)
    m.at['c'] = np.stack([np.tile(an, len(R)), L * n, L * 0], 1)
    skin_weights(B, m, 2)
    if bone:
        rigid(B, m, bone)
    return Part(name, m, None, paint, dens=dens, mirror=mirror, far=.5)


def ringed(col, col2=None, k=1.0, gloss=.5):
    def paint(d):
        t = d['c'][:, 1] * k
        w = np.abs(fr(t) - .5) * 2
        c = np.tile(A(col, float), (len(t), 1))
        if col2 is not None:
            c = np.where((np.floor(t) % 3 == 1)[:, None], A(col2), c)
        d['bump'] = (1 - w ** 2) * .0016
        d['gloss'] = np.full(len(t), gloss) * ss(1, .5, w)
        return c * (.35 + .65 * ss(1.0, .55, w))[:, None]
    return paint


def necklace(B, src, drop=.10, r=.006, paint=None, half=.075, name='necklace', n=26, seg=6):
    a = np.linspace(-.25 * pi, 1.25 * pi, n)
    c = B.neck + A([0, 0, -.005])
    p = np.stack([np.cos(a) * half * -1, c[1] - np.maximum(np.sin(a), -.6) * .07, c[2] + .02 - np.maximum(np.sin(a), 0) * drop + np.maximum(-np.sin(a), 0) * .03], 1)
    q, nn = on_surface(src, p, r * .6, 3)
    m = sweep(q, np.stack([np.full(n, r * 1.8), np.full(n, r)], 1), seg, cap=True, up=nn[0])
    m.uv = m.uv * A([.05, .35])
    skin_weights(B, m, 2, src=joined([Mesh(s.v, s.f, None, s.w) for s in src]))
    L = np.repeat(np.linspace(0, 1, n), seg)
    m.at['c'] = np.concatenate([np.stack([L * 0, L * 42, L * 0], 1), np.zeros((2, 3))])
    return Part(name, m, None, paint or ringed(SILVER, gloss=.97), dens=1.0, far=.4)


def veil(B, F, z_hem, paint, face=1.02, chest=.62, ease=.012, cols=44, rows=24, folds=11, depth=.016, extra_top=0.0, name='odhni', back=0.0, dens=1.0, src=None, lift=.0, free_k=.6, low_open=None, under=()):
    """The veil: over the crown, down behind the ears, over the shoulders and the back; open in front."""
    top_ = F['top'] + .012 + extra_top
    yc = F['ec'][1] + .085
    rng = np.random.default_rng(5)
    ph = rng.uniform(0, 6.28, 5)
    hv = B.skin.v[B.skin.v[:, 2] > F['chin']]
    ev = np.vstack([m.v[armw(B, m) < .4] for m in under]) if under else None

    def build(nc, nr):
        u = np.linspace(-1, 1, nc)
        zs = np.concatenate([top_ - (1 - np.cos(np.linspace(.02, 1, max(4, nr // 4)) * pi / 2)) * .085, np.linspace(top_ - .085, z_hem, nr - max(4, nr // 4) + 1)[1:]])
        P, C, prev, yprev = [], [], None, yc
        for k, z in enumerate(zs):
            op = np.interp(z, [B.chest - .12, B.neck[2] - .01, F['mz'], F['ez'], F['bz'] + .035, F['bz'] + .055, top_], [chest if low_open is None else low_open, chest * 1.05, face, face * .98, face * .72, .30, .0])
            a = pi / 2 + u * (pi - op)            # pi/2 is straight behind
            dirs = np.stack([np.cos(a), np.sin(a)], 1)
            if z > F['chin'] - .02:
                s = np.sqrt(np.clip(1 - ((z - (top_ - .085)) / .087) ** 2, .0, 1)) if z > top_ - .085 else 1.0
                ax, ay = (np.abs(hv[:, 0]).max() * .96 + ease + extra_top * .1), (hv[:, 1].max() - hv[:, 1].min()) / 2 * .92 + ease
                r = s / np.sqrt((dirs[:, 0] / ax) ** 2 + (dirs[:, 1] / ay) ** 2)
                cy = yc
            else:
                h, c2 = B.outline(z, a, .035, extra=ev)
                r = h + ease + lift + depth * .75
                cy = c2[1]
            y = cy
            Q = np.stack([dirs[:, 0] * r, y + dirs[:, 1] * r], 1)
            if prev is not None:       # it cannot fall inwards much under gravity
                rn, rp = np.linalg.norm(Q - A([0, yc]), axis=1), np.linalg.norm(prev - A([0, yc]), axis=1)
                kk = np.maximum(rn, np.minimum(rp * .985, rn + .05)) / np.maximum(rn, 1e-6)
                if z < top_ - .085:
                    Q = A([0, yc]) + (Q - A([0, yc])) * kk[:, None]
            prev = Q
            down = ss(F['ez'], B.chest - .05, z)
            f = np.sin(u * folds * pi * (1 + .1 * np.sin(u * 3 + ph[0])) + ph[1] + .5 * np.sin(z * 9 + ph[2]))
            f = f * depth * (.18 + .82 * down) * (.7 + .3 * np.sin(u * 5 + ph[3])) + .003 * np.sin(z * 60 + u * 7) * (z > F['chin'])
            Q3 = np.concatenate([Q + dirs * f[:, None], np.full((nc, 1), z) + (.02 * np.abs(u[:, None]) ** 2 * (z < B.chest)) + .006 * np.sin(u[:, None] * 9) * (z < B.chest)], 1)
            P.append(Q3)
            C.append(np.stack([u * .62, np.full(nc, top_ - z), np.zeros(nc)], 1))
        return A(P), A(C)
    out = []
    for nc, nr in ((cols, rows), (cols * 5, rows * 5)):
        P, C = build(nc, nr)
        w = np.linalg.norm(np.diff(P, axis=1), axis=2).sum(1)
        L = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P[:, nc // 2], axis=0), axis=1))])
        U = np.stack([np.linspace(-.5, .5, nc)[None] * np.maximum(w[:, None], .12), np.repeat(-L[:, None], nc, 1)], 2)
        C[..., 0], C[..., 1] = U[..., 0], L[:, None]
        C[..., 2] = np.minimum(np.linspace(0, 1, nc), 1 - np.linspace(0, 1, nc))[None] * w[:, None]
        m = grid(P, uv=U)
        n = m.normals()
        if (n * (m.v - A([0, yc, B.chest]))).sum() < 0:
            m.f, m.uv = m.f[:, ::-1], m.uv[:, ::-1]
        m.at['c'] = C.reshape(-1, 3)
        out.append(m)
    lo, hi = out
    ow = ~np.isin(np.arange(len(B.skin.v)), [])
    skin_weights(B, lo, 10)
    arm = [B.bi[b] for b in B.bones if b[:4] in ('lowe', 'hand', 'inde', 'midd', 'ring', 'pink', 'thum', 'thig', 'calf')]
    lost = lo.w[:, arm].sum(1)
    lo.w[:, arm] = 0
    lo.w[:, B.bi['spine_03']] += lost
    for s in 'lr':      # the arm lifts the cloth only a little
        k = lo.w[:, B.bi['upperarm_' + s]] * .55
        lo.w[:, B.bi['upperarm_' + s]] -= k
        lo.w[:, B.bi['clavicle_' + s]] += k
    hd = ss(B.neck[2] + .03, F['chin'] + .02, lo.v[:, 2])
    q = np.zeros_like(lo.w)
    q[:, B.bi['head']] = 1
    lo.w = four(lo.w * (1 - hd[:, None]) + q * hd[:, None])
    fr_ = ss(B.chest, z_hem, lo.v[:, 2]) * free_k
    lo, fr2 = hem(lo, fr_, depth=.010, thick=.004)
    return Part(name, lo, hi, paint, dens=dens, free=fr2, reach=.03, far=1.0)


def veil_paint(base, border=.035, hem_len=None):
    def paint(d):
        c = d['c']
        col = base(c[:, 0], c[:, 1])
        k = (c[:, 2] < border).astype(float)
        q, b, m = kutchi('band', c[:, 1] / (8 * border), c[:, 2] / border)
        if border < .03:      # too narrow for embroidery: two woven stripes
            x = c[:, 2] / border
            q = np.where(((x > .15) & (x < .45))[:, None], OCHRE * .8, np.where(((x > .6) & (x < .75))[:, None], CREAM * .9, DEEP))
            b, m = b * 0, m * 0
        col = over(col, q, k)
        d['bump'], d['gloss'] = b * k, np.maximum(m * k, .05)
        return fabric(d, col, cav=.7)
    return paint


# ------------------------------------------------------------------ stock suits, taken apart
def pieces(m):
    """Connected pieces, biggest first."""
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
    ks, n = np.unique(r, return_counts=True)
    return [m.keep(r == k) for k in ks[np.argsort(-n)]]


def stock(B, suit, choose, paint, tris, dens=1.0, name='suit', ao=False, out=0.0, far=1.0, picture=None, free=None, src=None):
    """The faces of a stock suit for which choose(mesh, face centres) is true, recoloured by paint(shade, d)."""
    if src is None:
        src = asset(B.H, 'Clothes', f'clothes/{suit}/{suit}.mhclo')
    fm = choose(src, fc(src))
    hi = src.keep(fm)
    if out:
        hi.v = hi.v + norm(relax(hi.normals(), hi.f, .5, 2)) * out
    lo = decimate(hi.copy(), tris, B.bones)
    lo.w = four(lo.w)
    d0 = os.path.join(DATA, 'clothes', suit)
    fs = os.listdir(d0)
    img = os.path.join(d0, next(x for x in fs if ('_ao' if ao else 'diffuse') in x))
    nm = [x for x in fs if 'normal' in x]

    def pt(d):
        q = sample(image(img), d['uv'])[:, :3]
        return paint(q, d)
    f = None if free is None else free(lo.v)
    return Part(name, lo, hi, pt, dens=dens, nmap=os.path.join(d0, nm[0]) if nm else None, reach=.012, far=far, free=f)


def tint(col, gain=1.0, mid=.55, wear=.10, more=None, gloss=.05, dust=.0, keepc=0.0):
    def paint(q, d):
        l = q.mean(1)
        k = np.clip(l / mid, .15, 1.7) ** gain
        c = A(col, float) * k[:, None]
        if keepc:
            c = c * (1 - keepc) + q * keepc
        if more:
            c = more(c, q, d)
        d['gloss'] = np.maximum(d.get('gloss', 0), gloss)
        return fabric(d, c, wear=wear, dust=dust, cav=.4)
    return paint


def leather(col, dust=.5, sock=None):
    def mk(img):
        def paint(d):
            q = sample(image(img), d['uv'])[:, :3]
            l = q.mean(1, keepdims=True)
            c = A(col, float) * np.clip(l / .40, .3, 1.8)
            if sock is not None:
                c = np.where((d['P'][:, 2] > .085)[:, None], A(sock) * (.7 + .5 * l), c)
            d['gloss'] = np.full(len(l), .25)
            return fabric(d, c, dust=dust, dust_z=.10)
        return paint
    return mk


# ------------------------------------------------------------------ hair styles
def crop(B, F, t=.016, front=.010, tris=620, paint=None, amp=.005, clump=(.005, .05), dens=1.8, back=.010, maxz=9.0):
    """Short hair, fuller on top."""
    def th(P):
        up = ss(F['ez'] + .01, F['top'] - .02, P[:, 2])
        return .0035 + (t - .0035) * up + front * np.exp(-((P[:, 1] - F['ey'] - .02) / .03) ** 2) * up * .5 + back * .3 * ss(F['ec'][1] + .10, F['back'], P[:, 1])
    return shell(B, F, scalp(B, .45) & (fc(B.full)[:, 2] < maxz), th, comb_crown(F), tris, paint=paint or hair(), noise_amp=amp, clump=clump, dens=dens)


def swept(B, F, n=30, seed=3, paint=None, length=.024, width=.0052):
    """Short locks along the forehead and over the top, brushed back: they break the edge of the shell."""
    return locks(B, F, n, length, width, seed, 'front', forward=-1.1, curl=.55, paint=paint)


def parted(B, F, t=.010, tris=620, paint=None, dens=1.8, bun=.0):
    """Hair drawn back from a middle parting."""
    def th(P):
        part = np.exp(-(P[:, 0] / .006) ** 2) * ss(F['top'] - .06, F['top'] - .01, P[:, 2] + (F['ec'][1] + .10 - P[:, 1]) * .5)
        side = ss(.0, .05, np.abs(P[:, 0]))
        return t * (.75 + .5 * side) - part * t * .75 + bun * np.exp(-(((P[:, 1] - F['back']) / .03) ** 2 + ((P[:, 2] - F['ez'] + .02) / .04) ** 2 + (P[:, 0] / .04) ** 2))
    return shell(B, F, scalp(B, .45), th, comb_part(F), tris, paint=paint or hair(gloss=.42), noise_amp=.0014, noise_f=18, clump=(.0018, .10), dens=dens)


def locks(B, F, n, length, width, seed=0, where='all', paint=None, forward=.5, curl=.5):
    rng = np.random.default_rng(seed)
    m = B.full.keep(B.H['body'] & scalp(B, .6))
    c = fc(m)
    if where == 'top':
        c = c[(c[:, 2] > F['ez'] + .068)]
    if where == 'front':
        c = c[(c[:, 2] > F['ez'] + .062) & (c[:, 1] < F['ey'] + .085)]
    p = c[rng.choice(len(c), n, replace=len(c) < n)]
    k = A([0, F['ec'][1] + .10, F['top'] + .02])
    d = norm(p - k) + A([0, -forward, .10]) + rng.normal(0, .25, (n, 3))
    nn = norm(p - A([0, F['ec'][1] + .085, F['ez'] + .02]))
    return tufts(B, F, p + nn * .008, d, length, width, seed=seed, paint=paint or hair(), curl=curl)


def beard(B, F, t=.010, kind='beard', tris=260, paint=None, name='beard', dens=.9, amp=.002, k=.5, chin=0.0):
    g = beard_zone(F, kind)

    def th(P):
        z = g(P)
        return .001 + t * z * (1 + chin * np.exp(-((P[:, 0] / .03) ** 2 + ((P[:, 2] - F['chin']) / .025) ** 2)))

    def comb(P):
        a = np.arctan2(P[:, 0], -(P[:, 1] - F['ec'][1] - .08))
        if kind == 'moustache':
            return np.stack([(P[:, 2] - F['mz'] + np.abs(P[:, 0]) * .35) / .0016, np.abs(P[:, 0]) / .02, P[:, 0] * 0], 1)
        return np.stack([a * .07 / .0018, (F['ez'] - P[:, 2]) / .02, P[:, 0] * 0], 1)
    m = subdivide(B.full.keep(B.H['body'] & (fc(B.full)[:, 2] < F['ez']) & (fc(B.full)[:, 2] > F['chin'] - .04) & (fc(B.full)[:, 1] < F['back'] - .04) & (np.abs(fc(B.full)[:, 0]) < .09)), 1)
    s = Mesh(m.v, m.f, None, m.w)
    return shell(B, F, g(fc(s)) > k, th, comb, tris, name=name, noise_amp=amp, noise_f=120, paint=paint or hair(gloss=.2), src=s, sub=1 if kind == 'moustache' else 0, dens=dens, bone='skin', far=.7)


def whiskers(B, F, t=.007, droop=.012, wide=1.25, paint=None, tris=200, thick=.0062, curl=0.0):
    """A full moustache of its own shape: two tapering rolls that meet under the nose."""
    s = B.skin
    x = np.linspace(-1, 1, 17)
    w = F['mw'] * wide
    z = (F['nz'] - .004 + F['lt']) / 2 - droop * np.abs(x) ** 1.6 + curl * np.abs(x) ** 5
    b, t0, _, _ = s.bvh()
    p = []
    for a, q in zip(x, z):
        r = b.ray_cast((a * w, F['ey'] - .12, q), (0, 1, 0))
        p.append([a * w, r[0][1] - .0012 if r[0] is not None else F['ey'], q])
    p = A(p)
    p[:, 1] = blur1(p[:, 1])
    r = thick * np.sqrt(np.clip(1 - np.abs(x) ** 2.4, .03, 1)) * (1 - .22 * np.exp(-(x / .10) ** 2))
    m = sweep(p, np.stack([r * 1.05, r * .72], 1), 6, up=(0, -1, 0))
    n = len(p)
    m.uv = m.uv * A([.045, .10])
    if (m.normals()[:n * 6] * (m.v[:n * 6] - np.repeat(p, 6, 0))).sum() < 0:
        q = m.f[:, 3] >= 0
        m.f[q], m.uv[q] = m.f[q][:, ::-1], m.uv[q][:, ::-1]
        m.f[~q, :3], m.uv[~q, :3] = m.f[~q][:, [2, 1, 0]], m.uv[~q][:, [2, 1, 0]]
    i = np.arange(len(m.v))
    m.at['c'] = np.stack([(i % 6) * 4.0 + np.abs(m.v[:, 0]) * 260, np.abs(m.v[:, 0]) / .03, i * 0.0], 1)
    skin_weights(B, m, 0, only=lambda q: (q.w[:, B.bi['head']] > .5)[q.f].all(1))
    return Part('moustache', m, None, paint or hair(gloss=.22, bumpk=.0016), dens=1.6, far=.5)


def blur1(a, n=3):
    for _ in range(n):
        a = np.concatenate([[a[0]], (a[:-2] + 2 * a[1:-1] + a[2:]) / 4, [a[-1]]])
    return a


# ------------------------------------------------------------------ small things
def glasses(B, F, up=0.0, back=0.0, turn=0.0, lens=(.03, .025, .025), frame_col=(.05, .03, .025), wide=1.0):
    e, y = F['ex'] * 1.05, F['tip'][1] + .010
    ms = []
    for s in (-1, 1):
        a = np.arange(12) / 12 * 2 * pi
        q = np.stack([s * e + np.cos(a) * .0255, y + .004 + np.abs(np.cos(a) * .0255 * s + e) * .16 + 0 * a, F['ez'] - .002 + np.sin(a) * (.020 + .002 * np.cos(a * 2))], 1)
        c = q.mean(0)
        P = A([q + A([0, .002, 0]), q, c + (q - c) * .86 + A([0, -.0012, 0]), c + (q - c) * .02 + A([0, -.0030, 0])])
        m = grid(P, closed=True, uv=np.stack(np.meshgrid(np.linspace(0, .14, 13), [0, .004, .008, .03]), 2))
        if m.normals()[24:36, 1].sum() > 0:
            m.f, m.uv = m.f[:, ::-1], m.uv[:, ::-1]
        m.at['c'] = np.repeat(A([[1., 0, 0], [1, 0, 0], [0, 0, 0], [0, 0, 0]]), 12, 0)
        ms.append(m)
    def bar(p, r):
        m = sweep(p, r, 4)
        m.uv *= A([.01, .08])
        m.at['c'] = np.tile(A([1., 0, 0]), (len(m.v), 1))
        return m
    hw = np.abs(B.full.v[(np.abs(B.full.v[:, 2] - F['ez']) < .02) & (B.full.v[:, 1] < F['ec'][1] + .11) & (np.arange(len(B.full.v)) < 13380), 0]).max() * .93
    ms.append(bar([(-e + .024, y + .003, F['ez'] + .004), (0, y - .001, F['ez'] + .007), (e - .024, y + .003, F['ez'] + .004)], .0018))
    for s in (-1, 1):
        ms.append(bar([(s * (e + .024), y + .014, F['ez'] + .006), (s * hw, F['ec'][1] + .02, F['ez'] + .006), (s * hw, F['ec'][1] + .10, F['ez'] + .004), (s * hw * .97, F['ec'][1] + .118, F['ez'] - .014)], .0019))
    m = joined(ms)
    if up or turn:
        piv = A([0, F['ec'][1] + .08, F['ez'] + .01])
        R = A(rot3((1, 0, 0), turn))
        m.v = (m.v - piv) * A([1.10, 1.0, 1.0]) @ R.T * A([1, 1.24, 1.24]) + piv + A([0, back, up])
    rigid(B, m, 'head')

    def paint(d):
        k = d['c'][:, 0] > .5
        d['gloss'] = np.where(k, .55, .86)
        g = ss(F['ez'] - .02, F['ez'] + .02, d['P'][:, 2]) if not up else .5 * np.ones(len(k))
        return np.where(k[:, None], A(frame_col), A(lens) * (1 + 1.2 * np.asarray(g))[:, None])
    return Part('glasses', m, None, paint, dens=.9, far=.6)


def rot3(ax, deg):
    return np.array(Matrix.Rotation(math.radians(deg), 3, Vector(ax)))


def cap_(B, F, paint, peak=.062, size=1.06, name='cap', high=.018, tilt=6):
    sk = B.skin.v[B.skin.v[:, 2] > F['bz'] + .026]
    ax, ay = np.abs(sk[:, 0]).max() + .0075, (sk[:, 1].max() - sk[:, 1].min()) / 2 + .0085
    ce = A([0, (sk[:, 1].max() + sk[:, 1].min()) / 2, F['bz'] + .026])
    h = F['top'] - ce[2] + high
    n = 28
    a = np.arange(n) / n * 2 * pi
    prof = [(.97, -.006), (1.0, -.006), (1.02, .02), (1.0, h * .45), (.88, h * .76), (.62, h * .94), (.3, h * 1.0), (.02, h * 1.01)]
    P = A([np.stack([np.cos(a) * ax * r, np.sin(a) * ay * r, np.full(n, z)], 1) for r, z in prof])
    m = grid(P, closed=True)
    if (m.normals() * (m.v - A([0, 0, h * .3]))).sum() < 0:
        m.f, m.uv = m.f[:, ::-1], m.uv[:, ::-1]
    m.uv = m.uv * 0
    # picture: seen from above, spread evenly
    q = m.v[np.maximum(m.f, 0)]
    r = np.repeat(np.arange(8), n)[np.maximum(m.f, 0)] / 7
    an = np.arctan2(q[..., 1], q[..., 0])
    m.uv = np.stack([np.cos(an), np.sin(an)], 2) * (1.02 - r)[..., None] * .13
    ms = [m]
    b = np.linspace(-pi * .5 - .95, -pi * .5 + .95, 13)
    c = np.stack([np.cos(b), np.sin(b)], 1)
    k = np.clip(np.cos((b + pi / 2) / .95 * pi / 2), 0, 1) ** .6
    r0 = np.stack([c[:, 0] * ax * 1.0, c[:, 1] * ay * 1.0, np.full(13, .0)], 1)
    r1 = r0 + np.stack([c[:, 0] * .010, -peak * k, -.012 * k - .16 * peak * (np.abs(c[:, 0]) ** 2)], 1)
    for flip, dz in ((False, .0015), (True, -.0025)):
        g = grid(A([r0 + A([0, 0, dz]), (r0 + r1) / 2 + A([0, 0, dz + .003]), r1 + A([0, 0, dz])]), uv=np.stack(np.meshgrid(np.linspace(0, .16, 13), [0, .03, .06]), 2) + A([.2, .1 * flip]))
        up = g.normals()[:, 2].mean() > 0
        if up == flip:
            g.f, g.uv = g.f[:, ::-1], g.uv[:, ::-1]
        ms.append(g)
    m = joined(ms)
    m.v = m.v @ rot3((1, 0, 0), tilt).T + ce
    m.at['c'] = m.v.copy()
    rigid(B, m, 'head')
    return Part(name, m, None, paint, dens=.8, far=.8)


def cap_paint(col, F):
    def paint(d):
        P = d['P']
        a = np.arctan2(P[:, 1] - F['ec'][1] - .085, P[:, 0])
        c = np.tile(A(col, float), (len(P), 1))
        s = np.exp(-((np.abs(fr(a / (2 * pi) * 6) - .5) - .5) / .012) ** 2) * (P[:, 2] > F['bz'] + .035)
        c = c * (1 - .35 * s)[:, None]
        b = np.exp(-((P[:, 2] - F['bz'] - .046) / .0016) ** 2)
        return fabric(d, c * (1 - .25 * b)[:, None], wear=.16)
    return paint


def boots(B, col, top=.30, paint=None, tris=420, name='boots', ease=.010, sole=(.10, .09, .08), gloss=.25, dust=.7):
    """Rubber or leather boots, grown from the foot and shin."""
    m = B.full
    fm = B.H['body'] & ((m.v[:, 0] > 0) & (m.v[:, 2] < top) & (m.w[:, B.leg].sum(1) > .5))[m.f].all(1)
    hi = m.keep(fm)
    hi.at = {}
    def go(o):
        md = o.modifiers.new('r', 'REMESH')
        md.mode = 'VOXEL'
        md.voxel_size = .006
    n = norm(relax(hi.normals(), hi.f, .5, 10))
    g = hi.copy()
    g.v = relax(hi.v, hi.f, .5, 6) + n * (ease + .010 * ss(.16, top, hi.v[:, 2])[:, None])
    # toes run together
    g = through(Mesh(g.v, g.f), go) if False else g
    v = g.v
    toe = v[:, 1] < B.J['ball_l'][0][1] + .01
    cx = v[toe][:, 0].mean()
    v[toe, 0] = cx + (v[toe, 0] - cx) * 1.0
    v = relax(v, g.f, .6, 10 )
    v[:, 2] = np.where(hi.v[:, 2] < .02, -.012, np.maximum(v[:, 2], -.012))
    out = hi.v[:, 2] < .035
    v[out] += norm(n[out] * A([1, 1, 0])) * .004
    g.v = v
    lo = decimate(Mesh(g.v, g.f, None, g.w), tris, B.bones)
    c = fc(lo)
    nn = np.cross(lo.v[lo.f[:, 1]] - lo.v[lo.f[:, 0]], lo.v[lo.f[:, 2]] - lo.v[lo.f[:, 0]])
    chart(lo, np.where((norm(nn)[:, 2] < -.6) & (c[:, 2] < .01), 2, (c[:, 0] > (B.an[0] + (c[:, 2] < .1) * 0))).astype(int))
    density(lo, 1)
    lo.w = four(lo.w)

    def pt(d):
        z = d['P'][:, 2]
        cc = np.tile(A(col, float), (len(z), 1))
        cc = over(cc, A(sole), ss(.012, .006, z))
        cc = cc * (1 - .35 * np.exp(-((z - top + .015) / .003) ** 2))[:, None]
        d['gloss'] = np.full(len(z), gloss)
        d['bump'] = (fbm(d['P'], 45, 2) - .5) * .003 * ss(.05, .12, z)
        return fabric(d, cc, wear=.18, tex=.03, dust=dust, dust_z=.22)
    lo, f = hem(lo, np.zeros(len(lo.v)))
    return Part(name, lo, g, pt, dens=.55, mirror=True, reach=.02, far=.7)


def kettle(B):
    p, f, x, n = hand_frame(B, 'r')
    up = -n
    c = p + n * .135
    side = f
    k = lathe([(.03, -.055), (.058, -.052), (.068, -.02), (.060, .018), (.034, .036), (.030, .040), (.012, .050), (.010, .060), (.001, .062)], 14, c, up)
    if (k.normals() * (k.v - c)).sum() < 0:
        k.f, k.uv = k.f[:, ::-1], k.uv[:, ::-1]
    k.uv = k.uv * A([.36, .22])
    a = np.linspace(.12, pi - .12, 9)
    h = sweep(c + (side * np.cos(a)[:, None] * .062) + up * (np.sin(a) * .115 + .015)[:, None], .0045, 5)
    s = sweep(bez([c + side * .055 - up * .02, c + side * .085 + up * .005, c + side * .115 + up * .045], 6), np.linspace(.014, .006, 6), 6)
    for m in (h, s):
        m.uv *= A([.03, .2])
    return held(B, 'r', [k, h, s], metal((.52, .50, .47), .93), name='kettle', dens=.7)


def cup(B, s='l'):
    p, f, x, n = hand_frame(B, s)
    c = p + n * .030 + f * .012
    g = lathe([(.001, -.030), (.017, -.030), (.024, .038), (.021, .038), (.018, .022), (.001, .022)], 10, c, x)
    if (g.normals()[10:30] * (g.v[10:30] - c)).sum() < 0:
        g.f, g.uv = g.f[:, ::-1], g.uv[:, ::-1]
    g.uv = g.uv * A([.13, .09])
    g.at['c'] = np.repeat(A([[0, 0, 0], [0, 0, 0], [1, 0, 0], [1, 0, 0], [.35, 0, 0], [.35, 1, 0.]]), 10, 0)

    def paint(d):
        t = d['c'][:, 0]
        d['gloss'] = np.full(len(t), .80)
        return np.where((t < .72)[:, None], A([.50, .29, .15]), A([.72, .72, .70]))
    return held(B, s, g, paint, name='glass', dens=.7)


def tiffin(B, s='l'):
    p, f, x, n = hand_frame(B, s)
    ax = norm(f)
    c = p + ax * .17 + n * .02
    pr = []
    for k in range(3):
        z = .075 - k * .052
        pr += [(.060, z), (.063, z - .004), (.060, z - .008), (.060, z - .046)]
    pr = [(.001, .088), (.045, .086), (.058, .080)] + pr + [(.05, -.082), (.001, -.082)]
    m = lathe([(r, -h) for r, h in pr], 14, c, ax)
    if (m.normals() * (m.v - c)).sum() < 0:
        m.f, m.uv = m.f[:, ::-1], m.uv[:, ::-1]
    m.uv = m.uv * A([.38, .26])
    h = sweep(A([c + x * .066 + ax * .08, c + x * .067 - ax * .06, c + x * .05 - ax * .135, c + x * .02 - ax * .15, c - x * .02 - ax * .15, c - x * .05 - ax * .135, c - x * .067 - ax * .06, c - x * .066 + ax * .08]), .0045, 5)
    h.uv *= A([.03, .5])

    def steel(d):
        q = d['P'] - c
        t = -(q @ ax)
        r = q - (q @ ax)[:, None] * ax
        an = np.arctan2(r @ n, r @ x)
        dark = sum(np.exp(-((t - (.063 - k * .052)) / .0028) ** 2) for k in range(3))
        rim = sum(np.exp(-((t - (.072 - k * .052)) / .0035) ** 2) for k in range(3))
        l = (.60 + .16 * np.sin(an * 2 + .6) + .07 * np.sin(an * 5)) * (1 - .62 * np.clip(dark, 0, 1)) + .16 * np.clip(rim, 0, 1)
        d['gloss'] = np.full(len(t), .93)
        return np.clip(l, .1, .9)[:, None] * A([1.0, .985, .95])
    return held(B, s, [m, h], steel, name='tiffin', dens=1.0)


def tablet(B, s, w, h, t, name, screen=(.03, .035, .045), body=(.08, .08, .085), off=.018, shift=.03, lit=(.42, .46, .48)):
    p, f, x, n = hand_frame(B, s)
    m = slab((w, t, h))
    v0 = m.v.copy()
    R = np.stack([x, n, f], 1)
    m = move(m, R, p + n * off + f * shift)
    m.at['c'] = v0

    def paint(d):
        c = d['c']
        k = (c[:, 1] > t * .3) & (np.abs(c[:, 0]) < w / 2 - .005) & (np.abs(c[:, 2]) < h / 2 - .008)
        col = np.where(k[:, None], A(screen), A(body))
        r = (fr(c[:, 2] / .022) < .45) & k & (np.abs(c[:, 0]) < w / 2 - .016)
        col = over(col, A(lit), r * .5)
        d['gloss'] = np.where(k, .8, .4)
        return col
    return held(B, s, m, paint, name=name, dens=.7)


def headphones(B, F, src):
    c = B.neck + A([0, .010, .012])
    a = np.linspace(-.35, pi + .35, 15)
    q = np.stack([np.cos(a) * .074, c[1] + np.sin(a) * .072, c[2] + .012 + .010 * np.sin(a)], 1)
    b = sweep(q, np.stack([np.full(15, .0065), np.full(15, .011)], 1), 6)
    b.uv *= A([.05, .26])
    ms = [b]
    for s in (0, -1):
        o = A([1 if s == 0 else -1, -.55, 0])
        o = norm(o)
        k = lathe([(.001, .015), (.022, .015), (.031, .008), (.033, -.006), (.028, -.015), (.001, -.015)], 12, q[s] + o * .004 + A([0, -.026, -.004]), o)
        if (k.normals() * (k.v - k.v.mean(0))).sum() < 0:
            k.f, k.uv = k.f[:, ::-1], k.uv[:, ::-1]
        k.uv *= A([.17, .08])
        ms.append(k)
    m = joined(ms)
    w = skin_weights(B, m, 0, src=src)
    m.w = np.zeros_like(m.w)
    m.w[:, B.bi['spine_03']], m.w[:, B.bi['neck_01']] = .7, .3
    return Part('headphones', m, None, solid((.07, .065, .07), .45), dens=.7, far=.6)


# ------------------------------------------------------------------ whole outfits
def body_parts(B, F, spec, sleeve, neck=None, hands_t=400, feet_=None, brow='eyebrow001', cover=None, head_t=1900):
    ps = [head(B, F, spec, cover=deep(B) if cover is None else cover, neck_z=neck_open(B) if neck is None else neck, tris=head_t, brow=brow), eyes(B, F, iris=spec.get('iris', (.20, .095, .04))), lashes(B, F, 1.0 if spec['macro']['gender'] < .5 else .6)]
    ps.append(hands(B, spec, tris=hands_t, sleeve=sleeve - .10))
    if feet_:
        ps.append(feet(B, spec, z=feet_))
    return ps


def lap(B, m, k=1.0, side=.035):
    """In front, loose cloth lies on the thighs: it takes the weights of the leg under it, so a raised knee lifts it."""
    s = B.skin
    arm = s.w[:, B.arm].sum(1)
    s = s.keep(~((arm[s.f] > .1) & (s.f >= 0)).any(1))
    z1 = B.J['thigh_l'][0][2]
    v = m.v
    fr = ss(.055, .0, v[:, 1] - yaxis(B, v[:, 2])) * ss(z1 + .10, z1 + .01, v[:, 2]) * (m.w[:, B.arm].sum(1) < .3) * k
    w = borrow(s, v, s.w)
    legw = w[:, B.leg].sum(1)
    w[:, B.leg] = 0
    t = ss(-side, side, v[:, 0])
    w[:, B.bi['thigh_l']], w[:, B.bi['thigh_r']] = legw * t, legw * (1 - t)
    w = relax(w, m.f, .6, 5)
    m.w = four(m.w * (1 - fr[:, None]) + w * fr[:, None])
    return m


def uncover(p, src, g, by=.028):
    """Drop the cloth that lies hidden under the garment above it (g > by): it can never come through then."""
    q = Mesh(p.low.v, p.low.f, None, None, {'c': borrow(src, p.low.v, src.at['c'])})
    e = g(q)
    m = p.low
    m.at['g'] = p.free
    m = m.keep(~((e[m.f] > by) | (m.f < 0)).all(1))
    p.free = m.at.pop('g')
    p.low = m
    return p


def pants(B, col, ease=.02, knee=None, end_ease=None, end=1.93, extra=0.0, under=None, low=1000, base=None, dens=.8, cuffs=0.0, border=None, bend=.4, sim=True, grow=.03, name='trousers', dust=.35, crotch=.0, frames=36, gap=.004):
    lo, hi = legs(B, ease=ease, knee_ease=knee, end_ease=end_ease, end=end, extra=extra, low=low, bend=bend, sim=sim, grow=grow, crotch=crotch, frames=frames, gap=gap)
    solid_lo = lo.copy()
    if under is not None:
        z = lo.v[:, 2]
        lo = lo.keep(~((z > under + .015)[lo.f] | (lo.f < 0)).all(1))
        k = ss(under - .20, under - .02, lo.v[:, 2])[:, None] * .010
        lo.v = lo.v - norm(relax(lo.normals(), lo.f, .5, 2)) * k

    def paint(d):
        c = d['c']
        lt = B.legt(c)
        s, t = lt[:, 1] * .08, -lt[:, 3]
        q = base(s, t) if base else np.tile(A(col, float), (len(s), 1))
        if cuffs:
            L = lt[:, 0]
            k = (L > end - cuffs).astype(float)
            a, b, m = kutchi('band', s / .20, (L - end + cuffs) / cuffs)
            q = over(q, a, k)
            d['bump'] = b * k
            d['gloss'] = m * k
        return fabric(d, q, dust=dust, dust_z=.45)
    return cloth(B, name, lo, hi, paint, ids_legs, dens=dens), solid_lo


def tucked(B, m, z0):
    """The lower end goes into the waist of a skirt: drawn in to the body and cut there."""
    v = m.v
    far = (np.abs(v[:, 0]) > B.sh[0] * 1.02) & (armw(B, m) > .4 if m.w is not None else True)
    a = np.arctan2(v[:, 1] - yaxis(B, z0), v[:, 0])
    h0, c = B.outline(z0, a, .04)
    r = np.hypot(v[:, 0], v[:, 1] - c[1])
    k = ss(z0 + .075, z0 + .005, v[:, 2]) * ~far
    n = r * (1 - k) + np.minimum(r, h0 + .005) * k
    s = n / np.maximum(r, 1e-6)
    m = m.copy()
    m.v[:, 0], m.v[:, 1] = v[:, 0] * s, c[1] + (v[:, 1] - c[1]) * s
    return trim(m, np.where(far, 1.0, m.v[:, 2] - z0 + .035))


def kurta(B, base, hem_z, sleeve=1.95, ease=.022, sl=.022, cuff=None, flare=.045, slit=None, low=1500, over_=(), dens=1.0, neck=(.004, .03), borders={}, free=.6, frames=45, grow=.03, bend=.4, belly=0.0, coll=.026, thigh=.75, name='kurta', tuck=None, **kw):
    lo, hi = top(B, sleeve=sleeve, hem_z=hem_z, ease=ease, sleeve_ease=sl, cuff_ease=cuff, flare=flare, slit=slit, low=low, neck=neck, obstacles=[B.skin] + list(over_), frames=frames, grow=grow, bend=bend, belly=belly, thigh=thigh, **kw)
    if tuck is None and hem_z is not None and hem_z < B.crotch:
        lap(B, lo)
    if tuck is not None:
        lo, hi = [tucked(B, q, tuck) for q in (lo, hi)]
    L = np.linalg.norm(B.el - B.sh)
    cl = min(sleeve, 1) * L + max(sleeve - 1, 0) * np.linalg.norm(B.wr - B.el)
    pt = garment(B, base, hem_z=hem_z, cuff=cl, **borders)
    z0 = B.crotch + .045
    ps = [cloth(B, name, lo, hi, pt, ids_top, dens=dens, free=None if hem_z is None else swing(z0, hem_z, free))]
    if coll:
        ps.append(collar(B, lo, coll, paint=pt))
    return ps, lo, hi


def make_thepla(B, F, S):
    ps = body_parts(B, F, S, 1.95, feet_=.17)
    tr, tl = pants(B, (.74, .68, .57), .020, .022, .020, 1.93, under=B.crotch - .05)
    hz = B.kn[2] + .02
    k, lo, hi = kurta(B, lambda s, t: ajrakh(s, t, (.085, .10, .27), .072), hz, belly=.012, slit=B.crotch - .02, over_=[tl], borders=dict(hem_h=.05, cuff_h=.035, placket=(A([.10, .11, .26]), B.chest - .03)))
    return ps + [tr] + k + [crop(B, F, .015, paint=hair()), swept(B, F), whiskers(B, F, droop=.010, wide=1.22, thick=.0068), sandals(B), tiffin(B, 'l')]


def make_kaka(B, F, S):
    ps = body_parts(B, F, S, 1.9, feet_=.17, cover=lambda c: c[:, 2] > F['bz'] + .065)
    tr, tl = pants(B, WHITE * .95, .034, .034, .022, 1.86, under=B.crotch - .05, crotch=.05)
    hz = B.kn[2] + .06
    k, lo, hi = kurta(B, flat(WHITE), hz, sleeve=1.9, ease=.026, sl=.028, slit=B.crotch - .01, over_=[tl], borders=dict(placket=(WHITE * .93, B.chest - .06)))
    z1 = B.crotch + .06

    def edge(m):       # positive inside the waistcoat: hem, armholes, neck, open front
        c = m.at['c']
        x, z = np.abs(c[:, 0]), c[:, 2]
        fr0 = x - (.022 + .062 * ss(B.chest - .02, B.neck[2] + .01, z))
        fr0 = np.where(c[:, 1] < yaxis(B, z), fr0, .05)
        arm_ = B.sh[0] * .90 - x - .035 * np.exp(-((z - B.chest - .02) / .06) ** 2)
        neck_ = B.neck[2] + .012 - z + .0 * x
        return np.minimum(np.minimum(z - z1, arm_), np.minimum(fr0, neck_))
    def halved(q):     # a cut down the middle first: a large face from edge to edge would close the open front
        return weld(joined([trim(q, q.v[:, 0]), trim(q, -q.v[:, 0])]))
    vl, vh = [trim(q, edge(q)) for q in map(halved, layer(lo, hi, lambda m: np.ones(len(m.f), bool), .013))]
    uncover(k[0], lo, edge)

    def vp(d):
        c = d['c']
        an = np.arctan2(c[:, 1] - yaxis(B, c[:, 2]), c[:, 0])
        q = booti(an * .16, c[:, 2], (.10, .065, .06), OCHRE * .8, .045, .008)
        e = np.abs(np.abs(c[:, 0]) - (.022 + .062 * ss(B.chest - .02, B.neck[2] + .01, c[:, 2])))
        kk = ((e < .030) & (c[:, 1] < yaxis(B, c[:, 2]))) | (c[:, 2] < z1 + .035)
        a, b, m = kutchi('band', c[:, 2] / .13, np.clip(e / .030, 0, 1))
        a2, b2, m2 = kutchi('band', an * .16 / .14, np.clip((c[:, 2] - z1) / .035, 0, 1))
        low = (c[:, 2] < z1 + .035)[:, None]
        q = over(q, np.where(low, a2, a), kk * 1.0)
        d['bump'], d['gloss'] = np.where(low[:, 0], b2, b) * kk, np.maximum(np.where(low[:, 0], m2, m) * kk, .05)
        return fabric(d, q)
    vest = cloth(B, 'waistcoat', vl, vh, vp, lambda B, m: (fc(m)[:, 1] > yaxis(B, fc(m)[:, 2])).astype(int), dens=1.1)
    tb = turban(B, F, [(.010, .026, .010, -.010, .05, 0), (.030, .030, -.018, .012, .10, 1), (.052, .030, .022, .010, .06, 2.2), (.074, .028, -.014, -.016, -.06, 3), (.092, .026, .012, .010, -.22, 4)],
                lambda d: fabric(d, bandhani(d['P'][:, 0] * 1.2 + d['P'][:, 1], d['P'][:, 2] * 1.3, (.55, .045, .04), cell=.028, r=.0045) * .4 + A([.55, .045, .04]) * .6, cav=.95), size=1.03)
    return ps + [tr] + k + [vest, tb, whiskers(B, F, droop=.014, wide=1.35, thick=.0072, paint=hair((.40, .375, .35), (.72, .69, .65), grey=.75, gloss=.15)), sandals(B, (.14, .085, .05)), kettle(B), cup(B, 'l')]


def lady_skirt(B, F, base, hem_z, r, border, rows=(), folds=16, depth=.045, seed=0, thigh=.55, cols=46, rowsn=9, dens=1.0, waist=.02, free=1.0, name='skirt', power=1.25, knee=.45):
    zt = B.waist + waist
    lo, hi = ring_skirt(B, zt, hem_z, r, folds=folds, depth=depth, cols=cols, rows=rowsn, seed=seed, thigh=thigh, power=power, knee=knee, fine=5)
    f = ss(.12, 1, lo.at['c'][:, 1]) * free
    # the picture is cut in two halves, so it packs well
    a = lo.at['c'][:, 0][lo.f].mean(1)
    m = lo
    chart(m, (a > pi).astype(int))
    density(m, 1)
    cav_ = hi
    m, f = hem(m, f, depth=.010, thick=.010)
    return Part(name, m, hi, skirt_paint(base, zt - hem_z, border, r, rows), dens=dens, free=f, reach=.05, far=1.0)


def blouse(B, base, sleeve, borders, ease=.007, sl=.006, low=900, neck=(-.035, .02), dens=1.0, bend=.3, grow=.015, coll=0):
    k, lo, hi = kurta(B, base, None, sleeve=sleeve, ease=ease, sl=sl, low=low, neck=neck, borders=borders, coll=coll, grow=grow, frames=30, hang=.0, bend=bend, name='blouse', dens=dens, tuck=B.waist + .02)
    return k, lo, hi


def make_dancer(base_c, alt, pattern, seed, r, plait_=True, hemz=.10, od=RED, dep=.05, rows=()):
    def mk(B, F, S):
        ps = body_parts(B, F, S, .80, feet_=.17, hands_t=470, neck=neck_open(B, .085, .085), brow=S.get('brow', 'eyebrow002'))
        k, lo, hi = blouse(B, flat(base_c * 1.0), .80, dict(yoke=(.085, B.chest - .10, 'patch'), cuff_h=.05))
        sk = lady_skirt(B, F, pattern, hemz, r, .115, rows=rows, seed=seed, depth=dep, folds=17)
        cl = [B.skin, lo, sk.low]
        y0 = yaxis(B, B.chest)
        s = B.sh
        ctrl = [(-.17, y0 - .10, B.waist - .06), (-.10, y0 - .16, B.waist + .06), (.0, y0 - .18, B.chest - .06), (.075, y0 - .14, B.chest + .08), (.105, y0 - .02, s[2] + .06), (.10, y0 + .10, s[2] - .04), (.06, y0 + .16, B.chest - .08), (.02, y0 + .17, B.waist + .02), (-.03, y0 + .20, B.waist - .16), (-.05, y0 + .24, B.waist - .30)]
        o = sash(B, 'odhni', [lo, Mesh(sk.low.v, sk.low.f), B.skin.keep((armw(B, B.skin)[B.skin.f] < .2).all(1))], ctrl, .17, ribbon_paint(lambda a, b: bandhani(a, b, od), .17, .022), n=90, folds=2.5, depth=.010, na=6, free=lambda v, c: ss(1.0, 1.55, c[:, 0]) * .8, src=joined([Mesh(lo.v, lo.f, None, lo.w), Mesh(sk.low.v, sk.low.f, None, sk.low.w)]))
        ps += k + [sk, o, parted(B, F, .011, paint=hair(gloss=.45))]
        if plait_:
            p = [(0, F['back'] - .012, F['ez'] - .005), (0, F['back'] + .012, F['chin'] + .01), (.0, max(F['back'], y0 + .11) + .03, B.neck[2] - .06), (.0, y0 + .165, B.chest - .02), (.005, y0 + .165, B.waist + .06), (.0, y0 + .175, B.waist - .06)]
            ps.append(plait(B, p, .021, .011, 8, paint=hair(gloss=.45), weights=lambda v: plait_w(B, F, v), free=lambda v: ss(B.neck[2], B.waist, v[:, 2]) * .6))
        else:
            ps.append(bun(B, F))
        ps += [bracelet(B, 'arm', 1.55, 1.90, 9, ringed(WHITE, base_c, gloss=.6)), necklace(B, [lo, B.skin], .07, .005), bracelet(B, 'leg', 1.90, 1.955, 3, ringed(SILVER, gloss=.95), limb='leg', name='anklets', dens=.5), sandals(B, (.34, .10, .06), trim=OCHRE), earrings(B, F)]
        return ps
    return mk


def plait_w(B, F, v):
    w = np.zeros((len(v), B.nb))
    k = ss(F['chin'] + .02, B.neck[2] - .04, v[:, 2])
    l = ss(B.chest - .02, B.waist, v[:, 2])
    w[:, B.bi['head']] = 1 - k
    w[:, B.bi['spine_03']] = k * (1 - l)
    w[:, B.bi['spine_02']] = k * l
    return w


def bun(B, F, r=.034, paint=None):
    c = A([0, F['back'] + .012, F['ez'] - .012])
    m = lathe([(.001, -r * .8), (r * .6, -r * .66), (r, -r * .1), (r * .92, r * .35), (r * .5, r * .72), (.001, r * .8)], 14, c, (0, .8, .1))
    if (m.normals() * (m.v - c)).sum() < 0:
        m.f, m.uv = m.f[:, ::-1], m.uv[:, ::-1]
    q = m.v - c
    an, rr = np.arctan2(q[:, 2], q[:, 0]), np.hypot(q[:, 0], q[:, 2])
    m.at['c'] = np.stack([rr / .0022 + an * 3, np.cos(an), an * 0], 1)
    m.uv = m.uv * A([.2, .09])
    rigid(B, m, 'head')
    return Part('bun', m, None, paint or hair(gloss=.45), dens=.8, far=.6)


def earrings(B, F, r=.011):
    s = B.full.v[B.H['grp']['ears']]
    s = s[s[:, 0] > 0]
    p = s[s[:, 2].argmin()]
    a = np.arange(9) / 8 * 2 * pi
    m = sweep(p + np.stack([a * 0 + .002, np.sin(a) * r, -r * .9 + np.cos(a) * r], 1), .0019, 4, cap=False)
    m.uv *= A([.01, .06])
    rigid(B, m, 'head')
    return Part('earrings', m, None, metal((.78, .62, .34), .97), dens=.5, mirror=True, far=0)


def make_mithi(B, F, S):
    ps = body_parts(B, F, S, .95, feet_=.17, neck=neck_open(B, .05, .08), brow='eyebrow010', hands_t=440)
    blk = A([.075, .055, .06])
    k, lo, hi = blouse(B, lambda s, t: booti(s, t, blk, (.50, .06, .05), .04, .009), .95, dict(yoke=(.095, B.chest - .14, 'patch'), cuff_h=.06), ease=.012, sl=.012)
    sk = lady_skirt(B, F, lambda s, z: booti(s, z, blk, (.52, .06, .05), .085, .017), .085, .33, .10, rows=[(.17, .05, 'band'), (.36, .04, 'band')], folds=15, depth=.030, thigh=.6, free=.8)
    vl = veil(B, F, B.hip - .10, veil_paint(lambda s, t: bandhani(s, t, (.50, .045, .04), cell=.024, r=.0052, motif=.19), .050), face=.92, chest=.66, under=[lo, sk.low])
    return ps + k + [sk, vl, parted(B, F, .006, tris=300, paint=hair((.22, .20, .19), (.62, .60, .57), grey=.55, gloss=.3)), bracelet(B, 'arm', 1.38, 1.90, 9, ringed(WHITE * 1.02, gloss=.45)), bracelet(B, 'arm', .52, .80, 5, ringed(WHITE * 1.02, gloss=.45), name='armlets', grow=.016),
                     necklace(B, [lo, B.skin], .055, .009), necklace(B, [lo, B.skin], .12, .006, name='chain', half=.082), sandals(B, (.12, .07, .045)), earrings(B, F, .015)]


def make_worker_b(B, F, S):
    ps = body_parts(B, F, S, 1.05, feet_=.17, neck=neck_open(B, .04, .08), brow='eyebrow010', hands_t=430)
    fd = A([.40, .20, .16])
    k, lo, hi = blouse(B, lambda s, t: booti(s, t, (.24, .22, .33), (.58, .48, .38), .05, .009), 1.05, dict(cuff_h=.03), ease=.016, sl=.016)
    hz = B.an[2] + .19
    sk = lady_skirt(B, F, lambda s, z: booti(s, z, fd, (.66, .52, .36), .07, .012), hz, .27, .055, rows=[(.10, .03, 'band')], folds=12, depth=.030, thigh=.65, free=.6, power=.9)
    shin = feet(B, S, z=hz + .10, z1=.155, tris=110, dens=.5, name='shins')
    vl = veil(B, F, B.waist - .02, veil_paint(lambda s, t: bandhani(s, t, (.49, .19, .14), dot=(.78, .62, .42), cell=.03, r=.005, motif=.2), .022), face=.95, chest=.72, rows=20, cols=40, under=[lo, sk.low])
    a = lathe([(.062, .0), (.074, .012), (.076, .026), (.066, .042), (.040, .044), (.028, .034), (.001, .030)], 16, (0, F['ec'][1] + .075, F['top'] + .000), (0, .05, 1))
    if (a.normals() * (a.v - a.v.mean(0))).sum() < 0:
        a.f, a.uv = a.f[:, ::-1], a.uv[:, ::-1]
    a.uv *= A([.42, .13])
    a.at['c'] = a.v.copy()
    rigid(B, a, 'head')
    pad = Part('pad', a, None, lambda d: fabric(d, np.where((fr(np.arctan2(d['P'][:, 1] - F['ec'][1] - .075, d['P'][:, 0]) * 2.5 + d['P'][:, 2] * 30) < .5)[:, None], A([.50, .12, .09]), A([.62, .54, .42])), cav=.6), dens=.7, far=.8)
    return ps + k + [sk, shin, vl, pad, parted(B, F, .007, tris=300), bracelet(B, 'arm', 1.66, 1.90, 7, ringed(WHITE, (.45, .07, .06), gloss=.5)), necklace(B, [lo, B.skin], .06, .005), bracelet(B, 'leg', 1.88, 1.955, 3, ringed(SILVER, gloss=.96), limb='leg', name='anklets', grow=.006), sandals(B, (.16, .11, .07))]


def make_didi(B, F, S):
    ps = body_parts(B, F, S, 1.35, neck=neck_open(B, .06, .08), brow='eyebrow008')
    tr, tl = pants(B, (.76, .69, .57), .014, .018, .020, 1.95, under=B.crotch - .06)
    hz = B.crotch - .15
    k, lo, hi = kurta(B, lambda s, t: booti(s, t, (.60, .05, .05), (.80, .62, .36), .06, .006), hz, sleeve=1.35, ease=.014, sl=.014, flare=.03, slit=B.crotch + .02, over_=[tl], neck=(-.02, .025), coll=0, borders=dict(yoke=(.085, B.chest - .09, 'patch'), hem_h=.045, cuff_h=.035), hang=.45)
    y0 = yaxis(B, B.chest)
    sc = neck_roll(B, .019, .035, -.012, 1.05, lambda d: fabric(d, booti(d['c'][:, 0], d['c'][:, 1], (.16, .17, .36), CREAM, .03, .006), cav=.8), src=lo)
    e = [sash(B, 'end%d' % i, [lo], [(s * .05, y0 - .12, B.neck[2] - .03), (s * .058, y0 - .16, B.chest), (s * .07, y0 - .15, B.waist + .06 + .05 * i)], .075, ribbon_paint(lambda a, b: booti(a, b, (.16, .17, .36), CREAM, .03, .006), .075, .008, length=.32), n=40, na=4, folds=1.5, depth=.006, free=lambda v, c: ss(.05, .3, c[:, 0]) * .6, src=lo, dens=.8) for i, s in enumerate((1, -1))]
    p = [(0, F['back'] - .012, F['ez'] - .01), (.02, F['back'] + .008, F['chin'] + .01), (.055, y0 + .11, B.neck[2] - .05), (.085, y0 + .06, B.sh[2] + .045), (.095, y0 - .06, B.sh[2] + .015), (.09, y0 - .155, B.chest + .0), (.085, y0 - .165, B.chest - .16)]
    pl = plait(B, p, .020, .012, 7, paint=hair(gloss=.42), weights=lambda v: plait_w(B, F, v), free=lambda v: ss(B.sh[2], B.chest - .1, v[:, 2]) * (v[:, 1] < y0) * .4)
    return ps + [tr] + k + [sc] + e + [parted(B, F, .013, paint=hair(gloss=.42)), pl, glasses(B, F, up=.004, back=.004, turn=-50), stock_shoes(B, 'shoes05', leather((.70, .66, .60), .35, (.70, .66, .58)), tris=380), earrings(B, F, .009)]


def make_friend_b(B, F, S):
    ps = body_parts(B, F, S, 1.55, feet_=.17, neck=neck_open(B, .05, .08), brow='eyebrow004')
    tr, tl = pants(B, (.16, .13, .13), .004, .004, .004, 1.93, under=B.crotch - .05, sim=False, low=640)
    hz = B.kn[2] + .03
    k, lo, hi = kurta(B, lambda s, t: booti(s, t, RUST * .95, (.80, .58, .32), .075, .009), hz, sleeve=1.55, ease=.014, sl=.014, flare=.05, slit=B.crotch + .0, over_=[tl], neck=(-.01, .025), coll=0, borders=dict(hem_h=.05, cuff_h=.03, yoke=(.05, B.chest - .06, 'band')), hang=.45)
    y0 = yaxis(B, B.chest)
    s = B.sh
    ctrl = [(-.10, y0 + .17, B.waist - .05), (-.11, y0 + .155, B.chest - .02), (-.10, y0 + .06, s[2] + .045), (-.09, y0 - .06, s[2] + .035), (-.075, y0 - .15, B.chest + .05), (0, y0 - .18, B.chest - .045), (.075, y0 - .15, B.chest + .05), (.09, y0 - .06, s[2] + .035), (.10, y0 + .06, s[2] + .045), (.11, y0 + .155, B.chest - .02), (.10, y0 + .17, B.waist - .05)]
    du = sash(B, 'dupatta', [lo], ctrl, .15, ribbon_paint(lambda a, b: bandhani(a, b, (.58, .05, .05)), .15, .018, length=1.7), n=110, folds=2.5, depth=.010, na=6, lift=.012, free=lambda v, c: ss(B.chest, B.waist, v[:, 2]) * (v[:, 1] > y0) * .6, src=lo)
    return ps + [tr] + k + [du, parted(B, F, .013, paint=hair((.06, .04, .034), (.20, .12, .08), gloss=.42)), bun(B, F, .038, hair((.06, .04, .034), (.20, .12, .08), gloss=.42)), glasses(B, F), sandals(B, (.26, .15, .09)), earrings(B, F, .012), bracelet(B, 'arm', 1.84, 1.90, 2, ringed((.72, .56, .30), gloss=.95), dens=.5)]


def jeans(B, tris=1000, top_z=None, col=None, name='jeans', keepc=.75, dens=.75, suit='male_casualsuit06'):
    tz = B.hip + .06 if top_z is None else top_z

    def choose(m, c):
        best = np.zeros(len(m.f), bool)
        lab = piece_ids(m)
        for k in np.unique(lab):
            q = lab == k
            if m.v[m.f[q][:, :3].ravel(), 2].min() < .35:
                best |= q
        return best & (c[:, 2] < tz)
    return stock(B, suit, choose, tint((.21, .25, .36) if col is None else col, .9, .52, keepc=keepc if col is None else 0, dust=.4), tris, dens=dens, name=name)


def piece_ids(m):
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
    return A([root(f[0]) for f in m.f.tolist()])


def make_friend_a(B, F, S):
    ps = body_parts(B, F, S, 1.62, brow='eyebrow012')
    FH = hair((.085, .056, .042), (.26, .16, .10))
    hz = B.crotch - .10
    j = jeans(B, 900, B.crotch + .02)
    k, lo, hi = kurta(B, flat((.80, .73, .60)), hz, sleeve=1.62, ease=.020, sl=.020, flare=.03, slit=B.crotch + .02, borders=dict(placket=(A([.72, .64, .50]), B.chest - .05), hem_h=.0), over_=[Mesh(j.high.v, j.high.f)])
    y0 = yaxis(B, B.chest)
    ind = lambda a, b: bandhani(a, b, (.10, .12, .32), cell=.026, r=.005)
    sc = neck_roll(B, .024, .035, -.004, 1.1, lambda d: fabric(d, ind(d['c'][:, 0], d['c'][:, 1]), cav=.8), src=lo)
    e = [sash(B, 'end%d' % i, [lo], [(s * .045, y0 - .12, B.neck[2] - .03), (s * .06, y0 - .17, B.chest), (s * .075, y0 - .16, B.waist + .10 - .10 * i)], .10, ribbon_paint(ind, .10, .010, CREAM, length=.36), n=40, na=5, folds=1.5, depth=.007, free=lambda v, c: ss(.05, .3, c[:, 0]) * .6, src=lo) for i, s in enumerate((1, -1))]
    return ps + [j] + k + [sc] + e + [crop(B, F, .024, .016, paint=FH, amp=.007, clump=(.007, .045)), locks(B, F, 42, .032, .0068, 2, 'top', forward=-.35, curl=.5, paint=FH), stock_shoes(B, 'shoes05', leather((.55, .50, .44), .4, (.5, .46, .42)), tris=380)]


def make_dance_b(B, F, S):
    ps = body_parts(B, F, S, 1.92, feet_=.17, cover=lambda c: c[:, 2] > F['bz'] + .065)
    zc = B.waist + .012
    tr, tl = pants(B, WHITE * .97, .045, .034, .006, 1.93, low=1100, cuffs=.14, extra=.05, crotch=.05)
    k, lo, hi = kurta(B, flat(WHITE), None, sleeve=1.92, ease=.016, sl=.020, cuff=.008, low=1200, borders=dict(cuff_h=.05, yoke=(.105, B.chest - .10, 'patch')), coll=.02, hang=.4, tuck=zc)
    hz = B.crotch - .02
    fl, fh = ring_skirt(B, zc, hz, .34, folds=22, depth=.030, cols=52, rows=7, seed=4, thigh=.45, knee=0, power=.8, gather=1.2, fine=5)
    f = ss(.1, 1, fl.at['c'][:, 1]) * .8
    chart(fl, (fl.at['c'][:, 0][fl.f].mean(1) > pi).astype(int))
    density(fl, 1)
    for m in (fl,):      # the smock starts at the chest: its top moves with the ribs
        q = borrow(B.skin, m.v, B.skin.w)
        kk = ss(B.waist - .10, zc, m.v[:, 2])[:, None]
        q[:, B.arm] = 0
        m.w = four(m.w * (1 - kk) + q / (q.sum(1, keepdims=True) + 1e-9) * kk)
        lap(B, m, .72)
    fl, f = hem(fl, f, only=lambda p: p[2] < (zc + hz) / 2)
    smock = Part('smock', fl, fh, skirt_paint(flat(WHITE), zc - hz, .055, .33, rows=[(zc - hz - .032, .030, 'band')]), dens=1.0, free=f, reach=.05)
    # the sash goes round the waist over the smock
    a = np.linspace(0, 2 * pi, 60)
    zz = B.waist - .012
    h, c = B.outline(zz, a, .04, extra=np.vstack([lo.v[armw(B, lo) < .3], fl.v]))
    h = blur1(h, 4)
    g = np.stack([np.cos(a) * (h + .004), c[1] + np.sin(a) * (h + .004), zz + .010 * np.sin(a)], 1)
    sp = lambda s_, x: bandhani(s_, x, (.58, .05, .045))
    s1, s2 = ribbon(g, np.stack([np.cos(a), np.sin(a), a * 0], 1), .085, 6, folds=3, depth=.006)
    skin_weights(B, s1, 4)
    s1.w[:, B.arm] = 0
    s1.w = four(s1.w)
    belt = Part('sash', s1, s2, ribbon_paint(sp, .085, .012, length=1.4, ends=0), dens=.9, reach=.03, far=.8)
    y0 = yaxis(B, B.waist)
    end = sash(B, 'sashend', [Mesh(fl.v, fl.f)], [(.10, y0 - .22, zz), (.12, y0 - .26, zz - .14), (.13, y0 - .27, zz - .34)], .09, ribbon_paint(sp, .09, .010, length=.34), n=40, na=5, folds=2, free=lambda v, c: ss(0, .3, c[:, 0]) * .9, src=Mesh(fl.v, fl.f, None, fl.w), lift=.016)
    tb = turban(B, F, [(.012, .021, .012, -.012, .02, 0), (.030, .023, -.020, .010, .06, 1), (.050, .022, .020, .010, .0, 2.2), (.068, .020, -.012, -.014, -.12, 3)], lambda d: fabric(d, bandhani(d['P'][:, 0] * 1.2 + d['P'][:, 1], d['P'][:, 2] * 1.3, (.60, .05, .045), cell=.026, r=.005), cav=.95), size=1.02)
    return ps + [tr] + k + [smock, belt, end, tb, whiskers(B, F, droop=.006, wide=1.30, thick=.0056, curl=.010), sandals(B, (.40, .12, .07), trim=OCHRE)]


def rubber(img):
    def paint(d):
        l = sample(image(img), d['uv'])[:, :3].mean(1, keepdims=True)
        c = A([.115, .12, .112]) * np.clip(.75 + l * 1.2, .6, 1.4)
        d['gloss'] = np.full(len(l), .42)
        return fabric(d, c, wear=.2, dust=.40, dust_z=.12)
    return paint


def rubber_shaft(d):
    t = d['c'][:, 1]
    d['gloss'] = np.full(len(t), .42)
    return fabric(d, np.tile(A([.115, .12, .112]), (len(t), 1)) * (1 + .5 * np.exp(-((t - .25) / .15) ** 2))[:, None], wear=.2, dust=.40, dust_z=.12)


def make_worker_a(B, F, S):
    ps = body_parts(B, F, S, .92, neck=neck_open(B, .075, .08), cover=lambda c: c[:, 2] > F['bz'] + .065, hands_t=470)
    k, lo, hi = kurta(B, lambda s, t: checks(s, t, (.46, .50, .54), (.40, .43, .50), (.52, .50, .46), .05) * .96, B.crotch + .03, sleeve=.92, ease=.018, sl=.016, neck=(-.012, .03), coll=.022, borders=dict(placket=(A([.45, .48, .52]), B.crotch)), low=1300, name='shirt', tuck=B.waist)
    kz = B.kn[2] - .02
    zt = B.waist + .0
    ll, lh = ring_skirt(B, zt, kz, .215, folds=7, depth=.022, cols=40, rows=8, seed=9, thigh=.85, knee=.15, power=.7, gather=1.0, fine=5)
    f = ss(.2, 1, ll.at['c'][:, 1]) * .45
    lap(B, ll)
    chart(ll, (ll.at['c'][:, 0][ll.f].mean(1) > pi).astype(int))
    density(ll, 1)
    ll, f = hem(ll, f)

    def lp(d):
        a, t = d['c'][:, 0], d['c'][:, 1]
        q = checks(a * .20, t * (zt - kz), (.23, .25, .37), (.42, .15, .14), (.74, .68, .56), .062)
        return fabric(d, q, cav=.85, dust=.0)
    lungi = Part('lungi', ll, lh, lp, dens=.95, free=f, reach=.05)
    kn = feet(B, S, z=kz + .17, z1=.255, tris=130, dens=.5, name='knees')
    tb = turban(B, F, [(.014, .017, .014, -.010, .0, 0), (.032, .018, -.022, .008, .02, 1.4), (.050, .017, .018, .012, -.08, 2.6)], lambda d: fabric(d, checks(d['P'][:, 0] + d['P'][:, 1] * .6, d['P'][:, 2], (.66, .58, .46), (.55, .20, .16), (.40, .14, .12), .045), cav=.9), size=1.0, tris=700)
    return ps + k + [lungi, kn, stock_shoes(B, 'shoes03', rubber, tris=430), bracelet(B, 'leg', 1 + (B.kn[2] - .31) / (B.kn[2] - B.an[2]), 1.985, 6, rubber_shaft, limb='leg', name='shaft', seg=14, grow=.013, dens=.6), tb, whiskers(B, F, droop=.010, wide=1.2, thick=.0055, paint=hair((.06, .05, .045), (.30, .28, .26), grey=.18, gloss=.18))]


def suit_top(m):
    lab = piece_ids(m)
    return lab


def make_inspector(B, F, S):
    ps = body_parts(B, F, S, 1.93, neck=neck_open(B, .125, .09), brow='eyebrow011', cover=lambda c: c[:, 2] > F['bz'] + .055)

    def col(c, q, d):
        P, z = d['P'], d['P'][:, 2]
        belt = (q.max(1) < .22) & (np.abs(z - B.hip - .055) < .055)
        c = np.where((z < B.hip + .06)[:, None], c * A([.93, .92, .90]), c)
        c = np.minimum(c, KHAKI * 1.12)
        return over(c, A([.20, .115, .06]), belt * 1.0)
    su = stock(B, 'male_casualsuit01', lambda m, c: np.ones(len(c), bool), tint(KHAKI, .55, .33, more=col, dust=.3), 2700, name='uniform', dens=.95)
    return ps + [su, crop(B, F, paint=hair((.075, .066, .06), (.30, .28, .26), grey=.30, grey_col=(.30, .28, .265)), tris=300, t=.006, amp=.0015, maxz=F['bz'] + .034), whiskers(B, F, droop=.009, wide=1.22, thick=.0064, paint=hair((.11, .098, .09), (.36, .34, .32), grey=.35, grey_col=(.36, .34, .32), gloss=.18)), cap_(B, F, cap_paint(KHAKI * .92, F)), stock_shoes(B, 'shoes01', leather((.30, .17, .09), .35), tris=420)]


def by_piece(m, c, want):
    """want(zmin, zmax, mean x, n) for each connected piece."""
    lab = piece_ids(m)
    out = np.zeros(len(m.f), bool)
    for k in np.unique(lab):
        q = lab == k
        z = m.v[m.f[q][:, :3].ravel()]
        if want(z[:, 2].min(), z[:, 2].max(), z, int(q.sum())):
            out |= q
    return out


def make_lelo(B, F, S):
    ps = body_parts(B, F, S, 1.93, neck=neck_open(B, .09, .08), brow='eyebrow009')
    suit = 'male_casualsuit05'
    src = asset(B.H, 'Clothes', f'clothes/{suit}/{suit}.mhclo')
    wide = np.abs(src.v[:, 0]).max()
    jk = lambda m, c: by_piece(m, c, lambda a, b, v, n: np.abs(v[:, 0]).max() > wide * .8)
    lg = lambda m, c: by_piece(m, c, lambda a, b, v, n: a < .4)
    dif = image(os.path.join(DATA, 'clothes', suit, suit + '_diffuse.png'))

    def shirt(m, c):       # the striped piece inside is red in the stock picture, the lapels are not
        lab, out = piece_ids(m), np.zeros(len(m.f), bool)
        q = sample(dif, m.uv[:, :3].mean(1))[:, :3]
        for k in np.unique(lab):
            s = lab == k
            z = q[s].mean(0)
            print('PIECE', int(s.sum()), np.round(z, 3), np.round(m.v[m.f[s][:, 0]].min(0), 2), np.round(m.v[m.f[s][:, 0]].max(0), 2))
            out |= s & (z[0] - z[1] > .02)
        return out
    jk0 = jk
    sh = shirt(src, fc(src))
    jk = lambda m, c: (jk0(m, c) | ~sh) & ~lg(m, c)
    inn = lambda m, c: ~jk(m, c) & ~lg(m, c)
    ov = stock(B, suit, jk, tint(OLIVE * 1.05, .9, .28, dust=.05), 1500, name='overshirt', src=src, dens=.95)
    je = stock(B, suit, lg, tint((.21, .25, .36), .9, .52, keepc=.75, dust=.4), 850, name='jeans', src=src, dens=.75)
    te = stock(B, suit, inn, tint((.80, .73, .61), .5, .75), 260, name='tee', src=src, ao=True, dens=.8) if inn(src, fc(src)).any() else None
    red = lambda a, b: booti(a, b, (.56, .05, .05), CREAM, .028, .006)
    ba = neck_roll(B, .017, .035, -.002, 1.0, lambda d: fabric(d, red(d['c'][:, 0], d['c'][:, 1]), cav=.8), name='bandana', src=None, drop=.018)
    return ps + [ov, je, te, ba, crop(B, F, .026, .014, paint=hair((.05, .037, .032), (.17, .11, .075)), amp=.008, clump=(.007, .04)), locks(B, F, 78, .040, .0105, 5, 'top', forward=.15, curl=.55, paint=hair((.05, .037, .032), (.17, .11, .075))), stock_shoes(B, 'shoes06', leather((.36, .32, .29), .5, (.5, .46, .42)), tris=360)]


def make_tank(B, F, S):
    ps = body_parts(B, F, S, .55, brow='eyebrow001', hands_t=480)
    suit = 'male_casualsuit06'
    src = asset(B.H, 'Clothes', f'clothes/{suit}/{suit}.mhclo')
    te = stock(B, suit, lambda m, c: ~by_piece(m, c, lambda a, b, v, n: a < .4), tint((.40, .185, .12), .9, .72, wear=.18, dust=.0), 1300, name='tee', src=src, ao=True)

    def pocket(c, q, d):
        P = d['P']
        return c
    j = stock(B, 'male_casualsuit01', lambda m, c: c[:, 2] < B.hip + .03, tint((.40, .35, .25), .8, .33, dust=.6), 1050, name='cargo', dens=.75)
    pk = []
    for s in (1,):
        lt = B.J['thigh_l'][0] * .42 + B.kn * .58
        q = B.skin.v[(np.abs(B.skin.v[:, 2] - lt[2]) < .02) & (B.skin.v[:, 0] > 0) & (armw(B, B.skin) < .2)]
        # the pocket is a patch of the trousers themselves, lifted a little
        jl = j.high
        c0 = A([q[:, 0].max(), q[:, 1].mean(), lt[2]])
        g = lambda m: np.minimum(np.minimum(.066 - np.abs(m.v[:, 1] - c0[1]), .080 - np.abs(m.v[:, 2] - c0[2])), (m.v[:, 0] - B.kn[0] * .9) * 1.0)
        pm = Mesh(jl.v, jl.f, None, jl.w)
        pm = biggest(trim(pm, g(pm)))
        gg = g(pm)
        pm.v = relax(pm.v, pm.f, .5, 3) + norm(relax(pm.normals(), pm.f, .5, 3)) * (.006 + .008 * ss(0, .012, gg))[:, None]
        m = decimate(pm, 90, B.bones)
        chart(m, np.zeros(len(m.f), int))
        m, _ = hem(m, np.zeros(len(m.v)), depth=.004, thick=.010)
        pk.append(Part('pocket', m, None, lambda d: fabric(d, np.tile(A([.40, .35, .25]), (len(d['P']), 1)) * (1 - .4 * np.exp(-((d['P'][:, 2] - lt[2] - .045) / .003) ** 2))[:, None], dust=.4), dens=.5, mirror=True, far=.7))
    BH = hair((.060, .042, .034), (.27, .165, .105), gloss=.10, bumpk=.003, fine=.45)
    bd = beard(B, F, .015, 'beard', 560, BH, amp=.0055, chin=1.0, k=.42)
    return ps + [te, j] + pk + [bd, whiskers(B, F, droop=.012, wide=1.15, thick=.0060, paint=BH), crop(B, F, .010, .004, paint=hair(), tris=480), stock_shoes(B, 'shoes01', leather((.25, .17, .11), .95, (.30, .24, .18)), tris=460)]


def make_dj(B, F, S):
    ps = body_parts(B, F, S, 1.93, brow='eyebrow005', cover=lambda c: c[:, 2] > F['bz'] + .055)
    suit = 'male_casualsuit02'
    src = asset(B.H, 'Clothes', f'clothes/{suit}/{suit}.mhclo')
    ind = A([.145, .165, .36])

    def zipp(c, q, d):
        P = d['P']
        f = P[:, 1] < yaxis(B, P[:, 2])
        k = np.exp(-(P[:, 0] / .0035) ** 2) * f
        c = over(c, A([.55, .52, .48]), k * .8)
        hz = src.v[:, 2]
        pz = B.hip + .13
        pk = (np.abs(P[:, 0]) < .115) & (np.abs(P[:, 2] - pz) < .065) & f
        ed = np.maximum(np.abs(np.abs(P[:, 0]) - .115 + (P[:, 2] - pz) * .35), 0) < .0025
        return c * (1 - .35 * (ed & pk))[:, None]
    ind = A([.115, .13, .29])
    L = np.linalg.norm(B.el - B.sh) + .95 * np.linalg.norm(B.wr - B.el)
    z0 = B.crotch + .045

    def rib(d, col, s, t, arm):
        P = d['P']
        cu, he = arm & (-t > L - .055), ~arm & (t < z0 + .055)
        k = (cu | he).astype(float)
        w = np.abs(fr(s / .008) - .5) * 2
        col = col * (1 - k * (.20 + .40 * (w < .35)))[:, None]
        e = np.exp(-((-t - L + .057) / .0025) ** 2) * arm + np.exp(-((t - z0 - .057) / .0025) ** 2) * ~arm
        col = col * (1 - .55 * np.clip(e, 0, 1))[:, None]
        d['bump'] = k * w * .0012 - np.clip(e, 0, 1) * .002
        return zipp(col, None, d)
    hk, hl, hh = kurta(B, flat(ind), None, sleeve=1.95, ease=.030, sl=.026, cuff=.010, low=1650, neck=(-.004, .02), coll=0, grow=.085, bend=.7, hang=.9, frames=50, borders=dict(extra=rib, wear=.12), name='hoodie')
    te = hk[0]
    j = stock(B, suit, lambda m, c: by_piece(m, c, lambda a, b, v, n: a < .4), tint((.27, .235, .20), .8, .52, dust=.35), 850, name='trousers', src=src, dens=.75)
    # the hood lies on the shoulders behind the neck
    c = B.neck + A([0, .014, .006])
    a = np.linspace(-.75, pi + .75, 21)
    p = np.stack([np.cos(a) * .088, c[1] + np.sin(a) * .088, c[2] + .012 + .016 * np.sin(a) - .035 * np.maximum(-np.sin(a), 0)], 1)
    rr = .016 + .018 * np.maximum(np.sin(a), 0)

    def tub(n, sg, amp):
        i = np.linspace(0, 20, n)
        q = np.stack([np.interp(i, np.arange(21), p[:, k]) for k in range(3)], 1)
        r = np.interp(i, np.arange(21), rr)
        m = sweep(q, np.stack([r * 1.05, r * .85], 1), sg, shape=lambda b, k: 1 + amp * np.sin(b * 3 + k / n * 9) + amp * np.sin(b * 5 + 2 * np.sin(k / n * 14)))
        if (m.normals()[:n * sg] * (m.v[:n * sg] - np.repeat(q, sg, 0))).sum() < 0:
            z = m.f[:, 3] >= 0
            m.f[z], m.uv[z] = m.f[z][:, ::-1], m.uv[z][:, ::-1]
            m.f[~z, :3], m.uv[~z, :3] = m.f[~z][:, [2, 1, 0]], m.uv[~z][:, [2, 1, 0]]
        m.uv *= A([.15, .34])
        return m
    h1, h2 = tub(17, 8, .04), tub(80, 32, .09)
    skin_weights(B, h1, 2)
    h1.w[:, B.arm] = 0
    h1.w = four(h1.w)
    hood = Part('hood', h1, h2, plain(ind, cav=.8), dens=.8, reach=.03, far=.7)
    return ps + [te, j, hood, headphones(B, F, hl), crop(B, F, .008, .0, paint=hair(), tris=300, amp=.002, maxz=F['bz'] + .034), cap_(B, F, cap_paint((.45, .33, .20), F), peak=.066), stock_shoes(B, 'shoes05', leather((.62, .58, .52), .4, (.5, .46, .42)), tris=360)]


# ------------------------------------------------------------------ who they are
def P_(gender, age, muscle, weight, height, race, tone, src, make, face, **kw):
    f = {'nose-hump-incr': .22, 'nose-scale-vert-incr': .10, 'eye-scale-incr': .22}
    if gender < .5:
        f.update({'eyebrows-*-inner-up': .45, 'eyebrows-trans-up': .3, 'chin-width-decr': .3, 'neck-scale-horiz-decr': .35, 'chin-triangle': .2, })
    f.update(face)
    sk = dict(tone=tone, src=src)
    sk.update(kw.pop('skin', {}))
    return dict(macro=dict(gender=gender, age=age, muscle=muscle, weight=weight, height=height, proportions=.5, cupsize=kw.pop('cup', .5), firmness=.5), race=race, face=f, skin=sk, make=make, **kw)


GU = (.28, .55, .17)
SM = {'mouth-corner-puller': .35, 'mouth-angles-up': .25}


def men(kind, k=.6, col=(.06, .05, .045)):
    return dict(stubble=k, beard_col=col)


class Grow:
    def __init__(s, kind, k=1.0):
        s.kind, s.k = kind, k


WHO = dict(
    kaka=P_(1, .82, .42, .34, .46, (.25, .58, .17), (.52, .355, .255), 'old_asian_male', make_kaka, {**SM, 'head-age-incr': .5, 'nose-scale-horiz-incr': .25, 'nose-hump-incr': .5, 'cheek-bones-incr': .5, 'cheek-volume-decr': .5, 'ear-scale-incr': .4, 'eye-*-slit': .12, 'head-oval': .4},
            skin=dict(age=1.0, sun=.8, hair_col=(.42, .40, .38), under=.34, brow_col=(.30, .28, .26), **men('beard', .55, (.52, .49, .46))), beard='beard'),
    mithi=P_(0, .84, .45, .42, .40, (.28, .52, .20), (.50, .335, .24), 'old_asian_female', make_mithi, {**SM, 'head-age-incr': .5, 'nose-scale-horiz-incr': .2, 'cheek-bones-incr': .6, 'cheek-volume-decr': .25, 'head-square': .3, 'chin-prominent-incr': .3}, skin=dict(age=1.0, sun=.6, hair_col=(.30, .28, .27), under=.36, brow_col=(.12, .10, .09), bindi=(.45, .03, .04)), cup=.4),
    didi=P_(0, .50, .50, .46, .52, (.24, .64, .12), (.655, .465, .345), 'young_asian_female', make_didi, {**SM, 'head-oval': .5, 'eye-scale-incr': .4, 'nose-scale-horiz-decr': .15, 'mouth-scale-horiz-incr': .15}, skin=dict(under=.20, lip=(.76, .50, .53), soft=.6)),
    thepla=P_(1, .59, .45, .86, .42, (.32, .50, .18), (.65, .455, .335), 'middleage_asian_male', make_thepla, {**SM, 'mouth-corner-puller': .5, 'head-round': .7, 'cheek-volume-incr': .7, 'neck-double-incr': .5, 'head-fat-incr': .4, 'nose-volume-incr': .3, 'stomach-pregnant-incr': .25}, skin=dict(under=.26, age=.25, **men('beard', .35)), beard='beard'),
    lelo=P_(1, .52, .44, .28, .62, (.16, .58, .26), (.55, .38, .275), 'young_asian_male', make_lelo, {**SM, 'head-rectangular': .8, 'head-scale-vert-incr': .5, 'head-scale-horiz-decr': .4, 'nose-hump-incr': .9, 'nose-scale-vert-incr': .4, 'ear-wing-incr': .6, 'cheek-volume-decr': .6, 'cheek-bones-incr': .5, 'chin-height-incr': .4}, skin=dict(under=.26, **men('beard', .92, (.075, .055, .045))), beard='beard'),
    dj=P_(1, .455, .46, .50, .50, (.58, .27, .15), (.59, .415, .30), 'young_caucasian_male2', make_dj, {**SM, 'mouth-corner-puller': .55, 'head-round': .7, 'head-scale-vert-decr': .3, 'nose-scale-horiz-incr': .45, 'nose-scale-vert-decr': .3, 'nose-hump-incr': .0, 'nose-hump-decr': .3, 'cheek-volume-incr': .45, 'eye-scale-incr': .45, 'mouth-scale-horiz-incr': .3}, skin=dict(under=.18, **men('moustache', .55)), beard='moustache'),
    tank=P_(1, .60, .94, .80, .60, (.18, .52, .30), (.545, .37, .265), 'middleage_asian_male', make_tank, {**SM, 'head-square': .95, 'head-scale-horiz-incr': .45, 'neck-scale-horiz-incr': .7, 'nose-scale-horiz-incr': .7, 'nose-volume-incr': .4, 'eyebrows-trans-down': .3, 'chin-width-incr': .7, 'eye-scale-incr': .0, 'cheek-volume-incr': .3}, skin=dict(under=.26, sun=.4, age=.3, **men('beard', .95, (.075, .055, .045))), beard='beard'),
    dance_a=P_(0, .49, .52, .44, .50, (.26, .56, .18), (.64, .455, .335), 'young_asian_female', make_dancer(A([.58, .05, .05]), OCHRE, lambda s, z: bandhani(s, z, (.56, .045, .045), cell=.030, r=.0065, motif=.21), 1, .47, rows=[(.16, .045, 'band'), (.34, .035, 'band')]), {**SM, 'mouth-corner-puller': .55, 'head-oval': .5, 'eye-scale-incr': .42}, skin=dict(under=.24, lip=(.72, .42, .45), bindi=(.50, .03, .04), soft=.6), brow='eyebrow002'),
    dance_b=P_(1, .52, .56, .42, .56, (.24, .58, .18), (.55, .375, .27), 'young_asian_male', make_dance_b, {**SM, 'head-diamond': .8, 'nose-hump-incr': .7, 'nose-point-down': .4, 'cheek-bones-incr': .7, 'chin-prominent-incr': .6}, skin=dict(under=.24, sun=.3, **men('beard', .35)), beard='beard'),
    dance_c=P_(0, .53, .50, .60, .42, (.32, .46, .22), (.585, .41, .30), 'middleage_asian_female', make_dancer(A([.13, .15, .36]), OCHRE, lambda s, z: booti(s, z, (.12, .135, .34), (.80, .60, .32), .072, .014), 2, .44, plait_=False, od=A([.56, .16, .06]), dep=.045, rows=[(.15, .06, 'stripe'), (.40, .04, 'band')]), {**SM, 'mouth-corner-puller': .5, 'head-round': .5, 'cheek-volume-incr': .3, 'nose-scale-horiz-incr': .2}, skin=dict(under=.26, lip=(.72, .48, .50), bindi=(.50, .03, .04)), brow='eyebrow004'),
    friend_a=P_(1, .47, .46, .40, .52, (.08, .84, .08), (.60, .42, .305), 'young_caucasian_male', make_friend_a, {**SM, 'mouth-corner-puller': .5, 'head-oval': .8, 'head-invertedtriangular': .5, 'nose-hump-incr': .25, 'nose-scale-horiz-decr': .5, 'chin-width-decr': .5, 'chin-cleft-incr': .3, 'eye-scale-incr': .35, 'forehead-scale-vert-incr': .3}, skin=dict(under=.18, **men('beard', .28)), beard='beard'),
    friend_b=P_(0, .49, .48, .40, .60, (.20, .68, .12), (.635, .45, .335), 'young_caucasian_female', make_friend_b, {**SM, 'head-diamond': .3, 'nose-hump-incr': .3, 'chin-prominent-incr': .2}, skin=dict(under=.18, lip=(.76, .46, .50), soft=.6)),
    worker_a=P_(1, .68, .55, .28, .48, (.30, .42, .28), (.48, .325, .238), 'middleage_asian_male', make_worker_a, {**SM, 'mouth-corner-puller': .2, 'head-age-incr': .3, 'cheek-bones-incr': .5, 'cheek-volume-decr': .5, 'nose-scale-horiz-incr': .3, 'eye-*-slit': .15}, skin=dict(age=.75, sun=1.0, under=.3, hair_col=(.10, .09, .085), **men('beard', .5, (.16, .14, .13))), beard='beard'),
    worker_b=P_(0, .63, .52, .42, .42, (.30, .44, .26), (.505, .342, .25), 'middleage_asian_female', make_worker_b, {**SM, 'mouth-corner-puller': .25, 'cheek-bones-incr': .4, 'nose-scale-horiz-incr': .25, 'head-oval': .3}, skin=dict(age=.6, sun=.8, under=.32, bindi=(.42, .03, .035)), cup=.45),
    inspector=P_(1, .70, .52, .64, .56, (.24, .60, .16), (.60, .425, .315), 'middleage_caucasian_male', make_inspector, {'mouth-corner-puller': .12, 'head-rectangular': .3, 'eye-bag-incr': .5, 'eye-*-slit': .15, 'nose-hump-incr': .35, 'neck-double-incr': .25, 'stomach-pregnant-incr': .22, 'cheek-volume-incr': .2, 'mouth-laugh-lines-in': .4}, skin=dict(age=.7, under=.42, sun=.2, hair_col=(.12, .11, .105), **men('beard', .38, (.13, .12, .115))), beard='beard'),
)
