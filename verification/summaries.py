"""All paper-level arithmetic. Read-only command line, no downloads."""
from pathlib import Path
from fractions import Fraction as F
import itertools as it,collections,sys,csv,io,math,json,hashlib
if __name__=="__main__":sys.path.insert(0,str(Path(__file__).resolve().parent))
import exact as ex
import audit
from matrices import archives,codes,fields,thresholds,policies,enumerate_panels
def tables(name,raw=False):
    return [v for ar in archives for v in audit.get(ar,name)if raw or v["status"]=="ok"]
def totals(group,names):
    if type(names)==str:names=names.split()
    return {k:sum(int(r[k]or 0)for r in group)for k in names}
def group(rows,keys):
    out=collections.defaultdict(list)
    for r in rows:out[tuple(r[k]for k in keys.split())].append(r)
    for k in sorted(out):yield dict(zip(keys.split(),k)),out[k]

def frequency(out):
    diag=tables("conditional",True)
    core=[r for r in diag if r["status"]=="ok"]
    keys=("all aligned totals same_table table_diff aligned_diff aligned_equal "
          "aligned_equal_diff eligible eligible_diff disjoint switch0 switch10 "
          "aligned_switch0 aligned_switch10 untyped_equal_switch0 untyped_equal_switch10 "
          "round1_switch10 round2_switch10 conditional_any strict0 strict1 strict10 strict50 strict100")
    out["table-frequency"]=[dict(head,**totals(q,keys))
          for head,q in group(core,"frame mode policy")]
    out["table-strata"]=[dict(head,**totals(q,keys)) for head,q in
        group([r for r in diag if r["frame"]=="raw"],"archive pool ref status mode policy")]
    out["table-intact"]=[dict(head,**totals(q,keys)) for head,q in
        group([r for r in diag if r["frame"]=="raw" and r["status"]!="ok"],"archive pair_status mode policy")]
    out["table-ontime"]=[dict(head,**totals(q,"all aligned table_diff eligible switch0 switch10 strict0 strict1 strict10 strict50 strict100"))
        for head,q in group(tables("ontime"),"mode policy")]
    census=tables("census")
    out["table-union"]=[dict(head,**totals(q,"all aligned eligible one_triple each0 common_type0 strict0 each1 common_type1 strict1 each10 common_type10 strict10"))
             for head,q in group([r for r in census if r["policy"]=="U"],"mode")]
    over=tables("overlap")
    out["table-two-rules"]=[dict(head,**totals(q,[k for k in over[0] if k.startswith("both")]))
                               for head,q in group(over,"mode")]
    named=tables("named")
    out["table-panels"]=[]
    for flag in ("published","transfer"):
        for family in ("primary","grid"):
            r=[v for v in named if (v["pool"]=="Lin")== (flag=="published")and
               (family=="grid"or(v["left"]=="200"and v["right"]=="300"))]
            for header,q in group(r,"mode policy"):
                out["table-panels"].append(dict(kind=flag,range=family,**header,
                    unique_signatures=len({v["signature"]for v in q}),
                    **totals(q,"all table_diff aligned eligible switch0 switch10 strict0 strict1 strict10 strict50 strict100")))
    by=ex.load("exchange.csv")
    out["table-shortcut"]=[]
    for h,q in group([r for r in by if r["status"]=="ok"],"mode policy"):
        record=dict(h,n=len(q),**totals(q,"matches excl10 gate10"))
        if h["mode"]=="N"or h["policy"].startswith("P"):record["gate10"]=""
        record["actual_excl10"]=sum(F(r["exact"])<=F(1,1000)for r in q)
        out["table-shortcut"].append(record)
    hits=tables("hits")
    out["table-support"]=[]
    for header,q in group(hits,"mode policy"):
        for k in thresholds:
            a=[v for v in q if int(v["strict"+str(k)])]
            out["table-support"].append(dict(header,loss=k,n=len(a),tables=len(set(v["signature"]for v in a)),
                    pools=len(set(v["pool"]for v in a)),panels=len(set((v["pool"],v["mask"])for v in a)),
                    panels_ref=len(set((v["pool"],v["mask"],v["ref"])for v in a))))
    scoped=[r for r in census if r["pool"]in("CoNLL14","Later","Pillars")and r["policy"]=="R"]
    sub=[r for r in scoped if all(x in ("200","233","300")for x in [r["donor"],r["left"],r["right"]])]
    v=totals(sub,"all aligned_switch0 aligned_equal untyped_equal_switch0 strict0")
    assert tuple(v.values())==(76734,60970,1560,198,191)
    part=totals([r for r in scoped if r["mode"]=="N"],"all aligned aligned_switch0 aligned_equal strict0")
    assert tuple(part.values())==(179046,84643,19105,50537,1)
    out["earlier"]=[dict(scope="native",**part),dict(scope="3-by-3",**v)]
    for h,q in group(census,"mode policy"):
        assert sum(int(z["strict0"])for z in q)==sum(r["mode"]==h["mode"]and r["policy"]==h["policy"]for r in hits)
