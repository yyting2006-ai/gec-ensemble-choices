"""In-memory scoring using the stock ERRANT 2.0.0 comparison functions."""
import json,sys,os,warnings
from types import SimpleNamespace
warnings.simplefilter("ignore")
assert sys.dont_write_bytecode and __debug__
if sys.version_info[:2]==(3,6):
    import site
    site.USER_BASE=site.USER_SITE=os.environ["PIP_CACHE_DIR"]
import errant
from errant.commands import compare_m2 as cm
assert getattr(errant,"__version__","2.0.0")=="2.0.0"
args=SimpleNamespace(dt=False,ds=False,cse=False,single=False,multi=False,
                     filt=[],beta=0.5,verbose=False)
def parse(x):
    return cm.process_edits(cm.simplify_edits(x),args)[0]
def main():
    inp=json.loads(sys.stdin.buffer.read().decode("ascii"));out=[]
    for r,columns in inp:
        g=parse(r)
        out.append([cm.compareEdits(parse(s),g)for s in columns])
    sys.stdout.buffer.write(json.dumps(out,separators=(",",":")).encode("ascii"))
if __name__=="__main__":main()
