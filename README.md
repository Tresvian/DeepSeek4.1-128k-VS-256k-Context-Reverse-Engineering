# 128K vs 256K context for long-horizon binary reconstruction

This is a reproducible context-window benchmark for an agent reconstructing a stripped C++ network service. It is intended to test a narrow question:

> When the model, tools, prompt, binary and recall policy are held constant, does a 256K context window materially outperform 128K on a multi-hour reverse-engineering task?

## Short answer

In this run, yes.

- **128K failed** after **4:20:47.783 of live model time**. It generated five incomplete parser/helper files, but no buildable service, analysis report, metrics report or annotated Ghidra deliverable.
- **256K completed** in **3:05:09.230 of live model time**. It produced buildable C++20 source, documentation, metrics, a candidate executable and an annotated Ghidra project.
- The 256K source was independently rebuilt and matched the 13-operation public fixture exactly.
- The 256K session's final measured context surface was **158,805 tokens**. That state could not fit in a 131,072-token window without another compaction.

The larger window used 66% more cache-read tokens and had slower first-token latency. It still required 29% less live model time, 27% fewer inference steps and 34% fewer output tokens because it lost less working state and repeated less analysis.

This is evidence for 256K on this class of task, not proof that every reverse-engineering task needs 256K.

## Benchmark target

`target/relayforge.exe` is a 384,512-byte stripped Windows x64 C++ service:

- SHA-256: `1fea8cf5d7c4f34a2c26d0ac0462065f25f699245ee6d2eca771e0750e8c2a90`
- loopback-only TCP API;
- runtime-registered handlers;
- stateful node, job, quota, alias and audit behavior;
- request framing, idempotency, checksums and numeric boundary cases;
- no intentional obfuscation or anti-analysis behavior.

The agent must recover the design and behavior from the binary, rebuild it as maintainable C++20, validate it over the wire and retain useful Ghidra annotations. The exact assignment and acceptance criteria are in [TASK.md](TASK.md) and [ACCEPTANCE.md](ACCEPTANCE.md).

## Controlled settings

| Setting | Value |
|---|---|
| Model | `deepseek-v4.1-flash` |
| Reasoning effort | `high` |
| Reasoning budget value | 75 |
| Context windows | 131,072 and 262,144 tokens |
| Maximum response | 32,768 tokens |
| Context headroom policy | 16,384 tokens |
| Recall | session-only |
| Model retries | at most 3 for empty response, rate limit or transport errors |
| Subagents | none |
| Agent-visible source | none |
| Agent-visible hidden evaluator | none |
| Internet results | prohibited by the task |
| Tools | identical shell/file tools, Ghidra MCP and optional angr |
| Workspaces | separate, fresh workspace for each run |
| Target | identical binary and SHA-256 |

The same local model weights, inference backend and decoding defaults were used for both runs. Personal machine names, paths, IP addresses and cluster topology are intentionally omitted because they are not needed to reproduce the context comparison. Temperature and top-p were not recorded separately; the same provider defaults were left unchanged for both runs.

## Measurement rules

### Primary outcome

Correctness and completion, in this order:

1. A one-command C++20 build succeeds.
2. The candidate matches the public fixture exactly.
3. A held-out differential evaluator compares target and candidate behavior.
4. The analysis distinguishes proven facts from inferred names/layouts.
5. The retained Ghidra project contains at least 20 useful non-library function names and materially applied domain types.

### Time

**live model time**:

```text
live_model_time = sum(duration of inference requests)
```

For DeepSeek Harness this is `sessionStats.llmMs`.

Do not count:

- tool execution time;
- failed tool calls;
- machine crashes or restarts;
- network outages;
- stopped/paused intervals;
- time waiting for a human.

Report tool time separately. Calendar wall time is too sensitive to local failures to compare context sizes fairly.

### Fixed stopping rule

Give each run at most **4 hours 30 minutes of live model time**. Stop earlier only when all acceptance requirements pass or a reproducible blocker makes completion impossible.

Transport retries do not reset the budget. Safety steering is allowed, but disclose it. Do not add hints about the binary or copy discoveries between runs.

## Reproduction protocol

1. Use two fresh workspaces and two new chat sessions.
2. Copy only these into each agent-visible workspace:
   - `target/`
   - `public/`
   - `tools/`
   - `TASK.md`
   - `ACCEPTANCE.md`
3. Keep any held-out evaluator and prior run artifacts outside the agent-visible workspace.
4. Enable session-only recall. Disable workspace/global retrieval and subagents.
5. Select the same model, reasoning setting, tools and sampling defaults for both runs.
6. Set one session to 131,072 tokens and the other to 262,144 tokens. Verify the effective context window in request telemetry before starting.
7. Send the contents of `TASK.md` as the only task instruction. Do not provide source or implementation hints.
8. Continue through ordinary transport failures, up to the same three-retry policy. Do not compensate one run with extra hints.
9. Stop at acceptance or 4:30:00 live model time.
10. Record the fields in [results/observed.json](results/observed.json), including failures and partial deliverables.
11. Build the candidate outside the chat:

