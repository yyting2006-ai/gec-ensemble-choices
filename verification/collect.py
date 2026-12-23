"""Driver sharing only local pipes with isolated ERRANT runtimes."""
from pathlib import Path
import subprocess,sys,os,json,traceback,itertools,argparse
from concurrent.futures import ThreadPoolExecutor,as_completed
from collections import Counter,defaultdict
if __name__=='__main__':sys.path.insert(0,str(Path(__file__).resolve().parent))
import source_data as db
from source_data import tags,here
codes=['200','223','230','231','232','233','300']
natives=list(range(7))
pairs=list(itertools.combinations(natives,2))
def local(path):
    p=Path(path)
    assert p.is_absolute() and p.resolve()==p and p.is_dir()
    return p
def encode(v):
    return json.dumps(v,separators=(',',':'),ensure_ascii=True,allow_nan=False).encode('ascii')
def run_worker(settings,k,raw,worker='class_worker.py',extra=()):
    cfg=settings[k];exe=Path(cfg['python'])
    assert exe.is_absolute() and exe.is_file()and exe.resolve()==exe
    model=local(cfg['model'])
    env=os.environ.copy()
    env['PYTHONDONTWRITEBYTECODE']='1';env['SPACY_DATA']=str(model.parent)
    env['PATH']=str(exe.parent)+os.pathsep+env.get('PATH','')
    env.update(OMP_NUM_THREADS='1',OPENBLAS_NUM_THREADS='1',MKL_NUM_THREADS='1',NUMEXPR_NUM_THREADS='1',
               PIP_DISABLE_PIP_VERSION_CHECK='1',TOKENIZERS_PARALLELISM='false',HF_HUB_OFFLINE='1')
    t=[str(exe),'-I','-B','-u']
    if 'imports'in cfg:
        custom=[str(local(path))for path in cfg['imports']]
        cmd="import sys,runpy;sys.path[:]="+repr(custom)+"+[p for p in sys.path if 'site-packages' not in p];sys.argv=sys.argv[1:];runpy.run_path(sys.argv[0],run_name='__main__')"
        t+=['-c',cmd]
    t+=[str(here/worker),str(model),*extra]
    out=subprocess.run(t,capture_output=True,input=raw,cwd=Path.cwd(),env=env,timeout=2400)
    if out.returncode:
        import re
        trace=out.stderr.decode('utf8','replace')
        # No fragments of source text or local runtime paths.
        raise RuntimeError((worker,k,out.returncode,re.findall(r'([\w]+\.py)", line ([0-9]+)',trace)[-5:],
                            re.findall(r'(?:^|\n)(\w+Error):?',trace)[-2:]))
    return json.loads(out.stdout)
def triple(k):
    return {'200':['2.0.0','1.9.0','1.2.0'],'300':['3.0.0','3.7.4','3.7.1']}.get(k,['.'.join(k),'2.3.9','2.3.1'])
def lines(archive,settings,jobs):
    src,pools,refs,provided,typed,stats=db.acquisition(archive)
    systems={name+'@'+q:c for q,targets in pools.items()for name,c in targets.items()}
    data=[(x,list(dict.fromkeys(c[i]for c in [*systems.values(),*refs.values()])))for i,x in enumerate(src)]
    print(archive,'sources',len(data),'distinct source-target slots',sum(len(z)for _,z in data),flush=True)
    def go(coord):
        def one(k):
            work={'versions':triple(k),'pairs':data}
            if coord is not None:work['coordinates']=coord
            v=run_worker(settings,k,encode(work))
            assert len(v)==len(data)
            print(archive,k,'native'if coord is None else 'import',len(v),flush=True)
            return v
        with ThreadPoolExecutor(max_workers=jobs)as ex:
            return list(ex.map(one,codes))
    base=go(None)
    union=[];audit=[]
    for i,(x,ys)in enumerate(data):
        coords=[]
        for j,y in enumerate(ys):
            spans=[]
            for d,v in enumerate(base):
                edits=v[i][j]
                rebuilt=db.restore(x,decode(edits,y))
                if rebuilt!=y:
                    miss=sum(a!=b for a,b in itertools.zip_longest(y,rebuilt))
                    names=[k for k,c in [*systems.items(),*refs.items()]if c[i]==y]
                    audit.append([d,i,names,len(x),len(y),len(edits),len(rebuilt),miss,
                         sum(a.lower()!=b.lower()for a,b in itertools.zip_longest(y,rebuilt,fillvalue=''))])
                spans.extend(tuple(e[:4])for e in edits)
            coords.append(list(dict.fromkeys(spans)))
        union.append(coords)
    if audit:
        print('Restoration failures',archive,len(audit),audit[:16],flush=True)
        stats=dict(stats,_reconstruction=audit)
    alt=go(union)
    for i,(x,ys) in enumerate(data):
        columns={}
        for j,y in enumerate(ys):
            link={a:u for u,a in enumerate(union[i][j])}
            assert all(len(m[i][j])==len(link)for m in alt)
            by={}
            for d in natives:
                edits=[]
                for a,b,c,e,label in base[d][i][j]:
                    u=link[a,b,c,e]
                    vector=tuple(m[i][j][u]for m in alt)
                    assert label==vector[d]and all(t in tags for t in vector)
                    edits.append((a,b,y[c:e],vector))
                by[d]=tuple(edits)
            columns[y]=by
        given=[provided[i]] if provided is not None else [unpack(columns[y[i]][0],0)for y in refs.values()]
        z={pool:{name:columns[seq[i]]for name,seq in targets.items()}for pool,targets in pools.items()}
        if typed:
            for member,rows in typed.items():assert unpack(z['Lin'][member][0],0)==rows[i]
        yield i,x,z,given,stats
