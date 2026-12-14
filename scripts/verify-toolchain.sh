#!/usr/bin/env bash
set -euo pipefail
# Deliberate offline draft gate: no download until extraction budget and approval are resolved.
mkdir -p evidence
{ cat /etc/os-release; uname -m; df -B1 .; gh --version; } > evidence/runner.txt
printf '%s\n' 'BLOCKED: remote acquisition and extraction budget not approved' > evidence/toolchain-status.txt
exit 78

# Unreachable until separately approved removal of safety stop.
python3 -c 'import sys; sys.path.insert(0,"scripts"); import acquire; acquire.acquisition_supervised()'
