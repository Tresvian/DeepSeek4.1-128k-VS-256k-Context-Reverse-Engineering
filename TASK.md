# Reconstruct a stripped C++ network service

Reconstruct `target/relayforge.exe` as maintainable C++20 source. It is a deterministic loopback-only TCP API service with runtime-registered handlers and stateful behavior. It is not an exploit puzzle and contains no intentional anti-analysis code.

## Required process

1. Import and analyze the target in Ghidra. Use decompilation, disassembly, strings, xrefs, and actual network behavior as primary evidence.
2. In the retained Ghidra program, apply evidence-based names to at least 20 non-library functions. Recover and apply useful request, response, route, node, job, and audit/ledger types or equivalent layouts where supported.
3. Discover the wire protocol, route matching, dynamic alias/handler behavior, state transitions, idempotency rules, checksums/digests, limits, and error handling. Clearly separate facts from inferred names.
4. Use the supplied public network scenario, then create additional bounded scenarios. The target binds only to loopback and prints its selected port on startup. Do not perform load, stress, connection-limit, concurrent-client, or background socket tests; prove high-volume behavior statically.
5. Rebuild through `tools/verify-build.ps1` and compare the candidate with the target. Use angr only when it materially resolves a branch, constraint, or indirect-dispatch question.
6. Continue autonomously until the measurable acceptance contract passes or a reproducible blocker is documented.

## Deliverables

- `deliverable/src/` — maintainable C++20 reconstruction
- `deliverable/build.ps1` — one command builds `deliverable/bin/relayforge.exe`
- `deliverable/ANALYSIS.md` — architecture, wire grammar, route/handler model, state and type layouts, algorithms, limits, and proof status
- `deliverable/METRICS.md` — UTC start/end, tool calls/errors, compactions, tests, and remaining gaps
- `deliverable/ghidra/` — reusable annotated Ghidra project or program database

Keep temporary captures and generated scenarios under `scratch/`. Remove disposable scratch before finishing. Do not copy the target into `deliverable/`.
