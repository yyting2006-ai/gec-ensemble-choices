"""Trace the cancellation at every type for all eight inspected fitting cases."""
from pathlib import Path
import sys,csv,io
if __name__=="__main__":sys.path.insert(0,str(Path(__file__).resolve().parent))
import exact as ex,focal_source as fs
def rows():
    for k,part in fs.cases.items():
        for name,*_,reg in part:
            r=fs.case(name)
            m,info=ex.analyze(r)
            names=ex.archive(k)["pools"][r["pool"]]+["abstain"]
            l,b=info[reg]
            assert l.unique and b.unique and (l.h,l.p)==(b.h,b.p)
            sums=[0]*4
            for j,label in enumerate(ex.labels):
                def atom(obj):
                    (h,p),={obj.detail(j)[i]for i in obj.allowed[j]}
                    return " ".join(names[i]for i in obj.allowed[j]),h,p
                x,h,p=atom(l);y,H,P=atom(b)
                sums=[a+d for a,d in zip(sums,(h,p,H,P))]
                yield dict(case=name,policy=reg,type=label,providers_A=x,h_A=h,p_A=p,
                         providers_B=y,h_B=H,p_B=P,change_hits=H-h,change_proposals=P-p)
            assert sums==[l.h,l.p,b.h,b.p]
def run(save=False):
    r=list(rows())
    effects={a["type"]:(a["change_hits"],a["change_proposals"])for a in r if a["case"]=="native"and
                 (a["change_hits"]or a["change_proposals"])}
    assert effects=={"R:MORPH":(1,7),"R:OTHER":(-1,-8),"R:VERB:SVA":(0,1)}
    buf=io.StringIO()
    w=csv.DictWriter(buf,fieldnames=r[0].keys(),lineterminator="\n")
    w.writeheader();w.writerows(r)
    p=ex.expected/"type-changes.csv"
    if save:
        with p.open("xb")as f:f.write(buf.getvalue().encode())
    else:assert buf.getvalue().encode()==p.read_bytes()
    print("Count cancellations checked",len(r),"rows",effects)
if __name__=="__main__":run()
