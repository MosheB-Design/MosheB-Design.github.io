"""Shoe box -> shoe stand: GLB + looping keyframes for loop-viewer.js (units: metres; Y up, Z toward the front).

Box 190 x 185 x 100 mm (W x D x H), corrugated board 3 mm. The body has a back wall, full-height side walls and only a
low lip at the front. The lid is hinged at the top of the back wall and is two panels: the top, and the front panel
that closes the whole front, down to the bottom over the low lip; its narrow locking tab goes into a slot in the fold
between the bottom and the lip.
Opening as packaging: the top and the front open up together.
Stand mode: the lid swings back over the hinge and down along the outside of the back wall; the front panel folds
forward, under the box, and its tab goes into the slot in the bottom, which makes a rigid triangular leg. The box
tips forward on its front-bottom edge and rests on the leg: an inclined shelf, opening up and to the front.
"""
import sys, json, numpy as np, trimesh
from scipy.spatial.transform import Rotation as Rot

OUT = sys.argv[1] if len(sys.argv) > 1 else '.'
MM = 0.001
W, D, H, T = 190 * MM, 185 * MM, 100 * MM, 3 * MM
LIP = 20 * MM                    # front lip of the body
FP = H                           # lid front panel: reaches all the way down
TAB, TABW = 15 * MM, 60 * MM     # locking tab
DUR = 15500

