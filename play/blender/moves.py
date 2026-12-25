# The movement every person shares: clips written in code on a neutral MPFB body with the game_engine rig, solved here
# (spine, shoulders, two-bone arms and legs, feet that roll, fingers), then baked to plain bone rotations in moves.glb.
# Needs the MPFB add-on, so do NOT use --factory-startup:
#   Blender -b --python moves.py -- check [clip ...]      numbers: feet, joints, clearance, seams
#   Blender -b --python moves.py -- sheet out.png clip [frames, rows or times]
#   Blender -b --python moves.py -- export                build/moves.glb (OUT = the build folder)
# Space for all numbers below: (f, l, u) = forward, to the person's left, up, in metres; the person stands at 0 and faces +f.
# Turns are (lean to the right, bow forward, turn left) in degrees. A place "on the chest" is written as if standing straight.
import json, math, os, struct, sys
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.environ.get('OUT', os.path.join(HERE, 'build'))
FPS, BAR = 30, 1.464
V = lambda *a: np.array(a, float)
unit = lambda v: v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-9)
dot = lambda a, b: (a * b).sum(-1)
app = lambda R, v: np.einsum('...ij,...j->...i', R, v)
tr = lambda R: np.swapaxes(R, -1, -2)
FWD, LEFT, UP = V(1, 0, 0), V(0, 1, 0), V(0, 0, 1)


# ================================================================ small maths
def turn(axis, deg):
    """Rotation matrices about axis (broadcast) by deg."""
    deg = np.asarray(deg, float); axis = np.broadcast_to(axis, deg.shape + (3,)); a = np.radians(deg)[..., None, None]
    x, y, z = axis[..., 0], axis[..., 1], axis[..., 2]; o = np.zeros_like(x)
    K = np.stack([np.stack([o, -z, y], -1), np.stack([z, o, -x], -1), np.stack([-y, x, o], -1)], -2)
    return np.eye(3) + np.sin(a) * K + (1 - np.cos(a)) * (K @ K)


def rpy(v):
    v = np.asarray(v, float)
    return turn(UP, v[..., 2]) @ turn(LEFT, v[..., 1]) @ turn(FWD, v[..., 0])


def quat(R):
    """Matrices to quaternions (w, x, y, z), kept on one side along the first axis."""
    m = R; t = np.stack([1 + m[..., 0, 0] + m[..., 1, 1] + m[..., 2, 2], 1 + m[..., 0, 0] - m[..., 1, 1] - m[..., 2, 2],
                         1 - m[..., 0, 0] + m[..., 1, 1] - m[..., 2, 2], 1 - m[..., 0, 0] - m[..., 1, 1] + m[..., 2, 2]], -1)
    a, b, c = m[..., 2, 1] - m[..., 1, 2], m[..., 0, 2] - m[..., 2, 0], m[..., 1, 0] - m[..., 0, 1]
    d, e, f = m[..., 0, 1] + m[..., 1, 0], m[..., 0, 2] + m[..., 2, 0], m[..., 1, 2] + m[..., 2, 1]
    all4 = np.stack([np.stack([t[..., 0], a, b, c], -1), np.stack([a, t[..., 1], d, e], -1), np.stack([b, d, t[..., 2], f], -1), np.stack([c, e, f, t[..., 3]], -1)], -2)
    i = t.argmax(-1); q = unit(np.take_along_axis(all4, i[..., None, None], -2)[..., 0, :])
    for k in range(1, len(q)): q[k] *= np.where(dot(q[k], q[k - 1]) < 0, -1, 1)[..., None]
    return q


def log(R):
    q = quat(R); q = q * np.where(q[..., :1] < 0, -1, 1); s = np.linalg.norm(q[..., 1:], axis=-1)
    return unit(q[..., 1:]), np.degrees(2 * np.arctan2(s, q[..., 0]))


def part(A, B, k):
    """The turn from A to B, only k of the way."""
    ax, d = log(tr(A) @ B); return A @ turn(ax, d * k)


def frame(d, n):
    d = unit(d); n = unit(n - dot(n, d)[..., None] * d); return np.stack([d, n, np.cross(d, n)], -1)


def twist(R, axis):
    """How far R turns about axis (degrees, unwrapped along time)."""
    q = quat(R); a = np.degrees(np.unwrap(2 * np.arctan2(dot(q[..., 1:], axis), q[..., 0]))); return a - 360 * np.round(a.mean() / 360)


ease = lambda x: (lambda c: c * c * c * (c * (c * 6 - 15) + 10))(np.clip(x, 0, 1))
ramp = lambda x, a, b: ease((np.asarray(x) - a) / (b - a))
soft_min = lambda a, b, r=.006: .5 * (a + b - np.sqrt((a - b) ** 2 + r * r))


# ================================================================ one clip: curves over time
FINGERS = ('thumb', 'index', 'middle', 'ring', 'pinky')
# Each finger: knuckle, middle joint, tip, spread. Thumb: across the palm, middle, tip, away from the palm.
HANDS = {'relax': [(6, 10, 14, 4), (16, 22, 12, 2), (22, 27, 15, 0), (27, 32, 17, -1), (31, 34, 18, -3)],
         'soft': [(2, 6, 6, 6), (6, 12, 7, 3), (8, 15, 8, 0), (11, 18, 10, -2), (15, 22, 12, -5)],
         'open': [(-6, 0, 0, 12), (-3, 4, 3, 6), (-3, 4, 3, 1), (-1, 6, 3, -4), (0, 8, 4, -9)],
         'flat': [(0, 4, 2, 2), (1, 5, 3, 1), (0, 5, 3, 0), (1, 5, 3, 0), (2, 6, 4, -1)],
         'grip': [(34, 30, 24, 0), (52, 68, 36, 0), (56, 74, 38, 0), (60, 76, 38, 0), (62, 76, 36, 0)],
         'fist': [(40, 40, 38, 0), (72, 92, 50, 0), (76, 94, 50, 0), (78, 94, 50, 0), (80, 90, 48, 0)],
         'cup': [(26, 14, 10, 6), (34, 42, 24, 2), (36, 44, 24, 0), (38, 46, 24, -1), (42, 46, 24, -2)],
         'pinch': [(30, 22, 24, 4), (48, 42, 24, 0), (46, 44, 26, 0), (44, 46, 26, 0), (46, 48, 26, 0)],
         'vee': [(44, 44, 34, 0), (-2, 2, 2, 13), (-1, 2, 2, -9), (72, 88, 46, 0), (76, 88, 46, 0)],
         'phone': [(24, 18, 12, 10), (26, 40, 22, 3), (30, 46, 24, 0), (34, 48, 24, -1), (38, 48, 24, -3)],
         'hip': [(-4, 6, 6, 26), (18, 14, 8, 4), (22, 18, 9, 0), (26, 22, 10, -2), (30, 26, 12, -5)]}
HANDS = {k: np.array(v, float).ravel() for k, v in HANDS.items()}


class Clip:
    def __init__(s, name, sec=None, loop=True, bars=0, n=0):
        s.name, s.loop, s.sec = name, loop, bars * BAR if bars else sec; s.n = n or (bars * 44 if bars else round(sec * FPS))
        m = s.n if loop else s.n + 1; s.t = np.arange(m) * s.sec / s.n; s.m = m; z3 = lambda *a: np.tile(V(*a), (m, 1))
        s.pel, s.hips, s.chest, s.head, s.shrug, s.slide = z3(0, 0, 0), z3(0, 0, 0), z3(0, 0, 0), z3(0, 0, 0), np.zeros((m, 2)), 0.
        s.L, s.R, s.fl, s.fr, s.hl, s.hr = s.swing(2, 9, 16, 14), s.swing(1, 9, 18, 16), {}, {}, s.hand('relax'), s.hand('relax'); s.props, s.held, s.tips, s.beats, s.keep = [], [], [], {}, None; s.bend = (.30, .66); s.floor = True

    def k(s, *keys, flow=.35, beat=0):
        """A smooth curve through (time, value) keys. flow 0: eases in and out at each turn; 1: runs through the keys."""
        T = np.array([k[0] for k in keys], float) * (beat or 1); Y = np.array([np.atleast_1d(np.asarray(k[1], float)) for k in keys]); one = np.ndim(keys[0][1]) == 0
        if len(T) == 1: r = np.tile(Y[0], (s.m, 1)); return r[:, 0] if one else r
        if s.loop: T = np.concatenate([T[-2:] - s.sec, T, T[:2] + s.sec]) if len(T) > 2 else np.concatenate([T - s.sec, T, T + s.sec]); Y = np.concatenate([Y[-2:], Y, Y[:2]])
        h = np.diff(T)[:, None]; d = np.diff(Y, axis=0) / h; M = np.zeros_like(Y); a, b, ha, hb = d[:-1], d[1:], h[:-1], h[1:]
        run = (a * hb + b * ha) / (ha + hb); w1, w2 = 2 * hb + ha, hb + 2 * ha; same = a * b > 0
        with np.errstate(divide='ignore', invalid='ignore'): stop = np.where(same, (w1 + w2) / (w1 / np.where(same, a, 1) + w2 / np.where(same, b, 1)), 0)
        M[1:-1] = stop * (1 - flow) + run * flow; i = np.clip(np.searchsorted(T, s.t, 'right') - 1, 0, len(T) - 2); H = h[i]; u = np.clip((s.t[:, None] - T[i][:, None]) / H, 0, 1)
        r = Y[i] * (1 + 2 * u) * (1 - u) ** 2 + M[i] * H * u * (1 - u) ** 2 + Y[i + 1] * u * u * (3 - 2 * u) + M[i + 1] * H * u * u * (u - 1)
        return r[:, 0] if one else r

    def sin(s, amp, cyc=1, ph=0.):
        """cyc whole swings in the clip; ph 0..1 delays the first one."""
        w = np.sin(2 * math.pi * (cyc * s.t / s.sec - ph)); return w[:, None] * V(*amp) if np.ndim(amp) else w * amp

    def drift(s, seed, amp, lo=1, hi=4):
        """Never quite still: slow sway made of a few whole swings."""
        g = np.random.default_rng(seed); amp = np.atleast_1d(np.asarray(amp, float)); r = np.zeros((s.m, len(amp)))
        for c in range(lo, hi + 1): r += np.sin(2 * math.pi * (c * s.t / s.sec)[:, None] + g.uniform(0, 6.283, len(amp))) * g.uniform(.6, 1, len(amp)) / (c - lo + 1.4)
        r = r * amp / 1.5; r = r if s.loop else r * (ramp(s.t, 0, .5) * 1)[:, None]; return r if r.shape[1] > 1 else r[:, 0]

    def _filter(s, x, H):
        x = np.asarray(x, float); p = 0 if s.loop else s.m; y = np.concatenate([np.repeat(x[:1], p, 0), x, np.repeat(x[-1:], p, 0)]) if p else x
        w = 2 * math.pi * np.fft.rfftfreq(len(y), s.sec / s.n); h = H(w); h = h if x.ndim == 1 else h[:, None]
        if p: base = np.linspace(0, 1, len(y)); base = np.multiply.outer(1 - base, y[0]) + np.multiply.outer(base, y[-1]); r = np.fft.irfft(np.fft.rfft(y - base, axis=0) * h, len(y), axis=0) + base; return r[p:p + s.m]
        return np.fft.irfft(np.fft.rfft(y, axis=0) * h, len(y), axis=0)

    def late(s, x, sec): return s._filter(x, lambda w: np.exp(-1j * w * sec))
    def soft(s, x, sec): return s._filter(x, lambda w: np.exp(-(w * sec) ** 2 / 2))
    def spring(s, x, hz=2.2, z=.45): return s._filter(x, lambda w: (lambda o: o * o / (o * o - w * w + 2j * z * o * w))(2 * math.pi * hz))
    def speed(s, x): return s._filter(x, lambda w: 1j * w * np.exp(-(w * .02) ** 2 / 2))

    def hand(s, *keys):
        """Finger shapes over time: one name, or (time, name) keys."""
        return np.tile(HANDS[keys[0]], (s.m, 1)) if isinstance(keys[0], str) else s.k(*[(t, HANDS[n] if isinstance(n, str) else n) for t, n in keys], flow=0)

    def foot(s, *plants, lift=.07, heel=0., pitch=26, beat=0, lean=0.):
        """A foot that stands at (t0, t1, f, l, toe-out turn) and steps between them. heel: raise it while standing (degrees)."""
        P = [(a * (beat or 1), b * (beat or 1), V(f, l, 0, y)) for a, b, f, l, y in plants]; pos = np.zeros((s.m, 4)); pt = np.zeros(s.m); t = s.t; ph = np.full(s.m, -1.)
        if s.loop: Q = P + [(P[0][0] + s.sec, P[0][1] + s.sec, P[0][2])]; t = np.where(t < P[0][0], t + s.sec, t)
        else: Q = P
        for i, (a, b, v) in enumerate(Q):
            pos[(t >= a) & (t <= b)] = v
            if i + 1 < len(Q):
                c, w = Q[i + 1][0], Q[i + 1][2]; on = (t > b) & (t < c); x = (t[on] - b) / max(c - b, 1e-6); e = ease(x)
                h = lift[i % len(lift)] if np.ndim(lift) else lift; pos[on] = v + (w - v) * e[:, None]; pos[on, 2] += h * np.sin(math.pi * np.clip(x, 0, 1)) ** 1.5; ph[on] = x
                pt[on] += (pitch[i % len(pitch)] if np.ndim(pitch) else pitch) * np.sin(math.pi * x ** .7) * (1 - x * .8)
        return {'ball': pos[:, :3], 'yaw': pos[:, 3], 'pitch': s.soft(pt, .025) + heel, 'roll': np.zeros(s.m) + lean, 'swing': ph}

    def grip(s, q, *what): s.held.append((q, what)) # a stand-in prop for the pictures; not exported

    # ---- arms: three ways to say where a hand is
    def swing(s, fwd, out, elbow, inward=0, wrist=(0, 0), roll=0, drag=0.):
        """Hanging or thrown from the shoulder: upper arm forward / out, elbow bend, forearm turned in; wrist (curl, sideways), palm roll."""
        f = lambda x: np.zeros(s.m) + x; return dict(kind='swing', fwd=f(fwd), out=f(out), el=f(elbow), inw=f(inward), wr=np.zeros((s.m, 2)) + np.asarray(wrist, float), roll=f(roll), drag=drag)

    def reach(s, pos, fingers, palm, pole=(-.4, .6, -.7), on='chest', aim=None):
        """The palm goes to pos, fingers and palm point these ways. on / aim: 'chest', 'hips', 'head' or 'world'."""
        g = lambda x: np.zeros((s.m, 3)) + np.asarray(x, float); return dict(kind='reach', pos=g(pos), F=g(fingers), N=g(palm), pole=g(pole), on=on, aim=aim or on)

    def loose(s, pos, pole=(-.4, .6, -.7), wrist=(0, 0), roll=0, on='chest', drag=0.):
        """The wrist goes to pos and the hand just follows the forearm."""
        r = s.reach(pos, FWD, UP, pole, on); r.update(kind='loose', wr=np.zeros((s.m, 2)) + np.asarray(wrist, float), roll=np.zeros(s.m) + roll, drag=drag); return r


