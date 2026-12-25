// The jumps of the free run: planks on a bank of salt, always a few somewhere ahead. This file knows their shape, so wheels,
// dust and camera all stand on them, from whichever side you come. The model is blender/ramp.py, with the same numbers.
'use strict';
const RAMPS = (() => {
  const UP = 10, HIGH = 2.3, HALF = 3.6, SIDE = 2.6, DOWN = 5, H = Math.hypot, S = LAND.smooth, list = [], flat = LAND.y; let on = false, meshes = [], wait = 0, turn = 0;
  const prof = f => f <= 0 ? HIGH * Math.pow(Math.max(0, (f + UP) / UP), 1.18) : HIGH * (1 - S(0, DOWN, f));
  /** Where a point is on this ramp: [along, across]. */
  const rel = (r, x, z) => { const dx = x - r.x, dz = z - r.z; return [dx * r.s + dz * r.c, dx * r.c - dz * r.s]; };
  /** How high the boards or the bank stand at x, z above sea level, or 0. */
  function at(x, z) { for (const r of list) { if (Math.abs(x - r.x) > 14 * r.k || Math.abs(z - r.z) > 14 * r.k) continue; const [F, W] = rel(r, x, z), f = F / r.k, w = W / r.k; if (f <= -UP || f >= DOWN || Math.abs(w) >= HALF + SIDE) continue; return r.y + r.k * prof(f) * (1 - S(HALF + .15, HALF + SIDE, Math.abs(w))); } return 0; }
  LAND.y = (x, z) => on ? Math.max(flat(x, z), at(x, z)) : flat(x, z);
  /** The ramp close by, or false. Its k is its size: 1, or tune.ramp_big for the big ones. */
  const near = (x, z, d = 17) => on && (list.find(r => Math.abs(x - r.x) < d * r.k && Math.abs(z - r.z) < d * r.k) || false);
  /** The ground under a long body: its height, how far it tips and how far it leans. */
  function under(x, z, yaw) { const s = Math.sin(yaw), c = Math.cos(yaw), a = LAND.y(x + s * 1.55, z + c * 1.55), b = LAND.y(x - s * 1.55, z - c * 1.55), l = LAND.y(x + c * .8, z - s * .8), r = LAND.y(x - c * .8, z + s * .8); return { y: (a + b) / 2, tip: -Math.atan2(a - b, 3.1), lean: Math.max(-.4, Math.min(.4, Math.atan2(l - r, 1.6))) }; }
  function init() { const n = GFX.Q.phone ? 7 : tune.ramp_count; for (let i = 0; i < n; i++) list.push({ x: 1e5 + i * 200, z: 1e5, yaw: 0, s: 0, c: 1, y: 0, k: 1 }); meshes = THINGS.instanced('ramp', list.map(r => THINGS.M4(r.x, 0, r.z))); for (const m of meshes) { m.frustumCulled = false; m.visible = false; } }
  function put(i, x, z, yaw, k = i % 4 === 1 ? tune.ramp_big : 1) { const r = list[i]; Object.assign(r, { k, x, z, yaw, s: Math.sin(yaw), c: Math.cos(yaw), y: flat(x, z) - .02, used: 0 }); const m = THINGS.M4(x, r.y, z, yaw, k); for (const q of meshes) { q.setMatrixAt(i, m); q.instanceMatrix.needsUpdate = true; } }
  /** Dry ground, nothing solid beside it, and nothing hard where a flying truck comes down. */
  function fits(x, z, yaw, i) {
    if (flat(x, z) < .03 || (Math.abs(x) < 20 && z < 780) || H(x - PLACES.P.ring[0], z - PLACES.P.ring[1]) < 85 || H(x - PLACES.P.village[0], z - PLACES.P.village[1]) < 230) return false; const s = Math.sin(yaw), c = Math.cos(yaw); if (list.some((r, k) => k !== i && H(r.x - x, r.z - z) < 58)) return false;
    return !PLACES.solids.some(o => { const dx = o.x - x, dz = o.z - z, f = dx * s + dz * c, w = Math.abs(dx * c - dz * s); return (H(dx, dz) < 17 && !o.brush) || (!o.brush && !o.soft && f > -30 && f < 170 && w < 9 + o.r); });
  }
  /** A new place ahead for ramp i. Every third time two stand side by side, so a friend can fly with you. */
  function move(i, T, yaw, d, l) { for (let k = 0; k < 14; k++) { const D = d + rng() * 190, side = l !== undefined ? l + (rng() - .5) * k * 6 : (rng() < .45 ? (rng() - .5) * 26 : (rng() - .5) * 130), a = yaw + (rng() - .5) * .34, x = T.x + Math.sin(yaw) * D + Math.cos(yaw) * side, z = T.z + Math.cos(yaw) * D - Math.sin(yaw) * side; if (fits(x, z, a, i)) { put(i, x, z, a); return true; } } return false; }
  function start(T, yaw) { on = true; wait = 0; turn = 0; for (let i = 0; i < list.length; i++) put(i, 1e5 + i * 200, 1e5, 0); for (const m of meshes) m.visible = true; for (let k = 0; k < 30 && !fits(...first(T, yaw, k), 0); k++) turn = k + 1; put(0, ...first(T, yaw, turn)); turn = 0; for (let i = 1; i < list.length; i++) move(i, T, yaw, 60 + i * 62); }
  const first = (T, yaw, k) => { const d = 215 + k * 9, l = (k % 3 - 1) * 5; return [T.x + Math.sin(yaw) * d + Math.cos(yaw) * l, T.z + Math.cos(yaw) * d - Math.sin(yaw) * l, yaw]; };
  function step(dt, T, yaw) {
    if (!on || (wait -= dt) > 0) return; wait = .25; const s = Math.sin(yaw), c = Math.cos(yaw), i = turn = (turn + 1) % list.length, r = list[i], dx = r.x - T.x, dz = r.z - T.z, f = dx * s + dz * c; if (f > -70 && H(dx, dz) < 560) return;
    const twin = i % 3 === 2 && list[i - 1]; if (twin && (twin.x - T.x) * s + (twin.z - T.z) * c > 150) { const k = rng() < .5 ? 1 : -1, far = 5.8 * (1 + twin.k), x = twin.x + twin.c * far * k, z = twin.z - twin.s * far * k; if (flat(x, z) > .03 && !PLACES.solids.some(o => !o.brush && H(o.x - x, o.z - z) < 17)) { put(i, x, z, twin.yaw); return; } } move(i, T, yaw, 270);
  }
  function stop() { on = false; for (const m of meshes) m.visible = false; }
  /** A friend heading for a jump lines up with it. Returns where to steer, or null. */
  function lure(r) { for (const q of list) { const [f, w] = rel(q, r.x, r.z); if (f < -72 || f > 3 || Math.abs(w) > 9.5 || Math.cos(q.yaw - r.yaw) < .82) continue; const g = f + 13; return [q.x + q.s * g, q.z + q.c * g]; } return null; }
  return { init, start, step, stop, at, near, under, lure, list, get on() { return on; } };
})();
