from score import score
from exact import cutoff
assert cutoff(200)==119
r=[dict(family=str(i),v2=True,library=False,native_tls_verified=True,mismatch_verified=True,control_passed=True) for i in range(8)]
o={str(i):'X25519MLKEM768' for i in range(8)}
assert score(r,o)['superior']
o['1']=None
assert not score(r,o)['superior']
r[1]['library']=True
try:score(r,o)
except ValueError:pass
else:raise AssertionError
