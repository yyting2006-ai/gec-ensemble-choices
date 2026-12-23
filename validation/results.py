"""Offline audit of the consequences of all strict N and F events at 0.1%."""
from pathlib import Path
import sys,itertools,functools,collections,csv,io,json,gzip
if __name__=="__main__":sys.path.insert(0,str(Path(__file__).resolve().parent))
import frame as v
from frame import ex,app,fs,here

def key(row,names):return tuple(row[k]for k in names.split())
def group(rows,names):
    m=collections.defaultdict(list)
    for row in rows:m[key(row,names)].append(row)
    return m
def emit(name,rows,save):
    output=io.StringIO()
    w=csv.DictWriter(output,fieldnames=rows[0].keys(),lineterminator="\n")
    w.writeheader()
    w.writerows(rows)
    data=output.getvalue().encode()
    p=here/"expected"/(name+".csv")
    if save:
        with p.open("xb")as f:f.write(data)
    assert p.read_bytes()==data,name
    print("Matched",name,len(rows),flush=True)
def common(row,line):
    z={name:row[name]for name in "archive pool ref mode policy left right mask signature".split()}
    z["line"]=line
    z["providers"]=" ".join(ex.archive(z["archive"])["pools"][z["pool"]][u]for u in ex.decode(z["mask"]))
    z["types"]=" ".join(ex.labels[u]for u in ex.decode(row["types10"]))
    return z
def dup(hist,row,model,side,k):
    d,j=v.sides(row)[side]
    groups=hist[int(row["ref"])-1,d,j,row["pool"]]
    ix=ex.decode(row["mask"])
    capacity,cost=fs.loss(model,k)
    vals,best,required=app.rows_at(model,k)
    inconsistent=possible=0
    for items,n in groups:
        assert n>0 and len(set(u for u,t in items))==len(items)
        pairs=[(u,t)for u,t in items if u in ix]
        if len(set(t for u,t in pairs))<=1:continue
        inconsistent+=n
        if row["policy"].startswith("R"):continue
        ok=False
        for (a,s),(b,t)in itertools.combinations(pairs,2):
            if s==t:continue
            z=cost[s].get(a,capacity+1)+cost[t].get(b,capacity+1)
            # Independent fixed-row test. One plan can choose both providers
            # iff these two choices extend with all other rows optimized.
            extend=sum(best)-best[s]-best[t]+vals[s][a]+vals[t][b]>=required
            assert (z<=capacity)==extend
            if extend:ok=True
        possible+=ok*n
    return inconsistent,possible

def audit_hits(k,hist):
    rows=[];visits=set()
    a=ex.archive(k)
    for line,r in v.hits(k):
        ex.certify(r)
        m=v.models(r,"fixed")[r["policy"]]
        for s,side in enumerate(m):
            d,j=v.sides(r)[s]
            visits.update((r["pool"],r["ref"],d,j,u)for u in ex.decode(r["mask"]))
            for e in (0,10):
                a1,b1=dup(hist,r,side,s,e)
                rows.append(dict(common(r,line),side=s,loss=e,inconsistent=a1,can_duplicate=b1))
    assert set(hist)=={(int(ref)-1,d,j,p)for p,ref,d,j,u in visits}
    return rows,len(visits)*a["n"]

