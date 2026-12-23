"""Regenerate the anonymous application classes. Access to pinned public
prediction files and local ERRANT installations is optional, for research only.
"""
from pathlib import Path
import sys,collections,gzip,json,itertools,argparse
from concurrent.futures import ThreadPoolExecutor
if __name__=="__main__":sys.path.insert(0,str(Path(__file__).resolve().parent))
import frame as v
from frame import ex,cc,fs,db,raw

def inputs(k,pools,todo,ri):
    if k=="CoNLL":
        x,a,r,_=fs.inputs(k)
        return x,a,r
    assert k in ("Wiki-test","Wiki-dev","FCE-dev")
    stem="data/"+k.split("-")[1]+"/"+k.split("-")[0].lower()+"/"
    want=sorted(set(pools[pool][u]for pool,u in todo))
    names=["source"]+want+["ref"+str(i)for i in ri]
    files=db.multi("GMEG",[stem+n for n in names])
    def tok(n):return db.tokens(files[stem+n])
    return tok("source"),{p:{n:tok(n)for n in want}for p,u in todo},{i:tok("ref"+str(i))for i in ri}

def extract(cfg,group,k):
    A=ex.archive(group);labels=A["pools"]
    todo=collections.defaultdict(set)
    ri=set()
    for _,r in v.hits(group):
        if k==group:ri.add(int(r["ref"])-1)
        for u in ex.decode(r["mask"]):
            todo[r["pool"],u].update(v.sides(r)[:2 if k==group else 1])
    xx,pools,refs=inputs(k,labels,todo,sorted(ri))
    assert set(refs)==ri
    texts={col:pools[col[0]][labels[col[0]][col[1]]]for col in todo}
    for r,items in refs.items():
        todo["ref",r].add((0,0))
        texts["ref",r]=items
    assert len(xx)==ex.archive(k)["n"]and all(len(z)==len(xx)for z in texts.values())
    def pack(nn):
        payload=[]
        for ii,x in enumerate(xx):
            payload.append([x,list(dict.fromkeys(texts[q][ii]for q in nn))])
        return payload
    result={}
    def job(code,cols,donor=None):
        payload=pack(cols)
        d=dict(pairs=payload,versions=cc.triple(cc.codes[code]))
        if donor is not None:
            d["coordinates"]=[]
            for ii,(_,ys)in enumerate(payload):
                choices={texts[c][ii]:[line[:4]for line in result[donor,donor,c][ii]]for c in cols}
                d["coordinates"].append([choices[y]for y in ys])
        x=cc.run_worker(cfg,cc.codes[code],cc.encode(d))
        assert len(x)==len(xx)
        for c in cols:
            items=[]
            for ii,(t,targets)in enumerate(payload):
                u=targets.index(texts[c][ii])
                ed=x[ii][u]
                if donor is not None:
                    ed=[row[:4]+[label]for row,label in zip(result[donor,donor,c][ii],ed,strict=True)]
                assert db.restore(t,cc.decode(ed,texts[c][ii]))==texts[c][ii]
                items.append(ed)
            result[code if donor is None else donor,code,c]=items
        print("fresh",k,code,"native"if donor is None else "import",len(cols),len(xx),flush=True)
    with ThreadPoolExecutor(max_workers=3)as pool:
        jobs=[]
        for i in range(7):
            rows=[c for c in todo if (i,i)in todo[c]]
            if rows:jobs.append(pool.submit(job,i,rows))
        for w in jobs:w.result()
        jobs=[]
        for d in range(7):
            for i in range(7):
                rows=[c for c in todo if d!=i and (d,i)in todo[c]]
                if rows:jobs.append(pool.submit(job,i,rows,d))
        for w in jobs:w.result()
    encoded={(d,j,col):[cc.decode(z,y)for z,y in zip(val,texts[col],strict=True)]
             for (d,j,col),val in result.items()}
    return xx,encoded,{r:encoded[0,0,("ref",r)]for r in refs}

