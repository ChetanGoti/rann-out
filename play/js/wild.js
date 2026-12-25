// Animals of the free run: a caravan, wild asses that gallop along with the gang, flamingos in the shallows and in the sky, owls at night.
// The same few are used again and again: when they are far behind, they turn up somewhere ahead, well to the side of your line.
'use strict';
const WILD = (() => {
  const H = Math.hypot, FAR = 1e5, camels = [], herds = [], flocks = [], owls = []; let on = false, turn = 0, wait = 0, room = 0; const groups = [];
  const birds = g => THINGS.flock.b.filter(b => b.wild === g);
  /** Made once while the game loads, with the dice put back afterwards, so the story's desert stays as it was. */
  function init() {
    const keep = seed, few = GFX.Q.phone; for (let i = 0; i < (few ? 4 : 9); i++) camels.push(THINGS.camel([[FAR + i * 9, FAR]], { dressed: i < 5, size: i === 4 ? .72 : .94 + rng() * .14, pace: 1.15 })); for (let i = 0; i < 2; i++) { const h = LIFE.herd([[FAR, FAR + i * 300], [FAR + 50, FAR + i * 300]], few ? 4 : 7, { shy: 0 }); h.calm = true; herds.push(h); } for (let i = 0; i < 2; i++) { LIFE.owl(FAR, FAR + 900 + i * 90, 34); owls.push(LIFE.owls[LIFE.owls.length - 1]); } for (let g = 1; g <= 3; g++) flocks.push(birds(g));
    const cara = camels.slice(0, few ? 3 : 5), loose = camels.slice(few ? 3 : 5);
    groups.push({ at: () => cara[0], put: caravan(cara) }, { at: () => loose[0], put: graze(loose) }, { at: () => flocks[0][0], put: wade(flocks[0]), bird: flocks[0] }, { at: () => flocks[1][0], put: wade(flocks[1]), bird: flocks[1] }, { at: () => flocks[2][0], put: skein(flocks[2]), sky: 1 }, ...herds.map((h, i) => ({ at: () => h, put: gallop(h, i ? 1 : -1), reach: 230 })), { at: () => ({ x: owls[0].cx, z: owls[0].cz }), put: (x, z) => owls.forEach((o, i) => Object.assign(o, { cx: x + i * 40, cz: z + i * 25, up: 0 })) }); seed = keep;
  }
  const sit = (c, x, z, yaw, path) => Object.assign(c, { x, z, yaw, path, seg: 0, run: null, wait: 0, k: path.length > 1 ? 1 : 0, down: 0 });
  const caravan = L => (x, z, yaw) => { const a = yaw + (rng() < .5 ? 1 : -1) * (.5 + rng() * .5), s = Math.sin(a), c = Math.cos(a); L.forEach((k, i) => sit(k, x - s * i * 5.4 + c * (rng() - .5), z - c * i * 5.4 - s * (rng() - .5), a, [[x, z], [x + s * 900, z + c * 900]])); };
  const graze = L => (x, z) => L.forEach((k, i) => { const a = i * 1.7 + rng(), X = x + Math.sin(a) * 9, Z = z + Math.cos(a) * 9; sit(k, X, Z, rng() * 6.28, [[X, Z], [X + (rng() - .5) * 30, Z + (rng() - .5) * 30], [x, z]]); });
  const wade = L => (x, z) => { for (const b of L) { const a = rng() * 6.283, r = Math.sqrt(rng()) * 17, X = x + Math.cos(a) * r, Z = z + Math.sin(a) * r; Object.assign(b, { x: X, z: Z, x0: X, z0: Z, y: 0, up: 0, v: 0, dry: LAND.height(X, Z) > 0 }); } };
  /** A long V high over the salt, crossing in front of you. */
  const skein = L => (x, z, yaw, side) => { const a = yaw - side * (.7 + rng() * .5), s = Math.sin(a), c = Math.cos(a); L.forEach((b, i) => { const k = Math.ceil(i / 2), l = (i % 2 ? 1 : -1) * k * 1.9, X = x - s * k * 1.7 + c * l, Z = z - c * k * 1.7 - s * l; Object.assign(b, { x: X, z: Z, x0: X, z0: Z, y: 11 + Math.sin(i) * .4, up: 5, v: 13, yaw: a, vee: 1, dry: 1 }); }); };
  const gallop = (h, side) => (x, z, yaw) => { h.side = side; h.calm = false; h.always = true; h.x = x; h.z = z; h.yaw = yaw; h.v = 14; h.seg = 0; h.path = [[x, z], [x + Math.sin(yaw) * 300, z + Math.cos(yaw) * 300]]; h.m.forEach((m, i) => { m.x = x + (rng() - .5) * 12; m.z = z + (rng() - .5) * 12 - i; m.yaw = yaw; m.k = 1; m.swerve = 0; }); };
  /** A good place ahead: flat, open, off your line. Birds look for the wettest one. */
  function place(q, i, T, yaw, near) {
    let best = null, low = 1e9; for (let k = 0; k < 16; k++) { const side = q.at().side || (rng() < .5 ? 1 : -1), d = near ? 90 + i * 34 + rng() * 60 : q.reach ? 120 + rng() * 60 : 330 + rng() * 120, l = side * (tune.wild_side + (q.reach ? 4 : rng() * 46) + room), x = T.x + Math.sin(yaw) * d + Math.cos(yaw) * l, z = T.z + Math.cos(yaw) * d - Math.sin(yaw) * l, h = LAND.height(x, z);
      if (!q.sky && (PLACES.solids.some(o => H(o.x - x, o.z - z) < o.r + 13) || RAMPS.near(x, z, 30) || (Math.abs(x) < 24 && z < 780))) continue; const v = q.bird ? h : q.sky ? 0 : h < .02 ? 5 + rng() : rng(); if (v < low) { low = v; best = [x, z, yaw, side]; } if (!q.bird && v < 5) break; }
    if (best) q.put(...best); return !!best;
  }
  function start(T, yaw) { on = true; room = 0; wait = 0; groups.forEach((q, i) => place(q, i, T, yaw, true)); }
  /** One step. keepOff: extra metres away from you, for when the music is loud. */
  function step(dt, T, yaw, pack, keepOff = 0) {
    if (!on) return; room = keepOff; const s = Math.sin(yaw), c = Math.cos(yaw);
    for (const h of herds) { const l = (tune.wild_side + 4 + room) * h.side; h.pace = Math.max(11, Math.min(20.5, T.speed * .9)); h.path[1] = [T.x + s * 240 + c * l, T.z + c * 240 - s * l]; h.seg = 0; }
    for (const h of herds) for (const m of h.m) { const dx = m.x - T.x, dz = m.z - T.z, d = H(dx, dz); if (d > 34 || T.speed < 6) continue; const vx = T.vx / T.speed, vz = T.vz / T.speed, f = dx * vx + dz * vz, l = dx * vz - dz * vx; if (f < -3 || Math.abs(l) > 7) continue; const p = (l < 0 ? -1 : 1) * tune.wild_dodge * dt * (1 - Math.abs(l) / 9); m.x += vz * p; m.z -= vx * p; } // they see you coming and jump aside; drive straight at them and it still ends badly
    for (const b of flocks[2]) if (b.up) b.up = 5; for (const g of [0, 1]) { const f = flocks[g], b0 = f[0]; if (b0 && !b0.up && H(b0.x - T.x, b0.z - T.z) < 170) for (const r of pack) { if (r.off || H(r.x - b0.x, r.z - b0.z) > 55) continue; for (const b of f) if (!b.up && H(b.x - r.x, b.z - r.z) < 13 + r.v * .7) { b.up = .0001; b.yaw = Math.atan2(b.x - r.x, b.z - r.z) + (rng() - .5) * .8; b.v = 2; } } }
    if ((wait -= dt) > 0) return; wait = .22; const q = groups[turn = (turn + 1) % groups.length], a = q.at(); if (!a) return; const dx = a.x - T.x, dz = a.z - T.z, f = dx * s + dz * c, d = H(dx, dz); if (f < (q.reach ? -60 : -130) || d > (q.reach || 620) + room) place(q, turn, T, yaw, false);
  }
  function stop() { on = false; camels.forEach((c, i) => sit(c, FAR + i * 9, FAR, 0, [[FAR + i * 9, FAR]])); herds.forEach((h, i) => { h.calm = true; h.always = false; h.x = FAR; h.z = FAR + i * 300; h.m.forEach(m => { m.x = h.x; m.z = h.z; }); }); for (const f of flocks) for (const b of f) Object.assign(b, { x: FAR, z: FAR, x0: FAR, z0: FAR, up: 0, y: 0 }); owls.forEach(o => { o.cx = o.x = FAR; o.cz = o.z = FAR; }); }
  return { init, start, step, stop, camels, herds, flocks, get on() { return on; } };
})();