def bounds(pats,books,k):
    used=set()
    for desc,book in zip(v.specs(k),books,strict=True):
        line,r,target,kind=desc
        assert book[:3]==[line,target,kind]
        assert len(set(x[0]for x in book[3]))==len(book[3])
        models=v.models(r,kind)
        hist=collections.Counter()
        for idx,n,fresh in book[3]:
            assert 0<=idx<len(pats)and 0<=fresh<=n and n>=1
            used.add(idx)
            entry=pats[idx]
            assert len(entry)==2
            both={0:[],10:[]}
            for side,(layout,stored)in enumerate(entry):
                codes={tuple(plan):y for plan,y in stored}
                assert len(codes)==len(stored)and min(codes.values())>=-1
                for tol in both:
                    admissible=set.union(*(app.feasible(layout,m[side],tol)for m in models.values()))
                    if tol==10:assert admissible==set(codes)
                    out={codes[j]for j in admissible}
                    assert out
                    both[tol].append(out)
            for tol,(left,right)in both.items():
                result=2 if -1 in left|right else int(left.isdisjoint(right))
                hist[tol,result]+=n
                hist[tol,3+result]+=fresh
        assert hist[0,1]>=hist[10,1]and hist[0,2]<=hist[10,2]
        dest=k if target=="fit"else "Wiki-dev"
        for loss in (0,10):
            same,diff,conf,s1,d1,c1=[hist[loss,i]for i in range(6)]
            # Never count a possible conflict as certified or a local match as
            # evidence that a common assignment exists across all sentences.
            assert same+diff+conf==ex.archive(dest)["n"]
            yield dict(common(r,line),target=target,labels=kind,loss=loss,n=same+diff+conf,
                       can_match=same,forced=diff,conflict=conf,distinct=s1+d1+c1,
                       different_distinct=d1,conflict_distinct=c1)
    assert used==set(range(len(pats)))

def compare_named(rows,credit):
    base=ex.load("applications.csv")
    earlier=ex.load("duplicate.csv")
    compared=matched=0
    for s in ("native","modern","wikiR"):
        q=fs.case(s)
        def same(r):
            m="archive pool mask ref mode policy left right"
            return key(r,m)==key(q,m)
        for r in filter(same,rows):
            app="fit"if r["target"]=="fit"else "Wiki-dev"
            mech="fixed"if r["labels"]=="union"else r["labels"]
            rule="U"if r["labels"]=="union"else q["policy"]
            if mech=="follow"and s!="native":continue
            old,=[p for p in base if p["case"]==s and p["application"]==app and p["labels"]==mech
                    and p["policy"]==rule and int(p["loss"])==r["loss"]]
            for t in ("n","can_match","forced","conflict","distinct","different_distinct","conflict_distinct"):
                assert int(old[t])==r[t],(s,t)
            compared+=1
        if q["policy"]!="PO":continue
        for r in filter(same,credit):
            p,=[p for p in earlier if p["case"]==s and p["policy"]=="PO"and
                       int(p["loss"])==r["loss"]and int(p["side"])==r["side"]]
            assert int(p["credited"])==r["inconsistent"]
            assert bool(int(p["max_hit"]))==bool(r["can_duplicate"])
            matched+=1
    assert compared==12 and matched==8,(compared,matched)
    print("Agreement with earlier named checks",compared,matched,flush=True)

def references():
    # For every panel and release pair, which references still yield a strict
    # event? No retuning, and a switch on *any* type counts as a recurrence.
    assign="archive pool mode policy left right mask"
    retained=collections.defaultdict(set)
    for row in ex.load("table-strata.csv"):
        if row["status"]=="ok":retained[row["archive"],row["pool"]].add(row["ref"])
    out=[]
    for k in v.archives:
        filtered=[r for r in ex.load(k+"-hits.csv")if r["status"]=="ok"and r["mode"]in v.modes]
        for q,members in sorted(group(filtered,assign).items()):
            if not any(int(r["strict10"])for r in members):continue
            refs=retained[q[:2]]
            assert set(r["ref"]for r in members)<=refs
            assert len({r["ref"]for r in members})==len(members)
            data=dict(zip(assign.split(),q))
            data["retained"]=" ".join(sorted(refs))
            for loss in [0,10]:
                on=[r for r in members if int(r["strict"+str(loss)])]
                data["at"+str(loss)]=" ".join(sorted(r["ref"]for r in on))
                z=(1<<len(ex.labels))-1
                for r in on:z&=int(r["types"+str(loss)])
                data["same_type_all"+str(loss)]=int(z>0 and len(on)==len(refs))
            out.append(data)
    return out

