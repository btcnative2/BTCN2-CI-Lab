import hashlib,json,pathlib,subprocess,re,sys

def digest(p):
    with p.open('rb') as f: return hashlib.file_digest(f,'sha256').hexdigest()
def inspect(root, expected=None):
    root=root.resolve(strict=True)
    candidates=list(root.glob('*/bin/clang++'))+list(root.glob('bin/clang++'))
    if len(candidates)!=1: raise ValueError('compiler not unique')
    c=candidates[0]
    if c.is_symlink() or not c.is_file() or not c.resolve().is_relative_to(root): raise ValueError('compiler path')
    sha=digest(c)
    if expected is not None and expected != {"path":str(c),"sha256":sha,"root":str(root)}: raise ValueError("handoff mismatch before execution")
    v=subprocess.check_output([str(c),'--version'],timeout=15,text=True)
    if not re.search(r'clang version 21\.1\.8(?:\s|$)',v): raise ValueError('version')
    return {'path':str(c),'sha256':sha,'root':str(root)}
def create(root,out):
    data=inspect(root)
    with out.open('x') as f: json.dump(data,f)
def verify(root,record):
    data=json.loads(record.read_text()); actual=inspect(root,data)
    if data!=actual: raise ValueError('handoff mismatch')
    return actual['path']
if __name__=='__main__':
    raise SystemExit(78) # safety stop; library only for offline mocks
