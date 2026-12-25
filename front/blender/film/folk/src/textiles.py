# Paints the cloth atlas (red and indigo embroidery with small mirrors) used by trucks, camels,
# people, stall and huts. Run: Blender -b -P textiles.py. Writes assets/tex/cloth.png + cloth_n.png.
# Atlas (0..1, v up): row 0 (v 0-.25) long border band | row 1 (.25-.5) pennants, 8 across
#                     row 2 (.5-.75) quilt patchwork | row 3 (.75-1) left: big medallion, right: stripes
import numpy as np, os, sys, bpy
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lib
N = int(os.environ.get('CLOTH_N', 2048))
rng = np.random.default_rng(7)
RED, DEEP, INDIGO, NIGHT = [np.array(c, float) for c in ((.70, .07, .06), (.42, .03, .05), (.13, .15, .42), (.06, .07, .2))]
CREAM, OCHRE, MIRROR, GREEN = [np.array(c, float) for c in ((.90, .84, .72), (.80, .50, .16), (.93, .96, 1.), (.16, .34, .27))]
img = np.zeros((N, N, 3)); hgt = np.zeros((N, N)); mir = np.zeros((N, N))
yy, xx = np.mgrid[0:N, 0:N]; u = (xx + .5) / N; v = (yy + .5) / N

def paint(mask, col, h=None):
    img[mask] = col
    if h is not None: hgt[mask] = h

def disc(cx, cy, r, sel):  # a stitched-in mirror: cream ring, red stitches, bright glass
    d = np.hypot((u - cx), (v - cy)); a = np.arctan2(v - cy, u - cx)
    paint(sel & (d < r * 1.75), CREAM, .5)
    paint(sel & (d < r * 1.75) & (d > r * 1.15) & (np.sin(a * 14) > .1), OCHRE, .7)
    paint(sel & (d < r), MIRROR, .2); mir[sel & (d < r)] = 1

def fr(x): return x - np.floor(x)

# --- row 0: border band, repeats 8 times across
s = v < .25; t = v / .25
paint(s, DEEP); paint(s & (np.abs(t - .5) < .36), INDIGO)
for e in (.07, .93): paint(s & (np.abs(t - e) < .022), CREAM, .5)
for e in (.135, .865): paint(s & (np.abs(t - e) < .028) & (fr(u * 64) < .55), OCHRE, .5)
x = fr(u * 8) - .5; y = (t - .5) * 1.0
dia = np.abs(x) * 1.0 + np.abs(y) * 1.25
paint(s & (dia < .47), CREAM, .4); paint(s & (dia < .43), RED, .5); paint(s & (dia < .30), OCHRE, .6); paint(s & (dia < .25), NIGHT, .5)
x2 = fr(u * 8 + .5) - .5
for sy in (-.26, .26):
    d2 = np.abs(x2) + np.abs(y - sy) * 1.3; paint(s & (d2 < .15), CREAM, .5); paint(s & (d2 < .10), RED, .6)
for i in range(8): disc((i + .5) / 8, .125, .0115, s)
for i in range(9):
    for sy in (.06, .19): disc(i / 8, sy, .0055, s)
# --- row 1: pennant faces (each cell one flag, point down is cut by the mesh)
s = (v >= .25) & (v < .5); t = (v - .25) / .25; c = np.floor(u * 8); x = fr(u * 8) - .5
base = np.where((c % 2 == 0)[..., None], RED, INDIGO); img[s] = base[s]
alt = np.where((c % 2 == 0)[..., None], INDIGO, RED)
edge = .5 - np.abs(x); m = s & (edge < .07); img[m] = CREAM; hgt[m] = .5
m = s & (edge > .1) & (edge < .15) & (fr(t * 24) < .6); img[m] = OCHRE; hgt[m] = .5
dia = np.abs(x) * 1.5 + np.abs(t - .62) * 1.2; m = s & (dia < .34); img[m] = CREAM; hgt[m] = .5; m = s & (dia < .29); img[m] = alt[m]; hgt[m] = .5
m = s & (t > .93); img[m] = OCHRE; hgt[m] = .5
for i in range(8): disc((i + .5) / 8, .25 + .62 * .25, .010, s); disc((i + .5) / 8, .25 + .30 * .25, .006, s)
# --- row 2: patchwork quilt, 16 x 4 patches
s = (v >= .5) & (v < .75); gx, gy = np.floor(u * 16).astype(int), np.floor((v - .5) * 16).astype(int)
pal = np.array([RED, INDIGO, DEEP, NIGHT, RED, INDIGO, CREAM * .92, OCHRE * .85]); pick = rng.integers(0, 8, (4, 16)); pick2 = rng.integers(0, 4, (4, 16))
img[s] = pal[pick[np.clip(gy, 0, 3), gx]][s]
px, py = fr(u * 16) - .5, fr((v - .5) * 16) - .5; k = pick2[np.clip(gy, 0, 3), gx]
light = np.where((pick[np.clip(gy, 0, 3), gx] >= 6)[..., None], DEEP, CREAM)
m = s & (((k == 0) & (np.abs(np.abs(px) + np.abs(py) - .3) < .045)) | ((k == 1) & (np.abs(fr((px + py) * 4) - .5) < .1)) | ((k == 2) & (np.hypot(px, py) < .24) & (np.hypot(px, py) > .17)) | ((k == 3) & (np.minimum(np.abs(px), np.abs(py)) < .045) & (np.maximum(np.abs(px), np.abs(py)) < .34)))
img[m] = light[m]; hgt[m] = .5
stitch = s & (np.minimum(.5 - np.abs(px), .5 - np.abs(py)) < .05) & (fr((u + v) * 160) < .5); img[stitch] = CREAM; hgt[stitch] = .6
run = s & (np.abs(fr(v * 128) - .5) < .12) & (fr(u * 128) < .5); img[run] = img[run] * .6 + CREAM * .4; hgt[run] = -.35
# --- row 3 left: saddle medallion; right: woven stripes
s = (v >= .75) & (u < .5); x = (u - .25) / .25; y = (v - .875) / .125
paint(s, RED); b = np.maximum(np.abs(x), np.abs(y)); paint(s & (b > .93), DEEP); paint(s & (b > .8) & (b < .9), INDIGO, .3)
paint(s & (np.abs(b - .78) < .015), CREAM, .5); paint(s & (np.abs(b - .915) < .015), CREAM, .5)
m = s & (b > .81) & (b < .89) & (fr(np.where(np.abs(x) > np.abs(y), y, x) * 9) < .5); paint(m, OCHRE, .5)
r = np.hypot(x * 1.0, y); a = np.arctan2(y, x); star = r / (.52 + .10 * np.cos(a * 8))
paint(s & (star < 1), CREAM, .5); paint(s & (star < .93), INDIGO, .4); paint(s & (star < .68), OCHRE, .5); paint(s & (star < .62), RED, .5); paint(s & (star < .36), CREAM, .5); paint(s & (star < .3), NIGHT, .5)
for i in range(8):
    aa = i * np.pi / 4 + np.pi / 8; disc(.25 + .25 * .42 * np.cos(aa), .875 + .125 * .42 * np.sin(aa), .006, s)
