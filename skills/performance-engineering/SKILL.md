---
name: performance-engineering
description: Investigate and improve a specific performance bottleneck using a reproducible workload, runtime evidence, and comparable before/after measurements. Use for slow API endpoints, database queries, sluggish UI interactions, high CPU or memory use, and throughput regressions. Not for incorrect behavior without a performance symptom or functional acceptance testing alone.
---

# Performance Engineering

Make a measurable performance improvement without sacrificing correctness. Diagnose first; optimize only when the evidence supports a change.

## Operating Rules

- **Measure before editing.** Define the workload, primary metric, target (if supplied), and guardrails. A code diff or one timing sample is not proof of improvement.
- **Isolate the workload.** Use a local Replit project or connected sandbox, local test databases, and synthetic or approved non-sensitive data. Do not load-test production, public preview URLs, shared services, or endpoints that trigger real payments, emails, or other external side effects. Bound concurrency and duration; stop if the environment becomes unstable.
- **Prove the bottleneck.** Do not introduce caching, indexes, concurrency, or architectural complexity without runtime evidence that addresses the measured symptom.
- **Preserve behavior.** Keep output, authorization, freshness, consistency, and error handling intact. Measure resource costs and failures as well as speed.
- **Report uncertainty.** Never infer production capacity from a shared sandbox, invent performance targets, or claim an improvement when the evidence is inconclusive.

## Workflow

### 1. Define the Workload and Success Criteria

Read `AGENTS.md` / `replit.md` and inspect existing benchmark commands, tests, and the affected entry point. Identify:
- The user-visible operation and representative inputs, dataset size, and concurrency.
- The primary metric and applicable target: e.g., API p95 latency, interaction duration, successful jobs per second, or peak memory.
- Guardrails: response correctness, error rate, and relevant resource use or latency/throughput tradeoffs.

If no target is given, report whether there is a reproducible improvement rather than inventing an SLA. Ask only about unresolved constraints that affect safety or acceptance.

### 2. Establish a Reproducible Baseline

Start the application in the appropriate build mode using the local Replit dev server or sandbox and a test dataset. Use existing project benchmark tooling first. If none is available, choose the smallest suitable measurement method: bounded local HTTP requests for a smoke test, an available HTTP benchmark (e.g., autocannon or k6) for controlled load, browser performance tools for UI timing, or runtime-native profiling tools. Do not add a benchmark dependency to the application just to take a measurement.

Record the baseline revision, exact setup and commands, runtime/build mode, dataset, concurrency, sampling window, and available resource limits. Use separate warm-up and measurement phases for steady-state workloads; measure cold starts separately. Run at least three independent trials where practical. Record individual results, median and range across trials, sample count, and errors/timeouts. Use sufficient samples for tail percentiles or label them unreliable.

### 3. Locate and Confirm the Bottleneck

Rank plausible hypotheses and select the cheapest discriminating measurement:

| Symptom | Evidence to collect |
| --- | --- |
| Slow API | Request-stage timings, trace spans, downstream call counts |
| Slow database path | Query counts, query plans, rows processed, lock waits |
| High CPU | Runtime CPU profile, hot functions, algorithmic cost |
| High memory | Peak RSS, heap/allocation profiles, retained objects |
| Slow UI | Browser performance trace, network waterfall, rendering and main-thread work |
| Low throughput | Queue growth, saturation, contention, errors and tail latency |

Use existing tools supported by the project. Run execution-capable query plans only on isolated test data after verifying the query has no side effects. If instrumentation affects timing, profile separately from the benchmark and remove temporary instrumentation afterward.

Distinguish observed facts from hypotheses. If the bottleneck cannot be reproduced or relevant evidence is unavailable, report the blocker and next discriminating measurement instead of applying a speculative fix.

### 4. Apply the Smallest Justified Optimization

Report the measured baseline, confirmed cause, proposed fix, and tradeoffs. Stop here for diagnosis-only requests; implement only when the user has authorized optimization.

Make one targeted, reversible change at a time. Add or update tests to preserve behavior and, where useful, deterministic performance invariants such as query counts. Avoid brittle wall-clock assertions in ordinary unit tests. Run relevant tests, lint, and type checks.

### 5. Re-measure and Decide

Repeat the same baseline workload, build mode, dataset, resource limits, warm-up, and measurement procedure. Reset test state consistently; alternate baseline and candidate trials where practical to reduce shared-sandbox noise. Record any differences that could affect comparability.

Compare the primary metric, error rate, correctness, and relevant resource guardrails. Never compare successful-response latency alone if the candidate drops more requests. Report individual trials and variation, not just the best run. If results overlap normal variation or guardrails cannot be checked, qualify the conclusion.

Accept the optimization only when the evidence supports it and correctness and guardrails pass; otherwise recommend revising or rolling back the optimization. Do not silently revert user changes.

## Output Format

```markdown
## Performance Report
- **Operation / revisions:** <operation and baseline/candidate revision>
- **Workload & environment:** <inputs, build, resources, concurrency, warm-up>
- **Target & guardrails:** <metric, threshold if supplied, correctness/error/resource limits>
- **Verdict:** Improved | Regressed | Inconclusive | Blocked

### Bottleneck
- **Evidence:** <profile, trace, query plan/count, or controlled experiment>
- **Confirmed cause:** <mechanism supported by evidence>
- **Change & tradeoffs:** <targeted optimization and costs>

### Measurements
| Metric | Baseline (median; range) | Candidate (median; range) | Change |
| --- | --- | --- | --- |
| Primary metric | ... | ... | ... |
| Error rate / resource guardrails | ... | ... | ... |

- **Reproduction:** <exact setup and benchmark commands, trial values, sample counts>
- **Correctness:** <checks run and observed results>
- **Limitations / next step:** <noise, unavailable checks, remaining risks>
```

Present the report in chat or, if requested, as a file under gitignored `.scratch/` (scratch files do not survive sandbox resets). Do not publish or merge changes without the user's authorization.
