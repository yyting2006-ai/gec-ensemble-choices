"""Finite arithmetic tests of the paper constructions, separate from the census."""
import sys,itertools,math,collections,random
from pathlib import Path
from fractions import Fraction as F
if __name__=="__main__":sys.path.insert(0,str(Path(__file__).resolve().parent))
import exact as ex
import robust as rb
from dispersion import spread

def construct(n):
    # Independent token positions 0..3 are the four reference replacements.
    # Position 4 contains a single unsuccessful proposal for the first source.
    assert n>=1
    gold={(i,j):j//2 for i in range(n) for j in range(4)}
    u={(i,j):gold[i,j]for i,j in gold if i==0 or j%2==0}
    v={(i,j):gold[i,j]for i,j in gold if i==0 and j%2==0 or i>0 and j%2==1}
    pairs=[[dict(u),dict(v)]for _ in range(2)]
    for s in (0,1):pairs[s][0][0,4]=s
    assert sum(x[k]!=y[k]for x,y in zip(*pairs)for k in x)==1
    assert [set(x)for x in pairs[0]]==[set(x)for x in pairs[1]]
    H=2*n+1;D=12*n+4
    critical=F(1,6*n+3)
    optimum=F(5*H,D)
    assert critical==1-F(5,6)/optimum
    texts=[]
    for code in ex.regimes:
        allow=range(3)if code.endswith("O")else range(2)
        worlds=[];targets=[]
        for s,options in enumerate(pairs):
            ledger=[]
            for t in range(2):
                vec=[]
                for j in allow:
                    if j==2:vec.append((j,0,0));continue
                    local={k for k,a in options[j].items()if
                        (gold[k]if k in gold and code.startswith("R")else a)==t}
                    vec.append((j,len(set(gold)&local),len(local)))
                ledger.append(tuple(vec))
            obj=ex.Hull(4*n,tuple(ledger))
            worlds.append(obj)
            assert obj.unique and obj.nopt==1 and obj.q==optimum
            assert (obj.h,obj.p,obj.g)==(H,H,4*n)
            assert obj.allowed==[(1-s,),(s,)]
            observed={}
            for z in itertools.product(allow,repeat=2):
                chosen=[k for t,b in enumerate(z)if b!=2 for k,a in options[b].items()if a==t]
                keys=set(chosen)
                assert len(keys)==len(chosen)
                y=F(5*len(keys&set(gold)),4*len(keys)+4*n)
                observed[z]=y
                if y==optimum:
                    assert z==(1-s,s) and keys<=set(gold)
                    assert collections.Counter(i for i,j in keys)=={i:(3 if i==0 else 2)for i in range(n)}
                    targets.append(keys)
            assert len(observed)==len(allow)**2
            assert observed[0,0]==observed[1,1]==F(5,6)
            assert sorted(observed.values(),reverse=True)[:2]==[optimum,F(5,6)]
        a,b=worlds
        for t in (0,1):
            assert ex.critical(2,([a],[b]),t)==critical
            assert spread(2,a,b,t,critical)==0
            assert spread(2,a,b,t,F())>0
        assert len(targets)==2 and {i for i,j in targets[0]^targets[1]}==set(range(n))
        texts.append(targets)
        if n in (1,2,3,166,167):
            assert rb.optimize(worlds)[0]==critical
    assert all(v==texts[0]for v in texts)
    return critical
def count_vectors(worlds):
    states={(0,)*(2*len(worlds))}
    for t in range(len(worlds[0].rows)):
        increments={tuple(c for w in worlds for c in w.detail(t)[u])for u in worlds[0].detail(t)}
        states={tuple(a+b for a,b in zip(x,y))for x in states for y in increments}
    def evaluate(v):
        return tuple(F(5*v[2*j],4*v[2*j+1]+w.g)for j,w in enumerate(worlds))
    scores=set(map(evaluate,states))
    optimum=tuple(map(max,zip(*scores)))
    assert list(optimum)==[w.q for w in worlds]
    return min(max(1-a/b for a,b in zip(q,optimum))for q in scores)
def partition(weights):
    # The two NP membership/reduction instances use only counts. Enumerate
    # all choices, including abstention and non-abstention on the auxiliary row.
    W=sum(weights);h=2*W;n=len(weights);g=n*h
    rows=[tuple(((s,h,h),(1-s,h,h+w),(2,0,0))for w in weights)+
          (((s,0,W),(1-s,0,0),(2,0,0)),)for s in range(2)]
    worlds=[ex.Hull(g,r)for r in rows]
    assert all(obj.q==1 for obj in worlds)
    cut=F(1,5*n+1)
    loss=rb.optimize(worlds)[0]
    truth=any(2*sum(k*w for k,w in zip(z,weights))==W for z in itertools.product([0,1],repeat=n))
    assert truth==(loss<=cut)
    minimum=W
    for choices in itertools.product(range(3),repeat=n+1):
        a=b=0
        for z,w in zip(choices,weights):
            if z==0:b+=w
            if z==1:a+=w
        if choices[-1]==0:a+=W
        if choices[-1]==1:b+=W
        hits=h*(n-choices[:-1].count(2))
        regret=1-F(5*hits,4*(hits+max(a,b))+g)
        if regret<=cut:assert 2 not in choices[:-1]and a==b==W//2
        minimum=min(minimum,regret)
    assert minimum==loss==count_vectors(worlds)
    return truth,3**(n+1)
def main():
    values=[*range(1,201),997,1312]
    q={n:construct(n)for n in values}
    assert max(n for n in q if q[n]>F(1,1000))==166
    print("One changed label",len(q),"sizes x 4 policies. Threshold at n=166",q[166])
    ws=[u for i in range(1,6)for u in itertools.combinations_with_replacement(range(1,6),i)]
    ws.extend([(1,2**130,2**130+1),(2**190,2**190+1)])
    out=[partition(u)for u in ws]
    print("Partition checks",len(out),"positive",sum(y for y,c in out),"assignments",sum(c for y,c in out))
if __name__=="__main__":main()
