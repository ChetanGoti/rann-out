# Every surface of the film lorry as shader nodes. Lengths are metres. Each mesh carries: 'tint' (paint colour), 'ed' (distance to the
# nearest worn edge), UV map 'MET' (metres, x along the grain) and, on painted boards, UV map 'ART' (0..1 over the board).
import bpy, math, os
pi = math.pi
def srgb(c): return tuple(x / 12.92 if x <= .04045 else ((x + .055) / 1.055) ** 2.4 for x in c)
def rgb(*c): return (*c, 1.)
class G:
    def __init__(s, tree): s.t = tree; s.n = tree.nodes; s.l = tree.links
    def node(s, kind, i=None, **k):
        n = s.n.new(kind)
        for a, v in k.items(): setattr(n, a, v)
        for a, v in (i or {}).items(): s.put(n.inputs[a], v)
        return n
    def put(s, sock, v):
        if isinstance(v, bpy.types.NodeSocket): s.l.new(v, sock)
        else: sock.default_value = v[:3] if sock.type == 'VECTOR' and hasattr(v, '__len__') else v
    def m(s, op, a, b=0., c=0., clamp=False):
        n = s.n.new('ShaderNodeMath'); n.operation = op; n.use_clamp = clamp
        for q, v in zip(n.inputs, (a, b, c)): s.put(q, v)
        return n.outputs[0]
    def mul(s, *a):
        r = a[0]
        for b in a[1:]: r = s.m('MULTIPLY', r, b)
        return r
    def add(s, *a):
        r = a[0]
        for b in a[1:]: r = s.m('ADD', r, b)
        return r
    def sat(s, a): return s.m('ADD', a, 0., clamp=True)
    def inv(s, a): return s.m('SUBTRACT', 1., a)
    def vm(s, op, a, b=(0, 0, 0), sc=None):
        n = s.n.new('ShaderNodeVectorMath'); n.operation = op; s.put(n.inputs[0], a); s.put(n.inputs[1], b)
        if sc is not None: s.put(n.inputs['Scale'], sc)
        return n.outputs['Value'] if op in ('LENGTH', 'DOT_PRODUCT', 'DISTANCE') else n.outputs[0]
    def step(s, lo, hi, x, a=0., b=1.):
        n = s.n.new('ShaderNodeMapRange'); n.interpolation_type = 'SMOOTHSTEP'; n.clamp = True
        for k, v in (('Value', x), ('From Min', lo), ('From Max', hi), ('To Min', a), ('To Max', b)): s.put(n.inputs[k], v)
        return n.outputs['Result']
    def noise(s, v, scale, detail=3., rough=.55, col=False, dist=0.):
        n = s.n.new('ShaderNodeTexNoise'); s.put(n.inputs['Vector'], v); s.put(n.inputs['Scale'], scale); s.put(n.inputs['Detail'], detail); s.put(n.inputs['Roughness'], rough); s.put(n.inputs['Distortion'], dist); return n.outputs['Color' if col else 'Fac']
    def vor(s, v, scale, out='edge', rnd=1.):
        n = s.n.new('ShaderNodeTexVoronoi'); n.feature = 'DISTANCE_TO_EDGE' if out == 'edge' else 'F1'; s.put(n.inputs['Vector'], v); s.put(n.inputs['Scale'], scale); s.put(n.inputs['Randomness'], rnd); return n.outputs['Color' if out == 'col' else 'Distance']
    def mix(s, f, a, b, mode='MIX'):
        n = s.n.new('ShaderNodeMix'); n.data_type = 'RGBA'; n.blend_type = mode; s.put(n.inputs[0], f); s.put(n.inputs[6], a); s.put(n.inputs[7], b); return n.outputs[2]
    def xyz(s, v): return s.node('ShaderNodeSeparateXYZ', {'Vector': v}).outputs
    def vec(s, x, y, z): return s.node('ShaderNodeCombineXYZ', {'X': x, 'Y': y, 'Z': z}).outputs[0]
    def attr(s, n, k='Fac'): return s.node('ShaderNodeAttribute', attribute_name=n).outputs[k]
    def scl(s, col, f): return s.vm('SCALE', col, sc=f)


TEXD = ''
IMG = {}
def tex(name, data=False):
    if name not in IMG: IMG[name] = bpy.data.images.load(os.path.join(TEXD, name)); IMG[name].name = 'lorry.' + name; IMG[name].colorspace_settings.name = 'Non-Color' if data else 'sRGB'
    return IMG[name]


