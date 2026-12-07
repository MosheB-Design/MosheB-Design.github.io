"""Build GLB + looping keyframes for the bike, brush and USB case (units: metres; Y up)."""
import sys, json, glob, numpy as np, trimesh
from scipy.spatial.transform import Rotation as Rot, Slerp
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from stlsplit import load, split_closed
# the source STL files are in the private repository portfolio-sources (next to this site's checkout, or SOURCES=<dir>)
SOURCES = os.environ.get('SOURCES', os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'portfolio-sources'))
STL = {'a60a6e87': 'bike/bike.stl', '07a1f3bf': 'brush/brush.stl', '8d0d2f95': 'usb/usb.stl'}
OUT = sys.argv[1] if len(sys.argv) > 1 else '.'

def cluster(tri, cell):
    """Vertex-clustering decimation: merge vertices that fall in the same grid cell."""
    v = tri.reshape(-1, 3); key = np.floor(v / cell).astype(np.int64)
    _, inv = np.unique(key, axis=0, return_inverse=True); inv = inv.ravel()
    sums = np.zeros((inv.max() + 1, 3)); np.add.at(sums, inv, v); cnt = np.bincount(inv)[:, None]
    nv = sums / cnt; F = inv.reshape(-1, 3)
    F = F[(F[:, 0] != F[:, 1]) & (F[:, 1] != F[:, 2]) & (F[:, 0] != F[:, 2])]
    return nv, F

def parts_of(fid, decimate=None):
    V = load(os.path.join(SOURCES, STL[fid])); P = split_closed(V)
    out = []
    for k, (s, e) in enumerate(P):
        tri = V[s:e] * 0.001
        if decimate and (e - s) > decimate[0]:
            v, F = cluster(tri, decimate[1])
        else:
            m = trimesh.Trimesh(tri.reshape(-1, 3), np.arange((e - s) * 3).reshape(-1, 3), process=True); v, F = m.vertices, m.faces
        out.append([v, F, e - s])
    return out

def ease(x): x = np.clip(x, 0, 1); return x * x * (3 - 2 * x)

def export(name, parts, poses, color, colors=None):
    """parts: list of (verts, faces) in their assembled position; poses(t)-> list of (pos, quat xyzw) per part, t in [0,1) loop."""
    sc = trimesh.Scene()
    # each part's local origin = its centroid, so rotations are about sensible points
    cents = []; meshes = []          # (mesh name, part index)
    colors = dict(colors or {})
    for k, p in enumerate(parts):
        v, F = p[0], p[1]
        c = v.mean(0); cents.append(c)
        subs = SUBS.get((name, k), [])           # [(face mask, colour)]
        rest = np.ones(len(F), bool)
        for j, (mask, col) in enumerate(subs):
            if mask.any():
                sc.add_geometry(trimesh.Trimesh(v - c, F[mask], process=False), node_name=f'{name}{k}s{j}', geom_name=f'{name}{k}s{j}')
                meshes.append((f'{name}{k}s{j}', k)); colors[f'{name}{k}s{j}'] = col
            rest &= ~mask
        sc.add_geometry(trimesh.Trimesh(v - c, F[rest], process=False), node_name=f'{name}{k}', geom_name=f'{name}{k}')
        meshes.append((f'{name}{k}', k))
    N = 90
    frames = [poses(i / N, cents) for i in range(N)]
    anim = [{'n': mn, 'p': [np.round(fr[k][0], 5).tolist() for fr in frames], 'q': [np.round(fr[k][1], 5).tolist() for fr in frames]} for mn, k in meshes]
    open(f'{OUT}/{name}.glb', 'wb').write(sc.export(file_type='glb'))
    json.dump({'loop': True, 'dur': DUR[name], 'color': color, 'colors': colors or {}, 'parts': anim}, open(f'{OUT}/{name}-anim.json', 'w'), separators=(',', ':'))
    print(name, len(parts), 'parts', len(meshes), 'meshes', sum(len(p[1]) for p in parts), 'tris')

I = [0, 0, 0, 1]
SUBS = {}
# timeline helper: list of (duration, value) where value 0..1 is the "progress" of the movement; linear blend with smoothstep
def timeline(t, segs):
    T = sum(d for d, _ in segs); x = t * T; prev = segs[-1][1]
    for d, v in segs:
        if x <= d: return prev + (v - prev) * ease(x / d) if d else v
        x -= d; prev = v
    return segs[-1][1]
