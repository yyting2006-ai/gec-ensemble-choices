"""Read-only replay of the post hoc application census, CPython 3.11."""
from pathlib import Path,PurePosixPath
import sys,hashlib,time
here=Path(__file__).resolve().parent
if not __debug__ or not sys.dont_write_bytecode:
    raise SystemExit("Please use python -I -B -X utf8 verify_app.py without -O.")
sys.path.insert(0,str(here))
def integrity():
    keys=set()
    for line in (here/"SHA256SUMS").read_text(encoding="utf-8").splitlines():
        h,n=line.split("  ",1)
        rel=PurePosixPath(n)
        assert not rel.is_absolute()and ".."not in rel.parts and n not in keys
        f=here/rel
        assert f.resolve()==f and f.is_relative_to(here)and f.is_file()
        assert hashlib.sha256(f.read_bytes()).hexdigest()==h,n
        keys.add(n)
    assert all(q.relative_to(here).as_posix()in keys for q in here.glob("*.py"))
    assert all(q.relative_to(here).as_posix()in keys for a in ("data","expected")for q in (here/a).glob("*")if q.is_file())
    print("Verified",len(keys),"additional files.",flush=True)
def main():
    t=time.monotonic()
    integrity()
    import frame
    import verify
    assert Path(verify.__file__).resolve().parent==frame.root
    verify.integrity()
    import results,sensitivity
    results.run()
    sensitivity.run()
    import joint,certificate,witness
    import contextlib,io
    with contextlib.redirect_stdout(io.StringIO()):
        joint.run()
    certificate.run()
    witness.run()
    import residual,checks
    residual.run()
    checks.check()
    print("PASS in %.1f s."%(time.monotonic()-t))
if __name__=="__main__":main()
