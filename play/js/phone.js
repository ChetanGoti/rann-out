// A phone: the whole glass for the game, and the buttons you rarely need behind one called More.
'use strict';
const PHONE = (() => {
  if (!INPUT.touch) return { full() {} };
  const root = document.documentElement, pad = document.querySelector('.pad'), turn = document.querySelector('.turn'), ask = root.requestFullscreen || root.webkitRequestFullscreen, whole = () => !!(document.fullscreenElement || document.webkitFullscreenElement), home = navigator.standalone === true || matchMedia('(display-mode: fullscreen), (display-mode: standalone)').matches; let wanted = true, busy = false;
  const icon = body => `<svg viewBox="0 0 40 40" aria-hidden="true" fill="none" stroke="#fbeed5" stroke-width="3" stroke-linecap="round" stroke-linejoin="round">${body}</svg>`;
  /** Take the whole screen and hold it sideways. Works only right after a tap; an iPhone does not allow it at all. */
  async function full() { if (!ask || busy || home) return false; wanted = false; busy = true; try { if (!whole()) await ask.call(root, { navigationUI: 'hide' }); } catch (e) { return false; } finally { busy = false; } try { await screen.orientation.lock('landscape'); } catch (e) { /* the player turns the phone */ } return true; }
  // the first tap anywhere, and the first tap after the phone was turned. Someone who leaves the full screen on purpose is not pulled back
  addEventListener('click', e => { if (wanted && !home && !e.target.closest('.fullb, .sizeb')) { wanted = false; full(); } }, true); addEventListener('touchend', () => { if (wanted && !home) { wanted = false; full(); } }, { passive: true });
  if (screen.orientation) screen.orientation.addEventListener('change', () => { if (!whole() && innerWidth > innerHeight) wanted = true; });
  // ---- More ----
  const make = (cls, html, to, tap) => { const b = document.createElement('button'); b.className = cls; b.innerHTML = html; b.addEventListener('pointerdown', e => e.stopPropagation()); b.addEventListener('click', e => { e.stopPropagation(); tap(); }); to.append(b); return b; };
  const box = document.createElement('div'); box.className = 'extra'; const shut = () => pad.classList.remove('open'); make('moreb', icon('<path d="M9 13h22M9 20h22M9 27h22"/>') + '<span>More</span>', pad, () => pad.classList.toggle('open')).setAttribute('aria-label', 'More buttons');
  for (const c of ['f1', 'f2', 'f3', 'f4', 'camb', 'resetb']) { const b = pad.querySelector('.' + c); if (b) { box.append(b); b.addEventListener('pointerup', () => setTimeout(shut, 120)); } }
  if (ask && !home) make('sizeb', icon('<path d="M7 15V7h8M25 7h8v8M33 25v8h-8M15 33H7v-8"/>') + '<span>Full</span>', box, () => { shut(); if (whole()) { (document.exitFullscreen || document.webkitExitFullscreen).call(document); } else full(); });
  pad.append(box); addEventListener('pointerdown', e => { if (!e.target.closest('.extra, .moreb')) shut(); });
  // ---- held upright ----
  if (ask) make('fullb', 'Play full screen', turn, full); else if (!home) { const s = document.createElement('small'); s.textContent = 'For the whole screen on an iPhone: tap Share, then Add to Home Screen, and open the game from there.'; turn.append(s); }
  if (/^http/.test(location.protocol)) { const l = document.createElement('link'); l.rel = 'manifest'; l.href = 'assets/app.webmanifest'; document.head.append(l); }
  return { full };
})();
