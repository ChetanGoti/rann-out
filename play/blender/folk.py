# The people of Kutch: fifteen persons, each a human from MPFB (output CC0) dressed by our own cloth, hung in a simulation.
# Needs MPFB, so not --factory-startup. BLENDER_USER_RESOURCES and DATA must point at a profile with MPFB 2 and its assets.
#   Blender -b --python folk.py -- kaka mithi        builds these persons into build/folk/*.blend and build/tex/folk_*.png
#   Blender -b --python folk.py -- pack              joins every built person into build/folk.glb
#   Blender -b --python folk.py -- look <dir> [who]  line-up, faces and poses as pictures
import sys, os, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from folk_body import *
from folk_out import *
from folk_who import WHO
import folk_who

OUT = os.environ.get('OUT') or os.path.join(HERE, 'build')
NEAR, FAR = 7900, 1190


def build(name, size=1024, over_=2):
    t0 = time.time()
    old = os.path.join(OUT, 'folk', name + '.blend')
    if os.path.exists(old):      # a build that fails must not leave an older person for the pack
        os.remove(old)
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o)
    spec = WHO[name]
    H = human(spec)
    B = Body(H)
    F = face_marks(B)
    if spec.get('beard'):
        spec['grow'] = beard_zone(F, spec['beard'])
    parts = [p for p in spec['make'](B, F, spec) if p is not None]
    print('MADE', name, round(time.time() - t0, 1), {p.name: p.low.ntri() * (2 if p.mirror else 1) for p in parts}, 'TRIS', sum(p.low.ntri() * (2 if p.mirror else 1) for p in parts))
    tot = lambda: sum(p.low.ntri() * (2 if p.mirror else 1) for p in parts)
    for _ in range(4):      # keep to the budget: the big pieces of cloth give way first
        if tot() <= NEAR - 30:
            break
        big = [p for p in parts if p.low.ntri() > 700 and p.name != 'head' and getattr(p, 'unique', None) is None]
        s = sum(p.low.ntri() for p in big)
        k = max(.35, (s - (tot() - NEAR + 60)) / s)
        for p in big:
            m = Mesh(p.low.v, p.low.f, p.low.uv, p.low.w, {'g': p.free})
            if p.high is p.low:
                p.high = p.low.copy()
            p.low = decimate(m, int(m.ntri() * k), H['bones'])
            p.free = np.clip(p.low.at.pop('g'), 0, 1)
    print('TRIS', tot())
    for p in parts:
        if p.low.w is None:
            raise ValueError('no weights on ' + p.name)
        p.low.w = four(p.low.w)
        if p.high is not p.low and 'cav' not in p.high.at:
            cavity(p.high)
    t1 = time.time()
    fill = layout_parts(parts)
    print('ROOM', fill, 'total', round(sum(x[1] for x in fill), 3))
    for p in parts:
        p.full_low, keep = p.low, p.low
        p.low = p.bake
        p.high = p.bake if p.high is keep else p.high
    c, n = bake(parts, size, over_)
    print('BAKED', round(time.time() - t1, 1))
    for p in parts:
        p.low = p.full_low
    os.makedirs(os.path.join(OUT, 'tex'), exist_ok=True)
    os.makedirs(os.path.join(OUT, 'folk'), exist_ok=True)
    dp, np_ = [os.path.join(OUT, 'tex', f'folk_{name}_{k}.png') for k in 'dn']
    save_image(dp, c)
    save_image(np_, n)
    m, green, own = place(parts, H['swap'])
    rig = H['rig']
    lift = -m.v[:, 2].min()
    m.v[:, 2] += lift
    far = far_mesh(parts, H, lift)
    vl = bpy.context.view_layer
    vl.update()
    for x in list(bpy.data.objects):     # helpers of the baking are gone; only the bones stay
        if x is not rig:
            bpy.data.objects.remove(x)
    vl.update()
    for x in [q for q in vl.objects if q]:
        if x:
            x.select_set(x == rig)
    vl.objects.active = rig
    bpy.ops.object.mode_set(mode='EDIT')
    for b in rig.data.edit_bones:
        b.translate(Vector((0, 0, lift)))
    bpy.ops.object.mode_set(mode='OBJECT')
    rig.name = name + '_rig'
    rig.data.name = name + '_rig'
    mat = folk_material(dp, np_)
    for nm, q, g in ((name, m, green), (name + '_far', *far)):
        o = person_mesh(nm, q, g, rig, H['bones'])
        o.data.materials.append(mat)
        ao = shade(o)
        ao = np.clip(.30 + .78 * ao ** .85, 0, 1)
        col = o.data.color_attributes['Color']
        a = np.empty(len(o.data.vertices) * 4, np.float32)
        col.data.foreach_get('color', a)
        a[0::4] = ao
        col.data.foreach_set('color', a)
        print('PERSON', nm, 'tris', len(o.data.polygons), 'points', len(o.data.vertices), 'hip', round(rig.data.bones['pelvis'].head_local.z, 3))
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, 'folk', name + '.blend'), copy=True)
    print('BUILT', name, round(time.time() - t0, 1), 's')
    return rig


