import math,json
from pathlib import Path
a=json.loads(Path('evidence/loop3-m9/SCORE.json').read_text())['rows']
b,c=[sum((r['truth'],r['library'],r['v2'])==key for r in a) for key in [(False,True,False),(False,False,True)]]
p=min(1,2*sum(math.comb(b+c,i) for i in range(min(b,c)+1))/2**(b+c))
print('Exploratory M9 corrected',b,'introduced',c,'two-sided p = %.4f'%p)