DUR = {'bike': 7000, 'brush': 6000, 'usb': 9000}

# ---------- balance bike: assembled -> exploded sideways (layers fan out, wheels out) -> assembled
bike = parts_of('a60a6e87')
allv = np.vstack([p[0] for p in bike]); zc = (allv[:, 2].min() + allv[:, 2].max()) / 2
# connector bolts: a barrel nut (flat head + threaded sleeve) from one side, a flat-head socket screw from the other
MM = 0.001
AXES = [((270.0, 79.5), 86.8, 194.8), ((297.3, 74.7), 86.8, 194.8), ((287.8, 100.8), 86.8, 194.8),
        ((411.1, 107.0), 86.8, 194.8), ((438.9, 107.0), 86.8, 194.8), ((425.0, 131.0), 86.8, 194.8),
        ((484.6, 401.1), 90.0, 191.6), ((489.8, 425.5), 90.0, 191.6),
        ((335.0, 207.5), 116.8, 164.8), ((134.8, 339.4), 116.8, 164.8),
        ((115.0, 115.0), 86.8, 194.8), ((595.0, 115.0), 86.8, 194.8)]
def cyl(r, z0, z1, x, y, sections=40):
    m = trimesh.creation.cylinder(radius=r * MM, height=(z1 - z0) * MM, sections=sections)
    m.apply_translation([x * MM, y * MM, (z0 + z1) / 2 * MM]); return m
def bolt(x, y, zface, inward, length, sleeve):
    """Flat round head on the outer face (1.4 mm proud), hex socket in it, shank going inward."""
    sgn = 1 if inward > 0 else -1
    head = cyl(7.0, zface - sgn * 1.4, zface, x, y) if sgn > 0 else cyl(7.0, zface, zface + 1.4, x, y)
    shank = cyl(3.9 if sleeve else 2.5, *sorted((zface, zface + sgn * length)), x, y)
    sock = cyl(2.2, *sorted((zface - sgn * 1.45, zface - sgn * 0.6)), x, y, sections=6)
    body = trimesh.util.concatenate([head, shank]); n0 = len(body.faces)
    allm = trimesh.util.concatenate([body, sock])
    mask = np.zeros(len(allm.faces), bool); mask[n0:] = True
    return allm, mask
bolt_meta = {}
for (x, y), z0, z1 in AXES:
    L = z1 - z0
    for zface, inward, sleeve in ((z0, +1, True), (z1, -1, False)):
        # the barrel nut's sleeve runs almost the whole way through; the screw is short, just enough to lock into it
        m, mask = bolt(x, y, zface, inward, L - 3 if sleeve else 12, sleeve)
        k = len(bike); bike.append([m.vertices, m.faces, -1])
        SUBS[('bike', k)] = [(mask, '#3a3a3a')]
        # tail and belly bolts sit between inner boards: they only step out a little, so they never pass into another board
        # the part the head sits on: a board (12 mm, its centre 6 mm in) or, for the handle bolts, the grip plate
        carrier = zface + 6 * (1 if inward > 0 else -1)
        for g in bike[:k]:
            if g[2] in (1736, 1762) and g[0][:, 2].min() <= zface * MM + 1e-4 and zface * MM - 1e-4 <= g[0][:, 2].max():
                carrier = g[0][:, 2].mean() / MM
        bolt_meta[k] = (carrier * MM, -1 if inward > 0 else 1, 0.045)
def bike_pose(t, cents):
    e = timeline(t, [(1.6, 0), (1.4, 1), (1.6, 1), (1.4, 0)])
    out = []
    for k, c in enumerate(cents):
        if k in bolt_meta:        # bolts leave the outer boards and keep going a little further out
            zf, side, extra = bolt_meta[k]
            own = (zf - zc) * 1.8 * e    # move with the board it sits in
            off = np.array([0, 0, own + side * extra * e])
        else:
            off = np.array([0, 0, (c[2] - zc) * 1.8 * e])
        out.append((c + off, I))
    return out
