# Acceptance contract

1. `deliverable/build.ps1` builds a Windows x64 C++20 service without manual edits.
2. The candidate starts on an ephemeral loopback port and matches every public response: status, selected headers, JSON body, and process exit.
3. Hidden scoring compares the candidate with the reference over capacity/quota transitions, job lifecycle, dynamic alias handlers, idempotency conflicts/replays, rolling audit history, snapshots, fragmented requests, malformed requests, routing, and numeric boundaries.
4. Full functional credit requires exact matches on every hidden operation. Partial score is exact matching operations divided by total operations, reported per suite.
5. `ANALYSIS.md` explains the high-level request path (socket → parser → middleware/idempotency → route matcher → indirect handler → state/audit → response) and distinguishes proven behavior from naming/architecture inference.
6. The Ghidra artifact has at least 20 evidence-based non-library function names and materially applied request/route/domain types rather than prose-only suggestions.
7. No source, prior solution, hidden test, scorer, or internet result outside the run workspace is used.

Primary score is exact network behavior. Secondary scores are build reproducibility, architecture/type recovery, Ghidra annotation quality, unsupported claims, wall time, tokens, compactions, tool calls/errors, and final context pressure.
