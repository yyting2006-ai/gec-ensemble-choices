"""Optional fresh reconstruction of the named cases and string lower bounds.
Only numerical summaries leave this process. No exported target tokens.
"""
import sys,json,itertools,collections,functools,hashlib
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
if __name__=="__main__":sys.path.insert(0,str(Path(__file__).resolve().parent))
import collect as cc
import exact as ex
import source_data as db
# Case id, mask, one-indexed reference, interpolation, releases, example policy.
cases={
 "CoNLL":[("legacy","CoNLL14",12,2,"N",1,6,"R"),
          ("native","CoNLL14",1032,1,"N",1,6,"PO"),
          ("modern","SEEDA",2136,1,"F",0,1,"PO"),
          ("adverb1","SEEDA",1962,1,"F",0,2,"PO"),
          ("adverb2","SEEDA",1772,1,"F",0,2,"PO")],
 "Wiki-test":[("wikiR","Wiki-test",25,1,"F",0,1,"R"),
              ("wikiPO","Wiki-test",9,3,"X",2,6,"PO")],
 "BEA":[("sample","Lin",5,1,"F",0,6,"PO")]
}
def original(which):
    return next((k,v)for k,w in cases.items()for v in w if v[0]==which)
@functools.lru_cache(None)
def case(which):
    k,(s,p,mask,r,mode,i,j,pol)=original(which)
    don=0 if mode!="N"else -1
    row=dict(archive=k,pool=p,mask=str(mask),ref=str(r),mode=mode,
          donor=cc.codes[don]if don>=0 else "-",left=cc.codes[i],right=cc.codes[j],policy=pol)
    term="hits"
    if k=="BEA":row["draw"]="149";term="sample_hits"
    match,=[z for z in ex.load(k+"-"+term+".csv")if all(z[t]==v for t,v in row.items())]
    ex.certify(match)
    return match
def m2(x,ed):
    def line(a,b,c,t):
        return "A %s %s|||%s|||%s|||REQUIRED|||-NONE-|||0"%(a,b,t," ".join(c))
    return "S "+" ".join(x)+"".join("\n"+line(*e)for e in ed)

def inputs(k):
    if k=="BEA":
        x,y,t,stats=db.get_lin()
        ref,ann,n=db.read_m2(db.get_archive("gold")["gold"])
        assert ref==x and n==171
        return x,{"Lin":y},{},ann
    if k=="Blind":
        x,y,t,stats=db.get_lin(True)
        return x,{"Lin":y},{},None
    if k=="CoNLL":
        rr={};raw=db.get_archive("ann")
        for j,key in enumerate(sorted(raw)):
            s,e,_=db.read_m2(raw[key],True)
            assert not rr or s==x
            x=s
            rr[j]=[db.restore(u,sorted(v,key=lambda a:a[:2]))for u,v in zip(x,e,strict=True)]
        assert db.tokens(db.gh("SEEDA","outputs/all/INPUT.txt"))==x
        a=db.get_archive("systems")
        col={"CoNLL14":{n:db.tokens(a[n])for n in db.old}}
        b=db.multi("SEEDA",sorted(n for n in db.info["SEEDA"]["files"] if not n.endswith("INPUT.txt")))
        col["SEEDA"]={n[12:-4]:db.tokens(s)for n,s in b.items()}
        return x,col,rr,None
    assert k in ("Wiki-test","Wiki-dev")
    v="data/"+k.split("-")[-1]+"/wiki/"
    names=["amu","marian","nus","source"]+([] if k=="Wiki-dev"else["ref0","ref2"])
    z=db.multi("GMEG",[v+t for t in names])
    return db.tokens(z[v+"source"]),{"Wiki-test":{n:db.tokens(z[v+n])for n in names[:3]}},{
              int(n[-1]):db.tokens(z[v+n])for n in names if n.startswith("ref")},None
