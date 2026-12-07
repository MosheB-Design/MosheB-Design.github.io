"""Hedgehog lamp: GLB + looping keyframes for loop-viewer.js (units: metres; Y up).

STL parts: 0 = core (lower body; the spikes are split off as part 3; part 4 = the light inside them, seen through their slits), 1 = base disc, 2 = outer shell with the holes on top.
Pressing the shell slides it down over the core, so the spikes come out through the holes; a second press lets it
rise again. Closed, the spike tips sit flush in the holes in the same colour as the top, so they all but disappear.
TRAVEL 34 mm: the slots in the spikes end at y 89.5 (open from 26.5 mm of travel); the shell's top plate (underside
y 113) would meet the core's top (y 76) at 37 mm, so it stops 3 mm before that, with the spikes clear below the slots. usage: python3 build_lamp.py <stl> <outdir>
"""
import sys, json, numpy as np, trimesh
from scipy.spatial.transform import Rotation as Rot
import os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from stlsplit import load, split_closed

STL, OUT = sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else '.'
MM = 0.001
import os
TRAVEL = float(os.environ.get("TRAVEL", 34)) * MM
DUR = 6000

def cluster(tri, cell):
    v = tri.reshape(-1, 3); key = np.floor(v / cell).astype(np.int64)
    _, inv = np.unique(key, axis=0, return_inverse=True); inv = inv.ravel()
    sums = np.zeros((inv.max() + 1, 3)); np.add.at(sums, inv, v); cnt = np.bincount(inv)[:, None]
    nv = sums / cnt; F = inv.reshape(-1, 3)
    F = F[(F[:, 0] != F[:, 1]) & (F[:, 1] != F[:, 2]) & (F[:, 0] != F[:, 2])]
    return nv, F

V = load(STL); P = split_closed(V)
parts = []
for s, e in P:
    tri = V[s:e] * MM
    if True:   # full resolution: vertex-cluster decimation leaves blotches once the surface is smooth-shaded
        m = trimesh.Trimesh(tri.reshape(-1, 3), np.arange((e - s) * 3).reshape(-1, 3), process=True); v, F = m.vertices, m.faces
    parts.append((v, F))
# the spikes (core faces above the body's top, y 76) become their own part, so that they can light up
v, F = parts[0]; up = v[F].mean(1)[:, 1] > 76.5 * MM
def sub(F):
    u, inv = np.unique(F, return_inverse=True); return v[u], inv.reshape(-1, 3)
parts[0] = sub(F[~up]); parts.append(sub(F[up]))
# the light: the spikes are tubes with slits; a lit rod filling each one (inside the wall too) shows only in the slits, flush with the surface
spikes = trimesh.Trimesh(*parts[3], process=False).split(only_watertight=False)
rods = []; rod_xz = []
for sp in spikes:
    v = sp.vertices; c = v.mean(0)
    if v[:, 1].max() - v[:, 1].min() < 20 * MM: continue
    r = trimesh.creation.cylinder(radius=5.9 * MM, height=36 * MM, sections=24)
    r.apply_transform(trimesh.transformations.rotation_matrix(np.pi / 2, [1, 0, 0])); r.apply_translation([c[0], 95 * MM, c[2]])
    rods.append(r); rod_xz.append([c[0], c[2]])
light = trimesh.util.concatenate(rods); parts.append((light.vertices, light.faces))
print('light rods', len(rods))

def ease(x): x = np.clip(x, 0, 1); return x * x * (3 - 2 * x)
def timeline(t, segs):
    T = sum(d for d, _ in segs); x = t * T; prev = segs[-1][1]
    for d, v in segs:
        if x <= d: return prev + (v - prev) * ease(x / d) if d else v
        x -= d; prev = v
    return segs[-1][1]

sc = trimesh.Scene(); cents = []
for k, (v, F) in enumerate(parts):
    c = v.mean(0); cents.append(c)
    sc.add_geometry(trimesh.Trimesh(v - c, F, process=False), node_name=f'lamp{k}', geom_name=f'lamp{k}')
N = 90; I = [0, 0, 0, 1]
anim = [{'n': f'lamp{k}', 'p': [], 'q': []} for k in range(len(parts))]
glow = []
for i in range(N):
    # up | pressed down (spikes out) | hold | released, back up | hold
    v = timeline(i / N, [(1.2, 0), (0.9, 1), (2.2, 1), (0.9, 0), (0.8, 0)]); d = v * TRAVEL
    glow.append(round(float(np.clip((v - 0.96) / 0.04, 0, 1)), 3))     # the light comes on once the shell is all the way down
    for k, c in enumerate(cents):
        p = c - np.array([0, d, 0]) if k == 2 else c
        anim[k]['p'].append(np.round(p, 5).tolist()); anim[k]['q'].append(I)
# the lit area: point lights spread over the field of spikes, just above the lowered shell, reaching only a few cm,
# so that the light pools on the top around the spikes
_c = np.mean(rod_xz, 0); _r = np.max(np.linalg.norm(np.array(rod_xz) - _c, axis=1))
lights = [[_c[0], 0.088, _c[1]]] + [[_c[0] + 0.62 * _r * np.cos(a), 0.088, _c[1] + 0.62 * _r * np.sin(a)] for a in np.arange(6) * np.pi / 3]
lights = np.round(lights, 4).tolist()
# the site's models/lamp.glb is this file after tools/bake_normals.js (normals baked + meshopt-compressed for speed)
open(f'{OUT}/lamp.glb', 'wb').write(sc.export(file_type='glb'))
json.dump({'loop': True, 'dur': DUR, 'color': '#222224', 'colors': {},
           'press': [round(1.2 / 6.0, 4), round(2.1 / 6.0, 4)],   # loop times: up / all the way down (for the press button on the page)
           # two gloved hands lying flat beside the top, fingertips and thumb on the rim (tools/lamp_hand_flat.py + lamp_hand_export.py; copy 'src' and 'away' from what it prints)
           'hands': {'src': 'lamp-hand.glb', 'part': 'lamp2', 'away': {"r": [0.9426, 0.1916, -0.2736], "l": [-0.8713, 0.1916, 0.4519]}},
           'look': {'crease': 30, 'roughness': 0.72, 'clearcoat': 0.0, 'env': 0.55},
           'glow': {'n': ['lamp4'], 'color': '#ffc870', 'emissive': 3.2, 'power': 0.08, 'dist': 0.045, 'bloom': {'strength': 0.3, 'radius': 0.1, 'threshold': 1.0}, 'light': lights, 'k': glow}, 'parts': anim},
          open(f'{OUT}/lamp-anim.json', 'w'), separators=(',', ':'))
print('lamp', [len(F) for _, F in parts], 'tris')
