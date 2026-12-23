"""Optional derivation of the local equivalence classes from the public texts.
No token, span, input identifier or string hash enters the distributed records.
"""
from pathlib import Path
from collections import Counter,defaultdict
import sys, json, itertools
if __name__=="__main__":sys.path.insert(0,str(Path(__file__).resolve().parent))
import application as app
from application import fs,ex
from focal_source import db,cc

def layouts(i,pool,ix,ann,pair,models,s):
    by=defaultdict(dict)
    for u in ix:
        items=ann[(*pair,(pool,u))][i]
        assert all(a[:2]<=b[:2]for a,b in zip(items,items[1:]))
        for o,(a,b,repl,t)in enumerate(items):
            by[ex.labels.index(t)].setdefault(u,[]).append((a,b,repl,u,o))
    active=sorted({u for l in models.values()for u,h,p in l[s].rows[0]})
    rows=[];mapping=[]
    for t,d in sorted(by.items()):
        # A provider absent for this type here yields exactly the empty edit set.
        opts={}
        for u in active:
            v=tuple(d.get(u,[]))
            opts[v]=opts.get(v,0)|(1<<u)
        rows.append((t,tuple(opts.values())))
        mapping.append(list(opts))
    return tuple(rows),mapping
def options(layout,costs):
    terms={}
    for cap,data in costs:
        lists=[]
        for t,parts in layout:
            g={}
            for u,w in data[t].items():
                j,=[j for j,v in enumerate(parts)if v&(1<<u)]
                g[j]=min(g.get(j,w),w)
            lists.append(list(g.items()))
        def visit(d,room,key):
            if d==len(lists):
                terms[key]=1
                return
            for j,w in lists[d]:
                if w<=room:visit(d+1,room-w,key+(j,))
        visit(0,cap,())
    return sorted(terms)
def material(x,edits):
    # Edit order breaks ties within provider. A possible conflict is discarded.
    ordered=sorted(edits,key=lambda a:(a[0],a[1],a[4],a[3]))
    for j,(a,b,_,u,_) in enumerate(ordered):
        for c,d,_,v,_ in ordered[j+1:]:
            if c>b:break
            if u==v:continue
            if b>c or (a==b or c==d):return None
    out=[];cursor=0
    for i,j,c,u,o in ordered:
        assert cursor<=i<=j<=len(x)
        out.extend(x[cursor:i]);out.extend(c)
        cursor=j
    out.extend(x[cursor:])
    return tuple(out)
def ledger(spec,raw,applied):
    name,target,mech,mode,rules,limit=spec
    models=app.fits(name,mode,rules)
    xs,typed,_=applied
    if mode=="case":
        pool,ix,_,train=fs.layout(name)
        sides=((train[0][0],train[0][0]),)*2 if mech=="fixed"else train
    else:
        pool,ix="Lin",app.blind.panels[name]
        sides=((0,0),)*2
    if target=="fit":
        row=fs.case(name)
        rng=ex.ids(row["archive"],row.get("draw",""))
        seen=set()
    else:
        rng=range(len(xs))
        seen=set(raw[0])
    universe=Counter();clean=Counter()
    costs=[[fs.loss(model[k],limit)for model in models.values()]for k in (0,1)]
    for i in rng:
        labels={}
        lines=[]
        for s,pair in enumerate(sides):
            p,items=layouts(i,pool,ix,typed,pair,models,s)
            records=[]
            for plan in options(p,costs[s]):
                edits=[e for r,j in enumerate(plan)for e in items[r][j]]
                y=material(xs[i],edits)
                code=-1 if y is None else labels.setdefault(y,len(labels))
                records.append((plan,code))
            assert records
            lines.append((p,tuple(records)))
        key=tuple(lines)
        universe[key]+=1
        if xs[i]not in seen:clean[key]+=1
        seen.add(xs[i])
    return [[universe[t],clean[t],t]for t in sorted(universe)]
def make(cfg,k,save=False):
    assert k in app.archives
    fit=fs.extract(cfg,k)
    raw={"fit":fit}
    if k=="BEA":
        bx,q,ee,_=db.get_lin(True)
        blind=fs.extract(cfg,"Blind")
        assert blind[0]==bx
        # These additional C fits only use the released fixed test annotations.
        blind[1][(0,0,("Lin",1))]=ee["kakao"]
        raw["Blind"]=blind
    elif k=="Wiki-test":raw["Wiki-dev"]=fs.extract(cfg,"Wiki-dev")
    results=[]
    for spec in app.designs(k):
        data=ledger(spec,fit,raw[spec[1]])
        vals=app.count(spec,data)
        print(k,spec[0:4],"classes",len(data),"messages",len(vals),"last",vals[-1]["forced"],flush=True)
        results.append([spec,data])
    b=cc.encode(results)+b"\n"
    p=app.input_path(k)
    if save:
        with p.open("xb")as f:f.write(b)
    else:assert p.read_bytes()==b
    print("Verified codebooks",k,len(b),flush=True)
if __name__=="__main__":
    import argparse
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config",required=True,type=Path)
    parser.add_argument("--noncommercial-research",action="store_true",required=True)
    parser.add_argument("archive",choices=app.archives)
    a=parser.parse_args()
    make(json.loads(a.config.read_text("utf-8-sig")),a.archive)
