// Hands: keyboard, touch buttons, and steering by tilting the phone. Everything ends up in INPUT.read().
'use strict';
const INPUT = (() => {
  const down = new Set(), hit = new Set(), touch = matchMedia('(pointer: coarse)').matches || /[?&]phone/.test(location.search); let mode = 'stick', steer = 0, stick = null, tilt = null, zero = 0, seen = false, auto = touch;
  const code = e => e.code.replace(/^Numpad(?=Enter$)/, '').replace(/^Numpad(?=\d$)/, 'Digit'); // the number pad counts too
  addEventListener('keydown', e => { if (e.code === 'Backquote' || e.metaKey || e.ctrlKey || e.altKey) return; const c = code(e); if (!e.repeat) { down.add(c); hit.add(c); } if (c === 'Space' || (c === 'Tab' && !HUD.acts) || c === 'Enter' || e.code.startsWith('Arrow')) e.preventDefault(); });
  addEventListener('keyup', e => down.delete(code(e))); addEventListener('blur', () => down.clear()); addEventListener('contextmenu', e => e.preventDefault());
  // ---- tilt: the phone is the steering wheel. Works held upright, lying flat, or anything between ----
  function onTilt(e) {
    if (e.beta === null || e.gamma === null) return; seen = true; const r = Math.PI / 180, b = e.beta * r, g = e.gamma * r, dx = Math.cos(b) * Math.sin(g), dy = -Math.sin(b); // which way is down, seen from the phone
    const t = (screen.orientation ? screen.orientation.angle : window.orientation || 0) * r, x = dx * Math.cos(t) + dy * Math.sin(t) * -1, y = dx * Math.sin(t) + dy * Math.cos(t); // the same, seen from the picture
    tilt = Math.atan2(x, Math.max(.4, -y)) / r;
  }
  /** Ask for the motion sensor. Must be called from a tap. Resolves true when tilt steering works. */
  async function askTilt() {
    try { const D = window.DeviceOrientationEvent; if (!D) return false; if (typeof D.requestPermission === 'function' && await D.requestPermission() !== 'granted') return false; addEventListener('deviceorientation', onTilt); for (let i = 0; i < 60 && !seen; i++) await new Promise(r => setTimeout(r, 50)); if (seen) { mode = 'tilt'; level(); } return seen; } catch (e) { return false; }
  }
  const level = () => (zero = Math.max(-20, Math.min(20, tilt || 0))); // however you hold it now is straight ahead
  // ---- thumb: anywhere on the left half ----
  if (touch) {
    addEventListener('touchstart', e => { for (const t of e.changedTouches) if (!stick && mode === 'stick' && t.clientX < innerWidth * .45 && !t.target.closest('button')) stick = { id: t.identifier, x: t.clientX, y: t.clientY, dx: 0 }; }, { passive: true });
    addEventListener('touchmove', e => { for (const t of e.changedTouches) if (stick && t.identifier === stick.id) stick.dx = t.clientX - stick.x; }, { passive: true }); const off = e => { for (const t of e.changedTouches) if (stick && t.identifier === stick.id) stick = null; }; addEventListener('touchend', off); addEventListener('touchcancel', off);
  }
  /** Make a touch button press and hold a key. */
  function button(el, code) { const on = e => { e.preventDefault(); e.stopPropagation(); if (!down.has(code)) hit.add(code); down.add(code); el.classList.add('on'); }, off = e => { e.preventDefault(); down.delete(code); el.classList.remove('on'); }; el.addEventListener('pointerdown', on); for (const n of ['pointerup', 'pointercancel', 'pointerleave']) el.addEventListener(n, off); }
  const any = (...c) => c.some(k => down.has(k)) ? 1 : 0;
  function read() {
    let s = any('KeyD', 'ArrowRight') - any('KeyA', 'ArrowLeft'); if (!s && touch) { if (mode === 'tilt' && tilt !== null) { const a = tilt - zero, d = tune.tilt_dead, k = Math.max(0, Math.abs(a) - d) / (tune.tilt_full - d); s = Math.sign(a) * Math.min(1, Math.pow(k, 1.15)); } else if (stick) s = Math.max(-1, Math.min(1, stick.dx / 62)); }
    const back = any('KeyS', 'ArrowDown'); return { gas: back ? -1 : any('KeyW', 'ArrowUp') || (auto ? 1 : 0), steer: s, slide: any('Space'), film: any('KeyF'), nitro: any('ShiftLeft', 'ShiftRight', 'KeyE') };
  }
  return { read, down, /** Let go of everything. */ drop() { down.clear(); hit.clear(); stick = null; }, touch, askTilt, level, button, pressed: k => hit.has(k), hit, flush: () => hit.clear(), get stick() { return stick; }, get mode() { return mode; }, set mode(m) { mode = m; }, get tilt() { return tilt === null ? null : tilt - zero; } };
})();
