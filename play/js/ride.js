// What you drive in the free run: your own Oont, a friend's truck, the drum lorry or the DJ lorry. Whoever lent you theirs takes the Oont.
'use strict';
const RIDE = (() => {
  const LIST = [['oont', 'The Oont', 'Yours. Loves to slide'], ['lelo', 'Lelo\'s truck', 'Turns sharpest. Mostly left'], ['didi', 'Didi\'s truck', 'Quickest off the line'], ['thepla', 'Thepla Bhai\'s truck', 'Grips, even after lunch'], ['dj', 'DJ Low Battery\'s truck', 'Hard to turn, easy to slide'], ['tank', 'Full Tank\'s truck', 'Slow to start, fastest of all'], ['lorry', 'The drum lorry', 'Heavy. Four drummers on board'], ['djlorry', 'The DJ lorry', 'Heaviest and loudest. Mind the dancers']];
  const big = k => k === 'lorry' || k === 'djlorry', WHAT = { top_speed: 'top', push: 'push', turn: 'turn', slide_turn: '', grip: 'grip', slide_grip: 'grip' }; let T, own, paint, loads = {}, plate, home, lorries, id = 'oont', wearing = [];
  /** truck: yours. l: { lorry, djlorry }, the two big riders whose lorries can be borrowed. */
  function init(truck, l) { T = truck; own = T.m; lorries = l; paint = own.paint.color.clone(); own.body.traverse(o => { if (!plate && o.isMesh && o.userData.mat === 'cream' && !own.trim.some(t => t === o || t === o.parent)) { plate = o; home = o.parent; } }); }
  const mult = (k, w) => k === 'oont' || !w ? 1 : tune[`ride_${k}_${w}`];
  function lorry(k) { const r = lorries[k], L = FLEET.ready(r); if (!L.m) L.m = { root: L.root, body: L.body, wheels: [], steer: [], lights: [], tail: {}, big: true, rig: L, top: k === 'djlorry' ? 4.6 : 3.2 }; return L; }
  /** Get in. Your own truck is put back exactly as it was. */
  function wear(k) {
    if (!LIST.some(q => q[0] === k)) k = 'oont'; if (k === id) return; const yaw = T.yaw; for (const w of ['lorry', 'djlorry']) { const L = lorries[w].rig; if (L) { L.mine = false; L.root.visible = false; } } for (const o of wearing) own.body.remove(o); wearing = []; own.body.add(...own.trim, ...DRESS.sets); if (plate) home.add(plate); own.paint.color.copy(paint); DRESS.wear(); id = k;
    if (big(k)) { const L = lorry(k); L.mine = true; L.root.visible = true; T.m = L.m; own.root.visible = false; } else { T.m = own; own.root.visible = true; if (k !== 'oont') { own.body.remove(...own.trim, ...DRESS.sets); if (plate) home.remove(plate); own.paint.color.copy(FLEET.PAINT[k]); const l = loads[k] ||= THINGS.node('gang', 'load_' + k); own.body.add(l); wearing = [l]; } }
    T.yaw = yaw; T.m.root.rotation.set(0, yaw, 0); T.pose(0); WRECK.prep(T);
  }
  /** How this vehicle changes one number of the feel. */
  const mul = n => mult(id, WHAT[n]);
  return { LIST, init, wear, mul, mult, big, get id() { return id; }, get name() { return LIST.find(q => q[0] === id)[1]; }, /** A friend whose truck you borrowed, or null. */ get lent() { return id === 'oont' || big(id) ? null : id; } };
})();
