# Paints the one texture of the drum lorry: hand painted boards, borders, worn sheet metal and wood, like the goods lorries of western India.
# Earthy on purpose (cream, rust, ochre, faded teal). No words, no badge. Run: Blender -b -P lorry_art.py  ->  build/tex/lorry_d.png
import numpy as np, os, sys, math
HERE = os.path.dirname(os.path.abspath(__file__)); pi = math.pi
# where each painting sits, in pixels from the top left of the 1024 sheet
REG = {'bayA': (0, 0, 424, 180), 'bayB': (424, 0, 848, 180), 'disc': (848, 0, 1024, 176), 'crown': (0, 184, 430, 354), 'gate': (434, 184, 838, 354), 'flap': (842, 184, 1024, 354),
       'door': (0, 358, 380, 698), 'vase': (384, 358, 544, 698), 'sheet': (548, 358, 1024, 698), 'b1': (0, 702, 1024, 740), 'b2': (0, 742, 1024, 780), 'b3': (0, 782, 1024, 820), 'b4': (0, 822, 1024, 866),
       'wood': (0, 870, 510, 1024), 'plank': (514, 870, 1024, 1024)}
c3 = lambda *c: np.array(c, np.float32)
CREAM, PALE, RUST, BRICK, OCHRE, SAND = c3(.86, .79, .65), c3(.93, .88, .78), c3(.50, .22, .13), c3(.64, .32, .18), c3(.80, .57, .24), c3(.76, .61, .42)
SAGE, TEAL, DEEPT, UMBER, ROSE, RED, INDIGO = c3(.45, .49, .33), c3(.25, .41, .42), c3(.13, .23, .26), c3(.21, .125, .08), c3(.82, .52, .43), c3(.60, .11, .08), c3(.17, .19, .40)
S, N = 3, 1024


def catmull(p, closed=False, n=10):
    p = np.array(p, float); m = len(p); out = []
    for i in range(m if closed else m - 1):
        q = [p[(i + k) % m] if closed else p[max(0, min(m - 1, i + k))] for k in (-1, 0, 1, 2)]
        for t in np.arange(n) / n: out.append(.5 * (2 * q[1] + (q[2] - q[0]) * t + (2 * q[0] - 5 * q[1] + 4 * q[2] - q[3]) * t * t + (3 * q[1] - q[0] - 3 * q[2] + q[3]) * t ** 3))
    if not closed: out.append(p[-1])
    return np.array(out)


class Sheet:
    """A canvas with a pen. Points are in pixels of the current region, x right, y down."""
    def __init__(s): s.img = np.zeros((N * S, N * S, 3), np.float32); s.reg('sheet'); s.flat = np.zeros((N * S, N * S), np.float32)
    def reg(s, name): s.r = REG[name]; s.w, s.h = s.r[2] - s.r[0], s.r[3] - s.r[1]; s.tr = lambda p: p; return s
    def fill(s, pts, col, col2=None, a=None, b=None, k=1.0):
        """Fill a polygon; with col2 the colour runs from point a to point b."""
        p = (np.array(s.tr(np.array(pts, float))) + (s.r[0], s.r[1])) * S; X0, Y0, X1, Y1 = [q * S for q in s.r]
        x0, x1 = int(max(X0, math.floor(p[:, 0].min()))), int(min(X1, math.ceil(p[:, 0].max()) + 1)); y0, y1 = int(max(Y0, math.floor(p[:, 1].min()))), int(min(Y1, math.ceil(p[:, 1].max()) + 1))
        if x1 <= x0 or y1 <= y0: return
        T = np.zeros((y1 - y0, x1 - x0 + 1), np.int32); q = np.roll(p, -1, 0)
        for (ax, ay), (bx, by) in zip(p, q):
            if ay == by: continue
            d = 1 if by > ay else -1; lo, hi = (ay, by) if d > 0 else (by, ay); r = np.arange(max(y0, math.ceil(lo - .5)), min(y1 - 1, math.ceil(hi - .5) - 1) + 1)
            if not len(r): continue
            x = ax + (r + .5 - ay) * (bx - ax) / (by - ay); np.add.at(T, (r - y0, np.clip(np.ceil(x - .5).astype(int) - x0, 0, x1 - x0)), d)
        m = np.cumsum(T, 1)[:, :-1] != 0; view = s.img[y0:y1, x0:x1]
        if col2 is None: c = np.broadcast_to(col, view.shape)
        else:
            A, B = [(np.array(s.tr(np.array([z], float)))[0] + (s.r[0], s.r[1])) * S for z in (a, b)]; yy, xx = np.mgrid[y0:y1, x0:x1]; D = B - A
            t = np.clip(((xx - A[0]) * D[0] + (yy - A[1]) * D[1]) / (D @ D + 1e-6), 0, 1)[..., None].astype(np.float32); c = col * (1 - t) + col2 * t
        view[m] = view[m] * (1 - k) + c[m] * k
    def stroke(s, pts, w, col, taper=0, k=1.0):
        """A brush line. taper 0: even, 1: thin at the end, 2: thin at both ends."""
        p = np.array(pts, float); d = np.gradient(p, axis=0); d /= np.linalg.norm(d, axis=1, keepdims=True) + 1e-9; n = np.stack([-d[:, 1], d[:, 0]], 1); t = np.linspace(0, 1, len(p))
        ww = w / 2 * (np.ones_like(t) if taper == 0 else (1 - t) ** .7 + .12 if taper == 1 else np.sin(t * pi) ** .6 + .08); s.fill(np.concatenate([p + n * ww[:, None], (p - n * ww[:, None])[::-1]]), col, k=k)
        if taper == 0: s.dot(*p[0], w / 2, col, 10, k); s.dot(*p[-1], w / 2, col, 10, k)
    def dot(s, x, y, r, col, n=20, k=1.0, ry=None, rot=0):
        a = np.arange(n) / n * 2 * pi; ry = ry or r; X, Y = r * np.cos(a), ry * np.sin(a); s.fill(np.stack([x + X * math.cos(rot) - Y * math.sin(rot), y + X * math.sin(rot) + Y * math.cos(rot)], 1), col, k=k)
    def rect(s, x0, y0, x1, y1, col, col2=None, k=1.0): s.fill([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], col, col2, (x0, y0), (x0, y1), k)
    def ring(s, x0, y0, x1, y1, w, col):
        s.rect(x0, y0, x1, y0 + w, col); s.rect(x0, y1 - w, x1, y1, col); s.rect(x0, y0, x0 + w, y1, col); s.rect(x1 - w, y0, x1, y1, col)