# ================================================================ the rig, in (f, l, u)
class Rig:
    def __init__(s, names, parent, head, tail, rot):
        s.names, s.parent, s.h, s.tail, s.R = names, parent, head, tail, rot; s.i = {n: k for k, n in enumerate(names)}; i, h = s.i, s.h; s.fd = {}
        s.palm, s.pn, s.hd, s.fx = {}, {}, {}, {}
        for q, sg in (('l', 1), ('r', -1)):
            w, a, b, m = (h[i[f'{n}_{q}']] for n in ('hand', 'index_01', 'pinky_01', 'middle_01'))
            s.pn[q] = n = unit(np.cross(b - w, a - w)) * sg; s.hd[q] = d = unit(m - w); s.palm[q] = w + (m - w) * .82 + n * .022
            for f in FINGERS:
                for j in (1, 2, 3):
                    k = i[f'{f}_0{j}_{q}']; v = unit(tail[k] - head[k]); s.fd[k] = v; to = n if f != 'thumb' else unit(unit(b - h[k]) * .62 + n * .55); s.fx[k] = unit(np.cross(v, to))
        s.len = lambda a, b: float(np.linalg.norm(h[i[b]] - h[i[a]]))

    def solve(s, c, tune=0):
        """Clip curves to world turns D[bone] and joint places H[bone], plus notes for the checks."""
        i, h, m = s.i, s.h, c.m; B = len(s.names); D = np.tile(np.eye(3), (m, B, 1, 1)); H = np.tile(h, (m, 1, 1)); note = {}

        def put(b, R): k = i[b] if isinstance(b, str) else b; p = s.parent[k]; H[:, k] = H[:, p] + app(D[:, p], h[k] - h[p]); D[:, k] = R
        # feet first, so the hips can sit where both legs reach
        ankles, fd = {}, {}
        for q, F in (('l', c.fl), ('r', c.fr)):
            a0, b0 = h[i['foot_' + q]], h[i['ball_' + q]]; heel0 = V(a0[0] - .042, a0[1], 0.)
            if 'ankle' in F: D_f = F['mat'] if 'mat' in F else rpy(F['turn']); ankles[q] = F['ankle']; fd[q] = (D_f, D_f @ turn(LEFT, F['toe']), F['knee']); continue
            flat = turn(UP, F['yaw']) @ turn(FWD, F['roll']); D_f = flat @ turn(LEFT, F['pitch']); up = F['ball'][:, 2]; b = F['ball'] + UP * b0[2]
            down = F['pitch'] < 0; b = np.where(down[:, None], b + app(flat, heel0 - b0) - app(D_f, heel0 - b0), b); ankles[q] = b + app(D_f, a0 - b0)
            air = np.where(down, 1, np.clip(up / .05, 0, 1) * .75); fd[q] = (D_f, flat @ turn(LEFT, F['pitch'] * air), F.get('knee', None))
        D[:, i['Root']] = np.eye(3); P = rpy(c.hips); pel = h[i['pelvis']] + c.pel
        if c.floor:
            for q in 'lr':
                L = s.len('thigh_' + q, 'calf_' + q), s.len('calf_' + q, 'foot_' + q); top = math.sqrt(L[0] ** 2 + L[1] ** 2 + 2 * L[0] * L[1] * math.cos(math.radians(7)))
                off = app(P, h[i['thigh_' + q]] - h[i['pelvis']]); hip = pel + off; g = ankles[q] - hip; side = np.hypot(g[:, 0], g[:, 1]); lim = ankles[q][:, 2] + np.sqrt(np.maximum(top ** 2 - side ** 2, .01)) - off[:, 2]
                pel = np.concatenate([pel[:, :2], soft_min(pel[:, 2], lim)[:, None]], 1)
        put('pelvis', P); H[:, i['pelvis']] = pel; C = rpy(c.chest); hd = rpy(c.head)
        # long way round when the body spins: part() always takes the short way, which is what a spine wants
        put('spine_01', part(P, C, c.bend[0])); put('spine_02', part(P, C, c.bend[1])); put('spine_03', C); put('neck_01', part(C, hd, .45)); put('head', hd)
        for q in 'lr':
            hip, a = 'thigh_' + q, ankles[q]; put(hip, P); S0 = H[:, i[hip]]; L1, L2 = s.len(hip, 'calf_' + q), s.len('calf_' + q, 'foot_' + q); D_f, D_t, kn = fd[q]
            kn = unit(D_f[:, :, 0] * V(1, 1, 0) + P[:, :, 0] * .5 + P[:, :, 1] * (.10 if q == 'l' else -.10)) if kn is None else kn
            u1, u2, flex, miss = s.two(S0, a, L1, L2, kn, 3, 1.); note['knee_' + q], note['leg_' + q] = flex, miss
            r1, r2 = unit(h[i['calf_' + q]] - h[i[hip]]), unit(h[i['foot_' + q]] - h[i['calf_' + q]]); n0 = unit(np.cross(r1, r2)); n = unit(np.cross(unit(kn), unit(a - S0)))
            D[:, i[hip]] = frame(u1, n) @ frame(r1, n0).T; put('calf_' + q, frame(u2, n) @ frame(r2, n0).T); put('foot_' + q, D_f); put('ball_' + q, D_t)
        space = {'world': (np.tile(np.eye(3), (m, 1, 1)), np.zeros((m, 3)), V(0, 0, 0)), 'chest': (C, H[:, i['spine_03']], h[i['spine_03']]), 'hips': (P, H[:, i['pelvis']], h[i['pelvis']]), 'head': (hd, H[:, i['head']], h[i['head']])}
        for q, A, sh, fg, sg in (('l', c.L, c.shrug[:, 0], c.hl, 1), ('r', c.R, c.shrug[:, 1], c.hr, -1)): s.arm(q, A, sh, fg, sg, c, put, D, H, C, space, note)
        if c.tips and tune < 6: # drumsticks: nudge the hand until the tip lands on the skin at every hit
            for q, (h_, near) in c.beats.items():
                hits = [x for x in c.tips if x[0] == q]; R = D[:, i['hand_' + q]]; tip = note['palm_' + q] + s.stick(R, q); e = np.array([at - tip[int(round(t / c.sec * c.n)) % m] for _, t, at in hits]); A = c.L if q == 'l' else c.R; A['pos'] = A['pos'] + (1 - np.minimum(h_, 1))[:, None] * e[near]
            return s.solve(c, tune + 1)
        return D, H, note

    def stick(s, R, q):
        """From the palm to the tip of a drumstick held in the fist, for hand turns R."""
        F, N = R @ s.hd[q], R @ s.pn[q]; T = np.cross(F, N) * (1 if q == 'r' else -1); a = math.radians(STICK); return N * .012 + GRIP * (math.cos(a) * T + math.sin(a) * F)

    def two(s, S0, W, L1, L2, pole, least=8, firm=.97):
        g = W - S0; d = np.linalg.norm(g, axis=-1); a = unit(g); top = math.sqrt(L1 * L1 + L2 * L2 + 2 * L1 * L2 * math.cos(math.radians(least))); d0 = top * firm
        e = np.where(d > d0, d0 + (top - d0) * (1 - np.exp(-(np.maximum(d, d0) - d0) / (top - d0 + 1e-6))), d); e = np.maximum(e, abs(L1 - L2) + .02)
        x = (L1 * L1 - L2 * L2 + e * e) / (2 * e); y = np.sqrt(np.maximum(L1 * L1 - x * x, 0)); p = unit(pole - dot(pole, a)[..., None] * a)
        u1 = a * x[..., None] + p * y[..., None]; u2 = a * (e - x)[..., None] - p * y[..., None]; return unit(u1), unit(u2), np.degrees(np.arccos(np.clip(dot(unit(u1), unit(u2)), -1, 1))), d - e

    def arm(s, q, A, shrug, fg, sg, c, put, D, H, C, space, note):
        i, h, m = s.i, s.h, c.m; up, lo, ha, cl = (f'{n}_{q}' for n in ('upperarm', 'lowerarm', 'hand', 'clavicle')); L1, L2 = s.len(up, lo), s.len(lo, ha); mir = V(1, sg, 1)
        r1, r2 = unit(h[i[lo]] - h[i[up]]), unit(h[i[ha]] - h[i[lo]]); n0 = unit(np.cross(r1, r2)); hd, pn = s.hd[q], s.pn[q]; HF = frame(hd, pn); lift = np.zeros(m); fore = np.zeros(m)
        for _ in range(3):
            put(cl, C @ turn(FWD, sg * (lift + shrug)) @ turn(UP, -sg * fore)); put(up, C); S0 = H[:, i[up]]
            if A['kind'] == 'swing':
                T = turn(LEFT, -A['fwd']) @ turn(FWD, A['out']); d1 = app(T, -UP); b = app(T @ turn(UP, -A['inw']), FWD); e = np.radians(A['el'])[:, None]; d2 = d1 * np.cos(e) + b * np.sin(e)
                u1, u2 = app(C, d1 * mir), app(C, d2 * mir); pole = app(C, -b * mir); W = S0 + u1 * L1 + u2 * L2; flex, miss = A['el'], np.zeros(m); n = unit(np.cross(pole, unit(W - S0)))
            else:
                R0, o, o0 = space[A['on']]; P = o + app(R0, A['pos'] - o0); pole = app(C, A['pole'] * mir)
                if A['kind'] == 'reach': Rh = frame(app(space[A['aim']][0], A['F']), app(space[A['aim']][0], A['N'])) @ HF.T; W = P - app(Rh, s.palm[q] - h[i[ha]])
                else: W = P
                u1, u2, flex, miss = s.two(S0, W, L1, L2, pole); n = unit(np.cross(pole, unit(W - S0)))
            loc = app(tr(C), u1) * mir; el = np.degrees(np.arcsin(np.clip(loc[:, 2], -1, 1))); lift = np.interp(el, [-90, -48, 0, 45, 90], [-4, 0, 7, 17, 25]); fore = np.interp(loc[:, 0], [-.8, 0, .5, 1], [-12, 0, 6, 15]) + np.maximum(-loc[:, 1], 0) * 14
        if A['kind'] != 'reach' and A['drag']: # the hand trails behind a fast wrist
            v = c.speed(W); v = v - dot(v, u2)[:, None] * u2
        Fu, Fl = frame(u1, n) @ frame(r1, n0).T, frame(u2, n) @ frame(r2, n0).T
        t = twist(tr(D[:, i[cl]]) @ Fu, r1); D[:, i[up]] = Fu @ turn(r1, -.4 * t); put(lo, Fl)
        if A['kind'] != 'reach':
            Rh = Fl @ turn(r2, sg * A['roll']) @ turn(unit(np.cross(hd, pn)), A['wr'][:, 0]) @ turn(pn, sg * A['wr'][:, 1])
            if A['drag']: f = app(Rh, hd); g = -v * A['drag']; ax = np.cross(f, g); k = np.linalg.norm(ax, axis=-1); Rh = turn(unit(ax), np.degrees(np.arctan(k) * .8)) @ Rh
        a = np.degrees(np.arccos(np.clip(dot(app(Rh, hd), u2), -1, 1))); over = np.maximum(a - 60, 0); give = over - 12 * (1 - np.exp(-over / 12)); Rh = turn(unit(np.cross(app(Rh, hd), u2)), give) @ Rh
        tw = twist(tr(Fl) @ Rh, r2); D[:, i[lo]] = Fl @ turn(r2, .5 * tw); put(ha, Rh); note['elbow_' + q], note['arm_' + q] = flex, miss
        note['wrist_' + q] = np.degrees(np.arccos(np.clip(dot(app(Rh, hd), u2), -1, 1))); note['twist_' + q] = tw; note['up_' + q] = t; note['palm_' + q] = H[:, i[ha]] + app(Rh, s.palm[q] - h[i[ha]])
        for j, f in enumerate(FINGERS):
            v = fg[:, j * 4:j * 4 + 4]; K = [i[f'{f}_0{x}_{q}'] for x in (1, 2, 3)]; R0 = Rh @ turn(pn, -sg * v[:, 3]) if f != 'thumb' else Rh @ turn(unit(np.cross(s.fd[K[0]], hd)), -v[:, 3])
            for x, k in enumerate(K): R0 = R0 @ turn(s.fx[k], v[:, x]); put(k, R0)

    def local(s, D, H):
        """World turns to what a pose bone wants: its own rotation, and the pelvis move."""
        P = D[:, np.maximum(s.parent, 0)].copy(); P[:, 0] = np.eye(3); Q = np.einsum('bji,nbkj,nbkl,blm->nbim', s.R, P, D, s.R); k = s.i['pelvis']; return quat(Q), app(s.R[k].T, H[:, k] - s.h[k])


# ================================================================ Blender: the body, the pictures, the file
class Body:
    def __init__(s):
        import bpy
        from bl_ext.user_default.mpfb.services.humanservice import HumanService
        from bl_ext.user_default.mpfb.services.targetservice import TargetService
        from bl_ext.user_default.mpfb.services.locationservice import LocationService
        for o in list(bpy.data.objects): bpy.data.objects.remove(o)
        human = HumanService.create_human(macro_detail_dict=TargetService.get_default_macro_info_dict(), feet_on_ground=True); s.arm = a = HumanService.add_builtin_rig(human, 'game_engine')
        s.obj = o = HumanService.add_mhclo_asset(os.path.join(LocationService.get_user_data(), 'proxymeshes/male1591/male1591.proxy'), human, asset_type='Proxymeshes', subdiv_levels=0, material_type='NONE'); bpy.data.objects.remove(human)
        C = np.array([[0, -1, 0], [1, 0, 0], [0, 0, 1.]]); bones = list(a.data.bones); ix = {b.name: k for k, b in enumerate(bones)}; s.C = C
        s.rig = Rig([b.name for b in bones], np.array([ix[b.parent.name] if b.parent else -1 for b in bones]), np.array([C @ np.array(b.head_local) for b in bones]), np.array([C @ np.array(b.tail_local) for b in bones]), np.array([C @ np.array(b.matrix_local.to_3x3()) for b in bones]))
        assert all(p < k for k, p in enumerate(s.rig.parent)); g2b = {g.index: ix.get(g.name, -1) for g in o.vertex_groups}; n = len(o.data.vertices); W = np.zeros((n, len(bones)))
        for v in o.data.vertices:
            for g in v.groups:
                if g2b[g.group] >= 0: W[v.index, g2b[g.group]] = g.weight
        W[W < np.sort(W, 1)[:, -4][:, None]] = 0; s.W = W / W.sum(1, keepdims=True); s.v = np.array([C @ np.array(v.co) for v in o.data.vertices]); o.data.calc_loop_triangles(); s.tri = np.array([t.vertices for t in o.data.loop_triangles]); s.main = s.W.argmax(1)
        N = s.rig.names; grp = lambda f: np.array([f(N[b]) for b in s.main]); fingers = lambda b, q: b.endswith('_' + q) and (b[:-5] in FINGERS or b == 'hand_' + q)
        s.g = {**{'hand_' + q: grp(lambda b: fingers(b, q)) for q in 'lr'}, **{'foot_' + q: grp(lambda b: b in ('foot_' + q, 'ball_' + q)) for q in 'lr'}, **{'arm_' + q: grp(lambda b: fingers(b, q) or b in ('lowerarm_' + q, 'upperarm_' + q)) for q in 'lr'}}
        s.g['trunk'] = ~(s.g['arm_l'] | s.g['arm_r']); s.g['seat'] = grp(lambda b: b in ('pelvis', 'thigh_l', 'thigh_r'))

    def skin(s, D, H, pick=None):
        """Place the body's points for some frames."""
        v, W = (s.v, s.W) if pick is None else (s.v[pick], s.W[pick]); T = H - app(D, s.rig.h); return np.einsum('vb,nbij,vj->nvi', W, D, v, optimize=True) + np.einsum('vb,nbi->nvi', W, T, optimize=True)


def rod(a, b, r, n=10):
    d = unit(b - a); x = unit(np.cross(d, V(.3, .5, .8))); y = np.cross(d, x); k = np.arange(n) * 2 * math.pi / n; ring = np.cos(k)[:, None] * x + np.sin(k)[:, None] * y
    v = np.concatenate([a + ring * r, b + ring * r]); j = (np.arange(n) + 1) % n; i = np.arange(n); return v, np.concatenate([np.stack([i, j, j + n], 1), np.stack([i, j + n, i + n], 1), [[0, k + 1, k] for k in range(1, n - 1)], [[n, n + k, n + k + 1] for k in range(1, n - 1)]])


def box(lo, hi):
    a, b = np.array(lo, float), np.array(hi, float); v = np.array([[(a, b)[x >> 2 & 1][0], (a, b)[x >> 1 & 1][1], (a, b)[x & 1][2]] for x in range(8)])
    return v, np.array([[0, 1, 3], [0, 3, 2], [4, 6, 7], [4, 7, 5], [0, 4, 5], [0, 5, 1], [2, 3, 7], [2, 7, 6], [0, 2, 6], [0, 6, 4], [1, 5, 7], [1, 7, 3]])


def in_hand(r, D, o, q, kind, a=.07, b=.07, rad=.016):
    """Stand-in props, placed the way the game should place them: F fingers, N out of the palm, T towards the thumb."""
    R = D[r.i['hand_' + q]]; F, N = R @ r.hd[q], R @ r.pn[q]; T = np.cross(F, N) * (1 if q == 'r' else -1); M = np.stack([F, N, T], -1)
    if kind == 'rod': return rod(o + N * rad - T * a, o + N * rad + T * b, rad)
    if kind == 'stick': S = math.cos(math.radians(STICK)) * T + math.sin(math.radians(STICK)) * F; return rod(o + N * .012 - S * .08, o + N * .012 + S * GRIP, .010)
    if kind == 'kettle': (v, t), (w, k) = box((-.075, .05, -.085), (.075, .20, .085)), rod(V(0, .11, .08), V(0, .07, .17), .014); return np.concatenate([v, w]) @ M.T + o, np.concatenate([t, k + 8])
    lo, hi = {'slab': ((-.07, .004, -.10), (.09, .013, .10)), 'phone': ((-.01, .010, -.035), (.13, .019, .035))}[kind]; v, t = box(lo, hi); return v @ M.T + o, t


