"""Pose the rigged WebXR right hand (tools/third_party/xr-hand-right.glb) and bake it into a plain mesh.
In the model's frame the fingers point -Y, the thumb is toward -Z and the palm faces -X; the wrist joint is node 0."""
import numpy as np, pygltflib, os

SRC = os.path.join(os.path.dirname(__file__), 'third_party', 'xr-hand-right.glb')
CHAINS = {'thumb': [1, 2, 3, 4], 'index': [5, 6, 7, 8, 9], 'middle': [10, 11, 12, 13, 14],
          'ring': [15, 16, 17, 18, 19], 'pinky': [20, 21, 22, 23, 24]}

def _acc(g, blob, i):
    a = g.accessors[i]; bv = g.bufferViews[a.bufferView]
    dt = {5126: np.float32, 5123: np.uint16, 5125: np.uint32, 5121: np.uint8}[a.componentType]
    n = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3, 'VEC4': 4, 'MAT4': 16}[a.type]
    off = (bv.byteOffset or 0) + (a.byteOffset or 0)
    return np.frombuffer(blob, dt, a.count * n, off).reshape(a.count, n) if n > 1 else np.frombuffer(blob, dt, a.count, off)

def _qmat(q):
    x, y, z, w = q
    return np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)],
                     [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
                     [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]])

def _rot(axis, ang):
    a = axis / np.linalg.norm(axis); K = np.array([[0, -a[2], a[1]], [a[2], 0, -a[0]], [-a[1], a[0], 0]])
    return np.eye(3) + np.sin(ang) * K + (1 - np.cos(ang)) * K @ K

g = pygltflib.GLTF2().load(SRC); blob = g.binary_blob()
prim = g.meshes[0].primitives[0]
V0 = _acc(g, blob, prim.attributes.POSITION).astype(float)
F = _acc(g, blob, prim.indices).reshape(-1, 3).astype(np.int64)
J = _acc(g, blob, prim.attributes.JOINTS_0).astype(int); W = _acc(g, blob, prim.attributes.WEIGHTS_0).astype(float)
W = W / W.sum(1, keepdims=True)
JOINTS = g.skins[0].joints
REST = []                                  # rest pose of each joint: rotation (3x3), position
for j in range(25):
    n = g.nodes[JOINTS[j]]; REST.append((_qmat(n.rotation or [0, 0, 0, 1]), np.array(n.translation or [0, 0, 0], float)))
WRIST = REST[0][1]

def pose(flex):
    """flex: {finger: [angle at each joint in degrees, from the knuckle out], ...; finger+'_spread': degrees}.
    Positive angles bend the finger toward the palm (around the joint's own x axis). Returns vertices, faces, joint positions."""
    R = [r.copy() for r, _ in REST]; P = [p.copy() for _, p in REST]
    ts = flex.get('thumb_spread', 0)           # the whole thumb swung away from the index finger, in the plane of the palm
    if ts:
        Q = _rot(np.array([1., 0, 0]), np.radians(ts)); c = P[1].copy()
        for m in CHAINS['thumb']: R[m] = Q @ R[m]; P[m] = c + Q @ (P[m] - c)
    to = flex.get('thumb_out', 0)              # the whole thumb swung back from in front of the palm (around the hand's long axis)
    if to:
        Q = _rot(np.array([0., 1, 0]), np.radians(to)); c = P[1].copy()
        for m in CHAINS['thumb']: R[m] = Q @ R[m]; P[m] = c + Q @ (P[m] - c)
    for name, ch in CHAINS.items():
        angs = flex.get(name, [])
        sp = flex.get(name + '_spread', 0)
        if sp:                              # sideways, around the palm normal, at the first joint of the finger proper
            k = ch[1]; Q = _rot(np.array([-1., 0, 0]), np.radians(sp)); c = P[k].copy()
            for m in ch[1:]: R[m] = Q @ R[m]; P[m] = c + Q @ (P[m] - c)
        for i, a in enumerate(angs):
            k = ch[1 + i] if name != 'thumb' else ch[i]
            if k == ch[-1]: break
            Q = _rot(-R[k][:, 0], np.radians(a)); c = P[k].copy()
            for m in ch[ch.index(k):]: R[m] = Q @ R[m]; P[m] = c + Q @ (P[m] - c)
    # linear blend skinning with the change of each joint from its rest pose
    D = np.zeros((25, 3, 4))
    for j in range(25):
        Rj = R[j] @ REST[j][0].T; D[j, :, :3] = Rj; D[j, :, 3] = P[j] - Rj @ REST[j][1]
    out = np.zeros_like(V0)
    for c in range(4):
        M = D[J[:, c]]
        out += W[:, c:c + 1] * (np.einsum('nij,nj->ni', M[:, :, :3], V0) + M[:, :, 3])
    return out, F, np.array(P)