C = Sheet()
def petal(x, y, a, r0, r1, w, col, col2, edge=None, tip=1.0):
    """One brushed petal from r0 to r1 along angle a, dark at the root and light at the tip."""
    u, v = np.array([math.cos(a), math.sin(a)]), np.array([-math.sin(a), math.cos(a)]); L = r1 - r0; c = np.array([x, y])
    q = [(0, -.18), (.35, -.46), (.72, -.50), (.93, -.28), (1.0 * tip, 0), (.93, .28), (.72, .50), (.35, .46), (0, .18)]; P = catmull([c + u * (r0 + L * t) + v * w * k for t, k in q], True, 5)
    if edge is not None: m = P.mean(0); C.fill(m + (P - m) * (1 + 2.6 / max(L, 6)), edge)
    C.fill(P, col, col2, c + u * r0, c + u * r1)
    for k in (-.2, 0, .2): C.stroke([c + u * (r0 + L * t) + v * w * k * (1 - abs(t - .5)) for t in (.30, .5, .70, .86)], max(.7, w * .055), PALE, 2, .55)
def leaf(x, y, a, L, w, col=SAGE, col2=None):
    u, v = np.array([math.cos(a), math.sin(a)]), np.array([-math.sin(a), math.cos(a)]); c = np.array([x, y]); f = lambda t, k: c + u * L * t + v * w * k
    P = catmull([f(0, 0), f(.3, -.5), (f(.7, -.32)), f(1, .05), f(.65, .42), f(.25, .42)], True, 6); C.fill(P, DEEPT * .7 + UMBER * .3, None); C.fill(P.mean(0) + (P - P.mean(0)) * .88, col * .72, col2 if col2 is not None else col * 1.35 + .05, f(0, 0), f(1, 0)); C.stroke([f(.05, 0), f(.5, .0), f(.92, .03)], max(.8, w * .10), PALE, 1, .7)
def flower(x, y, r, n=8, a0=0, cols=(RUST, PALE, OCHRE), edge=UMBER):
    for i in range(n): petal(x, y, a0 + i / n * 2 * pi, r * .22, r, r * 5.2 / n, cols[0], cols[1], edge)
    for i in range(n): petal(x, y, a0 + (i + .5) / n * 2 * pi, r * .14, r * .60, r * 3.0 / n, cols[2] * .75, cols[2] * 1.15, None)
    C.dot(x, y, r * .20, UMBER); C.dot(x, y, r * .15, OCHRE)
    for i in range(7): C.dot(x + r * .10 * math.cos(i / 7 * 2 * pi), y + r * .10 * math.sin(i / 7 * 2 * pi), max(.6, r * .028), PALE, 8)
def sprig(x, y, a, L, k=1, col=BRICK):
    """A curled stem with leaves that ends in a small bud."""
    t = np.linspace(0, 1, 26); th = a + k * 2.5 * t ** 1.4; dx = np.cumsum(np.cos(th)) * L / 26; dy = np.cumsum(np.sin(th)) * L / 26; P = np.stack([x + dx, y + dy], 1); C.stroke(P, L * .055, DEEPT, 0); C.stroke(P, L * .025, SAGE * 1.3, 0)
    for i, sd in ((6, 1), (11, -1), (15, 1), (19, -1)): leaf(*P[i], th[i] + sd * 1.0, L * .24, L * .13)
    q = P[-1]; [petal(*q, th[-1] + j * .62, 1, L * .19, L * .11, col * .8, PALE, UMBER) for j in (-1.4, 1.4, 0)]
