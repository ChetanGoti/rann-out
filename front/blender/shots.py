# The four flights of the front page: lorry, noon, sunset, moon. Build the models first (play/blender/build.sh).
# blender -b --factory-startup -P shots.py -- <flight> <out> <width> <height> <samples> <number of places> <places, from 0, with commas>
import sys, os, time, random; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from kit import *; import look
O = lambda k, d: float(os.environ.get(k, d))   # small trials can change a number from outside
A = sys.argv[sys.argv.index('--') + 1:]; name, out, w, h, spp = A[0], A[1], int(A[2]), int(A[3]), int(A[4]); NF = int(A[5]); IX = [int(x) for x in A[6].split(',')]; tall = h > w; BIG = os.environ.get('BIG', '1') == '1'
t0 = time.time(); sc = start(w, h, spp, .03); L = lambda a, b, k: a + (b - a) * k; E_ = lambda k: k * k * (3 - 2 * k); V = lambda a, b, k: tuple(L(p, q, k) for p, q in zip(a, b))
def fill(p, to, size, col, power, parent=None, ground=True):  # light thrown back by the salt: seen on things, not itself
    l = bpy.data.objects.new('fill', bpy.data.lights.new('fill', 'AREA')); sc.collection.objects.link(l); l.location = p; l.rotation_euler = (Vector(to) - Vector(p)).to_track_quat('-Z', 'Y').to_euler(); l.data.shape = 'DISK'; l.data.size = size; l.data.color = col; l.data.energy = power; l.visible_camera = False; l.visible_glossy = False; l.parent = parent
    if not ground:   # the salt is left out: the edge of the lamp would show on it as a line
        c = bpy.data.collections.new('not_lit'); [c.objects.link(o) for o in bpy.data.objects if o.name.split('.')[0] in ('salt', 'brine')]; l.light_linking.receiver_collection = c; [setattr(x.light_linking, 'link_state', 'EXCLUDE') for x in c.collection_objects]
    return l
def crew(e, deck=4.46):
    for who, mv, l, w_, yw in (('dj', 'cheer', -2.9, 0, 0), ('dance_a', 'dance_a', -.6, -.75, -.5), ('dance_b', 'dance_b', -1.4, .7, .6), ('dance_c', 'dance_c', .5, .5, .2), ('friend_a', 'clap', .6, -.6, -.2)): person(who, mv, w_, -l, deck, yw, e)
if name == 'lorry':    # morning: the lorry hangs in the air in front of the sun
    sky(O('EL', 10), O('AZ', 74), dust=.9, cloud_far=(3.4, 3.3, 4.2), cloud_sun=(24, 13, 7), clouds=1.); salt(puddle=-.055); fill((-9, -15, -.5), (0, 0, 5), 14, (1, .80, .62), O('FILL', 8000)); e = djlorry(0, 0, .95, 3.1); crew(e); friend('load_flags', -19, 26, .8); friend('load_dj', 15, 38, 1.0); friend('load_quilts', -33, 40, .8); friend('load_tank', 27, 55, .9); hills(6500, pi + .35); dust(-6, 9, .95, 34, 13, 5, .22, 3); dust(-18, 28, .8, 26, 9, 5, .25, 5); dust(-32, 42, .8, 26, 9, 5, .25, 6)
    dress_materials(lamps=7); ev = O('EV', -.2)
    def at(k): e.location = (1.2 * k, -.8 * k, 2.2 + .5 * math.sin(k * pi)); e.rotation_euler = (L(-.16, -.05, k), .05, L(.98, .90, k)); q = E_(k); cam(V((7.5, -20.5, .5), (-2.2, -18.5, .75), q), (.4 if tall else -3.9, 0, 4.6 if not tall else 5.0), 30 if not tall else 22, 8, 19)
