// The magnet: a circle of light where someone is waiting. It pulls you in, then parks the truck neatly beside them.
'use strict';
const SNAP = (() => {
  const { wrap, clamp } = FLEET, H = Math.hypot; let ring, wall, job = null, off = 0, away = 0;
  function init() {
    const u = { uTime: GFX.U.uTime, uK: { value: 0 } }, mat = (vs, fs) => new THREE.ShaderMaterial({ transparent: true, depthWrite: false, fog: false, side: THREE.DoubleSide, uniforms: u, vertexShader: vs, fragmentShader: 'uniform float uTime, uK; varying vec2 v;' + fs });
    ring = new THREE.Mesh(new THREE.PlaneGeometry(2.4, 2.4).rotateX(-Math.PI / 2), mat('varying vec2 v; void main(){ v = position.xz; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0); }', `void main(){ float r = length(v), a = atan(v.x, v.y) / 6.28318; float line = smoothstep(0.045, 0.0, abs(r - 0.97)) + 0.55 * smoothstep(0.018, 0.0, abs(r - 0.86));
      float saw = abs(fract(a * 24.0 + uTime * 0.12) - 0.5) * 2.0, teeth = smoothstep(0.03, 0.0, abs(r - 0.915 + saw * 0.035)); float run = smoothstep(0.10, 0.0, abs(r - (1.0 - fract(uTime * 0.55)) * 0.9)) * 0.35 * r; float band = smoothstep(0.115, 0.095, abs(r - 0.90)), dia = step(abs(fract(a * 24.0 + uTime * 0.12) - 0.5) * 2.0 + abs(r - 0.90) * 16.0, 0.72); vec3 c = mix(vec3(0.42, 0.012, 0.012), vec3(1.25, 1.02, 0.74), max(dia, clamp(line, 0.0, 1.0))); float in1 = run * 1.6 * step(r, 0.8); c = mix(c, vec3(1.3, 0.75, 0.34), clamp(in1, 0.0, 1.0) * (1.0 - band)); gl_FragColor = vec4(c, clamp(max(max(band * 0.92, line), in1 * 0.8) + 0.10 * step(r, 0.8), 0.0, 1.0) * step(r, 1.15) * uK); }`));
    wall = new THREE.Mesh(new THREE.CylinderGeometry(.97, .97, 1, 48, 1, true).translate(0, .5, 0), mat('varying vec2 v; void main(){ v = uv; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0); }', 'void main(){ float g = pow(max(1.0 - v.y, 0.0), 1.8) * (0.6 + 0.4 * sin(v.x * 150.8 + uTime * 1.6)) * uK * 0.62; gl_FragColor = vec4(mix(vec3(0.75, 0.10, 0.05), vec3(1.5, 0.85, 0.36), v.y), g); }'));
    for (const m of [ring, wall]) { m.renderOrder = 4; m.visible = false; m.frustumCulled = false; GFX.scene.add(m); GFX.mirror.hide.push(m); } ring.u = u;
  }
  /** Show the circle at p = [x, z] with radius r, or hide it with null. */
  function mark(p, r, dt) { const k = ring.u.uK, to = p ? 1 : 0; k.value += (to - k.value) * Math.min(1, dt * 5); ring.visible = wall.visible = k.value > .02; if (!p) return; const y = LAND.y(p[0], p[1]) + .07; ring.position.set(p[0], y, p[1]); ring.scale.set(r, 1, r); wall.position.set(p[0], y - .05, p[1]); wall.scale.set(r, 1.5, r); }
  /** The place beside somebody's truck (or stall) that is easiest to reach from where you are. */
  function beside(T, r, gap = 4.7) { let best = null; for (const s of [1, -1]) for (const t of [0, Math.PI]) { const x = r.x + Math.cos(r.yaw) * s * gap, z = r.z - Math.sin(r.yaw) * s * gap, yaw = r.yaw + t, c = H(x - T.x, z - T.z) + Math.abs(wrap(yaw - T.yaw)) * 4 + (PLACES.solids.some(q => !q.brush && H(q.x - x, q.z - z) < q.r + 2.2) ? 40 : 0); if (!best || c < best.c) best = { x, z, yaw, c }; } return best; }
  /** The way to p, or, when a house stands in between, the way past its nearer corner. */
  function around(T, p, d, gap = 2.4) {
    const ux = (p[0] - T.x) / (d || 1), uz = (p[1] - T.z) / (d || 1); let hit = null, first = d; for (const s of PLACES.solids) { if (s.brush || H(s.x - p[0], s.z - p[1]) > 18) continue; const dx = s.x - T.x, dz = s.z - T.z, f = dx * ux + dz * uz, l = dx * uz - dz * ux; if (f > -2 && f < first && Math.abs(l) < s.r + gap) { first = f; hit = [s, l]; } }
    if (!hit) return p; const [s] = hit; let best = null; for (const q of [1, -1]) { let x = 0, z = 0, k = 0; for (const o of PLACES.solids) { if (o.brush || H(o.x - s.x, o.z - s.z) > 9) continue; const e = (o.x - T.x) * uz - (o.z - T.z) * ux + q * (o.r + 4.2); if (!k || e * q > k * q) { k = e; x = o.x + q * uz * (o.r + 4.2); z = o.z - q * ux * (o.r + 4.2); } } if (!best || Math.abs(k) < Math.abs(best[2])) best = [x, z, k]; } return best;
  }
  /** Bend the way you drive towards p and slow you down in time. Steer away hard and it lets go. Returns how strongly it pulls, 0..1. */
  function pull(dt, T, inp, p, stop) {
    off = Math.max(0, off - dt); const d = H(p[0] - T.x, p[1] - T.z), g = d < tune.snap_pull * 1.3 ? around(T, p, d) : p, a = wrap(Math.atan2(g[0] - T.x, g[1] - T.z) - T.yaw); if (d > tune.snap_pull || Math.abs(a) > .75 || T.speed < 5 || off > 0 || (T.vf || 0) < 0) { away = 0; return 0; }
    away = Math.abs(inp.steer) > .6 && inp.steer * a > .12 ? away + dt : 0; if (away > .4 || inp.slide) { off = 2; away = 0; return 0; } // a is positive to the left, steer is positive to the right
    const k = Math.min(1, (1 - d / tune.snap_pull) * 1.7), w = clamp(a * 3.2, -1, 1) * k * tune.snap_turn * dt, c = Math.cos(w), s = Math.sin(w), vx = T.vx; T.yaw += w; T.vx = vx * c + T.vz * s; T.vz = T.vz * c - vx * s;
    if (stop) { const top = Math.sqrt(2 * tune.snap_brake * Math.max(0, d - 4)) + 6, sp = T.speed; if (sp > top) { const q = Math.max(top / sp, 1 - dt * 3.4); T.vx *= q; T.vz *= q; } } return k;
  }
  /** Beside a moving friend: ease to their speed and line, unless you steer away. */
  function hold(dt, T, inp, r) { if (!inp || inp.gas < 0 || T.air) return; const free = Math.abs(inp.steer) > .85 ? .25 : 1, sp = T.speed, k = 1 + clamp((r.v + .6 - sp) / Math.max(4, sp), -.5, .5) * Math.min(1, dt * 2.2 * free), a = clamp(wrap(r.yaw - T.yaw), -.7, .7); if (Math.abs(a) > .69) return; const w = a * dt * 1.5 * free, c = Math.cos(w), s = Math.sin(w), vx = T.vx * k, vz = T.vz * k; T.yaw += w; T.vx = vx * c + vz * s; T.vz = vz * c - vx * s; }
  /** Take the wheel and slide the truck to rest at { x, z, yaw }, then call done(). */
  function park(T, to, done) {
    const v = T.speed, L = Math.max(1.2, H(to.x - T.x, to.z - T.z)), h = v > 2 ? Math.atan2(T.vx, T.vz) : T.yaw, a = [T.x, T.z, Math.sin(h) * L * 1.1, Math.cos(h) * L * 1.1, to.x, to.z, Math.sin(to.yaw) * L * .7, Math.cos(to.yaw) * L * .7]; let len = 0, px = T.x, pz = T.z; for (let i = 1; i <= 14; i++) { const [x, z] = curve(a, i / 14); len += H(x - px, z - pz); px = x; pz = z; }
    job = { a, y0: T.yaw, dy: wrap(to.yaw - T.yaw), t: 0, dur: clamp(2 * len / Math.max(7, v), .75, 2.3), done, to }; SND.play('snap'); events.push('snap');
  }
  function curve(a, u) { const u2 = u * u, u3 = u2 * u, h0 = 2 * u3 - 3 * u2 + 1, h1 = u3 - 2 * u2 + u, h2 = -2 * u3 + 3 * u2, h3 = u3 - u2; return [h0 * a[0] + h1 * a[2] + h2 * a[4] + h3 * a[6], h0 * a[1] + h1 * a[3] + h2 * a[5] + h3 * a[7]]; }
  function step(dt, T) { const j = job; j.t += dt; const q = Math.min(1, j.t / j.dur), u = 1 - (1 - q) * (1 - q), [x, z] = curve(j.a, u), e = Math.max(0, (q - .1) / .9), k = e * e * (3 - 2 * e); T.guide(dt, x, z, j.y0 + j.dy * k); if (q >= 1) { T.vx = T.vz = 0; T.w = 0; job = null; if (j.done) j.done(); } }
  return { init, mark, beside, clear: (T, p) => around(T, p, H(p[0] - T.x, p[1] - T.z), 1.1) === p, pull, park, hold, step, get on() { return !!job; }, get free() { return off > 0; }, stop() { job = null; }, rest(t = 3) { off = t; } };
})();
