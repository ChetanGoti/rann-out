# Surfaces of the film trucks, all in shader nodes. Every material is marked done=1 so the scene kit leaves it alone.
import bpy, math
from geo import MATS
FA, RA, WR, TW = 1.62, -1.50, .43, .79
class G:
    def __init__(s, tree): s.t = tree; s.n = tree.nodes; s.l = tree.links
    def node(s, kind, **k):
        n = s.n.new(kind); ins = k.pop('i', {})
        for a, v in k.items(): setattr(n, a, v)
        for a, v in ins.items(): s.put(n.inputs[a], v)
        return n
    def put(s, sock, v):
        if isinstance(v, bpy.types.NodeSocket): s.l.new(v, sock)
        else: sock.default_value = v
    def m(s, op, a, b=0., c=0., clamp=False):
        n = s.n.new('ShaderNodeMath'); n.operation = op; n.use_clamp = clamp
        for q, v in zip(n.inputs, (a, b, c)): s.put(q, v)
        return n.outputs[0]
    def mul(s, *a):
        r = a[0]
        for x in a[1:]: r = s.m('MULTIPLY', r, x)
        return r
    def add(s, *a):
        r = a[0]
        for x in a[1:]: r = s.m('ADD', r, x)
        return r
    def mx(s, *a):
        r = a[0]
        for x in a[1:]: r = s.m('MAXIMUM', r, x)
        return r
    def inv(s, a): return s.m('SUBTRACT', 1., a, clamp=True)
    def vm(s, op, a, b=(0, 0, 0), sc=None):
        n = s.n.new('ShaderNodeVectorMath'); n.operation = op; s.put(n.inputs[0], a); s.put(n.inputs[1], b)
        if sc is not None: s.put(n.inputs['Scale'], sc)
        return n.outputs['Value' if op in ('LENGTH', 'DISTANCE', 'DOT_PRODUCT') else 'Vector']
    def step(s, lo, hi, x, a=0., b=1.):
        n = s.n.new('ShaderNodeMapRange'); n.interpolation_type = 'SMOOTHSTEP'; s.put(n.inputs['Value'], x); s.put(n.inputs['From Min'], lo); s.put(n.inputs['From Max'], hi); s.put(n.inputs['To Min'], a); s.put(n.inputs['To Max'], b); return n.outputs['Result']
    def noise(s, v, scale, detail=3., rough=.55, col=False, dist=0.):
        n = s.n.new('ShaderNodeTexNoise'); s.put(n.inputs['Vector'], v); s.put(n.inputs['Scale'], scale); s.put(n.inputs['Detail'], detail); s.put(n.inputs['Roughness'], rough); s.put(n.inputs['Distortion'], dist); return n.outputs['Color' if col else 'Fac']
    def voro(s, v, scale, out='Color', feat='F1'): n = s.n.new('ShaderNodeTexVoronoi'); n.feature = feat; s.put(n.inputs['Vector'], v); s.put(n.inputs['Scale'], scale); return n.outputs[out]
    def mix(s, f, a, b, mode='MIX'):
        n = s.n.new('ShaderNodeMix'); n.data_type = 'RGBA'; n.blend_type = mode; s.put(n.inputs[0], f); s.put(n.inputs[6], a); s.put(n.inputs[7], b); return n.outputs[2]
    def sep(s, v): return s.node('ShaderNodeSeparateXYZ', i={'Vector': v}).outputs
    def comb(s, x=0., y=0., z=0.): return s.node('ShaderNodeCombineXYZ', i={'X': x, 'Y': y, 'Z': z}).outputs[0]
    def attr(s, name, out='Fac', kind='GEOMETRY'): return s.node('ShaderNodeAttribute', attribute_name=name, attribute_type=kind).outputs[out]
    def bump(s, h, dist=.001, strength=1., n=None):
        b = s.node('ShaderNodeBump', i={'Height': h, 'Distance': dist, 'Strength': strength})
        if n is not None: s.l.new(n, b.inputs['Normal'])
        return b.outputs[0]