if name == 'noon': HILL[:] = [.55, .55, .62]
if name == 'sunset': HILL[:] = [.10, .07, .10]
if name == 'noon':     # the gang from the air, then down among them
    sky(O('EL', 25), O('AZ', -75), dust=.5, cloud_far=(6, 6.4, 7.6), cloud_sun=(14, 12, 10), clouds=.9); salt(puddle=-.06); R = random.Random(4); N = ['load_flags', 'load_quilts', 'load_dj', 'load_lelo', 'load_didi', 'load_thepla', 'load_tank', 'load_bare']; n = 0; cars = [oont(0, 0, .25)]; trail = [dust(.3, 2.2, .25, 34, 10, 4.4, .6, 1)]
    for r in range(1, 6):
        for c in range(-r, r + 1, 2):
            x = c * 6.2 + R.uniform(-2, 2); y = r * 11 + R.uniform(-3, 3); ya = .25 + R.uniform(-.09, .09); n += 1; q = djlorry(x, y, ya) if n == 5 else friend(N[n % 8], x, y, ya); n == 5 and crew(q); cars.append(q)
            trail.append(dust(x + .4, y + 2.4, ya, 28, 9, 4, .5, n + 2)) if n in (1, 2, 3, 6, 8) else None
    hills(7000, pi + .3); dress_materials(lamps=1.5); ev = O('EV', -.8); home = [(o, o.location.copy()) for o in cars + trail]
    def at(k):
        for i, (o, p) in enumerate(home): o.location = p + Vector((-math.sin(-.25), -math.cos(.25), 0)) * (26 * k + 1.5 * math.sin(i * 2.1 + k * 3))
        q = E_(k); cam(V((-3, -2, 34), (-7.5, -40, 2.1), q), V((2, 14, 0), (4 if not tall else 6.4, -10 if not tall else -14, 1.2), q), L(26, 32, q) if not tall else L(22, 28, q))
if name == 'sunset':   # one truck on a mirror, the sun on the edge
    sky(2.2, 7, dust=2.4, cloud_far=(1.6, 1.25, 2.1), cloud_sun=(30, 11.5, 4.2), clouds=1.); salt(puddle=.036, wet=.05); o = oont(1.6, 0, 1.15); hills(6500, pi - .42); person('friend_b', 'idle', -2.2, .8, .03, 2.6)
    fill((-3, -13, 1.5), (1, 0, 1), 9, (1, .66, .52), O('FILL', 700), ground=O('GR', 0) > 0); dress_materials(lamps=3); ev = O('EV', .25)
    def at(k): q = E_(k); cam(V((-5.5, -19, .55), (1.4, -11.5, .95), q), V((.8, 0, 1.6), (.5, 0, 1.35), q), 34 if not tall else 24, 5.6, 14)
