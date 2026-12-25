// See the slide from anywhere: front, both sides, straight down, a slow show that circles by itself, or wherever you drag the picture.
// Angles are measured from the way the truck travels, not the way it points, so a slide shows as the body turning in front of you.
'use strict';
const ANGLE = (() => {
  const PI = Math.PI, SPOTS = [['Behind', null], ['Front', { yaw: PI, up: .17, back: 9.6 }], ['Left side', { yaw: PI / 2, up: .13, back: 9.4 }], ['Right side', { yaw: -PI / 2, up: .13, back: 9.4 }], ['From above', { yaw: 0, up: 1.42, back: 21 }], ['Slow circle', { yaw: .9, up: .22, back: 10.5, show: 1 }]], to = { yaw: 0, up: .3, back: 10 }, at = { yaw: 0, up: .3, back: 10 }; let on = false, show = false, lift = 0, spot = 0, drag = null, moved = 0, told = false; const clamp = (x, a, b) => Math.max(a, Math.min(b, x)), wrap = a => Math.atan2(Math.sin(a), Math.cos(a));
  /** The next ready-made angle. Returns its name. */
  function next() { spot = (spot + 1) % SPOTS.length; const [name, a] = SPOTS[spot]; if (!a) { off(); return name; } take(); show = !!a.show; to.yaw = at.yaw + wrap(a.yaw - at.yaw); to.up = a.up; to.back = a.back; return name; }
  function off() { on = false; show = false; spot = 0; lift = 0; document.body.classList.remove('orbit'); }
  /** Start from where the camera is now, so nothing jumps. */
  function take() { if (on) return; const c = GFX.camera.position, T = RUN.T, ch = window.game && window.game.chase, dx = c.x - T.x, dy = c.y - T.y - 1.1, dz = c.z - T.z, h = Math.hypot(dx, dz); on = true; document.body.classList.add('orbit'); at.back = clamp(Math.hypot(h, dy) / (T.m.big ? 1.6 : 1), 4, 40); at.up = clamp(Math.atan2(dy, h), .03, 1.5); at.yaw = wrap(Math.atan2(-dx, -dz) - (ch ? ch.yaw : T.yaw)); Object.assign(to, at); }
  const nudge = (y, u) => { take(); show = false; spot = 0; to.yaw += y; to.up = clamp(to.up + u, .03, 1.5); }, zoom = k => { take(); to.back = clamp(to.back * k, 4.2, 46); };
  // ---- hands: drag with the mouse, or with the right thumb on a phone; the wheel comes closer. On keys: J L round, I K up and down, U O closer and further ----
  const live = () => RUN.R.scene === 'play' && !RUN.R.cine && !RUN.R.over && !STORY.on;
  addEventListener('pointerdown', e => { if (!live() || e.target.closest('button, .f') || (INPUT.touch && e.clientX < innerWidth * .45)) return; drag = { id: e.pointerId, x: e.clientX, y: e.clientY }; moved = 0; });
  addEventListener('pointermove', e => { if (!drag || e.pointerId !== drag.id) return; const dx = e.clientX - drag.x, dy = e.clientY - drag.y; moved += Math.abs(dx) + Math.abs(dy); drag.x = e.clientX; drag.y = e.clientY; if (moved > 5) nudge(-dx * tune.look_turn, dy * tune.look_turn * .7); });
  for (const n of ['pointerup', 'pointercancel', 'blur']) addEventListener(n, () => (drag = null)); addEventListener('wheel', e => { if (live()) zoom(Math.exp(clamp(e.deltaY, -120, 120) * .0016)); }, { passive: true });
  function keys(dt) { const d = k => INPUT.down.has(k) ? 1 : 0, y = d('KeyJ') - d('KeyL'), u = d('KeyI') - d('KeyK'), z = d('KeyO') - d('KeyU'); if (y || u) nudge(y * dt * 2.1, u * dt * 1.2); if (z) zoom(Math.exp(z * dt * 1.3)); }
  /** Place the camera. yaw: the way the truck travels, smoothed. */
  function place(dt, t, yaw, chase) {
    if (show) { to.yaw += dt * (DRIFT.now ? .85 : .38); to.up = .20 + .13 * Math.sin(GFX.U.uTime.value * .31); to.back = DRIFT.now ? 8.2 : 10.8; } const e = 1 - Math.exp(-dt * (drag ? 16 : 5.5)); at.yaw += (to.yaw - at.yaw) * e; at.up += (to.up - at.up) * e; at.back += (to.back - at.back) * e;
    const B = t.m.big ? 1.6 : 1, far = at.back * B, a = yaw + at.yaw, c = Math.cos(at.up), k = Math.min(1, t.speed / 36), cam = GFX.camera, x = t.x - Math.sin(a) * c * far, z = t.z - Math.cos(a) * c * far, f = Math.max(0, Math.cos(at.yaw)) * c * 2.2; let y = Math.max(LAND.y(x, z) + .55, t.y + 1.1 * B + Math.sin(at.up) * far), need = 0; if (RUN.R.mode === 'free') for (const r of FREE.pack) if (!r.off) { const big = r.kind === 'lorry', d = Math.hypot(r.x - x, r.z - z), R = big ? 13 : 6; if (d < R) need = Math.max(need, (r.y + (big ? 8 : 3.2) - y) * Math.min(1, (R - d) / (R * .45))); } lift += (need - lift) * (1 - Math.exp(-dt * (need > lift ? 7 : 2))); y += Math.max(0, lift); cam.position.set(x, y, z); /* rises over a truck that comes between */ cam.lookAt(t.x + Math.sin(yaw) * f, t.y + (B > 1 ? 2.6 : 1.0), t.z + Math.cos(yaw) * f); chase.put(cam, 50 + k * 7 + NITRO.k * tune.nitro_view * .6, dt);
  }
  return { next, off, keys, place, nudge, zoom, at, to, get on() { return on; }, get name() { return SPOTS[spot][0]; } };
})();
