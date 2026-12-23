"""Independent integer exclusion proof for every archived minimax solution.
No Pareto optimization. Each node sums unilateral row maxima, deletes any
choice that cannot meet a strict improvement bound, then splits a row.
"""
from pathlib import Path
import sys,collections,random,itertools
from fractions import Fraction as F
if __name__=="__main__":sys.path.insert(0,str(Path(__file__).resolve().parent))
import exact as ex
import robust as rb
def verify(worlds,z,threshold,cap=None):
    c=1-F(threshold)
    utility=[]
    for i,obj in enumerate(worlds):
        aim=obj.q*c
        sides=[];total=0
        for j,opts in enumerate(obj.rows):
            choices={u:(5*h*aim.denominator-4*p*aim.numerator)for u,h,p in opts}
            total+=choices[z[j]]
            if cap is not None:choices={u:v for u,v in choices.items()if u in cap[j]}
            assert z[j]in choices
            sides.append(choices)
        assert total>=aim.numerator*obj.g
        utility.append((sides,aim.numerator*obj.g))
    initial=tuple(v for _,v in utility)
    tab=[]
    for j,k in enumerate(utility[0][0]):
        tab.append(set(tuple(d[j][u]for d,v in utility)for u in k))
    n=len(worlds);calls=0
    def negate(rows,rhs):
        nonlocal calls
        calls+=1
        while rows:
            free=[];enforced=[]
            for row in rows:
                if not row:return True
                if len(row)==1:enforced.append(next(iter(row)))
                else:free.append(row)
            if enforced:
                rhs=tuple(r-sum(v)for r,v in zip(rhs,zip(*enforced)))
            if not free:return any(v>=0 for v in rhs)
            bounds=[tuple(map(max,zip(*row)))for row in free]
            slack=tuple(sum(v)-r for r,v in zip(rhs,zip(*bounds)))
            if min(slack)<=0:return True
            rows=[{a for a in row if all(best[j]-a[j]<slack[j]for j in range(n))}
                  for row,best in zip(free,bounds)]
            if sum(map(len,rows))==sum(map(len,free)):break
        if not rows:return any(v>=0 for v in rhs)
        q=max(range(len(rows)),key=lambda i:max(
                 F(max(k)-min(k),limit)for k,limit in zip(zip(*rows[i]),slack)))
        selected=rows[q];rest=rows[:q]+rows[q+1:]
        return all(negate(rest,tuple(r-x for r,x in zip(rhs,opt)))for opt in selected)
    assert negate(tab,initial)
    return calls
def synthetic():
    rng=random.Random(149128);n=0;tested=0
    for _ in range(120):
        t=rng.randrange(2,6);m=rng.randrange(2,5);g=rng.randrange(10,80)
        choices=range(m)
        def proposal(u):
            p=rng.randrange(15)
            return u,rng.randint(0,p),p
        W=[ex.Hull(g,tuple(tuple(proposal(u)for u in choices)for j in range(t)))
                     for _ in range(rng.randrange(2,8))]
        assert all(w.q for w in W)
        loss,plan,steps,width=rb.optimize(W)
        verify(W,plan,loss)
        def worst(z):
            def direct(obj):
                selected=[obj.rows[j][u]for j,u in enumerate(z)]
                return 1-F(5*sum(x[1]for x in selected),4*sum(x[2]for x in selected)+g)/obj.q
            return max(map(direct,W))
        assert loss==min(worst(z)for z in itertools.product(choices,repeat=t))
        n+=1;tested+=m**t
    print("small minimax problems",n,"assignments",tested,flush=True)
def worlds(row):
    return list(dict.fromkeys(rb.model(row["archive"],row["pool"],int(row["ref"])-1,row["mask"],"",
         row["policy"],v if row["mode"]=="N"else 0,v) for v in range(7)))
def main():
    synthetic()
    from focal_source import case
    for stem in ("pairs","focus","seven"):
        values=ex.load("common-"+stem+".csv");branches=0
        for row in values:
            info=row if stem!="focus"else dict(case(row["case"]),policy=row["policy"])
            if stem=="pairs":info=dict(info,donor=info["left"] if info["mode"]=="F" else "-")
            W=worlds(info)if stem=="seven"else rb.objects(info)
            branches+=verify(W,list(map(int,row["plan"].split())),row["cost"])
        print("proof",stem,len(values),"rows",branches,"nodes",flush=True)
if __name__=="__main__":main()
