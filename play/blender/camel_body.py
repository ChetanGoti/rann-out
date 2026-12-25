# Camel, step 1 of 3: the sculpt. One half of a dromedary (left side, w >= 0) in fine clay: 5 mm for the body, 1.6 mm for the head,
# stitched into one skin and saved as build/camel/skin.npz. Run: Blender -b -P camel_body.py -- [views,comma,separated]
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lib import *
import openvdb as vdb
OUT = os.environ.get('OUT', os.path.join(HERE, 'build')); TMP = os.path.join(HERE, 'build', 'camel'); os.makedirs(TMP, exist_ok=True)
HEAD = dict(o=(1.425, 2.430), pitch=.28, s=.0106)      # the head is sculpted in centimetres: x from the poll to the lips, z up, 0 at the eye
EYE = (20.4, 6.15, .45); EYE_R = 2.65                    # eyeball, head space


def spline(p, n):
    """Catmull-Rom through the rows of p."""
    p = np.array(p, float); q = np.vstack([2 * p[0] - p[1], p, 2 * p[-1] - p[-2]]); t = np.linspace(0, len(p) - 1 - 1e-9, n); i = t.astype(int); u = (t - i)[:, None]
    a, b, c, d = q[i], q[i + 1], q[i + 2], q[i + 3]
    return .5 * (2 * b + (c - a) * u + (2 * a - 5 * b + 4 * c - d) * u ** 2 + (3 * b - a - 3 * c + d) * u ** 3)


