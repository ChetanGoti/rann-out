# The Oont: a tough double-cab pickup of no make, dressed like a festival camel.
# Run: Blender -b -P truck.py -- [preview] [export]
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lib import *
ARG = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
OUT = os.environ.get('OUT', '/tmp')
reset()
CLOTH = os.path.join(HERE, 'build', 'tex', 'cloth.png')
mat('paint', (.69, .55, .38), .32, 0, coat=.6); mat('trim', (.055, .055, .06), .62); mat('steel', (.10, .10, .11), .42, .6)
mat('chrome', (.8, .8, .8), .15, 1); mat('glass', (.10, .13, .14), .04, 0, alpha=.35); mat('lens', (.9, .9, .9), .05, 0, alpha=.1)
mat('rubber', (.045, .043, .042), .85); mat('rim', (.17, .17, .18), .38, .8); mat('seat', (.16, .12, .10), .8); mat('dark', (.02, .02, .022), .9)
mat('under', (.07, .06, .055), .8, .2); mat('lamp', (1, .95, .85), .2, emit=(1, .86, .66, 5)); mat('tail', (.55, .02, .02), .2, emit=(1, .03, .02, 1.2)); mat('amber', (.9, .4, .05), .3, emit=(1, .4, .05, .4))
mat('cloth', (.6, .1, .1), .85, image=CLOTH); mat('red', (.62, .05, .05), .85); mat('indigo', (.12, .14, .42), .85); mat('cream', (.86, .80, .68), .8); mat('mirror', (.95, .97, 1), .05, 1)
mat('rope', (.62, .50, .34), .9); mat('wood', (.36, .22, .12), .7); mat('plate', (.85, .82, .7), .5)
FA, RA = 1.62, -1.50          # axle positions
AR, AH = .545, .47            # wheel arch radius and centre height
WR, TW = .43, .79             # wheel radius, half track
parts, detail = [], []        # detail: small parts the far version leaves out


def lerp(a, b, t): return a + (b - a) * t
def sm(a, b, x): t = max(0, min(1, (x - a) / (b - a))); return t * t * (3 - 2 * t)
def interp(tab, x):
    for (a, p), (b, q) in zip(tab, tab[1:]):
        if x <= b: return lerp(p, q, sm(0, 1, (x - a) / (b - a)) * .5 + .5 * max(0, min(1, (x - a) / (b - a))))
    return tab[-1][1]


# ---- body surfaces -------------------------------------------------------------------------
SIDE = [(.44, .835), (.56, .892), (.74, .921), (.90, .918), (1.0, .930), (1.07, .932), (1.14, .918), (1.22, .888), (1.30, .86)]
def side(l, h):
    w = interp(SIDE, h) + .008 * math.exp(-((h - 1.035) / .018) ** 2) - .006 * math.exp(-((h - .985) / .03) ** 2)
    if l > 1.75: w -= .115 * ((l - 1.75) / .85) ** 2.1
    if l < -2.2: w -= .018 * ((-2.2 - l) / .4) ** 2
    return w
def hood(l, w):
    a = abs(w)
    h = 1.262 - .075 * sm(1.0, 2.5, l) - .055 * max(0, (l - 1.85) / .6) ** 3 - .035 * (a / .75) ** 2.4
    return h + .024 * (1 - sm(.30, .40, a)) * sm(1.05, 1.3, l) * (1 - sm(2.15, 2.42, l))
def nose(w): return 2.50 - .27 * (abs(w) / .9) ** 2.6
LS = lambda a, b, d=.05: lin(a, b, max(2, int(round((b - a) / d)) + 1))

def panel(name, l0, l1, h0, h1, slant=(0, 0), thick=.022):
    fn = lambda u, h: P(lerp(l0 + slant[0] * (h - h0), l1 + slant[1] * (h - h0), u), side(lerp(l0, l1, u), h), h)
    o = grid(name, fn, LS(0, 1, .05 / (l1 - l0)), LS(h0, h1, .028), 'paint', flip=True)
    mod(o, 'SOLIDIFY', thickness=thick, offset=-1)
    return o

def arch(l): return lathe('arch', [(AR, .3), (AR, 1.2)], 'w', (l, 0, AH), 56, cap=True)

HT = 1.215                      # door top line
fdoor = panel('fdoor', .012, 1.035, .50, HT, (0, .03)); rdoor = panel('rdoor', -.83, 0.0, .50, HT, (0, 0))
cut(rdoor, arch(RA))
fender = grid('fender', lambda l, v: P(l, *((side(l, lerp(.50, 1.09, v / .7)), lerp(.50, 1.09, v / .7)) if v <= .7 else (lambda t: (
    (1 - t) ** 2 * side(l, 1.09) + 2 * t * (1 - t) * (side(l, 1.09) - .012) + t * t * .765, (1 - t) ** 2 * 1.09 + 2 * t * (1 - t) * hood(l, .80) + t * t * hood(l, .765)))((v - .7) / .3))),
    LS(1.075, 2.238, .045), lin(0, .7, 22) + lin(.7, 1, 9)[1:], 'paint', flip=True)
mod(fender, 'SOLIDIFY', thickness=.022, offset=-1); cut(fender, [arch(FA), prism('c', [(2.0, .3), (2.6, .3), (2.6, .82), (2.0, .82)], 'w', .4, 1.2)])
bed = panel('bed', -2.60, -.88, .52, 1.225); cut(bed, [arch(RA), prism('c', [(-1.98, .3), (-2.9, .3), (-2.9, .60), (-1.98, .60)], 'w', .4, 1.2), prism('c', [(-2.44, .3), (-2.9, .3), (-2.9, .742), (-2.44, .742)], 'w', .4, 1.2), prism('c', [(-2.492, .796), (-2.9, .796), (-2.9, 1.208), (-2.492, 1.208)], 'w', .4, 1.2)])  # room for the bumper and the tail lamp
for o in (fdoor, rdoor, fender, bed):
    soft(o, 38, .005); parts += both(o)
