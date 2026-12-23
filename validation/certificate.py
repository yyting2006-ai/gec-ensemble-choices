"""Produce lower-bound proofs as trees of provider choices.

A null leaf says that already the local output sets cannot meet often enough
to beat the specified number. The separate verifier checks every such leaf.
"""
from pathlib import Path
import sys,collections,json,csv,io
if __name__=="__main__":sys.path.insert(0,str(Path(__file__).resolve().parent))
import joint as j
from frame import here,cc
def records(name):
    return list(csv.DictReader(io.StringIO((here/"expected"/(name+".csv")).read_text("utf-8"))))
def split(rec,pair,e,target):
    base,pending,full=rec
    if base>=target:return None
    caps,terms=j.options(pair,e)
    def node(p,room,required):
        if required<=0:return None
        if not p:raise ValueError("A better witness may exist")
        weight=collections.Counter()
        for factor,n in p.items():
            for t in {t for rect in factor for t,u in rect}:weight[t]+=n
        delta,t=j.conditioned(p,terms,full)
        if not delta:t=max(sorted(weight),key=weight.get)
        s=t//j.N
        children=[]
        for u,c in sorted(terms[t].items()):
            if c>room[s]:continue
            d,q=j.expand(p,full,t,u)
            budget=list(room);budget[s]-=c
            children.append([u,node(q,budget,required-d)])
        assert children
        return [t,children]
    return node(pending,caps,target-base)
def build(job,target):
    name,kind,e,models,inputs=job
    safe,drop=j.make(inputs,models,e)
    trees=[]
    for a,b,pair in j.pairs(models):
        caps,terms=j.options(pair,e)
        rec=j.constraints(safe,a,b,terms)
        proof=split(rec,pair,e,target)
        trees.append([a,b,proof])
    return [name,kind,e,target,trees]
def run(save=False):
    plan=[]
    for z,job in zip(records("joint"),j.jobs(),strict=True):
        assert (z["case"],z["application"],int(z["loss"]))==job[:3]
        plan.append(build(job,int(z["upper"])))
    b=cc.encode(plan)+b"\n"
    dest=here/"expected"/"proof-tree.json"
    if save:
        with dest.open("xb")as f:f.write(b)
    assert dest.read_bytes()==b
    print("Branch certificates",len(plan),"bytes",len(b))
if __name__=="__main__":run()
