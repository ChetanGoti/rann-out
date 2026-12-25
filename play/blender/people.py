# The people, each sculpted in one pose: Kaka, dancers, friends, salt workers, the boss. The game sways and bounces them.
# Run: Blender -b -P people.py -- [preview] [export]
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from sdf import *
ARG = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
OUT = os.environ.get('OUT', '/tmp'); reset()
mat('folk', (.8, .6, .5), .9, vcol='Tint'); mat('steel', (.5, .5, .52), .3, .9); mat('glow', (1, .9, .8), .5, emit=(1, .9, .8, 3)); mat('wood', (.36, .22, .12), .8); mat('dark', (.03, .03, .03), .6)


class Body(Clay):
    """Clay that remembers which garment each part belongs to, so it can be coloured."""

    def __init__(self, vox=.0135):
        super().__init__((-.72, -.85, -.02), (.85, .85, 2.22), vox, mirror=False)
        self.g, self.now = {}, 'skin'

    def add(self, f, k):
        self.g[self.now] = np.minimum(self.g.get(self.now, 9.0), f)
        return super().add(f, k)

    def of(self, name):
        self.now = name
        return self

    def flare(self, h0, h1, r0, r1, folds, deep, sq=.82, lean=(0, 0)):  # a skirt or the hem of a kurta
        t = np.clip((h0 - self.Z) / (h0 - h1), 0, 1); x, y = self.X - lean[0] * t, self.Y - lean[1] * t; a = np.arctan2(y, x); r = (r0 + (r1 - r0) * t ** .85) * (1 + deep * t * np.sin(a * folds + 2 * np.sin(a * 2)))
        q = np.hypot(x / sq, y); f = np.maximum((q - r) * .72, np.maximum(self.Z - h0, h1 - self.Z)); hollow = np.maximum((q - r + .035) * .72, h1 + .10 - self.Z * 0 - 9); return self.add(f, .03)


def lerpv(a, b, t): return tuple(x + (y - x) * t for x, y in zip(a, b))


