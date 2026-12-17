from score import score
from exact import cutoff,power,interval,pvalue
assert cutoff(320)==181 and .9048<power(320,.6)<.905
assert interval(320,180)[0]<.5<interval(320,181)[0]
def batch(n,k):
 a=[dict(family=str(i),image_id=str(i),upstream=str(i),port=443,p3_pass=True,v2=True,library=False) for i in range(n)]
 b=[dict(r,group='X25519MLKEM768' if i<k else 'X25519') for i,r in enumerate(a)]
 return a,b
a,b=batch(320,181)
assert score(a,b)['statistical_gate']
b[0].update(group=None,reason='capture failed')
assert not score(a,b)['statistical_gate']
for r,o in ((a,b[:-1]),(a,[b[1]]+b[1:]),([a[1]]+a[1:],b)):
 try:score(r,o)
 except ValueError:continue
 raise AssertionError('bad roster accepted')
assert not score(*batch(320,100))['statistical_gate']
print('synthetic boundary, missing, reversed effect, duplicate and endpoint checks passed')
