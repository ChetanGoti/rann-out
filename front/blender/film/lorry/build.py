# Builds the film lorry from nothing. Blender -b --factory-startup -P build.py -- <out folder> [quick]
import bpy, sys, os, json, time; HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); sys.dont_write_bytecode = True
A = sys.argv[sys.argv.index('--') + 1:]; OUT = os.path.abspath(A[0]); os.makedirs(OUT, exist_ok=True); t0 = time.time()
import art; art.paint_all(os.path.join(OUT, 'tex'))
bpy.ops.wm.read_factory_settings(use_empty=True)
import geo, mats; from geo import *; geo.MAT.update(mats.build(os.path.join(OUT, 'tex')))
import cab, body
def coll(n): c = bpy.data.collections.new(n); sc.collection.children.link(c); return c
def place(me, m, c, name, parent=None):
    o = bpy.data.objects.new(name, me); o.matrix_world = m; c.objects.link(o)
    if parent: o.parent = parent
    return o
sc = bpy.context.scene; uniq = {}; shown = {}
def group(name, meshname):
    """Everything made since the last call becomes one hidden collection: a merged body and light copies of the shared pieces."""
    parts = merge(PARTS, meshname); c = coll(name); uniq[meshname] = tris(parts.data); n = uniq[meshname]; place(parts.data, Matrix.Identity(4), c, meshname)
    for o, m in INST: place(o.data, m, c, o.name.split('.')[0]); uniq[o.data.name] = uniq.get(o.data.name) or tris(o.data); n += uniq[o.data.name]
    print(name, 'parts', len(PARTS), 'copies', len(INST), 'shown', n, round(time.time() - t0, 1), flush=True); PARTS.clear(); INST.clear(); shown[name] = n; return c
cab.build(); body.build_base(); base = group('lorry_base', 'lorry_body'); W = body.WHEEL[0]; uniq[W.data.name] = tris(W.data)
cones = body.build_dj(); fixed = group('djlorry_fixed', 'dj_body')
import drum; drum.build_drum(); drumc = group('drumlorry_fixed', 'drum_body')
def lorry(name, cols):
    main = coll(name); root = bpy.data.objects.new(name, None); main.objects.link(root); root.empty_display_size = 2; n = 0
    for c in cols: f = bpy.data.objects.new(c.name, None); f.instance_type = 'COLLECTION'; f.instance_collection = c; main.objects.link(f); f.parent = root; n += shown[c.name]
    for i, (l, w, t) in enumerate(body.WHEELS): place(W.data, T(l, w, .5) @ (Matrix.Rotation(pi, 4, 'Z') if t else Matrix.Identity(4)), main, 'lorry_wheel_%d' % i, root); n += uniq[W.data.name]
    root['drives'] = '-Y at yaw 0, metres, foot of the wheels at z 0'; return main, root, n
dmain, droot, dn = lorry('drumlorry', [base, drumc]); main, root, n = lorry('djlorry', [base, fixed])
for i, (o, m) in enumerate(cones): c = place(o.data, m, main, 'dj_cone_%02d' % i, root); c['radius'] = body.SPOTS[i][1]; uniq[o.data.name] = tris(o.data); n += uniq[o.data.name]
root['cones'] = len(cones); root['deck'] = body.DH; root['lights'] = json.dumps(body.LIGHTS)
keep = {o for c in (base, fixed, drumc, main, dmain) for o in c.objects}; [bpy.data.objects.remove(o) for o in list(bpy.data.objects) if o not in keep]
for c in (base, fixed, drumc): sc.collection.children.unlink(c)
bpy.data.orphans_purge(do_recursive=True); mb = sum(len(me.vertices) for me in bpy.data.meshes)
print('TRIS in the file', sum(uniq.values()), 'dj lorry as shown', n, 'drum lorry as shown', dn, 'verts', mb, 'materials', len(bpy.data.materials)); print('CONES', len(cones)); print('BIG', sorted(uniq.items(), key=lambda x: -x[1])[:22])
for i in bpy.data.images:   # inside the file, and no trace of where it was made
    if i.filepath:
        n = os.path.basename(i.filepath); i.pack(); i.filepath_raw = '//tex/' + n
        for p in i.packed_files: p.filepath = '//tex/' + n
q = os.path.join(OUT, 'lorry.blend'); bpy.data.libraries.write(q, {sc}, path_remap='NONE', fake_user=True, compress=True); print('SAVED', os.path.getsize(q) // 1000000, 'MB', round(time.time() - t0, 1))   # only the scene and what it uses: no window layout, no paths
