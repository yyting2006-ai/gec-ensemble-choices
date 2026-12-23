"""R6 post hoc checks on the original numerical archive, for Tables 3 and 4.
Default mode re-creates the CSV exhibits in memory and checks the supplied bytes.
No files from the earlier verification and validation directories are modified.
"""
from pathlib import Path
import csv,io,sys,math,collections,itertools,os,json
from fractions import Fraction as Q
import numpy as np
here=Path(__file__).resolve().parent
src=here.parent/'verification'
exp=src/'expected'
app=here.parent/'validation'/'expected'
if not __debug__ or not sys.dont_write_bytecode:
    raise RuntimeError('Use Python 3.11 with -I -B and assertions enabled.')
sys.path.insert(0,str(src))
import matrices as mx
from solver import optimize
assert Path(mx.__file__).resolve().parent==src
make='--create' in sys.argv
if make:
    root=Path(os.environ['CL_WORK'])
    assert root==Path.cwd()==root.resolve() and root.drive=='E:'
    assert here==root/'keep/supplement/revision'
def load(stem,base=exp):
    with (base/(stem+'.csv')).open(newline='',encoding='utf-8-sig')as f:return list(csv.DictReader(f))
def table(name,records):
    buf=io.StringIO()
    w=csv.DictWriter(buf,fieldnames=records[0].keys(),lineterminator='\n')
    w.writeheader();w.writerows(records);b=buf.getvalue().encode('utf-8')
    dst=here/(name+'.csv');assert dst.resolve()==dst
    if make and not dst.exists():
        with dst.open('xb')as out:out.write(b)
    assert dst.read_bytes()==b,name
    print('Matched',name,len(records),flush=True)
def interval(k,n):
    # The upper endpoint solves Pr[X<=k]=.025 and the lower Pr[X<k]=.975.
    # Compare finite binomial sums using integers on a grid of spacing 2^-38.
    scale=1<<38
    def invert(u,t):
        lo,hi=0,scale
        weights=[math.comb(n,i) for i in range(u+1)]
        while hi-lo>1:
            m=(lo+hi)//2
            val=sum(c*m**i*(scale-m)**(n-i)for i,c in enumerate(weights))
            if 40*val>t*scale**n:lo=m
            else:hi=m
        ends=(Q(lo,scale),Q(hi,scale))
        for places in (4,7):
            assert round(ends[0],places)==round(ends[1],places)
        return sum(ends)/2
    return invert(k-1,39) if k else Q(),invert(k,1) if k<n else Q(1)
def draw_check():
    srcrows={(r['archive'],r['policy']):r for r in load('table-draws')
             if r['mode']=='F'and r['loss']=='10'and r['policy']in ('R','PO')}
    recs=[];summary=[];mult=[]
    for ar,k in zip(('BEA','CoNLL','FCE-dev','Wiki-dev','Wiki-test'),(5,8,4,3,4),strict=True):
        for pol in ['R','PO']:
            rows=[r for r in load(ar+'-sample_hits')if r['status']=='ok'and r['mode']=='F'
                  and r['policy']==pol and r['strict10']=='1']
            freq=collections.Counter(int(r['draw'])for r in rows)
            mult.extend((ar,pol,d,m)for d,m in freq.items()if m>1)
            for r in rows:
                assert r['left']=='200'and r['right']=='300'
                types='|'.join(x for i,x in enumerate(mx.tags)if int(r['types10'])&(1<<i))
                recs.append(dict(archive=ar,rule=pol,draw=int(r['draw']),pool=r['pool'],panel=r['panel'],
                    reference=r['ref'],mask=r['mask'],types=types,hits=r['aH'],proposals=r['aP'],ref_edits=r['aG']))
            original=srcrows[ar,pol];n=int(original['draws'])
            assert n==256 and n*k==int(original['comparisons'])
            assert len(rows)==int(original['hits']) and len(freq)==int(original['any'])
            l,h=interval(len(freq),n)
            assert f'{float(l):.7f}'==original['lo'] and f'{float(h):.7f}'==original['hi']
            summary.append(dict(archive=ar,k=k,rule=pol,tests=k*n,positive_comparisons=len(rows),
               total_draws=n,positive_draws=len(freq),lower_pct=f'{float(100*l):.2f}',upper_pct=f'{float(100*h):.2f}'))
    assert mult==[('CoNLL','R',133,2)]
    shared=[r for r in recs if (r['archive'],r['rule'],r['draw'])==('CoNLL','R',133)]
    assert {(r['panel'],r['reference'],int(r['mask']).bit_count())for r in shared}=={('on_time','2',8),('all','2',12)}
    assert {r['types']for r in shared}=={'R:MORPH|R:NOUN:NUM|R:VERB:SVA'}
    for pol,nc,nd in [('R',25,24),('PO',18,18)]:
        group=[r for r in summary if r['rule']==pol]
        assert [sum(r[k]for r in group)for k in ['tests','positive_comparisons','positive_draws']]==[6144,nc,nd]
    q=[r for r in recs if r['pool']=='Lin'and r['rule']=='PO']
    assert len(q)==1 and q[0]['draw']==149 and q[0]['panel']=='C2'
    s={r['application']:(int(r['minimum']),int(r['safe']))for r in load('minima',app)
       if r['case']=='sample-case'and r['loss']=='10'}
    assert s==dict(fixed=(97,4372),follow=(132,4365))
    table('draws',summary)
    table('positive-comparisons',sorted(recs,key=lambda r:(r['archive'],r['rule'],r['draw'],r['panel'])))
    print('Table 4: 25 in 24, 18 in 18. Shared draw',mult,'BEA C2 draw 149',s)
