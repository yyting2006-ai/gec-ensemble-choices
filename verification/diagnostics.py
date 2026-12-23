"""Post-lock diagnostics. The locked estimator is imported without changes.
Count distinct transitions within each fixed panel, an analytic upper bound
for equal-triple switches, and concentration by panel size. Verify all rows
against the original census. No diagnostic changes a primary event.
"""
from pathlib import Path
import sys,itertools as it
from collections import Counter,defaultdict
if __name__=="__main__":sys.path.insert(0,str(Path(__file__).resolve().parent))
import numpy as np
from matrices import *
import comparison,solver,audit
def statuses(q,r,k,mode,versions_used):
    label=q.excluded(k,r)
    if label=="ok":return label
    if "reference"in label:return "ref"
    rec=q.a["declared"]["_reconstruction"]
    if any(d in versions_used and any(n.endswith("@"+k)for n in names)for d,i,names,*_ in rec):
        return "system"
    return "pair_ok"
def examine(A,r,pool,seen,results):
    col=A.order[pool];m=len(col);g=int(A.g[:,r].sum())
    panels=enumerate_panels(m);n=len(panels)
    mask=np.asarray([[i in p for i in range(m)]for p in panels],bool)
    size=mask.sum(axis=1)
    raw=[{z:v[col]for z,v in A.tables(r,k).items()}for k in (False,True)]
    memo={}
    def fitted(q):
        def fit(v,optional):
            k=v.tobytes(),optional
            if k not in memo:memo[k]=solver.optimize(v,mask,g,optional)
            return memo[k]
        return [fit(t[q],skip)for t in raw for skip in (False,True)]
    # Repeated numeric problems across releases on this fixed panel.
    # Both credit rules and both ordered sides enter, plus input agreement.
    idx={}
    codes2={q:np.array([idx.setdefault((raw[0][q][i].tobytes(),raw[1][q][i].tobytes()),len(idx)+1)
                       for i in range(m)],dtype=np.int64)for q in raw[0]}
    canon=defaultdict(list)
    def unique(mode,x,y,aligned):
        a,b=codes2[x],codes2[y]
        sel=np.ones(n,bool)
        for c,d,v in canon[mode]:
            bad=(a!=c)|(b!=d)
            if not bad.any()and np.array_equal(v,aligned):
                sel[:]=False
                break
            sel&=mask[:,bad].any(axis=1)|(aligned!=v)
        if sel.any():canon[mode].append((a,b,aligned))
        return sel
    same=lambda bad:~mask[:,bad].any(axis=1)
    nbad={p:A.same_input(r,*p)[col] for p in pairs}
    base=comparison.scope(A,pool,r)
    for cmp,x,y in comparisons():
        md,d,i,j=cmp
        a,b=fitted(x),fitted(y)
        T0,T1=raw[0][x],raw[0][y]
        aligned=same((nbad[i,j]>0)if md=="N"else np.zeros(m,bool))
        totals=same((T0.sum(axis=1)!=T1.sum(axis=1)).any(axis=1))
        ident=[same((t[x]!=t[y]).any(axis=(1,2)))for t in raw]
        status=statuses(A,r,pool,md,{x[0],y[0]})
        if status=="pair_ok"and md=="X"and (i<2 or j<2):
            status="classifier_only"
        sel=unique(md,x,y,aligned)
        first=unique("any",x,y,aligned)
        res=comparison.compare(m,aligned,ident,totals,a,b)
        gate=None
        if md!="N":
            assert np.array_equal(T0[...,0],T1[...,0])
            delta=T0[...,1]-T1[...,1]
            gate=np.zeros(n,dtype=np.int64)
            for u,v in it.combinations(range(m),2):
                span=int(np.abs(delta[u]-delta[v]).max())
                gate=np.maximum(gate,(mask[:,u]&mask[:,v])*span)
        for policy,(z,types,L,R)in res.items():
            # Validate the independent rerun against every field in the locked census.
            old=seen[(pool,r+1,md,codes[d]if d>=0 else "-",codes[i],codes[j],policy)]
            assert all(int(old[k])==v.sum()for k,v in z.items())
            header=dict(base,**fields(cmp),policy=policy,pair_status=status)
            z=dict(z)
            z.update(eligible_diff=z["eligible"]&z["table_diff"],
                eligible_same=z["eligible"]&z["same_table"],
                aligned_equal_diff=z["aligned_equal"]&z["table_diff"],
                aligned_changescore=z["aligned"]&~z["equal"],
                same_panel=z["eligible"]&~z["disjoint"])
            z.update(conditional_any=z["eligible"]&z["disjoint"])
            if md!="N" and policy in ("R","RO"):
                # If the strict event were true, the old optimum denominator
                # would also be the new one. Lower screening uses G alone.
                score=a[policies.index(policy)]
                for k in (1,10,50,100):
                    stop=(2*(10000-k)*gate<=k*score.den)
                    lo=(2*(10000-k)*gate<=k*g)
                    assert not ((~stop&lo)|(stop&z["strict"+str(k)])).any()
                    z["stop"+str(k)]=stop
                    z["guard"+str(k)]=lo
                    z["stop_diff"+str(k)]=stop&z["table_diff"]
                    z["stop_eligible"+str(k)]=stop&z["eligible_diff"]
                    z["stop_cases"+str(k)]=stop&z["strict0"]
            for step,keep in (("raw",slice(None)),("unique",sel),("all_unique",first)):
                results["conditional"].append(dict(header,frame=step,
                       **{k:int(v[keep].sum())for k,v in z.items()}))
            for k in ("all","eligible","eligible_diff","strict0","strict10","strict50","strict100"):
                u=np.bincount(size[z[k]],minlength=m+1)
                for w in range(2,m+1):
                    results["sizes"][(A.archive,pool,r+1,base["status"],md,policy,w)][k]+=int(u[w])
        rr,pp=res["R"],res["PO"]
        x0=rr[0]["eligible"]&pp[0]["eligible"]
        add=dict(base,**fields(cmp))
        for h,k in enumerate(thresholds):
            pre="both"+str(k)
            L=rr[2][:,h]|pp[2][:,h];R=rr[3][:,h]|pp[3][:,h]
            ok=(((L&R)==0)&(((L|R)&(1<<m))==0)).any(axis=1)
            add[pre]=int((rr[0]["strict"+str(k)]&pp[0]["strict"+str(k)]).sum())
            add[pre+"_one_type"]=int((ok&x0).sum())
            add[pre+"_union"]=int((res["U"][0]["switch"+str(k)]&x0).sum())
            add[pre+"_R"]=int((res["U"][0]["switch"+str(k)]&rr[0]["eligible"]).sum())
            add[pre+"_PO"]=int((res["U"][0]["switch"+str(k)]&pp[0]["eligible"]).sum())
        results["overlap"].append(add)
    print("rechecked",base,len(memo),"fits",flush=True)

def run(archive,save=False):
    A=Scores(archive)
    rows=audit.get(archive,"census")
    seen={(r["pool"],int(r["ref"]),r["mode"],r["donor"],r["left"],r["right"],r["policy"]):r for r in rows}
    assert len(rows)==len(seen)
    results={"conditional":[],"overlap":[],"sizes":defaultdict(Counter)}
    for r in range(A.nref):
        for pool in A.pool:examine(A,r,pool,seen,results)
    z=results.pop("sizes")
    results["sizes"]=[dict(archive=a,pool=p,ref=r,status=s,mode=d,policy=c,size=m,**stats)
                      for (a,p,r,s,d,c,m),stats in z.items()]
    for k,v in results.items():
        p=expected/(archive+"-"+k+".csv")
        b=audit.encode(v)
        if save:
            with p.open("xb")as f:f.write(b)
        else:assert p.read_bytes()==b,p.name
        print(p.name,len(v),hashlib.sha256(b).hexdigest(),flush=True)
if __name__=="__main__":
    for k in sys.argv[1:]or archives:
        assert k in archives
        run(k)
