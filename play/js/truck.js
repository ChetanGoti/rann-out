// How the truck drives: an arcade slide with weight, sprung body, four wheels that raise dust, spray or tracks.
'use strict';
class Truck {
  constructor(model, slot = 0) {
    this.slot = slot;
    Object.assign(this, { m: model, x: 0, z: 0, yaw: 0, vx: 0, vz: 0, w: 0, steer: 0, pitch: 0, roll: 0, pv: 0, rv: 0, y: 0, yv: 0, heave: 0, spin: 0, slip: 0, wet: 0, dust: 0, bump: [0, 0, 0, 0] });
    this.tracks = [THINGS.ribbon(), THINGS.ribbon()]; this.emit = 0; this.help = { push: 1, top: 1, mud: 0 }; this.air = 0; this.landed = 0; this.climb = this.tilt = this.lean = this.flew = this.spun = this.airTurn = this.jig = 0;
  }
  put(x, z, yaw, v = 0) { this.air = 0; this.yv = 0; this.climb = this.tilt = this.lean = this.flew = 0; Object.assign(this, { x, z, yaw, vx: Math.sin(yaw) * v, vz: Math.cos(yaw) * v, w: 0, pitch: 0, roll: 0, pv: 0, rv: 0 }); this.y = LAND.y(x, z); this.pose(0); }
  get speed() { return Math.hypot(this.vx, this.vz); }
  /** Leave the ground with this much lift (m/s). */
  hop(v) { if (!this.air) { this.air = .001; this.yv = v; this.spun = 0; } }
  /** in: gas -1..1, steer -1 (left) .. 1 (right), slide 0/1. f: the feel, read from config. */
  step(dt, inp, f) {
    const s = Math.sin(this.yaw), c = Math.cos(this.yaw); let vf = this.vx * s + this.vz * c, vl = this.vx * c - this.vz * s; const H = this.help, fly = this.air > 0, wet = LAND.wet(this.x, this.z) * (1 - .8 * H.mud), mud = LAND.mud(this.x, this.z), sp = Math.abs(vf), bog = LAND.smooth(.55, .95, mud) * LAND.smooth(.12, .0, LAND.height(this.x, this.z)) * (1 - H.mud);
    this.steer += (inp.steer - this.steer) * Math.min(1, dt * f.steer_speed);
    const top = f.top_speed * H.top * (1 - .16 * wet) * (1 - .42 * bog), drive = inp.gas > 0 && !fly ? inp.gas * f.push * H.push * Math.max(0, 1 - Math.pow(Math.max(0, vf) / top, 2.2)) * (1 - .25 * wet) : 0, brake = inp.gas < 0 ? (vf > .8 ? -f.brake * (1 - .45 * wet) : -f.push * .55 * Math.max(0, 1 + vf / 9)) : 0;
    let a = drive + (fly ? 0 : brake) - vf * (f.drag + bog * .35) - Math.sign(vf) * Math.min(sp / dt, .5); if (fly) a = 0; else if (inp.slide) a -= Math.sign(vf) * Math.min(sp / dt, f.slide_brake * Math.min(1, sp / 3));
    // turning: sharp when slow, wide when fast; the slide lets the tail go and keeps the turn going
    const grip = Math.min(1, sp / 5), rate = f.turn / (1 + sp * f.turn_fade), want = -this.steer * rate * grip * Math.sign(vf || 1) * (inp.slide ? f.slide_turn : 1);
    const ang = Math.atan2(Math.abs(vl), sp + .01), deeper = want * vl * (vf < 0 ? -1 : 1) < 0 ? 1 - LAND.smooth(f.slide_angle * .7, f.slide_angle * 1.25, ang) : 1; // past the chosen angle the tail stops swinging, so a slide can be held
    this.w += ((fly ? this.w : want * deeper) - this.w) * Math.min(1, dt * f.turn_in * (inp.slide ? .7 : 1)); if (fly && this.airTurn) this.w = Math.max(-5.6, Math.min(5.6, this.w * Math.exp(-dt * .5) - this.steer * this.airTurn * dt)); this.yaw += this.w * dt; if (fly) this.spun += this.w * dt; // in the air the wheel only spins the truck
    const hold = fly ? 0 : (inp.slide ? f.slide_grip : f.grip) * (1 - .62 * wet), keep = Math.exp(-hold * dt), lost = vl * (1 - keep); const before = vf * vf + vl * vl; vl *= keep; const room = Math.sqrt(Math.max(0, before - vl * vl)) - sp; vf += a * dt + Math.max(0, Math.min(Math.abs(lost) * f.slide_carry, room)) * Math.sign(vf) * (sp > 4 ? 1 : 0); // sideways speed turns into forward speed, never into more speed
    const s2 = Math.sin(this.yaw), c2 = Math.cos(this.yaw), ox = this.vx, oz = this.vz; // velocity keeps its own direction while the body turns, which is what makes a slide
    const kx = s * vf + c * vl, kz = c * vf - s * vl; this.vx = kx; this.vz = kz; this.x += this.vx * dt; this.z += this.vz * dt;
    this.slip = this.vx * c2 - this.vz * s2; this.wet = wet; this.mud = mud; this.vf = vf; const ax = (this.vx - ox) / dt, az = (this.vz - oz) / dt, af = ax * s2 + az * c2, al = ax * c2 - az * s2;
    // sprung body
    const k = f.body_spring, dmp = f.body_damp, rough = Math.min(1, sp / 16) * f.bumps * (1 - .7 * wet), t = this.x * .9 + this.z * 1.3; const bn = Math.sin(t * 1.7) * .5 + Math.sin(t * 4.1 + 1) * .3 + Math.sin(this.x * 7.3 - this.z * 5.1) * .35, bl = Math.sin(t * 2.3 + 2) * .5 + Math.sin(this.x * 5.9 + this.z * 6.7) * .4;
    this.pv += (-k * (this.pitch - Math.max(-.085, Math.min(.085, -af * f.body_lean * .0062)) - bn * rough * .010) - dmp * this.pv) * dt; this.pitch += this.pv * dt; this.rv += (-k * (this.roll - Math.max(-.13, Math.min(.13, al * f.body_lean * .0078)) - bl * rough * .012) - dmp * this.rv) * dt; this.roll += this.rv * dt;
    const ramp = RAMPS.near(this.x, this.z), U = ramp ? RAMPS.under(this.x, this.z, this.yaw) : null, gy = U ? U.y : LAND.y(this.x, this.z); this.landed = 0; let tip = 0, bank = 0; if (fly) { this.air += dt; this.yv -= 11 * dt; this.y += this.yv * dt; this.pv += (-.10 - this.pitch) * dt * 3; tip = this.airTurn ? Math.max(-.42, Math.min(.42, -Math.atan2(this.yv, Math.max(9, this.speed)) * .8)) : 0; if (this.y <= gy && ramp && this.yv > 0) this.y = gy; else if (this.y <= gy) { this.flew = this.air; this.landed = -this.yv; this.y = gy; this.yv *= .25; this.air = 0; this.pv += .9; for (let i = 0; i < 26; i++) { const q = i / 26 * 6.283; THINGS.puff(this.x + Math.sin(q) * 1.6, .3, this.z + Math.cos(q) * 1.6, { size: .7, life: 1.4 + rng() * 1.6, thick: .5, white: .6, vx: this.vx * .4 + Math.sin(q) * 5, vz: this.vz * .4 + Math.cos(q) * 5, vy: 1.4, grow: 3 }); } } } else if (ramp && (gy > .4 || this.climb > .3)) { // on the boards: carried up exactly, and thrown off when they end
      const up = (gy - (this.gy ?? gy)) / dt; if (up >= this.climb - 22 * dt || up > 0 && this.climb < 1.2) { this.climb = Math.max(0, Math.min(up, 24)); this.y = Math.max(gy, this.y - 9 * dt); this.yv = this.climb; } else if (this.climb > 1.2) { this.air = .001; this.spun = 0; this.yv = Math.min(tune.ramp_lift * (ramp.k > 1 ? 1.2 : 1), this.climb * tune.ramp_kick * (ramp.k > 1 ? 1.12 : 1)) * (this.m.big ? .8 : 1); this.y += this.yv * dt; this.climb = 0; SND.play('takeoff'); } else { this.climb = 0; this.yv = 0; this.y = Math.max(gy, this.y - 9 * dt); } tip = U.tip; bank = U.lean;
    } else { this.climb = 0; this.yv += (-90 * (this.y - gy) - 13 * this.yv) * dt; this.y += this.yv * dt; }
    this.gy = gy; { const k = Math.min(1, dt * (this.air ? 5 : ramp ? 20 : 9)); this.tilt += (tip - this.tilt) * k; this.lean += (bank - this.lean) * k; } this.heave += ((bn * bl) * rough * .035 - this.heave) * Math.min(1, dt * 18); this.spin += vf * dt / .43; this.gas = inp.gas; if (!this.slot && LAND.mesh) { const R = LAND.mesh.material.uniforms.uRipple.value; R.set(this.x, this.z, R.z + (wet * Math.min(1, sp / 6) - R.z) * Math.min(1, dt * 3), 0); } this.slide = inp.slide; this.trail(dt); this.pose(dt);
  }
  /** Move along a path somebody else has drawn (the magnet, a scene), and still look driven: wheels, dust, lean. */
  guide(dt, x, z, yaw) {
    const vx = (x - this.x) / dt, vz = (z - this.z) / dt, dy = Math.atan2(Math.sin(yaw - this.yaw), Math.cos(yaw - this.yaw)), old = this.speed; this.vx = vx; this.vz = vz; this.x = x; this.z = z; this.yaw = yaw; this.w = dy / dt; const s = Math.sin(yaw), c = Math.cos(yaw), sp = this.speed; this.vf = vx * s + vz * c; this.slip = vx * c - vz * s; this.wet = LAND.wet(x, z); this.mud = LAND.mud(x, z); this.air = 0; this.landed = 0; this.gas = sp < old - .01 ? -1 : 0; this.slide = 0;
    this.steer += (Math.max(-1, Math.min(1, -this.w * .5)) - this.steer) * Math.min(1, dt * 8); this.pv += (-70 * (this.pitch - Math.max(-.05, Math.min(.05, (old - sp) / dt * .0035))) - 9 * this.pv) * dt; this.pitch += this.pv * dt; this.rv += (-70 * (this.roll - Math.max(-.09, Math.min(.09, this.w * this.vf * .006))) - 9 * this.rv) * dt; this.roll += this.rv * dt; this.y += (LAND.y(x, z) - this.y) * Math.min(1, dt * 14); this.yv = 0; this.heave *= Math.exp(-dt * 4); this.spin += this.vf * dt / .43; this.trail(dt); this.pose(dt);
  }
  trail(dt) {
    if (this.air || this.climb > .3) return;
    const s = Math.sin(this.yaw), c = Math.cos(this.yaw), sp = this.speed, sl = Math.abs(this.slip), dry = 1 - this.wet; this.dust = Math.min(1, sp / 34) * .75 + Math.min(1, sl / 7) * .6; this.dust *= dry; const hard = LAND.hard(this.x, this.z) ? .3 : 1; this.dust *= hard;
    const L = this.m.big ? 1.42 : 1; [-1, 1].forEach((k, i) => this.tracks[i].add(this.x - s * 1.5 * L + c * .79 * L * k, this.z - c * 1.5 * L - s * .79 * L * k, Math.min(1, .55 + sl * .12) * (1 - this.wet * .92)));
    this.emit += dt * (sp * 2.6 * hard + sl * 9 * (hard < 1 ? .7 : 1)) * (CHEAP ? .4 : GFX.Q.phone ? .55 : 1.1) * (1 + (this.plume || 0));
    while (this.emit > 1) { this.emit--; const k = rng() < .5 ? -1 : 1, b = rng() < .22 && sl > 2 ? 1.6 : -1.75, x = this.x + (s * b + c * .8 * k) * L, z = this.z + (c * b - s * .8 * k) * L, pow = Math.min(1, sp / 26) + Math.min(1, sl / 7) * .7; const j = () => (rng() - .5);
      if (this.wet > .55) { if (sp > 3) THINGS.puff(x, .15, z, { size: .22 + rng() * .25, life: .55 + rng() * .4, thick: .55, white: 1, vx: this.vx * .45 + c * k * (1 + sp * .10) + j() * 2, vz: this.vz * .45 - s * k * (1 + sp * .10) + j() * 2, vy: 1.6 + rng() * sp * .10, grow: 1.5 }); }
      else if (pow > .08) THINGS.puff(x, .2, z, { size: .45 + rng() * .5, life: 1.8 + rng() * 3.4 * Math.min(1, pow), thick: Math.min(.62, .16 + pow * .40), white: .35, vx: this.vx * .30 - s * 1.0 + j() * 2.4, vz: this.vz * .30 - c * 1.0 + j() * 2.4, vy: .8 + rng() * 2.0 * pow, grow: 1.6 + pow * 2.1 }); }
  }
  pose(dt = 1 / 60) {
    LAND.under[this.slot].set(this.x, this.z, Math.sin(this.yaw), Math.cos(this.yaw)); const r = this.m.root; r.position.set(this.x, this.y - .035, this.z); r.rotation.order = 'YXZ'; r.rotation.set(this.tilt || 0, this.yaw, this.lean || 0); const b = this.m.body; b.rotation.set(this.pitch, 0, this.roll); b.position.y = this.heave + (this.jig || 0);
    if (this.m.big) { const g = this.m.rig; g.pitch = this.pitch * .6; g.roll = this.roll * .6; g.step(dt, this.vf || 0, this.steer); b.position.y += this.heave + (this.jig || 0); return; }
    for (const w of this.m.wheels) { w.spin.rotation.x = this.spin; w.hub.position.y = .43 + this.heave * .2 + Math.sin(this.x * 6 + w.l * 3 + w.side) * .008 * Math.min(1, this.speed / 8); } for (const h of this.m.steer) h.rotation.y = -this.steer * .52 * (1 - Math.min(.55, this.speed / 60));
    this.m.tail.emissiveIntensity = (this.gas < 0 || this.slide) && (this.vf || 0) > .5 ? 2.6 : .28;
  }
}
/** Behind and above the truck, looking over the roof at the ground ahead. Four views, one button. */
class Chase {
  static VIEWS = ['near', 'normal', 'far', 'bonnet'];
  constructor() { this.view = 1; this.yaw = 0; this.p = new THREE.Vector3(); this.look = new THREE.Vector3(); this.fov = 58; this.sh = 0; this.jolt = 0; this.d = this.h = this.a = 0; this.lead = 0; this.orbit = 0; }
  next() { this.view = (this.view + 1) % 4; if (this.view === 3 || this.view === 0) this.first = true; return Chase.VIEWS[this.view]; }
  snap(t) { this.yaw = t.yaw; this.first = true; this.lead = 0; this.jolt = 0; this.sunk = null; }
  shake(j) { this.jolt = Math.min(1.6, this.jolt + j * .09); }
  put(cam, fov, dt) { this.fov += (fov - this.fov) * Math.min(1, dt * 3 + (this.first ? 1 : 0)); const f = this.fov * (cam.aspect < 1.2 ? 1.2 : 1); if (Math.abs(cam.fov - f) > .02) { cam.fov = f; cam.updateProjectionMatrix(); } this.jolt *= Math.exp(-dt * 3.2); if (this.jolt > .004) { const q = this.sh * 9; cam.position.x += Math.sin(q * 1.3) * this.jolt * .22; cam.position.y += Math.sin(q * 1.9 + 1) * this.jolt * .18; cam.rotateZ(Math.sin(q * 1.1) * this.jolt * .035); } this.first = false; }
  step(dt, t) {
    const mixA = a => Math.atan2(Math.sin(a), Math.cos(a)), sp = t.speed, k = Math.min(1, sp / 36), v = Chase.VIEWS[this.view], cam = GFX.camera, ease = this.first ? 1 : Math.min(1, dt * 4); this.sh += dt * (6 + sp);
    const va = sp > 3 ? Math.atan2(t.vx, t.vz) : t.yaw, aim = t.yaw + mixA(va - t.yaw) * .55 * ((t.vf || 0) < -1 ? 0 : 1); this.yaw += mixA(aim - this.yaw) * (this.first ? 1 : Math.min(1, dt * tune.cam_turn));
    if (ANGLE.on) { ANGLE.place(dt, t, this.yaw, this); return; }
    const B = t.m.big; if (v === 'bonnet') { const s = Math.sin(t.yaw), c = Math.cos(t.yaw), e = B ? 3.95 : 1.0, up = B ? 2.55 : 1.66; cam.position.set(t.x + s * e, t.y + up + t.heave * 1.5, t.z + c * e); this.look.set(t.x + s * (e + 11), t.y + up - .66 - t.pitch * 7, t.z + c * (e + 11)); cam.lookAt(this.look); cam.rotateZ(-t.roll * .7); this.put(cam, 66 + k * 12, dt); return; }
    // the look point runs ahead with speed and leans into the turn, so the road you are about to use is what you see
    this.d += ((tune['cam_' + v + '_back'] + k * 1.4) * (B ? tune.cam_lorry_back : 1) + NITRO.k * 1.5 - this.d) * ease; this.h += ((tune['cam_' + v + '_up'] + k * .25) * (B ? tune.cam_lorry_up : 1) - this.h) * ease; this.a += (tune.cam_ahead * (.8 + k * .7) - this.a) * ease; this.lead += (-t.steer * tune.cam_lean * Math.min(1, sp / 14) - this.lead) * Math.min(1, dt * 2.5);
    const s = Math.sin(this.yaw), c = Math.cos(this.yaw), px = t.x - s * this.d, pz = t.z - c * this.d, buzz = k * k * .016; this.p.set(px, Math.max(LAND.y(px, pz) + .8, t.y + this.h) + Math.sin(this.sh * 1.7) * buzz, pz);
    this.look.set(t.x + s * this.a + c * this.lead, t.y + .7, t.z + c * this.a - s * this.lead); cam.position.copy(this.p); cam.lookAt(this.look); cam.rotateZ(mixA(t.yaw - this.yaw) * .03); this.put(cam, tune.cam_fov + k * tune.cam_rush + NITRO.k * tune.nitro_view, dt);
  }
  /** Low, slow and to one side while the truck tumbles past. */
  wreck(dt, real, at, vel) {
    const cam = GFX.camera; this.sh += real * 30; if (!this.sunk) { this.sunk = at.clone(); this.orbit = Math.atan2(cam.position.x - at.x, cam.position.z - at.z); this.wr = Math.hypot(cam.position.x - at.x, cam.position.z - at.z); this.wh = cam.position.y; this.wt = 0; }
    this.wt += real; const e = Math.min(1, this.wt / 1.1), to = RUN.T.m.big ? 15 : 8.4; this.orbit += real * (.55 * (1 - Math.min(.7, this.wt / 9))); this.wr += (to - this.wr) * Math.min(1, real * 1.8); this.wh += (1.5 + Math.min(1.6, this.wt * .16) - this.wh) * Math.min(1, real * 2.2); this.sunk.lerp(at, Math.min(1, real * 7));
    const x = this.sunk.x + Math.sin(this.orbit) * this.wr, z = this.sunk.z + Math.cos(this.orbit) * this.wr; cam.position.set(x, Math.max(LAND.y(x, z) + .5, this.wh), z); cam.up.set(0, 1, 0); cam.lookAt(this.sunk.x, Math.max(.7, this.sunk.y * .8), this.sunk.z); this.put(cam, 52 - e * 8, real);
  }
}