class Half:
    """Half a body in voxels, w from just below 0. Each stroke only touches the box round it, so fine grids stay quick."""
    def __init__(self, lo, hi, vox):
        self.vox = vox; self.lo = np.array([lo[0], -4 * vox, lo[2]], float); self.n = np.ceil((np.array(hi) - self.lo) / vox).astype(int) + 1
        self.ax = [(self.lo[i] + np.arange(self.n[i]) * vox).astype(np.float32) for i in range(3)]; self.d = np.full(self.n, 9.0, np.float32); self.frame()

    def frame(self, o=(0, 0), pitch=0, s=1.0):
        self.o, self.cp, self.sp, self.s = o, math.cos(pitch), math.sin(pitch), s; return self

    def win(self, lo, hi, k):
        """Local coordinates of the voxels in a local box grown by k."""
        c = [(x, z) for x in (lo[0] - k, hi[0] + k) for z in (lo[2] - k, hi[2] + k)]; s = self.s; pad = 3 * self.vox
        L = [self.o[0] + s * (x * self.cp + z * self.sp) for x, z in c]; H = [self.o[1] + s * (-x * self.sp + z * self.cp) for x, z in c]
        b = [(min(L) - pad, max(L) + pad), (-9, (hi[1] + k) * s + pad), (min(H) - pad, max(H) + pad)]
        if (lo[1] - k) * s - pad > 0: b[1] = ((lo[1] - k) * s - pad, b[1][1])
        sl = tuple(slice(max(0, int((a - self.lo[i]) / self.vox)), max(0, min(self.n[i], int((e - self.lo[i]) / self.vox) + 2))) for i, (a, e) in enumerate(b))
        l, w, h = self.ax[0][sl[0]][:, None, None] - self.o[0], self.ax[1][sl[1]][None, :, None], self.ax[2][sl[2]][None, None, :] - self.o[1]
        return sl, (l * self.cp - h * self.sp) / s, w / s, (l * self.sp + h * self.cp) / s

    def put(self, sl, f, k, sub=False):
        d = self.d[sl]; f = f * self.s; k = k * self.s
        if not d.size: return self
        if sub: h = np.maximum(k - np.abs(d + f), 0) / max(k, 1e-9); self.d[sl] = np.maximum(d, -f) + h * h * k * .25
        else: h = np.maximum(k - np.abs(d - f), 0) / max(k, 1e-9); self.d[sl] = np.minimum(d, f) - h * h * k * .25
        return self

    def two(self, fn, lo, hi, k, sub):
        """Add a stroke, and its twin from the other side where it reaches over the middle."""
        sl, X, Y, Z = self.win(lo, hi, k * 1.7); self.put(sl, fn(X, Y, Z), k, sub)
        if lo[1] != -hi[1] and lo[1] - k < 0: self.put(sl, fn(X, -Y, Z), k, sub)
        return self

    def ball(self, c, r, k, pitch=0, yaw=0, roll=0, sub=False):
        """Ellipsoid; pitch tips the front down, yaw turns the front out, roll tips the top out."""
        cy, sy, cp, sp, cr, sr = math.cos(yaw), math.sin(yaw), math.cos(pitch), math.sin(pitch), math.cos(roll), math.sin(roll); m = max(r)
        def f(X, Y, Z):
            x, y, z = X - c[0], Y - c[1], Z - c[2]
            x, y = x * cy + y * sy, -x * sy + y * cy; x, z = x * cp - z * sp, x * sp + z * cp; y, z = y * cr - z * sr, y * sr + z * cr
            a, b, e = x / r[0], y / r[1], z / r[2]; k0 = np.sqrt(a * a + b * b + e * e); k1 = np.sqrt((a / r[0]) ** 2 + (b / r[1]) ** 2 + (e / r[2]) ** 2); return k0 * (k0 - 1) / np.maximum(k1, 1e-6)
        e = [m] * 3 if pitch or yaw or roll else r
        return self.two(f, [c[i] - e[i] for i in range(3)], [c[i] + e[i] for i in range(3)], k, sub)

    def tube(self, pts, k, n=0, sub=False, sq=2.0):
        """A swept oval. pts: (x, y, z, radius in the side view, radius across). sq > 2 makes it boxier."""
        p = np.array([(*q, q[3]) if len(q) == 4 else q for q in pts], float); p = spline(p, n) if n else p; m = p[:, 3:].max(1)
        def f(X, Y, Z):
            best = None
            for i in range(len(p) - 1):
                a, b = p[i], p[i + 1]; ba = b[:3] - a[:3]; L2 = ba @ ba; T = ba / math.sqrt(L2); S = np.array([0, 1.0, 0]) - T * T[1]; S /= np.linalg.norm(S); Ux = np.cross(T, S)
                x, y, z = X - a[0], Y - a[1], Z - a[2]; t = np.clip((x * ba[0] + y * ba[1] + z * ba[2]) / L2, 0, 1); x, y, z = x - ba[0] * t, y - ba[1] * t, z - ba[2] * t; d2 = x * x + y * y + z * z
                ru, rs = a[3] + (b[3] - a[3]) * t, a[4] + (b[4] - a[4]) * t; rc = np.minimum(ru, rs); A, B, C = (x * Ux[0] + y * Ux[1] + z * Ux[2]) / ru, (x * S[0] + y * S[1] + z * S[2]) / rs, (x * T[0] + y * T[1] + z * T[2]) / rc
                k0 = np.sqrt(A * A + B * B + C * C) if sq == 2 else (np.abs(A) ** sq + np.abs(B) ** sq + np.abs(C) ** sq) ** (1 / sq); k1 = np.sqrt((A / ru) ** 2 + (B / rs) ** 2 + (C / rc) ** 2); q = k0 * (k0 - 1) / np.maximum(k1, 1e-6)
                if best is None: best = (d2, q)
                else: g = d2 < best[0]; best = (np.where(g, d2, best[0]), np.where(g, q, best[1]))
            return best[1].astype(np.float32)
        return self.two(f, (p[:, :3] - m[:, None]).min(0), (p[:, :3] + m[:, None]).max(0), k, sub)

    def push(self, c, r, amt):
        """Swell (amt > 0) or sink the skin softly round c."""
        r = np.array(r, float); sl, X, Y, Z = self.win(np.array(c) - r * 2.2, np.array(c) + r * 2.2, 0)
        self.d[sl] -= amt * self.s * np.exp(-(((X - c[0]) / r[0]) ** 2 + ((np.abs(Y) - c[1]) / r[1]) ** 2 + ((Z - c[2]) / r[2]) ** 2)); return self

    def wave(self, amp, freq, seed, where=None):
        """Small unevenness, so nothing looks turned on a lathe."""
        r = np.random.default_rng(seed); L, W, H = self.ax[0][:, None, None], self.ax[1][None, :, None], self.ax[2][None, None, :]; near = np.abs(self.d) < .03; i, j, k = np.nonzero(near); l, w, h = self.ax[0][i], np.abs(self.ax[1][j]), self.ax[2][k]; v = 0
        for o in range(3):
            q = r.normal(size=(3, 3)) * freq * 1.8 ** o; p = r.random(3) * 6.28; s = [np.sin(l * q[a, 0] + w * q[a, 1] + h * q[a, 2] + p[a]) for a in range(3)]; v = v + (s[0] * s[1] + .5 * s[2]) * amp / 1.7 ** o
        self.d[i, j, k] += (v * (where(l, w, h) if where else 1)).astype(np.float32); return self

    def mesh(self):
        """Vertices (l, w, h) and quads."""
        g = vdb.FloatGrid(background=.5); g.copyFromArray(np.clip(self.d, -.5, .5)); p, q = g.convertToQuads(isovalue=0.0); return p.astype(np.float64) * self.vox + self.lo, q.astype(np.int64)