def theorem_check():
    # With proposal credit, two systems each hit a different one of two reference edits.
    # They exchange labels. Check the two action sets with and without abstention.
    for providers in (range(2),range(3)):
        scores=[]
        for env in [0,1]:
            m={}
            for z in itertools.product(providers,repeat=2):
                hits=sum(int(v==(i^env))for i,v in enumerate(z))
                m[z]=Q(5*hits,4*hits+2)
            scores.append(m)
        assert [max(t.values())for t in scores]==[1,1]
        assert min(1-min(x,y)for z,x in scores[0].items()for w,y in scores[1].items()if z[0]==w[0])==Q(1,6)
        if 2 in providers:assert all(max(v for z,v in t.items()if z[0]==2)==Q(5,6)for t in scores)
        eps=Q(1,6)
        assert 2*(5-4*(1-eps))==10*eps*2==Q(10,3)
    # A separate empirical check. Each row is a comparison and a disputed type.
    changed=[r for r in load('row-bounds') if r['stable']=='0'and r['mode']=='F']
    assert {r['policy']for r in changed}=={'P','PO'}
    assert (len(changed),sum(int(r['tight'])for r in changed))==(2433,23)
    print('Equation 9: two distinct hits, boundary 1/6. Among 2433 rows with moving hits, 23 meet equality at their critical loss.')
def relabeling():
    # Pool once per system, input and retained reference, never once per subset.
    result=collections.defaultdict(collections.Counter);strata=[]
    for ar in mx.archives:
        a=mx.Scores(ar)
        for pool,idx in a.order.items():
            for ref in range(a.nref):
                if a.excluded(pool,ref)!='ok':continue
                weights=a.pt_hist[idx].sum(axis=0)
                for i,j in mx.pairs:
                    e=a.events[a.ids[i]]
                    w=weights[a.keys[i]]
                    hit=e[:,ref]>=0
                    changed=e[:,a.nref+i]!=e[:,a.nref+j]
                    h=int(w[hit].sum());false=int(w[~hit].sum())
                    changed_h=int(w[hit&changed].sum());changed_f=int(w[~hit&changed].sum())
                    assert 0<=changed_h<=h and 0<=changed_f<=false
                    v=dict(system_reference_pairs=len(idx),hits=h,relabelled_hits=changed_h,false_positives=false,relabelled_fp=changed_f)
                    key=(mx.codes[i],mx.codes[j])
                    result[key].update(v)
                    strata.append(dict(archive=ar,pool=pool,reference=ref+1,earlier=key[0],later=key[1],**v))
    assert len(result)==21 and all(d['system_reference_pairs']==138 for d in result.values())
    table('proposal-labels',strata)
    return result
