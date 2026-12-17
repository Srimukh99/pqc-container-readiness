import json,time,subprocess,concurrent.futures,sys
from pathlib import Path
p=Path(__file__).resolve().parent
d=p/'pages';d.mkdir(exist_ok=True)
def fetch(i):
 f=d/f'{i:05}.json'
 if f.exists():return
 url=f'https://artifacthub.io/api/v1/packages/search?kind=0&limit=60&offset={i}'
 for j in range(3):
  time.sleep(.45+2*j)
  c=subprocess.run(['curl','--max-time','20','-fsSL',url],capture_output=True)
  if c.returncode==0:
   try:a=json.loads(c.stdout)['packages']
   except ValueError:continue
   if a:
    f.write_bytes(c.stdout);return
  if b'429' in c.stderr:time.sleep(45)
 print('unavailable',i,flush=True)
if __name__=='__main__':
 with concurrent.futures.ThreadPoolExecutor(3) as pool:
  for n,_ in enumerate(pool.map(fetch,range(0,19343,60))):
   if n%25==0:print(n+1,'pages checked',flush=True)
 print('complete',len(list(d.glob('*.json'))))
