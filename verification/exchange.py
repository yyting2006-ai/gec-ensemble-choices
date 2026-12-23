"""Additional analytic sensitivity check, using only exact optimum rows.
The one-row exchange calculation leaves all other assignments fixed.
"""
from fractions import Fraction as F
import sys,io,csv
from pathlib import Path
if __name__=="__main__":sys.path.insert(0,str(Path(__file__).resolve().parent))
import exact as ex
def squeeze(m,left,right,t,card):
    h=left.h;p=left.p;g=left.g
    assert h>0 and (h,p,g)==(right.h,right.p,right.g)
    D=4*p+g
    def direct(obj):
        row=obj.detail(t)
        prior={row[a]for a in obj.allowed[t]}
        (x,y),=prior
        return {v:1-F(D*(h+a-x),h*(D+4*(b-y)))for v,(a,b)in row.items()}
    u,v=direct(left),direct(right)
    one=min([max(u[j],v[j])for j in u if j<m]+[u.get(m,F(1)),v.get(m,F(1))])
    omega=delta=bound=""
    if card:
        A,B=left.detail(t),right.detail(t)
        assert all(A[i][0]==B[i][0]for i in A)
        changes={i:A[i][1]-B[i][1]for i in A if i!=m}
        omega=max(changes.values())-min(changes.values())
        delta=changes[right.allowed[t][0]]-changes[left.allowed[t][0]]
        assert omega>=delta>0
        bound=F(2*omega,D+2*omega)
        assert one<=F(2*delta,D+2*delta)<=bound
    return one,omega,delta,bound
def work(archive):
    records=ex.load(archive+"-hits.csv")
    margins=ex.load(archive+"-margins.csv")
    for j,r in enumerate(records):
        if r["policy"]=="U":continue
        margin=margins[j]
        assert int(margin["line"])==j+2 and margin["source"]=="hits"
        exact=F(margin["critical"])
        m,models=ex.analyze(r)
        l,b=models[r["policy"]]
        entry=r["policy"].startswith("R")and r["mode"]!="N"
        effects=[squeeze(m,l,b,t,entry)for t in ex.decode(r["types0"])]
        upper=max(v[0]for v in effects)
        assert exact<=upper
        yield dict(archive=archive,line=j+2,pool=r["pool"],ref=r["ref"],status=r["status"],
                   policy=r["policy"],mode=r["mode"],exact=str(exact),swap=str(upper),
                   dispersion=(str(max(v[-1]for v in effects))if entry else ""),
                   matches=int(upper==exact),excl10=int(upper<=F(1,1000)),
                   gate10=(int(max(v[-1]for v in effects)<=F(1,1000))if entry else ""))
def run(save=False):
    rows=[]
    for ar in "BEA CoNLL FCE-dev Wiki-dev FCE-test Wiki-test".split():rows.extend(work(ar))
    buf=io.StringIO()
    w=csv.DictWriter(buf,fieldnames=rows[0].keys(),lineterminator="\n")
    w.writeheader();w.writerows(rows)
    p=ex.expected/"exchange.csv"
    if save:
        with p.open("xb")as f:f.write(buf.getvalue().encode())
    else:assert p.read_bytes()==buf.getvalue().encode()
    print("Direct exchange checked",len(rows),"records")
if __name__=="__main__":run()
