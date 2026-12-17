import json,sys,math,hashlib
from pathlib import Path
def tail(n,k,p):
 return math.fsum(math.comb(n,j)*p**j*(1-p)**(n-j) for j in range(k+1))
def test(b,c):
 n=b+c
 return min(1.,2*tail(n,min(b,c),.5)) if n else None
def interval(b,c):
 def solve(j,v):
  lo,hi=0.,1.
  for _ in range(60):
   m=(lo+hi)/2
   if tail(b+c,j,m)>v:lo=m
   else:hi=m
  return (lo+hi)/2
 return [solve(b-1,.975) if b else 0.,solve(b,.025) if c else 1.] if b+c else None
def score(a,o):
 if not a or len(a)!=len(o) or len(a)>379:raise ValueError('invalid size')
 for k in ('family','upstream','image_id'):
  if len({r[k] for r in a if r[k]})!=len(a):raise ValueError('identity')
 pairs=[]
 for r,x in zip(a,o):
  if any(r[k]!=x[k] for k in ('family','image_id','port')) or r['p3_pass'] is not True:raise ValueError('endpoint')
  if any(type(r[k]) not in (bool,type(None)) for k in ('v2','library')):raise ValueError('call')
  g=x['group']
  if g is None and not x.get('reason'):raise ValueError('reason')
  y={'X25519':False,'X25519MLKEM768':True,None:None}[g]
  pairs.append((r['v2'],r['library'],y))
 b=pairs.count((False,True,False));c=pairs.count((True,False,False))
 worse=c+pairs.count((True,False,None));better=b+pairs.count((False,True,None))
 valid=[p for p in pairs if None not in p]
 return dict(enrolled=len(a),missing=sum(p[2] is None for p in pairs),common_observed=len(valid),
  observed_classical=sum(not p[2] for p in valid),observed_hybrid=sum(p[2] for p in valid),
  methods={k:dict(answered=sum(p[i] is not None for p in pairs),false_assurances=sum(p[i] and not p[2] for p in valid),missed_hybrids=sum(not p[i] and p[2] for p in valid),correct_positive=sum(p[i] and p[2] for p in valid)) for i,k in enumerate(('v2','library'))},
  corrected=b,introduced=c,interval=interval(b,c),complete_p=test(b,c),worst_p=test(b,worse),best_p=test(better,c),
  statistical_gate=b>worse and test(b,c)<=.05 and test(b,worse)<=.05)
def read(path,digest):
 raw=Path(path).read_bytes()
 if hashlib.sha256(raw).hexdigest()!=digest:raise ValueError('checksum')
 return list(map(json.loads,raw.splitlines()))
if __name__=='__main__':print(json.dumps(score(read(sys.argv[1],sys.argv[3]),read(sys.argv[2],sys.argv[4])),indent=2))
