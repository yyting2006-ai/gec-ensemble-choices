"""Additional tabulations of the fixed evidence frames and exact solution sets."""
import sys, itertools, collections
from pathlib import Path
if __name__=="__main__":sys.path.insert(0,str(Path(__file__).resolve().parent))
import audit, exact as ex
from summaries import tables,group,totals
def create():
    out={}
    raw=[r for r in tables("conditional")if r["mode"]!="X"and r["frame"]=="raw"]
    keys="all aligned table_diff eligible eligible_diff switch0 strict0 strict1 switch10 strict10 strict50 strict100"
    out["by-release"]=[dict(header,**totals(q,keys))for header,q in group(raw,"mode policy left right")]
    out["by-pool"]=[dict(header,**totals(q,keys))for header,q in group(raw,"mode policy archive pool")]
    out["by-size"]=[dict(header,**totals(q,"all eligible eligible_diff strict0 strict10 strict50 strict100"))
         for header,q in group([r for r in tables("sizes")if r["mode"]!="X"],"mode policy size")]
    optimal=[r for r in ex.load("optimal-sets.csv")if r["status"]=="ok"]
    sets=[]
    for header,grouped in group(optimal,"mode policy"):
        for pop in ("grid","endpoints"):
            selected=[r for r in grouped if pop=="grid"or(r["left"],r["right"])==("200","300")]
            row=totals(selected,"eligible eligible_diff same common_changed only_null strict0 both_positive")
            row["same_changed_table"]=row["same"]-(row["eligible"]-row["eligible_diff"])
            assert row["same_changed_table"]>=0
            assert row["eligible_diff"]==sum(row[n]for n in ("same_changed_table","common_changed","only_null","strict0"))
            assert row["strict0"]>=row["both_positive"]
            sets.append(dict(header,range=pop,**row))
    out["by-set"]=sets
    hits=[r for r in tables("hits")if r["mode"]!="X" and r["strict10"]=="1"]
    out["survivors"]=[]
    for header,q in group(hits,"mode policy archive pool ref mask signature"):
        m=q[0]
        prov=ex.archive(m["archive"])["pools"][m["pool"]]
        providers=" ".join(prov[x]for x in ex.decode(m["mask"]))
        ty=" ".join(ex.labels[j]for j in ex.decode(m["types10"]))
        assert all(v["types10"]==m["types10"]for v in q)
        out["survivors"].append(dict(header,providers=providers,types=ty,multiplicity=len(q),
             versions=" ".join(x["left"]+"-"+x["right"]for x in q)))
    return out
def run(save=False):
    out=create()
    for key,rows in out.items():
        p=ex.expected/(key+".csv")
        b=audit.encode(rows)
        if save:
            with p.open("xb")as f:f.write(b)
        else:assert p.read_bytes()==b
        print(key,len(rows))
if __name__=="__main__":run()