def rgb(*c): return (*c, 1.)
IM = {}
def grime():
    """Shared masks in truck space: Dust, Drops, Scratch, Chip, Cav, Big, Fine, Low."""
    t = bpy.data.node_groups.get('truck grime')
    if t: return t
    t = bpy.data.node_groups.new('truck grime', 'ShaderNodeTree'); O = ('Dust', 'Drops', 'Scratch', 'Chip', 'Cav', 'Big', 'Fine', 'Low')
    for o in O: t.interface.new_socket(o, in_out='OUTPUT', socket_type='NodeSocketFloat')
    g = G(t); out = g.node('NodeGroupOutput'); P = g.node('ShaderNodeTexCoord').outputs['Object']; x, y, z = g.sep(P)[:3]; l = g.m('MULTIPLY', y, -1.); rnd = g.node('ShaderNodeObjectInfo').outputs['Random']; Q = g.vm('ADD', P, g.comb(g.mul(rnd, 7.), g.mul(rnd, 3.), 0.))
    big = g.noise(Q, 2.6, 4., .6); fine = g.noise(Q, 46., 4., .7); mid = g.noise(g.vm('MULTIPLY', Q, (1., .55, 1.5)), 9., 5., .68)
    zone = g.step(.40, .78, g.add(z, g.mul(g.m('SUBTRACT', mid, .5), .28)), 1., 0.)
    for c in (FA, RA):
        d = g.m('SUBTRACT', c, l); r = g.m('SQRT', g.add(g.mul(d, d), g.mul(g.m('SUBTRACT', z, .46), g.m('SUBTRACT', z, .46)))); fan = g.mul(g.step(.12, .42, d), g.step(.55, 1.05, g.add(r, g.mul(g.m('SUBTRACT', mid, .5), .45)), 1., 0.), g.step(.7, 1.1, z, 1., 0.)); zone = g.mx(zone, g.mul(fan, .9))
    ao = g.sep(g.attr('AO', 'Color'))[0]; cav = g.step(.35, .92, ao, 1., 0.); up = g.sep(g.node('ShaderNodeNewGeometry').outputs['Normal'])[2]; top = g.mul(g.step(.75, .99, up), g.step(.45, .75, big), .16)
    dust = g.m('MULTIPLY', g.add(g.mul(zone, g.step(.30, .72, mid, .10, .85)), g.mul(cav, g.step(1.3, .6, z), .30, g.step(.3, .6, fine)), top), g.step(.25, .7, fine, .45, 1.15), clamp=True)
    tx = g.node('ShaderNodeTexImage', image=IM['wear'], projection='BOX', projection_blend=.15, i={'Vector': g.vm('SCALE', Q, sc=1.15)}).outputs['Color']; c = g.node('ShaderNodeSeparateColor', i={'Color': tx}).outputs; tx2 = g.node('ShaderNodeTexImage', image=IM['wear'], projection='BOX', projection_blend=.15, i={'Vector': g.vm('SCALE', Q, sc=2.7)}).outputs['Color']; c2 = g.node('ShaderNodeSeparateColor', i={'Color': tx2}).outputs
    nose = g.mul(g.step(1.75, 2.45, l), g.step(1.25, 1.0, z, .35, 1.)); lip = g.mul(zone, .7); chip = g.m('MULTIPLY', g.step(g.m('SUBTRACT', 1.02, g.mul(g.mx(nose, lip, .06), .82)), 1.12, g.mx(c[1], g.mul(c2[1], .92)), 0., 1.), 1.); chip = g.step(.0, .08, chip)
    drops = g.m('MULTIPLY', g.mul(g.mx(c[2], g.mul(c2[2], .8)), g.step(.05, .75, g.add(zone, g.mul(nose, .30)))), g.step(.35, .6, big, .35, 1.), clamp=True)
    for k, v in zip(O, (dust, drops, c[0], chip, cav, big, fine, zone)): g.l.new(v, out.inputs[k])
    return t
def new(name):
    m = bpy.data.materials.new(name); m.use_nodes = True; m['done'] = 1; g = G(m.node_tree); g.n.clear(); MATS[name] = m; return m, g
