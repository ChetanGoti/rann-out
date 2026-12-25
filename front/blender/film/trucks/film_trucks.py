"""Film trucks: append once, then place linked copies. Same calls as the scene kit.
    import film_trucks as ft
    ft.oont(x, y, yaw, steer=0., roll=0., pitch=0., spin=0., z=0.)
    ft.friend('load_dj', x, y, yaw, z=0.)
    ft.lamps(5)         # brightness of all lamps: 0 = off
Yaw 0 drives towards -Y, z up, metres. All trucks share mesh data; the paint colour is the object's own colour."""
import bpy, math, os
from mathutils import Matrix, Vector
BLEND = os.environ.get('FILM_TRUCKS') or os.path.join(os.path.dirname(os.path.abspath(__file__)), 'trucks.blend'); pi = math.pi
OONT = (.44, .205, .027)      # deep desert gold
PAINT = dict(dj=(.018, .042, .125), lelo=(.085, .125, .018), didi=(.36, .026, .016), tank=(.17, .024, .009), thepla=(.62, .36, .03), quilts=(.018, .115, .175), flags=(.52, .47, .37), bare=(.24, .16, .075))
_L = {}
def load():
    """Append the parts once."""
    if _L and all(o.name in bpy.data.objects for o in _L.values()): return _L
    _L.clear()
    with bpy.data.libraries.load(BLEND, link=False) as (a, b): b.objects = [n for n in a.objects if not n.startswith('ROOT_')]
    for o in b.objects:
        if 'film' in o: _L[o['film']] = o; o.parent = None
    return _L
def _t(l, w, h): return Matrix.Translation(Vector((w, -l, h)))
def _empty(n, x, y, yaw, z): e = bpy.data.objects.new(n, None); bpy.context.scene.collection.objects.link(e); e.location = (x, y, z); e.rotation_euler = (0, 0, yaw); return e
def _place(key, parent, mat=None, col=None):
    if key not in load(): print('film_trucks: no', key, 'in', BLEND); return None
    o = bpy.data.objects.new(key, load()[key].data); bpy.context.scene.collection.objects.link(o); o.parent = parent
    if mat is not None: o.matrix_local = mat
    if col: o.color = (*col, 1.)
    return o
def _wheels(e, col, steer=0., spin=0.):
    for l in (1.62, -1.50):
        for s in (1, -1):
            hub = _t(l, s * .79, .43) @ Matrix.Rotation(steer if l > 0 else 0, 4, 'Z'); flip = Matrix.Rotation(pi, 4, 'Z') if s < 0 else Matrix.Identity(4)
            w = _place('truck_wheel', e, hub @ Matrix.Rotation(-spin, 4, 'X') @ flip, col); c = _place('truck_caliper', e, hub @ (flip @ Matrix.Rotation(pi - 1., 4, 'X') if s < 0 else flip), col)
def _spare(b, col): return _place('truck_wheel', b, _t(-1.42, .30, 1.36) @ Matrix.Rotation(math.radians(78), 4, 'Y') @ Matrix.Rotation(.3, 4, 'X'), col)
def oont(x, y, yaw, steer=0., roll=0., pitch=0., spin=0., z=0.):
    """The hero truck. Returns the root empty; it has a child 'sprung' that carries roll and pitch."""
    e = _empty('oont', x, y, yaw, z); b = bpy.data.objects.new('sprung', None); bpy.context.scene.collection.objects.link(b); b.parent = e; b.rotation_euler = (pitch, roll, 0)
    for k in ('truck_body', 'oont_load', 'oont_dress'): _place(k, b, None, OONT)
    _spare(b, OONT); _wheels(e, OONT, steer, spin); return e
def friend(load_, x, y, yaw, z=0.):
    """load_ is 'load_dj', 'load_lelo', 'load_didi', 'load_tank', 'load_thepla', 'load_quilts', 'load_flags' or 'load_bare'."""
    e = _empty(load_, x, y, yaw, z); c = PAINT[load_.split('_')[1]]; _place('truck_body', e, None, c); _place(load_, e, None, c); _wheels(e, c); return e
def lamps(v, rest=None):
    """One value drives all lamps. rest: ambers, tail lamps and small lights (a quarter of v when left out)."""
    load(); r = v * .25 if rest is None else rest
    for m in bpy.data.materials:
        k = m.name.split('.')[0]
        if k in ('lamp', 'amber', 'tail', 'glow', 'diffuser') and m.node_tree and 'GLOW' in m.node_tree.nodes: m.node_tree.nodes['GLOW'].outputs[0].default_value = v if k == 'lamp' else r
