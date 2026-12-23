"""Secondary checks under the same 0.1% case definition.

An admissible choice has the trial-score cost computed in focal_source.loss.
With an exact optimum the cost is zero. To retain the original optimum under
a ban on duplicated hits, branch only on rows that could cause a duplicate.
"""
from pathlib import Path
import sys,collections,itertools,json,gzip
if __name__=="__main__":sys.path.insert(0,str(Path(__file__).resolve().parent))
import frame as v
from frame import ex,fs
import results as r

def no_duplicate(i,row,o,hist):
    if row["policy"].startswith("R"):
        return True,""
    d,j=v.sides(row)[i]
    matched=hist[int(row["ref"])-1,d,j,row["pool"]]
    choices=o.allowed
    ban=collections.defaultdict(set)
    for items,n in matched:
        a=[(t,u)for u,t in items if u in choices[t]]
        for p,q in itertools.permutations(a,2):
            if p[0]!=q[0]:ban[p].add(q)
    types=sorted({t for t,u in ban},key=lambda t:(len(choices[t]),t))
    def branch(p,blocked):
        if p==len(types):return []
        t=types[p]
        for u in choices[t]:
            if (t,u)in blocked:continue
            more=branch(p+1,blocked|ban.get((t,u),set()))
            if more is not None:return [(t,u)]+more
        return None
    solution=branch(0,set())
    if solution is None:
        # With no avoiding assignment, all exact optima have positive excess.
        from duplicate import limits
        panel=ex.decode(row["mask"])
        keys=[[[u,t]for u,t in z if u in panel]for z,n in matched if len({t for u,t in z if u in panel})>1]
        assert limits(keys,o,0)[0]>0
        return False,""
    z=[c[0]for c in choices]
    for t,u in solution:z[t]=u
    assert all(sum(z[t]==u for u,t in a)<=1 for a,n in matched)
    u=[o.detail(t)[x]for t,x in enumerate(z)]
    assert tuple(map(sum,zip(*u)))==(o.h,o.p)
    return True," ".join(f"{t}={x}"for t,x in sorted(solution))

def switching(models,m,loss):
    eligible=[[]for _ in (0,1)]
    for left,right in models:
        for sets,obj in zip(eligible,(left,right)):
            cap,cost=fs.loss(obj,loss)
            sets.append(cost)
    out=[]
    for t in range(len(ex.labels)):
        a,b=[set().union(*(d[t]for d in g))for g in eligible]
        if m not in a|b and a.isdisjoint(b):out.append(t)
    return ex.bitfield(out)

def analyze(k):
    if not v.hits(k):return []
    b=json.loads(gzip.decompress(v.path(k).read_bytes()))
    hist={tuple(key):x for key,x in b["shared"]}
    rows=[]
    for line,row in v.hits(k):
        base=r.common(row,line)
        m,alt=ex.analyze(row,True)
        checks=[no_duplicate(i,row,o,hist)for i,o in enumerate(alt[row["policy"]])]
        base.update(both_clean=int(all(q[0]for q in checks)),left_clean=int(checks[0][0]),
                    right_clean=int(checks[1][0]),left_plan=checks[0][1],right_plan=checks[1][1])
        for key,pair in alt.items():
            a,c=pair
            base["counts_"+key]=int(a.unique and c.unique and (a.h,a.p)==(c.h,c.p))
            base["switch_"+key]=switching([pair],m,10)
        base["union"]=switching(list(alt.values()),m,10)
        assert base["counts_"+row["policy"]]==1
        assert base["switch_"+row["policy"]]==int(row["types10"])
        assert base["union"]==(base["union"]&int(row["types10"]))
        assert not all(base["counts_"+p] and base["switch_"+p]for p in ex.regimes)
        base["union_types"]=" ".join(ex.labels[t]for t in ex.decode(base["union"]))
        rows.append(base)
    return rows
def run(save=False):
    rows=[r for k in v.archives for r in analyze(k)]
    cols="archive pool ref mask mode left right"
    collapsed=r.group(rows,cols)
    for q,values in collapsed.items():
        assert len({p["union"]for p in values})==1
        powers=sorted(p["policy"]for p in values)
        assert powers==sorted(p for p in ex.regimes if values[0]["counts_"+p]and values[0]["switch_"+p])
    r.emit("sensitivity",rows,save)
    print("Original qualifying rule records",len(rows),"unindexed",len(collapsed),
            "of which a common switch survives the rule union",
            sum(v[0]["union"]>0 for v in collapsed.values()),flush=True)
    return rows
if __name__=="__main__":run()
