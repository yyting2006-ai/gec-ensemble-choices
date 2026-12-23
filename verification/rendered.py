"""Post-hoc final-text check for the unique primary native PO event.
Use all seven default extractors for the newly assembled strings, both
unaugmented references separately with fixed 2.0.0 reference segmentation,
then a separate official combined-reference M2 sensitivity check.
"""
import subprocess,io,tarfile,json,sys,os,hashlib
from pathlib import Path
if __name__=="__main__":sys.path.insert(0,str(Path(__file__).resolve().parent))
import collect as cc, source_data as db, exact as ex
from focal_source import case,clash,m2,ThreadPoolExecutor
def official(cfg,gold,xx,ys):
    exe=Path(cfg["python"]);lib=cc.local(cfg["scripts"])
    assert exe.is_absolute()and exe.is_file()and exe.resolve()==exe
    inp=cc.encode(dict(gold=gold,predictions={name:[" ".join(y)for y in yy]for name,yy in ys.items()}))
    cmd=[str(exe),"-s","-E","-B","-u",str(cc.here/"m2_worker.py"),str(lib)]
    p=subprocess.run(cmd,cwd=Path.cwd(),env=dict(os.environ,PATH=str(exe.parent)+os.pathsep+os.environ["PATH"]),
                     capture_output=True,input=inp,timeout=900)
    if p.returncode:raise RuntimeError("M2 subprocess failed, exit "+str(p.returncode))
    out=json.loads(p.stdout)
    for k in ("IITB","UFC"):
        assert out[k]["printed"][2]==dict(IITB="0.0590",UFC="0.0784")[k]
    return out
def data():
    conf=db.info["conll"]["ann"];buf=db.fetch(conf["url"],conf["bytes"])
    assert hashlib.sha256(buf).hexdigest()==conf["sha256"]
    with tarfile.open(fileobj=io.BytesIO(buf),mode="r:gz")as f:
        prefix="conll14st-test-data/noalt/official-2014."
        gold=f.extractfile(prefix+"combined.m2").read()
        assert hashlib.sha256(gold).hexdigest()=="07771f4653844f2732e1d93a5711181995ff2ae0828016a276ad1e7335c96085"
        rr=[]
        for k in ("0","1"):
            a,e,_=db.read_m2(f.extractfile(prefix+k+".m2").read().decode("utf-8-sig"),True)
            assert not rr or x==a
            x=a
            rr.append([db.restore(t,sorted(z,key=lambda q:q[:2]))for t,z in zip(a,e,strict=True)])
    s=db.get_archive("systems")
    return x,rr,gold.decode("utf8"),{k:db.tokens(s[k])for k in ("IITB","UFC")}
def work(cfg):
    raw=case("native")
    assert raw['strict50']=="1"
    m,solves=ex.analyze(raw);l,r=solves["PO"]
    panel=ex.decode(raw["mask"])
    xx,refs,gold,parents=data()
    def extract(k,columns):
        inputs=list(zip(xx,list(zip(*columns,strict=True)),strict=True))
        d=cc.encode(dict(pairs=inputs,versions=cc.triple(k)))
        ret=cc.run_worker(cfg,k,d)
        out=[]
        for idx,col in enumerate(columns):
            rows=[cc.decode(ed[idx],y)for ed,y in zip(ret,col,strict=True)]
            assert [db.restore(x,z)for x,z in zip(xx,rows,strict=True)]==col
            out.append(rows)
        return out
    with ThreadPoolExecutor(max_workers=3)as p:
        ref,base,new=list(p.map(extract,["200","223","300"],[refs]+[list(parents.values())]*2))
    def assemble(obj,cols):
        # Thus ties in the PO fit cannot vary any selected proposal.
        assert all(len(row)==1 or all(obj.detail(t)[i][1]==0 for i in row)
                   for t,row in enumerate(obj.allowed))
        out=[]
        table=[[[0,0]for t in db.tags]for c in panel]
        named=tuple(min(z)for z in obj.allowed)
        for i,x in enumerate(xx):
            edits=[]
            hits={v[:3]for v in ref[0][i]}
            for w,(u,col)in enumerate(zip(panel,cols)):
                for a,b,c,t in col[i]:
                    idx=db.tags.index(t)
                    table[w][idx][0]+=int((a,b,c)in hits)
                    table[w][idx][1]+=1
                    if named[idx]!=u:continue
                    assert not clash([z[:4]for z in edits],(a,b,c,u))
                    edits.append((a,b,c,u,t))
            out.append(tuple((a,b,c,t)for a,b,c,u,t in sorted(edits,key=lambda q:q[:2])))
        for w,u in enumerate(panel):
            for t,row in enumerate(table[w]):assert tuple(row)==obj.detail(t)[u]
        return out,[db.restore(x,z)for x,z in zip(xx,out)]
    A,U=assemble(l,base);B,V=assemble(r,new)
    ans={"inputs":len(xx),"changed":sum(a!=b for a,b in zip(U,V)),
         "different_records":sum(a!=b for a,b in zip(A,B))}
    assert ans["inputs"]==1312
    with ThreadPoolExecutor(max_workers=4)as p:
        m2out=p.submit(official,cfg["m2"],gold,xx,dict(parents,first=U,second=V))
        forms=[[A,B]]+list(p.map(lambda k:extract(k,[U,V]),cc.codes))
        ans["official"]=m2out.result()
    ans["changed_typed"]=[[sum(a!=b for a,b in zip(col,orig))
               for col,orig in zip(pair,[A,B])]for pair in forms]
    ans["changes_untyped"]=[[sum([v[:3]for v in a]!=[v[:3]for v in b]for a,b in zip(col,orig))
               for col,orig in zip(pair,[A,B])]for pair in forms]
    totals=[]
    for reference in ref:
        tasks=[[m2(x,reference[i]),[m2(x,ed[i])for arr in forms for ed in arr]]
               for i,x in enumerate(xx)]
        out=cc.run_worker(cfg,"200",cc.encode(tasks),"scorer_worker.py")
        total=[]
        for j in range(len(forms)):
            u,v=[[[h,h+f,h+t]for h,f,t,_ in row]for row in (
                   [a[2*j]for a in out],[a[2*j+1]for a in out])]
            total.append(dict(H_P_G=[list(map(sum,zip(*q)))for q in [u,v]],
                       different_input_counts=sum(a!=b for a,b in zip(u,v))))
        totals.append(total)
    ans["scoring"]=["records"]+cc.codes
    ans["evaluation"]=totals
    assert totals[0][0]["H_P_G"]==[[l.h,l.p,l.g]]*2
    return ans
if __name__=="__main__":
    import argparse
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--config",type=Path,required=True)
    p.add_argument("--noncommercial-research",action="store_true",required=True)
    a=p.parse_args()
    assert work(json.loads(a.config.read_text("utf-8-sig")))==json.loads((cc.here/"data/rendered.json").read_bytes())
    print("Rendered-output replay matched.")