FORE = [(.515, .150, 1.36), (.455, .178, 1.055), (.485, .170, .600), (.470, .168, .165), (.478, .168, .09)]      # shoulder, elbow, knee, fetlock, foot
HIND = [(-.735, .150, 1.45), (-.560, .175, 1.075), (-.835, .165, .690), (-.772, .165, .165), (-.755, .165, .09)]     # hip, stifle, hock, fetlock, foot
NECK = [(.50, 1.58), (.80, 1.425), (1.04, 1.375), (1.25, 1.475), (1.375, 1.72), (1.425, 2.00), (1.455, 2.28)]


def torso(c):
    # ribcage, loin, croup: one swept oval, deep in front and tucked behind
    c.tube([(.66, 0, 1.43, .30, .165), (.45, 0, 1.465, .405, .232), (.20, 0, 1.475, .400, .280), (-.05, 0, 1.495, .365, .295), (-.30, 0, 1.52, .320, .275), (-.55, 0, 1.555, .255, .230), (-.80, 0, 1.53, .225, .185), (-.93, 0, 1.49, .170, .130)], .06, 26)
    c.ball((-.08, 0, 1.84), (.50, .215, .17), .16); c.ball((.46, 0, 1.79), (.24, .060, .10), .16, .12)                                                                   # withers
    c.tube([(.36, 0, 1.80, .10, .10), (.14, 0, 1.92, .15, .135), (-.08, 0, 2.04, .17, .130), (-.28, 0, 1.94, .15, .125), (-.47, 0, 1.77, .10, .11)], .16, 16); c.ball((-.11, 0, 2.135), (.155, .092, .092), .11)   # the hump, one, leaning a little back
    c.ball((.55, 0, 1.055), (.120, .085, .060), .07); c.ball((.60, 0, 1.18), (.20, .125, .165), .10)                                    # chest callus pad and brisket
    c.ball((.72, .085, 1.42), (.13, .085, .16), .08, .2); c.ball((-.62, .165, 1.70), (.10, .055, .060), .08, .35); c.ball((-.955, .075, 1.44), (.065, .055, .075), .07)      # breast muscle, hook bone, pin bone
    c.tube([(.40, .135, 1.80, .11, .05), (.49, .185, 1.60, .125, .060), (.58, .185, 1.40, .125, .070)], .075, 10); c.tube([(.30, .200, 1.52, .11, .05), (.37, .205, 1.30, .125, .066), (.43, .190, 1.13, .10, .060)], .075, 10)   # shoulder blade, triceps
    c.push((.53, .235, 1.47), (.028, .05, .17), -.016); c.push((.235, .30, 1.45), (.035, .10, .24), -.012); c.push((-.50, .22, 1.50), (.07, .10, .13), -.026)                                     # groove behind the shoulder blade, behind the elbow, hollow flank
    c.tube([(-.67, .145, 1.60, .15, .075), (-.68, .165, 1.40, .175, .092), (-.64, .175, 1.21, .130, .085), (-.60, .175, 1.08, .088, .066)], .085, 14); c.tube([(-.90, .105, 1.45, .10, .068), (-.865, .140, 1.25, .105, .066), (-.80, .155, 1.05, .070, .046), (-.80, .160, .90, .04, .032)], .065, 14)   # thigh, ham
    c.push((-.765, .245, 1.27), (.03, .06, .15), -.012)
    c.ball((-.40, 0, 1.235), (.13, .045, .05), .09, .2)                                                                                  # sheath fold under the belly


