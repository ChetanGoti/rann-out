# The film version of the people, part 2: one picture sheet for each person, and everything saved as plain arrays for the next steps.
import pickle, time
from film_parts import *
from folk_base import layout, islands, raster, image, sample

CLOTHLIKE = {'blouse', 'kurta', 'shirt', 'hoodie', 'skirt', 'odhni', 'dupatta', 'sash', 'sashend', 'smock', 'trousers', 'collar', 'turban', 'lungi', 'jeans', 'overshirt', 'tee', 'cargo', 'pocket', 'hood', 'scarf', 'bandana', 'end0', 'end1', 'cap', 'pad'}
SKIN = {'head', 'hands', 'feet', 'shins', 'knees'}


def cls_of(p):
    c = getattr(p, 'cls', None)
    if c:
        return c
    n = p.name
    if n in SKIN:
        return 'skin'
    if n in CLOTHLIKE:
        return 'cloth'
    if n in ('shoes', 'shaft'):
        return 'shoe'
    if n in ('hair', 'bun', 'plait'):
        return 'hair'
    print('NO CLASS', n)
    return 'cloth'


def upright(m):
    """Each island of the picture turned so that up on the cloth is up in the picture, in metres: the threads then run true."""
    isl = islands(m.f, m.uv)
    t, fi, c = m.tri
    u = m.uv[fi[:, None], c]
    P = m.v[t]
    e1, e2, d1, d2 = P[:, 1] - P[:, 0], P[:, 2] - P[:, 0], u[:, 1] - u[:, 0], u[:, 2] - u[:, 0]
    de = d1[:, 0] * d2[:, 1] - d1[:, 1] * d2[:, 0]
    a3 = np.linalg.norm(np.cross(e1, e2), axis=1) / 2
    ok = np.abs(de) > 1e-12
    k = np.where(ok, 1 / np.where(ok, de, 1), 0)
    Tz = (e1[:, 2] * d2[:, 1] - e2[:, 2] * d1[:, 1]) * k
    Bz = (e2[:, 2] * d1[:, 0] - e1[:, 2] * d2[:, 0]) * k
    n = isl.max() + 1
    X, Y = np.bincount(isl[fi], Tz * a3, n), np.bincount(isl[fi], Bz * a3, n)
    A3, A2 = np.bincount(isl[fi], a3, n), np.bincount(isl[fi], np.abs(de) / 2, n)
    s = np.sqrt(A3 / np.maximum(A2, 1e-14))
    an = np.pi / 2 - np.arctan2(Y, X)
    c_, s_ = (np.cos(an) * s)[isl][:, None], (np.sin(an) * s)[isl][:, None]
    return np.stack([m.uv[..., 0] * c_ - m.uv[..., 1] * s_, m.uv[..., 0] * s_ + m.uv[..., 1] * c_], 2)


def corner_values(m, k, x):
    """A point value at the corners of every triangle; angles round a closed tube do not jump back."""
    t, fi, c = m.tri
    q = x[t].copy()
    if k == 'c' and isinstance(m.tag, tuple) and m.tag[0] == 'ring':
        a = q[..., 0]
        hi = a.max(1, keepdims=True)
        q[..., 0] = np.where(hi - a > np.pi, a + 2 * np.pi, a)
    return q


