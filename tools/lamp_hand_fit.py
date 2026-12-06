"""The pose of the lamp hands, as in the photo of a hand holding a plate's edge: the hand comes in from the side,
the palm upright against the outside of the shell, the fingers straight toward the back along the edge and the thumb
spread out toward the front along it, both resting their tips on the top of the edge (a C round the edge).
setup(x) places the right hand (on the viewer's right) for the pose parameters x; lamp_hand_export.py builds the
meshes. Running this file searches for x (least squares, a few minutes)."""
import build_lamp_hand as B, hand_pose, numpy as np, sys
from scipy.optimize import minimize
Y, F, RT = B.Y, B.F, B.RT

def fl_of(x):
    ar, ay, ny, phi, k1, k2, ts, tf, to = x
    return {'index': [k1, k2, k2 * .4], 'middle': [k1, k2, k2 * .4], 'ring': [k1 + 2, k2 + 2, k2 * .45], 'pinky': [k1 + 4, k2 + 4, k2 * .5],
            'thumb': [tf * .3, tf, tf * .6], 'thumb_spread': ts, 'thumb_out': to, 'index_spread': 0, 'pinky_spread': -2}

def setup(x):
    ar, ay, ny, phi = x[:4]
    v, Fc, P = hand_pose.pose(fl_of(x)); w = P[0]
    HV = np.stack([-(v[:, 1] - w[1]), -(v[:, 2] - w[2]), -(v[:, 0] - w[0])], 1)
    HJ = np.stack([-(P[:, 1] - w[1]), -(P[:, 2] - w[2]), -(P[:, 0] - w[0])], 1)
    p = np.radians(phi); ER = B.unit(F * np.cos(p) + RT * np.sin(p))
    A = B.unit(-F + ER * ar - Y * ay)                                    # fingers toward the back
    N0 = B.unit(-ER - Y * ny); N = B.unit(N0 - (N0 @ A) * A)             # palm against the side, a little over the top
    T = np.cross(A, N); M = np.stack([A, T, N], 1)
    E = np.array([B.C[0], B.TOP - 0.02, B.C[1]]) + ER * 0.097
    o = E - M @ HJ[[0, 5, 10, 15, 20]].mean(0) - N * 0.06
    for _ in range(80):
        d = B.sd_shell(o + HV @ M.T).min()
        if abs(d - 0.0006) < 2e-5: break
        o = o + N * (d - 0.0006)
    return o, M, HV, HJ, ER

def cost(x, show=False):
    o, M, HV, HJ, ER = setup(x); wv = o + HV @ M.T; J = o + HJ @ M.T
    rr = lambda q: np.hypot(q[..., 0] - B.C[0], q[..., 2] - B.C[1])
    tips = J[[9, 14, 4]]; d = B.sd_shell(tips)
    c = np.sum(np.maximum(0, d - 0.008) ** 2) * 1000                              # the tips rest on the edge
    c += np.sum(np.maximum(0, (B.TOP - 0.006) - tips[:, 1]) ** 2) * 1000           # ... on top of it
    c += np.sum(np.maximum(0, 0.077 - rr(tips)) ** 2) * 1000
    c += max(0, 0.05 - (J[4] - J[[9, 14]].mean(0)) @ F) ** 2 * 300                 # the thumb toward the front, fingers back
    pm = B.sd_shell((o + M @ HJ[[0, 5, 10, 15, 20]].mean(0))[None])[0]; c += max(0, pm - 0.024) ** 2 * 1000
    r = rr(wv); sp = ((r < 0.074) & (wv[:, 1] - B.TRAVEL < 0.12)).sum(); c += sp * 0.03
    c += max(0, 0.004 - (wv[:, 1].min() - B.TRAVEL)) ** 2 * 4000
    c += max(0, 70 - x[3]) ** 2 * 1e-2 + max(0, x[3] - 110) ** 2 * 1e-2
    for v, lo, hi in ((x[4], -5, 35), (x[5], -5, 45), (x[6], 0, 95), (x[7], -10, 60), (x[8], -40, 30)):
        c += (max(0, lo - v) ** 2 + max(0, v - hi) ** 2) * 1e-2
    if show: print('cost', round(c, 5), 'tips', (d * 1000).round(), 'tip y', ((tips[:, 1] - B.TOP) * 1000).round(), 'tip r', (rr(tips) * 1000).round(),
                   'palm', round(pm * 1000), 'spike', sp, 'wrist', round((J[0][1] - B.TOP) * 1000), round(rr(J[0]) * 1000))
    return c

if __name__ == '__main__':
    best = None
    for x0 in [[0, 0, 0.3, 90, 10, 15, 75, 20, 0], [0.1, 0.1, 0.6, 85, 15, 20, 85, 30, -10], [-0.1, -0.1, 0.2, 95, 5, 10, 65, 10, 10]]:
        r = minimize(cost, x0, method='Nelder-Mead', options={'maxiter': 4000, 'maxfev': 4000, 'xatol': 1e-4, 'fatol': 1e-9, 'adaptive': True})
        print(np.round(r.x, 3).tolist()); cost(r.x, True); sys.stdout.flush()
        if best is None or r.fun < best.fun: best = r
    print('BEST', np.round(best.x, 3).tolist())
