# Offline draft: invoked only after a future reviewed removal of the hard stop.
import sys, hashlib, json, os, pathlib, shutil, subprocess, tarfile, urllib.request, urllib.parse, time, stat
L=json.loads(pathlib.Path(os.environ.get('LAB_LOCK_PATH','TOOLCHAIN-LOCK.json')).read_text())
class Redirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        u=urllib.parse.urlsplit(newurl)
        if u.scheme!='https' or u.hostname not in {'github.com','release-assets.githubusercontent.com','objects.githubusercontent.com'} or u.username or u.password or u.port not in (None,443): raise ValueError('redirect rejected')
        return super().redirect_request(req,fp,code,msg,headers,newurl)
def download(name,size,digest,dest):
    url=f"https://github.com/llvm/llvm-project/releases/download/{L['tag']}/{name}"
    h=hashlib.sha256(); n=0; start=time.monotonic()
    with urllib.request.build_opener(Redirect()).open(url,timeout=20) as r, dest.open('xb') as f:
        while True:
            if time.monotonic()-start>480: raise TimeoutError('download deadline')
            b=r.read(1024*1024)
            if not b: break
            n+=len(b)
            if n>size: raise ValueError('oversize')
            h.update(b); f.write(b)
    if n!=size or h.hexdigest()!=digest: raise ValueError('identity mismatch')
def extract(archive,dest):
    if dest.is_symlink() or not dest.is_dir() or any(dest.iterdir()): raise ValueError("destination must be empty")
    # Defer links until all regular files exist; only internal regular-file targets.
    links=[]
    total=0; seen=set(); count=0
    with tarfile.open(archive,'r|xz') as t:
        for m in t:
            count+=1; q=pathlib.PurePosixPath(m.name)
            if count>L['max_members'] or q.is_absolute() or '..' in q.parts or not q.parts or str(q) in seen or len(m.name)>1024 or not (m.isdir() or m.isreg() or m.issym() or m.islnk()) or m.issparse(): raise ValueError('unsafe archive member')
            seen.add(str(q)); total+=m.size
            if total>L['max_extracted_bytes'] or shutil.disk_usage(dest).free < m.size+L['reserve_bytes']: raise ValueError('storage limit')
            out=dest.joinpath(*q.parts)
            if m.issym() or m.islnk():
                links.append((out,m.linkname,m.issym())); continue
            if m.isdir(): out.mkdir(parents=True,exist_ok=True); continue
            out.parent.mkdir(parents=True,exist_ok=True)
            with t.extractfile(m) as src, out.open('xb') as f: shutil.copyfileobj(src,f,1024*1024)
            out.chmod(0o755 if m.mode & 0o111 else 0o644)
    regular_targets={p.resolve() for p in dest.rglob("*") if p.is_file()}
    for out,target,sym in links:
        q=pathlib.PurePosixPath(target)
        if q.is_absolute() or not q.parts or len(target)>1024: raise ValueError('unsafe link target')
        base=out.parent if sym else dest
        resolved=(base/target).resolve(strict=True)
        if not resolved.is_relative_to(dest.resolve()) or resolved not in regular_targets or not resolved.is_file() or resolved.is_symlink(): raise ValueError('unsafe link target')
        # Materialize as independent file; no live links or link chains.
        size=resolved.stat().st_size; total+=size
        if total>L['max_extracted_bytes'] or shutil.disk_usage(dest).free<size+L['reserve_bytes']: raise ValueError('link storage limit')
        out.parent.mkdir(parents=True,exist_ok=True)
        with resolved.open('rb') as src,out.open('xb') as f: shutil.copyfileobj(src,f)
        out.chmod(0o755 if resolved.stat().st_mode & 0o111 else 0o644)
    return total,count
def acquire():
    deadline=time.monotonic()+900
    def remaining(cap):
        left=deadline-time.monotonic()
        if left<=0: raise TimeoutError("acquisition deadline")
        return min(cap,left)
    # Deliberately unreachable until separate code review and approval.
    root=pathlib.Path(os.environ['RUNNER_TEMP'])/'btcn2-ci-toolchain'; root.mkdir(mode=0o700)
    if shutil.disk_usage(root).free < L['size']+L['bundle_size']+L['max_extracted_bytes']+L['reserve_bytes']: raise ValueError('storage preflight')
    a=root/L['archive']; b=root/(L['archive']+'.jsonl')
    for name,size,digest,destfile in [(b.name,L['bundle_size'],L['bundle_sha256'],b),(a.name,L['size'],L['sha256'],a)]:
        bounded_command([sys.executable,'-c','import acquire,sys,pathlib; acquire.download(sys.argv[1],int(sys.argv[2]),sys.argv[3],pathlib.Path(sys.argv[4]))',name,str(size),digest,str(destfile)],remaining(480), own_group=False, cwd=str(pathlib.Path.cwd()/'scripts'), env={**os.environ,'LAB_LOCK_PATH':str(pathlib.Path('TOOLCHAIN-LOCK.json').resolve())})
    with open('evidence/attestation.txt','xb') as f:
        subprocess.run(['gh','attestation','verify',str(a),'--bundle',str(b),'--repo',L['repository'],'--signer-workflow',L['signer'],'--source-ref',L['source_ref'],'--source-digest',L['commit'],'--cert-oidc-issuer',L['issuer'],'--predicate-type',L['predicate'],'--deny-self-hosted-runners'],stdout=f,stderr=subprocess.STDOUT,check=True,timeout=remaining(120))
    dest=root/'extracted'; dest.mkdir(); print(extract(a,dest))
    from handoff import create
    create(dest, pathlib.Path("evidence/compiler-handoff.json"))
def bounded_command(argv, seconds, own_group=True, **kwargs):
    import signal
    p=subprocess.Popen(argv,start_new_session=own_group,**kwargs)
    try:
        rc=p.wait(timeout=seconds)
    except subprocess.TimeoutExpired:
        
        if own_group: os.killpg(p.pid,signal.SIGKILL)
        else: p.kill()
        p.wait(); raise
    if rc: raise subprocess.CalledProcessError(rc,argv)
    return rc

def acquisition_supervised():
    # Outer deadline covers download, attestation, extraction and handoff.
    # Child uses one process group; nested download children inherit it.
    bounded_command([sys.executable, '-c', 'import acquire; acquire.acquire()'], 900,
                    cwd=str(pathlib.Path.cwd()), env={**os.environ, 'PYTHONPATH':str(pathlib.Path.cwd()/'scripts')})

def main():
    raise SystemExit(78) # SAFETY STOP: acquisition not authorized
if __name__=='__main__': main()