hd = grid('hood', lambda l, w: P(l + (nose(w) - 2.5 - .035) * sm(1.9, 2.5, l), w, hood(l, w) - .05 * max(0, (l - 2.42) / .08) ** 2), lin(1.09, 2.5, 34), lin(-.752, .752, 41), 'paint', flip=False)
mod(hd, 'SOLIDIFY', thickness=.02, offset=-1); fix_normals(hd); soft(hd, 40, .005); parts.append(hd)
# side steps, sills, arch liners, flares
for s in (1,):
    sill = box('sill', (-.86, 1.05), (.70, .855), (.44, .53), 'trim', .02); parts += both(sill)
    st = tube('step', [(-.80, .90, .47), (-.74, .97, .40), (.90, .97, .40), (.98, .90, .47)], .034, 'steel', 12, 2); parts += both(st)
    for l in (-.5, .1, .7): parts += both(tube('stepb', [(l, .97, .40), (l, .74, .47)], .02, 'steel', 8))
    for l in (-.22, .42): parts += both(box('tread', (l - .16, l + .16), (.925, 1.005), (.425, .44), 'trim', .004))
for c in (FA, RA):
    n, loops = 34, []
    for i in range(n + 1):
        a = lerp(-.20, pi + .20, i / n); ca, sa = math.cos(a), math.sin(a); lp = []
        for r, dw in ((AR - .015, -.05), (AR - .012, .046), (AR + .004, .062), (AR + .035, .060), (AR + .070, .038), (AR + .082, .012), (AR + .082, -.03)):
            l, h = c + r * ca, AH + r * sa
            lp.append(P(l, side(max(-2.6, min(2.3, l)), max(.5, min(1.09, h))) + dw, h))
        loops.append(lp)
    f = loft('flare', loops, 'trim'); soft(f, 45); parts += both(f)
    for i in range(8):
        a = lerp(.12, pi - .12, i / 7); l, h = c + (AR + .045) * math.cos(a), AH + (AR + .045) * math.sin(a)
        detail += both(lathe('bolt', [(.0001, .012), (.009, .011), (.012, .004), (.012, -.01)], 'w', (l, side(l, min(1.09, h)) + .052, h), 8, 'steel'))
    A = lin(-.12, pi + .12, 28)
    parts += both(grid('liner', lambda a, w: P(c + (AR + .01) * math.cos(a), w, AH + (AR + .01) * math.sin(a)), A, [.46, .88], 'dark'))
    parts += both(grid('linerback', lambda a, r: P(c + r * math.cos(a), .46, max(.50, AH + r * math.sin(a))), A, [.02, AR + .01], 'dark'))

# ---- cab above the doors ---------------------------------------------------------------------
Z0, Z1 = 1.20, 1.845
def cabloop(h, inset=0.0, crown=0.0):
    t = (h - Z0) / (Z1 - Z0); lf, lr = lerp(1.075, .40, t) - inset * 1.25, lerp(-.86, -.765, t) + inset
    hw = .892 - .10 * t - .055 * t * t - inset; pts = []
    bow, rf, rr = .13, min(.14, hw * .4), min(.11, hw * .4)
    f = lambda w: lf - bow * (abs(w) / max(hw, .05)) ** 2.3 * (1 - .25 * t)
    b = lambda w: lr + .045 * (abs(w) / max(hw, .05)) ** 2.5
    for w in lin(-(hw - rf), hw - rf, 15): pts.append((f(w), w))
    c = (f(hw - rf), hw - rf); e = (f(hw - rf) - rf * 1.25, hw)
    for k in range(1, 8): q = k / 8; pts.append(((1 - q) ** 2 * c[0] + 2 * q * (1 - q) * (c[0] - .02) + q * q * e[0], (1 - q) ** 2 * c[1] + 2 * q * (1 - q) * hw + q * q * e[1]))
    r0 = b(hw - rr) + rr
    for l in lin(e[0], r0, 22): pts.append((l, hw))
    for k in range(1, 7): q = k / 7; pts.append(((1 - q) ** 2 * r0 + 2 * q * (1 - q) * b(hw - rr) + q * q * b(hw - rr), (1 - q) ** 2 * hw + 2 * q * (1 - q) * hw + q * q * (hw - rr)))
    for w in lin(hw - rr, -(hw - rr), 13): pts.append((b(w), w))
    for l, w in reversed(pts[15 + 7 + 22:15 + 7 + 22 + 6]): pts.append((l, -w))
    for l, w in reversed(pts[15 + 7:15 + 7 + 22]): pts.append((l, -w))
    for l, w in reversed(pts[15:15 + 7]): pts.append((l, -w))
    return [P(l, w, h + crown * (1 - (w / .8) ** 2) * (1 if crown else 0)) for l, w in pts]
def cab(d, name, m, roof=True, lo=Z0 - .03):
    L = [cabloop(h, d) for h in lin(lo, Z1 - .045, 15)]
    if roof:
        for a in lin(0, pi / 2, 7)[1:]: L.append(cabloop(Z1 - .045 + .058 * math.sin(a) - d * math.sin(a), d + .062 * (1 - math.cos(a))))
        for i in lin(0, 1, 7)[1:]: L.append(cabloop(Z1 + .013 - d + .022 * math.sin(i * pi / 2), d + .062 + (.60) * i))
    return loft(name, L, m)
