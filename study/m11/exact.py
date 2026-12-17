"""Pre-specified exact two-sided sign test on independent binary disagreements."""
from math import comb,fsum
import json
def cdf(n,k,p):
 return fsum(comb(n,j)*p**j*(1-p)**(n-j) for j in range(k+1))
def pvalue(n,k):return min(1.,2*cdf(n,min(k,n-k),.5))
def cutoff(n):return next(k for k in range(n//2+1,n+1) if pvalue(n,k)<=.025)
def power(n,p):return cdf(n,n-cutoff(n),1-p)
def interval(n,k):
 def solve(j,v):
  lo,hi=0.,1.
  for _ in range(60):
   m=(lo+hi)/2
   if cdf(n,j,m)>v:lo=m
   else:hi=m
  return (lo+hi)/2
 return [solve(k-1,.9875) if k else 0.,solve(k,.0125) if k<n else 1.]
if __name__=='__main__':
 for n in (265,300,320,325,340):
  print(n,cutoff(n),power(n,.60),power(n,.65),pvalue(n,cutoff(n)),interval(n,cutoff(n)))
