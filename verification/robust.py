"""Exact common assignment by finite improvement and residual-budget feasibility.
Standard library. The data for each world are groups of (provider,H,P).
"""
import sys,itertools,json,csv,io,math,functools
from fractions import Fraction as F
from pathlib import Path
if __name__=='__main__':sys.path.insert(0,str(Path(__file__).resolve().parent))
import exact as ex
assert __debug__
def retained(a,z):
    h=p=0
    for t,v in enumerate(z):
        x,y=a.detail(t)[v]
        h+=x;p+=y
    return F(5*h,4*p+a.g)/a.q
def restricted(a,allowed):
    v=tuple(tuple(x for x in row if x[0]in opts)for row,opts in zip(a.rows,allowed,strict=True))
    return ex.Hull(a.g,v)
def pareto(dic):
    """Discard a partial solution only if a retained one spends weakly less
    in *every* world. The two-world specialization needs just one scan."""
    if len(dic)<=1:return dic
    front={}
    if len(next(iter(dic)))==2:
        best=None
        for a,b in sorted(dic):
            if best is None or b<best:
                front[a,b]=dic[a,b];best=b
    else:
        for z in sorted(dic):
            if any(all(x<=y for x,y in zip(t[1:],z[1:]))for t in front):continue
            front[z]=dic[z]
    return front
def budget(a,x,strict):
    n,b=x.numerator,x.denominator
    v=[{u:b*(4*a.p+a.g)*h-4*n*a.h*p for u,h,p in r} for r in a.rows]
    top=[max(r.values())for r in v]
    return (sum(top)-n*a.h*a.g-int(strict),
            [{u:best-val for u,val in row.items()}for best,row in zip(top,v)])
def search(worlds,x,strict=True):
    """Find a plan retaining >x (or >=x) times every independent optimum."""
    G=[budget(a,x,strict)for a in worlds]
    room=tuple(b for b,c in G)
    if min(room)<0:return None,0
    def within(v,r):return all(a<=b for a,b in zip(v,r))
    blocks=[]
    for j,row in enumerate(worlds[0].rows):
        options={}
        for u,h,p in row:
            cost=tuple(terms[j][u]for _,terms in G)
            if within(cost,room):options.setdefault(cost,u)
        if not options:return None,0
        blocks.append((j,pareto(options)))
    order=sorted(blocks,key=lambda r:len(r[1]))
    frontier={tuple(0 for _ in room):()}
    peak=1
    for t,choices in order:
        nxt={}
        for state,partial in frontier.items():
            for cost,u in choices.items():
                w=tuple(v+r for v,r in zip(state,cost))
                if within(w,room):nxt.setdefault(w,partial+(u,))
        if not nxt:return None,peak
        frontier=pareto(nxt);peak=max(peak,len(frontier))
    def key(v):
        return min((F(h-r,h) if h else F(1))for r,h in zip(v,room)),tuple(-q for q in v)
    vals=frontier[max(frontier,key=key)]
    z=tuple(u for (j,_),u in sorted(zip(order,vals)))
    verify=min(retained(a,z)for a in worlds)
    assert verify>x if strict else verify>=x
    return z,peak
def optimize(worlds):
    assert all(w.q>0 for w in worlds)
    seeds=[tuple(min(row)for row in a.allowed)for a in worlds]
    common=[set.intersection(*(set(a.allowed[j]) for a in worlds))for j in range(len(worlds[0].rows))]
    if all(common):
        z=tuple(min(r)for r in common)
        assert all(retained(a,z)==1 for a in worlds)
        return F(),z,0,0
    value,z=max((min(retained(a,u)for a in worlds),u)for u in seeds)
    steps=width=0
    while True:
        trial,size=search(worlds,value,True)
        steps+=1;width=max(width,size)
        if trial is None:return 1-value,z,steps,width
        point=min(retained(a,trial)for a in worlds)
        assert point>value
        value=point;z=trial
