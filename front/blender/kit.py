# Film-quality desert for the front page: true salt relief, physical sky, volume dust, the game's own models.
import bpy, math, os, sys, json
import numpy as np
from mathutils import Vector, Matrix, Euler
B = os.environ.get('MODELS', os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../play/blender/build')) + '/'
pi = math.pi
def start(w=1280, h=720, spp=96, thr=.02):
    bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene; sc.render.engine = 'CYCLES'
    p = bpy.context.preferences.addons['cycles'].preferences; p.compute_device_type = 'METAL'; p.get_devices()
    for d in p.devices: d.use = d.type == 'METAL'
    c = sc.cycles; c.device = 'GPU'; c.samples = spp; c.use_adaptive_sampling = True; c.adaptive_threshold = thr; c.use_denoising = True; c.denoiser = 'OPENIMAGEDENOISE'
    try: c.denoising_use_gpu = True
    except Exception: pass
    c.max_bounces = 7; c.diffuse_bounces = 3; c.glossy_bounces = 4; c.transmission_bounces = 6; c.volume_bounces = 2; c.transparent_max_bounces = 12; c.sample_clamp_indirect = 6; c.caustics_reflective = c.caustics_refractive = False
    for a, v in (('volume_biased', True), ('volume_step_rate', 4.), ('volume_max_steps', 96)):
        try: setattr(c, a, v)
        except Exception as x: print('slot', a, x)
    sc.render.resolution_x, sc.render.resolution_y = w, h; sc.render.use_persistent_data = True; sc.view_settings.view_transform = 'Raw'
    vl = sc.view_layers[0]; vl.use_pass_z = True; vl.use_pass_mist = False
    im = sc.render.image_settings
    try: im.media_type = 'MULTI_LAYER_IMAGE'
    except Exception: pass
    im.file_format = 'OPEN_EXR_MULTILAYER'; im.color_depth = '16'; im.exr_codec = 'DWAA'
    return sc
class G:
    """Tiny helper to write shader graphs."""
    def __init__(s, tree): s.t = tree; s.n = tree.nodes; s.l = tree.links
    def node(s, kind, **k):
        n = s.n.new(kind); ins = k.pop('i', {})
        for a, v in k.items(): setattr(n, a, v)
        for a, v in ins.items(): s.put(n.inputs[a], v)
        return n
    def put(s, sock, v):
        if hasattr(v, 'links') or isinstance(v, bpy.types.NodeSocket): s.l.new(v, sock)
        else: sock.default_value = v
    def m(s, op, a, b=0., c=0., clamp=False):
        n = s.n.new('ShaderNodeMath'); n.operation = op; n.use_clamp = clamp
        for q, v in zip(n.inputs, (a, b, c)): s.put(q, v)
        return n.outputs[0]
    def vm(s, op, a, b=(0, 0, 0), sc=None):
        n = s.n.new('ShaderNodeVectorMath'); n.operation = op; s.put(n.inputs[0], a); s.put(n.inputs[1], b)
        if sc is not None: s.put(n.inputs['Scale'], sc)
        return n.outputs[0]
    def step(s, a, lo, hi, x):  # smooth step from lo to hi
        n = s.n.new('ShaderNodeMapRange'); n.interpolation_type = 'SMOOTHERSTEP'; s.put(n.inputs['Value'], x); s.put(n.inputs['From Min'], lo); s.put(n.inputs['From Max'], hi); s.put(n.inputs['To Min'], a[0]); s.put(n.inputs['To Max'], a[1]); return n.outputs['Result']
    def noise(s, v, scale, detail=3., rough=.55, col=False, dist=0.):
        n = s.n.new('ShaderNodeTexNoise'); s.put(n.inputs['Vector'], v); s.put(n.inputs['Scale'], scale); s.put(n.inputs['Detail'], detail); s.put(n.inputs['Roughness'], rough); s.put(n.inputs['Distortion'], dist); return n.outputs['Color' if col else 'Fac']
    def edge(s, v, scale, rnd=1.):
        n = s.n.new('ShaderNodeTexVoronoi'); n.feature = 'DISTANCE_TO_EDGE'; s.put(n.inputs['Vector'], v); s.put(n.inputs['Scale'], scale); s.put(n.inputs['Randomness'], rnd); return n.outputs['Distance']
    def mix(s, f, a, b):
        n = s.n.new('ShaderNodeMix'); n.data_type = 'RGBA'; s.put(n.inputs[0], f); s.put(n.inputs[6], a); s.put(n.inputs[7], b); return n.outputs[2]
def rgb(*c): return (*c, 1.)
def sky(el, az, strength=.1, dust=1.6, disc=True, size=.6, clouds=.85, cloud_far=(3.2, 2.6, 3.1), cloud_sun=(16., 8.6, 4.4)):
    """Physical sky. el, az in degrees; az 0 = sun straight down -Y (ahead of a truck)."""
    w = bpy.data.worlds.new('w'); bpy.context.scene.world = w; w.use_nodes = True; g = G(w.node_tree); g.n.clear()
    t = g.node('ShaderNodeTexSky'); 
    for k in ('MULTIPLE_SCATTERING', 'NISHITA'):
        try: t.sky_type = k; break
        except Exception: pass
    t.sun_elevation = math.radians(el); t.sun_rotation = math.radians(az); t.sun_disc = disc; t.sun_size = math.radians(size); t.altitude = 0
    for a, v in (('aerosol_density', dust), ('dust_density', dust), ('air_density', 1.), ('ozone_density', 1.6)):
        try: setattr(t, a, v)
        except Exception: pass
    D = g.node('ShaderNodeTexCoord').outputs['Generated']; sp = g.node('ShaderNodeSeparateXYZ', i={'Vector': D}); zz = g.m('MAXIMUM', sp.outputs['Z'], 0.); uv = g.vm('SCALE', g.vm('MULTIPLY', D, (1, 1, 0)), sc=g.m('DIVIDE', 1., g.m('ADD', zz, .10))); wv = g.vm('ADD', g.vm('MULTIPLY', uv, (.55, 1.5, 1)), g.vm('SCALE', g.noise(uv, .7, 3., .5, True), sc=.9))
    c1 = g.noise(wv, .62, 9., .62); c2 = g.noise(g.vm('ADD', uv, (7, 3, 0)), .28, 3., .5); cov = g.m('MULTIPLY', g.step((0., 1.), .50, .78, g.m('MULTIPLY_ADD', c2, .55, g.m('MULTIPLY', c1, .52))), g.step((0., 1.), .01, .16, zz)); cov = g.m('MULTIPLY', cov, clouds)
    a = math.radians(el); sd = (math.sin(math.radians(az)) * math.cos(a), math.cos(math.radians(az)) * math.cos(a), math.sin(a)); dn = g.node('ShaderNodeVectorMath', operation='DOT_PRODUCT', i={0: D}); dn.inputs[1].default_value = sd; tow = g.m('POWER', g.m('MAXIMUM', g.m('MULTIPLY_ADD', dn.outputs['Value'], .5, .5), 0.), 5.); lit = g.mix(tow, rgb(*cloud_far), rgb(*cloud_sun)); skyc = g.node('ShaderNodeMix', data_type='RGBA', blend_type='MIX'); g.put(skyc.inputs[0], cov); g.put(skyc.inputs[6], t.outputs[0]); g.put(skyc.inputs[7], lit)
    bg = g.node('ShaderNodeBackground', i={'Color': skyc.outputs[2], 'Strength': strength}); o = g.node('ShaderNodeOutputWorld'); g.l.new(bg.outputs[0], o.inputs['Surface']); return w
def salt(size=9000., wet=0., puddle=.0, dice=1.2, white=(.86, .85, .835)):
    """The crust: big plates with crumbled ridges, small plates inside, crystals on everything; water stands in the low ground."""
    me = bpy.data.meshes.new('salt'); n = 60; e = np.sign(np.linspace(-1, 1, n)) * np.abs(np.linspace(-1, 1, n)) ** 3 * size; X, Y = np.meshgrid(e, e); v = np.stack([X.ravel(), Y.ravel(), 0 * X.ravel()], 1); f = [(j * n + i, j * n + i + 1, j * n + n + i + 1, j * n + n + i) for j in range(n - 1) for i in range(n - 1)]; me.from_pydata(v.tolist(), [], f); o = bpy.data.objects.new('salt', me); bpy.context.scene.collection.objects.link(o)
    m = bpy.data.materials.new('saltm'); m.use_nodes = True; m.displacement_method = 'BOTH'; g = G(m.node_tree); g.n.clear(); P = g.node('ShaderNodeNewGeometry').outputs['Position']; flat = g.vm('MULTIPLY', P, (1, 1, 0))
    w1 = g.vm('SCALE', g.vm('SUBTRACT', g.noise(flat, .55, 3., .55, True), (.5, .5, .5)), sc=1.5); w2 = g.vm('SCALE', g.vm('SUBTRACT', g.noise(flat, 5., 3., .6, True), (.5, .5, .5)), sc=.16); q = g.vm('MULTIPLY', g.vm('ADD', g.vm('ADD', flat, w1), w2), (1, 1, 0))
    big = g.edge(q, .62); mid = g.edge(g.vm('ADD', q, (31.7, 12.1, 0)), 1.9); vary = g.noise(flat, .9, 2.); broad = g.noise(flat, .055, 3., .5); clod = g.noise(flat, 17., 5., .68); grain = g.noise(flat, 85., 4., .7); fine = g.noise(flat, 330., 2., .7)
    wid = g.m('MULTIPLY_ADD', vary, .075, .012); r1 = g.step((1., 0.), 0., wid, big); r1 = g.m('POWER', r1, 1.5); r1 = g.m('MULTIPLY', r1, g.m('MULTIPLY_ADD', clod, 1.5, .05)); r2 = g.m('MULTIPLY', g.step((1., 0.), 0., .055, mid), g.step((0., 1.), .42, .62, g.noise(flat, .6, 2.)))
    dish = g.step((0., 1.), 0., .5, big)  # plates sag a little to the middle
    h = g.m('MULTIPLY', r1, .052); h = g.m('ADD', h, g.m('MULTIPLY', r2, .009)); h = g.m('ADD', h, g.m('MULTIPLY', dish, -.012)); h = g.m('ADD', h, g.m('MULTIPLY', clod, .0045)); h = g.m('ADD', h, g.m('MULTIPLY', grain, .0042)); h = g.m('ADD', h, g.m('MULTIPLY', fine, .0016)); land = g.m('MULTIPLY', g.m('SUBTRACT', broad, .5), .22); h = g.m('ADD', h, land)
    d = g.node('ShaderNodeDisplacement', i={'Height': h, 'Midlevel': 0., 'Scale': 1.})
    damp = g.step((1., 0.), -.035 + wet, .03 + wet, h); stain = g.noise(flat, .35, 5., .62); hollow = g.step((1., 0.), .015, .1, big)
    col = g.mix(g.m('MULTIPLY', g.step((0., 1.), .5, .78, stain), .42), rgb(*white), rgb(.70, .65, .59)); col = g.mix(g.m('MULTIPLY', r1, .75, clamp=True), col, rgb(.93, .925, .915)); col = g.mix(g.m('MULTIPLY', g.step((0., 1.), .5, .75, grain), .16), col, rgb(.60, .55, .49)); col = g.mix(g.m('MULTIPLY', damp, .55), col, rgb(.36, .31, .265))
    rough = g.m('SUBTRACT', .62, g.m('MULTIPLY', damp, .36)); b = g.node('ShaderNodeBsdfPrincipled', i={'Base Color': col, 'Roughness': rough, 'IOR': 1.5, 'Specular IOR Level': .5}); out = g.node('ShaderNodeOutputMaterial'); g.l.new(b.outputs[0], out.inputs['Surface']); g.l.new(d.outputs[0], out.inputs['Displacement']); me.materials.append(m)
    s = o.modifiers.new('s', 'SUBSURF'); s.subdivision_type = 'SIMPLE'; s.levels = 0; s.render_levels = 6
    for t, a, v in ((s, 'use_adaptive_subdivision', True), (s, 'adaptive_pixel_size', dice), (o.cycles, 'use_adaptive_subdivision', True), (o.cycles, 'dicing_rate', dice), (bpy.context.scene.cycles, 'dicing_rate', 1.)):
        try: setattr(t, a, v)
        except Exception as x: print('adaptive', a, x)
    bpy.context.scene.cycles.offscreen_dicing_scale = 8; bpy.context.scene.cycles.max_subdivisions = 12
    if puddle is not None:
        wm = bpy.data.meshes.new('water'); wm.from_pydata([(-size, -size, 0), (size, -size, 0), (size, size, 0), (-size, size, 0)], [], [(0, 1, 2, 3)]); wo = bpy.data.objects.new('water', wm); wo.location.z = puddle; bpy.context.scene.collection.objects.link(wo)
        k = bpy.data.materials.new('brine'); k.use_nodes = True; a = G(k.node_tree); a.n.clear(); pp = a.node('ShaderNodeNewGeometry').outputs['Position']; bump = a.node('ShaderNodeBump', i={'Height': a.m('ADD', a.noise(pp, 2.2, 3.), a.m('MULTIPLY', a.noise(pp, 14., 2.), .15)), 'Strength': .06, 'Distance': .02})
        gl = a.node('ShaderNodeBsdfGlossy', i={'Roughness': .015, 'Normal': bump.outputs[0]}); tr = a.node('ShaderNodeBsdfTransparent', i={'Color': rgb(.80, .82, .80)}); fr = a.node('ShaderNodeFresnel', i={'IOR': 1.33, 'Normal': bump.outputs[0]}); mx = a.node('ShaderNodeMixShader'); a.l.new(fr.outputs[0], mx.inputs[0]); a.l.new(tr.outputs[0], mx.inputs[1]); a.l.new(gl.outputs[0], mx.inputs[2]); oo = a.node('ShaderNodeOutputMaterial'); a.l.new(mx.outputs[0], oo.inputs['Surface']); wm.materials.append(k)
    return o
LIB = {}; HILL = [.16, .15, .19]
def load(f):
    if f in LIB: return LIB[f]
    old = set(bpy.data.objects); bpy.ops.import_scene.gltf(filepath=B + f + '.glb'); new = [o for o in bpy.data.objects if o not in old]; LIB[f] = {o.name.split('.')[0]: o for o in new if o.type in ('MESH', 'ARMATURE')}
    for o in new: o.hide_render = True; o.hide_viewport = True
    return LIB[f]
IMG = {}
def tex(n, data=False):
    if n not in IMG: IMG[n] = bpy.data.images.load(B + 'tex/' + n + '.png')
    if data: IMG[n].colorspace_settings.name = 'Non-Color'
    return IMG[n]
def srgb(c): return tuple(x / 12.92 if x <= .04045 else ((x + .055) / 1.055) ** 2.4 for x in c)
COL = dict(trim=(.075, .072, .072), steel=(.13, .13, .135), chrome=(.85, .85, .87), rubber=(.045, .042, .04), rim=(.26, .25, .25), under=(.09, .08, .072), dark=(.03, .03, .032), seat=(.22, .15, .11), rope=(.62, .5, .34), wood=(.36, .22, .12), cream=(.86, .79, .67), red=(.6, .035, .04), indigo=(.105, .125, .42), mirror=(.95, .96, 1), mud=(.58, .43, .33), jeep=(.86, .6, .17), clay=(.56, .29, .18), salt=(.86, .85, .83), rock=(.30, .235, .19), bird=(1, .6, .62), paint=(.655, .515, .355), DefaultMaterial=(.03, .03, .032))
PAINT = dict(dj=(.20, .23, .29), lelo=(.36, .38, .20), didi=(.55, .30, .27), tank=(.36, .17, .10), thepla=(.62, .46, .20), quilts=(.24, .36, .42), flags=(.68, .66, .61), bare=(.42, .34, .26))
def dress_materials(paint=None, lamps=0., dirt=.30):
    """Give the game's named materials real surfaces: paint under clear coat, dust in every hollow, rubber, chrome, glass, cloth."""
    for m in bpy.data.materials:
        k = m.name.split('.')[0]
        if m.get('done') or k in ('saltm', 'brine') or not m.use_nodes: continue
        m['done'] = 1; b = next((x for x in m.node_tree.nodes if x.type == 'BSDF_PRINCIPLED'), None)
        if not b: continue
        g = G(m.node_tree); base = COL.get(k, (.5, .45, .4))
        for l in list(b.inputs['Base Color'].links): g.l.remove(l)
        P = g.node('ShaderNodeTexCoord').outputs['Object']; geo = g.node('ShaderNodeNewGeometry'); Z = g.node('ShaderNodeSeparateXYZ', i={'Vector': P}).outputs['Z']; up = g.node('ShaderNodeSeparateXYZ', i={'Vector': geo.outputs['Normal']}).outputs['Z']; ao = g.node('ShaderNodeVertexColor', layer_name='Color').outputs['Color']
        S = {'paint': (.32, 0, .8), 'chrome': (.16, 1, 0), 'mirror': (.04, 1, 0), 'steel': (.42, .85, 0), 'rim': (.4, .8, .2), 'rubber': (.82, 0, 0), 'trim': (.6, 0, 0), 'dark': (.55, 0, 0), 'under': (.8, 0, 0), 'cloth': (.92, 0, 0), 'sail': (.9, 0, 0), 'rope': (.95, 0, 0), 'red': (.5, 0, .3), 'indigo': (.5, 0, .3), 'cream': (.55, 0, .2), 'lorry': (.42, 0, .45), 'folk': (.8, 0, 0), 'rock': (.95, 0, 0), 'jeep': (.35, 0, .7)}.get(k, (.55, 0, 0)); col = rgb(*base); uv = g.node('ShaderNodeUVMap').outputs[0]
        pic = {'cloth': 'cloth', 'sail': 'cloth', 'lorry': 'lorry_d'}.get(k) or m.get('pic')
        if pic: col = g.node('ShaderNodeTexImage', image=tex(pic), i={'Vector': uv}).outputs['Color']
        if m.get('rgb'): col = rgb(*m['rgb'])
        if k == 'rock':
            b.inputs['Base Color'].default_value = rgb(0, 0, 0); b.inputs['Specular IOR Level'].default_value = 0; b.inputs['Emission Color'].default_value = rgb(*HILL); b.inputs['Emission Strength'].default_value = 1; continue
        if k in ('glass',):
            b.inputs['Base Color'].default_value = rgb(.02, .024, .026); b.inputs['Roughness'].default_value = .03; b.inputs['Transmission Weight'].default_value = .35; b.inputs['IOR'].default_value = 1.5; continue
        if k in ('lamp', 'lens', 'amber', 'tail', 'glow'):
            e = {'lamp': (1, .86, .62), 'lens': (1, .86, .62), 'amber': (1, .45, .08), 'tail': (1, .06, .03), 'glow': (1, .6, .25)}[k]; b.inputs['Base Color'].default_value = rgb(*e); b.inputs['Emission Color'].default_value = rgb(*e); b.inputs['Emission Strength'].default_value = lamps * {'lamp': 1, 'lens': .06}.get(k, .25); b.inputs['Roughness'].default_value = .12; continue
        n1 = g.noise(P, 3.2, 5., .65); n2 = g.noise(P, 38., 4., .7); low = g.step((1., 0.), .25, 1.25, Z); top = g.step((0., 1.), .35, .95, up); du = g.m('MULTIPLY', g.m('ADD', g.m('MULTIPLY', low, .85), g.m('MULTIPLY', top, .5)), g.step((.25, 1.), .32, .66, n1)); du = g.m('MULTIPLY', g.m('MULTIPLY', du, g.m('MULTIPLY_ADD', n2, .8, .55)), dirt * (.35 if k in ('folk', 'rock') else 1.), clamp=True)
        hollow = g.node('ShaderNodeMix', data_type='RGBA', blend_type='MULTIPLY'); hollow.inputs[0].default_value = .8; g.put(hollow.inputs[6], col); g.put(hollow.inputs[7], ao if k != 'folk' else g.node('ShaderNodeSeparateColor', i={'Color': ao}).outputs[0]); g.put(b.inputs['Base Color'], g.mix(du, hollow.outputs[2], rgb(.60, .53, .45)))
        g.put(b.inputs['Roughness'], g.m('ADD', S[0], g.m('MULTIPLY', du, .45), clamp=True)); g.put(b.inputs['Metallic'], g.m('MULTIPLY', S[1], g.m('SUBTRACT', 1., du))); b.inputs['Coat Weight'].default_value = 0
        if S[2]: g.put(b.inputs['Coat Weight'], g.m('MULTIPLY', S[2], g.m('SUBTRACT', 1., du, clamp=True))); b.inputs['Coat Roughness'].default_value = .06
        bmp = g.node('ShaderNodeBump', i={'Height': g.noise(P, 190. if k in ('rubber', 'trim', 'dark') else 60., 3.), 'Strength': .25 if k in ('rubber', 'cloth', 'rope') else .04, 'Distance': .002}); g.put(b.inputs['Normal'], bmp.outputs[0])
def place(src, name, mat=None, parent=None):
    o = bpy.data.objects.new(name, src.data); bpy.context.scene.collection.objects.link(o)
    if mat is not None: o.matrix_local = mat
    if parent: o.parent = parent
    return o
def empty(name, x, y, yaw, z=0.):
    e = bpy.data.objects.new(name, None); bpy.context.scene.collection.objects.link(e); e.location = (x, y, z); e.rotation_euler = (0, 0, yaw); return e
def T(l, w, h): return Matrix.Translation(Vector((w, -l, h)))
def oont(x, y, yaw, steer=0., roll=0., pitch=0., spin=0., z=0.):
    """The hero truck. yaw 0 drives towards -Y."""
    L = load('truck'); e = empty('oont', x, y, yaw, z); b = empty('sprung', 0, 0, 0); b.parent = e; b.rotation_euler = (pitch, roll, 0)
    for p in ('body', 'detail', 'dress', 'load'): place(L[p], p, None, b)
    for l in (1.62, -1.50):
        for s in (1, -1):
            m = T(l, s * .79, .43) @ Matrix.Rotation(steer if l > 0 else 0, 4, 'Z') @ Matrix.Rotation(-spin, 4, 'X') @ (Matrix.Rotation(pi, 4, 'Z') if s < 0 else Matrix.Identity(4)); place(L['wheel'], 'wheel', m, e)
    return e
def friend(load_, x, y, yaw, z=0.):
    L = load('gang'); e = empty(load_, x, y, yaw, z); gb = place(L['gbody'], 'gbody', None, e); key = load_.split('_')[1]
    for sl in gb.material_slots:
        if sl.material and sl.material.name.split('.')[0] == 'paint':
            nm = 'paint.' + key; q = bpy.data.materials.get(nm)
            if not q: q = sl.material.copy(); q.name = nm; q['rgb'] = PAINT[key]
            sl.link = 'OBJECT'; sl.material = q
    if load_ in L: place(L[load_], load_, None, e)
    for l in (1.62, -1.50):
        for s in (1, -1): place(L['gwheel'], 'gwheel', T(l, s * .79, .43) @ (Matrix.Rotation(pi, 4, 'Z') if s < 0 else Matrix.Identity(4)), e)
    return e
def djlorry(x, y, yaw, z=0., beat=0.):
    L = load('djlorry'); W = load('lorry'); e = empty('djl', x, y, yaw, z); place(L['djbody'], 'djbody', None, e); place(L['djflag'], 'djflag', None, e); J = json.load(open(B + 'djlorry.json'))
    for w, h, l, a, r in J['cones']:
        m = Matrix.Translation(Vector((w, -l, h))) @ Matrix.Rotation(a, 4, 'Z') @ Matrix.Scale(r, 4); place(L['djcone'], 'cone', m, e); place(L['djring'], 'ring', m, e)
    for l in (2.48, -1.95):
        for s in (1, -1): place(W['lwheel'], 'lw', T(l, s * 1.05, .5) @ (Matrix.Rotation(pi, 4, 'Z') if s < 0 else Matrix.Identity(4)), e)
    return e
def person(who, move, x, y, z, yaw, parent=None):
    L = load('folk'); load('moves'); rig = L[who + '_rig'].copy(); me = L[who].copy(); bpy.context.scene.collection.objects.link(rig); bpy.context.scene.collection.objects.link(me); rig.hide_render = me.hide_render = False; rig.hide_viewport = me.hide_viewport = False
    e = empty(who, x, y, yaw, z)
    if parent: e.parent = parent
    rig.parent = e; me.parent = rig; rig.location = (0, 0, 0)
    for q in me.modifiers:
        if q.type == 'ARMATURE': q.object = rig
    nm = 'folk.' + who; k = bpy.data.materials.get('F' + who)
    if not k: k = me.material_slots[0].material.copy(); k.name = 'folk.' + who; k['pic'] = f'folk_{who}_d'
    k = next(m for m in bpy.data.materials if m.get('pic') == f'folk_{who}_d'); me.material_slots[0].link = 'OBJECT'; me.material_slots[0].material = k
    a = bpy.data.actions.get(move); ad = rig.animation_data_create(); ad.action = a
    try: ad.action_slot = a.slots[0]
    except Exception as x_: print('slot', x_)
    return e
def night(el, az, glow=1.):
    """A full moon over the desert, with stars and a soft blue air."""
    w = bpy.data.worlds.new('n'); bpy.context.scene.world = w; w.use_nodes = True; g = G(w.node_tree); g.n.clear(); D = g.node('ShaderNodeTexCoord').outputs['Generated']; a, b = math.radians(el), math.radians(az); d = (math.sin(b) * math.cos(a), math.cos(b) * math.cos(a), math.sin(a)); z = g.m('MAXIMUM', g.node('ShaderNodeSeparateXYZ', i={'Vector': D}).outputs['Z'], 0.); dn = g.node('ShaderNodeVectorMath', operation='DOT_PRODUCT', i={0: D}); dn.inputs[1].default_value = d; c = g.m('MAXIMUM', dn.outputs['Value'], 0.)
    base = g.mix(g.m('POWER', g.m('SUBTRACT', 1., z), 5.), rgb(.0045, .009, .026), rgb(.030, .046, .085)); halo = g.m('ADD', g.m('MULTIPLY', g.m('POWER', c, 9.), .045), g.m('MULTIPLY', g.m('POWER', c, 220.), .30)); ex = g.vm('ADD', base, g.vm('SCALE', (.62, .78, 1.), sc=halo))
    st = g.node('ShaderNodeTexVoronoi', i={'Vector': D, 'Scale': 210.}); pick = g.node('ShaderNodeSeparateColor', i={'Color': st.outputs['Color']}); star = g.m('MULTIPLY', g.step((1., 0.), .03, .13, st.outputs['Distance']), g.m('POWER', pick.outputs[0], 9.)); ex = g.vm('ADD', ex, g.vm('SCALE', (.9, .95, 1.1), sc=g.m('MULTIPLY', star, g.m('MULTIPLY', 2.4, g.step((0., 1.), .04, .35, z)))))
    sea = g.step((1., .30), .42, .62, g.noise(g.vm('SCALE', D, sc=62.), 1., 6., .62)); disc = g.m('MULTIPLY', g.step((0., 1.), math.cos(math.radians(1.28)), math.cos(math.radians(1.18)), dn.outputs['Value']), sea); ex = g.vm('ADD', ex, g.vm('SCALE', (1.25, 1.2, 1.08), sc=disc)); bg = g.node('ShaderNodeBackground', i={'Color': ex, 'Strength': 1.}); o = g.node('ShaderNodeOutputWorld'); g.l.new(bg.outputs[0], o.inputs['Surface'])
    s = bpy.data.objects.new('moon', bpy.data.lights.new('moon', 'SUN')); bpy.context.scene.collection.objects.link(s); s.rotation_euler = Vector(d).to_track_quat('Z', 'Y').to_euler(); s.data.energy = .42 * glow; s.data.color = (.66, .80, 1.); s.data.angle = math.radians(1.2)
def spot(parent, p, to, col, power, deg=11, blend=.35):
    l = bpy.data.objects.new('spot', bpy.data.lights.new('spot', 'SPOT')); bpy.context.scene.collection.objects.link(l); l.parent = parent; l.location = p; l.rotation_euler = (Vector(to) - Vector(p)).to_track_quat('-Z', 'Y').to_euler(); l.data.energy = power; l.data.color = col; l.data.spot_size = math.radians(deg); l.data.spot_blend = blend; l.data.shadow_soft_size = .05; l.visible_volume_scatter = False; return l
def beam(parent, p, to, col, power=1., r1=1.5, r0=.07):
    """A soft shaft of light, brightest at the lamp, thin at its edges, broken by drifting haze."""
    d = Vector(to) - Vector(p); n = 256; ln = d.length; v = [(r * math.cos(a), r * math.sin(a), z) for r, z in ((r0, 0), (r1, 1)) for a in (2 * pi * i / n for i in range(n))]; f = [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)]; me = bpy.data.meshes.new('beam'); me.from_pydata(v, [], f); me.shade_smooth(); o = bpy.data.objects.new('beam', me); bpy.context.scene.collection.objects.link(o); o.parent = parent; o.location = p; o.rotation_mode = 'XYZ'; o.rotation_euler = d.to_track_quat('Z', 'Y').to_euler(); o.scale = (1, 1, ln); o.visible_shadow = False
    m = bpy.data.materials.new('beamm'); m.use_nodes = True; m['done'] = 1; g = G(m.node_tree); g.n.clear(); U = g.node('ShaderNodeTexCoord').outputs['Object']; z = g.node('ShaderNodeSeparateXYZ', i={'Vector': U}).outputs['Z']; lw = g.node('ShaderNodeLayerWeight', i={'Blend': .5}); core = g.m('POWER', g.m('SUBTRACT', 1., lw.outputs['Facing'], clamp=True), 2.6); N = g.noise(g.node('ShaderNodeNewGeometry').outputs['Position'], .22, 4., .6); s = g.m('MULTIPLY', g.m('MULTIPLY', core, g.m('POWER', g.m('SUBTRACT', 1., z, clamp=True), 1.7)), g.m('MULTIPLY', g.m('MULTIPLY_ADD', N, 1.6, .1), power * .5)); e = g.node('ShaderNodeEmission', i={'Color': rgb(*col), 'Strength': s}); t = g.node('ShaderNodeBsdfTransparent'); a = g.node('ShaderNodeAddShader'); g.l.new(e.outputs[0], a.inputs[0]); g.l.new(t.outputs[0], a.inputs[1]); q = g.node('ShaderNodeOutputMaterial'); g.l.new(a.outputs[0], q.inputs['Surface']); me.materials.append(m); return o
