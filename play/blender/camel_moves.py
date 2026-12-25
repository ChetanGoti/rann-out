# The camel's four clips. Run from camel.py, which gives it the bones. The feet follow a path that slides back at exactly the ground speed,
# and a small solver bends shoulder, elbow, hip and stifle to reach them, whatever the body does above.
TAU = 2 * pi; CO = np.array([[0, 1.0, 0], [-1, 0, 0], [0, 0, 1]]); PAR = {n: q for n, (_, _, q) in BONES.items()}; HE = {n: np.array(a, float) for n, (a, _, _) in BONES.items()}
def rot(p=0, y=0, r=0):
    """pitch lifts the front, yaw turns to the left, roll tips the top to the left."""
    a, b, c, s, u, v = math.cos(p), math.sin(p), math.cos(y), math.sin(y), math.cos(r), math.sin(r); return np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]]) @ np.array([[a, 0, -b], [0, 1, 0], [b, 0, a]]) @ np.array([[1, 0, 0], [0, u, v], [0, -v, u]])
def chain(pose, bone):
    """World turn and shift of a bone in a pose {bone: (matrix or (p, y, r), shift, scale)}."""
    A, t = (np.eye(3), np.zeros(3)) if PAR[bone] is None else chain(pose, PAR[bone]); R, o = norm(pose.get(bone))[:2]; h = HE[bone]; return A @ R, A @ (h + o - R @ h) + t
def norm(q):
    if q is None: return np.eye(3), np.zeros(3), None
    if isinstance(q, np.ndarray): return q, np.zeros(3), None
    if not isinstance(q[0], (tuple, np.ndarray)): return rot(*q), np.zeros(3), None
    return (q[0] if isinstance(q[0], np.ndarray) else rot(*q[0])), np.array(q[1], float) if len(q) > 1 and q[1] is not None else np.zeros(3), q[2] if len(q) > 2 else None
MISS = [0.0]; WHO = []
def leg(pose, s, hind, target, foot, flex, blade=0.0, seed=None):
    """Bend one leg so its fetlock sits on target with the foot at pitch `foot`."""
    up, lo, ca, fo, fet = ('hu', 'ha', 'hc', 'hf', HE['hf' + s]) if hind else ('fu', 'fa', 'fc', 'ff', HE['ff' + s])
    if not hind: pose['sh' + s] = (blade, 0, 0)
    x = np.array(seed if seed is not None else (0, 0, 0), float); par = chain(pose, PAR[up + s])
    def at(q):
        loc = {up + s: (q[0], 0, q[1]), lo + s: (q[2], 0, 0), ca + s: (flex, 0, 0)}; A, t = par
        for n in (up + s, lo + s, ca + s): R = rot(*loc[n]); h = HE[n]; A, t = A @ R, A @ (h - R @ h) + t
        return A @ fet + t, A, loc
    for _ in range(14):
        f0 = at(x)[0] - target
        if np.linalg.norm(f0) < 1e-5: break
        J = np.array([(at(x + np.eye(3)[i] * 1e-4)[0] - target - f0) / 1e-4 for i in range(3)]).T; x = x - np.clip(np.linalg.solve(J.T @ J + 1e-7 * np.eye(3), J.T @ f0), -.25, .25)
    p, A, loc = at(x); ms = float(np.linalg.norm(p - target)); WHO.append((round(ms * 1000), up + s, np.round(p - target, 3).tolist())) if ms > .004 else None; MISS[0] = max(MISS[0], ms); pose.update(loc); pose[fo + s] = A.T @ rot(foot, 0, 0); return x
def bump(u, a=1.0, b=1.0): return math.sin(pi * min(1, max(0, u)) ** a) ** b
def ease(a, b, x): x = min(1, max(0, (x - a) / (b - a))); return x * x * (3 - 2 * x)
def step(ph, fet, D, T, v, lift, off, land, roll_at=.70, mid=0.0, pull=.55):
    """Path of one fetlock through a stride: (place, foot pitch, swing 0..1 or None). ph 0 is the moment the foot comes down."""
    toe, heel = np.array([.135, 0, -fet[2] + .01]), np.array([-.065, 0, -fet[2] + .005])
    def ground(s):
        g = np.array([mid + v * T * D * (.5 - s), 0, 0]); a = -off * ease(roll_at, 1.0, s) + land * (1 - ease(0, .14, s)); piv = toe if a < 0 else heel; return fet + g + piv - rot(a) @ piv - np.array([0, 0, .006 * bump(s, .8)]), a
    ph %= 1
    if ph <= D: p, a = ground(ph / D); return p, a, None
    u = (ph - D) / (1 - D); k = (1 - D) / D; e = .004; p1, a1 = ground(1); p0, a0 = ground(0); m1, m0 = (p1 - ground(1 - e)[0]) / e * k * pull, (ground(e)[0] - p0) / e * k * pull; u2, u3 = u * u, u * u * u
    p = p1 * (2 * u3 - 3 * u2 + 1) + m1 * (u3 - 2 * u2 + u) + p0 * (3 * u2 - 2 * u3) + m0 * (u3 - u2) + np.array([0, 0, lift]) * bump(u, .82, 1.5); a = a1 * (1 - ease(0, .75, u)) - .42 * bump(u, .7) + a0 * ease(.55, 1, u); return p, a, u