def person(name, legs, arms, wear, col, lean=(.0, 0), head=(0, 0), hair='short', extra=None, sit=0, target=2600, build=1.0):
    """legs, arms: (left, right) lists of joints after the hip or shoulder. wear: kurta, tee, skirt or uniform."""
    c = Body(); b = build; y0 = -sit; pel = (0, 0, .93 + y0); che = (lean[0], lean[1], 1.27 + y0); nek = (lean[0] * 1.25, lean[1] * 1.2, 1.46 + y0); hd = (nek[0] + .02 + head[0], nek[1] + head[1], 1.615 + y0)
    low, top = 'low', 'top'
    for s, L in ((1, legs[0]), (-1, legs[1])):
        c.of(low).chain([(0, .085 * s, .90 + y0)] + L[:2], [.088 * b, .060, .040], .03); an = L[1]; c.of('shoe').ball((an[0] + .045, an[1], max(.03, an[2] - .035)), (.115, .042, .038), .02)
    c.of(low).ball(pel, (.115 * b, .155 * b, .115), .05)
    c.of(top).ball((che[0] * .5 + (.01 if b > 1 else 0), che[1] * .5, 1.09 + y0), (.108 * b * b, .142 * b, .17), .06); c.ball(che, (.112 * b, .165 * b, .19), .07); c.chain([(che[0], che[1] + .13, 1.405 + y0), (che[0], che[1] - .13, 1.405 + y0)], [.055, .055], .05)
    for s, A in ((1, arms[0]), (-1, arms[1])):
        sh = (che[0], che[1] + s * .175 * b, 1.395 + y0); el, ha = A[0], A[1]; mid = lerpv(sh, el, .72 if wear in ('tee', 'skirt') else 1.0); c.of(top).cone(sh, mid, .058, .050 if wear != 'kurta' else .048, .03)
        if wear in ('kurta', 'uniform'): c.cone(el, lerpv(el, ha, .72 if wear == 'kurta' else .1), .047, .044, .02)
        c.of('skin').cone(sh, el, .040, .036, .02); c.cone(el, ha, .036, .026, .02); d = np.array(ha) - np.array(el); d /= np.linalg.norm(d); c.ball(tuple(np.array(ha) + d * .04), (.036, .030, .044), .02)
    if wear == 'kurta': c.of(top).flare(1.08 + y0, .56 + y0, .135 * b, .215 * b, 7, .07, .80, (lean[0] * -.3, 0))
    if wear == 'skirt': c.of('skirt').flare(1.03 + y0, .09 + y0, .125, .50, 13, .085, .92)
    c.of('skin').cone(nek, (hd[0] - .015, hd[1], hd[2] - .06), .052, .046, .03); c.ball(hd, (.092, .074, .112), .03); c.ball((hd[0] + .092, hd[1], hd[2] - .012), (.018, .013, .022), .012); c.ball((hd[0] + .06, hd[1], hd[2] - .085), (.035, .034, .022), .03)
    for s in (1, -1): c.ball((hd[0] - .005, hd[1] + s * .076, hd[2] - .012), (.018, .010, .027), .008)
    H = c.of('hair'); H.ball((hd[0] - .022, hd[1], hd[2] + .030), (.094, .082, .098), .012)
    if hair == 'bun': H.ball((hd[0] - .125, hd[1], hd[2] + .02), (.05, .055, .05), .02)
    if hair == 'plait': H.chain([(hd[0] - .10, hd[1], hd[2] - .02), (hd[0] - .13, hd[1], hd[2] - .20), (hd[0] - .11, hd[1] + .02, hd[2] - .46)], [.045, .034, .018], .02)
    if hair == 'turban':
        T = c.of('head'); T.ball((hd[0] - .005, hd[1], hd[2] + .085), (.128, .116, .062), .02); T.ball((hd[0] - .015, hd[1] + .02, hd[2] + .125), (.10, .092, .055), .03); T.chain([(hd[0] - .11, hd[1], hd[2] + .06), (hd[0] - .15, hd[1] + .02, hd[2] - .12)], [.035, .022], .02)
        c.of('hair').ball((hd[0] + .090, hd[1], hd[2] - .042), (.014, .042, .011), .006)
    if hair == 'cap': T = c.of('head'); T.ball((hd[0] - .008, hd[1], hd[2] + .075), (.105, .092, .050), .015); T.ball((hd[0] + .09, hd[1], hd[2] + .055), (.060, .062, .010), .01)
    if hair == 'veil':
        V = c.of('veil'); V.ball((hd[0] - .032, hd[1], hd[2] + .022), (.110, .098, .118), .02); V.chain([(hd[0] - .10, hd[1], hd[2] - .02), (che[0] - .13, che[1], 1.30 + y0), (-.15, 0, .98 + y0)], [.065, .10, .085], .05, (.7, 1.35, 1)); c.of('skin').ball((hd[0] + .022, hd[1], hd[2] - .006), (.082, .068, .098), .01)
    if extra: extra(c, hd)
    c.rough(.0016, 17, 3); o = c.mesh(name, 'folk', target); names = list(c.g); G = np.stack([np.broadcast_to(c.g[n], c.d.shape) for n in names])
    v = lwh(o); ij = np.clip(np.round((v - c.lo) / c.vox).astype(int), 0, c.n - 1); lab = G[:, ij[:, 0], ij[:, 1], ij[:, 2]].argmin(0)
    pal = dict(skin=(.50, .325, .225), hair=(.055, .045, .045), shoe=(.17, .12, .095)); pal.update(col)
    def paint(l, w, h):
        out = np.array([pal.get(n, (.5, .5, .5)) for n in names])[lab].astype(float); a = np.arctan2(w, l)
        if 'skirt' in names:
            m = lab == names.index('skirt'); hh = h - y0; bnd = lambda x, y: m & (hh > x) & (hh < y); alt = np.array(col.get('trim', (.13, .15, .42))); cr = np.array((.88, .81, .68)); out[bnd(.09, .24)] = alt; out[bnd(.24, .285)] = cr; out[bnd(.42, .47)] = cr; d = bnd(.285, .42) & (np.sin(a * 16) > .3); out[d] = alt
        if 'veil' in names: m = (lab == names.index('veil')) & (np.sin(h * 90) > .88); out[m] = (.88, .81, .68)
        out *= (1 + .05 * np.sin(l * 71 + w * 47) * np.sin(h * 63))[:, None]; return out
    tint(o, paint); ey = [lathe('ey', [(.0005, .006), (.010, .003), (.012, -.004)], 'l', (hd[0] + .078, hd[1] + s * .030, hd[2] + .006), 8, 'dark') for s in (1, -1)]
    return join([o] + ey, name)


