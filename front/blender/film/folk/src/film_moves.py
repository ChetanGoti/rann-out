# The film version of the people, part 3: how they dance. The solver (spine, shoulders, two-bone limbs, rolling feet, fingers)
# is the game's moves.py; the clips here are new or reworked, solved on each person's own skeleton, so hands really meet and
# feet really stand. Time: film frame f is second (f + LEAD) / FPS of a clip; the camera flies during frames 8..68.
import math, json, os
import numpy as np
import moves as M
from moves import V, unit, ease, ramp, UP, LEFT, FWD, rpy, turn, app, HANDS, Clip, breathe, look, lean

FPS, LEAD, F0, F1 = 24, 24, -4, 76
M.FPS = FPS
SEC = (F1 + LEAD + 8) / FPS
FC = lambda f: (f + LEAD) / FPS          # film frame to clip second
HANDS.update({
    'dance': np.array([(8, 4, 2, 14), (-4, 9, 6, 5), (1, 13, 9, 1), (4, 16, 10, -2), (-2, 14, 9, -8)], float).ravel(),      # long, soft fingers
    'petal': np.array([(20, 14, 8, 10), (14, 24, 12, 3), (2, 14, 9, 1), (-3, 12, 8, -3), (-9, 9, 6, -10)], float).ravel(),     # a fan: first finger bends, the last ones open
    'clapl': np.array([(2, 6, 4, 9), (3, 7, 5, 2), (3, 8, 6, 0), (4, 9, 6, -1), (5, 10, 7, -3)], float).ravel(),
    'clapr': np.array([(8, 10, 8, 14), (9, 12, 8, 4), (9, 13, 8, 1), (10, 14, 8, -1), (11, 15, 9, -4)], float).ravel(),
    'stick': np.array([(30, 34, 28, 4), (44, 62, 34, 2), (52, 70, 36, 0), (56, 72, 36, 0), (58, 70, 34, -2)], float).ravel()})


def clip_(seed=0):
    c = Clip('x', SEC, loop=False, n=int(round(SEC * FPS)))
    c.floor = True
    return c


def at(c, x):
    """A curve as a function of any time."""
    x = np.asarray(x)
    return lambda t: np.array([np.interp(t, c.t, x[:, k]) for k in range(x.shape[1])]).T if x.ndim > 1 else np.interp(t, c.t, x)


def steps(c, yaw, path, beat, wide=.115, first=0., hold=1.22, lift=.055, toe=9, fore=None, kick=None, heel=7, big=None):
    """Feet that step in turn, left right left right, under a body that turns (yaw) and travels (path f, l). beat: seconds a step."""
    Y, P = at(c, yaw), at(c, path)
    n = int(math.ceil((c.sec - first) / beat)) + 3
    pl = {'l': [], 'r': []}
    for k in range(-2, n):
        q = 'l' if k % 2 == 0 else 'r'
        s = 1 if q == 'l' else -1
        a, b = first + k * beat, first + k * beat + beat * hold
        mid = min(max((a + b) / 2, 0), c.sec)
        y = float(Y(mid))
        p = P(mid)
        f = (fore[k % len(fore)] if fore else 0.)
        w = wide if big is None else big[k % len(big)]
        r = math.radians(y)
        pos = (p[0] + math.cos(r) * f - math.sin(r) * w * s, p[1] + math.sin(r) * f + math.cos(r) * w * s)
        pl[q].append((a, b, pos[0], pos[1], y + toe * s))
    out = []
    for q in 'lr':
        L = pl[q]
        # the curve needs a foot planted before the first moment and after the last
        L[0] = (-9, *L[0][1:])
        L[-1] = (L[-1][0], 99, *L[-1][2:])
        F = c.foot(*L, lift=lift, pitch=30)
        up = F['ball'][:, 2]
        F['pitch'] = F['pitch'] + heel * (1 - np.clip(up / .02, 0, 1))
        out.append(F)
    c.fl, c.fr = out