def sheet(body, c, path, D, H, note, frames=8, views=(125, 180), px=1280, zoom=None, width=None):
    """A strip of pictures: each row one view, each column one moment. zoom: (bone, size in metres) for a close look."""
    import bpy
    sc = bpy.data.scenes.new('sheet'); at = frames if isinstance(frames, (list, tuple)) else [int(k * c.n / frames) for k in range(frames)]; W = width or 1.12; Ht = 2.3
    if zoom: W = Ht = zoom[1]
    cols = len(at); draw = []; C = body.C
    col = np.full((len(body.v), 3), (.72, .66, .56)); g = body.g; col[g['arm_l']] = (.30, .42, .78); col[g['arm_r']] = (.80, .30, .24); col[g['hand_l'] | g['hand_r']] = (.70, .47, .34)
    N = np.array(body.rig.names)[body.main]; col[(N == 'head') | (N == 'neck_01')] = (.70, .47, .34); col[np.char.endswith(N, 'h_l') & np.char.startswith(N, 'thigh') | (N == 'calf_l')] = (.36, .42, .62); col[(N == 'thigh_r') | (N == 'calf_r')] = (.62, .36, .32); col[g['foot_l'] | g['foot_r']] = (.25, .2, .18)
    skins = body.skin(D[at], H[at])
    if not zoom: Ht = max(1.2, skins[:, :, 2].max() + .17); W = width or max(.62, .06 + 2 * max(np.abs(app(turn(UP, np.array(v - 90.)), skins)[:, :, 1]).max() for v in views))
    for r, yaw in enumerate(views):
        for k, f in enumerate(at):
            R = turn(UP, np.array(yaw - 90.)); mid = H[f, body.rig.i[zoom[0]]] if zoom else V(0, 0, 0); shift = V(0, (k - (cols - 1) / 2) * W, -r * Ht); go = lambda v: app(R, v - mid) @ C + app(C.T, V(0, 0, shift[2])) + V(shift[1], 0, 0)
            hide = zoom[0][-1] if zoom and zoom[0].startswith('hand') else None; tri = body.tri[g['arm_' + hide][body.tri].all(1) | (g['hand_l'] | g['hand_r'])[body.tri].all(1)] if hide else body.tri
            draw.append((go(skins[k]), tri, col))
            extra = [p(f, D, H) if callable(p) else p for p in c.props] + [in_hand(body.rig, D[f], note['palm_' + q][f], q, *w) for q, w in c.held] + ([] if zoom else [box((-.3, -.3, -.012), (.42, .3, -.004))])
            for v, t in extra: draw.append((go(v), t, np.tile((.45, .44, .42), (len(v), 1))))
    for v, t, cc in draw:
        me = bpy.data.meshes.new('f'); me.from_pydata(v.tolist(), [], np.asarray(t).tolist()); me.polygons.foreach_set('use_smooth', [len(v) > 100] * len(me.polygons)); a = me.color_attributes.new('Col', 'FLOAT_COLOR', 'POINT'); a.data.foreach_set('color', np.concatenate([cc, np.ones((len(cc), 1))], 1).ravel()); o = bpy.data.objects.new('f', me); sc.collection.objects.link(o)
    cam = bpy.data.cameras.new('c'); cam.type = 'ORTHO'; w, ht = cols * W, len(views) * Ht; cam.ortho_scale = max(w, ht); co = bpy.data.objects.new('c', cam); co.location = (0, -12, (Ht / 2 - .07 if not zoom else 0) - (len(views) - 1) * Ht / 2 + .84); co.rotation_euler = (math.radians(86), 0, 0); sc.collection.objects.link(co); sc.camera = co
    if zoom: co.location.z = -(len(views) - 1) * Ht / 2 + .84
    sc.render.engine = 'BLENDER_WORKBENCH'; sh = sc.display.shading; sh.light = 'STUDIO'; sh.color_type = 'VERTEX'; sh.show_cavity = True; sh.cavity_type = 'BOTH'; sh.show_shadows = True; sh.shadow_intensity = .35; sc.display.render_aa = '8'; sh.background_type = 'VIEWPORT'; sh.background_color = (.80, .80, .82)
    sc.render.resolution_x = px; sc.render.resolution_y = int(px * ht / w); sc.render.filepath = path; sc.view_settings.view_transform = 'Standard'; bpy.ops.render.render(write_still=True, scene=sc.name); bpy.data.scenes.remove(sc); print('saved', path, 'frames', at)


T_all = lambda b: np.where(b.g['trunk'])[0]


def check(body, c, D, H, note):
    if c.pel[:, 2].mean() < -.2: P = body.skin(D, H, body.g['seat']); P = P[:, :, 2] + 9 * (P[:, :, 0] > .12); print(f'   seat touches at {P.min(1).mean():.3f} m')
    """What the eye misses: sliding feet, locked joints, hands in the body, jumps, balance."""
    r, i, dt = body.rig, body.rig.i, c.sec / c.n; say = []; m = c.m; bad = lambda t: say.append('!! ' + t); nxt = lambda x: np.concatenate([x[1:], x[:1]]) if c.loop else x[1:]; prv = lambda x: x if c.loop else x[:-1]
    say.append('knee min %.0f/%.0f  elbow min %.0f/%.0f  wrist max %.0f/%.0f  forearm twist %.0f..%.0f / %.0f..%.0f' % (note['knee_l'].min(), note['knee_r'].min(), note['elbow_l'].min(), note['elbow_r'].min(), note['wrist_l'].max(), note['wrist_r'].max(), note['twist_l'].min(), note['twist_l'].max(), note['twist_r'].min(), note['twist_r'].max()))
    for q in 'lr':
        if note['arm_' + q].max() > .012: bad(f'arm_{q} falls {note["arm_" + q].max() * 100:.1f} cm short at frame {note["arm_" + q].argmax()}')
        if note['leg_' + q].max() > .006: bad(f'leg_{q} falls {note["leg_" + q].max() * 100:.1f} cm short at frame {note["leg_" + q].argmax()}')
        if note['wrist_' + q].max() > 68: bad(f'wrist_{q} bent {note["wrist_" + q].max():.0f} at frame {note["wrist_" + q].argmax()}')
        if np.abs(note['twist_' + q]).max() > 125: bad(f'forearm_{q} twist {np.abs(note["twist_" + q]).max():.0f} at frame {np.abs(note["twist_" + q]).argmax()}')
        P = body.skin(D, H, body.g['foot_' + q]); low = P[:, :, 2].min(1); say.append(f'foot_{q}: lowest {low.min() * 100:+.1f} cm, highest {low.max() * 100:.1f}'); A, B = prv(P), nxt(P); on = (A[:, :, 2] < .006) & (B[:, :, 2] < .006); step = np.linalg.norm((B - A)[:, :, :2] + V(c.slide * dt, 0), axis=-1); step = np.where(on, step, 0).max(1)
        say[-1] += f', slides at most {step.max() * 1000:.1f} mm a frame, {step.sum() * 100:.1f} cm in all'
        if step.max() > .004: bad(f'foot_{q} slides {step.max() * 1000:.0f} mm at frame {step.argmax()}')
    X = body.skin(D, H); T = np.where(body.g['trunk'])[0]; a, b, d = X[:, body.tri[:, 0]], X[:, body.tri[:, 1]], X[:, body.tri[:, 2]]; fn = np.cross(b - a, d - a); vn = np.zeros_like(X)
    for k in range(3): np.add.at(vn, (slice(None), body.tri[:, k]), fn)
    vn = unit(vn)
    for q in 'lr':
        h = X[:, body.g['hand_' + q]]; near = np.zeros(m)
        for f in range(m): g = h[f][:, None] - X[f, T][None]; e = (g * g).sum(-1); j = e.argmin(1); r2 = np.sqrt(e.min(1)); w = (g[np.arange(len(j)), j] * vn[f, T][j]).sum(-1); near[f] = np.where(r2 < .075, w, r2).min()
        say.append(f'hand_{q} to body: nearest {near.min() * 100:.1f} cm at frame {near.argmin()}')
        if near.min() < 0: bad(f'hand_{q} is inside the body by {-near.min() * 100:.1f} cm at frame {near.argmin()}')
    gap = np.linalg.norm(note['palm_l'] - note['palm_r'], axis=-1); hits = [f for f in range(m) if gap[f] < .02 and gap[f] <= gap[(f + 1) % m] and gap[f] < gap[f - 1]]
    if hits: say.append('palms meet at ' + ', '.join(f'{f * dt:.3f} s ({gap[f] * 1000:.0f} mm)' for f in hits[:6]))
    if c.tips: # where the sticks land, and whether hands stay clear of the drum
        miss = []
        for q, t, at in c.tips: f = int(round(t / dt)) % m; tip = note['palm_' + q][f] + r.stick(D[f, i['hand_' + q]], q); miss.append(f'{q} {t:.2f} s {np.linalg.norm(tip - at) * 100:.1f} cm')
        say.append('stick tips from their mark: ' + ', '.join(miss)); say.append('hands clear of the drum by %.1f cm, body by %.1f cm' % (min(c.keep(X[:, body.g['hand_' + q]]).min() for q in 'lr') * 100, c.keep(X[:, T_all(body)]).min() * 100))
    vel = (nxt(H) - prv(H)) / dt; acc = np.linalg.norm((np.roll(vel, -1, 0) - vel) if c.loop else np.diff(vel, axis=0), axis=-1); f, k = np.unravel_index(acc.argmax(), acc.shape); say.append(f'sharpest change of speed {acc.max():.2f} m/s in one frame: {r.names[k]} at frame {f}')
    if c.loop: say.append(f'seam: change of speed {acc[-1].max():.2f} / {acc[-2].max():.2f} m/s, step {np.abs(vel[-1]).max():.2f} m/s')
    mass = {'pelvis': .14, 'spine_02': .14, 'spine_03': .16, 'head': .08, **{f'{b}_{q}': w for q in 'lr' for b, w in (('upperarm', .027), ('lowerarm', .016), ('hand', .006), ('thigh', .10), ('calf', .047), ('foot', .014))}}; nxt_b = {'thigh': 'calf', 'calf': 'foot', 'upperarm': 'lowerarm', 'lowerarm': 'hand'}
    com = sum(w * (H[:, i[b]] * .57 + H[:, i[nxt_b[b[:-2]] + b[-2:]]] * .43 if b[:-2] in nxt_b else H[:, i[b]] + app(D[:, i[b]], V(.02, 0, .06))) for b, w in mass.items()) / sum(mass.values())
    feet = [(H[:, i['foot_' + q]] + H[:, i['ball_' + q]]) / 2 for q in 'lr']; say.append('balance f %.2f..%.2f (feet %.2f..%.2f)  l %.2f..%.2f (feet %.2f..%.2f)' % (com[:, 0].min(), com[:, 0].max(), min(x[:, 0].min() for x in feet), max(x[:, 0].max() for x in feet), com[:, 1].min(), com[:, 1].max(), feet[1][:, 1].min(), feet[0][:, 1].max()))
    print(f'== {c.name}  {c.sec:.3f} s, {c.n} frames, {"loop" if c.loop else "once"}'); [print('   ' + t) for t in say]


# ================================================================ the clips
CLIPS = {}


def clip(sec=None, **o):
    def deco(fn): CLIPS[fn.__name__] = lambda: (lambda c: (fn(c), c)[1])(Clip(fn.__name__, sec, **o)); return fn
    return deco


def stand(c, wide=.115, fl=0., fr=0., out=8, heel_l=0., heel_r=0.):
    c.fl, c.fr = c.foot((0, c.sec, .139 + fl, wide, out), heel=heel_l), c.foot((0, c.sec, .139 + fr, -wide, -out), heel=heel_r)


def breathe(c, n, amp=1., ph=0.):
    """Ribs and shoulders lift on the breath in; quick in, slow out."""
    b = c.sin(1, n, ph); b = b + .22 * c.sin(1, 2 * n, 2 * ph + .07); c.chest[:, 1] -= .9 * amp * b; c.shrug += (1.3 * amp * c.late(b, .08))[:, None]; c.head[:, 1] += .3 * amp * b; c.pel[:, 2] += .0015 * amp * b; return b


@clip(3.0)
def rest(c): stand(c); c.pel[:, 2] = .01


@clip(3.0)
def shapes(c): # every finger shape, for a close look
    stand(c); k = list(HANDS); c.hl = c.hand(*[(i * .25, n) for i, n in enumerate(k)]); c.hr = c.hl; c.L = c.reach((.30, .30, 1.25), (0, 0, 1), (1, 0, 0)); c.R = c.reach((.30, -.30, 1.25), (0, 0, 1), (0, 1, 0))


# <clips>
B = BAR / 2  # one beat


def look(c, *keys, lag=.12, share=.25, tilt=True):
    """Head turns (time, (tilt, down, left)); the chest follows a little later and less."""
    h = c.k(*keys, flow=0); c.head += h; c.chest[:, 2] += share * c.late(c.soft(h[:, 2], .12), lag); c.chest[:, 1] += share * .4 * c.late(h[:, 1], lag); c.hips[:, 2] += share * .3 * c.late(c.soft(h[:, 2], .2), lag * 2); return h


def lean(c, w, side=.055, roll=3.4):
    """Weight on the left leg (w = 1) or the right (-1): hips over the foot, that hip up, ribs and head answering back."""
    c.pel[:, 1] += side * w; c.hips[:, 0] += roll * w; c.hips[:, 2] += 2.2 * w; c.chest[:, 0] -= .62 * roll * c.late(w, .10); c.head[:, 0] -= .25 * roll * c.late(w, .22); c.shrug += c.late(w, .1)[:, None] * V(-.8, .8)


# ---------------------------------------------------------------- standing about
@clip(6.0)
def idle(c):
    stand(c, .118, fl=.0, fr=-.035, out=9); w = c.soft(c.k((0, 1), (2.1, .92), (3.0, -.95), (5.0, -1), (5.85, 1)), .06); lean(c, w); breathe(c, 2, 1.1)
    c.pel[:, 2] += .012 - .010 * np.exp(-((c.t - 2.55) / .28) ** 2) - .010 * np.exp(-((c.t - 5.42) / .28) ** 2); c.pel[:, 0] += .012 + c.drift(3, .006); c.hips[:, 1] += 2; c.chest[:, 1] += 1.5
    look(c, (0, (1, 3, 8)), (1.1, (0, 2, 9)), (1.55, (2, 5, -13)), (3.2, (1, 4, -11)), (3.7, (-2, 0, 14)), (5.1, (-1, 2, 12)))
    c.head += c.drift(5, (.8, .8, 1.2)); s = c.spring(c.pel[:, 1], 1.1, .4) - c.pel[:, 1]
    c.L = c.swing(4 + 60 * s + c.drift(7, 1.2), 16.5 + 1.5 * w - 90 * s, 17 + c.drift(8, 2.5), 5, wrist=np.stack([6 + c.drift(9, 3), c.drift(10, 2)], 1), roll=4)
    c.R = c.swing(1 - 60 * s + c.drift(11, 1.2), 17 - 1.5 * w + 90 * s, 23 + c.drift(12, 3), 9, wrist=np.stack([9 + c.drift(13, 3), c.drift(14, 2)], 1), roll=8)
    c.hl = c.hand((0, 'relax'), (2.7, HANDS['relax'] * .8 + HANDS['soft'] * .2), (4.2, 'relax')); c.hr = c.hand((0, HANDS['relax'] * 1.12), (3.4, 'relax'), (4.6, HANDS['relax'] * 1.12))


@clip(7.0)
def idle_b(c):
    stand(c, .125, fl=.05, fr=-.02, out=11); w = c.soft(c.k((0, -1), (2.6, -.9), (3.5, .65), (5.4, .7), (6.4, -1)), .08); lean(c, w, .06, 4.2); breathe(c, 2, 1.1, .1)
    c.pel[:, 2] += .012 - .012 * np.exp(-((c.t - 3.1) / .3) ** 2) - .010 * np.exp(-((c.t - 5.95) / .3) ** 2); c.pel[:, 0] += .014; c.hips[:, 1] += 2; c.chest[:, 1] += .5; c.chest[:, 2] -= 5
    look(c, (0, (-3, 2, 14)), (1.7, (-2, 0, 16)), (2.3, (2, 6, -10)), (4.1, (3, 4, -14)), (4.7, (0, -3, 5)), (5.9, (-1, 0, 8))); c.head += c.drift(25, (.8, .9, 1.2))
    c.R = c.reach((.030, -.248, .985) + c.drift(21, (.002, .002, .003)), (.80, .30, -.50), (.05, .97, .20), pole=c.k((0, (-.55, .85, -.1)), (3.4, (-.35, .95, -.1)), (5.6, (-.5, .9, -.1))), on='hips'); c.hr = c.hand('hip')
    s = c.spring(c.pel[:, 1], 1.0, .4) - c.pel[:, 1] # the free arm hangs, then a small sweep of the fingers over the thigh
    c.L = c.swing(3 + 50 * s + c.k((0, 0), (3.4, 2), (4.4, 13), (5.2, 9), (6.2, 0)), 17 - 80 * s, c.k((0, 15), (3.4, 17), (4.4, 34), (5.2, 27), (6.2, 15)), c.k((0, 4), (4.4, 18), (6.0, 4)), wrist=c.k((0, (7, 0)), (3.8, (10, 0)), (4.5, (-6, 3)), (5.0, (10, -2)), (6.2, (7, 0))), roll=6); c.hl = c.hand((0, 'relax'), (3.8, 'relax'), (4.5, 'soft'), (5.4, 'relax'))


