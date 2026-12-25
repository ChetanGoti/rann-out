# Everything behind and under the cab: load bed, chassis, wheels, loudspeakers, horns, the roof with its frame, lamps, flags and bunting.
from cab import *


# ---------------------------------------------------------------- wheel
def wheel():
    """Tall cross-ply tyre with a deep bar tread on a dished steel disc painted with petals. Axis w; the painted side looks to +w."""
    with hold() as q:
        side = [(.262, .104), (.268, .112), (.280, .117), (.292, .118), (.300, .122), (.306, .1225), (.312, .122), (.330, .1295), (.350, .1345), (.356, .1365), (.362, .1355), (.385, .1385), (.410, .1385), (.418, .1405), (.424, .1385), (.440, .1345), (.455, .1285), (.468, .121), (.478, .110), (.484, .092)]; prof = side + [(.486, .05), (.4865, 0), (.486, -.05)] + [(r, -w) for r, w in reversed(side)]; lathe(prof, 'w', seg=192, mat='tyre', ang=70)
        # tread bars: two rows meeting in a zigzag, each bar turning over the shoulder
        n = 34; V, F = [], []
        for i in range(n):
            for s in (1, -1):
                a0 = (i + (.5 if s < 0 else 0)) / n * 2 * pi; wd = 2 * pi / n * .60; path = [(.007, .5030, 0), (.045, .5030, .032), (.092, .5005, .052), (.112, .4930, .058), (.128, .4760, .060), (.1355, .4560, .060)]; ro = [.480, .480, .479, .474, .462, .448]; b = len(V); m = 8
                for (w, r, sk), rb in zip(path, ro):
                    for t, rr in ((-.5, rb), (-.485, r - .0035), (-.44, r), (-.15, r), (.15, r), (.44, r), (.485, r - .0035), (.5, rb)): a = a0 + t * wd + sk * s * 1.0; V.append(P(rr * math.cos(a), s * (w - (.0015 if abs(t) > .48 else 0)), rr * math.sin(a)))
                F += [(b + j * m + k, b + j * m + k + 1, b + (j + 1) * m + k + 1, b + (j + 1) * m + k) for j in range(len(path) - 1) for k in range(m - 1)] + [tuple(b + k for k in range(m)), tuple(b + (len(path) - 1) * m + k for k in range(m))]
        fin(fixn(obj(V, F)), 'tyre', ang=30)
        for s in (1, -1):  # moulded marks on the wall, no words: ribs and small bars
            scatter(*_bar(), [Matrix.Rotation(-2 * pi * i / 72, 4, 'X') @ T(0, s * .1375, .398) for i in range(72) if i % 24 < 15], 'tyre'); scatter(*_bar(), [Matrix.Rotation(-2 * pi * (i + .5) / 40, 4, 'X') @ T(0, s * .128, .325) @ Matrix.Scale(.6, 4) for i in range(40)], 'tyre')
        def disc(pr, back, flip=1):
            o = lathe(pr + [(r, d - .007 * flip) for r, d in reversed(pr)], 'w', seg=128, mat='disc', keep=False); bm = bmesh.new(); bm.from_mesh(o.data); n_ = len(pr) * 2; bm.verts.ensure_lookup_table(); [bm.faces.new((bm.verts[j], bm.verts[(j + 1) % 128], bm.verts[(n_ - 1) * 128 + (j + 1) % 128], bm.verts[(n_ - 1) * 128 + j])) for j in range(128)]; bm.to_mesh(o.data); bm.free(); fixn(o)
            for i in range(8): a = (i + .5) / 8 * 2 * pi; cut(o, prism([(.183 * math.cos(a) + .0265 * math.cos(t), .183 * math.sin(a) + .0265 * math.sin(t)) for t in lin(0, 2 * pi, 33)[:-1]], 'w', -.3, .3))
            me = o.data; [me.uv_layers.remove(u) for u in list(me.uv_layers)]; vs = me.vertices; me.uv_layers.new(name='ART').data.foreach_set('uv', [z for l in me.loops for c in (vs[l.vertex_index].co,) for z in (.5 - c.y / .258 * .43 * back, .5 + c.z / .258 * .43)]); edkd(o, 40, .02); fin(o, 'disc', ang=35, along=0)
        disc(spl([(.262, .110), (.256, .112), (.250, .106), (.240, .075), (.232, .060), (.215, .064), (.190, .080), (.150, .098), (.098, .104)], 5), -1); disc(spl([(.262, -.110), (.256, -.112), (.250, -.106), (.240, -.02), (.232, .026), (.215, .038), (.190, .052), (.150, .068), (.098, .074)], 5), 1, -1)
        lathe([(.266 + .0075 * math.cos(t), .112 + .010 * math.sin(t)) for t in lin(-1.2, pi, 11)], 'w', seg=160, mat='steel', ed=[0 if 3 < i < 8 else .02 for i in range(11)]); lathe([(.266 + .0075 * math.cos(t), -.112 - .010 * math.sin(t)) for t in lin(-1.2, pi, 11)], 'w', seg=160, mat='steel')
        for s, wn, dp in ((1, .104, 1), (-1, .068, -1)):
            lathe([(.100, wn - .004 * s), (.099, wn + .008 * s), (.090, wn + .012 * s), (.083, wn + .020 * s), (.080, wn + (.050 if s > 0 else -.125)), (.074, wn + (.058 if s > 0 else -.135)), (.060, wn + (.060 if s > 0 else -.140)), (.056, wn + (.074 if s > 0 else -.152)), (.048, wn + (.080 if s > 0 else -.158)), (.001, wn + (.082 if s > 0 else -.160))], 'w', seg=72, mat='enamel', c=TEAL if s > 0 else (.12, .11, .10), ed=[.02, 0, .01, .01, 0, 0, .01, 0, 0, .03]); bolts([((.122 * math.cos(a), wn + .001 * s, .122 * math.sin(a)), (0, s, 0)) for a in lin(0, 2 * pi, 9)[:-1]], .0118); [lathe([(.0062, 0), (.0062, .030 * s), (.005, .033 * s), (.001, .033 * s)], 'w', (.122 * math.cos(a), wn, .122 * math.sin(a)), 14, 'zinc') for a in lin(0, 2 * pi, 9)[:-1]]; bolts([((.069 * math.cos(a), wn + (.059 if s > 0 else -.137), .069 * math.sin(a)), (0, s, 0)) for a in lin(.3, 2 * pi + .3, 7)[:-1]], .0052)
        tube([(.0, .070, .222), (0, .100, .228), (0, .128, .220), (0, .150, .200)], .0042, 'brass', seg=12, cs=6); lathe([(.0058, -.01), (.0062, .008), (.001, .010)], 'w', (0, .152, .197), 14, 'black')
    return merge(q, 'lorry_wheel')
def _bar():
    if 'bar' not in T_: T_['bar'] = tpl(block((-.0045, .0045), (-.0025, .0025), (-.016, .016), 'tyre', bev=.0015, seg=1, keep=False))
    return T_['bar']


