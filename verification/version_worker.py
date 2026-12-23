"""Optional direct comparison with an installed English ERRANT. Local pipes only.
Compatible with the historical CPython 3.6 environment. No data are stored."""
import json,sys,os,warnings,hashlib
from pathlib import Path
from collections import Counter
from types import SimpleNamespace
warnings.simplefilter('ignore')
if sys.version_info[:2]==(3,6):
    import site
    site.USER_BASE=site.USER_SITE=os.environ['PIP_CACHE_DIR']
def get_nlp(pack):
    import spacy,errant
    if spacy.__version__.startswith('1.'):
        nlp=spacy.load('en',path=Path(pack),disable=['ner'])
    else:nlp=spacy.load(Path(pack),disable=['ner'])
    return errant.load('en',nlp=nlp)
def compare(ann,payload,wide=True):
    import spacy,errant
    from errant.commands import compare_m2 as cm
    args=SimpleNamespace(dt=False,ds=False,cse=False,single=False,multi=False,filt=[],beta=0.5,verbose=False)
    def table(txt):
        u=cm.process_edits(cm.simplify_edits(txt),args)
        assert set(u)=={0}
        return u[0]
    def counts(txt,g):
        return list(cm.compareEdits(table(txt),g)[:3])
    def m2(x,ed):
        return 'S '+' '.join(x)+''.join('\n'+e.to_m2(0)for e in ed)
    def doc(tok):
        t=ann.parse(' '.join(tok))
        assert [w.text for w in t]==list(tok)
        return t
    columns=['rules','all-split','all-merge','all-equal','lev'] if wide else ['rules']
    def score(a,b,g):
        x=doc(a);y=doc(b)
        al=ann.align(x,y)
        row=[]
        for key in columns:
            if key=='lev':ed=ann.annotate(x,y,True,'rules')
            else:
                ed=ann.merge(al,key)
                for t in ed:ann.classify(t)
            row.append(counts(m2(a,ed),g))
        return row
    rows=[];distinct=changed=0
    for i,(a,targets,ref)in enumerate(payload):
        g=table(ref)
        empty=counts(m2(a,[]),g)
        out=[]
        for b in targets:
            distinct+=1
            if a==b:
                out.append([empty]*len(columns));continue
            changed+=1
            out.append(score(a,b,g))
        rows.append(out)
        if (i+1)%1000==0:print('direct',i+1,file=sys.stderr,flush=True)
    return dict(spacy=spacy.__version__,errant=getattr(errant,'__version__','2.0.0'),
            model=ann.nlp.meta.get('version',''),columns=columns,n=len(rows),
            distinct=distinct,changed=changed,counts=rows)
if __name__=='__main__':
    assert sys.dont_write_bytecode and __debug__
    contents=json.loads(sys.stdin.buffer.read().decode('ascii'))
    wide=not isinstance(contents,dict)
    details=compare(get_nlp(sys.argv[1]),contents if wide else contents["only_rules"],wide)
    sys.stdout.buffer.write(json.dumps(details,separators=(',',':')).encode('ascii'))
