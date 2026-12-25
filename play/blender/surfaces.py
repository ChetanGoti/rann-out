# The Rann itself: tileable salt crust (polygons with raised crystalline edges), fine crystals,
# cloud sheets, dust puffs, and the mud-and-mirror wall of the huts. Run: Blender -b -P surfaces.py -- <which>
import numpy as np, os, sys, bpy
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lib
OUT = os.path.join(lib.HERE, 'build', 'tex'); os.makedirs(OUT, exist_ok=True)
WHICH = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else ['salt', 'fine', 'cloud', 'puff', 'wall']

def save(name, a):
    h, w = a.shape[:2]; im = bpy.data.images.new(name, w, h, alpha=a.shape[2] == 4); im.colorspace_settings.name = 'Non-Color'
    px = np.ones((h, w, 4), np.float32); px[..., :a.shape[2]] = np.clip(a, 0, 1); im.pixels.foreach_set(px.ravel())
    im.filepath_raw = os.path.join(OUT, name + '.png'); im.file_format = 'PNG'; im.save(); print('saved', name)
def noise(n, f, seed):
    """Tileable gradient-like value noise, f cells across."""
    r = np.random.default_rng(seed).random((f, f)).astype(np.float32); x = np.arange(n, dtype=np.float32) / n * f; i = x.astype(int); t = x - i; t = t * t * t * (t * (t * 6 - 15) + 10); j = (i + 1) % f
    a = r[i][:, i] * (1 - t)[None] + r[i][:, j] * t[None]; b = r[j][:, i] * (1 - t)[None] + r[j][:, j] * t[None]; return a * (1 - t)[:, None] + b * t[:, None]