def arms(c, sg, keys, shape, pole=(-.35, .62, -.70), flow=.45, spring=None):
    """keys: (time, (f, out, u), fingers, palm). 'out' and the side values are away from the middle for both arms."""
    m = V(1, sg, 1)
    P = c.k(*[(k[0], V(*k[1]) * m) for k in keys], flow=flow)
    F = c.k(*[(k[0], V(*k[2]) * m) for k in keys], flow=.3)
    N = c.k(*[(k[0], V(*k[3]) * m) for k in keys], flow=.3)
    if spring:
        P = c.spring(P, spring, .75)
    pole = c.k(*[(t, V(*x)) for t, x in pole], flow=.3) if isinstance(pole[0], tuple) else pole
    return c.reach(P, F, N, pole=pole)


def bob(c, beat, first, deep, soft_=.03):
    """The knees give on every step."""
    x = ((c.t - first) / beat) % 1.
    return c.soft(-deep * (.5 + .5 * np.cos(2 * math.pi * (x - .12))), soft_)


def alive(c, seed, k=1.):
    c.head += c.drift(seed, (1.2 * k, 1.2 * k, 1.8 * k))
    c.chest += c.drift(seed + 1, (.8 * k, .8 * k, 1. * k))


# ---------------------------------------------------------------- garba: a turn with one arm high, a clap, a turn back with the other
def dance_a(who):
    c = clip_()
    S = .366
    calm = {'worker_b': .55}.get(who, 1.)
    mir = {'friend_b': -1, 'worker_b': 1}.get(who, 1)
    late = {'friend_b': .18, 'worker_b': .30}.get(who, 0.)
    T = lambda f: FC(f) + late
    yaw = c.k((0, -70), (T(-6), -40), (T(12), 22), (T(30), 78), (T(39), 96), (T(52), 60), (T(70), -18), (T(84), -60), flow=.7) * mir
    if who == 'dance_a':
        yaw = c.k((0, -95), (T(0), -50), (T(14), 10), (T(28), 95), (T(38), 175), (T(50), 262), (T(66), 350), (T(82), 395), flow=.8)
    path = np.zeros((c.m, 2))
    path[:, 1] = c.soft(c.k((0, -.05), (T(20), .07), (T(38), .02), (T(60), -.08), (T(84), .03)), .05) * mir
    steps(c, yaw, path, S, wide=.10, fore=(.05, .0, -.03, .04), lift=.05, heel=12, first=T(2))
    b = c.t / S - (T(2) / S)
    sway = np.sin(math.pi * (b - .15))
    c.pel[:, :2] += path
    c.pel[:, 1] += .030 * sway * np.cos(np.radians(yaw))
    c.pel[:, 0] += -.030 * sway * np.sin(np.radians(yaw)) + .01
    c.pel[:, 2] += -.028 + bob(c, S, T(2), .030)
    hi = c.k((0, 1), (T(24), 1), (T(40), -1), (4.6, -1)) * mir            # which arm is high: 1 the left one
    c.hips = np.stack([5.5 * sway, 2 + 0 * c.t, yaw + 7 * np.sin(math.pi * (b + .3))], 1)
    c.chest = np.stack([-3.5 * c.late(sway, .08) + 9 * c.soft(hi, .08), -7 + 2.5 * np.sin(2 * math.pi * (b + .1)), yaw + 10 * c.soft(hi, .1) + 5 * np.sin(math.pi * (b - .1))], 1)
    c.head = np.stack([-9 * c.soft(hi, .12) - 3 * c.late(sway, .16), -9 - 3 * hi * mir * 0 + 2 * np.sin(2 * math.pi * b), yaw + 16 * c.soft(hi, .12) + 5 * np.sin(math.pi * (b - .3))], 1)
    alive(c, 61, .8)
    H = .26 * (1 - calm)
    up, low, clap = ((.13, .27, 1.86 - H), (.30, -.36, .86), (.40, -.42, -.76)), ((.24, .56, 1.13), (.42, .86, .05), (.40, -.10, .90)), ((.33, .004, 1.40 - H * .4), (.42, .05, .90), (.0, -1., .0))
    a1 = [(0, *up), (T(10), (.15, .25, 1.88 - H), (.34, -.40, .82), (.46, -.36, -.74)), (T(24), (.12, .30, 1.84 - H), (.28, -.30, .88), (.40, -.42, -.70)), (T(34.6), (.36, .16, 1.56 - H * .5), (.50, -.05, .84), (-.05, -.98, -.05)), (T(36.6), *clap), (T(37.3), *clap), (T(43), (.32, .30, 1.30), (.60, .45, .45), (.40, -.55, .60)), (T(54), *low), (T(68), (.20, .58, 1.17), (.36, .88, .10), (.45, -.12, .88)), (4.6, *low)]
    a2 = [(0, *low), (T(12), (.20, .58, 1.17), (.36, .88, .12), (.45, -.10, .88)), (T(26), *low), (T(33), (.34, .28, 1.28), (.60, .30, .60), (.25, -.75, .55)), (T(36.6), *clap), (T(37.3), *clap), (T(43.5), (.30, .22, 1.62 - H * .6), (.45, -.10, .88), (.30, -.80, -.35)), (T(54), *up), (T(67), (.15, .25, 1.88 - H), (.34, -.40, .82), (.46, -.36, -.74)), (4.6, *up)]
    pole = [(0, (-.10, .95, -.25)), (4.6, (-.10, .95, -.25))]
    c.L, c.R = arms(c, 1, a1 if mir > 0 else a2, None, pole), arms(c, -1, a2 if mir > 0 else a1, None, pole)
    h1, h2 = c.hand((0, 'petal'), (T(26), 'dance'), (T(36), 'clapl'), (T(38), 'clapl'), (T(48), 'dance'), (T(56), 'petal')), c.hand((0, 'dance'), (T(28), 'dance'), (T(36), 'clapr'), (T(38), 'clapr'), (T(50), 'petal'), (T(60), 'petal'))
    c.hl, c.hr = (h1, h2) if mir > 0 else (h2, h1)
    s = c.soft(hi, .08)[:, None] * mir
    c.shrug = c.shrug + 5 * (s * V(1, -1) * mir * .5 + .5) - 1
    return c


