# Shared modelling helpers for every Blender script in this folder.
# Model space: l = forward, w = left/right, h = up (metres). Blender: x = w, y = -l, z = h, so the
# exported glTF faces +Z with +Y up, which is what the game expects.
import bpy, bmesh, math, os, sys
import numpy as np
from mathutils import Vector, Matrix

HERE = os.path.dirname(os.path.abspath(__file__))
GAME = os.path.dirname(HERE)
pi = math.pi


def P(l, w, h):
    return Vector((w, -l, h))


def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)


# ---------------------------------------------------------------- materials
MATS = {}


def mat(name, rgb=(0.8, 0.8, 0.8), rough=0.5, metal=0.0, emit=None, alpha=1.0, coat=0.0, image=None, vcol=None):
    """A named material. The game reads the name and builds its own shader for it."""
    if name in MATS:
        return MATS[name]
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
    lin = [c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4 for c in rgb]
    b.inputs['Base Color'].default_value = (*lin, 1)
    b.inputs['Roughness'].default_value = rough
    b.inputs['Metallic'].default_value = metal
    b.inputs['Coat Weight'].default_value = coat
    if emit:
        b.inputs['Emission Color'].default_value = (*emit[:3], 1)
        b.inputs['Emission Strength'].default_value = emit[3]
    if alpha < 1:
        b.inputs['Transmission Weight'].default_value = 1 - alpha
        b.inputs['IOR'].default_value = 1.1
    if image:
        t = m.node_tree.nodes.new('ShaderNodeTexImage')
        t.image = bpy.data.images.load(image)
        m.node_tree.links.new(t.outputs['Color'], b.inputs['Base Color'])
    if vcol:
        t = m.node_tree.nodes.new('ShaderNodeAttribute')
        t.attribute_name = vcol
        m.node_tree.links.new(t.outputs['Color'], b.inputs['Base Color'])
    MATS[name] = m
    return m


# ---------------------------------------------------------------- objects
def obj(name, verts, faces, m=None, uvs=None, smooth=True):
    me = bpy.data.meshes.new(name)
    me.from_pydata([tuple(v) for v in verts], [], faces)
    me.validate()
    o = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(o)
    if m:
        me.materials.append(MATS[m] if isinstance(m, str) else m)
    if uvs is not None:
        lay = me.uv_layers.new(name='UVMap')
        for lp in me.loops:
            lay.data[lp.index].uv = uvs[lp.vertex_index]
    if smooth:
        me.polygons.foreach_set('use_smooth', [True] * len(me.polygons))
    return o


def fix_normals(o):
    bm = bmesh.new()
    bm.from_mesh(o.data)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    if all(e.is_manifold for e in bm.edges) and bm.calc_volume(signed=True) < 0:
        bmesh.ops.reverse_faces(bm, faces=bm.faces)
    bm.to_mesh(o.data)
    bm.free()
    return o


def face_out(o, c, axis=None):
    """Turn an open sheet so it faces away from c (l, w, h); axis 0/1/2 ignores that direction."""
    c, t = P(*c), 0
    for p in o.data.polygons:
        d = p.center - c
        if axis is not None:
            d[(1, 0, 2)[axis]] = 0
        t += p.normal.dot(d) * p.area
    if t < 0:
        o.data.flip_normals()
    return o


def grid(name, fn, us, vs, m=None, uv=True, flip=False):
    """A patch: fn(u, v) -> point. us and vs are the sample lists."""
    verts = [fn(u, v) for u in us for v in vs]
    nu, nv = len(us), len(vs)
    faces = []
    for i in range(nu - 1):
        for j in range(nv - 1):
            a, b, c, d = i * nv + j, i * nv + j + 1, (i + 1) * nv + j + 1, (i + 1) * nv + j
            faces.append((a, d, c, b) if flip else (a, b, c, d))
    uvs = [((u - us[0]) / (us[-1] - us[0]), (v - vs[0]) / (vs[-1] - vs[0])) for u in us for v in vs] if uv else None
    return obj(name, verts, faces, m, uvs)


def lin(a, b, n):
    return [a + (b - a) * i / (n - 1) for i in range(n)]


def loft(name, loops, m=None, cap=True, closed=True):
    """Skin a list of equal-length point loops."""
    n = len(loops[0])
    verts = [p for lp in loops for p in lp]
    faces = []
    for i in range(len(loops) - 1):
        for j in range(n if closed else n - 1):
            k = (j + 1) % n
            faces.append((i * n + j, i * n + k, (i + 1) * n + k, (i + 1) * n + j))
    if cap and closed:
        faces.append(tuple(range(n - 1, -1, -1)))
        faces.append(tuple((len(loops) - 1) * n + j for j in range(n)))
    return fix_normals(obj(name, verts, faces, m))


