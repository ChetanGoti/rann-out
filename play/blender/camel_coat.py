# Camel, step 2 of 3: the game mesh (half, with UVs) and its coat. About 250,000 locks of hair are laid over the fine sculpt along the way
# the hair grows, then colour, relief and the shade between the locks are baked down to build/tex/camel_d.png and camel_n.png.
# Run: Blender -b -P camel_coat.py -- [mesh] [bake] [size]      (needs build/camel/skin.npz from camel_body.py)
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lib import *
from camel_body import HEAD, EYE, EYE_R, FORE, HIND, NECK, spline
TMP = os.path.join(HERE, 'build', 'camel'); TEX = os.path.join(HERE, 'build', 'tex'); ARG = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
HALF, FAR = 6250, 1330                                        # triangles of half the near and half the far body
S = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1))
CP, SP, HS = math.cos(HEAD['pitch']), math.sin(HEAD['pitch']), HEAD['s']
def hl(p):
    """Head space (cm): x from the poll to the lips, y out, z up."""
    l, h = p[:, 0] - HEAD['o'][0], p[:, 2] - HEAD['o'][1]; return (l * CP - h * SP) / HS, np.abs(p[:, 1]) / HS, (l * SP + h * CP) / HS
def ear_t(p):
    x, y, z = hl(p); a, b = np.array([2.6, 4.8, 3.4]), np.array([-1.0, 9.1, 7.5]); d = b - a; q = np.stack([x, y, z], 1) - a; t = q @ d / (d @ d); return t, np.linalg.norm(q - np.clip(t, 0, 1.1)[:, None] * d, axis=1)
def eye_d(p): x, y, z = hl(p); return np.sqrt((x - EYE[0]) ** 2 + (y - EYE[1]) ** 2 + (z - EYE[2]) ** 2)
def near(pts, p, ax=(0, 1, 2)):
    """Distance to a polyline and the place along it (0..1)."""
    q = np.array(pts, float)[:, list(ax)]; v = p[:, list(ax)]; best = np.full(len(v), 1e9); t0 = np.zeros(len(v)); n = len(q) - 1
    for i in range(n): d = q[i + 1] - q[i]; t = np.clip((v - q[i]) @ d / (d @ d), 0, 1); e = np.linalg.norm(v - q[i] - t[:, None] * d, axis=1); g = e < best; best = np.where(g, e, best); t0 = np.where(g, (i + t) / n, t0)
    return best, t0
def hash3(i, seed): h = (i[..., 0] * 374761393 + i[..., 1] * 668265263 + i[..., 2] * 2147483647 + seed * 1274126177) & 0xFFFFFFFF; h = ((h ^ (h >> 13)) * 1274126177) & 0xFFFFFFFF; return ((h ^ (h >> 16)) & 0xFFFFFF) / 0xFFFFFF
def noise(p, f, seed=0, oct=3):
    out = np.zeros(len(p)); amp = tot = 0; a = 1.0
    for o in range(oct):
        q = p * f * 2 ** o + 37.1; i = np.floor(q).astype(np.int64); u = q - i; u = u * u * (3 - 2 * u); v = 0
        for c in range(8): k = np.array([c & 1, c >> 1 & 1, c >> 2 & 1]); v = v + hash3(i + k, seed + o) * np.prod(np.where(k, u, 1 - u), 1)
        out += a * v; tot += a; a *= .5
    return out / tot * 2 - 1


def load():
    z = np.load(os.path.join(TMP, 'skin.npz')); return z['v'].astype(np.float64), z['f']
def mesh_of(name, v, f):
    me = bpy.data.meshes.new(name); me.from_pydata([(p[1], -p[0], p[2]) for p in v.tolist()], [], [tuple(i for i in q if i >= 0) for q in f.tolist()]); o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o); me.polygons.foreach_set('use_smooth', [True] * len(me.polygons)); return o
def arr(o):
    n = len(o.data.vertices); a = np.empty(n * 3); o.data.vertices.foreach_get('co', a); a = a.reshape(-1, 3); return np.stack([-a[:, 1], a[:, 0], a[:, 2]], 1)
def nrm(o):
    n = len(o.data.vertices); a = np.empty(n * 3); o.data.vertices.foreach_get('normal', a); a = a.reshape(-1, 3); return np.stack([-a[:, 1], a[:, 0], a[:, 2]], 1)


