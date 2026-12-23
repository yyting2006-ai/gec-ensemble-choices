"""Check global minimum differences with pure-integer provider costs, complete
plans and explicit branches. No calls to the generator, its constraint
compression, its objective or its decision search are needed in this verifier.
"""
from pathlib import Path
import sys,collections,itertools,json,csv,io,gzip
from fractions import Fraction as F
if __name__=="__main__":sys.path.insert(0,str(Path(__file__).resolve().parent))
from frame import ex,fs,app,raw,here
import frame as v
import results as r
def records(name):
    return list(csv.DictReader(io.StringIO((here/"expected"/(name+".csv")).read_text("utf-8"))))
def instances():
    test="Wiki-test"
    info=json.loads(gzip.decompress(v.path(test).read_bytes()))
    ref=dict(v.hits(test))
    for line,target,tag,hist in info["tables"]:
        if target!="transfer":continue
        row=ref[line]
        records=[(n,info["pats"][id])for id,n,fresh in hist]
        yield "test-"+str(line),tag,10,ex.analyze(row,tag=="union")[1],records
    for k in ("BEA",test):
        for desc,book in json.loads(app.input_path(k).read_bytes()):
            name,target,kind,mode,rules,limit=desc
            if target not in ("Blind","Wiki-dev"):continue
            for loss in (0,10):
                yield name+"-"+mode,kind if len(rules)==1 else "union",loss,app.fits(name,mode,rules),[
                    (n,pat)for n,fresh,pat in book]
def cost(o,e):
    # Start from a reduced target fraction, unlike the witness generator.
    q=o.q*F(10000-e,10000)
    norm=[]
    total=-q.numerator*o.g
    for row in o.rows:
        val={u:5*a*q.denominator-4*b*q.numerator for u,a,b in row}
        top=max(val.values());total+=top
        norm.append({u:top-v for u,v in val.items()})
    assert total>=0
    return total,[{u:x for u,x in row.items()if x<=total}for row in norm]
def fixed(code,layout,z):
    return all(mask[choice]&(1<<z[t])for choice,(t,mask)in zip(code,layout,strict=True))
def score(o,z):
    assert len(z)==len(o.rows)
    h=p=0
    for row,u in zip(o.rows,z):
        (x,y),=[(a,b)for v,a,b in row if v==u]
        h+=x;p+=y
    return 1-F(5*h,4*p+o.g)/o.q

def audit(job,choice,cert):
    name,label,e,models,records=job
    assert [name,label,e]==cert[:3]
    assert (choice["case"],choice["application"],int(choice["loss"]))==job[:3]
    goal=int(choice["upper"])
    assert goal==cert[3]and 0<=int(choice["sentence"])<=int(choice["rule_pair"])<=int(choice["lower"])<=goal
    picks=choice["left"],choice["right"]
    z=[list(map(int,choice[d+"_plan"].split()))for d in "lr"]
    weights=[{k:cost(m[s],e)for k,m in models.items()}for s in (0,1)]
    for side,k in enumerate(picks):
        x=score(models[k][side],z[side])
        assert x==F(choice["lr"[side]+"_loss"]) and 0<=x<=F(e,10000)
    safe=[];lost=0;bad=0;local=0
    for n,pat in records:
        pred=[];bag=[];danger=False
        for s,(layout,lines)in enumerate(pat):
            # Later lower-bound tests use only provider masks and output IDs.
            table={tuple(k):y for k,y in lines}
            opts={}
            for rule in models:
                keys=raw.options(layout,[weights[s][rule]])
                opts[rule]=[({t:parts[j]for (t,parts),j in zip(layout,k,strict=True)},table[k])for k in keys]
                if any(table[k]<0 for k in keys):danger=True
            pred.append(opts)
            out,=[y for k,y in table.items()if fixed(k,layout,z[s])]
            assert out in {y for _,y in opts[picks[s]]}
            bag.append(out)
        if danger:lost+=n;continue
        assert min(bag)>=0
        bad+=n*(bag[0]!=bag[1])
        a,b=({y for opt in p.values()for mask,y in opt}for p in pred)
        local+=n*a.isdisjoint(b)
        safe.append((n,pred))
    assert local==int(choice["sentence"])
    assert lost==int(choice["omitted"]) and lost+sum(n for n,_ in safe)==int(choice["n"])
    assert goal==bad
    constraints=cert[4]
    assert sorted((a,b)for a,b,t in constraints)==sorted(itertools.product(models,repeat=2))
    nodes=leaves=0;rootmin=None
    def guaranteed(a,b,context):
        # Ignoring other row costs here is a relaxation. Impossibility of
        # agreement in this superset implies impossibility for a real plan.
        total=0
        for n,opts in safe:
            possible=[]
            for s,rule in enumerate((a,b)):
                d=context[s]
                possible.append({y for mask,y in opts[s][rule]
                      if all(t not in d or m&(1<<d[t])for t,m in mask.items())})
            assert possible[0]and possible[1]
            if possible[0].isdisjoint(possible[1]):total+=n
        return total
    def visit(a,b,tree,room,context):
        nonlocal nodes,leaves
        if tree is None:
            leaves+=1
            assert guaranteed(a,b,context)>=goal
            return
        nodes+=1
        pos,children=tree
        s,t=divmod(pos,len(ex.labels))
        assert s in (0,1) and t not in context[s]
        available=weights[s][(a,b)[s]][1][t]
        assert [u for u,sub in children]==sorted(u for u,w in available.items()if w<=room[s])
        assert children
        for u,sub in children:
            subroom=list(room);subroom[s]-=available[u]
            context[s][t]=u
            visit(a,b,sub,subroom,context)
            del context[s][t]
    for a,b,tree in constraints:
        m=guaranteed(a,b,[{},{}])
        rootmin=m if rootmin is None else min(rootmin,m)
        visit(a,b,tree,[weights[0][a][0],weights[1][b][0]],[{},{}])
    assert rootmin==int(choice["rule_pair"])
    return dict(case=name,application=label,loss=e,n=int(choice["n"]),omitted=lost,
                safe=int(choice["n"])-lost,sentence=local,rule_pair=rootmin,minimum=goal,
                rules=len(constraints),branches=nodes,leaves=leaves)
def run(save=False):
    proofs=json.loads((here/"expected"/"proof-tree.json").read_bytes())
    checks=[audit(job,z,cert)for job,z,cert in zip(instances(),records("joint"),proofs,strict=True)]
    assert len(checks)==62
    original=records("consequences")
    prior=ex.load("applications.csv")
    for result in checks:
        case,mode=result["case"].split("-")
        kind=result["application"]
        if case=="test":
            tab,=[u for u in original if u["archive"]=="Wiki-test"and u["line"]==mode and
                  u["target"]=="transfer"and u["labels"]==kind and u["loss"]=="10"]
        else:
            tab,=[u for u in prior if u["case"]==case and u["mode"]==mode and u["application"]!="fit"
                  and u["labels"]==("fixed"if kind=="union"else kind)
                  and (kind!="union" or u["policy"]=="U")and int(u["loss"])==result["loss"]]
        assert int(tab["forced"])==result["sentence"] and int(tab["conflict"])==result["omitted"]
    r.emit("minima",checks,save)
    print("Verified exact minima on universally conflict-free inputs",len(checks),
          "leaves",sum(x["leaves"]for x in checks),flush=True)
if __name__=="__main__":run()
