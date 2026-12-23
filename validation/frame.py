"""Post hoc application census, using only immutable case definitions."""
from pathlib import Path
import sys,hashlib,collections
here=Path(__file__).resolve().parent
root=here.parent/"verification"
sys.path.insert(0,str(root))
from application import ex,fs
import application as app
from focal_source import db,cc
import application_source as raw
assert __debug__ and sys.dont_write_bytecode
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
assert digest(root/"SHA256SUMS")=="2805780a5f145a4d9b9318d34cd6f73c4e448f13f12ecb95d52c4bed5e276414"
assert digest(here/"plan.md")=="77ec20af02656f9664997de240c6e061d4b6ebef77c61bdcd64c6f8419079e17"
archives=("BEA","CoNLL","FCE-dev","Wiki-dev","FCE-test","Wiki-test")
modes=("N","F")
def hits(k):
    return [(i,r)for i,r in enumerate(ex.load(k+"-hits.csv"),2)
            if r["strict10"]=="1" and r["mode"] in modes and r["status"]=="ok"]
def check():
    actual=collections.Counter((r["mode"],r["policy"]) for k in archives for i,r in hits(k))
    assert actual=={("N","P"):70,("N","PO"):1,("F","R"):24,("F","RO"):2,
                    ("F","P"):132,("F","PO"):34}
    return actual
def sides(row):
    a,b=[ex.names.index(row[z])for z in ("left","right")]
    assert row["mode"]in modes and a<b
    assert row["donor"]==("-"if row["mode"]=="N"else row["left"])
    return ((a,a),(b,b)if row["mode"]=="N"else(a,b))
def specs(k):
    for line,r in hits(k):
        yield line,r,"fit","fixed"
        yield line,r,"fit","follow"
        if k=="Wiki-test":
            yield line,r,"transfer","fixed"
            yield line,r,"transfer","union"
def models(r,label):
    return ex.analyze(r,label=="union")[1]
def path(k):return here/"data"/(k+".json.gz")