@clip(5.0)
def talk(c):
    stand(c, .12, fl=.04, fr=-.02, out=10); w = c.soft(c.k((0, .5), (1.2, .7), (2.3, -.7), (3.6, -.5), (4.5, .5)), .1); lean(c, w, .045, 2.8); breathe(c, 2, .7); c.pel[:, 2] += .008; c.pel[:, 0] += .015
    nod = c.k((0, 0), (.42, 6), (.72, -1), (1.02, 5), (1.35, 0), (2.35, -4), (2.9, 1), (3.15, 6), (3.45, 0), (3.72, 5), (4.05, 0), (4.6, 1)); look(c, (0, (0, 1, 3)), (.9, (3, 0, -7)), (1.7, (2, 0, -5)), (2.3, (-5, 0, 6)), (3.0, (-4, 0, 8)), (3.9, (3, 0, 11)), (4.6, (1, 1, 5))); c.head[:, 1] += c.soft(nod, .03); c.chest[:, 1] += 2 + .35 * c.late(nod, -.04)
    R = c.k((0, (.27, -.15, 1.07)), (.42, (.37, -.27, 1.13)), (.70, (.365, -.26, 1.03)), (1.02, (.38, -.30, 1.12)), (1.5, (.34, -.21, 1.07)), (2.3, (.36, -.36, 1.17)), (2.85, (.35, -.35, 1.14)), (3.4, (.28, -.17, 1.05)), (4.2, (.26, -.13, 1.04)), flow=.5)
    L = c.k((0, (.27, .13, 1.03)), (.8, (.26, .12, 1.02)), (1.5, (.29, .17, 1.08)), (2.36, (.345, .37, 1.15)), (2.9, (.34, .36, 1.12)), (3.3, (.35, .30, 1.16)), (3.62, (.37, .29, 1.06)), (3.95, (.36, .32, 1.13)), (4.5, (.28, .15, 1.05)), flow=.5)
    c.R = c.reach(c.spring(R, 3.6, .7), c.k((0, (.80, .52, .05)), (.45, (.90, -.10, .30)), (.75, (.95, -.05, -.10)), (1.05, (.90, -.2, .3)), (2.3, (.78, -.45, .30)), (2.9, (.82, -.42, .15)), (3.5, (.80, .50, -.05))), c.k((0, (-.35, .50, .75)), (.5, (-.1, .35, .95)), (1.1, (-.1, .30, .95)), (2.4, (-.15, .15, .98)), (3.5, (-.3, .5, .75))), pole=(-.5, .55, -.9))
    c.L = c.reach(c.spring(L, 3.6, .7), c.k((0, (.80, -.55, .02)), (1.6, (.85, -.35, .10)), (2.4, (.78, .45, .32)), (2.95, (.80, .42, .15)), (3.35, (.88, .15, .35)), (3.66, (.95, .08, -.12)), (4.0, (.9, .2, .25)), (4.6, (.8, -.5, .02))), c.k((0, (-.3, -.5, .8)), (1.6, (-.2, -.45, .85)), (2.4, (-.15, -.15, .98)), (3.6, (-.05, -.35, .95)), (4.6, (-.3, -.5, .8))), pole=(-.5, .55, -.9))
    c.hr = c.hand((0, 'relax'), (.42, 'soft'), (1.5, 'relax'), (2.3, 'open'), (2.9, 'soft'), (3.6, 'relax')); c.hl = c.hand((0, 'relax'), (1.5, 'relax'), (2.36, 'open'), (3.0, 'soft'), (3.9, 'soft'), (4.6, 'relax')); c.shrug += c.k((0, 0), (1.8, 0), (2.35, 7), (2.8, 5), (3.3, 0))[:, None]


@clip(7.0)
def stand_guard(c):
    stand(c, .13, fl=.01, fr=.0, out=12); w = c.soft(c.k((0, .25), (2.4, .3), (3.4, -.35), (5.2, -.3), (6.3, .25)), .12); lean(c, w, .035, 2.2); breathe(c, 2, .8, .0); c.pel[:, 2] += .012; c.pel[:, 0] += .008; c.chest[:, 1] -= 2
    sigh = c.k((0, 0), (4.7, 0), (5.45, 1), (6.05, -.75), (6.6, -.2)); c.chest[:, 1] -= 3.2 * sigh; c.shrug += 4.2 * c.late(sigh, .06)[:, None]; c.head[:, 1] += -3 * sigh + c.k((0, 0), (5.4, -1), (6.1, 9), (6.65, 2)); c.pel[:, 2] += .003 * sigh
    look(c, (0, (0, 1, 0)), (.55, (0, 1, 3)), (1.45, (-2, 0, 38)), (2.35, (-2, 1, 41)), (3.5, (2, 0, -34)), (4.5, (2, 1, -37)), (5.35, (0, 0, -4)), share=.22, lag=.2)
    c.R = c.reach(V(.222, -.150, .985) + c.drift(31, (.001, .002, .002)), (.10, .80, -.42), (-.93, .15, .12), pole=(-.55, .85, -.25), on='hips'); c.hr = c.hand('hip')
    c.L = c.reach(V(.325, .095, 1.185) + c.drift(32, (.004, .004, .005)) + c.k((0, (0, 0, 0)), (5.45, (0, 0, .012)), (6.1, (.005, 0, -.022)), (6.7, (0, 0, 0))), (.35, -.92, .12), (-.42, -.05, .90), pole=(-.35, .55, -.9)); c.hl = c.hand('cup'); c.grip('l', 'slab')


@clip(4.0)
def beckon(c):
    stand(c, .12, fl=.03, fr=.0, out=10); w = c.soft(c.k((0, .2), (1.0, -.5), (2.4, -.4), (3.4, .4)), .1); lean(c, w, .04, 2.6); breathe(c, 1, .8); c.pel[:, 2] += .008; c.pel[:, 0] += .012
    look(c, (0, (0, 2, 2)), (.5, (-4, -3, 4)), (1.7, (-3, -2, 5)), (2.3, (4, 9, -16)), (2.75, (4, 7, -15)), (3.2, (0, -1, 3))); c.head[:, 1] += c.soft(c.k((0, 0), (.55, 0), (.8, 6), (1.05, -1), (1.3, 5), (1.6, 0), (2.7, 0), (3.1, -1), (3.38, 8), (3.7, 0)), .03); c.chest[:, 1] += c.k((0, 1), (.8, 3), (1.8, 2), (2.4, 7), (2.8, 6), (3.5, 1))
    pull = c.k((0, 0), (.42, 0), (.62, 1), (.80, .1), (1.0, 1), (1.18, .1), (1.38, 1), (1.62, 0), (2, 0)) # fingers fold towards himself, palm down, three times
    P = c.k((0, (.27, -.19, 1.05)), (.42, (.42, -.20, 1.27)), (1.5, (.41, -.20, 1.26)), (2.3, (.38, -.38, 1.02)), (2.8, (.37, -.38, 1.01)), (3.5, (.27, -.19, 1.05)), flow=.2) + pull[:, None] * V(-.055, .015, -.035)
    F = c.k((0, (.85, .35, -.1)), (.42, (.93, .10, .28)), (1.5, (.93, .1, .25)), (2.3, (.80, -.50, -.12)), (2.8, (.80, -.52, -.18)), (3.5, (.85, .35, -.1))) + pull[:, None] * V(-.15, .1, -.85)
    N = c.k((0, (-.2, .65, -.55)), (.42, (.15, .22, -.95)), (1.5, (.15, .25, -.95)), (2.0, (-.1, .95, .2)), (2.3, (-.1, .35, .93)), (2.8, (-.1, .35, .93)), (3.2, (-.1, .95, .1)), (3.5, (-.2, .65, -.55))) + pull[:, None] * V(-.75, .05, .1); c.R = c.reach(P, F, N, pole=(-.45, .7, -.8))
    f = c.k((0, .2), (.42, .0), (.66, 1), (.84, .1), (1.04, 1), (1.22, .1), (1.42, 1), (1.7, .1))[:, None]; g = c.hand((0, 'relax'), (.42, 'soft'), (1.6, 'soft'), (2.3, 'open'), (2.8, 'open'), (3.5, 'relax')); c.hr = g * (1 - f) + HANDS['cup'] * f
    c.L = c.swing(4 + c.drift(41, 1.5), 17 + c.drift(42, 1), 22 + c.drift(43, 3), 8, wrist=(8, 0), roll=6)


@clip(4.0, loop=False)
def namaste(c):
    stand(c, .10, fl=.0, fr=.0, out=8); c.pel[:, 2] += .010; lean(c, c.k((0, .5), (.9, 0), (4, 0)), .04, 2.6); up, bow = ramp(c.t, .12, 1.15), c.soft(c.k((0, 0), (.95, 0), (2.05, 1), (2.7, .97), (3.5, .80), (4, .80)), .05)
    c.pel[:, 0] += .015 - .030 * bow; c.hips[:, 1] += 1.5 + 7 * bow; c.chest[:, 1] += 1.5 - 2 * up * (1 - bow) + 21 * bow; c.head[:, 1] += 3 - 3 * up * (1 - bow) + 40 * c.late(bow, .10); c.shrug += (-2 * bow + 1.5 * np.sin(np.clip((c.t - 2.6) / 1.2, 0, 1) * math.pi))[:, None]; c.pel[:, 2] -= .012 * bow
    c.chest[:, 1] -= .8 * np.sin(np.clip((c.t - 2.5) / 1.4, 0, 1) * math.pi) # one breath held low
    P = lambda sg, d: c.k((0, (.10, .265 * sg, .845)), (.12 + d, (.105, .268 * sg, .85)), (.55 + d, (.28, .215 * sg, 1.05)), (.85 + d, (.315, .11 * sg, 1.19)), (1.10 + d * .5, (.262, .0015 * sg, 1.272)), (1.22, (.256, .0015 * sg, 1.268)), (4, (.256, .0015 * sg, 1.268)), flow=.3)
    F = lambda sg: c.k((0, (.25, .05 * sg, -.95)), (.12, (.27, .03 * sg, -.95)), (.55, (.90, -.1 * sg, .10)), (.85, (.75, -.1 * sg, .65)), (1.12, (.24, 0, .97)), (4, (.24, 0, .97)))
    N = lambda sg: c.k((0, (-.15, -.97 * sg, -.05)), (.55, (-.1, -.85 * sg, .5)), (.85, (-.05, -.98 * sg, .1)), (1.12, (0, -sg, 0)), (4, (0, -sg, 0)))
    c.L, c.R = c.reach(P(1, 0), F(1), N(1), pole=(-.35, .72, -.75)), c.reach(P(-1, .05), F(-1), N(-1), pole=(-.35, .75, -.72)); c.hl = c.hand((0, 'relax'), (.7, 'soft'), (1.1, 'flat'), (4, 'flat')); c.hr = c.hand((0, 'relax'), (.75, 'soft'), (1.1, 'flat'), (4, 'flat'))


# ---------------------------------------------------------------- the party
@clip(bars=1)
def clap(c):
    K = lambda *k, **o: c.k(*k, beat=B, **o); stand(c, .13, fl=.03, fr=-.01, out=11); w = c.sin(1, 1, -.20); lean(c, w, .035, 2.6); hit = lambda *v: K(*[(b + t, x) for b in (0, 1) for t, x in v])
    c.pel[:, 2] += hit((0, -.034), (.38, .004), (.62, .006)); c.hips[:, 1] += 3; c.chest[:, 1] += c.late(hit((0, 5), (.45, -1.5)), .03); c.chest[:, 2] += 7 * c.late(w, .06); c.head[:, 1] += c.late(hit((0, 7), (.45, -4)), .07); c.head[:, 0] += 3 * c.late(w, .15); c.head[:, 2] += 5 * c.sin(1, 1, .1)
    c.fl['pitch'] += 9 * np.clip(-w, 0, 1) * hit((0, 0), (.42, 1), (.8, .2)); c.fr['pitch'] += 9 * np.clip(w, 0, 1) * hit((0, 0), (.42, 1), (.8, .2))
    P = lambda sg, o: K(*[(b + t, V(.335, .0, 1.235 + h) + V(*x) * V(1, sg, 1)) for b, h, g in ((0, 0, 1), (1, .025, 1.12)) for t, x in ((-.045, (0, .012, 0)), (.0, (0, .001, 0)), (.045, (.004, .004, .004)), (.40, (-.015 + o, .185 * g, .035 - o)), (.58, (-.012 + o, .19 * g, .038 - o)))], flow=.2)
    c.L = c.reach(P(1, .0), hit((0, (.55, -.12, .82)), (.5, (.72, .30, .72))), hit((0, (.12, -.98, 0)), (.5, (.10, -.93, .25))), pole=(-.3, .75, -.75)); c.R = c.reach(P(-1, .012), hit((0, (.68, .10, .72)), (.5, (.80, -.26, .62))), hit((0, (-.12, .98, 0)), (.5, (0, .93, .25))), pole=(-.3, .8, -.7)); c.hl, c.hr = c.hand('flat'), c.hand('flat')


@clip(2.4)
def wave(c):
    stand(c, .13, fl=.02, fr=-.02, out=11); w = c.soft(c.k((0, .8), (1.05, .7), (1.35, -.6), (2.1, -.5)), .08); lean(c, w, .055, 4); breathe(c, 1, .8); beat = c.sin(1, 4); c.pel[:, 2] += .008 + .006 * c.sin(1, 4, .2); c.hips[:, 1] += 1; c.chest[:, 1] -= 4
    c.fl['pitch'] += c.k((0, 0), (1.3, 0), (1.75, 16), (2.2, 2)); c.fr['pitch'] += c.k((0, 10), (.55, 18), (1.15, 0), (2.1, 0))
    c.chest[:, 0] += 3.2 * c.sin(1, 4, .16); c.chest[:, 2] += 4 + 2.4 * c.sin(1, 4, .1); c.head += c.k((0, (4, -8, -4)), (1.2, (-5, -9, 6)))+ 2.0 * c.sin(1, 4, .28)[:, None] * V(1, 0, .4)
    c.R = c.loose(V(.10, -.30, 1.755) + beat[:, None] * V(.015, .135, 0) + np.abs(c.sin(1, 4))[:, None] * V(0, 0, -.025) + c.drift(51, (.012, .012, .012)), pole=c.k((0, (-.05, 1, -.25)), (1.2, (.1, 1, -.35))), wrist=(-9, 0), roll=c.k((0, 6), (1.2, 14)), drag=.26); c.hr = c.hand((0, 'open'), (1.2, 'soft'))
    c.L = c.swing(6 + 5 * c.sin(1, 2, .1), 24 + 7 * c.late(-w, .15) + 3 * c.sin(1, 4, .3), 38 + 6 * c.sin(1, 2, .3), 18, wrist=(4, 0), roll=5, drag=.10); c.hl = c.hand('soft')


@clip(bars=1)
def cheer(c):
    K = lambda *k, **o: c.k(*k, beat=B, **o); hit = lambda *v, **o: K(*[(b + t, x) for b in (0, 1) for t, x in v], **o); stand(c, .14, fl=.02, fr=-.02, out=12); air = hit((0, 0), (.17, 0), (.38, .050), (.59, 0), (.7, 0), flow=.2) * c.k((0, 1), (B, .85)); air = np.maximum(air, 0)
    tip = hit((-.18, 0), (0, 0), (.17, 27), (.38, 34), (.60, 24), (.80, 0), flow=.3)
    for F, d in ((c.fl, 0), (c.fr, .02)): F['pitch'] = F['pitch'] + c.late(tip, d); F['ball'] = F['ball'] + UP * c.late(air, d)[:, None]; F['ball'][:, 2] = np.maximum(F['ball'][:, 2], 0)
    c.pel[:, 2] += hit((0, -.105), (.20, .035), (.38, .105), (.58, .035), (.80, -.075), flow=.5); w = c.sin(1, 1, .1); lean(c, w, .02, 2.2); c.hips[:, 1] += hit((0, 9), (.35, -2), (.7, 4)); c.pel[:, 0] += hit((0, -.012), (.35, .01)); c.chest[:, 1] += c.late(hit((0, 10), (.35, -7), (.7, 3)), .02); c.chest[:, 2] += 9 * w; c.head[:, 1] += c.late(hit((0, 4), (.35, -15), (.7, -5)), .05); c.head[:, 2] += 5 * c.sin(1, 1, .25); c.head[:, 0] += 3 * w
    c.R = c.loose(hit((0, (.20, -.33, 1.36)), (.16, (.23, -.30, 1.56)), (.33, (.12, -.27, 1.775)), (.50, (.10, -.29, 1.76)), (.80, (.21, -.35, 1.42)), flow=.5), pole=hit((0, (-.3, .75, -.8)), (.35, (.25, .9, -.2))), wrist=hit((0, (12, 0)), (.33, (-2, 0)), (.7, (10, 0))), roll=-55); c.L = c.loose(hit((0, (.22, .31, 1.33)), (.19, (.24, .33, 1.53)), (.36, (.13, .36, 1.735)), (.53, (.12, .37, 1.72)), (.82, (.22, .34, 1.39)), flow=.5), pole=hit((0, (-.3, .75, -.8)), (.37, (.2, .9, -.3))), wrist=hit((0, (12, 0)), (.36, (-2, 0)), (.7, (10, 0))), roll=-50); c.hl, c.hr = c.hand('fist'), c.hand('fist')