def lathe(name, prof, axis='w', at=(0, 0, 0), seg=48, m=None, cap=False):
    """Spin a profile of (radius, offset along the axis) round an axis through `at` (l, w, h)."""
    loops = []
    for r, d in prof:
        lp = []
        for i in range(seg):
            a = 2 * pi * i / seg
            c, s = r * math.cos(a), r * math.sin(a)
            if axis == 'w':
                lp.append(P(at[0] + c, at[1] + d, at[2] + s))
            elif axis == 'l':
                lp.append(P(at[0] + d, at[1] + c, at[2] + s))
            else:
                lp.append(P(at[0] + c, at[1] + s, at[2] + d))
        loops.append(lp)
    return loft(name, loops, m, cap=cap)


def box(name, l, w, h, m, bevel=0.012, seg=2, rot=None, at=None):
    """A bevelled block. l, w, h are (min, max) pairs, or sizes with at=(l, w, h) as the centre."""
    if at is not None:
        l, w, h = [(-x / 2, x / 2) for x in (l, w, h)]
    v = [P(a, b, c) for a in l for b in w for c in h]
    f = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]
    o = fix_normals(obj(name, v, f, m))
    if bevel:
        mod(o, 'BEVEL', width=bevel, segments=seg, limit_method='NONE')
    if rot is not None:  # radians about (l, w, h)
        o.data.transform(Matrix.Rotation(rot[1], 4, 'X') @ Matrix.Rotation(-rot[0], 4, 'Y') @ Matrix.Rotation(rot[2], 4, 'Z'))
    if at is not None:
        o.data.transform(Matrix.Translation(P(*at)))
    return o


def tube(name, pts, r, m, seg=10, smooth_path=0, taper=None, cap=True, closed=False):
    """A pipe through points (l, w, h), with optional corner rounding."""
    p = [Vector(q) for q in pts]
    for _ in range(smooth_path):
        q = [p[0]] if not closed else []
        rng = range(len(p) - 1) if not closed else range(len(p))
        for i in rng:
            a, b = p[i], p[(i + 1) % len(p)]
            q += [a.lerp(b, 0.25), a.lerp(b, 0.75)]
        if not closed:
            q.append(p[-1])
        p = q
    n = len(p)
    loops, up = [], None
    for i, c in enumerate(p):
        d = (p[(i + 1) % n] - p[i - 1]) if closed else (p[min(i + 1, n - 1)] - p[max(i - 1, 0)])
        d.normalize()
        if up is None:
            up = Vector((0, 0, 1)) if abs(d.z) < 0.9 else Vector((1, 0, 0))
        side = d.cross(up).normalized()
        up = side.cross(d).normalized()
        rr = r * (taper(i / (n - 1)) if taper else 1)
        loops.append([P(*(c + (side * math.cos(2 * pi * k / seg) + up * math.sin(2 * pi * k / seg)) * rr)) for k in range(seg)])
    if closed:
        loops.append(loops[0])
    return loft(name, loops, m, cap=cap and not closed)


def prism(name, poly, axis, lo, hi, m=None):
    """Extrude a 2D polygon. axis 'w': poly is (l, h). axis 'l': (w, h). axis 'h': (l, w)."""
    def q(a, b, d):
        return P(a, d, b) if axis == 'w' else P(d, a, b) if axis == 'l' else P(a, b, d)
    n = len(poly)
    v = [q(a, b, lo) for a, b in poly] + [q(a, b, hi) for a, b in poly]
    f = [tuple(range(n)), tuple(range(2 * n - 1, n - 1, -1))] + [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)]
    return fix_normals(obj(name, v, f, m, smooth=False))


def rounded(poly, r, seg=5):
    """Round the corners of a 2D polygon. r is one radius or a list."""
    out, n = [], len(poly)
    for i in range(n):
        p0, p1, p2 = [np.array(poly[k % n], float) for k in (i - 1, i, i + 1)]
        rr = r[i] if isinstance(r, (list, tuple)) else r
        a, b = p0 - p1, p2 - p1
        la, lb = np.linalg.norm(a), np.linalg.norm(b)
        a, b = a / la, b / lb
        t = min(rr / math.tan(math.acos(max(-1, min(1, float(a @ b)))) / 2), la * 0.48, lb * 0.48)
        s, e = p1 + a * t, p1 + b * t
        for k in range(seg + 1):
            u = k / seg
            out.append(tuple((1 - u) ** 2 * s + 2 * u * (1 - u) * p1 + u * u * e))
    return out


