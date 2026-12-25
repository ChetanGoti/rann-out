# The film version of the people, part 6: skin, eyes, cloth, hair, silver, glass and leather as Cycles materials.
import bpy, math

pi = math.pi
rgb = lambda *c: (*c, 1.)


class G:
    """Short words for shader nodes."""

    def __init__(s, m):
        m.use_nodes = True
        m['done'] = 1                    # the scene's own dressing pass leaves these alone
        s.m, s.t = m, m.node_tree
        s.n, s.l = s.t.nodes, s.t.links
        s.n.clear()

    def put(s, k, v):
        if isinstance(v, bpy.types.NodeSocket):
            s.l.new(v, k)
        else:
            k.default_value = v

    def node(s, kind, i=None, **k):
        n = s.n.new('ShaderNode' + kind)
        for a, v in k.items():
            setattr(n, a, v)
        for a, v in (i or {}).items():
            s.put(n.inputs[a], v)
        return n

    def f(s, op, a, b=0., c=0., clamp=False):
        n = s.node('Math', operation=op, use_clamp=clamp)
        for q, v in zip(n.inputs, (a, b, c)):
            s.put(q, v)
        return n.outputs[0]

    def v(s, op, a, b=(0, 0, 0), k=None):
        n = s.node('VectorMath', operation=op)
        s.put(n.inputs[0], a)
        s.put(n.inputs[1], b)
        if k is not None:
            s.put(n.inputs['Scale'], k)
        return n.outputs['Value' if op in ('DOT_PRODUCT', 'LENGTH') else 0]

    def step(s, lo, hi, x, a=0., b=1.):
        n = s.node('MapRange', interpolation_type='SMOOTHSTEP')
        for k, q in (('Value', x), ('From Min', lo), ('From Max', hi), ('To Min', a), ('To Max', b)):
            s.put(n.inputs[k], q)
        return n.outputs[0]

    def noise(s, v, scale, detail=3., rough=.55, col=False):
        n = s.node('TexNoise', {'Vector': v, 'Scale': scale, 'Detail': detail, 'Roughness': rough})
        return n.outputs['Color' if col else 0]

    def cells(s, v, scale, feature='F1', out='Distance', rnd=1.):
        n = s.node('TexVoronoi', feature=feature)
        for k, q in (('Vector', v), ('Scale', scale), ('Randomness', rnd)):
            s.put(n.inputs[k], q)
        return n.outputs[out]

    def mix(s, f, a, b, how='MIX'):
        n = s.node('Mix', data_type='RGBA', blend_type=how)
        s.put(n.inputs[0], f)
        s.put(n.inputs[6], a)
        s.put(n.inputs[7], b)
        return n.outputs[2]

    def attr(s, name, out='Color'):
        return s.node('Attribute', attribute_name=name).outputs[out]

    def split(s, v):
        return s.node('SeparateXYZ', {0: v}).outputs

    def bump(s, h, dist=1., strength=1., n=None):
        b = s.node('Bump', {'Height': h, 'Distance': dist, 'Strength': strength})
        if n is not None:
            s.put(b.inputs['Normal'], n)
        return b.outputs[0]

    def skin(s, **k):
        n = s.node('BsdfPrincipled')
        for a, v in k.items():
            s.put(n.inputs[a.replace('_', ' ')], v)
        return n

    def end(s, sh):
        s.l.new(sh, s.node('OutputMaterial').inputs[0])
        return s.m


def sheets(g, who):
    """Colour, normal, shine from the person's two pictures, and the place on the cloth in metres."""
    u = g.node('UVMap', uv_map='UVMap').outputs[0]
    a = g.node('TexImage', {'Vector': u}, image=bpy.data.images[f'{who}_d'], interpolation='Cubic').outputs[0]
    b = g.node('TexImage', {'Vector': u}, image=bpy.data.images[f'{who}_n']).outputs[0]
    r = g.node('SeparateColor', {0: b}).outputs
    x, y = g.f('MULTIPLY_ADD', r[0], 2, -1), g.f('MULTIPLY_ADD', r[1], 2, -1)
    z = g.f('SQRT', g.f('MAXIMUM', g.f('SUBTRACT', 1, g.f('ADD', g.f('MULTIPLY', x, x), g.f('MULTIPLY', y, y))), .05))
    e = g.node('CombineColor', {0: r[0], 1: r[1], 2: g.f('MULTIPLY_ADD', z, .5, .5)}).outputs[0]
    n = g.node('NormalMap', {'Color': e, 'Strength': 1.}, uv_map='UVMap').outputs[0]
    return a, n, r[2], g.node('UVMap', uv_map='Cloth').outputs[0]