def fbm(n, f, o, seed, g=.5):
    s, a, t = 0, 1, 0
    for k in range(o): s = s + noise(n, min(f * 2 ** k, n // 2), seed + k * 17) * a; t += a; a *= g
    return s / t
def cells(n, f, seed, jit=.85, warp=None):
    """Tileable Voronoi: distance to the nearest border, nearest point, and a per-cell random."""
    r = np.random.default_rng(seed); pt = r.random((f, f, 2)).astype(np.float32) * jit + (1 - jit) / 2; rid = r.random((f, f)).astype(np.float32)
    y, x = np.meshgrid(np.arange(n, dtype=np.float32) / n * f, np.arange(n, dtype=np.float32) / n * f, indexing='ij')
    if warp is not None: x = (x + warp[0]) % f; y = (y + warp[1]) % f
    cx, cy = np.floor(x), np.floor(y); fx, fy = x - cx, y - cy; cx, cy = cx.astype(int), cy.astype(int)
    best = np.full(x.shape, 9., np.float32); bx = np.zeros_like(x); by = np.zeros_like(x); idn = np.zeros_like(x)
    for j in range(-2, 3):
        for i in range(-2, 3):
            q = pt[(cy + j) % f, (cx + i) % f]; dx, dy = i + q[..., 0] - fx, j + q[..., 1] - fy; d = dx * dx + dy * dy; m = d < best
            best = np.where(m, d, best); bx = np.where(m, dx, bx); by = np.where(m, dy, by); idn = np.where(m, rid[(cy + j) % f, (cx + i) % f], idn)
    e = np.full(x.shape, 9., np.float32)
    for j in range(-2, 3):
        for i in range(-2, 3):
            q = pt[(cy + j) % f, (cx + i) % f]; dx, dy = i + q[..., 0] - fx, j + q[..., 1] - fy; ex, ey = dx - bx, dy - by; L = np.sqrt(ex * ex + ey * ey)
            e = np.where(L > 1e-3, np.minimum(e, ((bx + dx) * ex + (by + dy) * ey) * .5 / np.maximum(L, 1e-3)), e)
    return e, np.sqrt(best), idn
def normal(h, k):
    dx = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) * k; dy = (np.roll(h, -1, 0) - np.roll(h, 1, 0)) * k; z = 1 / np.sqrt(1 + dx * dx + dy * dy); return -dx * z, -dy * z
def blur(a, r):
    for ax in (0, 1):
        c = np.cumsum(np.concatenate([np.take(a, range(-r - 1, 0), ax), a, np.take(a, range(0, r), ax)], ax), ax, dtype=np.float64); L = a.shape[ax]
        a = ((np.take(c, range(2 * r + 1, 2 * r + 1 + L), ax) - np.take(c, range(0, L), ax)) / (2 * r + 1)).astype(np.float32)
    return a

if 'salt' in WHICH:  # one tile is 11 m: polygons about 1.2 m across, ridges up to 6 cm
    n, f = 2048, 9; M = 11 / f
    w = (fbm(n, 5, 5, 3) - .5, fbm(n, 5, 5, 9) - .5); w2 = (fbm(n, 40, 3, 13) - .5, fbm(n, 40, 3, 19) - .5)
    e, d, idn = cells(n, f, 21, .9, (w[0] * 1.0 + w2[0] * .16, w[1] * 1.0 + w2[1] * .16)); e = e * M  # metres
    g = fbm(n, 90, 4, 31, .62); spk, _, _ = cells(n, 230, 5, .95); spk = np.clip(1 - spk * 3.2, 0, 1); big, _, bid = cells(n, 110, 6, .95)
    amp = np.clip(.35 + 1.15 * fbm(n, 12, 3, 41), .25, 1.25) * np.where(idn > .85, .7, 1)
    wid = .040 + .045 * fbm(n, 9, 2, 43)
    ridge = np.exp(-(e / wid) ** 1.25) * amp; crest = np.exp(-(e / .012) ** 1.0)
    lump = ridge * (.55 + .9 * g) + ridge * spk * .30 + np.exp(-(e / (wid * 2.2)) ** 2) * np.clip(bid - .45, 0, 1) * np.clip(big * 2.6, 0, .5) * .55
    lump = lump - crest * .16 * (fbm(n, 30, 2, 47) > .5)                        # the seam where two plates push together
    e2, _, id2 = cells(n, 34, 77, .95, (w2[0] * .9, w2[1] * .9)); hair = np.exp(-(e2 * 11 / 34 / .006) ** 1.2) * np.clip(fbm(n, 8, 3, 53) * 2.4 - .9, 0, 1)
    dome = np.clip(e / .5, 0, 1) ** .7 * .10; grain = (fbm(n, 200, 3, 61, .7) - .5)
    h = lump * .62 + dome * .35 + grain * .085 + spk * .02 - hair * .05 + (fbm(n, 7, 3, 71) - .5) * .12
    h = (h - h.min()) / (h.max() - h.min()); nx, ny = normal(h, 11.5)
    cav = np.clip(.5 + (h - blur(h, 14)) * 3.0, 0, 1) * .55 + np.clip(.5 + (h - blur(h, 48)) * 2.0, 0, 1) * .45
    dirt = np.clip(.5 + (fbm(n, 6, 5, 81) - .5) * 1.7 - lump * .55 + hair * .55 + (idn - .5) * .28, 0, 1); spark = np.clip(spk * .75 + g * .5 - .25, 0, 1) * np.clip(.35 + lump * 1.2, 0, 1)
    save('salt_n', np.dstack([nx * .5 + .5, ny * .5 + .5, h])); save('salt_d', np.dstack([cav, dirt, spark]))
if 'fine' in WHICH:  # crystals, 0.8 m tile
    n = 512; e, d, i = cells(n, 34, 3, .95); e2, _, j = cells(n, 80, 4, .95); h = np.clip(e * 1.6, 0, .5) * (.4 + i) + np.clip(e2 * 1.5, 0, .4) * (.3 + j) * .5 + fbm(n, 30, 3, 7) * .3
    nx, ny = normal(h, 3.2); save('fine', np.dstack([nx * .5 + .5, ny * .5 + .5, np.clip((h - h.min()) / np.ptp(h), 0, 1)]))
if 'cloud' in WHICH:  # r: high thin cirrus, g: broken low cloud, b: soft wisps
    n = 1024; a, b = fbm(n, 3, 6, 5, .55), fbm(n, 3, 6, 15, .55); iy, ix = np.mgrid[0:n, 0:n]
    def warp(s, k): return s[(iy + (b - .5) * n * k).astype(int) % n, (ix + (a - .5) * n * k).astype(int) % n]
    st = np.repeat(fbm(n, 4, 6, 25, .58)[:, ::1][:, (np.arange(n) // 1) % n][None], 1, 0)[0]; st = np.stack([fbm(n, 4, 7, 25, .6)[:, (np.arange(n) * 1) % n]], 0)[0]
    ci = st[(iy * 5 + (a - .5) * n * .55).astype(int) % n, (ix + (b - .5) * n * .20).astype(int) % n]; ci = blur(ci, 1)
    c = np.clip((ci - .42) * 2.6, 0, 1) * np.clip((fbm(n, 2, 3, 35) - .30) * 2.4, 0, 1); lo = np.clip((warp(fbm(n, 4, 7, 45, .56), .22) - .47) * 3.4, 0, 1); save('cloud', np.dstack([c, lo, warp(fbm(n, 3, 6, 55), .3)]))
if 'puff' in WHICH:  # 2 x 2 dust puffs: r,g slope for lighting, b density
    n = 256; at = np.zeros((n * 2, n * 2, 3), np.float32); y, x = (np.mgrid[0:n, 0:n] + .5) / n * 2 - 1
    for k in range(4):
        q = fbm(n, 4, 6, 100 + k * 9, .6); r = np.hypot(x, y) + (fbm(n, 3, 4, 140 + k * 9) - .5) * .75; dn = np.clip(1.02 - r * 1.12, 0, 1) ** 1.3 * np.clip(q * 2.1 - .35, 0, 1); dn *= np.clip((1 - np.maximum(abs(x), abs(y))) * 7, 0, 1)
        s = blur(dn, 5); gx = np.clip((np.roll(s, 6, 1) - np.roll(s, -6, 1)) * 2.2 + .5, 0, 1); gy = np.clip((np.roll(s, 6, 0) - np.roll(s, -6, 0)) * 2.2 + .5, 0, 1); j, i = divmod(k, 2); at[j * n:(j + 1) * n, i * n:(i + 1) * n] = np.dstack([gx, gy, dn])
    save('puff', at)
if 'wall' in WHICH:  # top half: mud wall with white clay relief and mirrors (4 repeats). bottom left: thatch, bottom right: bare mud and wood
    n = 1024; y, x = (np.mgrid[0:n, 0:n] + .5) / n; img = np.zeros((n, n, 3), np.float32); hh = np.zeros((n, n), np.float32); mir = np.zeros((n, n), np.float32); g = fbm(n, 10, 6, 5, .6); gr = fbm(n, 160, 3, 6)
    up = y > .5; v = (y - .5) * 2; u = x * 4 % 1; mud = np.array([.60, .43, .31]); white = np.array([.86, .80, .72]); img[:] = mud; rel = np.zeros((n, n), bool); fr = lambda a: a - np.floor(a)
    for b in (.10, .16, .66, .72, .955): rel |= abs(v - b) < .009
    rel |= (abs(fr(x * 32) - .5) * .11 + .13 - v > -.006) & (abs(fr(x * 32) - .5) * .11 + .13 - v < .006) & (v > .1) & (v < .16)
    D = abs(u - .5) + abs(v - .41) * 1.05
    for q in (.225, .17, .085): rel |= abs(D - q) < .010
    R = np.hypot(np.minimum(u, 1 - u), v - .41); 
    for q in (.17, .13): rel |= abs(R - q) < .010
    zz = abs(fr(x * 16) - .5) * .20 + .70; rel |= (abs(v - zz - .05) < .009) & (v > .72); 
    pts = [(.5, .41, .034)] + [(.5 + a, .41 + b, .017) for a, b in ((.128, 0), (-.128, 0), (0, .122), (0, -.122), (.064, .061), (-.064, .061), (.064, -.061), (-.064, -.061))] + [(0, .41, .034), (1, .41, .034)] + [(np.cos(t) * .15 % 1, .41 + np.sin(t) * .15, .012) for t in np.arange(8) * np.pi / 4] + [((i + .5) / 4, .91, .018) for i in range(4)] + [((i + .5) / 8, .13, .010) for i in range(8)]
    for a, b, r in pts:
        d = np.hypot(np.minimum(abs(u - a), 1 - abs(u - a)), (v - b)); rel |= (d < r + .012) & (d > r); mir[(d < r) & up] = 1
    paintw = up & (v > .035) & (v < .985); base = np.where((v < .74)[..., None], np.array([.80, .72, .62]), np.array([.66, .47, .34])); img = np.where(paintw[..., None], base, img); img = np.where((up & rel)[..., None], white, img); hh = np.where(up & rel, 1, 0).astype(np.float32); img = np.where((mir > 0)[..., None], np.array([.92, .95, 1.]), img)
    th = ~up & (x < .5); s = fbm(n, 6, 4, 77); straw = noise(n, 256, 8)[(y * 60 + s * 30).astype(int) % n][:, :] if False else np.take_along_axis(np.broadcast_to(np.random.default_rng(4).random(n).astype(np.float32), (n, n)), ((x * n * 1.0 + (s - .5) * 60 + np.sin(y * 40) * 2).astype(int)) % n, 1); straw = straw * .6 + np.take_along_axis(np.broadcast_to(np.random.default_rng(5).random(n).astype(np.float32), (n, n)), ((x * n * .5 + (g - .5) * 50).astype(int)) % n, 1) * .4
    lay = fr(y * 12 + (s - .5) * .8); tc = np.array([.66, .54, .36])[None, None] * (.45 + .75 * straw)[..., None] * (.72 + .4 * lay)[..., None]; img = np.where(th[..., None], tc, img); hh = np.where(th, straw * .8 + lay * .4, hh)
    img = img * (.80 + .42 * g + .10 * (gr - .5))[..., None] * np.where((mir > 0), 1.15, 1)[..., None]; hh = hh + g * .5 + gr * .18; hh = blur(hh, 1); nx, ny = normal(hh, 1.6)
    save('wall', img); save('wall_n', np.dstack([nx * .5 + .5, ny * .5 + .5, mir]))