class M:
    """One material being written."""
    def __init__(s, name):
        m = bpy.data.materials.new(name); s.m = m; m.use_nodes = True; m['done'] = 1; m['film_lorry'] = name; g = s.g = G(m.node_tree); g.n.clear(); s.out = g.node('ShaderNodeOutputMaterial'); s.b = g.node('ShaderNodeBsdfPrincipled'); g.l.new(s.b.outputs[0], s.out.inputs['Surface'])
        ob = g.node('ShaderNodeTexCoord').outputs['Object']; s.O = ob; r = g.node('ShaderNodeObjectInfo').outputs['Random']; s.r = r; s.P = g.vm('ADD', ob, g.vec(g.m('MULTIPLY', r, 31.7), g.m('MULTIPLY', r, 17.3), g.m('MULTIPLY', r, 23.9)))
        geo = g.node('ShaderNodeNewGeometry'); s.wz = g.xyz(geo.outputs['Position'])[2]; s.N = geo.outputs['Normal']
        s.up = g.xyz(g.node('ShaderNodeVectorTransform', {'Vector': geo.outputs['Normal']}, vector_type='NORMAL', convert_from='WORLD', convert_to='OBJECT').outputs[0])[2]
    def set(s, **k):
        names = dict(col='Base Color', rough='Roughness', metal='Metallic', coat='Coat Weight', crough='Coat Roughness', spec='Specular IOR Level', nor='Normal', emi='Emission Color', emis='Emission Strength', trans='Transmission Weight', ior='IOR', sheen='Sheen Weight', srough='Sheen Roughness', sss='Subsurface Weight', ccol='Coat Tint', cnor='Coat Normal', aniso='Anisotropic')
        for a, v in k.items(): s.g.put(s.b.inputs[names[a]], v)
        return s
    def bump(s, h, strength=1., nor=None):  # h in metres
        n = s.g.node('ShaderNodeBump', {'Height': h, 'Strength': strength, 'Distance': 1.})
        if nor is not None: s.g.put(n.inputs['Normal'], nor)
        return n.outputs[0]
    def dust(s, k=1.):  # thin salt and dust: on ledges and low on the lorry, broken up
        g = s.g; z = g.xyz(s.O)[2]; low = g.step(.15, 1.15, z, .55, 0.); top = g.step(.55, .98, s.up, 0., .55); n = g.noise(s.P, 5., 6., .68); n2 = g.noise(s.P, 45., 4., .7); return g.sat(g.mul(g.add(low, top), g.step(.42, .70, g.add(g.mul(n, .7), g.mul(n2, .3))), k))
DUST = rgb(.42, .335, .25)


def enamel(name='enamel', chip=0., gloss=.22, under='steel', metallic=0.):
    """Sign painter's enamel on sheet steel: worn edges, primer, rust, runs, orange peel, a varnish coat."""
    a = M(name); g = a.g; P = a.P; t = g.attr('tint', 'Color'); ed = g.attr('ed'); big = g.noise(P, 1.6, 4.); mid = g.noise(P, 8.5, 7., .62); fine = g.noise(P, 70., 5., .62); edge = g.step(0., .014, ed, .125, 0.); lvl = g.add(g.mul(mid, .62), g.mul(fine, .38), edge, g.mul(g.m('SUBTRACT', big, .5), .22), chip); c = g.step(.672, .682, lvl); pr = g.step(.655, .664, lvl); near = g.step(.56, .672, lvl)
    sx = g.xyz(P); st = g.noise(g.vec(g.mul(g.add(sx[0], sx[1]), 42.), g.mul(sx[1], 3.), g.mul(sx[2], 1.5)), 1., 5., .6); wall = g.step(.25, .75, g.m('ABSOLUTE', a.up), 1., 0.); run = g.mul(g.step(.55, .80, st), wall)
    col = g.scl(t, g.add(.76, g.mul(big, .34), g.mul(g.m('SUBTRACT', fine, .5), .16))); col = g.mix(g.mul(g.step(.3, .95, a.up), g.step(.42, .62, g.noise(P, 3.1, 5., .6)), .28), col, g.scl(t, 1.7)); col = g.mix(g.mul(run, .34), col, g.scl(col, .45)); col = g.mix(g.mul(g.step(.62, .80, st), wall, near, .7), col, rgb(.16, .055, .018))
    # fine scratches
    sc = g.vor(g.vm('MULTIPLY', g.vm('ADD', P, g.scl(g.noise(P, 1.5, 2., .5, True), .5)), (9., 9., 160.)), 1.); scr = g.mul(g.step(.0, .03, sc, 1., 0.), g.step(.56, .66, g.noise(P, 6., 3.))); col = g.mix(g.mul(scr, .35), col, g.scl(col, 1.9))
    if under == 'steel': rn = g.noise(P, 160., 5., .7); rust = g.mix(g.step(.3, .7, rn), rgb(.055, .018, .008), rgb(.30, .095, .025)); bare = g.mul(g.step(.50, .60, g.noise(P, 24., 3.)), g.step(.690, .715, lvl)); rust = g.mix(bare, rust, rgb(.42, .40, .38)); prc = rgb(.24, .055, .03)
    else: bare = g.mul(0., 1.); M_ = g.node('ShaderNodeUVMap', uv_map='MET').outputs[0]; q = g.xyz(M_); gr = g.noise(g.vec(g.mul(q[0], 3.5), g.mul(q[1], 90.), a.r), 1., 6., .65); rust = g.mix(gr, rgb(.055, .026, .012), rgb(.33, .185, .085)); prc = rgb(.46, .36, .25); rn = gr
    col = g.mix(pr, col, prc); col = g.mix(c, col, rust); d = a.dust(.75); col = g.mix(d, col, DUST)
    peel = g.noise(P, 420., 2.); dent = g.mul(g.step(.60, .80, g.noise(P, 4.3, 2., .4)), -.0045); h = g.add(dent, g.mul(g.noise(P, 1.9, 1.), .006), g.mul(c, -.00042), g.mul(pr, -.00015), g.mul(peel, .000018), g.mul(g.noise(P, 5.5, 2.), .0016), g.mul(c, rn, .0004), g.mul(scr, -.00005))
    keep = g.inv(g.m('MAXIMUM', c, pr)); ro = g.add(g.mul(g.noise(P, 14., 5., .65), .22), gloss - .06, g.mul(c, .45), g.mul(d, .4), g.mul(run, .10)); a.set(col=col, rough=g.sat(ro), metal=g.mul(bare, c, .9), nor=a.bump(h), coat=g.mul(keep, g.inv(d), .75), crough=g.add(.05, g.mul(g.noise(P, 9., 5., .7), .14)), spec=.5); return a.m


