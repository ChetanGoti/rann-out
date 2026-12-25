# The DJ lorry: the drum lorry's painted cab, chassis and bed, carrying speakers on three sides, big horns over the cab and a DJ on the roof.
# Run: Blender -b -P djlorry.py -- [preview] [export]     (paint first: Blender -b -P lorry_art.py)
import os, json
SRC = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'lorry.py')).read(); cutat = lambda a, b=None: SRC[SRC.index(a) if a else 0:SRC.index(b) if b else None]
exec(compile(cutat(None, '# ---- speaker wall'), 'lorry.py', 'exec'))
BASE, OUTW, BACK, FRONT, CW = 1.80, 1.36, -3.97, .95, .884   # floor of the wall, its half width, its two ends, one speaker's width
ROWS = [(BASE, .98), (BASE + 1.0, .98), (BASE + 2.0, .56)]; DECK = BASE + 2.60; SPOTS = []; TW = []
def frame(a, b, d, c): return skin(ringframe('sf', rounded([(-a / 2 + .012, .012), (a / 2 - .012, .012), (a / 2 - .012, b - .012), (-a / 2 + .012, b - .012)], .03, 2), rounded([(-a / 2 + .055, .055), (a / 2 - .055, .055), (a / 2 - .055, b - .055), (-a / 2 + .055, b - .055)], .02, 2), lambda x, y, e: (-d / 2 - e, x, y), 0, .030, back=0), 'plank', c)
def turn(q, l, w, h, yaw): q.data.transform(Matrix.Translation(P(l, w, h)) @ Matrix.Rotation(yaw, 4, 'Z')); return q
def spot(l, w, h, yaw, r, x, y, d):  # where a cone goes, in game space: x (left), y (up), z (ahead), which way it faces, its radius
    c, s = math.cos(yaw), math.sin(yaw); bx, by = x * c - (d / 2 + .006) * s, x * s + (d / 2 + .006) * c; SPOTS.append([round(w + bx, 3), round(h + y, 3), round(l - by, 3), round(pi + yaw, 4), r])
def cab(l, w, h, yaw, row, i):
    a, b, d = CW, ROWS[row][1], .50; body, rim = [(RUSTT, OCH), (TEALT, OCH), (OCH, RUSTT)][(i + row) % 3]; q = [plank((-d / 2, d / 2), (-a / 2, a / 2), (0, b), body, 'plank', .016, 1), frame(a, b, d, rim), grid('sb', lambda x, y: P(-d / 2 - .004, x, y), [-a / 2 + .04, a / 2 - .04], [.04, b - .04], 'baffle')]; face_out(q[2], (0, 0, .4))
    if row == 0: spot(l, w, h, yaw, .375, 0, .49, d)
    if row == 1: spot(l, w, h, yaw, .275, 0, .37, d); [spot(l, w, h, yaw, .115, x, .80, d) for x in (-.24, 0, .24)]
    if row == 2:  # two square trumpets for the high notes
        for x in (-.205, .205):
            L = [[P(-d / 2 - e, x + sx * ww, .28 + sy * hh) for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))] for e, ww, hh in ((.05, .175, .20), (.055, .160, .185), (.0, .115, .10), (-.12, .04, .04))]; o = loft('trum', L, 'lorry', cap=False); face_out(o, (-3, x, .28)); skin(o, 'sheet', (.95, .78, .42)); q.append(o); q.append(grid('trk', lambda u, v: P(-d / 2 + .10, x + u, .28 + v), [-.06, .06], [-.06, .06], 'dark')); face_out(q[-1], (3, 0, .28))
    return turn(J(q, 'speaker'), l, w, h, yaw)
sl = [FRONT - CW * (i + .5) for i in range(5)]
for row, (h, _) in enumerate(ROWS):
    for s in (1, -1): [tag('speakers', cab(l, s * (OUTW - .25), h, -s * pi / 2, row, i + (s < 0))) for i, l in enumerate(sl)]
    for i, w in enumerate((-.905, 0, .905)): tag('speakers', cab(BACK + .25, w, h, 0, row, i + 1))
