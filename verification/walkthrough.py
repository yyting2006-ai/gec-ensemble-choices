"""An offline, standard-library entry point to the examples in the paper."""
import sys,json,math
from pathlib import Path
from fractions import Fraction as F
if __name__=="__main__":sys.path.insert(0,str(Path(__file__).resolve().parent))
import exact as ex, focal_source as fs, choose, blind, copy
def scenario(tag):
    row=fs.case(tag)
    names=ex.archive(row["archive"])["pools"][row["pool"]]
    panel=ex.decode(row["mask"])
    m,solutions=ex.analyze(row,True)
    left,right=solutions[row["policy"]]
    doc={"types":ex.labels,"providers":[names[j]for j in panel],
         "allow_abstention":row["policy"].endswith("O"),"tables":[]}
    for side,obj in zip(("left","right"),(left,right)):
        tbl=[[list(obj.detail(t)[u])for u in panel]for t in range(len(ex.labels))]
        doc["tables"].append(dict(name=row[side],G=obj.g,rows=tbl))
    return doc
def extract(tag,kind,t,limit):
    record=fs.case(tag)
    marks=ex.archive(record["archive"])["pools"][record["pool"]]
    columns=record["pool"];j=ex.labels.index(t)
    m,by=ex.analyze(record,True)
    found=ex.switches(m,by)
    print(tag,columns,"ref",record["ref"],record["left"],"to",record["right"],
          "donor",record["donor"],"draw",record.get("draw","full"))
    print("  shared component counts (hits, proposals)")
    l,r=by[kind]
    for u in ex.decode(record["mask"]):
        print(" ",marks[u],tuple(map(sum,zip(*(l.detail(k)[u]for k in range(len(ex.labels)))))))
    for p,(a,b)in by.items():
        print(" ",p,(a.h,a.p,a.g),(b.h,b.p,b.g),"one triple",a.unique and b.unique and
              (a.h,a.p,a.g)==(b.h,b.p,b.g),"threshold",str(ex.switches(m,{p:(a,b)}).get(j,0)))
    print(" ",t,"union switch threshold",found.get(j,0),"(count agreement tested separately)")
    for obj in (l,r):
        print(" ",kind,"F",obj.q,"optima",obj.nopt,"budget",limit)
        for u,h,p in obj.rows[j]:
            g=obj.losses(j)[u]
            print("   ",marks[u]if u<m else "abstain",(h,p),"loss",g,"allowed",g<=limit)
    assert ex.critical(m,([l],[r]),j)>limit
    doc=scenario(tag)
    example=ex.data/("example-"+tag+".json")
    if tag in {"native","modern","adverb1","wikiR","sample"}:
        assert doc==json.loads(example.read_bytes())
    info=choose.solve(doc,limit)
    assert not info["attainable"]and t in info["types_requiring_different_real_providers"]
    print("  minimum common loss for complete assignment",info["minimum_worst_loss"])
def check():
    doc=choose.demo()
    common=choose.solve(doc)
    assert common["minimum_worst_loss"]=="66263/70137200" and common["attainable"]
    assert not choose.solve(doc,F(9,10000))["attainable"]
    given={r["type"]:r["provider"]for r in ex.load("published-plans.csv")if r["panel"]=="C3"and r["mode"]=="N"}
    assert common["assignment"]==given
    native=scenario("native")
    point=choose.solve(native,F(8,955))
    assert not point["attainable"] and not point["types_requiring_different_real_providers"]
    assert point["types_with_no_shared_choice"]==["R:OTHER"]
    assert point["minimum_worst_loss"]=="32/2873"
    assert choose.solve(native,F(32,2873))["attainable"]
    assert not choose.solve(native,F(1,200))["attainable"]
    for val in [None, {}, dict(native,types=["x","x"]),dict(native,allow_abstention=1),
                dict(native,tables=[]), dict(native,providers=["x"])]:
        try:choose.solve(val)
        except ValueError:pass
        else:raise AssertionError("invalid input accepted")
    for val in [[2,1],[-1,5],[0.0,1],[True,2],[1],[7,9,1]]:
        x=copy.deepcopy(native);x["tables"][0]["rows"][0][0]=val
        try:choose.solve(x)
        except ValueError:pass
        else:raise AssertionError("bad count accepted")
    print("C3, seven environments",common["minimum_worst_loss"],"all 54 choices match")
    return common
def main():
    check()
    for args in (("wikiR","R","R:VERB:FORM",F(1,1000)),("native","PO","R:MORPH",F(1,200)),
                 ("modern","PO","R:VERB:SVA",F(1,1000)),("adverb1","PO","R:ADV",F(1,10000)),
                 ("adverb2","PO","R:ADV",F(1,10000)),("wikiPO","PO","R:VERB:FORM",F(1,1000)),
                 ("sample","PO","R:SPELL",F(1,1000))):
        extract(*args)
    # Display rounding on the published three-system combination.
    r,=[v for v in ex.load("BEA-named.csv")if v["pool"]=="Lin"and v["policy"]=="R"
          and v["mode"]=="F"and v["round2_switch0"]=="1"]
    a,b=[blind.get(r,"R",w)for w in (0,1)]
    assert round(10000*a.q)==round(10000*b.q)==5750 and a.q!=b.q
    assert (r["panel"],r["left"],r["right"])==("C4","200","223")
    assert {ex.labels[t]for t in ex.switches(3,{"R":(a,b)})}=={"M:VERB","U:PREP"}
    print("C4 rounded agreement",a.q,b.q)
if __name__=="__main__":main()