def woodgrain(a, M_, tint=None, dark=(.050, .022, .010), light=(.27, .140, .062)):
    g = a.g; q = g.xyz(M_); w = g.noise(g.vec(g.mul(q[0], 1.1), g.mul(q[1], 5.), g.mul(a.r, 9.)), 1., 3.); ring = g.noise(g.vec(g.mul(q[0], .9), g.add(g.mul(q[1], 34.), g.mul(w, 9.)), g.mul(a.r, 9.)), 1., 5., .6); fibre = g.noise(g.vec(g.mul(q[0], 7.), g.mul(q[1], 420.), 0.), 1., 4., .6); pore = g.step(.62, .72, g.noise(g.vec(g.mul(q[0], 22.), g.mul(q[1], 620.), 3.), 1., 2.)); gr = g.add(g.mul(ring, .7), g.mul(fibre, .3)); col = g.mix(g.step(.33, .66, gr), rgb(*dark), rgb(*light)); col = g.mix(g.mul(pore, .7), col, rgb(*(x * .5 for x in dark)))
    crk = g.vor(g.vec(g.add(g.mul(q[0], 1.6), g.mul(w, .8)), g.mul(q[1], 21.), 0.), 1.); crack = g.mul(g.step(.004, .022, crk, 1., 0.), g.step(.50, .60, g.noise(M_, 4.3, 3.))); col = g.mix(g.mul(crack, .9), col, rgb(.012, .007, .004)); h = g.add(g.mul(gr, .0007), g.mul(pore, -.0002), g.mul(crack, -.0022)); return col, h, gr, crack
def wood(name='wood', gloss=.5):
    """Old handled timber, oiled by hands, bleached on top."""
    a = M(name); g = a.g; M_ = g.node('ShaderNodeUVMap', uv_map='MET').outputs[0]; col, h, gr, crack = woodgrain(a, M_); ed = g.attr('ed'); t = g.attr('tint', 'Color'); col = g.vm('MULTIPLY', col, g.scl(t, 2.0)); big = g.noise(a.P, 2.3, 4.); worn = g.mul(g.step(0., .010, ed, 1., 0.), g.step(.40, .60, g.noise(a.P, 11., 5.))); col = g.mix(g.mul(worn, .5), col, g.scl(col, 2.1)); grime = g.step(.45, .7, big); col = g.mix(g.mul(grime, .45), col, g.scl(col, .35)); col = g.mix(g.mul(g.step(.5, .95, a.up), .22), col, rgb(.27, .21, .15)); d = a.dust(.6); col = g.mix(d, col, DUST)
    a.set(col=col, rough=g.sat(g.add(gloss, g.mul(gr, .25), g.mul(d, .3), g.mul(worn, -.12))), nor=a.bump(g.add(h, g.mul(g.noise(a.P, 9., 3.), .0012))), spec=.4); return a.m


def board(name, art=None, wear=0., wood_=True, hgt=.00055, grain=0):
    """Enamel brushed on boards. art: the painting laid over ART; without it the tint colour. Raised strokes, hairline cracks, flakes down to primer and wood."""
    a = M(name); g = a.g; P = a.P; ed = g.attr('ed'); M_ = g.node('ShaderNodeUVMap', uv_map='MET').outputs[0]; q = g.xyz(M_)
    if grain: M_ = g.vec(q[1], q[0], 0.); q = g.xyz(M_)
    wc, wh, gr, _ = woodgrain(a, M_); big = g.noise(P, 1.9, 4.); t = g.attr('tint', 'Color')
    if art: uv = g.node('ShaderNodeUVMap', uv_map='ART').outputs[0]; pc = g.vm('MULTIPLY', g.node('ShaderNodeTexImage', {'Vector': uv}, image=tex(art + '_c.jpg')).outputs['Color'], t); pc = g.node('ShaderNodeGamma', {'Color': pc, 'Gamma': 1.16}).outputs[0]; H = g.node('ShaderNodeTexImage', {'Vector': uv}, image=tex(art + '_h.png', True)).outputs['Color']
    else: br = g.noise(g.vec(g.mul(q[0], 5.), g.mul(q[1], 330.), 1.), 1., 4., .55); pc = g.scl(t, g.add(.72, g.mul(br, .30), g.mul(big, .26))); H = g.mul(br, .5)
    wv = g.scl(g.vm('SUBTRACT', g.noise(M_, 7., 4., .6, True), (.5, .5, .5)), .055); Q = g.vm('ADD', M_, wv); e1 = g.vor(g.vm('MULTIPLY', Q, (3.2, 24., 1.)), 1.); cr = g.mul(g.step(.004, .017, e1, 1., 0.), g.step(.46, .56, g.noise(M_, 5.1, 3.)))
    e2 = g.vor(g.vm('ADD', Q, (3.3, 9.1, 0.)), 74.); cz = g.mul(g.step(.012, .050, e2, 1., 0.), g.step(.53, .64, g.noise(g.vm('ADD', M_, (7., 3., 0.)), 3.4, 4.)))
    fl = g.add(g.mul(g.noise(g.vm('MULTIPLY', M_, (12., 46., 1.)), 1., 6., .62), .6), g.mul(g.noise(M_, 95., 5., .6), .4), g.step(0., .016, ed, .135, 0.), g.mul(cr, .045), g.mul(g.m('SUBTRACT', big, .5), .16), wear); c = g.step(.684, .692, fl); pr = g.step(.664, .672, fl)
    line = g.sat(g.add(g.mul(cr, .85), g.mul(cz, .55))); col = g.mix(line, pc, g.scl(pc, .16)); thin = g.mul(g.step(.44, .60, gr), g.step(.50, .74, g.noise(P, 6., 5., .65)), .20); col = g.mix(thin, col, g.scl(wc, .9))
    dirt = g.mul(g.step(.44, .70, g.noise(P, 3.7, 6., .66)), .30); col = g.mix(dirt, col, g.scl(col, .42)); col = g.mix(pr, col, rgb(.50, .39, .27)); col = g.mix(c, col, g.scl(wc, 1.25) if wood_ else rgb(.17, .06, .025)); d = a.dust(.45); col = g.mix(d, col, DUST)
    keep = g.inv(pr); h = g.add(g.mul(H, keep, hgt), g.mul(keep, .00045), g.mul(gr, .00016), g.mul(line, -.00040), g.mul(c, wh, .8)); ro = g.add(.32, g.mul(g.noise(P, 21., 5., .65), .24), g.mul(pr, .40), g.mul(line, .2), g.mul(d, .4)); a.set(col=col, rough=g.sat(ro), nor=a.bump(h), coat=g.mul(keep, g.inv(d), .22), crough=g.add(.12, g.mul(g.noise(P, 8., 4., .7), .22)), spec=.38); return a.m