# ---------------------------------------------------------------- chassis
def chassis():
    ch = lambda s: rounded([(0, .80), (.07, .80), (.07, .809), (.009, .809), (.009, 1.011), (.07, 1.011), (.07, 1.02), (0, 1.02)], .003, 2)
    for s in (1, -1):
        loft([[P(l, s * (.46 - x), h) for x, h in ch(s)] for l in lin(-3.72, 3.45, 24)], 'under', along=0); bolts([((l, s * .461, h), (0, s, 0)) for l in lin(-3.5, 3.2, 34) for h in ((.84, .98) if int(l * 10) % 2 else (.98,))], .009, 'under')
        for l, w, n, a in ((FA, .52, 6, .62), (RA, .50, 9, .70)):
            for i in range(n): k = a * (1 - i / (n + 1.0)); y = lambda t: .60 - i * .0135 + .11 * abs(t) ** 1.8 * (k / a) ** 1.8; sweep([(l + t * k, s * w, y(t)) for t in lin(-1, 1, 17)], rsec(.075, .0115, .003), 'under', up=(0, 0, 1))
            for x in (-.05, .05): tube([(l + x, s * w - .048, .66), (l + x, s * w - .048, .44), (l + x, s * w + .048, .44), (l + x, s * w + .048, .66)], .009, 'steel', seg=12, cs=2); bolts([((l + x, s * w + y, .665), (0, 0, 1)) for y in (-.048, .048)], .012)
            block((l - .08, l + .08), (s * w - .065, s * w + .065), (.645, .668), 'under'); [block((l + x - .012, l + x + .012), (s * w - .046, s * w + .046), (.50, .67), 'steel', bev=.002) for x in (-a * .52, a * .52)]
            for e in (1, -1): x = l + e * a * .985; lathe([(.028, -.052), (.030, -.046), (.030, .046), (.028, .052)], 'w', (x, s * w, .715), 28, 'under', cap=True); block((x - .024, x + .024), (s * w + .044, s * w + .054), (.69, .86), 'under', bev=.004); block((x - .024, x + .024), (s * w - .054, s * w - .044), (.69, .86), 'under', bev=.004); bolts([((x, s * (w + .054), .715), (0, s, 0)), ((x, s * (w + .054), .84), (0, s, 0))], .011)
        lathe([(.030, -.02), (.036, 0), (.036, .20), (.022, .21), (.022, .34)], 'h', (FA + .20, s * .60, .50), 28, 'under'); lathe([(.030, -.02), (.036, 0), (.036, .20), (.022, .21), (.022, .34)], 'h', (RA + .25, s * .56, .50), 28, 'under')
        for l, w in ((FA, .80), (RA, .60)): lathe([(.001, -.07), (.075, -.07), (.085, -.05), (.085, -.005), (.092, 0), (.085, .005), (.085, .04), (.05, .07), (.001, .07)], 'l', (l - .22, s * w, .56), 40, 'under'); bolts([((l - .22, s * w + .089 * math.cos(a), .56 + .089 * math.sin(a)), (1, 0, 0)) for a in lin(0, 2 * pi, 9)[:-1]], .005); tube([(l - .29, s * w, .57), (l - .38, s * w * .95, .66), (l - .45, s * .47, .84), (l - .6, s * .40, .88)], .009, 'cable', seg=10, cs=6)
        # mud flaps with a painted flower and a chain-stitched lower hem
        patch(lambda w, h: (-2.60 - .05 * (.80 - h) - .012 * math.sin(w * 6) * (.8 - h), s * w, h), lin(.66, 1.24, 16), lin(.20, .82, 16), 'rubber'); patch(lambda w, h: (-2.6035 - .05 * (.80 - h) - .012 * math.sin(w * 6) * (.8 - h), s * w, h), lin(.78, 1.12, 12), lin(.34, .68, 12), 'flap', art=lambda w, h: ((w - .78) / .34, (h - .34) / .34), sup=0); block((-2.62, -2.585), (s * .66, s * 1.24), (.80, .835), 'steel', bev=.003); bolts([((-2.62, s * w, .818), (-1, 0, 0)) for w in lin(.70, 1.20, 6)], .007)
        for i, w in enumerate(lin(.69, 1.21, 9)): hang(-2.64, s * w, .205, .92, ('red', 'indigo', 'ochre')[i % 3], None)
    sweep([(FA, -1.0, .50), (FA, -.80, .495), (FA, -.62, .47), (FA, -.45, .42), (FA, -.3, .415), (FA, .3, .415), (FA, .45, .42), (FA, .62, .47), (FA, .80, .495), (FA, 1.0, .50)], (rounded([(-.045, -.05), (.045, -.05), (.045, -.035), (.012, -.03), (.012, .03), (.045, .035), (.045, .05), (-.045, .05), (-.045, .035), (-.012, .03), (-.012, -.03), (-.045, -.035)], .004, 2), None), 'under', up=(0, 0, 1)); tube([(FA + .16, -.82, .46), (FA + .17, 0, .45), (FA + .16, .82, .46)], .016, 'steel', seg=14, cs=3)
    lathe([(.085, -.98), (.090, -.60), (.078, -.55), (.078, -.27), (.12, -.20), (.185, -.12), (.215, -.05), (.225, -.045), (.225, .045), (.215, .05), (.185, .12), (.12, .20), (.078, .27), (.078, .55), (.090, .60), (.085, .98)], 'w', (RA, 0, WR), 80, 'under'); lathe([(.19, .0), (.18, -.05), (.12, -.10), (.05, -.12), (.001, -.122)], 'l', (RA - .10, 0, WR), 64, 'under'); lathe([(.12, .0), (.10, .12), (.075, .20), (.055, .26), (.001, .26)], 'l', (RA + .10, 0, WR), 48, 'under'); bolts([((RA - .105, .185 * math.cos(a), WR + .185 * math.sin(a)), (-1, 0, 0)) for a in lin(0, 2 * pi, 15)[:-1]], .009, 'under')
    tube([(RA + .42, 0, .515), (.35, 0, .66)], .045, 'under', seg=28); tube([(.45, 0, .665), (1.3, 0, .74)], .045, 'under', seg=28); [(lathe([(.05, -.04), (.062, -.02), (.062, .02), (.05, .04)], 'l', c, 32, 'steel', cap=True), block((c[0] - .02, c[0] + .02), (c[1] - .07, c[1] + .07), (c[2] - .02, c[2] + .02), 'steel')) for c in ((RA + .38, 0, .51), (.40, 0, .66), (1.32, 0, .745))]
    block((1.32, 1.95), (-.17, .17), (.60, .92), 'under', bev=.03, seg=3); lathe([(.17, 0), (.23, .06), (.24, .16), (.20, .20)], 'l', (1.92, 0, .78), 48, 'under', cap=True); block((2.10, 3.10), (-.22, .22), (.66, 1.02), 'under', bev=.03, seg=3); block((2.25, 2.95), (-.18, .18), (.56, .67), 'under', bev=.04, seg=3); [block((1.4 + i * .1, 1.415 + i * .1), (-.178, .178), (.62, .90), 'under', bev=.003) for i in range(6)]
    tube([(2.2, -.36, .72), (1.75, -.42, .62), (1.25, -.62, .60), (.85, -.62, .60)], .030, 'zinc', seg=20, cs=8); lathe([(.03, .32), (.085, .30), (.092, .28), (.092, -.28), (.085, -.30), (.03, -.32)], 'l', (.52, -.62, .60), 48, 'zinc', cap=True); [lathe([(.094, -.012), (.096, 0), (.094, .012)], 'l', (.52 + x, -.62, .60), 40, 'steel') for x in (-.2, .2)]; tube([(.22, -.62, .60), (-.5, -.62, .62), (-1.0, -.60, .68), (-1.35, -.62, .60), (-1.62, -.74, .40)], .030, 'zinc', seg=20, cs=8)
    for l in (-3.68, -2.9, -1.0, .2, 1.3): loft([[P(l + x - .04, w, h + .035) for x, h in rounded([(0, .82), (.08, .82), (.08, .83), (.01, .83), (.01, .97), (.08, .97), (.08, .98), (0, .98)], .003, 2)] for w in (-.42, -.2, .2, .42)], 'under', along=1); bolts([((l - .041, w, h), (-1, 0, 0)) for w in (-.36, .36) for h in (.88, .98)], .009, 'under')
    # tank with ribs, straps and filler, on the driver's side; tool box on the other
    lathe([(.001, -.495), (.10, -.495), (.13, -.503), (.20, -.503), (.235, -.498), (.255, -.485), (.262, -.468), (.262, -.36), (.266, -.35), (.266, -.33), (.262, -.32), (.262, .32), (.266, .33), (.266, .35), (.262, .36), (.262, .468), (.255, .485), (.235, .498), (.20, .503), (.13, .503), (.10, .495), (.001, .495)], 'l', (.62, -.90, .80), 112, 'enamel', GREY, ed=[.03] * 5 + [0, 0, .03, .0, 0, .03, .03, 0, 0, .03, 0, 0] + [.03] * 5); lathe([(.045, 0), (.045, .040), (.055, .042), (.056, .070), (.050, .076), (.001, .078)], 'h', (.90, -1.02, 1.015), 48, 'chrome'); tube([(.90, -1.06, 1.06), (.93, -1.10, 1.02), (.96, -1.12, .98)], .002, 'steel', seg=6, cs=5)
    for l in (.36, .88): loft([[P(l + x, -.90 + r * math.cos(a), .80 + r * math.sin(a)) for x, r in ((-.022, .264), (-.022, .2675), (.022, .2675), (.022, .264))] for a in lin(.25 * pi, 1.75 * pi + .9, 60)], 'steel', cap=False, closed=False); block((l - .03, l + .03), (-.66, -.44), (.60, .64), 'under'); bolts([((l, -.72, 1.03), (0, 0, 1))], .010)
    block((.18, 1.06), (.72, 1.155), (.58, 1.00), 'plank', RED, .008, 3); [block((.17, 1.07), (.71, 1.165), (h - .012, h + .012), 'steel', bev=.003) for h in (.594, .985)]; patch(lambda l, h: (l, 1.158, h), lin(.20, 1.04, 5), lin(.615, .965, 4), 'bayB', art=lambda l, h: (1 - (l - .20) / .84, (h - .615) / .35)); [block((l - .02, l + .02), (1.158, 1.170), (.93, 1.0), 'zinc', bev=.003) for l in (.40, .84)]; lathe([(.018, 0), (.018, .012), (.010, .02), (.001, .02)], 'w', (.62, 1.158, .965), 24, 'brass')
    for s, l in ((1, -.95), (-1, -.62)): lathe([(.02, -.30), (.06, -.298), (.10, -.285), (.118, -.255), (.12, -.24), (.12, .24), (.118, .255), (.10, .285), (.06, .298), (.02, .30)], 'l', (l + (.35 if s < 0 else 0), s * .66, .86), 64, 'under', cap=True); [lathe([(.1215, -.014), (.124, 0), (.1215, .014)], 'l', (l + (.35 if s < 0 else 0) + x, s * .66, .86), 56, 'steel') for x in (-.16, .16)]
    # brake pipes and wiring along the rail
    for w, r, c in ((.375, .006, 'zinc'), (.360, .004, 'brass')): tube([(3.2, w, .93), (1.5, w, .95), (0, w, .94), (-1.4, w, .96), (-2.4, w, .93), (-3.6, w, .95)], r, c, seg=8, cs=6)
    tube([(3.0, -.375, .97), (1.8, -.375, .94), (.5, -.375, .97), (-.8, -.375, .94), (-2.2, -.375, .97), (-3.6, -.40, .94), (-3.76, -.5, .97)], .013, 'cable', seg=12, cs=8)
    sp = T(-.55, .80, .82) @ Matrix.Rotation(math.radians(-90), 4, 'Y'); inst(WHEEL[0], sp); block((-.76, -.68), (.40, 1.10), (1.02, 1.08), 'under'); tube([(-.55, .62, 1.05), (-.55, .80, .82)], .012, 'steel', seg=12)
WHEEL = [None]


# ---------------------------------------------------------------- load bed (its sides show under the loudspeakers)
def planks(l0, l1, w0, w1, h0, h1, n, mat='wood', c=WOOD, along=0, gap=.004, bev=.003, vary=.12, seed=1, axis=1):
    R = random.Random(seed); wd = (w1 - w0) / n
    for i in range(n): k = 1 + R.uniform(-vary, vary); cc = tuple(min(1, x * k) for x in c); a, b = w0 + i * wd + gap / 2, w0 + (i + 1) * wd - gap / 2; d = R.uniform(-.0015, .0015); block((l0, l1) if axis == 1 else (a, b), (a, b) if axis == 1 else (l0, l1), (h0 + d, h1 + d), mat, cc, bev, along=along)
