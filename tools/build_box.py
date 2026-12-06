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

# final place of the tab's crease: lid against the back wall, the crease just above the outer layer of the bottom
from scipy.optimize import fsolve as _fs
def _end0(a, b):
    Rl = rx(a); Rf = Rl * rx(b); return Rf.apply([0, 0, FP]) + Rl.apply(np.array([0, 0, D + T])) + HINGE
# Three layers: the outer layer and the top layer (the shoes' side) are flat and whole; the middle layer has a pocket
# cut in it, as wide and as long as the tab, open at its back end. The outer layer starts just ahead of where the front
# panel ends, so the panel's end comes up to the middle layer there; the tab, creased flat on the panel's end along its
# whole width (hinge on its lower edge), rises into the pocket's opening and slides forward into the pocket, between the
# outer and the top layer, with no gap left.
_bz = _fs(lambda x: [_end0(np.radians(-270), x[0])[1] - T], [B_STAND])[0]
CF = _end0(np.radians(-270), _bz); ZC = CF[2]                 # crease: the panel's end, at the middle layer's underside
SX0, SX1 = W / 2 - TABW / 2 - 1 * MM, W / 2 + TABW / 2 + 1 * MM   # the pocket: the tab's size and a little
QX0, QX1 = SX0, SX1
BACK = TAB + 1.5 * MM                           # how far behind its final place the tab comes up
ZS1 = ZC + 3 * MM                               # a strip cut out of the outer layer just behind the pocket: the panel's end comes up through it
ZS0 = ZC - BACK - 3 * MM
SZ0, SZ1 = ZC - BACK - 1 * MM, ZC + TAB + 0.6 * MM      # the pocket in the middle layer
Y2, Y3 = T, 2 * T + 0.2 * MM                    # middle layer, top layer
LF = 1 * MM; ZB = SZ0
LY0, LY1 = T, 2 * T + 1 * MM
ZI = D - T - TAB - 3 * MM
body = trimesh.util.concatenate([
    slab(0, W, 0, T, 0, ZS0), slab(0, W, 0, T, ZS1, D),                                                  # outer layer, with the strip cut
    slab(T, W - T, Y2, Y3, T, SZ0), slab(T, SX0, Y2, Y3, SZ0, SZ1), slab(SX1, W - T, Y2, Y3, SZ0, SZ1),  # middle layer,
    slab(T, W - T, Y2, Y3, SZ1, ZI),                                                                     # with the pocket
    slab(T, W - T, Y3, Y3 + T, T, D - T),                                                                # top layer: flat, all the way to the front wall
    slab(0, W, 0, H, 0, T),                  # back
    slab(0, W, 0, LY0, D - T, D), slab(0, W, LY1, LIP, D - T, D),         # front lip, around the front slot
    slab(0, QX0, LY0, LY1, D - T, D), slab(QX1, W, LY0, LY1, D - T, D),
    slab(0, T, 0, H, 0, ZS0), slab(0, T, T, H, ZS0, ZS1), slab(0, T, 0, H, ZS1, D),          # left (notched at the strip)
    slab(W - T, W, 0, H, 0, ZS0), slab(W - T, W, T, H, ZS0, ZS1), slab(W - T, W, 0, H, ZS1, D),   # right
])
YI = Y3
NS = 0; LSS = 1 * MM
ostrip = slab(QX0 + 0.3 * MM, QX1 - 0.3 * MM, 0, T, 0, LSS + 0.5 * MM)
ostrip_b = slab(QX0 + 0.35 * MM, QX1 - 0.35 * MM, 0.05 * MM, T - 0.05 * MM, 0, LSS + 0.5 * MM)
def _curve(z, y):
    sa = np.concatenate([[0], np.cumsum(np.hypot(np.diff(z), np.diff(y)))])
    return lambda s: np.array([0, np.interp(s, sa, y), np.interp(s, sa, z)])
BEND = 9 * MM
def _gf(z): u = np.clip((z - ZB) / BEND, 0, 1); return u * u * (3 - 2 * u)
def flap_curve(L):      # flap underside from its attached back end forward: bends over the first BEND, then flat, lifted L
    z = np.linspace(ZB, ZB + 60 * MM, 6001); return _curve(z, L * _gf(z))
