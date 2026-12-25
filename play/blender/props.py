# Things that stand about: Cutting Kaka's stall, signs, the drone, salt heaps, washing lines, the roundabout, and the owl.
# Run: Blender -b -P props.py -- [preview] [export]
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from sdf import *
ARG = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
OUT = os.environ.get('OUT', '/tmp'); reset(); TEX = os.path.join(HERE, 'build', 'tex')
for n, c in dict(wood=(.34, .20, .11), steel=(.5, .5, .52), clay=(.55, .28, .17), mud=(.58, .43, .33), red=(.62, .05, .05), indigo=(.12, .14, .42), cream=(.86, .80, .68), rope=(.62, .50, .34), dark=(.03, .03, .03), mirror=(.95, .97, 1), salt=(.92, .89, .87)).items(): mat(n, c, .8 if n != 'mirror' else .05, 1 if n in ('mirror', 'steel') else 0)
mat('cloth', (.6, .1, .1), .85, image=TEX + '/cloth.png'); mat('thatch', (.6, .5, .3), 1, image=TEX + '/wall.png'); mat('glow', (1, .7, .4), .5, emit=(1, .55, .22, 5)); mat('bird', (.7, .55, .4), .8, vcol='Tint'); mat('board', (.1, .3, .2), .6); mat('jacket', (.33, .30, .22), .9, vcol='Tint')
objs = []; rr = np.random.default_rng(4)
def reuv(o, u0, u1, v0, v1):
    for lp in o.data.loops: q = o.data.uv_layers[0].data[lp.index]; q.uv = (u0 + (u1 - u0) * q.uv[0], v0 + (v1 - v0) * q.uv[1])
    return o
