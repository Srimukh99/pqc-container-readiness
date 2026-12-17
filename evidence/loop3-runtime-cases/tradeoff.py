"""Descriptive loss comparison on frozen M9 common answers. No M10 labels."""
import json,collections,math
from fractions import Fraction as F
from pathlib import Path
a=json.loads(Path('evidence/loop3-m9/SCORE.json').read_text())['rows']
b=[r for r in a if None not in (r['truth'],r['library'],r['v2'])]
assert len(b)==62
print('both correct, both wrong, layered only, library only')
for y in (False,True):
 rows=[r for r in b if r['truth']==y]
 c=collections.Counter((r['v2']==y,r['library']==y) for r in rows)
 print('hybrid' if y else 'classical',len(rows),*[c[k] for k in [(True,True),(False,False),(True,False),(False,True)]])
print('accuracy change %.1f percentage points'%(100*sum((r['v2']==r['truth'])-(r['library']==r['truth']) for r in b)/len(b)))
def costs(b,equal):
 n=collections.Counter(r['family'] for r in b)
 def benefit(y):
  return sum(F((r['v2']==y)-(r['library']==y),n[r['family']] if equal else 1) for r in b if r['truth']==y)
 return benefit(False),-benefit(True)
assert costs(b,False)==(6,3)
for equal in [False,True]:
 def threshold(rows):
  x,y=costs(rows,equal);assert x>0;return y/x
 ts=[threshold([r for r in b if r['family']!=f]) for f in set(r['family'] for r in b)]
 print('family' if equal else 'image','threshold %.2f leave one family out %.2f to %.2f'%(threshold(b),min(ts),max(ts)))