def bed():
    planks(B1, B0, -BW + .02, BW - .02, BH - .04, BH, 13, c=DARKW); [block((l - .045, l + .045), (-1.19, 1.19), (1.03, 1.205), 'wood', DARKW, .008) for l in lin(B0 - .15, B1 + .15, 9)]; [block((B1 + .02, B0 - .02), (s * .42 - .045, s * .42 + .045), (1.020, 1.034), 'wood', DARKW, .004) for s in (1, -1)]
    posts = lin(B0 - .035, B1 + .035, 6); TOP = 1.76
    for s in (1, -1):
        ys = lambda a, b: tuple(sorted((s * a, s * b))); block((B1 - .02, B0 + .02), ys(BW - .05, BW + .02), (1.13, 1.285), 'paintwood', RED, .010, 3); patch(lambda l, h: (l, s * (BW + .0212), h), lin(B1, B0, 60), [1.143, 1.272], 'b2', art=lambda l, h: (l / 2.6 * -s, .01 + .98 * (h - 1.143) / .129), sup=0); block((B1 - .02, B0 + .02), ys(BW - .057, BW + .033), (1.705, TOP), 'paintwood', RED, .012, 3)
        for l in posts: block((l - .040, l + .040), ys(BW - .062, BW + .034), (1.16, TOP + .02), 'paintwood', OCH, .010, 3); bolts([((l, s * (BW + .034), h), (0, s, 0)) for h in (1.21, 1.73)], .010); block((l - .026, l + .026), ys(BW + .033, BW + .038), (1.17, 1.25), 'steel', bev=.002)
        for i, (a, b) in enumerate(zip(posts, posts[1:])):
            a, b = a - .04, b + .04; n = ('bayA', 'bayB')[i % 2]; J = [1.285 + .42 * k for k in (.337, .667)]; hs = sorted([1.285, 1.705] + [j + e for j in J for e in (-.003, 0, .003)] + lin(1.285, 1.705, 12)[1:-1]); patch(lambda l, h: (l, s * (BW - .004 - (.005 if h in J else 0)), h), lin(b, a, 14), hs, n, art=lambda l, h: ((l - b) / (a - b) if s < 0 else 1 - (l - b) / (a - b), (h - 1.285) / .42), sup=0); [rivets([((l, s * (BW - .003), h), (0, s, 0)) for l in (b + .035, a - .035) for h in (1.32, 1.40, 1.46, 1.54, 1.60, 1.68)], .0045)]
            for k in range(5): c, r = lerp(b, a, (k + .5) / 5), abs(a - b) / 10 * .96; loft([[P(c + r * m * math.cos(t), s * (BW - .002 + y), 1.708 - r * .62 * m * math.sin(t)) for t in lin(0, pi, 17)] for y, m in ((0, 1), (.013, 1), (.018, .94), (.018, .7), (.012, .62), (.012, .02))], 'paintwood', (OCH, RED, TEAL)[k % 3], cap=False); lathe([(.012, s * .010), (.010, s * .019), (.001, s * .021)], 'w', (c, s * BW, 1.708 - r * .26), 20, 'paintwood', IVORY)
            ringframe([(b, 1.285), (a, 1.285), (a, 1.705), (b, 1.705)], [(b + .014, 1.299), (a - .014, 1.299), (a - .014, 1.691), (b + .014, 1.691)], lambda x, y, d: (x, s * (BW - .004 + d), y), 0, .012, 'paintwood', RED, back=0, r=.004)
    # tailgate
    hs = sorted([1.285, 1.705] + [1.285 + .42 * k + e for k in (.337, .667) for e in (-.003, 0, .003)] + lin(1.285, 1.705, 10)[1:-1]); J = [1.285 + .42 * k for k in (.337, .667)]; patch(lambda w, h: (B1 - .012 + (.005 if h in J else 0), w, h), lin(-1.17, 1.17, 41), hs, 'gate', art=lambda w, h: (abs(w) / 1.17, (h - 1.285) / .42), sup=0); block((B1 - .010, B1 + .03), (-1.2, 1.2), (1.28, 1.71), 'plank', MAROON); block((B1 - .045, B1 + .045), (-1.22, 1.22), (1.705, TOP), 'paintwood', RED, .012, 3); block((1.0, 1.05), (-1.2, 1.2), (1.25, 1.80), 'plank', RED)
    block((B1 - .03, B1 + .04), (-1.25, 1.25), (1.04, 1.285), 'paintwood', RED, .010, 3); patch(lambda w, h: (B1 - .0312, w, h), lin(-1.24, 1.24, 50), [1.055, 1.270], 'b3', art=lambda w, h: (w / 3.1, .01 + .98 * (h - 1.055) / .215), sup=0)
    for i, w in enumerate(lin(-.90, .90, 10)): r = .094; loft([[P(B1 - .011 - y, w + r * m * math.cos(t), 1.708 - r * .62 * m * math.sin(t)) for t in lin(0, pi, 17)] for y, m in ((0, 1), (.013, 1), (.018, .94), (.018, .7), (.012, .62), (.012, .02))], 'paintwood', (OCH, RED, TEAL)[i % 3], cap=False)
    for w in (-.60, 0, .60): [block((B1 - .022, B1 - .012), (w - .022, w + .022), a, 'steel', bev=.002) for a in ((1.29, 1.42),)]; lathe([(.014, -.03), (.014, .03)], 'w', (B1 - .036, w, 1.29), 20, 'steel', cap=True); bolts([((B1 - .022, w, h), (-1, 0, 0)) for h in (1.33, 1.39)], .008)
    for s in (1, -1):
        p = spl([(B1 - .05, s * 1.21, 1.72), (B1 - .075, s * 1.12, 1.55), (B1 - .05, s * 1.0, 1.44)], 10); L = sum(math.dist(a, b) for a, b in zip(p, p[1:])); n = int(L / .020); d = 0; k = 0
        for a, b in zip(p, p[1:]):
            ln = math.dist(a, b)
            while k * .020 < d + ln and k <= n: t = (k * .020 - d) / ln; c = [lerp(x, y, t) for x, y in zip(a, b)]; dr = P(*(np.array(b) - np.array(a))).normalized(); inst(link(), Matrix.Translation(P(*c)) @ dr.to_track_quat('X', 'Z').to_matrix().to_4x4() @ Matrix.Rotation(pi / 2 * (k % 2) + .3, 4, 'X')); k += 1
            d += ln
        block((B1 - .032, B1 + .02), (s * .93 - .29, s * .93 + .29), (.865, 1.045), 'enamel', RED, .01, 3)
        for w, m in ((1.10, 'tail'), (.93, 'amber'), (.76, 'tail')): inst(coverlamp(.062, m, .42), T(B1 - .034, s * w, .955) @ Matrix.Rotation(pi, 4, 'Z'))
        sweep([(-3.60, s * .60, 1.0), (-3.68, s * .60, .82), (-3.70, s * .60, .60)], rsec(.06, .03, .005), 'under', up=(1, 0, 0)); tube([(B1 + .03, s * .8, .93), (-3.6, s * .6, .90), (-3.4, s * .47, .95)], .006, 'cable', seg=8, cs=5)
    block((-3.76, -3.66), (-1.14, 1.14), (.56, .70), 'enamel', RED, .012, 3); patch(lambda w, h: (-3.7612, w, h), lin(-1.125, 1.125, 40), [.572, .688], 'b4', art=lambda w, h: (abs(w) / 1.4, .01 + .98 * (h - .572) / .116), sup=0)
    for i, w in enumerate(lin(-.60, .60, 11)): hang(-3.73, w, .560, 1.0, ('red', 'indigo', 'ochre')[i % 3], None)
def link():
    if 'link' not in T_: a = .0052; T_['link'] = tube([(0, 0, 0)] and [(x, y, 0) for x, y in rounded([(-.0165, -.0095), (.0165, -.0095), (.0165, .0095), (-.0165, .0095)], .0094, 5)], .0030, 'zinc', seg=8, closed=True, keep=False); T_['link'].data.transform(Matrix.Rotation(pi / 2, 4, 'Z'))
    return T_['link']


# ---------------------------------------------------------------- loudspeakers
BASE, OUTW, BACK, FRONT, CW = 1.80, 1.36, -3.97, .95, .884; ROWS = [(BASE, .98), (BASE + 1.0, .98), (BASE + 2.0, .56)]; DECK = BASE + 2.60; SPOTS = []; DEP = .50; BF = DEP / 2 + .004   # how far the baffle face stands from the middle of the box
def driver(r):
    """The part that moves: pressed paper bowl with ribs, half-roll rubber surround, dust cap, tinsel leads. Faces +l, radius r in metres."""
    big, mid = r > .3, .2 < r <= .3; w = .13 if r > .2 else .20; ri = r * (1 - w); dep = r * (.46 if r > .2 else .52); rc = r * (.33 if big else .30 if mid else .36)
    with hold() as q:
        n = 16; lathe([(r * 1.012, .003), (r * 1.0, .004)] + [(lerp(r * .995, ri, t), .004 + r * w * .50 * math.sin(pi * t) ** .8) for t in lin(.04, .96, n)] + [(ri, .003), (ri - .006, .000)], 'l', seg=144, mat='surround', ang=80)
        if r > .2: [lathe([(lerp(r * .995, ri, t) + .0008 * math.cos(a), .0045 + r * w * .50 * math.sin(pi * t) ** .8 + .0008 * math.sin(a)) for a in lin(0, pi, 5)], 'l', seg=144, mat='surround') for t in (.25, .5, .75)]
        pr = []
        for t in lin(0, 1, 74): R = lerp(ri, rc * .9, t); d = -dep * (t ** .86) * .985 - .001; rib = (r * .013 * max(0, math.sin((t - .10) / .62 * pi * 9)) if .10 < t < .72 else 0) if r > .2 else (r * .008 * max(0, math.sin((t - .1) / .5 * pi * 4)) if .1 < t < .6 else 0); pr.append((R, d + rib))
        lathe(pr, 'l', seg=144, mat='cone', ang=80); zc = -dep * .86; lathe([(ri + .001, -.001), (ri - .012, -.001 - .012 * .5), (ri - .014, .0004 - .012 * .5), (ri - .002, .0016)], 'l', seg=144, mat='surround')
        h = rc * (.40 if big else .52); m = 'cap_paper' if big else 'cap_alu' if mid else 'cap_gold'; lathe([(rc * 1.05, zc - .012 * r / .3), (rc * 1.04, zc + .002)] + [(rc * math.cos(t) + .0002, zc + h * math.sin(t)) for t in lin(.05, pi / 2, 18)], 'l', seg=112, mat=m, ang=80)
        if big: lathe([(rc * .55 + .0012 * math.cos(a), zc + h * .835 + .0012 * math.sin(a)) for a in lin(0, pi, 5)], 'l', seg=96, mat='cap_paper')
        if r > .2:
            for a in (.5, pi + .5):
                e = r * .60; ta = (ri - e) / (ri - rc * .9); zz = -dep * ta ** .86; lathe([(.0055, .0), (.0050, .003), (.001, .004)], 'l', (zz + .004, e * math.cos(a), e * math.sin(a)), 16, 'brass'); tube([(zz + .006, e * math.cos(a), e * math.sin(a)), (zz + .012, e * .86 * math.cos(a + .05), e * .86 * math.sin(a + .05)), (zc + .010, rc * 1.12 * math.cos(a + .1), rc * 1.12 * math.sin(a + .1)), (zc - .004, rc * 1.02 * math.cos(a + .1), rc * 1.02 * math.sin(a + .1))], .0016, 'brass', seg=6, cs=5)
    return merge(q, 'dj_cone_%d' % (r * 1000))