def offset(poly, d):
    """Grow (d > 0) or shrink a 2D polygon."""
    n = len(poly)
    area = sum(poly[i][0] * poly[(i + 1) % n][1] - poly[(i + 1) % n][0] * poly[i][1] for i in range(n))
    s = 1 if area > 0 else -1
    out = []
    for i in range(n):
        p0, p1, p2 = [np.array(poly[k % n], float) for k in (i - 1, i, i + 1)]
        e1, e2 = p1 - p0, p2 - p1
        n1 = np.array([e1[1], -e1[0]]) / (np.linalg.norm(e1) + 1e-9) * s
        n2 = np.array([e2[1], -e2[0]]) / (np.linalg.norm(e2) + 1e-9) * s
        k = n1 + n2
        k = k / (k @ k + 1e-9) * 2
        if np.linalg.norm(k) > 3:
            k = k / np.linalg.norm(k) * 3
        out.append(tuple(p1 + k * d))
    return out


def mod(o, kind, apply=True, **kw):
    md = o.modifiers.new(kind, kind)
    for k, v in kw.items():
        setattr(md, k, v)
    if apply:
        apply_mods(o)
    return o


def apply_mods(o):
    dg = bpy.context.evaluated_depsgraph_get()
    dg.update()
    me = bpy.data.meshes.new_from_object(o.evaluated_get(dg), preserve_all_data_layers=True, depsgraph=dg)
    old = o.data
    o.modifiers.clear()
    o.data = me
    if old.users == 0:
        bpy.data.meshes.remove(old)


def volume(me):
    n = len(me.loop_triangles)
    me.calc_loop_triangles()
    n = len(me.loop_triangles)
    if not n:
        return 0.
    v = np.empty(len(me.vertices) * 3, np.float32)
    me.vertices.foreach_get('co', v)
    v = v.reshape(-1, 3).astype(float)
    t = np.empty(n * 3, np.int32)
    me.loop_triangles.foreach_get('vertices', t)
    a, b, c = (v[t.reshape(-1, 3)[:, k]] for k in range(3))
    return float((a * np.cross(b, c)).sum() / 6)


def cut(o, cutters, op='DIFFERENCE', solver='MANIFOLD', keep=False):
    """Boolean that checks its own result: the solvers sometimes give nothing back, or the wrong side."""
    for c in cutters if isinstance(cutters, (list, tuple)) else [cutters]:
        safe, v0, n0 = o.data.copy(), abs(volume(o.data)), len(o.data.polygons)
        for sv in (solver, 'EXACT', 'FLOAT'):
            mod(o, 'BOOLEAN', object=c, operation=op, solver=sv)
            v1 = abs(volume(o.data))
            if len(o.data.polygons) and len(o.data.polygons) != n0 and v1 <= v0 * 1.0001:
                break
            o.data = safe.copy()
        else:
            print('CUT changed nothing', o.name, c.name, op)
        if not keep:
            kill(c)
    return o


def kill(o):
    me = o.data
    bpy.data.objects.remove(o)
    if me and me.users == 0:
        bpy.data.meshes.remove(me)


def soft(o, angle=35, bevel=0, seg=2):
    """Bevel hard edges a little and shade smooth by angle, with weighted normals."""
    if bevel:
        mod(o, 'BEVEL', width=bevel, segments=seg, limit_method='ANGLE', angle_limit=math.radians(angle), harden_normals=False)
    me = o.data
    me.polygons.foreach_set('use_smooth', [True] * len(me.polygons))
    me.set_sharp_from_angle(angle=math.radians(angle))
    mod(o, 'WEIGHTED_NORMAL', keep_sharp=True, weight=60)
    return o


def dup(o, name=None, mirror=False, matrix=None):
    c = o.copy()
    c.data = o.data.copy()
    if name:
        c.name = name
    bpy.context.scene.collection.objects.link(c)
    if matrix is not None:
        c.data.transform(matrix)
    if mirror:
        c.data.transform(Matrix.Scale(-1, 4, (1, 0, 0)))
        c.data.flip_normals()
    return c


def both(o):
    """Keep the part and add its mirror image on the other side."""
    return [o, dup(o, mirror=True)]


def join(objs, name):
    flat = lambda q: [x for y in q for x in flat(y)] if isinstance(q, (list, tuple)) else [q]
    objs = [o for o in flat(objs) if o and len(o.data.vertices)]
    for o in objs:  # faces left without a material by a cutter take the part's own one
        ms = o.data.materials
        if len(ms) > 1 and None in list(ms):
            good = next((i for i, m in enumerate(ms) if m), None)
            if good is not None:
                bad = [i for i, m in enumerate(ms) if m is None]
                for p in o.data.polygons:
                    if p.material_index in bad:
                        p.material_index = good
                for i in bad:
                    ms[i] = ms[good]
    for o in bpy.context.view_layer.objects:
        o.select_set(False)
    for o in objs:
        o.select_set(True)
        for uv in o.data.uv_layers:
            uv.name = 'UVMap'
        if not o.data.uv_layers:
            o.data.uv_layers.new(name='UVMap')
    bpy.context.view_layer.objects.active = objs[0]
    bpy.ops.object.join()
    o = bpy.context.view_layer.objects.active
    o.name = name
    o.data.name = name
    return o