def skin_mat(who, warm=1.):
    g = G(bpy.data.materials.new(f'{who} skin'))
    c, n, shine, m = sheets(g, who)
    # blood under the skin: broad patches a little redder or more golden, and small freckles of melanin
    big, mid = g.noise(m, 26., 3.), g.noise(m, 170., 4., .65)
    c = g.mix(g.step(.42, .72, big, 0, .30), c, rgb(1.10, .86, .80), 'MULTIPLY')
    c = g.mix(g.step(.55, .30, big, 0, .22), c, rgb(1.02, 1.00, .82), 'MULTIPLY')
    c = g.mix(g.step(.50, .74, mid, 0, .30), c, rgb(.80, .74, .70), 'MULTIPLY')
    c = g.node('HueSaturation', {'Color': c, 'Saturation': 1.0, 'Value': .90}).outputs[0]
    pore = g.f('ADD', g.step(.0, .5, g.cells(m, 1050.), -1., 0.), g.f('MULTIPLY', g.step(.0, .45, g.cells(g.v('ADD', m, (.31, .17, 0)), 520.), -1., 0.), .8))
    line = g.f('MULTIPLY', g.cells(g.v('MULTIPLY', m, (1., .6, 1)), 760., 'DISTANCE_TO_EDGE'), 1.0)
    h = g.f('ADD', g.f('MULTIPLY', pore, .000045), g.f('ADD', g.f('MULTIPLY', line, .00006), g.f('MULTIPLY', mid, .00025)))
    nn = g.bump(h, 1., .8, n)
    ro = g.f('SUBTRACT', g.f('MULTIPLY_ADD', mid, .24, .47), g.f('MULTIPLY', shine, .42), clamp=True)
    b = g.skin(Base_Color=c, Roughness=ro, IOR=1.4, Specular_IOR_Level=.48, Normal=nn, Subsurface_Weight=g.step(.80, .93, g.node('SeparateColor', {0: c}, mode='HSV').outputs[1], .45, .03), Subsurface_Radius=(1., .36, .20), Subsurface_Scale=.0032)
    b.inputs['Coat Weight'].default_value = .05          # the thin film of oil and sweat of a warm night
    b.inputs['Coat Roughness'].default_value = .30
    return g.end(b.outputs[0])