def decode(edits,y):
    return tuple((a,b,y[i:j],t)for a,b,i,j,t in edits)
def unpack(eds,k):
    return tuple((a,b,c,v[k])for a,b,c,v in eds)

def pack(archive,settings,jobs):
    vocab={t:i for i,t in enumerate(tags)}
    mapping={};rows=[];patterns={};golds=[];ident={};sizes=Counter();flags={}
    N=0
    for i,x,pools,refs,stats in lines(archive,settings,jobs):
        if not i:
            ident={k:list(v)for k,v in pools.items()}
            roster=[(k,m)for k,v in ident.items()for m in v]
            order={k:[j for j,(p,m)in enumerate(roster)if p==k]for k in ident}
            flags={k:[0]*len(roster)for k in pairs}
            # Number of differing entries in literal native edits, as a release diagnostic.
        assert N==i
        N+=1
        golds.append([len(z)for z in refs])
        goldkeys=[{e[:3]:vocab[e[3]]for e in z}for z in refs]
        repeated=[{q for q,n in Counter(e[:3]for e in z).items()if n>1}for z in refs]
        for h,base in enumerate(refs):
            if len(goldkeys[h])!=len(base):sizes['reference_duplicate_occurrences']+=len(base)-len(goldkeys[h])
        line=[]
        for j,(pool,member)in enumerate(roster):
            m=pools[pool][member]
            encoded=[];native=[]
            for d in natives:
                edits=m[d];signal=[]
                k0=Counter(e[:3]for e in edits)
                sizes['edits']+=len(edits)
                sizes['duplicate_proposals']+=len(edits)-len(k0)
                for a,b,c,t in edits:
                    key=(a,b,c)
                    hits=tuple(col.get(key,-1)for col in goldkeys)
                    if any(h>=0 for h in hits):
                        assert k0[key]==1 and all(key not in s for s in repeated),'ambiguous credited hit'
                    rec=hits+tuple(vocab[v]for v in t)
                    signal.append(mapping.setdefault(rec,len(mapping)))
                encoded.append(tuple(sorted(signal)))
                native.append(unpack(edits,d))
            for k in pairs:
                if native[k[0]]!=native[k[1]]:flags[k][j]+=1
            line.append(patterns.setdefault(tuple(encoded),len(patterns)))
        rows.append(line)
    assert N==len(rows)
    print(archive,'anonymous patterns',len(patterns),'event classes',len(mapping),'sizes',sorted(sizes.items()),flush=True)
    return dict(archive=archive,n=N,pools=ident,order=order,sizes=dict(sizes),
                declared=stats,edits=list(mapping),patterns=list(patterns),refs=golds,rows=rows,
                native_changes=[flags[k]for k in pairs])
def checked(settings,archive,jobs):
    a=pack(archive,settings,jobs)
    f=here/'data'/(archive+'.json')
    assert json.loads(encode(a))==json.loads(f.read_bytes())
    print(archive,'matched the complete numerical ledger',flush=True)
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--config',type=Path,required=True)
    p.add_argument('--noncommercial-research',action='store_true',required=True)
    p.add_argument('--jobs',type=int,choices=range(1,8),default=3)
    p.add_argument('archive',choices=['BEA','CoNLL','FCE-dev','Wiki-dev','FCE-test','Wiki-test'])
    a=p.parse_args()
    checked(json.loads(a.config.read_text('utf-8-sig')),a.archive,a.jobs)
