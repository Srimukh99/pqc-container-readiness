import csv,math
from pathlib import Path
from collections import Counter,defaultdict
a=list(csv.DictReader((Path(__file__).parent/'audit.csv').open()))
assert len(a)==len(set(x['image'] for x in a))==67
b=[x for x in a if x['library'] and x['v2']]
assert len(b)==62
wins=Counter((x['v2']==x['truth'],x['library']==x['truth']) for x in b)
assert wins=={(True,True):40,(False,False):9,(True,False):8,(False,True):5}
print(wins,2*sum(math.comb(13,i) for i in range(6))/8192)
for extra,target in [((),(54,27,5,27,9)),(('config',),(54,29,5,26,8))]:
 g=defaultdict(list)
 for x in a:
  if all(x[k] and '|' not in x[k] for k in ('ssl','crypto')):
   g[tuple(x[k] for k in ('platform','ssl','crypto')+extra)].append(x)
 m=[v for v in g.values() if len(set(x['truth'] for x in v))==2]
 assert all(len(set(x['truth'] for x in v if x['mapped']=='True'))<2 for v in m)
 stats=sum(map(len,g.values())),len(g),len(m),sum(map(len,m)),sum(min(Counter(x['truth'] for x in v).values()) for v in m)
 assert stats==target
 print(stats)
