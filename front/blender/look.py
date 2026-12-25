# Develop one rendered picture: air by distance, glow, film curve. python (Blender's own) look.py in.exr out.png exposure haze
import OpenImageIO as oi, numpy as np, sys
def read(p):
    f = oi.ImageInput.open(p); c = z = None; i = 0
    while f.seek_subimage(i, 0):
        s = f.spec(); n = list(s.channelnames); a = np.asarray(f.read_image(i, 0, 0, s.nchannels, 'float')).reshape(s.height, s.width, s.nchannels); i += 1; low = [x.lower() for x in n]
        name = (s.getattribute('oiio:subimagename') or '').lower()
        for k, x in enumerate(low):
            if 'depth' in x or 'depth' in name: z = a[..., k].copy()
        if c is None and ('combined' in name or any('combined' in x for x in low) or {'r', 'g', 'b'} <= set(low)): c = np.stack([a[..., next(k for k, x in enumerate(low) if x.split('.')[-1] == q and 'depth' not in x)] for q in 'rgb'], -1)
    f.close(); return c, z
def whole(p):  # False when part of the picture is missing (the machine ran out of graphics memory)
    c, z = read(p); m = c.max(-1); h, w = m.shape[0] // 40 * 40, m.shape[1] // 40 * 40; b = m[:h, :w].reshape(h // 40, 40, w // 40, 40).max((1, 3)); bad = float((b < 1e-4).mean()); return np.isfinite(c).all() and bad < .004
def blur(a, s):  # true soft blur: three box passes each way, no hard edge
    r = max(1, int(s / 2)); o = a.astype(np.float64)
    for ax in (0, 1):
        for _ in range(3):
            p = np.pad(o, [(r + 1, r) if q == ax else (0, 0) for q in range(3)], 'edge'); c = np.cumsum(p, ax); n = o.shape[ax]; o = (np.take(c, np.arange(n) + 2 * r + 1, ax) - np.take(c, np.arange(n), ax)) / (2 * r + 1)
    return o
def small(a, k): h, w = a.shape[0] // k * k, a.shape[1] // k * k; return a[:h, :w].reshape(h // k, k, w // k, k, 3).mean((1, 3))
def grow(a, h, w):
    b = oi.ImageBuf(oi.ImageSpec(a.shape[1], a.shape[0], 3, 'float')); b.set_pixels(oi.ROI(), a.astype(np.float32)); return np.asarray(oi.ImageBufAlgo.resize(b, roi=oi.ROI(0, w, 0, h, 0, 1, 0, 3)).get_pixels()).reshape(h, w, 3)
def agx(x):  # soft film curve with a gentle fall-off in the brights
    M = np.array([[.842479, .0784336, .0792237], [.0423283, .878469, .0791661], [.0423757, .0784336, .879142]]); I = np.array([[1.19688, -.0980209, -.0990297], [-.0528969, 1.15190, -.0989612], [-.0529716, -.0980435, 1.15107]])
    v = np.clip((np.log2(np.maximum(x @ M.T, 1e-10)) + 12.47393) / 16.5, 0, 1); v2 = v * v; v4 = v2 * v2; c = 15.5 * v4 * v2 - 40.14 * v4 * v + 31.96 * v4 - 6.868 * v2 * v + .4298 * v2 + .1191 * v - .00232
    l = (c @ np.array([.2126, .7152, .0722]))[..., None]; c = np.maximum(l + (np.maximum(c, 0) ** 1.12 - l) * 1.28, 0); return np.clip(c @ I.T, 0, 1)
def grade(o, punch=1., sat=1.):  # deep blacks, rich colour, crisp edges. o is the film picture, 0..1
    H, W = o.shape[:2]; u = W / 1920; Y = o @ np.array([.2126, .7152, .0722]); L3 = lambda q: np.repeat(q[..., None], 3, 2)
    wide = blur(L3(Y), 34 * u)[..., 0]; near = blur(L3(Y), 2.2 * u)[..., 0]; mask = 1 - np.abs(2 * Y - 1) ** 3   # local contrast lives in the middle tones
    n = Y + .30 * punch * mask * np.clip(Y - wide, -.25, .25) + .55 * np.clip(Y - near, -.07, .07)
    n = np.clip((n - .045 * punch) / (1 - .045 * punch), 0, 1); k = .55 * punch; n = n * (1 - k) + k * (n * n * (3 - 2 * n))        # black point, then a soft S
    o = o * (n / np.maximum(Y, 1e-4))[..., None]; l = L3(n); d = o - l; c = np.abs(d).max(-1, keepdims=True); o = l + d * (1 + .34 * sat * np.exp(-3.2 * c)); over = np.maximum(o.max(-1, keepdims=True) - 1, 0); return np.clip(o - over * .6, 0, 1)
def develop(src, dst, ev=0., haze=1 / 14000., glow=.03, hz=None, punch=1., sat=1.):
    a, z = read(src); H, W = z.shape; far = z > 25000
    if haze:  # single dots where the depth went wrong in thin dust would show as speckles: take the middle value of the ones around
        b_ = oi.ImageBuf(oi.ImageSpec(W, H, 1, 'float')); b_.set_pixels(oi.ROI(), np.minimum(z, 3e4).astype(np.float32)[..., None]); z = np.asarray(oi.ImageBufAlgo.median_filter(b_, 7, 7).get_pixels()).reshape(H, W); far = z > 25000
    if haze:  # the air takes the colour of the sky just above the horizon in the same column
        rows = np.where(far.mean(1) > .12)[0]
        if len(rows):
            r = max(2, int(rows.max() - .012 * H)); ok = far[max(0, r - 6):r].all(0); x_ = np.arange(W); hor = a[max(0, r - 6):r].mean(0) if ok.any() else a[2]; hor = np.stack([np.interp(x_, x_[ok], hor[ok, c]) for c in range(3)], 1) if ok.any() else hor; hor = np.minimum(hor, np.median(hor, 0) * 3); n_ = W // 8 * 2 + 1; k = np.hanning(n_); k /= k.sum(); hor = np.stack([np.convolve(np.pad(hor[:, c], n_ // 2, 'edge'), k, 'valid') for c in range(3)], 1); z = np.where((np.arange(H)[:, None] <= rows.max() + 1) & (z > 3000), 0, z); t = (1 - np.exp(-(np.where(far, 0, z) * haze) ** 1.1))[..., None]; a = a * (1 - t) + hor[None] * t
    a = np.maximum(a, 0) * 2. ** ev; s = small(np.minimum(a, 24), 4); u = W / 1280; g = blur(s, 4 * u) * .5 + blur(s, 18 * u) * .3 + blur(s, 60 * u) * .2; a = a * (1 - glow) + grow(g, H, W) * glow
    y, x = np.mgrid[0:H, 0:W]; r = ((x / W - .5) ** 2 + (y / H - .5) ** 2 * .6); a *= (1 - .30 * r)[..., None]; o = grade(agx(a), punch, sat); rng = np.random.default_rng(1); o = np.clip(o + rng.normal(0, .003, (H, W, 1)), 0, 1); b = oi.ImageBuf(oi.ImageSpec(W, H, 3, 'uint8')); b.set_pixels(oi.ROI(), o.astype(np.float32)); b.write(dst); print('LOOK', dst, 'mean', a.mean().round(3))
if __name__ == '__main__': v = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:]; develop(v[0], v[1], float(v[2]), float(v[3]) if len(v) > 3 else 1 / 5200.)