def fin(g, b): o = g.node('ShaderNodeOutputMaterial'); g.l.new(b.outputs[0], o.inputs['Surface'])
DUST = rgb(.50, .405, .30); SALT = rgb(.74, .70, .64)
def surface(name, col, rough=.5, metal=0., coat=0., dirt=1., grain=(300., .15), chip=None, scr=.5, spec=.5, fade=0., colf=None, bumpf=None, wheel=False, aniso=0., roughf=None):
    """A worn surface: base, edges and chips, scratches, dust in the low places, dried salt drops."""
    m, g = new(name); w = g.node('ShaderNodeGroup', node_tree=grime()).outputs; P = g.node('ShaderNodeTexCoord').outputs['Object']; c = colf(g, w, P) if colf else rgb(*col)
    c = g.mix(1., c, g.mix(w['Big'], rgb(.80, .80, .82), rgb(1.16, 1.14, 1.10)), 'MULTIPLY'); r = g.add(rough, g.mul(g.m('SUBTRACT', w['Fine'], .5), .22), g.mul(g.m('SUBTRACT', w['Big'], .5), .16))
    if roughf: r = g.add(r, roughf(g, w, P))
    if fade: up = g.sep(g.node('ShaderNodeNewGeometry').outputs['Normal'])[2]; c = g.mix(g.mul(g.step(.2, .95, up), fade, g.step(.3, .7, w['Big'], .4, 1.)), c, rgb(*[min(1, x * 1.5 + .045) for x in (col or (.1, .1, .1))]))
    c = g.mix(g.mul(w['Cav'], .55), c, rgb(.012, .010, .009)); c = g.mix(g.mul(w['Scratch'], scr, .26), c, rgb(*(chip or [min(1, x * 1.6 + .10) for x in (col or (.2, .2, .2))]))); r = g.add(r, g.mul(w['Scratch'], scr * .25)); met = metal
    if chip: rust = g.mix(g.step(.45, .62, w['Fine']), rgb(*chip), rgb(.13, .045, .016)); c = g.mix(w['Chip'], c, rust); met = g.m('MAXIMUM', g.mul(w['Chip'], .55), metal)
    if wheel: rr = g.vm('LENGTH', g.vm('MULTIPLY', P, (0, 1, 1))); n = g.noise(P, 24., 5., .7); du = g.mul(g.add(g.mul(w['Cav'], .30), g.step(.45, .80, n, .0, .20)), wheel)
    else: du = g.mul(w['Dust'], dirt)
    dr = g.mul(w['Drops'], dirt * .55); c = g.mix(g.m('MULTIPLY', du, 1., clamp=True), c, DUST); c = g.mix(dr, c, SALT); wet = g.m('ADD', du, dr, clamp=True); r = g.m('ADD', r, g.mul(wet, .5), clamp=True); keep = g.inv(wet); met = g.mul(met, keep)
    h = g.mul(g.noise(P, grain[0], 3., .6), grain[1]); h = g.m('SUBTRACT', h, g.mul(w['Scratch'], .20 * scr)); h = g.m('SUBTRACT', h, g.mul(w['Chip'], .5)) if chip else h; h = g.add(h, g.mul(wet, .25)); n = g.bump(h, .0005)
    if bumpf: n = g.bump(bumpf(g, w, P), .001, 1., n)
    b = g.node('ShaderNodeBsdfPrincipled', i={'Base Color': c, 'Roughness': g.m('MAXIMUM', r, .03), 'Metallic': met, 'Normal': n, 'Specular IOR Level': spec})
    if coat: g.put(b.inputs['Coat Weight'], g.mul(keep, coat)); b.inputs['Coat Roughness'].default_value = .05
    if aniso: b.inputs['Anisotropic'].default_value = aniso
    fin(g, b); m.diffuse_color = rgb(*(col or (.5, .5, .5))); return m
