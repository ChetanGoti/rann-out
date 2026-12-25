# Shared pieces for the village houses: where each thing sits in the hut atlas, and mud, timber, rope, pots and cloth
# that already know their place in it. Points are (l forward, w sideways, h up) in metres, atlas places are pixels.
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from sdf import *
TEXD = os.path.join(HERE, 'build', 'tex'); PARTS = os.path.join(HERE, 'build', 'parts'); N = 2048.; A = np.array
RAWR, CLAY, BRASS, STRAW, WOODV, PLANK, WEAVE = (0, 1344, 1024, 1792), (1920, 1344, 2048, 1504), (1920, 1504, 2048, 1600), (1920, 1600, 2048, 1792), (1248, 1344, 1360, 1792), (1696, 1568, 1920, 1792), (1696, 1344, 1920, 1568)
DOOR_N, DOOR_P, SHUT_N, SHUT_P, PEACOCK, SUN = (1024, 1344, 1136, 1792), (1136, 1344, 1248, 1792), (1360, 1344, 1472, 1568), (1360, 1568, 1472, 1792), (1472, 1344, 1696, 1568), (1472, 1568, 1696, 1792)
B_RED, B_WHITE, ROPE, FLAGS = 1792, 1888, 1984, 2016
LIME, MUD, GERU, EARTH, DARK = (.84, .79, .71), (.60, .45, .33), (.56, .31, .21), (.46, .34, .25), (.16, .11, .08)
s2l = lambda c: np.where(A(c, float) <= .04045, A(c, float) / 12.92, ((A(c, float) + .055) / 1.055) ** 2.4)
rnd = np.random.default_rng(12)
def materials():
    for n in ('hutwall', 'hutthatch'):
        m = mat(n, (1, 1, 1), .92, image=os.path.join(TEXD, 'hut.png')); nt = m.node_tree; b = next(x for x in nt.nodes if x.type == 'BSDF_PRINCIPLED'); t = next(x for x in nt.nodes if x.type == 'TEX_IMAGE'); va = nt.nodes.new('ShaderNodeAttribute'); va.attribute_name = 'Tint'; mu = nt.nodes.new('ShaderNodeVectorMath'); mu.operation = 'MULTIPLY'; nt.links.new(t.outputs[0], mu.inputs[0]); nt.links.new(va.outputs['Color'], mu.inputs[1]); nt.links.new(mu.outputs[0], b.inputs['Base Color'])
        tn = nt.nodes.new('ShaderNodeTexImage'); tn.image = bpy.data.images.load(os.path.join(TEXD, 'hut_n.png')); tn.image.colorspace_settings.name = 'Non-Color'; se, co, nm = nt.nodes.new('ShaderNodeSeparateColor'), nt.nodes.new('ShaderNodeCombineColor'), nt.nodes.new('ShaderNodeNormalMap'); co.inputs[2].default_value = 1; nt.links.new(tn.outputs[0], se.inputs[0]); nt.links.new(se.outputs[0], co.inputs[0]); nt.links.new(se.outputs[1], co.inputs[1]); nt.links.new(co.outputs[0], nm.inputs['Color']); nt.links.new(nm.outputs[0], b.inputs['Normal']); gt = nt.nodes.new('ShaderNodeMath'); gt.operation = 'GREATER_THAN'; gt.inputs[1].default_value = .45; nt.links.new(se.outputs[2], gt.inputs[0]); nt.links.new(gt.outputs[0], b.inputs['Metallic']); inv = nt.nodes.new('ShaderNodeMapRange'); inv.inputs['To Min'].default_value = .93; inv.inputs['To Max'].default_value = .2; nt.links.new(gt.outputs[0], inv.inputs['Value']); nt.links.new(inv.outputs[0], b.inputs['Roughness'])
    mat('cloth', (.6, .1, .1), .9, image=os.path.join(TEXD, 'cloth.png'))