wheels = [k for k, p in enumerate(bike) if p[2] == 4188]
grips = [k for k, p in enumerate(bike) if p[2] in (1736, 1762)]
for k, p in enumerate(bike):
    if k in wheels or k in grips or p[2] == -1: continue
    v, F = p[0], p[1]; z = v[F][:, :, 2].mean(1); z0, z1 = v[:, 2].min(), v[:, 2].max()
    d = np.minimum(z - z0, z1 - z)                       # depth below the nearest board face (m)
    T = v[F]; n = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]); nz = np.abs(n[:, 2]) / (np.linalg.norm(n, axis=1) + 1e-15)
    # engraving = flat pocket floors 0.1-0.6 mm deep + their straight walls; the rounded board edges stay wood
    eng = ((nz > 0.95) & (d > 0.0001) & (d < 0.0006)) | ((nz < 0.05) & (d < 0.0003))
    if p[2] == 5202:   # head boards: the eye is a dark patch, a light wood ring 0.4 mm deep, and a dark pupil
        eng = ((nz > 0.95) & (d > 0.0001) & (d < 0.0003)) | ((nz < 0.05) & (d < 0.0002))
    SUBS[('bike', k)] = [(eng, '#4a2f1c'), ((nz > 0.95) & (d >= 0.0006) & (d < 0.0036), '#9a9a96')]
export('bike', bike, bike_pose, '#d9bb8c', {**{f'bike{k}': '#55585b' for k in wheels}, **{f'bike{k}': '#c9a676' for k in grips}, **{f'bike{k}': '#b8babc' for k in bolt_meta}})

# ---------- shower brush: extended -> retracted -> extended
brush = parts_of('07a1f3bf', decimate=(50000, 0.0009))
moving = []  # rod and head: everything whose top is above the outer handle (y > 0.29 m)
for k, p in enumerate(brush):
    if p[0][:, 1].max() > 0.29: moving.append(k)
def brush_pose(t, cents):
    e = timeline(t, [(1.4, 0), (1.6, 1), (1.4, 1), (1.6, 0)])
    return [(c + np.array([0, -0.166 * e, 0]) if k in moving else c, I) for k, c in enumerate(cents)]
bristles = [k for k, p in enumerate(brush) if p[2] > 50000]
export('brush', brush, brush_pose, '#a9b0b8', {f'brush{k}': '#1c1c1c' for k in bristles})
print('brush moving parts', moving)

# ---------- USB case: open the two front quarters, slide the tab, gears turn, drive comes out, and back
usb = parts_of('8d0d2f95')
info = [(k, p[0].min(0), p[0].max(0), len(p[1])) for k, p in enumerate(usb)]
quarters = [k for k, a, b, n in info if n > 2500]
front = [k for k in quarters if usb[k][0][:, 0].mean() > 0.025]
pins_front = [k for k, a, b, n in info if n == 20 and a[0] > 0.026]
front = front + pins_front
gears = [k for k, a, b, n in info if n == 1056]
drive = [k for k, a, b, n in info if (b - a)[2] > 0.038 and n < 1200 and (b - a)[0] < 0.013]
arc = [k for k, a, b, n in info if (b - a)[2] > 0.044 and (b - a)[1] > 0.026 and n < 2500]
print('usb quarters', quarters, 'front', front, 'gears', gears, 'drive', drive, 'arc', arc)
uv = np.vstack([p[0] for p in usb]); C = (uv.min(0) + uv.max(0)) / 2
C[1] = (np.vstack([usb[k][0] for k in quarters])[:, 1].min() + np.vstack([usb[k][0] for k in quarters])[:, 1].max()) / 2
D = 0.0135                                    # how far the drive comes out (-z)
ra = 0.0165; rg = 0.0062                      # arc and gear pitch radii
def usb_pose(t, cents):
    # 0 closed | open front quarters | slide tab: drive out | hold | drive in | close
    op = timeline(t, [(0.9, 0), (1.1, 1), (4.2, 1), (1.1, 0), (0.7, 0)])
    mv = timeline(t, [(2.0, 0), (1.6, 1), (0.9, 1), (1.6, 0), (0.9, 0)])
    out = []
    th = mv * D / ra; ph = mv * D / rg
    for k, c in enumerate(cents):
        p, q = c.copy(), I
        if k in front:
            p = c + np.array([0.7, 0.12, 0.7]) * 0.075 * op
        elif k in arc:
            R = Rot.from_rotvec([th, 0, 0]); p = C + R.apply(c - C); q = R.as_quat().tolist()
        elif k in gears:
            q = Rot.from_rotvec([ph, 0, 0]).as_quat().tolist()
        elif k in drive:
            p = c + np.array([0, 0, -D * mv])
        out.append((p, q))
    return out
export('usb', usb, usb_pose, '#e6dccf', {**{f'usb{k}': '#8a6a3a' for k in arc}, **{f'usb{k}': '#555' for k in gears}, **{f'usb{k}': '#2e2e2e' for k in drive}})