def paint():
    """Metal flake under clear coat. The colour is the object's own colour, so all trucks share one mesh and one material."""
    m, g = new('paint'); w = g.node('ShaderNodeGroup', node_tree=grime()).outputs; P = g.node('ShaderNodeTexCoord').outputs['Object']; oi = g.node('ShaderNodeObjectInfo'); geo = g.node('ShaderNodeNewGeometry'); N = geo.outputs['Normal']; up = g.sep(N)[2]; c = oi.outputs['Color']
    fl = g.voro(P, 2600.); fs = g.sep(fl); face = g.m('ABSOLUTE', g.vm('DOT_PRODUCT', N, geo.outputs['Incoming'])); c = g.mix(1., c, g.mix(g.step(.0, .9, face), rgb(.92, .72, .56), rgb(1.08, 1.08, 1.08)), 'MULTIPLY'); c = g.mix(1., c, g.mix(w['Big'], rgb(.90, .88, .86), rgb(1.08, 1.09, 1.10)), 'MULTIPLY'); c = g.mix(g.mul(g.m('POWER', fs[0], 7.), .38), c, g.mix(.35, c, rgb(1., .92, .78)))
    c = g.mix(g.mul(g.step(.55, .98, up), .13, g.step(.35, .7, w['Big'])), c, g.mix(.5, c, rgb(.8, .70, .58))); ao_ = g.node('ShaderNodeAmbientOcclusion', samples=2, only_local=False, i={'Distance': .016}).outputs['AO']; c = g.mix(g.mul(g.step(.25, .80, ao_, 1., 0.), .75), c, rgb(.010, .007, .005)); hair = g.mul(w['Scratch'], g.step(.42, .62, w['Big'], .25, 1.)); c = g.mix(g.mul(hair, .15), c, rgb(.72, .62, .50)); c = g.mix(w['Chip'], c, g.mix(g.step(.46, .56, w['Fine']), rgb(.30, .29, .27), rgb(.10, .035, .014)))
    du = g.m('MULTIPLY', w['Dust'], .92, clamp=True); dr = g.mul(w['Drops'], .62); c = g.mix(du, c, DUST); c = g.mix(dr, c, SALT); wet = g.m('ADD', g.m('ADD', du, dr), g.mul(w['Chip'], 1.), clamp=True); keep = g.inv(wet)
    fn = g.vm('NORMALIZE', g.vm('ADD', N, g.vm('SCALE', g.vm('SUBTRACT', fl, (.5, .5, .5)), sc=.16))); hh = g.m('SUBTRACT', g.mul(wet, .6), g.mul(w['Chip'], 1.3)); base = g.bump(hh, .0005, 1., fn)
    peel = g.bump(g.add(g.mul(g.noise(P, 210., 1., .4), .05), g.mul(wet, .5), g.mul(hair, -.12), g.mul(w['Chip'], -1.)), .0005)
    b = g.node('ShaderNodeBsdfPrincipled', i={'Base Color': c, 'Metallic': g.mul(keep, .17), 'Specular IOR Level': .10, 'Specular Tint': c, 'Roughness': g.add(.36, g.mul(wet, .5)), 'Normal': base, 'Coat Weight': g.mul(keep, g.step(.05, .62, face, .26, .85)), 'Coat Roughness': g.add(.015, g.mul(g.step(.4, .8, w['Big']), .035), g.mul(hair, .10)), 'Coat Normal': peel, 'Coat IOR': 1.37}); fin(g, b); return m
def lampmat(name, col, metal=1., k=1., base=(.92, .92, .94)):
    """Lamp insides: chrome when off, burning when on. One value named GLOW drives it. 'hot' says how near the bulb a point is."""
    m, g = new(name); v = g.node('ShaderNodeValue', name='GLOW', label='GLOW'); v.outputs[0].default_value = 0.; hot = g.attr('hot'); uv = g.node('ShaderNodeUVMap').outputs[0]; u = g.sep(uv); ce = g.mul(g.m('ABSOLUTE', g.m('SINE', g.mul(u[0], math.pi * 14))), g.m('ABSOLUTE', g.m('SINE', g.mul(u[1], math.pi * 6)))); fac = g.step(.0, .55, ce, .30, 1.15)
    e = g.mul(g.add(g.mul(g.m('POWER', hot, 5.), 4.2), g.mul(g.m('POWER', hot, 1.5), .85, fac)), v.outputs[0], k); ec = g.mix(g.step(.75, 1., hot), rgb(*col), rgb(*[.55 + .45 * x for x in col])); w = g.noise(g.node('ShaderNodeTexCoord').outputs['Object'], 60., 3.)
    b = g.node('ShaderNodeBsdfPrincipled', i={'Base Color': rgb(*base), 'Metallic': metal, 'Roughness': g.mul(w, .16), 'Emission Color': ec, 'Emission Strength': e}); fin(g, b); m.diffuse_color = rgb(*col); return m
def clear(name, tint, rough=.015, ribs=None, film=.05, ior=1.5):
    """Moulded clear plastic or glass: see-through with true reflections, cheap to render."""
    m, g = new(name); P = g.node('ShaderNodeTexCoord').outputs['Object']; w = g.node('ShaderNodeGroup', node_tree=grime()).outputs; h = g.mul(g.noise(P, 5., 2.), .4)
    if ribs: x = g.sep(P); h = g.add(h, g.mul(g.m('POWER', g.m('ABSOLUTE', g.m('SINE', g.mul(x[ribs[0]], math.pi * ribs[1]))), .7), ribs[2]))
    n = g.bump(h, .001, .6); fr = g.node('ShaderNodeFresnel', i={'IOR': ior, 'Normal': n}); gl = g.node('ShaderNodeBsdfGlossy', i={'Roughness': g.add(rough, g.mul(w['Scratch'], .15)), 'Normal': n}); tr = g.node('ShaderNodeBsdfTransparent', i={'Color': rgb(*tint)}); a = g.node('ShaderNodeMixShader'); g.l.new(fr.outputs[0], a.inputs[0]); g.l.new(tr.outputs[0], a.inputs[1]); g.l.new(gl.outputs[0], a.inputs[2])
    df = g.node('ShaderNodeBsdfDiffuse', i={'Color': SALT}); b = g.node('ShaderNodeMixShader'); g.put(b.inputs[0], g.m('MULTIPLY', g.add(g.mul(w['Drops'], .5), g.mul(w['Scratch'], .10), film * .5), 1., clamp=True)); g.l.new(a.outputs[0], b.inputs[1]); g.l.new(df.outputs[0], b.inputs[2]); fin(g, b); return m
