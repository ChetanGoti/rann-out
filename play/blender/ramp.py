# A jump: old planks on a bank of packed salt, sacks at the lip, painted boards that point the way, two flags.
# The shape is the same one js/ramps.js drives on: 10 m up, 2.3 m high, 7.2 m wide, then a salt slope down.
# Run: Blender -b -P ramp.py -- [preview] [export]
import os
SRC = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'lorry.py')).read(); exec(compile(SRC[:SRC.index('# ---- cab ')], 'lorry.py', 'exec')); mat('salt', (.93, .90, .87), .9)
UP, HIGH, HALFW, SIDE, DOWN = 10.0, 2.3, 3.6, 2.6, 5.0; rr = np.random.default_rng(4)
def prof(l): return HIGH * max(0, min(1, (l + UP) / UP)) ** 1.18 if l <= 0 else HIGH * (1 - sm(0, DOWN, l))
def side(w): return 1 - sm(HALFW + .15, HALFW + SIDE, abs(w))
ls = lin(-UP - .6, 0, 27) + lin(.25, DOWN + .5, 14); ws = lin(-HALFW - SIDE - .4, -HALFW - .1, 11) + lin(-HALFW, HALFW, 9) + lin(HALFW + .1, HALFW + SIDE + .4, 11)
def bank(l, w):
    e = min(1, abs(abs(w) - HALFW) * 1.2) if abs(w) > HALFW else 0; e = max(e, sm(.3, 1.2, l)); n = .13 * math.sin(l * 2.1 + w * 1.3) * math.sin(w * 2.7 - l * .8) + .07 * math.sin(l * 5.3 + w * 4.1); h = prof(l) * side(w)
    return P(l + .10 * math.sin(w * 2.2) * e, w, (h - .05 + n * e * min(1, h * 1.4)) if h > .015 else -.12)
b = grid('bank', bank, ls, ws, 'salt'); face_out(b, (-2, 0, -9)); parts.append(b)
slope = lambda l: math.atan((prof(l + .05) - prof(l - .05)) / .1); l = -UP + .30; i = 0
while l < -.12:  # planks across, no two the same
    d = .30 + .07 * rr.random(); x = HALFW + .05 + .16 * rr.random(); y = HALFW + .05 + .16 * rr.random(); a = slope(l + d / 2); o = box('pl', (-d / 2 + .012, d / 2 - .012), (-x, y), (-.045, .012 + .012 * rr.random()), 'lorry', .010, 1); skin(o, 'wood' if rr.random() < .7 else 'plank', [(.95, .85, .75), (.75, .62, .55), RUSTT, (1, .9, .78)][int(rr.random() * 4) if rr.random() < .5 else 0], 200, 1)
    o.data.transform(Matrix.Translation(P(l + d / 2, 0, prof(l + d / 2) + .015)) @ Matrix.Rotation(-a, 4, 'X') @ Matrix.Rotation((rr.random() - .5) * .025, 4, 'Z')); tag('planks', o); l += d * math.cos(a); i += 1
