import sys,pickle,numpy as np
import muse_cpu as M, silent_read as R
d=pickle.load(open(M.TMP+"/silent1.pkl","rb")); keys=sorted({k[:3] for k in d["Q"] if k[-1]=="same"},key=lambda k:d["Q"][k+("sound","fix")][0]); p=lambda o:1/(1+np.exp(-o))
for k in keys:
    A={(s,f):R.words(d,k+(s,f)) for s in("planted","sound") for f in("fix","same")}; i,right=R.spot(A["planted","fix"],A["sound","fix"]); print(k[1],k[2])
    for s in("planted","sound"):
        a=np.array([x[1] for x in A[s,"fix"]]); b=np.array([x[1] for x in A[s,"same"]]); w=[M.word(x[0]) for x in A[s,"fix"]]
        for name,v in(("p diff",p(a)-p(b)),("odds diff floor -5",np.maximum(a,-5)-np.maximum(b,-5)),("odds diff",a-b)):
            o=np.argsort(-v)[:3]; print("  ",s,name,[(w[j],round(float(v[j]),3),round(float(a[j]),1),round(float(b[j]),1),"<<slip" if j==i and s=="planted" else "") for j in o])