def summary(rows,credit):
    results=[]
    for target,kind in (("fit","fixed"),("fit","follow"),("transfer","fixed"),("transfer","union")):
        for e,mode,pol in itertools.product((0,10),v.modes,ex.regimes):
            sub=[r for r in rows if key(r,"target labels loss mode policy")== (target,kind,e,mode,pol)]
            a=len(sub)
            b=[r["forced"]for r in sub]
            z=[r["different_distinct"]for r in sub]
            by=group(sub,"archive pool ref mask signature")
            changed=[set(p["forced"]for p in members)for members in by.values()]
            if target=="fit":
                cv=[p for p in credit if key(p,"loss mode policy")== (e,mode,pol)]
                assert len(cv)==2*a
                shared=len({key(p,"archive line")for p in cv if p["inconsistent"]})
                dup=len({key(p,"archive line")for p in cv if p["can_duplicate"]})
            else:shared=dup=""
            results.append(dict(target=target,labels=kind,loss=e,mode=mode,policy=pol,
                     n=a,certified=sum(x>0 for x in b),unique_input_certified=sum(x>0 for x in z),
                     signatures=len(by),every_copy_positive=sum(min(c)>0 for c in changed),
                     any_copy_positive=sum(max(c)>0 for c in changed),
                     varied_copies=sum(len(c)>1 for c in changed),
                     min_forced=min(b,default=""),max_forced=max(b,default=""),
                     sum_forced=sum(b),sum_inputs=sum(p["n"]for p in sub),
                     max_omitted=max((p["conflict"]for p in sub),default=""),
                     shared=shared,can_duplicate=dup))
    return results
def cross(rows,credit):
    ids=collections.Counter()
    for r in rows:
        if (r["target"],r["labels"],r["loss"])==("fit","fixed",10):
            ids[key(r,"mode policy archive pool ref mask signature")]+=1
    basic=ex.load("survivors.csv")
    assert ids=={key(p,"mode policy archive pool ref mask signature"):int(p["multiplicity"])for p in basic}
    for _,members in group(rows,"archive line loss target").items():
        if members[0]["target"]=="transfer":
            single,many=sorted(members,key=lambda r:r["labels"])
            assert single["labels"]=="fixed"and many["labels"]=="union"
            assert single["forced"]>=many["forced"]and single["conflict"]<=many["conflict"]
    for _,m in group(credit,"archive line side").items():
        a,b=sorted(m,key=lambda r:r["loss"])
        assert a["inconsistent"]==b["inconsistent"]and a["can_duplicate"]<=b["can_duplicate"]
    compare_named(rows,credit)
    print("Matched",len(ids),"comparison classes and",sum(ids.values()),"strict events.",flush=True)

def run(archives=v.archives,save=False):
    v.check()
    assert not save or archives==v.archives
    rows=[];credit=[];check=[]
    for k in archives:
        ncases=len(v.hits(k))
        if not ncases:
            check.append(dict(archive=k,events=0,records=0,repeated_uncredited=0,patterns=0))
            continue
        p=json.loads(gzip.decompress(v.path(k).read_bytes()))
        hist={tuple(key):members for key,members in p["shared"]}
        assert len(hist)==len(p["shared"])
        c,n=audit_hits(k,hist)
        assert n==p["checked"]
        credit.extend(c)
        assert all(amt>0 and (r,d,j,pool)in hist for r,d,j,pool,u,amt in p["extra"])
        nfp=sum(a[-1]for a in p["extra"])
        check.append(dict(archive=k,events=ncases,records=n,repeated_uncredited=nfp,patterns=len(p["pats"])))
        local=list(bounds(p["pats"],p["tables"],k))
        rows.extend(local)
        print(k,n,"score checks",nfp,"excess unmatched records",len(local),"results",flush=True)
    if archives!=v.archives:return rows,credit
    assert len(rows)==1128 and len(credit)==1052
    cross(rows,credit)
    info=[("consequences",rows),("credit",credit),("coverage",check),
          ("by-rule",summary(rows,credit)),("references",references())]
    for name,data in info:emit(name,data,save)
    print("PASS. Additional application check.",flush=True)
    return rows,credit
if __name__=="__main__":run()
