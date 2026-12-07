"""Zipper closing aid: GLB + looping keyframes for loop-viewer.js (units: metres; Y up).

STL parts (as exported, upside down): big unit = 0 bottom shell, 10 top shell with the fixed jaw, 1-4 screws, 5 clip lever;
small unit = 6 bottom shell, 11 top shell with the fixed jaw, 7-8 screws, 9 clip lever. Turned over here, clips on top.
Added parts: the pulling reel inside the big unit (drum, wound cord, axle), the cord to the small unit and the metal
spring in each clip. The big unit's shell is see-through, so the reel shows.
Shown in use, on the lower edge of a jacket (clips up, levers to the front): the big unit's clip is pressed and clipped
onto the hem of one side, the small unit onto the other side; the reel winds the cord in and brings the two sides of the
zipper close to each other (it does not join them: the person puts the pin into the slider and closes it with one hand). Then they are pulled apart and unclipped, and the loop starts over.
usage: python3 build_zip.py <stl> <outdir>
"""
import sys, json, numpy as np, trimesh
from scipy.spatial.transform import Rotation as Rot
import os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from stlsplit import load, split_closed

STL, OUT = sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else '.'
MM = 0.001
PULL = 60 * MM                     # how far the small unit starts out from where the reel brings it

V = load(STL); P = split_closed(V)
def part(k):
    tri = V[P[k][0]:P[k][1]].reshape(-1, 3).astype(float)
    tri = np.c_[79 - tri[:, 0], 30 - tri[:, 1], tri[:, 2]] * MM      # turned over (180 deg about z): clips on top
    m = trimesh.Trimesh(tri, np.arange(len(tri)).reshape(-1, 3), process=True)
    return m

def cyl(r, h, axis, centre, sections=48):
    m = trimesh.creation.cylinder(radius=r, height=h, sections=sections)       # along z
    if axis == 'y': m.apply_transform(trimesh.transformations.rotation_matrix(np.pi / 2, [1, 0, 0]))
    if axis == 'x': m.apply_transform(trimesh.transformations.rotation_matrix(np.pi / 2, [0, 1, 0]))
    m.apply_translation(centre); return m
