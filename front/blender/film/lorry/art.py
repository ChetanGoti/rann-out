# Paints every hand painted board of the lorry at high resolution: colour and paint height, one file per board.
# Everything is drawn here with a small brush engine; nothing is loaded. python: art.paint_all(folder)
import numpy as np, math, os, time
pi = math.pi
c3 = lambda *c: np.array(c, np.float32)
# deep, sun-warmed sign painter's enamels (display values)
CREAM, PALE, RUST, BRICK, OCHRE, SAND = c3(.90, .76, .50), c3(.97, .90, .71), c3(.52, .10, .055), c3(.76, .20, .07), c3(.93, .56, .07), c3(.84, .56, .24)
SAGE, TEAL, DEEPT, UMBER, ROSE, RED, INDIGO = c3(.29, .45, .13), c3(.02, .41, .46), c3(.02, .16, .20), c3(.105, .045, .03), c3(.90, .42, .33), c3(.66, .035, .035), c3(.09, .11, .44)
# board: units wide, units high, pixels per unit
REG = {'bayA': (424, 180, 9), 'bayB': (424, 180, 9), 'parA': (640, 180, 7), 'parB': (640, 180, 7), 'disc': (176, 176, 12), 'crown': (430, 170, 10), 'gate': (404, 170, 10), 'flap': (182, 170, 6), 'door': (380, 340, 8), 'vase': (160, 340, 9),
       'b1': (1024, 38, 8), 'b2': (1024, 38, 8), 'b3': (1024, 38, 8), 'b4': (1024, 44, 8)}
SS = 2


def catmull(p, closed=False, n=10):
    p = np.array(p, float); m = len(p); out = []; t = (np.arange(n * 3) / (n * 3))[:, None]
    for i in range(m if closed else m - 1):
        q = [p[(i + k) % m] if closed else p[max(0, min(m - 1, i + k))] for k in (-1, 0, 1, 2)]
        out.append(.5 * (2 * q[1] + (q[2] - q[0]) * t + (2 * q[0] - 5 * q[1] + 4 * q[2] - q[3]) * t * t + (3 * q[1] - q[0] - 3 * q[2] + q[3]) * t ** 3))
    if not closed: out.append(p[-1:])
    return np.concatenate(out)


def streaks(seed, ax, ay, n=1024):
    """Tileable noise drawn out along x like the marks of a hog hair brush."""
    r = np.random.default_rng(seed).normal(size=(n, n)); fx, fy = np.meshgrid(np.fft.fftfreq(n) * n, np.fft.fftfreq(n) * n); f = np.exp(-((fx / ax) ** 2 + (fy / ay) ** 2)) * (1 + 1.5 * np.exp(-((fx / ax * 3) ** 2 + (fy / ay * 3) ** 2)))
    a = np.fft.ifft2(np.fft.fft2(r) * f).real; return (a / a.std()).astype(np.float32)


class Sheet:
    """A canvas with a pen. Points are in units of the current board, x right, y down."""
    BR = None
    def reg(s, name):
        s.w, s.h, s.k = REG[name]; s.S = s.k * SS; s.W, s.H = s.w * s.S, s.h * s.S; s.img = np.zeros((s.H, s.W, 3), np.float32); s.hgt = np.zeros((s.H, s.W), np.float32); s.tr = lambda p: p; s.name = name; s.n = 0; s.rng = np.random.default_rng(abs(hash(name)) % 1 + len(name) * 7 + ord(name[-1]))
        if Sheet.BR is None: Sheet.BR = streaks(3, 14, 190)
        return s
    def warp(s, p):  # a hand is never quite steady; the wobble repeats across a border strip
        x, y = p[:, 0], p[:, 1]; k = 2 * pi / s.w; return p + np.stack([.30 * np.sin(y * .21 + 1) + .22 * np.sin(k * 9 * x + y * .1), .32 * np.sin(k * 11 * x + 2) + .2 * np.sin(k * 23 * x + y * .17)], 1)
    def fill(s, pts, col, col2=None, a=None, b=None, k=1.0, dirn=None, thick=1.):
        """Fill a shape with brushed paint; with col2 the colour runs from point a to point b."""
        p = np.array(s.tr(np.array(pts, float)), float); q = np.roll(p, -1, 0); ln = np.linalg.norm(q - p, axis=1)
        if len(p) < 12 and ln.max() > 8: p = np.concatenate([p[i] + (q[i] - p[i]) * (np.arange(max(1, int(ln[i] / 6))) / max(1, int(ln[i] / 6)))[:, None] for i in range(len(p))])
        ext = p.max(0) - p.min(0); p = s.warp(p) * s.S; x0, x1 = int(max(0, math.floor(p[:, 0].min()))), int(min(s.W, math.ceil(p[:, 0].max()) + 1)); y0, y1 = int(max(0, math.floor(p[:, 1].min()))), int(min(s.H, math.ceil(p[:, 1].max()) + 1))
        if x1 <= x0 or y1 <= y0: return
        T = np.zeros((y1 - y0, x1 - x0 + 1), np.int16); q = np.roll(p, -1, 0)
        for (ax, ay), (bx, by) in zip(p, q):
            if ay == by: continue
            d = 1 if by > ay else -1; lo, hi = (ay, by) if d > 0 else (by, ay); r0, r1 = max(y0, math.ceil(lo - .5)), min(y1 - 1, math.ceil(hi - .5) - 1)
            if r1 < r0: continue
            r = np.arange(r0, r1 + 1); x = ax + (r + .5 - ay) * (bx - ax) / (by - ay); np.add.at(T, (r - y0, np.clip(np.ceil(x - .5).astype(int) - x0, 0, x1 - x0)), d)
        yy, xx = np.nonzero(np.cumsum(T, 1)[:, :-1]); del T
        if not len(yy): return
        X, Y = (xx + x0).astype(np.float32), (yy + y0).astype(np.float32); s.n += 1
        if dirn is None:
            if col2 is not None and a is not None: A_, B_ = [np.array(s.tr(np.array([z], float)))[0] for z in (a, b)]; dirn = math.atan2(B_[1] - A_[1], B_[0] - A_[0])
            else: dirn = 0 if ext[0] >= ext[1] else pi / 2
        c_, s_ = math.cos(dirn), math.sin(dirn); f = 1024 / (62. * s.S); ox, oy = (s.n * 397) % 1024, (s.n * 211) % 1024; U = ((X * c_ + Y * s_) * f + ox).astype(np.int32) & 1023; V = ((-X * s_ + Y * c_) * f * 1.6 + oy).astype(np.int32) & 1023; br = Sheet.BR[V, U]
        if col2 is None: c = np.broadcast_to(np.asarray(col, np.float32), (len(X), 3))
        else:
            A, B = [np.array(s.tr(np.array([z], float)))[0] * s.S for z in (a, b)]; D = B - A; t = np.clip(((X - A[0]) * D[0] + (Y - A[1]) * D[1]) / (D @ D + 1e-6) + br * .05, 0, 1)[..., None].astype(np.float32); t = t * t * (3 - 2 * t); c = col * (1 - t) + col2 * t
        c = c * (1 + .050 * br)[:, None] + .006 * br[:, None]; al = (k * np.clip(1.02 - .05 * np.maximum(-br - 1., 0), .6, 1))[:, None]; iy, ix = yy + y0, xx + x0; s.img[iy, ix] = s.img[iy, ix] * (1 - al) + np.clip(c, 0, 1.1) * al
        s.hgt[iy, ix] = s.hgt[iy, ix] * .72 + (.55 * thick + .16 * br) * k
    def stroke(s, pts, w, col, taper=0, k=1.0):
        """A brush line. taper 0: even, 1: thin at the end, 2: thin at both ends."""
        p = np.array(pts, float)
        if len(p) < 8 and len(p) > 1: p = np.concatenate([p[i] + (p[i + 1] - p[i]) * (np.arange(6) / 6)[:, None] for i in range(len(p) - 1)] + [p[-1:]])
        d = np.gradient(p, axis=0); d /= np.linalg.norm(d, axis=1, keepdims=True) + 1e-9; n = np.stack([-d[:, 1], d[:, 0]], 1); t = np.linspace(0, 1, len(p)); m = d.mean(0)
        ww = w / 2 * (np.ones_like(t) if taper == 0 else (1 - t) ** .7 + .10 if taper == 1 else np.sin(t * pi) ** .6 + .06); s.fill(np.concatenate([p + n * ww[:, None], (p - n * ww[:, None])[::-1]]), col, k=k, dirn=math.atan2(m[1], m[0]), thick=1.25)
        if taper == 0: s.dot(*p[0], w / 2, col, 16, k); s.dot(*p[-1], w / 2, col, 16, k)
    def dot(s, x, y, r, col, n=20, k=1.0, ry=None, rot=0):
        n = max(n * 3, 24); a = np.arange(n) / n * 2 * pi; ry = ry or r; X, Y = r * np.cos(a), ry * np.sin(a); s.fill(np.stack([x + X * math.cos(rot) - Y * math.sin(rot), y + X * math.sin(rot) + Y * math.cos(rot)], 1), col, k=k, dirn=rot + .4, thick=1.2)
    def rect(s, x0, y0, x1, y1, col, col2=None, k=1.0): s.fill([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], col, col2, (x0, y0), (x0, y1), k, dirn=0 if x1 - x0 > (y1 - y0) * .8 else pi / 2, thick=.8)
    def ring(s, x0, y0, x1, y1, w, col): s.rect(x0, y0, x1, y0 + w, col); s.rect(x0, y1 - w, x1, y1, col); s.rect(x0, y0, x0 + w, y1, col); s.rect(x1 - w, y0, x1, y1, col)
    def save(s, folder):
        import OpenImageIO as oi
        h, w = s.h * s.k, s.w * s.k; a = s.img.reshape(h, SS, w, SS, 3).mean((1, 3)); g = s.hgt.reshape(h, SS, w, SS).mean((1, 3)); g = g - .5 * np.minimum(g.min(), 0); g = np.clip(g / 2.4 + .05, 0, 1)
        b = oi.ImageBuf(oi.ImageSpec(w, h, 3, 'uint8')); b.specmod().attribute('Compression', 'jpeg:95'); b.set_pixels(oi.ROI(), np.ascontiguousarray(np.clip(a, 0, 1), np.float32)); b.write(os.path.join(folder, s.name + '_c.jpg'))
        h2, w2 = h // 2 * 2, w // 2 * 2; g = g[:h2, :w2].reshape(h2 // 2, 2, w2 // 2, 2).mean((1, 3)); b = oi.ImageBuf(oi.ImageSpec(g.shape[1], g.shape[0], 1, 'uint16')); b.set_pixels(oi.ROI(), np.ascontiguousarray(g[..., None], np.float32)); b.write(os.path.join(folder, s.name + '_h.png'))


