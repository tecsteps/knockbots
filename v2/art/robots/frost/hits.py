"""Which rigid parts run through each other in the solved clips, against the rest pose.
    KB_ANIM=ANIM_DIR KB_ANIM_WORK=WORK python3 hits.py [clip ...]      (WORK needs mesh_frost.npz from tools/dump_glb.py)"""
import os,sys,struct,subprocess,collections
H=os.path.dirname(os.path.abspath(__file__)); K=os.environ['KB_ANIM_WORK']; A=os.environ['KB_ANIM']; os.environ['KB_BODY']='frost'
sys.path[:0]=[A,A+'/tools']
os.environ['KB_ANIM_DIR']=A; sys.path.insert(0,H); import own
import numpy as np, solver as S, clips, export_clips as E
r=S.RIG; N=r.names
def grp(n):
    s=n[-2:]; k=n.split('_')[0]
    if k in('thumb','index','middle','ring','pinky','hand'): return 'fist'+s
    if '_twist' in n or n.startswith('act_'): return None
    if k in('jaw',): return 'head'
    return n
G=sorted({grp(n) for n in N if grp(n)}); gi={g:i for i,g in enumerate(G)}
d=np.load(K+'/mesh_frost.npz'); P,B,W=d['P'],d['B'],d['W']
# rigid parts only; fingers in fist pose would differ -> only the hand bone itself counts for the fist
own=(W[...,0]>.999).all(1); bone=B[:,0,0]
with open(K+'/hit.mesh','wb') as f:
    f.write(struct.pack('i',len(N)))
    for i,n in enumerate(N):
        k=(bone==i)&own if grp(n) else np.zeros(len(P),bool); q=P[k].astype('f4'); f.write(struct.pack('i',len(q))); f.write(q.tobytes())
names=[a for a in sys.argv[1:] if not a.startswith('-')] or sorted(E.names('frost'))
poses=[('rest',0)]; M=[np.tile(np.eye(4)[:3],(len(N),1,1))]
for n in names:
    c,s=clips.solved(n); m=len(s['G']); fr=sorted({*range(0,m,3 if m>30 else 2),*[x for x in c.info.get('marks',[]) if x<m]})
    g,x=S.driven(r,s['G'][fr],s['X'][fr]); A=g@S.T(r.R); t=x-S.mv(A,r.h)
    for k,f in enumerate(fr): poses.append((n,f)); M.append(np.concatenate([A[k],t[k][...,None]],-1))
with open(K+'/hit.pose','wb') as f: f.write(struct.pack('i',len(M))); f.write(np.array(M,'f4').tobytes())
exe=K+'/hit'
if not os.path.exists(exe) or os.path.getmtime(exe)<os.path.getmtime(H+'/hit.cpp'): subprocess.run(['clang++','-O3','-std=c++20','-w','-o',exe,H+'/hit.cpp'],check=True)
o=subprocess.run([exe,K+'/hit.mesh',K+'/hit.pose'],capture_output=True,text=True).stdout.split('\n')
base,res={},collections.defaultdict(lambda:collections.defaultdict(int)); where={}
for l in o:
    if not l: continue
    q=l.split(); p,i,j,n=map(int,q[:4]); a,b=grp(N[i]),grp(N[j])
    if a==b: continue
    k=tuple(sorted((a,b))); e=float(q[7])
    if p==0: base[k]=base.get(k,0)+n
    else:
        res[k][p]+=n
        if n>where.get((k,p),(0,))[0]: where[k,p]=(n,[float(x) for x in q[4:7]],e)
print('poses',len(M)); rows=[]
for k,v in res.items():
    lim=base.get(k,0)*1.5+12; bad={p:n for p,n in v.items() if n>lim}
    if bad:
        w=max(bad,key=bad.get); by=collections.Counter(poses[p][0] for p in bad)
        rows.append((sum(bad.values()),k,base.get(k,0),len(bad),poses[w],bad[w],where[k,w][1:],by.most_common(7)))
for r_ in sorted(rows,reverse=True)[:40]: print(*r_)