def metal(name, col, rough, wear=.5, rust=0., grit=.0, spun=False, dust=.5, chips=None):
    """Bare or plated metal with pits, smears, scratches and a little rust. chips: colour of a thin black coat worn off the edges."""
    a = M(name); g = a.g; P = a.P; n1 = g.noise(P, 6., 6., .66); n2 = g.noise(P, 90., 5., .68); sm = g.noise(g.vm('MULTIPLY', P, (18., 18., 5.)), 1., 5., .7); c = g.mix(g.mul(n1, min(.7, wear * 2.)), rgb(*col), rgb(*(x * .55 for x in col))); ro = g.add(rough, g.mul(g.m('SUBTRACT', sm, .42), wear * .5), g.mul(g.step(.55, .7, n2), wear * .16)); h = g.add(g.mul(n2, .00004), g.mul(g.noise(P, 700., 2.), .000008 + grit))
    sc = g.vor(g.vm('MULTIPLY', g.vm('ADD', P, g.scl(g.noise(P, 2., 2., .5, True), .4)), (14., 240., 14.)), 1.); scr = g.mul(g.step(0., .04, sc, 1., 0.), g.step(.52, .62, g.noise(P, 8., 3.)), min(1., wear * 3.)); ro = g.add(ro, g.mul(scr, .22)); h = g.add(h, g.mul(scr, -.00004)); me = 1.
    if chips: ed = g.attr('ed'); w = g.add(g.mul(n1, .5), g.mul(n2, .5), g.step(0., .006, ed, .20, 0.)); k = g.step(.635, .655, w); c = g.mix(k, rgb(*chips), c); me = k; ro = g.add(g.mul(g.inv(k), .22), ro); h = g.add(h, g.mul(k, -.00015))
    if spun: rr = g.attr('rad'); h = g.add(h, g.mul(g.noise(g.vec(g.mul(rr, 900.), 0., 0.), 1., 3., .7), .00005))
    if rust: k = g.step(.66 - rust * .12, .70 - rust * .10, g.add(g.mul(n1, .55), g.mul(n2, .45), g.mul(g.step(0., .006, g.attr('ed')), -.0))); c = g.mix(k, c, g.mix(g.noise(P, 210., 4., .7), rgb(.05, .016, .007), rgb(.30, .10, .03))); me = g.mul(me, g.inv(k)); ro = g.add(ro, g.mul(k, .5)); h = g.add(h, g.mul(k, n2, .0005))
    d = a.dust(dust); c = g.mix(d, c, DUST); me = g.mul(me, g.inv(d)); ro = g.add(ro, g.mul(d, .45)); a.set(col=c, rough=g.sat(ro), metal=me, nor=a.bump(h)); return a.m


def rubber(name='rubber', dust=.8, col=(.017, .016, .016), rough=.62):
    a = M(name); g = a.g; P = a.P; n = g.noise(P, 12., 6., .65); c = g.mix(g.mul(n, .8), rgb(*col), rgb(*(x * 2.3 + .004 for x in col))); f = g.noise(P, 380., 3., .6); crk = g.mul(g.step(.0, .05, g.vor(P, 130.), 1., 0.), g.step(.55, .68, g.noise(P, 9., 3.))); d = a.dust(dust); c = g.mix(g.mul(crk, .6), c, rgb(.004, .004, .004)); c = g.mix(d, c, DUST); a.set(col=c, rough=g.sat(g.add(rough - .12, g.mul(n, .28), g.mul(d, .3))), nor=a.bump(g.add(g.mul(f, .00008), g.mul(crk, -.0003))), spec=.45); return a.m
def tyre():
    a = M('tyre'); g = a.g; P = a.P; r = g.m('SQRT', g.add(g.m('POWER', g.xyz(a.O)[1], 2.), g.m('POWER', g.xyz(a.O)[2], 2.))); n = g.noise(P, 9., 6., .68); f = g.noise(P, 240., 4., .7); c = g.mix(n, rgb(.010, .0095, .009), rgb(.034, .031, .028)); salt = g.sat(g.mul(g.step(.28, .50, r, .25, 1.), g.step(.46, .66, g.add(g.mul(n, .6), g.mul(f, .4))), .48)); c = g.mix(salt, c, rgb(.40, .345, .28)); cr = g.mul(g.step(0., .06, g.vor(g.vm('MULTIPLY', P, (1., 1., 1.)), 90.), 1., 0.), g.step(.5, .62, n)); a.set(col=c, rough=g.sat(g.add(.62, g.mul(n, .2), g.mul(salt, .2))), nor=a.bump(g.add(g.mul(f, .0005), g.mul(cr, -.0006), g.mul(salt, f, .0010)))); return a.m
