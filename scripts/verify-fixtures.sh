#!/usr/bin/env bash
set -euo pipefail
sha256sum -c FIXTURE-SHA256SUMS.txt
python3 - <<'PY'
from pathlib import Path
import hashlib
for n,blob,sha,count in [('lsan','c4f58842cf243d899c4d468ab372a867a89110c8','e645b39f6f83cd30d18543edb64d246b780216cba32518aa0c1473c84cfb329d',4),('ubsan','666c77af32dd4955c694cd148ad6eff0d7d28640','fa7ee917b431aec8fd6e6fe99364c74e4fbc656fb5e9f03a018dcf05f2214a41',75)]:
 a=Path('fixtures/'+n+'.crlf').read_bytes(); b=Path('fixtures/'+n+'.lf').read_bytes()
 assert hashlib.sha256(a).hexdigest()==sha
 assert hashlib.sha1(b'blob '+str(len(a)).encode()+b'\0'+a).hexdigest()==blob
 assert a.count(b'\r\n')==count and a.replace(b'\r\n',b'\n')==b and b'\r' not in b and b'\0' not in a and not a.startswith(b'\xef\xbb\xbf')
 print(n,'PASS')
PY