# ---------------------------------------------------------------- the game mesh
def make_low():
    v, f = load(); o = mesh_of('low', v, f)
    bm = bmesh.new(); bm.from_mesh(o.data); bmesh.ops.triangulate(bm, faces=bm.faces)
    fs = list(bm.faces); c = np.array([(-q.calc_center_median().y, q.calc_center_median().x, q.calc_center_median().z) for q in fs]); x, y, z = hl(c); e = eye_d(c)
    gone = [q for q, a, yy in zip(fs, e, y) if a < EYE_R + .16 and yy < EYE[1] + 1.35]                                    # the inside of the socket is never seen
    bmesh.ops.delete(bm, geom=gone, context='FACES'); bmesh.ops.holes_fill(bm, edges=[q for q in bm.edges if q.is_boundary and q.verts[0].co.x > .02 and eye_d(np.array([[-q.verts[0].co.y, q.verts[0].co.x, q.verts[0].co.z]]))[0] > 5], sides=30); bm.to_mesh(o.data); bm.free()
    p = arr(o); x, y, z = hl(p); hd = (x > -4) & (p[:, 2] > 2.2); keep = np.full(len(p), .12)
    keep = np.where(hd, .40 + .22 * S(8, 20, x), keep); keep = np.where(hd & (ear_t(p)[1] < 4) & (ear_t(p)[0] > .1), .9, keep); keep = np.where(hd & (eye_d(p) < 5.2), .95, keep); keep = np.where(hd & (x > 37), .92, keep); keep = np.where((p[:, 2] < .14), .36, keep); keep = np.where((np.abs(p[:, 2] - .63) < .13) | ((np.abs(p[:, 2] - 1.0) < .14) & (p[:, 1] > .09)), .22, keep)
    g = o.vertex_groups.new(name='keep'); q = np.round(keep, 2)
    for k in np.unique(q): g.add(np.nonzero(q == k)[0].tolist(), float(1 - k), 'REPLACE')
    n0 = tris(o); mod(o, 'DECIMATE', ratio=HALF / n0, vertex_group='keep', vertex_group_factor=float(os.environ.get('VGF', 1.0)), use_collapse_triangulate=True); o.vertex_groups.clear()
    bm = bmesh.new(); bm.from_mesh(o.data)
    for a in bm.verts:
        if a.co.x < .0035 and a.is_boundary: a.co.x = 0
    bmesh.ops.dissolve_degenerate(bm, edges=bm.edges, dist=1e-4); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(o.data); bm.free(); p = arr(o); print('LOW', tris(o), 'head', int((p[:, 2] > 2.2).sum()), 'of', len(p))
    return o


def seams(o):
    me = o.data; bm = bmesh.new(); bm.from_mesh(me); bm.faces.ensure_lookup_table(); fs = bm.faces
    c = np.array([(-q.calc_center_median().y, q.calc_center_median().x, q.calc_center_median().z) for q in fs]); n = np.array([(-q.normal.y, q.normal.x, q.normal.z) for q in fs]); l, w, h = c.T
    lab = np.zeros(len(c), int); t, d = ear_t(c); et, tt = near([(-.96, 0, 1.60), (-1.05, 0, 1.52), (-1.085, 0, 1.38), (-1.09, 0, 1.05)], c)
    lab[(l > .2) & (l < .9) & (h < 1.03) & (w > .105)] = 1; lab[(l < -.3) & (l > -1.0) & (h < 1.17) & (w > .06)] = 2; lab[(et < .06) & (tt > .28)] = 3; lab[(l > .84) & (lab == 0)] = 10; lab[h > 2.20] = 4; ear = (t > .22) & (d < 4) & (h > 2.3)
    x, y, z = hl(c); lab[ear & (n[:, 0] * CP - n[:, 2] * SP > .12)] = 5; lab[ear & (lab != 5)] = 6; lab[(h < .03) & (n[:, 2] < -.55) & (l > 0)] = 7; lab[(h < .03) & (n[:, 2] < -.55) & (l < 0)] = 8
    ang = np.zeros(len(c))
    for k, pts in ((1, FORE), (2, HIND)):
        a = np.array(pts); s = np.argsort(a[:, 2]); cl, cw = np.interp(h, a[s, 2], a[s, 0]), np.interp(h, a[s, 2], a[s, 1]); ang = np.where(lab == k, (np.arctan2(w - cw, l - cl) - math.radians(-128)) % (2 * pi), ang)
    for e in bm.edges:
        if len(e.link_faces) == 2: a, b = e.link_faces[0].index, e.link_faces[1].index; e.seam = bool(lab[a] != lab[b] or (lab[a] in (1, 2) and abs(ang[a] - ang[b]) > pi))
    bm.to_mesh(me); bm.free(); return lab