def walk_legs(p, t, seeds, T, v, D, lag, lift, off, land, fold, blade, mid=(0, 0), narrow=0.0, sfl=(0.0, .03), pull=.55, ext=.34):
    for s, o, sg in (('.L', 0, 1), ('.R', .5, -1)):
        for hind in (1, 0):
            n = 'hf' if hind else 'ff'; fet = HE[n + s] - np.array([0, sg * narrow, 0]); q, a, u = step(t - o - (0 if hind else lag), fet, D, T, v, lift[hind], off, land, mid=mid[hind], pull=pull); fl = (sfl[1] - ext * min(1.3, abs(q[0] - fet[0]) / .45) ** 2 if hind else sfl[0]) + (0 if u is None else (fold[1] * bump(u, .72, 1.25) if hind else -fold[0] * bump(u, .70, 1.25)))
            seeds[n + s] = leg(p, s, hind, q, a, fl, blade * (q[0] - fet[0]) / .45, seeds.get(n + s))
def level(p, k=.9, want=0.0):
    """Keep the head level while the neck moves under it."""
    p['head'] = (want - k * sum(norm3(p.get(n))[0] for n in ('root', 'chest', 'neck1', 'neck2', 'neck3', 'neck4')), -.75 * sum(norm3(p.get(n))[1] for n in ('chest', 'neck1', 'neck2', 'neck3', 'neck4')), -.8 * sum(norm3(p.get(n))[2] for n in ('root', 'chest', 'neck1', 'neck2')))
def norm3(q): return (0, 0, 0) if q is None else q[0] if isinstance(q[0], tuple) else q
def blink(k): return ((0, 0, 0), (0, 0, -.0215 * k), (1, 1 + .055 * math.sin(k * pi * .75), 1))
def chew(w, k=1.0): return (-.010 * k - .020 * k * math.cos(w), .075 * k * math.sin(w), .05 * k * math.sin(w))

SEED = {}
def walk(t):
    c = lambda n, ph: math.cos(TAU * n * (t - ph)); T = 1.75; p = {}
    p['root'] = ((.010 * c(2, .30), 0, .018 * c(1, .37)), (.008 * c(2, .10), .026 * c(1, .37), -.030 + .013 * c(2, .37))); p['hip'] = (.012 * c(2, .06), -.050 * c(1, 0), -.055 * c(1, .31)); p['chest'] = (-.010 * c(2, .18), -.040 * c(1, .12), -.045 * c(1, .43))
    p['hump'] = ((.030 * c(2, .50), 0, .055 * c(1, .50)), (0, .006 * c(1, .52), 0)); p['belly'] = ((0, 0, 0), (0, .012 * c(1, .50), .009 * c(2, .50)), (1, 1 + .012 * c(2, .5), 1))
    p['neck1'] = (-.010 + .055 * c(2, .46), -.045 * c(1, .40), .010 * c(1, .4)); p['neck2'] = (.050 * c(2, .50), -.040 * c(1, .44), 0); p['neck3'] = (-.045 * c(2, .54), .030 * c(1, .48), 0); p['neck4'] = (-.055 * c(2, .58), .035 * c(1, .52), 0); level(p, .85, -.02 + .018 * c(2, .66))
    p['tail1'] = (.03 * c(2, .1), 0, .11 * c(1, .12)); p['tail2'] = (.04 * c(2, .2), 0, .15 * c(1, .22)); p['ear.L'] = (.05 * c(2, .3), .06 * c(1, .1), 0); p['ear.R'] = (.05 * c(2, .35), .06 * c(1, .6), 0); p['jaw'] = chew(TAU * 2 * t, .30); p['lid'] = blink(.30)
    walk_legs(p, t, SEED.setdefault('w', {}), T, .80, .62, .11, (.055, .035), .55, .10, (1.02, .62), .17, mid=(.02, -.03), narrow=.022); return p