def evidence(cfg,k,fit):
    """Verify numeric records used by every fit and retain groups of
    providers proposing one identical hit under different proposed labels."""
    xs,typed,refs=fit
    a=ex.archive(k)
    nr=len(a["refs"][0])
    tag={n:i for i,n in enumerate(db.tags)}
    checked=0
    groups={}
    repeated=[]
    def score(tasks,truth):
        actual=cc.run_worker(cfg,"200",cc.encode(tasks),"scorer_worker.py")
        assert list(itertools.chain.from_iterable(actual))==truth
        tasks.clear()
        truth.clear()
    for r,ref in sorted(refs.items()):
        for i,edits in enumerate(ref):
            assert len(edits)==a["refs"][i][r]
            assert len(edits)==len({z[:3]for z in edits})
        gold=[{z[:3]:tag[z[3]]for z in edits}for edits in ref]
        todo=collections.defaultdict(set)
        for _,row in v.hits(k):
            if int(row["ref"])!=r+1:continue
            for d,j in v.sides(row):
                todo[d,j,row["pool"]].update(ex.decode(row["mask"]))
        tasks=[];truth=[]
        for (d,j,pool),us in sorted(todo.items()):
            seen=collections.Counter()
            extra=collections.Counter()
            for i,refmap in enumerate(gold):
                props=[]
                ref_freq=collections.Counter(refmap.values())
                hits=collections.defaultdict(list)
                for u in sorted(us):
                    edits=typed[d,j,(pool,u)][i]
                    # Retain repeated unmatched proposals. Credited keys
                    # must occur once in this input-system comparison.
                    freq=collections.Counter(z[:3]for z in edits)
                    assert all(n==1 or key not in refmap for key,n in freq.items())
                    extra[u]+=len(edits)-len(freq)
                    props.append(fs.m2(xs[i],edits))
                    test=[]
                    for z in edits:
                        h=refmap.get(z[:3],-1)
                        t=tag[z[3]]
                        test.append((h,t))
                        if h>=0:hits[z[:3]].append((u,t))
                    pos=a["rows"][i][a["order"][pool][u]]
                    oracle=[a["edits"][m]for m in a["patterns"][pos][d]]
                    assert sorted(test)==sorted((z[r],z[nr+j])for z in oracle)
                    tab=collections.defaultdict(lambda:[0,0,0])
                    for t,n in ref_freq.items():tab[db.tags[t]][2]=n
                    n=0
                    for h,t in test:
                        if h<0:tab[db.tags[t]][1]+=1
                        else:
                            tab[db.tags[h]][0]+=1
                            tab[db.tags[h]][2]-=1
                            n+=1
                    truth.append([n,len(test)-n,len(refmap)-n,dict(tab)])
                    checked+=1
                tasks.append([fs.m2(xs[i],ref[i]),props])
                if len(truth)>=20000:score(tasks,truth)
                for val in hits.values():
                    if len({t for u,t in val})>1:seen[tuple(val)]+=1
            groups[(r,d,j,pool)]=sorted(seen.items())
            repeated.extend([[r,d,j,pool,u,n]for u,n in sorted(extra.items())if n])
        if tasks:score(tasks,truth)
    print("Verified input-provider records",checked,flush=True)
    return [[key,groups[key]]for key in sorted(groups)],checked,repeated

def book(row,kind,models,applied,seen,pats):
    xs,typed,_=applied
    pool=row["pool"]
    ix=ex.decode(row["mask"])
    sides=v.sides(row)
    if kind!="follow":sides=(sides[0],)*2
    costs=[[fs.loss(pair[k],10)for pair in models.values()]for k in (0,1)]
    counts=collections.Counter();new=collections.Counter()
    for i,x in enumerate(xs):
        codes={};record=[]
        for side,pair in enumerate(sides):
            layout,options=raw.layouts(i,pool,ix,typed,pair,models,side)
            results=[]
            for plan in raw.options(layout,costs[side]):
                y=raw.material(x,[e for l,j in enumerate(plan)for e in options[l][j]])
                results.append((plan,-1 if y is None else codes.setdefault(y,len(codes))))
            assert results
            record.append((layout,tuple(results)))
        idx=pats.setdefault(tuple(record),len(pats))
        counts[idx]+=1
        if x not in seen:new[idx]+=1
        seen.add(x)
    return [(i,counts[i],new[i])for i in sorted(counts)]

def make(cfg,k,save=False):
    v.check()
    assert k in v.archives and v.hits(k)
    fit=extract(cfg,k,k)
    groups,checked,extra=evidence(cfg,k,fit)
    other=extract(cfg,k,"Wiki-dev")if k=="Wiki-test"else None
    pats={}
    tables=[]
    for n,(line,row,target,kind)in enumerate(v.specs(k),1):
        tab=v.models(row,kind)
        applied=fit if target=="fit"else other
        used=set()if target=="fit"else set(fit[0])
        hist=book(row,kind,tab,applied,used,pats)
        tables.append([line,target,kind,hist])
        if n%40==0:print(k,n,"applications",len(pats),"local patterns",flush=True)
    payload=cc.encode(dict(pats=list(pats),tables=tables,shared=groups,checked=checked,extra=extra))+b"\n"
    dest=v.path(k)
    if save:
        with dest.open("xb")as f:f.write(gzip.compress(payload,compresslevel=7,mtime=0))
    assert gzip.decompress(dest.read_bytes())==payload
    print(k,"saved"if save else"verified",len(tables),"applications",len(pats),
          "patterns",len(payload),"decoded bytes",flush=True)

if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config",required=True,type=Path)
    parser.add_argument("--noncommercial-research",action="store_true",required=True)
    parser.add_argument("archive",choices=[k for k in v.archives if v.hits(k)])
    o=parser.parse_args()
    make(json.loads(o.config.read_text("utf-8-sig")),o.archive)
