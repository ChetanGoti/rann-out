# Paints the textures of the film trucks: embroidered cloth (colour, height and mirrors) and a wear map (scratches, chips, salt drops).
import numpy as np, bpy, os
def fr(x): return x - np.floor(x)
def smooth_noise(rng, U, V, f):
    g = rng.random((f, f)).astype(np.float32); X, Y = U * f, V * f; i, j = np.floor(X).astype(int), np.floor(Y).astype(int); a, b = X - i, Y - j; a, b = a * a * (3 - 2 * a), b * b * (3 - 2 * b); q = lambda m, n: g[n % f, m % f]; return q(i, j) * (1 - a) * (1 - b) + q(i + 1, j) * a * (1 - b) + q(i, j + 1) * (1 - a) * b + q(i + 1, j + 1) * a * b
def save(name, a, out, data):
    N = a.shape[0]; im = bpy.data.images.new(name, N, N, alpha=False); im.colorspace_settings.name = 'Non-Color' if data else 'sRGB'; px = np.ones((N, N, 4), np.float32); px[..., :3] = np.clip(a, 0, 1); im.pixels.foreach_set(px.ravel()); im.filepath_raw = os.path.join(out, name + '.png'); im.file_format = 'PNG'; im.save(); im.pack(); return im
def cloth(out, N=4096, bands=16, ss=2):
    """Atlas rows as in the game: border band, pennants, patchwork quilt, medallion and stripes. Every shape is laid in thread."""
    rng = np.random.default_rng(7); C = lambda *c: np.array(c, np.float32)
    RED, DEEP, INDIGO, NIGHT, CREAM, OCHRE, MIR, GREEN, PINK = C(.68, .035, .03), C(.36, .012, .03), C(.07, .10, .40), C(.025, .035, .14), C(.88, .80, .64), C(.86, .46, .05), C(.93, .96, 1.), C(.04, .30, .20), C(.78, .10, .28)
    pal = np.stack([RED, INDIGO, DEEP, NIGHT, RED, GREEN, CREAM * .95, OCHRE * .92]); pick = rng.integers(0, 8, (4, 16)); pick2 = rng.integers(0, 4, (4, 16)); O = np.zeros((N, N, 3), np.float32); H = np.zeros((N, N, 3), np.float32); M = N * ss
    for b in range(bands):
        r0, r1 = M * b // bands, M * (b + 1) // bands; yy, xx = np.mgrid[r0:r1, 0:M].astype(np.float32); u0 = (xx + .5) / M; v0 = (yy + .5) / M; q = np.random.default_rng(3); wob = .00035
        u = u0 + (smooth_noise(q, u0, v0, 190) - .5) * wob * 2; v = v0 + (smooth_noise(q, u0, v0, 190) - .5) * wob * 2; img = np.zeros((*u.shape, 3), np.float32); hgt = np.zeros(u.shape, np.float32); mir = np.zeros(u.shape, np.float32); ang = np.zeros(u.shape, np.float32); emb = np.zeros(u.shape, bool)
        def paint(m, col, h=None, a=None):
            if not m.any(): return
            img[m] = col[m] if getattr(col, 'ndim', 1) == 3 else col
            if h is not None: hgt[m] = h; emb[m] = True
            if a is not None: ang[m] = a[m] if isinstance(a, np.ndarray) else a
        def disc(cx, cy, r, sel):
            box = (np.abs(v - cy) < r * 1.95) & (np.abs(u - cx) < r * 1.95) & sel
            if not box.any(): return
            d = np.hypot(u - cx, v - cy); a = np.arctan2(v - cy, u - cx); m = box & (d < r * 1.85); paint(m, CREAM, .75, a); paint(m & (d > r * 1.52), OCHRE, .55, a + 1.57); paint(box & (d < r), MIR, .1); mir[box & (d < r)] = .25 + .75 * fr(cx * 37.7 + cy * 91.3); emb[box & (d < r)] = False
            sp = box & (d < r * 1.5) & (d > r * .82) & (np.sin(a * 24) > -.2); paint(sp, CREAM, .9, a); mir[sp] = 0
        def petal(cx, cy, r, k, col, sel, ro=0.):
            x, y = u - cx, v - cy; a = np.arctan2(y, x) + ro; d = np.hypot(x, y); paint(sel & (d < r * (.55 + .45 * np.abs(np.cos(a * k / 2)))) & (d > r * .16), col, .65, a)
        s = v < .25; t = v / .25; X = fr(u * 8) - .5; y = t - .5
        paint(s, DEEP); paint(s & (np.abs(y) < .36), INDIGO)
        for e in (.07, .93): paint(s & (np.abs(t - e) < .022), CREAM, .6, .5)
        for e in (.105, .895): paint(s & (np.abs(t - e) < .008), OCHRE, .5, 0.)
        for e in (.135, .865): paint(s & (np.abs(t - e) < .028) & (np.abs(fr(u * 64) - .5) + np.abs(t - e) * 14 < .46), OCHRE, .6, 1.57)
        dia = np.abs(X) + np.abs(y) * 1.25; sg = np.where(X * y > 0, .9, -.9).astype(np.float32); paint(s & (dia < .47), CREAM, .6, sg); paint(s & (dia < .435), RED, .5, -sg); paint(s & (dia < .34), DEEP, .5, sg); paint(s & (dia < .30), OCHRE, .65, sg); paint(s & (dia < .25), NIGHT, .5, -sg)
        x2 = fr(u * 8 + .5) - .5
        for sy in (-.26, .26): d2 = np.abs(x2) + np.abs(y - sy) * 1.3; paint(s & (d2 < .15), CREAM, .6, .8); paint(s & (d2 < .11), GREEN, .6, -.8); paint(s & (d2 < .06), OCHRE, .7, .8)
        if r0 / M < .26:
            for i in range(8): petal((i + .5) / 8, .125, .030, 8, PINK, s); disc((i + .5) / 8, .125, .0105, s)
            for i in range(9):
                for sy in (.06, .19): disc(i / 8, sy, .0052, s)
            for i in range(16):
                for sy in (.045, .205): disc((i + .5) / 16, sy, .0030, s & (np.abs(X) < .5))
        s = (v >= .25) & (v < .5); t = (v - .25) / .25; c = np.floor(u * 8); X = fr(u * 8) - .5; even_ = c % 2 == 0; bc = np.where(even_[..., None], RED, INDIGO); al = np.where(even_[..., None], INDIGO, RED); paint(s, bc)
        ed = .5 - np.abs(X); paint(s & (ed < .07), CREAM, .6, .6); paint(s & (ed > .075) & (ed < .09), OCHRE, .5, 1.57); paint(s & (np.abs(ed - .125) < .024 * (1 - np.abs(fr(t * 24) - .5) * 1.6)), OCHRE, .65, 0.)
        dia = np.abs(X) * 1.5 + np.abs(t - .62) * 1.2; sg = np.where(X * (t - .62) > 0, .8, -.8).astype(np.float32); paint(s & (dia < .34), CREAM, .65, sg); paint(s & (dia < .295), al, .5, -sg); paint(s & (dia < .215), OCHRE, .6, sg); paint(s & (dia < .18), bc, .5, -sg); paint(s & (t > .93), OCHRE, .5, 1.2); paint(s & (t > .915) & (t < .93), CREAM, .6, 0.)
        for q_ in (-.24, .24): d2 = np.abs(X - q_) * 1.4 + np.abs(t - .86) * 1.; paint(s & (d2 < .065), OCHRE, .6, .8)
        if .24 < r1 / M and r0 / M < .51:
            for i in range(8):
                for k_ in (-1, 1): petal((i + .5 + k_ * .27) / 8, .25 + .80 * .25, .0105, 5, CREAM, s, k_)
                petal((i + .5) / 8, .25 + .28 * .25, .017, 8, OCHRE, s); disc((i + .5) / 8, .25 + .62 * .25, .0088, s); disc((i + .5) / 8, .25 + .28 * .25, .0050, s)
        s = (v >= .5) & (v < .75); gx, gy = np.clip(np.floor(u * 16).astype(int), 0, 15), np.clip(np.floor((v - .5) * 16).astype(int), 0, 3); pk = pick[gy, gx]; k = pick2[gy, gx]; paint(s, pal[pk]); X, Y = fr(u * 16) - .5, fr((v - .5) * 16) - .5
        lc = np.where((pk >= 6)[..., None], DEEP, CREAM); l2 = np.where((pk % 2 == 0)[..., None], OCHRE, PINK); d = np.hypot(X, Y); a = np.arctan2(Y, X)
        paint(s & (k == 0) & (np.abs(np.abs(X) + np.abs(Y) - .3) < .04), lc, .6, .78); paint(s & (k == 0) & (np.abs(X) + np.abs(Y) < .20), l2, .6, -.78); paint(s & (k == 1) & (np.abs(fr((X + Y) * 4) - .5) < .11), lc, .6, .78); paint(s & (k == 1) & (np.abs(fr((X - Y) * 4) - .5) < .045), l2, .6, -.78)
        paint(s & (k == 2) & (d < .36 * (.62 + .38 * np.abs(np.cos(a * 4)))), lc, .6, a); paint(s & (k == 2) & (d < .17), l2, .7, a + 1.57); paint(s & (k == 3) & (np.minimum(np.abs(X), np.abs(Y)) < .045) & (np.maximum(np.abs(X), np.abs(Y)) < .36), lc, .6, .3); paint(s & (k == 3) & (np.abs(d - .22) < .03), l2, .6, a + 1.57)
        seam = np.minimum(.5 - np.abs(X), .5 - np.abs(Y)); hgt[s] -= (np.exp(-(seam / .018) ** 2) * 1.2)[s]; paint(s & (np.abs(seam - .045) < .012) & (fr((u + v) * 128) < .55), CREAM, .75, .0)
        if r1 / M > .49 and r0 / M < .76:
            for i in range(16):
                for j in range(4):
                    if pick2[j, i] in (0, 2): disc((i + .5) / 16, .5 + (j + .5) / 16, .0042, s)
        s = (v >= .75) & (u < .5); X = (u - .25) / .25; Y = (v - .875) / .125; paint(s, RED); bb = np.maximum(np.abs(X), np.abs(Y)); along = np.where(np.abs(X) > np.abs(Y), Y, X); paint(s & (bb > .93), DEEP); paint(s & (bb > .8) & (bb < .9), INDIGO, .4, .0); paint(s & (np.abs(bb - .78) < .013), CREAM, .6, .7); paint(s & (np.abs(bb - .915) < .013), CREAM, .6, .7); paint(s & (np.abs(bb - .85) + np.abs(fr(along * 9) - .5) * .1 < .038), OCHRE, .65, .7); paint(s & (np.abs(bb - .85) + np.abs(fr(along * 9) - .5) * .1 < .018), RED, .65, -.7)
        rr = np.hypot(X, Y); a = np.arctan2(Y, X); st = rr / (.52 + .10 * np.cos(a * 8)); paint(s & (st < 1), CREAM, .6, a); paint(s & (st < .94), INDIGO, .5, a + 1.57); paint(s & (st < .80) & (st > .72), PINK, .6, a); paint(s & (st < .68), OCHRE, .6, a); paint(s & (st < .62), RED, .5, a + 1.57); paint(s & (st < .36), CREAM, .6, a); paint(s & (st < .3), NIGHT, .5, a + 1.57)
        for k_ in range(16): aa = k_ * np.pi / 8; cx, cy = .50 * np.cos(aa), .50 * np.sin(aa); dd = np.hypot((X - cx), (Y - cy)); paint(s & (dd < .035), (GREEN, OCHRE)[k_ % 2], .7, .5)
        if r1 / M > .74:
            for i in range(8): aa = i * np.pi / 4 + np.pi / 8; disc(.25 + .25 * .42 * np.cos(aa), .875 + .125 * .42 * np.sin(aa), .0055, s)
            disc(.25, .875, .0105, s)
            for sx in (-.62, .62):
                for sy in (-.62, .62): petal(.25 + .25 * sx, .875 + .125 * sy, .021, 6, CREAM, s); disc(.25 + .25 * sx, .875 + .125 * sy, .0072, s)
        s = (v >= .75) & (u >= .5); k = fr((v - .75) * 32); qn = np.floor((v - .75) * 32).astype(int) % 8; sp = np.stack([RED, NIGHT, RED, CREAM * .95, INDIGO, OCHRE * .95, GREEN, DEEP]); paint(s, sp[qn]); paint(s & (np.minimum(k, 1 - k) < .06), CREAM, .5, 0.); paint(s & (qn == 0) & (np.abs(fr(u * 32) - .5) + np.abs(k - .5) < .3), CREAM, .6, .8); paint(s & (qn == 4) & (np.abs(fr(u * 32 + .5) - .5) + np.abs(k - .5) < .3), OCHRE, .6, -.8); paint(s & (qn == 6) & (np.abs(fr(u * 48) - .5) < .16) & (np.abs(k - .5) < .3), PINK, .6, 1.57)
        px = xx / ss * 4096 / N; py = yy / ss * 4096 / N; j = np.random.default_rng(5); jit = smooth_noise(j, u0, v0, 260) * 5; ph = (px * np.cos(ang) + py * np.sin(ang)) * 2 * np.pi / 4.4 + jit * .5; sat = np.sin(ph); wv = np.sin(px * np.pi / 1.7) * np.sin(py * np.pi / 1.7)
        lum = np.where(emb, .86 + .22 * sat, .90 + .16 * wv); f = smooth_noise(j, u0, v0, 6) * .45 + smooth_noise(j, u0, v0, 23) * .3 + smooth_noise(j, u0, v0, 120) * .25; lum = np.where(mir > 0, 1, lum * (.80 + .40 * f)); img *= lum[..., None]
        fade = np.clip((smooth_noise(j, u0, v0, 11) - .62) * 1.2, 0, .16)[..., None] * (mir <= 0)[..., None]; img = img * (1 - fade) + np.array([.62, .50, .40], np.float32) * fade; h_ = np.clip(hgt * .55 + .25 + np.where(emb, sat * .13, wv * .07), 0, 1) * (mir <= 0)
        dn = lambda q: q.reshape(q.shape[0] // ss, ss, q.shape[1] // ss, ss, *q.shape[2:]).mean((1, 3)); r = slice(r0 // ss, r1 // ss); O[r] = dn(img); H[r, :, 0] = dn(h_); H[r, :, 1] = dn((mir > 0).astype(np.float32)); H[r, :, 2] = dn(mir)
    return save('cloth_d', O, out, False), save('cloth_h', H, out, True)
def wear(out, N=4096):
    """One square metre, tiles: r = hairline scratches, g = stone chips, b = dried salt drops."""
    rng = np.random.default_rng(21); W = np.zeros((N, N, 3), np.float32); px = N / 1.0
    def dot(ix, iy, w, ch): np.maximum.at(W[..., ch], (iy % N, ix % N), w)
    for i in range(1900):
        big = rng.random() < .10; L = rng.uniform(.10, .5) if big else rng.exponential(.045) + .008; a = rng.normal(0, .5) if rng.random() < .65 else rng.uniform(0, np.pi); n = int(L * px * 1.6) + 2; t = np.linspace(0, 1, n); cur = rng.normal(0, .16); th = a + cur * t; x = rng.random() * N + np.cumsum(np.cos(th)) / 1.6; y = rng.random() * N + np.cumsum(np.sin(th)) / 1.6; wd = rng.uniform(1.2, 2.4) if big else rng.uniform(.35, 1.); s = np.sin(np.pi * t) ** .4 * (rng.uniform(.5, 1) if big else rng.uniform(.12, .6)) * (np.interp(t * 30, np.arange(32), rng.random(32)) * .7 + .3); k = int(np.ceil(wd))
        for dy in range(-k, k + 1):
            for dx in range(-k, k + 1): fx, fy = np.floor(x) + dx, np.floor(y) + dy; d = np.hypot(fx + .5 - x, fy + .5 - y); dot(fx.astype(int), fy.astype(int), s * np.clip(wd + .5 - d, 0, 1), 0)
    for i in range(5200):
        r = min(rng.pareto(2.2) * 1.6 + 1.4, 15); cx, cy = rng.random(2) * N; k = int(r * 1.6) + 2; yy, xx = np.mgrid[-k:k + 1, -k:k + 1]; a = np.arctan2(yy, xx); p = rng.uniform(0, 6, 3); e = r * (1 + .28 * np.sin(a * 2 + p[0]) + .22 * np.sin(a * 5 + p[1]) + .12 * np.sin(a * 9 + p[2])); d = np.hypot(xx, yy); lev = rng.uniform(.15, 1); dot(xx + int(cx), yy + int(cy), np.clip(e - d + .5, 0, 1) * lev, 1)
    for i in range(26000):
        r = min(rng.pareto(2.2) * 1.7 + .9, 13); cx, cy = rng.random(2) * N; k = int(r * 1.5) + 2; yy, xx = np.mgrid[-k:k + 1, -k:k + 1]; a = np.arctan2(yy, xx); p = rng.uniform(0, 6, 2); e = r * (1 +     .06 * np.sin(a * 3 + p[0]) + .04 * np.sin(a * 7 + p[1])); d = np.hypot(xx, yy); q = np.clip(e - d + .5, 0, 1); ring = np.exp(-((d - e * .86) / (r * .11 + .6)) ** 2); dot(xx + int(cx), yy + int(cy), q * (.28 + .72 * ring) * rng.uniform(.3, 1), 2)
    return save('wear', W, out, True)