C = Sheet()
def petal(x, y, a, r0, r1, w, col, col2, edge=None, tip=1.0):
    """One brushed petal from r0 to r1 along angle a, dark at the root and light at the tip."""
    u, v = np.array([math.cos(a), math.sin(a)]), np.array([-math.sin(a), math.cos(a)]); L = r1 - r0; c = np.array([x, y], float)
    q = [(0, -.18), (.35, -.46), (.72, -.50), (.93, -.28), (1.0 * tip, 0), (.93, .28), (.72, .50), (.35, .46), (0, .18)]; P = catmull([c + u * (r0 + L * t) + v * w * k for t, k in q], True, 5)
    if edge is not None: m = P.mean(0); C.fill(m + (P - m) * (1 + 2.0 / max(L, 6)), edge, dirn=a)
    C.fill(P, col, col2, c + u * r0, c + u * r1)
    if L > 9:
        for k in (-.32, -.21, -.10, 0, .10, .21, .32): C.stroke([c + u * (r0 + L * t) + v * w * k * (.55 + .9 * t if t < .6 else 1.5 - .7 * t) for t in np.linspace(.06, .62 + .22 * (abs(k) < .15), 9)], max(.28, w * .034), col * .62, 1, .75)
        for k in (-.27, 0, .27): C.stroke([c + u * (r0 + L * t) + v * w * k * (1 - abs(t - .5)) for t in np.linspace(.45, .93 - abs(k) * .4, 8)], max(.4, w * .06), PALE, 2, .65)
    else: C.stroke([c + u * (r0 + L * t) for t in (.35, .6, .85)], max(.4, w * .09), PALE, 2, .6)
def leaf(x, y, a, L, w, col=SAGE, col2=None):
    u, v = np.array([math.cos(a), math.sin(a)]), np.array([-math.sin(a), math.cos(a)]); c = np.array([x, y], float); f = lambda t, k: c + u * L * t + v * w * k
    P = catmull([f(0, 0), f(.3, -.5), (f(.7, -.32)), f(1, .05), f(.65, .42), f(.25, .42)], True, 6); C.fill(P, DEEPT * .7 + UMBER * .3, dirn=a); C.fill(P.mean(0) + (P - P.mean(0)) * .88, col * .60, col2 if col2 is not None else col * 1.45 + .04, f(0, 0), f(1, 0)); C.stroke([f(.05, 0), f(.5, .0), f(.92, .03)], max(.5, w * .08), PALE, 1, .8)
    if L > 12:
        for t in (.2, .35, .5, .65, .78): [C.stroke([f(t, 0), f(t + .09, k * .6), f(t + .16, k)], max(.3, w * .035), PALE, 1, .6) for k in (-.32 * (1.15 - t), .34 * (1.15 - t))]
def flower(x, y, r, n=8, a0=0, cols=(RUST, PALE, OCHRE), edge=UMBER):
    for i in range(n): petal(x, y, a0 + i / n * 2 * pi, r * .22, r, r * 5.2 / n, cols[0], cols[1], edge)
    for i in range(n): petal(x, y, a0 + (i + .5) / n * 2 * pi, r * .14, r * .60, r * 3.0 / n, cols[2] * .70, cols[2] * 1.12, UMBER if r > 24 else None)
    C.dot(x, y, r * .20, UMBER); C.dot(x, y, r * .15, OCHRE)
    for i in range(9 if r > 24 else 7): C.dot(x + r * .10 * math.cos(i / 9 * 2 * pi), y + r * .10 * math.sin(i / 9 * 2 * pi), max(.4, r * .022), PALE, 8)
def sprig(x, y, a, L, k=1, col=BRICK):
    """A curled stem with leaves that ends in a small bud."""
    t = np.linspace(0, 1, 60); th = a + k * 2.5 * t ** 1.4; dx = np.cumsum(np.cos(th)) * L / 60; dy = np.cumsum(np.sin(th)) * L / 60; P = np.stack([x + dx, y + dy], 1); C.stroke(P, L * .055, DEEPT, 0); C.stroke(P, L * .022, SAGE * 1.5, 0)
    for i, sd in ((14, 1), (25, -1), (35, 1), (44, -1)): leaf(*P[i], th[i] + sd * 1.0, L * .24, L * .13)
    q = P[-1]; [petal(*q, th[-1] + j * .62, 1, L * .19, L * .11, col * .8, PALE, UMBER) for j in (-1.4, 1.4, 0)]
