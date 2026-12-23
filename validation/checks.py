"""Cross-checks on the additional prose claims and in-memory negative controls."""
from pathlib import Path
import sys,collections,copy,json
if __name__=="__main__":sys.path.insert(0,str(Path(__file__).resolve().parent))
import frame as v,results as r,witness
from witness import records

def audit():
    def reject(job,row,tree):
        try:witness.audit(job,row,tree)
        except (AssertionError,ValueError):return
        raise AssertionError("Malformed proof unexpectedly passed")
    certs=json.loads((v.here/"expected"/"proof-tree.json").read_bytes())
    plans=records("joint")
    tests=0
    for job,row,tree in zip(witness.instances(),plans,certs,strict=True):
        if job[:3]==("test-638","fixed",10):
            assert tree[-1][0][-1]==[99,[[3,None],[5,None]]]
            a=copy.deepcopy(tree);a[-1][0][-1][1].pop()
            reject(job,row,a);tests+=1
            b=copy.deepcopy(tree);b[-1][0][-1]=None
            reject(job,row,b);tests+=1
            reject(job,dict(row,r_plan=row["l_plan"]),tree);tests+=1
            # One nonconflicting input cannot match with provider 3 and
            # three others cannot match with provider 5 at type 45.
            y=[0,0,0]
            models=job[3];a,b=models["R"]
            costs=[witness.cost(c,10)for c in (a,b)]
            for n,p in job[4]:
                aa,bb=p
                if 45 not in dict(aa[0]):continue
                assert all(j>=0 for ll,h in p for plan,j in h)
                choices=[]
                for s,(ll,raw)in enumerate(p):
                    data={tuple(q):z for q,z in raw}
                    ix=[t for t,g in ll].index(45)
                    opts=v.raw.options(ll,[costs[s]])
                    assert set(opts)==set(data)
                    choices.append((ix,ll,data))
                left=set(choices[0][2].values())
                ix,layout,codes=choices[1]
                for i,u in enumerate((3,5)):
                    right={z for plan,z in codes.items()if layout[ix][1][plan[ix]]&(1<<u)}
                    y[i]+=left.isdisjoint(right)*n
                y[2]+=n
            assert y==[1,3,4]
        if job[:3]==("test-27","union",10):
            a=copy.deepcopy(tree);a[-1].pop()
            reject(job,row,a);tests+=1
        if job[:3]==("sample-case","follow",10):
            reject(job,dict(row,omitted="0"),tree);tests+=1
    assert tests==5
    print("Verified provider example and rejection of",tests,"deliberate proof faults.",flush=True)
def check(save=False):
    audit()
    checks=[]
    def add(name,val,target):
        assert val==target,(name,val,target)
        checks.append(dict(metric=name,value=val))
    c=records("coverage");s=records("sensitivity");rr=records("references")
    numerical=records("by-rule");z=records("minima")
    add("score_checks",sum(int(q["records"])for q in c),575024)
    add("excess_unmatched",sum(int(q["repeated_uncredited"])for q in c),86)
    add("cases",len(s),263)
    un=r.group(s,"archive pool ref mode left right mask")
    add("distinct_comparisons",len(un),245)
    union=[q for q in s if int(q["union"])]
    add("union_switch",len(union),8)
    assert all(q["archive"]=="Wiki-test"for q in union)
    add("union_classes",len(r.group(union,"archive pool ref mode mask signature policy")),5)
    add("reference_substitutions",sum(len(q["retained"].split())-1 for q in rr),307)
    assert len(rr)==263 and all(len(q["retained"].split())>=2 and q["at0"]==q["at10"]for q in rr)
    add("recurrences_any_type",sum(len(q["at0"].split())-1 for q in rr),0)
    for rule,n,fail in [("P",202,72),("PO",35,0),("R",24,0),("RO",2,0)]:
        block=[q for q in s if q["policy"]==rule]
        add("cases_"+rule,len(block),n)
        add("no_clean_optimum_at_least_one_side_"+rule,sum(not int(q["both_clean"])for q in block),fail)
    for loss,n in (("0",0),("10",1)):
        add("PO_can_duplicate_loss_"+loss,sum(int(q["can_duplicate"])for q in numerical if
            q["target"]=="fit"and q["labels"]=="fixed"and q["policy"]=="PO"and q["loss"]==loss),n)
    for mode,n in (("fixed",255),("follow",263)):
        add("fit_"+mode+"_locally_positive",sum(int(q["certified"])for q in numerical if q["target"]=="fit"and
             q["labels"]==mode and q["loss"]=="10"),n)
    add("residual_forced_two",sum(q["minimum"]=="2"for q in records("residual-minima")),8)
    add("certified_minima_transfer",len(z),62)
    add("terminal_nodes_transfer",sum(int(q["leaves"])for q in z),444)
    by={i:row for i,row in v.hits("Wiki-test")}
    assert collections.Counter(q["policy"]for q in by.values())=={"R":15,"P":2,"RO":2}
    add("wiki_test_transfer",len(by),19)
    for label,n,m,early in (("fixed",19,10,15),("union",12,6,8)):
        subs=[q for q in z if q["application"]==label and q["case"].startswith("test-")]
        assert len(subs)==19 and all(q["loss"]=="10"for q in subs)
        add("transfer_"+label+"_locally_positive",sum(int(q["sentence"])>0 for q in subs),early)
        add("transfer_"+label+"_positive",sum(int(q["minimum"])>0 for q in subs),n)
        tab=collections.defaultdict(set)
        for q in subs:
            obs=by[int(q["case"].split("-")[1])]
            tab[r.key(obs,"pool ref mask policy signature")].add(int(q["minimum"]))
        assert all(len(d)==1 for d in tab.values())
        add("transfer_"+label+"_distinct",len(tab),10)
        add("transfer_"+label+"_positive_distinct",sum(min(d)>0 for d in tab.values()),m)
        if label=="fixed":
            add("transfer_minimum_low",min(min(d)for d in tab.values()),1)
            add("transfer_minimum_high",max(max(d)for d in tab.values()),38)
    for label,kept,forced,found,leaves in (("fixed",4372,97,97,1),("follow",4365,123,132,31)):
        hit,=[q for q in z if q["case"]=="sample-case"and q["loss"]=="10"and q["application"]==label]
        for t,x in zip(("safe","sentence","minimum","leaves"),(kept,forced,found,leaves)):
            add("sample_"+label+"_"+t,int(hit[t]),x)
    r.emit("claims",checks,save)
if __name__=="__main__":check()
