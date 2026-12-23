"""Independent witness checks. Standard library only. No imports from the batch
estimator. Enumerate the breakpoints of row envelopes, including negative
continuations only implicitly (all attainable scores are nonnegative).
"""
import sys,json,csv,math,hashlib,itertools,collections,random,functools
from fractions import Fraction as F
from pathlib import Path
here=Path(__file__).resolve().parent
data=here/"data"
expected=here/"expected"
labels=json.loads((data/"origins.json").read_bytes())["tags"]
eps=(0,1,10,50,100)
names=['200','223','230','231','232','233','300']
regimes=['R','RO','P','PO']
assert __debug__
def bitfield(indices):
    v=0
    for i in indices:v|=1<<i
    return v
def decode(mask):
    return tuple(i for i in range(int(mask).bit_length()) if int(mask)&(1<<i))
def load(name):
    with (expected/name).open(encoding="utf-8",newline="")as f:
        return list(csv.DictReader(f))
@functools.lru_cache(1)
def archive(k):
    d=json.loads((data/(k+".json")).read_bytes())
    assert d["archive"]==k
    return d
def ids(k,rep):
    n=archive(k)["n"]
    if rep=="":return range(n)
    s=("GEC-R3-v1|"+k+"|"+str(rep)).encode("utf-8")
    return random.Random(int(hashlib.sha256(s).hexdigest(),16)).sample(range(n),500)

@functools.lru_cache(3500)
def count(k,pool,r,rep,d,j,proposal):
    db=archive(k);rows=ids(k,rep)
    G=sum(db["refs"][w][r]for w in rows)
    cols=db["order"][pool];maps=[]
    pos=len(db["refs"][0])+j
    for m in cols:
        T=[[0,0]for t in labels]
        patterns=collections.Counter(db["rows"][w][m]for w in rows)
        for pat,mult in patterns.items():
            for idx in db["patterns"][pat][d]:
                rec=db["edits"][idx];hit=rec[r]>=0
                t=rec[pos]if (proposal or not hit)else rec[r]
                T[t][1]+=mult
                if hit:T[t][0]+=mult
        maps.append(tuple(tuple(x)for x in T))
    return G,tuple(maps)
@functools.lru_cache(128)
def native(k,pool,r,rep,i,j):
    db=archive(k)
    def pair(p,d):
        ids=db["patterns"][p][d]
        return sum(db["edits"][z][r]>=0 for z in ids),len(ids)
    bad={p for p in range(len(db["patterns"]))if pair(p,i)!=pair(p,j)}
    return tuple(all(db["rows"][w][c]not in bad for w in ids(k,rep))for c in db["order"][pool])
def readout(row,policy,side):
    k=row["archive"];p=row["pool"];r=int(row["ref"])-1
    rep=row.get("draw","");a,b=[names.index(row[n])for n in ("left","right")]
    panel=decode(row["mask"])
    j=[a,b][side];d=j if row["donor"]=="-" else names.index(row["donor"])
    g,T=count(k,p,r,rep,d,j,policy.startswith("P"))
    if row["donor"]=="-":assert all(native(k,p,r,rep,a,b)[v]for v in panel)
    N=len(T)
    null=(N,)if policy.endswith("O")else ()
    groups=tuple(tuple((u,*T[u][t])if u<N else (N,0,0) for u in panel+null)
                         for t in range(len(labels)))
    return N,g,groups
def score(h,p,g):
    return F(5*h,4*p+g)
@functools.lru_cache(40000)
def segments(cells):
    # Start at score 0. Move right to the first upward crossing.
    # At a tie, the line with fewer proposals wins on the right.
    h,p=max(cells,key=lambda a:(a[0],-a[1]))
    q=F(0);out=[(q,h,p)]
    while True:
        candidates=[(F(5*(h-a),4*(p-b)),b,a)for a,b in cells if b<p]
        if not candidates:break
        u,p,h=min(candidates)
        assert u>q
        out.append((u,h,p));q=u
    return out
class Hull:
    def __init__(self,g,groups):
        self.g=g;self.rows=groups
        changes=collections.defaultdict(list)
        for t,row in enumerate(groups):
            cells=tuple(sorted({(h,p)for _,h,p in row}))
            for x,h,p in segments(cells):changes[x].append((t,h,p))
        self.path=[]
        h=p=0;v=[(0,0)]*len(groups)
        for x in sorted(changes):
            for t,a,b in changes[x]:
                c,d=v[t];h+=a-c;p+=b-d;v[t]=(a,b)
            self.path.append((h,p,tuple(v)))
        self.q,self.h,self.p=max((score(h,p,g),h,p)for h,p,_ in self.path)
        self.allowed=[];mult=[]
        for t,row in enumerate(groups):
            f=lambda h,p:5*h*self.q.denominator-4*p*self.q.numerator
            optimum=max(f(a,b)for _,a,b in row)
            attained=[(u,a,b)for u,a,b in row if f(a,b)==optimum]
            self.allowed.append(tuple(u for u,_,_ in attained))
            mult.append(len(set(v[1:]for v in attained)))
        self.unique=all(n==1 for n in mult)
        self.nopt=math.prod(map(len,self.allowed))
        assert sum(max(5*h*self.q.denominator-4*p*self.q.numerator for u,h,p in row)
                    for row in groups)==g*self.q.numerator
        self.values={}
    def best(self,t):
        # Replacing one row on all path segments includes an optimum subject
        # to each forced provider. Remaining rows keep their envelope.
        if t not in self.values:
            tab={}
            for u,a,b in self.rows[t]:
                top,den=0,1
                for h,p,selected in self.path:
                    x,y=selected[t]
                    n=5*(h-x+a);d=4*(p-y+b)+self.g
                    if n*den>top*d:top,den=n,d
                tab[u]=F(top,den)
                assert tab[u]<=self.q and (tab[u]==self.q)==(u in self.allowed[t])
            self.values[t]=tab
        return self.values[t]
    def losses(self,t):
        if not self.q:return dict.fromkeys(self.best(t),F())
        return {u:1-q/self.q for u,q in self.best(t).items()}
    def detail(self,t):
        return {u:(h,p)for u,h,p in self.rows[t]}
