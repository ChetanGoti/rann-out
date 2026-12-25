# The vehicle chooser (oont, lelo, didi, thepla, dj, tank, lorry, djlorry at five hours) and the take-apart pictures (parts).
# blender -b --factory-startup -P rides.py -- <name> <out> <width> <height> <samples>
import sys, os, time, random; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from kit import *; import look
O = lambda k, d: float(os.environ.get(k, d))
A = sys.argv[sys.argv.index('--') + 1:]; name, out, w, h, spp = A[0], A[1], int(A[2]), int(A[3]), int(A[4]); KS = [float(x) for x in A[5].split(',')] if len(A) > 5 else None; tall = h > w
t0 = time.time(); sc = start(w, h, spp, .03); L = lambda a, b, k: a + (b - a) * k; E_ = lambda k: k * k * (3 - 2 * k); V = lambda a, b, k: tuple(L(p, q, k) for p, q in zip(a, b))
def crew(e, deck=4.46):
    for who, mv, l, w_, yw in (('dj', 'cheer', -2.9, 0, 0), ('dance_a', 'dance_a', -.6, -.75, -.5), ('dance_b', 'dance_b', -1.4, .7, .6), ('dance_c', 'dance_c', .5, .5, .2), ('friend_a', 'clap', .6, -.6, -.2)): person(who, mv, w_, -l, deck, yw, e)
HOURS = ['morning', 'noon', 'golden', 'sunset', 'moon']
def ride(k):
    if k == 'oont': return oont(0, 0, .72, steer=.18)
    if k == 'djlorry': e = djlorry(0, 0, .72); crew(e); return e
    if k == 'lorry' and 'drumlorry' in globals(): return drumlorry(0, 0, .72)
    if k == 'lorry':
        a = load('lorry'); e = empty('lorry', 0, 0, .72); place(a['lbody'], 'lbody', None, e); place(a['lflag'], 'lflag', None, e)
        for l in (2.48, -1.95):
            for s_ in (1, -1): place(a['lwheel'], 'lw', T(l, s_ * 1.05, .5) @ (Matrix.Rotation(pi, 4, 'Z') if s_ < 0 else Matrix.Identity(4)), e)
        return e
    return friend('load_' + k, 0, 0, .72)
def hour(q):
    for o in [o for o in bpy.data.objects if o.name.startswith('moon')]: bpy.data.objects.remove(o)
    if q == 'moon': night(15, -20, 1.5); HILL[:] = [.012, .016, .03]; return 1.5
    el, az, du, cf, cs, hl, ev = dict(morning=(11, 98, .8, (3.4, 3.3, 4.2), (22, 13, 7.5), [.20, .19, .24], -.35), noon=(38, 112, .4, (6, 6.4, 7.6), (13, 12.4, 11.6), [.55, .55, .62], -1.1), golden=(6, -104, 1.3, (3, 2.4, 3), (24, 12, 6), [.2, .15, .16], -.1), sunset=(2., 16, 2.4, (1.6, 1.25, 2.1), (30, 11.5, 4.2), [.10, .07, .10], .35))[q]
    sky(el, az, dust=du, cloud_far=cf, cloud_sun=cs, clouds=1.); HILL[:] = hl; return ev
big = 'lorry' in name
def fill(p, to, size, col, power):
    l = bpy.data.objects.new('fill', bpy.data.lights.new('fill', 'AREA')); sc.collection.objects.link(l); l.location = p; l.rotation_euler = (Vector(to) - Vector(p)).to_track_quat('-Z', 'Y').to_euler(); l.data.shape = 'DISK'; l.data.size = size; l.data.color = col; l.data.energy = power; l.visible_camera = False; l.visible_glossy = False; return l