# floor under the wall, belts between the rows, a roof to stand on
def belt(h0, h1, b, out=.035):
    for s in (1, -1): o = plank((BACK - out, FRONT + .02), tuple(sorted((s * (OUTW - .30), s * (OUTW + out)))), (h0, h1), RUSTT, 'plank', .012, 0); band(o, b, 0, h0 + .006, h1 - .006, per=2.6, sel=face(1, s)); tag('belts', o)
    o = plank((BACK - out, BACK + .30), (-OUTW, OUTW), (h0, h1), RUSTT, 'plank', .012, 1); band(o, b, 1, h0 + .006, h1 - .006, per=2.6, sel=face(0, -1)); tag('belts', o)
belt(BASE - .13, BASE, 'b4', .04); belt(DECK - .02, DECK + .10, 'b2', .06)
tag('deck', plank((BACK, FRONT), (-OUTW, OUTW), (BASE - .06, BASE - .02), DARKW, 'wood', 0, 0), plank((BACK, FRONT), (-OUTW, OUTW), (DECK, DECK + .06), (.95, .9, .85), 'wood', 0, 0), plank((FRONT - .02, FRONT + .04), (-OUTW, OUTW), (BASE - .1, DECK + .1), TEALT, 'plank', .01, 2))
# painted parapet round the roof: peacocks on the sides, the big sun at the back
PH0, PH1 = DECK + .10, DECK + .56
for s in (1, -1):
    for i in range(3):
        a, b = lerp(BACK, FRONT, i / 3), lerp(BACK, FRONT, (i + 1) / 3); o = grid('para', lambda l, h: P(l, s * (OUTW + .01), h), [a + .02, b - .02], [PH0, PH1], 'lorry'); face_out(o, (0, 0, PH0), 0); pic(o, ('bayA', 'bayB')[i % 2], lambda l, w, h: ((l - a) / (b - a) if s < 0 else 1 - (l - a) / (b - a), (h - PH0) / (PH1 - PH0))); oi = dup(o, 'pin'); oi.data.flip_normals(); oi.data.transform(Matrix.Translation(P(0, -s * .03, 0))); skin(oi, 'plank', RUSTT); tag('parapet', o, oi)
    tag('parapet', plank((BACK - .04, FRONT + .04), tuple(sorted((s * (OUTW - .05), s * (OUTW + .05)))), (PH1, PH1 + .06), OCH, 'wood', .012, 0))
o = grid('para', lambda w, h: P(BACK - .01, w, h), lin(-OUTW, OUTW, 9), [PH0, PH1], 'lorry'); face_out(o, (0, 0, PH0), 1); pic(o, 'gate', lambda l, w, h: (abs(w) / OUTW, (h - PH0) / (PH1 - PH0))); oi = dup(o, 'pin'); oi.data.flip_normals(); oi.data.transform(Matrix.Translation(P(.03, 0, 0))); skin(oi, 'plank', RUSTT); tag('parapet', o, oi, plank((BACK - .05, BACK + .05), (-OUTW - .04, OUTW + .04), (PH1, PH1 + .06), OCH, 'wood', .012, 1))
# the DJ's table looks back at everyone who follows
DL, DH = -2.55, DECK + .06; tb = plank((DL - .32, DL + .32), (-.85, .85), (DH, DH + .98), TEALT, 'plank', .015, 1); fr = grid('tf', lambda w, h: P(DL - .335, w, h), lin(-.82, .82, 7), [DH + .52, DH + .95], 'lorry'); face_out(fr, (0, 0, DH), 1); pic(fr, 'bayB', lambda l, w, h: ((w + .82) / 1.64, (h - DH - .52) / .43)); tag('table', tb, fr, plank((DL - .38, DL + .36), (-.92, .92), (DH + .98, DH + 1.03), DARKW, 'wood', .01, 1))
for s in (1, -1): c = (DL, s * .52, DH + 1.03); tag('table', box('deckb', (DL - .24, DL + .24), (s * .52 - .26, s * .52 + .26), (c[2], c[2] + .06), 'steel', .01, 1), lathe('plat', [(.0005, .085), (.20, .085), (.205, .075), (.205, .06)], 'h', c, 24, 'dark'), lathe('lab', [(.0005, .088), (.065, .088), (.066, .084)], 'h', c, 14, 'red'), tube('arm', [(DL + .16, s * .52 + .20, c[2] + .11), (DL - .02, s * .52 + .17, c[2] + .11), (DL - .08, s * .52 + .12, c[2] + .095)], .007, 'chrome', 5))
tag('table', box('mix', (DL - .20, DL + .22), (-.20, .20), (DH + 1.03, DH + 1.12), 'steel', .012, 1), *[lathe('kn', [(.014, 0), (.012, .022), (.0005, .024)], 'h', (DL - .12 + i * .08, -.12 + j * .08, DH + 1.12), 6, ('cream', 'mari')[(i + j) % 2]) for i in range(4) for j in range(4)])
# big trumpets over the cab, as at a village fair, and four at the back corners
def trumpet(l, w, h, yaw, tilt, c, s=1.0):
    o = lathe('horn', [(.0005, -.20), (.055, -.19), (.062, -.10), (.040, -.06), (.048, .06), (.085, .18), (.155, .27), (.210, .30), (.206, .308), (.140, .27), (.060, .15), (.0005, .05)], 'l', (0, 0, 0), 20, 'lorry'); skin(o, 'sheet', c); o.data.transform(Matrix.Translation(P(l, w, h)) @ Matrix.Rotation(yaw, 4, 'Z') @ Matrix.Rotation(-tilt, 4, 'X') @ Matrix.Scale(s, 4)); return o
