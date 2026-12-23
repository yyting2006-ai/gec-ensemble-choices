"""Minimum/maximum double credit and duplicate proposals among entire fits."""
from pathlib import Path
import sys,json,collections,itertools
if __name__=="__main__":sys.path.insert(0,str(Path(__file__).resolve().parent))
import focal_source as fs,exact as ex, audit
def limits(keys,obj,k):
    cap,cost=fs.loss(obj,k)
    affected={t for key in keys for u,t in key}
    states={(0,)*len(keys):0}
    for t in sorted(affected):
        opts={}
        for u,w in cost[t].items():
            a=tuple(int([u,t]in q)for q in keys)
            opts[a]=min(w,opts.get(a,cap))
        alt={}
        for z,x in states.items():
            for v,w in opts.items():
                if w+x>cap:continue
                y=tuple(a+b for a,b in zip(z,v))
                alt[y]=min(w+x,alt.get(y,cap))
        states=alt
    assert states
    excess=[sum(max(v-1,0)for v in z)for z in states]
    return min(excess),max(excess)
def run(save=False):
    d=json.loads((ex.data/"shared.json").read_bytes())
    out=[]
    for case,vals in d.items():
        m,r=ex.analyze(fs.case(case),True)
        for p in ["P","PO"]:
            for side,(a,rec)in enumerate(zip(r[p],vals)):
                keys=[z for h,z in rec]
                hits=[z for h,z in rec if h]
                for k in ex.eps:
                    lo,hi=limits(keys,a,k)
                    l,u=limits(hits,a,k)
                    assert 0<=l<=lo<=hi and 0<=l<=u<=hi
                    out.append(dict(case=case,policy=p,side=side,loss=k,shared=len(keys),
                      credited=len(hits),min_extra=lo,max_extra=hi,min_hit=l,max_hit=u))
    b=audit.encode(out)
    path=ex.expected/"duplicate.csv"
    if save:
        with path.open("xb")as f:f.write(b)
    else:assert path.read_bytes()==b
    print("Shared-key bounds checked",len(out))
if __name__=="__main__":run()