def uvs(o, lab):
    # a flat strip beside the camel takes the hair used for the loose tufts
    k = grid('patch', lambda u, v: P(3 + u * .36, v * .17, 0), lin(0, 1, 7), lin(0, 1, 5), flip=True); n0 = len(o.data.polygons); mod(k, 'TRIANGULATE'); k.data.polygons.foreach_set('use_smooth', [True] * len(k.data.polygons))
    o.data.uv_layers.new(name='UVMap'); k.data.uv_layers[0].name = 'UVMap'; k.data.uv_layers.active_index = 0; o = join([o, k], 'low'); lab = np.concatenate([lab, np.full(len(o.data.polygons) - n0, 9)])
    bpy.context.view_layer.objects.active = o; bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.uv.select_all(action='SELECT'); bpy.ops.uv.unwrap(method='ANGLE_BASED', fill_holes=True, margin=.001); bpy.ops.uv.average_islands_scale(); bpy.ops.object.mode_set(mode='OBJECT')
    u = np.empty(len(o.data.loops) * 2); o.data.uv_layers[0].data.foreach_get('uv', u); u = u.reshape(-1, 2); ll = np.repeat(lab, 3)
    if True:  # the strip lies straight, so tufts can use it as a rectangle
        m = ll == 9; vi = np.empty(len(o.data.loops), int); o.data.loops.foreach_get('vertex_index', vi); p = arr(o)[vi[m]]; tr = u.reshape(-1, 3, 2); area = np.abs(area2(tr)).sum() * .5; pv = arr(o)[vi].reshape(-1, 3, 3); real = np.linalg.norm(np.cross(pv[:, 1] - pv[:, 0], pv[:, 2] - pv[:, 0]), axis=1).sum() * .5; s = math.sqrt(area / real); u[m] = np.stack([p[:, 0] * s, p[:, 1] * s], 1)
    for k, s in ((4, 1.75), (5, 1.7), (6, 1.4), (7, .45), (8, .45), (1, 1.08), (2, 1.02), (3, 1.0), (9, 1.25)):
        m = ll == k
        if m.any(): u[m] = u[m] * s
    o.data.uv_layers[0].data.foreach_set('uv', u.ravel()); bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.uv.select_all(action='SELECT'); bpy.ops.uv.pack_islands(rotate=True, rotate_method='ANY', scale=True, margin_method='FRACTION', margin=.0045, shape_method='CONCAVE'); bpy.ops.object.mode_set(mode='OBJECT')
    o.data.uv_layers[0].data.foreach_get('uv', u_ := np.empty(len(o.data.loops) * 2)); u = u_.reshape(-1, 2); tr = u.reshape(-1, 3, 2); print('UV used', round(float(np.abs(area2(tr)).sum() * .5), 3)); return o, lab