def qtile(values,num,den=4):
    # Left inverse of the empirical CDF. Do not interpolate counts.
    return sorted(values)[(len(values)*num+den-1)//den-1]if values else ''
def widths():
    labels=relabeling()
    ledger={a:load(a+'-hits')for a in mx.archives}
    groups=collections.defaultdict(list);by_case=collections.defaultdict(list)
    emitted=[]
    for t in load('row-bounds'):
        if (t['mode'],t['policy'])!=('F','R'):continue
        case=(t['archive'],int(t['line']))
        r=ledger[case[0]][case[1]-2]
        assert r['status']=='ok'and r['mode']=='F'and r['policy']=='R'and r['strict0']=='1'
        assert int(r['types0'])&(1<<mx.tags.index(t['type']))
        pre,post=r['left'],r['right']
        w=int(t['width']);d=4*int(r['aP'])+int(r['aG'])
        assert t['stable']=='1' and d==int(t['D']) and Q(2*w,d+2*w)==Q(t['bound'])
        # epsilon < 2w/(D+2w) iff w > D/1998 for epsilon=1/1000
        need=d//1998+1
        gate=int(w>=need);persists=int(Q(t['threshold'])>Q(1,1000))
        assert persists<=gate==1-int(t['out10'])and persists==1-int(t['actual_out10'])
        row=dict(archive=case[0],line=case[1],earlier=pre,later=post,pool=r['pool'],reference=r['ref'],
           mask=r['mask'],type=t['type'],D=d,width=w,minimum_width=need,slack=w-need,
           not_excluded=gate,persists=persists,critical=t['threshold'])
        groups[pre,post].append(row);by_case[case].append(row);emitted.append(row)
    assert len(emitted)==4064 and len(by_case)==2649
    assert all(max(r['persists'] for r in rs)==int(ledger[a][n-2]['strict10']) for (a,n),rs in by_case.items())
    def describe(rows):
        cases=collections.defaultdict(list)
        for r in rows:cases[r['archive'],r['line']].append(r)
        ret={'comparison_types':len(rows)}
        for k in ['width','minimum_width','slack']:
            vs=[r[k]for r in rows]
            for q in [1,2,3]:ret[k+'_q'+str(q)]=qtile(vs,q)
        ret['exact_cases']=len(cases)
        for k in ['not_excluded','persists']:
            ret[k+'_types']=sum(r[k]for r in rows)
            ret[k+'_cases']=sum(max(t[k]for t in rr)for rr in cases.values())
        return ret
    records=[dict(earlier=a,later=b,**labels[a,b],**describe(groups[a,b]))for a,b in sorted(labels)]
    origin={(t['left'],t['right']):t for t in load('by-release')if t['policy']=='R'and t['mode']=='F'}
    for t in records:
        s=origin[t['earlier'],t['later']]
        assert int(s['strict0'])==t['exact_cases']and int(s['strict10'])==t['persists_cases']
    overall=describe(emitted)
    assert (overall['not_excluded_cases'],overall['persists_cases'])==(490,24)
    table('width-by-type',emitted);table('annotation-by-release',records)
    print('Width and integer threshold for the published rule',overall,flush=True)
def separate_changes():
    # Identify Table 3's 415 records from the stored event tables. Test the intermediate
    # table with the NEW classifier on the EARLIER spans, holding the reference fixed.
    # This is an ordered table comparison, not a recovery of literal edit boundaries.
    observed=[];tot=collections.Counter()
    for ar in mx.archives:
        a=mx.Scores(ar)
        for ref in range(a.nref):
            g=int(a.g[:,ref].sum())
            for pool,idx in a.order.items():
                if a.excluded(pool,ref)!='ok':continue
                size=len(idx);sets=mx.enumerate_panels(size)
                mask=np.asarray([[v in subset for v in range(size)]for subset in sets],bool)
                native=[a.aggregate(ref,i,i,False)[idx]for i in mx.versions]
                for i,j in mx.pairs:
                    x,y=native[i],native[j]
                    aligned=~mask[:,a.same_input(ref,i,j)[idx]>0].any(axis=1)
                    changed=mask[:,(x!=y).any(axis=(1,2))].any(axis=1)
                    which=np.flatnonzero(aligned&changed)
                    tot['all']+=len(sets);tot['aligned']+=int(aligned.sum());tot['aligned_diff']+=len(which)
                    if not len(which):continue
                    first=optimize(x,mask[which],g);last=optimize(y,mask[which],g)
                    good=first.single&last.single&(first.h==last.h)&(first.p==last.p)
                    if not good.any():continue
                    mid=a.aggregate(ref,i,j,False)[idx]
                    for ix in np.flatnonzero(good):
                        row=which[ix];sel=mask[row]
                        n1=int(np.any(x[sel]!=mid[sel],axis=-1).sum())
                        n2=int(np.any(mid[sel]!=y[sel],axis=-1).sum())
                        assert n1 or n2
                        cat='labels_suffice'if not n2 else 'only_second_step'if not n1 else 'both_steps'
                        forced=int(((first.choices[ix,0]&last.choices[ix,0])==0).any())
                        observed.append(dict(archive=ar,pool=pool,reference=ref+1,mask=mx.panel_code(sets[row]),
                            earlier=mx.codes[i],later=mx.codes[j],relabel_step_cells=n1,extraction_step_cells=n2,
                            change=cat,forced=forced))
    r=next(q for q in load('table-frequency')if (q['frame'],q['mode'],q['policy'])==('raw','N','R'))
    assert all(tot[k]==int(r[k])for k in ['all','aligned','aligned_diff'])
    assert len(observed)==int(r['eligible_diff'])==415
    assert sum(q['forced']for q in observed)==int(r['strict0'])==1
    assert len({tuple(list(o.values())[:6])for o in observed})==len(observed)
    table('changed-tables',observed)
    print('Table 3 changes',dict(collections.Counter(r['change']for r in observed)),[q for q in observed if q['forced']])
if __name__=='__main__':
    draw_check();theorem_check();widths();separate_changes()
    print('PASS R6 review checks')