def slab(x0, x1, y0, y1, z0, z1):
    b = trimesh.creation.box(extents=[x1 - x0, y1 - y0, z1 - z0])
    b.apply_translation([(x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2])
    return b

def rx(a): return Rot.from_rotvec([a, 0, 0])

# hinge at the outer back-top edge; front-panel hinge at the outer front edge of the top panel
HINGE = np.array([0, H + T, 0])
LT = D + T                                   # top panel length (covers the front panel's thickness)
# stand geometry (box frame, z/y): lid hanging straight down outside the back wall, its fold line E at y = H - D
E = np.array([0.0, H - D])
L2 = FP                                      # front panel reaches from E to the slot; the tab goes through it
SLOT_Z = np.sqrt(L2 ** 2 - E[1] ** 2)        # slot position on the bottom, from the back
# front panel angle relative to the lid so that it points from E to the slot: direction (z, y) = (SLOT_Z, -E[1]) / L2
c = np.arctan2(-(-E[1]) / L2, SLOT_Z / L2)   # rx(c) maps +z to (0, -sin c, cos c)
B_STAND = c + np.radians(270)
B_STAND = (B_STAND + np.pi) % (2 * np.pi) - np.pi
PHI = np.arctan2(-E[1], D)                    # forward tip that puts the fold line E on the floor

# real slots cut through the board (not painted on): one in the bottom for the stand, one at the base of the front lip
SX0, SX1 = W / 2 - TABW / 2 - 2 * MM, W / 2 + TABW / 2 + 2 * MM
SZ0, SZ1 = SLOT_Z - 0.3 * MM, SLOT_Z + 6.3 * MM   # a plain slot, cut for the tab going in in line with the panel (58 deg)
LY0, LY1 = T, 2 * T + 1 * MM
PG = 0.6 * MM                                   # the pocket is the tab's thickness plus a little
PX0, PX1 = SX0, SX1
PZ0, PZ1 = SZ0 - 1 * MM, SLOT_Z + 19 * MM                 # the closed tab enters the lip just above the bottom
body = trimesh.util.concatenate([
    slab(0, W, 0, T, 0, SZ0), slab(0, W, 0, T, SZ1, D),                   # bottom, around the slot
    slab(0, SX0, 0, T, SZ0, SZ1), slab(SX1, W, 0, T, SZ0, SZ1),
    # inner layer of the bottom (the slot is only in the outer one); over the slot and ahead of it, a pocket between the
    # two layers takes the tab, so nothing comes through to the shoes' side
    slab(T, W - T, T, 2 * T, T, PZ0), slab(T, W - T, T, 2 * T, PZ1, D - T - TAB - 3 * MM),
    slab(T, PX0, T, 2 * T, PZ0, PZ1), slab(PX1, W - T, T, 2 * T, PZ0, PZ1),
    slab(PX0, PX1, 2 * T + PG, 3 * T + PG, PZ0, PZ1),                     # the pocket's roof: the inner layer, pushed up a little
    slab(PX0 - 1 * MM, PX0, T, 3 * T + PG, PZ0, PZ1), slab(PX1, PX1 + 1 * MM, T, 3 * T + PG, PZ0, PZ1),
    slab(PX0, PX1, T, 3 * T + PG, PZ0 - 1 * MM, PZ0), slab(PX0, PX1, T, 3 * T + PG, PZ1, PZ1 + 1 * MM),
    slab(0, W, 0, H, 0, T),                  # back
    slab(0, W, 0, LY0, D - T, D), slab(0, W, LY1, LIP, D - T, D),         # front lip, around the front slot
    slab(0, SX0, LY0, LY1, D - T, D), slab(SX1, W, LY0, LY1, D - T, D),
    slab(0, T, 0, H, 0, D),                  # left
    slab(W - T, W, 0, H, 0, D),              # right
])
lid = slab(T * 0.3, W - T * 0.3, -T, 0, 0, LT)                       # own frame: hinge = x axis, along +z
front = slab(T * 0.3, W - T * 0.3, -T, 0, 0, FP)                      # own frame: hinge = x axis, along +z
# the tab is board, not a rigid plate: it is made of short strips that bend one after another, so that it can curve
NSEG = 10; LSEG = TAB / NSEG
tab = slab(W / 2 - TABW / 2, W / 2 + TABW / 2, -T, 0, 0, LSEG + 0.8 * MM)          # own frame: hinge at its rear edge;
tab_b = slab(W / 2 - TABW / 2 + 0.05 * MM, W / 2 + TABW / 2 - 0.05 * MM, -T + 0.05 * MM, -0.05 * MM, 0, LSEG + 0.8 * MM)
# each strip runs a little into the next (no gaps where the tab bends); every other one is a hair thinner, so the
# overlapping faces do not flicker
# in the end the whole tab lies flat again on the inside of the bottom; it curves up through the slot to get there
# (angle of each strip: 0 = flat, pointing forward; -x = rising)
FRONT_H = np.array([0, 0, LT])               # front-panel hinge in the lid frame

# side ears of the lid: trapezoid flaps hinged on the long edges of the top panel; closed they fold down inside the
# side walls, which seals the sides of the box. Own frame: hinge = z axis at the lid's inner face, ear along -y.
def ear_mesh(x0, length, depth, inset, taper):
    """trapezoid ear, T thick, hinged on the z axis at y = 0, hanging along -y; x0 = side of the hinge it sits on"""
    pts = []
    for x in (x0, x0 + T):
        pts += [[x, 0, inset], [x, 0, length - inset], [x, -depth, length - inset - taper], [x, -depth, inset + taper]]
    return trimesh.Trimesh(np.array(pts)).convex_hull
# top panel ears ~20 mm, front panel ears ~12 mm (as on the real box)
EAR_L, EAR_R = ear_mesh(0.0, LT - T, 20 * MM, 8 * MM, 14 * MM), ear_mesh(-T, LT - T, 20 * MM, 8 * MM, 14 * MM)
FEAR_L, FEAR_R = ear_mesh(0.0, FP - LIP, 12 * MM, 5 * MM, 8 * MM), ear_mesh(-T, FP - LIP, 12 * MM, 5 * MM, 8 * MM)   # above the lip
EAR_HL = np.array([T, -T, 0])                         # hinge lines in the lid frame (inner face, just inside the walls)
EAR_HR = np.array([W - T, -T, 0])
FEAR_HL, FEAR_HR = np.array([T, -T, 0]), np.array([W - T, -T, 0])     # same, in the front-panel frame

def ease(x): x = np.clip(x, 0, 1); return x * x * (3 - 2 * x)
def timeline(t, segs):
    Ttot = sum(d for d, _ in segs); x = t * Ttot; prev = segs[-1][1]
    for d, v in segs:
        if x <= d: return prev + (v - prev) * ease(x / d) if d else v
        x -= d; prev = v
    return segs[-1][1]

OPEN = np.radians(-115)
A_DOWN = np.radians(-270)
from scipy.optimize import fsolve
def _end(a, b):
    Rl = rx(a); Rf = Rl * rx(b); return Rf.apply([0, 0, FP]) + Rl.apply(FRONT_H) + HINGE
_S = _end(A_DOWN, B_STAND)                    # the front panel's end, at the slot
# the tab is creased flat, parallel to the bottom, and pressed against the outside of the bottom; it slides forward until
# its tip is at the slot, opens back out in line with the panel while its tip stays at the slot, and is pushed in along its
# own axis. The lid hangs a little off the back wall all along and comes against it only as the tab goes home.
# path: crease position and the tab's own angle (a + b + fold; 0 = flat pointing forward, -PHI_S = in line with the slot)
PHI_S = np.arctan2(-E[1], SLOT_Z)              # the panel's (and the slot's) angle to the bottom in the stand
DIR = np.array([0, np.sin(PHI_S), np.cos(PHI_S)])
SL = 8 * MM
# the tab's upper face follows a rail: flat under the bottom, curving up through the slot, flat in the pocket
Z0 = _S[2]; DC = 5.5 * MM; HP = 2 * T + 0.25 * MM
def _rail_y(z): x = np.clip((z - Z0) / DC, 0, 1); return HP * x * x * (3 - 2 * x)
_rz = np.linspace(Z0 - 60 * MM, Z0 + 40 * MM, 4001); _ry = _rail_y(_rz)
_rs = np.concatenate([[0], np.cumsum(np.hypot(np.diff(_rz), np.diff(_ry)))]); _rs -= np.interp(Z0, _rz, _rs)
def rail(s): return np.array([0, np.interp(s, _rs, _ry), np.interp(s, _rs, _rz)])     # point at arclength s (0 = curve start)
SL = TAB + 3 * MM
def _path(s):
    """crease position along the way: coming up under the bottom | pressed flat against it and pushed forward along the rail"""
    if s < 0.15:
        f = s / 0.15; return np.array([0, -10 * MM * (1 - f), Z0 - SL]), 0.0
    return rail(-SL * (1 - (s - 0.15) / 0.85)), 0.0
def crease_s(s): return -SL * (1 - np.clip((s - 0.15) / 0.85, 0, 1))
_sp = np.linspace(0, 1, 121); _ab = np.zeros((121, 2)); _g = [A_DOWN, B_STAND]
for i in range(120, -1, -1):
    _g = fsolve(lambda x: (_end(*x) - _path(_sp[i])[0])[1:], _g, xtol=1e-12); _ab[i] = _g
def path_pose(s):
    a, b = np.interp(s, _sp, _ab[:, 0]), np.interp(s, _sp, _ab[:, 1])
    th = np.interp(s, _sp, [_path(x)[1] for x in _sp])
    return a, b, (th - a - b + np.pi) % (2 * np.pi) - np.pi
A_GAP, B_GAP, F_GAP = path_pose(0)
K1 = 2.4
def frames(t):
    # 0 closed | 1 open as a box | hold | 2 lid down the back | 3 front panel folds in, tab in the slot | 4 box tips
    s = [(0.8, 0), (1.4, 1), (1.0, 1), (1.8, 2), (2.4, 3), (1.3, 4), (2.2, 4), (1.3, 3), (2.0, 2), (1.8, 1), (0.6, 1), (1.4, 0)]
    k = timeline(t, s)
    a = OPEN * np.clip(k, 0, 1) + (A_GAP - OPEN) * np.clip(k - 1, 0, 1)    # down the back, but not against it yet
    b = np.pi / 2 * (1 - np.clip(k, 0, 1))
    fold = 0.0; onrail = k >= 3; sc = 0.0
    if 2 < k < K1:                            # the front panel folds in under the slot while the tab is creased square
        f = ease((k - 2) / (K1 - 2)); b = B_GAP * f; fold = F_GAP * f
    elif k >= K1:                             # pushed straight up into the slot; the lid closes onto the back
        sp = np.clip((k - K1) / (3 - K1), 0, 1); a, b, fold = path_pose(sp); onrail = sp >= 0.15; sc = crease_s(sp)
    tip = PHI * np.clip(k - 3, 0, 1)
    front_pt = np.array([0, 0, D])
    Rb = rx(tip); pb = front_pt - Rb.apply(front_pt)
    Rl = Rb * rx(a); pl = Rb.apply(HINGE) + pb
    Rf = Rl * rx(b); pf = Rl.apply(FRONT_H) + pl
    # ears stay folded at 90 deg to the top panel, as creased: inside the side walls when closed, along the sides of
    # the open lid, and pointing away from the box on the leg, which turns the hanging lid into a stiff channel
    Rel = Rl; pel = Rl.apply(EAR_HL) + pl
    Rer = Rl; per = Rl.apply(EAR_HR) + pl
    Rt = Rf * rx(np.pi / 2 * (1 - np.clip(k, 0, 1)) + fold); pt = Rf.apply([0, 0, FP]) + pf      # into the front slot / straight
    Rfl = Rf; pfl = Rf.apply(FEAR_HL) + pf
    Rfr = Rf; pfr = Rf.apply(FEAR_HR) + pf
    segs = []; p = pt
    for i in range(NSEG):                     # each strip: straight on from the crease, or, on the rail, from point to point
        if onrail:
            q0, q1 = rail(sc + i * LSEG), rail(sc + (i + 1) * LSEG); d = q1 - q0
            Ri = Rb * rx(-np.arctan2(d[1], d[2])); segs.append((Ri, Rb.apply(q0) + pb))
        else:
            segs.append((Rt, p)); p = Rt.apply([0, 0, LSEG]) + p
    return [(Rb, pb), (Rl, pl), (Rf, pf), (Rel, pel), (Rer, per), (Rfl, pfl), (Rfr, pfr)] + segs

def export(name):
    meshes = [body, lid, front, EAR_L, EAR_R, FEAR_L, FEAR_R] + [tab if i % 2 == 0 else tab_b for i in range(NSEG)]
    cents = [m.vertices.mean(0) for m in meshes]
    sc = trimesh.Scene()
    for k, m in enumerate(meshes):
        sc.add_geometry(trimesh.Trimesh(m.vertices - cents[k], m.faces, process=False), node_name=f'{name}{k}', geom_name=f'{name}{k}')
    N = 130
    anim = [{'n': f'{name}{k}', 'p': [], 'q': []} for k in range(len(meshes))]
    for i in range(N):
        for k, (R, p) in enumerate(frames(i / N)):
            anim[k]['p'].append(np.round(R.apply(cents[k]) + p, 5).tolist())
            anim[k]['q'].append(np.round(R.as_quat(), 5).tolist())
    open(f'{OUT}/{name}.glb', 'wb').write(sc.export(file_type='glb'))
    json.dump({'loop': True, 'dur': DUR, 'color': '#c9a87e', 'colors': {}, 'parts': anim},
              open(f'{OUT}/{name}-anim.json', 'w'), separators=(',', ':'))
    print(name, 'tip', round(np.degrees(PHI), 1), 'slot from back mm', round(SLOT_Z / MM, 1), 'front fold deg', round(np.degrees(B_STAND), 1))

export('box')
