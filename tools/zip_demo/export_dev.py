# python3 tools/zip_demo/export_dev.py: writes dev.glb and dev.json here.
# device parts in their own (model) frame, not centred, for the demo scene; plus the constants the scene needs
import sys, json, numpy as np, trimesh
import os
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.argv = ['build_zip.py', sys.argv[1] if len(sys.argv) > 1 else '/tmp', HERE]
sys.path.insert(0, TOOLS); src = open(os.path.join(TOOLS, 'build_zip.py')).read()
src = src[:src.index('N = 120')]
g = {'__name__': 'x'}; exec(src, g)
sc = trimesh.Scene()
keep = []
for n, m, grp in zip(g['names'], g['meshes'], g['groups']):
    if grp.startswith('cloth') or n == 'cord': continue
    sc.add_geometry(trimesh.Trimesh(m.vertices, m.faces, process=False), node_name=n, geom_name=n); keep.append([n, grp])
out = sys.argv[2]
open(out + '/dev.glb', 'wb').write(sc.export(file_type='glb'))
MM = g['MM']
json.dump({'parts': keep, 'piv': [0, g['PIV_Y'], g['PIV_Z']], 'exit': g['EXIT'].tolist(), 'hole': g['HOLE'].tolist(),
           'reel': [g['RX'], g['CY'], g['CZ']], 'rreel': g['R_REEL'], 'fy': g['FY'], 'hem': g['HEM_Z'], 'open': g['OPEN']},
          open(out + '/dev.json', 'w'))
print(keep)
