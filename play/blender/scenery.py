# The far world: the black hill, the round mud huts, flamingos. Run: Blender -b -P scenery.py -- <hill|hut|flamingo> [preview] [export]
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from sdf import *
ARG = sys.argv[sys.argv.index('--') + 1:]; OUT = os.environ.get('OUT', '/tmp'); reset()
TEX = os.path.join(HERE, 'build', 'tex')
def shade(o, dist, floor=True):
    bake_ao([o], dist, 48, ground=floor); bake_shade(o)
if 'hill' in ARG:  # 1500 m long, 150 m high, strata tipped and gullied, scree at the foot
    mat('rock', (.2, .16, .15), .95, vcol='Tint'); nx, nz = 190, 100; r = np.random.default_rng(5); X, Z = np.meshgrid(np.linspace(-1, 1, nx), np.linspace(-1, 1, nz), indexing='ij')
    def vn(x, y, f, s):
        g = np.random.default_rng(s).random((64, 64)); x, y = x * f + 31.3, y * f + 17.7; i, j = np.floor(x).astype(int), np.floor(y).astype(int); a, b = x - i, y - j; a, b = a * a * (3 - 2 * a), b * b * (3 - 2 * b); G = lambda p, q: g[p % 64, q % 64]; return (G(i, j) * (1 - a) + G(i + 1, j) * a) * (1 - b) + (G(i, j + 1) * (1 - a) + G(i + 1, j + 1) * a) * b
    def fb(x, y, f, s, o=5, rid=False):
        t = 0; a = 1; m = 0
        for k in range(o): v = vn(x, y, f * 2 ** k, s + k); t = t + (1 - abs(v * 2 - 1) if rid else v) * a; m += a; a *= .5
        return t / m
    xw = X + (fb(X, Z * .5, 3, 9) - .5) * .25; prof = np.interp(xw, [-1, -.82, -.60, -.38, -.20, -.05, .10, .30, .52, .75, 1], [0, .10, .34, .52, .86, 1.0, .82, .60, .36, .12, 0]); prof = prof * (.86 + .28 * fb(X, X * 0, 6, 3)); across = np.clip(1 - np.abs(Z + .15 * np.sin(X * 4)) ** 1.35, 0, 1)
    gul = fb(X, Z * .7, 7, 21, 5, True); H = prof * across ** 1.15 * (.66 + .52 * gul) + .015 * fb(X, Z, 24, 4); st = H * 11 + X * 2.2; stp = np.floor(st) + np.clip((st - np.floor(st)) * 2.2 - .6, 0, 1); H = H * .55 + (stp - X * 2.2) / 11 * .45 * (H > .05) + H * .45 * (H <= .05); edge = np.clip((1 - np.maximum(np.abs(X), np.abs(Z))) * 9, 0, 1); H = np.maximum(H, 0) * edge - .004
    o = grid('hill', lambda i, j: P(Z[int(i), int(j)] * 330, X[int(i), int(j)] * 750, H[int(i), int(j)] * 158), list(range(nx)), list(range(nz)), 'rock', uv=False); fix_normals(o); me = o.data
    nr = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get('normal', nr); up = np.abs(nr.reshape(-1, 3)[:, 2])
    def tc(l, w, h): q = np.sin(h * .42 + w * .012) * .5 + .5; k = np.clip((up - .55) * 2.6, 0, 1)[:, None]; b = np.array([.155, .125, .125]) * (1 - q[:, None]) + np.array([.235, .185, .165]) * q[:, None]; return b * (1 - k * .5) + np.array([.33, .265, .215]) * k * .5 + np.exp(-h / 7)[:, None] * np.array([.16, .13, .11])
    tint(o, tc); objs = [o]; view = {'a': ((-1500, 500, 6), (0, 0, 55), 40)}; ao = 60
