# The rest of the gang: a light copy of the lead truck, a different load and outline for each friend, and the jeep of the other gang.
# Run: Blender -b -P gang.py -- [preview] [export]
import sys, os; HERE_ = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE_)
ARG = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
keep = sys.argv; sys.argv = keep[:1]; exec(compile(open(os.path.join(HERE_, 'truck.py')).read(), 'truck.py', 'exec')); sys.argv = keep
ARG = keep[keep.index('--') + 1:] if '--' in keep else []; OUT = os.environ.get('OUT', '/tmp')
for x in (det, ld, dr, W): kill(x)
mat('roofr', (1, .05, .03), .3, emit=(1, .05, .02, 4)); mat('roofb', (.05, .15, 1), .3, emit=(.05, .2, 1, 4)); mat('glow', (1, .7, .4), .5, emit=(1, .6, .3, 4)); mat('jeep', (.82, .80, .74), .45); mat('clay', (.55, .28, .17), .9)
g = body; g.name = 'gbody'
bm = bmesh.new(); bm.from_mesh(g.data)  # the lead truck's painted name stays on the lead truck
bmesh.ops.delete(bm, geom=[f for f in bm.faces if f.calc_center_median().y > 2.715 and abs(f.calc_center_median().x) < .24 and .60 < f.calc_center_median().z < .72 and g.data.materials[f.material_index].name.startswith('cream')], context='FACES'); bm.to_mesh(g.data); bm.free()
mod(g, 'DECIMATE', ratio=.135); print('TRIS gbody', tris(g))


def wheel2(name='gwheel'):
    o = [lathe('t', [(.21, -.13), (.36, -.14), (.42, -.10), (.43, 0), (.42, .10), (.36, .14), (.21, .13)], 'w', seg=26, m='rubber'), lathe('r', [(.215, .115), (.20, .06), (.12, .075), (.0005, .085)], 'w', seg=14, m='rim'), lathe('b', [(.21, -.10), (.0005, -.10)], 'w', seg=10, m='dark')]
    v, f = [], []
    for i in range(22):
        for s in (1, -1):
            a = (i + (.5 if s < 0 else 0)) / 22 * 2 * pi; q = len(v)
            for r in (.415, .447):
                for da, w in ((-.075, .015), (.055, .015), (.085, .135), (-.045, .135)): v.append(P(r * math.cos(a + da), w * s, r * math.sin(a + da)))
            f += [(q + 4, q + 5, q + 6, q + 7), (q, q + 1, q + 5, q + 4), (q + 1, q + 2, q + 6, q + 5), (q + 2, q + 3, q + 7, q + 6), (q + 3, q, q + 4, q + 7)]
    for i in range(6): a = i / 6 * 2 * pi; o.append(prism('s', [(math.cos(a) * .05 - math.sin(a) * .022, math.sin(a) * .05 + math.cos(a) * .022), (math.cos(a) * .20 - math.sin(a) * .03, math.sin(a) * .20 + math.cos(a) * .03), (math.cos(a) * .20 + math.sin(a) * .03, math.sin(a) * .20 - math.cos(a) * .03), (math.cos(a) * .05 + math.sin(a) * .022, math.sin(a) * .05 - math.cos(a) * .022)], 'w', .06, .10, 'rim'))
    return join(o + [fix_normals(obj('lg', v, f, 'rubber'))], name)
gw = wheel2()
quilt = lambda l, w, h, r, ln, m, yaw=0, uv=(.5, .75): roll(l, w, h, r, ln, m, yaw, uv)
def flag(l, w, h, top, col='cloth', ln=1.15, ht=.62):
    f = grid('flag', lambda u, v: P(l - .02 - u * ln, w + .10 * math.sin(u * 5.2) * u, top - .02 - v * ht - .10 * u), lin(0, 1, 12), lin(0, 1, 5), col)
    for lp in f.data.loops: q = f.data.uv_layers[0].data[lp.index]; q.uv = (q.uv[0] * .49, .752 + .24 * (1 - q.uv[1]))
    return [tube('pole', [(l, w, h), (l, w, top)], .016, 'steel', 6), f]