def basket(r, bolts_=8):
    """The part that stays: cast ring with steps, gasket segments, bolts, screwed to the baffle."""
    R = r * (1.090 if r > .2 else 1.045); w = R - r * .99
    with hold() as q:
        lathe([(R, -.004), (R, .006), (R - .0015, .0085), (R - .004, .0095), (R - w * .46, .0095), (R - w * .50, .0110), (R - w * .54, .0135), (R - w * .62, .0145), (R - w * .86, .0145), (R - w * .94, .0135), (R - w, .010), (R - w, .002)], 'l', seg=160, mat='cast', ang=30)
        k = 8 if r > .2 else 4
        for i in range(k): a0, a1 = (i + .06) * 2 * pi / k, (i + .94) * 2 * pi / k; loft([[P(d, rr * math.cos(a), rr * math.sin(a)) for rr, d in ((R - w * .66, .0142), (R - w * .67, .0165), (R - w * .83, .0165), (R - w * .84, .0142))] for a in lin(a0, a1, 26)], 'surround')
        n = bolts_ if r > .2 else 4; br = R - w * .24
        for i in range(n):
            a = (i + .5) / n * 2 * pi; s = .0062 if r > .2 else .0032; c = (.0095, br * math.cos(a), br * math.sin(a)); lathe([(s * 1.7, 0), (s * 1.7, .0010), (s * 1.02, .0011), (s, .004), (s * .85, .0052), (s * .52, .0052)], 'l', c, 24, 'zinc'); lathe([(s * .52, .0052), (s * .50, .0014), (.0002, .0014)], 'l', c, 6, 'black')
    return merge(q, 'dj_ring_%d' % (r * 1000))
def perforated(R, dome=.030, pitch=.0125, hole=.0094, rim=.011, z0=.020):
    """A pressed steel guard with real punched holes."""
    V, F = [], []; seg = 12; zz = lambda x, y: z0 + dome * (1 - min(1, (x * x + y * y) / R ** 2)) ** .55; rows = int(R / (pitch * .866)) + 1
    ca = [(math.cos(2 * pi * k / seg + pi / 12 * 0), math.sin(2 * pi * k / seg)) for k in range(seg)]; hexr = [pitch / 2 / max(math.cos((2 * pi * k / seg - pi / 6) % (pi / 3) - pi / 6 if False else ((2 * pi * k / seg) % (pi / 3)) - (0 if (2 * pi * k / seg) % (pi / 3) < pi / 6 else pi / 3)), .5) for k in range(seg)]
    for j in range(-rows, rows + 1):
        for i in range(-rows - 1, rows + 2):
            x, y = (i + .5 * (j % 2)) * pitch, j * pitch * .866
            if math.hypot(x, y) > R - pitch * .42: continue
            b = len(V); d = zz(x, y)
            for k, (c, s) in enumerate(ca): X, Y = x + hexr[k] * c, y + hexr[k] * s; V.append(P(zz(X, Y), X, Y))
            for c, s in ca: X, Y = x + hole / 2 * c, y + hole / 2 * s; V.append(P(zz(X, Y) - .0002, X, Y))
            for c, s in ca: X, Y = x + hole / 2 * c, y + hole / 2 * s; V.append(P(zz(X, Y) - .0022, X, Y))
            for k in range(seg): k2 = (k + 1) % seg; F += [(b + k, b + k2, b + seg + k2, b + seg + k), (b + seg + k, b + seg + k2, b + 2 * seg + k2, b + 2 * seg + k)]
    with hold() as q:
        fin(obj(V, F), 'grille', ang=50); lathe([(R - .012, z0 - .002)] + [(R + .001 + rim * .62 * math.cos(t), z0 - .004 + rim * .62 * math.sin(t)) for t in lin(2.4, -.6, 11)] + [(R + rim * .6, z0 - .012)], 'l', seg=160, mat='grille', ed=[.02] + [.004] * 11 + [.02])
        for i in range(4): a = pi / 4 + i * pi / 2; c, s = math.cos(a), math.sin(a); m = Matrix.Rotation(-a, 4, 'Y'); block((.004, .020), (R - .006, R + .026), (-.014, .014), 'steel', bev=.002, m=m); bolts([((.020, (R + .015) * c, (R + .015) * s), (1, 0, 0))], .0062)
    return merge(q, 'dj_guard_%d' % (R * 1000))
def corner(sx, sy, a, b, yf):
    """Pressed steel corner: three rounded wings over the point of the box, riveted."""
    x0, y0 = sx * a / 2, (b if sy > 0 else 0); t = .0022; L = .062
    out = [(0, 0), (L, 0), (L * .96, L * .30), (L * .62, L * .52), (L * .52, L * .62), (L * .30, L * .96), (0, L)]
    pl = rounded(out, [.004, .012, .014, .010, .010, .014, .012], 4); q = [(x0 - sx * (p[0] - .0015), y0 - sy * (p[1] - .0015)) for p in pl]; q = q if sx * sy > 0 else q[::-1]
    loft([[P(yf + d, *offset(q, e)[i]) for i in range(len(q))] for d, e in ((-.001, 0), (t - .0008, 0), (t, -.001))], 'steel', ang=30, ed=[.0 if i % 5 == 0 else .008 for i in range(len(q))])
    lathe([(.001, .0065)] + [(.0125 * math.sin(k), -.004 + .0105 * math.cos(k)) for k in lin(.2, pi / 2, 7)], 'l', (yf, x0 - sx * .010, y0 - sy * .010), 28, 'steel'); rivets([((yf + t, x0 - sx * p[0], y0 - sy * p[1]), (1, 0, 0)) for p in ((.046, .011), (.011, .046), (.030, .030))], .0036, 'zinc')
def cabinet(row, guard, body, rim):
    """One loudspeaker box, front to +l, its foot at h = 0. Drivers are placed apart; the baffle has true holes for them."""
    a, b = CW, ROWS[row][1]; g = .002; y0 = BF - .004
    with hold() as q:
        for lw, hh, al in (((-a / 2 + g, -a / 2 + .020), (g, b - g), 2), ((a / 2 - .020, a / 2 - g), (g, b - g), 2), ((-a / 2 + .019, a / 2 - .019), (g, .020), 1), ((-a / 2 + .019, a / 2 - .019), (b - .020, b - g), 1)): block((-DEP / 2 + .10, BF + .010), lw, hh, 'plank', body, .003, 2, al)
        # front lip in four mitred battens
        R = lambda e: [(-a / 2 + e, e), (a / 2 - e, e), (a / 2 - e, b - e), (-a / 2 + e, b - e)]; bw = .034 if row == 0 else .042; o, i_ = R(.004), R(.004 + bw)
        for k in range(4):
            p0, p1, r0, r1 = o[k], o[(k + 1) % 4], i_[k], i_[(k + 1) % 4]; S = [(0, -.02), (0, .021), (.05, .0245), (.12, .026), (.5, .026), (.88, .026), (.95, .0245), (1, .021), (1, -.03)]; L = []
            for t in [0, .006, .02] + lin(.08, .92, 12) + [.98, .994, 1]: L.append([P(BF + d - (.0008 if t in (0, 1) else 0), lerp(lerp(p0[0], p1[0], t), lerp(r0[0], r1[0], t), x), lerp(lerp(p0[1], p1[1], t), lerp(r0[1], r1[1], t), x)) for x, d in S])
            loft(L, 'plank', rim, cap=False, closed=False, ed=[.02, 0, 0, .0, bw / 2, 0, 0, 0, .02], along=1 if k % 2 == 0 else 2); tl = .06; [bolts([((BF + .0262, lerp(lerp(p0[0], p1[0], t), lerp(r0[0], r1[0], t), .5), lerp(lerp(p0[1], p1[1], t), lerp(r0[1], r1[1], t), .5)), (1, 0, 0)) for t in (.17, .39, .61, .83)], .0042, 'zinc')]
        [corner(sx, sy, a, b, BF + .0262) for sx in (1, -1) for sy in (1, -1)]
        Bx = [(-a / 2 + .018, .018), (a / 2 - .018, .018), (a / 2 - .018, b - .018), (-a / 2 + .018, b - .018)]; F0 = T(BF, 0, 0) @ Matrix.Rotation(0, 4, 'Z') @ Matrix.Rotation(pi / 2, 4, 'X'); H = []; plate = lambda x, y, z=0.: P(BF + z, x, y)
        def port(x, y, r): H.append(ring2(r, 40, (x, y))); lathe([(r * 1.30, .0005), (r * 1.29, .004), (r * 1.18, .006), (r * 1.06, .003), (r * .99, -.006), (r * .96, -.02), (r * .96, -.13), (.001, -.13)], 'l', (BF, x, y), 56, 'black'); bolts([((BF + .0042, x + r * 1.24 * math.cos(t), y + r * 1.24 * math.sin(t)), (1, 0, 0)) for t in (.8, .8 + pi / 2, .8 + pi, .8 - pi / 2)], .0028)
        def pull(x, y, tilt):  # a sprung handle in a steel dish
            m = T(BF, x, y) @ Matrix.Rotation(tilt, 4, 'Y'); [o_.data.transform(m) for o_ in (slab(rounded([(-.060, -.026), (.060, -.026), (.060, .026), (-.060, .026)], .010, 5), [], FACE(.004, 0, 0), .0035, .001, 'steel'), tube([(.004, -.044, 0), (.022, -.042, 0), (.026, -.030, 0), (.026, .030, 0), (.022, .042, 0), (.004, .044, 0)], .0052, 'zinc', seg=14, cs=5), lathe([(.0075, -.028), (.0088, -.026), (.0088, .026), (.0075, .028)], 'w', (.026, 0, 0), 20, 'rubber', cap=True), bolts([((.004, sx * .053, sy * .018), (1, 0, 0)) for sx in (1, -1) for sy in (1, -1)], .0038))]
        if row == 0:
            H.append(ring2(.375, 96, (0, .49))); [port(sx * .335, y, .040) for sx in (1, -1) for y in (.106,)]; [pull(sx * .332, .872, -sx * .78) for sx in (1, -1)]
        if row == 1:
            H.append(ring2(.275, 96, (0, .37))); [H.append(ring2(.113, 56, (x, .80))) for x in (-.24, 0, .24)]; [port(sx * .335, .102, .036) for sx in (1, -1)]
        if row == 2:
            for x in (-.205, .205):
                rr = lambda w, h, k: rounded([(-w, -h), (w, -h), (w, h), (-w, h)], min(w, h) * k, 9); H.append([(x + p, .28 + q_) for p, q_ in rr(.150, .180, .16)]); L = [(.0035, .176, .206, .10), (.0095, .1755, .2055, .10), (.0115, .173, .203, .10), (.0115, .162, .192, .12), (.010, .158, .188, .13)]; L += [(lerp(.010, -.145, t ** .80), lerp(.156, .020, 1 - (1 - t) ** 2.1), lerp(.186, .030, 1 - (1 - t) ** 1.7), lerp(.14, .9, t)) for t in lin(.03, 1, 22)]
                loft([[P(BF + d, x + p, .28 + q_) for p, q_ in rr(w, h, k)] for d, w, h, k in L], 'enamel', OCH if rim != OCH else (.90, .80, .58), cap=False, ang=45, ed=[.02] * len(rr(1, 1, .1))); lathe([(.024, -.141), (.001, -.141)], 'l', (BF, x, .28), 32, 'void')
                for v in (-.045, 0, .045): L = [[P(BF + d, x + v * k + e * 1., .28 + y) for e, y in ((-.0016, -hh), (.0016, -hh), (.0016, hh), (-.0016, hh))] for d, k, hh in ((-.138, .30, .030), (-.105, .62, .055), (-.075, 1., .085))]; loft(L, 'enamel', OCH if rim != OCH else (.90, .80, .58))
                bolts([((BF + .0115, x + sx * w, .28 + h), (1, 0, 0)) for sx in (1, -1) for w, h in ((.167, .195), (.167, -.195), (.168, 0), (.06, .198), (.06, -.198))], .0050, 'zinc')
        slab(Bx, H, F0, .018, .0008, 'baffle')
        if guard and row < 2: r, y = ((.375, .49), (.275, .37))[row]; gd = perforated(r * 1.03); gd.data.transform(T(BF, 0, y)); q.append(gd)
    return merge(q, 'dj_cab_%d%s' % (row, 'g' if guard else ''))