for i, w in enumerate((-1.02, -.34, .34, 1.02)): tag('horns', trumpet(FRONT + .30, w, DECK - .32, 0, -.03, [(.95, .78, .42), (.9, .95, 1)][i % 2], 1.45))
for i, w in enumerate((-.70, 0, .70)): tag('horns', trumpet(FRONT + .26, w, DECK + .26, 0, .05, [(.9, .95, 1), RUSTT][i % 2], 1.2))
for w in (-1.02, -.34, .34, 1.02): tag('horns', box('hb', (FRONT, FRONT + .14), (w - .04, w + .04), (DECK - .36, DECK - .28), 'steel', .006, 1))
# steel frame over the roof with eight lamps
TOPH = DECK + 2.62; LIGHTS = []; C4 = [(l, s * (OUTW - .06)) for l in (FRONT - .10, BACK + .10) for s in (1, -1)]
def truss(a, b, k=.13, n=7):
    a, b = Vector(a), Vector(b); d = (b - a).normalized(); up = Vector((0, 0, 1)) if abs(d.z) < .9 else Vector((1, 0, 0)); s = d.cross(up).normalized() * k; u = up * k * .9; q = [s * .5, -s * .5, u]
    [tag('truss', tube('t', [a + x, b + x], .017, 'steel', 5)) for x in q]; [tag('truss', tube('t', [a.lerp(b, i / n) + q[i % 3], a.lerp(b, (i + 1) / n) + q[(i + 1) % 3]], .009, 'steel', 3, cap=False)) for i in range(n)]
for l, w in C4: truss((l, w, DECK + .06), (l, w, TOPH))
for s in (1, -1): truss((FRONT - .10, s * (OUTW - .06), TOPH), (BACK + .10, s * (OUTW - .06), TOPH), .14, 14)
for l in (FRONT - .10, BACK + .10): truss((l, -OUTW + .06, TOPH), (l, OUTW - .06, TOPH), .14, 8)
for l, w in [(BACK + .10, x) for x in (-.95, -.32, .32, .95)] + [(-.6, 1.30), (-.6, -1.30), (FRONT - .1, .7), (FRONT - .1, -.7)]:
    LIGHTS.append([w, round(TOPH - .24, 3), l]); tag('lamps', lathe('lh', [(.0005, .13), (.075, .12), (.095, .04), (.10, -.10), (.085, -.105)], 'h', (l, w, TOPH - .15), 12, 'trim'), lathe('ll', [(.084, -.098), (.0005, -.085)], 'h', (l, w, TOPH - .15), 12, 'glow'), box('ly', (l - .02, l + .02), (w - .12, w + .12), (TOPH - .04, TOPH), 'steel', 0))
# cloth and light: swags under each belt, tassels, pennants, marigolds, strings of bulbs
def swag(f, n, h, dn=.20):
    o = grid('swag', lambda u, v: P(*(lambda q: (q[0], q[1], h - v * (dn * .72 + .06 * abs(math.sin(u * n * pi)))))(f(u, v))), lin(0, 1, n * 6 + 1), [0, .5, 1], 'cloth'); cloth(o, 0, n / 3.0, .012, .238); return o
