// Everything that stands, walks or flies: Blender models, their materials, herds, birds, dust and wheel tracks.
'use strict';
const THINGS = (() => {
  const { scene, U, TEX, finish, Q } = GFX, V3 = (x = 0, y = 0, z = 0) => new THREE.Vector3(x, y, z), MODEL = {};
  // ---- materials, by the names the Blender scripts give ------------------------------------------------
  const OBJ = { v: { '#include <common>': '#include <common>\nvarying vec3 vObj; varying vec3 vUpN;', '#include <begin_vertex>': '#include <begin_vertex>\nvObj = position; vUpN = normal;' } };
  const DUSTY = { vertexShader: OBJ.v, fragmentShader: { '#include <common>': '#include <common>\nvarying vec3 vObj; varying vec3 vUpN; uniform sampler2D uCloud; uniform vec3 uDust; uniform float uDirty, uTall;',
    '#include <color_fragment>': `#include <color_fragment>
      float dn = texture2D(uCloud, vObj.zy * 0.33 + vObj.x * 0.11).b * 0.6 + texture2D(uCloud, vObj.xz * 0.9 + vObj.y * 0.7).g * 0.4;
      float dustA = clamp((smoothstep(1.12, 0.35, vObj.y / uTall) * 0.95 + max(vUpN.y, 0.0) * 0.22 + smoothstep(-1.6, -2.8, vObj.z / uTall) * 0.35) * smoothstep(0.12, 0.72, dn + 0.18) * uDirty, 0.0, 0.9);
      diffuseColor.rgb = mix(diffuseColor.rgb, uDust * (vColor.r * 0.7 + 0.3), dustA);`,
    '#include <roughnessmap_fragment>': '#include <roughnessmap_fragment>\nroughnessFactor = mix(roughnessFactor, 0.95, dustA);', '#include <metalnessmap_fragment>': '#include <metalnessmap_fragment>\nmetalnessFactor *= 1.0 - dustA;' } };
  // The three lamps at Kaka's stall, for the people standing near them.
  const LAMPLIT = e => { const k = '#include <opaque_fragment>'; e.fragmentShader['#include <common>'] = '#include <common>\nuniform vec4 uLamp;'; e.fragmentShader[k] = `{ vec3 lp = (viewMatrix * vec4(uLamp.xyz, 1.0)).xyz + vViewPosition; float ld = dot(lp, lp); outgoingLight += diffuseColor.rgb * uHor * 0.6; outgoingLight += diffuseColor.rgb * vec3(1.0, 0.62, 0.34) * (max(dot(normal, normalize(lp)), 0.0) * 0.75 + 0.25) * uLamp.w / (1.0 + ld); }\n` + e.fragmentShader[k]; return e; };
  const RIM = k => ({ fragmentShader: { '#include <opaque_fragment>': `{ vec3 vv = normalize(vViewPosition), wl = normalize((viewMatrix * vec4(uSun, 0.0)).xyz); float rim = pow(clamp(1.0 - dot(normal, vv), 0.0, 1.0), 2.4) * pow(max(dot(-vv, wl), 0.0) * 0.8 + 0.2, 2.0); outgoingLight += uSunCol * diffuseColor.rgb * rim * ${k}; }\n#include <opaque_fragment>` } });
  // flamingos keep their pink in the haze, or they would vanish against bright water
  const BIRD = { fragmentShader: { ...RIM('0.7').fragmentShader, '#include <fog_fragment>': 'float birdL = dot(gl_FragColor.rgb, vec3(0.3, 0.5, 0.2)); gl_FragColor.rgb = mix(birdL * vec3(1.32, 0.86, 0.90), gl_FragColor.rgb, 0.42) * 1.08; vec3 pinkC = gl_FragColor.rgb;\n#include <fog_fragment>\ngl_FragColor.rgb = mix(pinkC, gl_FragColor.rgb, 0.45); if (uInMirror > 0.5) { vec3 md = normalize(transpose(mat3(viewMatrix)) * vAir); gl_FragColor.rgb = mix(skyBase(normalize(vec3(md.x, abs(md.y) + 0.02, md.z)), 0.9), gl_FragColor.rgb, 0.22); }', '#include <common>': '#include <common>\nuniform float uInMirror;' } };
  const MIR = (map, em) => ({ fragmentShader: { '#include <normal_fragment_maps>': `#ifdef USE_NORMALMAP_TANGENTSPACE
      vec3 cn = texture2D(normalMap, vNormalMapUv).xyz; float glassy = smoothstep(0.4, 0.7, cn.b); cn = vec3(cn.xy * 2.0 - 1.0, 1.0); cn.xy *= normalScale * (1.0 - glassy); normal = normalize(tbn * cn);
      roughnessFactor = mix(roughnessFactor, 0.12, glassy); metalnessFactor = mix(metalnessFactor, 1.0, glassy); material_glint = glassy; #endif`.replace('; #endif', ';\n#endif'),
    '#include <common>': '#include <common>\nfloat material_glint = 0.0;' + (em ? '' : '') } });
  // Thin cloth. Vertex red is shade, green how freely it moves, blue its own rhythm. uBlow: 0 hangs still .. 1 streams behind a fast lorry.
  const uBlow = { value: 0 }, SAIL = { vertexShader: { '#include <common>': '#include <common>\nuniform float uTime, uBlow;', '#include <color_vertex>': '#include <color_vertex>\nvColor.rgb = vec3(color.r);', '#include <begin_vertex>': 'vec3 transformed = position; { float k = color.g, f = color.b * 19.0 + uTime * (3.0 + 8.0 * uBlow), s = 1.0 - uBlow; transformed.x += (sin(f - k * 7.5) * 0.15 + sin(f * 1.7 - k * 13.0) * 0.05) * k * (0.45 + 0.55 * uBlow); transformed.y += sin(f * 0.83 - k * 6.0) * 0.07 * k - s * s * 0.95 * k * k; transformed.z += s * s * 1.05 * k * k; }' },
    fragmentShader: { ...MIR().fragmentShader, '#include <opaque_fragment>': '{ vec3 wl = normalize((viewMatrix * vec4(uSun, 0.0)).xyz); float thru = max(dot(-normal, wl), 0.0), g = pow(max(dot(normalize(-vViewPosition), wl), 0.0), 3.0); outgoingLight += diffuseColor.rgb * uSunCol * thru * (0.16 + 0.30 * g); }\n#include <opaque_fragment>' } };
  // The village houses: one picture for mud, wood, relief and pots. Second texture place x = lamp light that falls out of the door.
  const HOUSE = { uGlowK: { value: 1 } }, HOUSEV = { '#include <common>': `#include <common>
      #ifndef USE_UV1
      attribute vec2 uv1;
      #endif
      varying vec3 vHut, vHutN; varying vec2 vLit; varying float vOwn;`, '#include <begin_vertex>': `#include <begin_vertex>
      vHut = position; vHutN = normal; vLit = vec2(uv1.x, 1.0 - uv1.y); vOwn = 0.5; // the exporter turns the second place upside down
      #ifdef USE_INSTANCING
      vOwn = fract(instanceMatrix[3].x * 0.1371 + instanceMatrix[3].z * 0.0713);
      #endif` }, HOUSEF = '#include <common>\nfloat material_glint = 0.0; varying vec3 vHut, vHutN; varying vec2 vLit; varying float vOwn; uniform sampler2D uCloud, uFine; uniform float uGlowK;';
  const LAMPOUT = '#include <emissivemap_fragment>\ntotalEmissiveRadiance += diffuseColor.rgb * vec3(1.0, 0.47, 0.17) * vLit.x * uGlowK * 3.0;';
  const HUTW = { vertexShader: HOUSEV, fragmentShader: { '#include <common>': HOUSEF, '#include <emissivemap_fragment>': LAMPOUT,
    '#include <color_fragment>': `#include <color_fragment>
      { vec3 hw = abs(vHutN); hw = pow(hw, vec3(4.0)); hw /= hw.x + hw.y + hw.z; vec3 q = vHut + vOwn * 17.0; // fine grit up close, broad stains, a damp foot with a pale salt line: different on every house
        float grit = texture2D(uFine, vHut.zy * 1.35).b * hw.x + texture2D(uFine, vHut.xz * 1.35).b * hw.y + texture2D(uFine, vHut.xy * 1.35).b * hw.z;
        float st1 = texture2D(uCloud, vec2(q.x + q.z, q.y * 0.6) * 0.17).b, st2 = texture2D(uCloud, vec2(q.x - q.z, q.y * 0.35) * 0.45).g;
        diffuseColor.rgb *= 1.16 * (0.80 + 0.40 * grit) * (0.84 + 0.30 * st1) * (0.93 + 0.14 * vOwn);
        float up1 = 1.0 - vMapUv.y, mudw = max(step(0.2188, up1) * step(up1, 0.6562), step(0.6562, up1) * step(up1, 0.875) * step(vMapUv.x, 0.5)); // only the mud drinks salt water, not wood or pots
        float damp = smoothstep(0.62, 0.05, vHut.y + (st1 - 0.5) * 0.5 + (st2 - 0.3) * 0.18), salt = smoothstep(0.10, 0.0, abs(vHut.y + (st1 - 0.5) * 0.5 - 0.60 - st2 * 0.1)) * st2;
        diffuseColor.rgb *= mix(vec3(1.0), vec3(0.70, 0.66, 0.65), damp * 0.35 * mudw); diffuseColor.rgb = mix(diffuseColor.rgb, vec3(dot(diffuseColor.rgb, vec3(0.35, 0.45, 0.20))) * vec3(1.06, 1.0, 0.93), 0.16 * mudw); diffuseColor.rgb = mix(diffuseColor.rgb, vec3(0.52, 0.45, 0.40), salt * 0.30 * mudw); }`,
    '#include <normal_fragment_maps>': `#ifdef USE_NORMALMAP_TANGENTSPACE
      { vec3 cn = texture2D(normalMap, vNormalMapUv).xyz; float metal = smoothstep(0.35, 0.50, cn.b), glassy = smoothstep(0.72, 0.92, cn.b); cn = vec3(cn.xy * 2.0 - 1.0, 1.0); cn.xy *= normalScale * (1.0 - metal * 0.8); normal = normalize(tbn * cn);
      roughnessFactor = mix(roughnessFactor, mix(0.34, 0.12, glassy), metal); metalnessFactor = mix(metalnessFactor, 1.0, metal); }
      #endif`,
    '#include <opaque_fragment>': RIM('.9 * step(vMapUv.y, 1.0) * step(0.7812, vMapUv.y)').fragmentShader['#include <opaque_fragment>'] } }; // far houses are one piece: only their thatch lets the low sun through
  const THATCH = (r => ({ vertexShader: HOUSEV, fragmentShader: { ...r.fragmentShader, '#include <common>': HOUSEF, '#include <emissivemap_fragment>': LAMPOUT, '#include <color_fragment>': `#include <color_fragment>
      { float a = texture2D(uCloud, vec2(vHut.x + vHut.z, vHut.y) * 0.21 + vOwn * 3.0).b; diffuseColor.rgb = mix(diffuseColor.rgb, vec3(dot(diffuseColor.rgb, vec3(0.4, 0.45, 0.15))) * vec3(1.05, 1.0, 0.92), clamp(vOwn * 0.55 + a * 0.4 - 0.1, 0.0, 0.7)) * (0.82 + 0.36 * a); }` } }))(RIM('.9'));
  const YARD = { vertexShader: HOUSEV, fragmentShader: { '#include <common>': HOUSEF, '#include <emissivemap_fragment>': LAMPOUT, '#include <color_fragment>': `#include <color_fragment>
      { float r = length(vHut.xz), an = atan(vHut.x, vHut.z), c1 = texture2D(uCloud, vHut.xz * 0.19 + vOwn * 5.0).b, c2 = texture2D(uCloud, vHut.zx * 0.55 + vOwn).g, f = texture2D(uFine, vHut.xz * 1.1).b; // broom marks in arcs, trodden smoother by the door
        float broom = sin(r * 46.0 + c1 * 16.0 + sin(an * 5.0) * 3.0); diffuseColor.rgb = vec3(0.262, 0.190, 0.140) * (0.72 + 0.35 * c1 + 0.30 * f) * (1.0 + broom * 0.055); diffuseColor.rgb *= mix(0.62, 1.0, smoothstep(2.9, 3.7, r)); diffuseColor.a = smoothstep(0.30, 0.62, vLit.y + ((c1 - 0.5) * 0.7 + (c2 - 0.35) * 0.4 + (f - 0.5) * 0.3) * (1.0 - vLit.y * 0.8)) * smoothstep(0.02, 0.30, vLit.y); }` } };
  // The party's stage light on painted steel and speakers: off (w = 0) everywhere else, so the story looks as it always did.
  { const f = DUSTY.fragmentShader, c = '#include <common>', o = '#include <opaque_fragment>'; f[c] = (f[c] || c) + '\nuniform vec4 uBoom; uniform vec3 uBoomC;'; f[o] = `if (uBoom.w > 0.01) { vec3 lp = (viewMatrix * vec4(uBoom.xyz, 1.0)).xyz + vViewPosition; float ld = dot(lp, lp); outgoingLight += diffuseColor.rgb * uBoomC * (max(dot(normal, normalize(lp)), 0.0) * 0.85 + 0.15) * uBoom.w / (6.0 + ld); }\n` + (f[o] || o); }
  const MAT = {}, LAMPS = { head: { value: 1 }, tail: { value: 1 } };
  const std = (o, e, u, key) => finish(new THREE.MeshStandardMaterial({ vertexColors: true, ...o }), e, u, key), phys = (o, e, u, key) => finish(new THREE.MeshPhysicalMaterial({ vertexColors: true, ...o }), e, u, key);
  const lin = (r, g, b) => new THREE.Color().setRGB(r, g, b, THREE.SRGBColorSpace);
  // The camel's coat: baked colour and relief, patches that differ left from right, and light caught in the ends of the hair.
  const hide = c => std({ color: lin(1, 1, 1).setRGB(...c), map: TEX.camel_d, normalMap: TEX.camel_n, normalScale: new THREE.Vector2(1.05, -1.05), roughness: .97, side: THREE.DoubleSide }, { vertexShader: OBJ.v, fragmentShader: { '#include <common>': '#include <common>\nvarying vec3 vObj; varying vec3 vUpN; uniform sampler2D uCloud;',
    '#include <color_fragment>': `#include <color_fragment>
      { float pat = texture2D(uCloud, vObj.zy * 0.42 + vObj.x * 0.35).g, pa2 = texture2D(uCloud, vObj.zy * 1.7 - vObj.x * 0.9).b; diffuseColor.rgb *= mix(vec3(0.86, 0.84, 0.83), vec3(1.12, 1.11, 1.09), pat) * (0.88 + 0.24 * pa2); diffuseColor.rgb = mix(vec3(dot(diffuseColor.rgb, vec3(0.3, 0.55, 0.15))), diffuseColor.rgb, 0.64); }`,
    '#include <normal_fragment_begin>': THREE.ShaderChunk.normal_fragment_begin.replace('gl_FrontFacing ? 1.0 : - 1.0', '1.0'), // loose locks take their light from the skin under them, from either side
    '#include <opaque_fragment>': `{ vec3 vv = normalize(vViewPosition), wl = normalize((viewMatrix * vec4(uSun, 0.0)).xyz); float edge = pow(clamp(1.0 - dot(nonPerturbedNormal, vv), 0.0, 1.0), 2.6), into = max(dot(-vv, wl), 0.0); outgoingLight += uSunCol * diffuseColor.rgb * edge * (0.12 + 0.95 * into * into) + diffuseColor.rgb * (uHor * 0.10 + uZen * 0.10) * edge; }\n#include <opaque_fragment>` } }, { uCloud: { value: TEX.cloud } }, 'camel');
  const HIDES = [[1.02, .98, .92], [.95, .84, .70], [.78, .62, .47], [.60, .45, .34], [1.10, 1.06, 1.0], [.86, .72, .58]], hides = []; // sand, fawn, brown, dark brown, pale, reddish fawn
  function makeMaterials() {
    const D = { uCloud: { value: TEX.cloud }, uDust: { value: lin(.78, .68, .58) }, uDirty: { value: .8 }, uTall: { value: 1 } }, dusty = (c, r, m = 0, k = .5, tall = 1) => std({ color: lin(...c), roughness: r, metalness: m }, DUSTY, { ...D, uDirty: { value: k }, uTall: { value: tall } }, 'dusty');
    // The drum lorry: hand painted boards under salt dust, its own darker metals, and thin cloth that moves and lets the low sun through.
    MAT.lorry = std({ map: TEX.lorry_d, bumpMap: TEX.lorry_d, bumpScale: 1.6, roughness: .60 }, DUSTY, { ...D, uDirty: { value: .5 }, uTall: { value: 1.42 } }, 'dusty'); MAT.lorryRim = std({ map: TEX.lorry_d, roughness: .60 }, DUSTY, { ...D, uDirty: { value: .34 } }, 'dusty'); MAT.lorrySteel = dusty([.13, .13, .135], .48, .55, .6, 1.7); MAT.lorryUnder = dusty([.09, .08, .072], .9, .1, .9, 1.7);
    MAT.sail = std({ map: TEX.cloth, normalMap: TEX.cloth_n, normalScale: new THREE.Vector2(.9, .9), roughness: .93, side: THREE.DoubleSide }, SAIL, { uBlow }, 'sail');
    MAT.paint = c => phys({ color: lin(...c), roughness: .42, metalness: .12, clearcoat: 1, clearcoatRoughness: .07 }, { vertexShader: DUSTY.vertexShader, fragmentShader: { ...DUSTY.fragmentShader, '#include <lights_physical_fragment>': '#include <lights_physical_fragment>\nmaterial.clearcoat *= 1.0 - min(1.0, dustA * 1.6);' } }, D, 'paint');
    Object.assign(MAT, {
      trim: dusty([.075, .072, .072], .72), steel: dusty([.13, .13, .135], .48, .55), chrome: std({ color: lin(.85, .85, .87), roughness: .16, metalness: 1 }), rubber: dusty([.06, .056, .053], .92, 0, .55), rim: dusty([.26, .25, .25], .42, .75), under: dusty([.09, .08, .072], .9, .1, .9),
      dark: std({ color: lin(.03, .03, .032), roughness: 1, side: THREE.DoubleSide }), seat: std({ color: lin(.22, .15, .11), roughness: .9 }), rope: std({ color: lin(.62, .50, .34), roughness: .95 }), wood: std({ color: lin(.36, .22, .12), roughness: .75 }), cream: std({ color: lin(.86, .79, .67), roughness: .9 }, RIM('.5'), null, 'rim5'),
      red: std({ color: lin(.60, .035, .04), roughness: .92 }, RIM('.7'), null, 'rim7'), indigo: std({ color: lin(.105, .125, .42), roughness: .92 }, RIM('.7'), null, 'rim7'), mirror: std({ color: lin(.95, .96, 1), roughness: .07, metalness: 1 }), mud: std({ color: lin(.58, .43, .33), roughness: .97 }),
      glass: phys({ color: lin(.02, .025, .03), roughness: .05, metalness: 0, transparent: true, opacity: .74, clearcoat: 1, clearcoatRoughness: .02, vertexColors: false, depthWrite: false }), lens: phys({ color: lin(.6, .62, .64), roughness: .04, transparent: true, opacity: .16, vertexColors: false, depthWrite: false }),
      lamp: std({ color: 0xffffff, emissive: lin(1, .86, .66), emissiveIntensity: 5, vertexColors: false }), tail: std({ color: lin(.42, .01, .012), roughness: .22, emissive: lin(1, .035, .02), emissiveIntensity: .28 }), amber: std({ color: lin(.85, .36, .05), roughness: .3, emissive: lin(1, .36, .04), emissiveIntensity: .35 }),
      cloth: std({ map: TEX.cloth, normalMap: TEX.cloth_n, normalScale: new THREE.Vector2(.9, .9), roughness: .93, side: THREE.DoubleSide }, MIR(), null, 'cloth'), wall: std({ map: TEX.wall, normalMap: TEX.wall_n, roughness: .95 }, MIR(), null, 'cloth'), thatch: std({ map: TEX.wall, normalMap: TEX.wall_n, roughness: 1, side: THREE.DoubleSide }, RIM('.8'), null, 'rim8'),
      hutwall: std({ map: TEX.hut, normalMap: TEX.hut_n, normalScale: new THREE.Vector2(1.15, -1.15), roughness: .95 }, HUTW, { ...HOUSE, uCloud: { value: TEX.cloud }, uFine: { value: TEX.fine } }, 'hutwall'), hutthatch: std({ map: TEX.hut, normalMap: TEX.hut_n, normalScale: new THREE.Vector2(1, -1), roughness: 1, side: THREE.DoubleSide }, THATCH, { ...HOUSE, uCloud: { value: TEX.cloud }, uFine: { value: TEX.fine } }, 'hutthatch'),
      hutglow: std({ color: 0x000000, emissive: lin(1, .90, .78), emissiveMap: TEX.hutin, emissiveIntensity: 2.4, roughness: 1, vertexColors: false }), hutyard: std({ roughness: 1, transparent: true, depthWrite: false, polygonOffset: true, polygonOffsetFactor: -2, polygonOffsetUnits: -4 }, YARD, { ...HOUSE, uCloud: { value: TEX.cloud }, uFine: { value: TEX.fine } }, 'hutyard'),
      glow: std({ color: 0x000000, emissive: lin(1, .56, .22), emissiveIntensity: 4.5, vertexColors: false, side: THREE.DoubleSide }), camel: hide([1, 1, 1]), eye: std({ color: lin(.4, .35, .3), roughness: .08 }), bird: std({ color: lin(1, .60, .62), roughness: .7 }, BIRD, null, 'bird'), rock: std({ roughness: 1 }),
      jeep: phys({ color: lin(.86, .60, .17), roughness: .4, clearcoat: .8, clearcoatRoughness: .1 }, { vertexShader: DUSTY.vertexShader, fragmentShader: { ...DUSTY.fragmentShader, '#include <lights_physical_fragment>': '#include <lights_physical_fragment>\nmaterial.clearcoat *= 1.0 - min(1.0, dustA * 1.6);' } }, D, 'paint'),
      roofr: std({ color: lin(.85, .50, .10), roughness: .3, emissive: lin(1, .56, .14), emissiveIntensity: 2.2, vertexColors: false }), roofb: std({ color: lin(.88, .78, .56), roughness: .3, emissive: lin(1, .82, .56), emissiveIntensity: 2, vertexColors: false }), // the festival lamps on the roofs of the Namkeen jeeps
      clay: std({ color: lin(.56, .29, .18), roughness: .85 }, RIM('.5'), null, 'rim5'), salt: std({ color: lin(.93, .90, .87), roughness: .9 }, RIM('.6'), null, 'rim6'), board: std({ color: lin(.05, .22, .16), roughness: .6 }), grass: std({ roughness: 1, side: THREE.DoubleSide }, RIM('1.6'), null, 'rim16'), jacket: std({ roughness: .95 }, RIM('.5'), null, 'rim5'), folk: std({ roughness: .9 }), person: std({ roughness: .9 }),
    });
  }
  /** Packed models keep several values side by side in one block. Give each its own block, so that parts can be copied freely. */
  function plain(g) { for (const k in g.attributes) { const a = g.attributes[k]; if (!a.isInterleavedBufferAttribute) continue; const src = a.data.array, st = a.data.stride, n = a.itemSize, out = new src.constructor(a.count * n); for (let i = 0; i < a.count; i++) for (let j = 0; j < n; j++) out[i * n + j] = src[i * st + a.offset + j]; g.setAttribute(k, new THREE.BufferAttribute(out, n, a.normalized)); } }
  function load() {
    makeMaterials(); const L = new THREE.GLTFLoader();
    return Promise.all(Object.entries(MODELS).map(([k, b]) => new Promise((ok, no) => {
      const s = atob(b), a = new Uint8Array(s.length); for (let i = 0; i < s.length; i++) a[i] = s.charCodeAt(i);
      L.parse(a.buffer, '', g => { MODEL[k] = g; g.scene.updateMatrixWorld(true); g.scene.traverse(o => { if (o.isMesh) plain(o.geometry); if (o.isMesh && !o.isSkinnedMesh) unpack(o); if (o.isMesh) { const n = (o.material.name || 'dark').replace(/^s\w{4}([rb])$/, 'roof$1'); o.userData.mat = n; const m = MAT[n]; if (typeof m === 'object') o.material = m; else if (!m) console.warn('no material', n); o.receiveShadow = !/glass|lens|lamp|glow/.test(n); o.castShadow = o.receiveShadow && !(/^(truck|gang|lorry|djlorry)$/.test(k) && /^(chrome|mirror|cream|rope|tail|amber|seat|under|red|indigo|roof.)$/.test(n)); /* small parts throw no shadow of their own: the body does it for them */ } }); ok(); }, no); MODELS[k] = null;
    })));
  }
  function unpack(o) { // small integers back to metres, so shaders can read real sizes
    const p = o.geometry.attributes.position, a = new Float32Array(p.count * 3), v = V3(); for (let i = 0; i < p.count; i++) { v.fromBufferAttribute(p, i).applyMatrix4(o.matrixWorld); a[i * 3] = v.x; a[i * 3 + 1] = v.y; a[i * 3 + 2] = v.z; }
    o.geometry = o.geometry.clone(); o.geometry.setAttribute('position', new THREE.BufferAttribute(a, 3)); o.geometry.computeBoundingSphere(); o.userData.flat = true;
  }
  const flatten = o => { o.traverse(c => { c.position.set(0, 0, 0); c.quaternion.identity(); c.scale.set(1, 1, 1); }); return o; };
  const node = (k, n) => { let r = null; MODEL[k].scene.traverse(o => { if (!r && o.name === n) r = o; }); return flatten(r.clone(true)); };

  /** The lead truck: { root, body, wheels[4] (fl, fr, rl, rr), steer[2] }. */
  function truck(paint) {
    const root = new THREE.Group(), body = new THREE.Group(), pm = MAT.paint(paint), trim = []; root.add(body);
    for (const [k, n] of Q.phone ? [['gang', 'gbody'], ['truck', 'load'], ['truck', 'dress']] : [['truck', 'body'], ['truck', 'detail'], ['truck', 'load'], ['truck', 'dress']]) { const o = node(k, n); body.add(o); if (n === 'load' || n === 'dress') trim.push(o); }
    const wheels = [], steer = []; for (const [l, w] of [[1.62, 1], [1.62, -1], [-1.5, 1], [-1.5, -1]]) { const hub = new THREE.Group(), spin = new THREE.Group(), m = Q.phone ? node('gang', 'gwheel') : node('truck', 'wheel'); if (w < 0) m.rotation.y = Math.PI; spin.add(m); hub.add(spin); hub.position.set(w * .79, .43, l); root.add(hub); wheels.push({ hub, spin, side: w, l }); if (l > 0) steer.push(hub); }
    const own = {}, lights = []; root.traverse(o => { if (!o.isMesh) return; const n = o.userData.mat; if (n === 'paint') o.material = pm; if (n === 'lamp' || n === 'tail') { if (!own[n]) { const m = own[n] = std(n === 'lamp' ? { color: 0xffffff, emissive: lin(1, .86, .66), emissiveIntensity: 5, vertexColors: false } : { color: lin(.42, .01, .012), roughness: .22, emissive: lin(1, .035, .02), emissiveIntensity: .28 }); m.userData.on = m.emissiveIntensity; lights.push(m); } o.material = own[n]; } }); scene.add(root); return { root, body, trim, wheels, steer, paint: pm, lights, tail: own.tail };
  }
  /** The gang's drum lorry: { root, body, step(dt, v, steer, eye) }. Axles, standing places and drums: LORRY. */
  const LORRY = { wheels: [[2.48, 1.02, 0], [2.48, -1.02, 1], [-1.95, .80, 0], [-1.95, -.80, 1], [-1.95, 1.09, 1], [-1.95, -1.09, 0]], r: .50, stand: [[.36, 1.55, -.72, Math.PI / 2], [-.36, 1.55, -.72, -Math.PI / 2], [0, 1.55, -1.50, Math.PI], [0, 1.55, .02, Math.PI]], drums: { dholL: [.85, 2.51, -.72], dholR: [-.85, 2.51, -.72], nagara: [0, 2.33, -2.36] } };
  /** kind 'djlorry': the same chassis under a wall of speakers, whose cones move with SND.beat. */
  function lorry(kind = 'lorry') {
    const dj = kind === 'djlorry', root = new THREE.Group(), body = new THREE.Group(), far = node(kind, dj ? 'djfar' : 'lbodyfar'), flag = node(kind, dj ? 'djflag' : 'lflag'), near = node(kind, dj ? 'djbody' : 'lbody'), wheels = [], own = { steel: MAT.lorrySteel, under: MAT.lorryUnder }; body.add(near, flag); root.add(body, far); scene.add(root);
    near.traverse(o => { if (o.isMesh && own[o.userData.mat]) o.material = own[o.userData.mat]; }); node('lorry', 'lwheel').traverse(o => { if (!o.isMesh) return; const m = new THREE.InstancedMesh(o.geometry, o.userData.mat === 'lorry' ? MAT.lorryRim : o.material, 6); m.castShadow = m.receiveShadow = true; m.frustumCulled = false; root.add(m); wheels.push(m); });
    const C = DJRIG.cones, cones = [], copies = (n, move) => node('djlorry', n).traverse(o => { if (!o.isMesh) return; const x = new THREE.InstancedMesh(o.geometry, o.material, C.length); x.frustumCulled = false; x.receiveShadow = true; body.add(x); cones.push([x, move]); }); if (dj) { copies('djcone', 1); copies('djring', 0); }
    const L = { root, body, near, far, flag, spin: 0, pitch: 0, roll: 0 }, m = new THREE.Matrix4(), q = new THREE.Quaternion(), e = new THREE.Euler(0, 0, 0, 'YXZ'), p = V3(), one = V3(1, 1, 1), sc = V3();
    /** v: speed in m/s, steer -1..1 (right is positive), eye: camera place, for the light far copy. */
    L.step = (dt, v, steer = 0, eye = GFX.camera.position) => {
      const f = eye.distanceTo(root.position) > (Q.phone ? 24 : 60); near.visible = !f; far.visible = f; L.spin += v * dt / LORRY.r; uBlow.value += (Math.min(1, v / 13) - uBlow.value) * Math.min(1, dt * 1.6); body.position.y = Math.sin(L.spin * .9) * .010 * Math.min(1, v / 10); body.rotation.set(L.pitch, 0, L.roll + Math.sin(L.spin * .37) * .006 * Math.min(1, v / 10));
      LORRY.wheels.forEach(([l, w, turn], i) => { m.compose(p.set(w, LORRY.r, l), q.setFromEuler(e.set(L.spin, l > 0 ? -steer * .5 : 0, 0)), one); if (turn) m.multiply(HALF); for (const x of wheels) x.setMatrixAt(i, m); }); for (const x of wheels) { x.visible = !f; x.instanceMatrix.needsUpdate = true; }
      for (const [x, move] of cones) { x.visible = !f; if (f || (!move && x.set)) continue; x.set = 1; const b = move ? SND.beat : 0; C.forEach(([cx, cy, cz, a, r], i) => { const k = b * r * (r > .2 ? .30 : .10); m.compose(p.set(cx + Math.sin(a) * k, cy, cz + Math.cos(a) * k), q.setFromEuler(e.set(0, a, 0)), sc.setScalar(r)); x.setMatrixAt(i, m); }); x.instanceMatrix.needsUpdate = true; }
    }; L.step(0, 0); return L;
  }
  const HALF = new THREE.Matrix4().makeRotationY(Math.PI);
  function instanced(k, mats, names) { // many copies of a still model
    const out = []; MODEL[k].scene.traverse(o => { if (!o.isMesh || (names && !names.includes(o.name) && !names.includes(o.parent.name))) return; const m = new THREE.InstancedMesh(o.geometry, o.material, mats.length); m.name = o.parent.name && names ? names[0] : k; mats.forEach((x, i) => m.setMatrixAt(i, x)); m.castShadow = o.castShadow; m.receiveShadow = true; m.computeBoundingSphere(); scene.add(m); out.push(m); }); return out;
  }
  const M4 = (x, y, z, yaw = 0, s = 1) => new THREE.Matrix4().compose(V3(x, y, z), new THREE.Quaternion().setFromAxisAngle(V3(0, 1, 0), yaw), typeof s === 'number' ? V3(s, s, s) : s);

  // ---- camels -------------------------------------------------------------------------------------------
  function cloneSkinned(src) {
    const map = new Map(), sk = new Map(), c = src.clone(true); (function walk(a, b) { map.set(a, b); a.children.forEach((x, i) => walk(x, b.children[i])); })(src, c);
    src.traverse(o => { if (o.isSkinnedMesh) { const d = map.get(o); if (!sk.has(o.skeleton)) sk.set(o.skeleton, new THREE.Skeleton(o.skeleton.bones.map(b => map.get(b)), o.skeleton.boneInverses)); d.skeleton = sk.get(o.skeleton); d.bind(d.skeleton, o.bindMatrix); d.frustumCulled = false; } }); return c;
  }
  const camels = [], NEAR = Q.phone ? 14 : 30, ROUND = new THREE.Sphere(V3(0, 1.2, .2), 2.5);
  /** A camel that strolls along path [[x, z], ...] and stops to look around now and then.
   *  o: size, dressed, pace, start, yaw, coat (0..5, which colour), sit (true: it rests on the ground, chewing, until something startles it). */
  function camel(path, o = {}) {
    const g = cloneSkinned(MODEL.camel.scene), root = new THREE.Group(), s = o.size || (rng() < .16 ? .70 + rng() * .06 : .92 + rng() * .16), k = o.coat ?? Math.floor(rng() * HIDES.length), near = [], far = []; root.add(g); root.scale.setScalar(s); scene.add(root);
    const coat = hides[k] ||= hide(HIDES[k]); g.traverse(m => { if (!m.isSkinnedMesh) return; const n = m.userData.mat, id = m.name + m.parent.name; if (n === 'camel') m.material = coat; m.boundingSphere = ROUND.clone(); m.frustumCulled = true; if (/cream|mirror|rope|indigo/.test(n)) { m.layers.set(1); m.castShadow = false; } if (n !== 'camel' && n !== 'eye' && o.dressed === false) { m.visible = false; return; } (/_far/.test(id) ? far : near).push(m); });
    const mix = new THREE.AnimationMixer(g), clip = n => { const a = mix.clipAction(MODEL.camel.animations.find(a => a.name.startsWith(n))); a.play(); a.setEffectiveWeight(0); return a; }, walk = clip('walk'), idle = clip('idle'), trot = clip('trot'), sit = clip('sit'); walk.time = rng() * 1.7; idle.time = rng() * 7; sit.time = rng() * 7; idle.timeScale = sit.timeScale = .85 + rng() * .3;
    const c = { root, mix, walk, idle, trot, sit, fine: near, plain: far, close: null, down: o.sit ? 1 : 0, path: o.sit ? [path[0]] : path, seg: 0, x: path[0][0], z: path[0][1], yaw: o.yaw ?? (o.sit ? rng() * 6.283 : 0), k: path.length > 1 && !o.sit ? 1 : 0, wait: 0, pace: (o.pace || 1) * (.9 + rng() * .25), s, r: 1.15 * s }; if (o.start) { c.x += (path[1][0] - c.x) * o.start; c.z += (path[1][1] - c.z) * o.start; } if (c.path.length > 1) c.yaw = Math.atan2(path[1][0] - c.x, path[1][1] - c.z); camels.push(c); return c;
  }
  /** The truck came too close: trot clear of it, unhurt. */
  function startle(c, t) { const s = Math.sin(t.yaw), q = Math.cos(t.yaw), side = Math.sign((c.x - t.x) * q - (c.z - t.z) * s) || 1; c.run = { t: 3.2, yaw: t.yaw + side * 1.25, up: 0 }; }
  function stepCamels(dt, eye) {
    const cam = GFX.camera, fx = cam.matrixWorld.elements[8], fz = cam.matrixWorld.elements[10];
    for (const c of camels) {
      const ex = c.x - cam.position.x, ez = c.z - cam.position.z, far = ex * ex + ez * ez; c.root.visible = far < 260000 && (far < 900 || ex * fx + ez * fz < 6); if (far > 300000) continue;
      const lim = NEAR + (c.close ? 1.5 : 0), cl = far < lim * lim; if (cl !== c.close) { c.close = cl; for (const m of c.fine) m.visible = cl; for (const m of c.plain) m.visible = !cl; }
      if (c.run) { // up on its feet, then a pace at the speed the clip was made for, easing back into a walk
        const q = c.run; q.t -= dt; q.up = Math.min(1, q.up + dt * 3.5); c.down = Math.max(0, c.down - dt * 2.2); let a = q.yaw - c.yaw; a = Math.atan2(Math.sin(a), Math.cos(a)); c.yaw += Math.max(-5 * dt, Math.min(5 * dt, a)); const v = 4.6 * Math.min(1, q.t) * q.up * (1 - c.down * .8), w = Math.max(0, Math.min(1, (v - 1) / 1.3)); c.x += Math.sin(q.yaw) * v * dt; c.z += Math.cos(q.yaw) * v * dt; c.k = 1; c.v = v;
        c.sit.setEffectiveWeight(c.down); c.trot.setEffectiveWeight(w * (1 - c.down)); c.walk.setEffectiveWeight((1 - w) * (1 - c.down)); c.idle.setEffectiveWeight(0); c.trot.timeScale = v / (4.6 * c.s); c.walk.timeScale = Math.min(2.4, v / (.80 * c.s)); c.mix.update(dt); c.root.position.set(c.x, LAND.y(c.x, c.z) - .02, c.z); c.root.rotation.y = c.yaw; if (q.t <= 0) { c.run = null; c.path = [[c.x, c.z]]; c.seg = 0; c.lag = 0; c.k = .6; } continue; }
      let go = 0; if (c.path.length > 1) { if (c.wait > 0) c.wait -= dt; else { const t = c.path[(c.seg + 1) % c.path.length], dx = t[0] - c.x, dz = t[1] - c.z, d = Math.hypot(dx, dz); if (d < 1.2) { c.seg = (c.seg + 1) % c.path.length; if (rng() < .4) c.wait = 2 + rng() * 5; } else { go = 1; let a = Math.atan2(dx, dz) - c.yaw; a = Math.atan2(Math.sin(a), Math.cos(a)); c.yaw += Math.max(-.7 * dt, Math.min(.7 * dt, a)); } } }
      c.k += (go - c.k) * Math.min(1, dt * 2.2); const v = .80 * c.s * c.pace * c.k; c.x += Math.sin(c.yaw) * v * dt; c.z += Math.cos(c.yaw) * v * dt; c.v = v;
      const d = Math.hypot(c.x - eye.x, c.z - eye.z); c.root.position.set(c.x, LAND.y(c.x, c.z) - .02, c.z); c.root.rotation.y = c.yaw; c.walk.setEffectiveWeight(c.k * (1 - c.down)); c.idle.setEffectiveWeight((1 - c.k) * (1 - c.down)); c.sit.setEffectiveWeight(c.down); c.trot.setEffectiveWeight(0); c.walk.timeScale = c.pace; c.lag = (c.lag || 0) + dt; if (d < 90 || c.lag > .1) { c.mix.update(c.lag); c.lag = 0; }
    }
  }

  // ---- flamingos: they stand in the shallows until you come near -------------------------------------------
  const flock = { n: 0, b: [] }; let stand, fly, THINGS_flap;
  function flamingos(groups, wild = []) { // [[x, z, count, spread], ...]; wild: how many birds in each flock that follows the free run
    for (const [x, z, n, r, dry] of groups) for (let i = 0; i < n; i++) { let a, q, X, Z, t = 0; do { a = rng() * 6.283; q = Math.sqrt(rng()) * r; X = x + Math.cos(a) * q; Z = z + Math.sin(a) * q; } while ((dry ? Math.abs(X) < 11 : LAND.height(X, Z) > .02) && t++ < 40); flock.b.push({ x: X, z: Z, x0: X, z0: Z, y: 0, hx: x, hz: z, dry, yaw: rng() * 6.283, up: 0, v: 0, ph: rng() * 6.283, s: .9 + rng() * .3, wake: 0 }); }
    wild.forEach((n, i) => { for (let k = 0; k < n; k++) { const r = Math.sin(k * 91.7 + i * 17.3) * .5 + .5; flock.b.push({ x: 1e5, z: 1e5, x0: 1e5, z0: 1e5, y: 0, hx: 0, hz: 0, dry: 1, yaw: r * 6.283, up: 0, v: 0, ph: (r * 97) % 6.283, s: .9 + r * .3, wake: 0, wild: i + 1 }); } });
    const n = flock.n = flock.b.length, g = k => { let r; MODEL.flamingo.scene.traverse(o => { if (o.isMesh && (o.name === k || o.parent.name === k)) r = o; }); return r.geometry; };
    const flap = THINGS_flap = (e => finish(new THREE.MeshStandardMaterial({ vertexColors: true, color: lin(1, .60, .62), roughness: .7, side: THREE.DoubleSide }), e, null, 'flap'))({ ...BIRD, vertexShader: { '#include <common>': '#include <common>\nattribute float aFlap;', '#include <begin_vertex>': 'vec3 transformed = position; { float ax = abs(position.x); if (ax > 0.055) { float a = sin(aFlap - ax * 1.6) * 0.85 + 0.10, r = ax - 0.055; transformed.x = sign(position.x) * (0.055 + r * cos(a)); transformed.y += r * sin(a); } }' } });
    stand = new THREE.InstancedMesh(g('stand'), MAT.bird, n); const fg = g('fly').clone(); fg.setAttribute('aFlap', new THREE.InstancedBufferAttribute(new Float32Array(n), 1)); fly = new THREE.InstancedMesh(fg, flap, n); for (const m of [stand, fly]) { m.frustumCulled = false; m.castShadow = true; scene.add(m); }
  }
  /** A bird that was nearly hit climbs hard and away. */
  const scatter = b => { if (!b.up) b.up = .0001; b.y = Math.max(b.y, 1.6); b.up = 1.8; b.v = 11; };
  const tm = new THREE.Matrix4(), tq = new THREE.Quaternion(), te = new THREE.Euler(0, 0, 0, 'YXZ'), tp = V3(), ts = V3();
  const resetFlock = () => flock.b.forEach(b => { b.x = b.x0; b.z = b.z0; b.y = b.up = b.v = 0; });
  function stepFlock(dt, px, pz, speed) {
    if (!flock.n) return 0; let risen = 0, ns = 0, nf = 0; const fl = fly.geometry.attributes.aFlap, cp = GFX.camera.position;
    flock.b.forEach((b, i) => {
      const d = Math.hypot(b.x - px, b.z - pz); if ((d > 520 && Math.hypot(b.x - cp.x, b.z - cp.z) > 520) || b.up > 40) return; if (!b.up && d < 15 + speed * 1.15 + Math.sin(b.ph) * 6) { b.up = .0001; b.yaw = Math.atan2(b.x - px, b.z - pz) + (rng() - .5) * .9; b.v = 1.5; risen++; }
      const far = 1.12 + .95 * Math.min(1, Math.max(0, (Math.hypot(b.x - cp.x, b.z - cp.z) - 28) / 130)); // drawn a little larger from far away, so that a flock reads as a flock
      if (b.up) { b.up += dt; b.v = Math.min(13, b.v + dt * 5); const turn = b.vee ? 0 : Math.sin(b.ph) * .16 + .10; b.yaw += turn * dt * Math.min(1, b.up / 3); b.y += Math.min(4.2, b.up * 2.4) * dt * (b.y < 16 + Math.sin(b.ph) * 6 ? 1 : .05); b.x += Math.sin(b.yaw) * b.v * dt; b.z += Math.cos(b.yaw) * b.v * dt; fl.array[nf] = b.ph + b.up * (b.up < 2.5 ? 15 : 10.5); te.set(-.30 * Math.max(0, 1 - b.up / 4), b.yaw, -turn * 1.2); tm.compose(tp.set(b.x, b.y + .9, b.z), tq.setFromEuler(te), ts.setScalar(b.s * far)); fly.setMatrixAt(nf++, tm); }
      else { te.set(0, b.yaw + Math.sin(U.uTime.value * .23 + b.ph) * .35, 0); tm.compose(tp.set(b.x, b.dry ? LAND.height(b.x, b.z) - .02 : Math.min(0, LAND.height(b.x, b.z)) - .02, b.z), tq.setFromEuler(te), ts.setScalar(b.s * far)); stand.setMatrixAt(ns++, tm); }
    }); stand.count = ns; fly.count = nf; stand.visible = ns > 0; fly.visible = nf > 0; stand.instanceMatrix.needsUpdate = fly.instanceMatrix.needsUpdate = fl.needsUpdate = true; return risen;
  }

  // ---- dust and spray --------------------------------------------------------------------------------------
  const PN = CHEAP ? 400 : Q.phone ? 900 : 2200, pa = new Float32Array(PN * 4), pb = new Float32Array(PN * 4), pv = new Float32Array(PN * 4), pl = new Float32Array(PN); let pi = 0, puffs;
  function makePuffs() {
    const g = new THREE.InstancedBufferGeometry(); g.setAttribute('position', new THREE.BufferAttribute(new Float32Array([-1, -1, 0, 1, -1, 0, 1, 1, 0, -1, 1, 0]), 3)); g.setIndex([0, 1, 2, 0, 2, 3]); g.setAttribute('aA', new THREE.InstancedBufferAttribute(pa, 4)); g.setAttribute('aB', new THREE.InstancedBufferAttribute(pb, 4)); g.instanceCount = PN;
    puffs = new THREE.Mesh(g, new THREE.ShaderMaterial({ transparent: true, depthWrite: false, fog: false, uniforms: { ...U, uPuff: { value: TEX.puff } },
      vertexShader: GFX.SKY + 'attribute vec4 aA, aB; varying vec2 vU; varying vec3 vLow, vSun, vAmb, vS; varying vec4 vHz; void main(){ float c = cos(aB.y), s = sin(aB.y); vec2 q = mat2(c, -s, s, c) * position.xy; vec4 m = viewMatrix * vec4(aA.xyz, 1.0); float far = -m.z, w = min(aA.w, max(far, 0.0) * 0.55 + 0.4); m.xy += q * w; vec3 R = (vec4(m.xyz, 0.0) * viewMatrix).xyz; float len = length(R); vLow = vec3(aA.y + (vec4(q * w, 0.0, 0.0) * viewMatrix).y - aB.w, aB.x * smoothstep(1.6, 5.5, far) * mix(0.30, 1.0, smoothstep(5.0, 13.0, far)), 0.0); vec3 d = R / max(len, 1e-3); float g = max(dot(d, uSun), 0.0); vec3 alb = aB.z > 1.5 ? (aB.z < 2.5 ? vec3(0.86, 0.045, 0.05) : aB.z < 3.5 ? vec3(0.10, 0.13, 0.72) : vec3(1.0, 0.46, 0.035)) : aB.z < 0.0 ? vec3(0.13, 0.115, 0.12) : mix(vec3(0.80, 0.70, 0.60), vec3(0.93, 0.92, 0.92), aB.z); vSun = alb * uSunCol; vAmb = alb * (uSunCol * 0.9 * pow(g, 5.0) + uZen * 0.7 + uBelt * 0.30 + step(1.5, aB.z) * uNight * 0.55); vS = vec3((viewMatrix * vec4(uSun, 0.0)).xy, 0.12); { float k = R.y / 34.0, thin = abs(k) < 1e-3 ? 1.0 : (1.0 - exp(-k)) / k; vHz = vec4(skyBase(normalize(vec3(d.x, max(d.y, 0.0) * 0.5 + 0.012, d.z)), 0.9), 1.0 - exp(-pow(len * uHaze * clamp(thin, 0.0, 3.0), 1.25))); } float k = floor(fract(aB.y * 7.31) * 4.0); vU = (position.xy * 0.5 + 0.5 + vec2(mod(k, 2.0), floor(k / 2.0))) * 0.5; gl_Position = projectionMatrix * m; if (aB.x <= 0.001 || far < 1.6) gl_Position = vec4(2.0, 2.0, 2.0, 1.0); }',
      fragmentShader: 'varying vec2 vU; varying vec3 vLow, vSun, vAmb, vS; varying vec4 vHz; uniform sampler2D uPuff; void main(){ vec3 t = texture2D(uPuff, vU).rgb; float a = t.b * vLow.y * smoothstep(-0.05, 0.55, vLow.x); if (a < 0.006) discard; float side = dot((t.rg - 0.5) * 2.0, vS.xy) + vS.z; gl_FragColor = vec4(mix(vSun * (0.30 + 0.34 * clamp(side, -0.4, 1.0)) + vAmb, vHz.rgb, vHz.a), a); }' })); puffs.frustumCulled = false; puffs.renderOrder = 5; scene.add(puffs); GFX.mirror.hide.push(puffs);
  }
  /** One puff. o: size, life, thick (0..1), white (salt spray), vx, vy, vz. */
  function puff(x, y, z, o) { const k = pi * 4; pa.set([x, y, z, o.size], k); pb.set([0, rng() * 6.283, o.white || 0, LAND.y(x, z)], k); pv.set([o.vx || 0, o.vy || 0, o.vz || 0, o.grow || 1.5], k); pl[pi] = 0; puffLife[pi] = o.life; puffThick[pi] = o.thick; puffRise[pi] = o.rise || .16; pi = (pi + 1) % PN; }
  const puffLife = new Float32Array(PN), puffThick = new Float32Array(PN), puffRise = new Float32Array(PN);
  function stepPuffs(dt) {
    for (let i = 0; i < PN; i++) { const L = puffLife[i]; if (!L) continue; const k = i * 4; pl[i] += dt / L; if (pl[i] >= 1) { puffLife[i] = 0; pb[k] = 0; continue; } const q = pl[i], dr = Math.exp(-dt * 1.9); pv[k] = pv[k] * dr + WIND.x * (1 - dr); pv[k + 1] = pv[k + 1] * dr + puffRise[i] * (1 - dr); pv[k + 2] = pv[k + 2] * dr + WIND.z * (1 - dr); pa[k] += pv[k] * dt; pa[k + 1] += pv[k + 1] * dt; pa[k + 2] += pv[k + 2] * dt; pa[k + 3] += pv[k + 3] * dt * (1 - q * .7); pb[k] = puffThick[i] * Math.min(1, q * L * 14) * Math.pow(1 - q, 1.35); pb[k + 1] += dt * .12 * (i % 2 ? 1 : -1); }
    puffs.geometry.attributes.aA.needsUpdate = puffs.geometry.attributes.aB.needsUpdate = true;
  }
  const WIND = { x: 1.1, z: -.5 };

  // ---- wheel tracks: long ribbons pressed into the crust -----------------------------------------------------
  function ribbon(n = 1400, w = .33) {
    const pos = new Float32Array(n * 6), uv = new Float32Array(n * 4), al = new Float32Array(n * 2), idx = []; for (let i = 0; i < n; i++) { const a = i * 2, b = ((i + 1) % n) * 2; idx.push(a, b, a + 1, b, b + 1, a + 1); }
    const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.BufferAttribute(pos, 3)); g.setAttribute('uv', new THREE.BufferAttribute(uv, 2)); g.setAttribute('aA', new THREE.BufferAttribute(al, 1)); g.setIndex(idx);
    const m = new THREE.Mesh(g, ribbon.mat ||= new THREE.ShaderMaterial({ side: THREE.DoubleSide, transparent: true, depthWrite: false, fog: false, polygonOffset: true, polygonOffsetFactor: -2, polygonOffsetUnits: -4, uniforms: { ...U, uEye: { value: GFX.camera.position }, uFine: { value: TEX.fine } }, vertexShader: 'attribute float aA; varying float vA; varying vec2 vU; varying vec3 vW; void main(){ vA = aA; vU = uv; vW = position; gl_Position = projectionMatrix * viewMatrix * vec4(position, 1.0); }',
      fragmentShader: GFX.SKY + 'varying float vA; varying vec2 vU; varying vec3 vW; uniform vec3 uEye; uniform sampler2D uFine; void main(){ float x = vU.x * 2.0 - 1.0, e = 1.0 - smoothstep(0.72, 1.0, abs(x)); float tr = smoothstep(0.30, 0.55, abs(fract(vU.y * 5.2 + abs(x) * 0.55) - 0.5) * 2.0); vec3 f = texture2D(uFine, vW.xz / 0.6).rgb; float a = min(0.92, vA * e * (0.58 + 0.42 * tr) * (0.72 + 0.6 * f.b)); vec3 ray = vW - uEye; a *= mix(1.0, 0.75, smoothstep(10.0, 60.0, length(ray))); vec3 c = vec3(0.17, 0.122, 0.105) * (uSunCol * 0.24 + uZen * 0.8 + uBelt * 0.25); gl_FragColor = vec4(airTo(c, ray), a); }' })); m.frustumCulled = false; m.renderOrder = 2; scene.add(m); GFX.mirror.hide.push(m);
    let i = 0, len = 0, lx = 1e9, lz = 0;
    return { mesh: m, /** Press the track at x, z with strength a. */ add(x, z, a, brk) { const d = Math.hypot(x - lx, z - lz); if (d < .32) return; if (d > 3) brk = true; const nx = brk ? 0 : -(z - lz) / d * w * .5, nz = brk ? 0 : (x - lx) / d * w * .5; lx = x; lz = z; len += d; const y = LAND.y(x, z) + .012; pos.set([x - nx, y, z - nz, x + nx, y, z + nz], i * 6); uv.set([0, len, 1, len], i * 4); al[i * 2] = al[i * 2 + 1] = brk ? 0 : a; const nxt = (i + 1) % n; al[nxt * 2] = al[nxt * 2 + 1] = 0; pos.set([x, y, z, x, y, z], nxt * 6); i = nxt; for (const k of ['position', 'uv', 'aA']) g.attributes[k].needsUpdate = true; } };
  }
  return { HOUSE, MODEL, MAT, LAMPS, load, truck, lorry, LORRY, instanced, M4, camel, camels, stepCamels, startle, scatter, flamingos, flock, stepFlock, makePuffs, puff, stepPuffs, ribbon, WIND, node, lin, std, RIM, LAMPLIT, cloneSkinned, resetFlock, get flap() { return THINGS_flap; } };
})();