shell = cab(0, 'shell', 'paint'); inner = cab(.028, 'inner', None, lo=Z0 - .2); cut(shell, inner)
pil = lambda h, off: (1.075 - (1.075 - .40) * (h - Z0) / (Z1 - Z0)) - .13 - off
FW = rounded([(pil(1.265, .10), 1.262), (.075, 1.262), (.055, 1.785), (pil(1.785, .085), 1.785)], [.03, .035, .05, .06])
RW = rounded([(-.045, 1.262), (-.62, 1.262), (-.70, 1.36), (-.655, 1.785), (-.045, 1.785)], [.035, .06, .10, .07, .05])
WS = rounded([(-.735, 1.235), (.735, 1.235), (.615, 1.80), (-.615, 1.80)], [.06, .06, .08, .08])
BW = rounded([(-.60, 1.31), (.60, 1.31), (.545, 1.755), (-.545, 1.755)], .07)
wins = [(FW, 'w', .45, 1.2), (RW, 'w', .45, 1.2), (WS, 'l', .2, 1.5), (BW, 'l', -1.2, -.6)]
def pris(poly, ax, a, b, both_sides=True):
    r = [prism('c', poly, ax, a, b)]
    if ax == 'w': r.append(prism('c', poly, ax, -b, -a))
    return r
seals = []
for poly, ax, a, b in wins:
    cut(shell, pris(poly, ax, a, b))
    seal = cab(.004, 'seal', 'trim'); si = cab(.024, 'si', None, lo=Z0 - .2); cut(seal, si)
    outer = pris(offset(poly, .003), ax, a, b); ring = outer[0]
    if len(outer) > 1: ring = join(outer, 'ring')
    cut(seal, ring, 'INTERSECT'); cut(seal, pris(offset(poly, -.024), ax, a, b)); soft(seal, 40); seals.append(seal)
# shut lines round the upper doors
def shut(poly, o, i): r = prism('o', offset(poly, o), 'w', .4, 1.2); cut(r, prism('i', offset(poly, i), 'w', .3, 1.3)); return r
FD = [(pil(1.19, .045), 1.0), (pil(1.19, .045), 1.19), (pil(1.825, .03), 1.825), (.008, 1.825), (.008, 1.0)]
RD = [(-.004, 1.0), (-.004, 1.825), (-.70, 1.825), (-.775, 1.40), (-.80, 1.0)]
for d in (FD, RD):
    r = shut(rounded(d, .04), .0045, -.0045); m2 = dup(r, mirror=True); cut(shell, [r, m2])
soft(shell, 32, .003); parts += [shell] + seals
gl = cab(.016, 'glass', 'glass', lo=Z0); parts.append(gl)
# cowl, wipers, mirrors, handles, roof gutters
cowl = grid('cowl', lambda w, v: P(lerp(1.13, .98, v) - .13 * (abs(w) / .9) ** 2.3 * v - .05 * (abs(w) / .8) ** 2 * (1 - v), w, lerp(1.222, 1.232, v) - .03 * (abs(w) / .8) ** 2), lin(-.80, .80, 25), lin(0, 1, 5), 'trim'); fix_normals(cowl); mod(cowl, 'SOLIDIFY', thickness=.02, offset=0); parts.append(cowl)
for s, x in ((1, .38), (-1, -.22)): detail.append(tube('wiper', [(1.045, x, 1.25), (1.0, x - .02, 1.30), (.985, x - .30, 1.345), (.975, x - .52, 1.345)], .009, 'trim', 6, 1))
for m in both(box('mir', .10, .20, .17, 'trim', .035, 4, at=(.86, 1.045, 1.36))): parts.append(m)
parts += both(box('mirg', .008, .165, .135, 'mirror', .003, 1, at=(.808, 1.045, 1.36)))
parts += both(tube('mira', [(.86, .885, 1.26), (.87, .94, 1.27), (.87, .99, 1.32)], .022, 'trim', 8, 1))
for l in (.16, -.70): detail += both(tube('handle', [(l - .085, side(l, 1.10) + .002, 1.10), (l - .07, side(l, 1.10) + .034, 1.102), (l + .07, side(l, 1.10) + .034, 1.102), (l + .085, side(l, 1.10) + .002, 1.10)], .013, 'trim', 8, 2))
# interior
parts += [box('dash', (.62, .98), (-.76, .76), (1.0, 1.19), 'seat', .04), box('floor', (-.8, 1.05), (-.78, .78), (.56, .62), 'dark', 0), box('fire', (.98, 1.05), (-.8, .8), (.5, 1.2), 'dark', 0), box('backp', (-.86, -.80), (-.8, .8), (.5, 1.24), 'dark', 0)]
for w in (-.38, .38):
    for l in (.08, -.66): parts += [box('sb', .14, .46, .62, 'seat', .05, 3, (-.18, 0, 0), (l, w, 1.13)), box('hr', .09, .24, .16, 'seat', .035, 3, None, (l - .07, w, 1.52)), box('sc', .46, .46, .16, 'seat', .05, 3, None, (l + .24, w, .82))]
sw = lathe('wheelr', [(.17 + .014 * math.cos(a), .014 * math.sin(a)) for a in lin(0, 2 * pi, 9)], 'l', (0, 0, 0), 26, 'trim'); sw.data.transform(Matrix.Translation(P(.52, -.38, 1.20)) @ Matrix.Rotation(-.42, 4, 'X')); detail.append(sw)