WIPE = [(.47, 1.255), (-.11, 1.255)]
def glass():
    """Window glass: lightly tinted, dark band on top, a thin salt film that the wipers have cleaned in two arcs."""
    m, g = new('glass'); P = g.node('ShaderNodeTexCoord').outputs['Object']; x, y, z = g.sep(P)[:3]; w = g.node('ShaderNodeGroup', node_tree=grime()).outputs; front = g.mul(g.step(-.33, -.40, y), g.step(.735, .72, g.m('ABSOLUTE', x)))
    clean = 0.; edge = 0.
    for px, pz in WIPE:
        dx = g.m('SUBTRACT', x, px); dz = g.mul(g.m('SUBTRACT', z, pz), 1.42); r = g.m('SQRT', g.add(g.mul(dx, dx), g.mul(dz, dz))); a = g.m('ARCTAN2', dz, dx); q = g.mul(g.step(.10, .107, r), g.step(.553, .548, r), g.step(.10, .14, a), g.step(3.02, 2.98, a)); clean = g.mx(q, clean); streak = g.m('POWER', g.noise(g.comb(g.mul(r, 60.), g.mul(a, 1.3), px), 1., 3., .7), 5.); edge = g.mx(edge, g.mul(q, streak, .14)); edge = g.mx(edge, g.mul(g.step(.012, 0., g.m('ABSOLUTE', g.m('SUBTRACT', r, .553))), g.step(.10, .14, a), g.step(3.02, 2.98, a), g.step(.35, .7, g.noise(P, 14., 3.)), .16))
    n1 = g.noise(P, 7., 6., .7); n2 = g.noise(g.vm('MULTIPLY', P, (1, 1, .22)), 60., 4., .6); film = g.mul(g.step(.25, .75, n1, .35, 1.), g.step(.2, .8, n2, .6, 1.1)); low = g.step(1.75, 1.25, z, .45, 1.); front_f = g.mul(front, g.mx(g.mul(g.inv(clean), film, low, .13), edge)); side_f = g.mul(g.inv(front), film, low, .055); dust = g.m('ADD', g.add(front_f, side_f), g.mul(w['Scratch'], .05), clamp=True)
    dust = g.m('ADD', dust, g.mul(g.mx(w['Drops'], 0.), .4), clamp=True); band = g.mul(front, g.step(1.66, 1.76, z)); tint = g.mix(band, rgb(.87, .90, .885), rgb(.25, .30, .34)); tint = g.mix(g.inv(front), tint, rgb(.74, .78, .77)); wav = g.bump(g.noise(P, 3., 1.), .002, .25); fr = g.node('ShaderNodeFresnel', i={'IOR': 1.52, 'Normal': wav})
    gl = g.node('ShaderNodeBsdfGlossy', i={'Roughness': g.add(.004, g.mul(dust, .1)), 'Normal': wav}); tr = g.node('ShaderNodeBsdfTransparent', i={'Color': tint}); a = g.node('ShaderNodeMixShader'); g.l.new(g.mul(fr.outputs[0], .90), a.inputs[0]); g.l.new(tr.outputs[0], a.inputs[1]); g.l.new(gl.outputs[0], a.inputs[2]); df = g.node('ShaderNodeBsdfDiffuse', i={'Color': SALT}); b = g.node('ShaderNodeMixShader'); g.l.new(dust, b.inputs[0]); g.l.new(a.outputs[0], b.inputs[1]); g.l.new(df.outputs[0], b.inputs[2]); fin(g, b); return m
