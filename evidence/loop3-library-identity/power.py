"""Exact two-sided conditional McNemar power for independent, exchangeable pairs.
Marginalize over the random discordant count for a fixed full-cohort size.
No scored M9 examples are added to a future study.
"""
from math import comb,fsum,ceil
from functools import lru_cache
from fractions import Fraction
import csv,json,sys
from pathlib import Path

@lru_cache(None)
def critical(d):
    # Largest lower-tail rejection count k for which 2*Pr(X<=k | d,1/2) <= .05.
    s=0
    term=1
    for j in range(d//2+1):
        s+=term
        if 40*s>2**d:return j-1
        term=term*(d-j)//(j+1)

def pmf(n,p):
    if p==0:return [1.]+[0.]*n
    if p==1:return [0.]*n+[1.]
    mode=int((n+1)*p)
    v=[0.]*(n+1)
    v[mode]=1.
    for i in range(mode,0,-1):v[i-1]=v[i]*i/(n-i+1)*(1-p)/p
    for i in range(mode,n):v[i+1]=v[i]*(n-i)/(i+1)*p/(1-p)
    s=fsum(v)
    return [t/s for t in v]

@lru_cache(None)
def win_power(d,p):
    k=critical(d)
    if k<0:return 0.
    # Require a significant two-sided test AND a win in the proposed direction.
    return fsum(pmf(d,p)[d-k:])

def power(n,q,p):
    return fsum(v*win_power(i,p) for i,v in enumerate(pmf(n,q)) if v)

def plan(q,p,target):
    # Give round planning budgets rather than claiming a unique minimum.
    m=next(i for i in range(5,1001,5) if win_power(i,p)>=target)
    n=next(i for i in range(25,5001,25) if power(i,q,p)>=target)
    return dict(discordance=q,conditional_win=p,net_accuracy_gain=q*(2*p-1),
                target=target,independent_discordant_families=m,conditional_power=win_power(m,p),
                independent_paired_families=n,unconditional_power=power(n,q,p))

if __name__=='__main__':
    assert critical(15)==3 and critical(13)==2
    for d in range(1,41):
        assert win_power(d,.5)<=.02500001
        for prob in (.5,.65,.75,.8):
            a=fsum(comb(d,i)*prob**i*(1-prob)**(d-i) for i in range(d-critical(d),d+1))
            assert abs(a-win_power(d,prob))<1e-10
    results=[]
    for q,p in [(.20,.60),(.20,.65),(.20,.70),(.20,.75),(.20,.80),(13/62,8/13)]:
        for target in (.8,.9):
            r=plan(q,p,target);results.append(r)
            print('q %.4f win %.4f gain %.4f target %.2f: D=%d power %.3f, N=%d power %.3f'%(q,p,q*(2*p-1),target,r['independent_discordant_families'],r['conditional_power'],r['independent_paired_families'],r['unconditional_power']))
    print('15 discordances, 80% conditional win: power',win_power(15,.8))
    print('13 discordances: minimum wins for significance',13-critical(13))
    print('Cross-check: at D=13, two-sided p for 8 wins:',2*sum(comb(13,i) for i in range(6))/2**13)
    if len(sys.argv)>1:
        with Path(sys.argv[1]).open('w',newline='') as f:
            w=csv.DictWriter(f,fieldnames=results[0],lineterminator='\n')
            w.writeheader()
            w.writerows(results)
