import numpy as np, struct, sys
from collections import Counter
def load(f):
    b=open(f,'rb').read(); n=struct.unpack('<I',b[80:84])[0]
    a=np.frombuffer(b[84:84+n*50],dtype=np.dtype([('n','<f4',3),('v','<f4',(3,3)),('a','<u2')]))
    return a['v'].astype(np.float64)
def split_closed(V):
    """Split triangles (in file order) into closed shells: SolidWorks writes bodies one after another."""
    q=np.round(V.reshape(-1,3),3); u,inv=np.unique(q,axis=0,return_inverse=True); T=inv.ravel().reshape(-1,3)
    parts=[]; start=0; open_edges=Counter()
    for i,t in enumerate(T):
        for a,b in ((t[0],t[1]),(t[1],t[2]),(t[2],t[0])):
            k=(min(a,b),max(a,b))
            if open_edges[k]: 
                open_edges[k]-=1
                if not open_edges[k]: del open_edges[k]
            else: open_edges[k]+=1
        if not open_edges:
            parts.append((start,i+1)); start=i+1
    if start<len(T): parts.append((start,len(T)))
    return parts
if __name__=='__main__':
    V=load(sys.argv[1]); P=split_closed(V)
    print(len(P),'shells')
    for s,e in P:
        X=V[s:e].reshape(-1,3); print(f'{s:7d}-{e:7d} {e-s:6d} tris  min {X.min(0).round(1)}  max {X.max(0).round(1)}')
