"""Offline scorer. Input must cover the entire sealed roster; one row per family.
Example usage: python3 score.py roster.jsonl outcomes.jsonl ROSTER_SHA256 OUTCOMES_SHA256
"""
from exact import interval,pvalue
import hashlib,sys,json
from pathlib import Path
def load(name,digest):
 raw=Path(name).read_bytes()
 if hashlib.sha256(raw).hexdigest()!=digest:raise ValueError('checksum mismatch')
 return [json.loads(s) for s in raw.splitlines()]
def score(rows,out):
 n=len(rows)
 if not 0<n<=320 or len(out)!=n:raise ValueError('incomplete batch or invalid size')
 for key in ('family','upstream','image_id'):
  if len({r[key] for r in rows if r[key]})!=n:raise ValueError('missing or duplicate '+key)
 wins=losses=0
 for r,o in zip(rows,out):
  if any(r[k]!=o[k] for k in ('family','image_id','port')):raise ValueError('endpoint mismatch')
  if not (type(r['v2']) is bool and type(r['library']) is bool and r['v2']!=r['library'] and r['p3_pass'] is True):raise ValueError('invalid pair')
  if o['group'] is None:
   if not o.get('reason'):raise ValueError('missing reason')
   continue
  if o['group'] not in ('X25519','X25519MLKEM768'):raise ValueError('bad outcome')
  if r['v2']==(o['group']=='X25519MLKEM768'):wins+=1
  else:losses+=1
 m=n-wins-losses
 return dict(enrolled=n,wins=wins,losses=losses,missing=m,worst_case_p=pvalue(n,wins),
             worst_case_share=wins/n,worst_case_interval=interval(n,wins),
             best_case_p=pvalue(n,wins+m),complete_case_p=pvalue(n-m,wins) if n>m else None,
             statistical_gate=bool(wins>n/2 and pvalue(n,wins)<=.025))
if __name__=='__main__':
 print(json.dumps(score(load(sys.argv[1],sys.argv[3]),load(sys.argv[2],sys.argv[4])),indent=2))
