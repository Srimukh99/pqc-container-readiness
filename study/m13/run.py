import subprocess as sp,sys,json,os,shutil
from pathlib import Path
from harness import run_image as h
root=Path(__file__).resolve().parent
v4=Path(h.__file__).resolve().parents[1]
assert sp.check_output(['git','rev-parse','HEAD'],cwd=v4,text=True).strip()=='3cb3e5ee0a57892c13c2bdb6f3de5ed875ec8342'
sp.run(['git','diff','--exit-code','HEAD','--','harness'],cwd=v4,check=True)
sp.run(['shasum','-a','256','-c','SHA256SUMS'],cwd=root,check=True)
assert len((root/'registration.txt').read_text().strip())==40
server='pqcr-syn/go124-tls:test'
probe='pqcr-probe:test'
ids={server:'a2d676f39c1c0bf713f22dd232deba607b10e6a6b8a99b54950e39e44fa06809',probe:'e3134a0184a737b8343f53d5058217c3a2e5bad2b464aff64de16088d0341792',h.GO_PROBE_IMAGE:'b38a00d906c5d4da8a69dcc8af111e7ca966f7fbeb11079a3fa8451e2a25cd23'}
with (root/'observations.jsonl').open('x') as f:
 for j,arm in enumerate('ABACBA',1):
  assert shutil.disk_usage(root).free>18*2**30
  for name,i in ids.items():
   assert h.d.image_identity(name)[1]=='sha256:'+i and h.d.local_platform(name)=='linux/arm64'
  args=[] if arm=='A' else ['-e','GODEBUG=tlsmlkem='+('0' if arm=='B' else '1')]
  print(j,arm,flush=True)
  rows=h.run_image(server,platform='linux/arm64',condition='C2-tls',probe_image=probe,extra_run_args=args,profiles=('P1','P3','P6','G1'),prune=False)
  print(json.dumps(dict(step=j,arm=arm,results=[json.loads(x.to_json()) for x in rows])),file=f,flush=True)
  os.fsync(f.fileno())