@clip(bars=2)
def dance_a(c): # garba: step, together, step to the left, then to the right; both arms sweep down past the thighs and up into a clap on beats 1 and 3
    K = lambda *k, **o: c.k(*k, beat=B, **o); half = lambda *v, **o: K(*[(b * 2 + t, np.asarray(x) * (V(1, -1, 1) if b and np.ndim(x) else 1)) for b in (0, 1) for t, x in v], **o); flip = lambda *v, **o: K(*[(b * 2 + t, x * (-1 if b else 1)) for b in (0, 1) for t, x in v], **o)
    c.fl = c.foot((0, .66, .175, .19, 14), (1.0, 2.30, .125, .27, 12), (2.68, 3.66, .13, .035, 6), beat=B, lift=(.055, .075, .055), pitch=(22, 30, 24)); c.fr = c.foot((.68, 1.66, .125, -.045, -6), (2.0, 2.66, .180, -.19, -14), (3.0, 4.30, .125, -.27, -12), beat=B, lift=(.055, .055, .075), pitch=(24, 22, 30))
    c.pel[:, 1] += c.soft(flip((0, .085), (.55, .125), (1.05, .185), (1.55, .175)), .05); c.pel[:, 2] += c.soft(half((0, -.085), (.36, -.030), (.70, -.052), (1.02, -.095), (1.5, -.028), (1.80, -.034)), .02); c.pel[:, 0] += .018 + half((0, .02), (1.1, -.014))
    side = c.late(flip((0, .2), (.5, .55), (1.1, 1), (1.6, .75)), .02); c.hips[:, 0] += 5.5 * side + 2.2 * flip((0, 1), (.38, -.6), (.68, .8), (1.02, 1), (1.4, -.4)); yaw = flip((0, 1), (.5, .92), (1.0, .35), (1.45, -.55)); c.hips[:, 2] += 15 * yaw; c.hips[:, 1] += half((0, 3), (1.0, 8), (1.6, 3))
    c.chest[:, 2] += c.late(38 * yaw, .055); c.chest[:, 1] += c.late(half((0, -1), (.45, 5), (1.0, 17), (1.5, 8), (1.8, 1)), .03); c.chest[:, 0] += -7 * c.late(side, .10) + 2; c.head[:, 2] += c.late(40 * yaw, .10); c.head[:, 1] += c.late(half((0, -7), (.5, 4), (1.0, 14), (1.55, 2)), .09); c.head[:, 0] += -5 * c.late(side, .16) + flip((0, 6), (1, -4))
    c.shrug += c.late(half((0, 4), (1.0, -3), (1.6, 2)), .04)[:, None]
    # one path for the leading hand and one for the trailing hand; they change over each half
    lead = [(-.05, (.300, .012, 1.452)), (.0, (.30, .001, 1.45)), (.06, (.30, .006, 1.452)), (.42, (.24, .36, 1.32)), (.74, (.18, .43, 1.04)), (1.08, (.28, .33, .84)), (1.42, (.39, .12, .92)), (1.72, (.38, .06, 1.22))]
    trail = [(-.05, (.300, .012, 1.452)), (.0, (.30, .001, 1.45)), (.06, (.30, .006, 1.452)), (.42, (.33, .27, 1.33)), (.74, (.36, .27, 1.06)), (1.08, (.385, .14, .845)), (1.42, (.31, .29, .93)), (1.72, (.30, .28, 1.22))]
    path = lambda sg, a, b: K(*[(k * 2 + t, V(*p) * V(1, sg, 1)) for k, P in enumerate((a, b)) for t, p in P], flow=.55)
    F = lambda sg, d: half((0, V(.42, 0, .90) + d), (.42, (.62, .30 * sg, .70)), (.80, (.62, .40 * sg, -.50)), (1.12, (.75, -.10 * sg, -.62)), (1.45, (.85, -.2 * sg, .05)), (1.75, (.6, 0, .8))) if 0 else K(*[(k * 2 + t, x) for k in (0, 1) for t, x in ((0, V(.50, .1 * sg * (k * 2 - 1), .84)), (.42, (.55, .42 * sg, .70)), (.80, (.42, .55 * sg, -.72)), (1.12, (.60, .05 * sg, -.80)), (1.45, (.85, -.15 * sg, .05)), (1.75, (.68, 0, .68)))])
    N = lambda sg: K(*[(k * 2 + t, x) for k in (0, 1) for t, x in ((0, (0, -sg, .02)), (.42, (.55, -.72 * sg, -.25)), (.80, (.75, -.55 * sg, .15)), (1.12, (.55, -.60 * sg, .55)), (1.45, (-.15, -.65 * sg, .75)), (1.75, (-.1, -.98 * sg, .15)))])
    pole = half((0, (-.35, .75, -.75)), (.6, (-.55, .75, -.3)), (1.1, (-.75, .6, -.3)), (1.7, (-.4, .7, -.75))) * V(1, 1, 1); pole[:, 1] = np.abs(pole[:, 1])
    c.L, c.R = c.reach(path(1, lead, trail), F(1, 0), N(1), pole=pole), c.reach(path(-1, trail, lead), F(-1, 0), N(-1), pole=pole); c.hl = c.hr = c.hand(*[((k * 2 + t) * B, n) for k in (0, 1) for t, n in ((0, 'flat'), (.45, 'open'), (1.1, 'soft'), (1.7, 'flat'))])


@clip(bars=4)
def dance_b(c): # a man's garba: two deep dips with an overhead clap and a lifted knee, then a full turn with wide arms and a clap to finish
    K = lambda *k, **o: c.k(*k, beat=B, **o); b = c.t / B; half = lambda *v, **o: K(*v, **o)
    head = 360 * ramp(b, 3.72, 6.95); go = lambda q, r: (.02 + r * math.cos(math.radians(q)), r * math.sin(math.radians(q)))
    # feet: wide, knee up, wide, knee up, then six steps round a small circle
    def ring(sg, *w): return [(a, z, *go(q + sg * o, .27), q + sg * 14 + x) for a, z, q, o, x in w]
    base = lambda sg: go(sg * 62, .29)
    c.fr = c.foot((0, .58, *base(-1), -20), (1.52, 3.90, *base(-1), -20), *ring(-1, (4.50, 5.02, 118, 62, 18), (5.52, 6.02, 236, 62, 18)), (6.60, 8.0, *base(-1), 340), beat=B, lift=(.24, .09, .08, .08), pitch=(38, 26, 26, 24))
    c.fl = c.foot((0, 2.56, *base(1), 20), (3.50, 4.46, *go(74, .27), 62), *ring(1, (4.98, 5.55, 170, 62, 16), (6.02, 6.60, 290, 62, 8)), (7.0, 8.0, *base(1), 380), beat=B, lift=(.24, .09, .08, .07), pitch=(38, 26, 26, 24))
    for F in (c.fl, c.fr): F['yaw'] = F['yaw'] + 0
    c.pel[:, 1] += c.soft(K((0, -.02), (.5, .10), (1.0, .185), (1.35, .13), (2.0, .02), (2.5, -.10), (3.0, -.185), (3.4, -.10), (4.0, .0), (7.0, 0), (7.6, -.02)), .03); c.pel[:, 0] += .01
    c.pel[:, 2] += K((0, -.215), (.55, -.06), (1.0, .005), (1.35, -.045), (2.0, -.215), (2.55, -.06), (3.0, .005), (3.4, -.045), (3.85, -.10), (4.25, -.045), (4.75, -.07), (5.25, -.04), (5.78, -.07), (6.3, -.04), (7.0, -.225), (7.5, -.14))
    side = K((0, 0), (1, 1), (1.4, .7), (2, 0), (3, -1), (3.4, -.7), (4, 0)); lean_in = ramp(b, 3.9, 4.6) * (1 - ramp(b, 6.2, 6.95))
    c.hips = np.stack([5 * side - 0 * lean_in, K((0, 15), (1.0, -3), (2.0, 15), (3.0, -3), (4, 6), (5.5, 2), (6.4, 3), (7.0, 16)), head + K((0, 6), (1, -10), (2, -6), (3, 10), (4, 0))], 1)
    c.chest = np.stack([-9 * c.late(side, .06) + 5 * c.sin(1, 4) * (1 - lean_in) - 7 * lean_in, c.late(K((0, 24), (1.0, -7), (2.0, 24), (3.0, -7), (4, 3), (5.5, -5), (6.4, 4), (7.0, 20)), .03), head + 14 * lean_in * 0 + c.late(K((0, 16), (1, -6), (2, -16), (3, 6), (3.7, -20), (4.6, 6), (6.2, 10), (7, -8)), .05)], 1)
    hd = 360 * ramp(b, 3.5, 6.75); c.head = np.stack([-5 * c.late(side, .12) - 4 * lean_in, c.late(K((0, 6), (1.0, -16), (2.0, 6), (3.0, -16), (4, 0), (5.5, -6), (6.4, 0), (7.0, 5)), .06), hd + c.late(K((0, 10), (1, -8), (2, -12), (3, 8), (4, 0)), .08)], 1); c.shrug += K((0, 0), (1, 6), (2, 0), (3, 6), (4, 0), (5.5, 3), (7, 0))[:, None]
    top, low = (.115, .001, 1.765), (.31, .001, 1.20)
    P = lambda sg, d: K((0 + d, (.11, .555 * sg, 1.27)), (.45, (.13, .52 * sg, 1.52)), (.80, (.12, .24 * sg, 1.74)), (.97, (.115, .012 * sg, 1.765)), (1.0, V(*top) * V(1, sg, 1)), (1.05, (.115, .006 * sg, 1.765)), (1.45, (.15, .42 * sg, 1.62)), (2.0 - d, (.11, .555 * sg, 1.27)), (2.45, (.13, .52 * sg, 1.52)), (2.80, (.12, .24 * sg, 1.74)), (2.97, (.115, .012 * sg, 1.765)), (3.0, V(*top) * V(1, sg, 1)), (3.05, (.115, .006 * sg, 1.765)), (3.5, (.17, .43 * sg, 1.60)),
                         (4.1, (.13, .53 * sg, 1.40 + .06 * sg)), (5.0, (.07, .55 * sg, 1.37 + .10 * sg)), (5.9, (.08, .55 * sg, 1.38 + .06 * sg)), (6.5, (.24, .43 * sg, 1.44)), (6.96, (.31, .012 * sg, 1.20)), (7.0, V(*low) * V(1, sg, 1)), (7.06, (.31, .006 * sg, 1.20)), (7.5, (.25, .38 * sg, 1.06)), flow=.45)
    F = lambda sg: K((0, (.12, .92 * sg, .36)), (.5, (.05, .55 * sg, .85)), (1.0, (.10, -.05 * sg, 1)), (1.5, (.1, .5 * sg, .86)), (2, (.12, .92 * sg, .36)), (2.5, (.05, .55 * sg, .85)), (3.0, (.10, -.05 * sg, 1)), (3.5, (.1, .5 * sg, .86)), (4.1, (.05, .95 * sg, .25)), (5.9, (.02, .96 * sg, .25)), (6.5, (.45, .6 * sg, .65)), (7.0, (.72, 0, .68)), (7.5, (.5, .75 * sg, -.2)))
    N = lambda sg: K((0, (.85, -.2 * sg, .45)), (.5, (.72, -.5 * sg, .35)), (1.0, (.02, -sg, 0)), (1.5, (.7, -.5 * sg, .35)), (2, (.85, -.2 * sg, .45)), (2.5, (.72, -.5 * sg, .35)), (3.0, (.02, -sg, 0)), (3.5, (.7, -.5 * sg, .35)), (4.1, (.65, -.2 * sg, .7)), (5.9, (.65, -.2 * sg, .7)), (6.5, (.4, -.85 * sg, .2)), (7.0, (0, -sg, 0)), (7.5, (.6, -.5 * sg, .55)))
    pole = K((0, (-.5, .3, -.85)), (1.0, (.1, .9, -.25)), (2, (-.5, .3, -.85)), (3.0, (.1, .9, -.25)), (4.2, (-.5, .2, -.85)), (6, (-.5, .2, -.85)), (7.0, (-.3, .75, -.7)))
    c.L, c.R = c.reach(P(1, 0), F(1), N(1), pole=pole), c.reach(P(-1, .02), F(-1), N(-1), pole=pole); c.hl = c.hr = c.hand(*[(t * B, n) for t, n in ((0, 'open'), (.6, 'soft'), (1, 'flat'), (1.5, 'soft'), (2, 'open'), (2.6, 'soft'), (3, 'flat'), (3.5, 'soft'), (4.2, 'open'), (6, 'soft'), (7, 'flat'), (7.5, 'soft'))])


@clip(bars=2)
def dance_c(c): # dandiya: a stick in each hand, struck across the body right, left, right, then stick on stick; the feet bounce under it
    K = lambda *k, **o: c.k(*k, beat=B, **o)
    c.fl = c.foot((.04, 1.50, .15, .135, 12), (2.0, 3.50, .15, .145, 12), beat=B, lift=.13, pitch=40); c.fr = c.foot((1.0, 2.50, .15, -.135, -12), (3.0, 4.50, .15, -.15, -12), beat=B, lift=.13, pitch=40)
    hop = K(*[(b + t, v) for b in range(4) for t, v in ((0, -.072), (.30, -.022), (.62, -.012))]); c.pel[:, 2] += hop; w = c.soft(K((.05, 1), (.62, .7), (1.05, -1), (1.62, -.7), (2.05, 1), (2.62, .7), (3.05, -1), (3.62, -.7)), .03); c.pel[:, 1] += .072 * w; c.hips[:, 0] += 4.5 * w; c.pel[:, 0] += .02
    yaw = K((0, 1), (.62, .2), (1.0, -1), (1.62, -.2), (2.0, 1), (2.6, .15), (3.0, -.35), (3.5, -.75)); c.hips[:, 2] += 11 * yaw; c.hips[:, 1] += 4; c.chest[:, 2] += c.late(32 * yaw, .04); c.chest[:, 0] += -4.5 * c.late(w, .08); c.chest[:, 1] += 5 + c.late(K((0, 4), (.5, -3), (1, 4), (1.5, -3), (2, 10), (2.5, 0), (3, 2), (3.5, -4)), .03); c.head[:, 2] += c.late(20 * yaw, .08); c.head[:, 1] += c.late(K((0, 2), (.4, -5), (1, 2), (1.4, -5), (2, 6), (2.4, -3), (3, 1), (3.4, -6)), .08); c.head[:, 0] += -4 * c.late(w, .15)
    # right hand: strike high across, wait low, strike low across, meet the left stick, wind up again
    PR = K((0, (.40, .065, 1.43)), (.10, (.39, .05, 1.41)), (.55, (.27, -.27, 1.20)), (1.0, (.21, -.33, 1.13)), (1.52, (.11, -.38, 1.44)), (1.78, (.22, -.31, 1.46)), (2.0, (.42, .06, 1.13)), (2.10, (.41, .045, 1.13)), (2.55, (.30, -.24, 1.16)), (3.0, (.36, -.085, 1.36)), (3.10, (.35, -.10, 1.36)), (3.55, (.07, -.37, 1.55)), (3.80, (.20, -.29, 1.56)), flow=.4)
    PL = K((0, (.21, .33, 1.12)), (.52, (.10, .38, 1.45)), (.78, (.21, .31, 1.49)), (1.0, (.40, -.065, 1.42)), (1.10, (.39, -.05, 1.40)), (1.55, (.27, .27, 1.20)), (2.0, (.20, .34, 1.17)), (2.60, (.22, .32, 1.33)), (3.0, (.36, .085, 1.36)), (3.10, (.35, .10, 1.36)), (3.55, (.24, .30, 1.20)), flow=.4)
    ax = lambda sg, *k: K(*[(t, V(f, l * sg, u)) for t, f, l, u in k]) # where the stick points
    TR = ax(-1, (0, .62, -.55, .56), (.12, .5, -.5, .7), (.55, .6, .05, .8), (1.0, .72, .10, .70), (1.52, -.40, .30, .86), (1.78, .1, .25, .97), (2.0, .72, -.62, .25), (2.12, .7, -.5, .45), (2.55, .65, -.05, .75), (3.0, .50, -.42, .75), (3.12, .5, -.35, .8), (3.55, -.45, .25, .85), (3.80, .15, .1, .97))
    TL = ax(1, (0, .72, .10, .70), (.52, -.40, .30, .86), (.78, .1, .25, .97), (1.0, .62, -.55, .56), (1.12, .5, -.5, .7), (1.55, .6, .05, .8), (2.0, .7, .12, .72), (2.60, .4, .12, .9), (3.0, .50, -.42, .75), (3.12, .5, -.35, .8), (3.55, .65, .05, .75))
    NR = K((0, (-.25, .75, .45)), (.55, (-.35, .92, .1)), (1.5, (.35, .9, -.1)), (2.0, (-.35, .5, .75)), (2.6, (-.4, .9, .15)), (3.0, (-.45, .85, .1)), (3.55, (.35, .9, -.1))); NL = K((0, (-.35, -.92, .1)), (.5, (.35, -.9, -.1)), (1.0, (-.25, -.75, .45)), (1.55, (-.35, -.92, .1)), (2.6, (-.2, -.95, .1)), (3.0, (-.45, -.85, .1)))
    TR, TL = unit(TR), unit(TL); c.R = c.reach(PR, np.cross(NR, TR), NR - dot(NR, TR)[:, None] * TR, pole=(-.35, .8, -.65)); c.L = c.reach(PL, np.cross(TL, NL), NL - dot(NL, TL)[:, None] * TL, pole=(-.35, .8, -.65)); c.hl, c.hr = c.hand('grip'), c.hand('grip')
    c.grip('r', 'rod', .10, .32, .012); c.grip('l', 'rod', .10, .32, .012)


