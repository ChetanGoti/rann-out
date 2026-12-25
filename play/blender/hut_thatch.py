# Real straw, laid stalk by stalk in five overlapping rows and photographed from straight above: colour with
# its own shade, and slope. hut_tex.py puts the two pictures into the hut atlas. Run: Blender -b -P hut_thatch.py -- go
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lib import *
OUT = os.path.join(HERE, 'build', 'parts'); os.makedirs(OUT, exist_ok=True); reset()
W, HH, PX, PY = 4.0, .875, 2048, 448; r = np.random.default_rng(11)
PAL = np.array([(.70, .57, .37), (.62, .49, .31), (.74, .64, .46), (.52, .40, .25), (.40, .30, .19), (.66, .59, .47), (.30, .22, .14), (.58, .52, .42)]); PP = np.array([.22, .20, .14, .15, .09, .10, .04, .06])
def straws(x, y1, z1, ln, tilt, lean, rad, col, bend):
    """y1 is the free (lower) end; each stalk runs up the slope from there and sinks under the row above."""
    n = len(x); seg = 4; t = np.linspace(0, 1, seg + 1)[None]; dx, dy = np.sin(lean), np.cos(lean); cx = x[:, None] + dx[:, None] * ln[:, None] * t + bend[:, None] * np.sin(t * pi) * dy[:, None]; cy = y1[:, None] + dy[:, None] * ln[:, None] * t - bend[:, None] * np.sin(t * pi) * dx[:, None]
    cz = z1[:, None] - tilt[:, None] * ln[:, None] * t; a = np.arange(5) / 5 * 2 * pi; rr = rad[:, None] * (1 - .35 * (1 - t)); vx = cx[:, :, None] + (np.cos(a)[None, None] * dy[:, None, None]) * rr[:, :, None]; vy = cy[:, :, None] - (np.cos(a)[None, None] * dx[:, None, None]) * rr[:, :, None]; vz = cz[:, :, None] + np.sin(a)[None, None] * rr[:, :, None]
    v = np.stack([vx, vy, vz], -1).reshape(-1, 3); i = np.arange(n)[:, None, None] * (seg + 1) * 5 + np.arange(seg)[None, :, None] * 5; k = np.arange(5)[None, None]; k2 = (k + 1) % 5; f = np.stack([i + k, i + k2, i + 5 + k2, i + 5 + k], -1).reshape(-1, 4)
    c = np.repeat(col, (seg + 1) * 5, 0) * (.82 + .3 * np.tile(np.repeat(t[0], 5), n))[:, None]; return v, f, c
Vs, Fs, Cs, n0 = [], [], [], 0
def add(*q):
    global n0
    v, f, c = straws(*q); Vs.append(v); Fs.append(f + n0); Cs.append(c); n0 += len(v)
rows = 6
for q in range(-1, rows):  # bottom row first; each row up the slope lies over the one below it
    yb = q * .175 - .03; z = .02 + 0 * q
    for lay, n in ((0, 2300), (1, 2300), (2, 1500)):
        clump = lambda x: .022 * np.sin(x * 2 * pi / W * 9 + q * 2.1) + .016 * np.sin(x * 2 * pi / W * 31 + q) + .010 * np.sin(x * 2 * pi / W * 83 + q * 5)
        x = r.random(n) * W; ln = r.uniform(.24, .40, n); y1 = yb + clump(x) + r.normal(0, .016, n) - (r.random(n) < .05) * r.uniform(0, .06, n); tuft = np.sin(x * 2 * pi / W * 11 + q) * .03; wild = r.random(n) < .012
        lean = r.normal(0, .055, n) + tuft + wild * r.normal(0, .5, n); pick = r.choice(len(PAL), n, p=PP); col = PAL[pick] * r.uniform(.78, 1.16, n)[:, None] * (.62 + .19 * lay)
        z1 = z + .012 * lay + r.uniform(0, .012, n) + .020 + wild * .012; rad = r.uniform(.0016, .0034, n); args = (y1, z1, ln, r.uniform(.05, .11, n), lean, rad, col, r.normal(0, .006, n)); add(x, *args); near = (x < .4) | (x > W - .4); sh = np.where(x < .4, W, -W); add((x + sh)[near], *[a[near] for a in args])