def tris(o):
    o.data.calc_loop_triangles()
    return len(o.data.loop_triangles)


# ---------------------------------------------------------------- ambient occlusion in vertex colour
def bake_ao(objs, dist=0.6, samples=48, ground=True, gain=1.0):
    sc = bpy.context.scene
    use_cycles(samples)
    if sc.world is None:
        sc.world = bpy.data.worlds.new('w')
    sc.world.light_settings.distance = dist
    g = None
    if ground:
        g = obj('_ground', [(-9, -9, 0), (9, -9, 0), (9, 9, 0), (-9, 9, 0)], [(0, 1, 2, 3)])
    bpy.context.view_layer.update()
    for o in objs:
        me = o.data
        if 'AO' in me.color_attributes:
            me.color_attributes.remove(me.color_attributes['AO'])
        a = me.color_attributes.new('AO', 'FLOAT_COLOR', 'POINT')
        me.color_attributes.active_color = a
        for x in bpy.context.view_layer.objects:
            x.select_set(x == o)
        bpy.context.view_layer.objects.active = o
        sc.render.bake.target = 'VERTEX_COLORS'
        bpy.ops.object.bake(type='AO')
    if g:
        kill(g)


def use_cycles(samples=32):
    sc = bpy.context.scene
    sc.render.engine = 'CYCLES'
    pr = bpy.context.preferences.addons['cycles'].preferences
    pr.compute_device_type = 'METAL'
    pr.get_devices()
    for d in pr.devices:
        d.use = d.type == 'METAL'
    sc.cycles.device = 'GPU'
    sc.cycles.samples = samples
    sc.cycles.use_denoising = True


# ---------------------------------------------------------------- review renders
def preview(path, cam, target, lens=50, size=(1280, 720), samples=32, sun=(2.6, 18), floor=True, sky=1.0):
    """A quick look, lit by a low warm sun, from cam (l, w, h) to target."""
    sc = bpy.context.scene
    use_cycles(samples)
    if sc.world is None:
        sc.world = bpy.data.worlds.new('w')
    sc.world.use_nodes = True
    bg = next(n for n in sc.world.node_tree.nodes if n.type == 'BACKGROUND')
    bg.inputs[0].default_value = (0.75, 0.62, 0.62, 1)
    bg.inputs[1].default_value = 0.8 * sky
    made = []
    s = bpy.data.lights.new('sun', 'SUN')
    s.energy = 4.5
    s.angle = 0.02
    s.color = (1, 0.78, 0.55)
    so = bpy.data.objects.new('sun', s)
    so.rotation_euler = (math.radians(90 - sun[1]), 0, sun[0])
    sc.collection.objects.link(so)
    made.append(so)
    if floor:
        f = obj('_floor', [(-60, -60, 0), (60, -60, 0), (60, 60, 0), (-60, 60, 0)], [(0, 1, 2, 3)], mat('_floor', (0.85, 0.8, 0.78), 0.8))
        made.append(f)
    c = bpy.data.cameras.new('cam')
    c.lens = lens
    c.clip_end = 6000
    co = bpy.data.objects.new('cam', c)
    co.location = P(*cam)
    co.rotation_euler = (P(*target) - P(*cam)).to_track_quat('-Z', 'Y').to_euler()
    sc.collection.objects.link(co)
    made.append(co)
    sc.camera = co
    sc.render.resolution_x, sc.render.resolution_y = size
    sc.view_settings.view_transform = 'AgX'
    sc.render.filepath = path
    bpy.ops.render.render(write_still=True)
    for o in made:
        bpy.data.objects.remove(o)


def export(path, objs, anim=False, colors=True):
    bpy.context.view_layer.update()
    for o in bpy.context.view_layer.objects:
        o.select_set(o in objs)
    bpy.ops.export_scene.gltf(
        filepath=path, export_format='GLB', use_selection=True, export_apply=not anim, export_animations=anim,
        export_vertex_color='ACTIVE' if colors else 'NONE', export_all_vertex_colors=False, export_image_format='NONE',
        export_yup=True, export_materials='EXPORT', export_optimize_animation_size=True)
    print('EXPORT', path, os.path.getsize(path), 'tris', sum(tris(o) for o in objs if o.type == 'MESH'))