def plain(name, col, rough=.6, metal_=0., coat=0., tint=False, grain=.0):
    a = M(name); g = a.g; n = g.noise(a.P, 30., 5., .65); t = g.attr('tint', 'Color') if tint else rgb(*col); a.set(col=g.scl(t, g.add(.70, g.mul(n, .6))), rough=g.sat(g.add(rough - .1, g.mul(n, .2))), metal=metal_, coat=coat, nor=a.bump(g.mul(g.noise(a.P, 500., 3.), .00003 + grain))); return a.m


# ---------------------------------------------------------------- loudspeakers
def cone():
    """Pressed paper pulp: matt, nearly black, with fibres; thin dust low in the bowl."""
    a = M('cone'); g = a.g; P = a.P; f = g.noise(P, 260., 5., .72); lf = g.noise(g.vm('MULTIPLY', P, (60., 60., 300.)), 1., 4., .7); n = g.noise(P, 7., 5., .65); c = g.mix(g.step(.35, .7, f), rgb(.0085, .008, .0078), rgb(.036, .032, .029)); c = g.mix(g.mul(g.step(.62, .70, lf), .35), c, rgb(.085, .075, .065)); c = g.mix(g.mul(g.step(.52, .72, n), .10), c, rgb(.30, .24, .18)); a.set(col=c, rough=g.sat(g.add(.55, g.mul(f, .25))), nor=a.bump(g.add(g.mul(f, .00022), g.mul(lf, .00008))), spec=.35, sheen=.15); return a.m
def cap(name, col, rough, metal_): a = M(name); g = a.g; n = g.noise(a.P, 14., 6., .68); f = g.noise(a.P, 420., 3.); a.set(col=g.mix(n, rgb(*(x * .72 for x in col)), rgb(*col)), rough=g.sat(g.add(rough, g.mul(g.m('SUBTRACT', n, .5), .35))), metal=metal_, nor=a.bump(g.add(g.mul(f, .00004), g.mul(n, .0012)))); return a.m
def baffle():
    """Black textured speaker paint on ply: a tough speckled coat, scuffed to grey and wood."""
    a = M('baffle'); g = a.g; P = a.P; sp = g.vor(P, 330., 'dist'); n = g.noise(P, 6., 6., .66); f = g.noise(P, 80., 4., .7); k = g.step(.66, .675, g.add(g.mul(n, .5), g.mul(f, .5), g.step(0., .01, g.attr('ed'), .1, 0.))); c = g.mix(g.step(.1, .5, sp), rgb(.014, .0135, .013), rgb(.005, .0048, .0048)); c = g.mix(g.mul(g.step(.5, .75, n), .25), c, rgb(.045, .039, .032)); c = g.mix(k, c, rgb(.20, .125, .065)); a.set(col=c, rough=g.sat(g.add(.45, g.mul(n, .25))), nor=a.bump(g.add(g.mul(sp, -.0006), g.mul(k, -.0004))), spec=.45); return a.m


# ---------------------------------------------------------------- glass and light. One number per group: the value node LEVEL in the node group 'level_<name>'
def level(name):
    n = 'level_' + name; t = bpy.data.node_groups.get(n)
    if not t: t = bpy.data.node_groups.new(n, 'ShaderNodeTree'); t.interface.new_socket('Level', in_out='OUTPUT', socket_type='NodeSocketFloat'); v = t.nodes.new('ShaderNodeValue'); v.name = v.label = 'LEVEL'; v.outputs[0].default_value = 1.; o = t.nodes.new('NodeGroupOutput'); t.links.new(v.outputs[0], o.inputs[0])
    return t
def lev(g, name): return g.node('ShaderNodeGroup', node_tree=level(name)).outputs[0]
def pane(name, tint=(.80, .86, .85), smear=1., wipe=False):
    """Thin window glass: clear, tinted, mirror-bright at a glancing angle, with dust that the wipers have swept."""
    a = M(name); g = a.g; g.n.remove(a.b); n = g.noise(a.P, 4., 6., .68); wob = a.bump(g.mul(g.noise(a.P, 1.7, 2.), .0010)); fr = g.node('ShaderNodeFresnel', {'IOR': 1.5, 'Normal': wob}).outputs[0]; gl = g.node('ShaderNodeBsdfGlossy', {'Roughness': .012, 'Color': rgb(.95, 1., 1.), 'Normal': wob}); tr = g.node('ShaderNodeBsdfTransparent', {'Color': rgb(*tint)}); dif = g.node('ShaderNodeBsdfDiffuse', {'Color': DUST}); du = g.mul(g.step(.38, .75, g.add(g.mul(n, .7), g.mul(g.noise(a.P, 120., 4., .7), .3))), .16 * smear)
    if wipe:  # two arcs swept clean; pivots at the foot of the screen
        x, y, z = g.xyz(a.O); clean = None
        for px in (.30, -.62): r = g.m('SQRT', g.add(g.m('POWER', g.m('SUBTRACT', x, px), 2.), g.m('POWER', g.m('SUBTRACT', z, 2.04), 2.))); arc = g.mul(g.step(.10, .115, r), g.step(.585, .60, r, 1., 0.), g.step(-.3, .0, g.m('SUBTRACT', z, 2.06))); clean = arc if clean is None else g.m('MAXIMUM', clean, arc)
        du = g.add(g.mul(du, g.inv(g.mul(clean, .85))), g.mul(g.inv(clean), .035))
    s1 = g.node('ShaderNodeMixShader'); g.put(s1.inputs[0], du); g.l.new(tr.outputs[0], s1.inputs[1]); g.l.new(dif.outputs[0], s1.inputs[2]); s2 = g.node('ShaderNodeMixShader'); g.put(s2.inputs[0], g.sat(g.mul(fr, 1.9))); g.l.new(s1.outputs[0], s2.inputs[1]); g.l.new(gl.outputs[0], s2.inputs[2]); g.l.new(s2.outputs[0], a.out.inputs['Surface']); return a.m
