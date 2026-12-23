"""Resolve every zero fitting-set lower bound in the two primary applications.
This check is post hoc. Positive local bounds already certify a changed input.
"""
from pathlib import Path
import sys,json,gzip,collections,itertools
if __name__=="__main__":sys.path.insert(0,str(Path(__file__).resolve().parent))
import frame as v
import results as r
import joint,certificate,witness
def jobs():
    ledger=[z for z in witness.records("consequences")if z["target"]=="fit"and z["loss"]=="10"]
    assert len(ledger)==526
    for k in v.archives:
        rows=[z for z in ledger if z["archive"]==k and z["forced"]=="0"]
        if not rows:continue
        info=json.loads(gzip.decompress(v.path(k).read_bytes()))
        members=dict(v.hits(k))
        hist={(i,t,l):a for i,t,l,a in info["tables"]}
        for z in rows:
            line=int(z["line"]);member=members[line]
            assert z["labels"]=="fixed"
            data=[(n,info["pats"][i])for i,n,new in hist[line,"fit",z["labels"]]]
            job=(k+"-"+str(line),z["labels"],10,v.models(member,z["labels"]),data)
            yield job,z
def run(save=False):
    # Numerical aliases must have equal fitting rows and *equal, complete*
    # local pattern records to reuse a search. Every witness is rechecked.
    store={};cases=[];proofs=[];out=[]
    for job,z in jobs():
        name,kind,e,models,inputs=job
        index=v.cc.encode([[[o.g,o.rows]for pair in models.values()for o in pair],inputs])
        if index not in store:
            plan=joint.solve(job)
            cert=certificate.build(job,plan["upper"])
            store[index]=plan,cert
        base,old=store[index]
        chosen=dict(base,case=name)
        proof=[name,*old[1:]]
        info=witness.audit(job,chosen,proof)
        assert info["omitted"]==int(z["conflict"])and info["sentence"]==0
        out.append(info)
        cases.append(chosen)
        proofs.append(proof)
    assert len(out)==8 and all(d["minimum"]==2 for d in out)
    r.emit("residual-plans",cases,save)
    r.emit("residual-minima",out,save)
    b=v.cc.encode(proofs)+b"\n"
    target=v.here/"expected"/"residual-proofs.json"
    if save:
        with target.open("xb")as f:f.write(b)
    assert target.read_bytes()==b
    print("Every formerly unresolved fitting-set case has a positive minimum.",flush=True)
if __name__=="__main__":run()
