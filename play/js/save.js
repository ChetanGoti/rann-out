// Progress kept in this browser only, and nowhere else: where you were, your records, your small goals and what you unlocked.
'use strict';
const SAVE = (() => {
  const KEY = 'rannout.save', BLANK = () => ({ v: 1, runs: 0, wins: 0, sorry: 0, views: 0, best: null, drift: { sec: 0, pts: 0 }, free: { drift: 0, score: 0 }, goals: [], unlocked: [], pick: { cloth: '', tassel: '', horn: '' }, feel: 'a', ride: 'oont', at: null }); let d = BLANK(), ok = true;
  try { const s = JSON.parse(localStorage.getItem(KEY)); if (s && s.v === 1) d = { ...BLANK(), ...s, drift: { ...BLANK().drift, ...s.drift }, free: { ...BLANK().free, ...s.free }, pick: { ...BLANK().pick, ...s.pick } }; else { const old = JSON.parse(localStorage.getItem('rannout.best')); if (old && old.n) d.best = old; } } catch (e) { ok = false; } // private window, or a damaged save: start clean
  function write() { try { localStorage.setItem(KEY, JSON.stringify(d)); ok = true; } catch (e) { ok = false; } return ok; }
  // What there is to win, and how many small goals or career views it takes.
  const LADDER = [['tassel_festival', 1], ['cloth_indigo', 2], ['horn_polite', 3], ['cloth_mirror', 5], ['flag_rakhdu', 7], ['horn_shehnai', 9], ['cloth_quilt', 12], ['tassel_shells', 15], ['horn_tune', 18], ['cloth_wedding', 22]];
  const item = id => { const U = LINES.unlocks; return [...U.cloths, ...U.tassels, ...U.horns].find(q => q.id === id); }, slot = id => id.startsWith('cloth') ? 'cloth' : id.startsWith('horn') ? 'horn' : 'tassel';
  return {
    get d() { return d; }, get works() { return ok; }, write, item, slot, LADDER,
    /** A small goal is done for the first time or again. Returns a newly unlocked thing, or null. */
    goal(id) { if (!d.goals.includes(id)) d.goals.push(id); d.goalCount = (d.goalCount || 0) + 1; const got = LADDER.find(([u, n]) => d.goalCount >= n && !d.unlocked.includes(u)); if (got) { d.unlocked.push(got[0]); d.pick[slot(got[0])] = got[0]; } write(); return got ? item(got[0]) : null; },
    /** What comes next on the ladder: { name, left } or null when everything is won. */
    next() { const c = d.goalCount || 0, n = LADDER.find(([u]) => !d.unlocked.includes(u)); return n ? { ...item(n[0]), left: Math.max(1, n[1] - c) } : null; },
    erase() { d = BLANK(); try { for (const k of [KEY, 'rannout.best']) localStorage.removeItem(k); } catch (e) { ok = false; } },
  };
})();