def peacock(x, y, s, f=1, tail=(-.10, .85), droop=.25):
    """Feet at x, y. f: 1 faces right, -1 left. The tail trails behind."""
    old = C.tr; C.tr = lambda p, o=old: o(np.array(p) * (s * f, s) + (x, y)) if np.ndim(p) else p
    b = np.array([-.16, -.46]); n = 9; ends = []
    for i in range(n):  # long feathers, lowest first
        t = i / (n - 1); th = tail[0] + (tail[1] - tail[0]) * t; L = 1.34 + .30 * math.sin(t * pi) - .12 * t; e = b + L * np.array([-math.cos(th), -math.sin(th) + droop * .55]); c = b + L * .55 * np.array([-math.cos(th + .32), -math.sin(th + .32)]); ends.append((c, e))
    bz = lambda c, e, t: ((1 - t) ** 2)[:, None] * b + (2 * t * (1 - t))[:, None] * c + (t ** 2)[:, None] * e; T = np.linspace(0, 1, 18)
    lo, hi = bz(*ends[0], T), bz(*ends[-1], T); hull = np.concatenate([lo, [e + .06 * (e - b) / np.linalg.norm(e - b) for _, e in ends], hi[::-1]]); m = hull.mean(0)
    C.fill(m + (hull - m) * 1.05, UMBER); C.fill(hull, DEEPT, SAGE * 1.02, b, b + (-1.4, -.45))
    for c, e in ends: P = bz(c, e, T); C.stroke(P, .030, TEAL * 1.25, 1); C.stroke(P, .010, OCHRE, 0)
    for i, (c, e) in enumerate(ends):
        for t0, k in ((.52 + .10 * (i % 2), .60), (.78 - .06 * (i % 2), .8), (1.0, 1.0)):
            q = bz(c, e, np.array([t0 - .03, t0])); d = q[1] - q[0]; a = math.atan2(d[1], d[0]); p = q[1]
            for r, col in ((.094, UMBER), (.082, OCHRE), (.058, TEAL * 1.15), (.034, INDIGO)): C.dot(p[0] - .012 * k * math.cos(a) * (.09 - r) * 10, p[1], r * k, col, 16, ry=r * k * .78, rot=a)
            C.dot(p[0] + .02 * k * math.cos(a), p[1] + .02 * k * math.sin(a), .013 * k, PALE, 8)
    for q in ((-.02, .0), (.07, .0)): C.stroke([(q[0] + .02, -.36), (q[0] - .015, -.20), (q[0] + .015, -.01), (q[0] + .08, 0)], .026, UMBER, 0); C.stroke([(q[0] - .05, .005), (q[0] + .015, -.01)], .02, UMBER, 0)
    B = catmull([(-.24, -.45), (-.07, -.60), (.05, -.70), (.07, -.85), (.06, -.98), (.10, -1.07), (.17, -1.095), (.235, -1.05), (.215, -1.0), (.17, -.95), (.17, -.84), (.235, -.68), (.255, -.54), (.18, -.40), (.02, -.31), (-.14, -.35)], True, 8)
    C.fill(B + (B - B.mean(0)) * .04, UMBER); C.stroke(np.concatenate([B[34:56]]), .03, UMBER, 0); C.fill(B, TEAL * 1.45, INDIGO * .9, (.0, -.30), (.1, -1.05))
    for i in range(5):  # breast scales
        for j in range(3): C.stroke(catmull([(.02 + .07 * j + .02 * (i % 2), -.44 - .07 * i), (.055 + .07 * j + .02 * (i % 2), -.415 - .07 * i), (.09 + .07 * j + .02 * (i % 2) , -.44 - .07 * i)], n=4), .010, SAGE * 1.7, 2, .8) if .02 + .07 * j < .22 - .02 * i else None
    W = catmull([(.10, -.55), (.02, -.63), (-.14, -.56), (-.40, -.40), (-.22, -.37), (.02, -.40)], True, 7); C.fill(W + (W - W.mean(0)) * .07, UMBER); C.fill(W, OCHRE, BRICK, (.1, -.5), (-.38, -.4))
    for i in range(4): C.stroke(catmull([(.05 - .05 * i, -.585 + .02 * i), (.0 - .06 * i, -.49), (-.10 - .06 * i, -.40)], n=5), .013, PALE, 2)
    C.fill([(.232, -1.062), (.325, -1.022), (.222, -1.008)], OCHRE); C.dot(.178, -1.052, .024, PALE); C.dot(.184, -1.052, .012, UMBER)
    for a in (-2.35, -2.0, -1.65, -1.3): e = (.14 + .15 * math.cos(a), -1.08 + .15 * math.sin(a)); C.stroke([(.14, -1.08), e], .010, UMBER, 0); C.dot(*e, .022, TEAL * 1.4, 10)
    C.tr = old
