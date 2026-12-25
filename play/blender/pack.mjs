// Packs blender/build into assets/models.js, assets/models2.js and assets/textures.js (base64 in plain scripts), so the
// game loads them from a double-click with no server. Run: node pack.mjs
import { execFileSync } from 'child_process';
import { readFileSync, writeFileSync, readdirSync, statSync, mkdirSync } from 'fs';
import { dirname, join, basename } from 'path';
import { fileURLToPath } from 'url';
const here = dirname(fileURLToPath(import.meta.url)), B = join(here, 'build'), A = join(here, '..', 'assets');
const head = '// Made by blender/pack.mjs. Do not edit.\n';
mkdirSync(join(B, 'pack'), { recursive: true });
const which = process.argv[2] || 'all', size = f => (statSync(f).size / 1e6).toFixed(2) + ' MB';
if (which !== 'tex') {
  const rows = [];
  for (const f of readdirSync(B).filter(f => f.endsWith('.glb')).sort()) {
    const n = basename(f, '.glb'), a = join(B, f), w = join(B, 'pack', n + '-w.glb'), q = join(B, 'pack', n + '.glb');
    const gt = (...x) => execFileSync('gltf-transform', x, { stdio: 'pipe' });
    gt('weld', a, w);
    gt('quantize', w, q, '--quantize-position', '14', '--quantize-normal', '10', '--quantize-texcoord', '12', '--quantize-color', '8');
    console.log(n, size(a), '->', size(q));
    rows.push(`  ${n}: '${readFileSync(q).toString('base64')}',\n`);
  }
  // two files, because some hosts refuse one file above 25 MB
  const all = rows.reduce((s, r) => s + r.length, 0); let n = 0; const one = rows.filter(r => (n += r.length) <= all * .55), two = rows.slice(one.length);
  writeFileSync(join(A, 'models.js'), head + 'window.MODELS = {\n' + one.join('') + '};\n'); writeFileSync(join(A, 'models2.js'), head + 'Object.assign(window.MODELS, {\n' + two.join('') + '});\n');
  for (const f of ['models.js', 'models2.js']) console.log(f, size(join(A, f)));
}
if (which !== 'models') {
  let out = head + 'window.TEXTURES = {\n';
  for (const f of readdirSync(join(B, 'tex')).filter(f => f.endsWith('.png')).sort()) {
    const n = basename(f, '.png'), w = join(B, 'pack', n + '.webp');
    execFileSync('magick', [join(B, 'tex', f), '-quality', /^folk_/.test(n) ? '82' : n === 'camel_n' ? '58' : n === 'camel_d' ? '70' : n === 'hut_n' ? '74' : /^hut/.test(n) ? '77' : /_n$|fine|puff/.test(n) ? '90' : '84', w]);
    console.log(n, size(w));
    out += `  ${n}: 'data:image/webp;base64,${readFileSync(w).toString('base64')}',\n`;
  }
  writeFileSync(join(A, 'textures.js'), out + '};\n'); console.log('textures.js', size(join(A, 'textures.js')));
}