# ---- nose: surround, lamps, grille, steel bumper -----------------------------------------------
fas = grid('fascia', lambda w, h: P(nose(w) - .012 + .018 * math.sin((h - .80) / .33 * pi) , w, h), lin(-.905, .905, 61), lin(.80, 1.128, 13), 'paint'); mod(fas, 'SOLIDIFY', thickness=.05, offset=1); fix_normals(fas)
GR = rounded([(-.50, .845), (.50, .845), (.53, 1.075), (-.53, 1.075)], .035); HL = rounded([(.575, .885), (.865, .905), (.875, 1.07), (.59, 1.075)], .03)
cut(fas, prism('g', GR, 'l', 2.0, 2.8)); hp = prism('h', HL, 'l', 1.9, 2.8); cut(fas, [hp, prism('h2', [(-a, b) for a, b in HL], 'l', 1.9, 2.8)]); soft(fas, 40, .006, 3); parts.append(fas)
parts.append(grid('grb', lambda w, h: P(nose(w) - .075, w, h), lin(-.56, .56, 9), lin(.82, 1.10, 3), 'dark'))
for h in lin(.875, 1.045, 4):  # four heavy bars with a fine mesh behind
    parts.append(loft('bar', [[P(nose(w) + x, w, h + z) for x, z in ((-.055, -.016), (-.02, -.018), (-.008, 0), (-.02, .018), (-.055, .016))] for w in lin(-.525, .525, 17)], 'trim'))
for w in lin(-.48, .48, 25): detail.append(box('msh', .012, .006, .23, 'steel', 0, at=(nose(w) - .06, w, .96)))
for s in (1, -1):
    parts.append(grid('hback', lambda w, h: P(nose(w) - .11, s * w, h), lin(.56, .885, 9), lin(.87, 1.09, 4), 'trim'))
    for w, r in ((.655, .062), (.775, .055)):
        c = (nose(w) - .09, s * w, .985)
        parts += [lathe('ring', [(r * .80, .0), (r, .012), (r + .010, .045), (r + .014, .04), (r + .014, -.02)], 'l', c, 28, 'chrome'), lathe('bulb', [(r * .84, .0), (r * .74, .022), (r * .42, .036), (.0005, .042)], 'l', c, 24, 'lamp')]
    parts.append(tube('drl', [(nose(w) - .035, s * w, h) for w, h in ((.60, .925), (.60, 1.052), (.73, 1.052), (.852, 1.045))], .008, 'lamp', 8, 1))
    lens = grid('lens', lambda w, h: P(nose(w) + .004 + .012 * math.sin((h - .80) / .33 * pi), s * w, h), lin(.57, .88, 9), lin(.885, 1.078, 5), 'lens'); fix_normals(lens); parts.append(lens)
    parts.append(box('ind', .03, .05, .10, 'amber', .008, 2, at=(2.285, s * .868, .985)))
bw = lambda w: nose(w) + .02 - .05 * sm(.55, .9, abs(w))
bt = lambda w: sm(.74, .95, abs(w))  # the ends taper instead of stopping flat
bmp = loft('bumper', [[P(bw(w) + x * (1 - .62 * bt(w)) - .03 * bt(w), w, lerp(z + (.05 * sm(.5, .95, abs(w)) if z < .7 else 0), .725, .50 * bt(w))) for x, z in ((-.22, .55), (.03, .53), (.10, .60), (.115, .72), (.085, .80), (-.02, .835), (-.22, .835))] for w in lin(-.95, .95, 33)], 'steel')
cut(bmp, [prism('wn', rounded([(-.30, .635), (.30, .635), (.30, .765), (-.30, .765)], .02), 'l', 2.45, 2.9)] + [prism('fg', rounded([(s * .44, .63), (s * .72, .645), (s * .72, .765), (s * .44, .765)], .02), 'l', 2.42, 2.9) for s in (1, -1)]); soft(bmp, 30, .008, 3); parts.append(bmp)
parts.append(box('wbk', (2.36, 2.44), (-.8, .8), (.58, .80), 'dark', 0)); parts.append(lathe('drum', [(.05, -.2), (.05, .2)], 'w', (2.50, 0, .70), 20, 'rope', True)); parts += [box('wm', .12, .08, .11, 'steel', .02, at=(2.50, s * .235, .70)) for s in (1, -1)]
for s in (1, -1):
    for w in (.52, .645): parts += [lathe('fog', [(.048, -.02), (.052, .02), (.044, .024), (.04, .006)], 'l', (2.50, s * w, .705), 20, 'steel'), lathe('fogl', [(.04, .006), (.03, .014), (.0005, .018)], 'l', (2.50, s * w, .705), 18, 'lamp')]
    parts.append(lathe('hook', [(.045 + .014 * math.cos(a), .014 * math.sin(a)) for a in lin(0, 2 * pi, 8)], 'w', (2.665, s * .36, .60), 18, 'red'))
hoop = tube('hoop', [(2.50, -.56, .80), (2.56, -.50, 1.0), (2.56, -.38, 1.13), (2.56, .38, 1.13), (2.56, .50, 1.0), (2.50, .56, .80)], .03, 'steel', 14, 3); parts.append(hoop); parts.append(tube('hoop2', [(2.555, -.47, 1.03), (2.555, .47, 1.03)], .02, 'steel', 10))
skid = grid('skid', lambda w, t: P(lerp(2.56, 2.02, t), w, lerp(.56, .36, t ** .7)), lin(-.42, .42, 5), lin(0, 1, 7), 'steel'); fix_normals(skid); mod(skid, 'SOLIDIFY', thickness=.012); parts.append(skid)