# ---- noise that is the same wherever two parts meet
_g = np.random.default_rng(77).random((32, 32, 32))
def nz(p, f):
    p = np.asarray(p, float) * f + 100.37; i = np.floor(p).astype(int); t = p - i; t = t * t * (3 - 2 * t); g = lambda a, b, c: _g[(i[..., 0] + a) % 32, (i[..., 1] + b) % 32, (i[..., 2] + c) % 32]; x, y, z = t[..., 0], t[..., 1], t[..., 2]
    L = lambda a, b, k: a + (b - a) * k; return L(L(L(g(0, 0, 0), g(1, 0, 0), x), L(g(0, 1, 0), g(1, 1, 0), x), y), L(L(g(0, 0, 1), g(1, 0, 1), x), L(g(0, 1, 1), g(1, 1, 1), x), y), z) * 2 - 1
# ---- meshes that carry their atlas place at each corner and a colour at each point
def raw_mesh(name, V, F, UV, m, tint=(1, 1, 1), smooth=True, weld=True):
    """V (n, 3) as l, w, h; F faces; UV one pixel pair per point (split per corner after welding)."""
    V, UV = np.asarray(V, float).reshape(-1, 3), np.asarray(UV, float).reshape(-1, 2); me = bpy.data.meshes.new(name); me.from_pydata(np.stack([V[:, 1], -V[:, 0], V[:, 2]], 1).tolist(), [], [tuple(int(k) for k in f) for f in F]); lay = me.uv_layers.new(name='UVMap'); li = np.empty(len(me.loops), int); me.loops.foreach_get('vertex_index', li); lay.data.foreach_set('uv', (UV[li] / N).astype(np.float32).ravel()); me.materials.append(MATS[m]); o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o); paint(o, tint)
    if weld: bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=2e-4); bm.to_mesh(me); bm.free()
    me.polygons.foreach_set('use_smooth', [bool(smooth)] * len(me.polygons)); return o
def paint(o, c):
    """One sRGB colour, or one per point."""
    n = len(o.data.vertices); c = s2l(np.broadcast_to(np.asarray(c, float), (n, 3))); a = o.data.color_attributes.get('Tint') or o.data.color_attributes.new('Tint', 'FLOAT_COLOR', 'POINT'); a.data.foreach_set('color', np.concatenate([c, np.ones((n, 1))], 1).astype(np.float32).ravel()); return o
def times(o, f):
    """Darken or colour by f(l, w, h) -> (n,) or (n, 3), linear."""
    a = o.data.color_attributes['Tint']; n = len(o.data.vertices); c = np.empty(n * 4, np.float32); a.data.foreach_get('color', c); c = c.reshape(-1, 4); k = np.asarray(f(*lwh(o).T)); c[:, :3] = np.clip(c[:, :3] * (k[:, None] if k.ndim == 1 else k), 0, 1); a.data.foreach_set('color', c.ravel()); return o
def surf(name, Pt, UV, m='hutwall', tint=(1, 1, 1), flip=False, smooth=True):
    Pt = np.asarray(Pt, float); a, b = Pt.shape[:2]; k = np.arange(a * b).reshape(a, b); q = np.stack([k[:-1, :-1], k[1:, :-1], k[1:, 1:], k[:-1, 1:]], -1).reshape(-1, 4); q = q[:, ::-1] if flip else q; return raw_mesh(name, Pt, q, UV, m, tint, smooth)
def place(o, l=0, w=0, h=0, yaw=0, roll=0, pitch=0, s=1):
    """Turn (roll about l, pitch about w, yaw about h) and move."""
    o.data.transform(Matrix.Translation(P(l, w, h)) @ Matrix.Rotation(yaw, 4, 'Z') @ Matrix.Rotation(pitch, 4, 'X') @ Matrix.Rotation(-roll, 4, 'Y') @ Matrix.Scale(s, 4)); return o