def speaker(l, w, h, s=1.0):
    o = [box('sp', .46 * s, .52 * s, .74 * s, 'dark', .03, 2, at=(l, w, h + .37 * s))]
    for z, r in ((.24, .19), (.56, .105)): o.append(lathe('cone', [(r * s, 0), (r * 1.08 * s, .02), (r * .95 * s, .025), (r * .30 * s, -.05 + .09), (.0005, .05)], 'l', (l - .235 * s, w, h + z * s), 20, 'steel')); o[-1].data.transform(Matrix.Translation(P(l - .235 * s, w, h + z * s)) @ Matrix.Rotation(pi, 4, 'Z') @ Matrix.Translation(-P(l - .235 * s, w, h + z * s)))
    return o
loads = {}
# DJ Low Battery: a wall of speakers and two horns on the roof
loads['dj'] = speaker(-2.12, -.36, .80, 1.15) + speaker(-2.12, .36, .80, 1.15) + speaker(-2.10, 0, 1.66, 1.1) + [lathe('horn', [(.03, 0), (.045, .12), (.10, .26), (.20, .34), (.205, .33), (.05, .10), (.0005, .08)], 'l', (.12, s * .36, 2.18), 18, 'red' if s > 0 else 'indigo') for s in (1, -1)] + [box('amp', .5, 1.1, .34, 'steel', .02, 2, at=(-1.42, 0, .98))] + [box('led', .02, .07, .05, 'glow', 0, 1, at=(-1.68, w, 1.02)) for w in lin(-.45, .45, 8)]
# Left Lelo: a giant arrow that only points left
arw = [(-.95, 2.30), (-.35, 2.78), (-.35, 2.48), (.85, 2.48), (.85, 2.12), (-.35, 2.12), (-.35, 1.82)]
loads['lelo'] = [soft(prism('arrow', [(-a, b + .10) for a, b in arw], 'l', -.30, -.24, 'red'), 30, .01)] + [prism('arrow2', [(-a * .86 + .02, (b - 2.30) * .74 + 2.40) for a, b in arw], 'l', -.235, -.225, 'cream'), prism('arrow3', [(-a * .86 + .02, (b - 2.30) * .74 + 2.40) for a, b in arw], 'l', -.315, -.305, 'cream')] + [tube('pp', [(-.27, w, 1.96), (-.27, w, 2.42)], .025, 'wood', 6) for w in (-.5, .3)] + [quilt(-1.55, 0, 1.02, .19, 1.2, 'cloth'), quilt(-2.05, 0, .99, .17, 1.2, 'indigo'), quilt(-1.80, .05, 1.28, .16, 1.0, 'cloth', .1, (.76, .99))]
# Selfie Didi: ring light, reflector umbrella, a rack of outfits
ring = [lathe('ringl', [(.42 + .05 * math.cos(a), .05 * math.sin(a)) for a in lin(0, 2 * pi, 9)], 'l', (-1.35, -.38, 2.28), 36, 'glow'), lathe('ringb', [(.42 + .062 * math.cos(a), -.03 + .05 * math.sin(a)) for a in lin(0, 2 * pi, 7)], 'l', (-1.35, -.38, 2.28), 30, 'dark'), tube('rst', [(-1.40, -.38, .82), (-1.40, -.38, 1.85)], .02, 'steel', 6)]
umb = [lathe('umb', [(.0005, .22), (.22, .18), (.42, .07), (.55, -.10)], 'h', (0, 0, 0), 8, 'cream')]; mod(umb[0], 'SOLIDIFY', thickness=.008); umb[0].data.transform(Matrix.Translation(P(-1.95, .50, 2.08)) @ Matrix.Rotation(-.9, 4, 'X')); loads['didi'] = ring + umb + [tube('ust', [(-2.1, .50, .82), (-1.95, .50, 2.2)], .015, 'steel', 6), tube('hang', [(-2.45, -.66, .84), (-2.45, -.66, 1.75), (-2.45, .66, 1.75), (-2.45, .66, .84)], .018, 'steel', 6)] + [grid('dress', lambda u, v, w=w: P(-2.45 + .05 * math.sin(u * 9), w + (u - .5) * (.12 + .16 * v), 1.73 - v * .72), lin(0, 1, 7), lin(0, 1, 5), c) for w, c in ((-.48, 'red'), (-.24, 'indigo'), (0, 'cream'), (.24, 'red'), (.46, 'indigo'))]
# Full Tank: four fuel drums and a winch cable
def drum(l, w, h, m): return lathe('drum', [(.0005, .84), (.27, .84), (.285, .82), (.27, .80), (.27, .58), (.285, .56), (.27, .54), (.27, .30), (.285, .28), (.27, .26), (.27, .03), (.285, .015), (.27, 0), (.0005, 0)], 'h', (l, w, h), 18, m)
loads['tank'] = [drum(-1.30, -.36, .80, 'steel'), drum(-1.30, .36, .80, 'indigo'), drum(-1.92, -.36, .80, 'red'), drum(-1.92, .36, .80, 'steel'), tube('tie1', [(-1.60, -.75, 1.22), (-1.60, -.45, 1.70), (-1.60, .45, 1.70), (-1.60, .75, 1.22)], .018, 'rope', 6, 1), lathe('reel', [(.24, -.16), (.24, -.13), (.10, -.12), (.10, .12), (.24, .13), (.24, .16)], 'w', (-2.36, 0, 1.06), 16, 'wood'), lathe('coil', [(.10, -.12), (.19, -.10), (.19, .10), (.10, .12)], 'w', (-2.36, 0, 1.06), 16, 'rope')] + [tube('stack', [(-.98, s * .78, .9), (-.98, s * .78, 2.42), (-1.10, s * .78, 2.55)], .05, 'chrome', 10, 1) for s in (1, -1)]
# Thepla Bhai: nine days of tiffins, a stove and a striped awning
def tiffin(l, w, h, n, r=.17): return [lathe('tif', [(r * .9, 0), (r, .02), (r, .13), (r * .93, .145)], 'h', (l, w, h + i * .15), 16, 'chrome') for i in range(n)] + [lathe('lid', [(r, .0), (r * .8, .05), (.03, .06), (.0005, .10)], 'h', (l, w, h + n * .15), 16, 'chrome'), tube('hnd', [(l, w - r, h + .1), (l, w - r - .01, h + n * .15 + .14), (l, w + r + .01, h + n * .15 + .14), (l, w + r, h + .1)], .010, 'steel', 6, 1)]
awn = grid('awn', lambda u, v: P(-2.75 + 1.95 * u, (v - .5) * 1.95, 2.42 - .34 * (abs(v - .5) * 2) ** 2 + .05 * math.sin(u * pi)), lin(0, 1, 9), lin(0, 1, 13), 'cloth')
for lp in awn.data.loops: q = awn.data.uv_layers[0].data[lp.index]; q.uv = (.51 + .48 * q.uv[1], .755 + .24 * q.uv[0])
mod(awn, 'SOLIDIFY', thickness=.012); loads['thepla'] = tiffin(-1.25, -.42, .81, 5) + tiffin(-1.25, .02, .81, 6) + tiffin(-1.25, .45, .81, 4) + [lathe('stove', [(.24, 0), (.27, .16), (.20, .22), (.13, .18), (.0005, .16)], 'h', (-2.10, -.10, .81), 14, 'clay'), lathe('pan', [(.0005, .20), (.24, .21), (.29, .27), (.27, .27), (.23, .23), (.0005, .22)], 'h', (-2.10, -.10, .82), 18, 'dark'), awn] + [tube('ap', [(l, w, .85), (l, w, 2.12)], .018, 'wood', 6) for l in (-2.6, -.95) for w in (-.86, .86)]
# three plain friends for the crowd
loads['quilts'] = [quilt(-1.35, 0, 1.02, .19, 1.25, 'cloth'), quilt(-1.80, 0, 1.0, .18, 1.2, 'red'), quilt(-2.22, 0, .99, .17, 1.2, 'cloth'), quilt(-1.58, 0, 1.30, .16, 1.1, 'indigo'), quilt(-2.0, 0, 1.28, .15, 1.0, 'cloth', .05, (.76, .99)), quilt(-.15, 0, 2.10, .12, 1.0, 'cloth')]
loads['flags'] = flag(-2.40, -.72, .85, 3.35) + flag(-2.40, .72, .85, 3.05, 'cloth', .95) + flag(.30, .58, 1.98, 2.95, 'cloth', .7, .4) + [quilt(-1.40, 0, 1.0, .17, 1.2, 'indigo')]
loads['bare'] = [box('crate', .7, .9, .42, 'wood', .02, 1, at=(-1.55, .1, 1.02)), box('crate2', .5, .5, .36, 'wood', .02, 1, at=(-2.1, -.3, .99)), lathe('mat', [(.11, -.6), (.11, .6)], 'w', (-.2, 0, 2.09), 12, 'red', True)]
L = []
for k, v in loads.items():
    o = join(v, 'load_' + k); n = tris(o); L.append(o)
    if n > 3200: mod(o, 'DECIMATE', ratio=3200 / n)
    print('TRIS', o.name, tris(o))