def slab(x0, x1, y0, y1, z0, z1):
    b = trimesh.creation.box(extents=[x1 - x0, y1 - y0, z1 - z0]); b.apply_translation([(x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2]); return b

# --- reel inside the big unit (x 0..36.5, z 0..36.5); the cord leaves through the notch in the side at y 8, z 18.25
CY, CZ = 8 * MM, 18.25 * MM
R_REEL, RX = 10 * MM, 18 * MM
drum = trimesh.util.concatenate([cyl(R_REEL, 6 * MM, 'y', [RX, CY, CZ]), cyl(R_REEL + 1.2 * MM, 0.8 * MM, 'y', [RX, CY + 3.2 * MM, CZ]),
                                 cyl(R_REEL + 1.2 * MM, 0.8 * MM, 'y', [RX, CY - 3.2 * MM, CZ])])
marks = trimesh.util.concatenate([slab(RX + a, RX + a + 7 * MM, CY + 3.6 * MM, CY + 3.9 * MM, CZ - 0.8 * MM, CZ + 0.8 * MM)
                                  for a in (1.5 * MM,)] + [slab(RX - 8.5 * MM, RX - 1.5 * MM, CY + 3.6 * MM, CY + 3.9 * MM, CZ - 0.8 * MM, CZ + 0.8 * MM)])
axle = cyl(1.5 * MM, 12 * MM, 'y', [RX, CY, CZ])
X0 = RX + R_REEL                                   # where the cord leaves the drum
X_HOLE = 70.9 * MM                                 # bottom of the cord hole in the small unit (at rest)
cord = cyl(0.45 * MM, 1.0, 'x', [0.5, 0, 0], sections=12)          # 1 m long from its start; scaled every frame

# --- clips: lever pivots on the x axis at y 22.7, z 23.3 (where its V meets the jaw's), tip at small z
PIV_Y, PIV_Z = 22.7 * MM, 23.3 * MM
def spring(xc):
    """the steel spring of the clip, curved, seen through the window of the lever (as on the real clips)"""
    segs = []; R = 4.2 * MM; zc, yc = 20.5 * MM, 25.4 * MM
    ang = np.linspace(-1.0, 1.0, 16)
    pts = [(yc + R * np.cos(t), zc + R * np.sin(t)) for t in ang]
    for (y0, z0), (y1, z1) in zip(pts[:-1], pts[1:]):
        L = np.hypot(y1 - y0, z1 - z0)
        bx = trimesh.creation.box(extents=[6.6 * MM, 0.8 * MM, L + 0.15 * MM])
        bx.apply_transform(trimesh.transformations.rotation_matrix(-np.arctan2(y1 - y0, z1 - z0), [1, 0, 0]))
        bx.apply_translation([xc, (y0 + y1) / 2, (z0 + z1) / 2]); segs.append(bx)
    return trimesh.util.concatenate(segs)

BIG_X, SMALL_X = 18.25 * MM, (79 - 6.25) * MM
names, meshes, groups = [], [], []
def add(n, m, g): names.append(n); meshes.append(m); groups.append(g)
add('housing_lo', part(0), 'big'); add('housing_hi', part(10), 'big')
for k in (1, 2, 3, 4): add(f'screw{k}', part(k), 'big')
add('lever', part(5), 'big_lever'); add('spring', spring(BIG_X), 'big_spring')
add('drum', drum, 'reel'); add('marks', marks, 'reel'); add('axle', axle, 'big')
add('s_lo', part(6), 'small'); add('s_hi', part(11), 'small')
for k in (7, 8): add(f's_screw{k}', part(k), 'small')
add('s_lever', part(9), 'small_lever'); add('s_spring', spring(SMALL_X), 'small_spring')
add('cord', cord, 'cord')
# the garment: the lower edge of a jacket, both sides; the hem goes into the clips (between jaw and lever, y 23.5)
HEM_Z, TOP_Z, FY = 12 * MM, -62 * MM, 23.5 * MM
def cloth(x0, x1):
    return trimesh.util.concatenate([slab(x0, x1, FY - 0.6 * MM, FY + 0.6 * MM, TOP_Z, HEM_Z - 14 * MM),
                                     slab(x0, x1, FY - 1.1 * MM, FY + 1.1 * MM, HEM_Z - 14 * MM, HEM_Z)])      # hem band
def teeth(x0, z0):
    return trimesh.util.concatenate([slab(x0, x0 + 2.6 * MM, FY - 0.9 * MM, FY + 0.9 * MM, z, z + 1.3 * MM)
                                     for z in np.arange(TOP_Z + z0, HEM_Z - 2 * MM, 2.6 * MM)])
add('cloth_l', cloth(-38 * MM, 45.5 * MM), 'cloth_l'); add('tape_l', slab(45.5 * MM, 48 * MM, FY - 0.5 * MM, FY + 0.5 * MM, TOP_Z, HEM_Z - 1 * MM), 'cloth_l')
add('teeth_l', teeth(47.4 * MM, 0), 'cloth_l')
add('slider', trimesh.util.concatenate([slab(46 * MM, 52.5 * MM, FY - 2 * MM, FY + 2 * MM, HEM_Z - 11 * MM, HEM_Z - 1 * MM),
                                        slab(47.6 * MM, 50.6 * MM, FY + 2 * MM, FY + 2.8 * MM, HEM_Z - 4 * MM, HEM_Z + 12 * MM)]), 'cloth_l')
add('cloth_r', cloth(54.5 * MM, 138 * MM), 'cloth_r'); add('tape_r', slab(52 * MM, 54.5 * MM, FY - 0.5 * MM, FY + 0.5 * MM, TOP_Z, HEM_Z - 1 * MM), 'cloth_r')
add('teeth_r', teeth(50 * MM, 1.3 * MM), 'cloth_r')

def ease(x): x = np.clip(x, 0, 1); return x * x * (3 - 2 * x)
def timeline(t, segs):
    T = sum(d for d, _ in segs); x = t * T; prev = segs[-1][1]
    for d, v in segs:
        if x <= d: return prev + (v - prev) * ease(x / d) if d else v
        x -= d; prev = v
    return segs[-1][1]
def rx(a): return Rot.from_rotvec([a, 0, 0])
I = Rot.identity()
OPEN = np.radians(20)

GAP = 8 * MM                      # the device only brings the sides close: the person joins and closes the zipper
DROP = 38 * MM                    # how far below the hem a unit starts, before it is clipped on
# channels: big unit drop, big clip open, small unit drop, small clip open, small unit pulled out
SEQ = [(0.5, 1, 0, 1, 0, 1),        # start: garment open, both units off it
       (0.5, 1, 1, 1, 0, 1),        # press the big unit's clip
       (0.8, 0, 1, 1, 0, 1),        # bring it up onto the hem
       (0.4, 0, 0, 1, 0, 1),        # let go: it grips
       (0.5, 0, 0, 1, 1, 1),        # the small unit: press
       (0.8, 0, 0, 0, 1, 1),        # onto the other side's hem
       (0.4, 0, 0, 0, 0, 1),        # grips
       (0.5, 0, 0, 0, 0, 1),
       (2.2, 0, 0, 0, 0, 0),        # the reel winds the cord in: the two sides come close, for the person to join the zipper
       (1.6, 0, 0, 0, 0, 0),
       (1.2, 0, 0, 0, 0, 1),        # pulled apart again
       (0.4, 0, 1, 0, 1, 1),        # both clips pressed
       (0.7, 1, 1, 1, 1, 1),        # off the hem
       (0.4, 1, 0, 1, 0, 1)]
DUR = int(sum(d for d, *_ in SEQ) * 1000)
def chan(t, i): return timeline(t, [(d, v[i]) for d, *v in SEQ])
G = rx(np.pi / 2)                   # in use the clips point up and the lever faces you: model -z -> up, +y -> front
EXIT = np.array([X0, CY, CZ]); HOLE = np.array([X_HOLE, CY, CZ])

def frames(t):
    bd, bo, sd, so, pl = (chan(t, i) for i in range(5))
    big = np.array([0, 0, DROP * bd]); small = np.array([PULL * pl, 0, DROP * sd])
    piv = np.array([0, PIV_Y, PIV_Z])
    a, b = EXIT + big, HOLE + small; v = b - a; L = np.linalg.norm(v)
    out = []
    for n, g in zip(names, groups):
        sc = [1, 1, 1]
        if g == 'big': R, p = I, big
        elif g == 'reel':
            R = Rot.from_rotvec([0, (L - L_MAX) / R_REEL, 0]); c0 = np.array([RX, CY, CZ]); p = c0 - R.apply(c0) + big
        elif g in ('big_lever', 'big_spring'):
            R = rx(OPEN * bo * 1); p = piv - R.apply(piv) + big
        elif g == 'small': R, p = I, small
        elif g in ('small_lever', 'small_spring'):
            R = rx(OPEN * so * 1); p = piv - R.apply(piv) + small
        elif g == 'cloth_l': R, p = I, np.zeros(3)
        elif g == 'cloth_r': R, p = I, np.array([PULL * pl + GAP, 0, 0])
        elif g == 'cord':
            d = v / L; ax = np.cross([1, 0, 0], d); s_ = np.linalg.norm(ax)
            R = Rot.from_rotvec(ax / s_ * np.arcsin(min(1, s_))) if s_ > 1e-9 else I
            p = a; sc = [L, 1, 1]
        out.append((G * R, G.apply(p), sc))
    return out
L_MAX = np.linalg.norm(HOLE + np.array([PULL, 0, DROP]) - EXIT)

N = 120
cents = [np.zeros(3) if n == 'cord' else m.vertices.mean(0) for n, m in zip(names, meshes)]
sc = trimesh.Scene()
for n, m, c in zip(names, meshes, cents):
    sc.add_geometry(trimesh.Trimesh(m.vertices - c, m.faces, process=False), node_name=f'zip_{n}', geom_name=f'zip_{n}')
anim = [{'n': f'zip_{n}', 'p': [], 'q': []} for n in names]
anim[names.index('cord')]['s'] = []
for i in range(N):
    for k, (R, p, s) in enumerate(frames(i / N)):
        anim[k]['p'].append(np.round(R.apply(cents[k]) + p, 5).tolist())
        anim[k]['q'].append(np.round(R.as_quat(), 5).tolist())
        if 's' in anim[k]: anim[k]['s'].append(np.round(s, 5).tolist())
# the site's models/zip.glb is this file after tools/bake_normals.js (normals baked + meshopt-compressed for speed)
open(f'{OUT}/zip.glb', 'wb').write(sc.export(file_type='glb'))
TEAL, STEEL, BLACK = '#2f8f8e', '#c9ccd1', '#1c1c1e'
colors = {f'zip_{n}': STEEL for n in names if 'screw' in n or 'spring' in n or n == 'axle'}
colors.update({'zip_drum': BLACK, 'zip_cord': BLACK, 'zip_marks': '#e8e8e8', 'zip_cloth_l': '#232838', 'zip_cloth_r': '#232838',
               'zip_tape_l': '#2c3242', 'zip_tape_r': '#2c3242', 'zip_teeth_l': STEEL, 'zip_teeth_r': STEEL, 'zip_slider': STEEL})
mat = {f'zip_{n}': {'metalness': 0.9, 'roughness': 0.3} for n in names if 'screw' in n or 'spring' in n or 'teeth' in n or n in ('axle', 'slider')}
mat.update({'zip_cloth_l': {'roughness': 0.95}, 'zip_cloth_r': {'roughness': 0.95}})
mat.update({'zip_housing_lo': {'opacity': 0.35}, 'zip_housing_hi': {'opacity': 0.35}})
json.dump({'loop': True, 'dur': DUR, 'color': TEAL, 'colors': colors, 'mat': mat,
           'look': {'crease': 30, 'roughness': 0.62, 'env': 0.45}, 'parts': anim},
          open(f'{OUT}/zip-anim.json', 'w'), separators=(',', ':'))
print('zip', len(names), 'parts')
