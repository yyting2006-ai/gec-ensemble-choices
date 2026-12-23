"""Optional blind consequence replay. No source or target strings leave memory."""
import json,sys,collections,itertools
from pathlib import Path
if __name__=="__main__":sys.path.insert(0,str(Path(__file__).resolve().parent))
import collect as cc
from source_data import get_lin,tags,lin,get_archive,read_m2

panels={"C1":(0,1),"C2":(0,2),"C3":(1,2),"C4":(0,1,2)}
def loc(row):
    corr=0;seq=[]
    for a,b,y,label in row:
        seq.append([a,b,a+corr,a+corr+len(y)])
        corr+=len(y)-(b-a)
    return seq
def relabel(cfg,xs,cols,typed):
    v=[];coords=[];ix=[];variants=[]
    for i,x in enumerate(xs):
        cover={};slots=[]
        for sysname in lin:
            y=cols[sysname][i];c=loc(typed[sysname][i])
            if y in cover:assert cover[y]==c
            else:cover[y]=c
            slots.append(list(cover).index(y))
        v.append((x,list(cover)));coords.append(list(cover.values()))
        ix.append(slots)
    def fresh(k):
        d=cc.encode(dict(versions=cc.triple(k),pairs=v,coordinates=coords))
        h=cc.run_worker(cfg,k,d)
        print("blind audit",k,len(h),flush=True)
        return h
    with cc.ThreadPoolExecutor(max_workers=2)as ex:
        a,b=list(ex.map(fresh,["200","300"]))
    for i,positions in enumerate(ix):
        vals=[]
        for m,u in enumerate(positions):
            original=[e[3]for e in typed[lin[m]][i]]
            assert original==a[i][u] and len(original)==len(b[i][u])
            vals.append([(tags.index(q),tags.index(z))for q,z in zip(original,b[i][u])])
        variants.append(vals)
    return variants
def build(cfg):
    train,cols,edits,raw=get_lin()
    x,y,e,_=get_lin(True)
    assert len(x)==4477 and len(train)==4384 and len(set(x))==4433
    seen=set(train)
    fresh=[]
    for row in x:
        fresh.append(int(row not in seen));seen.add(row)
    vv=relabel(cfg,x,y,e)
    single={}
    for key,sel in panels.items():
        active=collections.Counter()
        for i,row in enumerate(x):
            proposed=[z for m in sel for z in vv[i][m]]
            t={u for u,_ in proposed}
            if len(t)!=1:continue
            label=t.pop()
            stable=int(all(u==v for u,v in proposed))
            texts=[row]+[y[lin[m]][i]for m in sel]
            classes=tuple(texts.index(o)for o in texts)
            active[label,stable,fresh[i],classes]+=1
        single[key]=[[t,h,u,list(c),cnt]for (t,h,u,c),cnt in sorted(active.items())]
    gold,gold_eds,unk=read_m2(get_archive("gold")["gold"])
    assert gold==train and unk==171
    w=relabel(cfg,train,cols,edits)
    facts=[]
    # All pairs with identical proposal keys, including false positives.
    for i,ref in enumerate(gold_eds):
        d=collections.defaultdict(list)
        for m,n in enumerate(lin):
            for a,t in zip(edits[n][i],w[i][m],strict=True):d[a[:3]].append((m,t))
        hits={a[:3]for a in ref}
        for k,v in d.items():
            if len(v)>1 and len(set(z for _,z in v))>1:
                facts.append([i,int(k in hits),[[m,h,p]for m,(h,p)in v]])
    devtxt=set(train)
    return dict(total=len(x),distinct=len(set(x)),repeated_source=sum(o in devtxt for o in x),
                fresh=sum(fresh),isolated=single,training_type_disagreements=facts)
if __name__=="__main__":
    import argparse
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--config",type=Path,required=True)
    p.add_argument("--noncommercial-research",action="store_true",required=True)
    a=p.parse_args()
    assert build(json.loads(a.config.read_text("utf-8-sig")))==json.loads((cc.here/"data/blind.json").read_bytes())
    print("Blind application strata verified.")
