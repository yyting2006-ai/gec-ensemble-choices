"""Optional public-input replay. In-memory only, never print learner strings.
Only the named public parallel files are requested. No judgment tables.
"""
import json,io,hashlib,tarfile,re,os,time,sys,urllib.request,urllib.error
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
from collections import Counter
here=Path(__file__).resolve().parent
info=json.loads((here/'data'/'origins.json').read_bytes())
old='AMU CAMB CUUI IITB IPN NTHU PKU POST RAC SJTU UFC UMC'.split()
new='CTC-Copy Chat-LLaMa-2-13B-FT Chat-LLaMa-2-7B-FT EditScorer GECToR-2024 T5-11B UL2-20B'.split()
lin='uedinms kakao tohoku'.split()
gmeg='amu lstm lstm-r marian nus transformer'.split()
tags=info['tags']
assert __debug__ and sys.dont_write_bytecode
def fetch(url,size):
    assert url.startswith(('https://www.comp.nus.edu.sg/~nlp/conll14st/','https://www.cl.cam.ac.uk/research/nl/bea2019st/data/','https://raw.githubusercontent.com/'))
    assert size<=7000000
    for turn in range(5):
        try:
            req=urllib.request.Request(url,headers={'User-Agent':'NonCommercialEvaluationAudit/1.0'})
            with urllib.request.urlopen(req,timeout=55)as f:
                assert f.status==200 and f.geturl()==url
                b=f.read(size+1)
            assert len(b)==size
            return b
        except urllib.error.HTTPError as e:
            if e.code not in (502,503,504)or turn==4:raise
        except (TimeoutError,ConnectionError,urllib.error.URLError):
            if turn==4:raise
        print('Transient failure for a pinned public input, retry',turn+1,flush=True)
        time.sleep(2**turn)

def gh(book,n):
    item=info[book]
    assert item['repo']in ('grammarly/GMEG','tmu-nlp/SEEDA','nusnlp/gec_ip','grammarly/pillars-of-gec')
    digest,size=item['files'][n]
    path='https://raw.githubusercontent.com/'+item['repo']+'/'+item['rev']+'/'+n
    b=fetch(path,size)
    assert hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()==digest
    return b.decode('utf-8-sig').replace('\r','')

def multi(book,keys):
    keys=list(keys)
    with ThreadPoolExecutor(max_workers=3)as ex:
        return dict(zip(keys,ex.map(lambda k:gh(book,k),keys),strict=True))

def get_archive(key):
    cfg=info['cambridge'] if key=='gold'else info['conll'][key]
    b=fetch(cfg['url'],cfg['bytes'])
    assert hashlib.sha256(b).hexdigest()==cfg['sha256']
    out={}
    with tarfile.open(fileobj=io.BytesIO(b),mode='r:gz')as z:
        for f in z.getmembers():
            if not f.isfile():continue
            if key=='systems' and re.fullmatch('official_submissions/[A-Z0-9]+',f.name):k=f.name.split('/')[-1]
            elif key=='ann'and re.fullmatch(r'conll14st-test-data/noalt/official-2014\.[01]\.m2',f.name):k='reference_'+f.name[-4]
            elif key=='gold'and f.name in cfg['members']:k='gold'
            else:continue
            assert f.size<950000 and k not in out
            raw=z.extractfile(f).read()
            if key=='gold':assert hashlib.sha256(raw).hexdigest()=='00585234d767dac4402edfb3f341996ee4d7889eff0be341f8d693c87a90ad34'
            out[k]=raw.decode('utf-8-sig').replace('\r','')
    return out

def read_m2(data,coa=False):
    xx=[];annotations=[];miss=0
    for block in re.split(r'\n[ \t]*\n+',data.strip()):
        lines=block.splitlines()
        x,=[tuple(s[2:].split())for s in lines if s.startswith('S ')]
        edits=[]
        for line in lines:
            if line.startswith(('S ','I ')):continue
            fields=line[2:].split('|||')
            assert fields[-1]=='0' and line.startswith('A ')
            i,j=map(int,fields[0].split()[:2]);t=fields[1]
            if i<0 or t=='noop':continue
            if not coa and t=='UNK':
                miss+=1
                continue
            assert 0<=i<=j<=len(x)and (coa or t in tags)
            y=()if coa and fields[2].strip()=='-NONE-'else tuple(fields[2].split())
            edits.append((i,j,y,t))
        xx.append(x)
        annotations.append(tuple(edits))
    return xx,annotations,miss