def save(o, lab, name):
    vi = np.empty(len(o.data.loops), np.int32); o.data.loops.foreach_get('vertex_index', vi); u = np.empty(len(vi) * 2); o.data.uv_layers[0].data.foreach_get('uv', u); np.savez(os.path.join(TMP, name), v=arr(o), f=vi.reshape(-1, 3), uv=u.reshape(-1, 3, 2), lab=lab); print('SAVED', name, len(vi) // 3)


def open_low(name='low.npz'):
    z = np.load(os.path.join(TMP, name)); o = mesh_of('low', z['v'], z['f']); o.data.uv_layers.new(name='UVMap').data.foreach_set('uv', z['uv'].ravel()); return o, z['lab']


# ---------------------------------------------------------------- the coat: which way, how long, what colour
def coat(p, n):
    """For points on the skin: direction of growth, length (m), bare (0..1), colour (sRGB)."""
    l, w, h = p.T; w = np.abs(w); x, y, z = hl(p); hd = S(2.16, 2.26, h) * (l > 1.2); nk, nt = near([(a, 0, b) for a, b in NECK], p, (0, 2)); isneck = S(.70, .92, l) * (1 - S(2.24, 2.40, h) * (l > 1.2)); leg = np.where(l > -.1, S(1.12, .92, h) * S(.08, .12, w), S(1.18, .98, h) * S(.05, .09, w)); tail = S(.055, .035, near([(-1.03, 0, 1.55), (-1.085, 0, 1.38), (-1.09, 0, 1.05)], p)[0]) * (w < .06) * (h < 1.58)
    N1, N2, N3 = noise(p, 5, 1), noise(p, 14, 2), noise(p, 2.3, 3); et, ed = ear_t(p); ear = (et > .12) * (ed < 4) * (h > 2.3); e = eye_d(p)
    # direction
    d = np.stack([-np.ones_like(l) * .85, np.zeros_like(l), -.45 - .5 * S(1.75, 1.4, h)], 1); mixv = lambda a, b, t: a * (1 - t[:, None]) + np.array(b) * t[:, None]
    d = mixv(d, (-.35, 0, -1), S(.25, .45, l) * S(1.9, 1.5, h)); d = mixv(d, (-.15, 0, -1), S(-.45, -.62, l) * S(1.62, 1.42, h)); d = mixv(d, (-.6, .15, .25), S(1.92, 2.08, h) * (np.abs(l + .1) < .5)); d = mixv(d, (-.04, 0, -1), leg)
    q = np.array(NECK); q = np.diff(spline(q, 40), axis=0); q /= np.linalg.norm(q, axis=1)[:, None]; T = q[np.clip((nt * 38).astype(int), 0, 38)]; T = np.stack([-T[:, 0], np.zeros(len(T)), -T[:, 1]], 1) + np.array([0, .10, -.35]) ; d = d * (1 - isneck[:, None]) + T * isneck[:, None]
    H = np.stack([-1.0 - 0 * x, .10 + 0 * x, -.55 * S(2.5, -2.5, z) + .18 * S(3, 5, z)], 1); r = np.stack([x - EYE[0], 0 * x, z - EYE[2]], 1); r /= np.linalg.norm(r, axis=1)[:, None] + 1e-6; H = H + r * (np.exp(-(e / 4.6) ** 2) * 1.6)[:, None]; mz = S(38, 45, x); H = mixv(H, (-.6, .2, -.9), mz * S(1, -3, z))
    H = np.stack([H[:, 0] * CP + H[:, 2] * SP, H[:, 1], -H[:, 0] * SP + H[:, 2] * CP], 1); d = d * (1 - hd[:, None]) + H * hd[:, None]; d = mixv(d, (-.35, .62, .75), ear * 1.0); d = mixv(d, (0, 0, -1), tail)
    ax = noise(p, 7, 11, 2) * .55 + noise(p, 22, 12, 2) * .45; d = d + np.cross(n, d) * ax[:, None]; d = d - n * (d * n).sum(1)[:, None]; d /= np.linalg.norm(d, axis=1)[:, None] + 1e-9
    # length
    L = np.full(len(l), .030) + .010 * N1; L = L + .020 * S(.15, .40, l) * S(1.45, 1.75, h) * S(.95, .7, l); hump = S(1.90, 2.08, h) * S(.42, .22, np.abs(l + .11)); L = L + .036 * hump
    under = isneck * S(.02, .10, (np.array(NECK)[:, 1].min() * 0 + (l - np.interp(nt, np.linspace(0, 1, 7), np.array(NECK)[:, 0])) * .8 - (h - np.interp(nt, np.linspace(0, 1, 7), np.array(NECK)[:, 1])) * .8)); over = isneck * S(.03, .09, -(l - np.interp(nt, np.linspace(0, 1, 7), np.array(NECK)[:, 0])) + (h - np.interp(nt, np.linspace(0, 1, 7), np.array(NECK)[:, 1])) * .6)
    L = L + isneck * .004 + under * .045 + over * .026; tuft = np.exp(-(((l - .43) / .13) ** 2 + ((h - 1.10) / .17) ** 2)) * (w > .12); L = L + tuft * .026; L = L * (1 - leg * .55); L = L * (1 - .72 * S(.78, .62, h)); L = np.where(h < .16, .009, L); belly = S(1.30, 1.10, h) * (1 - leg) * (np.abs(l) < .6); L = L * (1 - .3 * belly)
    crown = hd * S(8, 4, x) * S(2.5, 5, z) * (y < 5); jaw = hd * S(17, 8, x) * S(-3, -8, z); HL = .0075 + .006 * S(26, 12, x) + .028 * crown + .012 * jaw - .0025 * S(36, 42, x); L = L * (1 - hd) + HL * hd; L = np.where(ear, .013, L); L = np.where(e < 3.9, .0045, L); L = L * (1 - tail) + tail * (.030 + .07 * S(1.25, 1.1, h)); L = L * (1 + .18 * N2)
    # bare hide: chest pad, knees, stifle and elbow pads, lips, nostril and lid edges, soles
    b = np.exp(-(((l - .57) / .11) ** 2 + (w / .085) ** 2 + ((h - 1.0) / .045) ** 2) * 1.0) * 1.25; b = np.maximum(b, 1.35 * np.exp(-(((l - .570) / .030) ** 2 + ((w - .17) / .045) ** 2 + ((h - .600) / .055) ** 2))); b = np.maximum(b, 1.1 * np.exp(-(((l + .515) / .035) ** 2 + ((w - .178) / .045) ** 2 + ((h - 1.045) / .05) ** 2)))
    b = np.maximum(b, .9 * np.exp(-(((l + .845) / .05) ** 2 + ((w - .165) / .05) ** 2 + ((h - .56) / .06) ** 2)) * (l < -.84)); b = np.maximum(b, S(.045, .018, h)); lid = S(3.55, 3.05, e) * (y > EYE[1] + .4) * (hd > .5); b = np.maximum(b, lid)
    ns = near([(40.7, 4.1, -1.15), (42.4, 4.3, -1.55), (44.3, 3.9, -2.45), (46.0, 2.8, -3.6)], np.stack([x, y, z], 1))[0]; lipz = np.interp(x, [28.5, 31.5, 36, 41, 45, 50], [-6.3, -7.15, -7.95, -8.35, -8.55, -8.9]); lip = S(.80, .30, np.abs(z - lipz)) * S(29, 38, x); b = np.maximum(b, np.maximum(S(.90, .40, ns), lip) * hd); b = np.maximum(b, hd * S(46.6, 48.6, x) * S(1.3, .3, y) * .8); b = np.clip(b + .18 * N2 * (b > .1), 0, 1)
    # colour
    C = np.outer(np.ones(len(l)), (.735, .590, .430)); mix = lambda a, col, t: a * (1 - np.clip(t, 0, 1)[:, None]) + np.array(col) * np.clip(t, 0, 1)[:, None]
    C = mix(C, (.675, .505, .335), S(1.45, 1.85, h) * (1 - hd) * .75); C = mix(C, (.40, .275, .175), hump * (.72 + .3 * N1)); C = mix(C, (.845, .740, .585), S(1.40, 1.12, h) * S(.62, .30, l) * S(-.75, -.45, l) * (1 - leg) * .8); C = mix(C, (.82, .715, .565), S(1.30, 1.05, h) * (np.abs(l) < 1) * S(.15, -.7, n[:, 1]) * S(.50, .85, h) * .65)
    nf = .55 + .45 * S(2.30, 1.95, h); C = mix(C, (.415, .285, .185), under * nf * (.62 + .3 * N2)); C = mix(C, (.49, .345, .225), over * nf * (.52 + .3 * N2)); C = mix(C, (.50, .345, .215), tuft * (.62 + .4 * N1)); C = mix(C, (.55, .405, .275), leg * S(.86, .62, h) * .72); C = mix(C, (.47, .345, .24), S(.30, .10, h) * .55)
    C = mix(C, (.695, .55, .40), hd * .6); C = mix(C, (.49, .375, .285), hd * S(35, 43.5, x) * .82); C = mix(C, (.43, .295, .185), crown * .85); C = mix(C, (.84, .735, .59), hd * S(-5, -9, z) * S(40, 30, x) * S(4, 14, x) * .40); C = mix(C, (.86, .76, .61), hd * np.exp(-((e - 5.0) / 1.5) ** 2) * S(3.0, .5, z) * .45); C = mix(C, (.205, .145, .10), hd * S(4.0, 3.1, e) * .85)
    fr = (n[:, 0] * CP - n[:, 2] * SP) > .1; C = mix(C, (.80, .69, .54), ear * fr * .8); C = mix(C, (.46, .32, .21), ear * ~fr * .55); C = mix(C, (.24, .155, .095), tail * S(1.34, 1.12, h) * .9)
    skin = np.outer(np.ones(len(l)), (.40, .325, .265)); skin = mix(skin, (.235, .180, .150), hd * .72 * S(30, 36, x)); skin = mix(skin, (.11, .075, .055), lid); C = mix(C, 0, np.zeros(len(l))); C = C * (1 - b[:, None]) + skin * b[:, None]
    C = C * (1 + .11 * N3 + .10 * N1 + .07 * N2)[:, None]; dust = S(.75, .05, h) * S(-.15, .5, noise(p, 6, 21)) * .5 + S(.10, .02, h) * .35; C = mix(C, (.79, .725, .645), dust + .10 * S(.3, .9, n[:, 2]) * (1 - hd)); return d, np.clip(L, .004, .13), b, np.clip(C, .02, 1)


def area2(t): a, b = t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]; return a[:, 0] * b[:, 1] - a[:, 1] * b[:, 0]
def lin_rgb(c): return np.where(c <= .04045, c / 12.92, ((np.maximum(c, 0) + .055) / 1.055) ** 2.4)
def node_mat(name, lock):
    """Bake shader: emission carries colour, the bump goes into the normal pass."""
    m = bpy.data.materials.new(name); m.use_nodes = True; t = m.node_tree; N = t.nodes; Lk = t.links.new; N.clear(); out = N.new('ShaderNodeOutputMaterial'); mx = N.new('ShaderNodeMixShader'); mx.inputs[0].default_value = .5; em = N.new('ShaderNodeEmission'); df = N.new('ShaderNodeBsdfDiffuse'); add = N.new('ShaderNodeAddShader'); Lk(em.outputs[0], add.inputs[0]); Lk(df.outputs[0], add.inputs[1]); Lk(add.outputs[0], out.inputs[0])
    col = N.new('ShaderNodeAttribute'); col.attribute_name = 'Col'; bump = N.new('ShaderNodeBump'); Lk(bump.outputs[0], df.inputs['Normal'])
    if lock:
        st = N.new('ShaderNodeAttribute'); st.attribute_name = 'Strand'; mp = N.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (3.4, .9, 1); Lk(st.outputs['Vector'], mp.inputs['Vector']); nz = N.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 1; nz.inputs['Detail'].default_value = 3; Lk(mp.outputs[0], nz.inputs['Vector']); r = N.new('ShaderNodeMapRange'); r.inputs['From Min'].default_value = .28; r.inputs['From Max'].default_value = .72; r.inputs['To Min'].default_value = .70; r.inputs['To Max'].default_value = 1.26; Lk(nz.outputs[0], r.inputs[0]); v = N.new('ShaderNodeVectorMath'); v.operation = 'SCALE'; Lk(col.outputs['Color'], v.inputs[0]); Lk(r.outputs[0], v.inputs['Scale']); Lk(v.outputs[0], em.inputs[0]); Lk(nz.outputs[0], bump.inputs['Height']); bump.inputs['Strength'].default_value = .55; bump.inputs['Distance'].default_value = .0014
    else:
        tc = N.new('ShaderNodeNewGeometry'); a = N.new('ShaderNodeTexVoronoi'); a.feature = 'DISTANCE_TO_EDGE'; a.inputs['Scale'].default_value = 210; Lk(tc.outputs['Position'], a.inputs['Vector']); nz = N.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 120; nz.inputs['Detail'].default_value = 5; Lk(tc.outputs['Position'], nz.inputs['Vector']); r = N.new('ShaderNodeMapRange'); r.inputs['From Max'].default_value = .16; r.inputs['To Min'].default_value = .62; r.inputs['To Max'].default_value = 1.06; Lk(a.outputs[0], r.inputs[0]); ml = N.new('ShaderNodeMath'); ml.operation = 'MULTIPLY'; Lk(r.outputs[0], ml.inputs[0]); r2 = N.new('ShaderNodeMapRange'); r2.inputs['To Min'].default_value = .7; r2.inputs['To Max'].default_value = 1.3; Lk(nz.outputs[0], r2.inputs[0]); Lk(r2.outputs[0], ml.inputs[1]); v = N.new('ShaderNodeVectorMath'); v.operation = 'SCALE'; Lk(col.outputs['Color'], v.inputs[0]); Lk(ml.outputs[0], v.inputs['Scale']); Lk(v.outputs[0], em.inputs[0]); Lk(ml.outputs[0], bump.inputs['Height']); bump.inputs['Strength'].default_value = .8; bump.inputs['Distance'].default_value = .0011
    return m


