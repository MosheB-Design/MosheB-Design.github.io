"""A gloved right hand (and the sleeve of the forearm) that presses the lamp's shell, as in the videos of the real lamp:
it comes in from the right, the heel of the palm rests on the front of the shell's top edge, the fingers hang down
over its front side, and the forearm rises up and back from the wrist, clear of the spikes.

One smooth shape, made as a signed distance field (capsules for the bones of the fingers, a rounded slab for the
palm, all blended together) and turned into a mesh with marching cubes. Built in the lamp model's own frame, at the
moment of contact with the shell up; the page moves it down with the shell and away along the forearm.

  python3 tools/build_lamp_hand.py [out_dir]        -> lamp-hand.glb ; prints the 'hands' entry for lamp-anim.json
"""
import sys, json, numpy as np, trimesh
from skimage.measure import marching_cubes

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

def smin(a, b, k):
    h = np.clip(0.5 + 0.5 * (b - a) / k, 0, 1)
    return b * (1 - h) + a * h - k * h * (1 - h)

def sd_shell(P, dy=0.0):
    r = np.hypot(P[:, 0] - C[0], P[:, 2] - C[1]); ym = (TOP + BOT) / 2 - dy; h = (TOP - BOT) / 2
    d = np.stack([r - (RS - RHO), np.abs(P[:, 1] - ym) - (h - RHO)], 1)
    return np.minimum(d.max(1), 0) + np.linalg.norm(np.maximum(d, 0), axis=1) - RHO

# ---------- the hand, in its own frame: A toward the fingers, N out of the palm, T toward the thumb ----------
def rot(v, axis, ang):
    axis = unit(axis); return v * np.cos(ang) + np.cross(axis, v) * np.sin(ang) + axis * (axis @ v) * (1 - np.cos(ang))

FLEX = float(__import__('os').environ.get('FLEX', 0.6))

def hand_parts():
    A, N, T = np.array([1., 0, 0]), np.array([0, 0, 1.]), np.array([0, 1., 0])      # local axes (T = N x A)
    caps = []
    # fingers: knuckle (along A, across T), bone lengths, flexion at each joint (toward the palm), spread, radius scale
    F = [  # name,   A at knuckle, T,     lengths,                  flex (deg),     spread, radius
        ('index',  0.091,  0.026, (0.044, 0.026, 0.021), (28, 48, 22),   4, 0.97),
        ('middle', 0.095,  0.008, (0.048, 0.030, 0.022), (32, 52, 24),   0, 1.00),
        ('ring',   0.090, -0.010, (0.045, 0.028, 0.021), (36, 54, 24),  -4, 0.95),
        ('pinky',  0.081, -0.027, (0.035, 0.021, 0.018), (40, 56, 26), -10, 0.84),
    ]
    tips = []
    for name, ka, kt, Ls, fl, sp, rs in F:
        p = A * ka + T * kt; d = rot(A, N, np.radians(sp))
        rads = np.array([0.0102, 0.0094, 0.0086, 0.0074]) * rs
        ang = 0
        for i, (L, f) in enumerate(zip(Ls, fl)):
            ang += np.radians(f) * FLEX; di = rot(d, np.cross(d, N), ang)       # curl toward the palm side (+N)
            q = p + di * L; caps.append((p, q, rads[i], rads[i + 1])); p = q
        tips.append(p)
    # thumb: from the base of the palm, across and toward the palm, its last joints bent
    t0 = A * 0.018 + T * 0.026 + N * 0.004
    tn = float(__import__('os').environ.get('THN', 0.4))     # how far the thumb comes round in front of the palm
    t1 = t0 + unit(A * 0.55 + T * 0.62 + N * 0.5 * tn) * 0.046
    t2 = t1 + unit(A * 0.78 + T * 0.18 + N * 0.6 * tn) * 0.033
    t3 = t2 + unit(A * 0.55 + T * 0.02 + N * 0.83 * tn) * 0.027
    caps += [(t0, t1, 0.0145, 0.0118), (t1, t2, 0.0112, 0.0098), (t2, t3, 0.0096, 0.0078)]
    caps += [(A * 0.02 + T * 0.02 + N * 0.006, A * 0.058 + T * 0.03 + N * 0.006, 0.013, 0.011)]   # ball of the thumb
    caps += [(A * 0.015 - T * 0.022 + N * 0.004, A * 0.07 - T * 0.026 + N * 0.003, 0.011, 0.009)]  # heel on the little-finger side
    palm = (A * 0.052 + N * 0.0, np.stack([A, T, N], 1), (0.050, 0.039, 0.0135), 0.011)
    return caps, palm, tips, (A, N, T)

def hand_sdf(P, M, o):
    """P in the lamp frame; M: 3x3 with columns = A, T, N of the hand in the lamp frame; o: hand origin (the wrist)"""
    L = (P - o) @ M                                  # to the hand's frame (x = A, y = T, z = N)
    caps, (pc, pR, ph, pr), _, _ = HAND
    d = sd_rbox(L, pc, pR, ph, pr)
    for k in range(0, len(caps) - 5, 3):          # each finger (three bones) as one piece, then blended into the palm
        f = np.minimum.reduce([sd_capsule(L, *caps[k + j]) for j in range(3)])
        d = smin(d, f, 0.011)
    th = np.minimum.reduce([sd_capsule(L, *caps[-5 + j]) for j in range(3)])
    d = smin(d, th, 0.012)
    for c in caps[-2:]: d = smin(d, sd_capsule(L, *c), 0.012)
    d = smin(d, sd_capsule(L, np.array([0.004, 0, 0.0]), np.array([-0.05, 0, 0.0]) @ np.eye(3), 0.027, 0.029), 0.012)   # wrist, glove cuff
    return d