# ---- the jeep of the other gang: tall, square and pale, so it never reads as a friend -----------------------------------------
j = []; JW = .86
def slab(name, poly, w, m='jeep', bev=.03): o = prism(name, rounded(poly, bev), 'w', -w, w, m); soft(o, 35, .02, 2); return o
tub = slab('tub', [(-1.95, .52), (1.98, .52), (2.02, .80), (1.98, 1.12), (.86, 1.20), (.70, 1.16), (-1.95, 1.16)], JW); [cut(tub, lathe('a', [(.53, -2), (.53, 2)], 'w', (l, 0, .46), 32, cap=True)) for l in (1.28, -1.22)]; soft(tub, 35); j.append(tub)
cab = loft('cab', [[P(l, s * w, h) for l, s, w, h in ((.86 - k * .42, -1, .82 - k * .07, 1.18 + k * .74), (.86 - k * .42, 1, .82 - k * .07, 1.18 + k * .74), (-1.93 + k * .05, 1, .82 - k * .07, 1.18 + k * .74), (-1.93 + k * .05, -1, .82 - k * .07, 1.18 + k * .74))] for k in lin(0, 1, 2)], 'jeep')
for w0, w1 in ((-2, 2), ):
    for l0, l1 in ((.38, -.42), (-.56, -1.16), (-1.28, -1.78)): cut(cab, prism('win', rounded([(l0 + .20, 1.26), (l0 - .02, 1.76), (l1, 1.76), (l1, 1.26)] if l0 > .3 else [(l0, 1.26), (l0, 1.76), (l1, 1.76), (l1, 1.26)], .04), 'w', w0, w1))
