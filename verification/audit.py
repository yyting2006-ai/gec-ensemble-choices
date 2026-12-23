"""Offline audit. The command line only reads files. Run with python -B audit.py."""
import sys,hashlib,csv,io,collections,time,platform
from pathlib import Path
if __name__=="__main__":sys.path.insert(0,str(Path(__file__).resolve().parent))
assert __debug__ and sys.dont_write_bytecode,"Use python -B without optimization"
from matrices import archives,expected,data,Scores
from comparison import census,subsample
def encode(rows):
    if not rows:return b"empty\n"
    buf=io.StringIO()
    columns=list(dict.fromkeys(k for row in rows for k in row))
    w=csv.DictWriter(buf,fieldnames=columns,lineterminator="\n")
    w.writeheader()
    w.writerows(rows)
    return buf.getvalue().encode()
def get(archive,k):
    with (expected/(archive+"-"+k+".csv")).open(encoding="utf-8",newline="")as f:
        return list(csv.DictReader(f))
def evaluate(group,save=False,emit=None):
    start=time.monotonic()
    A=Scores(group);A.sanity()
    log={k:[]for k in ("census","named","hits","ontime","simulation","draws","sample_hits")}
    def sink(k,item):log[k].append(item)
    for r in range(A.nref):
        for pool in A.pool:census(A,r,pool,sink)
        subsample(A,r,sink)
    assert sum(x["strict0"]for x in log["simulation"])==len(log["sample_hits"])
    assert sum(x["strict0"]for x in log["census"])==len(log["hits"])
    for k,rows in log.items():
        name=group+"-"+k+".csv"
        path=expected/name
        blob=encode(rows)
        if emit is not None:emit(name,blob)
        elif save:
            with path.open("xb")as f:f.write(blob)
        else:assert path.read_bytes()==blob, ("output disagreement",name)
        print(name,len(rows),hashlib.sha256(blob).hexdigest(),flush=True)
    print(group,"elapsed seconds",round(time.monotonic()-start,1),flush=True)
def main():
    print(platform.python_version(),flush=True)
    import argparse
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("archive",nargs="*",help=", ".join(archives))
    a=p.parse_args()
    for k in a.archive or archives:
        assert k in archives
        evaluate(k)
    print("Matched all requested replay files.")
if __name__=="__main__":main()
