# The Indian wild ass: chestnut back, white belly, dark mane stripe; rigged, with a gallop and a quiet stand.
# Run: Blender -b -P ass.py -- [preview] [export]
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from sdf import *
ARG = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
OUT = os.environ.get('OUT', '/tmp'); reset(); mat('camel', (.6, .4, .28), .9, vcol='Tint')
c = Clay((-1.05, -.34, -.02), (1.25, .34, 1.72), .0135)
c.ball((.30, 0, .93), (.36, .205, .265), .08); c.ball((-.05, 0, .92), (.42, .215, .245), .10); c.ball((-.42, 0, .97), (.31, .205, .25), .10); c.ball((.44, 0, .90), (.17, .13, .21), .08); c.ball((-.62, 0, 1.00), (.16, .15, .17), .08)
c.ball((.34, .11, .92), (.15, .08, .22), .07, -.2); c.ball((-.48, .115, .90), (.18, .09, .22), .08, .25); c.ball((.20, 0, 1.15), (.20, .06, .06), .08)
c.chain([(.46, 0, 1.02), (.66, 0, 1.20), (.82, 0, 1.38)], [.165, .115, .088], .08, (1, .68, 1)); c.chain([(.50, 0, 1.18), (.70, 0, 1.36), (.80, 0, 1.47)], [.035, .035, .03], .03, (1, .5, 1))
c.ball((.87, 0, 1.40), (.11, .072, .092), .05, .5); c.cone((.92, 0, 1.36), (1.10, 0, 1.17), .070, .050, .04, (1, .84, 1)); c.ball((1.12, 0, 1.145), (.052, .046, .050), .03, .6); c.ball((.93, .055, 1.40), (.035, .018, .018), .02, .6); c.ball((.955, .066, 1.375), (.018, .010, .013), .008, sub=True)
for t in range(6): k = t / 5; c.ball((.80 - .05 * k, .055 + .035 * k, 1.49 + .19 * k), (.022, .030 * (1 - (k - .35) ** 2 * 1.4), .030), .012)
fr = [(.36, .11, .86), (.34, .115, .66), (.365, .11, .40), (.36, .108, .19), (.37, .108, .07)]; hd = [(-.48, .11, .86), (-.40, .12, .68), (-.55, .115, .46), (-.52, .110, .22), (-.50, .110, .07)]
c.chain(fr[:3], [.085, .062, .038], .05); c.chain(fr[2:], [.036, .025, .027], .02); c.ball(fr[2], (.040, .036, .048), .03); c.chain(hd[:3], [.11, .072, .036], .06); c.chain(hd[2:], [.036, .026, .028], .02); c.ball((-.565, .115, .47), (.034, .03, .045), .03)
for q in (fr[4], hd[4]): c.cone((q[0], q[1], .085), (q[0] + .025, q[1], .012), .028, .046, .015)
c.chain([(-.74, 0, 1.06), (-.82, 0, .90), (-.83, 0, .68)], [.030, .020, .015], .03); c.ball((-.835, 0, .56), (.030, .030, .12), .03)
c.d = np.where(c.Z < 0, .5, np.maximum(c.d, -c.Z)); c.rough(.0022, 15, 3); body = c.mesh('ass_body', 'camel', 7000)
def coat(l, w, h):
    n = 1 + .06 * np.sin(l * 31 + h * 17) * np.sin(w * 41 + h * 23); b = np.outer(n, (.60, .385, .265)); S = lambda a, q, x: np.clip((x - a) / (q - a), 0, 1) ** 2 * (3 - 2 * np.clip((x - a) / (q - a), 0, 1)); mix = lambda b, col, a: b * (1 - np.clip(a, 0, 1)[:, None]) + np.array(col) * np.clip(a, 0, 1)[:, None]
    white = (.84, .78, .70); b = mix(b, white, S(.92, .80, h) * (np.abs(l) < .75)); b = mix(b, white, S(.70, .60, h)); b = mix(b, white, S(-.60, -.70, l) * S(1.06, .98, h) * .9); b = mix(b, white, S(.56, .66, l) * S(.10, -.05, h - (.9 + (l - .5) * 1.1)) * .9); b = mix(b, (.80, .73, .66), S(1.02, 1.08, l))
    b = mix(b, (.17, .10, .08), (np.abs(w) < .035) * S(-.03, .02, h - np.interp(l, [-.8, -.4, .1, .45, .70, .82], [1.08, 1.19, 1.15, 1.17, 1.37, 1.47])) * 1.0); b = mix(b, (.15, .10, .08), (l < -.79) * S(.70, .62, h)); b = mix(b, (.14, .10, .09), S(.075, .055, h)); b = mix(b, (.16, .11, .09), S(1.10, 1.15, l) * .8); b = mix(b, (.16, .10, .08), S(1.63, 1.67, h))
    return mix(b, (.08, .05, .04), np.exp(-(((l - .955) / .022) ** 2 + ((h - 1.378) / .016) ** 2)) * (np.abs(w) > .04))