def air(x, y, sx, sy, h, dens=.012):
    bpy.ops.mesh.primitive_cube_add(size=1, location=(x, y, h / 2 - .2)); o = bpy.context.object; o.scale = (sx, sy, h); m = bpy.data.materials.new('airm'); m.use_nodes = True; m['done'] = 1; g = G(m.node_tree); g.n.clear(); P = g.node('ShaderNodeNewGeometry').outputs['Position']; z = g.node('ShaderNodeSeparateXYZ', i={'Vector': P}).outputs['Z']; d = g.m('MULTIPLY', g.m('MULTIPLY', g.step((.35, 1.5), .35, .7, g.noise(P, .16, 4.)), g.step((1., .12), 0., h, z)), dens); s = g.node('ShaderNodeVolumeScatter', i={'Color': rgb(.9, .92, 1), 'Density': d, 'Anisotropy': .45}); q = g.node('ShaderNodeOutputMaterial'); g.l.new(s.outputs[0], q.inputs['Volume']); o.data.materials.append(m); return o
def dust(x, y, yaw, length=26., width=9., high=5., dens=.35, seed=0., z=0., an=.55):
    """A trail of real dust as a volume. It starts at (x, y) and runs back, away from the way the truck faces."""
    me = bpy.data.meshes.new('dust'); v = [(a, b, c) for a in (-.5, .5) for b in (0, 1) for c in (0, 1)]; f = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]; me.from_pydata(v, [], f); o = bpy.data.objects.new('dust', me); bpy.context.scene.collection.objects.link(o); o.location = (x, y, z); o.rotation_euler = (0, 0, yaw); o.scale = (width, length, high)
    m = bpy.data.materials.new('dustm'); m.use_nodes = True; m['done'] = 1; g = G(m.node_tree); g.n.clear(); U = g.node('ShaderNodeTexCoord').outputs['Object']; s = g.node('ShaderNodeSeparateXYZ', i={'Vector': U}); W = g.vm('MULTIPLY', U, (width, length, high)); W = g.vm('ADD', W, (seed * 17.3, seed * 5.1, seed * 3.7)); warp = g.vm('SCALE', g.vm('SUBTRACT', g.noise(W, .35, 2., .5, True), (.5, .5, .5)), sc=2.2); N = g.noise(g.vm('ADD', W, warp), .55, 6., .6)
    yy = s.outputs['Y']; spread = g.m('MULTIPLY_ADD', g.m('POWER', yy, .55), .40, .07); ax = g.m('DIVIDE', g.m('ABSOLUTE', s.outputs['X']), spread); hgt = g.m('MULTIPLY_ADD', g.m('POWER', yy, .6), .80, .10); az = g.m('DIVIDE', s.outputs['Z'], hgt); shape = g.m('SUBTRACT', 1., g.m('SQRT', g.m('ADD', g.m('MULTIPLY', ax, ax), g.m('MULTIPLY', az, az))))
    fall = g.m('MULTIPLY', g.step((0., 1.), 0., .02, yy), g.step((1., 0.), .35, 1., yy)); body = g.m('ADD', shape, g.m('MULTIPLY', g.m('SUBTRACT', N, .5), 2.6)); den = g.m('MULTIPLY', g.m('MULTIPLY', g.step((0., 1.), .05, .75, body), fall), g.m('DIVIDE', dens, g.m('MULTIPLY_ADD', yy, 2.4, .35)))
    sc = g.node('ShaderNodeVolumeScatter', i={'Color': rgb(.93, .87, .79), 'Density': den, 'Anisotropy': an}); out = g.node('ShaderNodeOutputMaterial'); g.l.new(sc.outputs[0], out.inputs['Volume']); me.materials.append(m)
    return o
