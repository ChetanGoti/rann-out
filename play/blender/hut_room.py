# The room you see through the door: mud shelves with brass and plates, a quilt pile on a chest, a rug, a hanging lantern.
# Its light is worked out once here (warm at the lantern, dark in the corners) and saved as hutin.png, with the mesh in
# build/parts/room.npz for huts.py. The strip along the bottom holds the same view as flat pictures for far-off houses.
# Run: Blender -b -P hut_room.py -- [bake|look]
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from hut_kit import *
ARG = sys.argv[sys.argv.index('--') + 1:]; reset(); materials(); Ri = 2.12; LMAX = .16; parts = []; add = parts.append; inward = lambda o: (face_out(o, (0, 0, 1.2)), o.data.flip_normals(), o)[2]; r = np.random.default_rng(5); ang = lambda d: math.radians(d)
def m2(name, base=None, img=None, rough=.9, metal=0, em=None):
    m = mat(name, base or (1, 1, 1), rough, metal, em, image=img); return m
wa = np.radians(np.linspace(48, 312, 27)); hs = np.linspace(0, 2.35, 4); Pt = np.array([[(np.cos(a) * (Ri + .03 * nz((np.cos(a) * 2, np.sin(a) * 2, h), 1.3)), np.sin(a) * (Ri + .03 * nz((np.cos(a) * 2, np.sin(a) * 2, h), 1.3)), h) for h in hs] for a in wa]); UV = np.array([[((a * Ri * 250 + 330) , 448 + 4 + h / 2.35 * 440) for h in hs] for a in wa]); add(inward(surf('wall', Pt, UV)))
an = np.linspace(0, 2 * pi, 21); rr = np.linspace(0, Ri + .06, 3); add(inward(surf('floor', np.array([[(np.cos(a) * q, np.sin(a) * q, .012 * nz((np.cos(a) * q, np.sin(a) * q, 0), 2)) for q in rr] for a in an]), np.array([[(512 + np.cos(a) * q * 200, 1568 + np.sin(a) * q * 98) for q in rr] for a in an]), tint=(.86, .80, .74))))
an = np.linspace(0, 2 * pi, 17); add(inward(surf('ceil', np.array([[(np.cos(a) * q, np.sin(a) * q, 2.32 + (Ri - q) * .82) for q in (Ri + .06, .05)] for a in an]), np.array([[(a / 2 / pi * 6144, v) for v in (20, 420)] for a in an]), 'hutthatch', (.62, .55, .48))))
for i in range(10): a = i / 10 * 2 * pi + .1; add(pole((np.cos(a) * 2.08, np.sin(a) * 2.08, 2.28), (np.cos(a) * .2, np.sin(a) * .2, 3.78), .035, (.6, .5, .42), 3, k=1))
# ---- mud shelves round the back, with uprights, and what stands on them
def shelf(a0, a1, h, dep=.27, th=.05, lip=True):
    a = np.radians(np.linspace(a0, a1, max(3, int((a1 - a0) / 10)))); pr = [(Ri + .05, h - th), (Ri - dep, h - th), (Ri - dep - .012, h - th * .5), (Ri - dep, h), (Ri + .05, h)]; s = [0, 60, 72, 84, 150]; add(surf('shelf', np.array([[(np.cos(t) * q, np.sin(t) * q, z) for q, z in pr] for t in a]), np.array([[(1926 + (i % 2) * 108, 1350 + x) for x in s] for i in range(len(a))]), tint=LIME, flip=True))