# ---------------------------------------------------------------- the men's garba: a low lunge with wide arms, up on one leg with a clap overhead
def dance_b(who):
    c = clip_()
    late = {'tank': .30}.get(who, 0.)
    mir = {'tank': -1}.get(who, 1)
    T = lambda f: FC(f) + late
    # which moment: 1 = down and wide, 0 = up with the clap
    dn = c.k((0, 1), (T(-6), .1), (T(6), 1), (T(12), .92), (T(23), 0), (T(27), 0), (T(40), 1), (T(46), .92), (T(57), 0), (T(61), 0), (T(74), 1), (4.6, .9), flow=.3)
    side = c.k((0, -1), (T(6), -1), (T(24), 1), (T(40), .9), (T(58), -1), (T(74), -1)) * mir        # weight: 1 on the left foot
    yaw = c.k((0, 14), (T(8), 20), (T(25), -14), (T(42), -20), (T(59), 14), (T(76), 20)) * mir
    # the free knee comes up beside the clap: right one first
    w = .22
    stand_ = lambda s, x: (x[0], x[1], .0, w * s, 20 * s)
    A = [(-9, T(11)), (T(35), T(99))]
    B = [(-9, T(45)), (T(69), T(99))]
    lr = {1: ('r', 'l'), -1: ('l', 'r')}[mir]
    feet = {}
    for q, X in zip(lr, (A, B)):
        s = 1 if q == 'l' else -1
        F = c.foot(*[stand_(s, x) for x in X], lift=.0, pitch=0)
        t0, t1 = X[0][1], X[1][0]
        u = np.clip((c.t - t0) / (t1 - t0), 0, 1)
        k = np.sin(math.pi * ease(u)) ** 1.0 * (u > 0) * (u < 1)
        F['ball'] = F['ball'] + k[:, None] * V(.20, -.10 * s, .36)
        F['pitch'] = c.soft(34 * k + 14 * np.sin(math.pi * u) * (1 - u), .03)
        F['yaw'] = F['yaw'] + 14 * s * k
        F['swing'] = np.where(k > 0, u, -1)
        feet[q] = F
    c.fl, c.fr = feet['l'], feet['r']
    up = 1 - dn
    c.pel[:, 1] += .105 * c.soft(side, .06) * (.35 + .65 * up)
    c.pel[:, 2] += -.175 * dn + .012 * up
    c.pel[:, 0] += -.02 * dn
    c.hips = np.stack([5 * side * up + 3 * side * dn, 11 * dn - 3 * up, yaw * .6], 1)
    c.chest = np.stack([-7 * c.late(side, .05) * (.5 + .5 * up), c.late(9 * dn - 11 * up, .03), yaw * 1.5], 1)
    c.head = np.stack([-7 * c.late(side, .1), c.late(-3 * dn - 17 * up, .05), yaw * 1.2 + 8 * c.late(side, .1)], 1)
    alive(c, 81, .7)
    c.shrug = c.shrug + (7 * up)[:, None]

    def keys(sg):
        o = .03 if sg * mir > 0 else -.03
        wide, half, top = ((.17, .63, 1.38 + 3 * o), (.18, .90, .38), (.75, -.12, .62)), ((.16, .44, 1.72), (.12, .42, .90), (.62, -.62, .20)), ((.13, .004, 1.97), (.10, .02, 1), (0, -1, 0))
        out = [(0, *wide)]
        for a in (6, 40, 74):
            out += [(T(a), *wide), (T(a + 6), (.14, .62, 1.44 + 2 * o), (.14, .88, .46), (.72, -.20, .62)), (T(a + 12.5), *half), (T(a + 17.6), *top), (T(a + 18.6), *top), (T(a + 25), (.17, .46, 1.70), (.16, .55, .82), (.68, -.50, .30))]
        return [x for x in out if x[0] < 4.7]
    pole = [(0, (-.25, .85, -.55)), (T(6), (-.25, .85, -.55)), (T(24), (.05, 1., -.1)), (T(40), (-.25, .85, -.55)), (T(58), (.05, 1., -.1)), (T(74), (-.25, .85, -.55))]
    c.L, c.R = arms(c, 1, keys(1), None, pole), arms(c, -1, keys(-1), None, pole)
    H_ = [(0, 'dance')] + [(T(a + b), n) for a in (6, 40, 74) for b, n in ((0, 'dance'), (10, 'dance'), (17, 'clapl'), (19, 'clapl'), (26, 'petal'))]
    c.hl = c.hr = c.hand(*[x for x in H_ if x[0] < 4.7])
    return c