def restore(x,edits):
    y=[];p=0
    for a,b,c,t in edits:
        assert p<=a<=b<=len(x)
        y.extend(x[p:a]);y.extend(c);p=b
    return tuple(y)+tuple(x[p:])
def tokens(text):
    v=text.split('\n')
    if not v[-1]:v.pop()
    return [tuple(x.split())for x in v]

def pillars(which,src):
    a=multi('pillars',(n for n in info['pillars']['files']if n.endswith(which+'.txt')))
    values={}
    for key,s in a.items():
        if '/evaluation_sets/'in key:
            assert tokens(s)==src
        else:
            values[key.split('/')[-1].split('___')[0]]=tokens(s)
    assert set(values)==set(new)
    return {k:values[k]for k in new}
def get_lin(blind=False):
    pfx='data/test/'if blind else 'data/dev/'
    stem='-blind-test.'if blind else '-whole-dev.'
    files=multi('gec_ip',[pfx+n+stem+s for n in lin for s in (['out','m2']if blind else ['out','m2','stats'])])
    columns={};typed={};arch={};xx=None
    for name in lin:
        n=pfx+name+stem
        x,h,_=read_m2(files[n+'m2'])
        a=tokens(files[n+'out'])
        assert [restore(i,e)for i,e in zip(x,h,strict=True)]==a
        assert xx is None or x==xx
        xx=x;columns[name]=a;typed[name]=h
        if not blind:
            table={v[0]:list(map(int,v[1:4]))for v in (r.split()for r in files[n+'stats'].splitlines()) if len(v)==7 and v[0]in tags}
            arch[name]=[table[t]for t in tags]
    return xx,columns,typed,arch
def acquisition(group):
    ref={};typed={};counts={};given=None
    if group=='BEA':
        src,given,missing=read_m2(get_archive('gold')['gold'])
        assert len(src)==4384 and missing==171 and sum(map(len,given))==7461
        x,train,typed,counts=get_lin()
        assert x==src
        pools={'Lin':train,'Pillars':pillars('bea-dev',src)}
    elif group=='CoNLL':
        s=get_archive('ann')
        for k in sorted(s):
            x,ed,_=read_m2(s[k],True)
            assert not ref or x==src
            ref[k]=[restore(a,sorted(e,key=lambda q:q[:2]))for a,e in zip(x,ed,strict=True)]
            src=x
        assert len(src)==1312 and len(ref)==2
        teams=get_archive('systems');assert sorted(teams)==old
        pools={'CoNLL14':{k:tokens(teams[k])for k in old},'Later':pillars('nucle14_2a',src)}
        seed0='outputs/all/INPUT.txt'
        xs=tokens(gh('SEEDA',seed0))
        diffs=sum(x!=y for x,y in zip(xs,src))+abs(len(xs)-len(src))
        print('SEEDA source positions, nonidentical',len(xs),diffs,flush=True)
        if not diffs:
            files=multi('SEEDA',sorted(k for k in info['SEEDA']['files']if k!=seed0))
            pools['SEEDA']={k[12:-4]:tokens(v)for k,v in files.items()}
            assert len(pools['SEEDA'])==12
    else:
        kind,fold=group.split('-')
        assert kind in ('FCE','Wiki')and fold in ('dev','test')
        p='data/'+fold+'/'+kind.lower()+'/'
        keys=gmeg+['source']+['ref'+str(i)for i in range(4)]
        full=multi('GMEG',[p+k for k in keys])
        src=tokens(full[p+'source'])
        pools={group:{n:tokens(full[p+n])for n in gmeg}}
        ref={q:tokens(full[p+q])for q in keys if q.startswith('ref')}
    allcols=[src,*ref.values(),*(y for pool in pools.values()for y in pool.values())]
    print('Files',group,len(allcols),'n',len(src),'distinct sources',len(set(src)),'column lengths',sorted(set(map(len,allcols))),'max tokens',max(len(x)for c in allcols for x in c),'empty targets',sum(not x for c in allcols for x in c),flush=True)
    assert all(len(c)==len(src)for c in allcols)
    return src,pools,ref,given,typed,counts