for s in (1, -1): o = swag(lambda u, v: (lerp(BACK, FRONT, u), s * (OUTW + .075 + .012 * math.sin(u * 60) * v)), 7, DECK + .0, .19); face_out(o, (-1.5, 0, DECK), 0); tag('cloths', o)
o = swag(lambda u, v: (BACK - .075 - .012 * math.sin(u * 40) * v, lerp(-OUTW - .05, OUTW + .05, u)), 4, DECK, .19); face_out(o, (0, 0, DECK), 1); tag('cloths', o)
for s in (1, -1): [tag('tassels', tassel(l, s * (OUTW + .065), BASE - .135, 1.15, ('red', 'cream', 'indigo')[i % 3], None, 5)) for i, l in enumerate(lin(BACK + .1, FRONT - .1, 19))]
[tag('tassels', tassel(BACK - .07, w, BASE - .135, 1.15, ('red', 'cream', 'indigo')[i % 3], None, 5)) for i, w in enumerate(lin(-1.25, 1.25, 11))]
def string(a, b, sag, n):
    f = lambda t: (lerp(a[0], b[0], t), lerp(a[1], b[1], t), lerp(a[2], b[2], t) - sag * 4 * t * (1 - t)); tag('bulbs', tube('wire', [f(t) for t in lin(0, 1, 9)], .006, 'dark', 3, cap=False)); [tag('bulbs', lathe('bulb', [(.0005, -.075), (.029, -.052), (.013, -.012)], 'h', f((i + .5) / n), 6, 'glow')) for i in range(n)]; return f
for s in (1, -1):
    string((FRONT - .1, s * OUTW, TOPH - .05), (BACK + .1, s * OUTW, TOPH - .05), .55, 17); string((FRONT + .02, s * 1.2, DECK + .7), (3.2, s * .95, 3.40), .18, 9); f = lambda q, s=s: (lerp(FRONT - .1, BACK + .1, q), s * (OUTW - .02), TOPH + .0); tag('pennants', pennants(lambda q, d, i: (lambda p: (p[0] - .10 * d, p[1] + s * .10 * d * math.sin(i * 1.9), p[2] - d))(f(q)), 17, .26, s > 0))
string((BACK + .02, -OUTW, TOPH - .05), (BACK + .02, OUTW, TOPH - .05), .34, 10); f = lambda q: (BACK + .02, lerp(-1.24, 1.24, q), TOPH); tag('pennants', pennants(lambda q, d, i: (lambda p: (p[0] - .12 * d, p[1], p[2] - d))(f(q)), 9, .24, 1))
exec(compile(cutat('def garland(', 'tag(\'garland\''), 'lorry.py', 'exec')); tag('garland', garland([(3.74, -.52, 1.50), (3.79, 0, 1.52), (3.74, .52, 1.50)], 29, 1.0, .13), garland([(DL - .36, -.85, DH + 1.0), (DL - .38, 0, DH + 1.0), (DL - .36, .85, DH + 1.0)], 31, 1.0, .12))
POLES = [(l, w, TOPH + 1.25 + .2 * (i % 2)) for i, (l, w) in enumerate(C4)]; lean = lambda l, w, h: (l, w, h)
for l, w, h in POLES: p = tube('pole', [(l, w, TOPH), (l, w, h)], .026, 'lorry', 7); skin(p, 'plank', (.62, .40, .19), 230, 2); tag('poles', p, lathe('tip', [(.018, 0), (.040, .03), (.040, .05), (.014, .08), (.020, .11), (.0005, .20)], 'h', (l, w, h), 8, 'chrome'))
exec(compile(cutat('# ---- the four long pennants', '# ---- finish'), 'lorry.py', 'exec')); flag.name = 'djflag'; flag.data.name = 'djflag'
# ---- one loose cone, pushed in and out by the music, and the light round it. Radius 1; the game sizes it.
def loose(n, *o): q = J(list(o), n); q.data.color_attributes.active_color = q.data.color_attributes['TINT']; return q
con = loose('djcone', lathe('c', [(1.0, .02), (.93, .075), (.84, .03), (.62, -.10), (.36, -.20)], 'l', (0, 0, 0), 28, 'cone'), lathe('c', [(.38, -.20), (.30, -.10), (.16, -.055), (.0005, -.045)], 'l', (0, 0, 0), 16, 'conecap')); [setattr(p, 'use_smooth', True) for p in con.data.polygons]; face_out(con, (-5, 0, 0))
rin = loose('djring', lathe('r', [(1.02, .0), (1.03, .06), (1.10, .07), (1.12, .0)], 'l', (0, 0, 0), 28, 'steel'))
# ---- finish: the drum lorry's, with this body and a light copy for far away
exec(compile(cutat('# ---- finish', "if 'preview' in ARG"), 'lorry.py', 'exec')); body.name = body.data.name = 'djbody'
def cones(src):
    out = []
    for x, y, z, a, r in SPOTS: q = dup(src, 'k'); q.data.transform(Matrix.Translation(Vector((x, -z, y))) @ Matrix.Rotation(a, 4, 'Z') @ Matrix.Scale(r, 4)); out.append(q)
    return out