lid = slab(T * 0.3, W - T * 0.3, -T, 0, 0, LT)                       # own frame: hinge = x axis, along +z
LX = 0 * MM          # the last few mm of the panel are tab-wide: only this goes through the slot (behind the lip when closed)
front = slab(T * 0.3, W - T * 0.3, -T, 0, 0, FP)          # own frame: hinge = x axis; full width to its end, the tab folds there
tab = slab(W / 2 - TABW / 2, W / 2 + TABW / 2, -T, 0, 0, TAB)          # own frame: crease at its rear edge; one stiff piece
_ft = np.vstack([front.sample(6000), front.vertices]); PF = _ft[_ft[:, 2] > FP - 30 * MM]     # (for the flap's lift)
PT = np.vstack([tab.sample(3000), tab.vertices])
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
P0 = np.array([0, T - 12 * MM, ZC - BACK]); P1 = np.array([0, T, ZC - BACK]); P2 = CF.copy()
def _path(s):            # up under the flap to the pocket's height, then forward through the slot into the pocket
    return P0 + (P1 - P0) * ease(s / 0.5) if s < 0.5 else P1 + (P2 - P1) * ease((s - 0.5) / 0.5)
_sp = np.linspace(0, 1, 241); _ab = np.zeros((241, 2)); _g = [A_DOWN, _bz]
for i in range(240, -1, -1):
    _g = fsolve(lambda x: (_end(*x) - _path(_sp[i]))[1:], _g, xtol=1e-12); _ab[i] = _g
def path_pose(s):
    a, b = np.interp(s, _sp, _ab[:, 0]), np.interp(s, _sp, _ab[:, 1])
    return a, b, (0.0 - a - b + np.pi) % (2 * np.pi) - np.pi
A_GAP, B_GAP, F_GAP = path_pose(0)
K1 = 2.4
def frames(t):
    # 0 closed | 1 open as a box | hold | 2 lid down the back | 3 front panel folds in, tab in the slot | 4 box tips
    s = [(0.8, 0), (1.4, 1), (1.0, 1), (1.8, 2), (2.4, 3), (1.3, 4), (2.2, 4), (1.3, 3), (2.0, 2), (1.8, 1), (0.6, 1), (1.4, 0)]
    k = timeline(t, s)
    a = OPEN * np.clip(k, 0, 1) + (A_GAP - OPEN) * np.clip(k - 1, 0, 1)    # down the back, but not against it yet
    b = np.pi / 2 * (1 - np.clip(k, 0, 1))
    fold = 0.0
    if 2 < k < K1:                            # the front panel folds in under the bottom, tab straight
        f = ease((k - 2) / (K1 - 2)); b = B_GAP * f; fold = F_GAP * f
    elif k >= K1:
        sp = np.clip((k - K1) / (3 - K1), 0, 1); a, b, fold = path_pose(sp)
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
    wb = ease((k - 2) / (K1 - 2)) if k > 2 else 0.0
    pt = pt + Rt.apply([0, T, 0]) * wb      # in the stand the tab folds on its lower edge
    Rfl = Rf; pfl = Rf.apply(FEAR_HL) + pf
    Rfr = Rf; pfr = Rf.apply(FEAR_HR) + pf
    R0 = rx(a) * rx(b); Rt0 = R0 * rx(np.pi / 2 * (1 - np.clip(k, 0, 1)) + fold); pt0 = R0.apply([0, 0, FP]) + rx(a).apply(FRONT_H) + HINGE + Rt0.apply([0, T, 0]) * wb
    # the flap is lifted just as much as the tab and the panel's end under it need
    L = 0.0
    if k > 2:
        Q = np.vstack([Rt0.apply(PT) + pt0, R0.apply(PF) + rx(a).apply(FRONT_H) + HINGE])
        m = (Q[:, 0] > QX0) & (Q[:, 0] < QX1) & (Q[:, 2] > ZB + 1 * MM) & (Q[:, 2] < SZ0 + 0.1 * MM) & (Q[:, 1] > -1 * MM)
        if m.any(): L = max(0.0, np.max((Q[m, 1] + 0.15 * MM) / np.maximum(_gf(Q[m, 2]), 0.08)))
        L = min(L, YI - T - 0.1 * MM)
    oc = flap_curve(L); segs = []
    for i in range(NS):
        q0, q1 = oc(i * LSS), oc((i + 1) * LSS); d = q1 - q0
        segs.append((Rb * rx(-np.arctan2(d[1], d[2])), Rb.apply(q0) + pb))
    return [(Rb, pb), (Rl, pl), (Rf, pf), (Rel, pel), (Rer, per), (Rfl, pfl), (Rfr, pfr), (Rt, pt)] + segs

def export(name):
    meshes = [body, lid, front, EAR_L, EAR_R, FEAR_L, FEAR_R, tab] + [ostrip if i % 2 == 0 else ostrip_b for i in range(NS)]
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
    print(name, 'tip', round(np.degrees(PHI), 1), 'crease z mm', round(ZC / MM, 1), 'slot', round(SZ0 / MM, 1), round(SZ1 / MM, 1), 'flap', round(ZB/MM,1), 'front fold deg', round(np.degrees(B_STAND), 1))

export('box')
