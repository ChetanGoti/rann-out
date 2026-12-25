// Light, air and the final picture: one sky shared by the dome, the haze, the water and the salt.
'use strict';
const GFX = (() => {
  const V3 = (x, y, z) => new THREE.Vector3(x, y, z), C = (r, g, b) => new THREE.Vector3(r, g, b);
  const phone = matchMedia('(pointer: coarse)').matches || /[?&]phone/.test(location.search);
  const Q = { // what this machine is asked to draw
    cheap: CHEAP, phone, shadow: CHEAP ? 0 : phone ? 1024 : 3072, msaa: CHEAP ? 0 : phone ? 2 : 4, post: !CHEAP, mirror: CHEAP ? 0 : phone ? 0.25 : 0.42,
    relief: !CHEAP && !phone, dust: 1, out: CHEAP ? 0.5 : Math.min(devicePixelRatio || 1, phone ? 1.4 : 1.6), /* the picture is worked out at `ratio` and then brought, sharpened, to `out` */ ratio: CHEAP ? 0.5 : Math.min(devicePixelRatio || 1, phone ? 1.4 : 1.2),
  };
  const canvas = document.getElementById('view');
  const renderer = new THREE.WebGLRenderer({ canvas, antialias: false, powerPreference: 'high-performance' });
  renderer.setPixelRatio(1); renderer.outputColorSpace = THREE.LinearSRGBColorSpace; renderer.toneMapping = THREE.NoToneMapping;
  renderer.shadowMap.enabled = Q.shadow > 0; renderer.shadowMap.type = THREE.PCFShadowMap; renderer.info.autoReset = false;
  const scene = new THREE.Scene(), camera = new THREE.PerspectiveCamera(60, 16 / 9, 0.15, 14000);

  // ---- the shared sky ------------------------------------------------------------------------
  const U = {
    uLamp: { value: new THREE.Vector4(12.7, 2.35, -6.2, 9) }, uSun: { value: V3(0, 0.1, 1) }, uSunCol: { value: C(3, 1.4, 0.5) }, uZen: { value: C(0.1, 0.15, 0.3) }, uHor: { value: C(0.5, 0.35, 0.38) },
    uHorSun: { value: C(1.3, 0.6, 0.25) }, uBelt: { value: C(0.6, 0.35, 0.4) }, uHaze: { value: 0.00085 }, uTime: { value: 0 }, uAmb: { value: 1 }, uNight: { value: 0 }, uBoom: { value: new THREE.Vector4(0, 0, 0, 0) }, uBoomC: { value: C(1, .7, .42) }, uInMirror: { value: 0 },
  };
  const SKY = /* glsl */`
    uniform vec3 uSun, uSunCol, uZen, uHor, uHorSun, uBelt; uniform float uHaze, uTime, uAmb, uNight;
    vec3 skyBase(vec3 d, float glow) {
      float h = max(d.y, 0.0), s = clamp(dot(normalize(d.xz + 1e-5), normalize(uSun.xz)) * 0.5 + 0.5, 0.0, 1.0);
      vec3 hor = mix(uHor, uHorSun, pow(s, 3.2)), c = mix(uZen, hor, exp(-h * mix(5.2, 3.6, s))); float b = (h - 0.13) * 10.0;
      if (b < 2.6) c = mix(c, uBelt, 0.55 * (1.0 - s * s) * exp(-b * b));
      float g = max(dot(d, uSun), 0.0), g2 = g * g, k = 0.050 * g2 * g2 * g2; if (g > 0.86) k += 0.10 * pow(g, 40.0) + 0.28 * pow(g, 400.0);
      return c + uSunCol * glow * k;
    }
    vec3 airTo(vec3 col, vec3 ray) { // haze between the eye and a point: thick near the ground, thin up high
      float dist = length(ray); vec3 d = ray / max(dist, 1e-3); float k = ray.y / 34.0;
      float thin = abs(k) < 1e-3 ? 1.0 : (1.0 - exp(-k)) / k;
      float a = 1.0 - exp(-pow(dist * uHaze * clamp(thin, 0.0, 3.0), 1.25)); if (a < 0.002) return col;
      return mix(col, skyBase(normalize(vec3(d.x, max(d.y, 0.0) * 0.5 + 0.012, d.z)), 0.9), a);
    }`;
  // every built-in material gets the same air instead of plain fog
  THREE.ShaderChunk.fog_pars_vertex = '#ifdef USE_FOG\n varying vec3 vAir;\n#endif';
  THREE.ShaderChunk.fog_vertex = '#ifdef USE_FOG\n vAir = mvPosition.xyz;\n#endif';
  THREE.ShaderChunk.fog_pars_fragment = '#ifdef USE_FOG\n varying vec3 vAir;\n' + SKY + '\n#endif';
  THREE.ShaderChunk.fog_fragment = '#ifdef USE_FOG\n gl_FragColor.rgb = airTo(gl_FragColor.rgb, transpose(mat3(viewMatrix)) * vAir);\n#endif';
  scene.fog = new THREE.Fog(0xffffff, 1, 2);

  /** Finish a built-in material: shared sky uniforms, plus optional shader edits { find: replace }. */
  function finish(mat, edits, uniforms, key) {
    mat.onBeforeCompile = sh => {
      Object.assign(sh.uniforms, U, uniforms || {});
      if (edits) for (const part of ['vertexShader', 'fragmentShader']) for (const [k, v] of Object.entries(edits[part] || {})) {
        if (!sh[part].includes(k)) console.warn('shader edit not found', k); sh[part] = sh[part].replace(k, v);
      }
    };
    mat.customProgramCacheKey = () => key || (edits ? JSON.stringify(edits) : 'plain');
    return mat;
  }

  const TEX = {};
  function loadTextures(aniso) {
    return Promise.all(Object.entries(TEXTURES).map(([k, src]) => new Promise((ok, no) => {
      const im = new Image(); im.onload = () => {
        let pic = im; if (Q.phone && /^(folk|camel|lorry|hut)/.test(k) && im.width > 512) { pic = document.createElement('canvas'); pic.width = im.width >> 1; pic.height = im.height >> 1; pic.getContext('2d').drawImage(im, 0, 0, pic.width, pic.height); } const t = TEX[k.replace(/_insp[a-z]+_/, '_boss_')] = new THREE.Texture(pic); /* the leader of the Namkeen Gang has an older name in the picture file */ t.wrapS = t.wrapT = THREE.RepeatWrapping; t.anisotropy = aniso;
        t.colorSpace = /^(cloth|wall|hut|hutin)$|_d$/.test(k) ? THREE.SRGBColorSpace : THREE.NoColorSpace; t.flipY = !/^(cloth|wall|lorry|folk|camel|hut)/.test(k); t.needsUpdate = true; ok();
      }; im.onerror = no; im.src = src;
    })));
  }

  // ---- dome ------------------------------------------------------------------------------------
  let dome, envScene, pmrem, envRT;
  function buildSky() {
    const mat = new THREE.ShaderMaterial({
      side: THREE.BackSide, depthWrite: false, depthTest: false, fog: false, uniforms: { ...U, uCloud: { value: TEX.cloud }, uGround: { value: 0 } },
      vertexShader: 'varying vec3 vD; void main(){ vD = position; vec4 p = projectionMatrix * mat4(mat3(viewMatrix)) * vec4(position, 1.0); gl_Position = p.xyww; }',
      fragmentShader: SKY + /* glsl */`
        varying vec3 vD; uniform sampler2D uCloud; uniform float uGround;
        void main() {
          vec3 d = normalize(vD); float up = max(d.y, 0.0); vec3 c = skyBase(vec3(d.x, up, d.z), 1.0);
          float g = max(dot(d, uSun), 0.0);
          if (d.y > 0.0) {
            vec2 uv = d.xz / (d.y + 0.16); vec2 w = vec2(uTime * 0.0012, uTime * 0.0004);
            float a = texture2D(uCloud, uv * 0.085 + w).r, b = texture2D(uCloud, uv.yx * 0.17 - w * 1.4 + 0.3).g, e = texture2D(uCloud, uv * 0.05 + 0.6 + w * 0.6).b;
            float fade = smoothstep(0.015, 0.16, d.y), thin = clamp(a * 0.95 + b * 0.55 * e, 0.0, 1.0) * fade;
            float s = pow(clamp(dot(normalize(d.xz + 1e-5), normalize(uSun.xz)) * 0.5 + 0.5, 0.0, 1.0), 2.0);
            vec3 lit = mix(uBelt * 1.25 + uZen * 0.4, uHorSun * 1.05 + uSunCol * 0.10, s) + uSunCol * (0.10 * pow(g, 5.0) + 0.5 * pow(g, 60.0));
            vec3 under = mix(uZen, uBelt, 0.6) * 0.95;
            c = mix(c, mix(lit, under, clamp(b * e * 1.3 - 0.15, 0.0, 0.7)), thin * 0.82);
          }
          if (uNight > 0.01 && d.y > 0.0) { // stars, thin near the moon and in the haze, and a full moon with its grey seas
            vec3 q = d * 210.0, c0 = floor(q), h3 = fract(sin(vec3(dot(c0, vec3(12.99, 78.23, 37.72)), dot(c0, vec3(39.35, 11.14, 83.16)), dot(c0, vec3(73.16, 52.24, 9.15)))) * 43758.55); float r = length(fract(q) - 0.25 - h3 * 0.5), tw = 0.75 + 0.25 * sin(uTime * (1.5 + h3.x * 3.0) + h3.y * 40.0);
            c += mix(vec3(0.75, 0.85, 1.2), vec3(1.2, 0.95, 0.75), h3.z) * step(0.93, h3.x) * smoothstep(0.24, 0.03, r) * (0.7 + 4.5 * h3.y * h3.y) * tw * uNight * smoothstep(0.03, 0.35, d.y) * (1.0 - pow(g, 9.0));
            float sea = texture2D(uCloud, (d.xy - uSun.xy) * 9.0 + 0.4).b; c = mix(c, vec3(1.9, 1.95, 2.0) * (0.62 + 0.75 * sea), smoothstep(0.99895, 0.99910, g) * smoothstep(0.6, 1.0, uNight)); }
          c += uSunCol * vec3(1.0, 1.05, 1.0) * 5.0 * smoothstep(0.99986, 0.99993, g) * step(0.0, d.y + 0.01) * (1.0 - uNight);
          if (uGround > 0.5) c = mix(c, (uHor * 0.62 + uSunCol * 0.19 + uZen * 0.35) * vec3(0.96, 0.88, 0.84), smoothstep(0.01, -0.04, d.y));
          gl_FragColor = vec4(min(c, vec3(60.0)), 1.0);
        }`,
    });
    dome = new THREE.Mesh(new THREE.SphereGeometry(1, 48, 32), mat); dome.frustumCulled = false; dome.renderOrder = -10; scene.add(dome);
    envScene = new THREE.Scene(); const em = mat.clone(); em.uniforms = { ...mat.uniforms, uGround: { value: 1 } }; const e = new THREE.Mesh(dome.geometry, em); e.frustumCulled = false; envScene.add(e);
    pmrem = new THREE.PMREMGenerator(renderer);
  }
  const sun = new THREE.DirectionalLight(0xffffff, 1); scene.add(sun, sun.target);
  if (Q.shadow) {
    sun.castShadow = true; sun.shadow.mapSize.set(Q.shadow, Q.shadow); const k = Q.phone ? 34 : 62;
    Object.assign(sun.shadow.camera, { left: -k, right: k, top: k * 0.42, bottom: -k * 0.42, near: 1, far: 420 }); sun.shadow.bias = -0.0006; sun.shadow.normalBias = 0.03; sun.shadow.radius = 2.2;
  }

  // ---- time of day: 0 soft early gold, 1 the last light. The free run goes further: -0.6 is noon, 1.3 a full moon ---------------
  const KEY = [ // t, sun height (deg), sun, zenith, horizon away, horizon at the sun, pink band, haze
    [-0.6, 58, [2.05, 1.92, 1.72], [0.115, 0.27, 0.62], [0.62, 0.72, 0.86], [0.80, 0.84, 0.90], [0.60, 0.68, 0.80], 0.00050],
    [0.0, 27, [3.3, 2.75, 2.05], [0.145, 0.265, 0.50], [0.58, 0.60, 0.64], [1.05, 0.90, 0.70], [0.56, 0.52, 0.56], 0.00062],
    [0.45, 15, [3.5, 2.25, 1.20], [0.135, 0.225, 0.44], [0.58, 0.48, 0.50], [1.22, 0.80, 0.46], [0.62, 0.42, 0.45], 0.00072],
    [0.78, 7.2, [3.5, 1.55, 0.58], [0.115, 0.165, 0.36], [0.52, 0.34, 0.39], [1.32, 0.62, 0.27], [0.64, 0.33, 0.38], 0.00082],
    [1.0, 2.2, [2.6, 0.80, 0.22], [0.070, 0.095, 0.24], [0.34, 0.20, 0.28], [1.10, 0.38, 0.13], [0.46, 0.21, 0.29], 0.00095],
    [1.12, 0.6, [0.10, 0.04, 0.03], [0.030, 0.045, 0.13], [0.12, 0.09, 0.17], [0.40, 0.17, 0.12], [0.17, 0.10, 0.18], 0.00090],
    [1.13, 5, [0.02, 0.02, 0.03], [0.028, 0.043, 0.13], [0.115, 0.09, 0.17], [0.36, 0.16, 0.13], [0.16, 0.10, 0.18], 0.00090],
    [1.3, 15.5, [0.80, 0.95, 1.32], [0.022, 0.042, 0.115], [0.075, 0.105, 0.20], [0.15, 0.19, 0.31], [0.07, 0.09, 0.18], 0.00070],
  ];
  let azSun = 0.42, night = 0, lastEnv = -9, cold = false; // cold: the winter light of the last scene
  function setTime(t, force) {
    let i = 0; while (i < KEY.length - 2 && t > KEY[i + 1][0]) i++;
    const a = KEY[i], b = KEY[i + 1], k = Math.min(1, Math.max(0, (t - a[0]) / (b[0] - a[0]))), L = (p, q) => p + (q - p) * k, el = L(a[1], b[1]) * Math.PI / 180;
    night = Math.min(1, Math.max(0, (t - 1.02) / .22)); U.uNight.value = night; const az = t > 1.125 ? .62 : azSun; // the moon stands a little to one side of where the sun went
    U.uSun.value.set(Math.sin(az) * Math.cos(el), Math.sin(el), Math.cos(az) * Math.cos(el));
    [U.uSunCol, U.uZen, U.uHor, U.uHorSun, U.uBelt].forEach((u, j) => u.value.set(L(a[j + 2][0], b[j + 2][0]), L(a[j + 2][1], b[j + 2][1]), L(a[j + 2][2], b[j + 2][2]))); U.uHaze.value = L(a[7], b[7]);
    if (cold) { U.uSunCol.value.set(2.75, 2.75, 2.85); U.uZen.value.set(.12, .22, .46); U.uHor.value.set(.52, .62, .78); U.uHorSun.value.set(.98, .94, .96); U.uBelt.value.set(.50, .56, .74); U.uHaze.value = .00060; const e = 27 * Math.PI / 180, a = 2.35; U.uSun.value.set(Math.sin(a) * Math.cos(e), Math.sin(e), Math.cos(a) * Math.cos(e)); }
    const c = U.uSunCol.value; sun.color.setRGB(c.x, c.y, c.z); sun.intensity = 1.25;
    if (force || Math.abs(t - lastEnv) > 0.02) { lastEnv = t; const old = envRT; envRT = pmrem.fromScene(envScene, 0, 0.1, 10); scene.environment = envRT.texture; scene.environmentIntensity = 1.2; if (old) old.dispose(); }
  }

  camera.layers.enable(1); // layer 1: small things the water does not reflect
  // ---- mirror for the shallow water -------------------------------------------------------------------
  const mirror = { on: true, need: null, rt: null, cam: new THREE.PerspectiveCamera(), mat: new THREE.Matrix4(), hide: [] };
  if (Q.mirror) mirror.rt = new THREE.WebGLRenderTarget(8, 8, { type: THREE.HalfFloatType, samples: Q.phone ? 0 : 2 });
  function drawMirror() {
    const c = mirror.cam, q = V3(0, 0, 0), look = V3(0, 0, -1), up = V3(0, 1, 0); c.projectionMatrix.copy(camera.projectionMatrix); c.projectionMatrixInverse.copy(camera.projectionMatrixInverse);
    camera.getWorldPosition(q); look.applyQuaternion(camera.quaternion); up.applyQuaternion(camera.quaternion);
    c.position.set(q.x, -q.y, q.z); c.up.set(up.x, -up.y, up.z); c.lookAt(q.x + look.x, -(q.y + look.y), q.z + look.z); c.updateMatrixWorld(); // the up vector points down, so the picture is the true mirror image
    mirror.mat.set(0.5, 0, 0, 0.5, 0, 0.5, 0, 0.5, 0, 0, 0.5, 0.5, 0, 0, 0, 1).multiply(c.projectionMatrix).multiply(c.matrixWorldInverse);
    const seen = mirror.hide.map(o => o.visible); mirror.hide.forEach(o => (o.visible = false)); 
    U.uInMirror.value = 1; renderer.setRenderTarget(mirror.rt); renderer.clear(); renderer.render(scene, c); U.uInMirror.value = 0; mirror.hide.forEach((o, i) => (o.visible = seen[i]));
  }

  // ---- bloom, heat shimmer, tone, grade -----------------------------------------------------------------
  const quad = new THREE.Mesh(new THREE.PlaneGeometry(2, 2)), flat = new THREE.OrthographicCamera(-1, 1, 1, -1, 0, 1); quad.frustumCulled = false; const qs = new THREE.Scene(); qs.add(quad);
  const vs = 'varying vec2 v; void main(){ v = uv; gl_Position = vec4(position.xy, 0.0, 1.0); }', sm = (fs, u) => new THREE.ShaderMaterial({ vertexShader: vs, fragmentShader: 'varying vec2 v;' + fs, uniforms: u, depthTest: false, depthWrite: false, fog: false });
  let hdr, mips = [];
  const down = sm(`uniform sampler2D t; uniform vec2 px; uniform float first; vec3 s(vec2 o){ vec3 c = texture2D(t, v + o * px).rgb; if (!(c.r + c.g + c.b < 1e5)) c = vec3(0.0); return first > 0.5 ? c / (1.0 + max(max(c.r, c.g), c.b) * 0.12) : c; }
    void main(){ vec3 c = s(vec2(0.0)) * 4.0 + s(vec2(-1.0)) + s(vec2(1.0)) + s(vec2(1.0, -1.0)) + s(vec2(-1.0, 1.0)); c /= 8.0; if (first > 0.5) { float l = max(max(c.r, c.g), c.b); if (!(l >= 0.0 && l < 1e4)) c = vec3(0.0); else c *= smoothstep(0.75, 2.2, l); } gl_FragColor = vec4(c, 1.0); }`, { t: { value: null }, px: { value: new THREE.Vector2() }, first: { value: 0 } });
  const upm = sm(`uniform sampler2D t, b; uniform vec2 px; uniform float k; void main(){ vec3 c = vec3(0.0); c += texture2D(t, v + vec2(-2.0, 0.0) * px).rgb + texture2D(t, v + vec2(2.0, 0.0) * px).rgb + texture2D(t, v + vec2(0.0, 2.0) * px).rgb + texture2D(t, v + vec2(0.0, -2.0) * px).rgb;
    c += (texture2D(t, v + px).rgb + texture2D(t, v - px).rgb + texture2D(t, v + px * vec2(1.0, -1.0)).rgb + texture2D(t, v + px * vec2(-1.0, 1.0)).rgb) * 2.0; gl_FragColor = vec4(texture2D(b, v).rgb + c / 12.0 * k, 1.0); }`, { t: { value: null }, b: { value: null }, px: { value: new THREE.Vector2() }, k: { value: 0.9 } });
  const TONE = /* glsl */`vec3 tone(vec3 c){ c *= 0.92; c = mat3(0.59719,0.07600,0.02840,0.35458,0.90834,0.13383,0.04823,0.01566,0.83777) * c; c = (c * (c + 0.0245786) - 0.000090537) / (c * (0.983729 * c + 0.4329510) + 0.238081);
      c = clamp(mat3(1.60475,-0.10208,-0.00327,-0.53108,1.10813,-0.07276,-0.07367,-0.00605,1.07602) * c, 0.0, 1.0); return pow(c, vec3(1.0 / 2.2)); }`;
  const last = sm(TONE + /* glsl */`uniform sampler2D t, b, uDepth; uniform float uHorizon, uTime, uAspect, uHurt, uFlash, uRush, uSharp; uniform vec2 uPx;
    vec3 tame(vec3 c){ if (!(c.r + c.g + c.b < 1e5)) return vec3(0.0); return c / (1.0 + max(c.r, max(c.g, c.b))); }
    // brings the picture to the size of the screen: smooth curves between the points, then a little more bite, never past the brightest and darkest neighbour
    vec3 crisp(vec2 u){ vec2 p = u / uPx - 0.5, i = floor(p), f = p - i, w0 = f * (-0.5 + f * (1.0 - 0.5 * f)), w1 = 1.0 + f * f * (-2.5 + 1.5 * f), w3 = f * f * (-0.5 + 0.5 * f), w2 = 1.0 - w0 - w1 - w3, w12 = w1 + w2, a = (i - 0.5) * uPx, m = (i + 0.5 + w2 / w12) * uPx, z = (i + 2.5) * uPx;
      vec3 C0 = tame(texture2D(t, m).rgb), A = tame(texture2D(t, vec2(a.x, m.y)).rgb), B = tame(texture2D(t, vec2(z.x, m.y)).rgb), D = tame(texture2D(t, vec2(m.x, a.y)).rgb), E = tame(texture2D(t, vec2(m.x, z.y)).rgb); float k0 = w12.x * w12.y, ka = w0.x * w12.y, kb = w3.x * w12.y, kd = w12.x * w0.y, ke = w12.x * w3.y;
      vec3 c = (C0 * k0 + A * ka + B * kb + D * kd + E * ke) / (k0 + ka + kb + kd + ke), lo = min(C0, min(min(A, B), min(D, E))), hi = max(C0, max(max(A, B), max(D, E))); c = clamp(c + (c - (A + B + D + E) * 0.25) * uSharp, lo, hi); return c / max(1.0 - max(c.r, max(c.g, c.b)), 1e-3); }
    float hash(vec2 p){ return fract(sin(dot(p, vec2(12.9898, 78.233))) * 43758.5453); }
    void main(){ vec2 u = v; float dy = (v.y - uHorizon), z = texture2D(uDepth, v).r, band = exp(-pow(dy / 0.020, 2.0)) * smoothstep(60.0, 260.0, 0.15 / max(1.0 - z, 1e-6)); // heat shimmer lives far off, on the horizon
      float hx = v.x * uAspect; if (band > 0.002) { u.y += band * 0.0011 * (sin(hx * 83.0 + uTime * 2.1 + 3.0 * sin(hx * 17.0 - uTime)) * sin(v.y * 410.0 - uTime * 6.0 + hx * 31.0) + 0.6 * sin(hx * 211.0 - uTime * 4.3 + 2.0 * sin(hx * 41.0))); u.x += band * 0.0008 * sin(v.y * 700.0 + uTime * 9.0 + hx * 23.0); }
      vec3 c = crisp(u), bl = texture2D(b, u).rgb;
      if (uRush > 0.01) { vec2 o = vec2(0.5, uHorizon), w = u - o; float e = smoothstep(0.34, 0.72, length(w * vec2(1.0, 0.8))) * uRush; if (e > 0.02) { float j = hash(v * 531.0 + fract(uTime)) * 0.5; for (float i = 0.0; i < 9.0; i++) { vec3 q = texture2D(t, o + w * (1.0 - e * (i + j) * 0.0045)).rgb; c += q.r + q.g + q.b < 60.0 ? q : c / (i + 1.0); } c /= 10.0; } } // the edges streak with speed
      c += bl * 0.085; 
      vec2 q = (v - 0.5) * vec2(1.0, 0.82); c *= 1.0 - dot(q, q) * 0.62; c = tone(c);
      float l = dot(c, vec3(0.3, 0.59, 0.11)); c = mix(vec3(l), c, 1.10); c = mix(c, c * c * (3.0 - 2.0 * c), 0.22); c += vec3(0.010, 0.004, 0.016) * (1.0 - l);
      c = mix(c, vec3(l * 0.9, l * 0.75, l * 0.75), uHurt); c = mix(c, vec3(1.0), uFlash); c += (hash(v * 917.0 + fract(uTime)) - 0.5) * 0.018; gl_FragColor = vec4(c, 1.0); }`,
    { t: { value: null }, b: { value: null }, uHorizon: { value: 0.5 }, uTime: U.uTime, uAspect: { value: 1.7 }, uHurt: { value: 0 }, uFlash: { value: 0 }, uRush: { value: 0 }, uSharp: { value: .3 }, uPx: { value: new THREE.Vector2() }, uDepth: { value: null } });
  const plain = sm(TONE + 'uniform sampler2D t; void main(){ gl_FragColor = vec4(tone(texture2D(t, v).rgb), 1.0); }', { t: { value: null } });
  let W0 = 0, H0 = 0, O0 = 0;
  function resize() {
    const w = Math.max(2, Math.round(innerWidth * Q.ratio)), h = Math.max(2, Math.round(innerHeight * Q.ratio)); const out = Q.post ? Math.max(Q.out, Q.ratio) : Q.ratio; if (w === W0 && h === H0 && O0 === out) return; W0 = w; H0 = h; O0 = out;
    renderer.setSize(Math.round(innerWidth * out), Math.round(innerHeight * out), false); last.uniforms.uPx.value.set(1 / w, 1 / h); last.uniforms.uSharp.value = Q.ratio < out - .05 ? .55 : .22; canvas.style.width = innerWidth + 'px'; canvas.style.height = innerHeight + 'px'; camera.aspect = innerWidth / innerHeight; camera.updateProjectionMatrix(); last.uniforms.uAspect.value = camera.aspect;
    if (hdr) hdr.dispose(); hdr = new THREE.WebGLRenderTarget(w, h, { type: THREE.HalfFloatType, samples: Q.msaa, depthTexture: Q.post ? new THREE.DepthTexture(w, h, THREE.UnsignedIntType) : null }); mips.forEach(m => m.dispose()); mips = [];
    if (Q.post) for (let i = 1, a = w, b = h; i <= (Q.phone ? 4 : 6); i++) { a = Math.max(2, a >> 1); b = Math.max(2, b >> 1); mips.push(new THREE.WebGLRenderTarget(a, b, { type: THREE.HalfFloatType, depthBuffer: false })); }
    if (mirror.rt) mirror.rt.setSize(Math.round(w * Q.mirror), Math.round(h * Q.mirror));
  }
  const pass = (m, to) => { quad.material = m; renderer.setRenderTarget(to); renderer.render(qs, flat); };
  function draw() {
    resize(); renderer.info.reset(); camera.updateMatrixWorld();
    if (mirror.rt && mirror.need) mirror.on = mirror.need(); if (mirror.rt && mirror.on) { renderer.shadowMap.autoUpdate = !mirror.warm; drawMirror(); mirror.warm = true; renderer.shadowMap.autoUpdate = true; } // the reflection uses the shadows of the picture before
    renderer.setRenderTarget(hdr); renderer.clear(); renderer.render(scene, camera);
    if (!Q.post) { plain.uniforms.t.value = hdr.texture; pass(plain, null); return; }
    let src = hdr; mips.forEach((m, i) => { down.uniforms.t.value = src.texture; down.uniforms.px.value.set(1 / src.width, 1 / src.height); down.uniforms.first.value = i ? 0 : 1; pass(down, m); src = m; });
    for (let i = mips.length - 1; i > 0; i--) { // add each blur back into the next size up; ping-pong through a spare target
      upm.uniforms.t.value = mips[i].texture; upm.uniforms.b.value = mips[i - 1].texture; upm.uniforms.px.value.set(1 / mips[i].width, 1 / mips[i].height);
      const s = (mips[i - 1].spare ||= new THREE.WebGLRenderTarget(mips[i - 1].width, mips[i - 1].height, { type: THREE.HalfFloatType, depthBuffer: false })); pass(upm, s); const t = mips[i - 1]; s.spare = t; t.spare = null; mips[i - 1] = s;
    }
    const f = V3(0, 0, -1).applyQuaternion(camera.quaternion), hz = V3(f.x, 0, f.z).normalize().multiplyScalar(1000).add(camera.position); hz.y = camera.position.y - 1; hz.project(camera);
    last.uniforms.uHorizon.value = hz.y * 0.5 + 0.5; last.uniforms.t.value = hdr.texture; last.uniforms.uDepth.value = hdr.depthTexture; last.uniforms.b.value = mips[0].texture; pass(last, null);
  }
  /** Draw every single thing once, seen or not, so nothing has to be prepared in the middle of a drive. */
  function warm() {
    const keep = []; scene.traverse(o => { keep.push([o, o.visible, o.frustumCulled, o.count, o.geometry && o.geometry.instanceCount]); o.visible = true; o.frustumCulled = false; if (o.isInstancedMesh && !o.count) o.count = 1; if (o.geometry && o.geometry.instanceCount === 0) o.geometry.instanceCount = 1; });
    draw(); for (const [o, v, f, n, g] of keep) { o.visible = v; o.frustumCulled = f; if (o.isInstancedMesh) o.count = n; if (g !== undefined) o.geometry.instanceCount = g; }
  }
  /** Keep it smooth: give up a little sharpness when frames run late, take it back when there is room. */
  // Each step: [sharpness, edge smoothing, reflection size, shadow size, dust]. The step that suits this machine is remembered. No step may look coarse.
  const dpr = devicePixelRatio || 1, STEPS = (phone ? [[1.4, 2, .25, 1024, 1], [1.2, 2, .25, 1024, .7], [1.05, 2, .22, 1024, .5], [.95, 0, .18, 512, .4]] : [[1.5, 2, .40, 3072, 1], [1.25, 2, .36, 2048, .85], [1.1, 2, .32, 2048, .7], [1.0, 2, .28, 2048, .55], [.92, 2, .24, 1536, .4]]).map(q => [Math.min(q[0], dpr < 1.5 ? 1.35 : dpr), ...q.slice(1)]);
  let level = 0, best = 0, win = [], good = 0; const fixed = /[?&]level=(\d)/.exec(location.search);
  function setLevel(n) { level = Math.max(0, Math.min(STEPS.length - 1, n)); const [r, m, mi, sh, du] = STEPS[level]; Q.ratio = r; Q.dust = du; Q.msaa = m; Q.mirror = mi; W0 = 0; if (sun.shadow.mapSize.x !== sh) { sun.shadow.mapSize.set(sh, sh); if (sun.shadow.map) { sun.shadow.map.dispose(); sun.shadow.map = null; } mirror.warm = false; } try { localStorage.setItem('rannout.sharp', level); } catch (e) { /* private window */ } }
  if (!Q.cheap) { let n = 2; try { const s = localStorage.getItem('rannout.sharp'); if (s !== null) n = +s || 0; } catch (e) { /* private window */ } setLevel(fixed ? +fixed[1] : Math.max(0, n - 1)); } // one step sharper than last time: the computer may only have been busy
  function pace(ms) {
    if (Q.cheap || fixed || ms > 250) return; win.push(ms); if (win.length < 50) return; win.sort((a, b) => a - b); const mid = win[25], late = win.filter(m => m > 21).length; win = []; // late: pictures that missed their turn on the screen
    if (level < 3 ? late > 11 : mid > 25) { if (good < 0) best = Math.min(STEPS.length - 1, level + 1); good = 0; if (level < STEPS.length - 1) setLevel(level + 1); } // too slow; the last, soft steps only when it is really struggling. Stepped up just before? Then do not try that step again
    else if (mid < 17.6 && late < 3 && level > best) { if (++good > 24) { setLevel(level - 1); good = -6; } } else if (good < 0) good++;
  }
  /** Keep the shadow box on the action. */
  function follow(p) { sun.target.position.copy(p); sun.position.copy(p).addScaledVector(U.uSun.value, 200); sun.target.updateMatrixWorld(); }
  return { Q, U, SKY, TEX, renderer, scene, camera, sun, mirror, last, finish, loadTextures, buildSky, setTime, draw, warm, follow, pace, setLevel, get level() { return level; }, get dome() { return dome; }, setAzimuth(a) { azSun = a; }, get night() { return night; }, set cold(v) { cold = v; lastEnv = -9; }, get cold() { return cold; } };
})();