def pot(l, w, h, r, m='clay'): return lathe('pot', [(.0005, 0), (r * .55, .0), (r, r * .75), (r * .92, r * 1.25), (r * .48, r * 1.6), (r * .60, r * 1.8), (r * .5, r * 1.8), (r * .4, r * 1.6), (.0005, r * 1.3)], 'h', (l, w, h), 18, m)
def post(l, w, h0, h1, r=.045, m='wood'): return tube('post', [(l, w, h0), (l + (rr.random() - .5) * .05, w + (rr.random() - .5) * .05, (h0 + h1) / 2), (l, w, h1)], r, m, 7, 1)
# ---- the stall: open front faces +l. Counter, stove, kettles, glass jars, thatch over cloth, bunting, benches
s = [post(l, w, 0, 2.55 if l > 0 else 2.25) for l in (1.15, -1.15) for w in (-1.75, 0, 1.75)]
rf = grid('rf', lambda u, v: P(-1.65 + 3.35 * u, (v - .5) * 4.4, 2.32 + .34 * u + .05 * math.sin(v * 21) * u - .06 * (abs(v - .5) * 2) ** 3 + .03 * math.sin(u * 13 + v * 5)), lin(0, 1, 12), lin(0, 1, 26), 'thatch'); reuv(rf, .02, .48, .02, .47); mod(rf, 'SOLIDIFY', thickness=.16, offset=1); s.append(rf)
s += [box('cnt', (.55, 1.12), (-1.62, 1.62), (0, .88), 'mud', .05, 3), box('ctop', (.48, 1.24), (-1.70, 1.70), (.88, .95), 'wood', .015, 2), box('shelf', (-1.12, -.84), (-1.5, 1.5), (1.20, 1.24), 'wood', .01, 1), box('shelf2', (-1.12, -.84), (-1.5, 1.5), (1.66, 1.70), 'wood', .01, 1)]
cl = grid('front', lambda u, v: P(1.135 + .02 * math.sin(u * 40), (u - .5) * 3.3, .80 - v * .52), lin(0, 1, 40), lin(0, 1, 4), 'cloth'); reuv(cl, 0, 1, .24, .01); s.append(cl)
back = grid('back', lambda u, v: P(-1.18 + .03 * math.sin(u * 18), (u - .5) * 3.4, 2.15 - v * 1.95), lin(0, 1, 24), lin(0, 1, 6), 'cloth'); reuv(back, .02, .98, .74, .51); mod(back, 'SOLIDIFY', thickness=.012); s.append(back)
s += [lathe('stv', [(.20, .95), (.25, 1.12), (.16, 1.16), (.0005, 1.10)], 'h', (.86, .55, 0), 16, 'clay'), lathe('fire', [(.12, 1.145), (.0005, 1.165)], 'h', (.86, .55, 0), 10, 'glow'), lathe('ket', [(.0005, 1.17), (.15, 1.18), (.19, 1.28), (.13, 1.38), (.05, 1.41), (.02, 1.45), (.0005, 1.46)], 'h', (.86, .55, 0), 18, 'steel'), tube('spt', [(.98, .62, 1.27), (1.12, .70, 1.34), (1.16, .72, 1.42)], .02, 'steel', 7, 1), tube('khd', [(.86, .40, 1.34), (.86, .42, 1.56), (.86, .68, 1.56), (.86, .70, 1.34)], .012, 'dark', 6, 1), lathe('pat', [(.0005, .96), (.17, .97), (.18, 1.12), (.17, 1.12), (.16, .99)], 'h', (.86, 1.15, 0), 18, 'steel')]
for i in range(9): s.append(lathe('gls', [(.024, 0), (.032, .085), (.028, .085), (.021, .008)], 'h', (1.10 - (i % 3) * .085, -.95 - (i // 3) * .085, .95), 8, 'cream'))
for i, w in enumerate(lin(-1.35, 1.35, 9)):
    for h in (1.24, 1.70): s += [lathe('jar', [(.0005, 0), (.085, .0), (.09, .20), (.06, .24)], 'h', (-.98, w, h), 10, ('cream', 'clay', 'red', 'indigo')[(i + int(h * 3)) % 4]), lathe('jl', [(.065, .24), (.065, .28), (.0005, .28)], 'h', (-.98, w, h), 10, 'steel')]
for i, w in enumerate(lin(-2.0, 2.0, 15)):
    c = i % 8; v = [P(1.70, w - .13, 2.58), P(1.70, w + .13, 2.58), P(1.72, w, 2.30)]; s.append(obj('bun', v, [(0, 1, 2)], 'cloth', [(c / 8 + .01, .498), ((c + 1) / 8 - .01, .498), ((c + .5) / 8, .262)]))
for w in (-1.2, 0, 1.2): s += [tube('wire', [(.9, w, 2.55), (.9, w, 2.22)], .005, 'dark', 4), lathe('bulb', [(.0005, .0), (.045, .03), (.05, .07), (.02, .12)], 'h', (.9, w, 2.10), 10, 'glow')]
def charpai(l, w, yaw=0):
    o = [post(a, b, 0, .46, .035) for a in (-.45, .45) for b in (-.95, .95)] + [tube('fr', [(a, -.95, .42), (a, .95, .42)], .03, 'wood', 6) for a in (-.45, .45)] + [tube('fr2', [(-.45, b, .42), (.45, b, .42)], .03, 'wood', 6) for b in (-.95, .95)]
    q = grid('q', lambda u, v: P((u - .5) * .88, (v - .5) * 1.86, .43 - .05 * math.sin(u * pi) * math.sin(v * pi)), lin(0, 1, 6), lin(0, 1, 10), 'cloth'); reuv(q, .52, .98, .77, .98); mod(q, 'SOLIDIFY', thickness=.03); o = join(o + [q], 'cp'); o.data.transform(Matrix.Translation(P(l, w, 0)) @ Matrix.Rotation(yaw, 4, 'Z')); return o
s += [charpai(2.6, -2.3, .3), charpai(2.9, 2.2, -.25), pot(1.6, -1.95, 0, .24), pot(1.45, 2.1, 0, .28), pot(1.75, 2.45, 0, .18), box('crate', .45, .6, .4, 'wood', .015, 1, at=(-.2, -2.15, .2))]
objs.append(join(s, 'stall'))
# ---- signs: the game paints the words on the board faces
def sign(name, w, h, z, legs, frame='wood'): o = [post(-.04, x, 0, z + h * .5, .05, 'wood' if frame == 'wood' else 'steel') for x in legs]; o += [box('bd', (-.02, .03), (-w / 2, w / 2), (z - h / 2, z + h / 2), 'board', .008, 1)] + [box('fr', (-.03, .045), (-w / 2 - .04, w / 2 + .04), (z + k * h / 2 - .03, z + k * h / 2 + .03), frame, .008, 1) for k in (1, -1)]; return join(o, name)
objs.append(sign('roadsign', 3.4, 1.35, 2.35, (-1.2, 1.2), 'steel')); objs.append(sign('oldsign', 1.9, 1.05, 1.75, (-.7, .7)))
jk = grid('jk', lambda u, v: P(.075 + .035 * math.sin(v * 7 + u * 5) + .03 * (1 - v), (u - .5) * (1.12 + .10 * math.sin(v * 3)), 2.36 - v * .98 - .05 * math.sin(u * pi)), lin(0, 1, 16), lin(0, 1, 14), 'jacket'); sl = [tube('slv', [(.08, s_ * .52, 2.28), (.12, s_ * .74, 2.02), (.13, s_ * .70, 1.62)], .085, 'jacket', 9, 2) for s_ in (1, -1)]; mod(jk, 'SOLIDIFY', thickness=.03)
jo = join([jk, lathe('col', [(.10, 0), (.13, .05), (.11, .08)], 'h', (.05, 0, 2.30), 14, 'jacket')] + sl, 'jacket'); tint(jo, lambda l, w, h: np.where((np.abs(w) < .012)[:, None], (.75, .70, .55), np.outer(1 + .12 * np.sin(h * 31 + w * 11), (.30, .285, .20)))); objs.append(jo)
# ---- drone
d = [box('db', .20, .13, .06, 'dark', .02, 3, at=(0, 0, .02)), lathe('cam', [(.0005, .03), (.03, .02), (.035, -.02)], 'l', (.12, 0, -.02), 10, 'steel'), box('dl', .02, .05, .015, 'glow', 0, 1, at=(-.11, 0, .02))]
for a in (45, 135, 225, 315): x, y = .26 * math.cos(math.radians(a)), .26 * math.sin(math.radians(a)); d += [tube('arm', [(x * .25, y * .25, .03), (x, y, .05)], .012, 'dark', 5), lathe('mot', [(.022, 0), (.022, .05), (.0005, .055)], 'h', (x, y, .03), 8, 'steel'), lathe('blade', [(.0005, .092), (.13, .092)], 'h', (x, y, 0), 18, 'steel')]
objs.append(join(d, 'drone'))
# ---- salt heaps, washing line, pots
def heap(r, h, sd): g = np.random.default_rng(sd).random(97); return grid('heap', lambda a, t: P(math.cos(a) * r * (1 - t) ** .92 * (1 + .10 * math.sin(a * 3 + sd)), math.sin(a) * r * (1 - t) ** .92 * (1 + .08 * math.sin(a * 5)), h * t + .05 * math.sin(a * 9 + t * 12) * (1 - t)), lin(0, 2 * pi, 33), lin(0, .985, 9), 'salt', flip=True)
hs = [heap(1.9, 1.35, 1), heap(1.4, 1.0, 5)]; hs[1].data.transform(Matrix.Translation(P(1.2, 2.6, 0))); objs.append(join(hs, 'heap'))
ln = [post(0, -3, 0, 2.05, .05), post(0, 3, 0, 2.05, .05), tube('ln', [(0, -3, 2.0), (0, -1.5, 1.90), (0, 0, 1.86), (0, 1.5, 1.90), (0, 3, 2.0)], .008, 'rope', 5, 1)]
for i, (w, ww, hh, m) in enumerate(((-2.2, 1.1, 1.35, 'red'), (-.95, 1.0, 1.5, 'cloth'), (.35, 1.25, 1.2, 'indigo'), (1.75, 1.2, 1.45, 'cloth'))):
    g = grid('wash', lambda u, v, w=w, ww=ww, hh=hh, i=i: P(.10 * math.sin(u * 7 + i) * v + .16 * v * v, w + (u - .5) * ww, 1.90 - v * hh), lin(0, 1, 14), lin(0, 1, 8), m); 
    if m == 'cloth': reuv(g, .52, .98, .98, .76) if i == 3 else reuv(g, .0, .9, .74, .51)
    mod(g, 'SOLIDIFY', thickness=.01); ln.append(g)
objs.append(join(ln, 'line')); objs.append(join([pot(0, 0, 0, .30), pot(.5, .35, 0, .22), pot(-.1, .62, 0, .26), pot(.12, .22, .46, .20)], 'pots'))
# ---- the roundabout: a stepped mud drum with mirrorwork bands and a pile of painted pots
rb = [lathe('r1', [(5.2, 0), (5.2, .34), (5.05, .42), (4.7, .42), (4.6, .36), (0.01, .40)], 'h', (0, 0, 0), 72, 'cream'), lathe('r2', [(2.5, .38), (2.5, 1.05), (2.36, 1.15), (1.7, 1.15), (1.7, 1.75), (1.58, 1.85), (.01, 1.85)], 'h', (0, 0, 0), 48, 'mud')]
for r, z0, z1 in ((2.515, .52, .98), (1.715, 1.24, 1.68)): b = grid('bnd', lambda u, v, r=r, z0=z0, z1=z1: P(r * math.cos(u * 2 * pi), r * math.sin(u * 2 * pi), z0 + (z1 - z0) * v), lin(0, 1, 65), [0, 1], 'cloth'); reuv(b, 0, 3, .01, .24); fix_normals(b); rb.append(b)
for k in range(24): a = k / 24 * 2 * pi; rb.append(box('kb', .34, .62, .30, ('indigo', 'cream')[k % 2], .03, 1, at=(0, 0, 0))); rb[-1].data.transform(Matrix.Rotation(a, 4, 'Z') @ Matrix.Translation(P(5.1, 0, .30)))
for k in range(7): a = k / 7 * 2 * pi; rb.append(pot(math.cos(a) * 1.05, math.sin(a) * 1.05, 1.85, .40, ('clay', 'red', 'indigo')[k % 3]))
rb += [pot(0, 0, 1.85, .55), pot(.0, 0, 2.75, .42, 'red'), pot(0, 0, 3.42, .28, 'cream')]; objs.append(join(rb, 'roundabout'))
# ---- arch of cloth over the way out
ar = [post(0, s_ * 4.6, 0, 5.2, .10) for s_ in (1, -1)] + [tube('at', [(0, -4.6, 5.1), (0, -2, 5.35), (0, 2, 5.35), (0, 4.6, 5.1)], .07, 'wood', 8, 2)]
for i in range(18): w = -4.4 + i * 8.8 / 17; c = i % 8; t = 5.12 + .22 * (1 - (w / 4.6) ** 2); ar.append(obj('ab', [P(0, w - .27, t), P(0, w + .27, t), P(.03, w, t - .75)], [(0, 1, 2)], 'cloth', [(c / 8 + .01, .498), ((c + 1) / 8 - .01, .498), ((c + .5) / 8, .262)]))
for s_ in (1, -1): g = grid('dr', lambda u, v, s_=s_: P(.12 * math.sin(v * 9) + .05, s_ * (4.45 - u * .85 * (1 - v * .45)), 5.05 - v * 4.4), lin(0, 1, 8), lin(0, 1, 16), 'red' if s_ > 0 else 'indigo'); mod(g, 'SOLIDIFY', thickness=.01); ar.append(g)
objs.append(join(ar, 'arch'))
# ---- the owl: short-eared, buff and brown, flies low over open ground at dusk
def buff(l, w, h): n = np.sin(l * 95 + w * 40) * np.sin(w * 88 + h * 60); b = np.outer(np.ones_like(l), (.66, .50, .33)); b = np.where((n > .25)[:, None], (.30, .20, .13), b); return b
c = Clay((-.35, -.22, -.01), (.30, .22, .62), .007); c.ball((0, 0, .24), (.105, .105, .185), .04, -.12); c.ball((.03, 0, .46), (.10, .108, .095), .03); c.ball((.105, .040, .465), (.022, .045, .048), .012); c.ball((-.09, 0, .10), (.09, .05, .05), .04, .9); c.chain([(.02, .045, .10), (.03, .045, .015)], [.022, .016], .01); c.ball((.055, .045, .012), (.03, .022, .012), .008)
o1 = c.mesh('owl', 'bird', 1500)
def face(l, w, h): b = buff(l, w, h); b = np.where(((l > .06) & (h > .39))[:, None], (.80, .69, .52), b); e = np.hypot(np.abs(w) - .042, h - .468); b = np.where(((l > .09) & (e < .034) & (e > .024))[:, None], (.36, .25, .16), b); b = np.where(((l > .11) & (np.abs(w) < .010) & (h < .455))[:, None], (.10, .08, .07), b); return b
tint(o1, face); eyes = []
for s_ in (1, -1):
    y_ = lathe('oe', [(.0005, .010), (.013, .007), (.019, -.002)], 'l', (.122, s_ * .042, .470), 12, 'bird'); tint(y_, lambda l, w, h: np.outer(np.ones_like(l), (.95, .62, .08))); k_ = lathe('op', [(.0005, .014), (.008, .012), (.011, .006)], 'l', (.122, s_ * .042, .470), 10, 'bird'); tint(k_, lambda l, w, h: np.outer(np.ones_like(l), (.02, .015, .015))); eyes += [y_, k_]
objs.append(join([o1] + eyes, 'owl'))
c = Clay((-.42, -.16, -.16), (.34, .16, .16), .007); c.ball((0, 0, 0), (.20, .085, .085), .04); c.ball((.19, 0, .015), (.085, .095, .085), .03); c.ball((-.24, 0, 0), (.12, .06, .025), .04); fb = c.mesh('ofb', 'bird', 900); tint(fb, lambda l, w, h: np.where((l > .235)[:, None], (.80, .69, .52), buff(l, w, h)))
def wing(i, t): sp = .055 + i * .62; ch = .24 * (1 - i ** 3 * .55); hem = .03 * (int(i * 22) % 2) * (t > .95); return P(.12 + .03 * math.sin(i * 3) - .10 * i ** 2.4 - ch * t + hem, sp, .03 + .02 * math.sin(t * pi) * (1 - i))
w1 = grid('ow', wing, lin(0, 1, 23), lin(0, 1, 6), 'bird'); mod(w1, 'SOLIDIFY', thickness=.006, offset=0); tint(w1, lambda l, w, h: np.where((np.abs(w) > .60)[:, None], (.16, .11, .08), np.where((np.sin(w * 60) * (l < .05) > .55)[:, None], (.28, .19, .12), (.72, .56, .37)))); objs.append(join([fb, w1, dup(w1, mirror=True)], 'owlfly'))
# ---- small things that break up the flat: route flags, dry grass, thorn bush, a salt cart
fl = [post(0, 0, 0, 2.7, .028)]; f_ = grid('rf', lambda u, v: P(-.04 - u * .82, .10 * math.sin(u * 5) * u, 2.62 - v * (.46 * (1 - u * .62)) - .16 * u - .05 * u * u), lin(0, 1, 9), lin(0, 1, 5), 'cloth'); reuv(f_, .01, .115, .497, .27); fl += [f_, lathe('ft', [(.0005, 2.78), (.045, 2.72), (.0005, 2.66)], 'h', (0, 0, 0), 8, 'mirror')]; objs.append(join(fl, 'flag'))
def blades(name, n, spread, h0, h1, w, bend, col, sd):
    g = np.random.default_rng(sd); v, f = [], []
    for i in range(n):
        a = g.random() * 2 * pi; r = spread * g.random() ** .7; l, q = math.cos(a) * r, math.sin(a) * r; b = a + (g.random() - .5) * 1.6; h = h0 + (h1 - h0) * g.random(); k = len(v); dx, dy = math.cos(b), math.sin(b); px, py = -dy * w, dx * w
        for t in (0, .5, 1): s_ = (1 - t * .92); o_ = bend * h * t * t; v += [P(l + dx * o_ - px * s_, q + dy * o_ - py * s_, h * t * (1 - .12 * bend * t)), P(l + dx * o_ + px * s_, q + dy * o_ + py * s_, h * t * (1 - .12 * bend * t))]
        f += [(k, k + 1, k + 3, k + 2), (k + 2, k + 3, k + 5, k + 4)]
    o = obj(name, v, f, 'grass'); tint(o, lambda l, w_, h: np.outer(.62 + .5 * np.clip(h / h1, 0, 1), col)); return o
mat('grass', (.6, .5, .3), 1, vcol='Tint'); objs.append(blades('tuft', 70, .34, .28, .72, .011, .75, (.72, .56, .33), 3))
g_ = np.random.default_rng(9); br = []
for i in range(26):
    a = g_.random() * 2 * pi; r = .25 + g_.random() * .75; h = .35 + g_.random() * .85; m_ = (math.cos(a + .5) * r * .5, math.sin(a + .5) * r * .5, h * .62); br.append(tube('br', [(0, 0, 0), m_, (math.cos(a) * r, math.sin(a) * r, h)], .020, 'wood', 4, 1, taper=(lambda t: 1 - .8 * t)))
objs.append(join(br + [blades('leaf', 260, .95, .5, 1.1, .020, .5, (.42, .42, .25), 5)], 'bush'))
ct = [box('bed', (-1.1, 1.1), (-.62, .62), (.78, .86), 'wood', .01, 1)] + [box('sb', (-1.1, 1.1), (s_ * .62 - .03, s_ * .62 + .03), (.86, 1.10), 'wood', .01, 1) for s_ in (1, -1)] + [tube('sh', [(1.0, s_ * .45, .82), (2.9, s_ * .34, .42)], .045, 'wood', 7) for s_ in (1, -1)] + [lathe('cw', [(.62, -.04), (.70, -.04), (.70, .04), (.62, .04), (.62, -.04)], 'w', (-.1, s_ * .82, .70), 26, 'wood') for s_ in (1, -1)] + [tube('sp', [(-.1, s_ * .82, .70), (-.1 + math.cos(a) * .64, s_ * .82, .70 + math.sin(a) * .64)], .022, 'wood', 5) for s_ in (1, -1) for a in lin(0, 2 * pi, 9)[:-1]] + [tube('cx', [(-.1, -.9, .70), (-.1, .9, .70)], .04, 'wood', 7)]
for i, (l, w, h) in enumerate(((-.7, -.28, .86), (-.7, .28, .86), (-.05, -.28, .86), (-.05, .28, .86), (.6, -.28, .86), (.6, .28, .86), (-.4, 0, 1.12), (.25, .02, 1.12))): ct.append(lathe('sack', [(.0005, 0), (.24, .02), (.29, .14), (.25, .26), (.10, .31), (.13, .36), (.0005, .36)], 'h', (l, w, h), 12, ('cream', 'rope')[i % 3 == 0]))
objs.append(join(ct, 'cart'))
for o in objs: print('TRIS', o.name, tris(o))
if 'preview' in ARG:
    pos = dict(stall=(0, 0, 0), roadsign=(1, 6.2, 0), oldsign=(2, -4.6, 0), jacket=(2, -4.6, 0), drone=(4, 2.5, 1.9), heap=(-6, -9, 0), line=(-3, 11, 0), pots=(3.6, -3.2, 0), roundabout=(-14, 3, 0), arch=(-20, -9, 0), owl=(5.6, .5, 0), owlfly=(5.4, -1.2, 1.4), flag=(6, -2.5, 0), tuft=(8, 1.5, 0), bush=(7, 3.2, 0), cart=(5, 5.4, 0))
    for o in objs: o.data.transform(Matrix.Translation(P(*pos[o.name])))
    preview(f'{OUT}/props.png', (15, 2.0, 2.6), (0, .8, 1.35), 38, (1500, 800), 32, sun=(2.4, 24)); preview(f'{OUT}/owl.png', (7.6, .9, .9), (5.4, -.1, .75), 45, (800, 560), 24, sun=(2.4, 24))
if 'export' in ARG:
    for o in objs: o.hide_render = True
    for o in objs: o.hide_render = False; bake_ao([o], .6 if o.name in ('stall', 'arch', 'roundabout', 'heap') else .25, 32, ground=o.name not in ('drone', 'owlfly')); bake_shade(o); o.hide_render = True
    for o in objs: o.hide_render = False
    export(os.path.join(OUT, 'props.glb'), objs)
