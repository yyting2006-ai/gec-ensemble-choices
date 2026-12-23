"""Find one assignment for several type-based F0.5 count tables. Offline only."""
import sys, json, argparse, itertools
from fractions import Fraction as F
from pathlib import Path
if __name__=="__main__":sys.path.insert(0,str(Path(__file__).resolve().parent))
import exact as ex, robust as rb
assert __debug__, "Run Python without -O"
def require(ok,message):
    if not ok:raise ValueError(message)
def distinct(values):
    return isinstance(values,list)and len(values)>0 and all(
          type(k)is str and k.strip()for k in values) and len(values)==len(set(values))
def parse(pairs):
    require(len(pairs)==len(dict(pairs)),"duplicate JSON object key")
    return dict(pairs)
def demo():
    labels=["2.0.0","2.2.3","2.3.0","2.3.1","2.3.2","2.3.3","3.0.0"]
    key="Lin"
    obj={"types":ex.labels,"providers":ex.archive("BEA")["pools"][key][1:],
         "allow_abstention":False,"tables":[]}
    for j,name in enumerate(labels):
        g,M=ex.count("BEA",key,0,"",j,j,False)
        obj["tables"].append({"name":name,"G":g,
                "rows":[[list(M[v][i])for v in (1,2)]for i in range(len(ex.labels))]})
    return obj
def prepare(doc):
    require(type(doc)is dict and set(doc)=={"types","providers","allow_abstention","tables"},
            "expected types, providers, allow_abstention and tables")
    labels,providers,opt,raw=(doc[k]for k in ("types","providers","allow_abstention","tables"))
    require(distinct(labels) and distinct(providers),"types and providers need unique nonempty names")
    require(type(opt)is bool,"allow_abstention must be true or false")
    require(type(raw)is list and len(raw)>=1,"no tables")
    n=len(providers)
    worlds=[]
    for tb in raw:
        require(type(tb)is dict and set(tb)=={"name","G","rows"},"each table requires name, G and rows")
        require(type(tb["G"])is int and tb["G"]>0,"expected positive integer reference total")
        require(type(tb["rows"])is list and len(tb["rows"])==len(labels),"one row per type")
        rows=[]
        for row in tb["rows"]:
            require(type(row)is list and len(row)==n,"one cell per provider")
            require(all(type(x)is list and len(x)==2 and all(type(w)is int for w in x)
                     and 0<=x[0]<=x[1] for x in row),"cells need integer [hits, proposals] with 0 <= hits <= proposals")
            opts=tuple((v,*x)for v,x in enumerate(row))
            rows.append(opts+(((n,0,0),)if opt else ()))
        require(all(sum(row[v][1]for row in rows)<=tb["G"]for v in range(n)),
                "provider exceeds G hits across types")
        m=ex.Hull(tb["G"],tuple(rows))
        require(m.q>0,"zero optimum. Remove this uninformative environment before using relative regret")
        worlds.append(m)
    require(distinct([w["name"]for w in raw]),"table names must be unique and nonempty")
    return worlds
def solve(doc,limit=F(1,1000)):
    require(isinstance(limit,F) and 0<=limit<=1,"relative tolerance must be a fraction between 0 and 1")
    models=prepare(doc)
    providers=doc["providers"]+[None]
    labels=doc["types"]
    # Exact numerical duplicates can share the same representative.
    distinct_models=list({(ob.g,ob.rows):ob for ob in models}.values())
    cost,z,steps,width=rb.optimize(distinct_models)
    rows=[]
    losses=[]
    for tb,obj in zip(doc["tables"],models,strict=True):
        h,p=(sum(c)for c in zip(*(obj.detail(j)[u]for j,u in enumerate(z))))
        ratio=F(5*h,4*p+obj.g)
        regret=1-ratio/obj.q
        losses.append(regret)
        rows.append(dict(name=tb["name"],optimal_F=str(obj.q),one_optimal_triple=[obj.h,obj.p,obj.g],
                  unique_optimal_counts=obj.unique,chosen_F=str(ratio),chosen_triple=[h,p,obj.g],
                  loss=str(regret),loss_percent=round(float(regret*100),8)))
    assert cost==max(losses)
    conflicts=[];real=[]
    for j,t in enumerate(labels):
        sets=[{v for v,x in w.losses(j).items()if x<=limit}for w in models]
        if not set.intersection(*sets):
            conflicts.append(t)
            if all(len(providers)-1 not in vs for vs in sets):real.append(t)
    assert not conflicts or cost>limit
    return dict(minimum_worst_loss=str(cost),minimum_percent=round(float(cost*100),8),
                requested_loss=str(limit),attainable=cost<=limit,
                types_with_no_shared_choice=conflicts,types_requiring_different_real_providers=real,
                assignment={t:providers[v]for t,v in zip(labels,z,strict=True)},tables=rows)
def main():
    p=argparse.ArgumentParser(description=__doc__)
    g=p.add_mutually_exclusive_group()
    g.add_argument("--input",type=Path,help="count-table JSON. Default is C3, complete extraction, seven environments")
    g.add_argument("--example",action="store_true",help="print example input and exit")
    p.add_argument("--loss",default="1/1000",help="relative loss as a fraction or decimal. Default 1/1000")
    a=p.parse_args()
    try:
        doc=json.loads(a.input.read_text("utf-8-sig"),object_pairs_hook=parse)if a.input else demo()
        out=doc if a.example else solve(doc,F(a.loss))
    except (OSError,ValueError,ZeroDivisionError)as e:p.error(str(e))
    print(json.dumps(out,ensure_ascii=True,indent=2))
if __name__=="__main__":main()
