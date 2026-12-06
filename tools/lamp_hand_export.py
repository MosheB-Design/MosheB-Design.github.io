"""Build models/lamp-hand.glb (two gloved hands with sleeves) from a pose module (lamp_hand_flat.py: palm down, as in the plate photo) and print the 'hands'
entry for lamp-anim.json. The pose on the page:
  cd tools; ROT=25 FA_OUT=1 SEG1=0.5 FA_F=0.05 FA_Y=0.2 python3 lamp_hand_export.py lamp_hand_flat \
    '[59.9619, 46.0281, 0.0238, -0.6847, 0.0635, 0.0381, 15.4744, 17.8291, 95.1063, 24.6504, 13.2521]' ../models/lamp-hand.glb
FA_OUT: the forearms go out to the sides (FA_F toward the viewer, FA_Y up); ROT: degrees round toward the back;
FLIP: mirror the pose front to back."""
import sys, json, importlib, os, numpy as np, trimesh
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build_lamp_hand as B, hand_pose
mod = importlib.import_module(sys.argv[1]); x = json.loads(sys.argv[2]); out = sys.argv[3]
o, M, HV, HJ, ER = mod.setup(x)
import os
if os.environ.get('PRESHIFT'):
    _h = np.array([ER[0], 0, ER[2]]); o = o + _h / np.linalg.norm(_h) * float(os.environ['PRESHIFT'])
v, Fc, P = hand_pose.pose(mod.fl_of(x))
A = M[:, 0]; Y = B.Y
FA = B.unit(-A + Y * float(sys.argv[4]) if len(sys.argv) > 4 else -A + Y * 0.05)
S0 = o + M @ np.array([0.006, 0, -0.004]); S1 = S0 - A * 0.045
def sl(P): return np.minimum(B.sd_capsule(P, S0, S1, 0.038, 0.043), B.sd_capsule(P, S1, S1 + FA * 0.28, 0.043, 0.047))
glove = trimesh.Trimesh(o + HV @ M.T, Fc, process=True)
if glove.volume < 0: glove.invert()
e = S1 + FA * 0.28
sleeve = B.grid_mesh(sl, np.minimum(S0, e) - 0.05, np.maximum(S0, e) + 0.05, 0.0025)
trimesh.smoothing.filter_taubin(sleeve, lamb=0.5, nu=-0.53, iterations=20)
sleeve = sleeve.simplify_quadric_decimation(face_count=3000)
if sleeve.volume < 0: sleeve.invert()
if os.environ.get('FLIP') or os.environ.get('FA_OUT'):
    cc = np.array([B.C[0], 0, B.C[1]])
    fb = (lambda P: P - 2 * np.outer((P - cc) @ B.F, B.F)) if os.environ.get('FLIP') else (lambda P: P)
    if os.environ.get('FLIP'): glove = trimesh.Trimesh(fb(glove.vertices), glove.faces[:, ::-1], process=False)
    S0 = fb(S0[None])[0]; S1 = S0 + (fb(S1[None])[0] - S0) * float(os.environ.get('SEG1', 1.0))
    _h = np.array([ER[0], 0, ER[2]]); _h /= np.linalg.norm(_h)
    FA = B.unit(_h + B.F * float(os.environ.get('FA_F', 0.35)) + B.Y * float(os.environ.get('FA_Y', 0.15)))
    def sl(P): return np.minimum(B.sd_capsule(P, S0, S1, 0.038, 0.043), B.sd_capsule(P, S1, S1 + FA * 0.28, 0.043, 0.047))
    e = S1 + FA * 0.28
    pts = np.stack([S0, S1, e])
    sleeve = B.grid_mesh(sl, pts.min(0) - 0.06, pts.max(0) + 0.06, 0.0025)
    print('sleeve raw watertight', sleeve.is_watertight, file=sys.stderr)
    trimesh.smoothing.filter_taubin(sleeve, lamb=0.5, nu=-0.53, iterations=20)
    sleeve = sleeve.simplify_quadric_decimation(face_count=3000)
    print('sleeve watertight', sleeve.is_watertight, file=sys.stderr)
    if sleeve.volume < 0: sleeve.invert()
if os.environ.get('ROT'):                       # turn the right hand's pose round the lamp's axis, toward the back
    a = np.radians(float(os.environ['ROT'])); cc = np.array([B.C[0], 0, B.C[1]])
    _h = np.array([ER[0], 0, ER[2]]); _h /= np.linalg.norm(_h)
    sgn = 1 if np.cross(B.Y, _h) @ B.F < 0 else -1        # the way round that takes the hand away from the viewer
    Rm = hand_pose._rot(B.Y, sgn * a)
    rot = lambda P: cc + (P - cc) @ Rm.T
    glove = trimesh.Trimesh(rot(glove.vertices), glove.faces, process=False)
    sleeve = trimesh.Trimesh(rot(sleeve.vertices), sleeve.faces, process=False)
    FA = Rm @ FA; ER = Rm @ ER
print('check', B.report(glove.vertices), file=sys.stderr)
sc = trimesh.Scene()
for mesh, base in ((glove, 'glove_'), (sleeve, 'sleeve_')):
    sc.add_geometry(mesh, node_name=base + 'r', geom_name=base + 'r')
    m = trimesh.Trimesh(B.mirror(mesh.vertices), mesh.faces[:, ::-1], process=False)
    sc.add_geometry(m, node_name=base + 'l', geom_name=base + 'l')
open(out, 'wb').write(sc.export(file_type='glb'))
c = np.array([B.C[0], 0, B.C[1]])
import os
out_j = {'src': 'lamp-hand.glb', 'part': 'lamp2', 'away': {'r': np.round(FA, 4).tolist(), 'l': np.round(B.mirror((FA + c)[None])[0] - c, 4).tolist()}}
if os.environ.get('SLIDE'):
    Hh = np.array([ER[0], 0, ER[2]]); Hh /= np.linalg.norm(Hh); sv = Hh * float(os.environ['SLIDE'])
    out_j['slide'] = {'r': np.round(sv, 4).tolist(), 'l': np.round(B.mirror((sv + c)[None])[0] - c, 4).tolist()}
print(json.dumps(out_j))