CACHE, KIT, HORNS = {}, [], {}
def speakers():
    cache = CACHE; sl = [FRONT - CW * (i + .5) for i in range(5)]; G0, G1 = {1, 3, 7, 9, 11}, {0, 2, 4, 6, 8, 10, 12}
    def put(l, w, yaw, row, i, n):
        body, rim = [(RED, OCH), (TEAL, OCH), (OCH, RED)][(i + row) % 3]; gd = (row == 0 and n in G0) or (row == 1 and n in G1); k = (row, gd, (i + row) % 3)
        if k not in cache: cache[k] = cabinet(row, gd, body, rim)
        h = ROWS[row][0]; m = T(l, w, h) @ Matrix.Rotation(yaw + pi, 4, 'Z'); inst(cache[k], m)
        for x, y, r in {0: [(0, .49, .375)], 1: [(0, .37, .275)] + [(x, .80, .115) for x in (-.24, 0, .24)], 2: []}[row]: SPOTS.append((m @ T(BF, x, y), r))
    for row in range(3):
        for s in (1, -1): [put(l, s * (OUTW - .25), -s * pi / 2, row, i + (s < 0), i + (5 if s < 0 else 0)) for i, l in enumerate(sl)]
        for i, w in enumerate((-.905, 0, .905)): put(BACK + .25, w, 0, row, i + 1, 10 + i)
    for s in (1, -1): block((BACK + .50, FRONT - .02), tuple(sorted((s * .93, s * .95))), (BASE, DECK - .03), 'void', bev=0)   # no daylight through the joints
    block((BACK + .41, BACK + .43), (-.96, .96), (BASE, DECK - .03), 'void', bev=0)
    # what shows of the back boxes from the side: carry handles, a jack plate, steel edging
    for s in (1, -1):
        y = s * (.905 + CW / 2)
        for row, (h, b) in enumerate(ROWS):
            block((BACK + .02, BACK + .495), tuple(sorted((y - s * .02, y + s * .006))), (h + .004, h + b - .004), 'plank', (RED, TEAL, OCH)[row], .004, 2, 2)
            for z in (h + .012, h + b - .012): block((BACK + .02, BACK + .495), tuple(sorted((y + s * .004, y + s * .009))), (z - .011, z + .011), 'steel', bev=.002); rivets([((BACK + x, y + s * .009, z), (0, s, 0)) for x in lin(.06, .46, 6)], .0036, 'zinc')
            if row < 2:
                c = (BACK + .26, h + b * .55); m = T(c[0], y + s * .006, c[1]) @ Matrix.Rotation(pi / 2 if s < 0 else -pi / 2, 4, 'Z') @ Matrix.Rotation(0, 4, 'X'); m = T(c[0], y + s * .006, c[1]) @ Matrix.Rotation(-s * -pi / 2, 4, 'Z')
                [o.data.transform(m) for o in (slab(rounded([(-.095, -.065), (.095, -.065), (.095, .065), (-.095, .065)], .016, 6), [rounded([(-.070, -.040), (.070, -.040), (.070, .040), (-.070, .040)], .014, 6)], FACE(.0035, 0, 0), .0035, .001, 'steel'), loft([[P(d, x, z_) for x, z_ in rounded([(-w_, -k), (w_, -k), (w_, k), (-w_, k)], .014, 6)] for d, w_, k in ((.002, .070, .040), (-.004, .068, .038), (-.045, .060, .030))], 'steel', cap=True), tube([(-.004, -.062, .018), (.004, -.055, .018), (.004, .055, .018), (-.004, .062, .018)], .0075, 'rubber', seg=16, cs=4), bolts([((.0035, sx * .083, sz * .053), (1, 0, 0)) for sx in (1, -1) for sz in (1, -1)], .0048))]
        for h in (BASE + .30, BASE + 1.28):
            m = T(BACK + .26, y + s * .006, h) @ Matrix.Rotation(-s * -pi / 2, 4, 'Z'); q = [slab(rounded([(-.055, -.045), (.055, -.045), (.055, .045), (-.055, .045)], .008, 4), [], FACE(.003, 0, 0), .003, .0008, 'black'), bolts([((.003, sx * .047, sz * .037), (1, 0, 0)) for sx in (1, -1) for sz in (1, -1)], .003)] + [lathe([(.013, 0), (.013, .004), (.009, .005), (.009, -.002), (.001, -.002)], 'l', (.003, x, z), 24, 'zinc') for x in (-.025, .025) for z in (-.018, .018)]; q += [lathe([(.0085, .0), (.0085, .028), (.006, .034), (.004, .055)], 'l', (.004, -.025, -.018), 20, 'black'), tube([(.055, -.025, -.018), (.085, -.027, -.030), (.075, -.03, -.09), (.030, -.045, -.22), (.028, -.03, -.36), (.06, .02, -.55)], .0048, 'cable', seg=10, cs=8)]; [o.data.transform(m) for o in q]
def moving():
    """The 65 cones, each its own light copy so that a scene can push them with the music."""
    D = {r: driver(r) for r in (.375, .275, .115)}; B = {r: basket(r) for r in D}
    KIT[:] = [D, B]
    for m, r in SPOTS: inst(B[r], m)
    return [(D[r], m) for m, r in SPOTS]


