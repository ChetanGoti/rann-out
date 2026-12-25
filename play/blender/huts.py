# The village: four mud houses (each near and far), Mithi Ben's place, and the things that stand outside. After
# hut_thatch.py, hut_tex.py and hut_room.py. Run: Blender -b -P huts.py -- [a b c d mithi things] [preview] [export]
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from hut_kit import *
import hut_things as T_
ARG = sys.argv[sys.argv.index('--') + 1:]; OUT = os.environ.get('OUT', os.path.join(HERE, 'build')); reset(); materials(); mat('hutglow', (0, 0, 0), 1); mat('hutyard', (.6, .5, .4), 1)
gl = MATS['hutglow'].node_tree; _t = gl.nodes.new('ShaderNodeTexImage'); _t.image = bpy.data.images.load(os.path.join(TEXD, 'hutin.png')); _b = next(n for n in gl.nodes if n.type == 'BSDF_PRINCIPLED'); gl.links.new(_t.outputs[0], _b.inputs['Emission Color']); _b.inputs['Emission Strength'].default_value = 1.6
ROOM = np.load(os.path.join(PARTS, 'room.npz')); H0 = .36; rad = math.radians; TILE = {'rich': (448, 8.2, 2048, 2.1), 'paint': (896, 8.2, 2048, 2.1), 'raw': (1344, 4.1, 1024, 2.1)}
def sq(R, n):  # half-width R; n = None is round, 4 and up is square with soft corners
    return (lambda a: np.full_like(np.asarray(a, float), R)) if n is None else (lambda a: R / (np.abs(np.cos(a)) ** n + np.abs(np.sin(a)) ** n) ** (1 / n))
def quads(us, vs, uv, m, tint=1.0, smooth=False):
    """Loose slips (n, 3, 3) with (n, 3, 2) pixels."""
    n = len(us); o = raw_mesh('slip', us.reshape(-1, 3), np.arange(n * 3).reshape(-1, 3), uv.reshape(-1, 2), m, np.ones(3), smooth, False); return paint(o, np.repeat(np.clip(vs, 0, 1), 3, 0))