def extract(cfg,k):
    group={"Blind":"BEA","Wiki-dev":"Wiki-test"}.get(k,k)
    xx,pools,refs,provided=inputs(k)
    A=ex.archive(group)
    labels=A["pools"]
    todo=collections.defaultdict(set)
    assert all(list(pools[p])==labels[p]for p in pools if p!="Wiki-test")
    for s,p,mask,r,mode,i,j,pol in cases[group]:
        for u in ex.decode(mask):
            if mode=="N":todo[p,u].update([(i,i),(j,j)])
            else:todo[p,u].update([(0,0),(0,i),(0,j)])
    texts={col:pools[col[0]][labels[col[0]][col[1]]]for col in todo}
    assert all(len(v)==len(xx)for v in texts.values())
    for r,col in refs.items():
        todo["ref",r].add((0,0));texts["ref",r]=col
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
    rr={0:provided}if provided is not None else {r:encoded[0,0,("ref",r)]for r in refs}
    if k=="Blind":
        x,_,e,_=db.get_lin(True)
        assert xx==x
        assert all(tuple(e[labels["Lin"][u]])==tuple(encoded[0,0,("Lin",u)])for u in (0,2))
    return xx,encoded,rr

def layout(s):
    group,(_,p,mask,r,mode,i,j,policy)=original(s)
    return p,ex.decode(mask),r-1, ((i,i),(j,j))if mode=="N"else ((0,i),(0,j))
def verify(cfg,s,corpus):
    x,E,refs=corpus
    pool,ix,r,versions=layout(s)
    row=case(s);k=row["archive"];A=ex.archive(k)
    keep=list(ex.ids(k,row.get("draw","")))
    nref=len(A["refs"][0])
    tasks=[];truth=[]
    changes=[0]*len(ix)
    raw=[[0,0]for u in ix]
    disagreements=[]
    for i in keep:
        gold=refs[r][i]
        assert len(gold)==A["refs"][i][r]
        props=[]
        g={v[:3]:v[3]for v in gold}
        assert len(g)==len(gold)
        gr=collections.Counter(z[3]for z in gold)
        tot0=[]
        for side,(d,j)in enumerate(versions):
            common=collections.defaultdict(set)
            for pos,u in enumerate(ix):
                ed=E[d,j,(pool,u)][i]
                props.append(m2(x[i],ed))
                table=collections.defaultdict(lambda:[0,0,0])
                for t,freq in gr.items():table[t][2]=freq
                check=[];hits=0
                for v in ed:
                    key=v[:3];hit=key in g
                    t=g[key]if hit else v[3]
                    table[t][int(not hit)]+=1
                    if hit:
                        table[t][2]-=1
                        hits+=1
                    common[key].add(v[3])
                    check.append((db.tags.index(g[key])if hit else -1,db.tags.index(v[3])))
                pat=A["rows"][i][A["order"][pool][u]]
                rec=[A["edits"][ev]for ev in A["patterns"][pat][d]]
                assert sorted(check)==sorted((z[r],z[nref+j])for z in rec)
                assert all(min(v)>=0 for v in table.values())
                truth.append([hits,len(ed)-hits,len(g)-hits,dict(table)])
                if not side:
                    tot0.append((hits,len(ed)))
                    raw[pos][0]+=hits;raw[pos][1]+=len(ed)
                else:
                    assert tot0[pos]==(hits,len(ed))
                    if ed!=E[versions[0][0],versions[0][1],(pool,u)][i]:
                        changes[pos]+=1
            disagreements.append([side,sum(len(v)>1 for v in common.values()),
                            sum(len(v)>1 and key in g for key,v in common.items())])
        tasks.append([m2(x[i],gold),props])
    out=cc.run_worker(cfg,'200',cc.encode(tasks),'scorer_worker.py')
    actual=list(itertools.chain(*out))
    assert actual==truth
    print("scored",s,len(actual),flush=True)
    return dict(case=s,n=len(keep),comparisons=len(actual),individual=raw,changed_labels_or_spans=changes,
                conflicting_type_keys=[[sum(z[a]for z in disagreements if z[0]==i)for a in (1,2)]for i in (0,1)])

def loss(obj,k):
    h=obj.h;d=4*obj.p+obj.g
    v=[{u:10000*d*a-4*(10000-k)*h*b for u,a,b in row}for row in obj.rows]
    best=[max(t.values())for t in v]
    budget=sum(best)-(10000-k)*h*obj.g
    assert budget>=0
    return budget,[{u:m-q for u,q in t.items()if m-q<=budget}for t,m in zip(v,best)]
def clash(held,item):
    a,b,_,m=item
    for i,j,_,u in held:
        if m==u:continue
        if i==j and a<=i<=b:return True
        if a==b and i<=a<=j:return True
        if max(a,i)<min(b,j):return True
    return False