def legs(c):
    c.tube([(-.96, 0, 1.60, .055, .050), (-1.05, 0, 1.52, .040, .038), (-1.085, 0, 1.38, .028, .027), (-1.09, 0, 1.22, .022, .021), (-1.088, 0, 1.08, .018, .018)], .05, 14)                                   # tail
    c.tube([(.50, .165, 1.30, .120, .075), (.435, .180, 1.10, .098, .064), (.462, .176, .95, .078, .055), (.480, .172, .80, .062, .047), (.487, .170, .68, .054, .046)], .05, 14)                              # upper foreleg
    c.tube([(.488, .170, .70, .052, .050), (.500, .170, .635, .067, .060), (.500, .170, .585, .069, .062), (.490, .170, .53, .056, .052), (.482, .169, .47, .045, .042)], .025, 10, sq=2.5); c.ball((.552, .170, .600), (.022, .044, .055), .03); c.ball((.432, .170, .615), (.022, .030, .04), .03)   # knee: broad, boxy, with a front pad
    c.tube([(.482, .169, .50, .038, .040), (.482, .168, .36, .031, .034), (.482, .168, .24, .034, .038), (.480, .168, .17, .047, .050), (.492, .168, .115, .044, .050)], .02, 12); c.tube([(.445, .169, .50, .018, .021), (.446, .168, .36, .015, .018), (.440, .168, .22, .021, .025)], .022, 8)        # cannon bone, tendon behind, fetlock
    foot(c, .508, .168, .108, .096)
    c.tube([(-.600, .172, 1.12, .105, .073), (-.655, .172, .96, .080, .056), (-.745, .168, .82, .056, .043), (-.805, .166, .73, .048, .043)], .045, 12); c.ball((-.560, .175, 1.055), (.050, .054, .075), .08)          # gaskin and stifle
    c.tube([(-.80, .166, .76, .044, .042), (-.836, .165, .69, .058, .052), (-.822, .165, .61, .050, .047), (-.806, .165, .53, .039, .039)], .025, 10, sq=2.4); c.tube([(-.775, .162, .93, .022, .018), (-.852, .164, .80, .024, .019), (-.893, .165, .725, .027, .027), (-.872, .165, .65, .026, .026), (-.846, .165, .54, .020, .022)], .025, 12)  # hock with its point and the big tendon
    c.tube([(-.806, .165, .55, .034, .036), (-.793, .165, .40, .029, .031), (-.780, .165, .25, .031, .035), (-.772, .165, .17, .043, .046), (-.758, .165, .115, .041, .046)], .02, 12)
    foot(c, -.738, .165, .100, .088)


def foot(c, l, w, a, b):  # two broad soft toes on one pad, a nail on each
    c.ball((l, w, .050), (a * 1.04, b * 1.0, .052), .045, .10); c.ball((l - .012, w, .085), (a * .66, b * .66, .055), .05, .3)
    for s in (1, -1):
        c.ball((l + .034, w + s * b * .44, .040), (a * .84, b * .56, .042), .040, .10, s * .14); c.ball((l + .034 + a * .74, w + s * b * .52, .034), (.022, .021, .018), .010, .45, s * .2)
    c.push((l + a * .98, w, .050), (.050, .011, .050), -.017); c.push((l + a * .62, w, .095), (.040, .010, .030), -.006)


def neck(c):
    r = [(.300, .175), (.232, .132), (.186, .108), (.152, .092), (.124, .080), (.104, .073), (.094, .068)]
    c.tube([(l, 0, h, *q) for (l, h), q in zip(NECK, r)], .10, 26)
    c.tube([(.95, 0, 1.565, .035, .028), (1.14, 0, 1.60, .032, .024), (1.27, 0, 1.78, .028, .022), (1.325, 0, 2.02, .026, .022), (1.360, 0, 2.17, .026, .024)], .07, 14)                        # crest
    c.tube([(.90, .075, 1.35, .055, .045), (1.10, .078, 1.375, .042, .032), (1.28, .068, 1.54, .034, .026), (1.40, .058, 1.78, .028, .022), (1.455, .050, 2.05, .024, .020), (1.49, .048, 2.25, .02, .02)], .045, 18)   # long neck muscle and the jugular groove under it
    c.tube([(1.375, 0, 2.18, .035, .03), (1.392, 0, 2.30, .036, .034), (1.425, 0, 2.415, .034, .036)], .075, 8)                                                            # nape, running up into the skull
    c.ball((.86, 0, 1.225), (.17, .045, .06), .09, -.12)                                                                                       # dewlap


