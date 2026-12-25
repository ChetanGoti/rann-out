# Sculpting with distance fields: animals and people are smooth-blended round cones and ellipsoids,
# turned into a mesh with OpenVDB, thinned, then rigged and weighted from the same bones.
from lib import *
import openvdb as vdb


class Clay:
    """A box of voxels to sculpt in. Space is (l, w, h) in metres; mirror=True works on |w|."""

    def __init__(self, lo, hi, vox, mirror=True):
        self.lo, self.vox = np.array(lo, float), vox
        self.n = np.ceil((np.array(hi) - self.lo) / vox).astype(int) + 1
        ax = [self.lo[i] + np.arange(self.n[i]) * vox for i in range(3)]
        self.X, self.Y, self.Z = np.meshgrid(*ax, indexing='ij', sparse=False)
        self.X, self.Y, self.Z = [a.astype(np.float32) for a in (self.X, self.Y, self.Z)]
        self.W = np.abs(self.Y) if mirror else self.Y
        self.d = np.full(self.X.shape, 9.0, np.float32)

    def add(self, f, k):
        if k <= 0:
            self.d = np.minimum(self.d, f)
        else:
            h = np.maximum(k - np.abs(self.d - f), 0) / k
            self.d = np.minimum(self.d, f) - h * h * k * 0.25
        return self

    def sub(self, f, k):
        h = np.maximum(k - np.abs(self.d + f), 0) / k if k > 0 else 0
        self.d = np.maximum(self.d, -f) + h * h * k * 0.25
        return self

    def cone(self, a, b, ra, rb, k=0.04, sq=(1, 1, 1), sub=False):
        """Round cone from a to b."""
        a, b = np.array(a, float), np.array(b, float)
        ba = b - a
        px, py, pz = self.X - a[0], self.W - a[1], self.Z - a[2]
        t = np.clip((px * ba[0] + py * ba[1] + pz * ba[2]) / (ba @ ba + 1e-9), 0, 1)
        q = np.sqrt(((px - ba[0] * t) / sq[0]) ** 2 + ((py - ba[1] * t) / sq[1]) ** 2 + ((pz - ba[2] * t) / sq[2]) ** 2)
        f = (q - (ra + (rb - ra) * t)) * min(sq)
        return self.sub(f, k) if sub else self.add(f, k)

    def chain(self, pts, rad, k=0.04, sq=(1, 1, 1)):
        for i in range(len(pts) - 1):
            self.cone(pts[i], pts[i + 1], rad[i], rad[i + 1], k, sq)
        return self

    def ball(self, c, r, k=0.04, pitch=0.0, sub=False, yaw=0.0):
        """Ellipsoid at c with radii r, tipped nose-down by pitch."""
        x, y, z = self.X - c[0], self.W - c[1], self.Z - c[2]
        if yaw:
            cy, sy = math.cos(yaw), math.sin(yaw)
            x, y = x * cy + y * sy, -x * sy + y * cy
        cp, sp = math.cos(pitch), math.sin(pitch)
        x, z = x * cp - z * sp, x * sp + z * cp
        r = np.array(r, float)
        k0 = np.sqrt((x / r[0]) ** 2 + (y / r[1]) ** 2 + (z / r[2]) ** 2)
        k1 = np.sqrt((x / r[0] ** 2) ** 2 + (y / r[1] ** 2) ** 2 + (z / r[2] ** 2) ** 2)
        f = np.where(k1 > 1e-6, k0 * (k0 - 1) / np.maximum(k1, 1e-6), -r.min())
        return self.sub(f, k) if sub else self.add(f, k)

    def rough(self, amp, freq, seed=1):
        """Break the surface up a little, so nothing looks turned on a lathe."""
        r = np.random.default_rng(seed)
        for i in range(3):
            v = r.normal(size=(3, 3)) * freq * (1.7 ** i)
            p = r.random(3) * 6.28
            s = [np.sin(self.X * v[j, 0] + self.Y * v[j, 1] + self.Z * v[j, 2] + p[j]) for j in range(3)]
            self.d = self.d + (s[0] * s[1] + s[2] * 0.5) * amp / (1.6 ** i)
        return self

    def mesh(self, name, m, target):
        g = vdb.FloatGrid(background=0.5)
        g.copyFromArray(np.clip(self.d, -0.5, 0.5).astype(np.float32))
        pts, quads = g.convertToQuads(isovalue=0.0)
        pts = pts * self.vox + self.lo
        o = fix_normals(obj(name, [P(*p) for p in pts], [tuple(int(x) for x in q) for q in quads], m))
        n = tris(o)
        if n > target:
            mod(o, 'DECIMATE', ratio=target / n, use_symmetry=False)
        o.data.polygons.foreach_set('use_smooth', [True] * len(o.data.polygons))
        return o