def cloth():
    m, g = new('cloth'); uv = g.node('ShaderNodeUVMap').outputs[0]; c = g.node('ShaderNodeTexImage', image=IM['cloth_d'], i={'Vector': uv}).outputs['Color']; q = g.node('ShaderNodeSeparateColor', i={'Color': g.node('ShaderNodeTexImage', image=IM['cloth_h'], i={'Vector': uv}).outputs['Color']}).outputs; P = g.node('ShaderNodeTexCoord').outputs['Object']; w = g.node('ShaderNodeGroup', node_tree=grime()).outputs; mr = g.step(.4, .6, q[1])
    c = g.mix(g.mul(w['Cav'], .55), c, rgb(.02, .008, .01)); c = g.mix(g.mul(w['Dust'], .30, g.inv(mr)), c, DUST); fold = g.noise(P, 26., 3., .5); n = g.bump(g.add(g.mul(q[0], .9), g.mul(fold, 1.6)), .0011, 1.); N = g.node('ShaderNodeNewGeometry').outputs['Normal']; t = g.vm('SCALE', g.vm('SUBTRACT', g.node('ShaderNodeTexWhiteNoise', noise_dimensions='1D', i={'W': g.m('SNAP', q[2], .02)}).outputs['Color'], (.5, .5, .5)), sc=.42); mn = g.vm('NORMALIZE', g.vm('ADD', N, t)); nn = g.mix(mr, n, mn)
    b = g.node('ShaderNodeBsdfPrincipled', i={'Base Color': c, 'Roughness': g.m('MAXIMUM', g.m('SUBTRACT', .80, g.mul(mr, .77)), .03), 'Metallic': mr, 'Normal': nn, 'Sheen Weight': g.mul(g.inv(mr), .18), 'Specular IOR Level': .35}); b.inputs['Sheen Roughness'].default_value = .4; fin(g, b); return m
def kantha(name, col, thread=(.84, .76, .62)):
    """Plain quilted cotton with rows of running stitch. uv in metres."""
    m, g = new(name); uv = g.node('ShaderNodeUVMap').outputs[0]; j = g.vm('SCALE', g.vm('SUBTRACT', g.noise(uv, 30., 2., .5, True), (.5, .5, .5)), sc=.004); q = g.sep(g.vm('ADD', uv, j)); rows = g.m('ABSOLUTE', g.m('SUBTRACT', g.m('FRACT', g.mul(q[1], 1 / .017)), .5)); row = g.m('FLOOR', g.mul(q[1], 1 / .017)); dash = g.m('ABSOLUTE', g.m('SUBTRACT', g.m('FRACT', g.add(g.mul(q[0], 1 / .011), g.mul(row, .5))), .5)); st = g.mul(g.step(.075, .045, rows), g.step(.30, .24, dash)); puff = g.m('POWER', g.mul(rows, 2.), .5); puff = g.inv(puff); wv = g.sep(g.vm('SCALE', uv, sc=1.)); weave = g.mul(g.m('SINE', g.mul(wv[0], 5200.)), g.m('SINE', g.mul(wv[1], 5200.)))
    w = g.node('ShaderNodeGroup', node_tree=grime()).outputs; P = g.node('ShaderNodeTexCoord').outputs['Object']; c = g.mix(1., rgb(*col), g.mix(g.noise(P, 8., 5., .65), rgb(.70, .68, .70), rgb(1.25, 1.22, 1.20)), 'MULTIPLY'); c = g.mix(g.mul(weave, .16), c, rgb(*[x * .5 for x in col])); c = g.mix(st, c, rgb(*thread)); c = g.mix(g.mul(w['Cav'], .6), c, rgb(*[x * .06 for x in col])); c = g.mix(g.mul(w['Dust'], .30), c, DUST)
    h = g.add(g.mul(g.m('POWER', g.mul(g.m('SUBTRACT', .5, rows), 2.), .5), 1.6), g.mul(st, .5), g.mul(weave, .10), g.mul(g.noise(P, 30., 4., .6), 1.4)); b = g.node('ShaderNodeBsdfPrincipled', i={'Base Color': c, 'Roughness': .86, 'Normal': g.bump(h, .0013), 'Sheen Weight': .22, 'Specular IOR Level': .3}); fin(g, b); return m