for s in (1, -1):  # painted boards on edge along both sides, arrows pointing up the ramp
    us = lin(-UP + .5, -.05, 12); o = grid('edge', lambda l, v: P(l, s * (HALFW + .24), prof(l) - .10 + v * .36), us, [0, 1], 'lorry'); face_out(o, (-4, 0, 1), 0); d = uvl(o).data
    x0, y0, x1, y1 = REG['b4']
    for p in o.data.polygons:
        for k in p.loop_indices: c = o.data.vertices[o.data.loops[k].vertex_index].co; L = -c.y; v = (c.z - prof(L) + .10) / .36; d[k].uv = (L / 9.0, 1 - lerp(y1 - 2, y0 + 2, v) / 1024)
    tint(o, T0); oi = dup(o, 'edin'); oi.data.flip_normals(); oi.data.transform(Matrix.Translation(P(0, -s * .05, 0))); cap = bar([(l, s * (HALFW + .215), prof(l) + .27) for l in us], [(-.035, -.012), (.035, -.012), (.035, .016), (-.035, .016)]); skin(cap, 'wood', OCH, 230, 0); tag('edges', o, oi, cap)
    for l in (-8.2, -5.4, -2.6, -.12): q = box('st', (l - .05, l + .05), (s * (HALFW + .29) - .05, s * (HALFW + .29) + .05), (prof(l) - .7, prof(l) + .36), 'lorry', .01, 1); skin(q, 'wood', DARKW, 230, 2); tag('edges', q)
    pole = tube('pole', [(-.10, s * (HALFW + .36), HIGH - .6), (-.10, s * (HALFW + .38), HIGH + 1.6), (-.14, s * (HALFW + .44), HIGH + 3.5)], .035, 'lorry', 7); skin(pole, 'plank', (.62, .40, .19), 230, 2); tag('poles', pole)
    f = grid('flag', lambda u, v: P(-.14 - u * 1.5, s * (HALFW + .44) + .12 * math.sin(u * 6 + s) * u, HIGH + 3.45 - lerp(.5, v, 1 - .75 * u) * .85 - .16 * u * u), lin(0, 1, 13), lin(0, 1, 4), 'cloth'); c = 0 if s > 0 else 1
    for lp in uvl(f).data: u, v = lp.uv; lp.uv = ((c + .03 + .94 * v) / 8, .495 - .24 * u)
    tag('flags', f)
    for k in range(9): tag('tassels', tassel(-UP + 1.2 + k * .95, s * (HALFW + .27), prof(-UP + 1.2 + k * .95) - .10, 1.2, ('red', 'cream', 'indigo')[k % 3], None, 5))
def sack(l, w, h, yaw):  # a full sack of salt, tied at the neck
    o = loft('sack', [[P(.46 * u, .23 * r * math.cos(t) * (1 + .1 * math.sin(3 * t + u * 4)), .13 * r * math.sin(t)) for t in lin(0, 2 * pi, 13)[:-1]] for u, r in ((-1, .35), (-.92, .8), (-.6, 1), (0, 1.06), (.6, 1), (.9, .7), (1.0, .28), (1.12, .42))], 'cream'); o.data.transform(Matrix.Translation(P(l, w, h)) @ Matrix.Rotation(yaw, 4, 'Z')); return o
for k in range(8): tag('sacks', sack(.22, -3.15 + k * .9, HIGH - .10, pi / 2 + (rr.random() - .5) * .3))
for k, (l, w, yw) in enumerate(((-UP + .4, HALFW + .75, .4), (-UP + 1.2, -HALFW - .85, 1.9), (-UP + .5, -HALFW - .7, .3), (-UP + 1.0, HALFW + 1.1, 2.0))): tag('sacks', sack(l, w, .13, yw))
R = J(parts, 'ramp'); R.data.color_attributes.active_color = R.data.color_attributes['TINT']; print('TRIS ramp', tris(R))
nt = MATS['lorry'].node_tree; bs = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED'); im = next(n for n in nt.nodes if n.type == 'TEX_IMAGE'); at = nt.nodes.new('ShaderNodeAttribute'); at.attribute_name = 'TINT'; mx = nt.nodes.new('ShaderNodeVectorMath'); mx.operation = 'MULTIPLY'; nt.links.new(im.outputs['Color'], mx.inputs[0]); nt.links.new(at.outputs['Color'], mx.inputs[1]); nt.links.new(mx.outputs[0], bs.inputs['Base Color'])
if 'preview' in ARG: preview(f'{OUT}/ramp-a.png', (-15, 7, 3.2), (-3, 0, 1.2), 38, sun=(-.7, 20)); preview(f'{OUT}/ramp-b.png', (10, 9, 3.4), (-1, 0, 1.2), 38, sun=(1.2, 20))
if 'export' in ARG:
    bake_ao([R], .9, 48); me = R.data; n = len(me.vertices); A, T = np.zeros(n * 4, np.float32), np.zeros(n * 4, np.float32); ca = me.color_attributes; ca['AO'].data.foreach_get('color', A); ca['TINT'].data.foreach_get('color', T); A, T = A.reshape(-1, 4), T.reshape(-1, 4); out = (.26 + .74 * A ** .75) * T; out[:, 3] = 1; ca['AO'].data.foreach_set('color', np.clip(out, 0, 1).ravel()); ca.active_color = ca['AO']; ca.render_color_index = ca.find('AO'); export(os.path.join(OUT, 'ramp.glb'), [R])