def head(c):
    c.frame(**HEAD)
    c.tube([(3.0, 0, .2, 5.2, 4.6), (8, 0, 1.0, 6.0, 6.1), (13, 0, .8, 6.3, 6.6), (18, 0, .0, 6.0, 6.2), (23, 0, -1.2, 5.6, 5.2), (28, 0, -2.3, 5.0, 4.4), (33, 0, -3.1, 4.5, 4.0), (38, 0, -3.5, 4.1, 3.8), (42, 0, -3.6, 3.8, 3.9)], 2.2, 26)   # skull: long and narrow
    c.ball((16.0, 0, 4.4), (9.5, 6.2, 1.9), 3.0, .04); c.ball((6.0, 0, 4.9), (5.5, 4.2, 2.6), 3.0, -.22); c.tube([(22, 0, 2.9, 1.7, 3.0), (28, 0, .95, 1.6, 2.3), (34, 0, .10, 1.6, 2.0), (40, 0, -.35, 1.7, 2.2)], 2.4, 12)                                  # flat forehead, poll, long nose bone
    c.ball((19.8, 5.0, 1.4), (7.4, 3.0, 3.7), 2.8, .15)                                                                                                                                                                                                # the bone round the eye stands out: the widest part of the head
    c.tube([(12.5, 5.6, 3.4, .9, 1.1), (16.0, 7.1, 4.25, 1.0, 1.25), (19.8, 7.95, 4.25, 1.05, 1.25), (23.2, 7.35, 3.25, 1.0, 1.1), (26.2, 5.6, 1.5, .8, .9)], 2.0, 14)                                                                                   # heavy brow
    c.tube([(27.5, 4.1, -3.2, .9, .8), (23.0, 5.9, -3.8, 1.0, .9), (18.0, 6.5, -3.6, 1.05, .9), (13.0, 6.3, -2.4, 1.0, .9), (8.5, 5.4, -.9, .9, .8)], 3.2, 14)                                                                                       # cheek bone
    c.ball((13.0, 4.3, -6.6), (6.8, 2.5, 5.6), 2.8, .25); c.tube([(7.0, 3.7, -8.0, 2.8, 1.8), (11.5, 3.8, -11.2, 2.2, 1.6), (18.0, 3.3, -11.7, 2.0, 1.4), (26, 2.5, -10.9, 1.9, 1.3), (34, 1.8, -10.1, 1.8, 1.25), (40, 1.2, -9.8, 1.7, 1.4)], 2.4, 18)                     # jaw muscle, lower jaw
    c.tube([(12, 0, -8.4, 4.0, 3.2), (20, 0, -8.2, 3.6, 3.0), (30, 0, -7.9, 2.9, 2.4), (39, 0, -8.0, 2.3, 2.1)], 2.0, 10); c.ball((2.5, 3.4, -6.0), (4.8, 2.3, 5.6), 3.4, .1)                                                                                          # floor of the jaw, throat
    c.push((28.5, 4.6, -.7), (4.2, 1.6, 1.4), -.30); c.push((24.0, 5.2, -7.6), (5.0, 1.5, 1.6), -.10); c.push((10.4, 6.4, 2.3), (2.4, 1.6, 1.5), -.55)                                                                                   # hollow before the eye, under the cheek bone, temple
    # muzzle: soft split upper lip hanging over, nostrils as slanted slits, loose lower lip
    c.ball((43.4, 0, -3.3), (4.7, 4.15, 3.7), 2.2, .32); c.ball((43.2, 2.35, -5.9), (4.8, 2.1, 2.7), 1.6, .22, -.10); c.ball((46.9, 1.50, -5.6), (1.8, 1.50, 2.5), 1.1, .15)
    c.ball((42.6, 0, -9.9), (4.6, 3.0, 1.7), 1.3, .12); c.ball((45.2, 0, -9.85), (2.1, 2.6, 1.35), .8, .26); c.ball((40.0, 0, -11.5), (3.0, 1.9, 1.2), 1.4, .1)
    c.tube([(40.6, 2.7, -.35, .75, .8), (42.8, 3.05, -.65, .85, .9), (45.0, 2.65, -1.7, .8, .85), (46.8, 1.75, -3.0, .6, .6)], 1.2, 10); c.tube([(40.6, 3.1, -2.2, .5, .6), (42.8, 3.35, -2.75, .55, .65), (44.8, 2.8, -3.7, .5, .55)], 1.1, 8)                                                                                                                                         # flaps over and under the nostril
    c.tube([(40.7, 3.9, -1.15, .10, .7), (42.4, 4.1, -1.55, .15, .9), (44.3, 3.65, -2.45, .17, 1.0), (45.8, 2.75, -3.45, .11, .8)], .32, 14, sub=True)                                                                                                   # nostril: a slanted slit, nearly shut
    c.tube([(47.6, 0, -2.6, .30, .10), (48.6, 0, -4.4, .60, .14), (48.6, 0, -6.6, .9, .16), (47.4, 0, -8.0, .9, .18)], .55, 10, sub=True)                                                                                                                      # split lip
    gap = spline([(28.5, -6.3), (31.5, -7.15), (36, -7.95), (41, -8.35), (45, -8.55), (50, -8.9)], 40)
    sl, X, Y, Z = c.win((28, -7, -11), (51, 7, -5), .6); zc = np.interp(X, gap[:, 0], gap[:, 1]); th = np.interp(X, [28.5, 31, 40, 46, 50], [.01, .10, .13, .15, .20]); depth = np.interp(X, [28.5, 32, 40, 50], [3.9, 2.6, 1.6, -.5]); f = np.maximum(np.maximum(np.abs(Z - zc) - th, 28.6 - X), depth - np.abs(Y)); c.put(sl, f.astype(np.float32), .45, True)
    c.push((29.5, 4.1, -5.4), (2.4, 1.2, .8), .22); c.push((34, 3.6, -6.4), (4.0, 1.2, .8), .20)                                                                                                                                          # lip corner and edge
    # eye: ball socket, thick lids with an almond opening, upper lid heavy, a fold above
    x, y, z = EYE; c.ball((x, y - .1, z), (3.5, 3.02, 3.2), 1.2); c.ball((x, y + .05, z), (EYE_R + .06,) * 3, .02, sub=True)
    sl, X, Y, Z = c.win((x - 3.4, y - 1, z - 3), (x + 3.4, y + 5, z + 3), .3); u, v = X - x, Z - z; v = v + u * .10; up = np.sqrt((u + .05) ** 2 + (v + 1.05) ** 2) - 2.55; dn = np.sqrt((u + .05) ** 2 + (v - 1.95) ** 2) - 3.35; f = np.maximum(np.maximum(up, dn), y + .1 - Y); c.put(sl, f.astype(np.float32), .20, True)
    c.tube([(x - 2.8, y + 1.45, z + .10, .22, .30), (x - 1.4, y + 2.45, z + 1.35, .30, .36), (x + .2, y + 2.72, z + 1.68, .33, .38), (x + 1.7, y + 2.10, z + 1.15, .28, .32), (x + 2.8, y + 1.05, z - .10, .20, .24)], .55, 12)
    c.tube([(x - 2.6, y + 1.4, z - .55, .16, .22), (x - 1.2, y + 2.30, z - 1.28, .20, .28), (x + .4, y + 2.45, z - 1.50, .20, .28), (x + 1.9, y + 1.65, z - 1.15, .18, .22)], .55, 10)
    c.tube([(x - 3.0, y + 1.3, z + 1.9, .10, .5), (x - 1.0, y + 2.55, z + 2.62, .15, .5), (x + 1.2, y + 2.30, z + 2.42, .15, .5), (x + 3.0, y + .8, z + 1.0, .10, .4)], .7, 10, sub=True)                                                                 # crease over the lid
    c.tube([(x - 1.5, y + 2.25, z - 2.25, .12, .4), (x + .6, y + 2.45, z - 2.55, .14, .4), (x + 2.6, y + 1.35, z - 2.05, .10, .3)], .6, 8, sub=True)
    ear(c); c.frame()