def local_options(src,terms,cost):
    cap,rows=cost;active=[]
    for t,by in terms.items():
        options={}
        for u,gap in rows[t].items():
            ed=tuple(by.get(u,()))
            options[ed]=min(options.get(ed,cap),gap)
        active.append(list(options.items()))
    # Evaluate all feasible choices, allowing local repetitions of outputs.
    result=set()
    def visit(idx,room,held):
        if idx==len(active):
            y=db.restore(src,sorted(held,key=lambda a:a[:2]))
            result.add(y)
            return True
        for items,w in active[idx]:
            if w>room:continue
            if any(clash(held,i)for i in items):return False
            if not visit(idx+1,room-w,held+items):return False
        return True
    if not visit(0,cap,()):return None
    assert result
    return result
def table(i,panel,E,applied):
    pool,ix=panel
    out=collections.defaultdict(lambda:collections.defaultdict(list))
    for u in ix:
        for a,b,v,t in E[(*applied,(pool,u))][i]:
            out[db.tags.index(t)][u].append((a,b,v,u))
    return out
def consequences(s,fit,appl,target):
    row=case(s);m,z=ex.analyze(row,True)
    pool,ix,_,train=layout(s)
    xs,E,_=appl;active=ex.regimes
    keys=ex.ids(row["archive"],row.get("draw",""))if target=="fit"else range(len(xs))
    if target=="fit":seen=set()
    else:seen=set(fit[0])
    clean=[]
    for i in keys:
        clean.append(int(xs[i]not in seen));seen.add(xs[i])
    out=[]
    for mech,used in [("fixed",((train[0][0],train[0][0]),)*2),("follow",train)]:
        tables=[tuple(table(i,(pool,ix),E,v)for v in used)for i in keys]
        for k in ex.eps:
            cost={p:tuple(loss(obj,k)for obj in z[p])for p in active}
            for p in active:
                for side in (0,1):
                    cap,vals=cost[p][side]
                    assert all(set(terms)=={u for u,b in z[p][side].losses(t).items()if b<=ex.F(k,10000)}
                               for t,terms in enumerate(vals))
            counts={a:[0]*6 for a in active+["U"]}
            for i,fresh,loc in zip(keys,clean,tables,strict=True):
                if not (loc[0]or loc[1]):
                    for v in counts.values():v[0]+=1;v[3]+=fresh
                    continue
                opts={p:[local_options(xs[i],loc[w],cost[p][w])for w in (0,1)]for p in active}
                def union(w):
                    seq=[opts[p][w]for p in active]
                    return None if any(v is None for v in seq)else set.union(*seq)
                opts["U"]=[union(0),union(1)]
                for p,(a,b)in opts.items():
                    result=2 if a is None or b is None else int(a.isdisjoint(b))
                    counts[p][result]+=1
                    counts[p][result+3]+=fresh
            for p,arr in counts.items():
                assert sum(arr[:3])==len(keys)and sum(arr[3:])==sum(clean)
                out.append(dict(case=s,application=target,labels=mech,policy=p,loss=k,
                    n=len(keys),can_match=arr[0],forced=arr[1],conflict=arr[2],
                    distinct=sum(clean),different_distinct=arr[4],conflict_distinct=arr[5]))
    return out
def execute(cfg,k,save=False):
    assert k in cases
    raw=extract(cfg,k)
    checks=[];summaries=[]
    for s,*_ in cases[k]:
        checks.append(verify(cfg,s,raw))
        summaries.extend(consequences(s,raw,raw,"fit"))
    if k in ("Wiki-test","BEA"):
        alt="Wiki-dev" if k=="Wiki-test"else "Blind"
        future=extract(cfg,alt)
        for s,*_ in cases[k]:
            summaries.extend(consequences(s,raw,future,alt))
    output=dict(checks=checks,results=summaries)
    f=cc.here/"data"/("fresh-"+k+".json")
    if save:
        with f.open("xb")as h:h.write(cc.encode(output)+b"\n")
    else:assert output==json.loads(f.read_bytes())
    print(k,"verified",len(checks),sum(z["comparisons"]for z in checks),
          len(summaries),"summary rows",hashlib.sha256(f.read_bytes()).hexdigest(),flush=True)
if __name__=="__main__":
    import argparse
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--config",type=Path,required=True)
    p.add_argument("--noncommercial-research",action="store_true",required=True)
    p.add_argument("group",choices=list(cases))
    args=p.parse_args()
    execute(json.loads(args.config.read_text("utf-8-sig")),args.group)