def flamingo(x, y, s, f=1, down=False):
    old = C.tr; C.tr = lambda p, o=old: o(np.array(p) * (s * f, s) + (x, y)); pk, dk = c3(.90, .66, .56), c3(.70, .36, .28)
    C.stroke([(.02, -.92), (.0, -.45), (.01, 0)], .030, dk); C.stroke([(-.06, -.92), (-.10, -.60), (-.02, -.40), (-.06, -.02)] if False else [(-.05, -.92), (-.06, -.45), (-.05, .02)], .028, dk * .9)
    B = catmull([(.17, -1.06), (.10, -1.17), (-.10, -1.18), (-.34, -1.02), (-.20, -.93), (.0, -.86), (.13, -.92)], True, 8); C.fill(B, dk, pk, (0, -.85), (0, -1.2)); W = catmull([(.06, -1.10), (-.10, -1.13), (-.36, -.98), (-.12, -.96)], True, 7); C.fill(W, PALE, pk, (.05, -1.1), (-.3, -1.0)); [C.stroke([(.02 - .07 * i, -1.10 + .01 * i), (-.08 - .07 * i, -1.0 + .005 * i)], .012, dk, 2) for i in range(4)]
    nk = [(.13, -1.05), (.27, -1.10), (.27, -1.28), (.15, -1.42), (.14, -1.58), (.24, -1.68), (.33, -1.63)] if not down else [(.13, -1.05), (.30, -1.12), (.40, -.98), (.36, -.72), (.40, -.45), (.48, -.32), (.52, -.22)]
    P = catmull(nk, n=9); C.stroke(P, .075, dk); C.stroke(P, .055, pk); h = P[-1]; C.dot(*h, .052, pk, 14)
    C.fill([h + (.03, -.02), h + (.12, .03), h + (.10, .11), h + (.03, .04)] if not down else [h + (.03, .02), h + (.03, .12), h + (-.05, .10), h + (-.03, .03)], UMBER); C.dot(h[0] + .005, h[1] - .01, .011, UMBER, 8); C.tr = old
def edge(w=5, col=UMBER, inner=OCHRE):
    """The painted border round a panel: dark line, ochre band with dashes, cream line."""
    a, b = C.w, C.h; C.ring(0, 0, a, b, w * .5, col); C.ring(w * .5, w * .5, a - w * .5, b - w * .5, w, inner); st = w * 1.9
    for x in np.arange(w, a - w, st): [C.dot(x + st / 2, y, w * .30, RUST, 8) for y in (w, b - w)]
    for y in np.arange(w * 1.5, b - w * 1.5, st): [C.dot(x, y + st / 2, w * .30, RUST, 8) for x in (w, a - w)]
    C.ring(w * 1.5, w * 1.5, a - w * 1.5, b - w * 1.5, w * .4, PALE)
def corner(r, col, col2):
    for x, a0 in ((0, 0), (C.w, pi / 2)):
        for y in (0, C.h): b = (0 if x == 0 else pi) ; d = (1 if y == 0 else -1); [petal(x, y, b + (1 if x == 0 else -1) * d * (.18 + .30 * i), r * .25, r, r * .30, col, col2, UMBER) for i in range(5)]


