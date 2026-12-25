# Places the film lorries. Put this next to lorry.blend, or set LORRY_BLEND to its path.
#   from film_lorry import *
#   e = djlorry(x, y, yaw, z=0., beat=0.)     the root empty: move it, turn it, parent the dancers to it (deck at z 4.46)
#   lorry_lamps(7)                            how bright headlamps, indicators, tail lamps and string bulbs are (0 = off)
import bpy, os, math
from mathutils import Vector, Matrix
BLEND = os.environ.get('LORRY_BLEND', os.path.join(os.path.dirname(os.path.abspath(__file__)), 'lorry.blend'))
_K = {}
def _kit(name):
    if name in _K: return _K[name]
    with bpy.data.libraries.load(BLEND, link=False) as (src, dst):
        names = [n for n in ('djlorry', 'drumlorry') if n in src.collections]; dst.collections = list(names)   # both at once, so that they share paint and parts; what is not placed is not rendered
    for n, c in zip(names, dst.collections): root = next(o for o in c.objects if o.parent is None); _K[n] = (root, [o for o in c.objects if o.parent == root], c)
    return _K[name]
def _place(name, x, y, yaw, z, beat, steer, spin):
    root, kids, _ = _kit(name); sc = bpy.context.scene.collection; e = bpy.data.objects.new(name, None); sc.objects.link(e); e.location = (x, y, z); e.rotation_euler = (0, 0, yaw)
    for k in root.keys(): e[k] = root[k]
    for k in kids:
        o = k.copy(); sc.objects.link(o); o.parent = e; m = k.matrix_basis.copy()   # shares the mesh or the collection
        if 'radius' in k and beat: m = m @ Matrix.Translation((0, -beat * .035 * k['radius'], 0))
        if 'wheel' in k.name and (steer or spin): m = Matrix.Translation(m.translation) @ (Matrix.Rotation(steer if m.translation.y < 0 else 0, 4, 'Z')) @ Matrix.Rotation(-spin, 4, 'X') @ m.to_quaternion().to_matrix().to_4x4()
        o.matrix_local = m
    return e
def djlorry(x, y, yaw, z=0., beat=0., steer=0., spin=0.):
    """The DJ lorry; yaw 0 drives towards -Y. beat -1..1 pushes the 65 cones in or out."""
    return _place('djlorry', x, y, yaw, z, beat, steer, spin)
def drumlorry(x, y, yaw, z=0., steer=0., spin=0.):
    return _place('drumlorry', x, y, yaw, z, 0., steer, spin)
def lorry_lamps(v, amber=None, tail=None, glow=None):
    """One number per lamp kind. Same scale as dress_materials(lamps=v): the others follow at a quarter unless given."""
    for n, s in (('lamp', v), ('amber', v * .25 if amber is None else amber), ('tail', v * .25 if tail is None else tail), ('glow', v * .25 if glow is None else glow)):
        for t in bpy.data.node_groups:
            if t.name.split('.')[0] == 'level_' + n: t.nodes['LEVEL'].outputs[0].default_value = s
