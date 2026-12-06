"""The open-hand pose of the lamp hands (the one chosen): the open hand against the side of the shell, fingers along
it, the thumb spread out and down. setup(x) places the right hand on the shell for the pose parameters x;
lamp_hand_export.py then turns it to face the other way (fingers toward the back, the forearm from the front) and
moves it a little round toward the back. Running this file searches for x again (least squares, a few minutes)."""
import build_lamp_hand as B, hand_pose, numpy as np, sys
from scipy.optimize import minimize
Y,F,RT=B.Y,B.F,B.RT
def fl_of(x):
    ar, ay, nr, phi, k1, k2, ts, tf, to = x
    return {'index':[k1,k2,k2*.4],'middle':[k1,k2,k2*.4],'ring':[k1+2,k2+2,k2*.45],'pinky':[k1+4,k2+4,k2*.5],'thumb':[tf*.3,tf,tf*.6],'thumb_spread':ts,'thumb_out':to,'index_spread':0,'pinky_spread':-2}
def frame(x):
    ar, ay, nr, phi = x[:4]
    p=np.radians(phi); ER=B.unit(F*np.cos(p)+RT*np.sin(p)); TF=-np.cross(Y,ER)
    A=B.unit(TF+ER*ar-Y*ay); N0=B.unit(-Y+ER*nr); N=B.unit(N0-(N0@A)*A); T=np.cross(A,N); return ER,A,N,T,np.stack([A,T,N],1)
def setup(x):
    v,Fc,P = hand_pose.pose(fl_of(x)); w=P[0]
    HV=np.stack([-(v[:,1]-w[1]),-(v[:,2]-w[2]),-(v[:,0]-w[0])],1); HJ=np.stack([-(P[:,1]-w[1]),-(P[:,2]-w[2]),-(P[:,0]-w[0])],1)
    ER,A,N,T,M=frame(x)
    E=np.array([B.C[0],B.TOP,B.C[1]])+ER*0.082; o=E-M@HJ[[7,12,17]].mean(0)-N*0.06
    for _ in range(80):
        d=B.sd_shell(o+HV@M.T).min()
        if abs(d-0.0006)<2e-5: break
        o=o+N*(d-0.0006)
    return o,M,HV,HJ,ER
def cost(x,show=False):
    o,M,HV,HJ,ER=setup(x); wv=o+HV@M.T; J=o+HJ@M.T
    rr=lambda q: np.hypot(q[...,0]-B.C[0],q[...,2]-B.C[1])
    fj=[6,7,8,9,11,12,13,14,16,17,18,19]
    d=B.sd_shell(J[fj]); c=np.sum(np.maximum(0,d-0.011)**2)*1000          # the fingers lie on it
    thb=B.sd_shell(J[[4]])[0]; c+=max(0,thb-0.009)**2*1000+max(0,(J[4][1]-B.TOP)+0.02)**2*500   # thumb down the side
    pm=B.sd_shell((o+M@HJ[[5,10,15,20,0]].mean(0))[None])[0]; c+=max(0,pm-0.025)**2*1000
    r=rr(wv); sp=((r<0.074)&(wv[:,1]-B.TRAVEL<0.12)).sum(); c+=sp*0.03
    c+=max(0,0.004-(wv[:,1].min()-B.TRAVEL))**2*4000
    c+=max(0,60-x[3])**2*1e-2+max(0,x[3]-110)**2*1e-2
    for v,lo,hi in ((x[4],-5,25),(x[5],-5,30),(x[6],0,70),(x[7],0,70),(x[8],-40,30)): c+=(max(0,lo-v)**2+max(0,v-hi)**2)*1e-2
    if show: print('cost',round(c,5),'fingers',(d*1000).round(),'thumb',round(thb*1000),'thumb y',round((J[4][1]-B.TOP)*1000),'palm',round(pm*1000),'spike',sp,'wrist',round((J[0][1]-B.TOP)*1000),round(rr(J[0])*1000))
    return c
if __name__=='__main__':
    best=None
    for x0 in [[-0.2,0.0,-1.5,90,5,10,30,40,0],[-0.1,0.1,-2.5,95,0,5,40,50,-10],[-0.2,0.2,-1.0,80,10,15,20,30,10]]:
        r=minimize(cost,x0,method='Nelder-Mead',options={'maxiter':4000,'maxfev':4000,'xatol':1e-4,'fatol':1e-9,'adaptive':True})
        print(np.round(r.x,3).tolist()); cost(r.x,True); sys.stdout.flush()
        if best is None or r.fun<best.fun: best=r
    print('BEST',np.round(best.x,3).tolist())