# ---- side board, bay A: two peacocks at a flowering bush, on faded cream -----------------------------------------------
def paint():
    C.reg('bayA'); C.rect(0, 0, C.w, C.h, CREAM, SAND); cx = C.w / 2
    for f in (1, -1): peacock(cx - f * 62, 152, 98, f, (-.18, .62), .30); [sprig(cx - f * k, 158, -pi / 2 - f * .9, 34, f, BRICK) for k in (150, 186)]
    flower(cx, 60, 34, 10); [leaf(cx, 92, pi / 2 + a, 40, 17) for a in (-1.15, -.55, .55, 1.15)]; C.stroke([(cx, 92), (cx, 164)], 5, DEEPT); flower(cx - 24, 118, 14, 7, .3, (BRICK, CREAM, OCHRE)); flower(cx + 24, 118, 14, 7, .1, (BRICK, CREAM, OCHRE)); C.rect(0, 160, C.w, 180, SAGE * .8, SAGE * .55); [C.stroke([(x, 172), (x + 2 * math.sin(x), 160 - 6 * abs(math.sin(x * 1.7)))], 2.2, SAGE * 1.1, 1) for x in range(12, 420, 7)]; edge(6)
    # ---- bay B: a great diamond with a flower, scrolls in the corners, on rust
    C.reg('bayB'); C.rect(0, 0, C.w, C.h, RUST * 1.05, RUST * .82); cx, cy = C.w / 2, C.h / 2; dia = lambda a, b, col: C.fill([(cx - a, cy), (cx, cy - b), (cx + a, cy), (cx, cy + b)], col)
    for a, col in ((1, UMBER), (.965, OCHRE), (.86, UMBER), (.84, CREAM), (.76, TEAL), (.62, DEEPT)): dia(150 * a, 82 * a, col)
    for i in range(24):  # beads along the ochre border
        t = i / 24 * 4; k, u = int(t), t % 1; q = [(-1, 0), (0, -1), (1, 0), (0, 1), (-1, 0)]; C.dot(cx + 137 * (q[k][0] * (1 - u) + q[k + 1][0] * u), cy + 75 * (q[k][1] * (1 - u) + q[k + 1][1] * u), 2.7, RUST, 10)
    flower(cx, cy, 43, 12, 0, (BRICK, PALE, OCHRE)); [flower(cx + sx * 84, cy, 14, 7, .2, (OCHRE * .8, PALE, BRICK)) for sx in (1, -1)]
    for sx in (1, -1):
        for sy in (1, -1): sprig(cx + sx * 190, cy + sy * 14, (0 if sx < 0 else pi) + sx * sy * -1.15 * -1, 78, -sx * sy * -1, OCHRE); flower(cx + sx * 178, cy + sy * 56, 17, 8, .2, (OCHRE * .85, PALE, BRICK))
        flower(cx + sx * 186, cy, 11, 6, 0, (CREAM * .8, PALE, BRICK))
    edge(6, UMBER, CREAM)
    # ---- wheel disc: petals round the hub
    C.reg('disc'); C.rect(0, 0, C.w, C.h, RUST); c = 88
    for r, col in ((88, RUST * .9), (80, UMBER), (77, CREAM), (70, BRICK)): C.dot(c, c, r, col, 60)
    for i in range(12): petal(c, c, i * pi / 6, 26, 68, 25, OCHRE * .75, PALE, UMBER)
    for i in range(24): C.dot(c + 73.5 * math.cos(i * pi / 12), c + 73.5 * math.sin(i * pi / 12), 2.4, RUST, 10)
    C.dot(c, c, 28, UMBER, 40); C.dot(c, c, 25, TEAL, 40)
    # ---- visor board (right half; the left edge is the middle): a rising sun, a peacock and flowers
    C.reg('crown'); C.rect(0, 0, C.w, C.h, OCHRE * 1.02, CREAM)
    for i in range(17): a = -pi / 2 + (i - 8) * .115 * 1.7; C.fill([(0, 128), (240 * math.cos(a - .055), 128 + 240 * math.sin(a - .055)), (240 * math.cos(a + .055), 128 + 240 * math.sin(a + .055))], BRICK, OCHRE, (0, 128), (0 + 170 * math.cos(a), 128 + 170 * math.sin(a)), .85)
    C.dot(0, 122, 62, UMBER, 60); flower(0, 122, 60, 18, 0, (BRICK, PALE, OCHRE)); C.dot(0, 122, 24, UMBER, 40); C.dot(0, 122, 21, OCHRE, 40); C.dot(0, 122, 13, PALE, 30)
    peacock(128, 148, 100, -1, (-.16, .50), .34); flower(342, 50, 28, 9, .2); flower(396, 96, 21, 8, .5, (OCHRE * .8, PALE, BRICK)); leaf(342, 78, 1.9, 40, 16); leaf(350, 76, 1.0, 44, 17); leaf(396, 118, 1.6, 26, 12); sprig(300, 158, -.9, 46, 1); sprig(410, 158, -2.2, 44, -1)
    C.rect(0, 151, C.w, 170, RUST); [petal(x, 169, -pi / 2, 0, 15, 13, OCHRE * .8, PALE, UMBER) for x in range(8, 430, 16)]; C.rect(0, 149, C.w, 152, UMBER); C.rect(0, 0, C.w, 7, RUST); C.rect(0, 7, C.w, 9, PALE); C.rect(C.w - 6, 0, C.w, C.h, RUST)
    # ---- tailgate (right half): big wheel of petals in the middle, peacock, flowers
    C.reg('gate'); C.rect(0, 0, C.w, C.h, CREAM, SAND * 1.02); C.dot(0, 85, 74, UMBER, 60); C.dot(0, 85, 71, OCHRE, 60); [C.dot(65 * math.cos(i * pi / 16), 85 + 65 * math.sin(i * pi / 16), 2.8, RUST, 10) for i in range(-8, 9)]; C.dot(0, 85, 59, UMBER, 60); C.dot(0, 85, 57, TEAL, 60); flower(0, 85, 55, 14, 0, (RUST, PALE, OCHRE)); peacock(142, 150, 98, -1, (-.10, .62), .34)
    flower(352, 48, 25, 9, .2, (BRICK, PALE, OCHRE)); leaf(352, 74, 2.1, 34, 14); leaf(356, 74, 1.1, 34, 14); sprig(330, 156, -1.0, 40, 1); [petal(C.w, y, pi, 4, 24, 18, RUST, PALE, UMBER) for y in range(18, 170, 19)]; C.rect(0, 154, C.w, 170, SAGE * .75, SAGE * .55); a, b = C.w, C.h
    for w, col in ((9, RUST), (3, UMBER)): C.rect(0, 0, a, w, col); C.rect(0, b - w, a, b, col); C.rect(a - w, 0, a, b, col)
    [C.dot(x, y, 2, PALE, 8) for x in range(6, 400, 12) for y in (6, b - 6)]
    # ---- mud flap and small square panels
    C.reg('flap'); C.rect(0, 0, C.w, C.h, UMBER * 1.2, UMBER * .9); flower(91, 80, 56, 12, 0, (OCHRE * .85, PALE, BRICK)); [flower(91 + sx * 68, 80 + sy * 62, 15, 7, .3, (BRICK, PALE, OCHRE)) for sx in (1, -1) for sy in (1, -1)]; C.ring(3, 3, C.w - 3, C.h - 3, 3, OCHRE)
    # ---- door: flamingos in the shallows under a low sun, seen through a painted arch
    C.reg('door'); C.rect(0, 0, C.w, C.h, RUST * 1.06, RUST * .86); arch = catmull([(44, 296), (44, 200), (48, 140), (76, 96), (118, 74), (150, 58), (190, 32), (230, 58), (262, 74), (304, 96), (332, 140), (336, 200), (336, 296)], n=8)
    grow = lambda k: np.array([190, 190]) + (arch - (190, 190)) * k; C.fill(grow(1.10), UMBER); C.fill(grow(1.085), OCHRE); C.fill(grow(1.025), UMBER); C.fill(grow(1.012), PALE); C.fill(grow(.985), c3(.80, .53, .37), c3(.93, .78, .55), (190, 40), (190, 205)); a = grow(1.055); [C.dot(*a[i], 2.6, RUST, 10) for i in range(0, len(a), 3)]
    C.dot(190, 178, 34, c3(.95, .80, .52), 40); C.dot(190, 178, 26, PALE, 40)
    for x0, x1, y in ((90, 170, 118), (205, 300, 104), (230, 310, 142), (75, 130, 150)): C.stroke(catmull([(x0, y), ((x0 + x1) / 2, y - 5), (x1, y + 1)], n=6), 5, c3(.93, .72, .56), 2, .8)
    C.fill(np.concatenate([catmull([(48, 205), (90, 192), (128, 176), (160, 186), (200, 197), (250, 190), (300, 199), (333, 204)], n=5), [(333, 215), (48, 215)]]), c3(.50, .37, .35), c3(.62, .46, .40), (0, 180), (0, 212)); C.rect(47, 206, 333, 292, c3(.72, .63, .56), c3(.40, .47, .47))
    for i in range(26): y = 212 + i * 3; x = 190 + 22 * math.sin(i * 7.3); w = 10 + i * .9; C.stroke([(x - w, y), (x + w, y)], 1.9, c3(.95, .82, .60), 2, .85)
    flamingo(138, 268, 104, 1); flamingo(238, 272, 96, -1); flamingo(290, 252, 60, -1, True); flamingo(92, 246, 52, 1); [C.stroke(catmull([(x, y), (x + 5, y - 4), (x + 10, y), (x + 15, y - 4), (x + 20, y)], n=4), 1.8, UMBER, 2) for x, y in ((110, 92), (240, 82), (262, 96))]
    for sx in (-1, 1): X = 190 + sx * 146; flower(X, 48, 27, 9, .2, (OCHRE * .85, PALE, BRICK)); leaf(X - sx * 4, 76, pi / 2 + sx * .2, 34, 14); sprig(X + sx * 18, 36, pi if sx > 0 else 0, 40, sx, OCHRE)
    C.rect(12, 300, 368, 330, CREAM); [C.fill([(x, 315), (x + 13, 303), (x + 26, 315), (x + 13, 327)], col) or C.dot(x + 13, 315, 3.4, PALE, 10) for i, x in enumerate(range(21, 350, 26)) for col in ((TEAL, BRICK)[i % 2],)]; C.ring(12, 300, 368, 330, 2, UMBER); edge(8)
    # ---- tall narrow panel: a pot of flowers
    C.reg('vase'); C.rect(0, 0, C.w, C.h, CREAM, SAND); cx = 80; C.fill(catmull([(cx - 26, 246), (cx - 40, 270), (cx - 34, 300), (cx - 18, 316), (cx + 18, 316), (cx + 34, 300), (cx + 40, 270), (cx + 26, 246)], True, 6), RUST, BRICK, (cx - 40, 280), (cx + 30, 270)); C.rect(cx - 30, 238, cx + 30, 247, UMBER); C.stroke([(cx - 36, 278), (cx, 282), (cx + 36, 278)], 5, OCHRE); [C.dot(cx + x, 296 - abs(x) * .08, 3, PALE, 10) for x in (-20, -10, 0, 10, 20)]
    for p in ([(cx, 240), (cx - 4, 170), (cx, 70)], [(cx - 6, 240), (cx - 30, 190), (cx - 38, 130)], [(cx + 6, 240), (cx + 30, 190), (cx + 38, 130)], [(cx - 10, 240), (cx - 44, 222), (cx - 50, 200)], [(cx + 10, 240), (cx + 44, 222), (cx + 50, 200)]): C.stroke(catmull(p, n=8), 4, DEEPT)
    for x, y, a, L in ((-8, 215, -2.2, 34), (8, 215, -.9, 34), (-4, 165, -2.4, 30), (4, 160, -.7, 30), (-32, 160, -2.6, 24), (32, 160, -.5, 24), (0, 120, -2.3, 26), (0, 118, -.8, 26), (-36, 226, 2.9, 24), (36, 226, .2, 24)): leaf(cx + x, y, a, L, L * .42)
    flower(cx, 62, 36, 10); flower(cx - 40, 122, 24, 9, .2, (OCHRE * .85, PALE, BRICK)); flower(cx + 40, 122, 24, 9, .2, (OCHRE * .85, PALE, BRICK)); flower(cx - 50, 196, 17, 8, .1, (BRICK, CREAM, OCHRE)); flower(cx + 50, 196, 17, 8, .1, (BRICK, CREAM, OCHRE)); flower(cx, 170, 19, 8, 0, (TEAL, PALE, OCHRE)); edge(7, UMBER, BRICK)
    # ---- long borders. Each repeats evenly, so the strip can run on
    C.reg('b1'); C.rect(0, 0, 1024, 38, RUST, RUST * .85); [petal(16 + i * 32, 36, -pi / 2, 0, 28, 29, OCHRE * .8, PALE, UMBER) for i in range(32)]; [C.dot(i * 32, 9, 3.4, CREAM, 12) for i in range(33)]; C.rect(0, 0, 1024, 3, UMBER); C.rect(0, 35, 1024, 38, UMBER)
    C.reg('b2'); C.rect(0, 0, 1024, 38, CREAM)
    for i in range(32): x = i * 32 + 16; C.fill([(x - 15, 19), (x, 5), (x + 15, 19), (x, 33)], UMBER); C.fill([(x - 12.5, 19), (x, 7.5), (x + 12.5, 19), (x, 30.5)], (RUST, TEAL)[i % 2]); C.fill([(x - 7, 19), (x, 12.5), (x + 7, 19), (x, 25.5)], OCHRE); C.dot(x, 19, 2.2, PALE, 10); [C.fill([(x + 16 - 6, y), (x + 16 + 6, y), (x + 16, y + d)], BRICK) for y, d in ((3, 7), (35, -7))]
    C.rect(0, 0, 1024, 3, RUST); C.rect(0, 35, 1024, 38, RUST)
    C.reg('b3'); C.rect(0, 0, 1024, 38, TEAL * .72, DEEPT); x = np.linspace(-8, 1032, 520); C.stroke(np.stack([x, 19 + 8 * np.sin(x / 64 * 2 * pi)], 1), 2.6, SAGE * 1.5)
    for i in range(32): X = i * 32; up = -1 if i % 2 else 1; [leaf(X + 8 + k, 19 + 5 * up, up * a, 17, 8, SAGE * 1.25) for k, a in ((0, -.9), (6, .8))]; flower(X + 16, 19 - 6 * up * -1 * -1, 8.5, 6, .3 * i, (BRICK, PALE, OCHRE), None)
    C.rect(0, 0, 1024, 3, OCHRE); C.rect(0, 35, 1024, 38, OCHRE)
    C.reg('b4'); C.rect(0, 0, 1024, 44, CREAM)
    for i in range(16): x = i * 64; C.fill([(x, 4), (x + 20, 4), (x + 36, 22), (x + 20, 40), (x, 40), (x + 16, 22)], RUST); C.fill([(x + 26, 4), (x + 34, 4), (x + 50, 22), (x + 34, 40), (x + 26, 40), (x + 42, 22)], OCHRE)
    C.rect(0, 0, 1024, 4, UMBER); C.rect(0, 40, 1024, 44, UMBER)


