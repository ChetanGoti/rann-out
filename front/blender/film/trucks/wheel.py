# The wheel: mud tyre with siped blocks, beadlock rim, drilled disc. The caliper is separate, because it does not turn.
from geo import *
WR = .43
def chamfer_box(a0, a1, w0, w1, r0, r1, skew=0., taper=.9, ch=.0022, lean=0.):
    L = []; ca, cw = (a0 + a1) / 2, (w0 + w1) / 2; hw, ha = abs(w1 - w0) / 2, (a1 - a0) / 2
    for r, k, c in ((r0, 1, 0), (r0 + (r1 - r0) * .35, 1, 0), (r1 - ch, taper + .02, 0), (r1, taper, ch)):
        q_ = (r1 - r) / (r1 - r0); cw = (w0 + w1) / 2 - lean * q_ ** 1.6 * (1 if w1 + w0 > 0 else -1); A, B = ha * k - c / WR, hw * k - c; e = min(.0025, B * .4, A * WR * .4); q = [(-A + e / WR, -B), (A - e / WR, -B), (A, -B + e), (A, B - e), (A - e / WR, B), (-A + e / WR, B), (-A, B - e), (-A, -B + e)]
        L.append([(lambda a, w: (r * math.cos(a), w, r * math.sin(a)))(ca + x + skew * y, cw + y) for x, y in q])
    return stackup(L)
