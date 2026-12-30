"""Check selected, source-extracted control predicates with Z3.

Input: a checkout containing app/lib and server/src. Result UNSAT on the
negation of each obligation with satisfiable preconditions. This is a small
translator for pure guards, NOT a semantics for Flutter or JavaScript.
Opaque library calls return typed logical inputs. SQL values are non-null
with identical affinities. Integers stay in the exact range of the runtime.
"""
import sys,re,json,hashlib,ast,operator
from pathlib import Path
import z3 as z
if not __debug__:raise RuntimeError("Use Python without optimization")
root=Path(sys.argv[1])
report=dict(z3=z.get_version_string(),files={},expressions=[],goals=[])
def read(path):
    b=(root/path).read_bytes()
    report['files'][path]=hashlib.sha256(b).hexdigest()
    return b.decode()
def dart(name):return read('app/lib/core/'+name+'.dart')
def js(name):return read('server/src/'+name+'.js')
def between(s,lo,hi):
    assert lo in s and hi in s.split(lo,1)[1],(lo,hi)
    return s.split(lo,1)[1].split(hi,1)[0]
def prove(name,premise,property):
    solver=z.Solver()
    solver.set(timeout=8000)
    solver.add(premise)
    assert solver.check()==z.sat,('empty premise',name)
    solver.add(z.Not(property))
    result=solver.check()
    if result!=z.unsat:raise RuntimeError(name+' '+str(result))
    report['goals'].append(name)
def ordered(s,*parts):
    for part in parts:
        assert part in s,part
        s=s.split(part,1)[1]
def guards(s):
    for m in re.finditer(r'\bif\s*\(',s):
        depth=1
        for i in range(m.end(),len(s)):
            depth+=(s[i]=='(')-(s[i]==')')
            if depth==0:
                yield ' '.join(s[m.end():i].split())
                break
        else:raise ValueError('unclosed guard')
ops={ast.Mult:operator.mul,ast.Lt:operator.lt,ast.Gt:operator.gt,ast.LtE:operator.le,ast.GtE:operator.ge,ast.Eq:operator.eq,ast.NotEq:operator.ne,ast.Sub:operator.sub,ast.Add:operator.add,ast.LShift:operator.lshift}
def translate(src,environment,replace=None):
    e=src
    for orig,alias in sorted((replace or {}).items(),key=lambda x:-len(x[0])):e=e.replace(orig,alias)
    # Only the parenthesized ternaries explicitly listed at the call sites
    # are supported. Other unknown syntax must stop translation.
    e=e.replace('!==','!=').replace('===','==').replace('&&',' and ').replace('||',' or ')
    e=re.sub(r'!(?!=)',' not ',e).strip()
    def expr(t):
        if isinstance(t,ast.Name):return environment[t.id]
        if isinstance(t,ast.Constant) and type(t.value)==int:return t.value
        if isinstance(t,ast.BoolOp):
            return (z.And if isinstance(t.op,ast.And) else z.Or)(*[expr(x) for x in t.values])
        if isinstance(t,ast.UnaryOp) and isinstance(t.op,ast.Not):return z.Not(expr(t.operand))
        if isinstance(t,ast.BinOp):return ops[type(t.op)](expr(t.left),expr(t.right))
        if isinstance(t,ast.Compare) and len(t.ops)==1:return ops[type(t.ops[0])](expr(t.left),expr(t.comparators[0]))
        raise ValueError(ast.dump(t))
    val=expr(ast.parse(e,mode='eval').body)
    report['expressions'].append(dict(source=src,translated=str(val)))
    return val
def literal(s,name):
    match=re.search(r'\b'+name+r'\s*=\s*(\d+)\b',s)
    assert match,name
    return int(match.group(1))