# ---- bed, tailgate, rear lamps, rear bumper --------------------------------------------------------
parts += [box('bfl', (-2.56, -.90), (-.79, .79), (.775, .80), 'under', 0), box('bfw', (-.93, -.89), (-.86, .86), (.6, 1.235), 'paint', .01)]
for w in lin(-.72, .72, 13): detail.append(box('rib', (-2.55, -.93), (w - .028, w + .028), (.795, .812), 'under', .006))
bin_ = box('bin', (-2.56, -.92), (.775, .80), (.78, 1.215), 'paint', 0); cut(bin_, arch(RA)); parts += both(bin_); parts += both(box('ww', (-1.98, -1.02), (.56, .79), (.79, 1.04), 'dark', .05, 3))
rail = loft('rail', [[P(l, side(l, 1.20) + dw, 1.222 + dh) for dw, dh in ((-.115, 0), (-.115, .028), (-.02, .034), (.012, .022), (.012, -.012), (-.02, -.012))] for l in lin(-2.60, -.90, 24)], 'trim'); soft(rail, 40); parts += both(rail)
TG = lambda w: -2.615 + .03 * (abs(w) / .75) ** 3
tg = grid('gate', lambda w, h: P(TG(w) - .012 * math.sin(min(1, max(0, (h - .74) / .46)) * pi) + (.014 if .84 < h < 1.10 and abs(w) < .60 else 0), w, h), lin(-.735, .735, 41), lin(.74, 1.225, 23), 'paint', flip=True); mod(tg, 'SOLIDIFY', thickness=.045, offset=-1); fix_normals(tg); soft(tg, 40, .006, 3); parts.append(tg)
parts.append(box('gcap', (-2.635, -2.55), (-.735, .735), (1.222, 1.25), 'trim', .008)); parts.append(box('ghan', .02, .20, .05, 'trim', .012, 3, at=(-2.628, 0, 1.165)))
for s in (1, -1):
    tl = grid('tl', lambda a, h: P(-2.60 + .10 * (a ** 2.6), s * (lerp(.752, .915, a ** .75) + (side(-2.5, h) - .93) * a), h), lin(0, 1, 11), lin(.80, 1.205, 14), 'tail'); fix_normals(tl); mod(tl, 'SOLIDIFY', thickness=.03, offset=0); soft(tl, 40, .005); parts.append(tl)
    for h in (.93, 1.07): parts.append(grid('tlb', lambda a, z: P(-2.625 + .10 * (a ** 2.6), s * (lerp(.752, .925, a ** .75) + (side(-2.5, h) - .93) * a), z), lin(0, 1, 9), [h - .012, h + .012], 'trim'))
    parts.append(box('corner', (-2.58, -2.46), (s * .75 - .04, s * .75 + .12) if s > 0 else (s * .75 - .12, s * .75 + .04), (.54, .80), 'paint', .03, 3))
rb = loft('rbump', [[P(-2.60 + x + .05 * (abs(w) / .9) ** 4, w, z) for x, z in ((.16, .56), (-.06, .56), (-.11, .60), (-.11, .70), (-.08, .735), (.16, .735))] for w in lin(-.92, .92, 27)], 'steel'); soft(rb, 30, .008, 3); parts.append(rb)
parts += [box('npl', .012, .46, .13, 'indigo', .004, 1, at=(-2.72, 0, .655)), tube('hitch', [(-2.40, 0, .52), (-2.76, 0, .52)], .035, 'steel', 8), lathe('ball', [(.0005, .05), (.022, .043), (.03, .02), (.022, 0), (.016, -.04)], 'h', (-2.75, 0, .575), 14, 'chrome')]
# ---- frame and axles ---------------------------------------------------------------------------------
parts += both(box('frame', (-2.5, 2.35), (.40, .48), (.46, .58), 'under', .01, 1)); parts += [box('cross', .08, .84, .08, 'under', .01, 1, at=(l, 0, .50)) for l in (-2.2, -.9, .2, 1.1)]
for l, off in ((RA, 0), (FA, .16)):
    parts += [tube('axle', [(l, -.72, WR), (l, .72, WR)], .042, 'under', 10), lathe('diff', [(.02, -.15), (.10, -.11), (.145, 0), (.10, .11), (.02, .15)], 'w', (l, off, WR), 18, 'under')]
parts.append(tube('prop', [(RA + .1, 0, .45), (.3, .02, .52), (FA - .1, .15, .45)], .03, 'under', 8)); parts.append(box('gearbox', (.2, 1.3), (-.2, .24), (.40, .66), 'under', .05, 2))
for s in (1, -1):
    for i in range(3): parts.append(tube('leaf', [(RA - .62 + i * .1, s * .55, .52 - i * .012), (RA, s * .55, .40 - i * .014), (RA + .62 - i * .1, s * .55, .52 - i * .012)], .014, 'under', 6, 3))
    parts.append(tube('shock', [(RA - .10, s * .60, .42), (RA + .12, s * .50, .74)], .03, 'red', 10)); parts.append(tube('coil', [(FA + .09 * math.cos(a), s * .60 + .09 * math.sin(a), .48 + a * .008) for a in lin(0, 12 * pi, 90)], .012, 'steel', 6))
parts.append(tube('exh', [(.9, .30, .44), (-.6, .34, .42), (-1.1, .36, .62), (-1.95, .42, .62), (-2.35, .62, .54), (-2.52, .86, .50)], .032, 'under', 10, 2)); parts.append(box('tank', (-.75, .35), (-.40, -.12), (.40, .60), 'under', .04, 2))
for s in (1, -1): parts.append(grid('flap', lambda w, h: P(-2.12 - .02 * (1 - h), s * w, .28 + h * .36), lin(.70, .94, 4), lin(0, 1, 4), 'rubber'))

