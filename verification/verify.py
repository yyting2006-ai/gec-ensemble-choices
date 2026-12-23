"""Read-only numerical replay for the CL paper. Run python -I -B -X utf8 verify.py."""
from pathlib import Path, PurePosixPath
import argparse, hashlib, json, io, csv, contextlib, sys, platform, time, gc
here=Path(__file__).resolve().parent
if __name__=="__main__":sys.path.insert(0,str(here))
if not (__debug__ and sys.dont_write_bytecode):
    raise SystemExit("Please run CPython with -B and without -O.")
def digest(f):
    with f.open("rb")as g:return hashlib.file_digest(g,"sha256").hexdigest()
def pinned():
    data=here/"data"
    frozen=data/"holdout-lock.json"
    assert digest(frozen)=="229ed98fb522651e2595eef52c00cf98153265f16ddea3621d39f7cecda43498"
    assert digest(data/"protocol.md")=="5498061ff9907d9466b087ecacf0fccbbff1f1d84247c3cd8a0b2beb03711dbb"
    material=json.loads(frozen.read_bytes())["hashes"]
    assert len(material)==31
    for k,v in material.items():
        assert digest(here/k)==v,k
    print("Verified the initial protocol and all 31 locked items.",flush=True)
def integrity():
    p=here/"SHA256SUMS"
    keys=set()
    for row in p.read_text("utf8").splitlines():
        h,key=row.split("  ",1)
        rel=PurePosixPath(key)
        assert not rel.is_absolute()and ".."not in rel.parts and key not in keys
        f=here/rel
        assert f.resolve()==f and f.is_relative_to(here)and f.is_file(),key
        assert digest(f)==h,key
        keys.add(key)
    assert all(p.relative_to(here).as_posix()in keys for d in ("data","expected")for p in (here/d).glob("*")if p.is_file())
    assert all(p.name in keys for p in here.glob("*.py"))
    print("Verified",len(keys),"distributed files.",flush=True)
    pinned()
def capture(label,fn):
    t=time.monotonic()
    out=io.StringIO()
    try:
        with contextlib.redirect_stdout(out):fn()
    except BaseException:
        print(out.getvalue()[-1000:]);raise
    print("  matched",label,"(%.1f s)"%(time.monotonic()-t),flush=True)
def checks(full=False):
    import numpy
    import audit, exact as ex, matrices as m, small, theory, walkthrough, blind, application
    import robust_check, duplicate, summaries, patterns, future, decompose
    print("Python",platform.python_version(),"NumPy",numpy.__version__,flush=True)
    capture("finite tests of row choices and boundaries",small.main)
    capture("both mathematical constructions",theory.main)
    capture("panel examples and common assignment tool",walkthrough.main)
    for k in m.archives:
        capture(k+" ledger structure",lambda:m.Scores(k).sanity())
    if full:
        import diagnostics, sets, robust, exchange, dispersion, active
        for k in m.archives:
            print("Recomputing",k,flush=True)
            capture("census, published panels and samples",lambda:audit.evaluate(k))
            capture("conditional counts, sizes, overlap",lambda:diagnostics.run(k))
            capture("independent score envelopes and thresholds",lambda:ex.run(k))
            gc.collect()
        capture("optimal assignment sets",sets.run)
        capture("all common assignments",robust.build)
        capture("direct exchanges",exchange.run)
        capture("general width inequality",dispersion.run)
        capture("disputed types with credited matches",active.run)
    def simple():
        assert blind.build()==(ex.expected/"blind.csv").read_bytes()
    capture("isolated blind inputs",simple)
    capture("shared edit key constraints",duplicate.run)
    capture("contributions of every type in eight examples",decompose.run)
    capture("branch verification of common losses",robust_check.main)
    capture("six earlier releases and last version",future.run)
    capture("empirical tables and rounding",summaries.run)
    capture("breakdowns by release, set, pool and size",patterns.run)
    capture("90 application bounds from output equivalence classes",application.verify)
    from evidence import validate
    capture("paper results",validate)
def main():
    p=argparse.ArgumentParser(description=__doc__)
    group=p.add_mutually_exclusive_group()
    group.add_argument("--full",action="store_true",help="recompute every expected CSV from the numerical inputs")
    group.add_argument("--quick",action="store_true",help="default. Check locked files and repeat selected calculations")
    group.add_argument("--hashes",action="store_true",help="integrity and protocol only. Standard library")
    args=p.parse_args()
    start=time.monotonic()
    integrity()
    if not args.hashes:checks(args.full)
    print("PASS",("hashes" if args.hashes else "full numerical replay" if args.full else "quick numerical audit"),
          "in %.1f s"%(time.monotonic()-start),flush=True)
if __name__=="__main__":main()