cut(cab, prism('ws', rounded([(-.68, 1.26), (.68, 1.26), (.62, 1.80), (-.62, 1.80)], .05), 'l', -3, 3)); soft(cab, 30, .015, 2); j.append(cab)
j.append(loft('glass', [[P(l, s * w, h) for l, s, w, h in ((.82 - k * .42, -1, .785 - k * .07, 1.19 + k * .70), (.82 - k * .42, 1, .785 - k * .07, 1.19 + k * .70), (-1.88 + k * .05, 1, .785 - k * .07, 1.19 + k * .70), (-1.88 + k * .05, -1, .785 - k * .07, 1.19 + k * .70))] for k in (0, 1)], 'dark'))
j += [box('stripe', (-1.9, 1.95), (s * JW - .004, s * JW + .012) if s > 0 else (s * JW - .012, s * JW + .004), (.88, 1.0), 'indigo', 0, 1) for s in (1, -1)] + [box('bumpf', (1.98, 2.16), (-.88, .88), (.52, .74), 'trim', .03, 2), box('bumpr', (-2.10, -1.95), (-.88, .88), (.52, .72), 'trim', .03, 2), box('grl', (1.98, 2.04), (-.46, .46), (.80, 1.06), 'trim', .01, 1), box('rf', (-1.78, .34), (-.70, .70), (1.92, 1.965), 'trim', .015, 1), box('bar', (-.42, -.12), (-.66, .66), (1.96, 2.0), 'trim', .01, 1)]
for w in lin(-.36, .36, 7): j.append(box('gb', (2.03, 2.06), (w - .018, w + .018), (.82, 1.04), 'jeep', .005, 1))
j += [box('sr', (-.40, -.14), (.06, .64), (2.0, 2.13), 'roofr', .03, 3), box('sb', (-.40, -.14), (-.64, -.06), (2.0, 2.13), 'roofb', .03, 3)]
for s in (1, -1):
    j += [lathe('hl', [(.125, -.02), (.13, .02), (.11, .03)], 'l', (2.02, s * .63, .94), 18, 'chrome'), lathe('hlb', [(.11, .025), (.07, .045), (.0005, .055)], 'l', (2.02, s * .63, .94), 16, 'lamp'), box('tl', (-1.99, -1.93), (s * .74 - .07, s * .74 + .07), (.84, 1.02), 'tail', .01, 1), box('mir', .10, .20, .16, 'trim', .03, 2, at=(.62, s * .99, 1.30)), box('step', (-.72, .74), (s * .92 - .08, s * .92 + .08), (.42, .47), 'trim', .015, 1)]
    for l in (1.28, -1.22): fl = grid('fl', lambda a, k, l=l, s=s: P(l + (.53 + .04 * k) * math.cos(a), s * (JW - .02 + .12 * k), .46 + (.53 + .05 * k) * math.sin(a)), lin(-.1, pi + .1, 18), lin(0, 1, 3), 'trim'); mod(fl, 'SOLIDIFY', thickness=.02, offset=0); j.append(fl)
    for l in (1.28, -1.22): j.append(grid('lin', lambda a, w, l=l, s=s: P(l + .53 * math.cos(a), s * w, .46 + .53 * math.sin(a)), lin(-.1, pi + .1, 12), [.45, .86], 'dark'))