def pair_info(l,r):
    common,choice,h,w=optimize((l,r))
    def freeze(a,b):
        if not common:return F()
        u=restricted(b,a.allowed)
        return 1-u.q/b.q
    first,second=freeze(l,r),freeze(r,l)
    lower=F()
    for j,(x,y)in enumerate(zip(l.allowed,r.allowed)):
        if not set(x).isdisjoint(y):continue
        a,b=l.losses(j),r.losses(j)
        lower=max(lower,min(max(a[u],b[u])for u in a))
    assert lower<=common<=min(first,second)
    return dict(freeze_old=str(first),freeze_new=str(second),local=str(lower),
           cost=str(common),plan=" ".join(map(str,choice)),iterations=h,max_states=w)
def model(k,p,r,mask,draw,mode,d,j):
    g,T=ex.count(k,p,r,draw,d,j,mode.startswith("P"))
    active=ex.decode(mask)+((len(T),)if mode.endswith("O")else ())
    t=tuple(tuple((u,*T[u][i])if u<len(T)else (u,0,0)for u in active)for i in range(len(ex.labels)))
    return ex.hull(g,t)
def objects(r):
    i,j=[ex.names.index(r[s])for s in ("left","right")]
    return tuple(model(r['archive'],r['pool'],int(r['ref'])-1,r['mask'],r.get("draw",""),r["policy"],
                       k if r['mode']=='N' else ex.names.index(r["donor"]),k)for k in (i,j))
def run():
    kset="BEA CoNLL FCE-dev Wiki-dev FCE-test Wiki-test".split()
    pairs=[];global_=[];focus=[]
    for k in kset:
        tasks=set();memo={}
        for row in ex.load(k+"-named.csv"):
            if row["status"]!="ok"or row["policy"]=="U":continue
            l,r=objects(row)
            tag=(l,r)
            if tag not in memo:memo[tag]=pair_info(*tag)
            info=memo[tag]
            assert bool(F(info["cost"]))==bool(int(row["disjoint"]))
            prefix={n:row[n]for n in ("archive","pool","ref","panel","mask","policy","mode")}
            pairs.append(dict(prefix,left=row["left"],right=row["right"],**info))
            if row["left"]!="200"or row["right"]!="300":continue
            worlds=[model(k,row["pool"],int(row["ref"])-1,row["mask"],"",row["policy"],
                           j if row["mode"]=="N"else 0,j)for j in range(7)]
            assert worlds[0].rows==l.rows and worlds[-1].rows==r.rows
            distinct=list(dict.fromkeys(worlds))
            loss,sel,steps,width=optimize(distinct)
            assert loss>=F(info["cost"])
            vals=[str(1-retained(a,sel))for a in worlds]
            global_.append(dict(prefix,distinct=len(distinct),cost=str(loss),
                plan=" ".join(map(str,sel)),iterations=steps,max_states=width,costs=" ".join(vals)))
        print("common assignments",k,len(pairs),len(global_),flush=True)
    from focal_source import cases,case
    for _,list_ in cases.items():
        for s,*_ in list_:
            for policy in ex.regimes:
                q=dict(case(s),policy=policy)
                l,r=objects(q)
                info=pair_info(l,r)
                focus.append(dict(case=s,policy=policy,**info))
    return {"common-pairs":pairs,"common-seven":global_,"common-focus":focus}
def build(save=False):
    for k,rows in run().items():
        p=ex.expected/(k+".csv")
        buf=io.StringIO()
        writer=csv.DictWriter(buf,fieldnames=rows[0].keys(),lineterminator="\n")
        writer.writeheader();writer.writerows(rows)
        if save:
            with p.open("xb")as f:f.write(buf.getvalue().encode())
        else:assert p.read_bytes()==buf.getvalue().encode()
        print(k,len(rows),flush=True)
if __name__=="__main__":build()