def peacock(x, y, s, f=1, tail=(-.10, .85), droop=.25):
    """Feet at x, y. f: 1 faces right, -1 left. The tail trails behind."""
    old = C.tr; C.tr = lambda p, o=old: o(np.array(p) * (s * f, s) + (x, y)) if np.ndim(p) else p
    b = np.array([-.16, -.46]); n = 11; ends = []
    for i in range(n):  # long feathers, lowest first
        t = i / (n - 1); th = tail[0] + (tail[1] - tail[0]) * t; L = 1.34 + .30 * math.sin(t * pi) - .12 * t; e = b + L * np.array([-math.cos(th), -math.sin(th) + droop * .55]); c = b + L * .55 * np.array([-math.cos(th + .32), -math.sin(th + .32)]); ends.append((c, e))
    bz = lambda c, e, t: ((1 - t) ** 2)[:, None] * b + (2 * t * (1 - t))[:, None] * c + (t ** 2)[:, None] * e; T = np.linspace(0, 1, 40)
    lo, hi = bz(*ends[0], T), bz(*ends[-1], T); hull = np.concatenate([lo, [e + .06 * (e - b) / np.linalg.norm(e - b) for _, e in ends], hi[::-1]]); m = hull.mean(0)
    C.fill(m + (hull - m) * 1.05, UMBER); C.fill(hull, DEEPT, c3(.10, .42, .20), b, b + (-1.4, -.45))
    for i, (c, e) in enumerate(ends):  # barbs on both sides of every shaft
        for j in range(5, 40):
            t = np.array([j / 40, j / 40 + .02]); q = bz(c, e, t); d = q[1] - q[0]; d /= np.linalg.norm(d) + 1e-9; nn = np.array([-d[1], d[0]]); L = .035 + .055 * t[0]
            for sg in (1, -1): C.stroke([q[0], q[0] + d * L * .8 + nn * sg * L * .55, q[0] + d * L * 1.9 + nn * sg * L * .8], .0085, (c3(.20, .62, .28), c3(.55, .66, .16), c3(.03, .50, .50))[(j + i) % 3], 1, .85)
        P = bz(c, e, T); C.stroke(P, .016, TEAL * 1.5, 1); C.stroke(P, .007, OCHRE * 1.05, 0)
    for i, (c, e) in enumerate(ends):
        for t0, k in ((.52 + .10 * (i % 2), .60), (.78 - .06 * (i % 2), .8), (1.0, 1.0)):
            q = bz(c, e, np.array([t0 - .03, t0])); d = q[1] - q[0]; a = math.atan2(d[1], d[0]); p = q[1]
            for r, col in ((.094, UMBER), (.084, OCHRE), (.066, c3(.45, .20, .05)), (.056, c3(.0, .50, .56)), (.034, INDIGO * .8)): C.dot(p[0] - .012 * k * math.cos(a) * (.09 - r) * 10, p[1], r * k, col, 16, ry=r * k * .78, rot=a)
            C.dot(p[0] + .02 * k * math.cos(a), p[1] + .02 * k * math.sin(a), .012 * k, PALE, 8); [C.stroke([p + .074 * k * np.array([math.cos(q_), .78 * math.sin(q_)]), p + .092 * k * np.array([math.cos(q_), .78 * math.sin(q_)])], .006, UMBER, 0) for q_ in np.linspace(0, 2 * pi, 15)[1:]] if k > .7 else None
    for q in ((-.02, .0), (.07, .0)): C.stroke(catmull([(q[0] + .02, -.36), (q[0] - .015, -.20), (q[0] + .015, -.01), (q[0] + .08, 0)]), .026, UMBER, 0); C.stroke([(q[0] - .05, .005), (q[0] + .015, -.01)], .02, UMBER, 0)
    B = catmull([(-.24, -.45), (-.07, -.60), (.05, -.70), (.07, -.85), (.06, -.98), (.10, -1.07), (.17, -1.095), (.235, -1.05), (.215, -1.0), (.17, -.95), (.17, -.84), (.235, -.68), (.255, -.54), (.18, -.40), (.02, -.31), (-.14, -.35)], True, 8)
    C.fill(B + (B - B.mean(0)) * .045, UMBER); C.fill(B, c3(.03, .52, .62), c3(.06, .09, .52), (.0, -.30), (.1, -1.05))
    for i in range(16):  # small scales down the neck and breast
        yy = -.40 - .038 * i; wd = .23 if i < 6 else .23 - .02 * (i - 6); xm = .06 if i < 6 else .10 + .002 * i
        for j in range(5):
            xx = xm + (j - 2 + .5 * (i % 2)) * .036
            if abs(xx - xm) < wd * .42: C.stroke(catmull([(xx - .016, yy), (xx, yy + .017), (xx + .016, yy)], n=3), .0062, c3(.30, .85, .75) if i % 3 else OCHRE, 2, .85)
    W = catmull([(.10, -.55), (.02, -.63), (-.14, -.56), (-.40, -.40), (-.22, -.37), (.02, -.40)], True, 7); C.fill(W + (W - W.mean(0)) * .07, UMBER); C.fill(W, OCHRE, BRICK, (.1, -.5), (-.38, -.4))
    for i in range(9): C.stroke(catmull([(.07 - .035 * i, -.60 + .018 * i), (.02 - .045 * i, -.50 + .004 * i), (-.08 - .040 * i, -.405)], n=5), .010, (PALE, RUST)[i % 2], 2)
    C.fill([(.232, -1.062), (.325, -1.022), (.222, -1.008)], OCHRE); C.dot(.178, -1.052, .024, PALE); C.dot(.184, -1.052, .012, UMBER); C.dot(.188, -1.056, .004, PALE)
    for a in (-2.45, -2.15, -1.85, -1.55, -1.25): e = (.14 + .16 * math.cos(a), -1.08 + .16 * math.sin(a)); C.stroke([(.14, -1.08), e], .008, UMBER, 0); C.dot(*e, .021, UMBER, 10); C.dot(*e, .016, TEAL * 1.6, 10)
    C.tr = old
def flamingo(x, y, s, f=1, down=False):
    old = C.tr; C.tr = lambda p, o=old: o(np.array(p) * (s * f, s) + (x, y)); pk, dk = c3(.97, .55, .45), c3(.80, .20, .16)
    C.stroke([(.02, -.92), (.0, -.45), (.01, 0)], .028, dk); C.stroke([(-.05, -.92), (-.06, -.45), (-.05, .02)], .026, dk * .9); [C.dot(q, -.45, .022, dk * .7, 10) for q in (0, -.06)]
    B = catmull([(.17, -1.06), (.10, -1.17), (-.10, -1.18), (-.34, -1.02), (-.20, -.93), (.0, -.86), (.13, -.92)], True, 8); C.fill(B + (B - B.mean(0)) * .05, UMBER * 1.4); C.fill(B, dk, pk, (0, -.85), (0, -1.2)); W = catmull([(.06, -1.10), (-.10, -1.13), (-.36, -.98), (-.12, -.96)], True, 7); C.fill(W, PALE, pk, (.05, -1.1), (-.3, -1.0))
    for i in range(9): C.stroke(catmull([(.04 - .04 * i, -1.115 + .010 * i), (-.03 - .04 * i, -1.05 + .006 * i), (-.12 - .035 * i, -.985 + .002 * i)], n=4), .009, (dk, PALE)[i % 2], 2)
    nk = [(.13, -1.05), (.27, -1.10), (.27, -1.28), (.15, -1.42), (.14, -1.58), (.24, -1.68), (.33, -1.63)] if not down else [(.13, -1.05), (.30, -1.12), (.40, -.98), (.36, -.72), (.40, -.45), (.48, -.32), (.52, -.22)]
    P = catmull(nk, n=9); C.stroke(P, .080, UMBER * 1.4); C.stroke(P, .070, dk); C.stroke(P + (.006, -.004), .046, pk); C.stroke(P + (.012, -.010), .014, PALE, 2, .7); h = P[-1]; C.dot(*h, .054, dk, 14); C.dot(*h, .046, pk, 14)
    C.fill([h + (.03, -.02), h + (.12, .03), h + (.10, .11), h + (.03, .04)] if not down else [h + (.03, .02), h + (.03, .12), h + (-.05, .10), h + (-.03, .03)], UMBER); C.dot(h[0] + .005, h[1] - .01, .011, UMBER, 8); C.tr = old
