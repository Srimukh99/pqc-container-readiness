"""Offline only. Run from the lab repository with the pinned images cached."""
import hashlib,json,re,subprocess,sys,tarfile
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
from threading import Lock

D=Path('evidence/loop3-m9')
out=Path(sys.argv[1])
digest=lambda b:hashlib.sha256(b).hexdigest()
assert digest((D/'PREDICTIONS.jsonl').read_bytes())==(D/'SHA256SUMS').read_text().split()[0]
cohort=[r for r in map(json.loads,(D/'PREDICTIONS.jsonl').open()) if r['p3_pass']]
assert len(cohort)==len({x['image_id'] for x in cohort})==67
done={x['image_id'] for x in map(json.loads,out.open())} if out.exists() else set()
lock=Lock()
def docker(*a):
    return subprocess.check_output(['docker',*a],text=True).strip()
def collect(x):
    if x['image_id'] in done:return
    image=x['image']
    assert docker('image','inspect','--format','{{.Id}}',image)==x['image_id']
    cid=docker('create','--pull=never','--network','none','--platform',x['platform'],image,'/bin/true')
    entries=[]
    try:
        with subprocess.Popen(['docker','export',cid],stdout=subprocess.PIPE) as proc:
            with tarfile.open(fileobj=proc.stdout,mode='r|',bufsize=256*1024) as tf:
                for member in tf:
                    if not member.isfile():continue
                    path=member.name.removeprefix('./').lstrip('/')
                    match=re.fullmatch(r'(?:usr/)?lib(?:32|64)?/(?:[^/]+/)*(libssl|libcrypto)\.so(?:\.[^/]*)?',path)
                    config=path.split('/')[-1]=='openssl.cnf'
                    if not match and not config:continue
                    f=tf.extractfile(member)
                    prefix=f.read(4)
                    if match and prefix!=b'\x7fELF':continue
                    h=hashlib.sha256(prefix)
                    while True:
                        chunk=f.read(1024*1024)
                        if not chunk:break
                        h.update(chunk)
                    entries.append(dict(path=path,kind=match[1] if match else 'cnf',sha256=h.hexdigest()))
            while proc.stdout.read(1024*1024):pass
            assert proc.wait()==0
    finally:
        docker('rm',cid)
    record={k:x[k] for k in ('image','image_id','platform','family','digest')}
    record['files']=sorted(entries,key=lambda r:r['path'])
    with lock:
        with out.open('a') as f:print(json.dumps(record,sort_keys=True),file=f)
with ThreadPoolExecutor(max_workers=2) as pool:
    list(pool.map(collect,cohort))
print('Completed',sum(1 for _ in out.open()),'images')
