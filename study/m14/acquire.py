from pathlib import Path
import json,subprocess,time
specs=[('Go','tls-cert','tls-key',4),('Go','cert-file','key-file',3),('Go','https-cert','https-key',2),('TypeScript','https_key','https_cert',2),('JavaScript','ssl_key','ssl_cert',2),('Java','server.ssl.key-store','docker',2),('Go','tls_cert_file','tls_key_file',3),('TypeScript','ssl_cert','ssl_key',2)]
for i,(lang,a,b,pages) in enumerate(specs):
 q=f'"{a}" "{b}" "docker" in:readme language:{lang} archived:false fork:false stars:>=10'
 for page in range(1,pages+1):
  f=Path('first.json' if (i,page)==(0,1) else f'q{i}-{page}.json')
  if not f.exists():
   for attempt in range(2):
    time.sleep(3)
    c=subprocess.run(['curl','-fsSL','--max-time','35','-G','https://api.github.com/search/repositories','--data-urlencode','q='+q,'--data',f'sort=stars&order=desc&per_page=100&page={page}'],capture_output=True)
    if not c.returncode:
     f.write_bytes(c.stdout);break
    if attempt==0:time.sleep(65)
   if not f.exists():print('unavailable',i,page,flush=True);break
  data=json.loads(f.read_bytes())
  print(i,page,data['total_count'],len(data['items']),data['incomplete_results'],flush=True)
  if 100*page>=data['total_count']:break