HAND = hand_parts()

# ---------- pose in the lamp frame ----------
import os
_e = lambda k, d: float(os.environ.get(k, d))
PHI = np.radians(_e('PHI', 65))               # where round the shell the hand grips: front, to the right
ER = np.array([np.sin(PHI), 0, np.cos(PHI)]); ET = np.array([np.cos(PHI), 0, -np.sin(PHI)]); Y = np.array([0, 1., 0])
# as in the videos: the right hand comes from the front-right, the palm on the rounded top edge, the fingers
# pointing down and to the left across the front, wrapping round the shell; the forearm rises up, right and back
A = unit(ER * _e('AR', 0.2) - Y * _e('AY', 0.5) - ET * _e('AT', 0.85))
N0 = unit(-ER * 0.7 - Y * _e('NY', 0.4)); N = unit(N0 - (N0 @ A) * A); N = rot(N, A, np.radians(_e('ROLL', 0)))
T = np.cross(A, N)                         # right hand (thumb side = A x N)
M = np.stack([A, T, N], 1)
FA = unit(Y * _e('FA_Y', 0.7) + ET * _e('FA_T', 0.7) + ER * _e('FA_R', 0.3))
# first guess for the wrist: the knuckles just over the rounded edge, the hand a little off the shell (along -N)
# first guess: the middle of the palm over the rounded edge, a little off it; then slide it along the palm normal
E = np.array([C[0], TOP, C[1]]) + ER * _e('ER_', 0.090) + Y * _e('EY', 0.006)
W0 = E - A * 0.06 - N * 0.04
SL = N

def place():
    """wrist position so that the heel of the palm sits on the top edge and the glove just touches the shell"""
    o = W0.copy()
    pts = sample_surface(o)
    for _ in range(60):                           # slide along the palm normal until it touches
        dmin = sd_shell(pts).min()
        if abs(dmin - 0.0006) < 2e-5: break
        o = o + SL * (dmin - 0.0006); pts = pts + SL * (dmin - 0.0006)
    return o

def grid_mesh(f, lo, hi, h=0.0012):
    xs = [np.arange(lo[i], hi[i], h) for i in range(3)]
    G = np.stack(np.meshgrid(*xs, indexing='ij'), -1).reshape(-1, 3)
    D = np.concatenate([f(G[i:i + 400000]) for i in range(0, len(G), 400000)]).reshape([len(x) for x in xs])
    v, fc, _, _ = marching_cubes(D, 0.0, spacing=(h, h, h))
    m = trimesh.Trimesh(v + lo, fc[:, ::-1], process=True)
    return m

def sample_surface(o):
    lo, hi = o - 0.17, o + 0.17
    m = grid_mesh(lambda P: hand_sdf(P, M, o), lo, hi, 0.003)
    return m.vertices

O = place()

def sleeve_sdf(P):
    a = O + FA * 0.07; b = O + FA * 0.40
    return sd_capsule(P, a, b, 0.0395, 0.045)

def glove_sdf(P):
    d = hand_sdf(P, M, O)
    # the cuff follows the forearm, not the hand: blend in a short tube along it
    d = smin(d, sd_capsule(P, O, O + FA * 0.075, 0.0275, 0.0365), 0.012)
    return d

if __name__ == '__main__':
    lo, hi = O - 0.16, O + 0.16
    glove = grid_mesh(glove_sdf, lo, hi, 0.0011)
    slo, shi = np.minimum(O + FA * 0.04, O + FA * 0.4) - 0.05, np.maximum(O + FA * 0.04, O + FA * 0.4) + 0.05
    sleeve = grid_mesh(sleeve_sdf, slo, shi, 0.0025)
    for m in (glove, sleeve):
        trimesh.smoothing.filter_taubin(m, lamb=0.5, nu=-0.53, iterations=30)
    glove = glove.simplify_quadric_decimation(face_count=9000) if hasattr(glove, 'simplify_quadric_decimation') else glove
    sleeve = sleeve.simplify_quadric_decimation(face_count=1500) if hasattr(sleeve, 'simplify_quadric_decimation') else sleeve
    # checks: touching the shell, not in it; clear of the spikes when pressed all the way down
    gv = glove.vertices
    r = np.hypot(gv[:, 0] - C[0], gv[:, 2] - C[1])
    pen = -sd_shell(gv).min()
    spike = ((r < 0.072) & (gv[:, 1] - TRAVEL < 0.118)).sum()
    print('glove', len(glove.faces), 'faces; sleeve', len(sleeve.faces), '; into the shell (mm)', round(pen * 1000, 2),
          '; points over the spikes too low when pressed', spike)
    sc = trimesh.Scene()
    sc.add_geometry(glove, node_name='glove', geom_name='glove')
    sc.add_geometry(sleeve, node_name='sleeve', geom_name='sleeve')
    open(f'{OUT}/lamp-hand.glb', 'wb').write(sc.export(file_type='glb'))
    print(json.dumps({'src': 'lamp-hand.glb', 'part': 'lamp2', 'away': np.round(FA, 4).tolist()}))
