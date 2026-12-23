"""Exhaustive small instances including zero maxima, ties and boundary equalities."""
import sys
from pathlib import Path
if __name__=="__main__":sys.path.insert(0,str(Path(__file__).resolve().parent))
import numpy as np,random,itertools,collections
from fractions import Fraction as F
from matrices import thresholds,panel_code
from solver import optimize
from comparison import compare
def brute(T,opt,g,allow):
    m=len(T);size=len(T[0]);totals={}
    fields=[i for i,ok in enumerate(allow) if ok]+[m]*int(opt)
    for z in itertools.product(fields,repeat=size):
        a=b=0
        for i,u in enumerate(z):
            if u<m:
                h,p=map(int,T[u][i])
                a+=h;b+=p
        totals[z]=(F(5*a,4*b+g),a,b)
    q=max(v[0] for v in totals.values())
    pts={v[1:]for v in totals.values()if v[0]==q}
    def feasible(k):
        return [z for z,v in totals.items()if 10000*v[0]>=(10000-k)*q]
    flags=[[panel_code(set(z[t]for z in feasible(k)))for t in range(size)]for k in thresholds]
    return q,pts,flags,totals
def main():
    rng=random.Random(900532)
    n=total=multiple=0
    for m,size in ((2,3),(3,4),(4,3)):
        cols=[[bool(k&(1<<u))for u in range(m)]for k in range(1<<m)if k.bit_count()>=2]
        mask=np.array(cols*3,bool)
        g=np.array([int(rng.randint(1,50))for _ in mask])
        def make():
            p=int(rng.randrange(22))
            return [int(rng.randrange(p+1)),p]
        for rep in range(4):
            group=[];traces=[]
            for side in range(2):
                fits=[];checks=[]
                for policy in (0,1):
                    T=np.array([[[make()for i in range(size)]for _ in range(m)]for row in mask],dtype=np.int64)
                    if rep==0:T[...,0]=0
                    if rep==1:T[:,-1]=T[:,0]
                    for skip in (False,True):
                        sol=optimize(T,mask,g,skip)
                        vals=[]
                        for j,row in enumerate(mask):
                            q,pts,flags,t=brute(T[j],skip,int(g[j]),row)
                            n+=1;total+=len(t)
                            assert q==F(5*int(sol.h[j]),int(sol.den[j]))
                            assert (int(sol.h[j]),int(sol.p[j]))in pts and (len(pts)==1)==sol.single[j]
                            for dec in (1,2):assert round(q*10**(2+dec))==sol.display(dec)[j]
                            assert flags==sol.choices[j].tolist()
                            vals.append((q,pts,flags,{z for z,v in t.items()if v[0]==q}))
                            multiple+=int(len(pts)>1)
                        checks.append(vals);fits.append(sol)
                traces.append(checks);group.append(fits)
            ones=np.ones(len(mask),bool)
            flags=compare(m,ones,[~ones,~ones],ones,*group)
            for j in range(len(mask)):
                for idx,(policy,(stat,c,l,r))in enumerate(flags.items()):
                    terms=range(4)if idx==4 else [idx]
                    good=all(len(traces[0][i][j][1])==1 and traces[0][i][j][1]==traces[1][i][j][1]for i in terms)
                    assert good==stat["eligible"][j]
                    if idx<4:assert stat["disjoint"][j]==traces[0][idx][j][3].isdisjoint(traces[1][idx][j][3])
                    for z,k in enumerate(thresholds):
                        def allowed(side,t):
                            return {v for i in terms for v in range(m+1)if traces[side][i][j][2][z][t]&(1<<v)}
                        for t in range(size):
                            a,b=allowed(0,t),allowed(1,t)
                            assert c[j,z,t]==(a.isdisjoint(b)and m not in a|b)
                        assert stat["strict"+str(k)][j]==(good and c[j,z].any())
    # The less successful provider enters exactly on each requested nonzero boundary.
    for k in thresholds[1:]:
        T=np.asarray([[[10000,10000]],[[10000-k,10000]]])
        x=optimize(T,np.ones((1,2),bool),10000,True)
        assert x.choices[0,:,0].tolist()==[1 if a<k else 3 for a in thresholds]
    # Equal, positive fractional scores with two distinct count triples.
    tie=optimize(np.array([[[1,1]],[[2,3]]]),np.ones((1,2),bool),4)
    assert not tie.single[0]and tie.choices[0,0,0]==3
    print("Exhaustive instances",n,"assignments",total,"nonunique totals",multiple)
    print("Four included tolerance boundaries and a positive equal-score count tie verified.")
if __name__=="__main__":main()