def wrap_on(c, q, axis, palm):
    """Fingers and palm for a fist round a bar: axis runs towards the thumb, palm says which way the palm looks."""
    T = unit(np.zeros((c.m, 3)) + np.asarray(axis, float)); N = np.zeros((c.m, 3)) + np.asarray(palm, float); N = unit(N - dot(N, T)[:, None] * T); return (np.cross(N, T) if q == 'r' else np.cross(T, N)), N


def bumps(c, seed, up=.020, turn_=2.2):
    """A truck on rough ground: the knees take most of it, the ribs a little, the head almost nothing."""
    b = c.drift(seed, up, 2, 8) + .3 * c.drift(seed + 1, up, 6, 11); s = c.drift(seed + 2, turn_, 1, 5); p = c.drift(seed + 3, turn_, 2, 6)
    c.pel[:, 2] += b; c.pel[:, 1] += .010 * s; c.pel[:, 0] += .006 * p; c.hips[:, 0] += s; c.hips[:, 1] += .8 * p; c.chest[:, 0] += -.7 * c.late(s, .09); c.chest[:, 1] += .9 * c.late(p, .10) - 60 * c.late(b, .07); c.head[:, 0] += .25 * c.late(s, .2); c.head[:, 1] += .3 * c.late(p, .2); return b, s, p


# ---------------------------------------------------------------- on the trucks
@clip(3.0)
def ride(c): # left hand on a side rail at hip height, right arm up and swinging
    c.fl, c.fr = c.foot((0, 3, .235, .17, 16)), c.foot((0, 3, .035, -.17, -18)); c.pel += V(.02, .012, -.060); c.hips += V(0, 5, 3); c.chest += V(-2, 5, -4); c.head += V(0, -3, 0); b, s, p = bumps(c, 60)
    a = c.sin(1, 2); look(c, (0, (0, 0, 6)), (1.0, (2, -2, 9)), (1.5, (-3, -3, -14)), (2.5, (-2, -1, -11))); c.chest[:, 0] += 2.5 * c.late(a, -.05); c.pel[:, 1] += .014 * c.late(a, .1)
    F, N = wrap_on(c, 'l', (1, 0, .06), (0, -.70, -.70)); c.L = c.reach((.030, .420, .870), F, N, pole=(-.95, .30, -.45), on='world'); c.hl = c.hand('grip'); c.props.append(rod(V(-.35, .433, .836), V(.45, .433, .884), .02)); c.shrug[:, 0] += 60 * c.late(-b, .02)
    c.R = c.loose(V(.12, -.30, 1.70) + a[:, None] * V(.05, .13, 0) - np.abs(a)[:, None] * V(0, 0, .04) + 1.2 * c.late(b, -.05)[:, None] * UP, pole=(-.05, .95, -.45), wrist=(-4, 0), roll=10, drag=.22); c.hr = c.hand((0, 'soft'), (1.5, 'open'))


@clip(3.0)
def ride_b(c): # both hands round an upright flag pole, the body leaning into the wind
    c.fl, c.fr = c.foot((0, 3, .27, .15, 14)), c.foot((0, 3, -.01, -.16, -22)); c.pel += V(.045, .0, -.075); c.hips += V(0, 9, -4); c.chest += V(0, 14, 2); c.head += V(0, -1, 0); b, s, p = bumps(c, 70, .018); look(c, (0, (1, 2, -4)), (1.3, (-2, 0, 9)), (2.2, (1, 3, 5)))
    gust = c.drift(77, 1.0, 1, 4); c.chest[:, 1] += 3 * c.late(gust, .1); c.pel[:, 0] += .012 * gust; T = unit(np.stack([-.10 - .05 * gust, .03 + .025 * c.drift(78, 1., 1, 4), np.ones(c.m)], 1)); foot0 = V(.455, -.085, .80) + .8 * np.stack([.014 * gust, .010 * s, b], 1)
    for q, u, n in (('r', .14, (-.50, .86, 0)), ('l', .37, (-.62, -.78, 0))):
        F, N = wrap_on(c, q, T, n); r = c.reach(foot0 + T * u - N * .018, F, N, pole=(-.35, .75, -.75), on='world'); setattr(c, q.upper(), r)
    c.hl = c.hr = c.hand('grip'); c.props.append(lambda f, D, H: rod(foot0[f] - T[f] * .25, foot0[f] + T[f] * 1.75, .017))


def seat(c, high, tilt=-9, f=0.):
    """Hips on a seat: `high` is its top."""
    c.floor = False; c.pel += V(f, 0, high + .088 - .866); c.hips[:, 1] += tilt


@clip(4.0)
def ride_sit(c): # on the edge of a truck bed, legs hanging, left hand on the side rail
    seat(c, .55); b, s, p = bumps(c, 80, .009, 1.6); c.chest += V(-3, 5, -2); lookk = look(c, (0, (0, 2, 10)), (1.3, (-3, 0, 14)), (1.9, (3, 0, -18)), (3.1, (3, 3, -14)))
    for q, sg, ph in (('l', 1, 0), ('r', -1, .43)):
        a = np.radians(6 + 9 * c.sin(1, 2, ph) + 3 * c.sin(1, 3, ph)); kn = V(.375, .125 * sg, .590); ank = kn + .4074 * np.stack([np.sin(a), .05 * sg + 0 * a, -np.cos(a)], 1); tilt = 14 - .5 * np.degrees(a) + 7 * c.late(c.sin(1, 2, ph), .25); z = np.zeros(c.m); f = {'ankle': ank, 'turn': np.stack([z, tilt, z + 9 * sg], 1), 'toe': z + 6, 'knee': V(.5, .12 * sg, 1.)}; setattr(c, 'f' + q, f)
    F, N = wrap_on(c, 'l', (1, 0, 0), (0, -.68, -.73)); c.L = c.reach((.040, .395, .705), F, N, pole=(-.95, .25, -.45), on='world'); c.hl = c.hand('grip'); up = c.k((0, 0), (1.35, 0), (1.95, 1), (2.7, .9), (3.35, 0)); w = c.sin(1, 6) * ramp(c.t, 1.6, 2.0) * (1 - ramp(c.t, 2.5, 3.0))
    c.R = c.reach(c.k((0, (.235, -.150, .800)), (1.35, (.235, -.150, .800)), (1.95, (.37, -.30, 1.10)), (2.7, (.36, -.31, 1.09)), (3.35, (.235, -.150, .800)), flow=.2) + w[:, None] * V(0, .03, .02), c.k((0, (.90, .30, -.28)), (1.35, (.90, .30, -.28)), (1.95, (.75, -.15, .62)), (2.7, (.75, -.15, .6)), (3.35, (.90, .30, -.28))), c.k((0, (-.25, .05, -.97)), (1.35, (-.25, .05, -.97)), (1.95, (.35, .75, -.35)), (2.7, (.35, .75, -.35)), (3.35, (-.25, .05, -.97))), pole=(-.55, .75, -.6), on='world'); c.hr = c.hand((0, 'soft'), (1.3, 'soft'), (1.95, 'open'), (2.7, 'open'), (3.3, 'soft'))
    c.props += [box((-.35, -.35, .46), (.27, .35, .548)), rod(V(-.35, .408, .690), V(.27, .408, .690), .02)]


# ---------------------------------------------------------------- work
@clip(5.0)
def pour(c): # pulling tea: the kettle climbs, the glass sinks, they come back together, twice
    stand(c, .13, fl=.05, fr=-.03, out=12); up = c.k((0, 0), (.35, .02), (1.45, 1), (2.05, .98), (2.65, 0), (3.0, .02), (3.85, .84), (4.2, .82), (4.75, 0), flow=.15); breathe(c, 1, .7); w = c.soft(.7 - 1.5 * up, .05); lean(c, w, .035, 2.8); c.pel[:, 2] += .008; c.pel[:, 0] += .01 - .012 * up
    c.chest += np.stack([-6 * c.late(up, .06), 6 - 9 * c.late(up, .05), -5 + 2 * up], 1); c.head += np.stack([5 * c.late(up, .15), 14 - 4 * up + 3 * c.sin(1, 2), 5 + 3 * up], 1); c.shrug[:, 1] += 5 * up; tip = 20 + 20 * c.k((0, .2), (.4, 1), (2.1, 1), (2.6, .1), (3.05, 1), (4.2, 1), (4.7, .1))
    n = np.radians(tip); R = c.k((0, (.345, -.085, 1.19)), (.35, (.35, -.08, 1.21)), (.95, (.40, -.14, 1.52)), (1.45, (.27, -.19, 1.745)), (2.05, (.27, -.19, 1.74)), (2.4, (.39, -.14, 1.50)), (2.65, (.345, -.085, 1.19)), (3.0, (.35, -.08, 1.21)), (3.45, (.41, -.13, 1.50)), (3.85, (.31, -.18, 1.68)), (4.2, (.31, -.18, 1.67)), (4.52, (.39, -.13, 1.45)), (4.78, (.345, -.085, 1.19)), flow=.45)
    c.R = c.reach(R, np.stack([.95 - .1 * up, .10 + 0 * up, .05 + .28 * up], 1), np.stack([.05 + .25 * up, -np.sin(n), -np.cos(n)], 1), pole=c.k((0, (-.2, .95, -.35)), (1.45, (.05, .95, -.35)), (2.05, (.05, .95, -.35)), (2.65, (-.2, .95, -.35)), (3.0, (-.2, .95, -.35)), (3.85, (.05, .95, -.35)), (4.2, (.05, .95, -.35)), (4.75, (-.2, .95, -.35)))); c.hr = c.hand('grip'); c.grip('r', 'kettle')
    low = c.late(up, .05); c.L = c.reach(np.stack([.345 - .035 * low, .115 - .035 * low, 1.02 - .115 * low], 1) + c.drift(91, (.003, .003, .003)), (.80, -.60, -.02), np.stack([-.58 + 0 * low, -.80 + 0 * low, .10 + .12 * low], 1), pole=(-.6, .5, -.8)); c.hl = c.hand('cup'); c.grip('l', 'rod', .05, .07, .032)


@clip(4.0)
def selfie(c): # phone far out in the right hand; the left makes a V by the cheek, then drops to the hip and comes back
    stand(c, .12, fl=.05, fr=-.03, out=10); w = c.soft(c.k((0, -.9), (1.7, -.8), (2.5, .7), (3.3, .6)), .08); lean(c, w, .055, 4.4); breathe(c, 1, .7); c.pel[:, 2] += .010 - .008 * np.exp(-((c.t - 2.1) / .25) ** 2); c.chest[:, 1] -= 2; c.chest[:, 2] -= 9; c.fl['pitch'] += c.k((0, 14), (1.5, 14), (2.2, 0), (3.4, 0))
    c.head += c.k((0, (-7, -9, -10)), (.8, (-8, -10, -13)), (1.25, (5, -8, -9)), (2.0, (7, -11, -12)), (2.6, (-3, -13, -14)), (3.3, (-5, -9, -11)), flow=0) + c.drift(95, (1., .8, 1.)); c.R = c.reach(V(.42, -.125, 1.585) + c.k((0, (0, 0, 0)), (1.2, (0, .03, .015)), (2.4, (-.01, -.03, .03)), (3.4, (0, 0, .01))) + c.drift(96, (.004, .005, .005)), (.18, .48, .86), (-.88, .20, -.12), pole=(-.1, .85, -.6)); c.hr = c.hand('phone'); c.grip('r', 'phone')
    up = c.k((0, 1), (1.75, 1), (2.35, 0), (3.15, 0), (3.75, 1)); g = lambda a, b, m: c.k((0, a), (1.75, a), (2.05, m), (2.35, b), (3.15, b), (3.45, m), (3.75, a), flow=.3)
    c.L = c.reach(g((.205, .175, 1.475), (.040, .268, .985), (.27, .34, 1.21)) + up[:, None] * c.drift(97, (.004, .004, .005)), g((.10, -.10, 1), (.80, -.28, -.50), (.75, .1, .45)), g((.96, .15, -.1), (.05, -.97, .20), (.2, -.9, -.2)), pole=g((-.15, .62, -.90), (-.45, .9, -.2), (-.3, .8, -.6))); c.hl = c.hand((0, 'vee'), (1.75, 'vee'), (2.1, 'soft'), (2.4, 'hip'), (3.1, 'hip'), (3.6, 'vee'))


@clip(4.0)
def cook(c): # at a waist-high stove: press and turn a flatbread, flip it, pat it, look up a moment
    stand(c, .13, fl=.03, fr=-.03, out=10); w = c.soft(c.k((0, -.4), (1.4, -.5), (2.2, .5), (3.2, .3)), .1); lean(c, w, .035, 2.6); breathe(c, 1, .7); c.pel += V(-.015, 0, .004); c.hips[:, 1] += 4; c.chest += V(0, 10, -4); flip = np.exp(-((c.t - 1.62) / .13) ** 2)
    look(c, (0, (0, 24, -4)), (1.5, (0, 25, -5)), (2.35, (0, 24, -2)), (2.75, (-3, 4, 14)), (3.3, (-3, 5, 15)), (3.65, (0, 23, -3)), share=.12); c.chest[:, 1] += -2.5 * c.late(flip, .05); c.shrug[:, 1] += 3 * flip; ring = lambda a, b, k: (ramp(c.t, a, a + .15) * (1 - ramp(c.t, b - .15, b)))[:, None] * np.stack([np.cos(c.t * k), np.sin(c.t * k), 0 * c.t], 1) * .024
    c.R = c.reach(c.k((0, (.42, -.09, .985)), (1.15, (.42, -.09, .985)), (1.40, (.44, -.12, .975)), (1.62, (.40, -.13, 1.135)), (1.90, (.42, -.09, .990)), (2.2, (.42, -.08, 1.01)), (2.4, (.42, -.08, .985)), (2.6, (.42, -.08, 1.01)), (2.8, (.42, -.08, .985)), (3.2, (.33, -.27, 1.03)), (3.6, (.36, -.22, 1.02)), flow=.3) + ring(.1, 1.2, 9), (.90, .22, -.30) + flip[:, None] * V(-.2, -.35, .5), c.k((0, (-.28, .12, -.95)), (1.25, (-.28, .12, -.95)), (1.45, (-.2, .8, -.5)), (1.66, (-.2, .6, .75)), (1.92, (-.28, .12, -.95)), (3.2, (-.25, .45, -.85))), pole=(-.45, .8, -.65), on='world'); c.hr = c.hand((0, 'soft'), (1.2, 'soft'), (1.42, 'pinch'), (1.66, 'pinch'), (1.86, 'soft'), (3.0, 'relax'), (3.7, 'soft'))
    F, N = wrap_on(c, 'l', (.35, -.70, .55), (.55, -.35, -.75)); c.L = c.reach(V(.345, .225, 1.000) + c.drift(98, (.003, .003, .003)), F, N, pole=(-.5, .7, -.7), on='world'); c.hl = c.hand('grip'); c.props.append(box((.28, -.30, .80), (.72, .30, .925)))