tint(body, coat)
B = {'root': ((0, 0, .95), (.25, 0, .95), None), 'chest': ((.05, 0, .97), (.45, 0, .95), 'root'), 'hip': ((-.05, 0, .98), (-.6, 0, 1.0), 'root'), 'neck': ((.46, 0, 1.03), (.82, 0, 1.39), 'chest'), 'head': ((.84, 0, 1.43), (1.12, 0, 1.15), 'neck'), 'tail': ((-.72, 0, 1.08), (-.83, 0, .6), 'hip')}
for s, w in (('.L', 1), ('.R', -1)):
    f, g = [(a, b * w, h) for a, b, h in fr], [(a, b * w, h) for a, b, h in hd]; B.update({'fu' + s: ((.37, .11 * w, .98), f[1], 'chest'), 'fa' + s: (f[1], f[2], 'fu' + s), 'fc' + s: (f[2], f[4], 'fa' + s), 'hu' + s: ((-.50, .11 * w, .96), g[1], 'hip'), 'ha' + s: (g[1], g[2], 'hu' + s), 'hc' + s: (g[2], g[4], 'ha' + s)})
arm = armature('rig', B); bind(body, arm, B, 5, radius={'root': 1.4, 'chest': 1.5, 'hip': 1.4})
def gallop(t):
    p, w = {}, 2 * pi
    for s, o in (('.L', .0), ('.R', .10)):
        a = math.sin(w * (t + o)); q = max(0, math.sin(w * (t + o) + 1.9)); p['fu' + s] = (a * .78, 0, 0); p['fa' + s] = (-q * .35, 0, 0); p['fc' + s] = (-q * 1.25, 0, 0); a = math.sin(w * (t + o + .42)); q = max(0, math.sin(w * (t + o + .42) + 1.9)); p['hu' + s] = (a * .72, 0, 0); p['ha' + s] = (q * .75, 0, 0); p['hc' + s] = (-q * .95, 0, 0)
    p['root'] = ((.10 * math.sin(w * t + .6), 0, 0), (0, 0, .055 * math.sin(w * t + 2.2))); p['chest'] = (.05 * math.sin(w * t), 0, 0); p['hip'] = (-.12 * math.sin(w * t + .3), 0, 0); p['neck'] = (-.12 * math.sin(w * t + .9) + .12, 0, 0); p['head'] = (.10 * math.sin(w * t + 1.2) - .1, 0, 0); p['tail'] = (-.7 + .2 * math.sin(w * t), .15 * math.sin(w * 2 * t), 0); return p
def idle(t):
    w = 2 * pi; e = .5 - .5 * math.cos(w * t); return {'neck': (e * .95, .12 * math.sin(w * t), 0), 'head': (-e * .25, .2 * math.sin(w * 2 * t) * (1 - e), 0), 'tail': (0, .4 * math.sin(w * 6 * t) * max(0, math.sin(w * t + 1)), 0), 'root': ((0, 0, .01 * math.sin(w * t)), (0, 0, 0))}
clip(arm, 'gallop', 14, gallop, step=1); clip(arm, 'idle', 168, idle, step=6); print('TRIS ass', tris(body))
if 'preview' in ARG:
    for k, (cl, t, cam) in {'run': ('gallop', .15, (1.2, 4.2, 1.1)), 'idle': ('idle', .02, (2.6, 3.2, 1.2))}.items(): show_clip(arm, cl, t); preview(f'{OUT}/ass-{k}.png', cam, (.1, 0, .85), 50, (800, 560), 24, sun=(1.5, 26))
if 'export' in ARG:
    arm.animation_data.action = None; arm.data.pose_position = 'REST'; bake_ao([body], .5, 32); bake_shade(body); arm.data.pose_position = 'POSE'; export(os.path.join(OUT, 'ass.glb'), [arm, body], anim=True)
