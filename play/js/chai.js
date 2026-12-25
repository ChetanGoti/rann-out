// Cutting Kaka's trick: the kettle tips by itself in his hand, and a long string of chai falls into the glass.
'use strict';
const CHAI = (() => {
  const V = (x, y, z) => new THREE.Vector3(x, y, z), SEG = 14, SIDES = 7; let kettle = null, stream, top, puffT = 0;
  // in the hands' own axes: where the right hand holds the handle, and where the glass in the left hand is open
  const PALM = V(-.0172, .0836, .0067), RIM = V(.005, .105, .049);
  /** Take the kettle out of Kaka's hand, so that it can tip on its own. o: his near mesh. */
  function split(o, bone) {
    const g = o.geometry, ix = g.index, pos = g.attributes.position, nor = g.attributes.normal, si = g.attributes.skinIndex, sw = g.attributes.skinWeight, n = pos.count, up = Int32Array.from({ length: n }, (_, i) => i), find = i => { while (up[i] !== i) i = up[i] = up[up[i]]; return i; };
    for (let i = 0; i < ix.count; i += 3) { const a = find(ix.getX(i)); up[find(ix.getX(i + 1))] = a; up[find(ix.getX(i + 2))] = a; }
    const loose = {}; for (let i = 0; i < n; i++) { let w = 0; for (let k = 0; k < 4; k++) if (si.getComponent(i, k) === bone) w += sw.getComponent(i, k); const r = find(i); if (w < .995) loose[r] = 0; else if (loose[r] === undefined) loose[r] = 1; }
    const keep = []; let cut = 0; for (let i = 0; i < ix.count; i += 3) if (loose[find(ix.getX(i))]) cut++; else keep.push(ix.getX(i), ix.getX(i + 1), ix.getX(i + 2)); if (cut < 30) return console.warn('no kettle found'); g.setIndex(keep);
    const { std, lin } = THINGS, steel = std({ color: lin(.66, .64, .61), roughness: .30, metalness: .85, vertexColors: false, side: THREE.DoubleSide }), tube = (pts, r) => new THREE.TubeGeometry(new THREE.CatmullRomCurve3(pts.map(p => V(...p))), 18, r, 8), A0 = [...Array(9)].map((_, i) => .12 + i / 8 * 2.9);
    kettle = new THREE.Group(); kettle.add(...[new THREE.LatheGeometry([[0, -.057], [.050, -.057], [.061, -.050], [.070, -.022], [.066, .006], [.052, .026], [.036, .036], [.034, .040], [.020, .046], [.008, .049], [.007, .055], [.011, .060], [.009, .066], [0, .068]].map(q => new THREE.Vector2(...q)), 28), tube(A0.map(a => [Math.cos(a) * .064, Math.sin(a) * .112 + .018, 0]), .0045), tube([[.050, -.022, 0], [.082, -.006, 0], [.100, .026, 0], [.122, .050, 0]], .0085)].map(k => { const m = new THREE.Mesh(k.translate(0, -.132, 0), steel); m.castShadow = true; m.frustumCulled = false; return m; }));
    const s = new THREE.BufferGeometry(), id = []; s.setAttribute('position', new THREE.BufferAttribute(new Float32Array((SEG + 1) * SIDES * 3), 3)); s.setAttribute('normal', new THREE.BufferAttribute(new Float32Array((SEG + 1) * SIDES * 3), 3)); for (let i = 0; i < SEG; i++) for (let j = 0; j < SIDES; j++) { const a = i * SIDES + j, b = i * SIDES + (j + 1) % SIDES; id.push(a, a + SIDES, b, b, a + SIDES, b + SIDES); } s.setIndex(id);
    const tea = std({ color: lin(.45, .22, .06), emissive: lin(.36, .16, .035), emissiveIntensity: .5, roughness: .12, vertexColors: false, side: THREE.DoubleSide }); stream = new THREE.Mesh(s, tea); top = new THREE.Mesh(new THREE.CircleGeometry(.0205, 14).rotateX(-Math.PI / 2), tea); for (const m of [kettle, stream, top]) { m.frustumCulled = false; m.castShadow = m !== top; m.visible = false; GFX.scene.add(m); } kettle.matrixAutoUpdate = false;
  }
  const J = new THREE.Matrix4(), K = new THREE.Matrix4(), A = V(0, 0, 0), G = V(0, 0, 0), S = V(0, 0, 0), u = V(0, 0, 0), x = V(0, 0, 0), y = V(0, 0, 0), z = V(0, 0, 0);
  const begin = () => { if (kettle) kettle.visible = stream.visible = top.visible = false; };
  /** Draw the kettle in his hand for this picture, and the chai when he pours. joint(side, out): where a hand is; d: metres from the eye. */
  function draw(joint, pouring, d) {
    if (!kettle) return; joint('hand_r', J); A.copy(PALM).applyMatrix4(J); joint('hand_l', K); G.copy(RIM).applyMatrix4(K); u.set(G.x - A.x, 0, G.z - A.z); if (u.lengthSq() < 1e-5) u.set(0, 0, 1); u.normalize();
    const lift = Math.max(0, Math.min(1, (A.y - G.y - .17) / .34)), t = pouring ? .12 + .86 * lift * lift * (3 - 2 * lift) : 0, c = Math.cos(t), s = Math.sin(t); x.set(u.x * c, -s, u.z * c); y.set(u.x * s, c, u.z * s); z.crossVectors(x, y); kettle.matrix.makeBasis(x, y, z).setPosition(A); kettle.visible = true; kettle.matrixWorldNeedsUpdate = true;
    S.copy(A).addScaledVector(x, .123).addScaledVector(y, -.080); const drop = S.y - G.y; if (!pouring || drop < .06) return; const now = GFX.U.uTime.value, P = stream.geometry.attributes.position, N = stream.geometry.attributes.normal, wide = Math.max(1, d / 4.5), ex = G.x - S.x, ez = G.z - S.z, end = drop + .025;
    for (let i = 0; i <= SEG; i++) { const k = i / SEG, r = (.0082 - .0040 * k) * wide * (1 + .22 * Math.sin(k * 21 - now * 26)), w = .0025 * k * Math.sin(now * 9 + k * 11), cx = S.x + ex * k + w, cy = S.y - end * k * k, cz = S.z + ez * k - w; for (let j = 0; j < SIDES; j++) { const a = j / SIDES * 6.2832, q = i * SIDES + j, sx = Math.cos(a), sz = Math.sin(a); P.setXYZ(q, cx + sx * r, cy, cz + sz * r); N.setXYZ(q, sx, 0, sz); } }
    P.needsUpdate = N.needsUpdate = true; stream.visible = top.visible = true; top.position.copy(G); top.position.y -= .008; if (now > puffT || now < puffT - 1) { puffT = now + .16; THINGS.puff(G.x, G.y + .03, G.z, { size: .035, life: 1.3, thick: .16, white: .95, vx: .05 * Math.sin(now * 7), vy: .22, vz: .05 * Math.cos(now * 5), grow: .12 }); }
  }
  return { split, begin, draw };
})();