def paint_sheet(parts, N):
    col, nrm, hit = np.zeros((N, N, 3), np.float32), np.zeros((N, N, 3), np.float32), np.zeros((N, N), bool)
    nrm[..., :2] = .5
    for p in parts:
        m = p.low
        r = raster(m, N)
        if r is None:
            print('EMPTY', p.name)
            continue
        t, fi, c = m.tri
        N0 = m.normals()
        u = m.uv[fi[:, None], c] * A([1, -1])
        e1, e2, d1, d2 = m.v[t[:, 1]] - m.v[t[:, 0]], m.v[t[:, 2]] - m.v[t[:, 0]], u[:, 1] - u[:, 0], u[:, 2] - u[:, 0]
        mpt = np.sqrt(np.linalg.norm(np.cross(e1, e2), axis=1) / np.maximum(np.abs(d1[:, 0] * d2[:, 1] - d1[:, 1] * d2[:, 0]) * N * N, 1e-12))
        hgt, ok = np.zeros((N, N), np.float32), np.zeros((N, N), bool)
        ext = {k: corner_values(m, k, x) for k, x in m.at.items()}
        cuv = getattr(p, 'own_uv', m.uv)[fi[:, None], c]
        store = []
        n, S = len(r[0]), 1_500_000
        for a in range(0, n, S):
            rr, cc, tt, bb = [x[a:a + S] for x in r]
            bb = np.clip(bb, 0, 1)
            bb = bb / bb.sum(1, keepdims=True)
            d = dict(P=(m.v[t[tt]] * bb[..., None]).sum(1), N=norm((N0[t[tt]] * bb[..., None]).sum(1)), uv=(cuv[tt] * bb[..., None]).sum(1), person=p)
            for k, x in ext.items():
                q = x[tt]
                d[k] = (q * bb.reshape(len(bb), 3, *[1] * (q.ndim - 2))).sum(1)
            rgb = p.paint(d)
            nn = d['N']
            X, Y = np.cross(e2[tt], nn), np.cross(nn, e1[tt])
            Tn, Bn = X * d1[tt][:, :1] + Y * d2[tt][:, :1], X * d1[tt][:, 1:] + Y * d2[tt][:, 1:]
            sc = 1 / np.sqrt(np.maximum((Tn * Tn).sum(1), (Bn * Bn).sum(1)) + 1e-30)[:, None]
            Tn, Bn = Tn * sc, Bn * sc
            tn = np.zeros((len(rr), 3))
            tn[:, 2] = 1
            if p.nmap:
                q = sample(image(p.nmap), d['uv'])[:, :3] * 2 - 1
                hu = cuv
                b1, b2 = hu[:, 1] - hu[:, 0], hu[:, 2] - hu[:, 0]
                X, Y = np.cross(e2[tt], nn), np.cross(nn, e1[tt])
                T0, B0 = norm(X * b1[tt][:, :1] + Y * b2[tt][:, :1]), norm(X * b1[tt][:, 1:] + Y * b2[tt][:, 1:])
                w = norm(T0 * q[:, :1] + B0 * q[:, 1:2] + nn * np.maximum(q[:, 2:], .2))
                tn = np.stack([(w * norm(Tn)).sum(1), (w * norm(Bn)).sum(1), (w * nn).sum(1)], 1)
            if d.get('bump') is not None:
                hgt[rr, cc] = d['bump']
                ok[rr, cc] = True
            col[rr, cc] = np.clip(rgb, 0, 1)
            store.append((rr, cc, tn.astype(np.float32), mpt[tt].astype(np.float32), np.broadcast_to(np.asarray(d.get('gloss', 0.), np.float32), (len(rr),))))
            hit[rr, cc] = True
        for rr, cc, tn, mm, gl in store:
            r1, r0, c1, c0 = np.minimum(rr + 1, N - 1), np.maximum(rr - 1, 0), np.minimum(cc + 1, N - 1), np.maximum(cc - 1, 0)
            gx = np.where(ok[rr, c1] & ok[rr, c0], (hgt[rr, c1] - hgt[rr, c0]) * .5, 0) / mm
            gy = np.where(ok[r1, cc] & ok[r0, cc], (hgt[r1, cc] - hgt[r0, cc]) * .5, 0) / mm
            q = np.stack([tn[:, 0] - gx, tn[:, 1] + gy, tn[:, 2]], 1)
            q = q / np.linalg.norm(q, axis=1, keepdims=True)
            nrm[rr, cc, :2] = np.clip(q[:, :2], -.9, .9) * .5 + .5
            nrm[rr, cc, 2] = np.clip(gl, 0, 1)
    ok = hit
    both = np.concatenate([col, nrm], 2)
    for _ in range(10):           # colours run over the edges
        s, q = np.zeros_like(both), np.zeros((N, N, 1), np.float32)
        for ax, k in ((0, 1), (0, -1), (1, 1), (1, -1)):
            s += np.roll(both * ok[..., None], k, ax)
            q += np.roll(ok[..., None].astype(np.float32), k, ax)
        new = ~ok & (q[..., 0] > 0)
        both[new] = s[new] / q[new]
        ok = ok | new
    both[~ok] = [.3, .2, .2, .5, .5, 0]
    return both[..., :3], both[..., 3:]