if name != 'parts':
    ride(name); salt(puddle=-.018, wet=.02); hills(6500, pi + .30); dress_materials(lamps=5)
    r = 2.2 if name == 'djlorry' else 1.78 if big else 1.; FL = fill((3 * r, -8 * r, 3 * r), (0, 0, 1.2 * r), 3 * r, (1, .74, .5), 1.); cam((1.6 * r, -8.6 * r, .95 * r), ((-1.75 if not tall else -.1) * r, 0, (1.15 if not tall else 1.0) * r + (.75 if big else 0)), 30 if not tall else 25, 6.3, 8.4 * r); KS = KS and [int(x) for x in KS] or list(range(5))
    def at(k):
        global ev
        ev = hour(HOURS[k]); [setattr(m.node_tree.nodes['AIRY'].inputs[0], 'default_value', 0. if k == 4 else .36) for m in bpy.data.materials if m.get('airy')]; FL.data.energy = r * r * [0, 0, 0, O('FS', 150), O('FM', 90)][k]; [setattr(n.inputs['Emission Color'], 'default_value', rgb(*HILL)) for m in bpy.data.materials if m.name.startswith('rock') for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED']
else:   # the same picture as lines, as clay, and finished
    n0 = set(bpy.data.objects); lines = None
    if KS and 0 in [int(x) for x in KS] or not KS: oont_game(0, 0, .72, steer=.18); lines = set(bpy.data.objects) - n0   # the game's light truck: its lines can be read
    n1 = set(bpy.data.objects); ride('oont'); g_ = salt(puddle=-.018, wet=.02); hills(6500, pi + .30); dress_materials(lamps=5); cam((1.6, -8.6, .95), ((-1.75 if not tall else -.1), 0, 1.1), 30 if not tall else 25, 6.3, 8.4); KS = KS and [int(x) for x in KS] or [0, 1, 2]
    SHOWN = [o for o in bpy.data.objects if o.type == 'MESH' and not o.hide_render]
    W = bpy.data.materials.new('wire'); W.use_nodes = True; W['done'] = 1; g = G(W.node_tree); g.n.clear(); wf = g.node('ShaderNodeWireframe', use_pixel_size=True); wf.inputs[0].default_value = .75; lw = g.node('ShaderNodeLayerWeight', i={'Blend': .35}); em = g.node('ShaderNodeEmission', i={'Color': rgb(.30, .46, 1.), 'Strength': g.m('ADD', g.m('MULTIPLY', wf.outputs[0], 1.1), g.m('MULTIPLY', lw.outputs['Facing'], .10))}); q_ = g.node('ShaderNodeOutputMaterial'); g.l.new(em.outputs[0], q_.inputs['Surface'])
    K = bpy.data.materials.new('clay'); K.use_nodes = True; K['done'] = 1; bb = next(n for n in K.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'); bb.inputs['Base Color'].default_value = rgb(.46, .42, .40); bb.inputs['Roughness'].default_value = .85
    def at(k):
        global ev
        ev = hour('golden'); vl = sc.view_layers[0]; vl.material_override = [W, K, None][k]; [setattr(o, 'hide_render', (o not in (lines or ())) if k == 0 else o in (lines or ())) for o in SHOWN]
        if k == 0: w_ = bpy.data.worlds.new('b'); sc.world = w_; w_.use_nodes = True; w_.node_tree.nodes['Background'].inputs[0].default_value = rgb(.004, .005, .012); ev = 1.6
import numpy as np, OpenImageIO as oi
if w * h > 2.6e6: sc.cycles.use_auto_tile = True; sc.cycles.tile_size = 1024; sc.cycles.denoising_use_gpu = False; sc.cycles.dicing_rate = 2.4
for i, k in enumerate(KS):
    t1 = time.time(); sc.frame_set(20); at(k); f = out + '-' + str(k); e = out + f'-t{os.getpid()}.exr'; shoot(e)
    if not look.whole(e) and not (name == 'parts' and k == 0): print('BROKEN', name, k, flush=True); os.rename(e, out + f'-broken-{k}.exr'); continue
    look.develop(e, f + '.png', ev, 1 / 14000. if (name != 'parts' and k < 4) or (name == 'parts' and k == 2) else 0, punch=.8 if k != 4 else .65)
    z = look.read(e)[1]; b = z.shape[0] // 8 * 8, z.shape[1] // 8 * 8; d = np.clip(4. / np.maximum(z[:b[0], :b[1]].reshape(b[0] // 8, 8, b[1] // 8, 8).min((1, 3)), 4.), 0, 1) ** .5; q = oi.ImageBuf(oi.ImageSpec(d.shape[1], d.shape[0], 1, 'uint8')); q.set_pixels(oi.ROI(), d.astype(np.float32)[..., None]); q.write(f + '-z.png'); print('RENDER', name, k, round(time.time() - t1, 1), 'of', round(time.time() - t0, 1), flush=True)