def trot(t):
    c = lambda n, ph: math.cos(TAU * n * (t - ph)); T = 16 / 24; p = {}
    p['root'] = ((.030 * c(2, .26), 0, .030 * c(1, .20)), (0, .034 * c(1, .20), -.082 - .036 * c(2, .21))); p['hip'] = (.045 * c(2, .12), -.085 * c(1, .98), -.060 * c(1, .20)); p['chest'] = (-.035 * c(2, .16), -.070 * c(1, .05), -.050 * c(1, .24))
    p['hump'] = ((.075 * c(2, .42), 0, .105 * c(1, .36)), (0, .012 * c(1, .4), -.010 * c(2, .4))); p['belly'] = ((0, 0, 0), (0, .018 * c(1, .36), -.020 * c(2, .36)), None)
    p['neck1'] = (-.16 + .060 * c(2, .30), -.030 * c(1, .28), 0); p['neck2'] = (-.20 + .060 * c(2, .36), -.040 * c(1, .32), 0); p['neck3'] = (-.10 - .050 * c(2, .40), .030 * c(1, .36), 0); p['neck4'] = (-.04 - .060 * c(2, .44), .035 * c(1, .40), 0); level(p, .88, .02 + .03 * c(2, .5))
    p['tail1'] = (-.75 + .10 * c(2, .3), 0, .16 * c(1, .1)); p['tail2'] = (-.35 + .22 * c(2, .45), 0, .25 * c(1, .25)); p['ear.L'] = (-.35, -.25, 0); p['ear.R'] = (-.35, .25, 0); p['jaw'] = (-.10 + .02 * c(2, .4), 0, 0); p['lid'] = blink(.12)
    walk_legs(p, t, SEED.setdefault('t', {}), T, 4.6, .33, .05, (.20, .13), .80, .16, (1.55, .80), .30, mid=(.05, -.05), narrow=.035, pull=.16, ext=.46); return p
def win(t, a, b): return ease(a, a + (b - a) * .4, t) * (1 - ease(a + (b - a) * .55, b, t))
def flick(t, at, d=.012): return sum(math.exp(-((t - a) / d) ** 2) for a in at)
def life(t, p, looks, k=1.0):
    """What a resting camel does: breathe, chew, look round, flick an ear, blink."""
    w = TAU * t; br = math.sin(2 * w); lk = sum(a * win(t, *e) for a, e in looks); up = sum(abs(a) * win(t, *e) for a, e in looks); ch = 1 - .85 * win(t, .30, .47) - .9 * win(t, .66, .76)
    p['belly'] = ((0, 0, 0), (0, 0, -.004 * br), (1 + .006 * br, 1 + .026 * br, 1 + .008 * br)); q = {n: norm3(p.get(n)) for n in ('neck1', 'neck2', 'neck3', 'neck4')}; add = {'neck1': (.012 * br - .02 * up, .16 * lk, 0), 'neck2': (-.010 * br + .05 * up, .26 * lk, -.04 * lk), 'neck3': (.012 * math.sin(w * 3 + 1), .34 * lk + .02 * math.sin(w), 0), 'neck4': (.03 * up, .30 * lk, 0)}
    for n in q: p[n] = tuple(q[n][i] + k * add[n][i] for i in range(3))
    p['jaw'] = chew(10 * w, ch); e = flick; p['ear.L'] = (-.25 * e(t, (.215, .24, .81)), .55 * e(t, (.215, .24, .62, .81)) + .10 * lk, .3 * e(t, (.24, .62))); p['ear.R'] = (-.25 * e(t, (.45, .56, .585)), -.55 * e(t, (.45, .56, .585, .82)) + .10 * lk, -.3 * e(t, (.56,))); p['lid'] = blink(min(1, .30 + 1.0 * e(t, (.12, .335, .36, .63, .90), .011)))
    return lk
def idle(t):
    w = TAU * t; p = {}; sh = win(t, .25, .80); p['root'] = ((0, 0, .010 * (sh - .5)), (0, .030 * (sh - .45), -.012 - .004 * math.sin(2 * w))); p['hip'] = (0, .012 * sh, -.050 * (sh - .3)); p['chest'] = (.004 * math.sin(2 * w), 0, -.014 * (sh - .4)); p['hump'] = ((0, 0, .02 * (sh - .5)), None)
    p['neck1'] = (-.02, 0, 0); p['neck2'] = (.0, 0, 0); lk = life(t, p, ((.62, (.16, .56)), (-.42, (.60, .94)))); level(p, .8, -.03 + .012 * math.sin(10 * w)); a, b, c = p['head']; p['head'] = (a, .22 * lk, c + .10 * lk)
    f = flick(t, (.30, .345, .70, .74), .017) - flick(t, (.322, .37, .72, .765), .017); p['tail1'] = (0, 0, .30 * f + .02 * math.sin(w)); f = flick(t, (.313, .358, .713, .753), .017) - flick(t, (.335, .383, .733, .778), .017); p['tail2'] = (0, 0, .55 * f + .03 * math.sin(w)); s = SEED.setdefault('i', {})
    for x in ('.L', '.R'):
        for hind in (0, 1): n = ('hf' if hind else 'ff') + x; s[n] = leg(p, x, hind, HE[n], 0, .02 * hind, 0, s.get(n))
    return p
