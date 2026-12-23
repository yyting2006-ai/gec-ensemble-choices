"""Offline verification of local choices, by independent exact integer tests."""
from pathlib import Path
from fractions import Fraction as F
import sys, json, csv, io, itertools, functools
from collections import Counter
if __name__=="__main__":sys.path.insert(0,str(Path(__file__).resolve().parent))
import exact as ex
import blind, focal_source as fs
archives=("BEA","CoNLL","Wiki-test")
def designs(archive):
    if archive=="BEA":
        for name in blind.panels:
            for mode in ("N","F"):
                yield name,"Blind","fixed",mode,["R"],10
    for label,*_,code in fs.cases[archive]:
        top=1 if label.startswith("adverb") else 50 if label=="native" else 10
        yield label,"fit","fixed","case",[code],top
        if label in ("native","legacy"):
            yield label,"fit","follow","case",[code],top
        if label=="sample":
            for mech in ("fixed","follow"):
                yield label,"Blind",mech,"case",[code],top
        if archive=="Wiki-test":
            yield label,"Wiki-dev","fixed","case",ex.regimes,top
def fits(name,mode,rules):
    if name in blind.panels:
        row,=[v for v in ex.load("BEA-named.csv")
              if v["panel"]==name and v["mode"]==mode and v["policy"]=="R"
              and v["left"]=="200" and v["right"]=="300"]
        assert row["strict0"]=="0"and row["switch0"]=="1"
        return {"R":tuple(blind.get(row,"R",i)for i in (0,1))}
    tab=ex.analyze(fs.case(name),True)[1]
    return {k:tab[k]for k in rules}
def input_path(archive):
    return ex.data/("application-"+archive+".json")
@functools.lru_cache(20000)
def rows_at(obj,k):
    # q is the unreduced target F for this world and loss tolerance.
    q=(1-F(k,10000))*obj.q
    vals=[{u:5*h*q.denominator-4*p*q.numerator for u,h,p in r}for r in obj.rows]
    best=tuple(max(v.values())for v in vals)
    return vals,best,q.numerator*obj.g
@functools.lru_cache(50000)
def groups(obj,k,t,parts):
    vals,best,_=rows_at(obj,k)
    return tuple((i,max(vals[t][u]for u in ex.decode(mask)if u in vals[t]))
             for i,mask in enumerate(parts)if any(u in vals[t]for u in ex.decode(mask)))
def feasible(layout,obj,k):
    vals,best,required=rows_at(obj,k)
    free=sum(best)
    items=[]
    for t,parts in layout:
        assert len(set().union(*(set(ex.decode(x))for x in parts)))==sum(x.bit_count()for x in parts)
        assert all(x>0 for x in parts)
        assert all(any(x&(1<<u)for x in parts)for u in vals[t])
        free-=best[t]
        items.append(groups(obj,k,t,tuple(parts)))
    assert len({r[0] for r in layout})==len(layout)
    # Enumerate only local choices that are possible even considered alone.
    # The joint test reserves the best achievable numerator on all unfixed rows.
    surplus=sum(best)-required
    short=[[(i,v)for i,v in row if v>=best[t]-surplus]
           for row,(t,_) in zip(items,layout)]
    ans=set()
    for combo in itertools.product(*short):
        if free+sum(v for i,v in combo)>=required:
            ans.add(tuple(i for i,v in combo))
    assert ans
    return ans
def count(spec,ledger):
    name,application,labels,mode,rules,limit=spec
    models=fits(name,mode,rules)
    hist=Counter()
    for n,new,records in ledger:
        assert 0<=new<=n and len(records)==2
        catalogue=[]
        for which,(layout,stored)in enumerate(records):
            codes={tuple(a):b for a,b in stored}
            assert len(codes)==len(stored) and min(codes.values())>=-1
            valid=set().union(*(feasible(layout,pair[which],limit)for pair in models.values()))
            assert set(codes)==valid
            catalogue.append((layout,codes))
        for k in ex.eps:
            if k>limit:continue
            results={}
            for pol,pair in models.items():
                results[pol]=[{codes[z]for z in feasible(layout,obj,k)}
                       for (layout,codes),obj in zip(catalogue,pair)]
            if len(models)>1:
                results["U"]=[set.union(*(v[i]for v in results.values()))for i in (0,1)]
            for pol,(a,b)in results.items():
                state=2 if -1 in a|b else int(a.isdisjoint(b))
                hist[k,pol,state]+=n
                hist[k,pol,state+3]+=new
    out=[]
    for k,pol in sorted(set(z[:2]for z in hist)):
        ok,diff,conf,clean,uniq,drop=[hist[k,pol,j]for j in range(6)]
        out.append(dict(case=name,application=application,labels=labels,mode=mode,policy=pol,loss=k,
              n=ok+diff+conf,can_match=ok,forced=diff,conflict=conf,distinct=clean+uniq+drop,
              different_distinct=uniq,conflict_distinct=drop))
    return out
def verify(save=False):
    rows=[]
    base=ex.load("table-effects.csv")
    basic=ex.load("blind.csv")
    for ar in archives:
        obj=json.loads(input_path(ar).read_bytes())
        for spec,(desc,ledger)in zip(designs(ar),obj,strict=True):
            assert list(spec)==desc
            for row in count(spec,ledger):
                key=row["case"]
                if row["mode"]=="case":
                    prior,=[r for r in base if all(str(row[k])==r[k]for k in
                           ("case","application","labels","policy","loss"))]
                    assert all(str(row[k])==v for k,v in prior.items()),(prior,row)
                else:
                    prior,=[r for r in basic if r["panel"]==key and r["mode"]==row["mode"]
                         and r["left"]=="200"and r["right"]=="300"and r["policy"]==row["policy"]and not r["draw"]]
                    assert row["n"]==4477 and int(prior["changed"+str(row["loss"])])<=row["forced"]
                rows.append(row)
        print("Verified local applications",ar,len(rows),flush=True)
    p=ex.expected/"applications.csv"
    s=io.StringIO()
    w=csv.DictWriter(s,fieldnames=rows[0].keys(),lineterminator="\n")
    w.writeheader();w.writerows(rows)
    b=s.getvalue().encode()
    if save:
        with p.open("xb")as f:f.write(b)
    else:assert b==p.read_bytes()
if __name__=="__main__":verify()