def lens(name='lamp_lens', grp='lamp', tint=(.96, .98, .97), emit=(1., .86, .62), veil=.13, flute=.010):
    """Fluted lamp glass over a real bowl. LEVEL adds the glare a lit lens has."""
    a = M(name); g = a.g; g.n.remove(a.b); x, y, z = g.xyz(a.O); rad = g.attr('rad'); u = g.m('ADD', g.attr('lu'), 0.); w = g.m('ABSOLUTE', g.m('SINE', g.mul(u, pi / flute))); ring = g.m('ABSOLUTE', g.m('SINE', g.mul(rad, pi / flute * .8))); h = g.add(g.mul(w, g.step(.0, .9, rad, .0022, .0014)), g.mul(ring, .0003), g.mul(g.noise(a.P, 60., 3.), .0001)); nb = a.bump(h, .85); fr = g.node('ShaderNodeFresnel', {'IOR': 1.5}).outputs[0]
    re = g.node('ShaderNodeBsdfRefraction', {'Color': rgb(*tint), 'Roughness': .0, 'IOR': 1.18, 'Normal': nb}); gl = g.node('ShaderNodeBsdfGlossy', {'Roughness': .02, 'Color': rgb(1, 1, 1), 'Normal': a.bump(h, .25)}); m = g.node('ShaderNodeMixShader'); g.put(m.inputs[0], g.sat(g.mul(fr, 1.3))); g.l.new(re.outputs[0], m.inputs[1]); g.l.new(gl.outputs[0], m.inputs[2]); nd = g.noise(a.P, 25., 5., .7); df = g.node('ShaderNodeBsdfDiffuse', {'Color': DUST}); md = g.node('ShaderNodeMixShader'); g.put(md.inputs[0], g.mul(g.step(.45, .75, nd), .10)); g.l.new(m.outputs[0], md.inputs[1]); g.l.new(df.outputs[0], md.inputs[2])
    e = g.node('ShaderNodeEmission', {'Color': rgb(*emit), 'Strength': g.mul(g.m('SQRT', lev(g, grp)), veil, g.step(0., 1., rad, 1.6, .35), g.add(.65, g.mul(w, .6)))}); ad = g.node('ShaderNodeAddShader'); g.l.new(md.outputs[0], ad.inputs[0]); g.l.new(e.outputs[0], ad.inputs[1]); sh = g.node('ShaderNodeMixShader'); lp = g.node('ShaderNodeLightPath'); g.put(sh.inputs[0], lp.outputs['Is Shadow Ray']); g.l.new(ad.outputs[0], sh.inputs[1]); tr = g.node('ShaderNodeBsdfTransparent', {'Color': rgb(*(x * .85 for x in tint))}); g.l.new(tr.outputs[0], sh.inputs[2]); g.l.new(sh.outputs[0], a.out.inputs['Surface']); return a.m
def bowl(name='lamp_bowl', grp='lamp', emit=(1., .80, .50), k=.62):
    a = M(name); g = a.g; rad = g.attr('rad'); n = g.noise(a.P, 20., 5., .7); a.set(col=g.mix(g.step(.55, .8, n), rgb(.92, .91, .89), rgb(.55, .47, .38)), rough=g.add(.05, g.mul(g.step(.5, .8, n), .15)), metal=1., emi=rgb(*emit), emis=g.mul(g.m('SQRT', lev(g, grp)), k, g.m('POWER', g.inv(g.sat(g.mul(rad, .82))), 1.6)), nor=a.bump(g.mul(g.noise(a.P, 90., 2.), .00006))); return a.m
def filament(name, grp, emit, k=6., col=(.9, .88, .8)): a = M(name); g = a.g; a.set(col=rgb(*col), rough=.15, emi=rgb(*emit), emis=g.mul(lev(g, grp), k), coat=.8); return a.m
def plastic_lens(name, col, emit, k=1.):
    """Moulded indicator or tail lamp cover: deep colour, ribs, bright in the middle when lit."""
    a = M(name); g = a.g; rad = g.attr('rad'); u = g.attr('lu'); w = g.m('ABSOLUTE', g.m('SINE', g.mul(u, pi / .006))); ring = g.m('ABSOLUTE', g.m('SINE', g.mul(rad, 15.))); n = g.noise(a.P, 22., 5., .7); fac = g.node('ShaderNodeLayerWeight', {'Blend': .35}).outputs['Facing']; c = g.mix(g.add(g.mul(fac, .7), g.mul(ring, .25)), rgb(*col), rgb(*(x * .30 for x in col))); c = g.mix(g.mul(g.step(.55, .8, n), .2), c, DUST); a.set(col=c, rough=.16, coat=1., crough=.04, sss=.0, emi=rgb(*emit), emis=g.mul(lev(g, name), k, g.add(.25, g.mul(g.m('POWER', g.inv(g.sat(rad)), 2.), 1.6))), nor=a.bump(g.add(g.mul(ring, .0009), g.mul(w, .0004)))); return a.m
