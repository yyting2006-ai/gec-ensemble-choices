"""Public, non-string event ledgers and deterministic aggregation for the audit."""
import sys, itertools as it, hashlib, random, json
from functools import cached_property
from pathlib import Path
import numpy as np
assert __debug__, "Do not disable validation"
path=Path(__file__).resolve().parent
data=path/"data"
expected=path/"expected"
def read(f):
    return json.loads(f.read_bytes())
tags=read(data/"origins.json")["tags"]
assert len(tags)==len(set(tags))==54
codes="200 223 230 231 232 233 300".split()
versions=list(range(7))
pairs=list(it.combinations(versions,2))
thresholds=[0,1,10,50,100]
policies="R RO P PO".split()
archives="BEA CoNLL FCE-dev Wiki-dev FCE-test Wiki-test".split()
def panel_code(panel):
    return sum(1<<i for i in panel)
def members(code):
    return tuple(i for i in range(int(code).bit_length())if int(code)&(1<<i))
def enumerate_panels(m):
    return tuple(z for i in range(2,m+1)for z in it.combinations(range(m),i))
def published(name,roster):
    full=tuple(range(len(roster)))
    if name=="Lin":
        assert roster==["uedinms","kakao","tohoku"]
        return dict(C1=(0,1),C2=(0,2),C3=(1,2),C4=full)
    if name=="CoNLL14":
        return dict(on_time=tuple(i for i,n in enumerate(roster)
                        if n not in ("IITB","IPN","PKU","UFC")),all=full)
    return dict(all=full)
def comparisons(extended=True):
    for i,j in pairs:
        yield ('N',-1,i,j),(i,i),(j,j)
        for d in versions if extended else (i,):
            yield ('F' if d==i else 'X',d,i,j),(d,i),(d,j)
def fields(z):
    mode,d,i,j=z
    return dict(mode=mode,donor=codes[d] if d>=0 else "-",left=codes[i],right=codes[j])
def sampler(group,n,r):
    assert n>=500 and 0<=r<256
    s=f"GEC-R3-v1|{group}|{r}".encode("ascii")
    seed=int.from_bytes(hashlib.sha256(s).digest(),"big")
    return sorted(random.Random(seed).sample(range(n),500))