def stand(a, h0, h1, dep=.27, th=.045): o = box('st', (Ri - dep, Ri + .05), (-th / 2, th / 2), (h0, h1), None, 0); box_uv(o, CLAY, 180, LIME); add(place(o, yaw=ang(a)))
for h in (.62, 1.06, 1.50): shelf(142, 232, h)
for a in (142, 172, 202, 232): stand(a, 0, 1.52)
at = lambda a, q: (np.cos(ang(a)) * q, np.sin(ang(a)) * q)
for i, a in enumerate(np.linspace(146, 228, 10)): add(pot(*at(a, Ri - .13), 1.50, r.uniform(.070, .115), LOTA_S if i % 3 else MATKA_S, i % 4 != 2, n=6))
for a in np.linspace(146, 168.5, 4): add(pot(*at(a, Ri - .12), 1.06, r.uniform(.065, .09), LOTA_S, True, n=6))
for a in np.linspace(175, 200, 5):  # plates on edge, leaning on the wall
    q = spin([(.130, -.008), (.085, .010), (.001, .018)], 12, BRASS); place(q, pitch=0); q.data.transform(Matrix.Rotation(pi / 2 - .2, 4, 'X')); x, y = at(a, Ri - .10); q.data.transform(Matrix.Translation(P(x, y, 1.20)) @ Matrix.Rotation(ang(a) + pi, 4, 'Z')); add(q)
for a in np.linspace(207, 228, 3): add(pot(*at(a, Ri - .13), 1.06, r.uniform(.08, .11), MATKA_S, False, n=6))
for a in (148, 156, 165, 208, 217, 226): add(pot(*at(a, Ri - .14), .62, r.uniform(.09, .125), MATKA_S, a in (156, 217), n=6))
for i in range(4): x, y = at(181 + i * 4.2, Ri - .13); add(spin([(.043, 0), (.045, .13), (.028, .165), (.001, .172)], 6, CLAY, [(.52, .10, .08), (.16, .20, .42), (.70, .50, .22), (.70, .66, .58)][i], at=(x, y, .62)))
# ---- the quilt pile on its chest, to the left of the door's view; big water pots to the right
ch = timber((-.62, .62), (-.27, .27), (0, .46), (.9, .75, .65), 0, R=DOOR_N); add(place(ch, *at(126, Ri - .42), 0, yaw=ang(126 + 90)))
for i, c in enumerate([(.64, .12, .09), (.15, .18, .42), (.80, .72, .58), (.42, .06, .07), (.68, .46, .20), (.14, .17, .38), (.66, .13, .10), (.78, .70, .58)]):
    t = .075; o = box('q', (-.52 + .02 * r.random(), .52 - .03 * r.random()), (-.24 + .02 * r.random(), .25 - .03 * r.random()), (0, t + .006), None, .030, 1); box_uv(o, CLAY, 100, c); times(o, lambda l, w, h: .72 + .28 * np.sin((l * 1.0 + w) * 60) ** 2); add(place(o, *at(126, Ri - .42), .46 + i * t, yaw=ang(126 + 90) + r.normal(0, .035)))
