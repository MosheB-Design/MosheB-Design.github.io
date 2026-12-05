"""Zipper closing aid: GLB + looping keyframes for loop-viewer.js (units: metres; Y up).

STL parts (as exported, upside down): big unit = 0 bottom shell, 10 top shell with the fixed jaw, 1-4 screws, 5 clip lever;
small unit = 6 bottom shell, 11 top shell with the fixed jaw, 7-8 screws, 9 clip lever. Turned over here, clips on top.
Added parts: the pulling reel inside the big unit (drum, wound cord, axle), the cord to the small unit and the metal
spring in each clip. The big unit's shell is see-through, so the reel shows.
Movement: each clip is pressed open and snaps shut on the garment; then the reel winds the cord in and pulls the small
unit (with its side of the garment) to the big one; the small unit is pulled out again and the loop starts over.
usage: python3 build_zip.py <stl> <outdir>
"""
import sys, json, numpy as np, trimesh
from scipy.spatial.transform import Rotation as Rot
sys.path.insert(0, '..')
from stlsplit import load, split_closed

STL, OUT = sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else '.'
MM = 0.001
DUR = 9000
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
cord = cyl(0.45 * MM, 1.0, 'x', [0.5, CY, CZ], sections=12)        # 1 m long from x 0; scaled along x every frame

# --- clips: lever pivots on the x axis at y 22.7, z 23.3 (where its V meets the jaw's), tip at small z
PIV_Y, PIV_Z = 22.7 * MM, 23.3 * MM
def spring(xc):
    """C-shaped steel spring between the jaw and the lever, seen through the window of the lever"""
    pts = []
    for a in np.linspace(-np.pi / 2, np.pi / 2, 14):
        pts.append([0, 23.5 * MM + 3.2 * MM * np.sin(a), 17 * MM - 3.2 * MM * np.cos(a)])
    segs = []
    for p0, p1 in zip(pts[:-1], pts[1:]):
        d = np.array(p1) - np.array(p0); L = np.linalg.norm(d)
        b = trimesh.creation.box(extents=[4.6 * MM, 0.7 * MM, L + 0.2 * MM])
        ang = np.arctan2(d[1], d[2]); b.apply_transform(trimesh.transformations.rotation_matrix(-ang, [1, 0, 0]))
        b.apply_translation([xc, (p0[1] + p1[1]) / 2, (p0[2] + p1[2]) / 2]); segs.append(b)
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

def frames(t):
    T = [0.6, 0.5, 0.4, 0.5, 0.4, 0.5, 2.4, 1.2, 1.6]       # big clip | small clip | reel pulls | hold | pulled out | hold
    c = np.cumsum([0] + T) / sum(T); x = t
    def seg(i): return np.clip((x - c[i]) / (c[i + 1] - c[i]), 0, 1)
    big_open = np.sin(np.pi * seg(1))
    small_open = np.sin(np.pi * seg(3))
    pull = PULL * (1 - ease(seg(6))) + PULL * ease(seg(8))      # small unit offset along +x
    out = []
    piv = np.array([0, PIV_Y, PIV_Z])
    for n, g in zip(names, groups):
        if g in ('big', 'reel'):
            R, p = I, np.zeros(3)
            if g == 'reel':
                ang = (pull - PULL) / R_REEL           # cord wound in -> the drum turns
                R = Rot.from_rotvec([0, ang, 0]); c0 = np.array([RX, CY, CZ]); p = c0 - R.apply(c0)
        elif g in ('big_lever', 'big_spring'):
            a = OPEN * big_open * (1 if g == 'big_lever' else 0.5)
            R = rx(a); p = piv - R.apply(piv)
        elif g in ('small', 'small_lever', 'small_spring'):
            a = OPEN * small_open * (1 if g == 'small_lever' else 0.5 if g == 'small_spring' else 0)
            R = rx(a); p = piv - R.apply(piv) + np.array([pull, 0, 0])
        elif g == 'cord':
            R, p = I, np.array([X0, 0, 0])
        out.append((R, p, [1, 1, 1] if g != 'cord' else [X_HOLE + pull - X0, 1, 1]))
    return out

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
open(f'{OUT}/zip.glb', 'wb').write(sc.export(file_type='glb'))
TEAL, STEEL, BLACK = '#2f8f8e', '#c9ccd1', '#1c1c1e'
colors = {f'zip_{n}': STEEL for n in names if 'screw' in n or 'spring' in n or n == 'axle'}
colors.update({'zip_drum': BLACK, 'zip_cord': BLACK, 'zip_marks': '#e8e8e8'})
mat = {f'zip_{n}': {'metalness': 0.9, 'roughness': 0.3} for n in names if 'screw' in n or 'spring' in n or n == 'axle'}
mat.update({'zip_housing_lo': {'opacity': 0.35}, 'zip_housing_hi': {'opacity': 0.35}})
json.dump({'loop': True, 'dur': DUR, 'color': TEAL, 'colors': colors, 'mat': mat,
           'look': {'crease': 30, 'roughness': 0.62, 'env': 0.45}, 'parts': anim},
          open(f'{OUT}/zip-anim.json', 'w'), separators=(',', ':'))
print('zip', len(names), 'parts')