def noise(f, seed, fy=None):
    """Smooth value noise over the sheet, f cells across, fy down."""
    fy = fy or f; r = np.random.default_rng(seed).random((fy + 1, f + 1)).astype(np.float32); x = np.arange(N) / N * f; y = np.arange(N) / N * fy; i, j = x.astype(int), y.astype(int); a, b = x - i, y - j; a, b = (a * a * (3 - 2 * a))[None], (b * b * (3 - 2 * b))[:, None]
    return (r[j][:, i] * (1 - a) + r[j][:, i + 1] * a) * (1 - b) + (r[j + 1][:, i] * (1 - a) + r[j + 1][:, i + 1] * a) * b
def fbm(f, o, seed, asp=1): return sum(noise(min(512, f * 2 ** k), seed + k * 13, max(1, int(min(512, f * 2 ** k) * asp))) * .5 ** k for k in range(o)) / sum(.5 ** k for k in range(o))
sm = lambda a, b, x: np.clip((x - a) / (b - a), 0, 1) ** 2 * (3 - 2 * np.clip((x - a) / (b - a), 0, 1))


def finish():
    im = C.img.reshape(N, S, N, S, 3).mean((1, 3)); y, x = np.mgrid[0:N, 0:N]; lay = lambda a, k, col: a * (1 - k[..., None]) + col * k[..., None]
    zone = lambda n: tuple((slice(REG[n][1], REG[n][3]), slice(REG[n][0], REG[n][2]))); big, mid, fine, grit = fbm(5, 5, 3), fbm(22, 4, 9), fbm(120, 3, 21), fbm(300, 2, 33); drip, grain = fbm(150, 3, 41, .035), fbm(5, 6, 55, 46)
    # --- worn sheet metal (light, so the model can tint it cream, rust or ochre)
    z = zone('sheet'); sh = np.ones((N, N, 3), np.float32) * c3(.86, .80, .68); sh *= (.90 + .20 * big + .07 * (fine - .5))[..., None]; sh = lay(sh, .30 * sm(.50, .72, mid), PALE); sh = lay(sh, .34 * sm(.52, .75, drip), c3(.56, .36, .22)); chip = sm(.665, .695, mid * .55 + fine * .45 + (big - .5) * .25); halo = sm(.60, .69, mid * .55 + fine * .45 + (big - .5) * .25); sh = lay(sh, halo * .42, c3(.62, .40, .24)); sh = lay(sh, chip, c3(.27, .145, .085) * 1.05); sh = lay(sh, chip * sm(.55, .7, grit), c3(.44, .22, .11)); im[z] = sh[z]
    # --- bare wood, grain along x, and boards with old paint left on them
    k = np.sin((grain * 22 + big * 5) * 2 * pi) * .5 + .5; wood = lay(np.ones((N, N, 3), np.float32) * c3(.42, .27, .16), .55 * k * sm(.35, .7, fbm(6, 4, 60, 30)), c3(.24, .14, .08)); wood = lay(wood, .5 * sm(.52, .74, fbm(4, 5, 71, 24)), c3(.58, .44, .30)); wood *= (.86 + .3 * fine)[..., None]
    for n in ('wood', 'plank'):
        z = zone(n); x0, y0, x1, y1 = REG[n]; h = (y1 - y0) / 4; row = ((y - y0) / h); seam = np.minimum(row % 1, 1 - row % 1) * h; w = wood * (.86 + .28 * np.random.default_rng(5).random(8)[np.clip(row, 0, 7).astype(int)])[..., None]
        if n == 'plank': on = sm(.40, .50, fine * .35 + mid * .35 + fbm(8, 4, 88, 16) * .45 - .10 * np.exp(-seam / 2.5)); w = lay(w, on * .94, c3(.84, .78, .66)); w = w * (.90 + .16 * k * on + .06 * fine)[..., None]
        w = w * (1 - .75 * np.exp(-(seam / 1.4) ** 2))[..., None]; [w.__setitem__((slice(int(y0 + (r + .5) * h) - 2, int(y0 + (r + .5) * h) + 2), slice(q - 2, q + 2)), c3(.13, .08, .05)) for r in range(4) for q in (x0 + 14 + 6 * r, x1 - 18 - 5 * r, (x0 + x1) // 2 + 9 * r)]; im[z] = w[z]
    # --- age on the paintings: sun, board joints, chips to bare wood, brush marks, dirt in the lower edge
    for n in ('bayA', 'bayB', 'disc', 'crown', 'gate', 'flap', 'door', 'vase', 'b1', 'b2', 'b3', 'b4'):
        z = zone(n); x0, y0, x1, y1 = REG[n]; a = im[z]; g = a.mean(-1, keepdims=True); a = a * .86 + g * .14; a = a * (.93 + .16 * big[z] + .10 * (grain[z] - .5))[..., None]; a = lay(a, .17 * sm(.45, .8, mid[z]), c3(.86, .78, .66)); e = np.minimum(np.minimum(x - x0, x1 - 1 - x), np.minimum(y - y0, y1 - 1 - y))[z] if n[0] != 'b' or n[1] in 'aA' else np.minimum(y - y0, y1 - 1 - y)[z]; seam = np.zeros_like(g[..., 0])
        for q in {'bayA': (.34, .67), 'bayB': (.34, .67), 'crown': (.5,), 'gate': (.34, .67), 'vase': (.5,)}.get(n, ()): Y = (y - y0)[z] / (y1 - y0) if n != 'vase' else (x - x0)[z] / (x1 - x0); d = abs(Y - q) * ((y1 - y0) if n != 'vase' else (x1 - x0)); seam = np.maximum(seam, np.exp(-(d / 1.1) ** 2)); a = lay(a, .30 * np.exp(-((d - 2.2) / 1.2) ** 2), PALE)
        v = fine[z] * .45 + mid[z] * .45 + fbm(10, 3, 95, 12)[z] * .10 + .12 * np.exp(-e / 7) + .07 * seam; a = lay(a, .42 * sm(.625, .69, v), c3(.70, .55, .38)); a = lay(a, sm(.685, .71, v), wood[z] * .85); a = lay(a, .22 * sm(.56, .78, drip[z]), c3(.34, .21, .13)); a = a * (1 - .72 * seam)[..., None]; im[z] = a
    return np.clip(im, 0, 1)


if __name__ == '__main__':
    import bpy
    paint(); a = finish(); im = bpy.data.images.new('lorry_d', N, N); im.colorspace_settings.name = 'Non-Color'; px = np.ones((N, N, 4), np.float32); px[..., :3] = a[::-1]; im.pixels.foreach_set(px.ravel())
    os.makedirs(os.path.join(HERE, 'build', 'tex'), exist_ok=True); im.filepath_raw = os.path.join(HERE, 'build', 'tex', 'lorry_d.png'); im.file_format = 'PNG'; im.save(); print('saved lorry_d')