def corners(o, fn):
    """Atlas place of every face corner from fn(points lwh (n, 3), face normals lwh) -> pixels."""
    me = o.data; me.update(); n = len(me.loops); li = np.empty(n, int); me.loops.foreach_get('vertex_index', li); p = lwh(o)[li]; nr = np.empty(len(me.polygons) * 3); me.polygons.foreach_get('normal', nr); nr = nr.reshape(-1, 3); ct = np.empty(len(me.polygons), int); me.polygons.foreach_get('loop_total', ct); nr = np.repeat(np.stack([-nr[:, 1], nr[:, 0], nr[:, 2]], 1), ct, 0)
    lay = me.uv_layers.get('UVMap') or me.uv_layers.new(name='UVMap'); lay.data.foreach_set('uv', (np.asarray(fn(p, nr)) / N).astype(np.float32).ravel()); return o
def box_uv(o, R, ppm, tint=(1, 1, 1), up=2, off=None):
    """Lay faces flat on region R at ppm pixels a metre; `up` is the axis that follows the grain. Bigger than the region: squeezed to fit."""
    x0, y0, x1, y1 = R; off = rnd.random(2) if off is None else off; sz = np.ptp(lwh(o), axis=0) + 1e-6; oth = [k for k in range(3) if k != up]; mn = lwh(o).min(0); sv = min(ppm, (y1 - y0 - 4) / sz[up]); per = sz[oth[0]] + sz[oth[1]]; su = min(ppm, (x1 - x0 - 4) / per); fu, fv = (x1 - x0 - 4 - per * su) * off[0], (y1 - y0 - 4 - sz[up] * sv) * off[1]
    def f(p, n):
        ax = np.abs(n).argmax(1); q = p - mn; a = np.where(ax == oth[0], q[:, oth[1]], np.where(ax == oth[1], q[:, oth[0]] + sz[oth[1]], q[:, oth[0]])); b = np.where(ax == up, q[:, oth[1]], q[:, up]); return np.stack([x0 + 2 + fu + a * su, y0 + 2 + fv + b * sv], 1)
    corners(o, f); o.data.materials.clear(); o.data.materials.append(MATS['hutwall']); paint(o, tint); return o
def timber(l, w, h, tint=(1, 1, 1), bev=.008, seg=1, R=WOODV, **k):
    """A block of wood; the grain follows its longest side. l, w, h are (min, max)."""
    o = box('t', l, w, h, None, bev, seg); up = int(np.argmax([l[1] - l[0], w[1] - w[0], h[1] - h[0]])); return box_uv(o, R, 250, A(tint) * rnd.uniform(.86, 1.06), up, **k)
def pole(a, b, r, tint=(1, 1, 1), n=6, bend=.0, taper=.85, k=3, R=WOODV, cap=False, m='hutwall'):
    """A stick from a to b, a little crooked."""
    a, b = A(a, float), A(b, float); d = b - a; L = np.linalg.norm(d); d /= L; u = np.cross(d, (0, 0, 1) if abs(d[2]) < .9 else (1, 0, 0)); u /= np.linalg.norm(u); v = np.cross(d, u); t = np.linspace(0, 1, k + 1); jx, jy = [rnd.normal(0, bend + 1e-9, k + 1) for _ in 'xy']; an = np.arange(n + 1) / n * 2 * pi; c = a + d * (t * L)[:, None] + u * jx[:, None] + v * jy[:, None]; rr = r * (1 - (1 - taper) * t); Pt = c[:, None] + (u * np.cos(an)[:, None] + v * np.sin(an)[:, None])[None] * rr[:, None, None]
    x0, y0, x1, y1 = R; wpx = min(x1 - x0 - 6, 2 * pi * r * 260 + 12); fx = x0 + 3 + rnd.random() * (x1 - x0 - 6 - wpx); Lp = min(y1 - y0 - 6, L * 250); fy = y0 + 3 + rnd.random() * (y1 - y0 - 6 - Lp); UV = np.stack(np.broadcast_arrays(fx + (an / 2 / pi)[None] * wpx, fy + t[:, None] * Lp), -1); o = surf('pole', Pt, UV, m, A(tint) * rnd.uniform(.85, 1.08), flip=True)
    if cap: q = raw_mesh('cap', np.concatenate([Pt[-1, :-1], Pt[-1, :-1].mean(0)[None]]), [(i, (i + 1) % n, n) for i in range(n)], np.tile([[1984, 1420]], (n + 1, 1)), m, A((.62, .50, .36)) * A(tint)); return join([o, q], 'pole')
    return o