def fast(name, v, f, m, attrs):
    """A big mesh straight from arrays (v in l, w, h; quads)."""
    me = bpy.data.meshes.new(name); me.vertices.add(len(v)); me.vertices.foreach_set('co', np.stack([v[:, 1], -v[:, 0], v[:, 2]], 1).astype(np.float32).ravel()); me.loops.add(f.size); me.loops.foreach_set('vertex_index', f.astype(np.int32).ravel()); me.polygons.add(len(f)); me.polygons.foreach_set('loop_start', np.arange(0, f.size, 4, dtype=np.int32)); me.update(calc_edges=True); me.polygons.foreach_set('use_smooth', np.ones(len(f), bool))
    for k, a in attrs.items(): me.attributes.new(k, 'FLOAT_VECTOR', 'POINT').data.foreach_set('vector', a.astype(np.float32).ravel())
    o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o); me.materials.append(m); return o


def locks(v, tri, vn, seed=5, extra=1.0, fn=coat):
    """Scatter tapered, ribbed locks over the triangles; density follows the size of the lock."""
    r = np.random.default_rng(seed); a, b, c = v[tri[:, 0]], v[tri[:, 1]], v[tri[:, 2]]; ar = np.linalg.norm(np.cross(b - a, c - a), axis=1) * .5; ctr = (a + b + c) / 3; nn = vn[tri].mean(1); _, L, bare, _ = fn(ctr, nn); wd = .0025 + .046 * L; dens = 3.4 * extra * (1 + .35 * S(.02, .010, L)) / (.55 * L * wd) * (1 - np.clip(bare * 1.15, 0, 1)) ** 1.5
    k = r.poisson(ar * dens); i = np.repeat(np.arange(len(tri)), k); u1, u2 = r.random(len(i)), r.random(len(i)); g = u1 + u2 > 1; u1, u2 = np.where(g, 1 - u1, u1), np.where(g, 1 - u2, u2); p = a[i] + (b[i] - a[i]) * u1[:, None] + (c[i] - a[i]) * u2[:, None]; n = vn[tri[i, 0]] * (1 - u1 - u2)[:, None] + vn[tri[i, 1]] * u1[:, None] + vn[tri[i, 2]] * u2[:, None]; n /= np.linalg.norm(n, axis=1)[:, None]
    d, L, bare, C = fn(p, n); m = len(p); L = L * (.62 + .76 * r.random(m)) * (1 - .6 * bare); wd = (.0025 + .046 * L) * (.7 + .7 * r.random(m)); s = np.cross(n, d); tw = (r.random(m) - .5) * .55; d = d + s * tw[:, None]; d /= np.linalg.norm(d, axis=1)[:, None]; s = np.cross(n, d); lift = (.10 + .13 * r.random(m)); bend = (r.random(m) - .5) * .30
    V, A = [], []; rows = ((0, .55), (.34, 1.0), (.70, .72), (1.0, .06)); id_ = r.random(m) * 40; val = 1 + (r.random(m) - .5) * .34; warm = (r.random(m) - .5) * .07
    for t, q in rows:
        cen = p + d * (L * t)[:, None] + n * (.0004 * t - .0003 + L * lift * t ** .75)[:, None] + s * (L * bend * t * t)[:, None]
        for u in (-1, 0, 1): V.append(cen + s * (wd * .5 * q * u)[:, None] + n * ((0 if u else .32) * wd * q)[:, None]); A.append(np.stack([(u + 1) * .5 + id_, np.full(m, t * 1.0) + id_ * 1.7, id_], 1))
    V = np.stack(V, 1).reshape(-1, 3); A = np.stack(A, 1).reshape(-1, 3); tone = np.array([.62, .92, 1.08, 1.16])[None, :, None] * val[:, None, None]; col = lin_rgb(C)[:, None, :] * tone * np.stack([1 + warm, np.ones(m), 1 - warm], 1)[:, None, :]; col = np.repeat(col, 3, axis=1).reshape(-1, 3)
    q = np.array([(j * 3 + k, j * 3 + k + 3, j * 3 + k + 4, j * 3 + k + 1) for j in range(3) for k in range(2)]); F = (np.arange(m)[:, None, None] * 12 + q[None]).reshape(-1, 4); print('LOCKS', m, 'quads', len(F)); return V, F, {'Col': col, 'Strand': A}


