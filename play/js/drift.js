// The live drift counter, the chain that keeps it alive, and the three small goals of each run.
'use strict';
const DRIFT = (() => {
  const LV = ['drift_x2', 'drift_x3', 'drift_x4', 'drift_x5']; let on = false, sec = 0, pts = 0, mult = 1, gap = 0, word = '', side = 1, shown = 0, shake = 0; const S = {}; // S: what happened this run, for the goals
  const zero = () => Object.assign(S, { drift: 0, driftAll: 0, driftPts: 0, chain: 1, camels: 0, jumps: 0, splash: 0, circles: 0, blindBest: 0, blind: 0, escapes: 0, friends: 0, crash: 0, filmChase: 0, shoves: 0, out: 0, left: 0, views: 0, boxed: 0 });
  const live = () => on || gap > 0, praise = m => { const L = LINES.drift.levels[Math.min(4, m - 1)]; return L[Math.floor(rng() * L.length)]; };
  /** One step. T: the truck. o: { still (no scoring now), onBank(points, seconds, mult), onLost(points) }. */
  function step(dt, T, o) {
    if (o.still) { if (live()) end(o, false); return; }
    const sl = Math.abs(T.slip), now = sl > tune.drift_slip && T.speed > tune.drift_speed && !T.air; shake = Math.max(0, shake - dt * 3);
    if (now) {
      if (!live()) { sec = pts = 0; mult = 1; word = ''; } on = true; gap = tune.drift_gap; sec += dt; S.driftAll += dt; side = T.slip > 0 ? 1 : -1; const m = 1 + LV.filter(k => sec >= tune[k]).length; if (m > mult) { mult = m; word = praise(m); shown = 1; SND.play('drift' + Math.min(5, m)); HUD.driftUp(m); } pts += dt * mult * (tune.drift_pay + sl * 42 + T.speed * 9); S.drift = Math.max(S.drift, sec); S.driftPts = Math.max(S.driftPts, pts); S.chain = Math.max(S.chain, mult);
      if (Math.floor(sec * 4) !== Math.floor((sec - dt) * 4)) SND.play('driftTick');
    } else if (live()) { on = false; gap -= T.air ? dt * .2 : dt; if (T.speed < 3.5) gap -= dt * 2; if (gap <= 0) end(o, true); }
  }
  function end(o, good) { const p = Math.round(pts), s = sec, m = mult; on = false; gap = 0; sec = pts = 0; mult = 1; if (s > .55) { if (good) o.onBank(p, s, m); else o.onLost(p, s, m); } }
  /** Something exciting in the middle of a drift: the chain lives longer and grows. Returns true when it counted. */
  function feed(bonus) { if (!live()) return false; gap = tune.drift_gap + .6; pts += bonus * mult; sec += .35; shake = 1; return true; }
  /** Rammed: the counter drops a level but is not lost. */
  function knock() { if (!live()) return; const back = [0, 0, tune.drift_x2, tune.drift_x3, tune.drift_x4]; mult = Math.max(1, mult - 1); sec = Math.min(sec, back[mult] + .01 || sec * .5); shake = 1.4; }
  const drop = o => { if (live()) end(o, false); }, clear = () => { on = false; gap = sec = pts = shake = 0; mult = 1; word = ''; };

  // ---- three small goals a run ---------------------------------------------------------------------------------------------------------
  const TEST = {
    drift_8s: [() => S.drift, 8], drift_60s_total: [() => S.driftAll, 60], drift_10k: [() => S.driftPts, 10000], chain_3: [() => S.chain, 3], chain_5: [() => S.chain, 5], camel_near_3: [() => S.camels, 3], camel_near_8: [() => S.camels, 8], jump_3: [() => S.jumps, 3], jump_8: [() => S.jumps, 8], splash_3: [() => S.splash, 3], splash_8: [() => S.splash, 8], circles_4: [() => S.circles, 4], dust_2_at_once: [() => S.blindBest, 2], dust_5_total: [() => S.blind, 5], escape_1: [() => S.escapes, 1], escape_3: [() => S.escapes, 3], friends_3: [() => S.friends, 3], friends_5: [() => S.friends, 5],
    no_crash: [() => S.out && !S.crash ? 1 : 0, 1], time_60: [() => S.out ? Math.min(60, S.left) : 0, 60], views_5_lakh: [() => S.views, 5e5], views_10_lakh: [() => S.views, 1e6], film_chase_10s: [() => S.filmChase, 10], drone_box: [() => S.out && S.boxed ? 1 : 0, 1],
  };
  const EASY = ['drift_8s', 'chain_3', 'camel_near_3', 'splash_3', 'circles_4', 'escape_1', 'friends_3'], MID = ['drift_60s_total', 'drift_10k', 'camel_near_8', 'jump_3', 'splash_8', 'dust_2_at_once', 'film_chase_10s', 'views_5_lakh', 'no_crash', 'time_60', 'drone_box'], HARD = ['chain_5', 'jump_8', 'dust_5_total', 'escape_3', 'friends_5', 'views_10_lakh']; let goals = [];
  /** Pick this run's goals: ones not done before come first. */
  function deal() { zero(); const done = SAVE.d.goals, from = L => { const fresh = L.filter(k => !done.includes(k)), P = fresh.length ? fresh : L; return P[Math.floor(rng() * P.length)]; }; let ids = [from(EASY), from(MID), from(SAVE.d.runs > 1 ? HARD : MID)]; if (ids[1] === ids[2]) ids[2] = from(HARD); if (ids.includes('drone_box')) ids = ids.map(k => /views|film/.test(k) ? 'escape_1' : k); const fam = k => k.split('_')[0], pool = [...EASY, ...MID].filter(k => k !== 'drone_box'); ids = ids.filter((k, i) => ids.findIndex(q => fam(q) === fam(k)) === i); while (ids.length < 3) { const k = pool[Math.floor(rng() * pool.length)]; if (!ids.some(q => fam(q) === fam(k))) ids.push(k); } goals = ids.map(id => ({ id, text: LINES.goals.find(g => g.id === id).text, k: 0, done: false })); return goals; }
  /** Restore the goals of a saved run. */
  function load(g, s) { zero(); Object.assign(S, s || {}); goals = (g || []).map(q => ({ ...q })); if (!goals.length) deal(); }
  /** Look at the goals; call onDone(goal, unlocked) for each one finished now. */
  function judge(onDone) { for (const g of goals) { if (g.done) continue; const [f, n] = TEST[g.id]; g.k = Math.min(1, f() / n); g.n = n; g.at = Math.min(n, f()); if (g.k >= 1) { g.done = true; onDone(g, SAVE.goal(g.id)); } } }
  zero();
  return { step, feed, knock, drop, clear, deal, load, judge, S, get goals() { return goals; }, get on() { return live(); }, get now() { return on; }, get sec() { return sec; }, get pts() { return pts; }, get mult() { return mult; }, get word() { return word; }, get side() { return side; }, get shake() { return shake; }, get gap() { return Math.max(0, gap / tune.drift_gap); },
    /** How far to the next multiplier, 0..1. */ get fill() { if (mult >= 5) return 1; const a = [0, tune.drift_x2, tune.drift_x3, tune.drift_x4][mult - 1], b = tune[LV[mult - 1]]; return Math.min(1, Math.max(0, (sec - a) / (b - a))); } };
})();