def far_mesh(parts, H, lift):
    ms, gr = [], []
    tot = sum(p.low.ntri() * (2 if p.mirror else 1) * p.far for p in parts)
    r = FAR * .985 / tot
    for p in parts:
        if not p.far:
            continue
        m = Mesh(p.low.v, p.low.f, p.low.uv, p.low.w, {'g': p.free})
        want = max(6, int(p.low.ntri() * p.far * r))
        q = decimate(m, want, H['bones'])
        q.w = four(q.w)
        g = q.at.get('g', np.zeros(len(q.v)))
        for k in range(2 if p.mirror else 1):
            z = q if not k else q.mirrored(H['swap'])
            ms.append(Mesh(z.v, z.f, z.uv, z.w))
            gr.append(g)
    m = joined(ms)
    m.v[:, 2] += lift
    return m, np.concatenate(gr)


def load(names):
    """Bring built persons into this file: {name: rig}."""
    out = {}
    for n in names:
        with bpy.data.libraries.load(os.path.join(OUT, 'folk', n + '.blend')) as (src, dst):
            dst.objects = [o for o in src.objects if o in (n, n + '_far', n + '_rig')]
        for o in dst.objects:
            bpy.context.scene.collection.objects.link(o)
        out[n] = bpy.data.objects[n + '_rig']
    return out


def clear():
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o)


