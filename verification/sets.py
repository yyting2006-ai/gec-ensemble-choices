"""Post-search distinction between equal, intersecting and disjoint optimal
assignment sets. At the exact optimum the type projections form a product.
"""
from pathlib import Path
import sys
if __name__=="__main__":sys.path.insert(0,str(Path(__file__).resolve().parent))
import numpy as np
from matrices import (Scores,codes,archives,enumerate_panels,pairs,policies,fields,comparisons)
import solver,audit
def separate(A,r,pool,old):
    roster=A.pool[pool];ix=A.order[pool]
    m=len(ix);g=int(A.g[:,r].sum())
    panels=enumerate_panels(m)
    allow=np.array([[i in panel for i in range(m)]for panel in panels],bool)
    bad={pair:A.same_input(r,*pair)[ix]for pair in pairs}
    for prop in (False,True):
        T={key:z[ix]for key,z in A.tables(r,prop).items()}
        for null in (False,True):
            memo={};code=policies[2*int(prop)+int(null)]
            def fit(u):
                key=T[u].tobytes()
                if key not in memo:memo[key]=solver.optimize(T[u],allow,g,null)
                return memo[key]
            for cmp,x,y in comparisons(False):
                md,d,i,j=cmp
                a,b=fit(x),fit(y)
                align=~allow[:,bad[i,j]>0].any(axis=1)if md=="N"else np.ones(len(allow),bool)
                equal=align&(a.h*b.den==b.h*a.den)
                eligible=equal&a.single&b.single&(a.h==b.h)&(a.p==b.p)
                tab_diff=allow[:,(T[x]!=T[y]).any(axis=(1,2))].any(axis=1)
                l,h=a.choices[:,0],b.choices[:,0]
                equalset=(l==h).all(axis=1)
                split=((l&h)==0)
                disjoint=split.any(axis=1)
                real=split&(((l|h)&(1<<m))==0)
                real_event=real.any(axis=1)
                assert not ((~tab_diff&~equalset)|(equalset&disjoint)).any()
                def nonzero(side,Q):
                    zero=(Q[:,:,1]==0)
                    z=(zero.T*(1<<np.arange(m))).sum(axis=1)
                    return (side&z[None,:])==0
                emits=(real&nonzero(l,T[x])&nonzero(h,T[y])).any(axis=1)
                def row(ok):
                    return dict(eligible=int(ok.sum()),eligible_diff=int((ok&tab_diff).sum()),
                      same=int((ok&equalset).sum()),common_changed=int((ok&~equalset&~disjoint).sum()),
                      only_null=int((ok&disjoint&~real_event).sum()),strict0=int((ok&real_event).sum()),
                      both_positive=int((ok&emits).sum()))
                result=row(eligible)
                assert result['eligible']==sum(result[k]for k in ('same','common_changed','only_null','strict0'))
                check=old[pool,r+1,md,codes[i],codes[j],code]
                assert all(result[k]==int(check[k])for k in ("strict0","eligible","eligible_diff"))
                yield dict(archive=A.archive,pool=pool,ref=r+1,status=A.excluded(pool,r),**fields(cmp),
                      policy=code,**result,**{"ratio_"+k:v for k,v in row(equal).items()})
def run(save=False):
    import exact as ex
    rows=[]
    for k in archives:
        A=Scores(k)
        old={(r["pool"],int(r["ref"]),r["mode"],r["left"],r["right"],r["policy"]):r for r in audit.get(k,"conditional")
                 if r["frame"]=="raw"and r["mode"]!="X"and r["policy"]!="U"}
        for p in A.pool:
            for r in range(A.nref):rows.extend(separate(A,r,p,old))
        print(k,"set comparisons",len(rows),flush=True)
    p=ex.expected/"optimal-sets.csv";b=audit.encode(rows)
    if save:
        with p.open("xb")as f:f.write(b)
    else:assert b==p.read_bytes()
if __name__=="__main__":run()