def edge(w=5, col=UMBER, inner=OCHRE):
    """The painted border round a panel: dark line, ochre band with dashes, cream line."""
    a, b = C.w, C.h; C.ring(0, 0, a, b, w * .5, col); C.ring(w * .5, w * .5, a - w * .5, b - w * .5, w, inner); st = w * 1.9
    for x in np.arange(w, a - w, st): [(C.dot(x + st / 2, y, w * .34, UMBER, 8), C.dot(x + st / 2, y, w * .24, RUST * 1.15, 8)) for y in (w, b - w)]
    for y in np.arange(w * 1.5, b - w * 1.5, st): [(C.dot(x, y + st / 2, w * .34, UMBER, 8), C.dot(x, y + st / 2, w * .24, RUST * 1.15, 8)) for x in (w, a - w)]
    C.ring(w * 1.5, w * 1.5, a - w * 1.5, b - w * 1.5, w * .4, PALE); C.ring(w * 1.95, w * 1.95, a - w * 1.95, b - w * 1.95, w * .16, UMBER)
def grass(y0, y1, x0, x1):
    C.rect(x0, y0, x1, y1, SAGE * .85, SAGE * .45); r = np.random.default_rng(4); [C.stroke(catmull([(x, y1 - 2), (x + r.uniform(-2, 2), y0), (x + r.uniform(-5, 5), y0 - r.uniform(2, 9))], n=4), r.uniform(.9, 2.0), SAGE * r.uniform(.8, 1.9), 1) for x in np.arange(x0 + 8, x1 - 6, 2.6)]
def diamond(cx, cy):
    dia = lambda a, b, col: C.fill([(cx - a, cy), (cx, cy - b), (cx + a, cy), (cx, cy + b)], col)
    for a, col in ((1, UMBER), (.965, OCHRE), (.86, UMBER), (.84, CREAM), (.76, TEAL), (.62, DEEPT)): dia(150 * a, 82 * a, col)
    for i in range(32):  # beads along the ochre border
        t = i / 32 * 4; k, u = int(t), t % 1; q = [(-1, 0), (0, -1), (1, 0), (0, 1), (-1, 0)]; g = (q[k][0] * (1 - u) + q[k + 1][0] * u, q[k][1] * (1 - u) + q[k + 1][1] * u); C.dot(cx + 137 * g[0], cy + 75 * g[1], 2.9, UMBER, 10); C.dot(cx + 137 * g[0], cy + 75 * g[1], 2.2, RED, 10); C.dot(cx + 136.4 * g[0], cy + 74.4 * g[1], .7, PALE, 8)
        C.stroke([(cx + 122 * g[0], cy + 66.6 * g[1]), (cx + 114 * g[0], cy + 62 * g[1])], 1.2, RUST, 0)
    for i in range(20): t = i / 20 * 4; k, u = int(t), t % 1; q = [(-1, 0), (0, -1), (1, 0), (0, 1), (-1, 0)]; g = (q[k][0] * (1 - u) + q[k + 1][0] * u, q[k][1] * (1 - u) + q[k + 1][1] * u); petal(cx + 104 * g[0], cy + 57 * g[1], math.atan2(g[1] * 57, g[0] * 104) + pi, 0, 9, 7, TEAL * 1.6, PALE, None)
    flower(cx, cy, 43, 12, 0, (BRICK, PALE, OCHRE)); [flower(cx + sx * 84, cy, 14, 7, .2, (OCHRE * .8, PALE, BRICK)) for sx in (1, -1)]


