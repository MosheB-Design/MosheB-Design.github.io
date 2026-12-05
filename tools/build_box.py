"""Shoe box -> shoe stand: GLB + looping keyframes for loop-viewer.js (units: metres; Y up, Z toward the front).

Box 190 x 185 x 100 mm (W x D x H), corrugated board 3 mm. The lid is hinged at the top of the back wall and has a
tuck flap at its front edge. Stand mode: the lid swings back over the hinge and down along the outside of the back
wall (270 deg), so it reaches below the bottom of the box; the tuck flap folds out as a foot; the box tips forward on
its front-bottom edge and rests on the lid, an inclined shelf with the opening facing up and forward.
"""
import sys, json, numpy as np, trimesh
from scipy.spatial.transform import Rotation as Rot

OUT = sys.argv[1] if len(sys.argv) > 1 else '.'
MM = 0.001
W, D, H, T = 190 * MM, 185 * MM, 100 * MM, 3 * MM
F = 40 * MM                     # tuck flap depth
DUR = 11000

def slab(x0, x1, y0, y1, z0, z1):
    b = trimesh.creation.box(extents=[x1 - x0, y1 - y0, z1 - z0])
    b.apply_translation([(x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2])
    return b

# box body (x 0..W, y 0..H, z 0..D): bottom + four walls
body = trimesh.util.concatenate([
    slab(0, W, 0, T, 0, D),
    slab(0, W, 0, H, 0, T),             # back
    slab(0, W, 0, H, D - T, D),         # front
    slab(0, T, 0, H, 0, D),             # left
    slab(W - T, W, 0, H, 0, D),         # right
])
# lid in its own frame: hinge line = x axis through the origin, lid along +z, thickness below (y -T..0)
lid = slab(T * 0.3, W - T * 0.3, -T, 0, 0, D)
# tuck flap in its own frame: hinge at the origin, along +z, thickness below; slightly narrower than the lid
flap = slab(6 * MM, W - 6 * MM, -T, 0, 0, F)

HINGE = np.array([0, H + T, 0])               # outer back-top edge of the box
FLAP_H = np.array([0, 0, D - T])              # flap hinge in lid frame (inner face, just behind the front wall)

def ease(x): x = np.clip(x, 0, 1); return x * x * (3 - 2 * x)
def timeline(t, segs):
    Ttot = sum(d for d, _ in segs); x = t * Ttot; prev = segs[-1][1]
    for d, v in segs:
        if x <= d: return prev + (v - prev) * ease(x / d) if d else v
        x -= d; prev = v
    return segs[-1][1]

def rx(a): return Rot.from_rotvec([a, 0, 0])

# stand geometry: lid at 270 deg, its far outer corner touches the floor together with the front-bottom edge
lid_tip = HINGE + rx(np.radians(-270)).apply([0, -T, D])      # = (0, H+T-D, -T)
front = np.array([0, 0, D])
PHI = np.arctan2(-lid_tip[1], D - lid_tip[2])                 # forward tip angle of the box
FOOT = np.radians(90) - PHI                                    # flap angle that lays it flat on the floor, pointing back

def frames(t):
    """world transforms (R, p) of body, lid, flap: x_world = R x_local + p"""
    # 0 closed | flap out | lid swings back and down | foot out | box tips | hold | reverse
    s = [(0.8, 0), (1.0, 1), (2.2, 2), (0.8, 3), (1.4, 4), (2.6, 4), (1.4, 3), (0.8, 2), (2.2, 1), (1.0, 0)]
    k = timeline(t, s)
    a_flap = np.pi / 2 * (1 - np.clip(k, 0, 1))                                # 90 (tucked in) -> 0
    a_lid = -np.radians(270) * np.clip(k - 1, 0, 1)                          # up, back, down
    if k > 2: a_flap = FOOT * np.clip(k - 2, 0, 1)                             # 0 -> foot
    tip = PHI * np.clip(k - 3, 0, 1)
    Rb = rx(tip)                                                                # about the front-bottom edge
    pb = front - Rb.apply(front)
    Rl = Rb * rx(a_lid); pl = Rb.apply(HINGE) + pb
    Rf = Rl * rx(a_flap); pf = Rl.apply(FLAP_H) + pl
    return [(Rb, pb), (Rl, pl), (Rf, pf)]

def export(name):
    meshes = [body, lid, flap]
    # put each part's local origin at its centroid (in its own frame)
    cents = [m.vertices.mean(0) for m in meshes]
    sc = trimesh.Scene()
    for k, m in enumerate(meshes):
        g = trimesh.Trimesh(m.vertices - cents[k], m.faces, process=False)
        sc.add_geometry(g, node_name=f'{name}{k}', geom_name=f'{name}{k}')
    N = 110
    anim = [{'n': f'{name}{k}', 'p': [], 'q': []} for k in range(3)]
    for i in range(N):
        fr = frames(i / N)
        for k, (R, p) in enumerate(fr):
            anim[k]['p'].append(np.round(R.apply(cents[k]) + p, 5).tolist())
            anim[k]['q'].append(np.round(R.as_quat(), 5).tolist())
    open(f'{OUT}/{name}.glb', 'wb').write(sc.export(file_type='glb'))
    json.dump({'loop': True, 'dur': DUR, 'color': '#c9a87e', 'colors': {}, 'parts': anim},
              open(f'{OUT}/{name}-anim.json', 'w'), separators=(',', ':'))
    print(name, 'tip angle', round(np.degrees(PHI), 1), 'lid tip', np.round(lid_tip / MM, 1))

export('box')