def bake(size):
    import time; T0 = time.time(); v, f = load(); tri = np.concatenate([f[:, :3], f[f[:, 3] >= 0][:, [0, 2, 3]]]); hi = mesh_of('hi', v, f); vn = nrm(hi); low, lab = open_low()
    _, _, bare, C = coat(v, vn); me = hi.data; me.attributes.new('Col', 'FLOAT_VECTOR', 'POINT').data.foreach_set('vector', (lin_rgb(C) * (.74 + .26 * bare)[:, None]).astype(np.float32).ravel()); me.materials.append(node_mat('skin', False)); hm = node_mat('hair', True)
    V, F, A = locks(v, tri, vn); src = [hi, fast('locks', V, F, hm, A)]
    # the strip for loose tufts: long pale hair, all one way (root at u = 0)
    g = np.array([(3 + .36 * i / 40, .17 * j / 20, 0) for i in range(41) for j in range(21)]); gt = np.array([(i * 21 + j, i * 21 + 21 + j, i * 21 + 22 + j) for i in range(40) for j in range(20)] + [(i * 21 + j, i * 21 + 22 + j, i * 21 + 1 + j) for i in range(40) for j in range(20)]); up = np.tile([0, 0, 1.0], (len(g), 1))
    def strip(p, n): m = len(p); d = np.stack([np.ones(m), noise(p, 9, 4) * .16, np.zeros(m)], 1); return d / np.linalg.norm(d, axis=1)[:, None], np.full(m, .075), np.zeros(m), np.outer(1 + .12 * noise(p, 18, 6), (.80, .66, .49))
    V, F, A = locks(g, gt, up, 9, 2.2, strip); src.append(fast('strip', V, F, hm, A)); q = fast('stripbase', g, np.array([(i * 21 + j, i * 21 + 21 + j, i * 21 + 22 + j, i * 21 + 1 + j) for i in range(40) for j in range(20)]), hm, {'Col': np.tile(lin_rgb(np.array([.45, .34, .24])), (len(g), 1)), 'Strand': g * 60}); src.append(q)
    # cage: close in the folds of the face, wider over the shaggy parts
    p, n = arr(low), nrm(low); _, L, bare, _ = coat(p, n); e = .010 + L * .42; x, y, z = hl(p); hd = p[:, 2] > 2.2; e = np.where(hd, .0065 + L * .30, e); e = np.where(hd & (eye_d(p) < 4), .0030, e); e = np.where(hd & (x > 27) & (np.abs(z - np.interp(x, [28.5, 36, 45, 50], [-6.3, -7.95, -8.55, -8.9])) < 1.3), .0030, e); e = np.where(p[:, 0] > 2.5, .035, e); e[(lab_v := np.zeros(len(p), bool))] = 0
    cage = low.copy(); cage.data = low.data.copy(); bpy.context.scene.collection.objects.link(cage); c = p + n * e[:, None]; cage.data.vertices.foreach_set('co', np.stack([c[:, 1], -c[:, 0], c[:, 2]], 1).astype(np.float32).ravel()); cage.hide_render = True
    bpy.context.view_layer.update(); sc = bpy.context.scene; use_cycles(1); sc.cycles.use_denoising = False; sc.world = sc.world or bpy.data.worlds.new('w'); m = mat('low', (.5, .5, .5)); low.data.materials.append(m); low.data.uv_layers.active_index = 0; out = {}
    for kind, spp in (('EMIT', 16), ('NORMAL', 16), ('AO', 40)):
        im = bpy.data.images.new(kind, size, size, float_buffer=True, alpha=True, is_data=True); im.colorspace_settings.name = 'Non-Color'; nd = m.node_tree.nodes.new('ShaderNodeTexImage'); nd.image = im; m.node_tree.nodes.active = nd
        for o in bpy.context.view_layer.objects: o.select_set(o in src or o == low)
        bpy.context.view_layer.objects.active = low; sc.cycles.samples = spp; sc.world.light_settings.distance = .035; bk = sc.render.bake; bk.use_selected_to_active = True; bk.use_cage = True; bk.cage_object = cage; bk.max_ray_distance = 0; bk.margin = 12; bk.margin_type = 'EXTEND'; bk.normal_space = 'TANGENT'
        bpy.ops.object.bake(type=kind); a = np.empty(size * size * 4, np.float32); im.pixels.foreach_get(a); out[kind] = a.reshape(size, size, 4); print('BAKED', kind, round(time.time() - T0, 1), 's')
    np.savez(os.path.join(TMP, 'bake.npz'), c=out['EMIT'][..., :3].astype(np.float16), n=out['NORMAL'][..., :3].astype(np.float16), a=out['AO'][..., 0].astype(np.float16)); finish(size)