# ---- kit: snorkel, roof rack, light bar, roll bar, load -------------------------------------------------
sn = tube('snork', [(1.50, .905, 1.10), (1.20, .935, 1.20), (1.02, .925, 1.27), (.62, .855, 1.66), (.44, .83, 1.86), (.42, .83, 2.02)], .036, 'trim', 12, 2); parts.append(sn); parts.append(box('snh', .12, .10, .12, 'trim', .03, 3, at=(.45, .83, 2.05)))
RZ = 1.975
for s in (1, -1): parts.append(tube('rr', [(.36, s * .50, RZ), (.30, s * .62, RZ), (-.62, s * .62, RZ), (-.68, s * .50, RZ)], .019, 'steel', 10, 2)); parts.append(tube('rr2', [(.30, s * .62, RZ + .09), (-.62, s * .62, RZ + .09)], .013, 'steel', 8)); parts += [tube('rp', [(l, s * .62, RZ + .09), (l, s * .62, 1.86)], .013, 'steel', 8) for l in (.24, -.18, -.58)]
for l in lin(.36, -.68, 8): parts.append(box('slat', .045, 1.16, .014, 'steel', .004, 1, at=(l, 0, RZ)))
parts.append(box('lbar', .07, 1.02, .072, 'trim', .015, 2, at=(.42, 0, RZ + .055)))
for w in lin(-.46, .46, 12): parts.append(box('led', .01, .066, .046, 'lamp', .006, 1, at=(.458, w, RZ + .055)))
rbz = 1.72
for d, top in ((0, rbz), (.13, rbz - .06)): parts.append(tube('roll', [(-1.02 - d * 3.2, -.72, 1.22), (-1.05 - d, -.66, top - .12), (-1.05 - d, -.52, top), (-1.05 - d, .52, top), (-1.05 - d, .66, top - .12), (-1.02 - d * 3.2, .72, 1.22)], .032, 'steel', 12, 3))
parts += both(tube('rollb', [(-1.07, .62, 1.64), (-1.55, .70, 1.42), (-2.05, .72, 1.23)], .026, 'steel', 10, 2))

def wheel():
    P0 = []
    prof = [(.222, -.115), (.235, -.128), (.29, -.142), (.345, -.140), (.385, -.128), (.402, -.112), (.408, -.06), (.410, 0), (.408, .06), (.402, .112), (.385, .128), (.345, .140), (.29, .142), (.235, .128), (.222, .115)]
    P0.append(lathe('carc', prof, 'w', seg=72, m='rubber'))
    n = 30
    def lug(a0, a1, w0, w1, r0, r1, skew=0, taper=.86):
        v = []
        for r, k in ((r0, 1), (r1, taper)):
            for a, w in ((a0, w0), (a1, w0 if skew == 0 else w0), (a1, w1), (a0, w1)):
                ca, cw = (a0 + a1) / 2, (w0 + w1) / 2; aa, ww = ca + (a - ca) * k + skew * (w - cw), cw + (w - cw) * k
                v.append(P(r * math.cos(aa), ww, r * math.sin(aa)))
        return v, [(0, 1, 2, 3), (7, 6, 5, 4), (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0)]
    V, F = [], []
    st = 2 * pi / n
    for i in range(n):
        a = i * st
        for s in (1, -1):
            o = a + (st / 2 if s < 0 else 0); wide = i % 2
            for q in (lug(o, o + st * .62, s * .074, s * (.134 if wide else .128), .396, WR, s * .5), lug(o + st * .05, o + st * .56, s * .118, s * .147, .352, .412, 0, .8), lug(o + st * .22, o + st * .80, s * .008, s * .062, .400, WR, s * 2.2)):
                b = len(V); V += q[0]; F += [tuple(b + k for k in f) for f in q[1]]
    P0.append(soft(fix_normals(obj('lugs', V, F, 'rubber')), 30))
    P0.append(lathe('swr', [(.300, .1415), (.303, .1455), (.330, .145), (.333, .1405)], 'w', seg=64, m='rubber'))
    # rim: barrel, lip with bolts, six twin spokes, hub
    P0.append(lathe('barrel', [(.224, .116), (.232, .124), (.226, .131), (.212, .124), (.202, .06), (.196, -.09), (.214, -.112), (.224, -.116)], 'w', seg=60, m='rim'))
    for i in range(6):
        for s in (1, -1):
            a = i * pi / 3 + s * .15; b = i * pi / 3 + s * .10; lp = []
            for r, x, hw, th in ((.045, .070, .017, .030), (.09, .082, .016, .030), (.15, .090, .015, .026), (.205, .104, .018, .022), (.214, .108, .020, .018)):
                ang = lerp(b, a, (r - .045) / .17); d = np.array([math.cos(ang), math.sin(ang)]); t = np.array([-d[1], d[0]])
                lp.append([P(*(lambda q: (q[0], x + dx, q[1]))(d * r + t * k)) for k, dx in ((-hw, -th), (-hw, -.004), (-hw * .6, .004), (hw * .6, .004), (hw, -.004), (hw, -th))])
            P0.append(soft(loft('spoke', lp, 'rim'), 40))
    P0 += [lathe('hub', [(.0005, .098), (.030, .098), (.036, .09), (.040, .076), (.062, .072), (.066, .04), (.066, -.05)], 'w', seg=28, m='rim')]
    for i in range(6): a = i * pi / 3 + pi / 6; P0.append(lathe('nut', [(.0005, .094), (.007, .094), (.010, .088), (.010, .06)], 'w', (.052 * math.cos(a), 0, .052 * math.sin(a)), 6, 'chrome'))
    for i in range(18): a = i * pi / 9; P0.append(lathe('lb', [(.0005, .137), (.005, .136), (.006, .128)], 'w', (.224 * math.cos(a), 0, .224 * math.sin(a)), 6, 'chrome'))
    P0 += [lathe('disc', [(.06, .012), (.165, .012), (.165, -.006), (.06, -.006)], 'w', seg=36, m='chrome'), lathe('back', [(.19, -.10), (.001, -.10)], 'w', seg=24, m='dark')]
    return join(P0, 'wheel')
