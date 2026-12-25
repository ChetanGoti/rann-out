// Party mode: the DJ lorry pulls up beside you, its lamps sweep the salt, everybody dances, and good driving fills the Drop.
// When it is full the music climbs, stops, and falls: twelve seconds of colour with every cheer counted twice. Then a new song, one level louder.
'use strict';
const PARTY = (() => {
  const COL = [[1, .07, .05], [.13, .20, 1], [1, .46, .06], [1, .80, .55]], LEVELS = ['Warming up', 'Getting loud', 'Very loud', 'The whole Rann', 'Kutch can hear us'], H = Math.hypot, S = { on: false, level: 0, charge: 0, phase: '', t: 0, drops: 0 }; let T, dj, pack = [], beams, glow = 0, last = 0, count = 0, burst = 0, mild = matchMedia('(prefers-reduced-motion: reduce)').matches;
  const N = () => (GFX.Q.phone ? 5 : 8), m = new THREE.Matrix4(), q = new THREE.Quaternion(), p = new THREE.Vector3(), s3 = new THREE.Vector3(), dir = new THREE.Vector3(), down = new THREE.Vector3(0, -1, 0), col = new THREE.Color();
  function init() { // one soft cone of light, used for every lamp
    const g = new THREE.CylinderGeometry(.035, 1, 1, 22, 1, true); g.translate(0, -.5, 0); beams = new THREE.InstancedMesh(g, new THREE.ShaderMaterial({ transparent: true, depthWrite: false, fog: false, side: THREE.DoubleSide, blending: THREE.AdditiveBlending, uniforms: GFX.U,
      vertexShader: 'varying vec3 vC, vN, vE; varying float vA, vY; void main(){ vC = instanceColor; vA = -position.y; vec4 w = instanceMatrix * vec4(position, 1.0); vY = w.y; vN = normalize(mat3(viewMatrix) * mat3(instanceMatrix) * vec3(normal.x, 0.0, normal.z)); vec4 e = viewMatrix * w; vE = e.xyz; gl_Position = projectionMatrix * e; }',
      fragmentShader: 'varying vec3 vC, vN, vE; varying float vA, vY; void main(){ float k = pow(abs(dot(normalize(vN), normalize(vE))), 2.2) * pow(1.0 - vA, 1.35) * smoothstep(0.0, 0.03, vA) * smoothstep(-0.1, 1.2, vY); gl_FragColor = vec4(vC * k, 1.0); }' }), 8); beams.setColorAt(0, col); beams.count = 0; beams.visible = false; beams.frustumCulled = false; beams.renderOrder = 6; GFX.scene.add(beams); GFX.mirror.hide.push(beams);
  }
  function start(o) { T = o.T; dj = o.dj; pack = o.pack; Object.assign(S, { on: true, level: 0, charge: .25, phase: '', t: 0, drops: 0 }); burst = 1.2; dance(o.riding, true); SND.play('drop'); }
  function stop(riding) { if (!S.on) return; S.on = false; S.phase = ''; SND.build = 0; dance(riding || [], false); for (const r of pack) r.jig = r.jigr = 0; if (T) T.jig = 0; LAND.pools.forEach(v => (v.w = 0)); GFX.U.uBoom.value.w = 0; beams.visible = false; }
  function dance(list, on) { const D = ['dance_a', 'cheer', 'dance_b', 'dance_c', 'dance_a', 'dance_b']; list.forEach((f, i) => { if (/dhol|nagara/.test(f.base || f.clip)) return; f.base ||= f.clip; f.clip = on ? D[i % D.length] : f.base; }); }
  /** Something good happened: the Drop comes closer. */
  function feed(k) { if (S.on && !S.phase) S.charge = Math.min(1, S.charge + k * tune.party_fill); }
  const powder = (x, z, y, vx, vz, n, big = 1) => { for (let i = 0; i < n; i++) THINGS.puff(x + (rng() - .5) * 1.6, y + rng() * .6, z + (rng() - .5) * 1.6, { size: (.5 + rng() * .5) * big, life: 2.2 + rng() * 2.4, thick: .74, white: 2 + Math.floor(rng() * 3), vx: vx + (rng() - .5) * 7, vz: vz + (rng() - .5) * 7, vy: 3.4 + rng() * 4, rise: .1, grow: 2.6 * big }); };
  const thrower = () => { for (let k = 0; k < 8; k++) { const r = pack[Math.floor(rng() * pack.length)]; if (r && !r.off && H(r.x - T.x, r.z - T.z) < 95) return r; } return null; };
  /** One step. o: { drift 0..5, air, say(line kind), earn }. */
  function step(dt, o) {
    const b = SND.beat, on = S.on; if (b > last + .3) { count++; if (on && !S.phase) { const r = thrower(); if (r && count % 2 === 0) powder(r.x, r.z, r.y + 2.4, Math.sin(r.yaw) * r.v * .75, Math.cos(r.yaw) * r.v * .75, GFX.Q.phone ? 3 : 6); } } last = b; if (!on) return;
    S.t += dt; feed(dt * (.010 + (o.drift ? .034 + .012 * o.drift : 0))); const amp = (mild ? .35 : 1) * (S.phase === 'drop' ? 1.5 : S.phase === 'climb' ? .2 : 1); // springs that jump on the beat, each truck a little apart
    pack.forEach((r, i) => { const w = Math.sin(count * Math.PI + i * 1.3); r.jig = b * .085 * amp * (r.kind === 'lorry' ? .5 : 1); r.jigr = b * w * .05 * amp * (r.kind === 'lorry' ? .35 : 1); }); T.jig = b * .04 * amp;
    if (!S.phase && S.charge >= 1) { S.phase = 'climb'; S.t = 0; SND.build = 1; SND.play('riser'); HUD.toast('<b>Hold it...</b>Here comes the Drop', 1.8); }
    if (S.phase === 'climb' && S.t > 2.6) { S.phase = 'drop'; S.t = 0; S.drops++; SND.build = 0; burst = 2.4; SND.next(true); SND.play('drop'); o.drop(); HUD.banked(`<b>DROP</b>All cheers x2`, false); events.push('drop'); }
    if (S.phase === 'drop') { S.charge = Math.max(0, 1 - S.t / tune.party_drop); if (S.t > tune.party_drop) { S.phase = ''; S.t = 0; S.charge = 0; S.level = Math.min(LEVELS.length - 1, S.level + 1); HUD.toast(`<b>${LEVELS[S.level]}</b>Fill the bar for the next Drop`, 3); } }
    if (burst > 0) { burst -= dt; glow += dt * (GFX.Q.phone ? 7 : 15); while (glow > 1) { glow--; const r = thrower(); if (r) powder(r.x, r.z, r.y + 2.3, Math.sin(r.yaw) * r.v * .8, Math.cos(r.yaw) * r.v * .8, 7, 1.35); } }
  }
  /** Lamps, beams and pools of light, for this picture. How far it is into the evening makes them stronger. */
  function draw(tt) {
    if (!S.on || !dj || dj.off) { if (beams.visible) beams.visible = false; GFX.U.uBoom.value.w = 0; return; } const n = Math.min(N(), 4 + S.level), night = Math.min(1, .28 + GFX.night * .85), b = SND.beat, hot = S.phase === 'drop' ? 1.5 : S.phase === 'climb' ? .45 : 1, base = (.55 + .45 * b * (mild ? .3 : 1)) * hot * night, a = dj.yaw, sn = Math.sin(a), cs = Math.cos(a), sp = S.phase === 'climb' ? 2.4 : 1;
    for (let i = 0; i < n; i++) {
      const [lx, ly, lz] = DJRIG.lights[i], x = dj.x + cs * lx + sn * lz, z = dj.z - sn * lx + cs * lz, y = dj.y + ly, k = COL[(i + (count >> 2)) % 4], up = i % 2, w = tt * (.5 + i * .07) * sp + i * 1.9; let L;
      if (up) { dir.set(Math.sin(a + Math.PI + Math.sin(w) * 1.5), 1.15 + Math.sin(w * .7) * .5, Math.cos(a + Math.PI + Math.sin(w) * 1.5)).normalize(); L = 34; } else { const g = a + (i < 4 ? Math.PI : i % 4 ? 1.5 : -1.5) + Math.sin(w) * .95, R = 11 + Math.sin(w * .63 + i) * 5, gx = dj.x + Math.sin(g) * R, gz = dj.z + Math.cos(g) * R; dir.set(gx - x, .02 - y, gz - z); L = dir.length(); dir.normalize(); LAND.pools[i >> 1].set(gx, gz, 4.6 + b * .8, base * 1.5); LAND.poolC[i >> 1].set(...k); }
      const wide = L * (up ? .105 : .17); q.setFromUnitVectors(down, dir); m.compose(p.set(x, y, z), q, s3.set(wide, L, wide)); beams.setMatrixAt(i, m); beams.setColorAt(i, col.setRGB(k[0] * base * .75, k[1] * base * .75, k[2] * base * .75)); LIFE.glow(x, y, z, 1.5, k[0] * base * 1.6, k[1] * base * 1.6, k[2] * base * 1.6, .008);
    }
    for (let i = (n + 1) >> 1; i < 4; i++) LAND.pools[i].w = 0; for (const i of [4, 5]) { const s = i === 4 ? 1 : -1, w = tt * 1.1 + i * 3.14; LAND.pools[i].set(T.x + Math.sin(w) * 5.5, T.z + Math.cos(w) * 5.5, 3.6 + b, base * (.75 + .1 * s)); LAND.poolC[i].set(...COL[(count + i) % 3]); }
    beams.count = n; beams.visible = true; beams.instanceMatrix.needsUpdate = beams.instanceColor.needsUpdate = true; { const a = Math.atan2(GFX.camera.position.x - dj.x, GFX.camera.position.z - dj.z); GFX.U.uLamp.value.set(dj.x + Math.sin(a) * 7, dj.y + 4.6, dj.z + Math.cos(a) * 7, 24 * night * (.75 + .25 * b)); GFX.U.uBoom.value.set(dj.x + Math.sin(a) * 8, dj.y + 4.2, dj.z + Math.cos(a) * 8, tune.party_stage * night * (.62 + .38 * b)); GFX.U.uBoomC.value.set(1, .72 - .12 * b, .46 - .16 * b); } // the wall you look at is the one that is lit
  }
  return { init, start, stop, step, feed, draw, S, LEVELS, get on() { return S.on; }, get hot() { return S.phase === 'drop'; } };
})();