@clip(4.0)
def rake(c): # a long salt rake: reach out low, pull it home with the back and the legs, lift, push out again
    out = c.k((0, 1), (.12, 1), (1.75, 0), (2.10, .02), (3.55, 1), flow=0); lift = c.k((0, 0), (1.75, 0), (2.25, 1), (3.1, .8), (3.62, 0)); body = c.late(out, -.10); effort = c.k((0, .2), (.5, 1), (1.4, .8), (1.9, 0), (3.5, 0))
    c.fl, c.fr = c.foot((0, 4, .335, .13, 8), heel=0), c.foot((0, 4, -.075, -.14, -34)); c.fr['pitch'] += 16 * ramp(body, .45, 1); c.pel[:, 0] += -.055 + .135 * body; c.pel[:, 2] += -.055 - .030 * body - .02 * effort; c.hips += np.stack([2 * body, 13 + 19 * body, -8 + 4 * body], 1)
    c.chest += np.stack([1 + 2 * body, 21 + 26 * c.late(out, -.04) + 2 * effort, -13 + 18 * c.late(out, -.03)], 1); c.head += np.stack([0 * body, 18 + 6 * body, -3 + 4 * body], 1) + c.drift(99, (1, 1, 1.5)); c.shrug[:] += (-3 * effort)[:, None]
    A = np.stack([-.005 + .300 * out, -.225 + .06 * out, 1.000 - .165 * out + .025 * lift], 1); hu = .03 + .13 * lift; T = np.stack([np.sqrt(1.75 ** 2 - (A[:, 2] - hu) ** 2),   .17 + 0 * out, hu - A[:, 2]], 1); T = unit(T)
    for q, k, n in (('r', 0, (0, .92, .25)), ('l', .345, (0, -.72, .60))): F, N = wrap_on(c, q, T, n); setattr(c, q.upper(), c.reach(A + T * k - N * .018, F, N, pole=(-.7, .75, -.3) if q == 'r' else (-.4, .8, -.6), on='world'))
    c.hl = c.hr = c.hand('grip'); c.props.append(lambda f, D, H: rod(A[f] - T[f] * .16, A[f] + T[f] * (1.75 if len(c.name) else 1), .016))


@clip(3.0)
def carry(c): # a basket on the head: the head stays level, the hips do the moving
    stand(c, .115, fl=.01, fr=-.02, out=9); w = c.soft(c.k((0, 1), (1.05, .9), (1.6, -1), (2.6, -.9)), .08); lean(c, w, .050, 4.6); c.head[:, 0] = 0; breathe(c, 1, .7); c.head[:, 1] = -1 + c.drift(100, .8); c.head[:, 2] = c.k((0, 7), (1.2, 9), (1.8, -9), (2.6, -7)); c.chest[:, 1] -= 1; c.pel[:, 2] += .012
    c.L = c.reach(V(.045, .215, 1.775), (.12, -.16, .98), (.05, -.98, -.18), pole=(-.05, .95, -.25), on='head'); c.hl = c.hand('soft'); s = c.spring(c.pel[:, 1], 1.2, .4) - c.pel[:, 1]; c.R = c.swing(3 - 70 * s + c.drift(101, 2), 17 + 90 * s, 20 + c.drift(102, 3), 8, wrist=(8, 0), roll=6)
    c.props.append(lambda f, D, H: rod(H[f, 6] + D[f, 6] @ V(.055, 0, .128), H[f, 6] + D[f, 6] @ V(.055, 0, .30), .195, 18) if 0 else rod(*[H[f, HEAD] + D[f, HEAD] @ V(.0, 0, u) for u in (.150, .32)], .19, 18))


HEAD = 0 # the head bone's number, set when the rig is read


@clip(6.0)
def sit_sew(c): # on a rope cot: small stitches in the lap, two long pulls of the thread, a look up and back
    seat(c, .42, -8, -.02); breathe(c, 2, .9); c.chest += V(0, 15, 0) + c.drift(103, (1, 1, 1)); up = c.k((0, 0), (4.0, 0), (4.4, 1), (5.2, 1), (5.65, 0)); c.chest[:, 1] -= 7 * c.late(up, .1); c.head += np.stack([3 * up + c.drift(104, .8), 33 - 29 * up + c.drift(105, 1.2), 3 + 16 * up], 1)
    for q, sg, fw, y in (('l', 1, .50, 10), ('r', -1, .44, -14)): F = c.foot((0, 6, fw, .12 * sg, y)); F['knee'] = V(.6, .10 * sg, 1.); setattr(c, 'f' + q, F)
    c.fr['pitch'] += 6 * np.maximum(c.sin(1, 6), 0) * ramp(c.t, .3, .8) * (1 - ramp(c.t, 3.4, 3.9)) * 0; pull = c.k((0, 0), (.95, 0), (1.55, 1), (1.85, 1), (2.35, 0), (2.95, 0), (3.5, .9), (3.75, .9), (4.2, .1), (5.5, 0), flow=.1); dab = np.abs(c.sin(1, 9)) * (1 - ramp(pull, .02, .2)) * (1 - ramp(up, .1, .5))
    c.L = c.reach(V(.345, .065, .715) + c.drift(106, (.004, .004, .004)) + up[:, None] * V(-.02, .01, -.03), (.72, -.68, -.08), (-.45, -.42, .78), pole=(-.45, .85, -.55), on='world'); c.hl = c.hand('cup')
    c.R = c.reach(V(.345, -.035, .765) + dab[:, None] * V(.004, .016, -.020) + pull[:, None] * V(.02, -.235, .175) + up[:, None] * V(-.02, -.03, -.02), unit(V(.70, .62, -.34) + pull[:, None] * V(.05, -.45, .45)), V(-.25, .55, -.75) + pull[:, None] * V(-.1, .4, .45), pole=(-.35, .9, -.5), on='world'); c.hr = c.hand('pinch'); c.props.append(box((-.45, -.45, .36), (.30, .45, .418)))


@clip(6.0)
def sit_ground(c): # cross-legged, hands on the knees, listening
    seat(c, -.030, -12, -.10); breathe(c, 2, 1.); s = c.drift(110, 1., 1, 2); c.chest += np.stack([2.2 * s, 7 + c.drift(111, 1.2), 3 + 1.5 * c.drift(112, 1., 1, 3)], 1); c.hips[:, 0] += .8 * s; c.pel[:, 1] += .006 * s
    look(c, (0, (2, 4, 10)), (1.6, (5, 3, 12)), (2.2, (-2, 2, -8)), (3.9, (-4, 4, -10)), (4.6, (0, 2, 4)), (5.3, (1, 3, 9)), share=.2); c.head[:, 1] += c.soft(c.k((0, 0), (2.7, 0), (2.95, 6), (3.2, 0), (3.45, 5), (3.75, 0)), .03)
    for q, sg, knee, ank, toe, top in (('l', 1, (.42, 1, .20), (.300, -.025, .098), (.40, -.90, -.10), (.62, .22, .75)), ('r', -1, (.38, -1, .22), (.150, .030, .098), (.30, .94, -.10), (.55, -.25, .80))):
        f_ = unit(V(*toe)); u_ = V(*top); u_ = unit(u_ - f_ * (u_ @ f_)); M = np.stack([f_, np.cross(u_, f_), u_], 1); setattr(c, 'f' + q, {'ankle': np.tile(V(*ank), (c.m, 1)), 'mat': np.tile(M, (c.m, 1, 1)), 'toe': np.zeros(c.m) + 6, 'knee': V(*knee)})
    d = c.drift(113, (.004, .004, .003)); c.L = c.reach(V(.150, .350, .290) + d, (.86, .18, -.42), (-.35, -.20, -.90), pole=(-.55, .85, -.45), on='world'); c.hl = c.hand((0, 'relax'), (3, 'soft')); c.R = c.reach(V(.120, -.355, .298) + c.drift(114, (.004, .004, .003)), (.80, -.05, -.50), (-.42, .22, -.88), pole=(-.6, .8, -.45), on='world'); c.hr = c.hand('relax')


# ---------------------------------------------------------------- on the move, in place
def gait(c, v, duty, front, wide, pitch, lift, toe_out=6):
    """Feet for a walk or run on a moving floor: planted feet travel back at exactly v."""
    T = c.sec; at = lambda keys, ph, **o: (lambda old: (setattr(c, 't', ph * T), c.k(*[(a * T, b) for a, b in keys], **o), setattr(c, 't', old))[1])(c.t); c.slide = v
    for q, sg, o in (('l', 1, 0.), ('r', -1, .5)):
        p = (c.t / T + o) % 1.; s = np.clip((p - duty) / (1 - duty), 0, 1); a, b, m = front - v * T * duty, front, -v * T * (1 - duty); go = a * (2 * s ** 3 - 3 * s * s + 1) + m * (s ** 3 - 2 * s * s + s) + b * (3 * s * s - 2 * s ** 3) + m * (s ** 3 - s * s)
        f = np.where(p < duty, front - v * T * p, go); up = np.where(p < duty, 0, np.maximum(at(lift, p), 0)); F = {'ball': np.stack([f, 0 * f + wide * sg, up], 1), 'yaw': 0 * f + toe_out * sg, 'pitch': at(pitch, p), 'roll': 0 * f, 'swing': p}; setattr(c, 'f' + q, F)


@clip(1.0)
def walk(c):
    p = c.t; cos = lambda k, d: np.cos(2 * math.pi * (k * (p - d))); gait(c, 1.35, .60, .425, .052, ((0, -19), (.075, -1), (.12, 0), (.33, 0), (.46, 14), (.60, 46), (.66, 54), (.80, 14), (.92, -14)), ((0, 0), (.60, 0), (.68, .045), (.80, .035), (.90, .022), (.97, .008)))
    c.pel[:, 0] += .012 + .006 * cos(2, .42); c.pel[:, 1] += .020 * cos(1, .31); c.pel[:, 2] += -.030 - .017 * cos(2, .055); c.hips += np.stack([3.6 * cos(1, .16), 3 + 1.0 * cos(2, .1), -5.5 * cos(1, .02)], 1); c.chest += np.stack([-1.8 * cos(1, .20), 3.5 + 1.0 * cos(2, .12), 6.0 * cos(1, .05)], 1); c.head += np.stack([.5 * cos(1, .3), 1.5 + .8 * cos(2, .2), 1.2 * cos(1, .1)], 1)
    for q, d in (('l', .5), ('r', 0.)): s = cos(1, d + .03); g = cos(1, d + .08); setattr(c, q.upper(), c.swing(3 + (21 if q == 'l' else 19) * s, 18, 24 + 11 * g + (3 if q == 'r' else 0), 9 + 6 * g, wrist=np.stack([7 + 5 * cos(1, d - .1), 0 * s], 1), roll=4, drag=.05))


@clip(.64, n=20)
def run(c):
    p = c.t / c.sec; cos = lambda k, d: np.cos(2 * math.pi * (k * (p - d))); gait(c, 4.2, .27, .305, .040, ((0, -7), (.045, 0), (.10, 2), (.18, 26), (.27, 62), (.40, 92), (.58, 58), (.78, 6), (.92, -9)), ((0, 0), (.27, 0), (.36, .13), (.50, .30), (.64, .27), (.80, .13), (.92, .035)), 3)
    c.pel[:, 0] += .02; c.pel[:, 1] += .010 * cos(1, .14); c.pel[:, 2] += -.040 - .032 * cos(2, .135); c.hips += np.stack([4 * cos(1, .12), 9 + 2 * cos(2, .3), -9 * cos(1, -.05)], 1); c.chest += np.stack([-2.5 * cos(1, .16), 12 + 2 * cos(2, .18), 12 * cos(1, 0)], 1); c.head += np.stack([1. * cos(1, .2), 4 + 1.5 * cos(2, .25), 2 * cos(1, .05)], 1)
    for q, d in (('l', .5), ('r', 0.)): s = cos(1, d + .0); g = cos(1, d + .06); setattr(c, q.upper(), c.swing(-12 + (40 if q == 'l' else 37) * s, 27, 90 + 14 * g, 9 + 22 * g, wrist=(4, 0), roll=2, drag=.03))
    c.hl = c.hr = c.hand('cup')


@clip(.7, loop=False)
def hop(c): # startled: knees give, a sideways spring to the left, arms fly up, soft landing. In place: the game moves the person between 0.15 and 0.42 s
    c.fl, c.fr = c.foot((0, .13, .139, .118, 9), (.38, .7, .139, .185, 12), lift=.10, pitch=34), c.foot((0, .19, .110, -.118, -9), (.44, .7, .139, -.115, -9), lift=.11, pitch=42); K = c.k; c.pel[:, 2] += K((0, .010), (.10, -.085), (.27, .070), (.47, -.125), (.60, -.045), (.7, -.012), flow=.3); c.pel[:, 1] += K((0, 0), (.11, -.025), (.28, .03), (.46, .050), (.7, .030)); c.hips += K((0, (0, 2, 0)), (.10, (-4, 8, -3)), (.27, (6, 0, 4)), (.46, (-3, 12, 3)), (.7, (0, 3, 0)))
    c.chest += K((0, (0, 2, 0)), (.09, (2, 12, -8)), (.27, (-9, -3, -6)), (.48, (4, 17, 2)), (.7, (0, 4, 0))); c.head += K((0, (0, 3, 0)), (.10, (0, 4, -30)), (.30, (-6, -2, -36)), (.52, (2, 9, -20)), (.7, (0, 4, -10))); c.shrug += K((0, 0), (.09, 12), (.28, 9), (.50, -2), (.7, 0))[:, None]
    P = lambda sg, d: K((0, (.055, .305 * sg, .875)), (.10 + d, (.17, .30 * sg, 1.03)), (.24 + d, (.25, .36 * sg, 1.34)), (.36 + d, (.19, .43 * sg, 1.33)), (.52 + d, (.21, .40 * sg, .99)), (.70, (.075, .315 * sg, .885)), flow=.4); c.L = c.loose(P(1, .0), pole=K((0, (-.7, .5, -.3)), (.3, (-.4, .7, -.7)), (.7, (-.7, .5, -.3))), wrist=K((0, (7, 0)), (.24, (-26, 0)), (.40, (-10, 0)), (.55, (14, 0)), (.7, (7, 0))), roll=6, drag=.06); c.R = c.loose(P(-1, .02), pole=K((0, (-.7, .5, -.3)), (.3, (-.4, .7, -.7)), (.7, (-.7, .5, -.3))), wrist=K((0, (9, 0)), (.24, (-24, 0)), (.40, (-8, 0)), (.55, (15, 0)), (.7, (9, 0))), roll=6, drag=.06); c.hl = c.hr = c.hand((0, 'relax'), (.18, 'open'), (.42, 'open'), (.7, 'relax'))


@clip(4.0)
def fix(c): # shoving a stuck truck: two heaves, the back foot finds new ground between them
    d = c.k((0, 0), (.15, 0), (.55, 1), (1.25, .92), (1.65, 0), (2.10, 0), (2.50, 1), (3.30, .94), (3.68, 0), flow=0); shake = c.drift(120, 1., 8, 14) * d
    c.fl, c.fr = c.foot((0, 4, -.165, .135, 8)), c.foot((.02, 1.70, -.50, -.13, -16), (2.02, 3.72, -.525, -.125, -14), lift=.05, pitch=10); c.fr['pitch'] += 30 + 12 * d; c.fl['pitch'] += 0 * d
    c.pel += np.stack([-.125 + .065 * d + .002 * shake, .012 - .02 * d + .010 * c.sin(1, 1), -.155 + .042 * d + .002 * shake], 1); c.hips += np.stack([2 * c.sin(1, 1, .1), 26 + 5 * d, -5 + 3 * d], 1); c.chest += np.stack([-2.5 * c.sin(1, 1, .15) + .5 * shake, 38 + 9 * c.late(d, .05), 4 - 5 * d], 1); c.head += np.stack([3 * c.sin(1, 1, .2), 14 + 22 * c.late(d, .10) + .8 * shake, 5 * c.sin(1, 1, .3)], 1); c.shrug += (5 * d)[:, None]
    for q, sg, f, l in (('l', 1, .515, .20), ('r', -1, .515, .215)): setattr(c, q.upper(), c.reach((f, l * sg, 1.0 - .01 * sg), (.42, .10 * sg, .90), (.90, 0, -.42), pole=(-.35, .85, -.6), on='world'))
    c.hl = c.hr = c.hand((0, 'soft'), (.5, 'open'), (1.2, 'open'), (1.8, 'soft'), (2.5, 'open'), (3.3, 'open')); c.props.append(box((.535, -.55, .45), (.58, .55, 1.06)))


