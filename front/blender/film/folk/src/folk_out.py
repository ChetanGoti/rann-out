# The people of Kutch, part 5: joining the parts of a person, shade, the far version, review pictures and test poses.
import json
from folk_base import *

LOOK = dict(lens=50, sun=(34, 38))


def cavity(m, n=8, scale=.006):
    s = relax(m.v, m.f, .5, n)
    m.at['cav'] = np.clip(((m.v - s) * m.normals()).sum(1) / scale, -1, 1)


def place(parts, swap):
    """All parts as one mesh, mirrored ones doubled. Also returns green (free swing) and which part each point is from."""
    ms, fr_, own, far = [], [], [], []
    for i, p in enumerate(parts):
        for k in range(2 if p.mirror else 1):
            m = p.low if not k else p.low.mirrored(swap)
            q = Mesh(m.v, m.f, m.uv, m.w)
            ms.append(q)
            fr_.append(p.free)
            own.append(np.full(len(q.v), i))
    return joined(ms), np.concatenate(fr_), np.concatenate(own)


def triangles(m):
    t, fi, c = m.tri
    return Mesh(m.v, t, np.concatenate([m.uv[fi[:, None], c], np.zeros((len(t), 1, 2))], 1), m.w, m.at)


def layout_parts(parts):
    """Room in the square: repeated faces share one place."""
    tmp = []
    for p in parts:
        u = getattr(p, 'unique', None)
        q = Part(p.name, p.low if u is None else Mesh(p.low.v, p.low.f[:u], p.low.uv[:u]), None, None, p.dens)
        tmp.append(q)
    r = layout(tmp)
    for p, q in zip(parts, tmp):
        u = getattr(p, 'unique', None)
        p.low.uv = q.low.uv if u is None else q.low.uv[np.arange(len(p.low.f)) % u]
        p.bake = p.low if u is None else Mesh(p.low.v, p.low.f[:u], p.low.uv[:u], None, p.low.at)
    return r


def person_mesh(name, m, green, rig, bones, ao=None):
    """A Blender object, skinned to the rig, with COLOR r = shade, g = free swing, b = 0."""
    m = triangles(m)
    o = to_obj(Mesh(m.v, m.f, m.uv, m.w), name, bones)
    me = o.data
    a = me.color_attributes.new('Color', 'FLOAT_COLOR', 'POINT')
    c = np.ones((len(m.v), 4), np.float32)
    c[:, 0] = 1 if ao is None else ao
    c[:, 1] = green
    c[:, 2] = 0
    a.data.foreach_set('color', c.ravel())
    me.color_attributes.active_color = a
    o.parent = rig
    md = o.modifiers.new('Armature', 'ARMATURE')
    md.object = rig
    return o


def shade(o, samples=64, dist=.55):
    """How much sky each point sees, from Cycles."""
    sc = bpy.context.scene
    sc.render.engine = 'CYCLES'
    pr = bpy.context.preferences.addons['cycles'].preferences
    pr.compute_device_type = 'METAL'
    pr.get_devices()
    for d in pr.devices:
        d.use = d.type == 'METAL'
    sc.cycles.device = 'GPU'
    sc.cycles.samples = samples
    if sc.world is None:
        sc.world = bpy.data.worlds.new('w')
    sc.world.light_settings.distance = dist
    g = to_obj(Mesh([(-9, -9, 0), (9, -9, 0), (9, 9, 0), (-9, 9, 0)], A([[0, 1, 2, 3]])), 'ground', uvs=False)
    me = o.data
    col = me.color_attributes.get('Color')
    keep = np.empty(len(me.vertices) * 4, np.float32)
    col.data.foreach_get('color', keep)
    vl = bpy.context.view_layer
    hid = [x for x in vl.objects if x and x.type == 'MESH' and x not in (o, g)]
    was = [x.hide_render for x in hid]
    for x in hid:
        x.hide_render = True
    vl.update()
    for x in [q for q in vl.objects if q]:
        x.select_set(x == o)
    vl.objects.active = o
    if not me.materials:
        me.materials.append(bpy.data.materials.new('tmp'))
    sc.render.bake.target = 'VERTEX_COLORS'
    bpy.ops.object.bake(type='AO')
    r = np.empty(len(me.vertices) * 4, np.float32)
    me.color_attributes.active_color.data.foreach_get('color', r)
    col.data.foreach_set('color', keep)
    for x, h in zip(hid, was):
        x.hide_render = h
    bpy.data.objects.remove(g)
    return r.reshape(-1, 4)[:, 0].astype(float)


def folk_material(dpath, npath, name='folk'):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    b = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED')
    N, L = nt.nodes.new, nt.links.new
    t = N('ShaderNodeTexImage')
    t.image = bpy.data.images.load(dpath)
    q = N('ShaderNodeTexImage')
    q.image = bpy.data.images.load(npath)
    q.image.colorspace_settings.name = 'Non-Color'
    at = N('ShaderNodeAttribute')
    at.attribute_name = 'Color'
    s = N('ShaderNodeSeparateColor')
    L(at.outputs['Color'], s.inputs[0])
    mu = N('ShaderNodeVectorMath')
    mu.operation = 'SCALE'
    L(t.outputs['Color'], mu.inputs[0])
    L(s.outputs[0], mu.inputs['Scale'])
    L(mu.outputs[0], b.inputs['Base Color'])
    s2 = N('ShaderNodeSeparateColor')
    L(q.outputs['Color'], s2.inputs[0])
    iv = N('ShaderNodeMath')
    iv.operation = 'SUBTRACT'
    iv.inputs[0].default_value = 1
    L(s2.outputs[1], iv.inputs[1])
    cb = N('ShaderNodeCombineColor')
    L(s2.outputs[0], cb.inputs[0])
    L(iv.outputs[0], cb.inputs[1])
    cb.inputs[2].default_value = 1
    nm = N('ShaderNodeNormalMap')
    nm.uv_map = 'UVMap'
    L(cb.outputs[0], nm.inputs['Color'])
    L(nm.outputs[0], b.inputs['Normal'])
    r = N('ShaderNodeMapRange')
    r.inputs['To Min'].default_value = .92
    r.inputs['To Max'].default_value = .10
    L(s2.outputs[2], r.inputs[0])
    L(r.outputs[0], b.inputs['Roughness'])
    mt = N('ShaderNodeMapRange')
    mt.inputs['From Min'].default_value = .88
    mt.inputs['From Max'].default_value = .99
    L(s2.outputs[2], mt.inputs[0])
    L(mt.outputs[0], b.inputs['Metallic'])
    return m