# ---------------------------------------------------------------- dandiya: two sticks, struck in front, then thrown wide
def dance_c(who):
    c = clip_()
    late = {'lelo': .22}.get(who, 0.)
    mir = {'lelo': -1}.get(who, 1)
    S = .366
    T = lambda f: FC(f) + late
    side = np.sin(math.pi * (c.t - T(4)) / (2 * S) * 1.0) * mir
    yaw = c.k((0, -20), (T(6), -28), (T(20), 24), (T(37), -26), (T(54), 26), (T(72), -24)) * mir
    path = np.zeros((c.m, 2))
    path[:, 1] = .07 * c.soft(c.k((0, -1), (T(6), -1), (T(20), 1), (T(37), -1), (T(54), 1), (T(72), -1)), .05) * mir
    steps(c, yaw * .8, path, S, wide=.125, fore=(.06, -.03), lift=.07, heel=9, first=T(4), toe=12)
    c.pel[:, :2] += path
    c.pel[:, 2] += -.040 + bob(c, S, T(4), .038)
    w = np.sin(math.pi * ((c.t - T(4)) / S - .1))
    c.hips = np.stack([5 * w, 4 + 0 * w, yaw * .75], 1)
    c.chest = np.stack([-5 * c.late(w, .07) - yaw * .16, -4 + 3 * np.sin(2 * math.pi * (c.t - T(4)) / S), yaw * 1.45], 1)
    c.head = np.stack([-3 * c.late(w, .15) + yaw * .18, -7 + 2 * w, yaw * .9], 1)
    alive(c, 71, .7)
    # high hand and low hand change over at each strike: strikes at 13, 30, 47, 64. Each key: place, where the stick points, where the palm looks
    hi, lo_, st_ = ((.04, .38, 1.90), (-.35, -.10, .93), (.45, -.88, .05)), ((.30, .50, 1.08), (.62, .45, .64), (-.35, -.90, .10)), ((.47, .085, 1.27), (.38, -.42, .82), (-.35, -.90, .05))
    hits = (13, 30, 47, 64)

    def keys(first_high):
        out, h = [(0, *(hi if first_high else lo_))], first_high
        for i, f in enumerate(hits):
            out += [(T(f - 9), *(hi if h else lo_)), (T(f - .3), *st_), (T(f + .6), *st_)]
            h = not h
        return out + [(T(hits[-1] + 10), *(hi if h else lo_)), (4.6, *(hi if h else lo_))]
    c.L, c.R = sticks(c, 1, keys(mir > 0), (-.15, .85, -.60)), sticks(c, -1, keys(mir < 0), (-.15, .85, -.60))
    c.hl = c.hr = c.hand('stick')
    c.sticks = True
    return c