for a, q, s in ((243, Ri - .34, .23), (255, Ri - .30, .19), (249, Ri - .72, .17)): add(pot(*at(a, q), .06, s, MATKA_S, False, (.60, .32, .22), n=11))
add(pot(*at(243, Ri - .34), .06 + .23 * 1.55, .13, LOTA_S, True, n=9))
# ---- hangings on the wall, a rug, a low stool, a churn
def hang(a0, a1, h0, h1, uv, q=.03): t = np.radians(np.linspace(a0, a1, 4)); add(cloth_uv('hang', np.array([[(np.cos(x) * (Ri - q), np.sin(x) * (Ri - q), h) for h in (h0, h1)] for x in t]), uv, flip=True))
hang(173, 201, 1.80, 2.25, (.0, .755, .5, .995)); hang(100, 114, 1.35, 2.0, (.03, .51, .15, .74)); hang(262, 282, .9, 1.9, (.51, .76, .75, .99)); hang(146, 168, 1.86, 2.08, (.0, .02, .30, .23)); hang(206, 228, 1.86, 2.08, (.3, .02, .6, .23))
add(cloth_uv('rug', np.array([[(l, w, .022 + .006 * math.sin(l * 9)) for w in np.linspace(-.65, .65, 2)] for l in np.linspace(-1.15, .85, 4)]), (.51, .76, .99, .99), (.8, .76, .72)))
o = timber((-.17, .17), (-.17, .17), (.20, .25), bev=0, R=PLANK); add(place(o, .15, -.95, 0, yaw=.4)); [add(pole((.15 + a, -.95 + b, 0), (.15 + a, -.95 + b, .21), .02, n=4, k=1)) for a in (-.12, .12) for b in (-.12, .12)]
# ---- the lantern on its cord, and a small oil lamp in the shelf
LL = (-.25, .16, 1.36); x, y, z = LL; add(pole((x, y, z + .27), (x, y, 3.3), .006, (.5, .4, .3), 3, k=1)); add(spin([(.060, .0), (.064, .05), (.045, .062)], 8, BRASS, at=(x, y, z - .07))); add(spin([(.052, .0), (.028, .06), (.001, .10)], 8, BRASS, at=(x, y, z + .13))); add(rope([(x + .075 * math.cos(t), y, z + .02 + .25 * math.sin(t)) for t in np.linspace(-.3, pi + .3, 7)], .005, 3))
gl = mat('flame', (1, .8, .5), .5, emit=(1, .62, .28, 60)); g = spin([(.030, -.01), (.045, .03), (.047, .07), (.030, .13)], 7, at=(x, y, z)); g.data.materials.clear(); g.data.materials.append(gl); add(g)
fx, fy = at(190, Ri - .20); f2 = spin([(.001, .0), (.010, .012), (.007, .03), (.001, .045)], 4, at=(fx, fy, 1.57)); f2.data.materials.clear(); f2.data.materials.append(gl); add(f2)
room = join(parts, 'room'); fix = room.data; print('TRIS room', tris(room))
def light(p, e, rad, c=(1, .56, .24)): d = bpy.data.lights.new('l', 'POINT'); d.energy = e; d.shadow_soft_size = rad; d.color = c; o = bpy.data.objects.new('l', d); o.location = P(*p); bpy.context.scene.collection.objects.link(o)
light((x, y, z + .03), 44, .05); light((fx - .05, fy, 1.66), .7, .02, (1, .5, .18)); sc = bpy.context.scene; sc.world = bpy.data.worlds.new('w'); sc.world.use_nodes = True; next(n for n in sc.world.node_tree.nodes if n.type == 'BACKGROUND').inputs[1].default_value = 0; light((.5, -.3, 2.0), 7, .8, (1, .52, .24))  # the last is what the lit walls send back
for ob in bpy.context.view_layer.objects:
    if ob is room: ob.visible_shadow = True
use_cycles(256); sc.view_settings.view_transform = 'Standard'
def shot(path, cam, tgt, size, scale=None, lens=35):
    c = bpy.data.cameras.new('c'); c.lens = lens; c.clip_start = 2.3 if scale else .1
    if scale: c.type = 'ORTHO'; c.ortho_scale = scale; c.sensor_fit = 'VERTICAL'
    o = bpy.data.objects.new('c', c); o.location = P(*cam); o.rotation_euler = (P(*tgt) - P(*cam)).to_track_quat('-Z', 'Y').to_euler(); sc.collection.objects.link(o); sc.camera = o; sc.render.resolution_x, sc.render.resolution_y = size; sc.render.filepath = path; bpy.ops.render.render(write_still=True)
