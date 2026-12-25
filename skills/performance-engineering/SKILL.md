---
name: performance-engineering
description: Measure, diagnose, and improve application performance using reproducible baselines, runtime profiling, targeted optimizations, and comparable before/after benchmarks. Use for slow API endpoints, sluggish UI interactions, expensive queries, high CPU or memory use, or throughput regressions. Not for diagnosing incorrect behavior without a performance symptom or verifying functional acceptance criteria alone.
---

# Performance Engineering

Improve a concrete performance bottleneck without sacrificing correctness or hiding regressions. Prefer the project's existing benchmark and profiling tools; use the bundled HTTP helper when a local service has no suitable benchmark.

## Operating Rules

- **Measure before editing.** Identify the workload, metric, and target (if one exists). Do not infer a performance gain from a code diff or a single timing sample.
- **Use controlled, representative workloads.** Benchmark an isolated local service, preview, or test database with synthetic or approved non-sensitive data. Do not generate load against production, external services, shared customer databases, or endpoints with side effects. Check that the application under test will not send real emails, payments, or other external requests.
- **Prove the bottleneck.** Use a profile, query plan, query count, network trace, or controlled experiment. Do not add caching, concurrency, indexes, or architectural complexity based only on intuition.
- **Keep conditions comparable.** Hold the workload, dataset, build mode, runtime version, resources, concurrency, warm-up, and measurement procedure constant; record relevant differences. Separate cold-start and warm measurements. Repeat independent trials and report variation, not just the best run.
- **Preserve behavior.** Keep response semantics, authorization, freshness, consistency, and error handling intact. Do not disable checks, reduce work, or change the benchmark to make a candidate look faster. Keep the change scoped and reversible.
- **Be honest about evidence.** Report failures, timeouts, unavailable tools, and noisy or inconclusive results. Never claim production capacity from measurements in a shared sandbox.

## Workflow

### 1. Define the Performance Contract

1. Read `AGENTS.md` / `replit.md` and inspect existing benchmark commands, tests, and the affected entry point.
2. Identify the user-visible operation and primary metric: e.g., p95 API latency, interaction time, completed jobs per second, peak memory, or query count.
3. Record the target or regression threshold, if supplied, and guardrail metrics (errors, throughput, memory, or correctness). If none is supplied, state that the goal is a reproducible improvement rather than inventing an SLA.
4. Record representative inputs, dataset size, load/concurrency, and environment. Ask only about missing constraints that affect the workload, safety, or acceptance criteria.

### 2. Establish a Reproducible Baseline

1. Prefer existing project benchmarks. Start the application in the appropriate build mode with a local test dataset; record the current revision and exact setup/benchmark commands.
2. Run a separate warm-up when measuring steady-state performance. Run at least three measurement trials where practical, with enough samples to support the selected percentile; use a larger sample for tail latency or label the estimate as noisy. Record each trial and the median and range across trials.
3. For HTTP endpoints without a benchmark, resolve [scripts/benchmark_http.py](scripts/benchmark_http.py) relative to this skill directory. It measures full-response latency for read-only GET requests to loopback addresses, reports p50/p95/p99 latency for successful responses, success throughput, response status counts, and failures. It is a bounded, closed-loop smoke benchmark, not a production load or capacity tester. It opens a fresh connection per request and does not follow redirects.

   ```bash
   python3 <skill-dir>/scripts/benchmark_http.py http://127.0.0.1:3000/api/items \
     --requests 200 --concurrency 4 --warmup 20 --timeout 5
   ```

   Use non-sensitive test inputs and an expected status code (default 200). Run the same command for each trial; save the JSON output if needed. Treat any failed warm-up, non-matching status, truncated/oversized response, or timed-out request as a failed trial. Check payload correctness separately with application tests; a matching status alone is not proof.

### 3. Locate and Prove the Bottleneck

Select the cheapest profiling method that matches the symptom:

| Symptom | Evidence to Collect |
| --- | --- |
| Slow API or external-call path | Request timing breakdown, trace spans, call counts, CPU vs I/O wait |
| Slow database query | Query count, representative execution plan, scans, joins, rows processed |
| CPU-bound code | Runtime CPU profile, hot functions, allocation or algorithmic cost |
| High memory use | Peak RSS, heap/allocation profile, retained objects across repeated operations |
| Slow UI | Browser performance trace, network waterfall, rendering and main-thread work |
| Low throughput under concurrency | Queueing, resource saturation, contention, errors, and tail latency |

Use tools already supported by the project/runtime. Run execution-capable query plans only against isolated, non-sensitive test data and verify that the query has no side effects. Capture profiling separately from timing if instrumentation changes the workload.

List plausible hypotheses and test them with direct evidence. Separate the confirmed bottleneck from unverified causes. Do not proceed with speculative changes if the bottleneck cannot be reproduced; report what is blocked and the next discriminating measurement.

### 4. Make the Smallest Justified Change

1. Present the baseline, evidence, and proposed fix. For diagnosis-only requests, stop here; for authorized optimization, proceed with a scoped change.
2. Add or update regression tests that protect behavior and, where appropriate, deterministic performance invariants such as query count. Avoid brittle wall-clock assertions in ordinary unit tests.
3. Implement one targeted optimization at a time. Document tradeoffs such as memory growth, cache invalidation, locking, index write amplification, or resource cost.
4. Run the relevant correctness, lint, and typecheck commands before claiming a performance win.

### 5. Re-measure and Decide

1. Repeat the exact baseline workload with the same conditions. Restart/reset the test state consistently before each independent trial. Where practical, alternate baseline and candidate runs to reduce time-dependent noise.
2. Compare the primary metric and guardrails, including failure rate and resource use, across repeated trials. Do not compare success-only latency if the candidate drops more requests. Report trial-to-trial variation; if the difference is within noise, report it as inconclusive.
3. Accept the change only if the measured improvement meets the agreed goal (if any), correctness checks pass, and tradeoffs are acceptable. Otherwise report the regression, inconclusive result, or remaining blocker and recommend the next action. Do not silently revert user changes.

## Output Format

```markdown
## Performance Report
- **Scope / revisions:** <operation, baseline and candidate commit or diff>
- **Workload & environment:** <dataset, build/runtime, resources, concurrency, warm-up>
- **Target & guardrails:** <agreed metric/threshold or no target; correctness/error/resource limits>
- **Verdict:** Improved | Regressed | Inconclusive | Blocked

### Bottleneck
- **Evidence:** <profile, trace, query plan/count, or controlled experiment>
- **Cause:** <mechanism supported by that evidence>
- **Change:** <targeted fix and tradeoffs>

### Measurements
| Metric | Baseline (median; range) | Candidate (median; range) | Change |
| --- | --- | --- | --- |
| <Primary metric> | ... | ... | ... |
| Throughput / errors / resource guardrails | ... | ... | ... |

- **Reproduction:** <setup commands, exact benchmark commands, trial values and sample counts>
- **Correctness verification:** <commands and observed outcomes>
- **Limitations / follow-ups:** <noise, unavailable measurements, rollout/rollback considerations>
```

Keep the report evidence-based. If saving it locally, use `.scratch/performance/<slug>.md` only after confirming `.scratch/` is gitignored (offer to add it with user approval if missing). Present the report in chat or as an accessible file asset; note that scratch files do not survive sandbox resets. Do not publish or merge changes without the user's authorization.
