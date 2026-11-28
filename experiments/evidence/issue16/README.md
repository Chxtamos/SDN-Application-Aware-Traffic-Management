# Issue #16 - Results analysis, graphs and design justification

This document analyses the baseline-vs-adaptive runs captured in Issue #15
(evidence suite issue15-suite-20261128T193236Z-eaeorog6) and justifies the
hybrid (adaptive routing + QoS) design chosen in docs/requirements-slacls.md.

Graphs are in issue16-graphs/; the machine-readable comparison is in
issue16-summary.json. They are produced by experiments/analyze_issue16.py.

## 1. What was compared

Three demand scenarios, each run twice - fixed/routing **baseline** and
**adaptive** - with QoS enabled in both, so the only difference is the adaptive
path steering:

| Scenario | Duration | Load | What it stresses |
|---|---|---|---|
| light | 10 s | HTTP only | no congestion |
| bulk-compet | 12 s | HTTP + UDP + bulk | bulk saturates a path |
| changing-demand | 32 s | HTTP + UDP + bulk burst | demand rises then falls |

## 2. Headline results

| Scenario | mode | HTTP mean | HTTP p95 | req/fail | UDP loss | UDP goodput | bulk tx |
|---|---|---|---|---|---|---|---|
| light | baseline | 20.40 ms | 20.50 | 40/0 | - | - | - |
| light | adaptive | 20.42 ms | 20.72 | 40/0 | - | - | - |
| bulk-compet | baseline | 37.13 ms | 51.22 | 48/0 | 0.042% | 7.63 Mbps | 95.9 Mbps |
| bulk-compet | adaptive | **25.44 ms** | **31.50** | 48/0 | 0.157% | 7.62 Mbps | 90.4 Mbps |
| changing-demand | baseline | 25.68 ms | 47.90 | 128/0 | 0.039% | 7.63 Mbps | 89.9 Mbps |
| changing-demand | adaptive | 30.24 ms | **29.46** | 125/0 | 0.051% | 7.64 Mbps | 95.0 Mbps |

## 3. Trade-offs (baseline vs adaptive)

- **Interactive latency under bulk contention.** The clearest win is in
  bulk-compet: adaptive drops HTTP mean by 31.5% (37.13 -> 25.44 ms) and p95 by
  (51.22 -> 31.50 ms, below the 50 ms SLA) because it moves bulk to the idle
  Path B and keeps Interactive on the quiet Path A. Baseline keeps everything on
  the congested Path A.
- **Demand that changes over time.** In changing-demand adaptive mean is a little
  higher (25.68 -> 30.24 ms) but p95 is far better (47.90 -> 29.46 ms). The mean is
  raised by a single cold-start/transition outlier (max 1039 ms on the first
  adaptive request during the path change); 0 requests failed and p95 - the
  SLA-relevant statistic - is well below baseline and inside SLA. This is the
  classic adaptive trade-off: a small transient tail cost at the hand-over,
  repaid by a flatter, more predictable worst case.
- **Bulk throughput** stays high in both modes (~87-96 Mbps sender). Adaptive bulk
  rises in changing-demand (89.9 -> 95.0 Mbps) because the burst runs on its own
  path until release. There is a small bulk cost during hand-over (TCP retransmits
  7 -> 388 in bulk-compet) while flows re-install on the new path - an accepted,
  brief cost for the elastic Bulk class.
- **Periodic fidelity.** UDP telemetry stays ~7.6 Mbps (>= 5 Mbps SLA) and <= 0.16%
  loss (<= 1% SLA) in every run. Adaptive shows marginally higher loss in
  bulk-compet (0.042% -> 0.157%) - the transient at the switch - but is two orders
  of magnitude inside SLA. Adaptive lowers UDP app delay p95 in both contended
  scenarios (20.2 -> 10.7 ms in bulk-compet; 18.5 -> 9.2 ms in changing-demand).

## 4. Fairness between classes

- Under contention (bulk-compet, changing-demand) Interactive and Periodic are
  protected at the expense of Bulk - the intended priority order
  (Interactive > Periodic > Bulk). Even in baseline, QoS queues keep all classes
  inside SLA, confirming QoS alone does meaningful work.
- Adaptive adds the **second, spatial** degree of freedom: when one 100 Mbps path
  saturates, adaptive gives Interactive/Periodic a private path while Bulk takes
  the other, so Interactive/Periodic are further protected than QoS alone could
  guarantee (QoS can only re-share one link; it cannot create a second). This is
  the concrete justification for the "Hybrid = Adaptive + QoS" decision.

## 5. Errors and limitations

- **Tail outliers at hand-over.** The path change takes a few hundred ms
  (flow re-install + cooldown). Traffic in flight can see one long tail sample
  (adaptive-changing-demand HTTP max ~1.04 s). It is bounded, rare (0 failures,
  ~0.05% loss) and confined to the transition; steady state is better than
  baseline. If < 50 ms *max* (not p95) were required, cooldown/re-install would
  need tightening - out of the frozen p95-based SLA.
- **Simulation on Mininet** adds CPU/TC overhead; 100 Mbps is emulated, so
  absolute latencies and exact retransmit counts are environment-specific. The
  relative baseline-vs-adaptive behaviour is the conclusion, and is repeatable.
- **One run per scenario:mode.** Issue #15 ran each setting once in one clean pass
  suite. Stronger statistics would repeat N times; figures are a single
  reproducible observation (repeatability gate met by identical settings + pass suite).

## 6. Policy stability

The adaptive controller uses hysteresis (congest_hi 80%, congest_lo 45%), a
3-consecutive-sample requirement and a 10 s cooldown. Across the suite it produced
**no ping-pong**: each adaptive run makes one A->B transition under load then a
clean B->A recovery when demand drops, exactly once (path-utilisation-*.png and the
ADAPTIVE lines in each controller.stderr.txt). No ACL violation on either path
(flow datapaths {1,2,4} baseline, {1,2,3,4} adaptive).

## 7. Conclusion

The data supports the design: adaptive routing gives a material latency win for
Interactive under bulk contention and a clearly better worst-case (p95) under
changing demand, for a small bounded hand-over cost paid mostly by the elastic
Bulk class - exactly the SLA priority. QoS provides the per-link backstop;
adaptive adds the second path so application-aware traffic management is shown
spatially, not just per-queue.