def sticks(c, sg, keys, pole):
    """As arms(), for a fist round a stick: the stick's own direction is given, the fingers follow from it."""
    m = V(1, sg, 1)
    K = lambda i, fl: c.k(*[(k[0], V(*k[i]) * m) for k in keys], flow=fl)
    P, T, N = K(1, .45), unit(K(2, .3)), K(3, .3)
    N = unit(N - (N * T).sum(1, keepdims=True) * T)
    return c.reach(P, np.cross(T, N) if sg > 0 else np.cross(N, T), N, pole=pole)


# ---------------------------------------------------------------- the crew on the roof and the friends below
def cheer(who):
    c = clip_()
    S = .61
    T = FC
    b = (c.t - T(6)) / S
    M.stand(c, .15, fl=.05, fr=-.05, out=14)
    hop = c.soft(np.clip(np.sin(2 * math.pi * (b - .25)), 0, 1) ** 1.2, .02)
    sway = np.sin(math.pi * (b - .1))
    if who == 'dj':        # one arm throws the beat into the air, the other rests on the desk
        c.pel[:, 2] += -.035 + .035 * hop
        c.pel[:, 1] += .035 * sway
        c.fr['pitch'] = c.fr['pitch'] + 20 * hop
        c.hips = np.stack([4 * sway, 4 + 0 * b, 6 + 3 * sway], 1)
        c.chest = np.stack([-7 - 3 * c.late(sway, .07), 5 - 10 * hop, 12 + 5 * sway], 1)
        c.head = np.stack([5 - 4 * c.late(sway, .12), -2 - 12 * c.late(hop, .05), 10 - 6 * sway], 1)
        c.R = c.reach(np.stack([.16 + .06 * hop, -.30 - .04 * hop, 1.62 + .27 * hop], 1), c.k((0, (.25, -.02, .97))), c.k((0, (.96, .10, -.22))), pole=(.05, 1., -.35))
        c.hr = c.hand('dance')
        c.L = c.reach(V(.42, .20, 1.03) + .015 * hop[:, None] * V(0, .3, 1), (.92, -.20, -.25), (-.22, -.10, -.96), pole=(-.45, .75, -.5))
        c.hl = c.hand((0, 'relax'))
        alive(c, 21, 1.)
        return c
    # both arms up, one a little ahead of the other; toes stay on the ground
    c.pel[:, 2] += -.05 + .075 * hop
    c.pel[:, 1] += .03 * sway
    for F, d in ((c.fl, 0), (c.fr, .03)):
        F['pitch'] = F['pitch'] + 27 * c.late(hop, d)
    c.hips = np.stack([4 * sway, 5 - 6 * hop, 8 * sway], 1)
    c.chest = np.stack([-5 * c.late(sway, .07), 4 - 12 * hop, 14 * c.late(sway, .05)], 1)
    c.head = np.stack([4 * c.late(sway, .12), -4 - 14 * c.late(hop, .05), 6 * sway], 1)
    h2 = c.late(hop, .07)
    c.L = c.reach(np.stack([.13 + .03 * hop, .36 + .05 * sway, 1.62 + .22 * hop], 1), (.12, .22, .96), (.92, -.30, -.10), pole=(.0, 1., -.4))
    c.R = c.reach(np.stack([.17 + .03 * h2, -.30 + .05 * sway, 1.56 + .24 * h2], 1), (.30, -.10, .94), (.60, .72, -.12), pole=(-.05, 1., -.45))
    c.hl, c.hr = c.hand('dance'), c.hand('fist')
    c.shrug = c.shrug + (6 * hop)[:, None]
    alive(c, 41, 1.)
    return c