def paint(which):
    C.reg(which)
    if which in ('bayA', 'parA'):  # two peacocks at a flowering bush, on warm cream
        C.rect(0, 0, C.w, C.h, CREAM, SAND); cx = C.w / 2; r = np.random.default_rng(1); [C.dot(r.uniform(10, C.w - 10), r.uniform(10, 150), r.uniform(.5, 1.1), OCHRE, 8) for _ in range(260)]
        for f in (1, -1): peacock(cx - f * 62, 152, 98, f, (-.18, .62), .30); [sprig(cx - f * k, 158, -pi / 2 - f * .9, 34, f, BRICK) for k in ((150, 186) if C.w < 500 else (150, 186, 272))]
        if C.w > 500:
            for f in (1, -1): X = cx - f * 262; [leaf(X, 100, pi / 2 + a, 42, 17) for a in (-1.2, -.6, .6, 1.2)]; C.stroke([(X, 80), (X, 164)], 4.5, DEEPT); flower(X, 62, 35, 11, .1, (RED, PALE, OCHRE)); flower(X - 30, 126, 14, 7, .2, (OCHRE * .85, PALE, BRICK)); flower(X + 30, 126, 14, 7, .2, (OCHRE * .85, PALE, BRICK))
        flower(cx, 60, 34, 10); [leaf(cx, 92, pi / 2 + a, 40, 17) for a in (-1.15, -.55, .55, 1.15)]; C.stroke([(cx, 92), (cx, 164)], 5, DEEPT); flower(cx - 24, 118, 14, 7, .3, (BRICK, CREAM, OCHRE)); flower(cx + 24, 118, 14, 7, .1, (BRICK, CREAM, OCHRE)); grass(160, 180, 0, C.w); edge(6)
    if which in ('bayB', 'parB'):  # a great diamond with a flower, scrolls in the corners, on deep red
        C.rect(0, 0, C.w, C.h, RUST * 1.15, RUST * .75); cx, cy = C.w / 2, C.h / 2
        for x in np.arange(10, C.w, 11): [C.dot(x + 5.5 * (j % 2), 10 + j * 11, .8, OCHRE, 8, .8) for j in range(16)]
        diamond(cx, cy)
        for sx in (1, -1):
            for sy in (1, -1): sprig(cx + sx * 190, cy + sy * 14, (0 if sx < 0 else pi) + sx * sy * 1.15, 78, sx * sy, OCHRE); flower(cx + sx * 178, cy + sy * 56, 17, 8, .2, (OCHRE * .85, PALE, BRICK))
            flower(cx + sx * 186, cy, 11, 6, 0, (CREAM * .8, PALE, BRICK))
            if C.w > 500: flower(cx + sx * 262, cy, 40, 12, .1, (TEAL * .9, PALE, OCHRE)); [leaf(cx + sx * 262 + 40 * math.cos(a), cy + 40 * math.sin(a), a, 26, 12) for a in (.8, -.8, pi - .8, pi + .8)]
        edge(6, UMBER, CREAM)
    if which == 'disc':  # wheel disc: petals round the hub
        C.rect(0, 0, C.w, C.h, RUST); c = 88
        for r, col in ((88, RUST * .9), (80, UMBER), (77, CREAM), (70, BRICK)): C.dot(c, c, r, col, 60)
        for i in range(12): petal(c, c, i * pi / 6, 26, 68, 25, OCHRE * .75, PALE, UMBER)
        for i in range(12): petal(c, c, (i + .5) * pi / 6, 50, 69, 9, TEAL * .8, TEAL * 1.7, UMBER)
        for i in range(24): C.dot(c + 73.5 * math.cos(i * pi / 12), c + 73.5 * math.sin(i * pi / 12), 2.6, UMBER, 10); C.dot(c + 73.5 * math.cos(i * pi / 12), c + 73.5 * math.sin(i * pi / 12), 1.9, RED, 10)
        C.dot(c, c, 28, UMBER, 40); C.dot(c, c, 25, TEAL, 40); [C.dot(c + 21 * math.cos(i * pi / 8), c + 21 * math.sin(i * pi / 8), 1.4, PALE, 10) for i in range(16)]
    if which == 'crown':  # visor board (right half; the left edge is the middle): a rising sun, a peacock and flowers
        C.rect(0, 0, C.w, C.h, OCHRE * .98, c3(.97, .74, .28))
        for i in range(17): a = -pi / 2 + (i - 8) * .115 * 1.7; C.fill([(0, 128), (260 * math.cos(a - .055), 128 + 260 * math.sin(a - .055)), (260 * math.cos(a + .055), 128 + 260 * math.sin(a + .055))], BRICK * 1.05, OCHRE * 1.02, (0, 128), (0 + 200 * math.cos(a), 128 + 200 * math.sin(a)), .9)
        C.dot(0, 122, 62, UMBER, 60); flower(0, 122, 60, 18, 0, (RED, PALE, OCHRE)); C.dot(0, 122, 24, UMBER, 40); C.dot(0, 122, 21, OCHRE, 40); C.dot(0, 122, 17, RED, 40); C.dot(0, 122, 13, PALE, 30); [C.dot(19 * math.cos(a), 122 + 19 * math.sin(a), 1.2, UMBER, 8) for a in np.linspace(0, 2 * pi, 25)]
        peacock(128, 148, 100, -1, (-.16, .50), .34); flower(342, 50, 28, 9, .2); flower(396, 96, 21, 8, .5, (RED, PALE, OCHRE)); leaf(342, 78, 1.9, 40, 16); leaf(350, 76, 1.0, 44, 17); leaf(396, 118, 1.6, 26, 12); sprig(300, 158, -.9, 46, 1); sprig(410, 158, -2.2, 44, -1); leaf(396, 74, -1.2, 24, 11); leaf(372, 40, -.3, 26, 11)
        C.rect(0, 151, C.w, 170, RUST); [petal(x, 169, -pi / 2, 0, 15, 13, OCHRE * .8, PALE, UMBER) for x in range(8, 430, 16)]; [C.dot(x, 154.5, 1.3, PALE, 8) for x in range(0, 432, 16)]; C.rect(0, 149, C.w, 152, UMBER); C.rect(0, 0, C.w, 7, RUST); [C.dot(x, 3.5, 1.5, OCHRE, 8) for x in range(4, 430, 9)]; C.rect(0, 7, C.w, 9, PALE); C.rect(C.w - 6, 0, C.w, C.h, RUST)
    if which == 'gate':  # tailgate (right half): a big wheel of petals in the middle, a peacock, flowers
        C.rect(0, 0, C.w, C.h, CREAM, SAND * 1.02); C.dot(0, 85, 74, UMBER, 60); C.dot(0, 85, 71, OCHRE, 60); [(C.dot(65 * math.cos(i * pi / 16), 85 + 65 * math.sin(i * pi / 16), 3.1, UMBER, 10), C.dot(65 * math.cos(i * pi / 16), 85 + 65 * math.sin(i * pi / 16), 2.3, RED, 10)) for i in range(-8, 9)]; C.dot(0, 85, 59, UMBER, 60); C.dot(0, 85, 57, TEAL, 60); flower(0, 85, 55, 14, 0, (RUST, PALE, OCHRE)); peacock(142, 150, 98, -1, (-.10, .62), .34)
        flower(352, 48, 25, 9, .2, (BRICK, PALE, OCHRE)); leaf(352, 74, 2.1, 34, 14); leaf(356, 74, 1.1, 34, 14); sprig(330, 156, -1.0, 40, 1); [petal(C.w, y, pi, 4, 24, 18, RUST, PALE, UMBER) for y in range(18, 170, 19)]; grass(154, 170, 0, C.w); a, b = C.w, C.h
        for w, col in ((9, RUST), (3, UMBER)): C.rect(0, 0, a, w, col); C.rect(0, b - w, a, b, col); C.rect(a - w, 0, a, b, col)
        [C.dot(x, y, 2, PALE, 8) for x in range(6, 400, 12) for y in (6, b - 6)]
    if which == 'flap': C.rect(0, 0, C.w, C.h, UMBER * 1.2, UMBER * .8); flower(91, 85, 56, 12, 0, (OCHRE * .85, PALE, BRICK)); [flower(91 + sx * 68, 85 + sy * 62, 15, 7, .3, (BRICK, PALE, OCHRE)) for sx in (1, -1) for sy in (1, -1)]; C.ring(3, 3, C.w - 3, C.h - 3, 3, OCHRE)
    if which == 'door':  # flamingos in the shallows under a low sun, seen through a painted arch
        C.rect(0, 0, C.w, C.h, RUST * 1.18, RUST * .8); [C.dot(x + 5 * (j % 2), 6 + j * 10, .8, OCHRE, 8, .8) for x in np.arange(6, 380, 10) for j in range(30)]; arch = catmull([(44, 296), (44, 200), (48, 140), (76, 96), (118, 74), (150, 58), (190, 32), (230, 58), (262, 74), (304, 96), (332, 140), (336, 200), (336, 296)], n=8)
        grow = lambda k: np.array([190, 190]) + (arch - (190, 190)) * k; C.fill(grow(1.10), UMBER); C.fill(grow(1.085), OCHRE); C.fill(grow(1.025), UMBER); C.fill(grow(1.012), PALE); C.fill(grow(.985), c3(.80, .24, .16), c3(1., .74, .30), (190, 40), (190, 205)); a = grow(1.055); [(C.dot(*a[i], 3.0, UMBER, 10), C.dot(*a[i], 2.2, RED, 10)) for i in range(0, len(a), 9)]
        C.dot(190, 178, 40, c3(1., .72, .30), 40, .7); C.dot(190, 178, 32, c3(1., .82, .42), 40); C.dot(190, 178, 26, PALE, 40)
        for x0, x1, y in ((90, 170, 118), (205, 300, 104), (230, 310, 142), (75, 130, 150), (120, 190, 92), (190, 240, 124)): [C.stroke(catmull([(x0, y + j * 2), ((x0 + x1) / 2, y - 5 + j * 2), (x1, y + 1 + j)], n=6), 4 - j, (c3(1., .66, .42), c3(.92, .42, .28))[j], 2, .85) for j in (0, 1)]
        C.fill(np.concatenate([catmull([(48, 205), (90, 192), (128, 176), (160, 186), (200, 197), (250, 190), (300, 199), (333, 204)], n=5), [(333, 215), (48, 215)]]), c3(.36, .16, .22), c3(.56, .30, .28), (0, 180), (0, 212)); C.rect(47, 206, 333, 292, c3(.80, .52, .38), c3(.05, .34, .40))
        for i in range(44): y = 210 + i * 1.85; x = 190 + 26 * math.sin(i * 7.3); w = 8 + i * .8; C.stroke([(x - w, y), (x + w, y)], 1.2, c3(1., .80, .45), 2, .85); X = 60 + (i * 61) % 262; C.stroke([(X - 9, y), (X + 9, y)], .9, (TEAL * 1.6, DEEPT, PALE)[i % 3], 2, .7)
        flamingo(138, 268, 104, 1); flamingo(238, 272, 96, -1); flamingo(290, 252, 60, -1, True); flamingo(92, 246, 52, 1); [C.stroke(catmull([(x, y), (x + 5, y - 4), (x + 10, y), (x + 15, y - 4), (x + 20, y)], n=4), 1.8, UMBER, 2) for x, y in ((110, 92), (240, 82), (262, 96))]
        for sx in (-1, 1): X = 190 + sx * 146; flower(X, 48, 27, 9, .2, (OCHRE * .85, PALE, BRICK)); leaf(X - sx * 4, 76, pi / 2 + sx * .2, 34, 14); sprig(X + sx * 18, 36, pi if sx > 0 else 0, 40, sx, OCHRE)
        C.rect(12, 300, 368, 330, CREAM); [C.fill([(x, 315), (x + 13, 303), (x + 26, 315), (x + 13, 327)], UMBER) or C.fill([(x + 1.5, 315), (x + 13, 304.4), (x + 24.5, 315), (x + 13, 325.6)], (TEAL, BRICK)[i % 2]) or C.fill([(x + 7, 315), (x + 13, 309.5), (x + 19, 315), (x + 13, 320.5)], OCHRE) or C.dot(x + 13, 315, 2.4, PALE, 10) for i, x in enumerate(range(21, 350, 26))]; C.ring(12, 300, 368, 330, 2, UMBER); edge(8)
    if which == 'vase':  # tall narrow panel: a pot of flowers
        C.rect(0, 0, C.w, C.h, CREAM, SAND); cx = 80; [C.dot(x + 5 * (j % 2), 14 + j * 10, .8, OCHRE, 8) for x in range(16, 150, 10) for j in range(32)]; C.fill(catmull([(cx - 27, 245), (cx - 42, 270), (cx - 36, 301), (cx - 19, 318), (cx + 19, 318), (cx + 36, 301), (cx + 42, 270), (cx + 27, 245)], True, 6), UMBER); C.fill(catmull([(cx - 26, 246), (cx - 40, 270), (cx - 34, 300), (cx - 18, 316), (cx + 18, 316), (cx + 34, 300), (cx + 40, 270), (cx + 26, 246)], True, 6), RUST * .8, BRICK * 1.1, (cx - 40, 280), (cx + 30, 270)); C.rect(cx - 30, 238, cx + 30, 247, UMBER); C.rect(cx - 28, 240, cx + 28, 245, OCHRE); C.stroke(catmull([(cx - 37, 278), (cx, 282), (cx + 37, 278)]), 6, UMBER); C.stroke(catmull([(cx - 36, 278), (cx, 282), (cx + 36, 278)]), 4, OCHRE); [petal(cx + x, 312 - abs(x) * .10, -pi / 2, 0, 16, 9, TEAL * .9, PALE, UMBER) for x in (-20, -10, 0, 10, 20)]
        for p in ([(cx, 240), (cx - 4, 170), (cx, 70)], [(cx - 6, 240), (cx - 30, 190), (cx - 38, 130)], [(cx + 6, 240), (cx + 30, 190), (cx + 38, 130)], [(cx - 10, 240), (cx - 44, 222), (cx - 50, 200)], [(cx + 10, 240), (cx + 44, 222), (cx + 50, 200)]): C.stroke(catmull(p, n=8), 4, DEEPT); C.stroke(catmull(p, n=8), 1.4, SAGE * 1.5)
        for x, y, a, L in ((-8, 215, -2.2, 34), (8, 215, -.9, 34), (-4, 165, -2.4, 30), (4, 160, -.7, 30), (-32, 160, -2.6, 24), (32, 160, -.5, 24), (0, 120, -2.3, 26), (0, 118, -.8, 26), (-36, 226, 2.9, 24), (36, 226, .2, 24)): leaf(cx + x, y, a, L, L * .42)
        flower(cx, 62, 36, 10, 0, (RED, PALE, OCHRE)); flower(cx - 40, 122, 24, 9, .2, (OCHRE * .85, PALE, BRICK)); flower(cx + 40, 122, 24, 9, .2, (OCHRE * .85, PALE, BRICK)); flower(cx - 50, 196, 17, 8, .1, (BRICK, CREAM, OCHRE)); flower(cx + 50, 196, 17, 8, .1, (BRICK, CREAM, OCHRE)); flower(cx, 170, 19, 8, 0, (TEAL, PALE, OCHRE)); edge(7, UMBER, BRICK)
    if which == 'b1': C.rect(0, 0, 1024, 38, RUST * 1.1, RUST * .85); [petal(16 + i * 32, 36, -pi / 2, 0, 28, 29, OCHRE * .8, PALE, UMBER) for i in range(32)]; [petal(16 + i * 32, 36, -pi / 2, 0, 13, 14, RED, ROSE, UMBER) for i in range(32)]; [(C.dot(i * 32, 9, 4.0, UMBER, 12), C.dot(i * 32, 9, 3.2, CREAM, 12), C.dot(i * 32, 9, 1.3, TEAL, 12)) for i in range(33)]; C.rect(0, 0, 1024, 3, UMBER); C.rect(0, 35, 1024, 38, UMBER)
    if which == 'b2':
        C.rect(0, 0, 1024, 38, CREAM)
        for i in range(32): x = i * 32 + 16; C.fill([(x - 15, 19), (x, 5), (x + 15, 19), (x, 33)], UMBER); C.fill([(x - 12.5, 19), (x, 7.5), (x + 12.5, 19), (x, 30.5)], (RED, TEAL)[i % 2]); C.fill([(x - 8, 19), (x, 11.6), (x + 8, 19), (x, 26.4)], UMBER); C.fill([(x - 7, 19), (x, 12.5), (x + 7, 19), (x, 25.5)], OCHRE); C.dot(x, 19, 2.4, PALE, 10); C.dot(x, 19, 1., RED, 10); [C.fill([(x + 16 - 6, y), (x + 16 + 6, y), (x + 16, y + d)], BRICK) for y, d in ((3, 7), (35, -7))]; [C.dot(x + 16, y, 1.1, TEAL, 8) for y in (14, 19, 24)]
        C.rect(0, 0, 1024, 3, RUST); C.rect(0, 35, 1024, 38, RUST)
    if which == 'b3':
        C.rect(0, 0, 1024, 38, TEAL * .72, DEEPT); x = np.linspace(-8, 1032, 520); C.stroke(np.stack([x, 19 + 8 * np.sin(x / 64 * 2 * pi)], 1), 3.4, UMBER); C.stroke(np.stack([x, 19 + 8 * np.sin(x / 64 * 2 * pi)], 1), 2.0, SAGE * 1.7)
        for i in range(32): X = i * 32; up = -1 if i % 2 else 1; [leaf(X + 8 + k, 19 + 5 * up, up * a, 17, 8, SAGE * 1.35) for k, a in ((0, -.9), (6, .8))]; flower(X + 16, 19 - 6 * up, 9.5, 7, .3 * i, (BRICK, PALE, OCHRE), UMBER)
        C.rect(0, 0, 1024, 3, OCHRE); C.rect(0, 35, 1024, 38, OCHRE)
    if which == 'b4':
        C.rect(0, 0, 1024, 44, CREAM); g = lambda x, e: [(x - e, 4), (x + 20 + e * .4, 4), (x + 36 + e, 22), (x + 20 + e * .4, 40), (x - e, 40), (x + 16 - e, 22)]
        for i in range(-1, 17): x = i * 64; C.fill(g(x, 1.4), UMBER); C.fill(g(x, 0), RED * .92, RUST, (x, 4), (x, 40)); C.fill([(x + 25, 4), (x + 35, 4), (x + 51, 22), (x + 35, 40), (x + 25, 40), (x + 41, 22)], UMBER); C.fill([(x + 26.4, 4), (x + 33.4, 4), (x + 49.4, 22), (x + 33.4, 40), (x + 26.4, 40), (x + 42.4, 22)], OCHRE); C.stroke([(x + 4, 7), (x + 18.5, 22), (x + 4, 37)], 1.1, PALE, 2, .7)
        C.rect(0, 0, 1024, 4, UMBER); C.rect(0, 40, 1024, 44, UMBER); [C.dot(x, y, .9, OCHRE, 8) for x in range(4, 1024, 8) for y in (2, 42)]


