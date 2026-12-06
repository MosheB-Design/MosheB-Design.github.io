"""Two gloved hands (and the sleeves of the forearms) that press the lamp's shell, as in the drawings on the page:
the person stands behind the lamp, facing the viewer; the hands hold the shell's left and right sides, thumbs over
the top edge, fingers down the sides, and the forearms rise up behind it, so the lamp stays in view.

The right hand is the rigged WebXR "generic-hand" (tools/third_party, MIT); tools/hand_pose.py bends its fingers and bakes
the pose; the left hand is its mirror image. Built in the lamp model's own frame, at the moment of contact with the shell up; the page moves it down
with the shell and away along the forearm.

  python3 tools/build_lamp_hand.py [out_dir]        -> lamp-hand.glb ; prints the 'hands' entry for lamp-anim.json
"""
import sys, json, numpy as np, trimesh
from skimage.measure import marching_cubes
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import hand_pose

OUT = sys.argv[1] if len(sys.argv) > 1 else 'models'
C = np.array([0.0967, 0.0966])           # lamp axis (x, z)
TOP, BOT, RS, RHO = 0.1161, 0.053, 0.0969, 0.012     # shell: top, bottom, radius, rounding of its top edge
TRAVEL = 0.034

def unit(v): v = np.asarray(v, float); return v / np.linalg.norm(v)

# ---------- signed distance helpers (vectorised over points P: (n, 3)) ----------
def sd_capsule(P, a, b, ra, rb):
    """round cone from a (radius ra) to b (radius rb)"""
    ab = b - a; L = np.linalg.norm(ab); d = ab / L
    t = np.clip((P - a) @ d / L, 0, 1)
    q = a + np.outer(t, ab)
    return np.linalg.norm(P - q, axis=1) - (ra + (rb - ra) * t)

def sd_rbox(P, c, R, half, rr):
    """rounded box: centre c, rotation R (columns = its axes), half sizes, rounding"""
    q = np.abs((P - c) @ R) - (np.asarray(half) - rr)
    return np.linalg.norm(np.maximum(q, 0), axis=1) + np.minimum(q.max(1), 0) - rr

def sd_shell(P, dy=0.0):
    r = np.hypot(P[:, 0] - C[0], P[:, 2] - C[1]); ym = (TOP + BOT) / 2 - dy; h = (TOP - BOT) / 2
    d = np.stack([r - (RS - RHO), np.abs(P[:, 1] - ym) - (h - RHO)], 1)
    return np.minimum(d.max(1), 0) + np.linalg.norm(np.maximum(d, 0), axis=1) - RHO

# ---------- the posed hand, in its own frame: a toward the fingers, t toward the thumb, n out of the palm ----------
_e = lambda k, d: float(os.environ.get(k, d))
def _fl(k, d): return [float(x) for x in os.environ.get(k, d).split(',')]
K1, K2 = _e('K1', 0), _e('K2', 10)            # bend of the fingers at the knuckles and the middle joints
FLEX = {'index': [K1, K2, K2 * .4], 'middle': [K1, K2, K2 * .4], 'ring': [K1 + 3, K2 + 2, K2 * .45],
        'pinky': [K1 + 6, K2 + 4, K2 * .5], 'thumb': [0, 0, 0], 'thumb_out': _e('THUMB_OUT', -41.7),
        'index_spread': 2, 'pinky_spread': -4}
_v, FACES, _P = hand_pose.pose(FLEX)
_w = _P[0]
HV = np.stack([-(_v[:, 1] - _w[1]), -(_v[:, 2] - _w[2]), -(_v[:, 0] - _w[0])], 1)      # (a, t, n), wrist at 0
HJ = np.stack([-(_P[:, 1] - _w[1]), -(_P[:, 2] - _w[2]), -(_P[:, 0] - _w[0])], 1)

