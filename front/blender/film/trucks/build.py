# Builds the film trucks from nothing.  Blender -b --factory-startup -P build.py -- <out folder> [part,part...]
import sys, os, time; sys.dont_write_bytecode = True; HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); A = sys.argv[sys.argv.index('--') + 1:]; OUT = A[0]; ONLY = A[1].split(',') if len(A) > 1 else None
import bpy; bpy.ops.wm.read_factory_settings(use_empty=True)
import geo, tex, fx; from geo import *
t0 = time.time(); os.makedirs(OUT, exist_ok=True); td = os.path.join(OUT, 'tex'); os.makedirs(td, exist_ok=True)
def image(n, make):
    p = os.path.join(td, n + '.png')
    if not os.path.exists(p) or n in os.environ.get('REDO', ''): make()
    im = bpy.data.images.get(n) or bpy.data.images.load(p); im.name = n; im.colorspace_settings.name = 'sRGB' if n.endswith('_d') else 'Non-Color'
    if not im.packed_file: im.pack()
    return im
IMG = {'cloth_d': image('cloth_d', lambda: tex.cloth(td)), 'wear': image('wear', lambda: tex.wear(td))}; IMG['cloth_h'] = image('cloth_h', lambda: tex.cloth(td)); print('TEX', round(time.time() - t0, 1), flush=True)
fx.build(IMG); import front, wheel, dress, loads
def ao(o, dist, others=()):
    sc = bpy.context.scene; use_cycles(24); sc.world = sc.world or bpy.data.worlds.new('w'); sc.world.light_settings.distance = dist; me = o.data; a = me.color_attributes.get('AO') or me.color_attributes.new('AO', 'FLOAT_COLOR', 'POINT'); me.color_attributes.active_color = a
    for x in bpy.data.objects: x.hide_render = not (x is o or x in others); x.select_set(x is o)
    bpy.context.view_layer.objects.active = o; sc.render.bake.target = 'VERTEX_COLORS'; bpy.ops.object.bake(type='AO')
JOB = {'truck_body': lambda: front.body(), 'truck_wheel': lambda: [wheel.wheel()], 'truck_caliper': lambda: [wheel.caliper()], 'oont_load': dress.oont_load, 'oont_dress': dress.oont_dress, **{'load_' + k: f for k, f in loads.ALL.items()}}
done = {}
LESS = dict(quiltj=.36, rope=.5, tassel=.5, cone=.5, bc=.5, bb=.5, drumj=.55, tif=.6, awn=.5, orange=.5, gar=.5, flag=.5, umb=.6, hem=.5, thp=.6, jerry=.6, horn=.6); LESS_OONT = dict(quiltj=.5, tassel=.62, blanket=.6, rope=.6, jerry=.7, hem=.6, pen=.7); LESS_BODY = dict(tassel=.5, bed=.6)
for k, f in JOB.items():
    if ONLY and k not in ONLY and not (k.startswith('load_') and 'loads' in ONLY): continue
    t = time.time(); P_ = f(); cnt = {}
    for q in P_:
        for z in (q if isinstance(q, (list, tuple)) else [q]): cnt[z.name.split('.')[0]] = cnt.get(z.name.split('.')[0], 0) + tris(z)
    for q in P_:  # soft goods keep their look with far fewer triangles
        for z in (q if isinstance(q, (list, tuple)) else [q]):
            f_ = (LESS_OONT if k.startswith('oont') else LESS if k.startswith('load') else LESS_BODY).get(z.name.split('.')[0])
            if f_ and tris(z) > 300: mod(z, 'DECIMATE', ratio=f_)
    if k == 'truck_body': [print('LOWPART', z.name, len(z.data.vertices)) for q in P_ for z in (q if isinstance(q, (list, tuple)) else [q]) if min((v.co.z for v in z.data.vertices), default=1) < .15]
    cnt and print('HEAVY', sorted(cnt.items(), key=lambda x: -x[1])[:18 if k == 'truck_body' else 6]); o = join(P_, k); o['film'] = k
    for m in list(o.data.materials):
        if m is None: print('NONE MATERIAL', k, sum(p.material_index == list(o.data.materials).index(None) for p in o.data.polygons))
    ao(o, dict(truck_body=.22, truck_wheel=.05).get(k, .12), [done['truck_body']] if k.startswith(('oont_', 'load_')) and 'truck_body' in done else ()); done[k] = o; print('TRIS', k, tris(o), 'VERTS', len(o.data.vertices), 'seconds', round(time.time() - t, 1), flush=True)
for o in [o for o in bpy.data.objects if o not in list(done.values())]: bpy.data.objects.remove(o)
# roots: one empty at the ground centre for each asset, drives towards -Y, metres
C = bpy.data.collections.new('FILM_TRUCKS'); bpy.context.scene.collection.children.link(C)
def T(l, w, h): return Matrix.Translation(Vector((w, -l, h)))
root = bpy.data.objects.new('ROOT_trucks_parts', None); root['use'] = 'Mesh library. Use film_trucks.py to place trucks.'; C.objects.link(root)
for o in done.values(): bpy.context.scene.collection.objects.unlink(o); C.objects.link(o); o.parent = root; o.hide_render = False; o.color = (.56, .262, .046, 1)
blend = os.path.join(OUT, 'trucks.blend' if not ONLY else 'trucks_part.blend'); bpy.ops.outliner.orphans_purge(do_recursive=True); [setattr(im, 'filepath_raw', '//' + im.name + '.png') for im in bpy.data.images]; [setattr(pf, 'filepath', '//' + im.name + '.png') for im in bpy.data.images for pf in im.packed_files]
import tempfile, shutil; tmp = tempfile.mkdtemp(dir='/tmp'); bpy.data.libraries.write(os.path.join(tmp, 'trucks.blend'), {bpy.context.scene, C}, compress=True); shutil.move(os.path.join(tmp, 'trucks.blend'), blend); os.rmdir(tmp)  # only the scene is written, from /tmp, so no home path gets into the file
print('SAVED', os.path.basename(blend), round(os.path.getsize(blend) / 1e6, 1), 'MB in', round(time.time() - t0, 1), flush=True)