if 'hut' in ARG:  # a bhunga: thick round wall, thatch cone, raised plinth, wooden door
    mat('wall', (.8, .7, .6), .9, image=TEX + '/wall.png'); mat('thatch', (.6, .5, .3), 1, image=TEX + '/wall.png'); mat('mud', (.58, .43, .32), .95); mat('wood', (.30, .18, .10), .7); mat('glow', (1, .7, .4), .5, emit=(1, .5, .18, 5)); mat('red', (.62, .05, .05), .85); mat('indigo', (.12, .14, .42), .85); mat('cloth', (.6, .1, .1), .85, image=TEX + '/cloth.png'); mat('cream', (.86, .8, .68), .8)
    r = np.random.default_rng(3); R = 2.7; n = 64; parts = []
    wall = grid('wall', lambda a, h: P(math.cos(a) * (R + .05 * math.sin(a * 5) + (.10 * (1 - h / 2.35) ** 3)), math.sin(a) * (R + .05 * math.sin(a * 5) + (.10 * (1 - h / 2.35) ** 3)), .35 + h), lin(0, 2 * pi, n + 1), lin(0, 2.35, 14), 'wall', flip=False)
    for lp in wall.data.loops: q = wall.data.uv_layers[0].data[lp.index]; q.uv = (q.uv[0] * 2, .502 + .496 * q.uv[1])
    fix = prism('c', rounded([(-.52, .3), (.52, .3), (.52, 2.12), (-.52, 2.12)], .06), 'l', 1.5, 3.4); mod(wall, 'SOLIDIFY', thickness=.32, offset=-1); cut(wall, fix)
    for s in (1, -1): cut(wall, prism('w', rounded([(s * 1.25, 1.25), (s * 1.75, 1.25), (s * 1.75, 1.75), (s * 1.25, 1.75)], .05), 'l', 1.2, 3.2))
    soft(wall, 40, .015); parts.append(wall); parts.append(lathe('glow', [(R - .45, .4), (R - .45, 2.5)], 'h', (0, 0, 0), 24, 'glow'))
    plinth = lathe('plinth', [(0.01, .36), (3.45, .36), (3.62, .30), (3.72, .16), (3.80, 0)], 'h', (0, 0, 0), 48, 'mud'); parts.append(plinth); parts.append(box('step', (3.5, 4.15), (-.7, .7), (0, .18), 'mud', .05, 3))
    def roofp(a, t, k=0):  # thatch in four overlapping skirts with a ragged hem
        return a, t
    skirts = [(.10, 1.45, 4.55, 3.55), (1.15, 2.45, 3.80, 2.98), (2.12, 3.30, 3.10, 2.45)]
    for q, (r0, r1, h0, h1) in enumerate(skirts):
        jag = r.random(97) * .16; jag[-1] = jag[0]
        o = grid('thatch', lambda i, t: (lambda a, rr, hh: P(math.cos(a) * rr, math.sin(a) * rr, hh))(i / 96 * 2 * pi, r0 + (r1 - r0 + jag[int(i) % 96] * 1.0) * t, h0 + (h1 - h0) * (t ** .92) - jag[int(i) % 96] * .55 * t + (.02 * math.sin(i * 1.7) * t)), list(range(97)), lin(0, 1, 9), 'thatch', flip=True)
        for lp in o.data.loops: uvq = o.data.uv_layers[0].data[lp.index]; uvq.uv = ((uvq.uv[0] * 6 % 1.0001) * .48 + .01, .01 + .48 * (.15 + .8 * uvq.uv[1]))
        mod(o, 'SOLIDIFY', thickness=.13, offset=-1); parts.append(o)
    parts += [lathe('knot', [(.001, 4.92), (.10, 4.86), (.14, 4.70), (.09, 4.60), (.20, 4.50), (.26, 4.38)], 'h', (0, 0, 0), 14, 'thatch'), tube('ropeh', [(math.cos(a) * 1.52, math.sin(a) * 1.52, 3.55) for a in lin(0, 2 * pi, 33)[:-1]], .03, 'cream', 6, closed=True)]
    for i in range(20): a = i / 20 * 2 * pi; parts.append(tube('raft', [(math.cos(a) * 2.5, math.sin(a) * 2.5, 2.86), (math.cos(a) * 3.22, math.sin(a) * 3.22, 2.40)], .035, 'wood', 5))
    for s in (1, -1): parts.append(box('jamb', (2.42, 2.80), (s * .52 - .05, s * .52 + .05), (.36, 2.16), 'wood', .012)); d = box('leaf', .05, .50, 1.72, 'wood', .012, 2, None, (0, s * -.25, 0)); d.data.transform(Matrix.Translation(P(2.74, s * .52, 1.24)) @ Matrix.Rotation(s * 1.9, 4, 'Z')); parts.append(d)
    parts.append(box('lint', (2.40, 2.84), (-.62, .62), (2.12, 2.24), 'wood', .012)); parts.append(box('thr', (2.4, 2.86), (-.58, .58), (.34, .40), 'wood', .01))
    for i in range(7):  # toran over the door
        w = lerpw = -.5 + i * 1 / 6; v = [P(2.86, w - .075, 2.13), P(2.86, w + .075, 2.13), P(2.87, w, 1.93)]; parts.append(obj('tor', v, [(0, 1, 2)], 'cloth', [((i % 8) / 8 + .01, .498), ((i % 8 + 1) / 8 - .01, .498), ((i % 8 + .5) / 8, .262)]))
    # the same house for far away: one wall, one roof, lit door and windows
    fw = grid('fw', lambda a, h: P(math.cos(a) * R, math.sin(a) * R, .35 + h), lin(0, 2 * pi, 25), lin(0, 2.35, 2), 'wall', flip=False)
    for lp in fw.data.loops: q = fw.data.uv_layers[0].data[lp.index]; q.uv = (q.uv[0] * 2, .502 + .496 * q.uv[1])
    fr = grid('fr', lambda i, t: P(math.cos(i) * (.10 + 3.28 * t), math.sin(i) * (.10 + 3.28 * t), 4.75 - 2.42 * t ** .95), lin(0, 2 * pi, 25), lin(0, 1, 3), 'thatch')
    for lp in fr.data.loops: q = fr.data.uv_layers[0].data[lp.index]; q.uv = ((q.uv[0] * 6 % 1.0001) * .48 + .01, .01 + .48 * (.15 + .8 * q.uv[1]))
    lit = [grid('lit', lambda w, h, a=a, r_=r_: (lambda l, ww: P(l * math.cos(a) - ww * math.sin(a), l * math.sin(a) + ww * math.cos(a), h))(r_, w), lin(-ww_, ww_, 2), lin(h0_, h1_, 2), 'glow') for a, r_, ww_, h0_, h1_ in ((0, 2.75, .42, .40, 2.05), (.59, 2.74, .24, 1.27, 1.73), (-.59, 2.74, .24, 1.27, 1.73))]
    far = join([fw, fr, lathe('fp', [(2.5, .36), (3.45, .36), (3.80, 0)], 'h', (0, 0, 0), 24, 'mud')] + lit, 'hutfar'); print('TRIS hutfar', tris(far))
    objs = [join(parts, 'hut'), far]; view = {'a': ((11, 5, 1.7), (0, 0, 2.1), 45)}; ao = 1.6
