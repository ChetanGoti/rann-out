# The people of Kutch, part 3: colour. Skin from the CC0 pictures of MPFB graded to many browns, eyes, hair, and cloth:
# Kutchi embroidery and mirrors from the game's own cloth picture, tie-dye, block print, checks, plain weave.
import os, math
import numpy as np
from folk_base import *

HERE = os.path.dirname(os.path.abspath(__file__))
pi = math.pi
RED, DEEP, INDIGO, NIGHT, CREAM, OCHRE = [A(c) for c in ((.60, .055, .05), (.36, .03, .045), (.13, .15, .38), (.07, .08, .2), (.86, .80, .69), (.74, .47, .17))]


def cap(d, key='P'):
    return d[key]


def over(col, c, k):
    return col * (1 - k[:, None]) + np.asarray(c) * k[:, None]


def fr(x):
    return x - np.floor(x)


# ------------------------------------------------------------------ skin
def skin_source(name):
    """The CC0 skin picture split into a soft tone and fine detail, both against its own mean face colour."""
    key = 'skin:' + name
    if key not in IMG:
        d = os.path.join(DATA, 'skins', name)
        f = next(x for x in sorted(os.listdir(d)) if x.endswith('.png'))
        a = image(os.path.join(d, f))[..., :3]
        h, w = a.shape[:2]
        face = a[int(h * .40):int(h * .58), int(w * .80):int(w * .97)].reshape(-1, 3)
        m = np.median(face, 0)
        b = blur(a, 14)
        IMG[key] = (b / m, a / np.maximum(b, .02))
    return IMG[key]


