// Nitro: hold Shift. The tank fills by itself, and much faster from slides, jumps and close passes. In the air it pushes you further.
'use strict';
const NITRO = (() => {
  const S = { tank: .6, on: false, k: 0, used: 0 }; let told = 0;
  function reset(full = .6) { S.tank = full; S.on = false; S.k = 0; }
  /** Good driving pours some in: 1 is a full tank. */
  function feed(v) { S.tank = Math.min(1, S.tank + v * tune.nitro_reward); }
  /** One step. o: { want (the button is held), can (you are driving), drift 0..5, free (the free run fills faster) }. */
  function step(dt, T, o) {
    if (o.want && o.can && S.tank > (S.on ? 0 : .1)) { if (!S.on) { S.on = true; S.used++; SND.play('nitro'); events.push('nitro'); } S.tank = Math.max(0, S.tank - dt / tune.nitro_time); if (T.air > 0) { T.vx += Math.sin(T.yaw) * tune.nitro_air * dt; T.vz += Math.cos(T.yaw) * tune.nitro_air * dt; } } else { S.on = false; if (o.can) S.tank = Math.min(1, S.tank + dt * (tune.nitro_fill + (o.drift || 0) * tune.nitro_drift) * (o.free ? 1 : tune.nitro_story)); if (o.want && S.tank < .1 && !(told > GFX.U.uTime.value)) { told = GFX.U.uTime.value + 6; HUD.toast('<b>Nitro is empty</b>Slide and jump to fill it', 1.6); } }
    S.k += ((S.on ? 1 : 0) - S.k) * Math.min(1, dt * (S.on ? 7 : 3));
  }
  /** Two flames from the back of a vehicle, for this picture. o: x, y, z, yaw; big: a lorry. */
  function flame(o, big, k, tt) {
    const s = Math.sin(o.yaw + (o.skew || 0)), c = Math.cos(o.yaw + (o.skew || 0)), L = big ? 4.1 : 2.8, W = big ? .95 : .55, H = (big ? .75 : .52) + (o.y || 0); for (const q of [W, -W]) for (let i = 0; i < 6; i++) { const f = L + i * (big ? .40 : .25) * (.8 + .35 * Math.sin(tt * 53 + i * 1.7 + q * 9)), z = (.62 - i * .075) * (big ? 1.7 : 1) * (.6 + .4 * k); LIFE.glow(o.x - s * f + c * q, H + i * .012, o.z - c * f - s * q, z, ...(i < 2 ? [2.6 * k, 1.7 * k, .75 * k] : [2.3 * k, (.80 - i * .10) * k, .07 * k]), 0); }
  }
  return { S, reset, feed, step, flame, get on() { return S.on; }, get k() { return S.k; } };
})();