def cloth_mat(who, thin=False):
    g = G(bpy.data.materials.new(f'{who} ' + ('thin cloth' if thin else 'cloth')))
    c, n, shine, m = sheets(g, who)
    mirror = g.step(.40, .62, shine)
    sp = g.split(m)
    warp = g.noise(m, 60., 2., .5)
    k = 2 * pi / (.00062 if thin else .00085)        # one thread over, one under
    x, y = g.f('ADD', g.f('MULTIPLY', sp[0], k), g.f('MULTIPLY', warp, 2.)), g.f('ADD', g.f('MULTIPLY', sp[1], k), g.f('MULTIPLY', warp, 2.6))
    over = g.f('MULTIPLY', g.f('SINE', x), g.f('SINE', y))
    slub = g.f('ADD', g.noise(g.v('MULTIPLY', m, (1., .05, 1.)), 1100., 2.), g.noise(g.v('MULTIPLY', m, (.05, 1., 1.)), 1100., 2.))
    crease = g.noise(g.v('MULTIPLY', m, (1., .45, 1.)), 22., 5., .58)
    h = g.f('ADD', g.f('MULTIPLY', over, .000075), g.f('ADD', g.f('MULTIPLY', slub, .00016), g.f('MULTIPLY', crease, .0070 if not thin else .0040)))
    nn = g.bump(g.f('MULTIPLY', h, g.f('SUBTRACT', 1., mirror)), 1., 1., n)
    # threads: the valley between two is darker, no two threads took the dye alike
    c = g.mix(.34, c, g.node('CombineColor', {0: g.f('MULTIPLY_ADD', over, .5, .62), 1: g.f('MULTIPLY_ADD', over, .5, .60), 2: g.f('MULTIPLY_ADD', over, .5, .58)}).outputs[0], 'MULTIPLY')
    c = g.mix(.9, c, g.node('CombineColor', {0: g.f('MULTIPLY_ADD', slub, .5, .56), 1: g.f('MULTIPLY_ADD', slub, .5, .56), 2: g.f('MULTIPLY_ADD', slub, .5, .56)}).outputs[0], 'MULTIPLY')
    c = g.node('HueSaturation', {'Color': c, 'Saturation': 1.14, 'Value': 1.10}).outputs[0]
    # little mirrors, each sewn on at its own angle, so that a few always catch a lamp
    tilt = g.v('SCALE', g.v('SUBTRACT', g.cells(m, 70., out='Color'), (.5, .5, .5)), k=g.f('MULTIPLY', mirror, .55))
    nm = g.v('NORMALIZE', g.v('ADD', nn, tilt))
    b = g.skin(Base_Color=g.mix(mirror, c, rgb(.86, .88, .90)), Metallic=mirror, Roughness=g.f('SUBTRACT', g.f('MULTIPLY_ADD', slub, .10, .72), g.f('MULTIPLY', mirror, .74), clamp=True), Normal=nm, Specular_IOR_Level=.28, Sheen_Weight=g.f('MULTIPLY', g.f('SUBTRACT', 1., mirror), .22), Sheen_Roughness=.38)
    g.put(b.inputs['Sheen Tint'], g.mix(.55, c, rgb(1, 1, 1)))
    tr = g.node('BsdfTranslucent', {'Color': g.mix(1., c, rgb(1.3, 1.15, 1.0), 'MULTIPLY'), 'Normal': nn})
    mx = g.node('MixShader', {0: g.f('MULTIPLY', g.f('SUBTRACT', 1., mirror), .34 if thin else .16)})
    g.l.new(b.outputs[0], mx.inputs[1])
    g.l.new(tr.outputs[0], mx.inputs[2])
    return g.end(mx.outputs[0])


def shoe_mat(who):
    g = G(bpy.data.materials.new(f'{who} shoe'))
    c, n, shine, m = sheets(g, who)
    w = g.noise(m, 260., 4., .6)
    nn = g.bump(g.f('ADD', g.f('MULTIPLY', g.cells(m, 700., 'DISTANCE_TO_EDGE'), .0002), g.f('MULTIPLY', w, .0003)), 1., .8, n)
    return g.end(g.skin(Base_Color=c, Roughness=g.f('SUBTRACT', g.f('MULTIPLY_ADD', w, .3, .45), g.f('MULTIPLY', shine, .3), clamp=True), Normal=nn).outputs[0])


def scalp_mat(who):
    """Under the strands: dark, and combed the same way."""
    g = G(bpy.data.materials.new(f'{who} scalp'))
    c, n, shine, m = sheets(g, who)
    return g.end(g.skin(Base_Color=c, Roughness=.62, Specular_IOR_Level=.25, Normal=n).outputs[0])


