from exact import pvalue,interval
import json,sys
def score(roster,obs):
 ids=[r['family'] for r in roster]
 if not 0<len(ids)<=200 or len(set(ids))!=len(ids) or set(ids)!=set(obs):raise ValueError('invalid roster or incomplete accounting')
 wins=miss=0
 strata={}
 for r in roster:
  v,b=r['v2'],r['library']
  if type(v)!=bool or type(b)!=bool or v==b or any(r[k] is not True for k in ('native_tls_verified','mismatch_verified','control_passed')):raise ValueError('ineligible')
  y=obs[r['family']]
  if y not in ('X25519MLKEM768','X25519',None):raise ValueError('invalid group')
  win=y is not None and v==(y=='X25519MLKEM768')
  wins+=win;miss+=y is None
  s=strata.setdefault(str(v),[0,0,0]);s[0]+=1;s[1]+=win;s[2]+=y is None
 n=len(ids);p=pvalue(n,wins)
 return dict(n=n,wins=wins,missing=miss,by_v2_n_win_missing=strata,p=p,ci=interval(n,wins),superior=wins>n/2 and p<=.0125,complete=[wins,n-miss],best=[wins+miss,n],always_hybrid=sum(y=='X25519MLKEM768' for y in obs.values()))
if __name__=='__main__':print(json.dumps(score(*[json.load(open(f)) for f in sys.argv[1:]])))
