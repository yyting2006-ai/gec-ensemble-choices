"""How frequent is double counting possible in the highlighted panels?
Record only the providers, proposed labels and credit flag of each shared key
that actually has inconsistent proposed labels. No spans or strings.
"""
import sys,json,collections,hashlib
from pathlib import Path
if __name__=="__main__":sys.path.insert(0,str(Path(__file__).resolve().parent))
import focal_source as fs,exact as ex
def build(cfg):
    x,E,refs=fs.extract(cfg,"CoNLL")
    raw=json.loads((ex.data/"fresh-CoNLL.json").read_bytes())["checks"]
    saved={}
    for name,*_ in fs.cases["CoNLL"]:
        p,ix,r,vers=fs.layout(name)
        known=next(v for v in raw if v["case"]==name)
        duos=[]
        for pos,(d,j)in enumerate(vers):
            items=[]
            for i in range(len(x)):
                key=collections.defaultdict(set)
                gold={z[:3]for z in refs[r][i]}
                for u in ix:
                    for z in E[d,j,(p,u)][i]:
                        key[z[:3]].add((u,ex.labels.index(z[-1])))
                for z,opts in key.items():
                    if len({t for _,t in opts})>1:
                        assert len({u for u,_ in opts})==len(opts)
                        items.append([int(z in gold),[list(a)for a in sorted(opts)]])
            assert [len(items),sum(q[0]for q in items)]==known["conflicting_type_keys"][pos]
            duos.append(sorted(items))
        saved[name]=duos
    return saved
if __name__=="__main__":
    import argparse
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--config",type=Path,required=True)
    p.add_argument("--noncommercial-research",action="store_true",required=True)
    a=p.parse_args()
    assert build(json.loads(a.config.read_text("utf-8-sig")))==json.loads((ex.data/"shared.json").read_bytes())
    print("Shared key groups verified.")