def hills(dist=5200., az=0., scale=1.6, x=0):
    L = load('hill'); a = az; o = place(L['hill'], 'hill'); o.location = (math.sin(a) * dist + x, -math.cos(a) * dist, -4); o.rotation_euler = (0, 0, a); o.scale = (scale, scale, scale * .8); return o
def cam(pos, look, mm=35, f=0, focus=None, roll=0.):
    sc = bpy.context.scene; c = sc.camera
    if not c: c = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); sc.collection.objects.link(c); sc.camera = c
    c.location = pos; d = Vector(look) - Vector(pos); c.rotation_euler = (d.to_track_quat('-Z', 'Y').to_matrix() @ Matrix.Rotation(roll, 3, 'Z')).to_euler(); c.data.lens = mm; c.data.clip_start = .03; c.data.clip_end = 30000
    if f: c.data.dof.use_dof = True; c.data.dof.aperture_fstop = f; c.data.dof.focus_distance = focus or d.length
    return c
def shoot(path):
    sc = bpy.context.scene; sc.render.filepath = path; bpy.ops.render.render(write_still=True)
# ---- film models: they take the place of the game's light ones when their files are there
FILM = os.environ.get('FILM', os.path.join(os.path.dirname(os.path.abspath(__file__)), 'film')) + '/'; _dress = dress_materials; LAMPS = []; oont_game = oont
def _film(n):
    for b in (n + '/out/', n + '/'):
        if os.path.exists(FILM + b + n + '.blend') and os.path.exists(FILM + n + '/film_' + n + '.py') and os.environ.get('NOFILM', '') != n:
            os.environ[{'lorry': 'LORRY_BLEND', 'trucks': 'FILM_TRUCKS', 'folk': 'FOLK'}[n]] = FILM + b + n + '.blend'; sys.path.insert(0, FILM + n); return True