def lwh(o):
    """Vertex positions as an (n, 3) array of (l, w, h)."""
    v = np.empty(len(o.data.vertices) * 3, np.float32)
    o.data.vertices.foreach_get('co', v)
    v = v.reshape(-1, 3)
    return np.stack([-v[:, 1], v[:, 0], v[:, 2]], 1)


def tint(o, fn, name='Tint'):
    """Per-vertex colour from fn(l, w, h) -> (n, 3) in sRGB, stored linear."""
    c = np.clip(fn(*lwh(o).T), 0, 1)
    c = np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)
    a = o.data.color_attributes.get(name) or o.data.color_attributes.new(name, 'FLOAT_COLOR', 'POINT')
    a.data.foreach_set('color', np.concatenate([c, np.ones((len(c), 1))], 1).astype(np.float32).ravel())
    return a


def armature(name, bones):
    """bones: {name: (head lwh, tail lwh, parent or None)}"""
    a = bpy.data.armatures.new(name)
    o = bpy.data.objects.new(name, a)
    bpy.context.scene.collection.objects.link(o)
    bpy.context.view_layer.objects.active = o
    bpy.ops.object.mode_set(mode='EDIT')
    for n, (h, t, p) in bones.items():
        b = a.edit_bones.new(n)
        b.head, b.tail = P(*h), P(*t)
        if p:
            b.parent = a.edit_bones[p]
    bpy.ops.object.mode_set(mode='OBJECT')
    return o


def bind(o, arm, bones, sharp=6.0, only=None, side_split=0.02, radius=None):
    """Weight each vertex by its distance to the bones, four at most, never across the body's middle line."""
    v = lwh(o)
    names = [n for n in bones if only is None or n in only]
    D = []
    for n in names:
        h, t, _ = bones[n]
        h, t = np.array(h, float), np.array(t, float)
        ba = t - h
        s = np.clip(((v - h) @ ba) / (ba @ ba + 1e-9), 0, 1)[:, None]
        d = np.linalg.norm(v - h - ba * s, axis=1) / (radius.get(n, 1.0) if radius else 1.0)
        if n.endswith('.L'):
            d = d + np.maximum(side_split - v[:, 1], 0) * 8
        if n.endswith('.R'):
            d = d + np.maximum(side_split + v[:, 1], 0) * 8
        D.append(d)
    D = np.array(D).T
    w = 1.0 / (D + 0.008) ** sharp
    idx = np.argsort(-w, axis=1)[:, :4]
    ww = np.take_along_axis(w, idx, 1)
    ww /= ww.sum(1, keepdims=True)
    # smooth the weights over the surface so joints bend like flesh
    full = np.zeros_like(w)
    np.put_along_axis(full, idx, ww, 1)
    e = np.empty(len(o.data.edges) * 2, np.int32)
    o.data.edges.foreach_get('vertices', e)
    e = e.reshape(-1, 2)
    deg = np.bincount(e.ravel(), minlength=len(v))[:, None] + 1e-6
    for _ in range(5):
        acc = np.zeros_like(full)
        np.add.at(acc, e[:, 0], full[e[:, 1]])
        np.add.at(acc, e[:, 1], full[e[:, 0]])
        full = full * 0.4 + acc / deg * 0.6
    idx = np.argsort(-full, axis=1)[:, :4]
    ww = np.take_along_axis(full, idx, 1)
    ww /= ww.sum(1, keepdims=True)
    gs = [o.vertex_groups.new(name=n) for n in names]
    for k in range(min(4, len(names))):
        for i in range(len(v)):
            if ww[i, k] > 0.01:
                gs[idx[i, k]].add([i], float(ww[i, k]), 'REPLACE')
    o.parent = arm
    md = o.modifiers.new('Armature', 'ARMATURE')
    md.object = arm