def skin(tone, src, lip=(.74, .63, .64), warm=1.0, brow=None, brow_col=(.05, .035, .03), brow_k=1.0, under=.25, stubble=0.0, beard=None, beard_col=(.05, .04, .035), hairline=1.0, hair_col=(.045, .035, .032),
         age=0.0, sun=.0, bindi=None, soft=.75, detail=1.0, F=None, extra=None):
    """tone: the face's middle colour. F: landmarks from face(). beard(d): how thickly hair grows, 0..1."""
    tone = A(tone, float)

    def paint(d):
        lo, hi = skin_source(src)
        P, uv = d['P'], d['uv']
        a, b = sample(lo, uv), sample(hi, uv)
        lum = a.mean(1, keepdims=True)
        a = lum ** soft * (a / lum) ** .85     # even out painted light, keep the redness of cheeks and ears
        col = tone * a * (1 + (b - 1) * detail)
        n1, n2 = fbm(P, 38, 3), fbm(P, 160, 2)
        col = col * (1 + (n1 - .5)[:, None] * A([.10, .14, .16]) + (n2 - .5)[:, None] * .10)
        bump = (n2 - .5) * .0004 + (b.mean(1) - 1) * .0012
        gloss = np.full(len(P), .16)
        if F is not None and 'scalp' in d:
            x, y, z = np.abs(P[:, 0]), P[:, 1], P[:, 2]
            ex, ey, ez, u = F['ex'], F['ey'], F['ez'], F['u']
            front = ss(ey + 2.2 * u, ey + .8 * u, y)
            # round the eyes: darker lids and a shadow under them
            de = np.hypot((x - ex) / 1.15, (z - ez) / .72) / u
            col = col * (1 - (under * np.exp(-((de - .55) / .55) ** 2) * front)[:, None] * A([.62, .80, .82]))
            ld = d['lid']
            col = over(col, A([.05, .03, .025]), np.exp(-(ld / .0016) ** 2) * .92)
            # lips
            lk = np.clip(d['lips'] * 1.15, 0, 1) * front
            col = over(col, tone * A(lip) * (.92 + .16 * n2[:, None]) * a.mean(1, keepdims=True) ** .3, lk * .62)
            seam = np.exp(-((z - F['mz']) / .0014) ** 2) * ss(F['mw'] * 1.05, F['mw'] * .8, x) * front * (y < F['my'] + .012)
            col = over(col, tone * .26, seam * .0)          # film version: the lips really part, no painted line
            gloss = np.maximum(gloss, lk * .30)
            gloss = np.maximum(gloss, front * .24 * np.exp(-((x / u) ** 2 + ((z - ez + .8 * u) / u) ** 2) / 1.6))
            # nose wings, folds beside the mouth, brow lines: more with age
            if age:
                fx = F['nw'] + (F['mw'] * 1.12 - F['nw']) * ss(F['nz'], F['mz'] - .004, z)
                ln = np.exp(-((x - fx - .004) / .0022) ** 2) * ss(F['mz'] - .016, F['mz'], z) * ss(F['nz'] + .012, F['nz'], z) * front
                w1 = np.abs(fr((z - ez) / .0085 + .25 * np.sin(x * 90) + n1 * .5) - .5) * 2
                fl = ss(.80, 1, w1) * ss(F['bz'] + .010, F['bz'] + .016, z) * ss(F['bz'] + .056, F['bz'] + .044, z) * ss(.05, .03, x) * front
                cr = ss(.80, 1, np.abs(fr((np.arctan2(z - ez, x - ex) * 3.2) + n1 * .4) - .5) * 2) * np.exp(-((np.hypot(x - ex * 1.95, (z - ez)) / (u * .42)) ** 2))
                bg = np.exp(-(((np.hypot((x - ex) / 1.1, (z - ez + .15 * u))) - .62 * u) / .0018) ** 2) * (z < ez - .3 * u)
                k = np.clip((ln * .8 + fl * .55 + cr * .6 + bg * .5) * age, 0, 1) * front
                col = col * (1 - k[:, None] * A([.34, .42, .46]))
                bump = bump - k * .0011
                sp = ss(.74, .82, noise(P, 210)) * ss(.5, .7, noise(P, 40, 5)) * age * .5
                col = col * (1 - sp[:, None] * A([.18, .28, .32]))
            if sun:
                col = col * (1 - sun * (.10 * ss(ez, ez + .06, z) + .08 * np.exp(-((z - F['nz'] - .01) / .012) ** 2) * (x < .03))[:, None])
            # beard shadow, or the roots under a real beard
            st = d.get('grow', None)
            fine = noise(P * A([1, 1, .45]), 1500) * .6 + noise(P * A([1, 1, .5]), 900, 3) * .4
            if st is not None:
                k = np.clip(st, 0, 1)
                hair = ss(.62 - .34 * k, .72 - .20 * k, fine) * ss(0, .15, k)
                col = over(col, A(beard_col), np.clip(k * stubble * (.38 + .62 * hair), 0, .95))
            # brows: real hair strokes from the CC0 brow pictures
            if brow is not None:
                k = d['brow'] * brow_k
                col = over(col, A(brow_col), np.clip(k, 0, .96))
                bump = bump + k * .0004
            sc = d['scalp']
            k = np.clip(ss(.25, .8, sc + (fine - .5) * .75 + (noise(P, 330) - .5) * .35), 0, 1) * hairline
            col = over(col, A(hair_col), k * .93)
            if bindi is not None:
                r = np.hypot(P[:, 0], z - F['bz'] - .007)
                col = over(col, A(bindi), ss(.0052, .0042, r) * front)
        if extra:
            col = extra(d, col)
        d['bump'], d['gloss'] = bump, gloss
        return col
    return paint


def eye_paint(iris=(.20, .095, .04), white=(.78, .73, .67)):
    def paint(d):
        a = d['c']     # direction from the middle of the eye: x out to the side, z up, 1 = straight ahead
        r = np.arccos(np.clip(-a[:, 1], -1, 1))
        th = np.arctan2(a[:, 2], a[:, 0])
        col = np.tile(A(white, float), (len(r), 1))
        col = col * (1 - .30 * ss(.45, 1.2, r))[:, None] * A([1, .97, .95])
        v = ss(.62, .85, noise(np.stack([th * 9, r * 3, r * 0], 1), 1))
        col = over(col, A([.62, .32, .27]), v * ss(.5, 1.0, r) * .35)
        R = .43
        k = ss(R + .03, R - .03, r)
        ir = A(iris) * (1 + .9 * ss(.40, .16, r) * noise(np.stack([th * 8, r * 2, r * 0], 1), 1))[:, None]
        ir = ir * (1 - .75 * ss(R - .10, R, r))[:, None]
        col = over(col, ir, k)
        col = over(col, A([.012, .01, .01]), ss(.185, .155, r))
        col = col * (1 - .45 * ss(.05, .45, a[:, 2]))[:, None]      # the upper lid shades it
        g = np.hypot(a[:, 0] - .10, a[:, 2] - .17)
        col = over(col, A([1, .97, .92]), ss(.062, .042, g) * .95)
        col = over(col, A([.75, .72, .70]), ss(.05, .03, np.hypot(a[:, 0] + .15, a[:, 2] + .12)) * .25)
        d['gloss'] = np.full(len(r), .9)
        return col
    return paint


