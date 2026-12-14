import pathlib as P, tempfile, tarfile, io, subprocess, sys, json, os
import acquire as a, handoff as h
root=P.Path.cwd(); results={}
def check(name,fn):
    try: fn(); results[name]='PASS'
    except Exception as e: results[name]='FAIL: '+repr(e)
def links():
    with tempfile.TemporaryDirectory() as t:
        p=P.Path(t); d=p/'out'; d.mkdir(); f=p/'a.tar.xz'
        with tarfile.open(f,'w:xz') as z:
            m=tarfile.TarInfo('bin/clang');m.size=1;z.addfile(m,io.BytesIO(b'x'))
            for name,typ,target in [('bin/clang++',tarfile.SYMTYPE,'clang'),('copy',tarfile.LNKTYPE,'bin/clang')]:
                m=tarfile.TarInfo(name);m.type=typ;m.linkname=target;z.addfile(m)
        a.extract(f,d); assert (d/'bin/clang++').read_bytes()==b'x' and not (d/'bin/clang++').is_symlink();assert (d/'copy').read_bytes()==b'x'
def tamper():
    with tempfile.TemporaryDirectory() as t:
        p=P.Path(t);(p/'bin').mkdir();c=p/'bin/clang++';c.write_text('#!/bin/sh\necho clang version 21.1.8\n');c.chmod(0o700);r=p/'record';h.create(p,r)
        c.write_text('#!/bin/sh\ntouch '+str(p/'executed')+'\necho clang version 21.1.8\n')
        try:h.verify(p,r)
        except ValueError:pass
        else:raise AssertionError('accepted tamper')
        assert not (p/'executed').exists()
def privacy():
    with tempfile.TemporaryDirectory() as t:
        p=P.Path(t);(p/'evidence').mkdir();(p/'evidence/runner.txt').write_text('token=mock_secret')
        assert subprocess.run([sys.executable,str(root/'scripts/evidence.py')],cwd=p,capture_output=True).returncode!=0
def locked_flow():
    with tempfile.TemporaryDirectory() as t:
        p=P.Path(t); (p/'scripts').symlink_to(root/'scripts');(p/'fixtures').symlink_to(root/'fixtures');(p/'FIXTURE-SHA256SUMS.txt').symlink_to(root/'FIXTURE-SHA256SUMS.txt')
        # Actual locked workflow steps, no network or compiler.
        assert subprocess.run(['bash','scripts/verify-fixtures.sh'],cwd=p,capture_output=True).returncode==0
        # mock gh identity command only
        b=p/'bin';b.mkdir();g=b/'gh';g.write_text('#!/bin/sh\necho mock-gh\n');g.chmod(0o700)
        env={**os.environ,'PATH':str(b)+':'+os.environ['PATH']}
        assert subprocess.run(['bash','scripts/verify-toolchain.sh'],cwd=p,env=env,capture_output=True).returncode==78
        assert subprocess.run(['bash','scripts/run-matrix.sh'],cwd=p,env=env,capture_output=True).returncode==78
        assert subprocess.run([sys.executable,str(root/'scripts/evidence.py')],cwd=p,capture_output=True).returncode==0
for n,f in [('internal_links',links),('hash_before_execution',tamper),('privacy_rejection',privacy),('locked_workflow_mock',locked_flow)]:check(n,f)
print(json.dumps(results,indent=2));(root/'R4-TEST-RESULT.json').write_text(json.dumps(results,indent=2)+'\n');assert all(v=='PASS' for v in results.values())
