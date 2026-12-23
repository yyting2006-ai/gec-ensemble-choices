"""Optional unmodified NUS 3.2 CLI under a separately licensed CPython 2.7.
This worker itself only handles pipes, trusted scripts and in-memory streams.
No executable or third-party source is bundled.
"""
import sys,json,io,os,hashlib,runpy
pins={'levenshtein':'a03d4481c327370e6feffe29ab88e0635a2ba8f3f3e72269c6fbb7d326d79a4b',
      'm2scorer':'4fa2dd922da462730490c6e0a8219d4345a473e25575c784dec343f83ce7578e',
      'util':'92eebaa479503ef54af98ee1af0d97dde12f1549609d3b874f5b586e74c37b08'}
def main():
    assert __debug__ and sys.dont_write_bytecode and sys.version_info[:3]==(2,7,18)
    root=os.path.realpath(sys.argv[1])
    for k,v in pins.items():
        with open(os.path.join(root,k+'.py'),'rb')as f:assert hashlib.sha256(f.read()).hexdigest()==v
    sys.path.insert(0,root)
    import util,levenshtein
    for mod in [util,levenshtein]:
        assert os.path.realpath(mod.__file__)==os.path.join(root,mod.__name__+'.py')
    # Purely observational trace, capturing the three integer counters on return.
    counts=[]
    def trace(frame,event,arg):
        if frame.f_code is not levenshtein.batch_multi_pre_rec_f1.func_code:return None
        if event=='return':
            z=frame.f_locals
            counts.append([int(z['stat_'+t])for t in ['correct','proposed','gold']])
        return trace
    data=json.loads(sys.stdin.read())
    streams={'ref':data['gold'].encode('utf8')}
    out=sys.stdout
    class Sink(object):
        def write(self,s):pass
        def flush(self):pass
    sys.stdout=Sink()
    util.smart_open=lambda path,flags:io.BytesIO(streams[path])
    cli=os.path.join(root,'m2scorer.py')
    results={}
    for name,lines in sorted(data['predictions'].items()):
        streams['hyp']=('\n'.join(lines)+'\n').encode('utf8')
        sys.argv=[cli,'hyp','ref']
        del counts[:]
        sys.settrace(trace)
        d=runpy.run_path(cli,run_name='__main__')
        sys.settrace(None)
        assert len(counts)==1
        assert len(d['system_sentences'])==len(lines)==len(d['source_sentences'])
        results[name]={'counts':counts[0],'printed':['%.4f'%d[k]for k in ('p','r','f1')]}
    sys.stdout=out
    out.write(json.dumps(results,sort_keys=True))
if __name__=='__main__':main()
