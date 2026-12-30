"""Require successful prover exit and a result for every intended property."""
import os,subprocess,pathlib
root=pathlib.Path(__file__).resolve().parents[1]
(root/'results').mkdir(exist_ok=True)
expected={'recovery.pv':4,'pair.pv':2,'handoff.pv':3,'renewal.pv':4,'authority.cv':1,'envelope.cv':2,'chain.cv':1}
expected.update({'session.pv':5,'composition.pv':5,'mailbox.pv':3,'document.pv':4,'controls.pv':5,
                 'relay.cv':1,'two-packets.cv':3,'contribution.cv':1,'membership.cv':3})
expected.update({'contact.pv':2,'expand.cv':2,'fanout.cv':2,'turn.cv':4})
expected.update({'conflict.pv':3,'rekey.cv':4})
expected.update({'membership-ed.cv':3,'relay-ed.cv':1,'authority-ed.cv':1,'disposition.pv':3,'resume.cv':5})
if set(expected)!={path.name for path in (root/'formal').glob('*.*')}:
    raise RuntimeError('Unexpected inventory of models')
for name,n in sorted(expected.items()):
    pv=name.endswith('.pv')
    tool='proverif' if pv else 'cryptoverif'
    output=subprocess.run([os.environ.get(tool.upper(),tool),'formal/'+name],cwd=root,
        text=True,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,timeout=90)
    text=output.stdout
    (root/'results'/(name+'.log')).write_text(text)
    output.check_returncode()
    lines=[l for l in text.splitlines() if l.startswith('RESULT ')]
    ok=(sum(l.endswith(' is true.') for l in lines)==n and len(lines)==n) if pv else (
        'All queries proved.' in text and sum(l.startswith('RESULT Proved ') for l in lines)==n)
    if 'Warning:' in text or 'Error:' in text or not ok:raise RuntimeError(name+' did not discharge all expected goals')
    print(name,n,'passed')
