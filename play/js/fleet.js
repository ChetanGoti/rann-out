// The other vehicles: friends in their own trucks and the jeeps of the Namkeen Gang. All are drawn as shared copies, so 25 cost about as much as one.
'use strict';
const FLEET = (() => {
  const { scene, finish } = GFX, pools = {}, V = (x = 0, y = 0, z = 0) => new THREE.Vector3(x, y, z), wrap = a => Math.atan2(Math.sin(a), Math.cos(a)), clamp = (x, a, b) => Math.max(a, Math.min(b, x));
  const C = (r, g, b) => new THREE.Color().setRGB(r, g, b, THREE.SRGBColorSpace);
  /** Muted paints: nothing here may be stronger than the red and indigo cloth. */
  const PAINT = { dj: C(.33, .36, .41), lelo: C(.45, .46, .33), didi: C(.62, .47, .45), tank: C(.44, .29, .21), thepla: C(.66, .56, .37), quilts: C(.42, .49, .53), flags: C(.72, .70, .66), bare: C(.50, .43, .36), oont: new THREE.Color(.655, .515, .355) };
  const rigs = []; /* the lorries: one of each, drawn as itself */ const NAMES = ['dj', 'lelo', 'didi', 'tank', 'thepla', 'quilts', 'flags', 'bare']; let gangPaint;
  function pool(key, name, cap) {
    const list = []; THINGS.MODEL[key].scene.traverse(o => {
      if (!o.isMesh || (o.name !== name && o.parent.name !== name)) return; const mat = o.userData.mat, paint = mat === 'paint', m = new THREE.InstancedMesh(o.geometry, paint ? gangPaint : name === 'jeep' && mat === 'indigo' ? THINGS.MAT.red : o.material, cap); // the Namkeen jeeps: turmeric yellow with a dusty red stripe
      m.count = 0; m.frustumCulled = false; m.castShadow = o.castShadow; m.receiveShadow = true; if (paint) m.instanceColor = new THREE.InstancedBufferAttribute(new Float32Array(cap * 3).fill(1), 3); scene.add(m); list.push(m);
    }); if (!list.length) console.warn('no model', key, name); return pools[name] = { list, cap, n: 0 };
  }
  const put = (p, m, col) => { if (p.n >= p.cap) return; for (const x of p.list) { x.setMatrixAt(p.n, m); if (col && x.instanceColor) x.setColorAt(p.n, col); } p.n++; };
  function init() {
    gangPaint = THINGS.MAT.paint([1, 1, 1]); pool('gang', 'gbody', 26); pool('gang', 'gfar', 30); pool('gang', 'gwheel', 130); pool('gang', 'jeep', 6); for (const k of NAMES) pool('gang', 'load_' + k, k === 'quilts' || k === 'flags' || k === 'bare' ? 9 : 2); pools.load_oont = pools.load_quilts; // your truck, when a friend has it, is packed like this
  }
  /** Build a lorry before it is needed, so the free run starts without a stop. */
  function ready(r) { if (!r.rig) { r.rig = THINGS.lorry(r.model || 'lorry'); r.rig.root.visible = false; r.rig.root.rotation.order = 'YXZ'; rigs.push(r.rig); } return r.rig; }
  const root = new THREE.Matrix4(), body = new THREE.Matrix4(), wm = new THREE.Matrix4(), e = new THREE.Euler(0, 0, 0, 'YXZ'), q = new THREE.Quaternion(), p = V(), s = V(1, 1, 1);
  /** Place every vehicle for this picture. list: Rider[]. */
  function draw(list, lead) {
    for (const b of rigs) if (!b.mine) b.root.visible = false; /* the one you drive yourself is placed by Truck.pose */ for (const k in pools) pools[k].n = 0; const cam = GFX.camera, fx = -cam.matrixWorld.elements[8], fz = -cam.matrixWorld.elements[10], near = [];
    for (const r of list) {
      if (r.off) continue; const dx = r.x - cam.position.x, dz = r.z - cam.position.z, d = Math.hypot(dx, dz), ahead = dx * fx + dz * fz; near.push([Math.hypot(r.x - lead.x, r.z - lead.z), r]); if (d > 900 || ahead < -28 || d < 2.7) continue;
      if (r.kind === 'lorry') { const big = ready(r); big.root.visible = true; big.root.position.set(r.x, r.y - .035 + (r.jig || 0), r.z); big.root.rotation.set(r.tilt || 0, r.yaw + (r.skew || 0), 0); big.pitch = r.pitch * .6; big.roll = r.roll * .7 + (r.jigr || 0); const go = (r.spin - (big.last || 0)) * .43; big.last = r.spin; big.step(r.v > .1 ? clamp(go / r.v, 0, .1) : 1 / 60, r.v, r.steer); continue; }
      root.compose(p.set(r.x, r.y - .035, r.z), q.setFromEuler(e.set(r.tilt || 0, r.yaw + (r.skew || 0), 0)), s); body.compose(p.set(0, r.heave + (r.jig || 0), 0), q.setFromEuler(e.set(r.pitch, 0, r.roll + (r.jigr || 0))), s).premultiply(root);
      const jeep = r.kind === 'jeep', close = jeep || d < (GFX.Q.phone ? 24 : 38); if (jeep) put(pools.jeep, body); else { put(pools[close ? 'gbody' : 'gfar'], close ? body : root, PAINT[r.kind]); put(pools['load_' + r.kind], body); }
      if (close) for (const l of jeep ? [1.28, -1.22] : [1.62, -1.5]) for (const w of [1, -1]) { wm.compose(p.set(w * .79, .43, l), q.setFromEuler(e.set(r.spin * 1, l > 0 ? r.steer * .5 : 0, 0)), s).premultiply(root); if (w < 0) wm.multiply(FLIP); put(pools.gwheel, wm); }
    }
    for (const k in pools) { const P = pools[k]; for (const m of P.list) { m.visible = P.n > 0; m.count = P.n; if (P.n) { m.instanceMatrix.needsUpdate = true; if (m.instanceColor) m.instanceColor.needsUpdate = true; } } }
    near.sort((a, b) => a[0] - b[0]); for (let i = 0; i < 7; i++) { const r = near[i] && near[i][1]; if (r) LAND.under[i + 1].set(r.x, r.z, Math.sin(r.yaw), Math.cos(r.yaw)); else LAND.under[i + 1].x = 1e6; }
  }
  const FLIP = new THREE.Matrix4().makeRotationY(Math.PI);

  /** Anyone else who drives: simple steering towards a point, a sprung body, and dust. */
  class Rider {
    constructor(kind, o) { Object.assign(this, { kind, x: 0, z: 0, y: 0, yaw: 0, v: 0, steer: 0, spin: 0, pitch: 0, roll: 0, heave: 0, emit: 0, off: false, turn: 2.0, push: 10, look: 0 }, o); this.y = LAND.y(this.x, this.z); }
    /** Head for x, z at this speed. avoid: things to steer round, [{ x, z, r }]. */
    go(dt, tx, tz, want, avoid) {
      let dx = tx - this.x, dz = tz - this.z; const d = Math.hypot(dx, dz) || 1; dx /= d; dz /= d; const s = Math.sin(this.yaw), c = Math.cos(this.yaw);
      if (avoid) for (const h of avoid) { const hx = h.x - this.x, hz = h.z - this.z, f = hx * s + hz * c, l = hx * c - hz * s, reach = 6 + this.v * 1.1, wide = h.r + 2.1; if (f < -1 || f > reach || Math.abs(l) > wide) continue; const k = (1 - f / reach) * 1.6 + .35, side = l > 0 ? -1 : 1; dx += c * side * k; dz -= s * side * k; if (f < wide + 3.5 && Math.abs(l) < wide * .7) want = Math.min(want, 3); }
      const a = wrap(Math.atan2(dx, dz) - this.yaw), t = clamp(a * 2.6, -1, 1), rate = this.turn / (1 + this.v * .032) * Math.min(1, this.v / 4); if (Math.abs(a) > 1) want = Math.min(want, 13);
      this.steer += (t - this.steer) * Math.min(1, dt * 7); this.yaw += this.steer * rate * dt; const ov = this.v; this.v += clamp(want - this.v, -17 * dt, this.push * dt); this.x += Math.sin(this.yaw) * this.v * dt; this.z += Math.cos(this.yaw) * this.v * dt; this.sit(dt, (this.v - ov) / dt); return d;
    }
    sit(dt, af = 0) {
      this.spin += this.v * dt / .43; const rough = Math.min(1, this.v / 16), t = this.x * .9 + this.z * 1.3; this.pitch += (clamp(-af * .005, -.06, .06) + Math.sin(t * 1.7) * .012 * rough - this.pitch) * Math.min(1, dt * 6); this.roll += (this.steer * this.v * .0042 + Math.sin(t * 2.3 + 2) * .014 * rough - this.roll) * Math.min(1, dt * 6); this.y += (LAND.y(this.x, this.z) - this.y) * Math.min(1, dt * 12); this.heave = Math.sin(t * 3.1) * .014 * rough;
      const cam = GFX.camera.position, d = Math.hypot(this.x - cam.x, this.z - cam.z); if (this.v < 4 || d > 330) return; const wet = LAND.wet(this.x, this.z); this.emit += dt * this.v * (LAND.hard(this.x, this.z) ? .25 : 1) * (d < 70 ? .85 : .34) * (CHEAP ? .3 : GFX.Q.phone ? .5 : 1) * GFX.Q.dust * (this.slot ? tune.pack_dust : 1);
      while (this.emit > 1) { this.emit--; const s = Math.sin(this.yaw), c = Math.cos(this.yaw), L = this.kind === 'lorry' ? 2.4 : 1.9, k = (rng() < .5 ? -.8 : .8) * (L > 2 ? 1.25 : 1), j = () => rng() - .5; THINGS.puff(this.x - s * L + c * k, .25, this.z - c * L - s * k, wet > .55 ? { size: .3, life: .7, thick: .5, white: 1, vx: s * this.v * .4 + j() * 3, vz: c * this.v * .4 + j() * 3, vy: 2.2 } : { size: .7 + rng() * .6 + (d > 70 ? 1.2 : 0), life: (this.slot ? 1.5 : 2.2) + rng() * (this.slot ? 1.7 : 2.6), thick: .34, white: .35, vx: s * this.v * .25 + j() * 2, vz: c * this.v * .25 + j() * 2, vy: 1 + rng() * 1.4, grow: d > 70 ? 3.4 : 2.4 }); }
    }
    dist(o) { return Math.hypot(this.x - o.x, this.z - o.z); }
    /** Friends never crowd you: when your paths would come within `room` metres they ease aside, slow down, and let you through. */
    giveWay(dt, T, room = tune.friend_room) {
      const dx = this.x - T.x, dz = this.z - T.z, d = Math.hypot(dx, dz); this.give = Math.max(0, (this.give || 0) - dt * 1.4); if (d > 46) return; const sp = Math.hypot(T.vx, T.vz), wx = Math.sin(this.yaw) * this.v - T.vx, wz = Math.cos(this.yaw) * this.v - T.vz, w2 = wx * wx + wz * wz, t = clamp(-(dx * wx + dz * wz) / (w2 + .01), 0, 1.7), cx = dx + wx * t, cz = dz + wz * t, cd = Math.hypot(cx, cz);
      if (cd < room) { // which way to go: off your line, to the side this truck is already on
        const h = sp > 2 ? Math.atan2(T.vx, T.vz) : T.yaw, s = Math.sin(h), c = Math.cos(h), l = dx * c - dz * s; if (!(this.give > .05)) this.gs = l >= 0 ? 1 : -1; const k = (1 - cd / room) * (1 - t * .32), go = Math.min(15, 5 + sp * .32) * k; this.give = Math.min(1, this.give + dt * 5); this.x += c * this.gs * go * dt; this.z -= s * this.gs * go * dt;
        const turn = wrap(h + this.gs * .55 - this.yaw); if (this.v > 3) this.yaw += clamp(turn, -1, 1) * k * 1.5 * dt; if (wx * dx + wz * dz < 0) this.v *= Math.exp(-dt * 2.6 * k); }
      if (d < 5.2 && d > .01) { const q = (5.2 - d) * Math.min(1, dt * 9) / d; this.x += dx * q; this.z += dz * q; }
    }
  }
  /** Keep a list of trucks from driving through each other. */
  function spread(list, dt, gap = 5) { for (let i = 0; i < list.length; i++) { const a = list[i]; if (a.off) continue; for (let j = i + 1; j < list.length; j++) { const b = list[j]; if (b.off) continue; const dx = a.x - b.x, dz = a.z - b.z, g = gap + ((a.wide || 0) + (b.wide || 0)); if (dx > g || dx < -g || dz > g || dz < -g) continue; const d = Math.hypot(dx, dz); if (d > g || d < .01) continue; const k = (g - d) / d * Math.min(.5, dt * 5); a.x += dx * k; a.z += dz * k; b.x -= dx * k; b.z -= dz * k; } } }
  return { init, ready, draw, Rider, PAINT, NAMES, wrap, clamp, spread };
})();
