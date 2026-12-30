"""Bounded models. Time advances by boundaries, independently of delivery."""
from state_space import explore,NamedTuple
from itertools import permutations
import json
# One four-message chain, with at most two skipped keys to force eviction.
# 0 and 2 are data, 1 and 3 quiet replies. Two deadline ticks stand in for
# the selected delay. All residual skipped keys can expire together.
class Session(NamedTuple):
    index:int=0
    held:tuple=()
    used:int=0
    expired:int=0
    due:int=-1
    online:bool=True

def transitions(s):
    yield 'restart',s._replace(online=False)
    yield 'reconnect',s._replace(online=True)
    yield 'clock',s._replace(due=max(0,s.due-1) if s.due>=0 else -1)
    if s.held:yield 'age_out',s._replace(held=(),expired=s.expired|sum(1<<k for k in s.held))
    if not s.online:return
    if s.due==0:yield 'quiet_reply',s._replace(due=-1)
    yield 'real_reply',s._replace(due=-1)
    for n in range(4):
        if n<s.index and n not in s.held:
            yield 'no_key',s
            continue
        keys=list(s.held)
        if n<s.index:keys.remove(n)
        else:keys.extend(range(s.index,n))
        retired=s.expired
        while len(keys)>2:retired|=1<<keys.pop(0)
        candidate=s._replace(index=max(s.index,n+1),held=tuple(keys),expired=retired)
        yield 'invalid_tag',s
        yield 'commit_failure',s
        data=n%2==0
        yield 'data' if data else 'quiet',candidate._replace(used=s.used|(1<<n),due=2 if data and s.due==-1 else s.due)

def checks(s,label,n):
    live=sum(1<<k for k in n.held)
    assert len(n.held)<=2 and len(set(n.held))==len(n.held)
    assert live|n.expired|n.used==(1<<n.index)-1
    assert not (live&n.expired or live&n.used or n.used&n.expired)
    assert s.expired&~n.expired==0 and s.used&~n.used==0 and n.index>=s.index
    if label in ('invalid_tag','commit_failure','no_key'):assert n==s
    if label in ('data','quiet'):
        change=s.used^n.used
        assert change and not change&(change-1)
        if label=='quiet' or s.due!=-1:assert s.due==n.due
        else:assert n.due==2
    if label in ('restart','reconnect'):assert s._replace(online=n.online)==n
    if label=='quiet_reply':assert s.online and s.due==0 and n.due==-1

# Two crossing, authenticated starts. Enumerate both orders on each peer,
# including duplicate confirmations and restart between any two events.
def crossing():
    cases=set()
    for order in set(permutations((0,1,2,3,4,5))):
        for duplicate in range(4):
            for pos in range(7):
                log=list(order)
                log.insert(pos,duplicate)
                stored=[None,None]
                active=stored.copy()
                received=[set(),set()]
                for step in log:
                    if step>=4:active[step-4]=stored[step-4]
                    else:
                        peer,starter=divmod(step,2)
                        received[peer].add(starter)
                        if active[peer] is None or starter<active[peer]:
                            active[peer]=starter
                            stored[peer]=starter
                        assert active[peer]==min(received[peer])
                assert active==[0,0]
                cases.add(tuple(log))
    return len(cases)

if __name__=='__main__':
    print(json.dumps(dict(session=explore(Session(),transitions,checks,{
      'out_of_order_complete':lambda s:s.used==15,
      'eviction':lambda s:s.expired and len(s.held)==2,
      'offline_overdue':lambda s:s.due==0 and not s.online,
      'quiet_without_due':lambda s:s.used==2 and s.due==-1}),crossing_schedules=crossing()),indent=2))