def ear(c):  # small, rounded, far back on the skull, standing up and a little out
    a, b = np.array([2.6, 4.8, 3.4]), np.array([-1.0, 9.1, 7.5]); q = lambda t, r: a + (b - a) * t + np.array([-.5 * math.sin(t * pi), .5 * math.sin(t * pi), 0]) + np.array(r)
    c.tube([(*q(t, (0, 0, 0)), r * .62, r) for t, r in ((0, 1.6), (.25, 1.95), (.5, 2.35), (.75, 2.35), (.92, 1.85))], 1.0, 14)
    c.tube([(*q(t, (1.25, .35, 0)), r * .55, r) for t, r in ((.25, .5), (.5, 1.25), (.75, 1.35), (.92, .8))], .6, 10, sub=True)


def stitch(p1, q1, p2, q2, cut):
    """Cut the body below h = cut and the head above it, and zip the two open edges together."""
    def half(p, q, keep):
        bm = bmesh.new(); vs = [bm.verts.new(v) for v in p]; [bm.faces.new([vs[i] for i in f]) for f in q.tolist()]
        g = lambda: bm.verts[:] + bm.edges[:] + bm.faces[:]
        bmesh.ops.bisect_plane(bm, geom=g(), dist=1e-5, plane_co=(0, 0, 0), plane_no=(0, -1, 0), clear_outer=True)
        if keep: bmesh.ops.bisect_plane(bm, geom=g(), dist=1e-5, plane_co=(0, 0, cut), plane_no=(0, 0, keep), clear_outer=False, clear_inner=False)
        kill_ = [f for f in bm.faces if (lambda c: (c.z > cut and c.x > 1.0) if keep > 0 else c.z < cut)(f.calc_center_median())] if keep else []; bmesh.ops.delete(bm, geom=kill_, context='FACES')
        bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context='VERTS'); return bm
    a, b = half(p1, q1, 1), half(p2, q2, -1); big = bmesh.new()
    loops = []
    for bm in (a, b):
        m = {v: big.verts.new(v.co) for v in bm.verts}; [big.faces.new([m[v] for v in f.verts]) for f in bm.faces]
        on = lambda v: abs(v.co.z - cut) < 1e-4 and v.co.x > 1.0 and v.is_boundary; st = [v for v in bm.verts if on(v) and abs(v.co.y) < 1e-4]; v = max(st, key=lambda v: v.co.x); lp = [v]
        while True:  # walk along the edge of the cut
            nx = [e.other_vert(v) for e in v.link_edges if e.is_boundary and on(e.other_vert(v)) and e.other_vert(v) not in lp[-2:]]
            if not nx or len(lp) > 5000: break
            v = nx[0]; lp.append(v)
        loops.append([m[v] for v in lp])
    A, B = loops; i = j = 0
    while i < len(A) - 1 or j < len(B) - 1:
        if j == len(B) - 1 or (i < len(A) - 1 and (A[i + 1].co - B[j].co).length < (A[i].co - B[j + 1].co).length): f = (A[i], A[i + 1], B[j]); i += 1
        else: f = (A[i], B[j + 1], B[j]); j += 1
        try: big.faces.new(f)
        except ValueError: pass
    bmesh.ops.remove_doubles(big, verts=big.verts, dist=2e-5); bmesh.ops.remove_doubles(big, verts=[v for v in big.verts if abs(v.co.z - cut) < .0035 and v.co.x > 1], dist=.0016)
    band = [v for v in big.verts if abs(v.co.z - cut) < .012 and v.co.x > 1 and v.co.y > 1e-4]; [bmesh.ops.smooth_vert(big, verts=band, factor=.5, use_axis_x=True, use_axis_y=True, use_axis_z=False) for _ in range(6)]
    # keep only the one big skin (drop bubbles left inside)
    big.verts.index_update(); seen, parts = set(), []
    for v in big.verts:
        if v in seen: continue
        st, isl = [v], []; seen.add(v)
        while st:
            x = st.pop(); isl.append(x)
            for e in x.link_edges:
                y = e.other_vert(x)
                if y not in seen: seen.add(y); st.append(y)
        parts.append(isl)
    parts.sort(key=len); print('PARTS', [len(x) for x in parts[-5:]])
    for x in parts[:-1]: bmesh.ops.delete(big, geom=x, context='VERTS')
    bmesh.ops.recalc_face_normals(big, faces=big.faces); return big


