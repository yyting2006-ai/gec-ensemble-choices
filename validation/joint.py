"""Globally consistent assignments on applications with held-out input strings.

Lower certificates use only unions of feasible local codes, optional conditioning
on one row, and the finite set of rule pairs. Upper certificates are two actual
54-row choices, checked independently by witness.py. The search for candidates
is a convenience, never a premise for a certificate of impossibility.
"""
from pathlib import Path
import collections,sys,itertools,json,gzip
if __name__=="__main__":sys.path.insert(0,str(Path(__file__).resolve().parent))
import frame as v
from frame import ex,app,fs
import results as r
from fractions import Fraction as F
import robust as rb
N=len(ex.labels)
def jobs():
    k="Wiki-test"
    d=json.loads(gzip.decompress(v.path(k).read_bytes()))
    by={(line,target,labels):items for line,target,labels,items in d["tables"]}
    for line,row in v.hits(k):
        for labels in ("fixed","union"):
            book=by[line,"transfer",labels]
            inputs=[(n,d["pats"][i])for i,n,new in book]
            name="test-"+str(line)
            yield name,labels,10,v.models(row,labels),inputs
    for k in ("BEA","Wiki-test"):
        data=json.loads(app.input_path(k).read_bytes())
        for desc,ledger in data:
            name,target,label,mode,rules,lim=desc
            if target=="fit":continue
            tag=name+"-"+mode
            label="union"if len(rules)>1 else label
            for e in (0,10):
                assert e<=lim
                yield tag,label,e,app.fits(name,mode,rules),[(n,p)for n,new,p in ledger]

def make(inputs,models,e):
    # Each safe input stores, for each allowed rule on each side, its layout
    # and the output code of every locally attainable restriction.
    omitted=0;safe=[]
    for n,p in inputs:
        out=[];danger=False
        for side,(layout,stored)in enumerate(p):
            codes={tuple(k):y for k,y in stored}
            part={}
            for rule,m in models.items():
                choices=app.feasible(layout,m[side],e)
                values={z:codes[z]for z in sorted(choices)}
                if -1 in values.values():danger=True
                part[rule]=(layout,values)
            out.append(part)
        if danger:omitted+=n
        else:safe.append((n,out))
    return safe,omitted

def pairs(models):
    for a,b in itertools.product(models,repeat=2):
        yield a,b,(models[a][0],models[b][1])
def options(pair,e):
    caps,terms=zip(*(fs.loss(o,e)for o in pair))
    return caps,terms[0]+terms[1]
def cube(rows,plan,offset,full):
    out=[]
    for (t,parts),j in zip(rows,plan,strict=True):
        var=t+offset
        mask=parts[j]&full[var]
        assert mask
        if mask!=full[var]:out.append((var,mask))
    return tuple(out)

def constraints(safe,a,b,terms):
    # Each cube describes a Cartesian restriction on providers. It is needed
    # only on a feasible pair of global plans, which already respects budgets.
    full=[sum(1<<u for u in opt)for opt in terms]
    mandatory=0
    pending=collections.Counter()
    for n,vals in safe:
        (lay,u),(lay2,w)=vals[0][a],vals[1][b]
        common=set(u.values())&set(w.values())
        if not common:mandatory+=n;continue
        if len(set(u.values())|set(w.values()))==1:continue
        alts=set()
        for z in common:
            left=[cube(lay,key,0,full)for key,y in u.items()if y==z]
            right=[cube(lay2,key,N,full)for key,y in w.items()if y==z]
            alts.update(x+y for x in left for y in right)
        if ()not in alts:pending[tuple(sorted(alts))]+=n
    return mandatory,pending,full

def conditioned(pending,terms,full):
    # If even the union over all local agreements excludes a particular
    # choice, that choice forces this input to differ. Sum those counts for
    # each provider and each coordinate, never across coordinates.
    inc=collections.Counter()
    for factor,n in pending.items():
        active=set.intersection(*({t for t,w in cube}for cube in factor))
        for t in active:
            possible=0
            for cube in factor:possible|=dict(cube)[t]
            for u in terms[t]:
                if not possible&(1<<u):inc[t,u]+=n
    delta,t=max((min(inc[t,u]for u in opt),t)for t,opt in enumerate(terms))
    return delta,t if delta else -1