disc(.25, .875, .012, s)
for sx in (-.62, .62):
    for sy in (-.62, .62): disc(.25 + .25 * sx, .875 + .125 * sy, .008, s)
s = (v >= .75) & (u >= .5); k = fr((v - .75) * 32); q = np.floor((v - .75) * 32).astype(int) % 8
pal = np.array([RED, NIGHT, RED, CREAM * .9, INDIGO, OCHRE * .9, INDIGO, DEEP]); img[s] = pal[q][s]
m = s & (q == 0) & (np.abs(fr(u * 32) - .5) + np.abs(k - .5) < .3); img[m] = CREAM; hgt[m] = .4
m = s & (q == 4) & (np.abs(fr(u * 32 + .5) - .5) + np.abs(k - .5) < .3); img[m] = OCHRE; hgt[m] = .4

# fading, and every stitch laid as threads: satin stitch runs across its shape, the ground is a plain weave
def noise(f):
    g = rng.random((f, f)); g = np.pad(g, (0, 1), mode='wrap'); X, Y = u * f, v * f; i, j = X.astype(int), Y.astype(int); a, b = X - i, Y - j; a, b = a * a * (3 - 2 * a), b * b * (3 - 2 * b)
    return g[j, i] * (1 - a) * (1 - b) + g[j, i + 1] * a * (1 - b) + g[j + 1, i] * (1 - a) * b + g[j + 1, i + 1] * a * b
f = noise(6) * .5 + noise(17) * .3 + noise(60) * .2; keep = mir < .5; px = N / 1024.
lum = img.mean(-1); way = np.where(lum > .55, .9, np.where(img[..., 2] > img[..., 0], -.7, .25)); way = way + .25 * np.floor(noise(40) * 3)
thread = .5 + .5 * np.sin((xx * np.cos(way) + yy * np.sin(way)) * 2 * np.pi / (4.4 * px)); weave = .5 + .5 * np.sin(xx * np.pi / (1.6 * px)) * np.sin(yy * np.pi / (1.6 * px))
sew = np.clip(hgt, 0, 1) > .15; grain = np.where(sew, thread, weave)
img[keep] *= ((.80 + .24 * grain) * (1 + .22 * (f - .5)))[keep][:, None]
h = np.clip(hgt, 0, 1) * .55 + np.where(sew, .45 * thread, .16 * weave); h = np.where(mir > .5, .10, h); n = np.dstack([h, h, h]) * 2 - 1

def save(name, rgb, a=None):
    im = bpy.data.images.new(name, N, N, alpha=a is not None); im.colorspace_settings.name = 'Non-Color'
    px = np.ones((N, N, 4), np.float32); px[..., :3] = np.clip(rgb, 0, 1)
    if a is not None: px[..., 3] = a
    im.pixels.foreach_set(px.ravel()); im.filepath_raw = os.path.join(lib.HERE, 'build', 'tex', name + '.png'); im.file_format = 'PNG'; im.save()
os.makedirs(os.path.join(lib.HERE, 'build', 'tex'), exist_ok=True)
save('cloth', img)
save('cloth_n', np.dstack([n[..., 0] * .5 + .5, n[..., 1] * .5 + .5, mir]))  # height in rg, mirrors in b
print('cloth done')