def hair_mat(who, look):
    name = f'{who} hair ' + str(abs(hash(str(sorted(look.items())))) % 10000)
    k = tuple(round(float(x), 4) for x in (*look['col'], *look['tip'], look.get('grey', 0)))
    name = f'{who} hair {k}'
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    g = G(bpy.data.materials.new(name[:60]))
    h = g.node('HairInfo')
    R = h.outputs['Random']
    lin = lambda c: rgb(*[x / 12.92 if x <= .04045 else ((x + .055) / 1.055) ** 2.4 for x in c])
    # a single strand of dark hair must swallow a lamp behind it, or the whole head goes grey
    dark = lambda c: rgb(*[(x * .55 / 12.92 if x * .55 <= .04045 else ((x * .55 + .055) / 1.055) ** 2.4) ** (1.75 if max(c) < .31 else 1) for x in c])
    c = g.mix(g.f('MULTIPLY', R, .8), dark(look['col']), dark(look['tip']))
    if look.get('grey'):
        q = g.f('FRACT', g.f('MULTIPLY', R, 17.31))
        c = g.mix(g.f('LESS_THAN', q, float(look['grey'])), c, lin([x * .95 for x in look.get('grey_col', (.62, .59, .56))]))
    b = g.node('BsdfHairPrincipled')
    try:
        b.model = 'CHIANG'
    except Exception:
        pass
    b.parametrization = 'COLOR'
    for a, v in (('Color', c), ('Roughness', .27), ('Radial Roughness', .34), ('Coat', .0), ('IOR', 1.36), ('Random Roughness', .25), ('Random', R)):
        if a in b.inputs:
            g.put(b.inputs[a], v)
    return g.end(b.outputs[0])


def eye_mat():
    if 'folk eye' in bpy.data.materials:
        return bpy.data.materials['folk eye']
    g = G(bpy.data.materials.new('folk eye'))
    s = g.split(g.attr('c', 'Vector'))
    r = g.f('ARCCOSINE', g.f('MULTIPLY', s[1], -1.))
    th = g.f('ARCTAN2', s[2], s[0])
    ray = g.node('CombineXYZ', {0: g.f('MULTIPLY', g.f('COSINE', th), 3.), 1: g.f('MULTIPLY', g.f('SINE', th), 3.), 2: g.f('MULTIPLY', r, .8)}).outputs[0]
    f1, f2 = g.noise(ray, 5.5, 3., .6), g.noise(ray, 2., 2.)
    ir = g.mix(1., g.attr('Col'), g.node('CombineColor', {0: g.f('MULTIPLY_ADD', f1, 2.6, .10), 1: g.f('MULTIPLY_ADD', f1, 2.4, .10), 2: g.f('MULTIPLY_ADD', f1, 2.1, .12)}).outputs[0], 'MULTIPLY')
    ir = g.mix(1., ir, rgb(1.25, 1.05, .95), 'MULTIPLY')
    ir = g.mix(g.step(.32, .21, r, 0, .5), ir, rgb(.07, .028, .010))
    ir = g.mix(g.step(.36, .47, r, 0, .92), ir, rgb(.010, .007, .006))
    vein = g.f('MULTIPLY', g.step(.62, .72, g.noise(g.node('CombineXYZ', {0: g.f('MULTIPLY', th, 2.), 1: g.f('MULTIPLY', r, 1.2), 2: 0.}).outputs[0], 3.4, 5., .65)), g.step(.55, 1.05, r, 0, .5))
    wh = g.mix(vein, g.mix(g.step(.5, 1.2, r), rgb(.46, .41, .36), rgb(.36, .25, .21)), rgb(.42, .11, .08))
    c = g.mix(g.step(.43, .485, r), ir, wh)
    c = g.mix(g.step(.185, .165, r), c, rgb(.002, .002, .002))
    c = g.mix(g.step(.02, .42, s[2], 0, .62), c, rgb(.05, .03, .025))          # the lid and the lashes shade the upper part
    b = g.skin(Base_Color=c, Roughness=.38, Subsurface_Weight=g.step(.43, .5, r, 0., .35), Subsurface_Scale=.003, Subsurface_Radius=(1., .4, .25), Specular_IOR_Level=.25, Coat_Weight=.55, Coat_Roughness=.015, Coat_IOR=1.376)
    return g.end(b.outputs[0])