def bulb(name='glow'):
    """Small pear bulbs dipped in thin warm lacquer: see-through when off, a full soft glow when on."""
    a = M(name); g = a.g; g.n.remove(a.b); r = a.r; fr = g.node('ShaderNodeFresnel', {'IOR': 1.5}).outputs[0]; fac = g.node('ShaderNodeLayerWeight', {'Blend': .5}).outputs['Facing']; tc = rgb(.93, .66, .34); tr = g.node('ShaderNodeBsdfTransparent', {'Color': tc}); df = g.node('ShaderNodeBsdfTranslucent', {'Color': rgb(1., .70, .36)}); m0 = g.node('ShaderNodeMixShader'); g.put(m0.inputs[0], g.add(.28, g.mul(fac, .35))); g.l.new(tr.outputs[0], m0.inputs[1]); g.l.new(df.outputs[0], m0.inputs[2]); gl = g.node('ShaderNodeBsdfGlossy', {'Roughness': .03, 'Color': rgb(1, 1, 1)}); m = g.node('ShaderNodeMixShader'); g.put(m.inputs[0], g.sat(g.mul(fr, 1.5))); g.l.new(m0.outputs[0], m.inputs[1]); g.l.new(gl.outputs[0], m.inputs[2])
    e = g.node('ShaderNodeEmission', {'Color': rgb(1., .50, .15), 'Strength': g.mul(lev(g, 'glow'), g.add(.13, g.mul(g.m('POWER', g.inv(fac), 2.4), 1.1)))}); ad = g.node('ShaderNodeAddShader'); g.l.new(m.outputs[0], ad.inputs[0]); g.l.new(e.outputs[0], ad.inputs[1]); g.l.new(ad.outputs[0], a.out.inputs['Surface']); return a.m


# ---------------------------------------------------------------- cloth
def cloth(name, img='cloth', thin=False, weave=850.):
    """Embroidered cotton: weave, raised thread, real mirrors, folds that let light through when thin."""
    a = M(name); g = a.g; uv = g.node('ShaderNodeUVMap', uv_map='ART').outputs[0]; c = g.node('ShaderNodeTexImage', {'Vector': uv}, image=tex(img + '_c.jpg')).outputs['Color']; q = g.node('ShaderNodeSeparateColor', {'Color': g.node('ShaderNodeTexImage', {'Vector': uv}, image=tex(img + '_h.png', True)).outputs['Color']}).outputs; mi = g.step(.4, .6, q[1]); M_ = g.xyz(g.node('ShaderNodeUVMap', uv_map='MET').outputs[0]); wv = g.mul(g.m('SINE', g.mul(M_[0], weave * 2 * pi / 1.)), g.m('SINE', g.mul(M_[1], weave * 2 * pi))); slub = g.noise(g.vec(g.mul(M_[0], 40.), g.mul(M_[1], 700.), 0.), 1., 3.); n = g.noise(a.P, 5., 5., .65)
    c = g.scl(c, g.add(.78, g.mul(n, .22), g.mul(wv, .10), g.mul(slub, .22))); c = g.mix(g.mul(g.step(.52, .75, n), .10), c, DUST); c = g.mix(mi, c, rgb(.88, .92, .95)); fuzz = g.noise(a.P, 900., 2.); tilt = g.noise(g.vm('SCALE', uv, sc=60.), 1., 0., .5); h = g.add(g.mul(q[0], g.inv(mi), .0011), g.mul(wv, g.inv(mi), .00012), g.mul(slub, g.inv(mi), .00015), g.mul(mi, tilt, .0012))
    a.set(col=c, rough=g.mix(mi, rgb(.86, .86, .86), rgb(.05, .05, .05)), metal=mi, nor=a.bump(h), sheen=g.mul(g.inv(mi), .22), srough=.4, spec=.25)
    if thin: t = g.node('ShaderNodeBsdfTranslucent', {'Color': g.mix(mi, c, rgb(0, 0, 0))}); m = g.node('ShaderNodeMixShader'); m.inputs[0].default_value = .42; g.l.new(a.b.outputs[0], m.inputs[1]); g.l.new(t.outputs[0], m.inputs[2]); g.l.new(m.outputs[0], a.out.inputs['Surface'])
    return a.m
def thread(): a = M('thread'); g = a.g; t = g.attr('tint', 'Color'); n = g.noise(a.P, 60., 4., .6); a.set(col=g.scl(t, g.add(.55, g.mul(n, .9))), rough=.62, sheen=.35, srough=.35, nor=a.bump(g.mul(g.noise(a.P, 900., 2.), .0002)), spec=.35); return a.m
def petals(): a = M('petal'); g = a.g; t = g.attr('tint', 'Color'); n = g.noise(a.P, 90., 3., .6); c = g.scl(t, g.add(.62, g.mul(n, .75))); a.set(col=c, rough=.55, sheen=.2); tr = g.node('ShaderNodeBsdfTranslucent', {'Color': c}); m = g.node('ShaderNodeMixShader'); m.inputs[0].default_value = .3; g.l.new(a.b.outputs[0], m.inputs[1]); g.l.new(tr.outputs[0], m.inputs[2]); g.l.new(m.outputs[0], a.out.inputs['Surface']); return a.m
def vinyl(): a = M('vinyl'); g = a.g; t = g.attr('tint', 'Color'); n = g.noise(a.P, 9., 5., .65); v = g.vor(a.P, 520.); a.set(col=g.scl(t, g.add(.6, g.mul(n, .7))), rough=g.add(.32, g.mul(n, .22)), nor=a.bump(g.add(g.mul(v, .0004), g.mul(n, .002))), spec=.5); return a.m
def hide_(): a = M('hide'); g = a.g; r = g.attr('rad'); n = g.noise(a.P, 6., 6., .66); f = g.noise(a.P, 60., 5., .7); c = g.mix(g.add(g.mul(n, .6), g.mul(f, .4)), rgb(.40, .27, .15), rgb(.80, .66, .46)); hit = g.step(.15, .62, g.add(r, g.mul(g.m('SUBTRACT', n, .5), .35)), .75, 0.); c = g.mix(hit, c, rgb(.10, .055, .03)); a.set(col=c, rough=g.add(.38, g.mul(f, .25)), nor=a.bump(g.add(g.mul(f, .0005), g.mul(n, .002))), spec=.4); return a.m
def rope(): a = M('rope'); g = a.g; q = g.xyz(g.node('ShaderNodeUVMap', uv_map='MET').outputs[0]); tw = g.m('ABSOLUTE', g.m('SINE', g.add(g.mul(q[0], 330.), g.mul(q[1], 260.)))); f = g.noise(a.P, 700., 3., .7); a.set(col=g.mix(g.add(g.mul(tw, .6), g.mul(f, .4)), rgb(.10, .055, .025), rgb(.44, .30, .16)), rough=.85, nor=a.bump(g.add(g.mul(tw, .0018), g.mul(f, .0005)))); return a.m
def radiator(): a = M('radiator'); g = a.g; x, y, z = g.xyz(a.O); f = g.m('ABSOLUTE', g.m('SINE', g.mul(z, pi / .0035))); t = g.step(.75, .9, g.m('ABSOLUTE', g.m('SINE', g.mul(x, pi / .012)))); n = g.noise(a.P, 30., 5., .7); c = g.mix(t, g.mix(f, rgb(.004, .004, .004), rgb(.10, .095, .085)), rgb(.12, .085, .05)); c = g.mix(g.mul(g.step(.5, .7, n), .4), c, DUST); a.set(col=c, rough=.5, metal=.6, nor=a.bump(g.add(g.mul(f, .001), g.mul(t, .002)))); return a.m