def wheel():
    P0 = []; prof = [(.222, -.115), (.232, -.126), (.262, -.137), (.29, -.142), (.32, -.1425), (.345, -.140), (.368, -.134), (.385, -.126), (.396, -.115), (.402, -.10), (.4045, -.06), (.4055, 0)]; prof = prof + [(r, -d) for r, d in prof[-2::-1]]; P0.append(lathe('carc', prof, 'w', seg=192, m='tyre')); n = 30; st = 2 * pi / n; T = []
    for i in range(n):
        a = i * st
        for s in (1, -1):
            o = a + (st / 2 if s < 0 else 0); wide = i % 2; w0, w1 = sorted((s * .072, s * (.136 if wide else .128)))
            for k in range(3): T.append(chamfer_box(o + st * (.02 + .205 * k), o + st * (.02 + .205 * k + .190), w0, w1, .3985, WR - .0004 * (k == 1), s * .5, .96, .0016))  # shoulder block, two sipes
            T.append(chamfer_box(o, o + st * .62, w0, w1, .390, .4165, s * .5, .985, .001)); w0, w1 = sorted((s * .118, s * (.1465 if wide else .1435))); T.append(chamfer_box(o + st * .04, o + st * .57, w0, w1, .338, .414, 0, .82, .003, .0125)); w0, w1 = sorted((s * .134, s * .1455)); T.append(chamfer_box(o + st * .16, o + st * .44, w0, w1, .318, .345, 0, .86, .002, .004))
            for k in range(2): x0, x1 = (.008, .034) if k == 0 else (.0365, .0625); w0, w1 = sorted((s * x0, s * x1)); T.append(chamfer_box(o + st * (.24 + .03 * k), o + st * (.78 + .03 * k), w0, w1, .400, WR, s * 2.2, .95, .0016))
            w0, w1 = sorted((s * .007, s * .0635)); T.append(chamfer_box(o + st * .235, o + st * .815, w0, w1, .392, .4170, s * 2.2, .985, .001)); w0, w1 = sorted((s * .018, s * .05)); T.append(chamfer_box(o + st * .90, o + st * .97, w0, w1, .400, .4115, s * 1.5, .9, .001))
    V, F = merge(*T); P0.append(mesh('lugs', V, F, 'tyre', sharp=30)); T = []
    for s in (1, -1):
        for i in range(180): a = i / 180 * 2 * pi; w0, w1 = sorted((s * .1405, s * .1448)); T.append(chamfer_box(a, a + 2 * pi / 180 * .5, w0, w1, .2745, .2975, 0, .95, .0005))
        for r0, r1, d in ((.299, .3025, .1455), (.3155, .3175, .1448), (.268, .272, .1420), (.252, .256, .1390), (.2365, .241, .1335)): P0.append(turn('ln', [(r0 - .002, s * (d - .006)), (r0, s * d), (r1, s * d), (r1 + .002, s * (d - .006))], 'w', (0, 0, 0), 192, 'tyre', .0006, 2))
    V, F = merge(*T); P0.append(mesh('ribs', V, F, 'tyre', sharp=30))
    P0.append(turn('barrel', [(.206, .112), (.200, .06), (.196, -.09), (.210, -.108), (.224, -.112), (.228, -.120), (.224, -.127), (.215, -.127)], 'w', (0, 0, 0), 192, 'rim', .003)); P0.append(turn('ring', [(.203, .118), (.204, .131), (.2075, .1345), (.232, .1345), (.236, .131), (.2365, .122)], 'w', (0, 0, 0), 192, 'lock', .0025)); P0.append(turn('lip', [(.2005, .108), (.2005, .1215), (.203, .1235)], 'w', (0, 0, 0), 192, 'rim', .001))
    P0.append(bolts([((.220 * math.cos(a), .1343, .220 * math.sin(a)), (0, 1, 0), .0052) for a in np.arange(24) / 24 * 2 * pi], 'steel')); P0.append(stamp('tabs', RIV, [((.2075 * math.cos(a), .1325, .2075 * math.sin(a)), (0, 1, 0), .003) for a in (np.arange(24) + .5) / 24 * 2 * pi], 'rim'))
    for i in range(6):
        for s in (1, -1):
            a = i * pi / 3 + s * .150; b = i * pi / 3 + s * .100; lp = []; K = [(.045, .070, .017, .034), (.07, .078, .0162, .034), (.09, .082, .016, .032), (.12, .087, .0155, .030), (.15, .091, .015, .028), (.18, .098, .016, .025), (.2025, .1035, .019, .022)]
            for r, x, hw, th in K: ang = lerp(b, a, (r - .045) / .17); d = np.array([math.cos(ang), math.sin(ang)]); t = np.array([-d[1], d[0]]); lp.append([P(*(lambda q, dx=dx: (q[0], x + dx, q[1]))(d * r + t * k)) for k, dx in rounded([(-hw, -th), (-hw, -.004), (-hw * .62, .004), (-hw * .5, .0005), (hw * .5, .0005), (hw * .62, .004), (hw, -.004), (hw, -th)], .0016, 3)])
            P0.append(soft(loft('spoke', lp, 'rim'), 32))
    P0.append(turn('hub', [(.0002, .112), (.022, .112), (.0265, .109), (.028, .104), (.029, .088), (.036, .086), (.040, .078), (.062, .074), (.068, .066), (.068, -.05)], 'w', (0, 0, 0), 96, 'rim', .002)); P0.append(turn('hubc', [(.0002, .1135), (.016, .1132), (.019, .1115)], 'w', (0, 0, 0), 64, 'lock', .001)); P0.append(bolts([((.052 * math.cos(a), .074, .052 * math.sin(a)), (0, 1, 0), .0088) for a in np.arange(6) * pi / 3 + pi / 6], 'chrome')); P0.append(wire('valve', [(.188 * math.cos(.52), .070, .188 * math.sin(.52)), (.182 * math.cos(.52), .102, .182 * math.sin(.52))], .0042, 'rubber', 14))
    d = turn('disc', [(.070, .020), (.158, .020), (.160, .018), (.160, .011), (.158, .009), (.070, .009)], 'w', (0, 0, 0), 192, 'disc', .0008); hs = [turn('dh', [(.0045, 0), (.0045, .03)], 'w', (r * math.cos(a), 0, r * math.sin(a)), 16, None, 0, cap=True) for i in range(12) for r, a in (((.098, i * pi / 6), (.118, i * pi / 6 + .17), (.140, i * pi / 6 + .34)))]; cut(d, join(hs, 'dhs')); d.data.set_sharp_from_angle(angle=.6); P0.append(d); P0.append(turn('disc2', [(.070, .004), (.160, .004), (.160, -.005), (.070, -.005)], 'w', (0, 0, 0), 128, 'disc', .001)); P0.append(turn('bell', [(.030, .045), (.066, .043), (.071, .038), (.072, .006)], 'w', (0, 0, 0), 96, 'under', .002)); P0.append(lathe('back', [(.158, -.03), (.03, -.03)], 'w', seg=64, m='dark'))
    return join(P0, 'truck_wheel')
def caliper():
    a = np.linspace(-.42, .42, 25); lp = [[P(r * math.cos(t), w, r * math.sin(t)) for r, w in rounded([(.100, .046), (.168, .046), (.182, .036), (.182, -.022), (.168, -.032), (.100, -.032)], .007, 4)] for t in a]; o = soft(loft('cal', lp, 'caliper'), 35, .003, 2); cut(o, turn('cg', [(.17, .024), (.17, .000)], 'w', (0, 0, 0), 96, None, 0, cap=True)); soft(o, 35)
    q = [o, bolts([((.150 * math.cos(t), .0455, .150 * math.sin(t)), (0, 1, 0), .007) for t in (-.3, .3)]), turn('pist', [(.0002, .004), (.020, .004), (.023, 0), (.023, -.004)], 'w', (.135, .046, 0), 48, 'caliper', .002), wire('hose', [(.16, -.03, .03), (.13, -.08, .10), (.05, -.16, .16)], .005, 'rubber', 12, None, 3)]; q = join(q, 'truck_caliper'); q.data.transform(Matrix.Rotation(-(pi - .5), 4, 'X')); return q
