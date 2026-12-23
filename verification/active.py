"""Post-hoc diagnostic. Which switches force two rows that both record hits?
A fitting-row hit can be credited under a different tag from its proposal.
"""
from pathlib import Path
import sys,collections
from fractions import Fraction as F
if __name__=="__main__":sys.path.insert(0,str(Path(__file__).resolve().parent))
import exact as ex, audit
from summaries import group,totals
def generate():
    for ar in "BEA CoNLL FCE-dev Wiki-dev FCE-test Wiki-test".split():
        for j,r in enumerate(ex.load(ar+"-hits.csv")):
            if r["mode"]=="X"or r["status"]!="ok"or r["policy"]=="U":continue
            m,fit=ex.analyze(r)
            a,b=fit[r["policy"]]
            # For reference credit, compare with the matching rows under
            # proposed credit without changing which assignments are allowed.
            both=(a,b)if r["policy"].startswith("P")else ex.analyze(r,True)[1]["P"]
            for k in (0,1,10):
                if r["strict"+str(k)]=="0":continue
                bundle=[]
                for t in ex.decode(r["types"+str(k)]):
                    candidates=[(s,o,u)for s,o in enumerate((a,b))for u,L in o.losses(t).items()if L<=F(k,10000)]
                    assert all(u<m for _,_,u in candidates)
                    v=[(o.detail(t)[u][0],both[s].detail(t)[u][0],both[s].detail(t)[u][1])
                       for s,o,u in candidates]
                    h,c,p=(min(x)for x in zip(*v))
                    bundle.append((t,h,c,p))
                def mask(func):return ex.bitfield(t for t,h,c,p in bundle if func(h,c,p))
                h=mask(lambda x,y,z:x>0)
                prop=mask(lambda x,y,z:y>0)
                joint=mask(lambda x,y,z:x>0 and y>0)
                present=mask(lambda x,y,z:z>0)
                if r["policy"].endswith("O"):assert h==int(r["types"+str(k)])
                if r["policy"].startswith("P"):assert h==joint==prop
                yield dict(archive=ar,line=j+2,pool=r["pool"],ref=r["ref"],mode=r["mode"],
                     policy=r["policy"],loss=k,signature=r["signature"],
                     types_fit_hit=h,types_prop_hit=prop,types_joint=joint,types_present=present,
                     fit_hit=int(bool(h)),proposal_hit=int(bool(prop)),joint=int(bool(joint)),present=int(bool(present)))
def run(save=False):
    detail=list(generate())
    total=[]
    for key,r in group(detail,"mode policy loss"):
        for part,q in [(dict(pool="all"),r)]+list(group(r,"pool")):
            total.append(dict(key,**part,n=len(q),**totals(q,"fit_hit proposal_hit joint present"),
                distinct=len({s["signature"]for s in q}),
                distinct_joint=len({s["signature"]for s in q if s["joint"]})))
    for name,rows in (("active-types",detail),("active-summary",total)):
        p=ex.expected/(name+".csv");b=audit.encode(rows)
        if save:
            with p.open("xb")as f:f.write(b)
        else:assert p.read_bytes()==b
        print(name,len(rows))
if __name__=="__main__":run()
