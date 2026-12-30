"""Finite reference transition systems for the recovery rules in the draft.
All states and enabled transitions are explored, including self loops. A commit
is atomic and never rolled back. Signatures and record validation are inputs.
This models the draft, not a running phone or the production database."""
from collections import deque, Counter
from typing import NamedTuple
import json

def explore(initial, advance, check, goals):
    visited={initial}
    todo=deque([initial])
    counts=Counter()
    hits=Counter()
    while todo:
        state=todo.popleft()
        for label,goal in goals.items():
            if goal(state): hits[label]+=1
        for label,new in advance(state):
            check(state,label,new)
            counts[label]+=1
            if new not in visited:
                visited.add(new)
                todo.append(new)
    assert set(hits)==set(goals)
    return dict(states=len(visited),transitions=sum(counts.values()),actions=counts,witness_states=hits)

# Two independent relay sequences for a single logical application identity.
# A bit per sequence for issued, present, durably seen, acknowledged and expired.
class Delivery(NamedTuple):
    staged:bool=False
    committed:bool=False
    issued:int=0
    present:int=0
    seen:int=0
    acked:int=0
    expired:int=0
    scratch:int=0
    effects:int=0
    stopped:bool=False

def delivery(s):
    yield 'restart',s._replace(staged=False,scratch=0)
    yield 'membership_retired',s._replace(stopped=True,staged=False,scratch=0)
    yield 'other_mailbox_ack',s
    if not s.stopped and not s.committed:
        if s.staged: yield 'commit_send',s._replace(committed=True,staged=False)
        else: yield 'prepare',s._replace(staged=True)
    if s.committed and not s.stopped and s.issued!=3:
        bit=1 if not s.issued else 2
        yield 'post' if bit==1 else 'retry',s._replace(issued=s.issued|bit,present=s.present|bit)
    for bit in (1,2):
        if bit&s.present:
            yield 'queue_expiry',s._replace(present=s.present^bit,expired=s.expired|bit)
            if bit&s.seen:
                yield 'lost_ack',s
                yield 'ack',s._replace(present=s.present^bit,acked=s.acked|bit)
            elif not s.scratch and not s.stopped:
                yield 'authenticate',s._replace(scratch=bit)
    if s.scratch:
        yield 'receive_commit',s._replace(seen=s.seen|s.scratch,scratch=0,effects=s.effects+int(not s.seen))
        yield 'write_failure',s._replace(scratch=0)

def delivery_check(s,label,n):
    assert not n.issued or n.committed
    assert n.issued==n.present|n.acked|n.expired
    assert not (n.present&n.acked or n.acked&n.expired or n.present&n.expired)
    assert not (n.acked&~n.seen or n.seen&~n.issued)
    assert n.effects==int(n.seen!=0)
    assert not s.stopped or (n.issued,n.effects)==(s.issued,s.effects)
    if n.acked!=s.acked: assert label=='ack' and not (n.acked&~s.seen)
    if label in ('restart','write_failure'): assert n==s._replace(scratch=0,staged=False)
    if label=='other_mailbox_ack': assert n==s

# Three linked transfers A -> B -> A -> C, and one incompatible A -> D
# at term zero. A late A -> C may be held as evidence while A is trusted.
# The signers and terms on each input are already authenticated.
records=[(0,'A','B'),(1,'B','A'),(2,'A','C'),(0,'A','D')]
class Group(NamedTuple):
    log:tuple=()
    pending:bool=False
    conflict:tuple=()
    retired:bool=False
    online:bool=True
    paired:bool=False
    queued:bool=False
    @property
    def owner(self):return records[self.log[-1]][2] if self.log else 'A'

def authority(s):
    yield 'restart',s._replace(online=False)
    yield 'offline_owner',s._replace(online=False)
    yield 'online_owner',s._replace(online=True)
    yield 'untrusted_claim',s
    yield 'confirm_pair',s._replace(paired=True)
    yield 'lose_pair',s._replace(paired=False)
    yield 'retire_recipient',s._replace(retired=True,queued=False)
    if not (s.pending or s.conflict or s.retired) and s.paired:
        if s.queued:yield 'ordinary_send',s._replace(queued=False)
        else:yield 'queue_message',s._replace(queued=True)
        if s.online:yield 'owner_action',s
    if s.conflict or s.retired:return
    for i,(prev,issuer,target) in enumerate(records):
        if prev<len(s.log):
            old=s.log[prev]
            if old==i: yield 'duplicate',s
            else: yield 'freeze',s._replace(conflict=(old,i))
        elif issuer!=s.owner:yield 'request_predecessor',s
        elif prev>len(s.log):yield 'hold',s._replace(pending=True)
        else:
            log=s.log+(i,)
            repaired=s.pending and len(log)==2 and target=='A'
            if repaired:log+=(2,)
            yield 'repair_pending' if repaired else 'transfer',s._replace(log=log,pending=s.pending and not repaired)

def authority_check(s,label,n):
    owner='A'
    for term,i in enumerate(n.log):
        prev,issuer,target=records[i]
        assert (prev,issuer)==(term,owner)
        owner=target
    assert n.log[:len(s.log)]==s.log
    if n.conflict:
        i,j=n.conflict
        assert i!=j and records[i][:2]==records[j][:2] and i in n.log
    if s.conflict:assert n.conflict==s.conflict and s.log==n.log
    if s.retired:assert n.retired and not n.queued
    if label in ('ordinary_send','owner_action'):
        assert not (s.pending or s.conflict or s.retired) and s.paired
        if label=='owner_action':assert s.online
    if label in ('restart','offline_owner','untrusted_claim','duplicate'):
        assert (n.log,n.pending,n.conflict)==(s.log,s.pending,s.conflict)
    if n.log!=s.log:assert label in ('transfer','repair_pending')

if not __debug__:raise RuntimeError('Run without Python optimization')
if __name__=='__main__':
    print(json.dumps({
    'delivery':explore(Delivery(),delivery,delivery_check,{
        'two_sequences_acknowledged_once_each':lambda s:s.acked==3 and s.effects==1,
        'retry_after_expiry':lambda s:s.expired==1 and s.acked==2,
        'committed_before_ack':lambda s:s.seen==1 and s.present==1 and not s.scratch}),
    'authority':explore(Group(),authority,authority_check,{
        'full_history':lambda s:s.log==(0,1,2) and not s.pending,
        'late_conflict':lambda s:s.log==(0,1,2) and s.conflict,
        'first_step_conflict':lambda s:s.log==(3,) and s.conflict,
        'pending_and_offline':lambda s:s.pending and not s.online,
        'ready_while_owner_offline':lambda s:s.paired and s.queued and not s.online and not s.pending and not s.conflict})
},indent=2))