def clap(who):
    c = clip_()
    S = .732 if who != 'mithi' else .80
    late = dict(friend_a=0, mithi=.2, thepla=.42).get(who, 0)
    T = lambda f: FC(f) + late
    b = (c.t - T(4)) / S
    h = {'friend_a': .03, 'thepla': .02, 'mithi': .0}.get(who, 0)
    M.stand(c, .125, fl=.05, fr=-.03, out=12)
    w = c.soft(np.sin(math.pi * (b - .1)), .05)
    hit = np.exp(-((((b + .5) % 1) - .5) / .11) ** 2)
    k = 1. if who != 'mithi' else .6
    lean(c, w, .045 * k, 4.2 * k)
    c.pel[:, 2] += -.012 - .020 * hit * k
    c.pel[:, 0] += .015
    c.fl['pitch'] = c.fl['pitch'] + 17 * k * np.clip(-w, 0, 1)
    c.fr['pitch'] = c.fr['pitch'] + 17 * k * np.clip(w, 0, 1)
    c.hips[:, 1] += 2
    c.hips[:, 2] += 9 * w * k
    c.chest[:, 1] += -3 + 4 * c.late(hit, .03)
    c.chest[:, 2] += -8 * c.late(w, .06) * k + 6
    c.head = np.stack([5 * c.late(w, .13), -5 + 6 * c.late(hit, .06), 8 - 6 * c.late(w, .1)], 1)
    alive(c, {'friend_a': 31, 'thepla': 33, 'mithi': 35}.get(who, 37), 1.2)
    # the right hand does the clapping, the left one waits for it; they meet a little crossed
    op = c.soft(np.clip(.5 - .5 * np.cos(2 * math.pi * b), 0, 1) ** .8, .012)[:, None]
    mid = V(.33, .035, 1.24 + h) + .012 * w[:, None] * V(0, 1, 0)
    c.L = c.reach(mid + op * V(-.01, .115, -.012), unit(V(.62, -.34, .70) + op * V(.06, .20, 0)), unit(V(.10, -.92, -.30) + op * V(.10, 0, .45)), pole=(-.30, .70, -.80))
    c.R = c.reach(mid + op * V(-.03, -.20, .045), unit(V(.80, .28, .52) + op * V(-.05, -.30, .16)), unit(V(-.10, .92, .30) + op * V(.20, 0, -.10)), pole=(-.30, .78, -.70))
    c.hl, c.hr = c.hand('clapl'), c.hand('clapr')
    return c