def save_person(who, out, N=4096):
    t0 = time.time()
    P, H, B, F, ps = make(who)
    print('MADE', who, round(time.time() - t0, 1), flush=True)
    tex = [p for p in ps if isinstance(p, Part) and not isinstance(p, Solid)]
    for p in tex:
        if p.name in ('collar', 'pocket'):
            q = finer(B, p.low, 2 if p.name == 'collar' else 1)
            q.tag = p.low.tag
            p.low = p.high = q
            p.free = np.zeros(len(q.v))
        p.own_uv = p.low.uv.copy()
        p.metres = upright(p.low)
        if p.low.w is None:
            raise ValueError('no weights ' + p.name)
    fill = layout(tex, .0025)
    print('ROOM', fill, round(sum(x[1] for x in fill), 3), round(time.time() - t0, 1), flush=True)
    c, n = paint_sheet(tex, N)
    save_image(f'{out}/{who}_d.png', c)
    save_image(f'{out}/{who}_n.png', n)
    print('PAINTED', round(time.time() - t0, 1), flush=True)
    res = []
    swap = H['swap']
    for p in ps:
        if isinstance(p, Strands):
            n_, k, _ = p.P.shape
            w = p.w
            if w is None:
                w = np.zeros((n_ * k, B.nb), np.float32)
                w[:, B.bi[p.bone]] = 1
            for s in range(2 if p.mirror else 1):
                Q = p.P * np.float32([-1, 1, 1]) if s else p.P
                res.append(dict(kind='strands', name=p.name, P=Q.astype(np.float32), r=p.r, look=p.look, w=(w[:, swap] if s else w).astype(np.float32)))
            continue
        m = p.low
        solid = isinstance(p, Solid)
        for s in range(2 if p.mirror else 1):
            q = m.mirrored(swap) if s else m
            d = dict(kind='solid' if solid else 'pic', name=p.name, cls=cls_of(p), side=s, v=q.v.astype(np.float32), f=q.f.astype(np.int32), w=four(q.w).astype(np.float32), turned=getattr(p, 'turned', False), tag=m.tag, free=p.free.astype(np.float32), ground=getattr(p, 'ground', False), at={k: x.astype(np.float32) for k, x in q.at.items()})
            if solid:
                d['col'] = p.col.astype(np.float32)
                if hasattr(p, 'on'):
                    d['on'] = p.on
            else:
                d['uv'] = q.uv.astype(np.float32)
                u = p.metres
                if s:
                    u = u.copy()
                    qd = m.f[:, 3] >= 0
                    u[qd] = u[qd][:, ::-1]
                    u[~qd, :3] = u[~qd][:, [2, 1, 0]]
                d['m'] = u.astype(np.float32)
            if 'c' in q.at and s and p.name == 'eyes':
                d['at']['c'] = (q.at['c'] * [-1, 1, 1]).astype(np.float32)
            res.append(d)
    rig = H['rig']
    bones = H['bones']
    body = B.full.keep(H['body'] | True & np.isin(np.arange(len(B.full.f)), np.flatnonzero(H['body'])))
    low = min(d['v'][:, 2].min() for d in res if d['kind'] != 'strands' and not d['ground'])
    data = dict(who=who, parts=res, bones=bones, parent=[bones.index(b.parent.name) if b.parent else -1 for b in rig.data.bones], head=A([J[0] for J in (B.J[b] for b in bones)]), tail=A([J[1] for J in (B.J[b] for b in bones)]), rot=A([np.array(b.matrix_local.to_3x3()) for b in rig.data.bones]),
                body=(body.v.astype(np.float32), body.f.astype(np.int32), four(body.w).astype(np.float32)), marks={k: np.asarray(x) for k, x in F.items()}, lift=-float(low), measure=dict(hip=B.hip, waist=B.waist, chest=B.chest, neck=B.neck, sh=B.sh, el=B.el, wr=B.wr, kn=B.kn, an=B.an, top=B.top, crotch=B.crotch))
    pickle.dump(data, open(f'{out}/{who}.pkl', 'wb'), 4)
    print('SAVED', who, 'points', sum(len(d['v']) for d in res if d['kind'] != 'strands'), 'strands', sum(len(d['P']) for d in res if d['kind'] == 'strands'), {d['name']: len(d['v']) if d['kind'] != 'strands' else 's%d' % len(d['P']) for d in res}, 'lift', round(-low, 4), round(time.time() - t0, 1), flush=True)