class House:
    def __init__(s, name, R, H, n=None, skin='raw', tint=(1, 1, 1), lean=(0, 0), plinth=3.12, over=.62, top=4.7, eave=2.12, sag=.03, door=0., wins=(.72, -.72), look='rope', reveal=LIME, leafs=(100, 46), doorR=DOOR_N, shutR=SHUT_N, seed=1, courses=5, shift=(0, 0), wear=1., mirror=False, phase=.0, cx=0., border=B_WHITE, wood=(1, 1, 1), bleach=(1, 1, 1)):
        s.__dict__.update({k: v for k, v in locals().items() if k != 's'}); s.r = sq(R, n); s.rp = sq(plinth, None if n is None else 5); s.rng = np.random.default_rng(seed); s.parts = []; s.low = False
        a = np.linspace(-pi, pi, 721); x = np.stack([np.cos(a), np.sin(a)], 1) * s.r(a)[:, None]; s.ta, s.ts = a, np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(x, axis=0), axis=1))]); s.L = s.ts[-1]; s.ops = [dict(a=door, y0=0., y1=1.78, hw=.475, rc=.09, door=True)] + [dict(a=w, y0=.88, y1=1.42, hw=.25, rc=.06, door=False) for w in wins]
    add = lambda s, o: (s.parts.append(o), o)[1]
    def normal(s, a): e = 1e-3; p = lambda b: np.stack([np.cos(b), np.sin(b)], -1) * s.r(b)[..., None]; a = np.asarray(a, float); d = p(a + e) - p(a - e); d /= np.linalg.norm(d, axis=-1, keepdims=True); return np.stack([d[..., 1], -d[..., 0]], -1)
    def wall(s, a, h, out=0.):
        """A point on the outside of the wall: thick at the foot, leaning, never quite round."""
        a, h = np.broadcast_arrays(np.asarray(a, float), np.asarray(h, float)); q = np.clip(h / s.H, 0, 1); r = s.r(a) * (1 - .035 * q) + .085 * (1 - q) ** 4; c, w = np.cos(a), np.sin(a); p = np.stack([c * r, w * r, h], -1); d = (.036 * nz(p + s.seed * 7, .8) + .013 * nz(p + s.seed * 3, 2.6)) * s.wear + out; nn = s.normal(a); return np.stack([p[..., 0] + nn[..., 0] * d + s.lean[0] * q + s.cx, p[..., 1] + nn[..., 1] * d + s.lean[1] * q, h + H0], -1)
    def ang(s, o, x):  # the angle where the wall is x metres sideways from the middle of opening o
        a = o['a'] + 0 * np.asarray(x, float)
        for _ in range(8): a = o['a'] + np.arcsin(np.clip(np.asarray(x) / s.r(a), -1, 1))
        return a
    def arc(s, a): return np.interp(a, s.ta, s.ts)
    def walls(s, nc=64, nr=9, holes=True):
        y0, tw, tp, th = TILE[s.skin]; reps = max(1, round(s.L / tw)); seams = [np.interp(k / reps * s.L, s.ts, s.ta) for k in range(reps + 1)]; m = .055; snap, rows = list(seams), [0, s.H]
        if holes:
            for o in s.ops: e = s.ang(o, A([-1, -.36, .36, 1]) * (o['hw'] + m)); snap += list(e); rows += [o['y1'] + m] + ([] if o['door'] else [o['y0'] - m])
        base = [a for a in np.linspace(-pi, pi, nc + 1)[1:-1] if min(abs(a - q) for q in snap) > .6 * 2 * pi / nc]; cols = np.array(sorted(set(np.round(snap + base, 7)))); rows = sorted(set(np.round(rows, 5))); rows = np.array(sorted(rows + [h for h in np.linspace(0, s.H, nr)[1:-1] if min(abs(h - q) for q in rows) > .5 * s.H / nr])); V, F, UV, nn = [], [], [], 0
        for k in range(reps):
            c = cols[(cols >= seams[k] - 1e-6) & (cols <= seams[k + 1] + 1e-6)]; AA, HH = np.meshgrid(c, rows, indexing='ij'); u = (s.arc(AA) / s.L * reps - k); u = np.clip(u, .003, .997) if s.skin == 'raw' else u + s.phase + k % 1; V.append(s.wall(AA, HH).reshape(-1, 3)); UV.append(np.stack([u * tp, y0 + 3 + np.clip(HH / max(s.H, th), 0, 1) * 442], -1).reshape(-1, 2)); I = np.arange(AA.size).reshape(AA.shape) + nn; nn += AA.size
            for i in range(len(c) - 1):
                for j in range(len(rows) - 1):
                    am, hm = (c[i] + c[i + 1]) / 2, (rows[j] + rows[j + 1]) / 2
                    if holes and any(s.ang(o, -o['hw'] - m) < am < s.ang(o, o['hw'] + m) and (o['door'] or hm > o['y0'] - m) and hm < o['y1'] + m for o in s.ops): continue
                    F.append((I[i, j], I[i + 1, j], I[i + 1, j + 1], I[i, j + 1]))
        s.cols, s.rows = cols, rows; w = s.add(raw_mesh('wall', np.concatenate(V), F, np.concatenate(UV), 'hutwall', s.tint)); return w
    def frame(s, o): c = s.wall(o['a'], (o['y0'] + o['y1']) / 2); n = s.normal(o['a']); return c, n, math.atan2(n[1], n[0])
    def put(s, o, ob, l, w, h, yaw=0, roll=0, pitch=0): c, n, t = s.frame(o); place(ob, l, w, h + H0, yaw, roll, pitch); return s.add(place(ob, c[0], c[1], 0, t))
    def reveal_(s, o):
        """The thick edge of the opening: rounded over by hand, then straight through to the room."""
        m = .055; e = s.ang(o, A([-1, 1]) * (o['hw'] + m)); cs = s.cols[(s.cols >= e[0] - 1e-6) & (s.cols <= e[1] + 1e-6)]; rs = s.rows[(s.rows >= (0 if o['door'] else o['y0'] - m) - 1e-6) & (s.rows <= o['y1'] + m + 1e-6)]; pts = [(cs[0], h) for h in rs] + [(a, rs[-1]) for a in cs[1:-1]] + [(cs[-1], h) for h in rs[::-1]] + ([] if o['door'] else [(a, rs[0]) for a in cs[::-1][1:-1]] + [(cs[0], rs[0])])
        c, n, t = s.frame(o); tan = A([-n[1], n[0]]); P0 = s.wall(A([p[0] for p in pts]), A([p[1] for p in pts])); x = (P0[:, :2] - c[:2]) @ tan; y = P0[:, 2] - H0; dep = (P0[:, :2] - c[:2]) @ n; hw, rc = o['hw'], o['rc']; loops = [P0]; cy = (o['y0'] + o['y1']) / 2; hh = (o['y1'] - o['y0']) / 2
        for ins, d in ((.45, .010), (1.0, .055), (1.0, .20), (.96, .42)):
            k = m * (1 - ins); bx, by = hw + k, hh + k; qx = x * bx / (hw + m); qy = (y - cy) * by / (hh + m) if not o['door'] else np.where(y > .02, y * (o['y1'] + k) / (o['y1'] + m), y) - cy; ex, ey = np.abs(qx) - (bx - rc), np.abs(qy) - (by - rc); cr = (ex > 0) & (ey > 0) & ((qy > 0) | (not o['door'])); l = np.hypot(ex, ey) + 1e-9; f = np.where(cr & (l > rc), rc / l, 1); qx = np.where(cr, np.sign(qx) * (bx - rc + ex * f), qx); qy = np.where(cr, np.sign(qy) * (by - rc + ey * f), qy); w = .010 * nz(np.stack([qx, qy, qx * 0 + d * 3 + s.seed], -1), 5) * (d < .3)
            dd = dep * max(0, 1 - d * 6) - d; loops.append(np.stack([c[0] + tan[0] * (qx + w) + n[0] * dd, c[1] + tan[1] * (qx + w) + n[1] * dd, qy + cy + H0 + (w if not o['door'] else w * (y > .02))], -1))
        Q = np.stack(loops, 1); u = A([0, 14, 34, 64, 118]); v = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P0, axis=0), axis=1))]) * 200; v = np.abs((v / 150) % 2 - 1) * 150; ob = surf('reveal', Q, np.stack(np.broadcast_arrays(1925 + u[None], 1349 + v[:, None]), -1), 'hutwall', s.reveal); s.toward(ob, c, n, o); return ob
    def toward(s, ob, c, n, o):  # faces of a tunnel look at its middle
        me = ob.data; t = 0; mid = P(c[0] - n[0] * .15, c[1] - n[1] * .15, H0 + (o['y0'] + o['y1']) / 2)
        for p in me.polygons: t += p.normal.dot(mid - p.center) * p.area
        if t < 0: me.flip_normals()
        s.add(ob)
    def border_(s, o, bw=.17, R=None, d0=.03, th=.026):
        """A raised band of relief round the opening."""
        R = R or s.border; def_ = lambda d: s.ring_path(o, d); prof = [(d0, -.012), (d0 + .010, th), (d0 + bw * .5, th * 1.15), (d0 + bw - .010, th), (d0 + bw, -.012)]; Q = np.stack([s.wall(*def_(d), out=q) for d, q in prof], 1); L = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(Q[:, 2], axis=0), axis=1))]) * 2048 / 5.4 * .253 / bw * .9; v = A([4, 8, 48, 88, 92]); s.add(surf('border', Q, np.stack(np.broadcast_arrays(L[:, None] + 100 * s.seed, R + v[None]), -1), 'hutwall', (1, 1, 1), flip=False)); return face_out(s.parts[-1], (s.cx, 0, 1.2), 2)
    def ring_path(s, o, d, k=4):
        hw, rc, y1, y0 = o['hw'] + d, o['rc'] + d * .7, o['y1'] + d, o['y0'] - d; n = 2 if s.low else 5; c = lambda cx, cy, a0: [(cx + math.cos(a0 + i / k * pi / 2) * rc, cy + math.sin(a0 + i / k * pi / 2) * rc) for i in range(k + 1)]; p = [(hw, h) for h in np.linspace(0 if o['door'] else y0 + rc, y1 - rc, n)[:-1]] + c(hw - rc, y1 - rc, 0) + [(x, y1) for x in np.linspace(hw - rc, rc - hw, n)[1:-1]] + c(rc - hw, y1 - rc, pi / 2) + [(-hw, h) for h in np.linspace(y1 - rc, 0 if o['door'] else y0 + rc, n)[1:]]
        if not o['door']: p = p[:-1] + c(rc - hw, y0 + rc, pi) + c(hw - rc, y0 + rc, 1.5 * pi)
        p = A(p); return s.ang(o, p[:, 0]), p[:, 1]
    def leaf(s, w, h, R, th=.034, tint=(1, 1, 1)):
        """A door or shutter: hinge at the origin, w sideways, h up; both faces show the whole carved panel."""
        o = box('leaf', (-th / 2, th / 2), (0, w), (0, h), None, 0); x0, y0, x1, y1 = R; o.data.materials.append(MATS['hutwall']); paint(o, tint)
        def f(p, n): fl = np.abs(n[:, 0]) > .5; return np.stack([np.where(fl, x0 + 2 + p[:, 1] / w * (x1 - x0 - 4), x0 + 3 + (p[:, 0] + th) * 160), np.where(np.abs(n[:, 2]) > .5, y0 + 4 + p[:, 1] * 200, y0 + 2 + p[:, 2] / h * (y1 - y0 - 4))], 1)
        return corners(o, f)
    def openings(s, flags=True):
        for o in s.ops:
            s.reveal_(o); W = A(s.wood); hw, y0, y1 = o['hw'], o['y0'], o['y1']
            if o['door']:
                s.border_(o, .20); j = .065; T = lambda l, w, h, **k: s.put(o, timber(l, w, h, W, **k), 0, 0, 0)
                for q in (1, -1): T((-.17, -.055), sorted((q * (hw - j), q * (hw + .01))), (0, y1 - .02))
                T((-.19, -.03), (-hw - .03, hw + .03), (y1 - .10, y1 + .02)); T((-.20, .02), (-hw, hw), (-.02, .045)); T((-.12, .058), (-hw - .10, hw + .10), (y1 + .015, y1 + .10)); [s.put(o, timber((-.02, .075), (-.035, .035), (-.06, .03), W * .9, R=PLANK), 0, q * (hw + .02), y1 + .02) for q in (1, -1)]
                for q, t in zip((-1, 1), s.leafs):  # one leaf thrown open, one ajar
                    lf = s.leaf(hw - j - .004, y1 - .15, s.doorR, tint=W)
                    if q > 0: lf.data.transform(Matrix.Scale(-1, 4, (1, 0, 0))); lf.data.flip_normals()
                    s.put(o, lf, -.13, q * (hw - j - .002), .045, yaw=-q * rad(t))
                if flags:  # a toran of small pennants under the lintel
                    n = 11; w = (hw * 2 - .02) / n; e = np.linspace(-hw + .01, hw - .01, n + 1); hh = y1 - .015 - .03 * np.sin((e + hw) / (2 * hw) * pi); us = np.stack([np.stack([[-.018] * n, e[1:], hh[1:]], -1), np.stack([[-.018] * n, e[:-1], hh[:-1]], -1), np.stack([-.012 + s.rng.normal(0, .010, n), (e[1:] + e[:-1]) / 2 + s.rng.normal(0, .006, n), hh[1:] - .155 + s.rng.normal(0, .008, n)], -1)], 1); k = np.arange(n) * 64.; uv = np.stack([np.stack([k + 63, k * 0 + 2046], -1), np.stack([k + 1, k * 0 + 2046], -1), np.stack([k + 32, k * 0 + 2017], -1)], 1); fl = quads(us, np.ones((n, 3)), uv, 'hutwall'); face_out(fl, (-5, 0, 1.7), 2); s.put(o, fl, 0, 0, 0)
            else:
                s.border_(o, .125); T = lambda l, w, h, **k: s.put(o, timber(l, w, h, W, bev=.005, **k), 0, 0, 0); f = .04
                for q in (1, -1): T((-.13, -.05), sorted((q * (hw - f), q * hw)), (y0, y1)); T((-.13, -.045), (-hw, hw), sorted((y0 if q < 0 else y1, (y0 + f) if q < 0 else (y1 - f))))
                for x in (-.105, -.035, .035, .105): s.put(o, pole((-.09, x, y0 + .02), (-.09, x, y1 - .02), .0085, (.42, .40, .40), 4, k=1), 0, 0, 0)
                for q, t in zip((-1, 1), s.rng.uniform(98, 150, 2)):  # shutters, folded back outside
                    lf = s.leaf(hw - f - .002, y1 - y0 - .02, s.shutR, .024, W)
                    if q > 0: lf.data.transform(Matrix.Scale(-1, 4, (1, 0, 0))); lf.data.flip_normals()
                    s.put(o, lf, .012, q * (hw + .006), y0 + .01, yaw=q * rad(t))
    def room(s):
        k = (s.R - .37) / 2.12; v = ROOM['v'].copy(); f = ROOM['tri'].copy(); uv = ROOM['uv'] * N
        if s.mirror: v[:, 1] *= -1; f = f[:, ::-1]
        c, sn = math.cos(s.door), math.sin(s.door); q = v[:, :2] * k; v = np.stack([q[:, 0] * c - q[:, 1] * sn + s.cx + s.lean[0] * .5, q[:, 0] * sn + q[:, 1] * c + s.lean[1] * .5, H0 + .008 + v[:, 2] * s.H / 2.25], 1); s.add(raw_mesh('room', v[ROOM['loop']], f, uv, 'hutglow', smooth=False))
    def round_(s, n):  # angles right round the wall, from one side of the door to the other, and how far along each is
        o = s.ops[0]; e = s.ang(o, A([1., -1.]) * (o['hw'] + .10)); a = np.linspace(e[0], e[1] + 2 * pi, n + 1); return a, np.where(a > pi, s.arc(a - 2 * pi) + s.L, s.arc(a))
    def strip(s, h, w, R, th=.014, n=60, tile=5.4, tint=(1, 1, 1)):
        """A raised band of relief that runs right round the wall."""
        a, al = s.round_(n); y = A([0, .012, w - .012, w]) + h; o = A([-.012, th, th, -.012]) + (.04 if s.low else 0); Q = np.stack([s.wall(a, yy, oo) for yy, oo in zip(y, o)], 1); reps = max(1, round(s.L / tile / (w / .253))); u = al / s.L * reps * N; s.add(surf('strip', Q, np.stack(np.broadcast_arrays(u[:, None], R + A([3, 8, 88, 93])[None]), -1), 'hutwall', tint)); face_out(s.parts[-1], (s.cx, 0, 1.2), 2)
    def dado(s, h, tint, n=60):  # the foot of the wall washed with earth red
        a, al = s.round_(n); top = h + .02 * np.sin(a * 9) + .012 * np.sin(a * 23); g = .05 if s.low else .014; Q = np.stack([s.wall(a, 0 * a, g), s.wall(a, top * .55, g), s.wall(a, top, g), s.wall(a, top + .004, -.02)], 1); u = np.abs((al * 180 / 120) % 2 - 1) * 120; s.add(surf('dado', Q, np.stack(np.broadcast_arrays(1924 + u[:, None], 1348 + A([0, 40, 80, 82])[None]), -1), 'hutwall', tint)); face_out(s.parts[-1], (s.cx, 0, 1.2), 2)
    def medal(s, a, h, r, R, n=18):
        o = dict(a=a); t = np.arange(n + 1) / n * 2 * pi; k = (R[2] - R[0]) / 2 - 2; c = ((R[0] + R[2]) / 2, (R[1] + R[3]) / 2); g = .03 if s.low else 0; L = [(.0, .022 + g), (.55, .026 + g), (.955, .026 + g), (.985, .012), (1.0, -.012)] if not s.low else [(.0, .03 + g), (.96, .026 + g), (1., -.012)]; Q = np.stack([s.wall(s.ang(o, np.cos(t) * r * q), h + np.sin(t) * r * q, d) for q, d in L], 1); s.add(surf('medal', Q, np.stack([np.stack([c[0] + np.cos(t) * k * q * .97, c[1] + np.sin(t) * k * q * .97], -1) for q, _ in L], 1), 'hutwall')); face_out(s.parts[-1], (s.cx, 0, 1.2), 2)
    # ---- the roof -----------------------------------------------------------------------------------------------------------------------------
    def rp_(s, a, q, off=0.):
        """A point on the thatch: q 0 at the top, 1 at the eave; off lifts it off the slope."""
        a, q, off = np.broadcast_arrays(np.asarray(a, float), np.asarray(q, float), np.asarray(off, float)); re = s.r(a) + s.over * (1 if s.n is None else np.clip(1 - (s.r(a) / s.R - 1) * 1.15, .5, 1)); rm = s.R + s.over; k = np.clip(q * 1.35, 0, 1); rr = .05 + (rm * (1 - k) + re * k - .05) * q; c, w = np.cos(a), np.sin(a); hi, lo = s.top, s.eave; h = hi - (hi - lo) * (q + s.sag * np.sin(np.clip(q, 0, 1) * pi) * 1.6); p = np.stack([c * rr, w * rr, h], -1)
        h = h + (.050 * nz(p + s.seed * 5, .75) + .022 * nz(p + s.seed * 9, 2.2)) * np.clip(q * 2, 0, 1) * s.wear - .05 * nz(p * (1, 1, 0) + s.seed, .45) * q ** 3; sl = math.atan2(hi - lo, rm); return np.stack([c * (rr + math.sin(sl) * off) + s.cx + s.lean[0] + s.shift[0] * (1 - q), w * (rr + math.sin(sl) * off) + s.lean[1] + s.shift[1] * (1 - q), h + math.cos(sl) * off], -1)
    def lift(s, q): K = s.courses; t = np.clip(np.asarray(q, float), 0, .9999) * K; t = t - np.floor(t); return .020 + (.035 + .045 * (np.asarray(q) > 1 - 1 / K)) * (.12 + t) / 1.12
    def roof(s, nc=76, slips=1.0):
        K = s.courses; r = s.rng; rm = s.R + s.over; LS = math.hypot(rm, s.top - s.eave); mt = 'hutwall' if s.low else 'hutthatch'
        def tone(o, lo): return times(o, lambda l, w, h: (lambda q, g: (A(s.bleach)[None] * (.74 + .30 * q[:, None]) * (.86 + .20 * g[:, None]) * np.where(g[:, None] < -.42, A((.80, .74, .70)), 1)) * lo)(np.clip((h - s.eave) / (s.top - s.eave), 0, 1), nz(np.stack([l, w, h], -1) + s.seed * 11, 1.1)))
        for k in range(K):
            last = k == K - 1; n = max(14, int(nc * (.34 + .66 * ((k + 1) / K)))); a = np.linspace(-pi, pi, n + 1); e = (k + 1) / K; t0 = max(0, k / K - .05); jag = r.normal(0, .010 if s.low else .0035, n + 1) + .009 * np.sin(a * 7 + k) + .005 * np.sin(a * 17); jag[-1] = jag[0]; edge = e + jag * (1.3 if last else 1); hi = .020 + (.080 if last else .035); T = [0, 1] if s.low else [0, .33, .68, 1.]
            Q = [s.rp_(a, t0 + (edge - t0) * t, -.006 + (hi + .006) * min(1, t * 1.25)) for t in T]; Q.append(s.rp_(a, edge - .012 if last else edge - .008, -.075 if last else -.012)); d = np.array(T + [1.05]); Lc = (e - t0) * LS; reps = max(1, round(2 * pi * rm * (e * .7 + t0 * .3) / 4.0)); u = np.arange(n + 1) / n * reps * N + 377 * k; v = np.clip((1 - d) * Lc / .875, 0, 1.0) * 440 + 4; v[-1] = 4 + (78 if last else 16); [s.add(tone(face_out(surf('thatch', np.stack(q, 1), np.stack(np.broadcast_arrays(u[:, None], vv[None]), -1), mt), (s.cx, 0, s.eave - 1.5)), 1.)) for q, vv in ([(Q, v)] if not s.low else [(Q[:-1], v[:-1]), (Q[-2:], v[-2:])])]  # far off, the hem keeps its own shading
            if last and not s.low:  # the dark underside, with the poles that carry it
                E = Q[-1]; I = s.wall(a, s.H * 1.0, -.05); I[:, 2] = np.maximum(I[:, 2], E[:, 2] + .16); u2 = np.arange(n + 1) / n * reps * N; ob = surf('under', np.stack([E, I], 1), np.stack(np.broadcast_arrays(u2[:, None], A([60, 380])[None]), -1), mt, (.42, .36, .30)); face_out(ob, (s.cx, 0, 9)); s.add(ob); m = 18
                for i in range(m): t = (i + .5) / m * 2 * pi - pi; p, q = s.rp_(t, .985, -.135), s.wall(t, s.H, -.05); q[2] = p[2] + .30; s.add(pole(p, q, .030, A(s.wood) * (.62, .55, .50), 4, k=1))
            cnt = int((235 if last else 80) * (rm * e) * slips * (.45 if s.low else 1))  # loose ends along every hem: they make the outline hairy
            t = r.uniform(-pi, pi, cnt); ea = np.interp(t, a, edge); b = s.rp_(t, ea - r.uniform(.002, .02, cnt), hi * r.uniform(.2, .95, cnt)); dn = s.rp_(t, ea + .03, hi) - s.rp_(t, ea - .03, hi); dn /= np.linalg.norm(dn, axis=1)[:, None]; tn = np.stack([-np.sin(t), np.cos(t), 0 * t], -1); ln = r.uniform(.04, .13, cnt) * (1.5 if last else .9) + (r.random(cnt) < .06) * r.uniform(.04, .16, cnt) * (1 if last else .5); w = r.uniform(.009, .022, cnt) * (2.6 if s.low else 1); g = A([0, 0, -1.]) * r.uniform(0, .9 if last else .25, cnt)[:, None]; dv = dn + tn * r.normal(0, .22, cnt)[:, None] + g + np.stack([np.cos(t), np.sin(t), 0 * t], -1) * r.uniform(-.12, .10, cnt)[:, None]; dv /= np.linalg.norm(dv, axis=1)[:, None]
            us = np.stack([b + tn * (w / 2)[:, None], b - tn * (w / 2)[:, None], b + dv * ln[:, None] * (1.5 if s.low else 1)], 1); x = 1922 + r.random(cnt) * 118; uv = np.stack([np.stack([x + 5, 1604 + ln * 500], -1), np.stack([x, 1604 + ln * 500], -1), np.stack([x + 2.5, x * 0 + 1602], -1)], 1); o = quads(us, r.uniform(.55, 1., cnt)[:, None] * A(s.bleach)[None] * (1 if not s.low else .8), uv, mt)
            if s.low: face_out(o, (s.cx, 0, s.eave - 1.5))
            s.add(o)
        if not s.low:  # stray stalks lifted by the wind
            cnt = int(170 * slips); t = r.uniform(-pi, pi, cnt); q = np.sqrt(r.uniform(.03, .95, cnt)); b = s.rp_(t, q, s.lift(q)); dn = s.rp_(t, q + .03) - s.rp_(t, q - .03); dn /= np.linalg.norm(dn, axis=1)[:, None]; tn = np.stack([-np.sin(t), np.cos(t), 0 * t], -1); dv = dn + tn * r.normal(0, .55, cnt)[:, None] + A([0, 0, 1.]) * r.uniform(.12, .55, cnt)[:, None]; dv /= np.linalg.norm(dv, axis=1)[:, None]; ln = r.uniform(.08, .24, cnt); w = r.uniform(.005, .009, cnt); x = 1922 + r.random(cnt) * 118; s.add(quads(np.stack([b + tn * (w / 2)[:, None], b - tn * (w / 2)[:, None], b + dv * ln[:, None]], 1), r.uniform(.6, 1, cnt)[:, None] * A(s.bleach)[None], np.stack([np.stack([x + 3, 1604 + ln * 500], -1), np.stack([x, 1604 + ln * 500], -1), np.stack([x + 1.5, x * 0 + 1602], -1)], 1), mt))
    def on(s, a, q, e=.016): return s.rp_(a, q, s.lift(q) + e)
    def crown(s, kind='knot'):
        r = s.rng; c = s.rp_(0., 0.) * .5 + s.rp_(pi, 0.) * .5; mt = 'hutwall' if s.low else 'hutthatch'; n = 8 if s.low else 14; an = np.arange(n + 1) / n * 2 * pi
        def turn(pr, m=mt, R=None, tint=(.92, .86, .78), j=.05): J = 1 + r.normal(0, j, n + 1); J[-1] = J[0]; Q = np.stack([np.stack([c[0] + np.cos(an) * a * J, c[1] + np.sin(an) * a * J, c[2] + 0 * an + b], -1) for a, b in pr], 1); u = np.arange(n + 1) / n * 700; v = np.linspace(20, 300, len(pr)); o = surf('crown', Q, np.stack(np.broadcast_arrays(u[:, None], v[None]), -1), m, tint); face_out(o, (c[0], c[1], c[2]), 2); return s.add(o)
        turn([(.50, -.42), (.42, -.27), (.20, -.02), (.115, .10), (.105, .16), (.15, .26), (.17, .33), (.02, .36)] if not s.low else [(.50, -.42), (.18, -.02), (.11, .14), (.17, .33), (.01, .36)])
        if not s.low:
            for h, q in ((.105, .122), (.135, .118), (-.06, .262)): s.add(rope([(c[0] + math.cos(t) * q, c[1] + math.sin(t) * q, c[2] + h + .01 * math.sin(t * 2)) for t in np.linspace(0, 2 * pi, 13)[:-1]], .014, 4, True))
            cnt = 130; t = r.uniform(-pi, pi, cnt); up = r.random(cnt) < .45; q = np.where(up, .15, .45); b = np.stack([c[0] + np.cos(t) * q, c[1] + np.sin(t) * q, c[2] + np.where(up, .27, -.36)], -1); dv = np.stack([np.cos(t) * r.uniform(.2, .9, cnt), np.sin(t) * r.uniform(.2, .9, cnt), np.where(up, 1, -.75)], -1) + r.normal(0, .15, (cnt, 3)); dv /= np.linalg.norm(dv, axis=1)[:, None]; tn = np.stack([-np.sin(t), np.cos(t), 0 * t], -1); w = r.uniform(.007, .014, cnt); ln = r.uniform(.06, .19, cnt); x = 1922 + r.random(cnt) * 118; s.add(quads(np.stack([b + tn * (w / 2)[:, None], b - tn * (w / 2)[:, None], b + dv * ln[:, None]], 1), r.uniform(.6, 1, cnt)[:, None] * np.ones(3), np.stack([np.stack([x + 4, 1604 + ln * 500], -1), np.stack([x, 1604 + ln * 500], -1), np.stack([x + 2, x * 0 + 1602], -1)], 1), mt))
        if kind == 'pot': s.add(place(pot(0, 0, 0, .19, MATKA_S if s.low else MATKA, False, (.60, .32, .22), 8 if s.low else 14), c[0], c[1], c[2] + .60, roll=pi + .06))
    def bind(s, look):
        r = s.rng; ring = lambda q, m=30, rr=.013: s.add(rope([s.on(t, q) for t in np.linspace(-pi, pi, m + 1)[:-1]], rr, 3, True))
        if look == 'rope':  # a net of coir rope over the whole roof
            m = 12; qs = np.linspace(.13, .955, 9)
            for i in range(m):
                for d in (1, -1): s.add(rope([s.on(i / m * 2 * pi + d * (q - .13) * 1.15 + .02 * math.sin(q * 9 + i), q, .022 if d > 0 else .034) for q in qs], .011, 3))
            ring(.135, 14); ring(.955, 44, .015)
        if look == 'bamboo':  # split bamboo in rings, tied down with rope
            for q, m in ((.34, 9), (.63, 13), (.93, 18)):
                off = r.random()
                for i in range(m): a0, a1 = (i + off) / m * 2 * pi, (i + 1.12 + off) / m * 2 * pi; p0, p1, p2 = s.on(a0, q, .02), s.on(a1, q, .02), s.on((a0 + a1) / 2, q, .022); s.add(pole(p0, p2, .016, (1.0, .92, .72), 4, k=1, taper=.95)); s.add(pole(p2, p1, .016, (1.0, .92, .72), 4, k=1, taper=.9))
            for i in range(12): a = i / 12 * 2 * pi; s.add(rope([s.on(a + .02 * math.sin(q * 11 + i), q, .024) for q in np.linspace(.12, .965, 9)], .010, 3))
        if look == 'hips':  # poles down the four corners, cross sticks between them
            for i in range(4):
                a = pi / 4 + i * pi / 2; pts = [s.on(a, q, .02) for q in (.10, .40, .70, .985)]; [s.add(pole(p, q, .026, (.95, .86, .70), 5, k=1, taper=.97)) for p, q in zip(pts[:-1], pts[1:])]
                for q in (.42, .72, .95): e = [s.on(a + t * pi / 2, q, .018) for t in np.linspace(-.02, 1.02, 7)]; [s.add(pole(x, y, .015, (1., .92, .74), 4, k=1, taper=1)) for x, y in zip(e[:-1], e[1:])]; s.add(rope([s.on(a + .05 * math.cos(t), q + .012 * math.sin(t), .03) for t in np.linspace(0, 2 * pi, 6)[:-1]], .010, 3, True))
                for t in (.34, .66): s.add(rope([s.on(a + t * pi / 2, q, .022) for q in np.linspace(.14, .96, 8)], .010, 3))
        if look == 'loose':  # an old roof: a few ropes, slack, with stones tied to their ends
            for i in range(9): a = i / 9 * 2 * pi + r.normal(0, .1); p = [s.on(a + .10 * math.sin(q * 4 + i) * q, q, .014) for q in np.linspace(.13, .985, 8)]; e = p[-1].copy(); e[2] -= r.uniform(.18, .34); p.append(e); s.add(rope(p, .011, 3)); st = pot(e[0], e[1], e[2] - .10, .065, [(.3, 0), (.95, .45), (.8, 1.2), (.2, 1.6)], False, (.52, .46, .42), 6, .25); s.add(st)
            ring(.34, 22); ring(.90, 40)
    # ---- the plinth and step --------------------------------------------------------------------------------------------------------------------
    def plinth_(s, nc=60):
        y0, tw, tp, _ = TILE['raw']; reps = 5; k = nc // reps * reps; a = np.linspace(-pi, pi, k + 1); r = s.rp(a); e = np.stack([np.cos(a), np.sin(a), 0 * a], -1); w1, w2 = .05 * nz(e * r[:, None] + s.seed, 1.0), .035 * np.maximum(0, nz(e * r[:, None] + s.seed * 2, 2.4)); pr = [(s.r(a) - .46, H0 + 0 * a), ((s.r(a) + r) / 2, H0 - .004 + 0 * a), (r - .13 + w1, H0 - .012 - w2 * .3), (r - .035 + w1 - w2, H0 - .055 - w2), (r + w1, H0 * .45 + 0 * a), (r + .07 + w1, 0 * a - .06)]
        if s.low: pr = [pr[0], pr[2], pr[4], pr[5]]
        Q = np.stack([np.stack([np.cos(a) * q + s.cx, np.sin(a) * q, h], -1) for q, h in pr], 1); v = np.concatenate([[0], np.cumsum([np.linalg.norm(Q[:, i + 1] - Q[:, i], axis=1).mean() for i in range(len(pr) - 1)])]) * 230 + 1352
        for b in range(reps): i = slice(b * k // reps, (b + 1) * k // reps + 1); u = np.linspace(4, 1020, k // reps + 1); s.add(surf('plinth', Q[i], np.stack(np.broadcast_arrays(u[:, None], v[None]), -1), 'hutwall', A(s.tint) * (.90, .86, .82))); face_out(s.parts[-1], (s.cx, 0, -1))
        o = s.ops[0]; c, n, t = s.frame(o); R1 = s.rp(A([s.door]))[0]; st = box('step', (R1 - .25, R1 + .34), (-.62, .62), (-.05, .225), None, 0 if s.low else .055, 3); box_uv(st, RAWR, 230, A(s.tint) * (.92, .87, .82), up=1); q = lwh(st); j = nz(q + s.seed, 2.2) * .018; st.data.vertices.foreach_set('co', np.stack([q[:, 1] + j, -(q[:, 0] + j), q[:, 2] + j * .6 * (q[:, 2] > .1) - .03 * np.exp(-(q[:, 1] / .3) ** 2) * (q[:, 2] > .15)], 1).astype(np.float32).ravel()); s.add(place(st, s.cx, 0, 0, s.door))
    def far_openings(s):
        for o in s.ops:
            tile = (3, 3, 107, 187) if o['door'] else (113, 3, 178, 103); c, n, t = s.frame(o); hw = o['hw'] * (.80 if o['door'] else .9); g = surf('lit', [[(.012, w, h) for h in (o['y0'] + .03, o['y1'] - .04)] for w in (-hw, hw)], np.array([[(x * 2, y * 2) for y in (tile[1], tile[3])] for x in (tile[0], tile[2])]), 'hutglow'); face_out(g, (-5, 0, 1), 2); s.put(o, g, 0, 0, 0); s.border_(o, .20 if o['door'] else .13)
            W = A(s.wood)
            if o['door']: [s.put(o, timber((-.03, .05), b, h, W, 0), 0, 0, 0) for b, h in (((-o['hw'] - .06, o['hw'] + .06), (o['y1'] - .05, o['y1'] + .06)), ((-o['hw'], -o['hw'] + .07), (0, o['y1'])), ((o['hw'] - .07, o['hw']), (0, o['y1'])))]; lf = s.leaf(.26, o['y1'] - .1, s.doorR, tint=W); s.put(o, lf, .03, o['hw'] - .32, .04)
            else: [s.put(o, s.leaf(.19, o['y1'] - o['y0'], s.shutR, tint=W), .05, x, o['y0']) for x in (o['hw'] + .02, -o['hw'] - .21)]
    def near(s, extra=None):
        s.parts = []; s.low = False; s.walls(); s.openings(); s.plinth_(); s.roof(); s.crown(getattr(s, 'cap', 'knot')); s.bind(s.look); extra and extra(s); shell = join(s.parts, s.name); s.parts = []; s.room(); return shell, s.parts[0]
    def far(s, extra=None):
        s.parts = []; s.low = True; s.rng = np.random.default_rng(s.seed); K = s.courses; s.courses = 3; s.walls(28, 4, False); s.far_openings(); s.plinth_(20); s.roof(29, .32); s.crown(getattr(s, 'cap', 'knot')); extra and extra(s); s.courses = K; return join(s.parts, s.name.replace('hut_', 'hutfar_'))

def geru(s):  # hut_c: earth-red foot, a band of relief under the eave, medallions between the openings
    n = 14 if s.low else 96; s.dado(.42, GERU, n); s.strip(s.H - .40, .215, B_RED, n=n); k = 8 if s.low else 18
    for a, R in ((pi, SUN), (.0 + .50, PEACOCK), (-.50, SUN))[s.low:]: s.medal(a, 1.12, .30 if abs(a) < 1 else .36, R, k)
def worn(s):  # hut_d: plain, one band by the door, mended with new mud
    if not s.low: s.strip(s.H - .30, .13, B_WHITE, .008, 48, tint=(.80, .72, .64))
H = {'a': House('hut_a', 2.58, 2.12, skin='rich', top=4.78, eave=2.12, lean=(.03, .04), look='rope', seed=1, phase=.0, border=B_WHITE, over=.62), 'b': House('hut_b', 2.42, 2.02, skin='paint', top=4.55, eave=2.04, lean=(-.03, .02), look='bamboo', seed=2, reveal=(.72, .60, .48), doorR=DOOR_P, shutR=SHUT_P, border=B_RED, mirror=True, leafs=(104, 38), wins=(.80, -.66), over=.64, sag=.02, bleach=(1, .97, .92)), 'c': House('hut_c', 2.18, 2.10, 6, skin='raw', tint=(1, .97, .93), top=4.40, eave=2.14, lean=(.02, -.03), look='hips', seed=3, reveal=(.80, .72, .62), border=B_WHITE, wins=(pi / 2 + .0, -pi / 2), over=.56, plinth=2.78, courses=4, leafs=(96, 52), wood=(.95, .92, .9)), 'd': House('hut_d', 2.28, 1.88, skin='raw', tint=(.86, .79, .73), top=3.98, eave=1.90, lean=(.07, -.05), look='loose', seed=4, reveal=(.55, .43, .33), border=B_RED, wins=(-.80,), over=.60, plinth=2.95, sag=.055, courses=4, shift=(.10, -.12), wear=1.55, leafs=(80, 30), wood=(.80, .78, .76), bleach=(.84, .82, .80))}
H['b'].cap = 'pot'; EX = {'c': geru, 'd': worn}
def porch(s):
    """Mithi Ben's porch: a mud floor, four posts, a thatch lean-to, and her work all round it."""
    r = s.rng; add = s.add; W = A((.95, .86, .78)); f = box('floor', (.4, 4.22), (-2.36, 2.36), (-.06, .30), None, .09, 3); mod(f, 'SUBSURF', levels=1, render_levels=1, subdivision_type='SIMPLE'); q = lwh(f); j = nz(q + 3, 1.6) * .025; f.data.vertices.foreach_set('co', np.stack([q[:, 1] + j, -(q[:, 0] + j), q[:, 2] + j * .5 * (q[:, 2] > .2)], 1).astype(np.float32).ravel()); add(box_uv(f, RAWR, 230, A(s.tint) * (.96, .91, .86), up=1))
    add(place(box_uv(box('st', (4.14, 4.48), (-.75, .75), (-.05, .15), None, .05, 2), RAWR, 230, A(s.tint) * (.92, .87, .82), up=1))); l0, l1, h0, h1, ww = 1.30, 4.28, 2.74, 2.18, 2.36; top = lambda l, w, off=0.: np.stack(np.broadcast_arrays(l, w, h0 + (h1 - h0) * ((l - l0) / (l1 - l0)) + .035 * nz(np.stack(np.broadcast_arrays(l, w, 0 * l), -1) + 5, .9) - .05 * np.exp(-(w / 1.3) ** 2) * (l - l0) / 3 + off), -1)
    for a, b, k in ((l0, 2.55, 0), (2.42, l1, 1)):
        w = np.linspace(-ww, ww, 25); Q = []; jag = r.normal(0, .010, 25) + .02 * np.sin(w * 4 + k)
        for t in (0, .5, 1): Q.append(top(a + (b + jag - a) * t, w, .02 + .07 * t))
        Q.append(top(b + jag - .03, w, -.07)); o = surf('pt', np.stack(Q, 1), np.stack(np.broadcast_arrays((w[:, None] + 3) * 512, A([440, 230, 14, 4])[None]), -1), 'hutthatch', (.97, .93, .88)); face_out(o, (2.8, 0, -9)); add(o); cnt = 700 if k else 170; w = r.uniform(-ww, ww, cnt); e = np.interp(w, np.linspace(-ww, ww, 25), b + jag); B = top(e - .02, w, r.uniform(-.03, .09, cnt)); dv = np.stack([1 + 0 * w, r.normal(0, .25, cnt), -r.uniform(.15, 1.1, cnt)], -1); dv /= np.linalg.norm(dv, axis=1)[:, None]; ln = r.uniform(.05, .24, cnt); wd = r.uniform(.009, .02, cnt)[:, None]; T = A([[0, 1., 0]]); x = 1922 + r.random(cnt) * 118; add(quads(np.stack([B + T * wd / 2, B - T * wd / 2, B + dv * ln[:, None]], 1), r.uniform(.55, 1, cnt)[:, None] * np.ones(3), np.stack([np.stack([x + 5, 1604 + ln * 500], -1), np.stack([x, 1604 + ln * 500], -1), np.stack([x + 2, x * 0 + 1602], -1)], 1), 'hutthatch'))
    w = np.linspace(-ww, ww, 9); o = surf('pu', np.stack([top(l0 + 0 * w, w, -.06), top(l1 - .04 + 0 * w, w, -.07)], 1), np.stack(np.broadcast_arrays((w[:, None] + 3) * 512, A([430, 20])[None]), -1), 'hutthatch', (.42, .36, .30)); face_out(o, (2.8, 0, 19)); add(o)
    for q in (-1, 1):  # the cut ends at both sides
        l = np.linspace(l0, l1, 8); o = surf('pe', np.stack([top(l, q * ww + 0 * l, .07), top(l, q * ww + 0 * l, -.07)], 1), np.stack(np.broadcast_arrays((l[:, None]) * 300, A([60, 6])[None]), -1), 'hutthatch', (.7, .62, .54)); face_out(o, (2.8, 0, 2.5)); add(o); cnt = 150; l = r.uniform(l0, l1, cnt); B = top(l, q * (ww - .02) + 0 * l, r.uniform(-.06, .08, cnt)); dv = np.stack([r.normal(.4, .4, cnt), q + 0 * l, -r.uniform(.1, 1, cnt)], -1); dv /= np.linalg.norm(dv, axis=1)[:, None]; ln = r.uniform(.04, .16, cnt); x = 1922 + r.random(cnt) * 118; T = A([[1., 0, 0]]) * .007; add(quads(np.stack([B + T, B - T, B + dv * ln[:, None]], 1), r.uniform(.55, 1, cnt)[:, None] * np.ones(3), np.stack([np.stack([x + 5, 1604 + ln * 500], -1), np.stack([x, 1604 + ln * 500], -1), np.stack([x + 2, x * 0 + 1602], -1)], 1), 'hutthatch'))
    for i in range(9): x = -2.2 + i * .55; add(pole(tuple(top(A(l0), A(x), -.10)), tuple(top(A(4.22), A(x), -.10)), .030, W * .7, 4, .006, k=1))
    for x in (-2.12, -.95, .95, 2.12): add(timber((3.78, 3.92), (x - .065, x + .065), (.26, 2.06), W, .018)); add(timber((3.74, 3.96), (x - .10, x + .10), (.28, .40), W * .9, .02)); add(timber((3.79, 3.91), (x - .24, x + .24), (1.96, 2.06), W * .9, .03))
    add(timber((3.78, 3.92), (-2.45, 2.45), (2.05, 2.17), W * .92, .012)); n = 34; e = np.linspace(-2.05, 2.05, n + 1); h = 2.05 - .012 * np.abs(np.sin(e * 3)); us = np.stack([np.stack([0 * e[1:] + 3.93, e[1:], h[1:]], -1), np.stack([0 * e[1:] + 3.93, e[:-1], h[:-1]], -1), np.stack([3.935 + r.normal(0, .015, n), (e[1:] + e[:-1]) / 2, h[1:] - .20], -1)], 1); k = (np.arange(n) % 32) * 64.; o = quads(us, np.ones((n, 3)), np.stack([np.stack([k + 63, k * 0 + 2046], -1), np.stack([k + 1, k * 0 + 2046], -1), np.stack([k + 32, k * 0 + 2017], -1)], 1), 'hutwall'); face_out(o, (-5, 0, 2), 2); add(o)
    for x, q in ((2.12, 0), (-2.12, 1)): add(rope([(1.3, x, 1.98), (2.6, x, 1.92), (3.84, x, 1.98)], .011, 4)); add(T_.hung(2.95, x, 3.72, x, 1.97, 1.15, (T_.MEDAL, T_.QUILTS[2])[q], 9, 6, 0, q + 5)); add(T_.hung(2.02, x, 2.82, x, 1.945, 1.0, (T_.QUILTS[3], T_.STRIPE)[q], 9, 6, 0, q + 8))
    g = lambda ps, *a, **k: [add(place(o, *a, **k)) for o in ps]; g(T_.cot(), 2.75, 1.42, .30, yaw=.02); fr = []  # the embroidery frame, a half-done piece stretched on it
    for q in (-1, 1): fr += [pole((-.32, q * .56, .46), (.32, q * .56, .46), .020, W, 5, k=1, taper=1), pole((q * .30, -.68, .48), (q * .30, .68, .48), .024, W, 5, k=1, taper=1)] + [pole((q2 * .30, q * .54, 0), (q2 * .28, q * .54, .48), .022, W, 5, k=1) for q2 in (-1, 1)]
    l, w = np.linspace(-.28, .28, 3), np.linspace(-.50, .50, 4); X, Y = np.meshgrid(w, l, indexing='ij'); c = cloth_uv('emb', np.stack([Y, X, 0 * X + .485], -1), T_.MEDAL); face_out(c, (0, 0, -5)); fr += [c] + [rope([(q * .30, y, .48), (q * .27, y + .03, .485)], .004, 3) for q in (-1, 1) for y in np.linspace(-.48, .45, 9)]; g(fr, 2.80, -1.45, .30, yaw=.12); g(T_.pad(.40, .40, 0, .10, T_.QUILTS[1], n=5), 3.38, -1.38, .30, yaw=.3); g(T_.waterpots(), 1.75, -1.72, .30, yaw=1.1)
    for i, (a, t) in enumerate(((1.18, .10), (1.27, -.05), (1.36, .06))):  # salt rakes against the wall
        e = s.wall(A(a), A(1.62), .05); b = s.wall(A(a + t * .4), A(0.), .52); b[2] = .30; d = e - b; tip = b + d * 1.28; add(pole(b, tip, .017, W, 5, .004, .95, 3)); y = math.atan2(e[1] - s.cx * 0, e[0] - s.cx); add(place(timber((-.02, .02), (-.36, .36), (-.075, .075), W * .9, .008), tip[0], tip[1], tip[2], yaw=y))
    add(pole((3.92, 2.17, 1.86), (4.22, 2.32, 1.92), .013, (.45, .42, .40), 5, k=1)); [add(o) for o in T_.lantern(4.20, 2.31, 1.58, 1.25)]
M = House('mithi', 2.70, 2.20, skin='rich', top=4.95, eave=2.20, lean=(0, 0), look='rope', seed=6, phase=.37, border=B_RED, wins=(.62, -.62), plinth=3.12, over=.62, wear=.7, doorR=DOOR_P, shutR=SHUT_P, leafs=(100, 62), cx=-1.52)

# ---- light: open sky (how much of it each point sees), and what the lantern inside sends out through the openings ---------------------------
def get(o, n): a = o.data.color_attributes[n]; c = np.empty(len(a.data) * 4, np.float32); a.data.foreach_get('color', c); return c.reshape(-1, 4)
def warm(o, w=None, uvx=None):
    me = o.data; la = me.uv_layers.get('Warm') or me.uv_layers.new(name='Warm'); n = len(me.loops); v = np.zeros((n, 2), np.float32); li = np.empty(n, int); me.loops.foreach_get('vertex_index', li)
    if w is not None: v[:, 0] = w[li]
    if uvx is not None: v[:, 1] = uvx[li]
    la.data.foreach_set('uv', v.ravel()); me.uv_layers.active = me.uv_layers['UVMap']; me.uv_layers['UVMap'].active_render = True
def lamp_bake(o, at, extra=(), ref=.30, more=()):
    sc = bpy.context.scene; use_cycles(64); sc.world = sc.world or bpy.data.worlds.new('w'); sc.world.use_nodes = True; bg = next(n for n in sc.world.node_tree.nodes if n.type == 'BACKGROUND'); bg.inputs[1].default_value = 0; ls = []
    for p, e, rr in ((at, 42, .10), ((at[0] - .4, at[1], at[2] + .1), 26, .5), *more): d = bpy.data.lights.new('l', 'POINT'); d.energy = e; d.shadow_soft_size = rr; q = bpy.data.objects.new('l', d); q.location = P(*p); sc.collection.objects.link(q); ls.append(q)
    g = obj('_g', [(-9, -9, 0), (9, -9, 0), (9, 9, 0), (-9, 9, 0)], [(0, 1, 2, 3)], mat('_g', (.7, .6, .5), 1)); sc.cycles.samples = 64; out = []
    for x in (o, *extra):
        a = x.data.color_attributes.get('WARM') or x.data.color_attributes.new('WARM', 'FLOAT_COLOR', 'POINT'); x.data.color_attributes.active_color = a
        for y in bpy.context.view_layer.objects: y.select_set(y == x)
        bpy.context.view_layer.objects.active = x; sc.render.bake.target = 'VERTEX_COLORS'; bpy.ops.object.bake(type='DIFFUSE', pass_filter={'DIRECT', 'INDIRECT'}); w = get(x, 'WARM')[:, :3].mean(1); out.append(np.clip(w / ref, 0, 1) ** .8); x.data.color_attributes.remove(x.data.color_attributes['WARM'])
    for q in ls + [g]: bpy.data.objects.remove(q)
    bpy.context.view_layer.update()
    return out
def open_roof(o):
    """Far roofs have one row of points a course, and the hidden top row would shade the whole course: keep it light."""
    a = o.data.color_attributes['AO']; c = get(o, 'AO'); l, w, h = lwh(o).T; k = (h > H['abcd'['abcd'.index(o.name[-1])]].eave + .06) & (np.hypot(l, w) > .3); c[k, :3] = np.maximum(c[k, :3], .90); a.data.foreach_set('color', c.ravel())
def finish(shell, room=None, at=None, more=(), dist=1.5, ground=True):
    w = lamp_bake(shell, at, more=more)[0] if at is not None else None; bake_ao([shell], dist, 40, ground=ground); room is None and at is None and shell.name.startswith('hutfar') and open_roof(shell); bake_shade(shell); warm(shell, w)
    if room is not None: paint(room, (1, 1, 1)); room.data.color_attributes['Tint'].name = 'AO'; warm(room); n = shell.name; [x.select_set(x in (shell, room)) for x in bpy.context.view_layer.objects]; bpy.context.view_layer.objects.active = shell; bpy.ops.object.join(); shell.name = shell.data.name = n  # not join(): it would fold the two atlas places into one
    ca = shell.data.color_attributes; ca.active_color = ca['AO']; ca.render_color_index = [c.name for c in ca].index('AO'); shell.data.uv_layers['UVMap'].active_render = True; return shell
def yard():  # swept ground: atlas place is (how much, where round the house)
    n, rr = 48, [(2.2, 1.), (3.3, 1.), (4.0, .85), (4.7, .45), (5.6, 0.)]; a = np.linspace(-pi, pi, n + 1); k = 1 + .10 * np.sin(a * 2 + 1) + .22 * np.exp(-(a / .7) ** 2); Q = np.stack([np.stack([np.cos(a) * r * (k if r > 3.2 else 1), np.sin(a) * r * (k if r > 3.2 else 1), 0 * a + z], -1) for (r, _), z in zip(rr, (.07, .07, .06, .03, -.05))], 1); o = surf('hutyard', Q, np.zeros((n + 1, len(rr), 2)), 'hutyard'); face_out(o, (0, 0, -9)); return o
if __name__ == '__main__':
    objs = []; pick = [k for k in 'abcd' if k in ARG]; ex = 'export' in ARG; allz = not pick and 'mithi' not in ARG and 'things' not in ARG; pick = list('abcd') if allz else pick; say = lambda o: print('TRIS', o.name, tris(o), 'size', np.round(np.ptp(lwh(o), axis=0), 2), 'reach', round(float(np.hypot(*lwh(o)[lwh(o)[:, 2] > .02][:, :2].T).max()), 2))
    clear = lambda keep: bpy.context.view_layer.update() or [setattr(o, 'hide_render', o not in keep) for o in bpy.context.scene.objects]
    for k in pick:
        s = H[k]; sh, rm = s.near(EX.get(k)); clear([sh]); lt = (s.cx + (-.25) * (s.R - .37) / 2.12, (-.16 if s.mirror else .16), H0 + 1.40)
        if ex:
            if k == 'a': y = yard(); clear([sh, y]); w = lamp_bake(sh, lt, (y,), ref=.12)[1]; p = lwh(y); rr = np.hypot(p[:, 0], p[:, 1]); al = np.interp(rr / (1 + .10 * np.sin(np.arctan2(p[:, 1], p[:, 0]) * 2 + 1) + .22 * np.exp(-(np.arctan2(p[:, 1], p[:, 0]) / .7) ** 2)) * np.where(rr > 3.2, 1, 1), [3.3, 4.0, 4.7, 5.6], [1, .85, .45, 0]); y.data.color_attributes['Tint'].name = 'AO'; warm(y, w, al); y.data.color_attributes.active_color = y.data.color_attributes['AO']; objs.append(y); clear([sh])
            sh = finish(sh, rm, lt)
        else: sh = join([sh, rm], sh.name)
        fa = s.far(EX.get(k)); clear([fa]); fa = finish(fa) if ex else fa; objs += [sh, fa]; say(sh); say(fa)
    if allz or 'mithi' in ARG:
        sh, rm = M.near(porch); clear([sh]); sh = finish(sh, rm, (M.cx - .25, .16, H0 + 1.40), [((4.20, 2.31, 1.66), 5, .06)]) if ex else join([sh, rm], 'mithi'); objs.append(sh); say(sh)
    if allz or 'things' in ARG:
        for n, f in T_.THINGS.items(): o = join(f(), n); clear([o]); o = finish(o, dist=.7) if ex else o; objs.append(o); say(o)
    for o in bpy.context.scene.objects: o.hide_render = False
    if ex: export(os.path.join(OUT, 'hut.glb'), objs)
    if 'preview' in ARG:
        if ex:  # show what was baked
            for n in ('hutwall', 'hutthatch'): next(x for x in MATS[n].node_tree.nodes if x.type == 'ATTRIBUTE').attribute_name = 'AO'
        show = [o for o in objs if o.name != 'hutyard']; R1 = [o for o in show if o.name.startswith('hut_') or o.name == 'mithi']; F1 = [o for o in show if o.name.startswith('hutfar')]; T1 = [o for o in show if o.name in T_.THINGS]; [setattr(o, 'location', P(0, i * 9.0, 0)) for i, o in enumerate(R1)]; [setattr(o, 'location', P(-60, i * 9.0, 0)) for i, o in enumerate(F1)]; [setattr(o, 'location', P(60, i * 3.0, 0)) for i, o in enumerate(T1)]; q = 'v_'
        for i, o in enumerate(R1): m = o.name == 'mithi'; preview(f"{OUT}/{q}{o.name}.png", (8.6 if m else 6.2, i * 9 + (3.4 if m else 2.4), 1.75), (.8 if m else 0, i * 9, 1.75), 26 if m else 25, (900, 640), 32, sun=(.9, 14))
        if F1: w = (len(F1) - 1) * 4.5; preview(f"{OUT}/{q}far.png", (-60 + 24, w + 4, 2.2), (-60, w, 2.2), 26, (900, 300), 24, sun=(.9, 14))
        if T1: preview(f"{OUT}/{q}things.png", (60 + 7.6, 6.9, 2.0), (60, 6.0, .75), 21, (1280, 420), 40, sun=(.9, 20))