if 'look' in ARG: sc.cycles.samples = 48; shot(os.path.join(os.environ.get('OUT', PARTS), 'room_look.png'), (2.6, .1, 1.35), (-1, 0, 1.0), (900, 800), None, 24)
if 'bake' in ARG:
    me = room.data; b = me.uv_layers.new(name='Bake'); me.uv_layers.active = b
    for o in bpy.context.view_layer.objects: o.select_set(o is room)
    bpy.context.view_layer.objects.active = room; bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.uv.smart_project(angle_limit=math.radians(60), island_margin=0, area_weight=0, scale_to_bounds=False); bpy.ops.uv.average_islands_scale(); bpy.ops.object.mode_set(mode='OBJECT')
    # what stands on the shelves and is looked at gets more of the picture than the ceiling and the floor under the rug
    b = me.uv_layers['Bake']; uv = np.empty(len(me.loops) * 2, np.float32); b.data.foreach_get('uv', uv); uv = uv.reshape(-1, 2); mi = [m.name for m in me.materials]; q = np.empty(len(me.loops), int); me.loops.foreach_get('vertex_index', q); L = lwh(room)[q]
    for p in me.polygons:
        c = L[list(p.loop_indices)].mean(0); uv[list(p.loop_indices)] *= .35 if mi[p.material_index] == 'hutthatch' or c[2] > 2.4 else .5 if c[2] < .015 else 1
    b.data.foreach_set('uv', uv.ravel()); bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.uv.select_all(action='SELECT'); bpy.ops.uv.pack_islands(margin=.0025, rotate=True, shape_method='CONCAVE'); bpy.ops.object.mode_set(mode='OBJECT')
    b = me.uv_layers['Bake']; uv = np.empty(len(me.loops) * 2, np.float32); b.data.foreach_get('uv', uv); uv = uv.reshape(-1, 2); uv = uv / uv.max(0); uv[:, 0] = .002 + uv[:, 0] * .996; uv[:, 1] = .19 + uv[:, 1] * .808; b.data.foreach_set('uv', uv.ravel())
    im = bpy.data.images.new('hutin', 1024, 1024, float_buffer=True); im.colorspace_settings.name = 'Non-Color'
    for m in me.materials: t = m.node_tree.nodes.new('ShaderNodeTexImage'); t.image = im; m.node_tree.nodes.active = t; [setattr(n, 'select', n == t) for n in m.node_tree.nodes]
    me.uv_layers['UVMap'].active_render = True; me.uv_layers.active = me.uv_layers['Bake']; sc.render.bake.margin = 6; sc.cycles.use_denoising = True; bpy.ops.object.bake(type='COMBINED', use_clear=True); a = np.empty(1024 * 1024 * 4, np.float32); im.pixels.foreach_get(a); a = a.reshape(1024, 1024, 4)[..., :3]
    lo = a[195:]; print('light: median', np.median(lo, (0, 1)), '99%', np.percentile(lo, 99, (0, 1)), 'max', lo.max())
    np.save(os.path.join(PARTS, 'room_light.npy'), a); me.calc_loop_triangles(); T = np.array([list(t.loops) for t in me.loop_triangles]); li = np.empty(len(me.loops), int); me.loops.foreach_get('vertex_index', li); np.savez(os.path.join(PARTS, 'room.npz'), v=lwh(room), loop=li, tri=T, uv=uv)
    # flat pictures of the same room for far houses: through the door, and through a window
    sc.cycles.samples = 128; sc.render.image_settings.file_format = 'OPEN_EXR'; sc.render.image_settings.color_depth = '32'
    for n, c, t, size, k in (('far_door', (6, .0, 1.25), (0, .0, .90), (104, 184), 1.78), ('far_win', (4.6, 3.86, 1.55), (-.25, .16, 1.33), (92, 100), .60)): shot(os.path.join(PARTS, n + '.exr'), c, t, size, k)
    # light to picture: soft shoulder, so the wall behind the lantern does not turn to a flat patch
    ex = lambda n: (lambda i: (setattr(i.colorspace_settings, 'name', 'Non-Color'), np.array(i.pixels[:], np.float32).reshape(i.size[1], i.size[0], 4)[..., :3])[1])(bpy.data.images.load(os.path.join(PARTS, n + '.exr')))
    d, w = ex('far_door'), ex('far_win'); a[:190] = 0; a[3:187, 3:107] = d * 4.2; a[3:103, 113:205] = w * 4.2; a[3:187, 210:1021] = np.array([.09, .034, .011]); a[3:187, 700:1021] = np.array([1.2, .55, .20]); v = 1 - np.exp(-a / LMAX); v = np.where(v < .0031308, v * 12.92, 1.055 * np.maximum(v, 1e-6) ** (1 / 2.4) - .055)
    im = bpy.data.images.new('out', 1024, 1024); im.colorspace_settings.name = 'Non-Color'; px = np.ones((1024, 1024, 4), np.float32); px[..., :3] = np.clip(v, 0, 1); im.pixels.foreach_set(px.ravel()); im.filepath_raw = os.path.join(TEXD, 'hutin.png'); im.file_format = 'PNG'; im.save(); print('saved hutin')
