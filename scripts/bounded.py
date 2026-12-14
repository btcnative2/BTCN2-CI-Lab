# Bound logs without imposing a file size limit on compiler output.
import subprocess, sys, threading
from pathlib import Path

def run(argv, out, err, cap=65536):
    p=subprocess.Popen(argv, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    overflow=[]
    def drain(pipe,path):
        n=0
        with Path(path).open('xb') as f:
            while b:=pipe.read(8192):
                f.write(b[:max(0,cap-n)]); n+=len(b)
        if n>cap: overflow.append(True)
    ts=[threading.Thread(target=drain,args=(pipe,path)) for pipe,path in [(p.stdout,out),(p.stderr,err)]]
    for t in ts:t.start()
    rc=p.wait()
    for t in ts:t.join()
    return 125 if overflow else rc
if __name__=='__main__': sys.exit(run(sys.argv[3:],sys.argv[1],sys.argv[2]))
