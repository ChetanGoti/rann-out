// Everything else alive: people who sway and step out of the way, wild ass herds, owls, the drone, kites and lamps.
'use strict';
const LIFE = (() => {
  const { scene, U, finish, Q } = GFX, V = (x = 0, y = 0, z = 0) => new THREE.Vector3(x, y, z), wrap = a => Math.atan2(Math.sin(a), Math.cos(a)), M = new THREE.Matrix4(), q = new THREE.Quaternion(), e = new THREE.Euler(0, 0, 0, 'YXZ'), p = V(), s1 = V(1, 1, 1);
  // ---- people: one sculpted pose each, set moving in the drawing -----------------------------------------
  const SWAY = { vertexShader: { '#include <common>': '#include <common>\nattribute vec2 aSway; uniform float uTime;', '#include <begin_vertex>': 'vec3 transformed = position; { float t = uTime * 7.4 + aSway.x, k = aSway.y, h = clamp(position.y, 0.0, 2.0); transformed.y += abs(sin(t)) * 0.075 * k * min(1.0, h * 3.0 + 0.4); float a = sin(t * 0.5) * 0.42 * k + sin(uTime * 0.7 + aSway.x) * 0.05; transformed.xz = mat2(cos(a), sin(a), -sin(a), cos(a)) * transformed.xz; transformed.x += sin(t + 0.7) * 0.045 * h * k; transformed.z += sin(uTime * 1.1 + aSway.x) * 0.008 * h; }' } };
  const folk = [], pose = {}; let owlS, owlF, droneM;
  function initFolk() {
    const L = THINGS.lin, std = THINGS.std, mats = { folk: std({ roughness: .92 }, { ...THINGS.LAMPLIT(THINGS.RIM('1.0')), ...SWAY }, null, 'folk'), steel: std({ color: L(.7, .7, .72), roughness: .25, metalness: .9 }, SWAY, null, 'folk2'), wood: std({ color: L(.36, .22, .12), roughness: .8 }, SWAY, null, 'folk2'), dark: std({ color: L(.03, .03, .03), roughness: .5 }, SWAY, null, 'folk2'), glow: std({ color: 0, emissive: L(1, .92, .8), emissiveIntensity: 1.6, vertexColors: false }, SWAY, null, 'folk3') };
    THINGS.MODEL.people.scene.traverse(o => { if (!o.isMesh) return; const n = /^(dance|worker)_[abc]|^[a-z]+/.exec(o.name)[0], cap = /dance|clap|wave/.test(n) ? 24 : 6, g = o.geometry.clone(); g.setAttribute('aSway', new THREE.InstancedBufferAttribute(new Float32Array(cap * 2), 2)); const m = new THREE.InstancedMesh(g, mats[o.userData.mat], cap); m.count = 0; m.frustumCulled = false; m.castShadow = m.receiveShadow = true; scene.add(m); (pose[n] ||= { list: [], cap, n: 0 }).list.push(m); });
  }
  /** Someone standing here. amp: how much they dance (0 still .. 1 garba). */
  const ALIAS = { mithi: 'worker_b', dj: 'dance_c', lelo: 'wave', tank: 'clap', friend_a: 'wave', friend_b: 'clap', boss: 'clap' }; function person(kind, x, z, yaw, amp = .1, o = {}) { const f = { kind, x, z, hx: x, hz: z, yaw, amp, ph: rng() * 6.283, s: .94 + rng() * .12, y: LAND.y(x, z), up: o.up || 0, vx: 0, vz: 0, ...o }; folk.push(f); return f; }
  /** Send these people home for good, so the list never grows. */
  function drop(list) { for (const f of list) { f.off = true; const i = folk.indexOf(f); if (i >= 0) folk.splice(i, 1); } }
  /** People see a truck coming and step aside. Nobody is ever hit. */
  function stepFolk(dt, T, trucks = []) {
    const s = Math.sin(T.yaw), c = Math.cos(T.yaw), sp = T.speed, V = trucks.filter(r => !r.off && Math.hypot(r.x - T.x, r.z - T.z) < 90);
    for (const f of folk) {
      if (f.on || f.stay || f.off || f.up > 1) continue; const dx = f.x - T.x, dz = f.z - T.z, d2 = dx * dx + dz * dz; if (d2 > 3600) { f.x = f.hx; f.z = f.hz; f.act = null; continue; } const ox = f.x, oz = f.z; const F = dx * s + dz * c, l = dx * c - dz * s, side = l >= 0 ? 1 : -1; let k = 0;
      if (F > -3.4 && F < 4 + sp * .75 && Math.abs(l) < 2.6) k = 1; if (k) { const v = 5.5 + sp * .16; f.x += c * side * v * dt; f.z -= s * side * v * dt; f.jump = .5; if (F > -2.9 && F < 2.9 && Math.abs(l) < 1.35) { f.x += c * side * (1.35 - Math.abs(l)); f.z -= s * side * (1.35 - Math.abs(l)); } }
      else { let out = 0; for (const r of V) { const rx = f.x - r.x, rz = f.z - r.z; if (rx * rx + rz * rz > 900) continue; const rs = Math.sin(r.yaw), rc = Math.cos(r.yaw), v = Math.abs(r.v || 0), a = (rx * rs + rz * rc) * ((r.v || 0) < 0 ? -1 : 1), b = rx * rc - rz * rs, e = b >= 0 ? 1 : -1; if (a < -3.1 || a > 3.3 + v * .8 || Math.abs(b) > 1.9) continue; const go = Math.min(2 - Math.abs(b), (2.2 + v * .3) * dt); f.x += rc * e * go; f.z -= rs * e * go; if (Math.abs(a) < 2.8 && Math.abs(b) < 1.3) { f.x += rc * e * (1.3 - Math.abs(b)); f.z -= rs * e * (1.3 - Math.abs(b)); } if (v < 1) { f.hx = f.x; f.hz = f.z; } out = 1; f.wary = 1.5; } f.wary = Math.max(0, (f.wary || 0) - dt); if (!out && !(f.wary > 0) && d2 > 64) { const hx = f.hx - f.x, hz = f.hz - f.z, hd = Math.hypot(hx, hz), v = Math.min(hd, 1.35 * dt); if (hd > .04) { f.x += hx / hd * v; f.z += hz / hd * v; } } } f.jump = Math.max(0, (f.jump || 0) - dt);
      const mx = f.x - ox, mz = f.z - oz, mv = Math.hypot(mx, mz) / dt; f.act = mv > 2.6 ? 'run' : mv > .35 ? 'walk' : f.jump > .3 ? f.act : null; if (mv > .35) { f.face = f.face ?? f.yaw; f.face += Math.max(-9 * dt, Math.min(9 * dt, wrap(Math.atan2(mx, mz) - f.face))); } else if (f.face != null) { const a = wrap(f.yaw - f.face); f.face += Math.max(-4 * dt, Math.min(4 * dt, a)); if (Math.abs(a) < .05) f.face = null; }
    }
  }
  function drawFolk() {
    const cam = GFX.camera, fx = -cam.matrixWorld.elements[8], fz = -cam.matrixWorld.elements[10]; for (const k in pose) pose[k].n = 0; CROWD.begin();
    for (const f of folk) { if (f.off || (f.on && f.on.off)) continue; if (f.on) { const o = f.on, s = Math.sin(o.yaw + (o.skew || 0)), c = Math.cos(o.yaw + (o.skew || 0)), [l, h, w] = f.at; f.x = o.x + c * l + s * w; f.z = o.z - s * l + c * w; f.y = (o.y || 0) + h + (o.heave || 0) * 1.5 + (o.jig || 0) - w * Math.sin(o.tilt || 0); f.yaw = o.yaw + (o.skew || 0) + (f.turn || 0); } const dx = f.x - cam.position.x, dz = f.z - cam.position.z, d = Math.hypot(dx, dz), ahead = dx * fx + dz * fz, real = CROWD.has(f.kind); if (d > 260 || ahead < -4) continue; M.compose(p.set(f.x, f.y + f.up + (real ? 0 : Math.sin((f.jump || 0) * 6.283) * .22), f.z), q.setFromEuler(f.on ? e.set(f.on.pitch || 0, f.yaw, 0) : e.set(0, real && f.face != null ? f.face : f.yaw, 0)), s1.setScalar(f.s)); if (real) { CROWD.put(f, M, d, ahead, dx * fz - dz * fx, f.on ? Math.min(1, (f.on.v || f.on.speed || 0) / 26) : .12); continue; } const P = pose[f.kind] || pose[ALIAS[f.kind]]; if (P.n >= P.cap) continue; for (const m of P.list) { m.setMatrixAt(P.n, M); const a = m.geometry.attributes.aSway; a.setXY(P.n, f.ph, f.amp); } P.n++; }
    for (const k in pose) for (const m of pose[k].list) { m.visible = pose[k].n > 0; m.count = pose[k].n; if (m.count) m.instanceMatrix.needsUpdate = m.geometry.attributes.aSway.needsUpdate = true; } s1.setScalar(1); CROWD.end();
  }

  // ---- wild asses: herds that graze, then stream away across the salt -------------------------------------
  const herds = [];
  /** A herd of n that runs along path [[x, z], ...] when a truck comes within `shy` metres. */
  function herd(path, n, o = {}) {
    const h = { path, seg: 0, x: path[0][0], z: path[0][1], yaw: 0, v: 0, shy: o.shy || 85, always: !!o.always, m: [], go: 0 }; if (path[1]) h.yaw = Math.atan2(path[1][0] - h.x, path[1][1] - h.z);
    for (let i = 0; i < n; i++) { const g = THINGS.cloneSkinned(THINGS.MODEL.ass.scene), root = new THREE.Group(); root.add(g); root.scale.setScalar(.92 + rng() * .16 - (i === n - 1 ? .18 : 0)); scene.add(root); const mix = new THREE.AnimationMixer(g), clip = k => mix.clipAction(THINGS.MODEL.ass.animations.find(a => a.name.startsWith(k))), run = clip('gallop'), idle = clip('idle'); run.play(); idle.play(); run.time = rng(); idle.time = rng() * 7; h.m.push({ root, mix, run, idle, ox: (rng() - .5) * 11, oz: -i * 2.6 - rng() * 2, x: h.x + (rng() - .5) * 14, z: h.z + (rng() - .5) * 14, yaw: rng() * 6.283, k: 0, r: .75, swerve: 0, ph: rng() * 6 }); }
    herds.push(h); return h;
  }
  function stepHerds(dt, T) {
    const cam = GFX.camera.position;
    for (const h of herds) {
      const near = h.m.reduce((d, m) => Math.min(d, Math.hypot(m.x - T.x, m.z - T.z)), 1e9), far = Math.hypot(h.m[0].x - cam.x, h.m[0].z - cam.z) > 620; for (const m of h.m) m.root.visible = !far; if (far) continue;
      if (!h.calm && (h.always || near < h.shy)) h.go = 5; if (h.calm) h.go = 0; h.go = Math.max(0, h.go - dt); const running = h.go > 0; h.v += ((running ? h.pace || 13.5 : 0) - h.v) * Math.min(1, dt * 1.2);
      if (running) { const t = h.path[(h.seg + 1) % h.path.length], a = wrap(Math.atan2(t[0] - h.x, t[1] - h.z) - h.yaw); h.yaw += Math.max(-1.1 * dt, Math.min(1.1 * dt, a)); if (Math.hypot(t[0] - h.x, t[1] - h.z) < 16) h.seg = (h.seg + 1) % h.path.length; } h.x += Math.sin(h.yaw) * h.v * dt; h.z += Math.cos(h.yaw) * h.v * dt; const s = Math.sin(h.yaw), c = Math.cos(h.yaw), ts = Math.sin(T.yaw), tc = Math.cos(T.yaw);
      for (const m of h.m) {
        const dx = m.x - T.x, dz = m.z - T.z, f = dx * ts + dz * tc, l = dx * tc - dz * ts; if (f > -2 && f < 5 + T.speed * .55 && Math.abs(l) < 4.5) m.swerve = .55 * (l >= 0 ? 1 : -1); m.swerve *= Math.exp(-dt * 1.4);
        const tx = h.x + s * m.oz + c * m.ox, tz = h.z + c * m.oz - s * m.ox, D = Math.hypot(tx - m.x, tz - m.z), want = running || D > 14 ? Math.min((h.pace || 13.5) + 3, h.v + D * .5) : 0; m.k += ((want > 2 ? 1 : 0) - m.k) * Math.min(1, dt * 3); if (want > 2 || Math.abs(m.swerve) > .1) { let ya = Math.atan2(tx - m.x, tz - m.z); if (Math.abs(m.swerve) > .1) ya = Math.atan2(tc * Math.sign(m.swerve) + ts * .5, -ts * Math.sign(m.swerve) + tc * .5); m.yaw += Math.max(-3.2 * dt, Math.min(3.2 * dt, wrap(ya - m.yaw))); const v = Math.max(want, Math.abs(m.swerve) * 18) * Math.max(.3, m.k); m.x += Math.sin(m.yaw) * v * dt; m.z += Math.cos(m.yaw) * v * dt; m.v = v; if (rng() < dt * 5 && LAND.wet(m.x, m.z) < .4) THINGS.puff(m.x, .15, m.z, { size: .5, life: 1.8, thick: .22, white: .35, vx: rng() - .5, vz: rng() - .5, vy: .6, grow: 1.6 }); } else m.v = 0;
        m.run.setEffectiveWeight(m.k); m.idle.setEffectiveWeight(1 - m.k); m.run.timeScale = .75 + (m.v || 0) * .035; m.mix.update(dt); m.root.position.set(m.x, LAND.y(m.x, m.z), m.z); m.root.rotation.y = m.yaw;
      }
    }
  }

  // ---- owls: low and slow over the salt at dusk --------------------------------------------------------------
  const owls = []; const owl = (x, z, r, o = {}) => { owls.push({ cx: x, cz: z, r, ph: rng() * 6.283, x, z, y: 1.4, up: 0, sit: !!o.sit, h: o.h || 0, yaw: rng() * 6.283 }); };
  function initOwls(n = 16) {
    const g = k => { let r; THINGS.MODEL.props.scene.traverse(o => { if (o.isMesh && (o.name === k || o.parent.name === k)) r = o; }); return r.geometry; }; owlS = new THREE.InstancedMesh(g('owl'), THINGS.MAT.bird, n); const fg = g('owlfly').clone(); fg.setAttribute('aFlap', new THREE.InstancedBufferAttribute(new Float32Array(n), 1)); owlF = new THREE.InstancedMesh(fg, THINGS.flap, n); for (const m of [owlS, owlF]) { m.frustumCulled = false; m.castShadow = true; scene.add(m); }
  }
  function stepOwls(dt, T) {
    let a = 0, b = 0; const fl = owlF.geometry.attributes.aFlap;
    for (const o of owls) {
      const d = Math.hypot(o.x - T.x, o.z - T.z); if (d > 500) continue; if (d < 9 + T.speed * .42 && !o.up) o.up = .01; if (o.up) { o.up += dt; if (o.up > 9 && d > 60) o.up = 0; }
      if (o.sit && !o.up) { o.x = o.cx; o.z = o.cz; o.y = o.h; M.compose(p.set(o.x, o.y, o.z), q.setFromEuler(e.set(0, o.yaw + Math.sin(U.uTime.value * .5 + o.ph) * .5, 0)), s1.setScalar(1.25)); owlS.setMatrixAt(a++, M); continue; }
      o.ph += dt * 5.2 / o.r; const nx = o.cx + Math.sin(o.ph) * o.r, nz = o.cz + Math.sin(o.ph * 2) * o.r * .45; o.yaw = Math.atan2(nx - o.x, nz - o.z) || o.yaw; o.x = nx; o.z = nz; o.y += ((o.up ? Math.min(7.5, 1.2 + o.up * 5) : 1.15 + Math.sin(U.uTime.value * .9 + o.r) * .45) - o.y) * Math.min(1, dt * 2.6);
      fl.array[b] = U.uTime.value * (o.up && o.up < 2 ? 11 : 6.5) + o.r; M.compose(p.set(o.x, o.y, o.z), q.setFromEuler(e.set(o.up && o.up < 1.5 ? -.35 : 0, o.yaw, Math.cos(o.ph) * .2)), s1.setScalar(1.35)); owlF.setMatrixAt(b++, M);
    }
    owlS.count = a; owlF.count = b; owlS.visible = a > 0; owlF.visible = b > 0; owlS.instanceMatrix.needsUpdate = owlF.instanceMatrix.needsUpdate = fl.needsUpdate = true; s1.setScalar(1);
  }

  // ---- lights that glow in the air: lamps, party lights, camera flashes ----------------------------------
  const GN = 280, gp = new Float32Array(GN * 4), gc = new Float32Array(GN * 4); let gn = 0, glows;
  function initGlow() {
    const g = new THREE.InstancedBufferGeometry(); g.setAttribute('position', new THREE.BufferAttribute(new Float32Array([-1, -1, 0, 1, -1, 0, 1, 1, 0, -1, 1, 0]), 3)); g.setIndex([0, 1, 2, 0, 2, 3]); g.setAttribute('aP', new THREE.InstancedBufferAttribute(gp, 4)); g.setAttribute('aC', new THREE.InstancedBufferAttribute(gc, 4));
    glows = new THREE.Mesh(g, new THREE.ShaderMaterial({ transparent: true, depthWrite: false, fog: false, blending: THREE.AdditiveBlending, vertexShader: 'attribute vec4 aP, aC; varying vec2 v; varying vec4 c; void main(){ v = position.xy; c = aC; vec4 m = viewMatrix * vec4(aP.xyz, 1.0); float s = max(aP.w, -m.z * aC.w); m.z += min(0.5, -m.z * 0.1); m.xy += position.xy * s; gl_Position = projectionMatrix * m; }', fragmentShader: 'varying vec2 v; varying vec4 c; void main(){ float r = length(v); float a = pow(max(0.0, 1.0 - r), 2.6) * 0.55 + pow(max(0.0, 1.0 - r * 4.0), 1.5) * 1.4 + pow(max(0.0, 1.0 - abs(v.y) * 26.0), 2.0) * pow(max(0.0, 1.0 - abs(v.x)), 3.0) * 0.5; gl_FragColor = vec4(c.rgb * a, 1.0); }' })); glows.frustumCulled = false; glows.renderOrder = 6; scene.add(glows);
  }
  /** A light at x, y, z. size in metres; far: the least it may shrink to, so a lamp shows from a long way off. */
  function glow(x, y, z, size, r, g, b, far = 0) { if (gn >= GN) return; gp.set([x, y, z, size], gn * 4); gc.set([r, g, b, far], gn * 4); gn++; }
  function endGlow() { glows.geometry.instanceCount = gn; glows.visible = gn > 0; glows.geometry.attributes.aP.needsUpdate = glows.geometry.attributes.aC.needsUpdate = true; gn = 0; }

  // ---- the drone and the kites -----------------------------------------------------------------------------------
  const drone = { on: false, x: 0, y: 6, z: 0, yaw: 0 }, kites = [];
  function initSky() { droneM = new THREE.Group(); const n = THINGS.node('props', 'drone'); droneM.add(n); droneM.scale.setScalar(2.1); scene.add(droneM); droneM.visible = false; }
  function kite(x, z, h, c) {
    const g = new THREE.BufferGeometry(), u0 = c / 8 + .01, u1 = (c + 1) / 8 - .01, um = (u0 + u1) / 2; g.setAttribute('position', new THREE.Float32BufferAttribute([0, .75, 0, .62, .1, .06, 0, -.75, 0, -.62, .1, .06], 3)); g.setAttribute('normal', new THREE.Float32BufferAttribute([0, 0, 1, 0, 0, 1, 0, 0, 1, 0, 0, 1], 3)); g.setAttribute('uv', new THREE.Float32BufferAttribute([um, .495, u1, .42, um, .265, u0, .42], 2)); g.setAttribute('color', new THREE.Float32BufferAttribute(new Array(12).fill(1), 3)); g.setIndex([0, 3, 1, 1, 3, 2]);
    const m = new THREE.Mesh(g, THINGS.MAT.cloth), L = new THREE.Line(new THREE.BufferGeometry().setAttribute('position', new THREE.Float32BufferAttribute(new Array(27).fill(0), 3)), new THREE.LineBasicMaterial({ color: 0x8a6f62, transparent: true, opacity: .4, fog: false })), tail = new THREE.Line(new THREE.BufferGeometry().setAttribute('position', new THREE.Float32BufferAttribute(new Array(24).fill(0), 3)), new THREE.LineBasicMaterial({ color: 0x8a1712, fog: false })); m.scale.setScalar(1.6); L.frustumCulled = tail.frustumCulled = false; scene.add(m, L, tail); kites.push({ m, L, tail, x, z, h, ph: rng() * 6 });
  }
  function stepSky(T) {
    const t = U.uTime.value; droneM.visible = drone.on; if (drone.on) { droneM.position.set(drone.x + Math.sin(t * 1.3) * .25, drone.y + Math.sin(t * 2.1) * .15, drone.z); droneM.rotation.set(Math.sin(t * 1.7) * .06, drone.yaw, Math.sin(t * 2.3) * .06); glow(droneM.position.x, droneM.position.y, droneM.position.z, .9, .9 * (Math.sin(t * 9) > .4), .05, .05, .004); }
    for (const k of kites) { const near = Math.hypot(k.x - T.x, k.z - T.z) < 700; k.m.visible = near; const eye = Math.hypot(k.x - GFX.camera.position.x, k.z - GFX.camera.position.z); k.tail.visible = near && eye < 110; k.L.visible = near && eye < 55; k.L.material.opacity = .4 * Math.min(1, Math.max(0, (55 - eye) / 25)); if (!near) continue; const x = k.x + 14 + Math.sin(t * .5 + k.ph) * 6, y = k.h + Math.sin(t * .8 + k.ph * 2) * 2.4, z = k.z - 6 + Math.cos(t * .37 + k.ph) * 5; k.m.position.set(x, y, z); k.m.lookAt(k.x, 1, k.z); k.m.rotateZ(Math.sin(t * 1.9 + k.ph) * .4); const a = k.L.geometry.attributes.position, b = k.tail.geometry.attributes.position; for (let i = 0; i < 9; i++) { const f = i / 8; a.setXYZ(i, k.x + (x - k.x) * f, 1.6 + (y - 1.6) * f * (.55 + .45 * f), k.z + (z - k.z) * f); } for (let i = 0; i < 8; i++) b.setXYZ(i, x + i * .42 + Math.sin(t * 4 + i) * .16, y - 1.1 - i * .34 + Math.sin(t * 5 - i) * .1, z - i * .2); a.needsUpdate = b.needsUpdate = true; }
  }
  return { initFolk, drop, person, folk, stepFolk, drawFolk, herd, herds, stepHerds, owl, owls, initOwls, stepOwls, initGlow, glow, endGlow, drone, initSky, kite, stepSky };
})();