# ---------- pose in the lamp frame ----------
# as in the drawings on the page: the person stands behind the lamp, facing the viewer; both hands come over the top
# from behind, palms on the left and right of the top edge, fingers toward the viewer and down over the front edge,
# thumbs toward each other. The forearms stay behind the lamp, so nothing hides it.
Y = np.array([0, 1., 0])
F = unit([0.4, 0, 1.0])                        # toward the viewer (the page's data-view, level)
RT = np.cross(Y, F)                            # the viewer's right
PHI = np.radians(_e('PHI', 97.75))                # how far round from the front each hand presses
ER = unit(F * np.cos(PHI) - RT * np.sin(PHI))  # the right hand: on the viewer's left
A = unit(F * _e('AF', 0.475) + ER * _e('AR', 0.068) - Y * _e('AY', 0.612))
N0 = unit(-Y + ER * _e('NR', -1.14)); N = unit(N0 - (N0 @ A) * A)
T = np.cross(A, N)                             # right hand (thumb side = A x N): toward the middle
M = np.stack([A, T, N], 1)
FA = unit(-A + Y * _e('FA_UP', 0.5))           # the forearm: back from the wrist and up, behind the lamp
# the knuckles go on the rounded edge, the palm rises from them over the top (clear of the spikes, which come up
# through the top as it goes down), the fingers bend down over the front
E = np.array([C[0], TOP, C[1]]) + ER * _e('ER_', 0.090) + Y * _e('EY', 0.004)
PALM = HJ[[5, 10, 15, 20, 0]].mean(0)
KN = HJ[[6, 11, 16, 21]].mean(0)
W0 = E - M @ KN - N * 0.06

def world(o, L=HV): return o + L @ M.T

def place():
    """slide the hand down along its palm normal until the glove just touches the shell (0.6 mm off it)"""
    o = W0.copy()
    for _ in range(80):
        dmin = sd_shell(world(o)).min()
        if abs(dmin - 0.0006) < 2e-5: break
        o = o + N * (dmin - 0.0006)
    return o

O = place()
S0 = O - M @ np.array([0.012, 0, 0])           # where the sleeve starts: over the stub of the forearm on the hand

def sleeve_sdf(P):
    return sd_capsule(P, S0, S0 + FA * 0.30, _e('SR0', 0.036), 0.044)

def mirror(P):
    """the left hand: the right one mirrored in the upright plane through the lamp's axis, facing the viewer"""
    c = np.array([C[0], 0, C[1]]); return P - 2 * np.outer((P - c) @ RT, RT)

def grid_mesh(f, lo, hi, h=0.0012):
    xs = [np.arange(lo[i], hi[i], h) for i in range(3)]
    G = np.stack(np.meshgrid(*xs, indexing='ij'), -1).reshape(-1, 3)
    D = np.concatenate([f(G[i:i + 400000]) for i in range(0, len(G), 400000)]).reshape([len(x) for x in xs])
    v, fc, _, _ = marching_cubes(D, 0.0, spacing=(h, h, h))
    return trimesh.Trimesh(v + lo, fc[:, ::-1], process=True)

def report(gv):
    r = np.hypot(gv[:, 0] - C[0], gv[:, 2] - C[1])
    return dict(pen_mm=round(-sd_shell(gv).min() * 1000, 2), spike=int(((r < 0.072) & (gv[:, 1] - TRAVEL < 0.118)).sum()),
                minY_mm=round((gv[:, 1].min() - TOP) * 1000), floor_pressed_mm=round((gv[:, 1].min() - TRAVEL) * 1000))

if __name__ == '__main__':
    glove = trimesh.Trimesh(world(O), FACES, process=True)
    if glove.volume < 0: glove.invert()
    a, b = S0, S0 + FA * 0.30
    sleeve = grid_mesh(sleeve_sdf, np.minimum(a, b) - 0.05, np.maximum(a, b) + 0.05, 0.0025)
    trimesh.smoothing.filter_taubin(sleeve, lamb=0.5, nu=-0.53, iterations=20)
    sleeve = sleeve.simplify_quadric_decimation(face_count=1200)
    print('hand', report(glove.vertices))
    sc = trimesh.Scene()
    for side, mesh in (('r', glove), ('r', sleeve)):
        name = ('glove_' if mesh is glove else 'sleeve_') + side
        sc.add_geometry(mesh, node_name=name, geom_name=name)
        m = trimesh.Trimesh(mirror(mesh.vertices), mesh.faces[:, ::-1], process=False)
        name = name[:-1] + 'l'; sc.add_geometry(m, node_name=name, geom_name=name)
    open(f'{OUT}/lamp-hand.glb', 'wb').write(sc.export(file_type='glb'))
    print(json.dumps({'src': 'lamp-hand.glb', 'part': 'lamp2', 'away': {'r': np.round(FA, 4).tolist(), 'l': np.round(mirror(FA[None] + np.array([C[0], 0, C[1]]))[0] - np.array([C[0], 0, C[1]]), 4).tolist()}}))
