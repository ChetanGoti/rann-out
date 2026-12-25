# The people for the front page film, from nothing.
#   Blender -b --factory-startup -P build.py -- <out folder> [who/move ...]
# Writes <out folder>/folk.blend. Needs the free MPFB add-on: a Blender user folder that holds it is given in MPFB_PROFILE
# (default: mpfb_profile beside this file). Every step runs in a Blender of its own, so memory is given back each time.
# Steps already done are kept in <out folder>/work; a step runs again when its file there is taken away.
import bpy, os, subprocess, sys, time
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from film_folk import MOVES
args = sys.argv[sys.argv.index('--') + 1:]
OUT = os.path.abspath(args[0])
todo = [tuple(x.split('/')) for x in args[1:]] or MOVES
prof = os.path.abspath(os.environ.get('MPFB_PROFILE', os.path.join(HERE, 'mpfb_profile')))
W = os.path.join(OUT, 'work')
for d in ('p', 's', 'tmp/hung'):
    os.makedirs(os.path.join(W, d), exist_ok=True)
env = dict(os.environ, BLENDER_USER_RESOURCES=prof, DATA=os.path.join(prof, 'extensions/.user/user_default/mpfb/data'), W=W, FOLK_WORK=W, PYTHONDONTWRITEBYTECODE='1')
SIZE = os.environ.get('SHEET', '3072')


def step(done, *a):
    """One step, unless its file is there."""
    if done and all(os.path.exists(d) for d in done):
        return print('KEPT', *a, flush=True)
    t = time.time()
    r = subprocess.run([bpy.app.binary_path, '-b', '--factory-startup', '-P', os.path.join(HERE, 'step.py'), '--', *a], env=env, capture_output=True, text=True)
    for l in r.stdout.splitlines():
        if l.startswith(('SAVED', 'HUNG', 'SIM', 'PUT', 'PACKED', 'FAILED', 'LOST', 'cloth')) or 'Error' in l:
            print('  ', l[:240], flush=True)
    if done and not all(os.path.exists(d) for d in done):
        print(r.stdout[-3000:], r.stderr[-3000:])
        sys.exit(f'step {a} made nothing')
    print('STEP', *a[:3], round(time.time() - t), 's', flush=True)


step([os.path.join(HERE, 'src/build/tex/cloth.png'), os.path.join(HERE, 'src/build/tex/cloth_n.png')], 'cloth')
step([f'{W}/neutral.npy'], 'neutral')
for who in dict.fromkeys(w for w, m in todo):
    step([f'{W}/p/{who}.pkl', f'{W}/p/{who}_n.png'], 'person', SIZE, who)
for who, move in todo:
    step([f'{W}/s/{who}-{move}.pkl'], 'sim', f'{who}/{move}')
step(None, 'pack', os.path.join(OUT, 'folk.blend'), *[f'{w}/{m}' for w, m in todo])
