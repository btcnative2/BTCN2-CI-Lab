# BTCN2 CI Lab — offline draft, NOT execution approved
Fixtures recovered from historical audit and checked against both SHA256 and Git blob identity. UBSan also independently retrieved from candidate commit via GitHub. LF is derived solely by CRLF replacement.
Historical host ubuntu-26.04; container Ubuntu 24.04 digest sha256:168a88cc61bdd95c8f871e3903d4e0a525e340c2b28a70dadd6d1503ecc7c391.
Action metadata retrieved at pinned commits; full dependency/security review not completed. LLVM signer workflow source inspected at locked commit; archive signature not verified. No archive downloaded.
Workflow deliberately stops before acquisition. Matrix script is draft, not wired into workflow; no runtime tests executed. Before activation: establish extraction size and storage gate, bounded download and safe extraction, verify exact asset hashes and gh attestation with locked signer/source/issuer/predicate and deny self-hosted runners; verify runtime identity, cap evidence size, add result classifier and review positive controls. Historical compiler package build may differ from release archive. Do not publish or dispatch this draft.

## R2 hardening draft
Acquisition and matrix remain hard-stopped; workflow unchanged. Acquisition implementation is unreachable and untested against real LLVM. Extraction rejects all links (LLVM may contain required links), uses provisional 8 GiB extracted limit + 2 GiB reserve, and requires a fresh directory. Actual extraction budget and archive layout remain unknown. Future activation requires outer process timeout, bounded compiler logs, compiler path handoff and verification, review of archive links, and wiring artifact upload to successful evidence validation. Classifier is conservative and does not establish historical causality. No LLVM download or sanitizer execution performed.

## ALT2-R3 partial acceptance
Synthetic tests in OFFLINE-TEST-RESULT.json. Safety stops remain. Generic subprocess deadline tested, not wired into acquisition; compiler handoff remains pending. Real LLVM links and extracted size unknown. Evidence gate rejects symlinks, hardlinks and oversized output, but is not a complete content allowlist. No remote execution authorized.

## R3-R1
Offline integration draft. Download child process deadline 480 seconds per asset; compiler handoff rechecks path, version and digest. Evidence path allowlist and UTF-8 checks are not secret detection. Real archive links remain rejected. All execution stops retained.

## ALT2-R4 review
Safety stops remain unconditional. Outer acquisition deadline 900 seconds; per asset 480 seconds. Internal regular-file links are materialized as copies, charged against extraction budget; external, dangling, directory and chained links are rejected. Compatibility with actual LLVM archive is unknown. Evidence regex rejects selected credential patterns, not all secrets. Locked workflow mock exercises fixture check, stops and evidence validation, not acquisition-to-matrix execution. No remote execution or deployment authorized. Owner/Production preflight accepted from user transcript 20261214-184123-899; no new direct Production check.
