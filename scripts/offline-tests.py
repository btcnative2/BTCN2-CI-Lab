import sys, pathlib as P, tempfile, tarfile, io, subprocess, json, os
root=P.Path.cwd();sys.path.insert(0,str(root/'scripts'));import acquire as a, classify as c, bounded as b
results={}
def test(name,fn):
 try: fn();results[name]='PASS'
 except Exception as e:results[name]='FAIL: '+repr(e)
def archive(kind):
 with tempfile.TemporaryDirectory() as t:
  p=P.Path(t);d=p/'out';d.mkdir();f=p/'a.tar.xz'
  with tarfile.open(f,'w:xz') as z:
   m=tarfile.TarInfo('../escape' if kind=='traversal' else '/escape' if kind=='absolute' else 'file');m.size=1
   if kind in ('symlink','hardlink'):m.type=tarfile.SYMTYPE if kind=='symlink' else tarfile.LNKTYPE;m.linkname='../escape';m.size=0
   z.addfile(m,io.BytesIO(b'x') if m.size else None)
   if kind=='duplicate':z.addfile(m,io.BytesIO(b'x'))
  old=a.L['max_extracted_bytes'];a.L['max_extracted_bytes']=0 if kind=='limit' else old
  try:
   try:a.extract(f,d)
   except (ValueError,OSError):assert kind!='valid';return
   assert kind=='valid' and (d/'file').read_bytes()==b'x'
  finally:a.L['max_extracted_bytes']=old
for k in ['valid','traversal','absolute','symlink','hardlink','duplicate','limit']:test(k,lambda k=k:archive(k))
def deadline():
 try:a.bounded_command([sys.executable,'-c','import time;time.sleep(5)'],.1)
 except subprocess.TimeoutExpired:return
 raise AssertionError()
test('subprocess_deadline',deadline)
def logs():
 with tempfile.TemporaryDirectory() as t:
  p=P.Path(t);assert b.run([sys.executable,'-c','print("x"*10000)'],p/'o',p/'e',100)==125;assert (p/'o').stat().st_size==100
 test_dummy=0
test('bounded_logs',logs)
def ev(kind):
 with tempfile.TemporaryDirectory() as t:
  p=P.Path(t);d=p/'evidence';d.mkdir();f=d/'runner.txt';f.write_text('ok')
  if kind=='large':
   with f.open('wb') as h:h.truncate(21*1024**2)
  if kind=='link':(d/'link').symlink_to(f)
  if kind=='hardlink':os.link(f,d/'link')
  r=subprocess.run([sys.executable,str(root/'scripts/evidence.py')],cwd=p,capture_output=True);assert (r.returncode==0)==(kind=='valid')
for k in ['valid','large','link','hardlink']:test('evidence_'+k,lambda k=k:ev(k))
def classifier():
 x={i:'PASS' for i in c.ids};assert c.evaluate(x)=='INVALID_TEST_ENVIRONMENT'
 for i in c.ids:
  if i.startswith('C01'):x[i]='PARSER_FAILURE'
 x.update(C02U='UBSAN_FINDING',C02L='LSAN_FINDING',C02A='ASAN_FINDING',C02CU='UBSAN_FINDING',C02CL='LSAN_FINDING');assert c.evaluate(x)=='NOT_REPRODUCED';x['T06']='PARSER_FAILURE';assert c.evaluate(x)=='CRLF_FAIL_LF_PASS_REVIEW_REQUIRED';x['T07']='OTHER_FAILURE';assert c.evaluate(x)=='INCONCLUSIVE'
test('classifier_four_cases',classifier)
def handoff():
 import handoff as h
 with tempfile.TemporaryDirectory() as t:
  p=P.Path(t); b=p/'bin'; b.mkdir(); c=b/'clang++'; c.write_text('#!/bin/sh\necho clang version 21.1.8\n');c.chmod(0o700); r=p/'record.json'
  h.create(p,r);assert h.verify(p,r)==str(c)
  c.write_text('#!/bin/sh\necho clang version 21.1.8\n# changed\n')
  try:h.verify(p,r)
  except ValueError:return
  raise AssertionError('tamper accepted')
test('mock_compiler_handoff',handoff)
def allowlist():
 with tempfile.TemporaryDirectory() as t:
  p=P.Path(t);d=p/'evidence';d.mkdir();(d/'unexpected.txt').write_text('x')
  assert subprocess.run([sys.executable,str(root/'scripts/evidence.py')],cwd=p,capture_output=True).returncode!=0
test('unknown_evidence_rejected',allowlist)
def mock_download():
 from unittest.mock import patch
 import hashlib
 with tempfile.TemporaryDirectory() as t:
  p=P.Path(t); data=b'mock'; dest=p/'asset'
  class Response(io.BytesIO): pass
  class Opener:
   def open(self,*args,**kwargs):return Response(data)
  with patch.object(a.urllib.request,'build_opener',return_value=Opener()):
   a.download('mock',len(data),hashlib.sha256(data).hexdigest(),dest)
   assert dest.read_bytes()==data
   try:a.download('mock',1,hashlib.sha256(data).hexdigest(),p/'oversize')
   except ValueError:return
   raise AssertionError('oversize accepted')
test('mock_download_identity_and_limit',mock_download)
print(json.dumps(results,indent=2));(root/'OFFLINE-TEST-RESULT.json').write_text(json.dumps(results,indent=2)+'\n');assert all(v=='PASS' for v in results.values())