def attach(o, arm, bone):
    """Bind a whole object to one bone."""
    g = o.vertex_groups.new(name=bone)
    g.add(list(range(len(o.data.vertices))), 1.0, 'REPLACE')
    o.parent = arm
    md = o.modifiers.new('Armature', 'ARMATURE')
    md.object = arm


def clip(arm, name, frames, pose, fps=24, step=1):
    """Key a looping clip. pose(t) with t in 0..1 -> {bone: (pitch, yaw, roll) or ((rot), (dl, dw, dh))},
    radians about the model's own axes: pitch tips the bone's tip forward and up."""
    sc = bpy.context.scene
    sc.render.fps = fps
    act = bpy.data.actions.new(name)
    if arm.animation_data is None:
        arm.animation_data_create()
    arm.animation_data.action = act
    rest = {b.name: b.bone.matrix_local.to_3x3() for b in arm.pose.bones}
    for f in range(0, frames + 1, step):
        ps = pose((f % frames) / frames)
        for b in arm.pose.bones:
            b.rotation_mode = 'QUATERNION'
            r = ps.get(b.name, (0, 0, 0))
            off = (0, 0, 0)
            if len(r) == 2:
                r, off = r
            R = Matrix.Rotation(r[1], 3, 'Z') @ Matrix.Rotation(-r[0], 3, 'X') @ Matrix.Rotation(r[2], 3, 'Y')
            M = rest[b.name]
            b.rotation_quaternion = (M.inverted() @ R @ M).to_quaternion()
            b.location = M.inverted() @ P(*off)
            b.keyframe_insert('rotation_quaternion', frame=f)
            if any(off) or b.parent is None:
                b.keyframe_insert('location', frame=f)
    tr = arm.animation_data.nla_tracks.new()
    tr.name = name
    st = tr.strips.new(name, 0, act)
    st.name = name
    tr.mute = True
    arm.animation_data.action = None
    return act


def show_clip(arm, name, t):
    """Pose the rig at t (0..1) of a clip, for a preview."""
    act = bpy.data.actions[name]
    arm.animation_data.action = act
    try:
        arm.animation_data.action_slot = act.slots[0]
    except Exception:
        pass
    f = act.frame_range[1] * t
    bpy.context.scene.frame_set(int(f), subframe=f - int(f))


def bake_shade(o):
    """Fold the painted colour and the baked occlusion into the one colour layer that is exported."""
    ca = o.data.color_attributes
    n = len(o.data.vertices)
    a, c = np.empty(n * 4, np.float32), np.ones(n * 4, np.float32)
    ca['AO'].data.foreach_get('color', a)
    if 'Tint' in ca:
        ca['Tint'].data.foreach_get('color', c)
        ca.remove(ca['Tint'])
    c = c.reshape(-1, 4)
    c[:, :3] *= a.reshape(-1, 4)[:, :1] * 0.85 + 0.15
    ca['AO'].data.foreach_set('color', c.ravel())
    i = [x.name for x in ca].index('AO')
    ca.active_color_index = i
    ca.render_color_index = i