def sculpt(vb=.005, vh=.0016):
    b = Half((-1.18, 0, -.03), (1.75, .42, 2.45), vb); torso(b); legs(b); neck(b); head(b)
    L, H = b.ax[0][:, None, None], b.ax[2][None, None, :]; b.d = np.maximum(b.d, -H)                         # flat soles
    b.wave(.0028, 8, 3, lambda l, w, h: np.clip((h - .75) / .3, .25, 1)); b.wave(.0006, 30, 5)
    h = Half((1.28, 0, 2.02), (2.02, .16, 2.72), vh); neck(h); head(h); h.wave(.0028, 8, 3, lambda l, w, h: np.clip((h - .75) / .3, .25, 1)); h.wave(.0006, 30, 5); h.wave(.0006, 70, 8, lambda l, w, h: np.clip((h - 2.16) / .06, 0, 1))
    return stitch(*b.mesh(), *h.mesh(), 2.12)


if __name__ == '__main__':
    import time; t = time.time(); reset(); a = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []; quick = 'quick' in a
    bm = sculpt(*((.010, .0026) if quick else ())); me = bpy.data.meshes.new('skin'); bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 4]); bm.to_mesh(me); print('SCULPT', len(me.vertices), len(me.polygons), round(time.time() - t, 1), 's')
    v = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get('co', v); v = v.reshape(-1, 3); f = [tuple(p.vertices) for p in me.polygons]; f = np.array([q if len(q) == 4 else (*q, -1) for q in f], np.int32)
    if not quick: np.savez(os.path.join(TMP, 'skin.npz'), v=v, f=f)
    # review: both halves in plain clay
    mat('clay', (.62, .50, .40), .8); mat('eye', (.05, .03, .02), .1); vs = [P(*p) for p in v] + [P(p[0], -p[1], p[2]) for p in v]; n = len(v); fs = [tuple(int(i) for i in q if i >= 0) for q in f]; o = obj('c', vs, fs + [tuple(i + n for i in reversed(q)) for q in fs], 'clay'); fix_normals(o); o.data.polygons.foreach_set('use_smooth', [True] * len(o.data.polygons))
    cp, sp = math.cos(HEAD['pitch']), math.sin(HEAD['pitch']); S_ = HEAD['s']; W = lambda x, y, z: (HEAD['o'][0] + S_ * (x * cp + z * sp), S_ * y, HEAD['o'][1] + S_ * (-x * sp + z * cp))
    for s in (1, -1): e = lathe('e', [(EYE_R * S_ * math.sin(k * pi / 16) + 1e-5, -EYE_R * S_ * math.cos(k * pi / 16)) for k in range(17)], 'w', (0, 0, 0), 24, 'eye'); q = W(*EYE); e.data.transform(Matrix.Translation(P(q[0], q[1] * s, q[2])))
    V = {'side': ((.3, 8.0, 1.35), (.33, 0, 1.28), 55, (1.1, 28)), 'front': ((5.6, 2.6, 1.7), (.4, 0, 1.35), 55, (2.3, 24)), 'back': ((-4.6, 3.0, 1.9), (0, 0, 1.3), 50, (.2, 25)), 'head': ((2.9, 1.35, 2.45), (1.62, 0, 2.33), 85, (2.2, 28)), 'headside': ((1.66, 2.4, 2.38), (1.64, 0, 2.31), 95, (1.5, 38)), 'headfront': ((3.4, .15, 2.35), (1.6, 0, 2.32), 110, (2.2, 34)), 'legs': ((1.6, 2.6, .8), (.1, 0, .55), 50, (1.9, 28)), 'eye': ((1.95, .8, 2.50), (1.63, .06, 2.37), 90, (2.0, 40))}
    for k in (a[0].split(',') if a else []):
        if k in V: cam, tg, ln, sun = V[k]; preview(f"{os.environ.get('SHOTS', TMP)}/s-{k}.png", cam, tg, ln, (1120, 840), 20, sun=sun)