# ---------------------------------------------------------------- the drum lorry: 0.40 m sticks, 0.08 of it behind the palm, leaning 55 degrees from the thumb side towards the fingers
STICK, GRIP = 55, .32


def on_stick(c, q, S, palm):
    """Fingers and palm for a fist round a drumstick that points along S."""
    S = unit(S); N = np.zeros((c.m, 3)) + np.asarray(palm, float); N = unit(N - dot(N, S)[:, None] * S); P = np.cross(N, S) if q == 'r' else np.cross(S, N); return math.sin(math.radians(STICK)) * S + math.cos(math.radians(STICK)) * P, N


def drumming(c, q, hits, skin, dive, high, cock, palm, pole, arc=(0, 0, 0)):
    """One arm: strikes at (time, strength). skin: where the tip lands, dive: stick direction there; high: palm when raised, cock: stick direction there."""
    T, A = np.array([h[0] for h in hits]), np.array([h[1] for h in hits]); T3, A3 = np.concatenate([T - c.sec, T, T + c.sec]), np.tile(A, 3); j = np.searchsorted(T3, c.t + 1e-9); gap = T3[j] - T3[j - 1] - .034; a, b = np.maximum(c.t - T3[j - 1] - .017, 0), np.maximum(T3[j] - c.t - .017, 0) # the tip rests on the skin for one frame
    w = np.minimum(.17, gap * .45); h = A3[j] * np.minimum(ease(a / (gap - w)) if 1 else 0, (b / w) ** 1.35); h = np.minimum(h, A3[j]); snap = np.clip(h, 0, 1) ** .62; skin, dive, high, cock = (np.asarray(x, float) for x in (skin, unit(np.asarray(dive, float)), high, unit(np.asarray(cock, float))))
    S = unit(dive * (1 - snap)[:, None] + cock * snap[:, None] + np.sin(math.pi * snap)[:, None] * UP * .25); F, N = on_stick(c, q, S, palm); low = skin - dive * GRIP - unit(np.asarray(palm, float) - (np.asarray(palm, float) @ dive) * dive) * .012; P = low + (high - low) * h[:, None] + np.sin(math.pi * np.clip(h, 0, 1))[:, None] * np.asarray(arc, float)
    d = np.abs(c.t[:, None] - T[None]); c.beats[q] = h, np.minimum(d, c.sec - d).argmin(1); c.held.append((q, ('stick',))); c.tips += [(q, t % c.sec, skin) for t in T]; setattr(c, q.upper(), c.reach(P, F, N, pole=pole, on='world')); setattr(c, 'h' + q, c.hand('grip')); return h


@clip(2.5)
def dhol(c): # the drum lies crossways in front; sticks come in on the two skins from the sides: left, right, left, right-right
    beat = .625; c.fl, c.fr = c.foot((0, 2.5, .115, .175, 16)), c.foot((0, 2.5, .075, -.175, -18)); b, g = (lambda ph: np.cos(2 * math.pi * (c.t / beat - ph))), (lambda ph: np.cos(2 * math.pi * (c.t / (2 * beat) - ph)))
    c.pel += np.stack([-.035 + .006 * b(.2), .030 * g(.0), -.060 - .034 * b(.02) - .010 * b(.52) * 0], 1); c.hips += np.stack([4.5 * g(.02), 3 + 3 * b(.05), 5 * g(.08)], 1); s = c.sin(1, 1)
    c.chest += np.stack([-5.5 * g(.08) + 1.5 * s, 1 + 4.5 * b(.10), 9 * g(.05)], 1); c.head += np.stack([7 * g(.18) + 3 * s, -1 + 7 * b(.17), 9 * c.sin(1, 1, .1) + 5 * g(.15)], 1)
    hl = drumming(c, 'l', [(0, .95), (.625, .72), (1.25, 1.05), (1.875, .75)], (.470, .312, .985), (.66, -.66, -.36), (.185, .470, 1.485), (.30, -.12, .95), (-.30, -.72, -.62), (-.5, .55, -.65), (.02, .06, 0))
    hr = drumming(c, 'r', [(.3125, .85), (.9375, .85), (1.09375, .30), (1.5625, .8), (2.1875, 1.0), (2.34375, .30)], (.470, -.312, .985), (.66, .66, -.36), (.175, -.465, 1.500), (.28, .12, .95), (-.30, .72, -.62), (-.5, .55, -.65), (.02, -.06, 0))
    c.shrug += np.stack([5 * hl - 1, 5 * hr - 1], 1); c.props += [rod(V(.49, -.31, .96), V(.49, .31, .96), .205, 18), rod(V(.49, -.12, .96), V(.49, .12, .96), .25, 18)]; c.keep = lambda X: np.maximum(np.abs(X[..., 1]) - .31, np.hypot(X[..., 0] - .49, X[..., 2] - .96) - .25)


@clip(2.5)
def nagara(c): # a big kettle drum: one arm up while the other comes down on the near half of the skin
    beat = .625; c.fl, c.fr = c.foot((0, 2.5, .120, .185, 14)), c.foot((0, 2.5, -.060, -.190, -26)); b, g = (lambda ph: np.cos(2 * math.pi * (c.t / beat - ph))), (lambda ph: np.cos(2 * math.pi * (c.t / (2 * beat) - ph))); s = c.sin(1, 1)
    c.pel += np.stack([-.075 + .012 * b(.05), -.030 * g(.95), -.065 - .036 * b(.03)], 1); c.hips += np.stack([-4 * g(.98), 8 + 5 * b(.04), 8 * g(.95)], 1); c.chest += np.stack([4.5 * g(.02) + 1.5 * s, 11 + 8 * b(.08), 17 * g(.98)], 1); c.head += np.stack([-4 * g(.12) + 3 * s, 7 + 8 * b(.15), 6 * g(.05) + 6 * c.sin(1, 1, .2)], 1)
    skin = lambda f, l: (f, l, .88 - (f - .26) / 6 + .006); hr = drumming(c, 'r', [(0, .95), (1.25, 1.05)], skin(.64, -.10), (.80, .42, -.42), (.130, -.290, 1.600), (-.26, .10, .95), (-.20, .42, -.88), (-.60, .42, -.70), (.07, -.02, 0)); hl = drumming(c, 'l', [(.625, 1.0), (1.875, .92)], skin(.62, .12), (.80, -.42, -.42), (.125, .300, 1.585), (-.24, -.10, .95), (-.20, -.42, -.88), (-.60, .42, -.70), (.07, .02, 0))
    c.shrug += np.stack([6 * hl - 2, 6 * hr - 2], 1); n = unit(V(1 / 6, 0, 1)); mid = V(.86, 0, .78); c.props += [rod(mid - n * .06, mid, .60, 26), rod(V(.86, 0, .30), mid - n * .06, .42, 20)]; c.keep = lambda X: np.where(np.hypot(X[..., 0] - .86, X[..., 1]) < .60, (X[..., 2] - (.88 - (X[..., 0] - .26) / 6)), .5)
# </clips>


def export(body):
    """The still body and skeleton from Blender's own exporter, then every clip as 16-bit rotations at 30 a second."""
    import bpy
    o, a = body.obj, body.arm; bpy.ops.object.select_all(action='DESELECT'); a.name = a.data.name = 'person'; o.name = o.data.name = 'body'
    for x in (o, a): x.hide_set(False); x.select_set(True)
    o.data.materials.clear(); o.data.materials.append(bpy.data.materials.new('person')); o.data.polygons.foreach_set('use_smooth', [True] * len(o.data.polygons)); os.makedirs(OUT, exist_ok=True); path = os.path.join(OUT, 'moves.glb')
    for g in list(o.vertex_groups):
        if g.name not in body.rig.names: o.vertex_groups.remove(g)
    for v in o.data.vertices:
        for g in v.groups: g.weight = float(body.W[v.index, body.rig.i[o.vertex_groups[g.group].name]])
    bpy.ops.export_scene.gltf(filepath=path, export_format='GLB', use_selection=True, export_yup=True, export_animations=False, export_skins=True, export_all_influences=False, export_texcoords=False, export_materials='EXPORT', export_def_bones=False)
    raw = open(path, 'rb').read(); n = struct.unpack('<I', raw[12:16])[0]; J = json.loads(raw[20:20 + n]); buf = bytearray(raw[28 + n:]); node = {x.get('name'): k for k, x in enumerate(J['nodes'])}; J['animations'] = []; seen, view = {}, {}; names = body.rig.names; pv = names.index('pelvis')

    def put(arr, kind, comp, norm=False, ends=False):
        key = (kind, arr.tobytes())
        if key in seen: return seen[key]
        while len(buf) % 4: buf.append(0)
        d = {'bufferView': view['i'], 'byteOffset': len(buf) - view['at'], 'componentType': comp, 'count': len(arr), 'type': kind}; buf.extend(key[1]); seen[key] = len(J['accessors'])
        if norm: d['normalized'] = True
        if ends: d['min'], d['max'] = [float(arr.min())], [float(arr.max())]
        J['accessors'].append(d); return len(J['accessors']) - 1
    rest = {}
    for b in names: q = J['nodes'][node[b]].get('rotation', [0, 0, 0, 1]); rest[b] = np.array([q[3], q[0], q[1], q[2]])
    mul = lambda a, b: np.stack([a[..., 0] * b[..., 0] - dot(a[..., 1:], b[..., 1:]), *np.moveaxis(a[..., :1] * b[..., 1:] + b[..., :1] * a[..., 1:] + np.cross(a[..., 1:], b[..., 1:]), -1, 0)], -1); note = {}
    for name, make in CLIPS.items():
        if name in ('rest', 'shapes'): continue
        c = make(); D, H, _ = body.rig.solve(c); Q, T = body.rig.local(D, H)
        if c.loop: Q, T, H = np.concatenate([Q, Q[:1]]), np.concatenate([T, T[:1]]), np.concatenate([H, H[:1]])
        while len(buf) % 4: buf.append(0)
        view['i'], view['at'] = len(J['bufferViews']), len(buf); J['bufferViews'].append({'buffer': 0, 'byteOffset': len(buf)})
        t = (np.arange(c.n + 1) * c.sec / c.n).astype('<f4'); full, two = put(t, 'SCALAR', 5126, ends=True), put(t[[0, -1]], 'SCALAR', 5126, ends=True); S, Ch = [], []; ev = np.unique(np.append(np.arange(0, c.n + 1, 2), c.n)); half = put(t[ev], 'SCALAR', 5126, ends=True) # fingers move slowly: every second frame is enough
        for k, b in enumerate(names):
            q = unit(mul(rest[b], Q[:, k])); s = 1
            for f in range(1, len(q)): q[f] *= -1 if q[f] @ q[f - 1] < 0 else 1
            still = np.abs(q - q[0]).max() < 6e-4; q = np.round(np.stack([q[:, 1], q[:, 2], q[:, 3], q[:, 0]], 1) * 32767).astype('<i2'); fine = b[:-5] in FINGERS; S.append({'input': two if still else half if fine else full, 'output': put(q[[0, -1]] if still else q[ev] if fine else q, 'VEC4', 5122, True)}); Ch.append({'sampler': len(S) - 1, 'target': {'node': node[b], 'path': 'rotation'}})
        w, x, y, z = rest['pelvis']; R = np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - w * z), 2 * (x * z + w * y)], [2 * (x * y + w * z), 1 - 2 * (x * x + z * z), 2 * (y * z - w * x)], [2 * (x * z - w * y), 2 * (y * z + w * x), 1 - 2 * (x * x + y * y)]])
        S.append({'input': full, 'output': put((np.array(J['nodes'][node['pelvis']]['translation']) + T @ R.T).astype('<f4'), 'VEC3', 5126)}); Ch.append({'sampler': len(S) - 1, 'target': {'node': node['pelvis'], 'path': 'translation'}}); J['animations'].append({'name': name, 'samplers': S, 'channels': Ch}); J['bufferViews'][-1]['byteLength'] = len(buf) - view['at']
        f = c.n // 3; note[name] = {'t': float(t[f]), 'sec': float(t[-1]), 'loop': c.loop, 'at': {b: [round(float(v), 4) for v in (H[f, names.index(b)] @ np.array([[0, 0, 1], [1, 0, 0], [0, 1, 0]]))] for b in ('hand_l', 'hand_r', 'middle_03_r', 'head', 'ball_l', 'ball_r')}}
    while len(buf) % 4: buf.append(0)
    J['buffers'][0]['byteLength'] = len(buf); js = json.dumps(J, separators=(',', ':')).encode(); js += b' ' * (-len(js) % 4); open(path, 'wb').write(struct.pack('<4sII', b'glTF', 2, 28 + len(js) + len(buf)) + struct.pack('<I4s', len(js), b'JSON') + js + struct.pack('<I4s', len(buf), b'BIN\0') + bytes(buf))
    for q in 'lr': k = names.index('hand_' + q); R = body.rig.R[k].T; F, N = body.rig.hd[q], body.rig.pn[q]; T = np.cross(F, N) * (1 if q == 'r' else -1); a_ = math.radians(STICK); note['hold_' + q] = {'palm': (R @ (body.rig.palm[q] - body.rig.h[k])).round(4).tolist(), 'fingers': (R @ F).round(4).tolist(), 'out_of_palm': (R @ N).round(4).tolist(), 'thumb_side': (R @ T).round(4).tolist(), 'stick': (R @ (math.cos(a_) * T + math.sin(a_) * F)).round(4).tolist()}
    if os.environ.get('NOTE'): json.dump(note, open(os.environ['NOTE'], 'w'))
    print(f'EXPORT moves.glb {os.path.getsize(path) / 1e6:.2f} MB, {len(J['animations'])} clips, {len(names)} bones, {len(body.tri)} triangles, hip height {body.rig.h[body.rig.i["thigh_l"]][2]:.4f}, pelvis {body.rig.h[pv][2]:.4f}, tall {body.v[:, 2].max():.3f}')


def main():
    args = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else ['check']; body = Body(); do = args[0]
    if do == 'info':
        X, r = body.v, body.rig
        for u in (1.45, 1.35, 1.25, 1.15, 1.05, .95, .85, .75): t = X[(np.abs(X[:, 2] - u) < .03) & body.g['trunk']]; print('at height %.2f: front %.3f back %.3f side %.3f' % (u, t[:, 0].max(), t[:, 0].min(), t[:, 1].max()))
        for q in 'lr': print(q, 'palm', r.palm[q], 'faces', r.pn[q], 'fingers', r.hd[q])
        h = X[body.g['hand_l']] - r.palm['l']; n, d = r.pn['l'], r.hd['l']; s = np.cross(d, n); near = np.hypot(h @ d, h @ s) < .02; print('palm surface along its normal:', np.sort((h @ n)[near])); print('head top', X[:, 2].max(), 'head front', X[X[:, 2] > 1.5][:, 0].max(), 'back', X[X[:, 2] > 1.5][:, 0].min(), 'side', X[X[:, 2] > 1.5][:, 1].max(), 'toe', X[X[:, 2] < .05][:, 0].max(), 'heel', X[X[:, 2] < .05][:, 0].min()); return
    if do in ('check', 'sheet'):
        i = args.index('--view') if '--view' in args else None; opt = dict(a.split('=') for a in args if '=' in a); globals().__setitem__('HEAD', body.rig.i['head']); names = [a for a in args[1:] if a in CLIPS] or [k for k in CLIPS if k not in ('rest', 'shapes')]
        for n in names:
            c = CLIPS[n](); D, H, note = body.rig.solve(c)
            if do == 'check' or 'both' in opt: check(body, c, D, H, note)
            if do == 'sheet': fr = opt.get('at', '8'); fr = [int(float(x) % (c.n + (not c.loop))) for x in fr.split(',')] if ',' in fr else int(fr); z = opt.get('zoom'); sheet(body, c, os.path.join(opt['to'], opt.get('as', n) + '.png'), D, H, note, fr, [float(x) for x in opt.get('view', '125,180').split(',')], int(opt.get('px', 1280)), (z.split(':')[0], float(z.split(':')[1])) if z else None, float(opt['w']) if 'w' in opt else None)
    if do == 'joint':
        c = CLIPS[args[1]](); D, H, note = body.rig.solve(c)
        for f in range(int(args[3]), int(args[4])): print(f, np.round(H[f, body.rig.i[args[2]]], 3), {k: round(float(v[f]), 3) for k, v in note.items() if v.ndim == 1 and k[-1] == args[2][-1]})
    if do == 'export': export(body)


if __name__ == '__main__': main()
