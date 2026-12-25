// A phone: the whole glass for the game, and the buttons you rarely need behind one called More.
'use strict';
const PHONE = (() => {
  if (!INPUT.touch) return { full() {} };
  const root = document.documentElement, pad = document.querySelector('.pad'), turn = document.querySelector('.turn'), ask = root.requestFullscreen || root.webkitRequestFullscreen, whole = () => !!(document.fullscreenElement || document.webkitFullscreenElement), home = navigator.standalone === true || matchMedia('(display-mode: fullscreen), (display-mode: standalone)').matches; let wanted = true, busy = false;
  const icon = body => `<svg viewBox="0 0 40 40" aria-hidden="true" fill="none" stroke="#fbeed5" stroke-width="3" stroke-linecap="round" stroke-linejoin="round">${body}</svg>`;
  /** Take the whole screen and hold it sideways. Works only right after a tap; an iPhone does not allow it at all. */
  async function full() { if (!ask || busy || home) return false; wanted = false; busy = true; try { if (!whole()) await ask.call(root, { navigationUI: 'hide' }); } catch (e) { wanted = true; return false; } finally { busy = false; } try { await screen.orientation.lock('landscape'); } catch (e) { /* the player turns the phone */ } return true; }
  // the first tap anywhere, and the first tap after the phone was turned; a browser may refuse when the finger was dragging, then the next tap asks again. Someone who leaves the full screen on purpose is not pulled back
  addEventListener('click', e => { if (wanted && !home && !e.target.closest('.fullb, .sizeb')) { wanted = false; full(); } }, true); addEventListener('touchend', () => { if (wanted && !home) { wanted = false; full(); } }, { passive: true });
  if (screen.orientation) screen.orientation.addEventListener('change', () => { if (!whole() && innerWidth > innerHeight) wanted = true; });
  // ---- More ----
  const make = (cls, html, to, tap) => { const b = document.createElement('button'); b.className = cls; b.innerHTML = html; b.addEventListener('pointerdown', e => e.stopPropagation()); b.addEventListener('click', e => { e.stopPropagation(); tap(); }); to.append(b); return b; };
  const box = document.createElement('div'); box.className = 'extra'; const shut = () => pad.classList.remove('open'); make('moreb', icon('<path d="M9 13h22M9 20h22M9 27h22"/>') + '<span>More</span>', pad, () => pad.classList.toggle('open')).setAttribute('aria-label', 'More buttons');
  for (const c of ['f1', 'f2', 'f3', 'f4', 'camb', 'resetb']) { const b = pad.querySelector('.' + c); if (b) { box.append(b); b.addEventListener('pointerup', () => setTimeout(shut, 120)); } }
  // ---- the button for the whole screen: there while it is not whole. An iPhone cannot do it from a page, so there it says how ----
  const mark = () => document.body.classList.toggle('whole', whole() || home); for (const n of ['fullscreenchange', 'webkitfullscreenchange']) document.addEventListener(n, mark); mark();
  const how = document.createElement('div'); how.className = 'howto'; const droid = /Android/i.test(navigator.userAgent), steps = droid ? ['Open this page in <b>Chrome</b> (not inside another app)', 'Tap the menu <b>\u22ee</b>, then <b>Add to Home screen</b>'] : ['Open this page in <b>Safari</b> (not inside another app)', 'Tap <b>Share</b>, then <b>Add to Home Screen</b>']; how.innerHTML = `<div><b>The whole screen on this phone</b><p>This browser does not let a page fill the screen. The game can still have all of it:</p><ol><li>${steps[0]}</li><li>${steps[1]}</li><li>Open <b>Rann Out</b> from your home screen</li></ol></div>`;
  const tell = v => { how.classList.toggle('on', v); if (v && typeof RUN !== 'undefined' && RUN.R.scene === 'play') INPUT.hit.add('Escape'); }; make('ok', 'OK', how.firstChild, () => tell(false)); document.body.append(how);
  make('sizeb', icon('<path d="M7 15V7h8M25 7h8v8M33 25v8h-8M15 33H7v-8"/>') + '<span>Full screen</span>', pad, async () => { shut(); if (!ask || !(await full())) tell(true); }).setAttribute('aria-label', 'Full screen');
  pad.append(box); addEventListener('pointerdown', e => { if (!e.target.closest('.extra, .moreb')) shut(); });
  // ---- held upright ----
  if (ask) make('fullb', 'Play full screen', turn, full); else if (!home) { const s = document.createElement('small'); s.textContent = 'For the whole screen on an iPhone: tap Share, then Add to Home Screen, and open the game from there.'; turn.append(s); }
  if (/^http/.test(location.protocol)) { const l = document.createElement('link'); l.rel = 'manifest'; l.href = 'assets/app.webmanifest'; document.head.append(l); }
  return { full };
})();
