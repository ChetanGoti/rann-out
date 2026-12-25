# The people for the front page film. person(who, move, x, y, z, yaw, parent=None) as in the scene kit.
#   import film_folk; film_folk.person('dance_a', 'dance_a', 0, 0, 0, .3)
# The first call for a person and a move brings them in from folk.blend; every further call only places a linked copy.
import bpy, os
FILE = os.environ.get('FOLK', os.path.join(os.path.dirname(os.path.abspath(__file__)), 'folk.blend'))
MOVES = [('dance_a', 'dance_a'), ('dance_b', 'dance_b'), ('dance_c', 'dance_c'), ('dj', 'cheer'), ('friend_a', 'clap'), ('friend_a', 'cheer'), ('friend_b', 'dance_a'), ('friend_b', 'idle'),
         ('didi', 'selfie'), ('lelo', 'dance_c'), ('mithi', 'clap'), ('tank', 'dance_b'), ('thepla', 'clap'), ('worker_a', 'dhol'), ('worker_b', 'dance_a')]
LIB = {}
SHEET = int(os.environ.get('FOLK_SHEET', 0))         # 2048 or 1024: smaller pictures on the people, when memory is short (0: as made, 3072)


def _same(blocks, old):
    """Two moves of one person bring the same pictures and materials: keep one of each."""
    for b in [b for b in blocks if b not in old]:
        k = b.name[:-4] if b.name[-4:-3] == '.' and b.name[-3:].isdigit() else b.name
        first = blocks.get(k)
        if first and first != b and first in old:
            b.user_remap(first)
            blocks.remove(b)


def load(who, move):
    k = f'{who}/{move}'
    if k not in LIB:
        kinds = (bpy.data.images, bpy.data.materials, bpy.data.node_groups)
        old = [set(x) for x in kinds]
        with bpy.data.libraries.load(FILE, link=False) as (a, b):
            if k not in a.collections:
                raise KeyError(f'{k} is not in {os.path.basename(FILE)}; there are {sorted(a.collections)}')
            b.collections = [k]
        LIB[k] = b.collections[0]
        for x, o in zip(kinds, old):
            _same(x, o)
        for i in bpy.data.images:
            if SHEET and i not in old[0] and i.size[0] > SHEET:
                i.scale(SHEET, SHEET)
    return LIB[k]


def person(who, move, x, y, z, yaw, parent=None):
    """Places a person: feet at (x, y, z), facing -Y when yaw is 0. The dance runs over frames -4 to 76 at 24 a second."""
    c = load(who, move)
    e = bpy.data.objects.new(who, None)
    bpy.context.scene.collection.objects.link(e)
    e.location, e.rotation_euler, e.empty_display_size = (x, y, z), (0, 0, yaw), .3
    e.instance_type, e.instance_collection = 'COLLECTION', c
    if parent:
        e.parent = parent
    return e


def forget():
    """After a new scene has been started in the same run."""
    LIB.clear()
