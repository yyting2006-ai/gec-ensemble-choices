"""Integer optimization and exact feasible-provider sets for each tolerance.
All supported assignments choose one provider in every error category.
A final bit, at index m, is reserved for the optional null provider.
"""
import numpy as np
from typing import NamedTuple
from matrices import thresholds
class Fit(NamedTuple):
    h:np.ndarray
    p:np.ndarray
    g:np.ndarray
    single:np.ndarray
    choices:np.ndarray       # batch x tolerances x types, bitfields
    @property
    def den(self):
        return 4*self.p+self.g
    def display(self,decimals):
        y,b=divmod(5*self.h*10**(2+decimals),self.den)
        return y+((2*b>self.den)|((2*b==self.den)&(y%2==1)))

def bounds(table,g):
    # Bounds for all products, partial sums and differences, including near fits.
    assert table.dtype==g.dtype==np.dtype("int64") and table.shape[-1]==2
    assert np.all((0<=table[...,0])&(table[...,0]<=table[...,1]))
    m,t=table.shape[-3:-1]
    assert 2<=m<=14 and 1<=t<=1024
    assert 0<g.min()<=g.max()<=10**7 and table.max()<=10**7
    cap=int(table[...,1].max(axis=-2).sum(axis=-1).max())
    assert 16*10000*cap*(4*cap+int(g.max()))<2**63-1
    return cap
def optimize(raw,allow,g,optional=False):
    """raw: m x t x 2 or batch x m x t x 2. allow: panels x m.
    g: scalar or one per panel. All arrays use 64-bit integer arithmetic.
    """
    raw=np.asarray(raw,dtype=np.int64)
    if raw.ndim==3:raw=raw[None,...]
    n,m=allow.shape
    assert allow.dtype==bool and np.all(allow.sum(axis=1)>=2)
    assert raw.shape[0]in (1,n)and raw.shape[1]==m
    t=raw.shape[2]
    g=np.broadcast_to(np.asarray(g,np.int64),(n,))
    B=bounds(raw,g)
    # active shape: panel, type, provider. Skipping uses its own bit even for an empty row.
    active=allow[:,None,:]
    ht=raw[...,0].transpose(0,2,1)
    pt=raw[...,1].transpose(0,2,1)
    if optional:
        active=np.concatenate((active,np.ones((n,1,1),bool)),axis=2)
        ht=np.pad(ht,((0,0),(0,0),(0,1)))
        pt=np.pad(pt,((0,0),(0,0),(0,1)))
    x=np.arange(n)[:,None]if len(raw)>1 else 0
    y=np.arange(t)[None,:]
    a=np.zeros(n,dtype=np.int64)
    b=g.copy()
    reject=-(4*B+int(g.max())+1)**2
    def utility():
        return np.where(active,b[:,None,None]*ht-4*a[:,None,None]*pt,reject)
    for iteration in range(256):
        u=utility()
        col=u.argmax(axis=2)
        h0=ht[x,y,col];p0=pt[x,y,col]
        h=h0.sum(axis=1);p=p0.sum(axis=1)
        den=4*p+g
        increase=b*h-a*den
        assert increase.min()>=0
        if increase.max()==0:break
        a,b=h,den
    else:raise ArithmeticError("did not converge")
    # Rows are independent at the optimum. One tie with two different counts
    # already suffices for non-uniqueness of the aggregate.
    eq=(u==u.max(axis=2,keepdims=True))
    single=~(eq & ((ht!=h0[:,:,None])|(pt!=p0[:,:,None]))).any(axis=(1,2))
    bits=(1<<np.arange(ht.shape[-1],dtype=np.int64)).astype(np.uint16)
    def pack(x):return (x*bits).sum(axis=2,dtype=np.uint16)
    flags=[pack(eq)]
    assert flags[0].min()>0
    assert np.all(u.max(axis=2).sum(axis=1)==a*g)
    for k in thresholds[1:]:
        # Drop a common 5 and scale by 10000 * denominator.
        c=h*(10000-k)
        v=np.where(active,10000*den[:,None,None]*ht-4*c[:,None,None]*pt,
                   -(2**61))
        best=v.max(axis=2)
        budget=best.sum(axis=1)-c*g
        assert np.all(budget>=k*h*den)
        ok=(v>=(best-budget[:,None])[:,:,None]) & active
        bts=pack(ok)
        assert np.all((bts&flags[-1])==flags[-1])
        flags.append(bts)
    return Fit(h,p,g,single,np.stack(flags,axis=1))