W = lambda d, s, h, f=0: (f, s * d, h)
st = lambda: ([(.01, .10, .50), (-.01, .105, .075)], [(.01, -.10, .50), (-.01, -.105, .075)])
RED, IND, CRM, WHT = (.66, .06, .06), (.13, .15, .43), (.84, .77, .64), (.86, .84, .80)
folk = []
def put(o, *more): folk.append(join([o] + list(more), o.name) if more else o)
# Kaka: pours tea from high up, the way it should be done
glass = lathe('gl', [(.022, 0), (.030, .075), (.026, .075), (.019, .006), (.0005, .006)], 'h', (.40, -.12, 1.02), 10, 'steel'); pot = lathe('pt', [(.0005, 0), (.055, .005), (.062, .05), (.045, .10), (.02, .115)], 'h', (.37, .20, 1.50), 12, 'steel')
put(person('kaka', st(), ([(.16, .27, 1.30), (.33, .20, 1.50)], [(.14, -.26, 1.12), (.34, -.13, 1.05)]), 'kurta', dict(top=WHT, low=CRM, head=RED, hair=(.62, .60, .58)), (.02, 0), (.02, 0), 'turban', build=1.16, extra=lambda c, h: c.of('vest').ball((.02, 0, 1.24), (.135, .185, .20), .02), target=3400), glass, pot, tube('tea', [(.415, .13, 1.52), (.41, .0, 1.32), (.40, -.12, 1.08)], .006, 'wood', 5, 1))
# garba dancers in wide skirts
put(person('dance_a', st(), ([(.05, .37, 1.52), (.10, .24, 1.80)], [(.05, -.37, 1.50), (.12, -.22, 1.78)]), 'skirt', dict(top=IND, low=RED, skirt=RED, trim=IND, veil=IND), (.0, .03), hair='veil', target=4200))
put(person('dance_b', st(), ([(.10, .42, 1.36), (.18, .62, 1.50)], [(-.05, -.42, 1.30), (.02, -.60, 1.12)]), 'skirt', dict(top=RED, low=IND, skirt=IND, trim=RED, veil=RED), (.02, -.04), hair='plait', target=4200))
# the gang
put(person('dance_c', ([(.16, .12, .56), (.02, .14, .14)], [(.0, -.11, .49), (-.03, -.12, .075)]), ([(.06, .36, 1.60), (.10, .30, 1.90)], [(.12, -.33, 1.26), (.32, -.30, 1.40)]), 'tee', dict(top=(.62, .55, .44), low=(.16, .18, .24)), (-.03, .03)))
put(person('clap', st(), ([(.18, .24, 1.24), (.33, .05, 1.44)], [(.18, -.24, 1.24), (.33, -.05, 1.42)]), 'kurta', dict(top=(.40, .44, .40), low=CRM), (.03, 0)))
put(person('wave', st(), ([(.02, .33, 1.62), (.04, .46, 1.90)], [(.05, -.26, 1.16), (.13, -.20, .96)]), 'tee', dict(top=(.72, .67, .58), low=(.20, .19, .20)), (.0, -.03), extra=lambda c, h: c.of('scarf').chain([(.03, .10, 1.44), (.09, 0, 1.40), (.03, -.10, 1.44), (-.06, 0, 1.47), (.03, .10, 1.44)], [.036] * 5, .01)))
# Selfie Didi: one arm out with the phone, chin up
ph = box('ph', .012, .085, .165, 'dark', .006, 2, None, (.66, .21, 1.66)); scr = box('scr', .004, .075, .15, 'glow', 0, 1, None, (.652, .21, 1.66))
put(person('didi', ([(.02, .10, .50), (.0, .105, .075)], [(-.02, -.10, .52), (-.20, -.10, .30)]), ([(.30, .25, 1.45), (.58, .21, 1.60)], [(.05, -.33, 1.18), (.08, -.17, 1.02)]), 'tee', dict(top=RED, low=(.80, .76, .70), head=RED), (-.03, .02), (.0, .015), 'plait'), ph, scr)
# Thepla Bhai: sitting, plate in hand
pl = lathe('pl', [(.0005, .0), (.10, .004), (.115, .02)], 'h', (.36, 0, .56), 18, 'steel'); th = lathe('th', [(.0005, .035), (.075, .034), (.08, .012), (.0005, .01)], 'h', (.36, 0, .565), 14, 'wood')
put(person('thepla', ([(.38, .24, .24), (.14, .30, .09)], [(.38, -.24, .24), (.14, -.30, .09)]), ([(.12, .28, .66), (.32, .10, .60)], [(.12, -.28, .66), (.32, -.10, .60)]), 'tee', dict(top=IND, low=(.45, .40, .33)), (.05, 0), sit=.72, build=1.2), pl, th)
# salt workers with a wooden rake, sleeves rolled
def rake(l0, l1): return [tube('rk', [(l0[0], l0[1], l0[2]), l1], .014, 'wood', 6), box('rh', .05, .52, .07, 'wood', .008, 1, None, (l1[0], l1[1], .05))]
put(person('worker_a', ([(.10, .12, .50), (.02, .14, .075)], [(-.08, -.11, .50), (-.20, -.12, .08)]), ([(.30, .20, 1.10), (.48, .08, .98)], [(.24, -.18, 1.02), (.34, -.04, .84)]), 'kurta', dict(top=CRM, low=WHT, head=IND), (.16, 0), (.05, 0), 'turban'), *rake((.10, -.16, 1.10), (1.15, .30, .06)))
put(person('worker_b', st(), ([(.22, .22, 1.14), (.40, .10, 1.10)], [(.18, -.22, 1.05), (.34, -.08, .92)]), 'skirt', dict(top=CRM, low=RED, skirt=(.45, .10, .09), trim=IND, veil=RED), (.09, 0), (.03, 0), 'veil', target=3600), *rake((.18, -.14, 1.15), (1.05, .25, .06)))
# Boss Namkeen: hands on hips. The game paints the clothes
put(person('inspector', st(), ([(-.08, .36, 1.17), (.06, .19, 1.0)], [(-.08, -.36, 1.17), (.06, -.19, 1.0)]), 'uniform', dict(top=(.48, .44, .32), low=(.38, .34, .25), head=(.30, .27, .20), shoe=(.05, .04, .04)), (.0, 0), hair='cap', build=1.1, extra=lambda c, h: (c.of('belt').chain([(.12, .06, 1.0), (.12, -.06, 1.0)], [.03, .03], .01), c.of('hair').ball((h[0] + .09, h[1], h[2] - .040), (.014, .034, .010), .006))))
print('TRIS', [(o.name, tris(o)) for o in folk])
if 'preview' in ARG:
    for i, o in enumerate(folk): o.data.transform(Matrix.Rotation(-.5, 4, 'Z')); o.data.transform(Matrix.Translation(P(-(i // 6) * 1.6, (2.6 - i % 6) * 1.12, 0)))
    preview(f'{OUT}/people.png', (6.6, .0, 1.9), (-.4, 0, .95), 42, (1400, 700), 32, sun=(2.2, 24))
if 'export' in ARG:
    for o in folk: bake_ao([o], .35, 32); bake_shade(o)
    export(os.path.join(OUT, 'people.glb'), folk)