# ---------------------------------------------------------------- belts, walls and roof
def swag(f, out, length, h, n, dn=.19):
    """A hanging border of embroidered cloth: gathered folds, scalloped foot, corded hem and fringe. f(u) -> (l, w)."""
    N = Vector((out[0], out[1], 0)); R = random.Random(int(length * 10)); ph = [R.uniform(0, 6) for _ in range(5)]; us = lin(0, 1, int(length / .0125)); vs = lin(0, 1, 13); drop = lambda u: dn * .74 + .055 * abs(math.sin(u * n * pi))
    def pt(u, v): x = u * length; b = f(u); g = v ** .8 * (.011 * math.sin(x * 46 + ph[0] + 1.2 * math.sin(x * 5)) + .006 * math.sin(x * 83 + ph[1]) + .010 * math.sin(x * 11 + ph[2])) + .004 * math.sin(x * 46 + ph[0]); return Vector((b[0], b[1], h - v * drop(u))) + N * (.014 * v + g)
    o = obj([P(*pt(u, v)) for u in us for v in vs], [(i * 13 + j, i * 13 + j + 1, (i + 1) * 13 + j + 1, (i + 1) * 13 + j) for i in range(len(us) - 1) for j in range(12)]); vi = [l.vertex_index for l in o.data.loops]; A = [(u * length / 1.55, .242 - v * .234) for u in us for v in vs]; o.data.uv_layers.new(name='ART').data.foreach_set('uv', [z for i in vi for z in A[i]]); ME = [(u * length, v * dn) for u in us for v in vs]; o.data.uv_layers.new(name='MET').data.foreach_set('uv', [z for i in vi for z in ME[i]]); fin(o, 'cloth', ang=180)
    tube([tuple(pt(u, 1)) for u in lin(0, 1, int(length / .02))], .0034, 'thread', STR['ochre'], 6); k = int(length / .0042)
    for c, e in (('red', 0), ('indigo', 1), ('ochre', 2)): strands([[tuple(pt(u, 1) + Vector((R.uniform(-.004, .004) * t, R.uniform(-.004, .004) * t, -.030 * t * q))) for t in (0, .5, 1)] for i, u in enumerate(lin(0, 1, k)) if (i // 9) % 3 == e for q in (R.uniform(.8, 1.1),)], .0011, c)
    for u in lin(0, 1, int(n) + 1): p = pt(u, .05); lathe([(.001, .0), (.018, .004), (.026, .0), (.022, -.004)], 'l', keep=True, seg=24, mat='brass', m=aim(tuple(p + N * .008), tuple(N)) @ Matrix.Rotation(pi / 2, 4, 'X')) if False else rivets([(tuple(p + N * .004), tuple(N))], .011, 'brass')
def walls():
    def belt(h0, h1, art, out):
        for s in (1, -1): block((BACK - out, FRONT + .02), (s * (OUTW - .30), s * (OUTW + out)), (h0, h1), 'paintwood', RED, .010, 3); patch(lambda l, h: (l, s * (OUTW + out + .0012), h), lin(BACK - out + .008, FRONT + .012, 80), [h0 + .009, h1 - .009], art, art=lambda l, h: ((l - BACK) / 2.6 * (1 if art == 'b4' else -s), .01 + .98 * (h - h0 - .009) / (h1 - h0 - .018)), sup=0); rivets([((l, s * (OUTW + out + .001), h), (0, s, 0)) for l in lin(BACK + .1, FRONT - .1, 12) for h in (h0 + .006, h1 - .006)], .0045, 'brass')
        block((BACK - out, BACK + .30), (-OUTW, OUTW), (h0, h1), 'paintwood', RED, .010, 3); patch(lambda w, h: (BACK - out - .0012, w, h), lin(-OUTW - out + .01, OUTW + out - .01, 50), [h0 + .009, h1 - .009], art, art=lambda w, h: (w / 2.6, .01 + .98 * (h - h0 - .009) / (h1 - h0 - .018)), sup=0)
    belt(BASE - .13, BASE, 'b4', .04); belt(DECK - .02, DECK + .10, 'b2', .06); block((BACK, FRONT), (-OUTW, OUTW), (BASE - .06, BASE - .02), 'wood', DARKW)
    planks(BACK, FRONT - .02, -OUTW + .05, OUTW - .05, DECK + .015, DECK + .06, 19, c=(.70, .52, .36), gap=.005, vary=.16, seed=3); block((BACK, FRONT), (-OUTW, OUTW), (DECK - .02, DECK + .014), 'wood', DARKW)
    for w in lin(-1.25, 1.25, 19): rivets([((l, w + e, DECK + .0605), (0, 0, 1)) for l in lin(BACK + .1, FRONT - .1, 6) for e in (-.03, .03)], .0045)
    # the front wall over the cab: tongued boards in a frame, two painted pots and a border
    h0, h1 = BASE - .1, DECK + .1; planks(h0 + .0, h1, -OUTW + .05, OUTW - .05, 0, 1, 1, keep if False else 'plank') if False else None; R = random.Random(2); n = 18; wd = 2 * (OUTW - .05) / n
    for i in range(n): k = 1 + R.uniform(-.2, .2); w = -OUTW + .05 + i * wd; block((FRONT - .015, FRONT + .020 + R.uniform(-.001, .001)), (w + .0015, w + wd - .0015), (h0 + .05, h1 - .05), 'plank', tuple(min(1, x * k) for x in TEAL), .004, 2, 2)
    for a, b in (((-OUTW, OUTW), (h0, h0 + .07)), ((-OUTW, OUTW), (h1 - .07, h1))): block((FRONT - .02, FRONT + .045), a, b, 'paintwood', RED, .010, 3)
    for s in (1, -1): block((FRONT - .02, FRONT + .045), tuple(sorted((s * (OUTW - .07), s * OUTW))), (h0, h1), 'paintwood', RED, .010, 3); patch(lambda w, h: (FRONT + .0225, s * w, h), lin(.52, .94, 6), lin(3.0, 3.88, 10), 'vase', art=lambda w, h: ((w - .52) / .42, (h - 3.0) / .88)); ringframe([(s * .50, 2.98), (s * .96, 2.98), (s * .96, 3.90), (s * .50, 3.90)], [(s * .53, 3.01), (s * .93, 3.01), (s * .93, 3.87), (s * .53, 3.87)], lambda a, b, d: (FRONT + .020 + d, a, b), 0, .020, 'paintwood', OCH, back=0)
    patch(lambda w, h: (FRONT + .0462, w, h), lin(-OUTW + .01, OUTW - .01, 40), [h1 - .062, h1 - .008], 'b2', art=lambda w, h: (w / 1.5, .01 + .98 * (h - h1 + .062) / .054), sup=0)


PH0, PH1 = DECK + .10, DECK + .56
def parapet():
    for s in (1, -1):
        for i in range(3):
            a, b = lerp(BACK, FRONT, i / 3) + .02, lerp(BACK, FRONT, (i + 1) / 3) - .02; J = [lerp(PH0, PH1, k) for k in (.337, .667)]; hs = sorted([PH0, PH1] + [j + e for j in J for e in (-.003, 0, .003)] + lin(PH0, PH1, 11)[1:-1]); patch(lambda l, h: (l, s * (OUTW + .010 - (.005 if h in J else 0)), h), lin(a, b, 24), hs, ('parA', 'parB')[i % 2], art=lambda l, h: ((l - a) / (b - a) if s < 0 else 1 - (l - a) / (b - a), (h - PH0) / (PH1 - PH0)), sup=0)
            ringframe([(a - .01, PH0), (b + .01, PH0), (b + .01, PH1), (a - .01, PH1)], [(a + .016, PH0 + .016), (b - .016, PH0 + .016), (b - .016, PH1 - .016), (a + .016, PH1 - .016)], lambda x, y, d: (x, s * (OUTW + .010 + d), y), 0, .014, 'paintwood', RED, back=0, r=.004)
            for k in range(3): z0, z1 = [lerp(PH0, PH1, (k + e) / 3) for e in (0, 1)]; block((a - .015, b + .015), tuple(sorted((s * (OUTW - .018), s * (OUTW + .006)))), (z0 + .002, z1 - .002), 'plank', MAROON, .003, along=0)
        for l in [lerp(BACK, FRONT, i / 3) + (.03 if i == 0 else -.03 if i == 3 else 0) for i in range(4)]: block((l - .035, l + .035), tuple(sorted((s * (OUTW - .03), s * (OUTW + .034)))), (PH0 - .01, PH1 + .01), 'paintwood', OCH, .010, 3); bolts([((l, s * (OUTW + .034), h), (0, s, 0)) for h in (PH0 + .05, PH1 - .05)], .009)
        block((BACK - .04, FRONT + .04), tuple(sorted((s * (OUTW - .05), s * (OUTW + .05)))), (PH1, PH1 + .06), 'paintwood', RED, .014, 4); block((BACK - .035, FRONT + .035), tuple(sorted((s * (OUTW + .050), s * (OUTW + .054)))), (PH1 + .02, PH1 + .04), 'paintwood', OCH, .001)
    J = [lerp(PH0, PH1, k) for k in (.337, .667)]; hs = sorted([PH0, PH1] + [j + e for j in J for e in (-.003, 0, .003)] + lin(PH0, PH1, 11)[1:-1]); patch(lambda w, h: (BACK - .010 + (.005 if h in J else 0), w, h), lin(-OUTW + .02, OUTW - .02, 41), hs, 'gate', art=lambda w, h: (min(1, abs(w) / (OUTW - .02)), (h - PH0) / (PH1 - PH0)), sup=0); [block((BACK - .006, BACK + .018), (-OUTW, OUTW), (lerp(PH0, PH1, k / 3) + .002, lerp(PH0, PH1, (k + 1) / 3) - .002), 'plank', MAROON, .003) for k in range(3)]; block((BACK - .05, BACK + .05), (-OUTW - .04, OUTW + .04), (PH1, PH1 + .06), 'paintwood', RED, .014, 4); ringframe([(-OUTW, PH0), (OUTW, PH0), (OUTW, PH1), (-OUTW, PH1)], [(-OUTW + .03, PH0 + .02), (OUTW - .03, PH0 + .02), (OUTW - .03, PH1 - .02), (-OUTW + .03, PH1 - .02)], lambda x, y, d: (BACK - .010 - d, x, y), 0, .014, 'paintwood', RED, back=0, r=.004)


DL, DH = -2.55, DECK + .06
def table():
    for k in range(3): block((DL - .32, DL + .32), (-.85, .85), (DH + .02 + k * .32, DH + .02 + (k + 1) * .32 - .004), 'plank', TEAL, .005, 2, 1)
    [block((DL + x - .03, DL + x + .03), (w - .03, w + .03), (DH, DH + .98), 'paintwood', OCH, .008, 3) for x in (-.31, .31) for w in (-.84, .84)]; patch(lambda w, h: (DL - .3225, w, h), lin(-.80, .80, 12), lin(DH + .50, DH + .95, 8), 'parB', art=lambda w, h: ((w + .80) / 1.6, (h - DH - .50) / .45)); patch(lambda w, h: (DL + .3225, w, h), lin(-.80, .80, 12), lin(DH + .50, DH + .95, 8), 'parA', art=lambda w, h: (1 - (w + .80) / 1.6, (h - DH - .50) / .45)); block((DL - .38, DL + .36), (-.92, .92), (DH + .98, DH + 1.03), 'wood', DARKW, .010, 3); Z = DH + 1.03
    for s in (1, -1):
        c = (DL, s * .52, Z); block((DL - .24, DL + .24), (s * .52 - .26, s * .52 + .26), (Z + .012, Z + .062), 'plastic', (.10, .10, .11), .010, 3); [lathe([(.022, 0), (.024, .004), (.020, .013)], 'h', (DL + x, s * .52 + y, Z), 24, 'rubber') for x in (-.19, .19) for y in (-.21, .21)]; b = (DL - .01, s * .52 - .03, Z + .062); lathe([(.001, .020), (.158, .020), (.165, .017), (.167, .008), (.160, .0)], 'h', b, 120, 'cast'); scatter(*tpl(lathe([(.0018, 0), (.0015, .0009), (.0002, .0011)], 'h', seg=6, keep=False)), [aim((b[0] + .1665 * math.cos(a), b[1] + .1665 * math.sin(a), b[2] + z), (math.cos(a), math.sin(a), 0)) for z in (.007, .012) for a in lin(0, 2 * pi, 121)[:-1]], 'chrome')
        lathe([(r, .0225 + .0004 * (i % 2)) for i, r in enumerate(lin(.150, .056, 61))] + [(.052, .0222), (.0515, .0232), (.004, .0232)], 'h', b, 120, 'record', ang=80); lathe([(.050, .0236), (.004, .0238)], 'h', b, 60, 'enamel', RED if s > 0 else TEAL); lathe([(.0035, .02), (.0035, .036), (.001, .038)], 'h', b, 16, 'chrome'); q = (DL + .17, s * .52 + .20, Z + .062); lathe([(.034, 0), (.034, .012), (.026, .016), (.022, .040), (.016, .044), (.001, .045)], 'h', q, 40, 'cast'); tube([(q[0] + .05, q[1] + .012, q[2] + .045), (q[0], q[1], q[2] + .046), (q[0] - .12, q[1] - .020, q[2] + .046), (q[0] - .19, q[1] - .045, q[2] + .042), (q[0] - .225, q[1] - .085, q[2] + .030)], .0045, 'chrome', seg=12, cs=8); lathe([(.016, -.016), (.018, -.012), (.018, .012), (.016, .016)], 'l', (q[0] + .055, q[1] + .013, q[2] + .045), 28, 'zinc', cap=True); block((q[0] - .262, q[0] - .222), (q[1] - .112, q[1] - .088), (q[2] + .022, q[2] + .034), 'black', bev=.003); lathe([(.012, 0), (.012, .005), (.001, .006)], 'h', (DL - .19, s * .52 + .21, Z + .062), 24, 'chrome'); block((DL + .02, DL + .14), (s * .52 + .222, s * .52 + .232), (Z + .062, Z + .064), 'void', bev=0); block((DL + .055, DL + .075), (s * .52 + .214, s * .52 + .240), (Z + .064, Z + .073), 'chrome', bev=.002)
    block((DL - .20, DL + .22), (-.20, .20), (Z + .008, Z + .088), 'plastic', (.085, .085, .095), .010, 3); t = Z + .088
    for i in range(4):
        w = -.135 + i * .09
        for j in range(4): lathe([(.0145, 0), (.0145, .003), (.0115, .005), (.0105, .019), (.009, .021), (.001, .021)], 'h', (DL + .17 - j * .048, w, t), 28, 'plastic', (IVORY, (.95, .45, .05), (.1, .1, .1), (.1, .1, .1))[j]); block((DL + .17 - j * .048 - .012, DL + .17 - j * .048), (w - .0008, w + .0008), (t + .0205, t + .0218), 'plastic', (.9, .1, .05), 0)
        block((DL - .13, DL - .04), (w - .0025, w + .0025), (t - .001, t + .0006), 'void', bev=0); f = DL - .11 + .02 * i; block((f - .010, f + .010), (w - .007, w + .007), (t, t + .014), 'plastic', IVORY, .002)
        for k in range(8): block((DL - .035 + k * .008, DL - .030 + k * .008), (w + .016, w + .021), (t - .001, t + .0012), 'glow' if k < 5 else 'amber' if k < 7 else 'tail', bev=0, wear=.001)
    block((DL - .180, DL - .172), (-.06, .06), (t - .001, t + .0006), 'void', bev=0); block((DL - .187, DL - .165), (-.012, .004), (t, t + .014), 'plastic', IVORY, .002)
    m = T(DL - .05, -.80, Z + .02) @ Matrix.Rotation(.5, 4, 'Z')  # headphones resting on the deck
    with hold() as q: tube([(.0, -.085, .02), (0, -.09, .10), (0, -.05, .165), (0, 0, .178), (0, .05, .165), (0, .09, .10), (0, .085, .02)], .008, 'black', seg=12, cs=6); [lathe([(.001, s * .092), (.036, s * .090), (.040, s * .082), (.040, s * .068), (.034, s * .058), (.018, s * .056), (.012, s * .062)], 'w', (0, 0, .03), 40, 'vinyl', (.06, .06, .07)) for s in (1, -1)]
    PARTS.extend(q); [o.data.transform(m @ Matrix.Rotation(1.35, 4, 'Y')) for o in q]
    for s in (1, -1): tube([(DL + .20, s * .10, t - .03), (DL + .30, s * .14, Z + .02), (DL + .37, s * .2, Z - .1), (DL + .36, s * .26, DH + .4), (DL + .40, s * .3, DH + .02), (DL + .8, s * .7, DH + .012), (DL + 1.0, s * 1.2, DH + .012)], .006, 'cable', seg=10, cs=8)


# ---------------------------------------------------------------- horns
def horn(c, inner):
    """A spun reflex horn: rolled rim, deep flare, a bell inside the bell, cast driver with fins, stirrup. Mouth to +l."""
    out = spl([(.052, -.055), (.050, .02), (.060, .08), (.085, .155), (.120, .215), (.165, .262), (.2085, .288)], 7); inn = [(r - .0035, d + .002) for r, d in reversed(out)]
    with hold() as q:
        E = [0. if i > len(out) - 3 else .03 for i in range(len(out))]; lathe(out, 'l', seg=144, mat='enamel', c=c, ed=E, ang=60); lathe(inn, 'l', seg=144, mat='enamel', c=inner, ang=60); lathe([(.2095 + .0055 * math.cos(t), .2885 + .0055 * math.sin(t)) for t in lin(-2.2, pi + .5, 15)], 'l', seg=144, mat='enamel', c=c, ed=[.004] * 15)
        for d, r in ((.155, .085), (.215, .120)): lathe([(r + .0015 + .0022 * math.cos(t), d + .0022 * math.sin(t)) for t in lin(-pi / 2, pi / 2, 7)], 'l', seg=112, mat='enamel', c=c, ed=[.002] * 7)
        lathe([(.052, .060), (.058, .105), (.060, .112), (.055, .112), (.047, .060), (.030, .0)], 'l', seg=96, mat='enamel', c=c, ed=[.02, .004, 0, 0, .02, .02]); lathe(spl([(.001, .190), (.012, .186), (.026, .160), (.036, .115), (.040, .07), (.030, .03), (.012, .0)], 5), 'l', seg=72, mat='cast'); [block((.075, .10), (.036, .060), (-.0025, .0025), 'cast', bev=.0008, m=Matrix.Rotation(a, 4, 'Y')) for a in (0, 2 * pi / 3, 4 * pi / 3)]
        lathe([(.001, -.205), (.030, -.204), (.050, -.198), (.060, -.188)] + [(.062 - .006 * (i % 2), -.186 + .0075 * i) for i in range(14)] + [(.066, -.078), (.068, -.074), (.068, -.062), (.060, -.056), (.052, -.050)], 'l', seg=96, mat='cast', ang=30); bolts([((-.061, .0605 * math.cos(a), .0605 * math.sin(a)), (1, 0, 0)) for a in lin(0, 2 * pi, 7)[:-1]], .0045); lathe([(.010, 0), (.010, .016), (.007, .018)], 'h', (-.13, 0, -.078), 20, 'black')
    return merge(q, 'horn_%.0f%.0f' % (c[0] * 100, c[1] * 100))
def horns():
    Y, W_, R_ed = (.93, .58, .10), (.90, .85, .70), (.62, .07, .04); H = {0: horn(Y, (.96, .70, .22)), 1: horn(W_, (.94, .88, .72)), 2: horn(R_ed, (.93, .58, .10)), 3: horn(TEAL, (.92, .84, .64))}; HORNS.update(H)
    def put(l, w, h, tilt, k, s): m = T(l, w, h) @ Matrix.Rotation(-tilt, 4, 'X') @ Matrix.Scale(s, 4); inst(H[k], m); return m
    for i, w in enumerate((-1.02, -.34, .34, 1.02)):
        h = DECK - .32; s = 1.45; put(FRONT + .30, w, h, -.03, i % 2, s); r = .078 * s; x = FRONT + .30 - .02 * s
        sweep([(x, w - r, h), (x, w - r, h - r * 1.05), (x, w - r * .8, h - r * 1.28), (x, w + r * .8, h - r * 1.28), (x, w + r, h - r * 1.05), (x, w + r, h)], rsec(.030, .005, .0015), 'steel', up=(1, 0, 0)); bolts([((x, w + e * (r + .003), h), (0, e, 0)) for e in (1, -1)], .012); tube([(x - .02, w, h - r * 1.30), (FRONT + .10, w, h - r * 1.35), (FRONT + .03, w, h - r * 1.7)], .014, 'steel', seg=14, cs=5); slab(rounded([(-.05, -.07), (.05, -.07), (.05, .07), (-.05, .07)], .01, 4), [], FACE(FRONT + .028, w, h - r * 1.7), .006, .0015, 'steel'); bolts([((FRONT + .028, w + a, h - r * 1.7 + b), (1, 0, 0)) for a in (-.035, .035) for b in (-.05, .05)], .008); tube([(FRONT + .30 - .13 * s, w, h - .085 * s), (FRONT + .11, w + .01, h - .22), (FRONT + .06, w + .05, h - .32), (FRONT + .04, w + .10, h - .52), (FRONT + .035, w + .10, h - .8)], .0055, 'cable', seg=10, cs=8)
    sweep([(FRONT + .035, w, DECK - 1.12 + .03 * math.sin(w * 7)) for w in lin(-.93, 1.13, 30)], (rounded([(-.009, -.009), (.009, -.009), (.009, .009), (-.009, .009)], .008, 3), None), 'cable')
    for i, w in enumerate((-.70, 0, .70)): put(FRONT + .26, w, DECK + .26, .05, (1, 2, 3)[i], 1.2); h = DECK + .26; r = .078 * 1.2; x = FRONT + .236; sweep([(x, w - r, h), (x, w - r, h - r * 1.1), (x, w + r, h - r * 1.1), (x, w + r, h)], rsec(.026, .005, .0015), 'steel', up=(1, 0, 0)); tube([(x, w, h - r * 1.1), (x, w, DECK + .08), (FRONT + .03, w, DECK + .06)], .013, 'steel', seg=14, cs=3); bolts([((x, w + e * (r + .003), h), (0, e, 0)) for e in (1, -1)], .011)


# ---------------------------------------------------------------- frame over the roof, lamps, bunting, flags
TOPH = DECK + 2.62; C4 = [(l, s * (OUTW - .06)) for l in (FRONT - .10, BACK + .10) for s in (1, -1)]
LIGHTS = [[w, round(TOPH - .24, 3), l] for l, w in [(BACK + .10, x) for x in (-.95, -.32, .32, .95)] + [(-.6, 1.30), (-.6, -1.30), (FRONT - .1, .7), (FRONT - .1, -.7)]]
def truss(a, b, k=.13, n=7):
    a, b = Vector(a), Vector(b); d = (b - a).normalized(); up = Vector((0, 0, 1)) if abs(d.z) < .9 else Vector((1, 0, 0)); s = d.cross(up).normalized() * k; u = up * k * .9; q = [s * .5, -s * .5, u]; n = int(n * 1.5)
    for x in q: tube([tuple(a + x), tuple(b + x)], .0165, 'truss', seg=20)
    for i in range(n):
        for j in range(3): x, y = (q[j], q[(j + 1) % 3]) if (i + j) % 2 else (q[(j + 1) % 3], q[j]); tube([tuple(a.lerp(b, (i + .06) / n) + x), tuple(a.lerp(b, (i + .94) / n) + y)], .0068, 'truss', seg=10, cap=False)
    for t in (.004, .5, .996):
        c = a.lerp(b, t)
        for x in q: lathe([(.021, -.018), (.0225, -.012), (.0225, .012), (.021, .018)], 'h', seg=20, mat='zinc', cap=True, m=aim(tuple(c + x), tuple(d)))
        for x, y in zip(q, q[1:] + q[:1]): tube([tuple(c + x), tuple(c + y)], .0085, 'truss', seg=12)
def parcan():
    """A stage lamp: black spun can with a rolled lip, fluted lens, yoke arms added in place. Lens at the origin, light along +l."""
    with hold() as q:
        lathe(spl([(.108, .012), (.106, .0), (.106, -.10), (.104, -.15), (.085, -.20), (.052, -.23), (.050, -.28), (.035, -.30), (.001, -.302)], 5), 'l', seg=80, mat='stage', ang=50); lathe([(.107 + .005 * math.cos(t), .012 + .005 * math.sin(t)) for t in lin(-1, pi + 1, 11)], 'l', seg=80, mat='stage', ed=[0] * 11); [lathe([(.1065 + .002 * math.cos(t), d + .003 * math.sin(t)) for t in lin(-pi / 2, pi / 2, 5)], 'l', seg=72, mat='stage') for d in (-.05, -.11)]
        o = dup(lampunit(.092, .62, 'glow', bez=.012, bulge=.22)); q.append(o); [block((-.17 + i * .012, -.165 + i * .012), (-.03, .03), (.095, .104), 'black', bev=.001) for i in range(4)]; tube([(-.30, 0, 0), (-.36, 0, .02), (-.36, 0, .12), (-.24, 0, .20)], .006, 'cable', seg=10, cs=6)
    return merge(q, 'parcan')
def rig():
    for l, w in C4: truss((l, w, DECK + .06), (l, w, TOPH)); block((l - .11, l + .11), (w - .10, w + .10), (DECK + .058, DECK + .070), 'steel', bev=.003); bolts([((l + x, w + y, DECK + .07), (0, 0, 1)) for x in (-.09, .09) for y in (-.08, .08)], .010)
    for s in (1, -1): truss((FRONT - .10, s * (OUTW - .06), TOPH), (BACK + .10, s * (OUTW - .06), TOPH), .14, 14)
    for l in (FRONT - .10, BACK + .10): truss((l, -OUTW + .06, TOPH), (l, OUTW - .06, TOPH), .14, 8)
    pc = parcan()
    for i, (x, y, l) in enumerate(LIGHTS):
        to = Vector((x * 9 + (i % 2 - .5) * 10, -l + (13 if l < -1 else -8), 27 + (i % 3) * 4)); d = (to - Vector((x, -l, y))).normalized(); m = Matrix.Translation(Vector((x, -l, y))) @ d.to_track_quat('-Y', 'Z').to_matrix().to_4x4(); inst(pc, m); top = TOPH if abs(x) < 1.0 else TOPH; sx = Vector((1, 0, 0)) if l < -1 or l > 0 else Vector((0, 1, 0)); c = Vector((x, -l, y)) - d * .09; tt = Vector((c.x, c.y, TOPH - .03)); L = lambda v: (-v.y, v.x, v.z)
        sd = d.cross(Vector((0, 0, 1))).normalized(); pts = [c + sd * .118, c + sd * .120 + Vector((0, 0, .10)), c + sd * .10 + Vector((0, 0, .150)), c - sd * .10 + Vector((0, 0, .150)), c - sd * .120 + Vector((0, 0, .10)), c - sd * .118]; sweep([L(p) for p in pts], rsec(.030, .005, .0015), 'steel', up=L(d)); bolts([(L(c + sd * .122), L(sd)), (L(c - sd * .122), L(-sd))], .014); tube([L(c + Vector((0, 0, .15))), L(Vector((c.x, c.y, TOPH + .0)))], .011, 'zinc', seg=12); tube([(l, x, TOPH - .02), (-c.y, c.x, TOPH - .015)], .014, 'steel', seg=12) if (Vector((x, -l, 0)) - Vector((c.x, c.y, 0))).length > .02 else None
def bulbmesh():
    """A pear bulb in its lamp holder; hangs from the origin."""
    if 'bulb' not in T_:
        with hold() as q:
            tube([(0, 0, .004), (0, 0, -.014)], .0028, 'cable', seg=8); lathe([(.001, -.012), (.0105, -.013), (.0125, -.017), (.0125, -.030), (.0140, -.032), (.0140, -.038), (.0115, -.040)], 'h', seg=28, mat='black'); lathe([(.0112, -.038), (.0116, -.042), (.0108, -.045)], 'h', seg=28, mat='brass'); lathe(spl([(.0100, -.043), (.0125, -.050), (.0195, -.062), (.0255, -.076), (.0268, -.087), (.0230, -.100), (.0135, -.109), (.0002, -.1115)], 4), 'h', seg=36, mat='glow', ang=180); lathe([(.0045, -.045), (.0030, -.066), (.0010, -.068)], 'h', seg=12, mat='wire'); tube([(.0075 * math.sin(a), .0085 * math.cos(a), -.074 - .004 * a / 5) for a in lin(.4, 5.4, 15)], .0009, 'wire', seg=6)
        T_['bulb'] = merge(q, 'string_bulb')
    return T_['bulb']
def string(a, b, sag, n):
    f = lambda t: (lerp(a[0], b[0], t), lerp(a[1], b[1], t), lerp(a[2], b[2], t) - sag * 4 * t * (1 - t)); L = math.dist(a, b); k = int(L * 40); [tube([(p[0] + .0028 * math.cos(t * L * 60 + e), p[1] + .0028 * math.sin(t * L * 60 + e), p[2]) for t in lin(0, 1, k) for p in (f(t),)], .0024, 'cable', seg=6) for e in (0, pi)]
    for i in range(n): inst(bulbmesh(), T(*f((i + .5) / n)) @ Matrix.Rotation(R_.uniform(0, 6), 4, 'Z') @ Matrix.Rotation(R_.uniform(-.16, .16), 4, 'X') @ Matrix.Rotation(R_.uniform(-.16, .16), 4, 'Y'))
def cloths():
    for s in (1, -1): swag(lambda u: (lerp(BACK, FRONT, u), s * (OUTW + .072)), (0, s), FRONT - BACK, DECK - .008, 7)
    swag(lambda u: (BACK - .072, lerp(-OUTW - .05, OUTW + .05, u)), (-1, 0), 2 * OUTW + .1, DECK - .008, 4)
    for s in (1, -1):
        for i, l in enumerate(lin(BACK + .06, FRONT - .06, 25)): hang(l, s * (OUTW + .050), BASE - .135, 1.12, ('red', 'cream', 'indigo', 'ochre')[i % 4], None)
    for i, w in enumerate(lin(-1.28, 1.28, 15)): hang(BACK - .052, w, BASE - .135, 1.12, ('red', 'cream', 'indigo', 'ochre')[i % 4], None)
    for s in (1, -1):
        string((FRONT - .1, s * (OUTW + .02), TOPH - .05), (BACK + .1, s * (OUTW + .02), TOPH - .05), .55, 17); string((FRONT + .06, s * 1.2, DECK + .7), (3.105, s * .95, 3.375), .18, 9); f = lambda q, s=s: (lerp(FRONT - .1, BACK + .1, q), s * (OUTW + .015), TOPH + .0); tube([f(t) for t in lin(0, 1, 9)], .0035, 'rope', seg=8); pennants(lambda q, d, i: (lambda p: (p[0] - .10 * d, p[1] + s * .10 * d * math.sin(i * 1.9), p[2] - d))(f(q)), 17, .26, (0, s, 0), s > 0, 0., .014)
    string((BACK + .02, -OUTW, TOPH - .05), (BACK + .02, OUTW, TOPH - .05), .34, 10); f = lambda q: (BACK + .0, lerp(-1.24, 1.24, q), TOPH); tube([f(0), f(1)], .0035, 'rope', seg=8); pennants(lambda q, d, i: (lambda p: (p[0] - .12 * d, p[1], p[2] - d))(f(q)), 9, .24, (-1, 0, 0), 1, 0., .014)
    garland([(DL - .36, -.90, DH + 1.02), (DL - .39, -.45, DH + .90), (DL - .39, 0, DH + 1.0), (DL - .39, .45, DH + .90), (DL - .36, .90, DH + 1.02)], .036, 1.05, 8)
def longflag(i, c, at):
    """One of the four long pennants, streaming back from a pole."""
    l, w = at
    ln, ht = ((2.3, .66), (2.1, .60), (2.0, .60), (2.25, .64))[i]; nu, nv = 130, 25; ph = i * 1.7
    def pt(u, v): wd = 1 - .90 * u ** 1.15; x = u * ln; g = min(1, u * 5); y = g * (.055 * math.sin(x * 5.2 - ph + (v - .5) * 1.1) + .030 * math.sin(x * 9.7 - ph * 2 + (v - .5) * 2.4) + .012 * math.sin(x * 21 + v * 7)) + .10 * math.sin(u * 6 + i) * u + (1 - g) * .0 + .010 * math.sin(v * 22) * (1 - u) ** 6; return (c[0] - .028 - x * (1 - .03 * (1 + math.sin(x * 5))), c[1] + y, c[2] - lerp(.5, v, wd) * ht - .13 * u * u - .02 * math.sin(x * 5.2 - ph) * u)
    o = obj([P(*pt(u, v)) for u in lin(0, 1, nu) for v in lin(0, 1, nv)], [(a * nv + b, a * nv + b + 1, (a + 1) * nv + b + 1, (a + 1) * nv + b) for a in range(nu - 1) for b in range(nv - 1)]); vi = [x.vertex_index for x in o.data.loops]; UV = [(u * .985, 1 - v) for u in lin(0, 1, nu) for v in lin(0, 1, nv)]; ME = [(u * ln, v * ht) for u in lin(0, 1, nu) for v in lin(0, 1, nv)]; o.data.uv_layers.new(name='ART').data.foreach_set('uv', [z for k in vi for z in UV[k]]); o.data.uv_layers.new(name='MET').data.foreach_set('uv', [z for k in vi for z in ME[k]]); fin(o, ('flagR', 'flagB', 'flagB', 'flagR')[i], ang=180)
    [tube([pt(u, v) for u in lin(0, 1, 90)], .0030, 'thread', STR['ochre'], 6) for v in (0, 1)]; [tube([(l - .0245 * math.cos(t), w + .0245 * math.sin(t), c[2] - ht * z) for t in lin(0, 2 * pi, 17)[:-1]], .0045, 'rope', seg=8, closed=True) for z in (.04, .35, .65, .96)]; tube([pt(0, v) for v in lin(0, 1, 9)], .006, 'thread', STR['cream'], 8); hang(*pt(1, .5), 1.3, 'red', 'ochre', .6)
def flags():
    for i, (l, w) in enumerate(C4):
        h = TOPH + 1.25 + .2 * (i % 2); pole = [(l, w, x) for x in lin(TOPH - .2, h, 14)]; tube(pole, .0235, 'plank', (.93, .62, .16), seg=28); [lathe([(.0262 + .002 * math.cos(t), z + .004 * math.sin(t)) for t in lin(-pi / 2, pi / 2, 5)], 'h', (l, w, 0), 28, 'thread', STR[('red', 'indigo')[k % 2]]) for k in range(3) for z in [TOPH + .30 + .0075 * j + .22 * k for j in range(8)]]; lathe(spl([(.024, 0), (.026, .012), (.040, .030), (.043, .042), (.038, .054), (.016, .075), (.013, .085), (.024, .105), (.022, .125), (.010, .16), (.001, .205)], 4), 'h', (l, w, h), 48, 'brass')
        longflag(i, (l, w, h - .06), (l, w))
def build_base(): WHEEL[0] = wheel(); chassis(); bed()
def build_dj():
    speakers(); walls(); parapet(); table(); horns(); rig(); cloths(); flags(); return moving()
WHEELS = [(FA, TF, 0), (FA, -TF, 1), (RA, TR1, 0), (RA, -TR1, 1), (RA, TR2, 1), (RA, -TR2, 0)]