v, f, c = np.concatenate(Vs), np.concatenate(Fs), np.concatenate(Cs); me = bpy.data.meshes.new('straw'); me.vertices.add(len(v)); me.vertices.foreach_set('co', v.astype(np.float32).ravel()); me.loops.add(len(f) * 4); me.loops.foreach_set('vertex_index', f.astype(np.int32).ravel()); me.polygons.add(len(f)); me.polygons.foreach_set('loop_start', np.arange(len(f), dtype=np.int32) * 4); me.update(calc_edges=True)
at = me.color_attributes.new('C', 'FLOAT_COLOR', 'POINT'); at.data.foreach_set('color', np.concatenate([np.clip(c, 0, 1), np.ones((len(c), 1))], 1).astype(np.float32).ravel()); me.polygons.foreach_set('use_smooth', [True] * len(f)); o = bpy.data.objects.new('straw', me); sc = bpy.context.scene; sc.collection.objects.link(o)
bed = obj('bed', [(-1, -1, -.05), (W + 1, -1, -.05), (W + 1, 2, -.05), (-1, 2, -.05)], [(0, 1, 2, 3)]); m = bpy.data.materials.new('m'); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear(); N = nt.nodes.new; L = nt.links.new
out, em, ca, ao, mul, geo, ma, ad = N('ShaderNodeOutputMaterial'), N('ShaderNodeEmission'), N('ShaderNodeAttribute'), N('ShaderNodeAmbientOcclusion'), N('ShaderNodeVectorMath'), N('ShaderNodeNewGeometry'), N('ShaderNodeVectorMath'), N('ShaderNodeVectorMath')
ca.attribute_name = 'C'; ao.samples = 32; ao.inputs['Distance'].default_value = .05; mul.operation = 'MULTIPLY'; L(ca.outputs['Color'], mul.inputs[0]); pw = N('ShaderNodeMath'); pw.operation = 'POWER'; pw.inputs[1].default_value = .85; L(ao.outputs['AO'], pw.inputs[0]); L(pw.outputs[0], mul.inputs[1]); ma.operation = 'MULTIPLY'; ma.inputs[1].default_value = (.5, .5, .5); ad.operation = 'ADD'; ad.inputs[1].default_value = (.5, .5, .5); L(geo.outputs['Normal'], ma.inputs[0]); L(ma.outputs[0], ad.inputs[0]); L(em.outputs[0], out.inputs[0])
me.materials.append(m); b2 = bpy.data.materials.new('b'); b2.use_nodes = True; b2.node_tree.nodes.clear(); bo, be = b2.node_tree.nodes.new('ShaderNodeOutputMaterial'), b2.node_tree.nodes.new('ShaderNodeEmission'); b2.node_tree.links.new(be.outputs[0], bo.inputs[0]); bed.data.materials.append(b2)
use_cycles(48); sc.cycles.use_denoising = False; sc.view_settings.view_transform = 'Raw'; sc.render.resolution_x, sc.render.resolution_y = PX, PY; cam = bpy.data.cameras.new('c'); cam.type = 'ORTHO'; cam.ortho_scale = W; cam.sensor_fit = 'HORIZONTAL'; co = bpy.data.objects.new('c', cam); co.location = (W / 2, HH / 2, 3); sc.collection.objects.link(co); sc.camera = co; sc.render.image_settings.file_format = 'PNG'; sc.render.image_settings.color_depth = '16'; sc.render.filter_size = 1.2
for name, src, bg in (('thatch_c', mul, (.08, .055, .035, 1)), ('thatch_n', ad, (.5, .5, 1, 1))):
    L(src.outputs[0], em.inputs['Color']); be.inputs['Color'].default_value = bg; sc.render.filepath = os.path.join(OUT, name + '.png'); bpy.ops.render.render(write_still=True); print('saved', name, len(f))
