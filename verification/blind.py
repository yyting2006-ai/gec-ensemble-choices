"""Blind-output certificates, conditional on the released proposals.
No estimate of accuracy or of unseen conflict resolution is used here.
"""
import sys,json,itertools
from pathlib import Path
if __name__=="__main__":sys.path.insert(0,str(Path(__file__).resolve().parent))
from exact import F,names,labels,eps,count,hull,load,data,expected,decode,regimes,critical
panels={"C1":(0,1),"C2":(0,2),"C3":(1,2),"C4":(0,1,2)}
def get(row,policy,side):
    j=names.index(row[("left","right")[side]])
    d=j if row["donor"]=="-" else names.index(row["donor"])
    ix=panels[row["panel"]];assert decode(row["mask"])==ix
    G,T=count("BEA","Lin",0,row.get("draw",""),d,j,policy.startswith("P"))
    options=ix+((3,)if policy.endswith("O")else ())
    groups=tuple(tuple((u,*T[u][t])if u<3 else (u,0,0)for u in options)
                 for t in range(len(labels)))
    return hull(G,groups)
def by_input(tab,row,isolated):
    ix=panels[row["panel"]]
    summ={}
    # Separately consider possible outputs on each input. Lower bounds
    # remain valid even if their opposite choices cannot be simultaneous.
    for k in eps:
        fixed=stable=novel=both=0
        terms=[]
        for t,same,fresh,seq,n in isolated:
            token=dict(zip((3,)+ix,seq,strict=True))
            def choices(side):
                return {token[m]for z in tab.values()for m,u in z[side].losses(t).items()if u<=F(k,10000)}
            A,B=choices(0),choices(1)
            assert A and B
            if not A.isdisjoint(B):continue
            fixed+=n
            stable+=n*same;novel+=n*fresh;both+=n*same*fresh
            terms.append(t)
        summ.update({"changed"+str(k):fixed,"stable"+str(k):stable,"unique"+str(k):novel,"both"+str(k):both,
                     "tags"+str(k):" ".join(labels[u]for u in sorted(set(terms)))})
        assert both<=min(stable,novel)<=max(stable,novel)<=fixed
    return summ
def fitcase(row,hold):
    panel=row["panel"]
    sub=hold["isolated"][panel]
    names0=regimes if row["policy"]=="U"else [row["policy"]]
    objs={x:(get(row,x,0),get(row,x,1))for x in names0}
    if len(objs)==1:
        l,r=objs[row["policy"]]
        for idx,z in zip("ab",(l,r)):
            assert (z.h,z.p,z.g)==tuple(int(row[idx+s])for s in "HPG")
    detail={k:row[k]for k in ("panel","mode","left","right","policy","strict0","strict10")}
    detail["draw"]=row.get("draw","")
    detail["isolated"]=sum(q[-1]for q in sub)
    detail["distinct_new"]=sum(q[-1]*q[2]for q in sub)
    detail.update(by_input(objs,row,sub))
    for title in ("mismatch_left","mismatch_right","double_left","double_right"):detail[title]=""
    if "draw"in row:
        import exact
        sample=set(exact.ids("BEA",row["draw"]))
        rec=hold["training_type_disagreements"]
        # Fixed donor 2.0.0 only. Compare all proposed keys, then credited hits.
        # A native comparison has no guarantee about the later segmentation.
        for pos,side in enumerate(("left","right")):
            if pos==1 and row["mode"]=="N":continue
            overlaps=hits=0
            for i,hit,providers in rec:
                if i not in sample:continue
                chosen=[p[1+pos]for p in providers if p[0]in panels[panel]]
                if len(set(chosen))>=2:
                    overlaps+=1;hits+=hit
            detail["mismatch_"+side]=overlaps
            detail["double_"+side]=hits
    return detail
def build():
    hold=json.loads((data/"blind.json").read_bytes())
    rows=[]
    for term in ("named","sample_hits"):
        for r in load("BEA-"+term+".csv"):
            if r["pool"]=="Lin":rows.append(fitcase(r,hold))
    import io,csv
    s=io.StringIO()
    w=csv.DictWriter(s,fieldnames=rows[0].keys(),lineterminator="\n")
    w.writeheader();w.writerows(rows)
    print("blind replay",len(rows),"panel contrasts, including policy variants",flush=True)
    return s.getvalue().encode()
if __name__=="__main__":
    assert build()==(expected/"blind.csv").read_bytes()