class Scores:
    """For each distinct per-input proposal pattern, map edits to integer H and P."""
    def __init__(self,archive):
        a=read(data/(archive+".json"))
        assert archive in archives and archive==a["archive"]
        self.a=a; self.archive=archive
        self.rows=np.asarray(a["rows"],np.int64)
        self.g=np.asarray(a["refs"],np.int64)
        self.n,self.m=self.rows.shape
        assert self.n==a["n"]==len(self.g)
        self.nref=self.g.shape[1]
        self.order=a["order"]
        self.pool=a["pools"]
        self.p=len(a["patterns"])
        assert self.rows.min()==0 and self.rows.max()==self.p-1 and len(np.unique(self.rows))==self.p
        assert sorted(it.chain(*self.order.values()))==list(range(self.m))
        assert all(len(self.order[k])==len(v)==len(set(v))for k,v in self.pool.items())
        self.events=np.asarray(a["edits"],np.int64)
        assert self.events.shape[1]==self.nref+7 and self.events.min()>=-1 and self.events.max()<len(tags)
        assert self.events[:,self.nref:].min()>=0 and self.g.min()>=0
        self.keys=[];self.ids=[];self.hits=[];self.proposals=[]
        for k in versions:
            ix,ed=zip(*((j,u)for j,pt in enumerate(a["patterns"])for u in pt[k]))
            ix=np.asarray(ix,np.int64);ed=np.asarray(ed,np.int64)
            self.keys.append(ix);self.ids.append(ed)
            assert 0<=ed.min()<=ed.max()<len(self.events)
            h=np.stack([np.bincount(ix[self.events[ed,r]>=0],minlength=self.p)
                        for r in range(self.nref)],1)
            self.hits.append(h)
            self.proposals.append(np.bincount(ix,minlength=self.p))
            assert np.all(h[self.rows]<=self.g[:,None,:]) and np.all(h<=self.proposals[-1][:,None])
        assert sum(v[self.rows].sum()for v in self.proposals)==a["sizes"]["edits"]
        self.native=np.asarray(a["native_changes"],np.int64)
        assert self.native.shape==(len(pairs),self.m)
        self.pt_hist=self.hist(self.rows)
    def hist(self,rows):
        return np.stack([np.bincount(y,minlength=self.p)for y in rows.T])
    def same_input(self,r,i,j):
        bad=((self.proposals[i]!=self.proposals[j])|(self.hits[i][:,r]!=self.hits[j][:,r]))
        mismatch=bad[self.rows].sum(axis=0)
        assert (mismatch<=self.native[pairs.index((i,j))]).all()
        return mismatch
    def labels(self,r,d,j,prop):
        ev=self.events
        hit=ev[:,r]>=0
        lab=ev[:,j+self.nref]
        return hit, lab if prop else np.where(hit,ev[:,r],lab)
    def by_pattern(self,r,d,j,prop):
        hit,lab=self.labels(r,d,j,prop)
        ix=self.keys[d];ed=self.ids[d]
        ind=ix*len(tags)+lab[ed]
        def tab(x):return np.bincount(x,minlength=self.p*len(tags)).reshape(self.p,len(tags))
        z=np.stack((tab(ind[hit[ed]]),tab(ind)),axis=-1)
        assert np.array_equal(z.sum(axis=1),np.stack((self.hits[d][:,r],self.proposals[d]),1))
        return z
    def transitions(self,r,d,j):
        ev=self.events
        out=[]
        ed=self.ids[d];ix=self.keys[d]
        t=ev[ed,r];lab=ev[ed,self.nref+j]
        for w in self.pt_hist:
            z=np.zeros((len(tags),len(tags)),np.int64)
            ok=t>=0
            np.add.at(z,(t[ok],lab[ok]),w[ix[ok]])
            out.append([[int(u),int(v),int(z[u,v])]for u,v in zip(*np.nonzero(z))])
        return out
    def aggregate(self,r,d,j,prop):
        hit,lab=self.labels(r,d,j,prop)
        ix=self.keys[d];ed=self.ids[d];t=lab[ed]
        v=hit[ed]
        counts=np.zeros((self.m,len(tags),2),np.int64)
        for c,w in enumerate(self.pt_hist):
            np.add.at(counts[c,:,0],t[v],w[ix[v]])
            np.add.at(counts[c,:,1],t,w[ix])
        assert np.all(counts[:,:,0]<=counts[:,:,1])
        assert np.array_equal(counts.sum(axis=1),self.pt_hist@np.stack((self.hits[d][:,r],self.proposals[d]),1))
        return counts
    def tables(self,r,prop=False):
        return {(d,j):self.aggregate(r,d,j,prop) for d,j in it.product(versions,repeat=2)}
    def sanity(self):
        if self.archive=="BEA":
            for c,k in enumerate(self.pool["Lin"]):
                h,p,b=np.transpose(self.a["declared"][k])
                assert ((h+b).sum()==self.g.sum() and
                    np.array_equal(self.aggregate(0,0,0,False)[c],np.stack((h,h+p),1)))
        for r in range(self.nref):
            for d,j in ((0,0),(0,6),(6,6)):
                for prop in (False,True):
                    T=self.by_pattern(r,d,j,prop)
                    assert np.array_equal(self.aggregate(r,d,j,prop),T[self.rows].sum(axis=0))

    def excluded(self,pool,r):
        """Use diagnostic strata without altering any system or document."""
        bad=self.a["declared"].get("_reconstruction",[])
        org=["ref"+str(r)]
        causes=[]
        for d,i,names,*details in bad:
            if d==0 and any(w in org for w in names):causes.append("reference")
            if any(w.endswith("@"+pool)for w in names):causes.append("system")
        return "+".join(sorted(set(causes))) or "ok"