if 'flamingo' in ARG:
    mat('bird', (.95, .75, .72), .7, vcol='Tint'); objs = []
    def paintb(l, w, h):  # pale rose, coral on the wing, black bill tip
        b = np.outer(np.ones_like(l), (.93, .79, .76)); return b
    c = Clay((-.55, -.22, -.02), (.62, .22, 1.52), .0085); c.ball((0, 0, .90), (.23, .115, .125), .05, .30); c.ball((-.20, 0, .84), (.17, .07, .07), .06, .5); c.ball((.10, 0, .95), (.13, .09, .10), .05)
    nk = [(.16, 0, .98), (.29, 0, 1.00), (.33, 0, 1.12), (.25, 0, 1.23), (.19, 0, 1.33), (.23, 0, 1.43), (.31, 0, 1.45)]; c.chain(nk, [.055, .036, .028, .025, .023, .023, .028], .02); c.ball((.335, 0, 1.445), (.048, .030, .034), .015, .2); c.chain([(.37, 0, 1.435), (.43, 0, 1.40), (.445, 0, 1.345)], [.020, .019, .007], .01)
    for w, k in ((.045, .10), ): c.chain([(-.02, .045, .82), (0, .045, .60)], [.045, .016], .03); c.chain([(0, .045, .60), (.02, .045, .43), (-.01, .045, .02)], [.012, .016, .010], .008); c.ball((.03, .045, .012), (.055, .035, .010), .008)
    st = c.mesh('stand', 'bird', 1500)
    def t1(l, w, h):
        b = np.outer(np.ones_like(l), (.94, .81, .78)); q = lambda col, m: np.where(m[:, None], np.array(col), b); b = q((.90, .55, .52), (h > .78) & (h < 1.0) & (np.abs(w) > .07) & (l < .1)); b = q((.86, .47, .47), h < .74); b = q((.87, .60, .58), (l > .385) & (h > 1.3)); b = q((.09, .07, .08), (l > .415) & (h < 1.395) & (h > 1.3)); b = q((.20, .10, .12), (l < -.27) & (h > .6)); return b
    tint(st, t1); objs.append(st)
    c = Clay((-1.0, -.2, -.25), (1.05, .2, .25), .009); c.ball((0, 0, 0), (.25, .10, .10), .05); c.chain([(.18, 0, .02), (.45, 0, .035), (.75, 0, .01), (.88, 0, .02)], [.055, .027, .022, .026], .02); c.ball((.90, 0, .02), (.05, .03, .033), .015); c.chain([(.93, 0, .012), (.985, 0, -.012), (1.0, 0, -.06)], [.02, .018, .007], .01); c.chain([(-.18, .03, -.02), (-.5, .035, -.01), (-.92, .035, .0)], [.045, .013, .010], .02)
    fb2 = c.mesh('flyb', 'bird', 1000); tint(fb2, lambda l, w, h: np.where((l > .965)[:, None], (.09, .07, .08), np.where((l < -.25)[:, None], (.86, .47, .47), (.94, .81, .78))))
    def wing(i, t):  # i 0..1 along the span, t 0..1 leading to trailing edge; feathers cut the hem
        sp = .06 + i * .76; chord = .30 * (1 - i ** 2.6 * .62) ; le = .11 + .05 * math.sin(i * 3.0) - .20 * i ** 2.2; hem = (.035 * (int(i * 26) % 2)) * (t > .95); return P(le - chord * t + hem, sp, .035 + .02 * math.sin(t * pi) * (1 - i))
    w1 = grid('wing', wing, lin(0, 1, 27), lin(0, 1, 5), 'bird'); mod(w1, 'SOLIDIFY', thickness=.006, offset=0); tint(w1, lambda l, w, h: np.where(((np.abs(w) > .52) | (l < -.10 + .0 * w))[:, None], (.10, .07, .08), np.where((l > .02)[:, None], (.88, .45, .43), (.93, .68, .64)))); w2 = dup(w1, mirror=True); fly = join([fb2, w1, w2], 'fly'); objs.append(fly)
    if 'preview' in ARG: fly.data.transform(Matrix.Translation(P(0, 1.3, 1.3)))
    view = {'a': ((2.6, 3.6, 1.5), (.05, .6, .95), 60)}; ao = .3
print('TRIS', [(o.name, tris(o)) for o in objs])
if 'preview' in ARG: preview(f"{OUT}/{ARG[0]}.png", *view['a'], (960, 600), 24, sun=(2.4 if 'hill' not in ARG else -1.0, 16))
if 'export' in ARG:
    for o in objs: shade(o, ao, floor='flamingo' not in ARG)
    export(os.path.join(OUT, ARG[0] + '.glb'), objs)