def idle(who):
    """Seen from behind, looking at the sunset: weight on one leg, a hand on the hip, the other holds the end of her scarf."""
    c = clip_()
    M.stand(c, .105, fl=.0, fr=.09, out=10)
    c.fr['yaw'] = c.fr['yaw'] - 16
    c.fr['ball'] = c.fr['ball'] + V(0, -.03, 0)
    w = 1 + .06 * c.sin(1, 1)
    lean(c, w, .075, 6.0)
    breathe(c, 1, 1.2)
    c.pel[:, 2] += -.006
    c.pel[:, 0] += .0
    c.hips[:, 1] += 1
    c.hips[:, 2] += -4
    c.chest[:, 2] += 6
    c.chest[:, 1] += -2
    c.head += V(-5, -2, 0) + np.stack([0 * c.t, 0 * c.t, c.soft(c.k((0, 20), (1.6, 17), (2.8, 6), (4.6, 4)), .15)], 1)
    c.head += c.drift(5, (.8, .8, 1.2))
    c.L = c.reach(V(.015, .235, .985) + c.drift(21, (.002, .002, .003)), (.62, -.48, -.55), (-.12, -.97, .18), pole=(-.62, .80, -.05), on='hips')
    c.hl = c.hand('hip')
    s = c.spring(c.pel[:, 1], 1.1, .4) - c.pel[:, 1]
    c.R = c.swing(3 - 40 * s + c.drift(11, 1.5), 15 + c.drift(12, 1.2), 24 + c.drift(13, 3), 10, wrist=np.stack([10 + c.drift(14, 3), c.drift(15, 2)], 1), roll=6)
    c.hr = c.hand('relax')
    return c


def selfie(who):
    c = clip_()
    M.stand(c, .10, fl=.10, fr=-.02, out=12)
    w = -1 + .10 * c.sin(1, 1)
    lean(c, w, .065, 5.5)
    c.fl['pitch'] = c.fl['pitch'] + 14
    breathe(c, 1, 1.)
    c.pel[:, 2] += -.012
    bounce = c.sin(1, 5)
    c.chest[:, 2] += 12
    c.chest[:, 1] += -7
    c.chest[:, 0] += 4 + 1.2 * bounce
    c.head += V(9, -5, -9) + 1.4 * c.late(bounce, .1)[:, None] * V(1, .4, 0)
    c.R = c.reach(V(.52, -.34, 1.60) + c.drift(3, (.008, .008, .01)), (.52, -.10, .85), (-.88, .30, .30), pole=(-.1, .75, -.9), on='world')
    c.hr = c.hand('phone')
    c.phone = 'r'
    # the free hand makes a V beside the smile, then opens into a wave
    f = c.k((0, 0), (FC(40), 0), (FC(52), 1), (4.6, 1))[:, None]
    wv = np.sin(2 * math.pi * 1.6 * (c.t - FC(50)))[:, None] * f
    c.L = c.reach(V(.20, .30, 1.55) * (1 - f) + V(.16, .42, 1.70) * f + wv * V(0, .05, 0), unit(V(.10, .06, .99) * (1 - f) + V(.05, .24, .97) * f + wv * V(0, .28, 0)), (.97, -.20, -.10), pole=(-.2, .75, -.9))
    c.hl = c.hand((0, 'vee'), (FC(40), 'vee'), (FC(50), 'dance'))
    alive(c, 51, .8)
    return c


def dhol(who):
    """The game's drummer already hits both skins of the big drum true; here he leans back into it and enjoys it."""
    c = M.CLIPS['dhol']()
    b = 2 * math.pi * c.t / .625
    c.chest[:, 1] += -9 + 1.5 * np.sin(b)
    c.chest[:, 2] += 3 * np.sin(b / 2 + .5)
    c.head += np.stack([5 + 3 * np.sin(b / 2 + 1), -9 + 2 * np.sin(b + .6), 10 + 9 * np.sin(b / 4 + .3)], 1)
    c.fr['pitch'] = c.fr['pitch'] + 15 * np.clip(np.sin(b / 2 + .4), 0, 1)
    c.fl['pitch'] = c.fl['pitch'] + 9 * np.clip(-np.sin(b / 2 + .4), 0, 1)
    c.drum = V(.49, 0, .96)
    return c


