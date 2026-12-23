"""Comparisons. Every flag here is per panel, never per tie-breaking run."""
import hashlib,itertools as it
from functools import reduce
import numpy as np
from solver import optimize
from matrices import (codes,tags,thresholds,policies,fields,members,panel_code,
                      enumerate_panels,published,comparisons,sampler)
def together(arrays):
    return reduce(np.bitwise_and,arrays)
def either(arrays):
    return reduce(np.bitwise_or,arrays)
def compare(m,unchanged,identical,totals,f0,f1):
    """R, RO, P, PO and U (union across policies). Feasibility at each type separately."""
    null=1<<m
    def flags(l,r,base,plus=None):
        band=(l&r)==0
        exact=band[:,0].any(axis=1)
        certain=band & (((l|r)&null)==0)
        yes=certain.any(axis=2)
        g=base["aligned"]
        u=base["triple"]&g
        out=dict(**base,
                 table_diff=~base["same_table"],
                 aligned_diff=g&~base["same_table"],
                 aligned_equal=g&base["equal"],eligible=u,
                 disjoint=exact,aligned_disjoint=g&exact)
        if plus is not None:out.update(plus)
        assert not (yes[:,0]&base["same_table"]).any()
        assert not (yes[:,1:]&~yes[:,:-1]).any()
        for a,k in enumerate(thresholds):
            ok=yes[:,a];v=g&ok
            out["switch"+str(k)]=ok
            out["aligned_switch"+str(k)]=v
            out["untyped_equal_switch"+str(k)]=v&base["equal"]
            out["round1_switch"+str(k)]=v&base["round1"]&~base["equal"]
            out["round2_switch"+str(k)]=v&base["round2"]&~base["equal"]
            out["strict"+str(k)]=ok&u
        return out,certain,l,r
    allcases={}
    for j,(a,b)in enumerate(zip(f0,f1,strict=True)):
        assert np.array_equal(a.g,b.g)
        eq=a.h*b.den==b.h*a.den
        tr=a.single&b.single&(a.h==b.h)&(a.p==b.p)
        r1=(a.display(1)==b.display(1))
        r2=(a.display(2)==b.display(2))
        assert not ((~eq&tr)|(eq&(~r1|~r2))).any()
        b0=dict(all=np.ones_like(eq),aligned=unchanged,totals=totals,
            same_table=identical[j//2],equal=eq,triple=tr,round1=r1,round2=r2)
        assert not ((unchanged&~totals)|(b0["same_table"]&~eq)).any()
        allcases[policies[j]]=flags(a.choices,b.choices,b0)
    any_policy=list(allcases.values())
    base={k:together(z[0][k]for z in any_policy) for k in b0}
    globalcounts=base["triple"]&together((a.h==f0[0].h)&(a.p==f0[0].p)for a in f0)
    def extra():
        d=dict(one_triple=globalcounts)
        for j,k in enumerate(thresholds):
            d["each"+str(k)]=together(z[0]["strict"+str(k)]for z in any_policy)
            d["common_type"+str(k)]=base["triple"]&unchanged&together(
                          z[1][:,j,:]for z in any_policy).any(axis=1)
        return d
    common=flags(either(a.choices for a in f0),either(a.choices for a in f1),base,extra())
    for k in thresholds:
        s=str(k)
        assert not ((common[0]["strict"+s]&~common[0]["common_type"+s])|
                    (common[0]["common_type"+s]&~common[0]["each"+s])).any()
    allcases["U"]=common
    return allcases

def counts(f,i):
    return [int(f.h[i]),int(f.p[i]),int(f.g[i])]
def tagbits(row):
    return int(sum(1<<i for i,yes in enumerate(row)if yes))
def observation(z,q,idx,header,mask,policy,a,b,draw=None,full=False):
    st,c,l,r=z
    hit=bool(st["strict0"][idx])
    base=dict(header,mask=int(mask),policy=policy)
    if draw is not None:base["draw"]=int(draw)
    if full:
        base.update({k:int(v[idx])for k,v in st.items()})
    else:
        base.update({k:int(v[idx])for k,v in st.items() if k.startswith("strict")})
    if policy!="U":
        j=policies.index(policy)
        for side,f in (("a",a[j]),("b",b[j])):
            base.update({side+w:x for w,x in zip("HPG",counts(f,idx))})
            base[side+"Unique"]=int(f.single[idx])
    for k,e in enumerate(thresholds):
        base["types"+str(e)]=tagbits(c[idx,k])
    if not full or hit:
        base["choices"]="/".join(" ".join(str(i)+"="+str(l[idx,j,i])+"-"+str(r[idx,j,i])
                                   for i in np.flatnonzero(c[idx,j]))for j in range(len(thresholds)))
    return base

def signature(g,table,ix):
    """Exact count-table signature up to provider order, retaining both policies.
    Provider names and archive identity do not enter. Each provider is paired
    across sides. The null action has a common interpretation everywhere.
    """
    vals=[]
    for i in ix:
        vals.append(b''.join(T[i].astype("<i8").tobytes()for T in table))
    return hashlib.sha256(int(g).to_bytes(8,"big")+b"".join(sorted(vals))).hexdigest()

def scope(A,pool,r):
    return dict(archive=A.archive,pool=pool,ref=r+1,status=A.excluded(pool,r))
def summary(z,header,restrict=slice(None)):
    return dict(header,**{k:int(v[restrict].sum())for k,v in z[0].items()})

def census(A,r,pool,sink):
    columns=A.order[pool];roster=A.pool[pool];m=len(columns)
    panels=enumerate_panels(m)
    code=[panel_code(v)for v in panels]
    assert len(set(code))==len(panels)==2**m-1-m
    mask=np.asarray([[i in p for i in range(m)]for p in panels],bool)
    sel={code.index(panel_code(p)):name for name,p in published(pool,roster).items()}
    g=int(A.g[:,r].sum())
    raw=[{z:v[columns] for z,v in A.tables(r,k).items()}for k in (False,True)]
    memo={}
    def fitted(key):
        def solve(T,skip):
            tok=T.tobytes(),skip
            if tok not in memo:
                memo[tok]=optimize(T,mask,g,skip)
            return memo[tok]
        return [solve(t[key],skip)for t in raw for skip in (False,True)]
    prefix=scope(A,pool,r)
    same=lambda bad:~mask[:,bad].any(axis=1)
    on_time=None
    if pool=="CoNLL14":
        on_time=mask[code.index(panel_code(published(pool,roster)["on_time"]))]
    nbad={pair:A.same_input(r,*pair)[columns] for pair in it.combinations(range(7),2)}
    for cmp,x,y in comparisons():
        md,d,i,j=cmp
        hdr=dict(prefix,**fields(cmp))
        nochange=same((nbad[i,j]>0) if d<0 else np.zeros(m,dtype=bool))
        T0,T1=raw[0][x],raw[0][y]
        totals=same((T0.sum(axis=1)!=T1.sum(axis=1)).any(axis=1))
        identical=[same((u[x]!=u[y]).any(axis=(1,2)))for u in raw]
        a,b=fitted(x),fitted(y)
        flags=compare(m,nochange,identical,totals,a,b)
        both=[t[q]for t in raw for q in (x,y)]
        def sig(z):return signature(g,both,panels[z])
        for policy,rec in flags.items():
            head=dict(hdr,policy=policy)
            v=summary(rec,head)
            sink("census",v)
            if on_time is not None:
                wh=~mask[:,~on_time].any(axis=1)
                assert int(wh.sum())==247
                sink("ontime",summary(rec,head,wh))
            if md!="X":
                for z,label in sel.items():
                    row=observation(rec,cmp,z,hdr,code[z],policy,a,b,full=True)
                    sink("named",dict(row,panel=label,signature=sig(z)))
            for z in np.flatnonzero(rec[0]["strict0"]):
                row=observation(rec,cmp,z,hdr,code[z],policy,a,b)
                sink("hits",dict(row,signature=sig(z)))
    print("census",prefix,len(panels),"panels",len(memo),"distinct fits",flush=True)

def subsample(A,r,sink):
    """Yield paired samples across all panels. Inputs have a common row order."""
    draws=np.asarray([sampler(A.archive,A.n,w)for w in range(256)])
    assert draws.shape==(256,500)and (np.diff(draws,axis=1)>0).all()
    g=A.g[draws,r].sum(axis=1)
    keys=[(0,0),(0,6),(6,6)]
    def many(z,prop):
        T=A.by_pattern(r,*z,prop)
        # Small blocks restrict peak memory.
        dims=(len(g),A.m,len(tags),2)
        out=np.empty(dims,dtype=np.int64)
        for i in range(0,len(g),4):
            out[i:i+4]=T[A.rows[draws[i:i+4]]].sum(axis=1)
        return out
    raw=[{z:many(z,k)for z in keys}for k in (False,True)]
    bad=((A.proposals[0]!=A.proposals[6])|(A.hits[0][:,r]!=A.hits[6][:,r]))
    mismatch=bad[A.rows[draws]].any(axis=1)
    for pool,roster in A.pool.items():
        cols=A.order[pool];m=len(cols)
        for label,panel in published(pool,roster).items():
            mask=np.zeros((len(g),m),bool)
            mask[:,panel]=True
            ix=[cols[i]for i in panel]
            def fit(q):
                return [optimize(u[q][:,cols],mask,g,o)for u in raw for o in (False,True)]
            x=(0,0);a=fit(x)
            for cmp,y in [(("N",-1,0,6),(6,6)),(("F",0,0,6),(0,6))]:
                header=dict(scope(A,pool,r),panel=label,**fields(cmp))
                equal=~mismatch[:,ix].any(axis=1) if cmp[0]=="N"else np.ones(len(g),bool)
                totals=(raw[0][x][:,ix].sum(axis=2)==raw[0][y][:,ix].sum(axis=2)).all(axis=(1,2))
                same=[(u[x][:,ix]==u[y][:,ix]).all(axis=(1,2,3))for u in raw]
                b=fit(y)
                flags=compare(m,equal,same,totals,a,b)
                for policy,rec in flags.items():
                    head=dict(header,policy=policy,mask=panel_code(panel))
                    sink("simulation",summary(rec,head))
                    # Encode all 256 Bernoulli vectors in draw order (low bit draw zero).
                    def bits(arr):
                        return np.packbits(arr,bitorder="little").tobytes()[::-1].hex()
                    sink("draws",dict(head,**{k:bits(v)for k,v in rec[0].items()}))
                    for z in np.flatnonzero(rec[0]["strict0"]):
                        row=observation(rec,cmp,z,header,panel_code(panel),policy,a,b,draw=z)
                        comb=[t[q][z,cols]for t in raw for q in (x,y)]
                        sink("sample_hits",dict(row,signature=signature(g[z],comb,panel)))
    print("draws",A.archive,r+1,len(g),flush=True)