if name == 'moon':     # the party
    night(21, -9, .8); salt(puddle=-.03, wet=.02); e = djlorry(0, 0, .55); crew(e); R = random.Random(8); N = ['load_flags', 'load_quilts', 'load_dj', 'load_lelo', 'load_didi', 'load_thepla', 'load_tank', 'load_bare']
    for i in range(12):
        a = -1.75 + i * .30; rr = 19 + R.uniform(-1.5, 2.5)
        if abs(a - .2) > .16: friend(N[i % 8], math.sin(a) * rr, math.cos(a) * rr * .85 + 3, -a + R.uniform(-.25, .25))
    P = [('dance_a', 'dance_a'), ('dance_b', 'dance_b'), ('dance_c', 'dance_c'), ('friend_a', 'cheer'), ('friend_b', 'dance_a'), ('didi', 'selfie'), ('lelo', 'dance_c'), ('mithi', 'clap'), ('tank', 'dance_b'), ('thepla', 'clap'), ('worker_a', 'dhol'), ('worker_b', 'dance_a')]
    for i, (a, b) in enumerate(P): t = -.95 + i * .19; person(a, b, math.sin(t) * (7.5 + (i % 3) * 1.3) + 1.2, -math.cos(t) * (7.6 + (i % 3) * 1.2), 0, R.uniform(-1, 1) + (0 if i % 4 else pi))
    C = [(1, .10, .06), (.18, .26, 1), (1, .50, .10), (1, .80, .5)]; sp = [beam(e, (x, -l, y), (x * 9 + (i % 2 - .5) * 10, -l + (13 if l < -1 else -8), 27 + (i % 3) * 4), C[i % 4], .55, 1.7) for i, (x, y, l) in enumerate([[-.95, 6.78, -3.87], [-.32, 6.78, -3.87], [.32, 6.78, -3.87], [.95, 6.78, -3.87], [1.3, 6.78, -.6], [-1.3, 6.78, -.6], [.7, 6.78, .85], [-.7, 6.78, .85]])]; HILL[:] = [.012, .016, .03]
    for i, (x, l) in enumerate(((2.6, .4), (2.6, -2.6), (.8, 5.), (-.8, 5.))): spot(e, (x if abs(x) > 2 else x, -l if abs(x) > 2 else -4.2, 4.6), (x * 3.2 if abs(x) > 2 else x * 4, -l if abs(x) > 2 else -11, 0), (1, .74, .48) if i < 2 else C[i % 4], O('SPOT', 1500), 95, 1.)
    air(0, 6, 80, 80, 34, O('AIR', .0016)); fill((-6, -14, 7), (0, -2, 2), 5, (1, .72, .46), O('FILL', 600)); dress_materials(lamps=26); ev = O('EV', .95)
    def at(k): q = E_(k); a = L(-.42, .5, q); r = L(23, 18, q); cam((math.sin(a) * r, -math.cos(a) * r, L(1.1, 2.0, q)), (0, 2, 4.7 if not tall else 5.2), 27 if not tall else 21); [setattr(s, 'rotation_euler', Euler((s.rotation_euler.x, s.rotation_euler.y, s['z'] + .5 * math.sin(k * 5 + i)))) for i, s in enumerate(sp)]
    for s in sp: s['z'] = s.rotation_euler.z
import numpy as np, OpenImageIO as oi
PUNCH = dict(lorry=.8, noon=.85, sunset=.8, moon=.7)[name]; HZ = 1 / 14000. if name != 'moon' else 0
def small_(f, g, W_, H_): b = oi.ImageBuf(f); q = oi.ImageBufAlgo.resize(b, filtername='lanczos3', roi=oi.ROI(0, W_, 0, H_, 0, 1, 0, 3)); q.write(g)
for i in IX:
    k = i / (NF - 1); t1 = time.time(); big = BIG and i % 12 == 0; m = 2 if big else 1; sc.render.resolution_x, sc.render.resolution_y = w * m, h * m; sc.cycles.samples = spp if not big else max(48, spp * 2 // 3); bpy.context.scene.cycles.dicing_rate = O('DS', 1.) if not big else O('DICE', 3.4); sc.cycles.use_auto_tile = big; sc.cycles.tile_size = 1024; sc.cycles.denoising_use_gpu = not big
    sc.frame_set(int(8 + k * 60)); at(k); f = out + f'-{i:03d}'; exr = out + f'-t{os.getpid()}.exr'; shoot(exr)
    if not look.whole(exr): print('BROKEN', name, i, flush=True); os.rename(exr, out + f'-broken-{i:03d}.exr'); continue
    d = f + ('-x' if big else '') + '.png'; look.develop(exr, d, ev, HZ, punch=PUNCH)
    if big: small_(d, f + '.png', w, h)
    z = look.read(exr)[1]; q_ = 8 * m; b = z.shape[0] // q_ * q_, z.shape[1] // q_ * q_; d = np.clip(4. / np.maximum(z[:b[0], :b[1]].reshape(b[0] // q_, q_, b[1] // q_, q_).min((1, 3)), 4.), 0, 1) ** .5; q = oi.ImageBuf(oi.ImageSpec(d.shape[1], d.shape[0], 1, 'uint8')); q.set_pixels(oi.ROI(), d.astype(np.float32)[..., None]); q.write(f + '-z.png'); print('RENDER', name, i, 'big' if big else '', round(time.time() - t1, 1), 'of', round(time.time() - t0, 1), flush=True)