CLIPS = dict(dance_a=dance_a, dance_b=dance_b, dance_c=dance_c, cheer=cheer, clap=clap, idle=idle, selfie=selfie, dhol=dhol)
C = np.array([[0, -1, 0], [1, 0, 0], [0, 0, 1.]])


def rig_of(d):
    """The solver's skeleton for one person (arrays from film_person)."""
    return M.Rig(list(d['bones']), np.array(d['parent']), d['head'] @ C.T, d['tail'] @ C.T, C @ d['rot'])


def fit(c, r, n):
    """The clip was written for the neutral body n (names, heads): the same gestures for another build."""
    i = r.i
    leg = r.h[i['pelvis']][2] / n[i['pelvis']][2]
    arm = np.linalg.norm(r.h[i['lowerarm_l']] - r.h[i['upperarm_l']]) + np.linalg.norm(r.h[i['hand_l']] - r.h[i['lowerarm_l']])
    arm = arm / (np.linalg.norm(n[i['lowerarm_l']] - n[i['upperarm_l']]) + np.linalg.norm(n[i['hand_l']] - n[i['lowerarm_l']]))
    c.pel = c.pel * leg
    for F in (c.fl, c.fr):
        F['ball'] = F['ball'] * leg
    o = {'chest': 'upperarm_l', 'hips': 'pelvis', 'head': 'head', 'world': 'upperarm_l'}
    for A in (c.L, c.R):
        if A['kind'] == 'swing':
            continue
        k = i[o[A['on']]]
        a, b = n[k] * V(1, 0, 1), r.h[k] * V(1, 0, 1)
        A['pos'] = b + (A['pos'] - a) * arm
    k = i['upperarm_l']
    go = lambda p: r.h[k] * V(1, 0, 1) + (np.asarray(p) - n[k] * V(1, 0, 1)) * arm
    c.tips = [(q, t, go(p)) for q, t, p in c.tips]
    if hasattr(c, 'drum'):
        c.drum = go(c.drum), arm
    return c


EASE = dict(dance_a=1.5, dance_b=1.6, dance_c=1.7, cheer=1.5, dhol=.7)         # frames


def heavy_arms(r, c, D, H, sg):
    """Arms have weight: no turn of an arm starts or stops within one frame. Body and feet stay as they are."""
    names = list(r.names)
    arm = [k for k, b in enumerate(names) if b[-2:] in ('_l', '_r') and b.split('_')[0] not in ('thigh', 'calf', 'foot', 'ball', 'breast', 'pelvis')]
    o = np.arange(-6, 7)
    g = np.exp(-.5 * (o / sg) ** 2)
    g /= g.sum()
    n = len(D)
    at = np.arange(n)[:, None] + o
    at = at % n if c.loop else np.clip(at, 0, n - 1)
    D, H = D.copy(), H.copy()
    M_ = np.einsum('k,nkbij->nbij', g, D[:, arm][at])
    U, _, V_ = np.linalg.svd(M_)
    U[..., -1] *= np.sign(np.linalg.det(U @ V_))[..., None]
    D[:, arm] = U @ V_
    for k in sorted(arm):              # parents come before children
        p = r.parent[k]
        H[:, k] = H[:, p] + np.einsum('nij,j->ni', D[:, p], r.h[k] - r.h[p])
    return D, H


def solve(d, move, neutral):
    """Everything the later steps need: world turns and places for each film frame F0..F1 (and the run-up before them)."""
    r = rig_of(d)
    c = CLIPS[move](d['who'])
    fit(c, r, neutral)
    D, H, note = r.solve(c)
    if move in EASE:
        D, H = heavy_arms(r, c, D, H, EASE[move])
    Q, L = r.local(D, H)
    ix = np.arange(0, F1 + LEAD + 1)
    ix = ix % c.m if c.loop else np.minimum(ix, c.m - 1)
    return c, r, D[ix], H[ix], Q[ix], L[ix], {k: v[ix] for k, v in note.items() if hasattr(v, '__len__') and len(v) == c.m}      # index 0 is film frame -LEAD