if _film('lorry'):
    import film_lorry as FL_
    def djlorry(x, y, yaw, z=0., beat=0.): return FL_.djlorry(x, y, yaw, z, beat)
    def drumlorry(x, y, yaw, z=0.): return FL_.drumlorry(x, y, yaw, z)
    LAMPS.append(lambda v: FL_.lorry_lamps(v if v >= 26 else max(v, 14.))); print('FILM lorry')
if _film('trucks'):
    import film_trucks as FT_
    oont, friend = FT_.oont, FT_.friend; LAMPS.append(FT_.lamps); print('FILM trucks')
if _film('folk'):
    os.environ.setdefault('FOLK_SHEET', '1024')   # the pictures on the people: full size does not fit next to everything else
    from film_folk import person; print('FILM folk')
def dress_materials(paint=None, lamps=0., dirt=.30):
    _dress(paint, lamps, dirt)
    for m in bpy.data.materials:   # the air in front of the far hill: the sky behind it shows through, pixel by pixel
        if m.name.startswith('rock') and not m.get('airy'):
            m['airy'] = 1; g = G(m.node_tree); q = next(n for n in g.n if n.type == 'OUTPUT_MATERIAL' and n.is_active_output); k = q.inputs['Surface'].links[0].from_socket; mx = g.node('ShaderNodeMixShader'); mx.name = 'AIRY'; mx.inputs[0].default_value = 0. if lamps >= 26 else .36; g.l.new(k, mx.inputs[1]); g.l.new(g.node('ShaderNodeBsdfTransparent').outputs[0], mx.inputs[2]); g.l.new(mx.outputs[0], q.inputs['Surface'])
    for f in LAMPS: f(lamps)

