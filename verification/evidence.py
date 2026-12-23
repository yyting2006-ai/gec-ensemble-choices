"""Numerical assertions for the manuscript. No fitting or data acquisition."""
import sys, collections, itertools, csv, json
from pathlib import Path
from fractions import Fraction as F
if __name__=="__main__":sys.path.insert(0,str(Path(__file__).resolve().parent))
import exact as ex

def read(name):return json.loads((ex.data/(name+".json")).read_bytes())
def get(key,**where):
    return [r for r in ex.load(key+".csv")if all(r[k]==str(v)for k,v in where.items())]
def one(key,**where):
    s=get(key,**where);assert len(s)==1,(key,where,len(s))
    return s[0]
def check(row,columns,values):
    counts=[int(row[k])for k in columns.split()]
    assert counts==values,(columns,counts,values)
def validate():
    grid=17323*21
    assert grid==363783 and grid*6==2182698
    freq={"N":[[103258,415,1,1,0,0,0],[103111,256,0,0,0,0,0],
               [103008,208,95,79,70,1,1],[102794,41,13,13,1,1,0]],
          "F":[[112798,8894,2649,2518,24,0,0],[108816,4900,751,635,2,0,0],
               [105938,2077,1195,1141,132,1,1],[104878,1064,541,489,34,1,0]]}
    for mode in ["N","F"]:
        for code,truth in zip(ex.regimes,freq[mode]):
            r=one("table-frequency",mode=mode,policy=code,frame="raw")
            check(r,"all aligned eligible eligible_diff strict0 strict1 strict10 strict50 strict100",
                     [grid,137461 if mode=="N"else grid]+truth)
            assert sum(int(z["all"])for z in get("by-size",mode=mode,policy=code))==grid
        check(one("table-panels",mode=mode,policy="R",kind="published",range="grid"),
              "all eligible switch0 strict0 strict10",[84,24,52,0,0])
        check(one("table-panels",mode=mode,policy="R",kind="published",range="primary"),
              "all switch0 switch10 strict0",[4,4,0,0])
        check(one("table-panels",mode=mode,policy="R",kind="transfer",range="primary"),
              "all switch0 switch10 strict0",[20,20,11,0]if mode=="N"else [20,18,7,0])
        check(one("by-release",mode=mode,policy="R",left=200,right=300),
              "all aligned eligible strict0 strict10",[17323,114,2,0,0]if mode=="N"else[17323,17323,160,43,8])
        for code,dups,extra in zip(("R","PO"),([0,1]if mode=="N"else[15,10]),[384,114]):
            check(one("table-ontime",mode=mode,policy=code),"all strict10",[10374,0])
            r=one("table-frequency",frame="unique",mode=mode,policy=code)
            check(r,"all strict10",[122660 if mode=="N"else 121817,dups])
            check(one("table-frequency",frame="raw",mode="X",policy=code),"all strict10",[grid*6,extra])
            assert not any(int(z["strict10"])for z in get("by-pool",mode=mode,policy=code)
                       if z["pool"]in ("Pillars","Later"))
        for panel,n in zip(["C1","C2","C3","C4"],[8,38,(365 if mode=="N"else 177),1]):
            check(one("applications",mode=mode,case=panel,loss=0),"n forced",[4477,n])
            check(one("applications",mode=mode,case=panel,loss=10),"n forced",[4477,0])
    for r in get("table-union"):check(r,"each0 common_type0 strict0",[0,0,0])
    check(one("table-two-rules",mode="F"),"both0 both1 both1_union both10",[8,8,8,0])
    check(one("by-set",mode="F",policy="R",range="grid"),
          "same_changed_table common_changed only_null strict0",[1402,4843,0,2649])
    check(one("table-frequency",mode="F",policy="R",frame="raw"),
          "untyped_equal_switch10 round1_switch10 round2_switch10",[44,8877,1012])
    check(one("by-pool",mode="F",policy="R",pool="SEEDA"),"strict0 strict10",[2384,0])
    check(one("by-pool",mode="F",policy="R",pool="Wiki-test"),"all strict10",[4788,15])
    check(one("active-summary",mode="F",policy="R",pool="all",loss=10),
             "n fit_hit joint distinct_joint",[24,10,6,3])
    check(one("active-summary",mode="F",policy="R",pool="Wiki-test",loss=10),
             "n fit_hit joint distinct_joint",[15,10,6,3])
    for r in get("bound-summary"):assert r["swap_out10"]==r["actual_out10"]
    for code,expected in [("R",[2649,2159,2625]),("PO",[541,322,507])]:
        check(one("bound-summary",mode="F",policy=code),"pairs out10 swap_out10",expected)
    raw=get("exchange",mode="F",policy="R",status="ok")
    assert [sum(r["matches"]=="1"and F(r["exact"])>F(1,1000)for r in raw),
            sum(r["matches"]=="1"and F(r["exact"])<=F(1,1000)for r in raw)]==[24,2601]
    for s,p,values in [("wikiR","R",[180,388,2104]),("wikiPO","PO",[153,334,1862]),
            ("modern","PO",[628,1108,2441]),("native","PO",[34,100,2441]),
            ("sample","PO",[300,424,796]),("adverb1","R",[762,1410,2441]),("adverb1","PO",[744,1333,2441])]:
        rec=one("table-exhibits",case=s,policy=p)
        check(rec,"la lp G ra rp left_unique right_unique",values+values[:2]+[1,1])
    c=read("rendered")
    assert c["inputs"]==1312 and c["changed"]==25
    assert c["changes_untyped"]==[[0,0]]*8
    for k,row in enumerate(c["evaluation"]):
        for r in row:
            assert r["H_P_G"]==([[34,100,2441]]*2 if k==0 else [[53,100,3418],[54,100,3418]])
            assert r["different_input_counts"]==23
    assert [c["official"][k]["printed"][2]for k in ("first","second","IITB","UFC")]==[
                                         "0.1186","0.1188","0.0590","0.0784"]
    assert sum(r["comparisons"]for ar in ["BEA","CoNLL","Wiki-test"]
           for r in read("fresh-"+ar)["checks"])==69648
    for name,application,policy,k,labels,n,diff,conf in [
          ("native","fit","PO",50,"follow",1312,25,0),
          ("sample","Blind","PO",10,"fixed",4477,97,105),
          ("sample","Blind","PO",10,"follow",4477,123,112),
          ("modern","fit","PO",10,"fixed",1312,46,25),
          ("wikiR","Wiki-dev","U",10,"fixed",992,20,4),
          ("wikiPO","Wiki-dev","U",10,"fixed",992,18,3)]:
        z=one("applications",case=name,application=application,policy=policy,loss=k,labels=labels)
        check(z,"n forced conflict",[n,diff,conf])
    v=one("blind",panel="C2",policy="PO",draw=149)
    check(v,"isolated changed10 both10",[1167,36,35])
    check(one("blind",panel="C4",left=200,right=223,mode="F",policy="R",draw=""),"changed0",[9])
    z=get("BEA-named",pool="Lin",mode="F",policy="R")
    assert [sum(int(r[c])for r in z)for c in ("round1_switch0","round2_switch0")]==[19,1]
    for pol,v,n in [("R",[6,4,5,2,7],25),("PO",[2,3,1,3,9],18)]:
        check(one("table-samples",mode="F",policy=pol),"all strict10",[6144,n])
        assert [int(r["any"])for r in get("table-draws",mode="F",policy=pol,loss=10)]==v
    assert all(int(q["strict0"])==0 for q in get("table-samples",mode="N"))
    r=one("table-decisions",mode="N",policy="R",kind="all",loss=10)
    check(r,"n local freeze_old both seven",[24,13,4,10,7])
    check(one("table-decisions",mode="F",policy="R",kind="all",loss=10),"n seven",[24,15])
    assert len(get("published-plans"))==432
    assert max(int(r["max_states"])for r in get("common-seven"))==1112
    assert [sum(int(r["repository_diff"])for r in get("display-check",version=k))
              for k in ex.names]==[10,14,15,15,15,15,12]
    for k,results in [("last",[5,4,15]),("previous",[4,2,18])]:
        q=get("last-version",mode="N",strategy=k)
        assert [sum(r["new_pass"]==j for r in q)for j in ("all","some","none")]==results
    print("Numerical claims agree with the ledgers.")
if __name__=="__main__":validate()