def interval(x,n,alpha=.05):
    # Equal-tailed binomial interval for independent draws within one archive.
    def tail(k,p):
        return math.fsum(math.comb(n,j)*p**j*(1-p)**(n-j)for j in range(k,n+1))
    def solve(k,y):
        a,b=0.,1.
        for _ in range(58):
            p=(a+b)/2
            if tail(k,p)<y:a=p
            else:b=p
        return (a+b)/2
    return (0 if not x else solve(x,alpha/2),
            1 if x==n else solve(x+1,1-alpha/2))
def sampling(out):
    out["table-draws"]=[]
    draws=tables("draws")
    for hdr,rows in group(draws,"archive mode policy"):
        for k in thresholds:
            key="strict"+str(k);m=0;n=0
            for row in rows:
                bit=int(row[key],16);m|=bit;n+=bit.bit_count()
            units=m.bit_count()
            a,b=interval(units,256)
            out["table-draws"].append(dict(hdr,loss=k,comparisons=len(rows)*256,hits=n,
                       draws=256,any=units,lo=f"{a:.7f}",hi=f"{b:.7f}"))
    out["table-samples"]=[]
    for h,rows in group(tables("simulation"),"mode policy"):
        out["table-samples"].append(dict(h,**totals(rows,"all aligned eligible switch0 switch10 strict0 strict1 strict10 strict50 strict100")))
    sims=tables("simulation",True);allrows=tables("draws",True)
    assert len(sims)==len(allrows)
    for s,z in zip(sims,allrows):
        for k in list(s)[list(s).index("all"):]:
            assert (s[k]=="")== (z[k]=="")
            if s[k]:assert int(s[k])==int(z[k],16).bit_count()

def actions(out):
    pair=ex.load("common-pairs.csv");seven=ex.load("common-seven.csv")
    out["table-decisions"]=[]
    for h,z in group(seven,"mode policy"):
        for kind in ("published","transfer","all"):
            def keep(a):return kind=="all"or(kind=="published")== (a["pool"]=="Lin")
            t=[r for r in z if keep(r)]
            p=[r for r in pair if r["left"]=="200"and r["right"]=="300"and keep(r)
                     and r["mode"]==h["mode"]and r["policy"]==h["policy"]]
            assert len(p)==len(t)
            for k in thresholds:
                def count(rows,a):return sum(F(r[a])<=F(k,10000) for r in rows)
                out["table-decisions"].append(dict(h,kind=kind,loss=k,n=len(p),
                     local=count(p,"local"),freeze_old=count(p,"freeze_old"),
                     freeze_new=count(p,"freeze_new"),both=count(p,"cost"),seven=count(t,"cost")))
    out["published-plans"]=[];out["table-published"]=[]
    for r in seven:
        if r["pool"]!="Lin"or r["policy"]!="R":continue
        token=r["panel"];names=ex.archive("BEA")["pools"]["Lin"]
        p,=[v for v in pair if (v["pool"],v["mode"],v["policy"],v["panel"],v["left"],v["right"])==
                  ("Lin",r["mode"],"R",token,"200","300")]
        out["table-published"].append(dict(panel=token,mode=r["mode"],freeze_old=p["freeze_old"],
             both=p["cost"],seven=r["cost"],seven_loss_percent=f"{float(F(r['cost']))*100:.6f}"))
        for t,v in zip(ex.labels,r["plan"].split(),strict=True):
            out["published-plans"].append(dict(panel=token,mode=r["mode"],type=t,provider=names[int(v)]))
    sums=ex.load("blind.csv")
    out["table-blind"]=[dict(h,**totals(q,"changed0 changed10 stable0 stable10 both0 both10"))for h,q in
      group([v for v in sums if v["draw"]==""and v["left"]=="200"and v["right"]=="300"],"panel mode policy")]
