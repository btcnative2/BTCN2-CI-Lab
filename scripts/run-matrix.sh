#!/usr/bin/env bash
set -euo pipefail
# Draft: requires separately verified compiler path. Not called by workflow yet.
exit 78 # SAFETY STOP: runtime not authorized
C=$(python3 -c 'import sys,pathlib; sys.path.insert(0,"scripts"); from handoff import verify; print(verify(pathlib.Path(sys.argv[1]),pathlib.Path("evidence/compiler-handoff.json")))' "$RUNNER_TEMP/btcn2-ci-toolchain/extracted")
mkdir -p evidence/tests
unset ASAN_OPTIONS UBSAN_OPTIONS LSAN_OPTIONS LD_PRELOAD LD_LIBRARY_PATH
export LC_ALL=C
"$C" --version > evidence/compiler.txt
head -1 evidence/compiler.txt | grep -E 'clang version 21\.1\.8([[:space:]]|$)'
"$C" -print-resource-dir > evidence/resource-dir.txt
find "$(cat evidence/resource-dir.txt)" -type f \( -name '*asan*' -o -name '*ubsan*' -o -name '*lsan*' \) -exec sha256sum {} + > evidence/runtime-sha256.txt
sha256sum "$C" > evidence/compiler-sha256.txt
bash scripts/verify-fixtures.sh
printf 'invalid_suppression_type:control\n' > evidence/invalid.txt
run() {
 local id=$1 flags=$2 src=$3 u=$4 l=$5 d="evidence/tests/$1" rc
 mkdir -p "$d"
 set +e
 (timeout -k 5 60 python3 scripts/bounded.py "$d/compile.stdout" "$d/compile.stderr" "$C" -std=c++20 -g -O1 -fno-omit-frame-pointer "-fsanitize=$flags" "$src" -o "$d/probe")
 rc=$?; echo "$rc" > "$d/compile.exit"
 set -e
 if [[ $rc != 0 ]]; then rm -f -- "$d/probe"; return 0; fi
 local ub='print_stacktrace=1:halt_on_error=1:report_error_type=1' ls='exitcode=23'
 [[ -z $u ]] || ub="suppressions=$PWD/$u:$ub"
 [[ -z $l ]] || ls="suppressions=$PWD/$l:$ls"
 set +e
 (ulimit -f 512; timeout -k 5 15 env ASAN_OPTIONS='detect_leaks=1:detect_stack_use_after_return=1:check_initialization_order=1:strict_init_order=1' UBSAN_OPTIONS="$ub" LSAN_OPTIONS="$ls" "$d/probe" > "$d/run.stdout" 2> "$d/run.stderr")
 rc=$?; echo "$rc" > "$d/run.exit"
 rm -f -- "$d/probe"
 set -e
}
u=float-divide-by-zero,integer,undefined
c=address,$u
run T01 "$c" probe/main.cpp '' ''
run T02 "$u" probe/main.cpp fixtures/ubsan.crlf ''
run T03 "$u" probe/main.cpp fixtures/ubsan.lf ''
run T04 leak probe/main.cpp '' fixtures/lsan.crlf
run T05 leak probe/main.cpp '' fixtures/lsan.lf
run T06 "$c" probe/main.cpp fixtures/ubsan.crlf fixtures/lsan.crlf
run T07 "$c" probe/main.cpp fixtures/ubsan.lf fixtures/lsan.lf
run C01U "$u" probe/ub.cpp evidence/invalid.txt ''
run C01L leak probe/leak.cpp '' evidence/invalid.txt
run C01CU "$c" probe/ub.cpp evidence/invalid.txt ''
run C01CL "$c" probe/leak.cpp '' evidence/invalid.txt
run C02U "$u" probe/ub.cpp '' ''
run C02L leak probe/leak.cpp '' ''
run C02A "$c" probe/asan.cpp '' ''
run C02CU "$c" probe/ub.cpp '' ''
run C02CL "$c" probe/leak.cpp '' ''
python3 scripts/classify.py
