import json,re
from pathlib import Path
P=Path('evidence/tests')
ids='T01 T02 T03 T04 T05 T06 T07 C01U C01L C01CU C01CL C02U C02L C02A C02CU C02CL'.split()
def classify(d):
    try:
        c=int((d/'compile.exit').read_text()); r=int((d/'run.exit').read_text()) if c==0 else -1
        if c: return 'COMPILE_FAILURE'
        if r in (124,137): return 'TIMEOUT_OR_KILLED'
        s=(d/'run.stderr').read_text(errors='replace')
        if r and re.search(r'failed to parse suppressions|unknown suppression type',s,re.I): return 'PARSER_FAILURE'
        if r and 'signed integer overflow' in s: return 'UBSAN_FINDING'
        if r and 'LeakSanitizer: detected memory leaks' in s: return 'LSAN_FINDING'
        if r and 'AddressSanitizer: heap-buffer-overflow' in s: return 'ASAN_FINDING'
        if r==0 and not s.strip(): return 'PASS'
        return 'OTHER_FAILURE'
    except (OSError,ValueError): return 'MISSING_OR_INVALID'
def evaluate(results):
    expected={**{i:'PARSER_FAILURE' for i in ids if i.startswith('C01')},'C02U':'UBSAN_FINDING','C02L':'LSAN_FINDING','C02A':'ASAN_FINDING','C02CU':'UBSAN_FINDING','C02CL':'LSAN_FINDING','T01':'PASS'}
    if any(results.get(i)!=v for i,v in expected.items()): return 'INVALID_TEST_ENVIRONMENT'
    if any(results.get(i) not in ('PASS','PARSER_FAILURE') for i in ids[:7]): return 'INCONCLUSIVE'
    if results['T06']=='PARSER_FAILURE' and results['T07']=='PASS': return 'CRLF_FAIL_LF_PASS_REVIEW_REQUIRED'
    if all(results[i]=='PASS' for i in ids[:7]): return 'NOT_REPRODUCED'
    return 'INCONCLUSIVE'
if __name__=='__main__':
    results={i:classify(P/i) for i in ids}
    Path('evidence/MATRIX-RESULT.json').write_text(json.dumps({'tests':results,'status':evaluate(results),'historical_causality':'NOT_ESTABLISHED'},indent=2))