def provenance(out):
    from focal_source import cases,case
    out["table-effects"]=[];out["table-exhibits"]=[];out["table-components"]=[]
    for k,items in cases.items():
        v=json.loads((ex.data/("fresh-"+k+".json")).read_bytes())
        out["table-effects"].extend(v["results"])
        for s,*_ in items:
            z=case(s)
            m,groups=ex.analyze(z,True)
            all_=ex.switches(m,groups)
            def show(x):return " ".join(ex.labels[t]+"="+str(q)for t,q in x.items())
            lookup=ex.archive(k)["pools"][z["pool"]]
            base=dict(case=s,archive=k,pool=z["pool"],ref=z["ref"],mask=z["mask"],
                      members=" ".join(lookup[i]for i in ex.decode(z["mask"])),
                      draw=z.get("draw",""),mode=z["mode"],donor=z["donor"],left=z["left"],right=z["right"])
            for p,(l,r) in groups.items():
                forced=ex.switches(m,{p:(l,r)})
                out["table-exhibits"].append(dict(base,policy=p,la=l.h,lp=l.p,ra=r.h,rp=r.p,G=l.g,
                     left_unique=int(l.unique),right_unique=int(r.unique),left_optima=l.nopt,right_optima=r.nopt,
                     real_thresholds=show(forced),union_thresholds=show(all_)))
                for t in forced:
                    for u in l.detail(t):
                        a,b=l.detail(t)[u];x,y=r.detail(t)[u]
                        out["table-components"].append(dict(case=s,policy=p,tag=ex.labels[t],
                             provider=lookup[u]if u<m else "empty",H0=a,P0=b,H1=x,P1=y,
                             best0=int(u in l.allowed[t]),best1=int(u in r.allowed[t]),
                             loss0=str(l.losses(t)[u]),loss1=str(r.losses(t)[u])))
            for a in v["checks"]:
                if a["case"]!=s:continue
                for w,u in enumerate(ex.decode(z["mask"])):
                    h,p=a["individual"][w]
                    for side in (0,1):
                        g,tab=ex.count(k,z["pool"],int(z["ref"])-1,z.get("draw",""),
                          codes.index(z["donor"]if z["mode"]!="N"else z[["left","right"][side]]),
                          codes.index(z[["left","right"][side]]),False)
                        assert (h,p)==tuple(map(sum,zip(*tab[u])))
        for head,rows in group(v["results"],"case application labels policy"):
            prev=math.inf
            for z in sorted(rows,key=lambda t:t["loss"]):
                assert sum(z[a]for a in ["forced","can_match","conflict"])==z["n"]
                assert z["forced"]<=prev and z["different_distinct"]<=z["forced"]
                prev=z["forced"]
    check,=[r for r in ex.load("blind.csv") if r["draw"]=="149"and r["policy"]=="PO"and r["panel"]=="C2"]
    effects=[r for r in out["table-effects"] if r["case"]=="sample"and r["policy"]=="PO"and r["application"]=="Blind"]
    for r in effects:
        assert r["forced"]>=int(check[("changed"if r["labels"]=="fixed"else "stable")+str(r["loss"])])
    rec=json.loads((ex.data/"rendered.json").read_bytes())
    assert all(u["H_P_G"]==[[34,100,2441]]*2 for u in rec["evaluation"][0])
    assert rec["changed"]==next(z["forced"] for z in out["table-effects"]
        if (z["case"],z["policy"],z["labels"],z["loss"])==("native","PO","follow",0))
def discrepancy(out):
    info=json.loads((ex.data/"published.json").read_bytes())
    report=[]
    for v in range(7):
        g,tab=ex.count("BEA","Pillars",0,"",v,v,False)
        for u,name in enumerate(ex.archive("BEA")["pools"]["Pillars"]):
            h,p=map(sum,zip(*tab[u]))
            vals=[round(1000*f)for f in (F(h,p),F(h,g),F(5*h,4*p+g))]
            row=dict(version=codes[v],provider=name,H=h,P=p,G=g)
            for source in ("repository","paper"):
                claim=info[source][name]
                for key,a,b in zip(("P","R","F"),vals,claim):
                    row["replay_"+key]=f"{a/10:.1f}";row[source+"_"+key]=f"{b/10:.1f}"
                row[source+"_diff"]=sum(a!=b for a,b in zip(vals,claim))
            report.append(row)
    assert sum(z["repository_diff"]for z in report[:7])==10
    out["display-check"]=report
def run(save=False):
    out={}
    frequency(out);sampling(out);actions(out);provenance(out);discrepancy(out)
    for name,rows in out.items():
        p=ex.expected/(name+".csv")
        b=audit.encode(rows)
        if save:
            with p.open("xb")as g:g.write(b)
        else:assert b==p.read_bytes(),name
        print(p.name,len(rows),hashlib.sha256(b).hexdigest()[:16])
if __name__=="__main__":run()
