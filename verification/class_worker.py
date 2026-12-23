"""Optional unchanged ERRANT API. Return token coordinates and labels only."""
import sys,json,importlib.util
from pathlib import Path
spec=importlib.util.spec_from_file_location('version_worker',str(Path(__file__).resolve().with_name('version_worker.py')))
w=importlib.util.module_from_spec(spec)
spec.loader.exec_module(w)
def main():
    a=w.get_nlp(sys.argv[1])
    import errant,spacy
    d=json.loads(sys.stdin.buffer.read().decode('ascii'))
    assert [getattr(errant,'__version__','2.0.0'),spacy.__version__,a.nlp.meta['version']]==d['versions']
    def doc(text):
        t=a.parse(' '.join(text))
        assert [v.text for v in t]==text
        return t
    def form(e):return [e.o_start,e.o_end,e.c_start,e.c_end,e.type]
    def imported(x,y,t):
        e=a.import_edit(x,y,list(t),min=False,old_cat=False)
        assert form(e)[:4]==list(t)
        return e.type
    output=[]
    for i,(x0,ys)in enumerate(d['pairs']):
        x=doc(x0)
        out=[]
        for j,y0 in enumerate(ys):
            y=doc(y0)if y0!=x0 else x
            if 'coordinates'not in d:
                eds=a.annotate(x,y,False,'rules')if y0!=x0 else []
                rows=[form(e)for e in eds]
                assert all(imported(x,y,v[:4])==v[4]for v in rows)
                out.append(rows)
            else:
                out.append([imported(x,y,t)for t in d['coordinates'][i][j]])
        output.append(out)
    sys.stdout.buffer.write(json.dumps(output,separators=(',',':')).encode('ascii'))
if __name__=='__main__':
    assert sys.dont_write_bytecode and __debug__
    main()
