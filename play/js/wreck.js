// The wreck: a real tumble with panels, wheels and luggage torn off, in slow motion.
'use strict';
const WRECK = (() => {
  const V = (x = 0, y = 0, z = 0) => new THREE.Vector3(x, y, z), UP = V(0, 1, 0); let COM = .85;
  const CAR = [[.85, -.85, 1.62], [-.85, -.85, 1.62], [.85, -.85, -1.5], [-.85, -.85, -1.5], [.85, -.15, 2.55], [-.85, -.15, 2.55], [.85, -.2, -2.65], [-.85, -.2, -2.65], [.9, .3, 2.1], [-.9, .3, 2.1], [.92, .38, -2.5], [-.92, .38, -2.5], [.72, 1.02, .75], [-.72, 1.02, .75], [.72, 1.02, -.8], [-.72, 1.02, -.8], [.55, 1.42, .3], [-.55, 1.42, .3], [.55, 1.42, -.7], [-.55, 1.42, -.7]].map(p => V(...p));
  /** A lorry's corners: wheels, bumpers, bed and roof. */
  const BOX = h => [[1.1, -1.6, 2.5], [-1.1, -1.6, 2.5], [1.2, -1.6, -2.0], [-1.2, -1.6, -2.0], [1.3, -.7, 3.8], [-1.3, -.7, 3.8], [1.35, -.7, -3.9], [-1.35, -.7, -3.9], [1.2, 1.3, 2.6], [-1.2, 1.3, 2.6], [1.35, h - 1.6, .9], [-1.35, h - 1.6, .9], [1.35, h - 1.6, -3.9], [-1.35, h - 1.6, -3.9]].map(p => V(...p));
  let PTS = CAR; const INV = V(1 / 2.4, 1 / 2.45, 1 / .62); // how easily it pitches, spins and rolls, for a mass of one
  let on = false, lastHit = -1, T, p = V(), v = V(), q = new THREE.Quaternion(), w = V(), bits = [], saved = [], dents = 0, quiet = 0, age = 0, smoke = 0, chips, chipN = 0; const CH = [], NC = 220;
  const qi = new THREE.Quaternion(), a = V(), b = V(), c = V(), m4 = new THREE.Matrix4(), one = V(1, 1, 1);

  // ---- loose pieces: find the separate shells inside a mesh once, so a bonnet or a blanket can come off -----------
  const shells = new Map();
  function split(geo) {
    if (shells.has(geo)) return shells.get(geo); const P = geo.attributes.position, I = geo.index.array, n = P.count, par = new Int32Array(n), seen = new Map(); for (let i = 0; i < n; i++) par[i] = i;
    const find = i => { while (par[i] !== i) i = par[i] = par[par[i]]; return i; }; for (let i = 0; i < n; i++) { const k = Math.round(P.getX(i) * 1500) * 4e9 + Math.round(P.getY(i) * 1500) * 6e4 + Math.round(P.getZ(i) * 1500); const s = seen.get(k); if (s === undefined) seen.set(k, i); else par[find(i)] = find(s); }
    for (let t = 0; t < I.length; t += 3) { const r = find(I[t]); par[find(I[t + 1])] = r; par[find(I[t + 2])] = r; } const out = new Map();
    for (let t = 0; t < I.length; t += 3) { const r = find(I[t]); let o = out.get(r); if (!o) out.set(r, o = { idx: [], box: new THREE.Box3() }); o.idx.push(I[t], I[t + 1], I[t + 2]); for (let k = 0; k < 3; k++) o.box.expandByPoint(a.fromBufferAttribute(P, I[t + k])); }
    const list = [...out.values()].map(o => ({ ...o, c: o.box.getCenter(V()), s: o.box.getSize(V()) })); shells.set(geo, list); return list;
  }
  function piece(mesh, sh) { // its own little mesh, centred on itself, and gone from the truck
    const g0 = mesh.geometry, map = new Map(), idx = []; for (const i of sh.idx) { let k = map.get(i); if (k === undefined) map.set(i, k = map.size); idx.push(k); }
    const g = new THREE.BufferGeometry(); for (const [name, at] of Object.entries(g0.attributes)) { const arr = new Float32Array(map.size * at.itemSize); for (const [i, k] of map) for (let j = 0; j < at.itemSize; j++) arr[k * at.itemSize + j] = at.getComponent(i, j) - (name === 'position' ? sh.c.getComponent(j) : 0); g.setAttribute(name, new THREE.BufferAttribute(arr, at.itemSize)); } g.setIndex(idx);
    const gone = new Set(sh.idx), old = mesh.geometry.index.array, keep = []; for (let t = 0; t < old.length; t += 3) if (!gone.has(old[t])) keep.push(old[t], old[t + 1], old[t + 2]); mesh.geometry.setIndex(keep);
    const m = new THREE.Mesh(g, mesh.material); m.castShadow = m.receiveShadow = true; GFX.scene.add(m); return m;
  }
  function loose(m, half, pos, vel, spin, roll) { bits.push({ m, h: half, p: pos.clone(), v: vel.clone(), q: m.quaternion.clone(), w: spin.clone(), roll, still: 0, rock: rng() * 6 }); m.position.copy(pos); }
  const rnd = s => V((rng() - .5) * s, (rng() - .5) * s, (rng() - .5) * s);
  function eject(mesh, sh, kick = 1) { a.copy(sh.c).setY(sh.c.y - COM).applyQuaternion(q); const pos = a.clone().add(p), m = piece(mesh, sh); m.quaternion.copy(q); const out = a.clone().setY(Math.abs(a.y) + .6).normalize(); loose(m, sh.s.clone().multiplyScalar(.5), pos, v.clone().multiplyScalar(.75 + rng() * .35).addScaledVector(out, (2.5 + rng() * 4) * kick).add(V(0, 1.5 + rng() * 3, 0)), rnd(16)); }

  // ---- bent metal -----------------------------------------------------------------------------------------------
  const dull = new Set(); // bent meshes whose shading is still to be worked out, one a step, so no frame has to do it all
  const hash = (x, y, z) => { const s = Math.sin(x * 127.1 + y * 311.7 + z * 74.7) * 43758.5453; return s - Math.floor(s) - .5; }, H = 7;
  function crumple(at, dir, R, amt) { // at and dir in the truck's own space
    for (const s of saved) { const P = s.mesh.geometry.attributes.position, A = P.array; if (s.mesh.userData.mat === 'glass' || !s.mesh.geometry.index.count) continue; let hit = false;
      for (let i = 0; i < A.length; i += 3) { const dx = A[i] - at.x, dy = A[i + 1] - at.y, dz = A[i + 2] - at.z, d2 = dx * dx + dy * dy + dz * dz; if (d2 > R * R) continue; hit = true; const k = Math.pow(1 - Math.sqrt(d2) / R, 1.3) * amt, X = Math.round(A[i] * H), Y = Math.round(A[i + 1] * H), Z = Math.round(A[i + 2] * H); A[i] += (dir.x + hash(X, Y, Z) * .75) * k; A[i + 1] += (dir.y + hash(Y, Z, X) * .75) * k; A[i + 2] += (dir.z + hash(Z, X, Y) * .75) * k; }
      if (hit) { P.needsUpdate = true; if (/paint|trim|steel|lorry/.test(s.mesh.userData.mat)) dull.add(s.mesh); } }
  }

  // ---- glass and salt chips ----------------------------------------------------------------------------------------
  function chip(pos, vel, size, glass) { const k = chipN++ % NC; CH[k] = { p: pos.clone(), v: vel, r: rnd(6), s: size, t: 0, life: 2.5 + rng() * 2.5 }; chips.setColorAt(k, glass ? new THREE.Color(.55, .72, .78) : new THREE.Color(.95, .88, .84)); chips.instanceColor.needsUpdate = true; }
  function makeChips() { const g = new THREE.TetrahedronGeometry(1); g.scale(1, .28, .7); chips = new THREE.InstancedMesh(g, GFX.finish(new THREE.MeshStandardMaterial({ roughness: .25, metalness: .1, flatShading: true }), null, null, 'chip'), NC); chips.frustumCulled = false; chips.castShadow = true; for (let i = 0; i < NC; i++) { chips.setMatrixAt(i, m4.makeScale(0, 0, 0)); chips.setColorAt(i, new THREE.Color(1, 1, 1)); } GFX.scene.add(chips); }
  function burst(at, n, power) { for (let i = 0; i < n; i++) chip(at, V((rng() - .5) * 9, 2 + rng() * 6, (rng() - .5) * 9).multiplyScalar(power).addScaledVector(v, .5), .03 + rng() * .06, i % 3 === 0); for (let i = 0; i < n * .5; i++) THINGS.puff(at.x + (rng() - .5) * 1.6, Math.max(.2, at.y), at.z + (rng() - .5) * 1.6, { size: .7 + rng() * .9, life: 2 + rng() * 2.6, thick: .55, white: .3, vx: v.x * .35 + (rng() - .5) * 8 * power, vy: 1 + rng() * 3 * power, vz: v.z * .35 + (rng() - .5) * 8 * power, grow: 2.6 }); }

  const plainShape = new Map();
  function soft(geo) { // a copy that can be bent; the unpacked numbers are kept from the first time
    let k0 = plainShape.get(geo); if (!k0) { k0 = {}; for (const k of ['position', 'normal']) { const s = geo.attributes[k], f = (k0[k] = new Float32Array(s.count * 3)); for (let i = 0; i < s.count; i++) for (let j = 0; j < 3; j++) f[i * 3 + j] = s.getComponent(i, j); } plainShape.set(geo, k0); }
    const g = new THREE.BufferGeometry(); for (const [k, at] of Object.entries(geo.attributes)) g.setAttribute(k, k0[k] ? new THREE.BufferAttribute(k0[k].slice(), 3) : at.clone()); g.setIndex(geo.index.clone()); g.boundingSphere = geo.boundingSphere; return g;
  }
  /** Wreck truck t. from: where the thing it hit stands ({x, z}); it rolls away from that, never over it. */
  function start(t, from) {
    if (on) return; on = true; T = t; age = quiet = dents = smoke = 0; lastHit = -1; chips || makeChips(); const B = !!t.m.big; COM = B ? 1.6 : .85; PTS = B ? BOX(t.m.top) : CAR; if (B) INV.set(1 / 5.8, 1 / 5.4, 1 / 2.0); else INV.set(1 / 2.4, 1 / 2.45, 1 / .62); const sp = Math.max(12, t.speed), fx = Math.sin(t.yaw), fz = Math.cos(t.yaw);
    q.setFromAxisAngle(UP, t.yaw); p.set(t.x, t.y + COM, t.z); const side = from ? Math.sign((from.x - t.x) * fz - (from.z - t.z) * fx) || 1 : rng() < .5 ? 1 : -1; // which side it struck: + is the truck's +x
    v.set(t.vx, 0, t.vz).multiplyScalar(sp / Math.max(1, t.speed) * .72); v.x -= fz * side * (3.5 + sp * .10); v.z += fx * side * (3.5 + sp * .10); v.y = 4.0 + sp * .10;
    w.set(fx * side * (5.6 + sp * .11), side * -(1.4 + sp * .03), fz * side * (5.6 + sp * .11)); a.set(fz, 0, -fx).multiplyScalar(1.0 + sp * .030); w.add(a); if (B) w.multiplyScalar(.52); // rolls over its shoulder, nose down
    saved = []; t.m.body.traverse(o => { if (o.isMesh && !o.isInstancedMesh) { saved.push({ mesh: o, geo: o.geometry }); o.geometry = soft(o.geometry); } });
    const nose = V(side * .62, B ? 1.3 : .85, B ? 3.6 : 2.35), at = V(side * .6, 0, B ? 3.6 : 2.3).applyQuaternion(q).add(p);
    // the bonnet, a door, and whatever is tied on top
    for (const s of saved) { const mat = s.mesh.userData.mat; const L = split(s.geo).filter(x => !x.off); if (mat === 'paint') { const near = (x, y, z) => L.filter(o => o.idx.length > 300).sort((m, n) => m.c.distanceToSquared(b.set(x, y, z)) - n.c.distanceToSquared(b.set(x, y, z)))[0]; const hood = near(0, 1.2, 1.8), door = near(side * .92, .85, .5); if (hood) eject(s.mesh, hood, 1.5); if (door && door !== hood) eject(s.mesh, door, 1.1); }
      else if (mat === 'lorry') L.filter(o => o.c.y > 1.75 && o.s.x < 1.3 && o.s.z < 1.3 && Math.max(o.s.x, o.s.y, o.s.z) > .5).sort(() => rng() - .5).slice(0, 7).forEach(o => eject(s.mesh, o, 1.3)); else if (/cloth|rubber|indigo|red/.test(mat)) L.filter(o => o.c.y > 1.25 && Math.max(o.s.x, o.s.y, o.s.z) > .28).sort((m, n) => n.idx.length - m.idx.length).slice(0, 5).forEach(o => eject(s.mesh, o)); if (mat === 'glass' || mat === 'lens') s.mesh.visible = false; }
    crumple(nose, V(-side * .55, -.05, -1), 2.1, .80); crumple(V(0, .9, 0), V(0, 0, 0), 9, .11); wheelOff(side > 0 ? 0 : 1); burst(at, 34, 1); for (let i = 0; i < 40; i++) chip(b.set((rng() - .5) * 1.4, .5, .6).applyQuaternion(q).add(p).clone(), rnd(10).add(V(0, 3, 0)).addScaledVector(v, .8), .02 + rng() * .035, true);
    t.m.lights.forEach(m => (m.emissiveIntensity = 0)); LAND.under[t.slot].x = 1e6; events.push('wreck');
  }
  function wheelOff(i) { const wh = T.m.wheels[i]; if (!wh || !wh.hub.visible) return; wh.hub.visible = false; const m = wh.spin.children[0].clone(true); GFX.scene.add(m); a.set(wh.side * .85, .43 - COM, wh.l).applyQuaternion(q).add(p); const yaw = Math.atan2(v.x, v.z) + (rng() - .5) * .9; loose(m, V(.14, .43, .43), a.clone(), v.clone().multiplyScalar(.95).add(V((rng() - .5) * 5, 3 + rng() * 2, (rng() - .5) * 5)), V(), { yaw, spin: rng() * 6, lean: 0, fall: 0 }); }
  function impact(at, j) { // the ground bites
    a.copy(at).sub(p).applyQuaternion(qi.copy(q).invert()); const l = a.clone(); l.y += COM; burst(at, Math.min(26, 6 + j * 2.2 | 0), Math.min(1.1, j / 9)); game_shake(j); if (dents < 6) { dents++; l.x = Math.max(-.8, Math.min(.8, l.x)); crumple(l, a.negate().normalize().clone(), T.m.big ? 2.6 : 1.7, Math.min(.62, .24 + j * .045)); const f = [2, 3, 1, 0][dents % 4]; if (dents === 2 || dents === 4) wheelOff(f); T.m.wheels.forEach(o => { if (rng() < .5) { o.hub.rotation.z = (rng() - .5) * .75; o.hub.rotation.y = (rng() - .5) * .8; } }); } events.push('bang');
  }
  let game_shake = () => {};
  function body(dt) {
    v.y -= 11.5 * dt; p.addScaledVector(v, dt); const wl = w.length(); if (wl > 1e-4) { qi.setFromAxisAngle(a.copy(w).divideScalar(wl), wl * dt); q.premultiply(qi).normalize(); } let deep = 0, big = 0, where = null; const inv = r => { qi.copy(q).invert(); r.applyQuaternion(qi).multiply(INV).applyQuaternion(q); return r; };
    for (const P of PTS) { const r = b.copy(P).applyQuaternion(q), gy = LAND.y(p.x + r.x, p.z + r.z), y = p.y + r.y - gy; if (y > 0) continue; deep = Math.min(deep, y); const vp = c.crossVectors(w, r).add(v), vn = vp.y; if (vn > -.02) continue;
      const e = vn < -2 ? .36 : 0, rn = inv(a.set(-r.z, 0, r.x)), kn = 1 + (rn.z * r.x - rn.x * r.z); const jn = -(1 + e) * vn / kn; let tx = vp.x, tz = vp.z; const tl = Math.hypot(tx, tz), jt = Math.min(.42 * jn, tl * .30); if (tl > 1e-3) { tx *= -jt / tl; tz *= -jt / tl; } else tx = tz = 0;
      v.x += tx; v.y += jn; v.z += tz; const J = V(tx, jn, tz); w.add(inv(V().crossVectors(r, J))); if (jn > big) { big = jn; where = V(p.x + r.x, gy, p.z + r.z); } }
    p.y -= deep * .6; if (big > 1.1 && age - lastHit > .12) { lastHit = age; impact(where, big); } if (deep < 0) { w.multiplyScalar(1 - .9 * dt); v.multiplyScalar(1 - .35 * dt); } if (v.length() < .5 && w.length() < .5) quiet += dt; else quiet = 0;
  }
  function step(dt) {
    if (!on) return; age += dt; for (const m of dull) { m.geometry.computeVertexNormals(); dull.delete(m); break; } if (quiet < .6) { body(dt / 2); body(dt / 2); } const r = T.m.root; r.quaternion.copy(q); r.position.copy(a.set(0, -COM, 0).applyQuaternion(q)).add(p); T.x = p.x; T.z = p.z; T.vx = v.x; T.vz = v.z;
    if ((smoke += dt * (age < 8 ? 13 : 6)) > 1) { smoke--; b.set(0, .15, 1.8).applyQuaternion(q).add(p); THINGS.puff(b.x, Math.max(.3, b.y), b.z, { size: .35, life: 3.6 + rng() * 2, thick: .42, white: -.75, vx: v.x * .4 + (rng() - .5), vy: 2 + rng() * 1.2, vz: v.z * .4 + (rng() - .5), grow: 1.5 }); if (v.length() > 4 && p.y < 1.8) THINGS.puff(p.x, .4, p.z, { size: 1, life: 2.8, thick: .5, white: .3, vx: v.x * .3, vy: 1.4, vz: v.z * .3, grow: 2.6 }); }
    for (const o of bits) { o.v.y -= 11 * dt; o.p.addScaledVector(o.v, dt); if (o.roll) { const R = o.roll, s = Math.hypot(o.v.x, o.v.z), g = LAND.y(o.p.x, o.p.z) + THREE.MathUtils.lerp(.43, .15, R.fall); if (o.p.y < g) { o.p.y = g; o.v.y = Math.abs(o.v.y) > 1.2 ? -o.v.y * .45 : 0; o.v.x *= 1 - .28 * dt; o.v.z *= 1 - .28 * dt; } if (s < 2.6) R.fall = Math.min(1, R.fall + dt * 1.3); if (R.fall > 0) { o.v.x *= 1 - 2.5 * dt; o.v.z *= 1 - 2.5 * dt; } R.spin += s / .43 * dt; R.lean = Math.sin(age * 5 + o.rock) * .12 * (1 - R.fall) + R.fall * 1.5; o.m.position.copy(o.p); o.m.rotation.set(0, 0, 0, 'YXZ'); o.m.quaternion.setFromEuler(new THREE.Euler(0, Math.atan2(o.v.x, o.v.z) || R.yaw, R.lean, 'YXZ')).multiply(qi.setFromAxisAngle(a.set(1, 0, 0), R.spin)); if (s > 3 && o.p.y < g + .05 && rng() < dt * 14) THINGS.puff(o.p.x, .2, o.p.z, { size: .3, life: 1.4, thick: .3, white: .3, vy: .8, grow: 1.1 }); continue; }
      const wl = o.w.length(); if (wl > .01) { qi.setFromAxisAngle(a.copy(o.w).divideScalar(wl), wl * dt); o.q.premultiply(qi).normalize(); } m4.makeRotationFromQuaternion(o.q); const e = m4.elements, sup = Math.abs(e[1]) * o.h.x + Math.abs(e[5]) * o.h.y + Math.abs(e[9]) * o.h.z, g = LAND.y(o.p.x, o.p.z) + sup;
      if (o.p.y < g) { o.p.y += (g - o.p.y) * .6; if (o.v.y < -2) { o.v.y *= -.32; o.w.multiplyScalar(.55); } else o.v.y = Math.max(0, o.v.y); o.v.x *= 1 - 3 * dt; o.v.z *= 1 - 3 * dt; o.w.multiplyScalar(1 - 5 * dt); const ax = o.h.x < o.h.y && o.h.x < o.h.z ? 0 : o.h.y < o.h.z ? 1 : 2; a.set(e[ax * 4], e[ax * 4 + 1], e[ax * 4 + 2]); if (a.y < 0) a.negate(); o.w.add(b.crossVectors(a, UP).multiplyScalar(22 * dt)); }
      o.m.position.copy(o.p); o.m.quaternion.copy(o.q); }
    for (let i = 0; i < NC; i++) { const o = CH[i]; if (!o) continue; o.t += dt; if (o.t > o.life) { CH[i] = null; chips.setMatrixAt(i, m4.makeScale(0, 0, 0)); continue; } o.v.y -= 11 * dt; o.p.addScaledVector(o.v, dt); const g = LAND.y(o.p.x, o.p.z) + .02; if (o.p.y < g) { o.p.y = g; o.v.multiplyScalar(.4); o.v.y = Math.abs(o.v.y); } qi.setFromEuler(new THREE.Euler(o.r.x * o.t, o.r.y * o.t, o.r.z * o.t)); chips.setMatrixAt(i, m4.compose(o.p, qi, a.set(o.s, o.s, o.s).multiplyScalar(Math.min(1, (o.life - o.t) * 2)))); } chips.instanceMatrix.needsUpdate = true;
  }
  /** Put the truck back together. */
  function clear() { if (!on) return; on = false; dull.clear(); for (const s of saved) { s.mesh.geometry.dispose(); s.mesh.geometry = s.geo; s.mesh.visible = true; } for (const o of bits) { GFX.scene.remove(o.m); if (o.m.geometry) o.m.geometry.dispose(); } bits = []; saved = []; T.m.wheels.forEach(x => { x.hub.visible = true; x.hub.rotation.set(0, 0, 0); }); T.m.root.rotation.set(0, 0, 0); for (let i = 0; i < NC; i++) { CH[i] = null; chips.setMatrixAt(i, m4.makeScale(0, 0, 0)); } chips.instanceMatrix.needsUpdate = true; }
  /** Look up the loose pieces of what you just got into. */
  function prep(t) { t.m.body.traverse(o => { if (o.isMesh && !o.isInstancedMesh && /paint|lorry|cloth|rubber|indigo|red/.test(o.userData.mat)) split(o.geometry); }); }
  /** Do the slow looking-up before anyone needs it. */
  function ready(t) { makeChips(); t.m.body.traverse(o => { if (o.isMesh && /paint|cloth|rubber|indigo|red/.test(o.userData.mat)) split(o.geometry); }); const n = events.length, shake = game_shake; game_shake = () => {}; for (let i = 0; i < 2; i++) { t.put(0, -1180, 0, 25); start(t, null); for (let k = 0; k < 90; k++) step(1 / 60); clear(); } t.m.lights.forEach(m => (m.emissiveIntensity = 0)); game_shake = shake; events.length = n; } // two practice crashes, so the real one does not stutter
  return { ready, prep, start, step, clear, onShake: f => (game_shake = f), get on() { return on; }, get age() { return age; }, get at() { return p; }, get vel() { return v; }, get done() { return on && quiet >= .6; } };
})();