# ---------------------------------------------------------------- cloth
def cloth(folder, N=4096, FL=(4096, 1536)):
    """Red and indigo embroidery with stitched mirrors. Colour (alpha = mirror) and thread height."""
    import OpenImageIO as oi
    F = np.float32; RED, DEEP, INDIGO, NIGHT = [np.array(c, F) for c in ((.72, .035, .035), (.40, .015, .035), (.085, .10, .46), (.035, .04, .17))]; CREAM, OCHRE, GREEN = [np.array(c, F) for c in ((.95, .86, .66), (.95, .52, .07), (.05, .38, .22))]; rng = np.random.default_rng(7)
    class T:
        def __init__(s, w, h, u, v): s.w, s.h, s.u, s.v = w, h, u, v; s.img = np.zeros((h, w, 3), F); s.hg = np.zeros((h, w), F); s.mir = np.zeros((h, w), F); s.tw = np.sin((np.arange(w)[None] + np.arange(h)[:, None]) * (2 * pi / 11)).astype(F)
        def paint(s, m, col, h=None, thread=0):  # thread: satin stitches lying across the shape
            k = s.tw[m] if thread else 0; s.img[m] = np.asarray(col, F) * (1 + .16 * np.asarray(k))[..., None] if thread else col
            if h is not None: s.hg[m] = h + (.18 * k if thread else 0)
        def disc(s, cx, cy, r, sel=None, ax=1.):  # a mirror held by a ring of thread
            x0, x1 = [int(np.clip((cx + e * r * 2) * s.w, 0, s.w)) for e in (-1, 1)]; y0, y1 = [int(np.clip((cy + e * r * 2 * ax) * s.h, 0, s.h)) for e in (-1, 1)]; z = np.s_[y0:y1, x0:x1]; X = (np.arange(x0, x1) + .5) / s.w - cx; Y = ((np.arange(y0, y1) + .5) / s.h - cy) / ax; d = np.hypot(X[None], Y[:, None]) / r; a = np.arctan2(Y[:, None], X[None])
            im, hg, mi = s.img[z], s.hg[z], s.mir[z]; q = np.sin(a * 34); m = d < 1.78; im[m] = (CREAM * .55); hg[m] = .3; m = (d < 1.70) & (d > .98); im[m] = (np.where((np.floor(a * 34 / pi / 6) % 2 > 0)[..., None], OCHRE, CREAM) * (.72 + .28 * q)[..., None])[m]; hg[m] = (.95 + .3 * q)[m]; m = d < .98; im[m] = (.93, .96, 1.); hg[m] = .25; mi[m] = 1
    fr = lambda x: x - np.floor(x); u = ((np.arange(N, dtype=F) + .5) / N)[None].repeat(N, 0); v = ((np.arange(N, dtype=F) + .5) / N)[:, None].repeat(N, 1); t_ = T(N, N, u, v)
    def noise(f, w, h, fy=None):
        fy = fy or f; g = rng.random((fy + 1, f + 1)).astype(F); X = np.arange(w) / w * f; Y = np.arange(h) / h * fy; i, j = X.astype(int), Y.astype(int); a, b = (X - i).astype(F), (Y - j).astype(F); a, b = (a * a * (3 - 2 * a))[None], (b * b * (3 - 2 * b))[:, None]; g[:, -1] = g[:, 0]
        return (g[j][:, i] * (1 - a) + g[j][:, i + 1] * a) * (1 - b) + (g[j + 1][:, i] * (1 - a) + g[j + 1][:, i + 1] * a) * b
    # row 0: border band, repeats 8 times across
    s = v < .25; t = v / .25; pt = t_.paint; pt(s, DEEP); pt(s & (np.abs(t - .5) < .36), INDIGO)
    for e in (.07, .93): pt(s & (np.abs(t - e) < .022), CREAM, .5, 1)
    for e in (.135, .865): pt(s & (np.abs(t - e) < .028) & (fr(u * 64) < .55), OCHRE, .5, 1)
    x = fr(u * 8) - .5; y = t - .5; dia = np.abs(x) + np.abs(y) * 1.25; pt(s & (dia < .47), CREAM, .5, 1); pt(s & (dia < .43), RED, .5, 1); pt(s & (dia < .36) & (dia > .335), OCHRE, .6, 1); pt(s & (dia < .30), OCHRE, .6, 1); pt(s & (dia < .25), NIGHT, .5, 1); pt(s & (dia < .25) & (np.abs(fr(np.arctan2(y, x) * 8 / pi) - .5) < .16) & (dia > .13), CREAM, .6, 1); x2 = fr(u * 8 + .5) - .5
    for sy in (-.26, .26): d2 = np.abs(x2) + np.abs(y - sy) * 1.3; pt(s & (d2 < .15), CREAM, .5, 1); pt(s & (d2 < .10), RED, .6, 1)
    [t_.disc((i + .5) / 8, .125, .0115, ax=1.9) for i in range(8)]; [t_.disc(i / 8, sy, .0055, ax=1.9) for i in range(9) for sy in (.06, .19)]; [t_.disc((i + .5) / 8 + sx * .036, .125, .0042, ax=1.9) for i in range(8) for sx in (1, -1)]
    # row 1: pennant faces
    s = (v >= .25) & (v < .5); t = (v - .25) / .25; c = np.floor(u * 8); x = fr(u * 8) - .5; ev = c % 2 == 0; base = np.where(ev[..., None], RED, INDIGO); alt = np.where(ev[..., None], INDIGO, RED); t_.img[s] = base[s]; ed = .5 - np.abs(x); pt(s & (ed < .07), CREAM, .5, 1); pt(s & (ed > .1) & (ed < .15) & (fr(t * 24) < .6), OCHRE, .5, 1); dia = np.abs(x) * 1.5 + np.abs(t - .62) * 1.2; pt(s & (dia < .34), CREAM, .5, 1); m = s & (dia < .29); t_.img[m] = (alt * (1 + .16 * t_.tw)[..., None])[m]; t_.hg[m] = .5; pt(s & (dia < .22) & (dia > .19), OCHRE, .6, 1)
    pt(s & (t > .93), OCHRE, .5, 1); [(t_.disc((i + .5) / 8, .25 + .62 * .25, .0098, ax=2.15), t_.disc((i + .5) / 8, .25 + .27 * .25, .0052, ax=2.15)) for i in range(8)]; del base, alt
    # row 2: patchwork quilt, 16 x 4 patches
    s = (v >= .5) & (v < .75); gx, gy = np.floor(u * 16).astype(int), np.clip(np.floor((v - .5) * 16).astype(int), 0, 3); pal = np.array([RED, INDIGO, DEEP, NIGHT, RED, INDIGO, CREAM * .92, OCHRE * .9], F); r0 = np.random.default_rng(7); pick = r0.integers(0, 8, (4, 16)); pick2 = r0.integers(0, 4, (4, 16)); pk = pick[gy, gx]; t_.img[s] = pal[pk][s]; px, py = fr(u * 16) - .5, fr((v - .5) * 16) - .5; k = pick2[gy, gx]; light = np.where((pk >= 6)[..., None], DEEP, CREAM) * (1 + .16 * t_.tw)[..., None]
    m = s & (((k == 0) & (np.abs(np.abs(px) + np.abs(py) - .3) < .045)) | ((k == 1) & (np.abs(fr((px + py) * 4) - .5) < .1)) | ((k == 2) & (np.hypot(px, py) < .24) & (np.hypot(px, py) > .17)) | ((k == 3) & (np.minimum(np.abs(px), np.abs(py)) < .045) & (np.maximum(np.abs(px), np.abs(py)) < .34))); t_.img[m] = light[m]; t_.hg[m] = .5 + .18 * t_.tw[m]; del light
    pt(s & (np.minimum(.5 - np.abs(px), .5 - np.abs(py)) < .035) & (fr((u + v) * 160) < .5), CREAM, .8); m = s & (np.abs(fr(v * 128) - .5) < .10) & (fr(u * 128) < .5); t_.img[m] = t_.img[m] * .4 + CREAM * .6; t_.hg[m] = .3; m = s & (np.abs(fr(v * 128) - .5) < .10) & (fr(u * 128) >= .5); t_.hg[m] = -.6; del px, py, pk, k, gx, gy
    # row 3 left: medallion; right: woven stripes
    s = (v >= .75) & (u < .5); x = (u - .25) / .25; y = (v - .875) / .125; pt(s, RED); b = np.maximum(np.abs(x), np.abs(y)); pt(s & (b > .93), DEEP); pt(s & (b > .8) & (b < .9), INDIGO, .3); pt(s & (np.abs(b - .78) < .015), CREAM, .5, 1); pt(s & (np.abs(b - .915) < .015), CREAM, .5, 1); pt(s & (b > .81) & (b < .89) & (fr(np.where(np.abs(x) > np.abs(y), y, x) * 9) < .5), OCHRE, .5, 1)
    r = np.hypot(x, y); a = np.arctan2(y, x); st = r / (.52 + .10 * np.cos(a * 8)); [pt(s & (st < q), c_, .5, 1) for q, c_ in ((1, CREAM), (.93, INDIGO), (.68, OCHRE), (.62, RED), (.36, CREAM), (.3, NIGHT))]; [t_.disc(.25 + .25 * .42 * math.cos(i * pi / 4 + pi / 8), .875 + .125 * .42 * math.sin(i * pi / 4 + pi / 8), .006) for i in range(8)]; t_.disc(.25, .875, .012); [t_.disc(.25 + .25 * sx, .875 + .125 * sy, .008) for sx in (-.62, .62) for sy in (-.62, .62)]
    s = (v >= .75) & (u >= .5); k = fr((v - .75) * 32); q = np.floor((v - .75) * 32).astype(int) % 8; pal = np.array([RED, NIGHT, RED, CREAM * .9, INDIGO, OCHRE * .9, INDIGO, DEEP], F); t_.img[s] = pal[q][s]; pt(s & (q == 0) & (np.abs(fr(u * 32) - .5) + np.abs(k - .5) < .3), CREAM, .4, 1); pt(s & (q == 4) & (np.abs(fr(u * 32 + .5) - .5) + np.abs(k - .5) < .3), OCHRE, .4, 1); del r, a, st, q, k, x, y, b
    def save(T_, name):
        f = noise(6, T_.w, T_.h) * .5 + noise(17, T_.w, T_.h) * .3 + noise(60, T_.w, T_.h) * .2; keep = T_.mir < .5; T_.img[keep] *= (.92 + .34 * (f - .5))[keep][:, None]; b = oi.ImageBuf(oi.ImageSpec(T_.w, T_.h, 3, 'uint8')); b.specmod().attribute('Compression', 'jpeg:95'); b.set_pixels(oi.ROI(), np.ascontiguousarray(np.clip(T_.img, 0, 1)[::-1], F)); b.write(os.path.join(folder, name + '_c.jpg')); h = np.dstack([np.clip(T_.hg * .5 + .35, 0, 1), T_.mir, T_.mir * 0])[::-1]; b = oi.ImageBuf(oi.ImageSpec(T_.w, T_.h, 3, 'uint8')); b.set_pixels(oi.ROI(), np.ascontiguousarray(h, F)); b.write(os.path.join(folder, name + '_h.png'))
    save(t_, 'cloth'); del t_, u, v
    # the four long flags: u from the pole to the tip, v across; the mesh narrows, so shapes are drawn in true size
    W, H = FL; u = ((np.arange(W, dtype=F) + .5) / W)[None].repeat(H, 0); v = ((np.arange(H, dtype=F) + .5) / H)[:, None].repeat(W, 1); wd = 1 - .90 * u ** 1.15; X = u * 3.5; Y = (v - .5) * wd
    for name, A, B in (('flagR', RED, INDIGO), ('flagB', INDIGO, RED)):
        t_ = T(W, H, u, v); pt = t_.paint; al = np.ones_like(u, bool); pt(al, A); e = np.minimum((.5 - np.abs(v - .5)) * wd, X * .8); pt(e < .045, CREAM, .5, 1); pt((e > .062) & (e < .085) & (fr(X * 14) < .6), OCHRE, .5, 1); pt((e > .10) & (e < .112), CREAM, .5, 1); inn = e > .13
        for cx, r in ((.72, .30), (1.52, .20), (2.12, .12)):
            d = (np.abs(X - cx) + np.abs(Y)) / r; pt(inn & (d < 1.0), CREAM, .5, 1); pt(inn & (d < .91), B, .5, 1); pt(inn & (d < .74) & (d > .66), OCHRE, .5, 1); rr = np.hypot(X - cx, Y) / r; an = np.arctan2(Y, X - cx); pt(inn & (rr < .40 + .12 * np.cos(an * 8)), OCHRE, .6, 1); pt(inn & (rr < .30 + .10 * np.cos(an * 8 + pi)), CREAM, .7, 1)
        pt(inn & (np.abs(fr(X * 5 + .5) - .5) + np.abs(fr(Y * 5) - .5) < .10) & (np.minimum(np.minimum(np.abs(X - .72) + np.abs(Y) - .33, np.abs(X - 1.52) + np.abs(Y) - .23), np.abs(X - 2.12) + np.abs(Y) - .15) > 0), CREAM, .5, 1)
        for cx, r in ((.72, .050), (1.52, .035), (2.12, .024)): w_ = 1 - .90 * (cx / 3.5) ** 1.15; t_.disc(cx / 3.5, .5, r / 3.5, ax=3.5 / w_)
        for cx in (.32, 1.12, 1.84): w_ = 1 - .90 * (cx / 3.5) ** 1.15; [t_.disc(cx / 3.5, .5 + q * .17 / w_, .017 / 3.5, ax=3.5 / w_) for q in (1, -1) if .17 * 1.6 < w_ / 2]
        save(t_, name)


def paint_all(folder, only=None):
    os.makedirs(folder, exist_ok=True)
    for n in REG:
        if (only and n not in only) or (not only and os.path.exists(os.path.join(folder, n + '_h.png'))): continue
        t = time.time(); paint(n); C.save(folder); print('PAINT', n, C.img.shape, round(time.time() - t, 1), flush=True)
    if (only and 'cloth' in only) or (not only and not os.path.exists(os.path.join(folder, 'flagB_h.png'))): t = time.time(); cloth(folder); print('PAINT cloth', round(time.time() - t, 1), flush=True)
if __name__ == '__main__':
    import sys; a = sys.argv[sys.argv.index('--') + 1:]; paint_all(a[0], a[1:] or None)