if 'preview' in ARG:
    ws = copies() + cones(con) + cones(rin); con.hide_render = rin.hide_render = True
    for k, (c, t, ln, su) in {'rear': ((-14, 6.5, 4.0), (-.4, 0, 3.3), 38, -.7), 'front': ((13.5, 7, 3), (.4, 0, 3.4), 38, 2.1), 'side': ((-1, 13, 3), (-.4, 0, 3.5), 34, 1.2)}.items():
        if k in os.environ.get('VIEWS', 'rear,front'): preview(f'{OUT}/djlorry-{k}.png', c, t, ln, sun=(su, 20), samples=32, size=(1280, 800))
    for w in ws: kill(w)
    con.hide_render = rin.hide_render = False
if 'export' in ARG:
    far = dup(body, 'djfar'); ws = copies() + cones(con); far = join([far] + ws, 'djfar'); W.hide_render = False; mod(far, 'DECIMATE', ratio=.10); print('TRIS djfar', tris(far))
    for o in (far, flag, con, rin, W): o.hide_render = True
    bake_ao([body], .8, 48); body.hide_render = True; con.hide_render = False; bake_ao([con], .5, 32, ground=False); con.hide_render = True; rin.hide_render = False; bake_ao([rin], .1, 16, ground=False); rin.hide_render = True; far.hide_render = False; bake_ao([far], .8, 32)
    for o in (body, con, rin, far):
        me = o.data; n = len(me.vertices); A, T = np.zeros(n * 4, np.float32), np.zeros(n * 4, np.float32); ca = me.color_attributes; ca['AO'].data.foreach_get('color', A); ca['TINT'].data.foreach_get('color', T); A, T = A.reshape(-1, 4), T.reshape(-1, 4)
        thin = np.zeros(n, bool); k = [i for i, m in enumerate(me.materials) if m and m.name == 'sail']; [thin.__setitem__(list(p.vertices), True) for p in me.polygons if p.material_index in k]
        A = .26 + .74 * A ** .75; out = A * T; out[thin, 0] = A[thin, 0]; out[thin, 1:3] = T[thin, 1:3]; out[:, 3] = 1; ca['AO'].data.foreach_set('color', np.clip(out, 0, 1).ravel()); ca.active_color = ca['AO']; ca.render_color_index = ca.find('AO')
    for o in (body, con, rin, far, flag): o.hide_render = False
    export(os.path.join(OUT, 'djlorry.glb'), [body, con, rin, far, flag]); json.dump({'cones': SPOTS, 'lights': LIGHTS, 'deck': DH, 'table': DL, 'top': TOPH}, open(os.path.join(OUT, 'djlorry.json'), 'w')); print('CONES', len(SPOTS))
    open(os.path.join(HERE, '..', 'js', 'djrig.js'), 'w').write(open(os.path.join(HERE, 'djlorry.py')).read().split('\n# The DJ')[0].replace('# ', '// ', 3) + '\n// Made by blender/djlorry.py. Do not edit. cones: x, y, z, facing, radius. lights: x, y, z. Metres, from the middle of the lorry.\n\'use strict\';\nconst DJRIG = ' + json.dumps({'cones': SPOTS, 'lights': LIGHTS, 'deck': round(DH, 3), 'table': DL, 'top': TOPH}) + ';\n')