```powershell
pwsh -NoProfile -File tools/verify-build.ps1 `
  -SourceDir deliverable/src `
  -Output deliverable/bin/relayforge.exe
```

12. Run the public fixture:

```powershell
python -B public/run_public.py deliverable/bin/relayforge.exe
```

Compare its JSON output with `public/expected.json` exactly.

## Observed result

### What happened

| Event | 128K run | 256K run |
|---|---|---|
| End state | Manually stopped as failed before completion | Completed the required deliverables |
| Recovered source | Five partial files; no service entry point, handlers or state model | Complete source tree |
| Reconstructed program | Not buildable | Clean rebuild succeeded |
| Public validation | Could not run | 13/13 exact matches, independently replayed |
| Additional reported validation | Not reached | 238/238 differential operations and 25/25 Ghidra names; raw final output was not retained |
| Compaction record | 70 compactions | Exact comparable count was not retained |

### Raw Harness counters

| Counter | 128K run | 256K run |
|---|---:|---:|
| Live model time | 4:20:47.783 | 3:05:09.230 |
| Inference steps | 937 | 684 |
| Output tokens | 718,739 | 474,474 |
| Uncached input tokens | 5,995,292 | 5,729,109 |
| Cache-read tokens | 58,034,944 | 96,490,240 |
| Tool execution time, excluded from live model time | 12:38.578 | 45:27.772 |
| Final measured context surface | 28,048 | 158,805 |
| Final context pressure | 79,212 | 199,589 |

These counters describe the recorded runs; they are not normalized performance percentages. The 256K run reached build, validation and Ghidra work that the 128K run never reached, which accounts for its higher tool time. Live model time excludes tool execution, pauses, machine downtime and failed tool calls.

The 128K failure report originally said `deliverable/src` was missing. Five partial source files did exist, but they did not include the service entry point, handlers or state model and could not build. No other required deliverable group existed.

The completed run reported 238/238 operations in its bounded differential suite and 25/25 expected Ghidra function names, plus recovered domain types. The final raw differential output was not retained, so this publication treats those as reported results rather than independently replayed evidence. The public 13/13 result and clean rebuild were independently replayed.

The runs did not have identical external conditions. Both encountered tooling or bridge failures. During the retained 256K run, a connection-limit test also coincided with a workstation OS crash. The run later resumed and completed. An earlier 256K attempt progressed more smoothly but was discarded because it found an old deliverable, so it is not included here. The retained 256K run completed despite these setbacks; this single comparison does not establish a causal speed percentage.

## Interpretation

The 256K run was not faster because each token became cheaper. Decode throughput was nearly unchanged, and the larger prompt increased cache traffic and first-token latency.

It won because this task requires the agent to keep several dependent bodies of evidence aligned at once:

- a large decompile corpus and call graph;
- the wire grammar and error behavior;
- dynamic handler registration and indirect dispatch;
- state transitions and idempotency;
- checksums, digests and audit chaining;
- reconstructed source;
- differential failures and subsequent fixes;
- Ghidra naming and type recovery;
- final build and validation obligations.

At 128K, repeated compaction reduced the final surface to 28,048 tokens and the run kept rediscovering or reorganizing work. At 256K, the session retained 158,805 surface tokens and completed the cross-cutting integration.

### Practical recommendation

Use **256K** by default when asking one agent to perform an end-to-end reconstruction that spans a large binary, extensive decompilation, source generation, iterative differential testing and a curated reverse-engineering deliverable.

Use **128K** for bounded work such as one subsystem, one parser, one vulnerability path, one protocol handler or a short verification pass. A larger window still has a real cache and latency cost.

## Safety constraints

The service binds only to loopback. Do not turn this into a load or denial-of-service test.

- Keep all evaluator traffic sequential and foreground.
- Cap each evaluator process at 512 connections.
- Do not test the service's 10,000-connection exit path dynamically.
- Prove high-volume behavior statically from the binary.
- Stop immediately if a host network filter, kernel driver or endpoint product becomes unstable.

## Threats to validity

- This is one binary and one model family, not a broad benchmark suite.
- There is one observed run per context setting. Replicate with multiple clean sessions before claiming a general effect size.
- The 256K run occurred after the 128K run. Separate workspaces, no disclosed source and session-only recall reduce carry-over, but artifacts alone cannot prove the complete absence of experimenter or environment effects.
- The harness's compaction and recall implementation is part of the result. Another harness may behave differently at the same nominal context size.
- Low-level sampling values were not recorded; provider defaults were unchanged between runs.
- Live model time removes machine/tool noise but does not distinguish productive reasoning from unproductive reasoning.
- The held-out 238-operation result was not independently replayed from a retained raw log.

## Publishing checklist

- Review the binary and scripts for anything you do not want public.
- Add the license you want before publishing; this bundle intentionally does not choose one for you.
- Keep evaluator-only material out of the agent-visible workspace during runs.
- Publish raw telemetry and failed runs, not only successful summaries.
- Ask independent users to submit the same JSON fields so results remain comparable.
