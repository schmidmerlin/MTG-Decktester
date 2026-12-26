"""Balanced opponent-seat schedule and a control-heavy stress schedule."""
from collections import Counter
from functools import lru_cache
import random
REPEATABLE=frozenset(('aggro','stompy','control_combo'))
POOLS={
 'balanced':('aggro','stompy','voltron','control_combo')*6,
 # Same aggregate opponent seat counts as the old merged schedule.
 'control_heavy':('aggro',)*4+('stompy',)*4+('voltron',)*4+('control_combo',)*12,
}
POOL=POOLS['balanced']
@lru_cache(maxsize=256)
def pod_block(seed,mix='balanced'):
 if mix not in POOLS:raise ValueError(mix)
 r=random.Random(seed)
 for _ in range(10000):
  seats=list(POOLS[mix]);r.shuffle(seats)
  pods=[tuple(seats[i:i+3]) for i in range(0,len(seats),3)]
  if all(all(n==1 or p in REPEATABLE and n<=2 for p,n in Counter(pod).items()) for pod in pods):
   return tuple(('pilot',)+pod for pod in pods)
 raise RuntimeError('Could not generate balanced pods')
def pod_for_game(index,schedule_seed=20600101,mix='balanced'):
 return pod_block(schedule_seed+index//32,mix)[(index//4)%8]