# ------------------------------------------------------------------ hair
def hair(col=(.050, .037, .032), tip=(.17, .112, .078), grey=0.0, fine=.55, gloss=.24, sheen=.0, bumpk=.0018, grey_col=(.62, .59, .56)):
    """Strands run along at['c'] = (across, along, 0): across in strand widths of about a millimetre."""
    def paint(d):
        c = d['c']
        q = np.stack([c[:, 0] * fine, c[:, 1] * 1.0, c[:, 0] * 0], 1)
        a = noise(q * A([1, 1.2, 1]), 1)
        b = noise(q * A([.31, .8, 1]), 1, 3.1)
        e = noise(q * A([.09, .5, 1]), 1, 9.3)
        k = a * .45 + b * .35 + e * .20
        out = A(col) * (.35 + 1.35 * k)[:, None]
        out = out + (A(tip) - A(col)) * (ss(.52, .85, k) * .55)[:, None]
        if grey:
            g = ss(1 - grey - .12, 1 - grey + .12, noise(q * A([.8, .25, 1]), 1, 5.5) * .7 + b * .3 + (.5 - .5) + .15)
            out = over(out, A(grey_col) * (.72 + .5 * a)[:, None], np.clip(g, 0, 1) * .92)
        d['bump'] = (k - .5) * bumpk
        d['gloss'] = np.clip(gloss * (.4 + 1.1 * k), 0, 1)
        return out
    return paint


# ------------------------------------------------------------------ cloth
def cloth_img():
    return image(os.path.join(HERE, 'build', 'tex', 'cloth.png')), image(os.path.join(HERE, 'build', 'tex', 'cloth_n.png'))


def kutchi(row, s, t):
    """The game's own embroidery. row 'band': s runs along in cells, t 0..1 across. 'patch', 'medal', 'stripe' likewise.
    Returns colour, relief, mirrors."""
    v0, vh, u0, uw = dict(band=(0, .25, 0, 1), flag=(.25, .25, 0, 1), patch=(.5, .25, 0, 1), medal=(.75, .25, 0, .5), stripe=(.75, .25, .5, .5))[row]
    c, n = cloth_img()
    uv = np.stack([u0 + uw * (fr(s) if row != 'medal' else np.clip(s, .004, .996)), v0 + vh * np.clip(t, .006, .994)], 1)
    a, b = sample(c, uv)[:, :3], sample(n, uv)[:, :3]
    m = ss(.35, .7, b[:, 2])
    lum = a.mean(1, keepdims=True)
    a = np.clip(a * A([.92, .95, .95]), 0, 1)
    return a, ((lum[:, 0] - .3) * .0012), m


def fabric(d, col, wear=.10, tex=.05, cav=.55, bump=.0003, grain=900, dust=.0, dust_z=.35):
    """Weave, fading and the dark of the folds over a plain or patterned colour."""
    P = d['P']
    n = fbm(P, 5, 3)
    f = noise(P * A([1, 1, 1]), grain) - .5
    col = col * (1 + (n - .5)[:, None] * wear * 2 + f[:, None] * tex * 2)
    if 'cav' in d:
        c = d['cav']
        col = col * (1 - np.clip(-c, 0, 1) * cav + np.clip(c, 0, 1) * cav * .22)[:, None]
    if dust:
        k = ss(dust_z, .02, P[:, 2]) * dust * (.5 + n)
        col = over(col, A([.62, .55, .48]), np.clip(k, 0, .8))
    d['bump'] = d.get('bump', 0) + f * bump
    return col


def plain(col, seams=None, **kw):
    def paint(d):
        c = np.tile(A(col, float), (len(d['P']), 1))
        if seams:
            c = seams(d, c)
        return fabric(d, c, **kw)
    return paint