A,O,N,I,F=z.And,z.Or,z.Not,z.Implies,z.If
# Group.take checks. Values for malformed runtime types model no successful
# admission. String equality is modeled by identity of atomic domain elements.
g=between(dart('groups'),'bool take(String from','bool leave(String id)')
gs=list(guards(g))
first,member,conflict,transfer,wrongType,wrongEpoch,wrongForm=z.Bools('first member conflict transfer wrongType wrongEpoch wrongForm')
owner,joining,sender,rev,term,nxt,epoch=z.Ints('owner joining sender revision term next epoch')
env=dict(first=first,isIn=member,conflict=conflict,next=nxt,revision=rev,term=term,epoch=epoch,notInt=wrongType,badEpoch=wrongEpoch,badForm=wrongForm,required=F(transfer,nxt,term),sender=sender,authority=owner,joining=joining)
assert gs[0].startswith('first ? ')
left,right=gs[0][8:].split(' : ')
reject=F(first,*[translate(e,env,{'from':'sender','owner?.id':'authority'}) for e in [left,right]])
badRev=translate(gs[1],env,{'next is! int':'notInt'})
badTerm=translate(gs[2],env,{"list['pairs'] != 1":'badForm','epoch is! int':'badEpoch','(successor == null ? term : next)':'required'})
sr,rm,nr,oldN,lr,oldL,name,title,hours,life=z.Ints('sr rm nr oldN lr oldL name title hours life')
env.update(sr=sr,removals=rm,nr=nr,nameRev=oldN,lr=lr,lifeRev=oldL,name=name,title=title,hours=hours,life=life)
badPolicy=translate(gs[4],env)
approved=N(O(reject,badRev,badTerm,badPolicy))
ordered(g,'term = epoch;','removals = sr;','revision = next;','return true;')
prove('take: only invitation sender at bootstrap',A(approved,first),sender==joining)
prove('take: existing member and current owner required',A(approved,N(first)),A(member,sender==owner))
prove('take: blocked on conflict, wrong format or wrong revision type',approved,N(O(conflict,wrongForm,wrongType,wrongEpoch)))
prove('take: positive bounded revision and valid term',approved,A(nxt>=1,nxt<=2**40,epoch>=0,epoch<=nxt))
prove('take: no rollback of revision or policy counters',A(approved,N(first)),A(nxt>rev,sr>=rm,nr>=oldN,lr>=oldL))
prove('take: same policy counter preserves value',A(approved,N(first)),A(I(nr==oldN,name==title),I(lr==oldL,hours==life)))
prove('take: unchanged term without handoff',A(approved,N(first),N(transfer)),epoch==term)
prove('take: handoff advances authority term',A(approved,N(first),transfer,term<=rev),A(epoch==nxt,epoch>term))
# Server sign-in. Success path only. Library calls, weak key and ID checks
# are independent Boolean inputs. Exceptions are excluded from success.
identity=js('identity')
fn=identity.split('export function checkSignIn(')[1]
isId,weak,wrongId,ed,ml=z.Bools('isId weak wrongId ed ml')
size=z.Int('size')
widths=[literal(identity,x) for x in ['ED','ML','XW','ED_SIGNED','ML_SIGNED']]
assert 'const ANSWER = ED + ML + XW + ED_SIGNED + ML_SIGNED;' in identity
assert '[ED, ML, XW, ED_SIGNED, ML_SIGNED].map((n) => answer.subarray(at, (at += n)))' in fn
sigEnv=dict(valid=isId,weak=weak,wrong=wrongId,ed=ed,ml=ml,size=size,ANSWER=sum(widths))
predicates=list(guards(fn))
reject1=translate(predicates[0],sigEnv,{'isId(id)':'valid','answer.length':'size'})
reject2=translate(predicates[1],sigEnv,{'isWeak(ed)':'weak','idOf(cardOf(ed, ml, xw)) !== id':'wrong'})
signed=translate('verify'+between(fn,'    return verify',';'),sigEnv,{'verify(null, message, pub, edSigned)':'ed','ml_dsa65.verify(mlSigned, message, ml)':'ml'})
ok=A(N(reject1),N(reject2),signed)
prove('checkSignIn: successful return needs both verifier results',ok,A(ed,ml))
prove('checkSignIn: valid bound ID, eligible public key and 5389 bytes',ok,A(isId,N(weak),N(wrongId),size==5389))
unsigned=js('unsigned')
version=z.Int('version')
door,mid=z.Bools('door mid')
uenv=dict(ver=version,valid=isId,door=door,mid=mid)
uops={"header('x-nudge-version') !== '15'":"ver != 15","isId(to)":"valid","DOOR.test(door ?? '')":"door","MID.test(mid ?? '')":"mid"}
# ver=15 means exact string equality; no numeric coercion.
letter=N(translate(next(guards(unsigned)),uenv,uops))
ask=translate(between(unsigned.split('function readAsk')[1],'return ',' ? {'),uenv,dict(uops,**{"header('x-nudge-version') === '15'":'ver == 15'}))
prove('readLetter: matching version, mailbox, door and retry label',letter,A(version==15,isId,door,mid))
prove('readAsk: matching version, mailbox and door',ask,A(version==15,isId,door))
# SQL row predicates. Project only non-null rows with typed parameters.
q=js('queue')
st=js('stream')
ordered(st,"if (node.is('received', E2E))","const seq = Number(node.attrs.seq);","if (!this.inFlight.delete(seq)) return;","this.queue.ack(this.id, seq);")
box,request,seq,target,stamp,cutoff=z.Ints('box request seq target stamp cutoff')
flight=z.Bool('inFlight')
def clause(fragment,bound):
    predicate=between(q,fragment,"'")
    predicate=predicate.split(' ORDER BY')[0]
    assert predicate.count('?')==len(bound)
    for alias in bound:predicate=predicate.replace('?',alias,1)
    return translate(predicate,dict(owner=box,request=request,seq=seq,target=target,at=stamp,cutoff=cutoff),{' AND ':' && ',' = ':' == '})