def thread(name, col):
    m, g = new(name); u = g.sep(g.node('ShaderNodeUVMap').outputs[0]); r = g.node('ShaderNodeTexWhiteNoise', noise_dimensions='1D', i={'W': u[0]}).outputs['Value']; c = g.mix(r, rgb(*[x * .62 for x in col]), rgb(*[min(1, x * 1.35 + .01) for x in col])); w = g.node('ShaderNodeGroup', node_tree=grime()).outputs; c = g.mix(g.mul(w['Cav'], .6), c, rgb(*[x * .10 for x in col])); tw = g.m('SINE', g.mul(g.add(g.mul(u[1], 1.), 0.), 900.)); b = g.node('ShaderNodeBsdfPrincipled', i={'Base Color': c, 'Roughness': .62, 'Sheen Weight': .25, 'Specular IOR Level': .45, 'Normal': g.bump(tw, .0003)}); fin(g, b); return m
def build(img):
    IM.update(img); paint(); glass(); cloth(); S = surface
    S('trim', (.020, .020, .021), .50, grain=(620., .55), fade=.35, chip=None, scr=.6, spec=.45); S('steel', (.017, .017, .0185), .36, .0, grain=(420., .42), chip=(.21, .19, .175), scr=.38, fade=.12, coat=.25); S('bolt', (.50, .49, .47), .30, 1., grain=(300., .1), scr=.6, dirt=.8); S('weld', (.16, .14, .135), .38, .9, scr=.2, colf=lambda g, w, P: g.mix(w['Fine'], rgb(.05, .045, .05), rgb(.26, .22, .19)))
    S('chrome', (.90, .90, .91), .045, 1., scr=.35, dirt=.8, grain=(40., .02), spec=.5); S('alu', (.62, .62, .63), .26, 1., scr=.6, dirt=.8, aniso=.5); S('rubber', (.014, .0135, .013), .66, grain=(700., .35), scr=.25, dirt=.9); S('dark', (.006, .006, .0065), .75, scr=0., dirt=.35); S('under', (.028, .025, .022), .62, .2, chip=(.20, .10, .05), scr=.4, dirt=1.); S('liner', (.46, .40, .32), .85, scr=.1, dirt=.1, grain=(900., .5)); S('seat', (.150, .066, .030), .42, scr=.3, dirt=.1, grain=(520., .9)); S('mirror', (.96, .97, .98), .012, 1., scr=.1, dirt=.4, grain=(3., .0))
    S('red', (.50, .012, .010), .30, coat=.8, chip=(.36, .34, .32), scr=.7, fade=.2); S('indigo', (.025, .050, .28), .32, coat=.7, chip=(.36, .34, .32), scr=.7, fade=.2); S('cream', (.74, .62, .42), .40, coat=.4, chip=(.20, .10, .05), scr=.6, fade=.0); S('green', (.018, .15, .085), .32, coat=.7, chip=(.36, .34, .32), scr=.7, fade=.2)
    S('tin', (.56, .57, .58), .30, 1., scr=.7, colf=lambda g, w, P: g.mix(g.voro(P, 60.), rgb(.40, .42, .44), rgb(.66, .66, .66))); S('rope', None, .85, scr=0., dirt=.7, grain=(900., .8), colf=lambda g, w, P: g.mix(g.noise(P, 240., 3.), rgb(.26, .16, .075), rgb(.66, .48, .27))); S('cable', (.42, .41, .40), .30, 1., scr=0., dirt=.4)
    wood = lambda g, w, P: g.mix(g.step(.3, .7, g.noise(g.vm('MULTIPLY', P, (1.2, 1.2, 1.2)), 6., 2.)), g.mix(g.noise(g.vm('MULTIPLY', P, (2., 90., 60.)), 1., 5., .65, False, 1.), rgb(.085, .036, .013), rgb(.34, .17, .065)), g.mix(g.noise(g.vm('MULTIPLY', P, (2., 110., 70.)), 1., 5., .65), rgb(.11, .055, .024), rgb(.30, .175, .085))); S('wood', None, .62, colf=wood, scr=.6, bumpf=lambda g, w, P: g.noise(g.vm('MULTIPLY', P, (2., 90., 60.)), 1., 5., .65)); S('clay', (.33, .115, .05), .88, scr=.2, grain=(160., .9))
    S('alucore', (.30, .30, .31), .42, .9, scr=0., dirt=.6, bumpf=lambda g, w, P: g.mul(g.m('SINE', g.mul(g.sep(P)[2], 2600.)), 1.))
    S('tyre', (.0110, .0106, .0102), .62, wheel=.45, grain=(620., .45), scr=.35, bumpf=lambda g, w, P: g.mul(g.m('SINE', g.mul(g.vm('LENGTH', g.vm('MULTIPLY', P, (0, 1, 1))), 1500.)), g.step(.375, .36, g.vm('LENGTH', g.vm('MULTIPLY', P, (0, 1, 1)))), .16)); S('rim', (.055, .055, .058), .30, .75, coat=.5, wheel=.45, chip=(.5, .49, .48), scr=.8); S('lock', (.60, .60, .61), .24, 1., wheel=.35, scr=.8, aniso=.4); S('disc', (.46, .45, .44), .22, 1., wheel=.25, scr=0., bumpf=lambda g, w, P: g.mul(g.noise(g.comb(g.mul(g.vm('LENGTH', g.vm('MULTIPLY', P, (0, 1, 1))), 900.), 0., 0.), 1., 3.), .8)); S('caliper', (.42, .012, .010), .34, coat=.5, wheel=.5, scr=.4)
    W = (1., .86, .62); lampmat('lamp', W); lampmat('amber', (1., .40, .04), metal=.25, base=(.96, .68, .26)); lampmat('tail', (1., .04, .02), base=(.85, .30, .28)); lampmat('glow', (1., .62, .26), metal=0., k=1., base=(.85, .82, .74))
    clear('lens', (.97, .975, .97), .012, None, .03); clear('lensrib', (.97, .97, .965), .02, (0, 105., 1.0), .03); clear('lensamber', (1., .77, .36), .03, (2, 160., 1.), .04); clear('lensred', (.80, .018, .012), .03, (2, 170., .8), .03)
    kantha('qred', (.42, .012, .016)); kantha('qindigo', (.022, .040, .22)); kantha('qcream', (.70, .60, .44), (.45, .03, .03)); kantha('qgreen', (.015, .13, .085)); kantha('canvas', (.23, .20, .12), (.30, .26, .16)); thread('tred', (.55, .012, .016)); thread('tindigo', (.030, .060, .36)); thread('tcream', (.80, .70, .52)); thread('tochre', (.74, .33, .03))
    S('lockb', (.55, .36, .10), .28, 1., scr=.6); S('brass', (.72, .44, .13), .20, 1., scr=.7, dirt=.5); S('ochre', (.62, .24, .015), .32, coat=.7, chip=(.36, .34, .32), scr=.7); S('felt', (.012, .012, .013), .82, grain=(260., 1.2), chip=(.20, .12, .06), scr=.5); S('paper', (.010, .010, .011), .62, grain=(500., .7), scr=.1, dirt=.7); S('gloss', (.010, .010, .011), .16, coat=.5, scr=.7, dirt=.8); S('silver', (.72, .73, .75), .30, .85, scr=.1, dirt=.3, bumpf=lambda g, w, P: g.mul(g.noise(P, 40., 4., .7), 1.2)); S('steelware', (.80, .80, .81), .10, 1., scr=.8, dirt=.5, aniso=.5); S('iron', (.022, .020, .019), .42, .6, scr=.5, dirt=.4); S('liner2', (.026, .026, .027), .62, grain=(420., 1.1), scr=.8, chip=(.30, .28, .26), dirt=1.)
    S('orange', (.78, .20, .012), .38, scr=0., dirt=.2, grain=(320., .9)); S('bread', None, .8, scr=0., dirt=0., colf=lambda g, w, P: g.mix(g.step(.52, .66, g.noise(P, 55., 4., .6)), rgb(.62, .40, .10), rgb(.17, .075, .018)))
    _seat(); m, g = new('diffuser'); v = g.node('ShaderNodeValue', name='GLOW', label='GLOW'); b = g.node('ShaderNodeBsdfPrincipled', i={'Base Color': rgb(.80, .80, .78), 'Roughness': .25, 'Emission Color': rgb(1., .74, .46), 'Emission Strength': g.mul(v.outputs[0], .8)}); fin(g, b)
def _seat():  # dash lights and small print-free dials
    m, g = new('dial'); b = g.node('ShaderNodeBsdfPrincipled', i={'Base Color': rgb(.01, .01, .012), 'Roughness': .1, 'Emission Color': rgb(1., .45, .12), 'Emission Strength': .25}); fin(g, b)
def set_glow(lamp, rest=None):
    for k, v in (('lamp', lamp), ('amber', lamp * .25 if rest is None else rest), ('tail', lamp * .25 if rest is None else rest), ('glow', lamp * .25 if rest is None else rest), ('diffuser', lamp * .25 if rest is None else rest)):
        for m in bpy.data.materials:
            if m.name.split('.')[0] == k and m.node_tree and 'GLOW' in m.node_tree.nodes: m.node_tree.nodes['GLOW'].outputs[0].default_value = v