j += [lathe('sp', [(.18, -.12), (.40, -.11), (.42, 0), (.40, .11), (.18, .10), (.0005, .06)], 'l', (-2.12, .15, 1.12), 20, 'rubber'), tube('ant', [(-1.7, .6, 1.95), (-1.85, .62, 3.1)], .008, 'dark', 5), box('und', (-1.8, 1.9), (-.55, .55), (.40, .56), 'under', .02, 1), tube('ax1', [(1.28, -.7, .43), (1.28, .7, .43)], .05, 'under', 8), tube('ax2', [(-1.22, -.7, .43), (-1.22, .7, .43)], .05, 'under', 8)]
jeep = join(j, 'jeep'); print('TRIS jeep', tris(jeep))
far = dup(g, 'gfar'); mod(far, 'DECIMATE', ratio=.17)  # one light piece for trucks far away, wheels and all
wh = []
for fl in (1.62, -1.5):
    for s in (1, -1): x = lathe('fw', [(.0005, .10 * s), (.22, .10 * s), (.24, .13 * s), (.41, .13 * s), (.43, 0), (.41, -.13 * s), (.0005, -.13 * s)], 'w', (fl, s * .79, .43), 12, 'rubber'); wh.append(x)
far = join([far] + wh, 'gfar'); print('TRIS gfar', tris(far))
allg = [g, gw, jeep, far] + L
if 'preview' in ARG:
    vs = []
    def place(objs, l, w, wheels=((1.62, -1.5))):
        for o in objs + [gw]: o.hide_render = True
        for o in objs: x = dup(o, 'v'); x.hide_render = False; x.data.transform(Matrix.Translation(P(l, w, 0))); vs.append(x)
        for fl in wheels:
            for s in (1, -1): x = dup(gw, 'v', matrix=(Matrix.Rotation(pi, 4, 'Z') if s < 0 else Matrix.Identity(4))); x.hide_render = False; x.data.transform(Matrix.Translation(P(l + fl, w + s * .79, .43))); vs.append(x)
    for i, o in enumerate(L): place([g, o], -(i // 4) * 7.5, (1.5 - i % 4) * 3.6)
    place([jeep], 5.5, 3.4, (1.28, -1.22)); preview(f'{OUT}/gang.png', (-19, 8.5, 5.2), (-1.4, 0.3, .9), 45, (1500, 800), 32, sun=(-.9, 24))
if 'export' in ARG:
    for o in allg: o.hide_render = True
    for o in (g, jeep, far): o.hide_render = False; bake_ao([o], .55, 32); o.hide_render = True
    for o in [gw] + L: o.hide_render = False; bake_ao([o], .35, 24, ground=False); o.hide_render = True
    for o in allg: o.hide_render = False
    export(os.path.join(OUT, 'gang.glb'), allg)
