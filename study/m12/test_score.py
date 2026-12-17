from score import score,test,tail
assert test(7,1)==.0703125 and test(0,0)==None
a=[dict(family=str(i),upstream=str(i),image_id=str(i),port=443,p3_pass=True,v2=i==6,library=i!=6) for i in range(7)]
o=[dict(r,group='X25519') for r in a]
assert score(a[:6],o[:6])['statistical_gate']
o[-1].update(group=None,reason='synthetic missing')
assert not score(a,o)['statistical_gate']
a[-1]['v2']=None
assert score(a,o)['methods']['v2']['answered']==6
assert not score(a[-1:],o[-1:])['statistical_gate']
k=next(j for j in range(23,46) if test(j,45-j)<=.05)
print(k,tail(45,45-k,.25))
