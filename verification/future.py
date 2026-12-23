"""Scope of the seven-environment guarantee. Known 3.0.0 excluded from fitting.
First use Pareto feasibility with separate integer budgets for each world.
Then check every result with a recursive optimistic completion bound.
"""
from pathlib import Path
import sys,collections,itertools,io,csv
from fractions import Fraction as F
if __name__=="__main__":sys.path.insert(0,str(Path(__file__).resolve().parent))
import exact as ex, robust as rb, robust_check as chk
limit=F(1,1000)
def worlds(row):
    return [rb.model(row["archive"],row["pool"],int(row["ref"])-1,row["mask"],"",
             "R",k if row["mode"]=="N"else 0,k)for k in range(7)]
def test(history,loss,new,pass_):
    # Require the stated old performance on every historic table, plus
    # >= target on the new table for success or <= target minus one for failure.
    def coordinate(obj,x,reverse):
        q=(1-x)*obj.q
        sign=-1 if reverse else 1
        minimum=sign*obj.g*q.numerator+int(reverse)
        vals=[{u:sign*(5*h*q.denominator-4*q.numerator*p)for u,h,p in group}for group in obj.rows]
        best=[max(row.values())for row in vals]
        gap=[{u:b-v for u,v in d.items()}for b,d in zip(best,vals)]
        return sum(best)-minimum,gap
    constraints=[coordinate(a,loss,False)for a in history]+[coordinate(new,limit,not pass_)]
    cap=tuple(c for c,_ in constraints)
    if min(cap)<0:return None
    def ok(v):return all(i<=j for i,j in zip(v,cap))
    terms=[]
    for j,row in enumerate(new.rows):
        candidates={}
        for u,_,_ in row:
            cost=tuple(d[j][u]for _,d in constraints)
            if ok(cost):candidates.setdefault(cost,u)
        if not candidates:return None
        terms.append((j,rb.pareto(candidates)))
    order=sorted(terms,key=lambda t:len(t[1]))
    frontier={tuple(0 for _ in cap):()}
    for j,options in order:
        alt={}
        for code,z in frontier.items():
            for c,u in options.items():
                nxt=tuple(a+b for a,b in zip(code,c))
                if ok(nxt):alt.setdefault(nxt,z+(u,))
        if not alt:return None
        frontier=rb.pareto(alt)
    choices=next(iter(frontier.values()))
    z=tuple(u for (j,_),u in sorted(zip(order,choices)))
    assert all(1-rb.retained(a,z)<=loss for a in history)
    assert (1-rb.retained(new,z)<=limit)==pass_
    return z

def independent(H,loss,new,success):
    # Fractions, unnormalized utilities. Min/max exact recursion, no Pareto calls.
    constraints=[(a,1-loss,1)for a in H]+[(new,1-limit,1 if success else -1)]
    target=tuple(v*x*a.q*a.g for a,x,v in constraints)
    coeffs=[]
    for t,r in enumerate(new.rows):
        options=set()
        for u,_,_ in r:
            cell=[]
            for obj,f,sign in constraints:
                h,p=obj.detail(t)[u]
                cell.append(sign*(5*h-4*obj.q*f*p))
            options.add(tuple(cell))
        coeffs.append(options)
    def fits(x,r):
        return all(v>=c for v,c in zip(x,r))and(success or x[-1]>r[-1])
    def search(rows,rhs):
        while rows:
            best=[tuple(map(max,zip(*row)))for row in rows]
            total=tuple(map(sum,zip(*best)))
            if not fits(total,rhs):return False
            left=[]
            for row,high in zip(rows,best):
                need=tuple(r-b+a for r,b,a in zip(rhs,total,high))
                feasible={x for x in row if fits(x,need)}
                if not feasible:return False
                left.append(feasible)
            if list(map(len,left))==list(map(len,rows)):break
            rows=left
        fixed=[next(iter(r))for r in rows if len(r)==1]
        opt=[r for r in rows if len(r)>1]
        if fixed:rhs=tuple(r-sum(f)for r,f in zip(rhs,zip(*fixed)))
        if not opt:return fits((0,)*len(rhs),rhs)
        i=max(range(len(opt)),key=lambda k:max(max(v)-min(v)for v in zip(*opt[k])))
        row=opt.pop(i)
        return any(search(opt,tuple(q-x for q,x in zip(rhs,u)))for u in sorted(row,reverse=True))
    return search(coeffs,target)

def replay():
    rows=[]
    for key in ex.load("common-seven.csv"):
        if key["policy"]!="R":continue
        obs=worlds(key)
        newest=obs[-1]
        baseline=obs[-2]
        pairs=[("last",[baseline]),("previous",list(dict.fromkeys(obs[:-1])))]
        for strategy,Q in pairs:
            loss,plan,_,_=rb.optimize(Q)
            chk.verify(Q,plan,loss)
            yes=test(Q,loss,newest,True)
            no=test(Q,loss,newest,False)
            assert yes or no
            assert bool(yes)==independent(Q,loss,newest,True)
            assert bool(no)==independent(Q,loss,newest,False)
            state="some"if yes and no else "all"if yes else "none"
            r={f:key[f]for f in ["archive","pool","ref","panel","mask","mode"]}
            if strategy=="previous"and yes and loss<=limit:assert F(key["cost"])<=limit
            def text(z):return " ".join(map(str,z))if z else ""
            rows.append(dict(r,strategy=strategy,distinct=len(Q),historical=str(loss),
                   all_seven=key["cost"],new_pass=state,yes=text(yes),no=text(no)))
    return rows
def run(save=False):
    rows=replay()
    assert len(rows)==96
    for m,k,g in itertools.product(("N","F"),("last","previous"),("published","transfer")):
        r=[v for v in rows if v["mode"]==m and v["strategy"]==k and (v["pool"]=="Lin")== (g=="published")]
        print(m,k,g,dict(collections.Counter(v["new_pass"]for v in r)),flush=True)
    p=ex.expected/"last-version.csv";z=io.StringIO()
    w=csv.DictWriter(z,fieldnames=rows[0].keys(),lineterminator="\n")
    w.writeheader();w.writerows(rows)
    if save:
        with p.open("xb")as f:f.write(z.getvalue().encode())
    else:assert p.read_bytes()==z.getvalue().encode()
if __name__=="__main__":run()
