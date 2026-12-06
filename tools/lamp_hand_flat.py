"""The pose of the lamp hands as in the photo of a hand holding a plate (תמונה 123): the hand lies flat, palm down,
beside the shell at the height of its top; the fingers point back along the edge, the thumb is spread wide toward the
front, and the hand curves round the edge (a C seen from above) with the finger and thumb tips resting on top of the rim.
setup(x) places the right hand (on the viewer's right); lamp_hand_export.py builds the meshes.
Running this file searches for x (least squares)."""
import build_lamp_hand as B, hand_pose, numpy as np, sys
from scipy.optimize import minimize
Y, F, RT = B.Y, B.F, B.RT
C3 = np.array([B.C[0], 0, B.C[1]])

def fl_of(x):
    k1, k2, ts, tf, to = x[6:11]
    return {'index': [k1, k2, k2 * .4], 'middle': [k1, k2, k2 * .4], 'ring': [k1 + 3, k2 + 3, k2 * .45], 'pinky': [k1 + 6, k2 + 5, k2 * .5],
            'thumb': [tf * .3, tf, tf * .6], 'thumb_spread': ts, 'thumb_out': to, 'index_spread': 3, 'pinky_spread': -6}

def setup(x):
    phi, a, pitch, roll, dr, dh = x[:6]
    v, Fc, P = hand_pose.pose(fl_of(x)); w = P[0]
    HV = np.stack([-(v[:, 1] - w[1]), -(v[:, 2] - w[2]), -(v[:, 0] - w[0])], 1)
    HJ = np.stack([-(P[:, 1] - w[1]), -(P[:, 2] - w[2]), -(P[:, 0] - w[0])], 1)
    p = np.radians(phi); ER = B.unit(F * np.cos(p) + RT * np.sin(p)); Ft = B.unit(F - (F @ ER) * ER)
    q = np.radians(a)
    A = B.unit(-Ft * np.cos(q) - ER * np.sin(q) - Y * pitch)            # fingers back along the edge, a little in
    N0 = B.unit(-Y + ER * roll); N = B.unit(N0 - (N0 @ A) * A)          # palm down
    T = np.cross(A, N); M = np.stack([A, T, N], 1)                      # thumb toward the lamp (then spread to the front)
    PC = C3 + ER * (B.RS + dr) + Y * (B.TOP + dh)
    o = PC - M @ HJ[[0, 5, 10, 15, 20]].mean(0)
    return o, M, HV, HJ, ER

rr = lambda q: np.hypot(q[..., 0] - B.C[0], q[..., 2] - B.C[1])
def cost(x, show=False):
    o, M, HV, HJ, ER = setup(x); wv = o + HV @ M.T; J = o + HJ @ M.T
    tips = J[[9, 14, 4]]; d = B.sd_shell(tips)
    c = np.sum((np.clip(d, 0.004, 0.0065) - d) ** 2) * 3e4                      # each tip rests on the rim (joint ~5 mm in the glove)
    c += np.sum(np.maximum(0, (B.TOP - 0.003) - tips[:, 1]) ** 2) * 3e4          # on top of it
    c += np.sum(np.maximum(0, 0.078 - rr(tips)) ** 2) * 3e4
    c += max(0, 0.06 - (J[4] - J[[9, 14]].mean(0)) @ F) ** 2 * 2000              # thumb to the front, fingers to the back
    pen = B.sd_shell(wv); c += np.sum(np.minimum(pen, 0) ** 2) * 3e4              # nothing in the shell
    pc = o + M @ HJ[[0, 5, 10, 15, 20]].mean(0); c += max(0, B.RS + 0.012 - rr(pc)) ** 2 * 3e4   # the palm beside the shell
    sp = ((rr(wv) < 0.074) & (wv[:, 1] - B.TRAVEL < 0.12)).sum(); c += sp * 0.02
    c += max(0, 0.004 - (wv[:, 1].min() - B.TRAVEL)) ** 2 * 4000
    seg = np.diff(J[[1, 2, 3, 4]], axis=0); seg /= np.linalg.norm(seg, axis=1)[:, None]
    bend = np.degrees(np.arccos(np.clip(np.sum(seg[1:] * seg[:-1], 1), -1, 1)))
    c += np.sum(np.maximum(0, bend - 25) ** 2) * 1e-3                             # the thumb in a smooth, gentle curve, not kinked
    for v, lo, hi in zip(x, (60, -20, -.3, -.4, 0, -0.03, -5, -5, -40, -20, -40), (115, 50, .3, .4, 0.08, 0.03, 40, 50, 95, 60, 40)):
        c += (max(0, lo - v) ** 2 + max(0, v - hi) ** 2) * 1e-2
    if show: print('cost', round(c, 5), 'tip sd', (d * 1000).round(1), 'tip y', ((tips[:, 1] - B.TOP) * 1000).round(1), 'tip r', (rr(tips) * 1000).round(),
                   'pen', round(pen.min() * 1000, 1), 'palm r', round(rr(pc) * 1000), 'spike', sp, 'thumb bends', bend.round(), 'thumbF', round((J[4] - J[[9, 14]].mean(0)) @ F * 1000))
    return c

if __name__ == '__main__':
    best = None
    for x0 in [[59.96, 46.03, 0.024, -0.685, 0.0635, 0.038, 15.47, 17.83, 45, 5, -25], [62, 40, 0, -0.5, 0.06, 0.035, 12, 18, 55, 5, -15],
               [90, 15, 0, 0, 0.035, 0.0, 10, 15, 60, 10, 0], [80, 25, 0.1, 0.1, 0.03, 0.005, 15, 25, 75, 20, -10], [95, 5, -0.1, -0.1, 0.04, -0.005, 5, 10, 40, 0, 10],
               [85, 20, 0, 0.2, 0.025, 0.01, 20, 30, 80, 30, 15]]:
        r = minimize(cost, x0, method='Nelder-Mead', options={'maxiter': 6000, 'maxfev': 6000, 'xatol': 1e-5, 'fatol': 1e-10, 'adaptive': True})
        print(np.round(r.x, 4).tolist()); cost(r.x, True); sys.stdout.flush()
        if best is None or r.fun < best.fun: best = r
    print('BEST', np.round(best.x, 4).tolist())
