"""Check reachability of intended successful events in the same processes.
ProVerif expresses this by refuting the negated reachability assertion."""
import os,subprocess,tempfile,pathlib
root=pathlib.Path(__file__).resolve().parents[1]
targets={'handoff':'retired(x)','renewal':'ack(x)','pair':'connected(x,y)','recovery':'delivered(x,y)',
         'session':'received(x,y,z)','composition':'received(x,y,z)','document':'published(x,y,z)',
         'controls':'displayed(x,y)','mailbox':'erased(x,y,z)'}
targets['contact']='marked(x)'
for name,goal in list(targets.items())+[('conflict','frozen(x,y)'),('conflict','duplicate(x)'),('disposition','discarded(x,y,z)'),('disposition','durable(x,y,z)'),('disposition','erased(x,y,z)')]:
    src=(root/'formal'/(name+'.pv')).read_text()
    variables=','.join(c+':bitstring' for c in 'xyz'[:1+goal.count(',')])
    witness=src[:src.index('query ')]+'query '+variables+'; event('+goal+').\n'+src[src.index('\nprocess'):]
    with tempfile.TemporaryDirectory(dir=root) as d:
        path=pathlib.Path(d)/'reachable.pv'
        path.write_text(witness)
        out=subprocess.check_output([os.environ.get('PROVERIF','proverif'),path],cwd=root,timeout=60,text=True)
        result=[s for s in out.splitlines() if s.startswith('RESULT ')]
        if len(result)!=1 or not result[0].endswith(' is false.'):
            raise RuntimeError('Missing success witness for '+name)
        print(name,goal,'reachable, negated reachability refuted')