def stage(sun=(40, 35), strength=3.2, sky=.55, warm=(1, .86, .68), floor=True, back=(.62, .58, .60)):
    sc = bpy.context.scene
    sc.render.engine = 'BLENDER_EEVEE'
    if sc.world is None:
        sc.world = bpy.data.worlds.new('w')
    sc.world.use_nodes = True
    bg = next(n for n in sc.world.node_tree.nodes if n.type == 'BACKGROUND')
    bg.inputs[0].default_value = (*back, 1)
    bg.inputs[1].default_value = sky
    l = bpy.data.lights.new('sun', 'SUN')
    l.energy, l.color, l.angle = strength, warm, .03
    o = bpy.data.objects.new('sun', l)
    o.rotation_euler = (math.radians(90 - sun[1]), 0, math.radians(-sun[0]))
    sc.collection.objects.link(o)
    if floor:
        f = to_obj(Mesh([(-30, -30, 0), (30, -30, 0), (30, 30, 0), (-30, 30, 0)], A([[0, 1, 2, 3]])), 'floor', uvs=False)
        mt = bpy.data.materials.new('floor')
        mt.use_nodes = True
        next(n for n in mt.node_tree.nodes if n.type == 'BSDF_PRINCIPLED').inputs['Base Color'].default_value = (.5, .47, .45, 1)
        f.data.materials.append(mt)
    sc.view_settings.view_transform = 'AgX'
    try:
        sc.eevee.taa_render_samples = 24
    except AttributeError:
        pass


def shot(path, eye, at, size=(900, 900), lens=60, ortho=None):
    sc = bpy.context.scene
    c = bpy.data.cameras.new('cam')
    c.lens = lens
    c.clip_start = .02
    if ortho:
        c.type, c.ortho_scale = 'ORTHO', ortho
    o = bpy.data.objects.new('cam', c)
    o.location = eye
    o.rotation_euler = (Vector(at) - Vector(eye)).to_track_quat('-Z', 'Y').to_euler()
    sc.collection.objects.link(o)
    sc.camera = o
    sc.render.resolution_x, sc.render.resolution_y = size
    sc.render.filepath = path
    bpy.ops.render.render(write_still=True)
    bpy.data.objects.remove(o)


# ------------------------------------------------------------------ poses for testing
def rot(ax, deg):
    return Matrix.Rotation(math.radians(deg), 3, Vector(ax))


def pose(rig, turns):
    """turns: {bone: [(axis in standing space, degrees), ...]}, each turned about its own joint."""
    for pb in rig.pose.bones:
        pb.matrix_basis = Matrix.Identity(4)
    for b, ts in turns.items():
        pb = rig.pose.bones[b]
        r = pb.bone.matrix_local.to_3x3()
        q = Matrix.Identity(3)
        for ax, d in ts:
            q = rot(ax, d) @ q
        pb.matrix_basis = (r.inverted() @ q @ r).to_4x4()
    bpy.context.view_layer.update()


def two(b, f):
    """The same on both sides, mirrored."""
    out = {}
    for s, k in (('l', 1), ('r', -1)):
        for n, ts in b.items():
            out[n + '_' + s] = [((ax[0], ax[1] * k, ax[2] * k), d) for ax, d in ts]
    out.update(f)
    return out


X, Y, Z = (1, 0, 0), (0, 1, 0), (0, 0, 1)
# x turns a hanging limb forward when negative ... (y points backward); y lifts the left arm outward when negative
POSES = {
    'stand': two({'upperarm': [(Y, 38)], 'lowerarm': [(X, -8)]}, {}),
    'up': two({'clavicle': [(Y, -14)], 'upperarm': [(Y, -100)], 'lowerarm': [(Y, -30)]}, {'spine_02': [(X, 4)]}),
    'cross': two({'upperarm': [(Y, 34), (X, -42), (Z, -30)], 'lowerarm': [(Z, -74), (X, -20)]}, {}),
    'lunge': {**two({'upperarm': [(Y, -28)]}, {}), 'thigh_l': [(X, -62), (Y, 0)], 'calf_l': [(X, 66)], 'thigh_r': [(X, 34)], 'calf_r': [(X, 18)], 'spine_02': [(X, 8)]},
    'sit': two({'thigh': [(X, -84), (Z, 6)], 'calf': [(X, 80)], 'upperarm': [(Y, 34), (X, -26)], 'lowerarm': [(X, -50)]}, {'spine_01': [(X, 6)]}),
    'side': {'thigh_l': [(Y, -34)], 'thigh_r': [(Y, 30)], 'calf_r': [(Y, 10)], 'upperarm_l': [(Y, -90)], 'upperarm_r': [(Y, 20)], 'spine_02': [(Y, 12), (Z, 20)]},
}