@functools.lru_cache(3072)
def hull(g,table):return Hull(g,table)
def analyze(row,allpol=False,strict=True):
    order=regimes if row["policy"]=="U"or allpol else [row["policy"]]
    out={}
    for code in order:
        a,g,v=readout(row,code,0)
        b,r,w=readout(row,code,1)
        assert (a,g)==(b,r)
        left,right=hull(g,v),hull(g,w)
        if strict and (row["policy"]=="U"or code==row["policy"]):
            assert left.unique and right.unique
            assert (left.h,left.p)==(right.h,right.p)
            if row["policy"]!="U":
                assert (left.h,left.p,g)==tuple(int(row["a"+c])for c in "HPG")
                assert (right.h,right.p,g)==tuple(int(row["b"+c])for c in "HPG")
        out[code]=(left,right)
    return a,out
def critical(m,sides,t):
    # The first inclusion of a common option or of the empty action on either side.
    def losses(part):
        best={}
        for obj in part:
            for u,loss in obj.losses(t).items():
                best[u]=min(best.get(u,F(1)),loss)
        return best
    x,y=map(losses,sides)
    return min([max(x[k],y[k])for k in set(x)&set(y)if k<m]+[x.get(m,F(1)),y.get(m,F(1))])
def switches(m,fits):
    l,r=zip(*fits.values())
    def avail(aa,t):return set(itertools.chain(*(x.allowed[t]for x in aa)))
    force={}
    for t in range(len(labels)):
        x=avail(l,t);y=avail(r,t)
        if x.isdisjoint(y)and m not in x|y:
            u=critical(m,(l,r),t)
            assert u>0
            force[t]=u
    return force

def certify(row):
    m,Fits=analyze(row);z=switches(m,Fits)
    assert z
    trail=[]
    for k in eps:
        keep=sorted(t for t,c in z.items()if c>F(k,10000))
        assert int(row["types"+str(k)])==bitfield(keep)
        assert bool(keep)==bool(int(row["strict"+str(k)]))
        def eligible(t,side):
            return bitfield(u for obj in Fits.values()for u,loss in obj[side].losses(t).items()
                            if loss<=F(k,10000))
        trail.append(" ".join(f"{t}={eligible(t,0)}-{eligible(t,1)}"for t in keep))
    assert row["choices"]=="/".join(trail)
    # Independently verify the necessary dispersion bound at every active type.
    for name,(a,b) in Fits.items():
        h,p,g=a.h,a.p,a.g
        for t,c in z.items():
            assert h>0
            M=a.detail(t);N=b.detail(t)
            def spread(x):
                delta=[5*(M[u][0]-N[u][0])-4*(1-x)*a.q*(M[u][1]-N[u][1])
                       for u in M if u<m]
                return max(delta)-min(delta)
            assert spread(c)>=10*h*c
            if row["mode"]!="N" and name.startswith("R"):
                assert all(M[u][0]==N[u][0]for u in M)
                moves=[M[u][1]-N[u][1]for u in M if u<m]
                assert 2*(1-c)*(max(moves)-min(moves))>=c*(4*p+g)
    return z
def margins(group):
    for k in ["hits","sample_hits"]:
        rows=load(group+"-"+k+".csv")
        for j,row in enumerate(rows):
            levels=certify(row)
            yield dict(source=k,line=j+2,policy=row["policy"],status=row["status"],
                       critical=str(max(levels.values())),
                       by_type=" ".join(labels[t]+"="+str(q)for t,q in levels.items()))
        print("Independent envelope checks",group,k,len(rows),flush=True)
def encode(values):
    import io
    f=io.StringIO()
    w=csv.DictWriter(f,fieldnames="source line policy status critical by_type".split(),lineterminator="\n")
    w.writeheader();w.writerows(values)
    return f.getvalue().encode()
def run(group,save=False):
    p=expected/(group+"-margins.csv")
    b=encode(margins(group))
    if save:
        with p.open("xb")as f:f.write(b)
    else:assert b==p.read_bytes()
    print(p.name,hashlib.sha256(b).hexdigest(),flush=True)
if __name__=="__main__":
    for k in sys.argv[1:] or "BEA CoNLL FCE-dev Wiki-dev FCE-test Wiki-test".split():
        assert k in "BEA CoNLL FCE-dev Wiki-dev FCE-test Wiki-test".split()
        run(k)
