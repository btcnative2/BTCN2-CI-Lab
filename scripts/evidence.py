from pathlib import Path
import hashlib,stat,re
p=Path('evidence');
if p.is_symlink() or not p.is_dir(): raise SystemExit('invalid evidence root')
total=0; rows=[]
allowed={'runner.txt','toolchain-status.txt','attestation.txt','compiler.txt','resource-dir.txt','runtime-sha256.txt','compiler-sha256.txt','compiler-handoff.json','invalid.txt','MATRIX-RESULT.json'}
ids='T01 T02 T03 T04 T05 T06 T07 C01U C01L C01CU C01CL C02U C02L C02A C02CU C02CL'.split()
allowed.update('tests/'+i+'/'+n for i in ids for n in ['compile.stdout','compile.stderr','compile.exit','run.stdout','run.stderr','run.exit'])
for f in sorted(p.rglob('*')):
    if f.is_symlink(): raise SystemExit('symlink rejected')
    if f.is_dir(): continue
    if not stat.S_ISREG(f.stat().st_mode): raise SystemExit('special file rejected')
    if f.stat().st_nlink!=1 or f.name=='probe' or f.stat().st_mode & 0o111: raise SystemExit('binary rejected')
    if str(f.relative_to(p)) not in allowed: raise SystemExit('unapproved evidence path')
    if f == p/'SHA256SUMS.txt': raise SystemExit('manifest already exists')
    total+=f.stat().st_size
    if total>20*1024**2-65536: raise SystemExit('artifact limit')
    data=f.read_bytes()
    if b'\x00' in data: raise SystemExit('binary content rejected')
    try: decoded=data.decode('utf-8')
    except UnicodeError: raise SystemExit('non-text evidence')
    if re.search(r"(?i)github_pat_[a-z0-9_]+|gh[pousr]_[a-z0-9]+|-----BEGIN [A-Z ]*PRIVATE KEY-----|(?:authorization|token|password|secret)\s*[:=]\s*\S+|https?://[^\s/]+:[^\s/@]+@",decoded): raise SystemExit("sensitive evidence rejected")
    rows.append(hashlib.sha256(data).hexdigest()+'  '+str(f.relative_to(p)))
manifest='\n'.join(rows)+'\n'
if total+len(manifest.encode())>20*1024**2: raise SystemExit('artifact limit')
(p/'SHA256SUMS.txt').write_text(manifest)
