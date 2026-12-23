"""Optional comparison of three externally supplied directory inventories.
No downloads or execution of the historical programs.
"""
from pathlib import Path,PurePosixPath
import argparse,hashlib,stat,sys
data=Path(__file__).resolve().parent/"data"
def check(path,manifest):
    if not __debug__:raise ValueError("Assertions are required")
    root=Path(path)
    assert root.is_absolute()and root.resolve()==root and root.is_dir()
    m=(data/manifest).read_text("utf-8").splitlines()
    req={}
    for ln in m:
        h,k=ln.split("  ",1)
        r=PurePosixPath(k)
        assert not r.is_absolute()and ".."not in r.parts and k not in req
        req[k]=h
    got=set()
    allowed={q.split("/")[0]for q in req}
    for p in root.rglob("*"):
        if manifest=="environment.sha256" and p.relative_to(root).parts[0] not in allowed:continue
        assert p.resolve()==p and not p.is_symlink()
        assert not (getattr(p.lstat(),"st_file_attributes",0)&stat.FILE_ATTRIBUTE_REPARSE_POINT)
        if p.is_dir():continue
        k=p.relative_to(root).as_posix()
        assert k in req,("unexpected file",k)
        with p.open("rb")as f:assert hashlib.file_digest(f,"sha256").hexdigest()==req[k],k
        got.add(k)
    assert set(req)==got,("missing files",len(set(req)-got))
    print(manifest,len(got),"files matched",flush=True)
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--legacy36",type=Path)
    p.add_argument("--deps",type=Path)
    p.add_argument("--patch",type=Path)
    args=p.parse_args()
    if not any(vars(args).values()):p.error("Supply at least one existing directory.")
    for key,label in (("legacy36","runtime"),("deps","environment"),("patch","patch")):
        root=getattr(args,key)
        if root:check(root,label+".sha256")
