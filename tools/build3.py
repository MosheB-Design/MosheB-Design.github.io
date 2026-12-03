"""Build GLB + looping keyframes for the bike, brush and USB case (units: metres; Y up)."""
import sys, json, glob, numpy as np, trimesh
from scipy.spatial.transform import Rotation as Rot, Slerp
sys.path.insert(0, '..'); from stlsplit import load, split_closed
U = '/root/.claude/uploads/d18e9f69-885e-575d-bf80-f20ecf69a084/'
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
    V = load(glob.glob(U + fid + '-*.STL')[0]); P = split_closed(V)
    out = []
    for k, (s, e) in enumerate(P):
        tri = V[s:e] * 0.001
        if decimate and (e - s) > decimate[0]:
            v, F = cluster(tri, decimate[1])
        else:
            m = trimesh.Trimesh(tri.reshape(-1, 3), np.arange((e - s) * 3).reshape(-1, 3), process=True); v, F = m.vertices, m.faces
        out.append([v, F])
    return out

def ease(x): x = np.clip(x, 0, 1); return x * x * (3 - 2 * x)

def export(name, parts, poses, color, colors=None):
    """parts: list of (verts, faces) in their assembled position; poses(t)-> list of (pos, quat xyzw) per part, t in [0,1) loop."""
    sc = trimesh.Scene()
    # each part's local origin = its centroid, so rotations are about sensible points
    cents = []
    for k, (v, F) in enumerate(parts):
        c = v.mean(0); cents.append(c)
        m = trimesh.Trimesh(v - c, F, process=False)
        sc.add_geometry(m, node_name=f'{name}{k}', geom_name=f'{name}{k}')
    N = 90
    frames = [poses(i / N, cents) for i in range(N)]
    anim = [{'n': f'{name}{k}', 'p': [np.round(fr[k][0], 5).tolist() for fr in frames], 'q': [np.round(fr[k][1], 5).tolist() for fr in frames]} for k in range(len(parts))]
    open(f'{OUT}/{name}.glb', 'wb').write(sc.export(file_type='glb'))
    json.dump({'loop': True, 'dur': DUR[name], 'color': color, 'colors': colors or {}, 'parts': anim}, open(f'{OUT}/{name}-anim.json', 'w'), separators=(',', ':'))
    print(name, len(parts), 'parts', sum(len(F) for v, F in parts), 'tris')

I = [0, 0, 0, 1]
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
allv = np.vstack([v for v, _ in bike]); zc = (allv[:, 2].min() + allv[:, 2].max()) / 2
def bike_pose(t, cents):
    e = timeline(t, [(1.6, 0), (1.4, 1), (1.6, 1), (1.4, 0)])
    out = []
    for c in cents:
        dz = (c[2] - zc); off = np.array([0, 0, dz * 1.8 * e])
        out.append((c + off, I))
    return out
wheels = [k for k, (v, F) in enumerate(bike) if len(F) == 4188]
grips = [k for k, (v, F) in enumerate(bike) if len(F) in (1736, 1762)]
export('bike', bike, bike_pose, '#c9a679', {**{f'bike{k}': '#3d3936' for k in wheels}, **{f'bike{k}': '#7a5a3c' for k in grips}})

# ---------- shower brush: extended -> retracted -> extended
brush = parts_of('07a1f3bf', decimate=(50000, 0.0009))
moving = []  # rod and head: everything whose top is above the outer handle (y > 0.29 m)
for k, (v, F) in enumerate(brush):
    if v[:, 1].max() > 0.29: moving.append(k)
def brush_pose(t, cents):
    e = timeline(t, [(1.4, 0), (1.6, 1), (1.4, 1), (1.6, 0)])
    return [(c + np.array([0, -0.19 * e, 0]) if k in moving else c, I) for k, c in enumerate(cents)]
bristles = [k for k, (v, F) in enumerate(brush) if len(F) > 50000]
export('brush', brush, brush_pose, '#8f9aa6', {f'brush{k}': '#2b2b2b' for k in bristles})
print('brush moving parts', moving)

# ---------- USB case: open the two front quarters, slide the tab, gears turn, drive comes out, and back
usb = parts_of('8d0d2f95')
info = [(k, v.min(0), v.max(0), len(F)) for k, (v, F) in enumerate(usb)]
quarters = [k for k, a, b, n in info if n > 2500]
front = [k for k in quarters if usb[k][0][:, 0].mean() > 0.025]
pins_front = [k for k, a, b, n in info if n == 20 and a[0] > 0.026]
front = front + pins_front
gears = [k for k, a, b, n in info if n == 1056]
drive = [k for k, a, b, n in info if (b - a)[2] > 0.038 and n < 1200 and (b - a)[0] < 0.013]
arc = [k for k, a, b, n in info if (b - a)[2] > 0.044 and (b - a)[1] > 0.026 and n < 2500]
print('usb quarters', quarters, 'front', front, 'gears', gears, 'drive', drive, 'arc', arc)
uv = np.vstack([v for v, _ in usb]); C = (uv.min(0) + uv.max(0)) / 2
C[1] = (np.vstack([usb[k][0] for k in quarters])[:, 1].min() + np.vstack([usb[k][0] for k in quarters])[:, 1].max()) / 2
D = 0.026                                     # how far the drive comes out (-z)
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
            p = c + np.array([0.05 * op, 0.012 * op, 0])
        elif k in arc:
            R = Rot.from_rotvec([th, 0, 0]); p = C + R.apply(c - C); q = R.as_quat().tolist()
        elif k in gears:
            q = Rot.from_rotvec([ph, 0, 0]).as_quat().tolist()
        elif k in drive:
            p = c + np.array([0, 0, -D * mv])
        out.append((p, q))
    return out
export('usb', usb, usb_pose, '#e6dccf', {**{f'usb{k}': '#8a6a3a' for k in arc}, **{f'usb{k}': '#555' for k in gears}, **{f'usb{k}': '#2e2e2e' for k in drive}})
