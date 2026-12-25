import bpy, sys, os, addon_utils, traceback
# One step of the build (see build.py), or a quick look at the poses.
HERE = os.path.dirname(os.path.abspath(__file__)); WORK = os.environ.get('FOLK_WORK', HERE + '/work'); sys.path.insert(0, HERE + '/src')
a = sys.argv[sys.argv.index('--') + 1:]
if a[0] == 'cloth':
    import runpy; runpy.run_path(HERE + '/src/textiles.py', run_name='__main__')
if a[0] == 'person':
    addon_utils.enable('bl_ext.user_default.mpfb', default_set=True)
    from film_person import save_person
    out = WORK + '/p'; os.makedirs(out, exist_ok=True)
    for w in a[2:]:
        for o in list(bpy.data.objects): bpy.data.objects.remove(o)
        try: save_person(w, out, int(a[1]))
        except Exception: print('FAILED', w); traceback.print_exc()
if a[0] == 'neutral':       # the body the clips were written for, and the bones of every person drawn as stick men to judge the poses fast
    addon_utils.enable('bl_ext.user_default.mpfb', default_set=True)
    import moves as M, numpy as np
    b = M.Body(); np.save(WORK + '/neutral.npy', b.rig.h); print('NEUTRAL', b.rig.h[1])
if a[0] == 'strip':
    import film_moves as FM, pickle, numpy as np, moves as M
    n = np.load(WORK + '/neutral.npy')
    from film_put import strip
    for x in a[2:]:
        who, mv = x.split('/'); strip(pickle.load(open(WORK + f'/p/{who}.pkl', 'rb')), mv, n, os.path.dirname(WORK) + f'/out/strip-{who}-{mv}.png', [float(q) for q in a[1].split(',')])
if a[0] == 'sim':
    import pickle, numpy as np, time
    from film_sim import dress
    n = np.load(WORK + '/neutral.npy'); os.makedirs(WORK + '/s', exist_ok=True)
    for x in a[1:]:
        who, mv = x.split('/'); t = time.time(); d = pickle.load(open(WORK + f'/p/{who}.pkl', 'rb'))
        try:
            r = dress(d, mv, n, WORK + f'/tmp/{who}-{mv}', wind=((.85, .50, .10), 4.6) if mv == 'idle' else None)
            c = r['c']; pickle.dump(dict(Q=r['Q'], L=r['L'], D=r['D'], H=r['H'], h=r['r'].h, cloth=r['cloth'], sig=r['sig'], sticks=getattr(c, 'sticks', False), drum=getattr(c, 'drum', None), phone=getattr(c, 'phone', None), palm=r['r'].palm, pn=r['r'].pn, hd=r['r'].hd), open(WORK + f'/s/{who}-{mv}.pkl', 'wb'), 4)
            print('SIM', x, round(time.time() - t, 1), flush=True)
        except Exception: print('FAILED', x); traceback.print_exc()
if a[0] == 'dressed':       # strips with the cloth as it hangs
    import film_moves as FM, pickle, numpy as np
    from film_put import strip2
    for x in a[2:]:
        who, mv = x.split('/'); strip2(pickle.load(open(WORK + f'/p/{who}.pkl', 'rb')), pickle.load(open(WORK + f'/s/{who}-{mv}.pkl', 'rb')), os.path.dirname(WORK) + f'/out/hung-{who}-{mv}.png', [float(q) for q in a[1].split(',')])
if a[0] == 'pack':          # pack <file> who/move ...
    import pickle
    from film_put import finish
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.render.fps = 24
    for x in a[2:]:
        who, mv = x.split('/')
        try: finish(pickle.load(open(WORK + f'/p/{who}.pkl', 'rb')), pickle.load(open(WORK + f'/s/{who}-{mv}.pkl', 'rb')), mv, WORK + '/p'); print('PUT', x, flush=True)
        except Exception: print('FAILED', x); traceback.print_exc()
    for i in bpy.data.images:
        if i.source == 'FILE': i.pack(); i.filepath = i.filepath_raw = '//' + os.path.basename(i.filepath)
    bpy.data.orphans_purge(do_recursive=True)
    bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(a[1]), compress=True)
    print('PACKED', a[1], os.path.getsize(a[1]) // 10 ** 6, 'MB', 'TRIS', sum(len(p.vertices) - 2 for m in bpy.data.meshes for p in m.polygons), 'STRANDS', sum(len(c.curves) for c in bpy.data.hair_curves), flush=True)