def plain(cls, who=''):
    """Materials without a picture; colour comes with the points."""
    name = 'folk ' + cls
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    if cls == 'eye':
        return eye_mat()
    g = G(bpy.data.materials.new(name))
    c, P = g.attr('Col'), g.attr('rest', 'Vector')
    n1, n2 = g.noise(P, 90., 4., .6), g.noise(P, 620., 3., .6)
    var = lambda k: g.mix(k, c, g.node('CombineColor', {0: g.f('MULTIPLY_ADD', n1, 1.2, .35), 1: g.f('MULTIPLY_ADD', n1, 1.2, .35), 2: g.f('MULTIPLY_ADD', n1, 1.2, .35)}).outputs[0], 'MULTIPLY')
    if cls in ('silver', 'gold', 'steel'):
        ro = {'silver': .20, 'gold': .17, 'steel': .24}[cls]
        soot = g.step(.44, .66, n1, 0, .45 if cls == 'silver' else .22)
        b = g.skin(Base_Color=g.mix(soot, c, rgb(.10, .085, .07)), Metallic=1., Roughness=g.f('MULTIPLY_ADD', n2, .24, ro - .06), Normal=g.bump(g.f('ADD', g.f('MULTIPLY', n1, .0004), g.f('MULTIPLY', n2, .00007)), 1., .7))
    elif cls == 'bangle':          # lac and glass
        b = g.skin(Base_Color=var(.35), Roughness=.16, IOR=1.52, Specular_IOR_Level=.6, Coat_Weight=.8, Coat_Roughness=.04, Subsurface_Weight=.15, Subsurface_Scale=.002)
    elif cls == 'gloss':
        b = g.skin(Base_Color=var(.3), Roughness=.22, Coat_Weight=.5, Coat_Roughness=.08, Normal=g.bump(n2, .0001, .5))
    elif cls == 'lens':
        b = g.skin(Base_Color=c, Roughness=.02, IOR=1.5, Specular_IOR_Level=.9, Transmission_Weight=.30, Coat_Weight=1., Coat_Roughness=.01)
    elif cls == 'leather':
        grain = g.cells(P, 640., 'DISTANCE_TO_EDGE')
        worn = g.step(.50, .74, n1, 0, .5)
        b = g.skin(Base_Color=g.mix(worn, c, g.mix(1., c, rgb(1.9, 1.75, 1.5), 'MULTIPLY')), Roughness=g.f('MULTIPLY_ADD', n1, .35, .34), Normal=g.bump(g.f('ADD', g.f('MULTIPLY', grain, .0005), g.f('MULTIPLY', n1, .0005)), 1., .8))
    elif cls == 'rubber':
        b = g.skin(Base_Color=var(.4), Roughness=g.f('MULTIPLY_ADD', n1, .3, .42), Normal=g.bump(n2, .0002, .6))
    elif cls == 'wood':
        gr = g.noise(g.v('MULTIPLY', P, (1., 1., .12)), 260., 4., .6)
        b = g.skin(Base_Color=g.mix(.7, c, g.node('CombineColor', {0: g.f('MULTIPLY_ADD', gr, 1.4, .3), 1: g.f('MULTIPLY_ADD', gr, 1.4, .3), 2: g.f('MULTIPLY_ADD', gr, 1.4, .3)}).outputs[0], 'MULTIPLY'), Roughness=.34, Coat_Weight=.35, Coat_Roughness=.18, Normal=g.bump(gr, .0004, .6))
    elif cls == 'hide':
        b = g.skin(Base_Color=var(.5), Roughness=.5, Subsurface_Weight=.2, Subsurface_Scale=.004, Normal=g.bump(n1, .0006, .6))
    elif cls == 'teeth':
        b = g.skin(Base_Color=c, Roughness=.16, Subsurface_Weight=.3, Subsurface_Scale=.002, Coat_Weight=.6, Coat_Roughness=.05)
    elif cls == 'skinplain':
        b = g.skin(Base_Color=c, Roughness=.22, Subsurface_Weight=.4, Subsurface_Scale=.004, Coat_Weight=.5, Coat_Roughness=.1)
    elif cls == 'glow':
        b = g.skin(Base_Color=c, Roughness=.1, Emission_Color=c, Emission_Strength=1.6)
    else:                          # thread, cord, wool
        tw = g.node('TexWave', {'Vector': P, 'Scale': 260., 'Distortion': 2., 'Detail': 2.}).outputs[1]
        b = g.skin(Base_Color=g.mix(.5, c, g.node('CombineColor', {0: tw, 1: tw, 2: tw}).outputs[0], 'MULTIPLY'), Roughness=.75, Sheen_Weight=.3, Normal=g.bump(tw, .0004, .8))
    return g.end(b.outputs[0])