def look(dir_, names):
    os.makedirs(dir_, exist_ok=True)
    clear()
    rigs = load(names)
    for n in names:
        bpy.data.objects[n + '_far'].hide_render = True
    stage()
    if 'line' in FLAGS:
        for i, n in enumerate(names):
            pose(rigs[n], {})
            rigs[n].location.x = (i % 8 - 3.5) * 1.08 + (.5 if i > 7 else 0)
            rigs[n].location.y = 0
            rigs[n].hide_render = False
        for row in range((len(names) + 7) // 8):
            for i, n in enumerate(names):
                bpy.data.objects[n].hide_render = i // 8 != row
            shot(f'{dir_}/line{row}.png', (0, -11, 1.25), (0, 0, .90), (1280, 420), 48)
            if 'back' in FLAGS:
                shot(f'{dir_}/back{row}.png', (0, 11, 1.25), (0, 0, .90), (1280, 420), 48)
    for i, n in enumerate(names):
        rigs[n].location = (0, 0, 0)
    for n in names:
        for q in names:
            bpy.data.objects[q].hide_render = q != n
        r = rigs[n]
        if 'body' in FLAGS:
            pose(r, POSES['stand'])
            shot(f'{dir_}/{n}-a.png', (.9, -3.5, 1.3), (0, 0, .94), (560, 960), 60)
            shot(f'{dir_}/{n}-b.png', (-2.3, 2.7, 1.5), (0, 0, .94), (560, 960), 60)
        if 'face' in FLAGS:
            pose(r, {})
            z = r.data.bones['head'].head_local.z + .055
            shot(f'{dir_}/{n}-f.png', (.24, -.95, z + .04), (0, -.05, z), (640, 640), 75)
        if 'side' in FLAGS:
            z = r.data.bones['head'].head_local.z + .055
            shot(f'{dir_}/{n}-s.png', (1.0, -.25, z + .06), (0, -.02, z), (640, 640), 75)
        if 'pose' in FLAGS:
            for k in ('up', 'cross', 'lunge', 'sit', 'side'):
                pose(r, POSES[k])
                b = min((r.pose.bones['ball_' + s].head.z for s in 'lr'))
                r.location.z = -b + .02
                shot(f'{dir_}/{n}-p-{k}.png', (1.7, -3.1, 1.4), (0, 0, .95), (460, 560), 42)
            r.location.z = 0


def pack():
    clear()
    names = [n for n in WHO if os.path.exists(os.path.join(OUT, 'folk', n + '.blend'))]
    rigs = load(names)
    objs = []
    ms = bpy.data.materials.new('folk')
    for n in names:
        rigs[n].location = (0, 0, 0)
        for o in (bpy.data.objects[n], bpy.data.objects[n + '_far']):
            o.data.materials.clear()
            o.data.materials.append(ms)
            objs.append(o)
        objs.append(rigs[n])
    for m in list(bpy.data.materials):
        if m is not ms:
            bpy.data.materials.remove(m)
    ms.name = 'folk'
    bpy.context.view_layer.update()
    for o in list(bpy.context.view_layer.objects):
        o.select_set(False)
    for o in objs:           # each one by name: a person left out of the selection would be missing in the game
        o.select_set(True)
    gone = [o.name for o in objs if not o.select_get()]
    if gone:
        raise ValueError('not selected ' + str(gone))
    bpy.context.view_layer.objects.active = objs[-1]
    path = os.path.join(OUT, 'folk.glb')
    bpy.ops.export_scene.gltf(filepath=path, export_format='GLB', use_selection=True, export_apply=False, export_animations=False, export_skins=True, export_all_influences=False,
                              export_vertex_color='ACTIVE', export_all_vertex_colors=False, export_image_format='NONE', export_yup=True, export_materials='EXPORT', export_def_bones=False, export_rest_position_armature=True)
    print('EXPORT', path, os.path.getsize(path), len(names), 'persons')
    for n in names:
        print('HIP', n, round(rigs[n].data.bones['pelvis'].head_local.z, 4), 'tris', len(bpy.data.objects[n].data.polygons), len(bpy.data.objects[n + '_far'].data.polygons), 'height', round(max(v.co.z for v in bpy.data.objects[n].data.vertices), 3))


if __name__ == '__main__':
    a = sys.argv[sys.argv.index('--') + 1:]
    FLAGS = {x[1:] for x in a if x.startswith('+')}
    a = [x for x in a if not x.startswith('+')]
    if a[0] == 'dry':       # only make the parts, to find mistakes fast
        import traceback
        for n in a[1:] or list(WHO):
            for o in list(bpy.data.objects):
                bpy.data.objects.remove(o)
            try:
                S = WHO[n]
                H = human(S)
                B = Body(H)
                F = face_marks(B)
                S['grow'] = beard_zone(F, S['beard']) if S.get('beard') else None
                ps = S['make'](B, F, S)
                for p in ps:
                    if p.low.w is None:
                        raise ValueError('no weights ' + p.name)
                    if not np.isfinite(p.low.v).all() or not len(p.low.f):
                        raise ValueError('bad mesh ' + p.name)
                print('DRY', n, 'ok', sum(p.low.ntri() * (2 if p.mirror else 1) for p in ps), {p.name: p.low.ntri() * (2 if p.mirror else 1) for p in ps}, 'marks', {k: np.round(x, 3).tolist() for k, x in F.items() if k in ('ex', 'ez', 'nz', 'nw', 'mw', 'mz', 'chin', 'bz')})
            except Exception:
                print('DRY', n, 'FAILED', traceback.format_exc()[-900:])
    elif a[0] == 'pack':
        pack()
    elif a[0] == 'look':
        look(a[1], a[2:] or [n for n in WHO if os.path.exists(os.path.join(OUT, 'folk', n + '.blend'))])
    else:
        for n in a:
            build(n, over_=1 if 'draft' in FLAGS else 2)
        if 'see' in FLAGS:
            FLAGS |= {'body', 'face'}
            look(os.environ['SHOTS'], a)
