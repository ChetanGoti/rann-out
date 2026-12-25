// The ground: salt, mud and shallow water. One world map (heights, mud, crust) feeds both the picture and the driving.
'use strict';
const LAND = (() => {
  const SIZE = 4096, N = 1024, CELL = SIZE / N; // metres across, samples across
  const height = new Float32Array(N * N), mud = new Float32Array(N * N), crust = new Float32Array(N * N);
  const under = Array.from({ length: 8 }, () => new THREE.Vector4(1e6, 1e6, 0, 1)); // x, z, sin, cos of each truck on the ground
  const pools = Array.from({ length: 6 }, () => new THREE.Vector4(0, 0, 1, 0)), poolC = Array.from({ length: 6 }, () => new THREE.Vector3(1, 1, 1)); // party lamps on the salt: x, z, radius, strength, and their colours
  // The reflection costs as much as a second picture, so it is only drawn while there is water to see: a fan of points on the ground ahead is looked at every few pictures.
  const mirrorOn = { value: 1 }, REACH = [3, 6, 10, 16, 24, 34, 47, 64, 86, 115, 150, 195, 250, 320]; let look = 0, wetT = 40;
  GFX.mirror.need = () => {
    if (look-- <= 0) { look = 5; const m = GFX.camera.matrixWorld.elements, a = Math.atan2(-m[8], -m[10]), down = m[9] > .8, x = m[12], z = m[14]; wetT--; for (let i = -9; i <= 9 && wetT < 8; i++) { const b = a + i * (down ? .33 : .085), s = Math.sin(b), c = Math.cos(b); for (const r of REACH) if (at(height, x + s * r, z + c * r) < .035) { wetT = 8; break; } } }
    mirrorOn.value = wetT > 0 ? 1 : 0; return wetT > 0;
  };
  let mesh, tex;
  const hash = (x, y, s) => { let h = Math.imul(x, 374761393) ^ Math.imul(y, 668265263) ^ Math.imul(s, 1274126177); h = Math.imul(h ^ (h >>> 13), 1274126177); return ((h ^ (h >>> 16)) >>> 0) / 4294967296; };
  function noise(x, y, f, s) { // f cells across the whole map, so it tiles
    x *= f; y *= f; const i = Math.floor(x), j = Math.floor(y); let a = x - i, b = y - j; a = a * a * a * (a * (a * 6 - 15) + 10); b = b * b * b * (b * (b * 6 - 15) + 10);
    const m = (p, q) => hash(((p % f) + f) % f, ((q % f) + f) % f, s); return (m(i, j) * (1 - a) + m(i + 1, j) * a) * (1 - b) + (m(i, j + 1) * (1 - a) + m(i + 1, j + 1) * a) * b;
  }
  const S = (a, b, x) => { x = Math.min(1, Math.max(0, (x - a) / (b - a))); return x * x * (3 - 2 * x); };
  /** shape(x, z, land) may edit { h, mud, crust } for places the game needs dry, wet or muddy. */
  function build(shape) {
    const o = { h: 0, mud: 0, crust: 0 };
    for (let j = 0; j < N; j++) for (let i = 0; i < N; i++) {
      const u = i / N, v = j / N, x = (u - 0.5) * SIZE, z = (v - 0.5) * SIZE, wx = u + (noise(u, v, 14, 1) - 0.5) * 0.05, wy = v + (noise(u, v, 14, 2) - 0.5) * 0.05;
      const a = noise(wx, wy, 9, 3), b = noise(wx, wy, 23, 4), c = noise(u, v, 60, 5), d = noise(u, v, 150, 6), e = noise(wx, wy, 31, 7);
      o.h = (a - 0.40) * 0.62 + (b - 0.5) * 0.40 + (c - 0.5) * 0.12 + (d - 0.5) * 0.05; o.mud = S(0.60, 0.78, e * 0.7 + d * 0.3); o.crust = S(-0.02, 0.10, o.h) * (0.75 + 0.5 * c);
      if (shape) shape(x, z, o); const k = j * N + i; height[k] = o.h; mud[k] = o.mud; crust[k] = Math.min(1.2, o.crust);
    }
    const half = new Uint16Array(N * N * 4), H = THREE.DataUtils.toHalfFloat; for (let k = 0; k < N * N; k++) { half[k * 4] = H(height[k]); half[k * 4 + 1] = H(mud[k]); half[k * 4 + 2] = H(crust[k]); half[k * 4 + 3] = H(1); }
    tex = new THREE.DataTexture(half, N, N, THREE.RGBAFormat, THREE.HalfFloatType); tex.wrapS = tex.wrapT = THREE.RepeatWrapping; tex.magFilter = tex.minFilter = THREE.LinearFilter; tex.needsUpdate = true; makeMesh();
  }
  function at(arr, x, z) { // the same bilinear read the graphics card does
    const u = (x / SIZE + 0.5) * N - 0.5, v = (z / SIZE + 0.5) * N - 0.5, i = Math.floor(u), j = Math.floor(v), a = u - i, b = v - j, w = q => ((q % N) + N) % N, r0 = w(j) * N, r1 = w(j + 1) * N, c0 = w(i), c1 = w(i + 1);
    return (arr[r0 + c0] * (1 - a) + arr[r0 + c1] * a) * (1 - b) + (arr[r1 + c0] * (1 - a) + arr[r1 + c1] * a) * b;
  }
  function makeMesh() {
    const R = 104, A = GFX.Q.phone || CHEAP ? 120 : 200, pos = new Float32Array((R * A + 1) * 3), idx = []; // rings round the eye, tight near and wide far
    for (let r = 0; r < R; r++) for (let a = 0; a < A; a++) { const q = 0.8 * Math.pow(9000 / 0.8, r / (R - 1)), t = (a / A) * Math.PI * 2, k = (1 + r * A + a) * 3; pos[k] = Math.cos(t) * q; pos[k + 2] = Math.sin(t) * q; }
    for (let a = 0; a < A; a++) idx.push(0, 1 + ((a + 1) % A), 1 + a);
    for (let r = 0; r < R - 1; r++) for (let a = 0; a < A; a++) { const p = 1 + r * A + a, q = 1 + r * A + ((a + 1) % A); idx.push(p, q, p + A, q, q + A, p + A); }
    const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.BufferAttribute(pos, 3)); g.setIndex(idx);
    const T = GFX.TEX, mat = new THREE.ShaderMaterial({
      lights: true, fog: false, defines: { RELIEF: GFX.Q.relief ? 1 : 0, MIRROR: GFX.Q.mirror ? 1 : 0 },
      uniforms: { ...THREE.UniformsUtils.clone(THREE.UniformsLib.lights), ...GFX.U, uMap: { value: tex }, uSaltN: { value: T.salt_n }, uSaltD: { value: T.salt_d }, uFine: { value: T.fine }, uCloud: { value: T.cloud },
        uEye: { value: GFX.camera.position }, uMirror: { value: GFX.mirror.rt ? GFX.mirror.rt.texture : null }, uMirrorMat: { value: GFX.mirror.mat }, uMirrorOn: mirrorOn, uRipple: { value: new THREE.Vector4(0, 0, 0, 0) }, uUnder: { value: under }, uPool: { value: pools }, uPoolC: { value: poolC } },
      vertexShader: /* glsl */`
        #include <common>
        #include <shadowmap_pars_vertex>
        ${GFX.SKY}
        uniform vec3 uEye; uniform sampler2D uMap; varying vec3 vW, vSkyUp, vSkyX, vSkyZ; varying vec2 vSunXZ; varying float vThin;
        void main() {
          vec3 p = vec3(position.x + uEye.x, 0.0, position.z + uEye.z); float d = length(position.xz);
          p.y = max(textureLod(uMap, p.xz / ${SIZE.toFixed(1)} + 0.5, 0.0).r, 0.0) * smoothstep(260.0, 90.0, d); vW = p;
          vec3 q = p; q.y -= 0.16 * smoothstep(3.9, 3.0, abs(p.x)) * step(p.z, 740.0) * smoothstep(54.0, 62.0, abs(p.z + 575.0)); // tucked under the asphalt, so it never pokes through
          vec3 transformedNormal = normalMatrix * vec3(0.0, 1.0, 0.0); vec4 worldPosition = vec4(p, 1.0);
          { vec3 X1 = skyBase(normalize(vec3(0.5, 0.55, 0.0)), 0.25), X0 = skyBase(normalize(vec3(-0.5, 0.55, 0.0)), 0.25), Z1 = skyBase(normalize(vec3(0.0, 0.55, 0.5)), 0.25), Z0 = skyBase(normalize(vec3(0.0, 0.55, -0.5)), 0.25); vSkyUp = mix(skyBase(vec3(0.0, 1.0, 0.0), 0.25), (X0 + X1 + Z0 + Z1) * 0.25, 0.4); vSkyX = (X1 - X0) * 1.6; vSkyZ = (Z1 - Z0) * 1.6; vSunXZ = normalize(uSun.xz); float k = -max(uEye.y, 0.05) / 34.0; vThin = pow(clamp((1.0 - exp(-k)) / k, 0.0, 3.0), 1.25); } // light from the sky, worked out once for the whole ground
          #include <shadowmap_vertex>
          gl_Position = projectionMatrix * viewMatrix * vec4(q, 1.0);
        }`,
      fragmentShader: /* glsl */`
        #include <common>
        #include <packing>
        #include <lights_pars_begin>
        #include <shadowmap_pars_fragment>
        #include <shadowmask_pars_fragment>
        ${GFX.SKY}
        uniform sampler2D uMap, uSaltN, uSaltD, uFine, uCloud, uMirror; uniform vec3 uEye; uniform float uMirrorOn; uniform mat4 uMirrorMat; uniform vec4 uRipple, uUnder[8], uPool[6]; uniform vec3 uPoolC[6]; varying vec3 vW, vSkyUp, vSkyX, vSkyZ; varying vec2 vSunXZ; varying float vThin;
        const float TILE = 11.0, RISE = 0.075;
        mat2 rot(float a) { float c = cos(a), s = sin(a); return mat2(c, -s, s, c); }
        void main() {
          vec3 ray = vW - uEye; float dist = length(ray); vec3 V = -ray / dist, L = uSun; vec2 p = vW.xz;
          vec4 land = texture2D(uMap, p / ${SIZE.toFixed(1)} + 0.5); vec4 cl = texture2D(uCloud, p / 310.0), cl2 = texture2D(uCloud, p.yx / 73.0);
          float near = 1.0 - smoothstep(20.0, 44.0, dist + (cl2.b - 0.5) * 20.0), close = 1.0 - smoothstep(9.0, 21.0, dist);
          vec2 uv = p / TILE, dx = dFdx(uv), dy = dFdy(uv); float lod = max(0.0, 0.5 * log2(max(dot(dx, dx), dot(dy, dy)) * 4194304.0) - 0.6), shade = 1.0;
          #if RELIEF
          if (close > 0.01) { // step into the crust so the ridges stand up
            float n = floor(mix(3.0, 9.0, close)); vec2 st = -V.xz / max(V.y, 0.14) * RISE * close / TILE / n; float z = 1.0, h = textureLod(uSaltN, uv, lod).b, ph = h; vec2 u = uv;
            for (float i = 0.0; i < 9.0; i++) { if (h >= z || i >= n) break; ph = h; u += st; z -= 1.0 / n; h = textureLod(uSaltN, u, lod).b; }
            float a = h - z, b = (z + 1.0 / n) - ph; uv = mix(u, u - st, clamp(a / max(a + b, 1e-4), 0.0, 1.0));
          }
          #endif
          vec3 na = vec3(0.5), da = vec3(0.5); if (near > 0.004) { na = textureGrad(uSaltN, uv, dx, dy).rgb; da = textureGrad(uSaltD, uv, dx, dy).rgb; }
          #if RELIEF
          if (near > 0.06) { // the low sun throws each ridge's shadow across the plate
            float sl = L.y / length(L.xz), base = na.b * RISE, oc = 0.0; vec2 dir = normalize(L.xz) / TILE;
            for (float i = 1.0; i < 7.0; i++) { float s = i * i * 0.0140 + 0.004; if (oc >= 1.0) break; oc = max(oc, (textureLod(uSaltN, uv + dir * s, lod).b * RISE - base - sl * s) / (0.006 + s * 0.05)); }
            shade = 1.0 - clamp(oc, 0.0, 1.0) * near * 0.85;
          }
          #endif
          vec2 uvb = rot(0.65) * p / 27.0 + 0.37, bx = dFdx(uvb), by = dFdy(uvb); vec3 nb = vec3(0.5), db = vec3(0.5); if (near < 0.996) { nb = textureGrad(uSaltN, uvb, bx, by).rgb; db = textureGrad(uSaltD, uvb, bx, by).rgb; }
          vec3 nx = mix(nb, na, near), dt = mix(db, da, near); vec2 nn = (nx.rg * 2.0 - 1.0); nn = mix(rot(-0.65) * nn, nn, near);
          vec3 fi = vec3(0.5); if (dist < 42.0) fi = textureLod(uFine, p / 0.83, max(0.0, log2(dist * 0.12))).rgb; float fk = 1.0 - smoothstep(4.0, 16.0, dist); 
          float edge = land.b, relief = mix(0.25, 1.0, clamp(edge, 0.0, 1.0)), hd = nx.b;
          // where the crust is thin it breaks and the dark mud shows through
          float broken = smoothstep(0.42, 0.62, land.g * 0.85 + dt.g * 0.42 - hd * 0.55 + (cl.g - 0.5) * 0.35 + smoothstep(0.09, 0.0, land.r) * 0.38);
          // water finds the low ground; crust edges stand out of it
          float surf = land.r + (hd - 0.34) * 0.085 * relief, lw = mix(0.010, 0.05, smoothstep(20.0, 160.0, dist)), wet = 1.0 - smoothstep(-lw, lw, mix(surf, land.r + 0.004, smoothstep(60.0, 220.0, dist)));
          float damp = 1.0 - smoothstep(0.0, 0.11, surf);
          vec3 N = normalize(vec3(nn.x * 1.25 * relief + (fi.r - 0.5) * 0.9 * fk, 1.0, nn.y * 1.25 * relief + (fi.g - 0.5) * 0.9 * fk));
          vec3 salt = mix(vec3(0.90, 0.875, 0.85), vec3(0.74, 0.655, 0.58), smoothstep(0.35, 0.95, dt.g * 0.75 + (cl.b - 0.4) * 0.6)); salt = mix(salt, vec3(0.94, 0.93, 0.92), smoothstep(0.42, 0.75, hd) * 0.8);
          salt *= 0.86 + 0.22 * cl2.g; vec3 dirt = mix(vec3(0.205, 0.145, 0.108), vec3(0.32, 0.235, 0.175), dt.r * 0.7 + cl2.r * 0.3); 
          vec3 alb = mix(salt, dirt, broken * 0.92); alb *= mix(1.0, 0.52, damp * (1.0 - wet) * (0.35 + 0.65 * broken)); alb *= mix(1.0, 0.72 + 0.56 * dt.r, 0.8);
          float ao = mix(1.0, 0.45 + 0.85 * dt.r, 0.85), shd = getShadowMask(), sh = shd * shade;
          if (dist < 90.0) for (int i = 0; i < 8; i++) { vec2 e = p - uUnder[i].xy; if (dot(e, e) > 25.0) continue; e = abs(vec2(e.x * uUnder[i].w - e.y * uUnder[i].z, e.x * uUnder[i].z + e.y * uUnder[i].w)) - vec2(0.62, 2.1); ao *= mix(0.16, 1.0, smoothstep(-0.45, 0.85, length(max(e, 0.0)) + min(max(e.x, e.y), 0.0))); } // a truck shuts out the sky below it
          vec3 lampL = vec3(0.0); if (dist < 240.0) { // headlamps when it is dark: two soft fingers of light in front of the nearest trucks; and the party's lamps
            if (uNight > 0.02) for (int i = 0; i < 8; i++) { vec2 e = p - uUnder[i].xy; if (dot(e, e) > 2500.0) continue; e = vec2(e.x * uUnder[i].w - e.y * uUnder[i].z, e.x * uUnder[i].z + e.y * uUnder[i].w); float f = e.y - 2.0; if (f < 0.0) continue; float w = 1.0 + f * 0.17; vec2 g = (vec2(e.x - 0.62, e.x + 0.62) / w); lampL += vec3(1.0, 0.80, 0.55) * (exp(-g.x * g.x * 1.6) + exp(-g.y * g.y * 1.6)) * smoothstep(0.0, 5.0, f) * (1.0 - smoothstep(14.0, 48.0, f)) * uNight * 0.75; }
            if (uPool[4].w > 0.01) for (int i = 0; i < 6; i++) { if (uPool[i].w < 0.01) continue; float d = length(p - uPool[i].xy) / uPool[i].z; if (d < 1.6) lampL += uPoolC[i] * uPool[i].w * (1.0 - smoothstep(0.35, 1.6, d)); } }
          float nl = dot(N, L), wrap = mix(max(nl, 0.0), clamp((nl + 0.22) / 1.22, 0.0, 1.0), 0.5 * (1.0 - broken));
          vec3 amb = (vSkyUp + vSkyX * N.x + vSkyZ * N.z) * 0.55 + uZen * 0.75 + uBelt * 0.12;
          vec3 col = alb * (uSunCol * 1.35 * wrap * sh + amb * ao + lampL * (0.45 + 0.55 * clamp(N.y * 1.6 - 0.6, 0.0, 1.0)) * ao);
          // light skating across damp crystal towards the sun
          vec3 H = normalize(V + L); float rough = mix(mix(0.62, 0.40, damp), 0.34, broken * damp), a2 = rough * rough * rough * rough, nh = max(dot(N, H), 0.0), dd = nh * nh * (a2 - 1.0) + 1.0;
          float fr = pow(clamp(1.0 - dot(N, V), 0.0, 1.0), 5.0), spec = a2 / (3.1416 * dd * dd) * (0.04 + 0.96 * pow(clamp(1.0 - dot(V, H), 0.0, 1.0), 5.0)) * max(nl, 0.0) * 0.5; col += uSunCol * spec * sh * (0.6 + 0.8 * dt.b);
          if (fr > 0.006) col += skyBase(reflect(-V, normalize(vec3(N.x * 0.4, 1.0, N.z * 0.4))), 0.5) * fr * mix(0.10, 0.34, damp) * ao;
          if (dist < 34.0 && nh > 0.55) { float tw = pow(max(dot(normalize(N + vec3(fi.r - 0.5, 0.0, fi.g - 0.5) * 2.6), H), 0.0), 90.0) * smoothstep(0.35, 0.8, dt.b + fi.b * 0.3); col += uSunCol * tw * 1.6 * sh * (1.0 - broken) * (1.0 - smoothstep(8.0, 34.0, dist)); }
          if (wet > 0.002) { // a hand's depth of still water
            vec2 q = p * 0.35; vec3 r1 = texture2D(uFine, q * 0.21 + uTime * vec2(0.012, 0.008)).rgb, r2 = texture2D(uFine, q.yx * 0.13 - uTime * vec2(0.009, 0.013)).rgb; vec2 rp = (r1.rg + r2.rg - 1.0) * (0.022 + 0.03 * cl.g);
            vec2 e = p - uRipple.xy; float rd = length(e); rp += e / max(rd, 0.2) * sin(rd * 5.0 - uTime * 14.0) * uRipple.z * exp(-rd * 0.22) * 0.10;
            vec3 Nw = normalize(vec3(rp.x, 1.0, rp.y)), R = reflect(-V, Nw); R.y = abs(R.y); vec3 refl;
            #if MIRROR
            vec4 mp = uMirrorMat * vec4(vW.x, 0.0, vW.z, 1.0); vec2 mu = mp.xy / mp.w + rp * vec2(0.9, 1.5) * clamp(6.0 / dist + 0.12, 0.0, 1.0); if (uMirrorOn > 0.5) refl = texture2D(uMirror, clamp(mu, 0.002, 0.998)).rgb; else
            #endif
            refl = skyBase(R, 1.0);
            float f = 0.025 + 0.975 * pow(clamp(1.0 - dot(Nw, V), 0.0, 1.0), 4.2), depth = clamp(-surf * 9.0, 0.0, 1.0); vec3 under = col * mix(vec3(0.62, 0.58, 0.55), vec3(0.26, 0.24, 0.25), depth);
            float g = pow(max(dot(reflect(-V, Nw), L), 0.0), 700.0); vec3 water = mix(under, refl, clamp(f, 0.0, 0.97)) + uSunCol * g * 6.0 * shd; col = mix(col, water, wet);
          }
          float mir = smoothstep(260.0, 1500.0, dist) * smoothstep(0.28, 0.60, cl.g * 0.5 + cl2.b * 0.3 + 0.25 * sin(p.x * 0.004 + p.y * 0.007) + 0.12); // far off, the ground turns to sky
          if (mir > 0.003) col = mix(col, skyBase(normalize(vec3(-V.x, 0.03, -V.z)), 0.8), mir * 0.75);
          float air = 1.0 - exp(-pow(dist * uHaze, 1.25) * vThin); // the same haze as everything else, with the sums the ground can share left out
          if (air > 0.002) { vec2 hz = ray.xz / max(length(ray.xz), 1e-3); float s = clamp(dot(hz, vSunXZ) * 0.5 + 0.5, 0.0, 1.0), g = max(dot(hz, uSun.xz), 0.0), g2 = g * g; vec3 far = mix(mix(uZen, mix(uHor, uHorSun, pow(s, 3.2)), 0.948), uBelt, 0.55 * (1.0 - s * s) * 0.248) + uSunCol * 0.9 * (0.050 * g2 * g2 * g2 + (g > 0.86 ? 0.10 * pow(g, 40.0) + 0.28 * pow(g, 400.0) : 0.0)); col = mix(col, far, air); }
          gl_FragColor = vec4(col, 1.0);
        }`,
    });
    if (mesh) { GFX.scene.remove(mesh); mesh.geometry.dispose(); }
    mesh = new THREE.Mesh(g, mat); mesh.frustumCulled = false; mesh.receiveShadow = true; mesh.renderOrder = 1; /* after the solid things, so hidden ground is never worked out */ GFX.scene.add(mesh); GFX.mirror.hide.push(mesh);
  }
  return { hard: () => false, SIZE, build, height: (x, z) => at(height, x, z), y: (x, z) => Math.max(0, at(height, x, z)), mud: (x, z) => at(mud, x, z), crust: (x, z) => at(crust, x, z),
    /** 0 dry .. 1 under water */ wet: (x, z) => 1 - S(-0.03, 0.045, at(height, x, z)), smooth: S, noise, under, pools, poolC, get mesh() { return mesh; } };
})();
