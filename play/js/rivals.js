// The Namkeen Gang: jeeps that look for your music with a festival lamp, call each other, chase, pull alongside, cut you off, bump and box you in.
// Hungry, proud, and careful round animals. They want your friends and your DJ at their own party. They never hurt anyone, and a good shove or a cloud of dust shakes them off.
'use strict';
const RIVALS = (() => {
  const { Rider, clamp, wrap } = FLEET, H = Math.hypot, jeeps = []; let beams = null, seen = null, turnN = 0, calmF = 0, planT = 0, talkT = 0, calm = 0;
  const ROUTES = [[[1080, 640], [1330, 760], [1230, 1040], [1000, 930]], [[760, 900], [980, 1090], [860, 1330], [660, 1180]], [[1420, 800], [1480, 1080], [1240, 1290], [1180, 1080]], [[900, 1360], [1080, 1420], [1000, 1180], [780, 1300]]];
  const FRESH = () => ({ state: 'roam', att: 0, daze: 0, busy: 0, lost: 0, tx: 0, tz: 0, wait: 0, role: 'tail', side: 1, wind: 1, spun: 0, ram: 0, cool: 0, by: 0, blk: 0, sweep: 0, blip: 0, rest: 0, tired: 0, vx: 0, vz: 0, late: 0, seek: 0 });
  function init(n) { for (let i = 0; i < n; i++) jeeps.push(Object.assign(new Rider('jeep', { off: true, push: 12.5, turn: 2.75 }), FRESH(), { route: ROUTES[i % 4], w: 0, id: i, side: i % 2 ? 1 : -1 })); initBeams(n); }
  /** Set a jeep down. state: roam, check or chase. */
  function put(j, x, z, yaw, state, v = 0) { Object.assign(j, FRESH(), { x, z, yaw, v, state, off: false, att: state === 'chase' ? 1 : 0, steer: 0, y: LAND.y(x, z), side: j.id % 2 ? 1 : -1 }); }
  /** Send this jeep to look at a place. */
  const check = (j, x, z) => { if (j.off) return; j.state = 'check'; j.tx = x; j.tz = z; j.wait = 2.6; j.blip = 1.2; };
  /** Called in over the radio: drive straight at the gang's dust until it sees them. */
  const send = (j, T) => { check(j, T.x, T.z); j.seek = 16; j.wait = 1; };
  /** How far a jeep can notice you, in metres. o: { gang, extra, dust 0..1, film, wet, still }. */
  function notice(o) { return (tune.see_base + tune.see_friend * o.gang + o.extra + tune.see_dust * o.dust + (o.film ? tune.see_film : 0)) * (o.still ? .55 : 1) * (o.wet ? .7 : 1); }
  /** One of them says something on the radio, now and then. */
  function radio(kind, must) { if (talkT > 0 && !must) return; const L = window.LINES && LINES.radio && LINES.radio[kind]; if (!L || !L.length) return; talkT = 7; const [who, line] = L[Math.floor(rng() * L.length)]; HUD.say(who, line, 1.6 + line.length * .035, 'radio'); SND.play('radio'); }
  /** Shoved, or hit from the side: a full spin in its own dust, then it needs a moment. */
  function spin(j, nx, nz, hard) { if (j.spun > 0) return false; j.spun = 3.4 + hard * .08; j.sv = (rng() < .5 ? -1 : 1) * (5.5 + Math.min(5, hard * .35)); j.vx = Math.sin(j.yaw) * j.v * .6 + nx * hard * .8; j.vz = Math.cos(j.yaw) * j.v * .6 + nz * hard * .8; j.wind = Math.max(0, j.wind - .35); j.ram = 0; return true; }
  const active = j => !j.off && j.state === 'chase' && !(j.spun > 0) && !(j.daze > 0) && !(j.busy > 0);

  /** Every so often the jeeps that chase share out the jobs: one behind, one beside, one to cut you off, one on your last friend. */
  function plan(w) {
    const { T, gang } = w, on = jeeps.filter(active).sort((a, b) => a.dist(T) - b.dist(T)), slow = T.speed < 9, jobs = slow ? ['front', 'left', 'right', 'tail'] : on.length === 1 ? [on[0].late > 9 ? 'cut' : 'side'] : on.length === 2 ? ['side', 'cut'] : on.length === 3 ? ['side', 'cut', 'tail'] : ['side', 'cut', 'tail', 'cut'];
    turnN++; const last = gang[gang.length - 1]; on.forEach(j => { if (j.blk) j.keep = 1; else j.keep = 0; }); if (last && !slow && !w.free && on.length && last.dist(T) < 80 && calmF <= 0 && on[0].late > 4) { if (on.length > 2) jobs[on.length - 1] = 'friend'; else if (turnN % 3 === 0 && (on.length > 1 || on[0].late > 6)) jobs[on.length - 1] = 'friend'; } on.forEach((j, i) => { if (j.keep) return; if (jobs[i] === 'cut' && on.some(q => q !== j && q.keep)) jobs[i] = 'side'; j.role = jobs[i]; }); planT = slow ? .8 : on.some(j => j.blk || j.ram > 0) ? 1.2 : 3;
  }
  /** Where a chasing jeep wants to be, and how fast. */
  function hunt(j, dt, w) {
    const { T, gang } = w, sp = T.speed, h = sp > 3 ? Math.atan2(T.vx, T.vz) : T.yaw, s = Math.sin(h), c = Math.cos(h), dx = j.x - T.x, dz = j.z - T.z, ahead = dx * s + dz * c, left = dx * c - dz * s, d = H(dx, dz), at = (f, l) => [T.x + s * f + c * l, T.z + c * f - s * l]; let to, want;
    const strong = j.wind > 0, far = d > 130 ? 1.14 : d > 60 ? 1.06 : 1, top = w.top * (strong ? far : Math.max(.62, .84 - (j.tired || 0) * tune.tire_out)) * (LAND.wet(j.x, j.z) > .5 ? .80 : 1); j.cool = Math.max(0, j.cool - dt); if (Math.abs(ahead) < 7) j.side = left >= 0 ? 1 : -1;
    if (j.role === 'friend' && gang.length && gang[gang.length - 1].dist(T) < 110) { const g = gang[gang.length - 1], q = j.dist(g); to = [g.x + Math.sin(g.yaw) * (g.v * .3 + 2), g.z + Math.cos(g.yaw) * (g.v * .3 + 2)]; want = q > 24 ? top : g.v + (q > 7 ? 5 : 0); j.on = g; return [to, want]; } j.on = null;
    if (sp < 9) { const q = { front: [6.4, 0], left: [1, 5], right: [1, -5], tail: [-6.2, 0] }[j.role] || [-6.2, 2]; to = at(...q); const e = H(to[0] - j.x, to[1] - j.z); return [to, Math.min(top, sp + e * 1.5 - (e < 2 ? 3 : 0))]; }
    if (j.role === 'cut') { // race to a point on your road ahead, then slow down across it
      if (!j.blk && ahead > 19 && ahead < 60 && Math.abs(left) < 22) { j.blk = 1; j.by = 0; radio('cutOff'); } if (j.blk) { j.by += dt; to = at(ahead + 24, left * Math.max(0, .75 - j.by * .9)); want = Math.max(7, sp * (.84 - .07 * j.by)); if (ahead < 3 || j.by > 5) { j.blk = 0; j.by = 0; j.role = 'side'; } return [to, want]; }
      j.by = 0; const t = clamp(d / 26, .9, 3.4); to = at(sp * t * .75 + 24, j.side * (ahead > -4 ? 9 : 13)); return [to, top * 1.05];
    }
    if (j.role === 'side') { // alongside, then a swing into your door
      const near = Math.abs(ahead) < 5 && Math.abs(left) < 7.5; if (j.ram > 0) { j.ram -= dt; to = at(8, -j.side * 1.5); want = sp + 3; if (j.ram <= 0) j.cool = 2.6 + rng() * 1.6; return [to, want]; } j.by = near ? j.by + dt : Math.max(0, j.by - dt); if (near && j.by > .7 && j.cool <= 0) { j.ram = .75; j.by = 0; } const e = -ahead; to = at(Math.max(6, sp * .5), j.side * (j.cool > 0 ? 7 : 4.6)); return [to, Math.min(top * 1.04, sp + clamp(e * .8, -7, 14))];
    }
    // behind: closes up and taps the back corner
    if (j.ram > 0) { j.ram -= dt; to = at(3, j.side * 1.1); if (j.ram <= 0) j.cool = 2.8 + rng() * 2; return [to, sp + 9]; } if (d < 13 && ahead < -4 && Math.abs(left) < 3.5 && j.cool <= 0) j.ram = .9; to = at(-6, j.side * (j.cool > 0 ? 3.4 : 1.4)); return [to, d > 16 ? top : Math.min(top, sp + clamp((-ahead - 8) * 1.2, -5, 8))];
  }
  /** One jeep, one step. */
  function step(j, dt, w) {
    if (j.off) return; const { T, gang } = w, near = PLACES.solids.filter(s => !s.brush && Math.abs(s.x - j.x) < 45 && Math.abs(s.z - j.z) < 45), tail = gang[gang.length - 1], d = H(j.x - T.x, j.z - T.z), dt2 = tail && !w.free ? Math.min(d, j.dist(tail)) : d; for (const o of jeeps) if (o !== j && !o.off && o.dist(j) < 11) near.push({ x: o.x, z: o.z, r: 1.5 });
    let slow = 99; for (const a of w.animals) { const dx = a.x - j.x, dz = a.z - j.z; if (dx * dx + dz * dz < 420 && dx * Math.sin(j.yaw) + dz * Math.cos(j.yaw) > -2) { slow = 7; near.push({ x: a.x, z: a.z, r: 2 }); if (j.state === 'chase' && !(j.said > 0)) { j.said = 9; radio('camel'); } } } j.said = Math.max(0, (j.said || 0) - dt); j.blip = Math.max(0, j.blip - dt); // they brake for every animal
    if (j.spun > 0) { j.spun -= dt; const k = Math.exp(-dt * 1.5); j.vx *= k; j.vz *= k; j.sv *= Math.exp(-dt * .9); j.yaw += j.sv * dt; j.x += j.vx * dt; j.z += j.vz * dt; j.v = 0; j.steer = Math.sign(j.sv); j.sit(dt); j.roll += j.sv * .02; if (rng() < dt * 46) THINGS.puff(j.x + (rng() - .5) * 3.4, .3, j.z + (rng() - .5) * 3.4, { size: 1.1 + rng(), life: 2.4 + rng() * 1.6, thick: .5, white: .4, vx: j.vx * .3 + (rng() - .5) * 5, vz: j.vz * .3 + (rng() - .5) * 5, vy: 1.6, grow: 3 }); return; }
    if (j.daze > 0) { j.daze -= dt; j.att = 0; j.go(dt, j.x + Math.sin(j.yaw + 1.3) * 9, j.z + Math.cos(j.yaw + 1.3) * 9, 5, near); if (j.daze <= 0) { j.state = 'roam'; if (seen) search(j); } return; }
    if (j.busy > 0) { j.busy -= dt; j.att = 0; j.go(dt, j.x + Math.sin(j.yaw) * 9, j.z + Math.cos(j.yaw) * 9, 0); if (j.busy <= 0) j.state = 'roam'; return; }
    const s = w.sight * (j.seek > 0 ? 1.45 : 1); j.range = s; const hid = w.hidden && d > 46; // up close they believe their own eyes, not the photo
    if (j.rest > 0) { j.rest -= dt; j.att = 0; } // gave up: out of breath, cannot chase again yet
    if (j.state !== 'chase' && !(j.rest > 0)) { // a warning fills before you are truly seen
      const dx = T.x - j.x, dz = T.z - j.z, front = (dx * Math.sin(j.yaw) + dz * Math.cos(j.yaw)) / (dt2 + 1), reach = s * (front > .15 ? 1 : .5); j.att = clamp(j.att + dt * (!hid && dt2 < reach ? tune.see_speed * (1.35 - dt2 / reach) : -.28), 0, 1);
      if (j.att >= 1) { if (jeeps.filter(q => q.state === 'chase' && !q.off).length < w.most) { spot(j, w); } else { j.att = .9; j.state = 'check'; j.tx = T.x + T.vx * 3; j.tz = T.z + T.vz * 3; j.wait = 1; } } else if (j.att > .45 && j.state === 'roam') { check(j, T.x, T.z); }
    }
    if (j.state === 'chase') {
      j.att = 1; j.late += dt; if (!w.free) j.wind = Math.max(0, j.wind - dt / tune.chase_time); j.tired = j.wind > 0 ? 0 : (j.tired || 0) + dt; const [to, want] = hunt(j, dt, w), old = j.turn; j.turn = d < 45 ? 3.3 : 2.75; j.go(dt, to[0], to[1], Math.min(slow === 99 ? 99 : 12, want), near.filter(o => o.r > 1.5 || o.r === 2)); j.turn = old;
      j.lost = hid || d > (w.live ? s * 6 : Math.min(s * 1.3, tune.lose_reach)) || (j.wind <= 0 && d > Math.max(11, 40 - j.tired * 2)) ? j.lost + dt * (hid ? 3 : 1) : Math.max(0, j.lost - dt * 2); if (d < 160) seen = { x: T.x, z: T.z, vx: T.vx, vz: T.vz };
      if (j.lost > tune.lose_time) { j.att = 0; if (!w.free) j.rest = tune.rest_time; search(j); if (!jeeps.some(q => q !== j && !q.off && q.state === 'chase')) { if (!w.free) for (const q of jeeps) q.rest = Math.max(q.rest || 0, tune.rest_time * .6); w.onLose(j); radio('loses', true); } } return;
    }
    if (j.state === 'search') { // round and round the last place they saw you, lamps sweeping
      j.wait -= dt; j.sa += dt * 14 / j.sr; j.sr += dt * 2.4; const x = j.tx + Math.sin(j.sa) * j.sr, z = j.tz + Math.cos(j.sa) * j.sr; j.go(dt, x, z, Math.min(slow, j.rest > 0 ? 14 : 21), near); if (j.wait < 0) j.state = 'roam';
    } else if (j.state === 'check') { if (j.seek > 0) { j.seek -= dt; if (hid) j.seek = 0; else { j.tx = T.x + T.vx * 1.5; j.tz = T.z + T.vz * 1.5; } } const q = H(j.tx - j.x, j.tz - j.z); j.go(dt, j.tx, j.tz, q < 12 ? 0 : Math.min(slow, j.seek > 0 ? 35 : q > 60 ? 29 : 21), near); if (q < 14 && (j.wait -= dt) < 0) { if (seen && rng() < .5) search(j); else j.state = 'roam'; } }
    else { const p = j.route[j.w]; if (j.go(dt, p[0], p[1], Math.min(slow, 16), near) < 14) j.w = (j.w + 1) % j.route.length; }
  }
  function search(j) { j.state = 'search'; j.wait = 15; j.att = 0; j.rest = Math.max(j.rest || 0, 4); const k = seen || { x: j.x, z: j.z, vx: 0, vz: 0 }; j.tx = k.x + k.vx * 3; j.tz = k.z + k.vz * 3; j.sa = Math.atan2(j.x - j.tx, j.z - j.tz); j.sr = 24 + j.id * 14; }
  /** Seen. This one gives chase and calls the others over. */
  function spot(j, w) { j.state = 'chase'; j.lost = 0; j.late = 0; j.wind = 1; j.tired = 0; j.role = 'side'; planT = Math.min(planT, .4); w.onSeen(j); radio('spots', true); const { T } = w; for (const o of jeeps) if (o !== j && !o.off && !(o.rest > 0) && o.state !== 'chase' && o.dist(T) < 700) check(o, T.x + T.vx * 6, T.z + T.vz * 6); }
  /** All of them. w: { T, gang, animals, sight, hidden, live (the drone gives you away), free, most (how many may chase), top, onSeen, onLose, onFear(friend, 0..1), onScare(j, friend), onPin(0..1), onCaught }. */
  let pin = 0; function run(dt, w) {
    const { T, gang } = w; talkT = Math.max(0, talkT - dt); calmF = Math.max(0, calmF - dt); if ((planT -= dt) <= 0) plan(w); for (const j of jeeps) step(j, dt, w); let hot = 0, close = 0; for (const j of jeeps) { if (!active(j)) continue; hot++; const d = j.dist(T); if (d < 9) close++; }
    if (hot && talkT <= 0) radio(pin > .3 ? 'boxIn' : 'chase'); // your last friend: stay near him long enough and he panics
    const g = !w.free && gang[gang.length - 1]; for (const r of gang) { const j = r === g && jeeps.find(q => active(q) && q.dist(r) < 8); const was = r.fear || 0; r.fear = clamp(was + dt * (j ? 1 / tune.scare_time : -.22), 0, 1); if (j && was < .12 && r.fear >= .12) w.onFear(r); if (r.fear >= 1) { r.fear = 0; j.busy = 5; calmF = 14; w.onScare(j, r); break; } }
    pin = clamp(pin + dt * (close && T.speed < 8 ? (close > 1 ? 1 : .52) * tune.box_speed * (1.15 - T.speed / 9) : -.8), 0, 1); w.onPin(pin, close); if (pin >= 1) { pin = 0; w.onCaught(); }
  }
  function reset() { pin = 0; seen = null; planT = 0; talkT = 2; }

  // ---- the festival lamp on the roof: warm light that sweeps, and swings onto you once they have seen you -------------------------------------------------
  function initBeams(n) {
    const g = new THREE.CylinderGeometry(1, .028, 1, 28, 1, true); g.translate(0, .5, 0); g.rotateX(Math.PI / 2); g.setAttribute('aK', new THREE.InstancedBufferAttribute(new Float32Array(n), 1));
    beams = new THREE.InstancedMesh(g, new THREE.ShaderMaterial({ transparent: true, depthWrite: false, side: THREE.DoubleSide, blending: THREE.AdditiveBlending, fog: false, vertexShader: 'attribute float aK; varying float vL, vK; varying vec3 vN, vV; void main(){ vL = position.z; vK = aK; vec4 m = modelViewMatrix * instanceMatrix * vec4(position, 1.0); vN = normalize(mat3(modelViewMatrix) * mat3(instanceMatrix) * vec3(position.xy, 0.0)); vV = normalize(-m.xyz); gl_Position = projectionMatrix * m; }',
      fragmentShader: 'varying float vL, vK; varying vec3 vN, vV; void main(){ float e = pow(abs(dot(normalize(vN), vV)), 2.2); float a = e * pow(max(1.0 - vL, 0.0), 1.7) * smoothstep(0.0, 0.03, vL) * vK; gl_FragColor = vec4(vec3(1.0, 0.80, 0.48) * a, 1.0); }' }), n); beams.frustumCulled = false; beams.renderOrder = 6; beams.castShadow = false; GFX.scene.add(beams); GFX.mirror.hide.push(beams);
  }
  const M = new THREE.Matrix4(), q = new THREE.Quaternion(), e = new THREE.Euler(0, 0, 0, 'YXZ'), p = new THREE.Vector3(), sc = new THREE.Vector3();
  /** Point every roof lamp for this picture. */
  function draw(T, dusk) {
    let n = 0; const k = beams.geometry.attributes.aK, t = GFX.U.uTime.value; for (const j of jeeps) {
      if (j.off || j.spun > 0) continue; const hot = j.state === 'chase', look = hot || j.att > .45, sw = j.state === 'roam' ? Math.sin(t * .8 + j.id * 2) * .55 : Math.sin(t * 1.5 + j.id * 2) * 1.35, want = look ? wrap(Math.atan2(T.x - j.x, T.z - j.z) - j.yaw) : sw; j.sweep += wrap(want - j.sweep) * .09; const far = look ? clamp(j.dist(T) * 1.15, 14, 74) : 56, y = j.y + 2.2;
      M.compose(p.set(j.x - Math.sin(j.yaw) * .2, y, j.z - Math.cos(j.yaw) * .2), q.setFromEuler(e.set(Math.atan2(y - .3, far) * .92, j.yaw + j.sweep, 0)), sc.set(far * .105, far * .105, far)); beams.setMatrixAt(n, M); k.setX(n, (hot ? .75 : j.state === 'roam' ? .55 : 1.0) * dusk); n++;
    } beams.count = n; beams.visible = n > 0; beams.instanceMatrix.needsUpdate = k.needsUpdate = true;
  }
  return { jeeps, init, put, check, send, notice, run, spin, active, radio, draw, reset, search, get pin() { return pin; } };
})();