def finish(size):
    """Fold the shade between the locks into the colour and write the two pictures."""
    z = np.load(os.path.join(TMP, 'bake.npz')); c, n, a = z['c'].astype(np.float32), z['n'].astype(np.float32), z['a'].astype(np.float32); ao = np.clip(a, 0, 1)[..., None]; c = c * (.30 + .70 * ao ** .85) * np.array([1.06, 1.0, .95]) ** (1 - ao); s = np.where(c <= .0031308, c * 12.92, 1.055 * np.maximum(c, 1e-6) ** (1 / 2.4) - .055)
    for k, q in (('camel_d', np.clip(s, 0, 1)), ('camel_n', np.clip(n, 0, 1))):
        im = bpy.data.images.new(k, size, size, alpha=False, is_data=True); im.colorspace_settings.name = 'Non-Color'; im.pixels.foreach_set(np.dstack([q, np.ones((size, size), np.float32)]).astype(np.float32).ravel()); im.filepath_raw = os.path.join(TEX, k + '.png'); im.file_format = 'PNG'; im.save(); print('TEX', k, os.path.getsize(im.filepath_raw))


if __name__ == '__main__':
    reset(); size = next((int(a) for a in ARG if a.isdigit()), 2048)
    if 'mesh' in ARG or not ARG:
        o = make_low(); lab = seams(o); o, lab = uvs(o, lab); save(o, lab, 'low.npz')
        g = dup(o, 'far'); bm = bmesh.new(); bm.from_mesh(g.data); bmesh.ops.delete(bm, geom=[f for f in bm.faces if -f.calc_center_median().y > 2.5], context='FACES'); bm.to_mesh(g.data); bm.free(); mod(g, 'DECIMATE', ratio=FAR / tris(g)); b = bmesh.new(); b.from_mesh(g.data); bmesh.ops.triangulate(b, faces=b.faces)
        for q in b.verts: q.co.x = 0 if q.co.x < .006 and q.is_boundary else q.co.x
        b.to_mesh(g.data); b.free(); save(g, np.zeros(tris(g)), 'far.npz')
    if 'bake' in ARG or not ARG: reset(); MATS.clear(); bake(size)
    if 'finish' in ARG: finish(size)
