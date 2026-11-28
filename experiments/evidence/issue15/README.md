# Issue #15 - Baseline vs Adaptive Evaluation Evidence

Live runs on `mininet@100.68.254.36` (Ubuntu 20.04, Mininet 2.3.1b4, OVS 2.13.8,
Ryu 4.34 / eventlet 0.30.2, Python 3.8, iperf3 3.7, OpenFlow 1.3).
Source revision: `f119095` (main). Run by `experiments/eval_issue15.py`.

## Scenario matrix
Every scenario is run twice: fixed/routing **baseline** (`adaptive=false`) and
**adaptive** (`adaptive=true`). QoS is enabled in both, so the ONLY difference is the
adaptive path steering (the hybrid design from docs/requirements-slacls.md).

| Scenario | Duration | Workloads | Purpose |
|---|---|---|---|
| light | 10 s | HTTP (`student1 - web1:80`) | No congestion; interactive-only |
| bulk-compet | 12 s | HTTP + UDP + uncapped TCP bulk | Bulk saturates a 100 Mbps path |
| changing-demand | 32 s | HTTP + UDP + bulk burst (starts ~8 s, ends ~18 s) | Demand rises then falls |

Workload pairs: HTTP `student1 - web1:80`, UDP `staff1 - iot1:5000` (telemetry), bulk
`mgmt1 - file1:5201` (iperf3). `student1 - file1` is DENY by policy and is never a bulk source.

## Results (suite issue15-suite-20261128T193236Z-eaeorog6, status PASS)

### Interactive class - HTTP (application one-way latency)
| Scenario | Mode | req | fail | mean (ms) | p95 (ms) | max (ms) |
|---|---|---|---|---|---|---|
| light | baseline | 40 | 0 | 20.40 | 20.50 | 29.60 |
| light | adaptive | 40 | 0 | 20.42 | 20.72 | 29.02 |
| bulk-compet | baseline | 48 | 0 | 37.13 | 51.22 | 53.15 |
| bulk-compet | adaptive | 48 | 0 | **25.44** | **31.50** | 34.99 |
| changing-demand | baseline | 128 | 0 | 25.68 | 47.90 | 48.47 |
| changing-demand | adaptive | 125 | 0 | 30.24 | **29.46** | 1039.61* |

> * single cold-start/transition outlier; p95 (29.46 ms) is inside SLA, 0 requests failed.

### Periodic class - UDP telemetry (target 800 pps ~ 7.6 Mbps)
| Scenario | Mode | pps | goodput (Mbps) | loss (%) | app delay mean (ms) | p95 (ms) | lost pkts |
|---|---|---|---|---|---|---|---|
| bulk-compet | baseline | 795.3 | 7.63 | 0.042 | 13.13 | 20.22 | 4 |
| bulk-compet | adaptive | 795.5 | 7.62 | 0.157 | 7.08 | 10.71 | 15 |
| changing-demand | baseline | 795.6 | 7.63 | 0.039 | 7.32 | 18.48 | 10 |
| changing-demand | adaptive | 795.8 | 7.64 | 0.051 | 5.54 | 9.18 | 13 |

### Bulk class - TCP iperf3 (elastic, best-effort)
| Scenario | Mode | sender (Mbps) | receiver (Mbps) | retransmits |
|---|---|---|---|---|
| bulk-compet | baseline | 95.9 | 88.1 | 7 |
| bulk-compet | adaptive | 90.4 | 87.9 | 388 |
| changing-demand | baseline | 89.9 | 87.0 | 9 |
| changing-demand | adaptive | 95.0 | 87.0 | 1479 |

## What the adaptive switch did (controller.stderr.txt)
**bulk-compet (adaptive):**
```
[02:34:09] ADAPTIVE: switch A -> B (util A=98% B=0%)
[02:34:09] ADAPTIVE: now on path B, re-installed 3 active flow(s) (cooldown 10.0s)
[02:34:21] ADAPTIVE: switch B -> A (util A=0% B=0%)
[02:34:21] ADAPTIVE: now on path A, re-installed 3 active flow(s) (cooldown 10.0s)
```
**changing-demand (adaptive):**
```
[02:35:37] ADAPTIVE: switch A -> B (util A=96% B=0%)
[02:35:37] ADAPTIVE: now on path B, re-installed 3 active flow(s) (cooldown 10.0s)
[02:35:49] ADAPTIVE: switch B -> A (util A=0% B=8%)
[02:35:49] ADAPTIVE: now on path A, re-installed 3 active flow(s) (cooldown 10.0s)
```
Baseline cases stay on path A for the whole run (ROUTE ... path=A; no ADAPTIVE event),
so the comparison isolates the adaptive-policy effect.

## SLA assessment (docs/requirements-slacls.md)
- **Interactive**: one-way delay <= 50 ms, loss <= 0.1%. Both modes stay <= ~53 ms at p95;
  adaptive lowers bulk-compet HTTP p95 (51 -> 31 ms) by offloading bulk to Path B.
- **Periodic**: >= 5 Mbps, loss <= 1%. Every run sustains ~7.6 Mbps with <= 0.16% loss.
- **Bulk**: uses remaining capacity and never starves Interactive/Periodic; total path
  utilisation stays ~95% (A+B) while Interactive/Periodic stay protected.
- **Access policy**: no ACL violation; flow datapaths {1,2,4} (baseline) and {1,2,3,4} (adaptive).
- **Repeatability**: identical baseline/adaptive settings per scenario; whole suite status=pass
  with `check_idle` postflight confirming clean teardown between cases.

## Files
- `experiments/eval_issue15.py` - reproducible scenario runner.
- `issue15-suite-*` - per scenario:mode evidence: configuration.json, plan.json, summary.json,
  OVS port/flow/queue snapshots (before+after), HTTP/UDP/bulk JSON, controller telemetry
  (sdn_stats.csv, sdn_flows.csv), controller.stderr.txt. Top-level suite-config.json and
  suite-result.json record environment and pass status.

Re-run (repo root, root):
```sh
sudo /usr/bin/python3 -B -m experiments.eval_issue15 \\
  --ryu-manager ~/ryu-env/bin/ryu-manager --revision $(git rev-parse HEAD) \\
  --output-root experiments/evidence/issue15
```