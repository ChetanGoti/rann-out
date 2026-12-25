// The front page: one day on the salt. Scrolling flies a camera through pictures rendered from the game's own models.
// One exact picture is shown at a time, never two mixed. When the reader stops, the camera settles on the nearest resting place and a large sharp picture takes over.
// Every picture has a small depth map below it, so haze and dust can drift through the scene at the right distance.
'use strict';
(() => {
  const $ = (s, r = document) => r.querySelector(s), $$ = (s, r = document) => [...r.querySelectorAll(s)], clamp = (v, a = 0, b = 1) => Math.min(b, Math.max(a, v)), ease = t => t * t * (3 - 2 * t);
  const still = matchMedia('(prefers-reduced-motion: reduce)').matches, touch = matchMedia('(pointer: coarse)').matches, canvas = $('#sky'), root = document.documentElement;
  let tall = innerHeight > innerWidth * 1.05;
  // name, pictures and resting places (wide, tall), haze colour and how much of it drifts
  const SHOTS = [
    { id: 'lorry', w: 73, p: 49, air: [1.0, .80, .58, .10] }, { id: 'noon', w: 73, p: 49, air: [.96, .95, .94, .08] },
    { id: 'sunset', w: 73, p: 49, air: [1.0, .60, .32, .08] }, { id: 'moon', w: 73, p: 49, air: [.40, .52, .85, .14] } ], REST = 12;
  const count = s => tall ? s.p : s.w, dir = () => `front/${tall ? 'tall' : 'wide'}/`, file = (id, i) => `${dir()}${id}/${String(i).padStart(2, '0')}.avif`, large = () => Math.max(canvas.width / 16, canvas.height / 9) > (tall ? 1e9 : 172), restFile = (id, i) => `${dir()}${id}/${large() ? 'x' : 'r'}${String(i).padStart(2, '0')}.avif`;

  // ---- pictures: kept small in memory as files, opened a few at a time around the place on show ----------------------------------------
  const store = new Map(), OPEN = touch ? 14 : 26; let busy = 0, queue = [], tick = 0;
  function want(url, first) { let q = store.get(url); if (!q) { q = { url, file: null, bmp: null, go: false, used: 0, w: 0, h: 0 }; store.set(url, q); first ? queue.unshift(q) : queue.push(q); pump(); } else if (first && !q.go) { queue = queue.filter(o => o !== q); queue.unshift(q); pump(); } return q; }
  function pump() { while (busy < 6 && queue.length) { const q = queue.shift(); if (q.go) continue; q.go = true; busy++; fetch(q.url).then(r => { if (!r.ok) throw 0; return r.blob(); }).then(b => { q.file = b; }).catch(() => { q.bad = true; }).finally(() => { busy--; pump(); }); } }
  /** The opened picture, or null while it is still on its way. Asking for it opens it. */
  function open(q) { q.used = tick; if (q.bmp || q.slot) return q; if (q.file && !q.wait && !q.bad) { q.wait = true; createImageBitmap(q.file, { colorSpaceConversion: 'none', premultiplyAlpha: 'none' }).then(b => { q.bmp = b; q.w = b.width; q.h = b.height; trim(); }, () => { q.bad = true; }).finally(() => { q.wait = false; }); } return null; }
  function alive(q) { return q && (q.bmp || q.slot) ? (q.used = tick, q) : null; }   // a picture kept from before may have been cleared from memory since
  function trim() { const o = [...store.values()].filter(q => q.bmp).sort((a, b) => a.used - b.used); while (o.length > OPEN && o[0].used < tick - 2) { const q = o.shift(); q.bmp.close(); q.bmp = null; } }
  function plan(at) { // sparse to dense, nearest flight first
    const order = SHOTS.map((s, i) => [Math.abs(i - at), i]).sort((a, b) => a[0] - b[0]).filter(o => o[0] < 2);
    if (still) { for (const [, i] of order) { const j = restAt(SHOTS[i], .6 * (count(SHOTS[i]) - 1)); want(file(SHOTS[i].id, j)); want(restFile(SHOTS[i].id, j)); } return; }
    for (const step of navigator.connection && (navigator.connection.saveData || /2g/.test(navigator.connection.effectiveType)) ? [12, 4] : [12, 4, 2, 1]) for (const [far, i] of order) { if (far && step < 4) continue; for (let k = 0; k < count(SHOTS[i]); k += step) want(file(SHOTS[i].id, k)); }
  }
  const restAt = (s, f) => clamp(Math.round(f / REST) * REST, 0, count(s) - 1);
  /** The picture nearest to k that is open. The ones around it are opened ahead of time. */
  function nearest(s, k, way = 1) {
    const n = count(s); for (const d of [0, 1, 2, 3, 4, 5, 6, -1, -2]) { const j = k + d * way, q = j >= 0 && j < n && store.get(file(s.id, j)); if (q) open(q); }
    let best = null, closed = null; for (let d = 0; d < n && !best; d++) for (const j of [k - d, k + d]) if (j >= 0 && j < n && !best) { const q = store.get(file(s.id, j)); if (q && (q.bmp || q.slot)) best = q; else if (q && q.file && !closed) closed = q; } if (closed && !best) open(closed); if (best) best.used = tick; return best; }

  // ---- the picture machine ---------------------------------------------------------------------------------------------------------------
  const gl = location.protocol === 'file:' || !window.createImageBitmap ? null : canvas.getContext('webgl', { antialias: false, alpha: false, powerPreference: 'high-performance' });
  if (gl) root.classList.remove('plain');
  const VS = 'attribute vec2 p; varying vec2 v; void main(){ v = p * .5 + .5; gl_Position = vec4(p, 0., 1.); }';
  const FS = `precision highp float; varying vec2 v; uniform sampler2D A, B, C, N; uniform vec2 uRes, uImg, uPtr; uniform float uT, uRest, uTurn, uDust, uZoom, uWipe, uCalm; uniform vec4 uAir, uAir2;
    // a file holds the picture above and its depth map below (one eighth of its height). A resting picture (B) has no depth map: it borrows the one of A
    const float K = 8. / 9.;
    vec3 pic(sampler2D s, vec2 u) { u = clamp(u, vec2(.0006), vec2(.9994)); return texture2D(s, vec2(u.x, (1. - u.y) * K)).rgb; }
    vec3 crisp(sampler2D s, vec2 u) { vec2 e = .8 / uImg; vec3 c = pic(s, u), m = (pic(s, u + vec2(e.x, 0.)) + pic(s, u - vec2(e.x, 0.)) + pic(s, u + vec2(0., e.y)) + pic(s, u - vec2(0., e.y))) * .25; return clamp(c + (c - m) * .55, 0., 1.); }
    float dep(sampler2D s, vec2 u) { u = clamp(u, vec2(.004, .02), vec2(.996, .98)); return texture2D(s, vec2(u.x * .125, K + (1. - u.y) * (1. - K))).r; }
    float h(vec2 p) { p = fract(p * vec2(123.34, 456.21)); p += dot(p, p + 45.32); return fract(p.x * p.y); }
    float fog(vec2 p) { return texture2D(N, p / 32.).r * .55 + texture2D(N, p / 11. + .37).r * .30 + texture2D(N, p / 4.3 + .71).r * .15; }
    vec2 cover() { float a = uRes.x / uRes.y, b = uImg.x / uImg.y; vec2 s = a > b ? vec2(1., b / a) : vec2(a / b, 1.); return (v - .5) * s * uZoom + .5 + uPtr * vec2(.0032, .0022); }
    void main() {
      vec2 u = cover(); float d = dep(A, u); vec3 c = uRest < 1. ? crisp(A, u) : vec3(0.); vec4 air = uAir; if (uRest > 0.) c = mix(c, texture2D(B, vec2(u.x, 1. - u.y)).rgb, uRest);
      if (uTurn > .001) { // the next hour comes through a wall of dust, far things first
        float dd = dep(C, u), w = fog(u * vec2(5., 7.) + vec2(uT * .12, 0.)) * .55 + (1. - u.y) * .20 + d * .05, a = smoothstep(uTurn * 1.5 - .42, uTurn * 1.5 - .12, w); vec3 e = crisp(C, u); c = mix(e, c, a); float edge = a * (1. - a) * 4.; c = mix(c, mix(uAir.rgb, uAir2.rgb, uTurn) * (.72 + .5 * fog(u * 6. - uT * .1)), edge * .72); air = mix(uAir, uAir2, uTurn); d = mix(dd, d, a); }
      if (uWipe >= 0.) { float a = smoothstep(uWipe - .001, uWipe + .001, v.x); c = mix(crisp(C, u), c, a); c += vec3(1., .74, .42) * exp(-abs(v.x - uWipe) * uRes.x * .22) * step(.002, uWipe) * step(uWipe, .998); }
      if (uCalm < .5) {
        float low = smoothstep(.66, .20, u.y), a1 = fog(vec2(u.x * 3.2 - uT * .035, u.y * 9. + uT * .008)), a2 = fog(vec2(u.x * 6. - uT * .09, u.y * 16.)); c = mix(c, air.rgb * mix(.8, 1.1, a2), smoothstep(.45, .85, a1) * smoothstep(.40, .06, d) * low * air.a);
        for (int i = 0; i < 3; i++) { float f = float(i), z = 9. + f * 8.; vec2 g = u * vec2(uRes.x / uRes.y, 1.) * z + vec2(-uT * (.22 - f * .05), sin(uT * .13 + f) * .4 + uT * .03) + uPtr * (.5 - f * .15); vec2 id = floor(g), r = fract(g) - .5 - (vec2(h(id), h(id + 9.)) - .5) * .7; float s = h(id + 3.); c += air.rgb * smoothstep(.010 + .010 * s, 0., length(r)) * step(.84, s) * (.14 + .14 * sin(uT * .9 + s * 40.)) * smoothstep(.70, .30, u.y); }
      }
      c = mix(c, air.rgb, uDust); c += (h(v * uRes + fract(uT)) - .5) * .006; gl_FragColor = vec4(c, 1.);
    }`;
  let prog, loc = {}, slots = [], cloud;
  function shader(t, s) { const o = gl.createShader(t); gl.shaderSource(o, s); gl.compileShader(o); if (!gl.getShaderParameter(o, gl.COMPILE_STATUS)) throw new Error(gl.getShaderInfoLog(o)); return o; }
  const sheet = wrap => { const t = gl.createTexture(); gl.bindTexture(gl.TEXTURE_2D, t); for (const [k, v] of [[gl.TEXTURE_WRAP_S, wrap], [gl.TEXTURE_WRAP_T, wrap], [gl.TEXTURE_MIN_FILTER, gl.LINEAR], [gl.TEXTURE_MAG_FILTER, gl.LINEAR]]) gl.texParameteri(gl.TEXTURE_2D, k, v); return t; };
  function boot() {
    for (const q of store.values()) q.slot = null; prog = gl.createProgram(); gl.attachShader(prog, shader(gl.VERTEX_SHADER, VS)); gl.attachShader(prog, shader(gl.FRAGMENT_SHADER, FS)); gl.bindAttribLocation(prog, 0, 'p'); gl.linkProgram(prog); gl.useProgram(prog); loc = {}; for (let i = 0; i < gl.getProgramParameter(prog, gl.ACTIVE_UNIFORMS); i++) { const u = gl.getActiveUniform(prog, i); loc[u.name] = gl.getUniformLocation(prog, u.name); }
    gl.bindBuffer(gl.ARRAY_BUFFER, gl.createBuffer()); gl.bufferData(gl.ARRAY_BUFFER, new Float32Array([-1, -1, 3, -1, -1, 3]), gl.STATIC_DRAW); gl.enableVertexAttribArray(0); gl.vertexAttribPointer(0, 2, gl.FLOAT, false, 0, 0); gl.pixelStorei(gl.UNPACK_ALIGNMENT, 1);
    slots = Array.from({ length: 8 }, () => ({ t: sheet(gl.CLAMP_TO_EDGE), q: null, used: 0 })); // drifting haze reads one small tile of soft noise, which is far lighter than working it out for every dot
    const S = 256, a = new Float32Array(S * S), out = new Uint8Array(S * S); for (const [n, w] of [[8, .55], [16, .25], [32, .13], [64, .07]]) { const g = Float32Array.from({ length: n * n }, () => Math.random()); for (let y = 0; y < S; y++) for (let x = 0; x < S; x++) { const u = x / S * n, v = y / S * n, i = u | 0, j = v | 0, e = ease(u - i), f = ease(v - j), G = (p, q) => g[(q % n) * n + p % n]; a[y * S + x] += w * ((G(i, j) * (1 - e) + G(i + 1, j) * e) * (1 - f) + (G(i, j + 1) * (1 - e) + G(i + 1, j + 1) * e) * f); } } for (let i = 0; i < a.length; i++) out[i] = clamp((a[i] - .5) * 1.7 + .5) * 255;
    cloud = sheet(gl.REPEAT); gl.texImage2D(gl.TEXTURE_2D, 0, gl.LUMINANCE, S, S, 0, gl.LUMINANCE, gl.UNSIGNED_BYTE, out);
  }
  function bind(unit, q) { gl.activeTexture(gl.TEXTURE0 + unit); let s = q.slot; if (!s) { s = slots.filter(o => o.used !== tick).sort((a, b) => a.used - b.used)[0]; if (s.q) s.q.slot = null; gl.bindTexture(gl.TEXTURE_2D, s.t); gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGB, gl.RGB, gl.UNSIGNED_BYTE, q.bmp); s.q = q; q.slot = s; } else gl.bindTexture(gl.TEXTURE_2D, s.t); s.used = q.used = tick; }
  let fine = 1; function size() { const was = tall; tall = innerHeight > innerWidth * 1.05; const r = Math.max(1, Math.min(devicePixelRatio || 1, touch ? 2.2 : 3840 / innerWidth)) * fine, W = Math.round(innerWidth * r), H = Math.round(canvas.clientHeight * r); if (canvas.width !== W || canvas.height !== H) { canvas.width = W; canvas.height = H; } if (was !== tall) { queue = []; at = -1; pick(true); } measure(); }

  // ---- where the reader is ------------------------------------------------------------------------------------------------------------------
  const acts = $$('section[data-hour]'); let glide = null, marks = [], y = scrollY, at = -1, ptr = [0, 0], aim = [0, 0], leaving = 0, away = null, moved = -1e9, shown = 0, rest = 0, way = 1;
  function measure() { marks = acts.map(a => { const r = a.getBoundingClientRect(); return [r.top + scrollY, a.offsetHeight]; }); }
  /** Which act, and how far through it, with the last part of each act given to the change into the next. */
  function where(y) { const H = innerHeight; let i = 0; while (i < marks.length - 1 && y + H * .5 >= marks[i + 1][0]) i++; const [t, h] = marks[i]; return [i, clamp((y - t) / Math.max(1, h - H)), clamp((y + H * .5 - (t + h - H * .5)) / (H * .5) + 0)]; }
  const ride = { id: 'djlorry', hour: 'moon', was: null, t: 1 }, rideFile = (id, h) => `front/${tall ? 'tall' : 'wide'}/ride/${id}-${h}.avif`, partFile = i => `front/${tall ? 'tall' : 'wide'}/parts/${i}.avif`;
  function got(url, first = true) { return open(want(url, first)); }
  const NIGHT = { morning: [1, .85, .68, .08], noon: [.96, .96, 1, .06], golden: [1, .76, .5, .08], sunset: [1, .6, .34, .07], moon: [.4, .52, .85, .10] };
  /** The exact place on a flight for a scroll position. */
  const spotOn = (s, k) => (still ? .6 : ease(k) * .35 + k * .65) * (count(s) - 1);
  function source(i, k, now) { // what an act shows: its picture, the resting picture if the reader has stopped, and the air
    if (i < 4) { const s = SHOTS[i], n = count(s); if (now === undefined) { const a = nearest(s, still ? restAt(s, spotOn(s, k)) : 0); return a && { a, air: s.air }; }
      const goal = spotOn(s, k), calm = still || now - moved > 130, key = restAt(s, goal), j = calm && Math.abs(shown - key) < .5 ? key : clamp(Math.round(shown), 0, n - 1), a = nearest(s, j, way); if (!a) return null; const r = calm ? open(want(restFile(s.id, key), true)) : null; return { a, r: r && a.url === file(s.id, key) ? r : null, air: s.air }; }
    if (i === 4) { const a = got(rideFile(ride.id, ride.hour)) || alive(ride.was); return a && { a, air: NIGHT[ride.hour] }; }
    const im = [0, 1, 2].map(q => got(partFile(q))); if (!im[0]) return null; const q = clamp(k * 1.15) * 2, j = Math.min(1, Math.floor(q)); return { a: im[j] || im[0], c: im[j + 1] || im[j] || im[0], wipe: clamp((q - j - .06) / .88), air: [.8, .8, 1, .05] };
  }
  let tilted = false, last = 0, t0 = performance.now(), ready = false, lastAct = -1, skip = false, pace = 0;
  function frame(now) {
    requestAnimationFrame(frame); if (document.hidden) return; const dt = Math.min(.05, (now - last) / 1000 || .016); last = now; const T = (now - t0) / 1000;
    const was = y; y = still || glide ? scrollY : y + (scrollY - y) * (1 - Math.exp(-dt * (touch ? 30 : 16))); if (Math.abs(scrollY - y) < .3) y = scrollY; for (const q of [0, 1]) ptr[q] += (aim[q] - ptr[q]) * (1 - Math.exp(-dt * 3.2));
    if (touch && !tilted) aim = [Math.sin(T * .31) * .55, Math.sin(T * .23) * .35]; const [i, k, turn] = where(y); acts[i].style.setProperty('--k', k.toFixed(4)); for (const q of [i, i + 1]) if (acts[q]) acts[q].style.setProperty('--in', q ? clamp((y - marks[q][0]) / (innerHeight * .3) + 1).toFixed(3) : 1); if (i !== at) { at = i; pick(); acts.forEach((a, q) => q !== i && a.style.setProperty('--k', q < i ? 1 : 0)); root.style.setProperty('--sun', ['#ffc46b', '#fff3cf', '#ff9448', '#dfe8ff', '#dfe8ff', '#ffc46b'][i]); } root.style.setProperty('--day', ((i + clamp((y - marks[i][0]) / marks[i][1])) / acts.length).toFixed(4)); root.classList.toggle('bright', i === 1); root.classList.toggle('end', y > marks[5][0] + marks[5][1] - innerHeight * .9);
    if (Math.abs(y - was) > .4) { moved = now; way = y > was ? 1 : -1; } tick++; const calm = now - moved > 130;
    if (i < 4) { const S = SHOTS[i], goal = spotOn(S, k), to = calm ? restAt(S, goal) : goal; shown = still || Math.abs(shown - goal) > 14 || i !== lastAct ? to : shown + (to - shown) * (1 - Math.exp(-dt * (calm ? 3.4 : 22))); lastAct = i; }
    const s = source(i, k, now), nx = turn > 0 && i < acts.length - 1 ? source(i + 1, 0) : null; if (!s || !gl) return;
    rest = s.r ? Math.min(1, rest + dt / .22) : 0; const quiet = calm && !nx && !away && !(rest > 0 && rest < 1) && !(ride.t < 1); if (quiet && (skip = !skip)) return; // nothing moves but the haze: half the pictures a second are enough
    pace = quiet || document.hidden ? 0 : pace * .95 + dt * 1000 * .05; if (pace > 27 && fine > .5 && T > 4) { fine *= .8; pace = 0; size(); } // a slow computer gets fewer dots, not a slow page
    gl.viewport(0, 0, canvas.width, canvas.height); gl.useProgram(prog); const im = s.a, sw = i === 4 && ride.t < 1 && alive(ride.from); if (sw) ride.t = Math.min(1, ride.t + dt / .9);
    const base = sw ? ride.from : s.a, c = sw ? s.a : s.c && !nx ? s.c : nx ? nx.a : s.a; bind(0, base); bind(1, s.r || base); bind(2, c); gl.activeTexture(gl.TEXTURE3); gl.bindTexture(gl.TEXTURE_2D, cloud); ['A', 'B', 'C', 'N'].forEach((n, q) => gl.uniform1i(loc[n], q));
    const S = (n, ...v) => loc[n] !== undefined && gl['uniform' + v.length + 'f'](loc[n], ...v); S('uRes', canvas.width, canvas.height); S('uImg', im.w, im.h * 8 / 9); S('uPtr', still ? 0 : ptr[0], still ? 0 : ptr[1]); S('uT', still ? 3 : T % 4000); S('uRest', sw ? 0 : ease(rest)); S('uTurn', sw ? ease(ride.t) : nx ? turn : 0); S('uWipe', s.c && !nx && !sw ? s.wipe : -1); S('uAir', ...s.air); S('uAir2', ...(nx ? nx.air : s.air)); S('uZoom', still ? 1 : .992 - .03 * leaving); S('uDust', ease(clamp(leaving * 1.25 - .1))); S('uCalm', still ? 1 : 0); gl.drawArrays(gl.TRIANGLES, 0, 3);
    if (!ready) { ready = true; root.classList.add('ready'); } if (away) leaving = Math.min(1, leaving + dt / .95);
    SOUND.at(i, k);
  }
  function pick(quiet) { const i = Math.max(0, at); plan(Math.min(3, i)); if (i >= 3) { got(rideFile(ride.id, ride.hour), false); } if (i >= 4) [0, 1, 2].forEach(q => got(partFile(q), false)); acts.forEach((a, q) => a.classList.toggle('here', q === i)); $$('.hours a').forEach((a, q) => q === i ? a.setAttribute('aria-current', 'true') : a.removeAttribute('aria-current')); }

  // ---- sound: the game's own music, turned on by one tap ---------------------------------------------------------------------------------
  const SOUND = (() => {
    let ac = null, on = false, main, wind, lanes = {}; const LEVEL = [{ wind: .5, drive: .10 }, { wind: .25, drive: .55 }, { wind: .35, calm: .5 }, { wind: .1, party: .75 }, { wind: .1, party: .30 }, { wind: .3, calm: .4 }], LOOP = { drive: 9.984, party: 13.696, calm: 17.408 };
    function start() {
      ac = new (window.AudioContext || window.webkitAudioContext)(); main = ac.createGain(); main.gain.value = 0; main.connect(ac.destination); const n = ac.createBuffer(1, ac.sampleRate * 4, ac.sampleRate), d = n.getChannelData(0); let b = 0; for (let i = 0; i < d.length; i++) { b = b * .985 + (Math.random() * 2 - 1) * .1; d[i] = b; } const s = ac.createBufferSource(); s.buffer = n; s.loop = true; const f = ac.createBiquadFilter(); f.type = 'bandpass'; f.frequency.value = 420; f.Q.value = .5; const g = ac.createGain(), l = ac.createOscillator(), lg = ac.createGain(); l.frequency.value = .09; lg.gain.value = 220; l.connect(lg); lg.connect(f.frequency); l.start(); s.connect(f); f.connect(g); g.gain.value = 0; g.connect(main); s.start(); lanes.wind = g;
      for (const k in LOOP) fetch(`front/sound/${k}.m4a`).then(r => r.arrayBuffer()).then(b => ac.decodeAudioData(b)).then(buf => { const s = ac.createBufferSource(), g = ac.createGain(); s.buffer = buf; s.loop = true; s.loopStart = LOOP[k] - .2; s.loopEnd = LOOP[k] * 2 - .2; g.gain.value = 0; s.connect(g); g.connect(main); s.start(); lanes[k] = g; }).catch(() => {});
    }
    return { get on() { return on; }, toggle() { on = !on; if (!ac) start(); if (on) ac.resume(); main.gain.setTargetAtTime(on ? .9 : 0, ac.currentTime, .25); return on; }, at(i) { if (!ac || !on) return; const q = LEVEL[i] || {}; for (const k in lanes) lanes[k].gain.setTargetAtTime((q[k] || 0) * (1 - leaving * .5) * (k === 'wind' ? 1.6 : 1), ac.currentTime, .5); }, hush() { if (ac) on ? (document.hidden ? ac.suspend() : ac.resume()) : 0; } };
  })();
  document.addEventListener('visibilitychange', () => SOUND.hush());
  const horn = $('.sound'); horn.addEventListener('click', () => { const on = SOUND.toggle(); horn.setAttribute('aria-pressed', on); $('span', horn).textContent = on ? 'Sound on' : 'Sound off'; });

  // ---- choose a truck and an hour -------------------------------------------------------------------------------------------------------------
  const go = $('#go'); function choose(id, hour) { const old = got(rideFile(ride.id, ride.hour)); if (id === ride.id && hour === ride.hour) return; ride.from = old || alive(ride.was); ride.was = ride.from; ride.id = id; ride.hour = hour; ride.t = 1; const q = want(rideFile(id, hour), true), wait = () => { if (ride.id !== id || ride.hour !== hour) return; if (open(q)) { ride.t = still || !ride.from ? 1 : 0; ride.was = q; } else if (!q.bad) setTimeout(wait, 40); }; wait(); link(); }
  function link() { go.href = `play/?${ride.hour === 'moon' ? 'party' : 'free'}&ride=${ride.id}&time=${ride.hour}`; $$('[name=ride]').forEach(e => (e.checked = e.value === ride.id)); $$('[name=time]').forEach(e => (e.checked = e.value === ride.hour)); const l = $(`[name=ride][value=${ride.id}]`); $('#what').textContent = l.dataset.what; go.textContent = `Drive ${l.dataset.go}`; for (const e of $$('.pick :checked')) { const f = e.closest('fieldset'), q = e.parentElement; if (f.scrollWidth > f.clientWidth + 4) f.scrollTo({ left: q.offsetLeft - (f.clientWidth - q.offsetWidth) / 2, behavior: still ? 'auto' : 'smooth' }); } }
  $$('[name=ride]').forEach(e => e.addEventListener('change', () => choose(e.value, ride.hour))); $$('[name=time]').forEach(e => e.addEventListener('change', () => choose(ride.id, e.value))); link();

  // ---- leaving for the game: the truck's dust fills the screen ----------------------------------------------------------------------------
  document.addEventListener('click', e => { const a = e.target.closest('a[href^="play/"]'); if (!a || e.metaKey || e.ctrlKey || e.shiftKey || e.button || still || !gl) return; e.preventDefault(); away = a.getAttribute('href'); root.classList.add('leaving'); const s = source(at, 0), c = s ? s.air.slice(0, 3).map(v => Math.round(v * 255 * .93)) : [230, 200, 170]; try { sessionStorage.setItem('dust', `rgb(${c})`); } catch (e) {} setTimeout(() => { location.href = away; }, 1080); });
  addEventListener('pageshow', e => { if (e.persisted) { leaving = 0; away = null; root.classList.remove('leaving'); } });
  // ---- one quick swipe, one scene --------------------------------------------------------------------------------------------------------------
  /** The places worth stopping at: where each act shows its best picture and its words can be read. */
  function stops() { measure(); const H = innerHeight, end = document.documentElement.scrollHeight - H, at = (i, k) => marks[i][0] + (marks[i][1] - H) * k, foot = marks[5][0] + marks[5][1]; return [0, at(0, .78), at(1, .5), at(2, .5), at(3, .5), at(4, .5), at(5, .86), ...(end - foot > 60 ? [foot] : []), end]; }
  // pull: how hard a scene pulls the page, higher is faster; start: dots within the window (ms) that count as a swipe; flick: finger speed, dots per ms; drag: share of a screen that counts without speed; least: ms between two swipes the same way
  const TUNE = { pull: 5.2, start: 46, window: 130, flick: .13, drag: .09, least: 170 };
  let log = [], peak = 0, low = 0, spent = false, lastWheel = 0, lastDir = 0, stepped = -1e9, rise = 0, lastSize = 0;
  /** Move to a place like a soft spring. A new call only changes where it goes: the speed carries over, so nothing ever jerks or waits. */
  function glideTo(to) { if (glide) { glide.to = to; return; } if (Math.abs(to - scrollY) < 2) return; const g = glide = { to, x: scrollY, v: 0, t: performance.now(), set: scrollY }; const put = v => { scrollTo(0, v); g.set = scrollY; }; (function go(now) { if (glide !== g) return; if (Math.abs(scrollY - g.set) > 90) { glide = null; return; } let dt = Math.min(.05, Math.max(0, now - g.t) / 1000); g.t = now; for (const w = TUNE.pull; dt > 0; dt -= .004) { const h = Math.min(dt, .004); g.v += (w * w * (g.to - g.x) - 2 * w * g.v) * h; g.x += g.v * h; } if (Math.abs(g.to - g.x) < 1.5 && Math.abs(g.v) < 30) { put(g.to); glide = null; return; } put(g.x); requestAnimationFrame(go); })(g.t); }
  /** One scene on or back. During a glide the same way again means the scene after that one; the other way turns round at once. */
  function step(dir, going) { const l = stops(), aim = glide ? glide.to : going, y = aim !== undefined && Math.sign(aim - scrollY) === dir ? aim : scrollY, to = dir > 0 ? l.find(s => s > y + 12) : l.reverse().find(s => s < y - 12); if (to !== undefined) glideTo(to); }
  if (gl && !still) {
    addEventListener('wheel', e => { // a slow scroll stays free. A swipe goes one scene; its own fading rest is spent, but a new push, a pause or a turn is a new swipe, also while the page is moving
      if (e.ctrlKey || Math.abs(e.deltaX) > Math.abs(e.deltaY) || !e.deltaY) return; const now = e.timeStamp, d = e.deltaY * [1, 32, innerHeight][e.deltaMode], size = Math.abs(d), dir = Math.sign(d), gap = now - lastWheel; lastWheel = now;
      if (spent) { const falling = low < peak * .72, was = low; peak = Math.max(peak, size); low = falling || size < peak * .72 ? Math.min(low, size) : size; rise = size > was * 1.6 + 9 ? rise + 1 : 0; const turned = dir !== lastDir && size > 3, more = now - stepped > TUNE.least && (gap > 350 || (gap > 110 && (size > was * 1.6 + 9 || (size >= 80 && Math.abs(size - lastSize) < .5))) || (falling && rise > 1)); if (turned || more) { spent = false; log = []; } }
      lastDir = dir; lastSize = size; if (spent) { e.preventDefault(); return; }
      if (gap > 160 || (log.length && Math.sign(log[0][1]) !== dir)) log = []; log.push([now, d]); while (now - log[0][0] > TUNE.window) log.shift(); if (glide) e.preventDefault();
      if (Math.abs(log.reduce((a, q) => a + q[1], 0)) >= TUNE.start) { e.preventDefault(); spent = true; stepped = now; peak = low = size; log = []; step(dir); }
    }, { passive: false });
    addEventListener('keydown', e => { if (e.defaultPrevented || e.metaKey || e.ctrlKey || e.altKey || /^(INPUT|TEXTAREA|SELECT)$/.test(e.target.tagName)) return; const on = /^(A|BUTTON)$/.test(e.target.tagName), dir = { ArrowDown: 1, PageDown: 1, ArrowUp: -1, PageUp: -1 }[e.key] || (e.key === ' ' && !on ? (e.shiftKey ? -1 : 1) : 0); if (!dir) return; e.preventDefault(); if (!(e.repeat && glide)) step(dir); });
    let f = null; addEventListener('touchstart', e => { const t = e.touches[0], going = glide ? glide.to : undefined; glide = null; f = e.touches.length > 1 ? null : { x: t.clientX, y: t.clientY, s: scrollY, going, way: '', log: [[performance.now(), t.clientY]] }; }, { passive: true }); // a finger on the glass holds the page where it is
    addEventListener('touchmove', e => { if (!f || f.way === 'other') return; if (e.touches.length > 1) { f = null; return; } const t = e.touches[0], dx = t.clientX - f.x, dy = t.clientY - f.y; if (!f.way) { if (Math.abs(dx) < 4 && Math.abs(dy) < 4) return; f.way = Math.abs(dx) > Math.abs(dy) * 1.2 || (dy > 0 && f.s <= 0) ? 'other' : 'scroll'; if (f.way === 'other') return; } if (!e.cancelable) { f.way = 'other'; return; } e.preventDefault(); scrollTo(0, f.s - dy); f.log.push([performance.now(), t.clientY]); if (f.log.length > 8) f.log.shift(); }, { passive: false });
    const lift = () => { if (!f) return; const now = performance.now(), l = f.log.filter(q => now - q[0] < 140), a = l[0], b = l[l.length - 1], v = l.length > 1 ? (a[1] - b[1]) / Math.max(8, b[0] - a[0]) : 0, way = f.y - f.log[f.log.length - 1][1]; if (f.way === 'scroll' && (Math.abs(v) > TUNE.flick || (Math.abs(way) > innerHeight * TUNE.drag && Math.abs(v) > .04) || Math.abs(way) > innerHeight * .22)) step(Math.sign(Math.abs(v) > .04 ? v : way), f.going); else if (f.going !== undefined && !f.way) glideTo(f.going); f = null; }; addEventListener('touchend', lift); addEventListener('touchcancel', lift);
  }
  $$('.hours a').forEach((a, i) => a.addEventListener('click', e => { e.preventDefault(); if (still || !gl) { measure(); scrollTo(0, i ? marks[i][0] : 0); } else glideTo(stops()[i ? i + 1 : 0]); const f = $('h1, h2', acts[i]); f.tabIndex = -1; f.focus({ preventScroll: true }); }));
  if (!touch) addEventListener('pointermove', e => { aim = [e.clientX / innerWidth * 2 - 1, 1 - e.clientY / innerHeight * 2]; }, { passive: true });
  else addEventListener('deviceorientation', e => { if (e.gamma === null) return; tilted = true; aim = [clamp(e.gamma / 22, -1, 1), clamp((e.beta - 45) / 26, -1, 1)]; });
  addEventListener('resize', size); addEventListener('load', measure);
  if (gl) { boot(); canvas.addEventListener('webglcontextlost', e => { e.preventDefault(); }); canvas.addEventListener('webglcontextrestored', () => { boot(); }); }
  size(); y = scrollY; requestAnimationFrame(frame); window.__day = { where: () => where(scrollY), get left() { return queue.length + busy; }, store, get smooth() { return Math.abs(y - scrollY); }, get rest() { return rest; }, get shown() { return shown; }, get fine() { return fine; }, ride };
})();