def build(texd):
    """Write every material; the name is the key used by the geometry."""
    global TEXD; TEXD = texd; IMG.clear(); m = {}
    m['enamel'] = enamel(); m['cabpaint'] = enamel('cabpaint', -.012, .17); m['plank'] = enamel('plank', .012, .30, 'wood'); m['wood'] = wood(); m['paintwood'] = board('paintwood', wear=.010)
    for n in ('bayA', 'bayB', 'parA', 'parB', 'crown', 'gate', 'vase', 'b1', 'b2', 'b3', 'b4'): m[n] = board(n, n, wear=-.004)
    m['door'] = board('door', 'door', -.010); m['disc'] = board('disc', 'disc', .014, wood_=False); m['flap'] = board('flap', 'flap', .01, wood_=False)
    m['steel'] = metal('steel', (.33, .325, .32), .38, .6, .25, chips=(.012, .012, .0125)); m['stage'] = metal('stage', (.33, .33, .33), .40, .5, 0., chips=(.010, .010, .011), dust=.25); m['truss'] = metal('truss', (.50, .50, .50), .30, .7, .05, dust=.25); m['chrome'] = metal('chrome', (.80, .795, .78), .055, .28, .10, dust=.35); m['mirror'] = metal('mirror', (.90, .92, .92), .008, .05, 0., dust=.1); m['cast'] = metal('cast', (.60, .59, .575), .30, .6, 0., .00003, dust=.25); m['brass'] = metal('brass', (.78, .47, .15), .22, .5, 0., dust=.3); m['zinc'] = metal('zinc', (.48, .47, .44), .34, .7, .12, dust=.4); m['under'] = metal('under', (.16, .15, .14), .55, .5, .45, chips=(.022, .020, .019), dust=.9); m['grille'] = metal('grille', (.36, .36, .36), .36, .4, .1, chips=(.010, .010, .011), dust=.2)
    m['rubber'] = rubber(); m['surround'] = rubber('surround', .15, (.0085, .0085, .009), .42); m['tyre'] = tyre(); m['black'] = plain('black', (.012, .012, .0125), .5); m['record'] = plain('record', (.006, .006, .0065), .24); m['void'] = plain('void', (.004, .004, .004), .95); m['plastic'] = plain('plastic', (.03, .03, .03), .35, coat=.2, tint=True); m['cable'] = plain('cable', (.010, .010, .011), .45)
    m['cone'] = cone(); m['cap_paper'] = cap('cap_paper', (.055, .050, .046), .55, 0.); m['cap_alu'] = cap('cap_alu', (.62, .61, .60), .26, 1.); m['cap_gold'] = cap('cap_gold', (.74, .50, .20), .28, 1.); m['baffle'] = baffle()
    m['glass'] = pane('glass', (.55, .66, .64), .8); m['screen'] = pane('screen', (.62, .72, .70), 1., True); m['lamp_lens'] = lens(); m['lamp_bowl'] = bowl(); m['lamp'] = filament('lamp', 'lamp', (1., .84, .58), 9.); m['amber'] = plastic_lens('amber', (.85, .20, .008), (1., .36, .03), 1.2); m['tail'] = plastic_lens('tail', (.50, .008, .006), (1., .03, .015), 1.2)
    m['glow'] = bulb(); m['wire'] = filament('wire', 'glow', (1., .50, .14), 8., (.25, .2, .15)); m['par_lens'] = lens('par_lens', 'glow', emit=(1., .66, .34), veil=.22, flute=.016); m['par_bowl'] = bowl('par_bowl', 'glow', (1., .62, .28), .55)
    m['cloth'] = cloth('cloth'); m['sail'] = cloth('sail', thin=True); m['flagR'] = cloth('flagR', 'flagR', True); m['flagB'] = cloth('flagB', 'flagB', True); m['thread'] = thread(); m['petal'] = petals(); m['vinyl'] = vinyl(); m['rope'] = rope(); m['radiator'] = radiator(); m['hide'] = hide_()
    for n, v in (('lamp', 1.), ('amber', .25), ('tail', .25), ('glow', .25)): level(n).nodes['LEVEL'].outputs[0].default_value = v
    return m