def dots(s, t, cell, r, jit=.25, seed=0):
    """Tie-dye: little rings on a grid that a hand has tied. Returns (ring, middle)."""
    i, j = np.floor(s / cell), np.floor(t / cell)
    h = noise(np.stack([i * .37 + seed, j * .61, i * 0 + .5], 1), 3.7)
    h2 = noise(np.stack([i * .53, j * .29 + seed, i * 0 + .2], 1), 4.1)
    x, y = (fr(s / cell) - .5 - (h - .5) * jit) * cell, (fr(t / cell) - .5 - (h2 - .5) * jit) * cell
    q = np.maximum(np.abs(x), np.abs(y)) * .55 + np.hypot(x, y) * .45
    rr = r * (.75 + .5 * h)
    return ss(rr * 1.25, rr * .85, q), ss(rr * .55, rr * .30, q)


def bandhani(s, t, base=RED, dot=CREAM, alt=OCHRE, cell=.021, r=.0048, motif=.17):
    """Red tie-dye cloth with dots drawn up into rounds and lines."""
    c = np.tile(A(base, float), (len(s), 1))
    ring, mid = dots(s, t, cell, r)
    X, Y = (fr(s / motif) - .5) * motif, (fr(t / motif) - .5) * motif
    R = np.hypot(X, Y)
    rd = np.maximum(np.exp(-((R - motif * .36) / (cell * .45)) ** 2), np.exp(-((R - motif * .14) / (cell * .4)) ** 2))
    on = np.clip(rd * 1.3, 0, 1)
    sp = ((np.floor(s / cell) + np.floor(t / cell)) % 2 == 0) * .85
    k = ring * np.maximum(on, sp * .8)
    cc = np.where((R < motif * .2)[:, None], A(alt), A(dot))
    c = c * (1 - k[:, None]) + cc * k[:, None] * .97
    return over(c, A(base) * .55, mid * np.maximum(on, sp * .8) * .8)


def star(x, y, n, a=.3):
    th = np.arctan2(y, x)
    return np.hypot(x, y) / (1 - a + a * np.cos(th * n))


def ajrakh(s, t, base=NIGHT, cell=.062, line=CREAM, red=RED):
    """Indigo block print: stars in a lattice."""
    c = np.tile(A(base, float), (len(s), 1))
    x, y = (fr(s / cell) - .5), (fr(t / cell) - .5)
    x2, y2 = (fr(s / cell + .5) - .5), (fr(t / cell + .5) - .5)
    q = star(x, y, 8, .18)
    c = over(c, line, ss(.40, .37, q) * .9)
    c = over(c, A(base) * 1.5, ss(.33, .30, q))
    c = over(c, red, ss(.235, .205, q))
    c = over(c, line, ss(.10, .075, q))
    q2 = star(x2, y2, 4, .30)
    c = over(c, line, ss(.21, .185, q2) * .85)
    c = over(c, red, ss(.12, .095, q2))
    g = np.minimum(np.abs(np.abs(x) - .5), np.abs(np.abs(y) - .5))
    return over(c, line, ss(.022, .010, g) * ss(.10, .16, np.abs(np.abs(x) - np.abs(y))) * .6)


def booti(s, t, base, dot, cell=.055, r=.010):
    """Small printed flowers, row by row."""
    c = np.tile(A(base, float), (len(s), 1))
    j = np.floor(t / cell)
    x, y = (fr(s / cell + (j % 2) * .5) - .5) * cell, (fr(t / cell) - .5) * cell
    q = star(x, y, 6, .25)
    c = over(c, dot, ss(r * 1.1, r * .8, q))
    return over(c, A(base) * .8, ss(r * .45, r * .25, q))


def checks(s, t, base, c1, c2, cell=.06):
    a, b = fr(s / cell), fr(t / cell)
    c = np.tile(A(base, float), (len(s), 1))
    for u in (a, b):
        c = over(c, c1, ss(.02, .05, u) * ss(.40, .37, u) * .5)
        c = over(c, c2, (np.exp(-((u - .55) / .018) ** 2) + np.exp(-((u - .85) / .018) ** 2)) * .75)
    return c
