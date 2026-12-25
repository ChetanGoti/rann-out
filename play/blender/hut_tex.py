# The one picture all village houses share: hut.png (colour with its small shade) and hut_n.png (slope in red and
# green, shine in blue: 1 mirror, .6 brass, 0 mud). Heights are in metres, so the relief is as deep as it says.
# Run hut_thatch.py first. Run: Blender -b -P hut_tex.py -- hut
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from surfaces import noise, fbm, cells, blur, save, np, bpy, lib
PARTS = os.path.join(lib.HERE, 'build', 'parts'); N = 2048; rng = np.random.default_rng(8); pi = np.pi; A = np.array
G1, G2, GR, FI = fbm(N, 6, 6, 5, .55), fbm(N, 14, 5, 23, .55), fbm(N, 220, 3, 6, .75) - .5, fbm(N, 480, 2, 71) - .5
st = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1)); mix = lambda a, b, k: a * (1 - k[..., None]) + b * k[..., None]
IMG = np.zeros((N, N, 3), np.float32); NX, NY, MIR = [np.zeros((N, N), np.float32) for _ in range(3)]

class Clay2:
    """Lines and dots of clay laid on by hand, drawn at twice the size: height in metres, mirrors, and which line is which colour."""
    def __init__(s, w, h, W, H, seed=3, wob=.007):
        s.w, s.h, s.W, s.H, s.k = w * 2, h * 2, W, H, 2; n = 512; a, b, c = [fbm(n, 24, 3, seed + i) - .5 for i in (0, 5, 9)]; j, i = np.arange(s.h) * n // s.w % n, np.arange(s.w) * n // s.w % n; up = lambda q: q[j][:, i]
        s.wx, s.wy, s.wd = up(a) * wob * 2, up(b) * wob * 2, 1 + up(c) * .55; s.hh = np.zeros((s.h, s.w), np.float32); s.mir = np.zeros_like(s.hh); s.tag = np.zeros((s.h, s.w), np.uint8)
    def win(s, x0, x1, y0, y1):
        for sh in (-s.W, 0, s.W):
            i0, i1 = max(0, int((x0 + sh) / s.W * s.w)), min(s.w, int((x1 + sh) / s.W * s.w) + 1); j0, j1 = max(0, int(y0 / s.H * s.h)), min(s.h, int(y1 / s.H * s.h) + 1)
            if i1 > i0 and j1 > j0: q = np.s_[j0:j1, i0:i1]; yield q, (np.arange(i0, i1) + .5)[None] / s.w * s.W - sh + s.wx[q], (np.arange(j0, j1) + .5)[:, None] / s.h * s.H + s.wy[q]
    def put(s, q, d, w, h, tag):
        t = d / (w * .5 * s.wd[q]); p = np.sqrt(np.clip(1 - t * t, 0, 1)) * h; s.tag[q] = np.where((p > h * .25), tag, s.tag[q]); s.hh[q] = np.maximum(s.hh[q], p)
    def line(s, pts, w=.017, h=.011, tag=1, close=False):
        pts = A(pts, float); pts = np.concatenate([pts, pts[:1]]) if close else pts; lo, hi = pts.min(0) - w - .02, pts.max(0) + w + .02
        for q, X, Y in s.win(lo[0], hi[0], lo[1], hi[1]):
            d = np.full(np.broadcast(X, Y).shape, 9., np.float32)
            for a, b in zip(pts[:-1], pts[1:]): e = b - a; L = e @ e + 1e-9; t = np.clip(((X - a[0]) * e[0] + (Y - a[1]) * e[1]) / L, 0, 1); d = np.minimum(d, np.hypot(X - a[0] - t * e[0], Y - a[1] - t * e[1]))
            s.put(q, d, w, h, tag)
    def ring(s, x, y, r, w=.016, h=.011, tag=1):
        for q, X, Y in s.win(x - r - w - .02, x + r + w + .02, y - r - w - .02, y + r + w + .02): s.put(q, np.abs(np.hypot(X - x, Y - y) - r), w, h, tag)
    def dot(s, x, y, r=.012, h=.010, tag=1):
        for q, X, Y in s.win(x - r - .03, x + r + .03, y - r - .03, y + r + .03): s.put(q, np.hypot(X - x, Y - y), r * 2, h, tag)
    def mirror(s, x, y, r=.022, rim=True):
        if rim: s.ring(x, y, r + .007, .017, .012)
        for q, X, Y in s.win(x - r - .02, x + r + .02, y - r - .02, y + r + .02): m = np.hypot(X - s.wx[q] * .7 - x, Y - s.wy[q] * .7 - y) < r; s.mir[q] = np.maximum(s.mir[q], m); s.hh[q] = np.where(m, .004, s.hh[q])
    def fill(s, pts, tag, h=0):  # flat painted shape
        pts = A(pts, float); lo, hi = pts.min(0) - .02, pts.max(0) + .02
        for q, X, Y in s.win(lo[0], hi[0], lo[1], hi[1]):
            c = np.zeros(np.broadcast(X, Y).shape, bool)
            for a, b in zip(pts, np.roll(pts, -1, 0)): hit = ((a[1] > Y) != (b[1] > Y)) & (X < (b[0] - a[0]) * (Y - a[1]) / (b[1] - a[1] + 1e-12) + a[0]); c ^= hit
            s.tag[q] = np.where(c, tag, s.tag[q]); s.hh[q] = np.where(c, np.maximum(s.hh[q], h), s.hh[q])
    def half(s): f = lambda a: a.reshape(s.h // 2, 2, s.w // 2, 2).mean((1, 3)); return f(s.hh), f(s.mir), [f((s.tag == t).astype(np.float32)) for t in range(1, 7)]

def curve(p, n=2):  # round the corners of a closed outline
    p = A(p, float)
    for _ in range(n): q = np.roll(p, -1, 0); p = np.stack([p * .75 + q * .25, p * .25 + q * .75], 1).reshape(-1, 2)
    return p
def sun_(c, x, y, R, n=12):
    for r in (R, R * .90, R * .50): c.ring(x, y, r)
    c.ring(x, y, R * .27)
    for i in range(n):
        a = i / n * 2 * pi; ca, sa = np.cos(a), np.sin(a); b = pi / n; c.line([(x + np.cos(a - b) * R * .52, y + np.sin(a - b) * R * .52), (x + ca * R * .86, y + sa * R * .86), (x + np.cos(a + b) * R * .52, y + np.sin(a + b) * R * .52)], .014, .010); c.mirror(x + ca * R * .64, y + sa * R * .64, R * .042)
        c.dot(x + np.cos(a + b) * R * .80, y + np.sin(a + b) * R * .80, .011)
    for i in range(8): a = i / 8 * 2 * pi; c.line([(x + np.cos(a) * R * .30, y + np.sin(a) * R * .30), (x + np.cos(a) * R * .46, y + np.sin(a) * R * .46)], .013, .009)
    c.mirror(x, y, R * .13)
def peacock(c, x, y, s, f=1):
    X = lambda q: [(x + f * a * s, y + b * s) for a, b in q]; body = [(-.10, -.02), (.02, -.10), (.13, -.06), (.17, .06), (.15, .17), (.16, .27), (.21, .34), (.27, .35), (.30, .31), (.36, .28), (.30, .27), (.27, .24), (.25, .16), (.27, .05), (.24, -.08), (.13, -.18), (-.02, -.18), (-.12, -.10)]
    c.line(curve(X(body)), .016, .012, close=True); c.mirror(*X([(.10, -.115)])[0], .020 * s / .5); c.dot(*X([(.25, .305)])[0], .008); c.line(X([(.05, -.18), (.05, -.30), (.10, -.31)]), .013); c.line(X([(.13, -.18), (.14, -.30), (.19, -.31)]), .013)
    for a in (-.05, .02, .09): c.line(X([(.22, .355), (.20 + a, .43)]), .010, .008); c.dot(*X([(.20 + a, .44)])[0], .010)
    for i in range(7):  # the tail, drawn up and back
        a = .62 + i * .235; L = .52 + .06 * np.sin(i * 1.05); p = [(-.08 - np.cos(a) * L * t * .95 - .05 * np.sin(t * pi), -.05 + np.sin(a) * L * t * .95 + .07 * np.sin(t * pi) * (1 - i / 6)) for t in np.linspace(.12, .86, 7)]; c.line(X(p), .012, .009); e = X([(-.08 - np.cos(a) * L, -.05 + np.sin(a) * L)])[0]; c.mirror(*e, .017 * s / .5)
def camel(c, x, y, s, f=1):
    X = lambda q: [(x + f * a * s, y + b * s) for a, b in q]
    c.line(curve(X([(-.33, .10), (-.27, .17), (-.16, .19), (-.06, .33), (.02, .34), (.10, .20), (.18, .16), (.25, .12), (.30, .20), (.32, .34), (.37, .41), (.45, .41), (.51, .36), (.50, .33), (.41, .33), (.40, .20), (.36, .05), (.26, -.02), (.18, -.03), (.19, -.38), (.14, -.38), (.11, -.04), (-.14, -.03), (-.19, -.18), (-.17, -.38), (-.22, -.38), (-.26, -.18), (-.27, -.02), (-.34, .02)]), 1), .016, .012, close=True)
    c.line(X([(-.33, .08), (-.38, -.08)]), .012); c.dot(*X([(-.385, -.10)])[0], .013); c.line(X([(-.13, .16), (-.12, .02), (.09, .02), (.10, .17)]), .013); c.mirror(*X([(-.02, .10)])[0], .026 * s / .5)
    for a in (-.09, -.04, .01, .06): c.line(X([(a, .02), (a, -.02)]), .009, .007)
    for a in (.345, .355): c.dot(*X([(a, .15)])[0], .010)
def tree(c, x, y, s):
    c.line([(x, y - .42 * s), (x, y + .36 * s)], .020, .013)
    for i in range(5):
        h = y + (-.20 + i * .135) * s; L = (.36 - abs(i - 1.2) * .055) * s
        for f in (-1, 1): p = [(x + f * L * t, h + .16 * s * t * t + .05 * s * np.sin(t * pi)) for t in np.linspace(0, 1, 6)]; c.line(p, .013, .010); c.mirror(p[-1][0], p[-1][1] + .02, .017); [c.dot(x + f * L * t, h + .16 * s * t * t + .05 * s * np.sin(t * pi) + .035, .010) for t in (.35, .62)]; c.line([(x + f * L * .5, h + .075 * s), (x + f * L * .55, h + .015 * s)], .009, .007)
    c.mirror(x, y + .43 * s, .026)
    for f in (-1, 1): c.line([(x, y - .42 * s), (x + f * .13 * s, y - .47 * s)], .018, .012)
def lozenge(c, x, y, a, b):
    for k in (1, .82, .42): c.line([(x - a * k, y), (x, y + b * k), (x + a * k, y), (x, y - b * k)], .015, .011, close=True)
    c.mirror(x, y, .034)
    for i in range(12): t = i / 12 * 4; j = int(t); u = t - j; P = [(-a, 0), (0, b), (a, 0), (0, -b), (-a, 0)]; q = .62; c.mirror(x + (P[j][0] * (1 - u) + P[j + 1][0] * u) * q, y + (P[j][1] * (1 - u) + P[j + 1][1] * u) * q, .014)
def zig(c, y0, y1, n, W, w=.015, tag=1, x0=0): c.line([(x0 + i * W / n / 2, y0 if i % 2 else y1) for i in range(2 * n + 1)], w, .011, tag)

def strokes(n, w, h, W, H, amp=.0013, seed=1, size=(.13, .34)):
    """Hand-smoothed plaster: short curved sweeps of four fingers, each one over the last."""
    r = np.random.default_rng(seed); a = np.zeros((h, w), np.float32); px, py = w / W, h / H
    for _ in range(n):
        x, y, R, t0, dt, m = r.random() * w, r.random() * h, r.uniform(*size), r.uniform(-.9, .9) + pi * r.integers(0, 2), r.uniform(.5, 1.1), r.uniform(.5, 1); b = R * .34; k = int((R + b) * px) + 2; ky = int((R + b) * py) + 2; J, I = np.mgrid[-ky:ky + 1, -k:k + 1]; X, Y = I / px, J / py; q = np.hypot(X, Y); t = np.arctan2(Y, X) - t0; t = np.arctan2(np.sin(t), np.cos(t)); u = (q - R) / b
        s = np.clip((1 - np.abs(u)) * 5, 0, 1) * np.clip((dt - np.abs(t)) * 5, 0, 1); g = (np.cos(u * pi * 4) * .5 - .5 * np.exp(-((np.abs(u) - .95) / .12) ** 2)) * m * amp; jj, ii = np.ix_((J[:, 0] + int(y)) % h, (I[0] + int(x)) % w); a[jj, ii] = a[jj, ii] * (1 - s) + g * s
    return a
def cracks(w, h, W, seed, f, keep):
    e, d, i = cells(N, f, seed, .95, ((fbm(N, 30, 4, seed + 1) - .5) * 1.1, (fbm(N, 30, 4, seed + 2) - .5) * 1.1)); m = np.clip(fbm(N, 7, 3, seed + 3) * 3.2 - keep, 0, 1); return (np.exp(-(e / (.010 * (f / 14))) ** 1.4) * m)[:h, :w]
def lay(y0, y1, x0, x1, col, H, mir, W, Hm, k=1.0, ao=1.0):
    """Turn heights into slope and small shade, and set the piece into the picture."""
    w, h = x1 - x0, y1 - y0; px, py = w / W, h / Hm; pad = lambda a: np.concatenate([a[:1].repeat(24, 0), a, a[-1:].repeat(24, 0)]); P = pad(H); cut = lambda a: a[24:-24]; dx = cut((np.roll(P, -1, 1) - np.roll(P, 1, 1)) * .5 * px * k); dy = cut((np.roll(P, -1, 0) - np.roll(P, 1, 0)) * .5 * py * k)
    z = 1 / np.sqrt(1 + dx * dx + dy * dy); sh = np.ones_like(H)
    for rr, a in ((1, .9), (3, .8), (8, .55)): sh = sh * np.clip(1 - np.maximum(cut(blur(P, rr)) - H, 0) * a * 95 / (rr ** .55) * ao, .35, 1)
    sh *= np.clip(1 + (-dy) * -.22, .72, 1.12)  # a touch of sky from above, so relief still reads in the shade
    m = np.clip(mir, 0, 1); q = np.s_[y0:y1, x0:x1]; IMG[q] = np.clip(col * (sh * (1 - m) + m)[..., None], 0, 1); NX[q] = -dx * z; NY[q] = -dy * z; MIR[q] = m
MUD, RAW, PALE, LIME, GERU = A((.545, .405, .295)), A((.47, .345, .25)), A((.66, .52, .39)), A((.835, .785, .705)), A((.53, .285, .19)); RED, IND, OCH, GRN, GLASS = A((.60, .10, .07)), A((.115, .15, .38)), A((.74, .50, .20)), A((.20, .31, .25)), A((.86, .90, .94))
def plaster(y0, W, H, w, h, seed, amp=1.0, n=900):  # common ground: lumps, sweeps, grain, bits of straw
    g1, g2 = np.roll(G1, seed * 311, 1)[y0:y0 + h, :w] if w == N else TG1[y0 % 512:y0 % 512 + h, :w], np.roll(G2, seed * 173, 1)[y0:y0 + h, :w] if w == N else TG2[y0 % 512:y0 % 512 + h, :w]
    s = strokes(n, w, h, W, H, .0016 * amp, seed); gr = GR[y0:y0 + h, :w]; return g1, g2, s + (g2 - .5) * .010 * amp + gr * .0022, s / .0016, gr
def half_tile(f, o, s, g=.5): a = fbm(1024, f, o, s, g); return a
TG1, TG2 = half_tile(4, 6, 105, .55), half_tile(9, 5, 123, .55)

# ---- 1. white-limed wall, rich with relief and mirrors (y 448..896). 8.2 m round, 2.1 m high ---------------------------------------------
def rich():
    y0, w, h, W, H = 448, N, 448, 8.2, 2.1; c = Clay2(w, h, W, H); P = W / 8; ym = 1.075
    for y in (.30, .345, .60, .625, 1.545, 1.57, 1.80, 1.825, 2.07): c.line([(-.1, y), (W + .1, y)], .017, .012)
    zig(c, .375, .575, 32, W); [c.mirror((i + .5) * W / 32, .435, .018) or c.dot(i * W / 32, .545, .013) for i in range(32)]
    zig(c, 1.60, 1.775, 32, W, .013); zig(c, 1.775, 1.60, 32, W, .013); [c.mirror((i + .5) * W / 64 * 1.0 + W / 128 * 0, 1.6875, .015) for i in range(1, 64, 2)]
    for i in range(48): x = i * W / 48; c.line([(x, 1.85), (x + W / 96, 1.985), (x + W / 48, 1.85)], .013, .010); c.dot(x + W / 96, 2.022, .011); c.dot(x + W / 96, 1.89, .010)
    for i in range(8): x = i * P; [c.line([(x + a, .64), (x + a, 1.53)], .014, .010) for a in (-.035, .035)]; [c.line([(x - .03, .70 + j * .075), (x + .03, .73 + j * .075)], .010, .008) for j in range(11)]
    sun_(c, P * .5, ym, .41); peacock(c, P * 1.53, 1.02, .82); tree(c, P * 2.5, 1.075, .84); peacock(c, P * 3.47, 1.02, .82, -1); sun_(c, P * 4.5, ym, .41, 10); camel(c, P * 5.46, 1.05, .82); lozenge(c, P * 6.5, ym, .40, .40); camel(c, P * 7.54, 1.05, .82, -1)
    for i, n in ((0, 0), (4, 0), (6, 0)):
        for sx in (-1, 1):
            for sy in (-1, 1): c.mirror(P * (i + .5) + sx * .40, ym + sy * .375, .016); [c.dot(P * (i + .5) + sx * (.40 - a), ym + sy * (.375 - b), .009) for a, b in ((.06, 0), (0, .06), (.05, .05))]
    for i in (1, 3, 5, 7): [c.dot(P * (i + .12 + j * .127), .665, .010) for j in range(7)]; [c.mirror(P * (i + .5) + s * .42, 1.47, .014) for s in (-1, 1)]
    rh, mir, _ = c.half(); g1, g2, ph, s, gr = plaster(y0, W, H, w, h, 2, .8); y = ((np.arange(h) + .5) / h * H)[:, None]; chip = st(.655, .685, g2 + .22 * (g1 - .5) + gr * .10 + st(.75, .30, y) * .07) * (rh < .004); ck = cracks(w, h, W, 41, 22, 1.75)
    lime = np.clip(.93 - .42 * st(.48, .66, g1) - .30 * st(.42, .10, y) + gr * .3 - .25 * st(.4, .9, s), 0, 1) ; lime = np.where(y < .29, lime * .10, lime); lime = np.maximum(lime, st(.002, .007, rh) * .92 * (y > .27)); col = mix(np.broadcast_to(mix(PALE, MUD, np.broadcast_to(st(.4, .7, g2), (h, w))), (h, w, 3)), LIME, lime * (1 - chip)); col = col * (.90 + .20 * g2 + gr * .30)[..., None] * (1 - .55 * ck)[..., None]; col = mix(col, GLASS, mir)
    lay(y0, y0 + h, 0, w, col, rh + ph - chip * .004 - ck * .003, mir, W, H, 1.35)
# ---- 2. earth-red wall with a wide painted band (y 896..1344) ----------------------------------------------------------------------------
def painted():
    y0, w, h, W, H = 896, N, 448, 8.2, 2.1; c = Clay2(w, h, W, H, 31, .010); n = 20; P = W / n; T = lambda *a, **k: c.fill(*a, **k)
    T([(-.1, .34), (W + .1, .34), (W + .1, .98), (-.1, .98)], 1)                                                              # white ground
    for ya, yb, t in ((.34, .385, 3), (.935, .98, 3), (1.70, 1.735, 1), (2.02, 2.06, 1)): T([(-.1, ya), (W + .1, ya), (W + .1, yb), (-.1, yb)], t)
    for i in range(n):  # stepped diamonds in red and indigo, white hearts, small green leaves
        x = (i + .5) * P; t = 2 if i % 2 else 3; dia = lambda a, b, q, yy=.66: T([(x - a, yy), (x, yy + b), (x + a, yy), (x, yy - b)], q); dia(.172, .225, t); dia(.125, .163, 1); dia(.095, .125, 5 - t); dia(.045, .060, 4); x += P / 2
        for s in (-1, 1): T([(x - .085, .66 + s * .265), (x, .66 + s * .11), (x + .085, .66 + s * .265)], 5 - t if s > 0 else t); T([(x - .045, .66 + s * .265), (x, .66 + s * .185), (x + .045, .66 + s * .265)], 4)
        c.dot(x, .66, .026, .001, 5)
    for i in range(n * 2): x = i * P / 2; T([(x, 1.735), (x + P / 4, 1.90), (x + P / 2, 1.735)], 2 if i % 2 else 3); T([(x + P / 8, 1.735), (x + P / 4, 1.82), (x + P * 3 / 8, 1.735)], 1); c.dot(x, 1.90, .017, .001, 1); c.dot(x, 1.955, .012, .001, 1)
    for i in range(6):  # white-line suns and birds painted on the red
        x = (i + .5) * W / 6; y = 1.35
        if i % 2 == 0:
            for r in (.20, .165): c.ring(x, y, r, .014, .0012, 1)
            for j in range(12): a = j / 12 * 2 * pi; c.line([(x + np.cos(a) * .075, y + np.sin(a) * .075), (x + np.cos(a) * .145, y + np.sin(a) * .145)], .016, .0012, 1); c.dot(x + np.cos(a) * .24, y + np.sin(a) * .24, .013, .0012, 1)
            c.ring(x, y, .055, .016, .0012, 1); c.mirror(x, y, .034)
        else:
            m0 = c.mir.copy(); peacock(c, x, y - .02, .52, 1 if i % 4 == 1 else -1)
    rh, mir, tg = c.half(); tg[0] = np.maximum(tg[0], 0); rh = np.minimum(rh, .004); g1, g2, ph, s, gr = plaster(y0, W, H, w, h, 5); y = ((np.arange(h) + .5) / h * H)[:, None]; chip = st(.655, .685, g2 + .20 * (g1 - .5) + gr * .10 + st(.75, .30, y) * .05); ck = cracks(w, h, W, 61, 20, 1.70)
    col = mix(np.broadcast_to(GERU * 1.12, (h, w, 3)), MUD, np.clip(.25 + 1.1 * st(.46, .74, g1) + .8 * st(.34, .12, y) + .3 * st(.3, .9, s), 0, .95)); wear = np.clip(1 - .55 * st(.50, .68, g1) - .5 * st(.35, .9, -s) + gr * .9, .12, 1) * (1 - chip)
    for t, cc in zip(tg[:5], (LIME, RED, IND, OCH, GRN)): col = mix(col, cc, np.clip(t * wear, 0, .95))
    col = mix(col, RAW, chip * .7) * (.90 + .20 * g2 + gr * .30)[..., None] * (1 - .55 * ck)[..., None]; col = mix(col, GLASS, mir); lay(y0, y0 + h, 0, w, col, rh + ph - chip * .004 - ck * .003, mir, W, H, 1.35)
# ---- 3. raw mud, smoothed by hand, cracked and patched (y 1344..1792, left half). 4.1 m round ---------------------------------------------------
def raw():
    y0, w, h, W, H = 1344, 1024, 448, 4.1, 2.1; global TG1; g1, g2, ph, s, gr = plaster(y0, W, H, w, h, 9, 1.15, 330); e, d, i = cells(1024, 9, 87, .95, ((fbm(1024, 24, 4, 88) - .5) * .9, (fbm(1024, 24, 4, 89) - .5) * .9)); ck = (np.exp(-(e / .0085) ** 1.3) * np.clip(fbm(1024, 5, 3, 90) * 3.4 - 1.35, 0, 1))[:h]; e2, _, _ = cells(1024, 30, 97, .95, ((fbm(1024, 60, 3, 98) - .5) * .9, (fbm(1024, 60, 3, 99) - .5) * .9)); ck = np.maximum(ck, (np.exp(-(e2 / .022) ** 1.3) * np.clip(fbm(1024, 6, 3, 91) * 3.4 - 1.75, 0, 1))[:h] * .7)
    q = g2 + .3 * g1 + gr * .10; chip = st(.785, .805, q); under = st(.81, .86, q); patch = st(.56, .60, np.roll(TG1, 300, 1)[:h, :w] + gr * .06); straw = np.zeros((h, w), np.float32); r = np.random.default_rng(4)
    for _ in range(2600): x, y, a, L = r.random() * w, r.random() * h, r.random() * pi, r.uniform(3, 11); t = np.linspace(0, 1, 14); straw[(y + np.sin(a) * L * t).astype(int) % h, (x + np.cos(a) * L * t).astype(int) % w] = r.uniform(.3, 1)
    col = mix(np.broadcast_to(mix(PALE, MUD, np.broadcast_to(st(.36, .60, g1), (h, w))), (h, w, 3)), RAW, st(.5, .72, g2) * .75); col = mix(col, PALE * 1.06, patch * .55); col = mix(col, RAW * .82, chip * .8); col = mix(col, A((.46, .36, .28)), under * .5); col = mix(col, A((.80, .68, .48)), straw * .42 * (1 - chip * .5)); col = col * (1.0 + .20 * g2 + gr * .36 + s * .05)[..., None] * (1 - .62 * ck)[..., None]
    lay(y0, y0 + h, 0, w, col, ph + patch * .003 - chip * .007 - under * .006 - ck * .005 + straw * .0008, np.zeros((h, w), np.float32), W, H, 1.3)
# ---- 4. wood, doors, medallions, weave, brass (y 1344..1792, right half) ----------------------------------------------------------------------
def wood(w, h, seed, base, fade=.5):  # weathered planks, grain upwards
    n = 1024; g = noise(n, 256, seed)[(np.arange(h) * 3 + 0)[:, None] // 34 % n, (np.arange(w)[None] * 5 + (fbm(n, 5, 4, seed + 3)[:h, :w] * 90).astype(int)) % n]; g3 = noise(n, 128, seed + 9)[(np.arange(h) // 9 % n)[:, None], (np.arange(w)[None] * 3 + (fbm(n, 4, 3, seed + 4)[:h, :w] * 70).astype(int)) % n]; b = fbm(n, 5, 5, seed + 5)[:h, :w]
    v = g * .6 + g3 * .4; ck = st(.80, .93, g3 * .7 + b * .45); col = base * (.62 + .72 * v[..., None]) ; col = mix(col, A((.50, .44, .38)) * (.8 + .3 * v[..., None]), np.clip(st(.45, .75, b) * fade, 0, 1)); return col * 1.2 * (1 - .6 * ck[..., None]), v * .0018 - ck * .004, b
def door(x0, base, paint=None):
    w, h, W, H = 112, 448, .46, 1.75; col, hh, b = wood(w, h, 300 + x0, base, .35); X, Y = np.meshgrid((np.arange(w) + .5) / w * W, (np.arange(h) + .5) / h * H); prof = np.zeros((h, w), np.float32); mir = np.zeros((h, w), np.float32)
    for j in range(4):  # four carved panels, with a lotus or a diamond in each, and iron studs on the rails
        cy = .245 + j * .42; dx, dy = W / 2 - .062 - np.abs(X - W / 2), .172 - np.abs(Y - cy); d = np.minimum(dx, dy); prof += np.where(d > 0, -.012 + .009 * st(.022, .045, d), 0); r = np.hypot(X - W / 2, Y - cy); a = np.arctan2(Y - cy, X - W / 2)
        prof += np.where(d > .03, .006 * np.clip(1 - np.abs(r / (.085 + .018 * np.cos(a * (8 if j % 2 else 6))) - .75) * 5, 0, 1) + .008 * np.clip(1 - r / .026, 0, 1), 0); prof += np.where(d > .03, .005 * np.clip(1 - np.abs((np.abs(X - W / 2) / .125 + np.abs(Y - cy) / .135) - 1) * 9, 0, 1), 0)
        for sx in (-1, 1): q = np.hypot(X - W / 2 - sx * .195, Y - cy); prof += .008 * np.sqrt(np.clip(1 - (q / .016) ** 2, 0, 1)); q = np.hypot(X - W / 2 - sx * .195, Y - cy - .21); prof += .008 * np.sqrt(np.clip(1 - (q / .016) ** 2, 0, 1))
    if paint is not None: g = fbm(1024, 16, 5, 77)[:h, :w]; keep = np.clip(1.12 - 1.4 * st(.60, .76, g + hh * 50) - .55 * st(.003, .009, prof) - .35 * st(.45, .7, b), 0, 1); col = mix(col, paint * (.80 + .35 * b[..., None]), keep * .93)
    lay(1344, 1792, x0, x0 + w, col, prof + hh, mir, W, H, 1.2, 1.3)
def panels():
    door(1024, A((.49, .32, .20))); door(1136, A((.45, .33, .23)), A((.115, .185, .37)))
    c, hh, _ = wood(112, 448, 21, A((.55, .41, .30)), .75); lay(1344, 1792, 1248, 1360, c, hh, np.zeros_like(hh), .42, 1.8, 1.2)
    for j, pa in ((0, None), (1, A((.13, .20, .36)))):  # shutters
        w, h, W, H = 112, 224, .30, .58; c, hh, b = wood(w, h, 51 + j, A((.42, .28, .18)), .4); X, Y = np.meshgrid((np.arange(w) + .5) / w * W, (np.arange(h) + .5) / h * H); d = np.minimum(W / 2 - .035 - np.abs(X - W / 2), H / 2 - .035 - np.abs(Y - H / 2)); pr = np.where(d > 0, -.009 + .006 * st(.015, .035, d), 0); q = np.abs(X - W / 2) / .085 + np.abs(Y - H / 2) / .19; pr += .007 * np.clip(1 - np.abs(q - 1) * 7, 0, 1) + .008 * np.clip(1 - np.hypot(X - W / 2, Y - H / 2) / .035, 0, 1)
        if pa is not None: c = mix(c, pa * (.8 + .3 * b[..., None]), np.clip(1.1 - 1.4 * st(.60, .76, fbm(1024, 16, 5, 79)[:h, :w]) - .4 * st(.002, .008, pr), 0, .93))
        lay(1344 + j * 224, 1568 + j * 224, 1360, 1472, c, pr + hh, np.zeros_like(hh), W, H, 1.2, 1.3)
    for x0, y0, f in ((1472, 1344, lambda c: peacock(c, .415, .37, .56)), (1472, 1568, lambda c: sun_(c, .39, .39, .32)), (1696, 1344, None)):  # raised medallions, .78 m
        w, W = 224, .78
        if f is None: break
        c = Clay2(w, w, W, W, 7 + y0 % 5, .005); f(c)
        for r in (.375, .345): c.ring(.39, .39, r, .017, .012)
        rh, mir, _ = c.half(); n = 512; g = fbm(n, 5, 5, 200 + y0)[:w, :w]; gr = GR[:w, :w]; lime = np.clip(.92 - .5 * st(.45, .7, g) + gr * .3, 0, 1); lime = np.maximum(lime, st(.002, .007, rh) * .92); col = mix(np.broadcast_to(MUD, (w, w, 3)), LIME, lime) * (.92 + .2 * g + gr * .3)[..., None]; col = mix(col, GLASS, mir); lay(y0, y0 + w, x0, x0 + w, col, rh + (g - .5) * .006 + gr * .002, mir, W, W, 1.35)
    w = 224; j, i = np.mgrid[0:w, 0:w]; k = 14; u, v = (i + j) / k, (i - j) / k; fu, fv = u - np.floor(u), v - np.floor(v); over = (np.floor(u) + np.floor(v)) % 2; su = np.clip(1 - np.abs(fu - .5) * 2.6, 0, 1); sv = np.clip(1 - np.abs(fv - .5) * 2.6, 0, 1); hh = np.where(over > 0, np.maximum(su, sv * .6), np.maximum(sv, su * .6)); tw = .5 + .5 * np.sin(np.where(over > 0, i - j, i + j) * 1.1)  # rope webbing of a cot
    b = fbm(512, 6, 4, 61)[:w, :w]; c = mix(np.broadcast_to(A((.10, .075, .055)), (w, w, 3)), A((.70, .58, .42)), st(.12, .4, hh)) * (.72 + .3 * tw * (hh > .2) + .35 * (b - .5))[..., None]; lay(1344, 1568, 1696, 1920, c, hh * .006, np.zeros((w, w), np.float32), .7, .7, 1.1)
    c, hh, _ = wood(224, 224, 88, A((.46, .35, .26)), .9); X = np.arange(224) / 224 * 5; f = X - np.floor(X); gap = st(.06, .02, np.minimum(f, 1 - f)); lay(1568, 1792, 1696, 1920, c * (1 - .75 * gap)[None, :, None], hh - gap[None] * .006, np.zeros_like(hh), .7, .7, 1.2)  # rough planks
    w = 128; g = fbm(512, 8, 5, 301)[:, :w]; gr = GR[:448, :w]; th = lambda a: a[..., None]; c = np.ones((160, w, 3)) * th(.86 + .30 * (g[:160] - .5) + gr[:160] * .22); lay(1344, 1504, 1920, 2048, c, (g[:160] - .5) * .006 + gr[:160] * .002, np.zeros((160, w), np.float32), .5, .62, 1)  # plain clay, coloured by the model
    c = A((.80, .56, .24)) * th(.80 + .45 * g[160:256]); lay(1504, 1600, 1920, 2048, c, (g[160:256] - .5) * .003, np.full((96, w), .62, np.float32), .5, .38, 1)  # brass
    x = np.arange(w)[None]; b = np.random.default_rng(5).random(w)[None]; t = np.linspace(0, 1, 192)[:, None]; b2 = np.repeat(np.repeat(np.random.default_rng(6).random((1, w // 4)), 4, 1), 192, 0); c = mix(np.broadcast_to(A((.42, .32, .20)), (192, w, 3)), A((.74, .62, .43)), np.broadcast_to(np.clip(b * .6 + b2 * .5, 0, 1), (192, w))) * (.66 + .42 * t)[..., None]; lay(1600, 1792, 1920, 2048, c, np.broadcast_to(b * .001, (192, w)).astype(np.float32), np.zeros((192, w), np.float32), .5, .75, 1)  # loose straw, tip at the bottom
# ---- 5. two borders of relief (y 1792..1984) and a strip with rope and pennants (y 1984..2048) --------------------------------------------------
def borders():
    for k, y0 in enumerate((1792, 1888)):
        w, h, W, H = N, 96, 5.4, .253; c = Clay2(w, h, W, H, 41 + k, .004); [c.line([(-.1, y), (W + .1, y)], .015, .011) for y in (.018, .044, .209, .235)]
        if k == 0: n = 27; zig(c, .060, .195, n, W, .014); [c.mirror((i + .0) * W / n, .098, .020) for i in range(n)]; [c.dot((i + .5) * W / n, .165, .013) for i in range(n)]; [c.dot((i + .5) * W / n + s * .032, .188, .008) for i in range(n) for s in (-1, 1)]
        else:
            n = 24
            for i in range(n): x = (i + .5) * W / n; p = W / n; c.line([(x - p * .46, .1265), (x, .195), (x + p * .46, .1265), (x, .058)], .013, .010, close=True); c.mirror(x, .1265, .024); [c.dot(x + p / 2 + a, .1265 + b, .010) for a, b in ((0, .045), (0, -.045), (0, .068), (0, -.068))]
        rh, mir, _ = c.half(); g = G2[y0:y0 + h] if y0 + h <= N else G2[:h]; gr = GR[y0:y0 + h]; bg = np.clip((.10 if k == 0 else .80) - .4 * st(.45, .7, g), 0, 1); lime = np.maximum(bg, st(.002, .007, rh) * np.clip(1.1 - .5 * st(.5, .7, g), 0, .93)); col = mix(np.broadcast_to(GERU if k == 0 else MUD, (h, w, 3)), LIME, lime) * (.90 + .22 * g + gr * .3)[..., None]; col = mix(col, GLASS, mir); lay(y0, y0 + h, 0, w, col, rh + (g - .5) * .004 + gr * .0015, mir, W, H, 1.35)
    h = 32; x, y = np.meshgrid(np.arange(N), np.arange(h)); t = (x / 16 + y / h * 1.0) % 1; hh = np.sqrt(np.clip(1 - ((y + .5) / h * 2 - 1) ** 2, 0, 1)) * (.6 + .4 * np.sin(t * pi)); c = A((.60, .48, .33)) * (.45 + .75 * np.sin(t * pi) * hh + GR[:h] * .5 + .25 * (G2[:h] - .5))[..., None]; lay(1984, 2016, 0, N, c, (hh * .008).astype(np.float32), np.zeros((h, N), np.float32), 4., .06, 1)  # rope, runs along
    i = np.floor(x / 64).astype(int); fx = (x % 64) / 64 - .5; ty = y / h; c = np.where((i % 2 == 0)[..., None], RED, IND); alt = np.where((i % 2 == 0)[..., None], IND, RED); d = np.abs(fx) * 1.6 + np.abs(ty - .60) * 1.2; c = np.where((d < .42)[..., None], LIME, c); c = np.where((d < .33)[..., None], alt, c); m = (np.hypot(fx * 2, ty - .6) < .13); c = np.where((ty > .92)[..., None], OCH, c); c = np.where(m[..., None], GLASS, c) * (.86 + .3 * G2[:h])[..., None]; lay(2016, 2048, 0, N, c, (GR[:h] * .001).astype(np.float32), m.astype(np.float32), 4., .06, 1)  # pennants for the door, red and indigo by turns
def thatch():
    def px(n): im = bpy.data.images.load(os.path.join(PARTS, n + '.png')); im.colorspace_settings.name = 'Non-Color'; a = np.empty(im.size[0] * im.size[1] * 4, np.float32); im.pixels.foreach_get(a); return a.reshape(im.size[1], im.size[0], 4)[..., :3]
    c, n = px('thatch_c'), px('thatch_n'); g = G1[:448]; c = np.clip(c * 1.52, 0, 1) ** .92; c = mix(c, c.mean(-1, keepdims=True) * A((1.10, 1.03, .92)), st(.42, .7, g) * .45) * (.86 + .28 * g)[..., None]; IMG[:448] = np.clip(c, 0, 1); q = n * 2 - 1; NX[:448], NY[:448] = q[..., 0] * .85, q[..., 1] * .85; MIR[:448] = 0
if __name__ == '__main__':
    thatch(); rich(); painted(); raw(); panels(); borders(); save('hut', IMG); save('hut_n', np.dstack([NX * .5 + .5, NY * .5 + .5, MIR]))