assert "this.sql('DELETE FROM mail WHERE owner = ? AND seq = ?', box(owner), seq);" in q
erased=A(flight,clause("this.sql('DELETE FROM mail WHERE ",['request','target']))
prove('ack: delete only the in-flight sequence and matching mailbox',erased,A(seq==target,box==request,flight))
prove('ack: no other mailbox row is deleted',box!=request,N(erased))
after=clause('SELECT seq, body, at FROM mail WHERE ',['request','target'])
prove('after: mailbox isolation and increasing sequence',after,A(box==request,seq>target))
swept=clause('this.#sweepOld();\n    this.sql(\'DELETE FROM mail WHERE ',['cutoff'])
prove('sweep: retain at and above the timestamp cutoff',stamp>=cutoff,N(swept))
# Ratchet integer boundaries and vault frame loop invariants.
rat=dart('ratchet')
skip=between(rat,'Uint8List? _skipTo','/// [more]')
index,readAt,kept=z.Ints('index readAt kept')
limit=literal(rat,'mostSkipped')
cap=literal(rat,'mostKept')
sg=list(guards(skip))
v=dict(n=index,r=readAt,mostSkipped=limit,mostKept=cap)
allowed=A(*[N(translate(e,v,{'s.read':'r'})) for e in sg[:2]])
prove('skip: current chain forward gap at most 100000',allowed,A(index>=readAt,index-readAt<=100000))
picked=translate(sg[3],v,{'s.read':'r'})
prove('skip: only positions in the final 200 are retained',A(readAt<index,picked),A(index-readAt<=200,index-readAt>=1))
ordered(skip,'if (s.late.length > mostKept)','s.late.removeRange(0, s.late.length - mostKept);')
prove('skip: truncation preserves capacity',kept>=0,A(F(kept>cap,cap,kept)<=200,F(kept>cap,cap,kept)>=0))
tags=[int(re.search('_'+name+r'\(Uint8List chain\) => _hmac\(chain, const \[(\d+)\]\)',rat).group(1)) for name in ['message','next']]
prove('key schedule: message and chain labels differ',True,A(tags[0]==1,tags[1]==2,tags[0]!=tags[1]))
vault=between(dart('vault'),'int) _frames','/// What came')
pos,length,width=z.Ints('position fileLength frameWidth')
ve=dict(at=pos,size=length,width=width)
loop=translate(between(vault,'while (',') {'),ve,{'data.length':'size'})
end=translate(between(vault,'final end = ',';'),ve,{'view.getUint32(at)':'width'})
stop=translate(next(guards(vault)),dict(ve,end=end),{'data.length':'size'})
ordered(vault,'if (end > data.length) break;','Uint8List.sublistView(data, at + 4, end)','at = end;')
bounds=A(pos>=0,pos<=length,length<2**53,width>=0,width<2**32)
prove('vault: frame header read is in bounds',A(bounds,loop),pos+4<=length)
prove('vault: complete frame strictly advances within the input',A(bounds,loop,N(stop)),A(end>=pos+4,end<=length,length-end<length-pos))
prove('vault: incomplete body stops before the slice',A(bounds,loop,length<pos+4+width),stop)
# Group transfer dispatch and uncertainty gates.
sgroup=between(dart('store_groups'),'Future<void> _handoff(', 'static String? _facePart')
ordered(sgroup,'if (!account.validDecision(', 'for (final prior in g.transfers)', 'g.conflict = true;', 'return;', 'if (rev <= g.revision', 'if (prev > g.term)', 'return _commit();','if (!g.take(signer.id, state, successor: next)) return;','g.remember(record);')
prev=z.Int('prev')
newEnv=dict(rev=nxt,previous=prev,old=rev,term=term,by=sender,owner=owner)
rules=list(guards(sgroup))
r=next(i for i,k in enumerate(rules) if k.startswith('rev <= g.revision'))
stale=translate(rules[r],newEnv,{'prev':'previous','g.revision':'old','g.term':'term','signer.id':'by','g.owner?.id':'owner'})
gap=translate(rules[r+1],newEnv,{'prev':'previous','g.term':'term'})
prove('handoff: fall-through to take needs exact predecessor and current signer',A(N(stale),N(gap)),A(prev==term,sender==owner,nxt>rev))
prove('handoff: accepted future gap must have current signer',A(N(stale),gap),A(prev>term,sender==owner))
uncertain=z.Bool('uncertain')
sends=rat.split('Uint8List close(List<int> plain)')[1]
blocked=translate(next(guards(sends)),dict(doubt=uncertain,length=size),{'plain.length':'length'})
prove('close: no application body beyond door during doubt',A(N(blocked),uncertain),size<=16)
fileCode=dart('files')
chunk=literal(fileCode,'partSize')
media=literal(fileCode,'mediaLimit')
assert 'static const most = (mediaLimit + partSize - 1) ~/ partSize;' in fileCode
fits=translate(' '.join(between(fileCode,'static bool fits(int index, int count) =>',';').split()),dict(index=index,count=size,most=(media+chunk-1)//chunk,partSize=chunk,mediaLimit=media))
prove('parts: accepted range lies inside 600000 bytes',fits,A(index>=0,index<19,size>=1,size<=31600,index*31600+size<=600000))
total=z.Int('total')
prove('parts: every canonical chunk within the file limit fits',A(total>=1,total<=600000,index>=0,index*31600<total,size==F(total-index*31600<31600,total-index*31600,31600)),fits)
# A projection of Talk.settle onto the confirmed starter. Identity order
# is represented by numeric ranks. It is enough that comparison is total.
talk=dart('ratchets')
ordered(talk,'if (!r.certain || r == now) return;', 'if (now case final had?)', 'if (!_goesFirst(r, had)) return;', 'now = r;', '_starter(r).compareTo(_starter(had)) < 0;')
ordered(talk,'Future<void> save(', "prefs.setString('$_body$hash'",'pending[packet.id] =','prefs.setString(slot, value)','_saved[slot] = record;', "prefs.remove('$_body$hash')")
ordered(talk,'Future<void> finish(', 'if (pending[id]?[0] != wire) return;', 'if (nextPart(box, peer, message) == index)', 'index + 1,','prefs.setString(slot, account.sealLocal(jsonEncode(record)))',"prefs.remove('$_body$hash')")
# Protocol constants and pure signature acceptance rules on the client.
crypto=dart('crypto')
dsa=dart('dsa')
wire=literal(dart('protocol'),'wireVersion')
valid=between(crypto,'bool validDecision(', '// Direction matters')
duals=between(valid,'    return ', ';')
bound=z.Bool('matchingCard')
checks=translate(' '.join(duals.split()),dict(bound=bound,ed=ed,ml=ml),{
 'sameHash(hashOf(pk), signer.ml)':'bound',
 '_signedBy(signer.ed, bytes.sublist(0, 64), message)':'ed',
 'Dsa.good(pk, message, bytes.sublist(end))':'ml'})
publicSize=literal(dsa,'publicBytes')
signatureSize=literal(dsa,'signatureBytes')
assert 'const end = 64 + Dsa.publicBytes;' in valid
widthGuard=translate(next(guards(valid)),dict(size=size,end=64+publicSize,signatureSize=signatureSize),{'bytes.length':'size','Dsa.signatureBytes':'signatureSize'})
prove('validDecision: both checks, signing card and exact proof width',A(checks,N(widthGuard)),A(bound,ed,ml,size==5325))
ordered(crypto,'Uint8List signIn(', '..._sign.publicKey,','..._mlPublic,','...card.xw,','...ed,','...ml,')
prefixA=between(crypto.split('Uint8List signIn(')[1],"utf8.encode('","')")
prefixB=between(identity,'Buffer.from(`','`)').replace('${domain}','$domain').replace('${id}','$id')
assert prefixA==prefixB==r'nudge-auth-v15\n$domain\n$id\n'
assert widths==[32,publicSize,32,64,signatureSize]
assert 'static const version = wireVersion;' in rat
mode,byte=z.Ints('mode byte')
shaped=between(rat,'static bool _shaped(', '/// What it began')
modes=[literal(rat,x) for x in ('_later','_first','_checking')]
assert modes==[0,1,2]
packetDims=dict(_ct=literal(crypto,'kemAnswerBytes'),_pk=literal(crypto,'kemPublicBytes'),_counts=literal(rat,'_counts'),_lockBytes=literal(rat,'_lockBytes'),_name=literal(crypto,'length')+16)
assert '_name = IdCard.length + 16;' in rat
baseWidth=translate(between(rat,'static const overhead = ',';'),packetDims)
validHead=N(translate(next(guards(shaped)),dict(size=size,byte=byte,mode=mode,version=wire,check=modes[2]),{'p.length':'size','p[0]':'byte','p[1]':'mode','_checking':'check'}))
extra=F(mode==1,translate(between(shaped,'_first => ',','),packetDims),F(mode==2,translate(between(shaped,'_checking => ',','),packetDims),0))
space=translate('p.length'+between(shaped,'return p.length',';'),dict(size=size,overhead=baseWidth,extra=extra),{'p.length':'size','_more(p[1])':'extra'})
validPacket=A(validHead,space,mode>=0)
prove('shape: only published wire value and three modes',validPacket,A(byte==15,O(mode==0,mode==1,mode==2)))
for k,header,prefix in [(1,2440,1234),(2,3464,2),(0,2344,2)]:
    prove('shape: mode '+str(k)+' room for declared front, tag and delimiter',A(validPacket,mode==k),A(baseWidth+extra==prefix+40+header+16,size>=prefix+40+header+16+1))
classes=ast.literal_eval(between(rat,'static const lengths = ',';'))
assert classes==[4096,8192,16384,45056]
ordered(rat,'static int _room(int length, int around) => lengths','.map((n) => n - around)', '.firstWhere(', '(n) => n > length,')
over=z.Int('over')
choice=-1
for n in reversed(classes):choice=F(n-over>size,n,choice)
prove('padding: accepted length is smallest fitting bucket',A(over>0,size>=0,choice!=-1),A(choice>over+size,*[I(n>over+size,choice<=n) for n in classes]))
prove('padding: reject iff no room remains for delimiter',A(over>0,size>=0),(choice==-1)==(size+over>=45056))
# Loop correspondence under a common deterministic MAC operation, with
# opaque input bytes, and the observed expansion call counts. No PRF claim.
ordered(rat,'final base = _hmac(salt, secret), keys = <Uint8List>[];',
        'for (var i = 1; i <= count; i++) {','keys.add(_hmac(base, [...?keys.lastOrNull, ...about, i]));','return keys;')
H=z.Function('MAC',z.StringSort(),z.StringSort(),z.StringSort())
salt,secret,info=z.Strings('salt secret info')
for count in [1,3,5]:
    prk=H(salt,secret)
    blocks=[]
    for j in range(1,count+1):
        blocks.append(H(prk,z.Concat(blocks[-1] if blocks else z.StringVal(''),info,z.StringVal(chr(j)))))
    def ref(t):
        if t==0:return z.StringVal('')
        return H(H(salt,secret),z.Concat(ref(t-1),z.Concat(info,z.StringVal(chr(t)))))
    prove('HKDF: functional recurrence for '+str(count)+' block(s) given the same MAC',True,A(*[v==ref(i+1) for i,v in enumerate(blocks)]))

# Eligibility for an invitation in the captured app source. Objects are
# stable atomic references except at explicitly rechecked await points.
invites=dart('store_groups')
group=dart('groups')
t=between(invites,'GroupInviteChoice? groupInviteChoice(', 'Future<bool> inviteToGroup(')
direct,requesting,sealed,denied,sameChat,reachable,badGroup,full,groupSealed,sameGroup,badIdentity,badName,badFace,hasGap=z.Bools('direct requesting sealed denied sameChat reachable badGroup full groupSealed sameGroup badIdentity badName badFace hasGap')
mine=z.Int('mine')
pause=translate(between(group,'bool get paused => ',';'),dict(conflict=conflict,gap=hasGap),{'gap != null':'gap'})
own=translate(between(group,'bool get isOwner => ',';'),dict(paused=pause,isIn=member,owner=owner,me=mine),{'owner?.id':'owner'})
elig=list(guards(t))
assert elig[1]=='group != null'
friend=N(translate(elig[0],dict(direct=direct,requesting=requesting,sealed=sealed,denied=denied,stale=N(sameChat),offline=N(reachable)),{'friend.direct':'direct','friend.request':'requesting','friend.sealed':'sealed','_blocked.contains(friend.id)':'denied','chatById(friend.id) != friend':'stale','transport?.reaches(friend.id) != true':'offline'}))
ready=N(translate(elig[2],dict(absent=badGroup,own=own,full=full,sealed=groupSealed,stale=N(sameGroup),badIdentity=badIdentity,badName=badName,badFace=badFace),{'g == null':'absent','g.isOwner':'own','g.full':'full','group.sealed':'sealed','chatById(group.id) != group':'stale','transport?.groupIdentity(group.id)?.id != g.me':'badIdentity','g.myself?.name != member.name':'badName','g.myself?.face != _drawnOnly(member.face)':'badFace'}))
prove('invite: only a live eligible direct chat',friend,A(direct,N(requesting),N(sealed),N(denied),sameChat,reachable))
prove('invite: only the current unpaused owner of an existing group',ready,A(N(conflict),N(hasGap),member,owner==mine,N(full),N(groupSealed),sameGroup,N(badGroup)))
prove('invite: member ID, display name and face agree',ready,N(O(badIdentity,badName,badFace)))
ca,cb,ma,mb=z.Bools('customSender customMember customNameA customNameB')
fromProfile,toProfile=z.Ints('fromProfile toProfile')
link=translate(between(invites,'bool get needsLink => ',';'),dict(customSender=ca,customMember=cb,sender=fromProfile,member=toProfile))
send=between(invites,'Future<bool> inviteToGroup(', 'Future<String?> privateGroupLink(')
make=list(guards(send))
selected,expected,made,swap,titleChanged,stale=z.Bools('selected expected made swap titleChanged stale')
begin=N(translate(make[0],dict(none=N(A(friend,ready)),link=link,provided=selected,changed=expected),{'choice == null':'none','choice.needsLink':'link','expected != null':'provided','expected != choice':'changed'}))
success=N(translate(make[1],dict(none=N(made)),{'made == null':'none'}))
last=N(translate(make[2],dict(swap=swap,changed=titleChanged,stale=stale),{'line != transport':'swap','title != c.name':'changed','choice != groupInviteChoice(friend, group: c)':'stale'}))
ordered(send,'final made = await line.groupLink','await line.dropLinks','return false;', '_send(friend,')
posted=A(begin,success,last)
prove('invite: sent direct card preserves profile choice and source',posted,A(ca==cb,fromProfile==toProfile,I(selected,N(expected))))
prove('invite: after link creation require unchanged chat, title and transport',posted,A(made,N(swap),N(stale),N(titleChanged)))
# The actual send predicate on the app's normal packet path.
xmpp=dart('xmpp')
opened=between(xmpp,'Future<void> _opened(', 'Future<void> _deliver(')
ordered(opened,'await _deliver(', 'if (!await _keep(box, talk, opened: packet)) return done();','await boxes.save(box);','done();')
ordered(xmpp,'Future<bool> _keep(', 'if (!_lives(box, peer)) return false;', 'await ratchets.save(box, talk, opened: opened, packet: packet);')

# Persistent chat record bounds.
log=dart('chat_log')
replay=between(log,'var at = 4, first = true;', 'void _apply(')
window=translate(between(replay,'while (',') {'),ve,{'data.length':'size'})
largest=translate(between(log,'static const _biggest = ',';'),{})
overrun=translate(next(guards(replay)),dict(at=pos,n=width,limit=largest,size=length),{'data.length':'size','_biggest':'limit'})
ordered(replay,'final n = view.getUint32(at);','break;', 'Uint8List.sublistView(data, at + 4, at + 4 + n)', 'at += 4 + n;')
ordered(log,'await next.writeAsBytes(data, flush: true);','await next.rename(_file.path);')
prove('replay: header access after a complete length prefix',A(bounds,window),pos+4<=length)
prove('replay: complete record advances within bounds',A(bounds,window,N(overrun)),A(width<=2**28,pos+4+width<=length,pos+4+width>pos))
prove('replay: incomplete trailing record stops the loop',A(bounds,window,pos+4+width>length),overrun)
# Optional activity, per-conversation choice over the device default.
models=dart('models')
notes=dart('store_activity')
assert '_choices[feature] ?? profile.activity.contains(feature);' in models
overridden,value,default,openChat,before,peerKnown=z.Bools('overridden setting default openChat previous knownPeer')
elapsed=z.Int('elapsed')
allowedSignal=F(overridden,value,default)
typing=list(guards(between(notes,'void typing(Chat c)','void _stopTyping')))
te=dict(active=openChat,permitted=allowedSignal,previous=before,delta=elapsed)
subst={'c.open':'active','c.shares(Activity.typing, profile)':'permitted','before != null':'previous','now.difference(before).inSeconds.abs()':'delta'}
outgoing=A(N(translate(typing[0],te,subst)),N(translate(typing[1],te,subst)))
prove('typing: no send when locally disabled',A(overridden,N(value)),N(outgoing))
prove('typing: open chat, enabled and throttle satisfied',outgoing,A(openChat,allowedSignal,I(before,elapsed>=4)))
incoming=list(guards(between(notes,'void _activity(Chat c, Note n)','_typed(peer);')))
receivedNote=A(N(translate(incoming[0],dict(te,known=peerKnown),dict(subst,**{'_peers(c).contains(peer)':'known'}))),N(translate(incoming[2],te,subst)))
prove('typing: display only for an open, eligible and enabled peer',receivedNote,A(peerKnown,openChat,allowedSignal))
prove('typing: inherited device permission required when unset',A(N(overridden),O(receivedNote,outgoing)),default)
# Structural guards before installing a signed handoff.
bad,invalid,other,localIncluded=z.Bools('bad validFailure wrongField included')
candidate=z.Int('candidate')
stateTerm,stateRevision=z.Ints('stateTerm stateRevision')
h=rules[0]
# Independent predicates avoid making unrelated checks equivalent.
atoms={expr:'p'+str(i) for i,expr in enumerate(['signer == null','next is! String','!Invite.isValidId(next)','rev is! int','prev is! int','state is! Map<String, dynamic>',"record['proof'] is! String"])}
henv={v:z.Bool(v) for v in atoms.values()}
henv.update(rev=nxt,prev=prev,next=candidate,signer=sender,term=stateTerm,srev=stateRevision,included=localIncluded)
atoms.update({'signer.id':'signer',"state['term']":'term',"state['rev']":'srev','_includes(state, g.me)':'included'})
headerOK=N(translate(h,henv,atoms))
prove('handoff: signed state has same revision and includes local member',headerOK,A(stateTerm==nxt,stateRevision==nxt,localIncluded))
prove('handoff: different successor and ordered predecessor',headerOK,A(candidate!=sender,prev>=0,prev<nxt,nxt<=2**40))

# Source order checks are structural evidence. The following induction
# obligations are explicit transition abstractions, not extracted program code.
report['induction_start']=len(report['goals'])
def select(a,b):return F(O(a==-1,b<a),b,a)
a,b,c=z.Ints('a b c')
known=A(a>=-1,b>=0,c>=0)
prove('settlement: initial value',b>=0,select(-1,b)==b)
prove('settlement: step retains minimum confirmed starter',known,select(a,b)==F(a==-1,b,F(b<a,b,a)))
prove('settlement: arbitrary adjacent arrivals commute',known,select(select(a,b),c)==select(select(a,c),b))
prove('settlement: duplicate confirmations are idempotent',known,select(select(a,b),b)==select(a,b))
# Each pair has an independent slot. Arbitrary interleaving of atomic updates.
arr=z.Array('slots',z.IntSort(),z.IntSort())
prove('slots: independent writes preserve the other value',a!=b,z.Select(z.Store(arr,a,c),b)==z.Select(arr,b))
prove('slots: independent updates commute',a!=b,z.Store(z.Store(arr,a,c),b,seq)==z.Store(z.Store(arr,b,seq),a,c))
# Per pending record, four Boolean flags: body present, committed reference,
# ever committed, retired. One reference lifetime per fresh identifier.
body,ref,ever,retired=z.Bools('body ref ever retired')
def invariant(h,p,e,r):return A(I(p,h),p==A(e,N(r)),I(r,e))
inv=invariant(body,ref,ever,retired)
prove('outbox: empty base case',True,invariant(False,False,False,False))
for label,condition,post in [
    ('stage',N(ever),(True,ref,ever,retired)),
    ('publish',A(body,N(ever)),(body,True,True,False)),
    ('retry',ref,(body,ref,ever,retired)),
    ('retire',ref,(body,False,True,True)),
    ('prune',N(ref),(False,ref,ever,retired)),
    ('restart',True,(A(body,ref),ref,ever,retired))]:
    prove('outbox: inductive step '+label,A(inv,condition),invariant(*post))
# A logical receive ID has a durable effect count and durable dedup marker.
# Abstraction assumes a single commit, retention throughout replay lifetime,
# serial dispatch, no stale reads. No such global atomicity is inferred.
applied=z.Int('applied')
seen,receipt=z.Bools('seen receipt')
def once(n,remembered,acked):return A(n==F(remembered,1,0),I(acked,remembered))
prove('delivery: empty base case',True,once(0,False,False))
for label,when,post in [
    ('apply',N(seen),(applied+1,True,receipt)),
    ('retry',seen,(applied,seen,receipt)),
    ('durable receipt',seen,(applied,seen,True)),
    ('reconnect',True,(applied,seen,receipt))]:
    prove('delivery: inductive step '+label,A(once(applied,seen,receipt),when),once(*post))

# Induction over arbitrary prefixes of a single non-equivocating sequence
# of authority changes. The chain index counts decisions, not wire revisions.
# A valid grant is taken to authenticate the next entry in that sequence.
# The retained local authority after an advance is taken from the grant.
chain=z.Array('certifiedOwners',z.IntSort(),z.IntSort())
pos,local,newOwner,predecessor=z.Ints('position currentOwner newOwner predecessor')
paused,removed,rejoining=z.Bools('paused removed freshAdmission')
validPrefix=A(pos>=0,local==z.Select(chain,pos))
trustedGrant=A(predecessor==pos,sender==local,newOwner==z.Select(chain,pos+1),N(paused))
prove('history: base has trusted anchor',local==z.Select(chain,0),z.substitute(validPrefix,(pos,z.IntVal(0))))
prove('history: next certified grant maintains prefix',A(validPrefix,trustedGrant),z.substitute(validPrefix,(pos,pos+1),(local,newOwner)))
prove('history: hold preserves prefix',A(validPrefix,paused),N(trustedGrant))
pos2,local2=z.Ints('secondPosition secondLocal')
prove('history: same prefix implies same owner',A(validPrefix,pos2==pos,local2==z.Select(chain,pos2)),local==local2)
# Tombstones grow per admission ID. Rejoining requires another ID.
left,included,leave2,included2=z.Bools('left included laterExit laterIncluded')
def memberView(departed,active,exitNotice):return A(active,N(O(departed,exitNotice)))
prove('departure: one removal dominates later lists',O(removed,left),N(memberView(O(removed,left),included,leave2)))
prove('departure: exit ordering does not change a common final list',True,memberView(O(removed,left),included,leave2)==memberView(O(removed,leave2),included,left))

print(json.dumps(report,indent=2))