def rope(pts, r=.013, n=4, closed=False, tint=(1, 1, 1), m='hutwall', rep=370):
    p = np.asarray(pts, float); p = np.concatenate([p, p[:1]]) if closed else p; d = np.gradient(p, axis=0); d /= np.linalg.norm(d, axis=1)[:, None] + 1e-9; up = np.tile(A([0, 0, 1.]), (len(p), 1)); up[np.abs(d[:, 2]) > .95] = (1, 0, 0); u = np.cross(d, up); u /= np.linalg.norm(u, axis=1)[:, None]; v = np.cross(d, u); an = np.arange(n + 1) / n * 2 * pi; Pt = p[:, None] + (u[:, None] * np.cos(an)[None, :, None] + v[:, None] * np.sin(an)[None, :, None]) * r; s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]) * rep + rnd.random() * 300
    return surf('rope', Pt, np.stack(np.broadcast_arrays(s[:, None], ROPE + 2 + (an / 2 / pi)[None] * 28), -1), m, tint, flip=True)
def spin(prof, n=20, R=CLAY, tint=(1, 1, 1), wob=0., ppm=180, m='hutwall', smooth=True, at=(0, 0, 0)):
    """A pot: profile of (radius, height)."""
    pr = A(prof, float); an = np.arange(n + 1) / n * 2 * pi; j = nz(np.stack([np.cos(an), np.sin(an), an * 0 + pr[0, 1] + rnd.random() * 9], -1), 1.1) * wob; j[-1] = j[0]; r = pr[:, 0][:, None] * (1 + j[None]); Pt = np.stack(np.broadcast_arrays(at[0] + r * np.cos(an), at[1] + r * np.sin(an), at[2] + pr[:, 1][:, None]), -1); x0, y0, x1, y1 = R; s = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(pr, axis=0).T))]); s = s / s[-1] * min(y1 - y0 - 6, s[-1] * ppm); an2 = np.abs((an / pi) % 2 - 1)
    return surf('pot', Pt, np.stack(np.broadcast_arrays(x0 + 3 + an2[None] * (x1 - x0 - 6), y0 + 3 + s[:, None]), -1), m, tint, flip=True, smooth=smooth)
MATKA = [(.001, 0), (.35, .02), (.78, .22), (1, .62), (.93, .98), (.62, 1.28), (.40, 1.40), (.38, 1.48), (.52, 1.58), (.50, 1.61), (.34, 1.52), (.30, 1.30)]
MATKA_S = [(.35, 0), (.92, .32), (1, .68), (.72, 1.2), (.39, 1.42), (.52, 1.6)]
LOTA_S = [(.48, 0), (.90, .42), (.98, .82), (.55, 1.32), (.44, 1.46), (.72, 1.72)]
LOTA = [(.001, 0), (.45, .02), (.50, .08), (.86, .35), (1, .70), (.90, 1.05), (.55, 1.32), (.44, 1.42), (.46, 1.55), (.72, 1.70), (.70, 1.73), (.40, 1.56), (.34, 1.3)]
def pot(l, w, h, r, kind=MATKA, brass=False, tint=(.62, .33, .22), n=14, wob=.02): return spin([(a * r, b * r) for a, b in kind], n, BRASS if brass else CLAY, (1, 1, 1) if brass else A(tint) * rnd.uniform(.85, 1.1), 0 if brass else wob, at=(l, w, h))
def cloth_uv(name, Pt, r, tint=(1, 1, 1), flip=False):
    """A sheet of the embroidered cloth; r is (u0, v0, u1, v1) in the cloth picture."""
    Pt = np.asarray(Pt, float); a, b = Pt.shape[:2]; u, v = np.meshgrid(np.linspace(r[0], r[2], a), np.linspace(r[1], r[3], b), indexing='ij'); return surf(name, Pt, np.stack([u, v], -1) * N, 'cloth', tint, flip)