def sit(t):
    w = TAU * t; p = {'root': ((.022, 0, .02), (0, 0, -.985 + .002 * math.sin(2 * w))), 'hip': (.045, 0, .01), 'hump': (0, 0, .03), 'neck1': (.10, 0, 0), 'neck2': (.12, 0, 0), 'neck3': (.02, 0, 0), 'neck4': (-.06, 0, 0), 'tail1': (.62, 0, .10), 'tail2': (-.45, 0, .10 + .25 * flick(t, (.30, .72), .02))}
    lk = life(t, p, ((.55, (.14, .54)), (-.5, (.58, .92))), .9); level(p, .8, -.02 + .012 * math.sin(10 * w)); a, b, c = p['head']; p['head'] = (a, .2 * lk, c + .08 * lk)
    for s, k in (('.L', 1), ('.R', -1)):
        p['sh' + s] = (-.10, 0, 0); p['fu' + s] = (-.34, 0, -.10 * k); p['fa' + s] = (1.86, 0, .10 * k); p['fc' + s] = (-2.80, 0, 0); p['ff' + s] = (-1.32, 0, 0); p['hu' + s] = (.36, 0, -.13 * k); p['ha' + s] = (-1.27, 0, .06 * k); p['hc' + s] = (2.42, 0, 0); p['hf' + s] = (-1.42, 0, 0)
    return p


def clip2(name, frames, pose, st=1, fps=24):
    """Key a looping clip from pose(t), t in 0..1; the first and last frame are the same."""
    bpy.context.scene.render.fps = fps; act = bpy.data.actions.new(name); arm.animation_data_create() if arm.animation_data is None else None; arm.animation_data.action = act; rest = {b.name: np.array(b.bone.matrix_local.to_3x3()) for b in arm.pose.bones}; MISS[0] = 0; last = {}
    for f in list(range(0, frames, st)) + [frames]:
        ps = pose((f % frames) / frames)
        for b in arm.pose.bones:
            R, off, sc = norm(ps.get(b.name)); M = rest[b.name]; B = CO @ R @ CO.T; q = Matrix((M.T @ B @ M).tolist()).to_quaternion()
            if b.name in last and q.dot(last[b.name]) < 0: q.negate()
            last[b.name] = q; b.rotation_mode = 'QUATERNION'; b.rotation_quaternion = q; b.keyframe_insert('rotation_quaternion', frame=f)
            if b.name in ('root', 'belly', 'hump', 'lid'): b.location = Vector((M.T @ CO @ off).tolist()); b.keyframe_insert('location', frame=f)
            if b.name in ('belly', 'lid'): s = np.abs(M.T @ CO @ np.diag(sc or (1, 1, 1)) @ CO.T @ M).diagonal(); b.scale = s.tolist(); b.keyframe_insert('scale', frame=f)
    print('  worst', sorted(WHO)[-4:], len(WHO)); WHO.clear(); print('CLIP', name, frames, 'frames, worst reach miss', round(MISS[0] * 1000, 1), 'mm'); tr = arm.animation_data.nla_tracks.new(); tr.name = name; k = tr.strips.new(name, 0, act); k.name = name; tr.mute = True; arm.animation_data.action = None
def show(name, t):
    act = bpy.data.actions[name]; arm.animation_data.action = act; arm.animation_data.action_slot = act.slots[0]; f = act.frame_range[1] * t; bpy.context.scene.frame_set(int(f), subframe=f - int(f))
for f, n in ((walk, 42), (trot, 16), (idle, 24), (sit, 1)): [f(i / n) for i in range(n)]       # settle the solver before the first key
clip2('walk', 42, walk); clip2('trot', 16, trot); clip2('idle', 192, idle, 2); clip2('sit', 192, sit, 2)
for b in arm.pose.bones: b.rotation_quaternion = (1, 0, 0, 0); b.location = (0, 0, 0); b.scale = (1, 1, 1)