W = wheel()
sp = dup(W, 'spare'); sp.data.transform(Matrix.Translation(P(-1.42, .30, 1.36)) @ Matrix.Rotation(math.radians(78), 4, 'Y') @ Matrix.Rotation(.3, 4, 'X'))

# load: spare wheel, jerry cans, a tin trunk, quilts tied down with rope
load = [sp]
for i, w in enumerate((-.70, -.50)):
    c = box('jc', .34, .165, .46, 'red' if i else 'indigo', .03, 3, at=(-1.16, w, 1.05)); load.append(c)
    load += [box('jcx', .22, .172, .04, 'red' if i else 'indigo', .01, 1, (0, .8 * s, 0), (-1.16, w, 1.05)) for s in ()] + [tube('jch', [(-1.24, w, 1.28), (-1.22, w, 1.32), (-1.10, w, 1.32), (-1.08, w, 1.28)], .012, 'steel', 6, 1)]
load += [box('trunk', .52, .80, .34, 'steel', .02, 2, at=(-2.05, -.28, .985)), box('trl', .54, .82, .05, 'steel', .015, 2, at=(-2.05, -.28, 1.15))]
def roll(l, w, h, r, ln, m, yaw=0, uvr=(.5, .75)):  # a rolled quilt
    pr = [(.02, -ln / 2), (r * .72, -ln / 2), (r * .95, -ln / 2 + .03), (r, -ln / 2 + .08)] + [(r * (1 - .10 * math.exp(-((x + ln * .22) / .03) ** 2) - .10 * math.exp(-((x - ln * .22) / .03) ** 2)), x) for x in lin(-ln / 2 + .12, ln / 2 - .12, 23)] + [(r, ln / 2 - .08), (r * .95, ln / 2 - .03), (r * .72, ln / 2), (.02, ln / 2)]
    o = lathe('quilt', pr, 'w', seg=28, m=m); nv = 28; lay = o.data.uv_layers.new(name='UVMap')
    for lp in o.data.loops:
        p = o.data.vertices[lp.vertex_index].co; a = math.atan2(p.z, -p.y) / (2 * pi) % 1; lay.data[lp.index].uv = ((p.x / ln + .5) * .9 + .05, uvr[0] + (uvr[1] - uvr[0]) * (abs(a - .5) * 2 * .96 + .02))
    q = [o] + [lathe('tie', [(r * .90, x - .02), (r * .955, x - .012), (r * .955, x + .012), (r * .90, x + .02)], 'w', seg=24, m='rope') for x in (-ln * .22, ln * .22)]
    q = join(q, 'quiltj'); q.data.transform(Matrix.Translation(P(l, w, h)) @ Matrix.Rotation(yaw, 4, 'Z')); return q
load += [roll(-1.93, -.30, 1.32, .15, .98, 'cloth', .05), roll(-2.22, -.26, 1.30, .125, .92, 'cloth', -.06, (.76, .99)), roll(-1.72, -.34, 1.22, .12, .88, 'red', .02), roll(-.42, -.10, RZ + .13, .125, 1.0, 'cloth', .03), roll(-.14, .02, RZ + .12, .11, .96, 'indigo', -.04), box('case', .40, .62, .20, 'wood', .02, 2, at=(-.12, -.20, RZ + .30)) if False else roll(-.28, -.04, RZ + .30, .10, .9, 'cloth', .0, (.76, .99))]

# ---- festival dress: garland across the nose, pennants on the bed, blanket over the tailgate --------------
dress = []
def tassel(l, w, h, s=1, m='red', top='cream'):
    a = [lathe('tb', [(.0005, .012 * s), (.012 * s, .008 * s), (.014 * s, -.004 * s), (.010 * s, -.016 * s)], 'h', (l, w, h), 9, top), lathe('ts', [(.009 * s, -.012 * s), (.017 * s, -.03 * s), (.015 * s, -.055 * s), (.022 * s, -.12 * s), (.019 * s, -.135 * s), (.0005, -.128 * s)], 'h', (l, w, h), 9, m)]
    return a