def expand(pending,full,t,u):
    diff=0;keep=collections.Counter()
    for factor,n in pending.items():
        new=set()
        for rect in factor:
            if not dict(rect).get(t,full[t])&(1<<u):continue
            new.add(tuple(term for term in rect if term[0]!=t))
        if not new:diff+=n
        elif ()not in new:keep[tuple(sorted(new))]+=n
    return diff,keep

def generate(pair,e,target,record,steps=30000):
    # At each node the most frequent remaining coordinate is assigned.
    # The upper bound on work applies only to finding a witness.
    caps,terms=options(pair,e)
    base,pending,full=record
    seed=[min(opt,key=lambda u:(opt[u],u))for opt in terms]
    assert all(t[u]==0 for t,u in zip(terms,seed))
    def visit(p,room,limit,choice):
        nonlocal steps
        steps-=1
        if limit<0 or steps<0:return None
        if not p or sum(p.values())<=limit:return choice
        weight=collections.Counter()
        for factor,n in p.items():
            for t in {t for rect in factor for t,w in rect}:weight[t]+=n
        t=max(sorted(weight),key=weight.get)
        s=t//N
        branches=[]
        for u,c in sorted(terms[t].items()):
            if c>room[s]:continue
            lost,remaining=expand(p,full,t,u)
            if lost>limit:continue
            branches.append((lost,sum(remaining.values()),c,u,remaining))
        for lost,_,c,u,remaining in sorted(branches):
            budget=list(room);budget[s]-=c
            v=choice.copy();v[t]=u
            solution=visit(remaining,budget,limit-lost,v)
            if solution is not None:return solution
        return None
    z=visit(pending,caps,target-base,seed)
    if z is not None:return z[:N],z[N:]

def score(safe,a,b,pair,choice,e):
    diff=0
    for o,x in zip(pair,choice):
        assert rb.retained(o,x)>=1-F(e,10000)
    for n,assign in safe:
        ys=[]
        for s,rule in enumerate((a,b)):
            lay,rows=assign[s][rule]
            code=tuple(next(q for q,w in enumerate(parts)if w&(1<<choice[s][t]))for t,parts in lay)
            ys.append(rows[code])
        assert min(ys)>=0
        if ys[0]!=ys[1]:diff+=n
    return diff
def solve(job):
    name,kind,e,models,inputs=job
    safe,drop=make(inputs,models,e)
    size=sum(n for n,o in inputs)
    assert drop+sum(n for n,o in safe)==size
    local=sum(n for n,s in safe if not set.union(*(set(c.values())for l,c in s[0].values()))&
                    set.union(*(set(c.values())for l,c in s[1].values())))
    alts=[]
    for a,b,pair in pairs(models):
        caps,terms=options(pair,e)
        m,p,full=constraints(safe,a,b,terms)
        z,t=conditioned(p,terms,full)
        alts.append((m+z,m,a,b,t,pair,(m,p,full)))
    best=sorted(alts)
    lo=best[0][0]
    rule_only=min(z[1]for z in alts)
    assert local<=rule_only<=lo
    chosen=None
    for gap in (0,1,2,3,5,8,15):
        for bound,m,a,b,t,pair,rec in best:
            if bound>lo+gap:break
            plans=generate(pair,e,lo+gap,rec)
            if plans is not None:
                loss=score(safe,a,b,pair,plans,e)
                assert bound<=loss<=lo+gap
                chosen=(a,b,pair,plans,loss)
                break
        if chosen:break
    if not chosen:
        _,_,a,b,_,pair,_=best[0]
        plans=[[min(c)for c in o.allowed]for o in pair]
        chosen=(a,b,pair,plans,score(safe,a,b,pair,plans,e))
    a,b,pair,z,hi=chosen
    losses=[str(1-rb.retained(o,w))for o,w in zip(pair,z)]
    def form(arr):return " ".join(map(str,arr))
    result=dict(case=name,application=kind,loss=e,n=size,omitted=drop,sentence=local,
                rule_pair=rule_only,lower=lo,upper=hi,left=a,right=b,l_loss=losses[0],r_loss=losses[1],
                l_plan=form(z[0]),r_plan=form(z[1]))
    return result
def run(save=False):
    rows=[]
    for job in jobs():
        row=solve(job);rows.append(row)
        print(row["case"],row["application"],row["loss"],"drop",row["omitted"],"bounds",*(row[i]for i in ["sentence","rule_pair","lower","upper"]),flush=True)
    r.emit("joint",rows,save)
if __name__=="__main__":run()
