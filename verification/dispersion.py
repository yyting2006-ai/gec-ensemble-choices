"""Post-search general row bound and its specialization. Use integer products."""
from pathlib import Path
import sys,json,math,itertools,random,collections,csv,io
from fractions import Fraction as F
if __name__=="__main__":sys.path.insert(0,str(Path(__file__).resolve().parent))
import exact as ex, exchange
def spread(m,a,b,t,loss):
    # v = 5h - 4(1-loss)fp on each side. Test the range of differences,
    # with the maximum on one side and the minimum on the other.
    x,y=a.detail(t),b.detail(t)
    A=4*a.p+a.g;B=4*b.p+b.g
    assert a.h and b.h
    j,k=loss.numerator,loss.denominator
    points={u:(x[u][0]-y[u][0])*k*A*B-4*(k-j)*(a.h*x[u][1]*B-b.h*y[u][1]*A)
            for u in x if u<m}
    return max(points.values())-min(points.values())-j*(a.h+b.h)*A*B
def test(ar):
    records=ex.load(ar+"-hits.csv")
    margins=ex.load(ar+"-margins.csv")
    for j,r in enumerate(records):
        if r["status"]!="ok" or r["mode"]=="X" or r["policy"]=="U":continue
        m,objs=ex.analyze(r)
        a,b=objs[r["policy"]]
        h,p,g=a.h,a.p,a.g
        total=4*p+g
        assert a.q==b.q and (h,p,g)==(b.h,b.p,b.g)
        entry=margins[j]
        assert entry["source"]=="hits"and int(entry["line"])==j+2
        certs=dict(v.split("=")for v in entry["by_type"].split())
        for t in ex.decode(r["types0"]):
            label=ex.labels[t]
            critical=F(certs[label])
            assert spread(m,a,b,t,critical)>=0
            assert spread(m,a,b,t,F(0))>0
            error=spread(m,a,b,t,F(1,1000))
            assert (critical>F(1,1000))==bool(int(r["types10"])&(1<<t))
            assert critical<=F(1,1000) or error>0
            stable=all(a.detail(t)[u][0]==b.detail(t)[u][0] for u in a.detail(t))
            swap,w,d,limit=exchange.squeeze(m,a,b,t,stable)
            if stable:
                assert swap<=limit and (error>0)==(limit>F(1,1000))
            assert critical<=swap
            yield dict(archive=ar,line=j+2,mode=r["mode"],policy=r["policy"],
                type=label,threshold=str(critical),stable=int(stable),D=total,width=w,
                bound=str(limit),swap=str(swap),tight=int(spread(m,a,b,t,critical)==0),
                out10=int(error<=0),swap_out10=int(swap<=F(1,1000)),
                actual_out10=int(critical<=F(1,1000)))
def run(save=False):
    data=[r for a in "BEA CoNLL FCE-dev Wiki-dev FCE-test Wiki-test".split()for r in test(a)]
    out=[]
    for mode,policy in sorted(set((r["mode"],r["policy"])for r in data)):
        items=[r for r in data if (r["mode"],r["policy"])==(mode,policy)]
        compare=collections.defaultdict(list)
        for r in items:compare[r["archive"],r["line"]].append(r)
        c={k:sum(all(v[k]for v in group)for group in compare.values())
                 for k in ("out10","swap_out10","actual_out10")}
        out.append(dict(mode=mode,policy=policy,tests=len(items),pairs=len(compare),
             tight_types=sum(r["tight"]for r in items),**c))
    for name,rows in (("row-bounds",data),("bound-summary",out)):
        b=io.StringIO()
        w=csv.DictWriter(b,fieldnames=rows[0].keys(),lineterminator="\n")
        w.writeheader();w.writerows(rows)
        p=ex.expected/(name+".csv")
        if save:
            with p.open("xb")as f:f.write(b.getvalue().encode())
        else:assert p.read_bytes()==b.getvalue().encode()
        print(name,len(rows))
if __name__=="__main__":run()