def garland(pts, n, s=1, sag=0.0, every=2):
    out, p = [], [Vector(q) for q in pts]
    seglen = [(b - a).length for a, b in zip(p, p[1:])]; tot = sum(seglen); path = []
    for i in range(n + 1):
        d = tot * i / n; k = 0
        while k < len(seglen) - 1 and d > seglen[k]: d -= seglen[k]; k += 1
        t = d / seglen[k]; q = p[k].lerp(p[k + 1], t); q.z -= sag * 4 * t * (1 - t); path.append(q)
    out.append(tube('gar', path, .016 * s, 'indigo', 8)); out.append(tube('gar2', [q + Vector((0, 0, .02 * s)) for q in path], .009 * s, 'cream', 6))
    for i, q in enumerate(path[1:-1]):
        if i % every == 0: out += tassel(q.x, q.y, q.z - .012 * s, s, ('red', 'indigo')[(i // every) % 2])
        else: out.append(lathe('md', [(.0005, .010), (.013 * s, .009), (.018 * s, .004), (.018 * s, -.004)], 'l' if abs(q.x) > 2 else 'w', (q.x + (.012 if q.x > 2 else -.012 if q.x < -2 else 0), q.y, q.z), 10, 'mirror'))
    return out
xs = lin(-.80, .80, 9)
dress += garland([(nose(w) + .035, w, 1.150 - .012 * (abs(w) / .8) ** 2 - (0 if i % 2 == 0 else .045)) for i, w in enumerate(xs)], 32, 1.0)
def pennants(fn, n, h, cells=(0, 8)):
    out = []
    for i in range(n):
        a, b = i / n, (i + 1) / n; c = cells[0] + i % (cells[1] - cells[0]); rows = 4; v, uv, f = [], [], []
        for j in range(rows + 1):
            t = j / rows; w = 1 - max(0, (t - .45) / .55) * .98
            for k in (-.5, 0, .5):
                q = (a + b) / 2 + k * w * (b - a) * .97; p = fn(q, t * h, i); v.append(P(*p)); uv.append(((c + .5 + k * w * .96) / 8, .5 - .004 - t * .242))
        for j in range(rows):
            for k in range(2): f.append((j * 3 + k, j * 3 + k + 1, (j + 1) * 3 + k + 1, (j + 1) * 3 + k))
        o = face_out(obj('pen', v, f, 'cloth', uv), (-1.0 if v[0].y > 0 else -.1, 0, 1.0 if v[0].y > .7 else 1.5)); out.append(o); tip = fn((a + b) / 2, h, i); out += tassel(tip[0], tip[1], tip[2], .55, ('indigo', 'red')[c % 2])
    return out
for s in (1, -1): dress += pennants(lambda q, d, i, s=s: (lerp(-2.52, -.98, q), s * (side(lerp(-2.52, -.98, q), 1.2 - d * .8) + .018 + .012 * math.sin(i * 2.1) * d / .17), 1.236 - d), 11, .165)
dress += pennants(lambda q, d, i: (.462 + .02 * d, lerp(.56, -.56, q), RZ + .012 - d * .62), 9, .13)
# saddle blanket over the tailgate: medallion side out, fringe below
def blanket(u, v):  # u across, v from inside the bed (0) over the cap to the hem (1)
    w = lerp(-.50, .50, u); s = v * .62
    if s < .12: l, h = -2.47 - (s / .12) * .09, 1.262 + .006 * math.sin(s / .12 * pi)
    elif s < .20: a = (s - .12) / .08 * pi / 2; l, h = -2.56 - .122 * math.sin(a), 1.262 - .05 * (1 - math.cos(a))
    else: l, h = -2.682 - .006 * math.sin(w * 16) * (s - .2) / .42, 1.212 - (s - .20)
    return P(l, w, h)
bl = grid('blanket', blanket, lin(0, 1, 25), lin(0, 1, 26), 'cloth')
for lp in bl.data.loops: q = bl.data.uv_layers[0].data[lp.index]; q.uv = (.5 * (.01 + .98 * (1 - q.uv[0])), .995 - .242 * max(0, (q.uv[1] * .62 - .13) / .49))
face_out(bl, (-2.0, 0, .9), 1); dress.append(bl)
for i, w in enumerate(lin(-.48, .48, 17)): dress += tassel(-2.686, w, .795, .62, ('red', 'indigo', 'cream')[i % 3], 'mirror')
for s in (1, -1):  # long tassels from mirrors and rack corners
    dress += tassel(.86, s * 1.045, 1.262, 1.5, 'red') + tassel(.34, s * .64, RZ, 1.3, 'indigo') + tassel(-.66, s * .62, RZ, 1.3, 'red')
for i, ch in enumerate('OONT'):  # her name, painted on the tailgate's lower edge
    t = bpy.data.curves.new('t', 'FONT'); t.body = ch; t.size = .115; t.extrude = .004; t.align_x = 'CENTER'; to = bpy.data.objects.new('t', t); bpy.context.scene.collection.objects.link(to)
    bpy.context.view_layer.update(); me = bpy.data.meshes.new_from_object(to); bpy.data.objects.remove(to); o = bpy.data.objects.new('ltr', me); bpy.context.scene.collection.objects.link(o); me.materials.clear(); me.materials.append(MATS['cream'])
    me.transform(Matrix.Rotation(pi / 2, 4, 'X')); parts.append(o)
    # text faces -y by default (forward); turn it to face the rear
    me.transform(Matrix.Rotation(pi, 4, 'Z')); me.transform(Matrix.Translation(P(-2.7285, (1.5 - i) * .105, .617)))

from collections import Counter
cnt = Counter()
for o in parts: cnt[o.name.split('.')[0]] += tris(o)
print('TRIS by part', cnt.most_common(14))
body = join(parts, 'body'); det = join(detail, 'detail'); ld = join(load, 'load'); dr = join(dress, 'dress')
print('TRIS body', tris(body), 'detail', tris(det), 'load', tris(ld), 'dress', tris(dr), 'wheel', tris(W))
allp = [body, det, ld, dr, W]
if 'preview' in ARG:
    ws = []
    for l in (FA, RA):
        for s in (1, -1): x = dup(W, 'w', matrix=(Matrix.Rotation(pi, 4, 'Z') if s < 0 else Matrix.Identity(4))); x.data.transform(Matrix.Translation(P(l, s * TW, WR))); ws.append(x)
    W.hide_render = True
    views = {'rear': ((-6.2, 2.6, 1.7), (-.4, 0, 1.0), 50), 'front': ((5.6, 3.6, 1.5), (.3, 0, .95), 50), 'side': ((.0, 8.2, 1.3), (0, 0, 1.0), 50), 'close': ((3.6, 2.0, 1.45), (1.7, .3, .95), 45)}
    for k in os.environ.get('VIEWS', 'rear,front').split(','): preview(f'{OUT}/truck-{k}.png', *views[k], sun=(2.2, 22) if k in ('front', 'close') else (-.7, 22) if k == 'rear' else (1.3, 24), samples=24, size=(1120, 630))
    for w in ws: kill(w)
    W.hide_render = False
if 'export' in ARG:
    bake_ao([body, det, ld, dr], .55, 32); bake_ao([W], .12, 32, ground=False)
    export(os.path.join(OUT, 'truck.glb'), allp)
