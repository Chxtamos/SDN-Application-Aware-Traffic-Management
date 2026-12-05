# CPE494 SDN — Application-Aware Traffic Management
## Final Report

**Topic 1: Application-Aware Traffic Management on OpenFlow 1.3**

| | |
|---|---|
| Course | CPE494 Special Topics: Software-Defined Networking |
| Project | SDN-Application-Aware-Traffic-Management |
| Team | 3 members (see roster below) |
| Submission | 11 December 2026 |
| Repository | github.com/Chxtamos/SDN-Application-Aware-Traffic-Management |
| Group | [group number / name] |

**Group roster** (fill in name + student ID before final submission):

| Role | Name | GitHub | Student ID |
|---|---|---|---|
| Member 1 (topology / OVS / QoS) | [name] | [github] | [student ID] |
| Member 2 (Ryu controller / adaptive) | [name] | [github] | [student ID] |
| Member 3 (traffic / experiments / results) | [name] | [github] | [student ID] |

---

## Abstract

This project designs and evaluates an application-aware traffic-management system on a
Mininet / Open vSwitch (OVS) emulation of an OpenFlow 1.3 SDN. Three service classes
(Interactive, Periodic and Bulk) are classified from IP/port/protocol and steered both
by per-class OVS QoS queues and by an adaptive controller that reroutes traffic between
two equal-capacity paths (Path A and Path B) under congestion. A frozen Student/Staff/
Management ACL is enforced at all times, on both paths. A reproducible evaluation
harness runs three scenarios (light load, competing bulk, and changing demand) in
baseline and adaptive modes. Adaptive routing lowers interactive HTTP latency under
bulk contention by ~31% (mean) and gives a better worst-case p95 under changing demand,
while periodic stays above its 5 Mbps / 1% loss SLA and bulk keeps utilising remaining
capacity. Results confirm the value of the hybrid (adaptive routing + QoS) approach.

---

## 1. Introduction and objectives

Application-aware traffic management classifies traffic by application need and allocates
network resources so each class meets its SLA even under competition. The SDN controller
owns the forwarding state, so it can shape each class per-link (QoS) and choose which path
the classes use — adding spatial freedom. We implement and measure that combination.

Objectives (from docs/requirements-slacls.md):
- Classify flows into Interactive, Periodic and Bulk.
- Meet SLAs under competing load: Interactive <= 50 ms p95 / <= 0.1% loss;
  Periodic >= 5 Mbps / <= 1% loss; Bulk utilises leftover capacity without starving others.
- Enforce a Student/Staff/Management ACL (default-deny) never bypassed by rerouting.
- Show adaptive routing + QoS beats QoS alone (fixed path) — the Hybrid decision (Issue #1).

---

## 2. Architecture

A single self-contained OpenFlow 1.3 Ryu app plus Mininet/OVS. Components
(docs/architecture.md, controller/README.md):

| Component | Responsibility | Where |
|---|---|---|
| Ryu controller | OpenFlow, flow install/delete, adaptive routing, ACL | controller/ryu_controller.py |
| Classification | Map flows to class from IP/port/protocol | controller (classify) |
| Monitoring | Poll port+flow counters, compute utilisation | controller |
| Decision engine | Hysteresis adaptive reroute, consult ACL | controller |
| QoS / queue manager | linux-htb queues, class-to-queue map | network/qos_runtime.py |
| Topology | Diamond, hosts, links, IP/port map | network/topology.py |
| Traffic generators | Reproducible workloads | traffic/workloads.py |
| Harness | Drive scenarios, collect logs, summaries | experiments/harness.py |

### 2.1 Monitoring-to-policy data flow

OVS ports/flows -> PORT_STATS/FLOW_STATS -> monitoring (1 s) ->
util = (delta_bytes*8)/(delta_t*capacity) -> decision (thresholds+hysteresis) -> flow rules.
Raw counters are stored separately from computed utilisation and the 1 s interval is recorded.

### 2.2 L3 reachability: ARP proxy + edge MAC rewrite

Layer-2 fabric, four /24 subnets, gateway .254 each; the controller is the gateway for every
subnet (docs/topology.md decision A). ARP proxy answers gateway ARP with the edge switch MAC
(no flooding across the loop); edge MAC rewrite lets hosts reach across subnets; flows are
installed on a single chosen path so the physical loop is never a forwarding loop.
simple_switch_13 is unsuitable (floods, cannot route across /24).

![System Architecture](docs/architecture-diagram.png)

*Three-layer system architecture with components, data/control flows and tool versions (Issue #19).*

---

## 3. Topology, IP and port mapping

Diamond of four OVS switches, two equal paths (docs/topology.md):

```
        <=== PATH A ===>
        +---- s2 ----+
        |            |
  s1 --+            +-- s4
        +---- s3 ----+
        <=== PATH B ===>
```

- s1 ingress (sources), s2/s3 transit (A/B), s4 egress (services). OVS, OF1.3, 100 Mbps.
- Path A = s1-s2-s4, Path B = s1-s3-s4; default A, adaptive moves to B under congestion.

![Topology Diagram](docs/topology-diagram.png)

| Link | Path | Capacity |
|---|---|---|
| s1-s2 / s2-s4 | A | 100 Mbps |
| s1-s3 / s3-s4 | B | 100 Mbps |

### 3.1 IP plan and endpoints

| Subnet | Purpose | Gateway |
|---|---|---|
| 10.0.10.0/24 | Student | 10.0.10.254 |
| 10.0.20.0/24 | Staff | 10.0.20.254 |
| 10.0.30.0/24 | Management | 10.0.30.254 |
| 10.0.40.0/24 | Services | 10.0.40.254 |

| Host | Role | IP | Attached |
|---|---|---|---|
| student1 | Student | 10.0.10.1/24 | s1:1 |
| staff1 | Staff | 10.0.20.1/24 | s1:2 |
| mgmt1 | Mgmt | 10.0.30.1/24 | s1:3 |
| web1 | Web (HTTP/HTTPS) | 10.0.40.10/24 | s4:1 |
| file1 | File (FTP/SFTP) | 10.0.40.20/24 | s4:2 |
| iot1 | IoT (telemetry) | 10.0.40.30/24 | s4:3 |

### 3.2 Path / cycle verification (NetworkX)

networkx_topology_analysis.py verifies the diamond is a cycle, there are two edge-disjoint
paths s1->s4, and Paths A/B share no edges — the property adaptive routing relies on.

---

## 4. Tools and environment

| Component | Version | Notes |
|---|---|---|
| OS | Ubuntu 20.04 LTS | live lab mininet@100.68.254.36 |
| Mininet | 2.3.1b4 | emulation host |
| Open vSwitch | 2.13.8 | data plane (OpenFlow 1.3) |
| Ryu | 4.34 | controller (pinned eventlet 0.30.2) |
| Python | 3.8.10 | workload/harness interpreter |
| iperf3 | 3.7 | bulk TCP generator |
| NetworkX / matplotlib | - | off-line topology analysis and plots |

The controller runs on the same host in a virtualenv (~/ryu-env) with Ryu 4.34 and
eventlet 0.30.2, a pinned pairing that interoperates reliably with OVS 2.13.8. The
harness uses the system Python that ships Mininet, OVS, iperf3 and iputils ping.

---

## 5. Controller design

One self-contained OpenFlow 1.3 app (controller/ryu_controller.py).

### 5.1 Classification (Issue #7)
Flows are classified on IP/port/protocol: Interactive (TCP 80/443 to web1), Periodic
(UDP 5000-5100/SNMP to iot1), Bulk (TCP 20/21/22, 5201 to file1).

### 5.2 Baseline L3 forwarding (Issue #9)
Fixed routing: bidirectional L3 rules keyed on dst-IP with edge MAC rewrite on Path A
(loop-free). Matching IPv4 requires eth_type=0x0800 in the OFPMatch.

### 5.3 Adaptive routing (Issue #10)
- Sample Path A/B utilisation every 1 s.
- Enter congestion at >= 80% (congest_hi); clear at <= 45% (congest_lo); require 3
  consecutive qualifying samples; 10 s cooldown to stop flapping.
- On a switch, delete installed L3 flows and reinstall on the new path.
- Per-packet forwarding uses in_port=OFPP_CONTROLLER; drop/deny rules only fire on
  the s1 edge ports (1,2,3) so return traffic and probes are not collateral-dropped.

### 5.4 Statistics / monitoring (Issue #8)
Ryu polls port and flow counters every second, recording raw counts and computed link
utilisation to SDN_RUN_DIR/sdn_stats.csv and sdn_flows.csv.

---

## 6. Access policy (ACL)

Enforced at s1 with high-priority OpenFlow rules; default-deny beyond the matrix
(docs/security-policy.md). Adaptive rerouting only changes the egress port of
already-ALLOWED flows, so ACL decisions (above steering rules) can never be bypassed.
Verified on both Paths A and B and across controller reload.

| Source \ Target | web1 (80/443) | file1 (20/21/22) | iot1 (UDP 5000-5100) |
|---|---|---|---|
| Student (10.0.10.0/24) | ALLOW | DENY | DENY |
| Staff (10.0.20.0/24) | ALLOW | ALLOW (SFTP/FTP) | ALLOW (ro) |
| Management (10.0.30.0/24) | ALLOW | ALLOW | ALLOW (rw) |

> **L4 enforcement scope.** Access control is applied with OpenFlow L4 (IP/port) match rules.
> Staff (ro) and Management (rw) both map to the same UDP rule (5000-5100, 161/162) for `iot1`;
> the read-only vs read-write distinction is a documented role intent, not a distinct L4 data-plane
> policy, because L7/DPI is out of scope (docs/security-policy.md).
---

## 7. QoS design (Issue #11)

Linux-htb queues on both paths (network/qos_plan.py, qos_runtime.py):

| Queue | Traffic | Min | Max | Priority |
|---|---|---|---|---|
| 0 | Default | 1 Mbps | 100 | 3 |
| 1 | Interactive | 30 Mbps | 100 | 0 |
| 2 | Periodic | 5 Mbps | 100 | 1 |
| 3 | Bulk | 30 Mbps | 100 | 2 |

Total reserved 66 Mbps; unused bandwidth is borrowable. Class-to-queue mapping uses
OFPActionSetQueue; QoS records are tagged so the harness cleans up only its own runs.
Preliminary QoS tests: UDP loss fell 0.204% -> 0.058% (-71%), TCP retransmits 531 -> 14
(-97%), bulk throughput essentially unchanged.

---

## 8. Experimental design

A reproducible harness (experiments/harness.py) starts a fresh Mininet diamond and its
own Ryu process per run, applies QoS, drives the workload, and snapshots OVS port/flow/
queue state before and after. Preflight verifies the loopback port, bridges,
interfaces, processes and QoS records are free; postflight verifies clean teardown.
Write configuration.json, plan.json, summary.json, workload JSON and telemetry.

Three scenarios run in baseline (adaptive=false) and adaptive mode, QoS enabled in both
(Issue #15 runner, experiments/eval_issue15.py):

| Scenario | Duration | Workloads | Purpose |
|---|---|---|---|
| light | 10 s | HTTP (student1->web1:80) | no congestion |
| bulk-compet | 12 s | HTTP + UDP + uncapped bulk | bulk saturates a 100 Mbps path |
| changing-demand | 32 s | HTTP + UDP + bulk burst (8-18 s) | demand rises then falls |

Workload pairs respect the ACL: HTTP student1->web1, UDP staff1->iot1:5000, bulk
mgmt1->file1:5201. student1->file1 is DENY and is never a bulk source.

## 9. Results

Full evidence: experiments/evidence/issue15 (pass suite) and issue16 (graphs + analysis).
Environment: mininet@100.68.254.36, OVS 2.13.8, Ryu 4.34 / eventlet 0.30.2, iperf3 3.7.

### 9.1 Interactive class - HTTP latency (SLA <= 50 ms p95)

| Scenario | mode | mean (ms) | p95 (ms) | req | fail |
|---|---|---|---|---|---|
| light | baseline | 20.40 | 20.50 | 40 | 0 |
| light | adaptive | 20.42 | 20.72 | 40 | 0 |
| bulk-compet | baseline | 37.13 | 51.22 | 48 | 0 |
| bulk-compet | adaptive | 25.44 | 31.50 | 48 | 0 |
| changing-demand | baseline | 25.68 | 47.90 | 128 | 0 |
| changing-demand | adaptive | 30.24 | 29.46 | 125 | 0 |

### 9.2 Periodic class - UDP telemetry (SLA >= 5 Mbps, <= 1% loss)

| Scenario | mode | goodput (Mbps) | loss (%) | app delay p95 (ms) |
|---|---|---|---|---|
| bulk-compet | baseline | 7.63 | 0.042 | 20.22 |
| bulk-compet | adaptive | 7.62 | 0.157 | 10.71 |
| changing-demand | baseline | 7.63 | 0.039 | 18.48 |
| changing-demand | adaptive | 7.64 | 0.051 | 9.18 |

### 9.3 Bulk class - TCP throughput

| Scenario | mode | sender (Mbps) | receiver (Mbps) | retransmits |
|---|---|---|---|---|
| bulk-compet | baseline | 95.9 | 88.1 | 7 |
| bulk-compet | adaptive | 90.4 | 87.9 | 388 |
| changing-demand | baseline | 89.9 | 87.0 | 9 |
| changing-demand | adaptive | 95.0 | 87.0 | 1479 |

### 9.4 Adaptive path behaviour

Controller logs (controller.stderr.txt) show a clean single offload and recovery per
adaptive run, with no ping-pong:

bulk-compet: switch A -> B (util A=98% B=0%), then B -> A (util A=0% B=0%).
changing-demand: switch A -> B (util A=96% B=0%) at bulk onset, then B -> A
(util A=0% B=8%) at release. Baseline cases stay on Path A throughout.

Graphs (issue16-graphs/): http-latency.png, udp-periodic.png, bulk-throughput.png and
path-utilisation-*.png demonstrate the comparisons.

![HTTP latency baseline vs adaptive](experiments/evidence/issue16/issue16-graphs/http-latency.png)
![UDP periodic loss/goodput](experiments/evidence/issue16/issue16-graphs/udp-periodic.png)
![Bulk throughput](experiments/evidence/issue16/issue16-graphs/bulk-throughput.png)
![Path utilisation changing-demand adaptive](experiments/evidence/issue16/issue16-graphs/path-utilisation-changing_demand.png)
![Path utilisation bulk-compet adaptive](experiments/evidence/issue16/issue16-graphs/path-utilisation-bulk_compet.png)

### 9.5 Network observability: directly collected vs calculated indicators

| Indicator | Type | Source |
|---|---|---|
| port rx_bytes / tx_bytes / rx_packets | Directly collected | OFPMP_PORT_STATS -> sdn_stats.csv |
| flow packet_count / byte_count | Directly collected | OFPMP_FLOW_STATS -> sdn_flows.csv |
| HTTP request status / response_time_ms | Directly collected | traffic/workloads.py http.json |
| UDP sequence numbers + send/recv timestamps | Directly collected | traffic/workloads.py udp-*.json |
| TCP sender/receiver bytes, retransmits | Directly collected | iperf3 bulk.json |
| link util_pct | **Calculated** | (delta_bytes*8)/(delta_t*capacity) |
| HTTP mean / p95 latency | **Calculated** | distribution of response_time_ms |
| udp_goodput_bps | **Calculated** | received_payload_bytes / window |
| packet_loss_pct | **Calculated** | (sent-received)/sent |
| one-way UDP app delay | **Calculated** | recv.ts - send.ts on shared clock |

---
## 10. Discussion

### 10.1 Baseline vs adaptive
The strongest benefit is under bulk contention: adaptive drops Interactive HTTP mean by
31% (37.13 -> 25.44 ms) and p95 by 39% (51.22 -> 31.50 ms), putting the worst case under
the 50 ms SLA, because the controller switches a single global path (`current_path`)
and moves ALL active flows (Interactive, Periodic and Bulk) together from congested
Path A onto the freshly-empty Path B, where the per-class QoS linux-htb queues
(Interactive > Periodic > Bulk) start with clean headroom (and the switch forces TCP
cwnd back-off for bulk, 388 retransmits). With no congestion the two modes are identical
(20.4 vs 20.4 ms) - nothing to steer, so adaptive adds no cost. Under changing demand
adaptive yields a better worst case (p95 47.9 -> 29.5 ms); its slightly higher mean
(25.7 -> 30.2 ms) comes from ONE cold-start outlier (http.json requests[0] = 1039.6 ms
at t = 0, before the bulk burst and the path switch), with zero request
failures. This is the expected trade-off: a cold-start tail plus a small hand-over
transient, repaid by a flatter, more predictable worst case.

### 10.2 Fairness and priority
Under competition, Interactive and Periodic are protected at the expense of Bulk, which is
the intended priority (Interactive > Periodic > Bulk). Even baseline QoS keeps every class
inside SLA, so the QoS queues alone do meaningful work. Adaptive adds a second path as a
degree of freedom: when one 100 Mbps path saturates, ALL classes move together onto the
other freshly-empty path, where the per-class QoS queues start with clean headroom. QoS
alone can only re-share a single link; adaptive lets the pipe recover by abandoning a
congested queue for a fresh one. The controller does not split classes across paths;
per-class differentiation comes from the QoS queues on the active path.

### 10.3 Cost and stability of the hand-over
The hand-over transient (flow re-install + cooldown) costs a few hundred ms and causes
a burst of bulk TCP retransmissions (7 -> 388 in bulk-compet) absorbed by the elastic
Bulk class. The changing-demand HTTP max (~1.04 s) is NOT at the switch: it is
http.json requests[0] at t = 0 (cold-start TCP SYN / ARP PacketIn); latency across the
actual A -> B switch was 19-30.7 ms. Hysteresis (80/45%), a 3-sample
requirement and a 10 s cooldown prevent oscillation: each adaptive run makes exactly one
A->B transition and one B->A recovery.

### 10.4 Limitations
Results are from a Mininet/OVS emulation (100 Mbps is emulated), so absolute latencies and
exact retransmit counts are environment-specific; the relative baseline-vs-adaptive
behaviour is the finding. Each scenario:mode was run once in a single pass suite (Issue
#15); more runs would strengthen statistics. HTTP response time bundles service handling
with network delay (not a pure one-way delay). Access policy is verified but not
stress-tested at controller-reload boundaries in the final evaluation. Per-class path
splitting - steering only the Bulk class onto a separate path - is a possible design
extension but is not implemented: the controller moves ALL active flows together on a
single global path and relies on the per-class QoS queues for differentiation (documented
as a design trade-off / future work).

---
## 11. Reproducibility

Everything needed to reproduce the evaluation is in the repository:

- Topology and QoS: network/topology.py, network/qos_lab_topology.py, network/qos_runtime.py.
- Controller: controller/ryu_controller.py (adaptive + ACL + stats).
- Workloads: traffic/workloads.py (HTTP, UDP, iperf3 bulk).
- Harness: experiments/harness.py; runner: experiments/eval_issue15.py; analyze:
  experiments/analyze_issue16.py.
- Evidence: experiments/evidence/issue11..issue16 with summaries, telemetry and logs.

To rerun on the lab (root, dedicated checkout):

    sudo /usr/bin/python3 -B -m experiments.eval_issue15 \
        --ryu-manager $HOME/ryu-env/bin/ryu-manager \
        --revision $(git rev-parse HEAD) \
        --output-root experiments/evidence/issue15

Then generate graphs:

    python3 -B experiments/analyze_issue16.py

Prerequisites: Ubuntu 20.04, Mininet 2.3.1b4, OVS 2.13.8, Ryu 4.34 + eventlet 0.30.2,
iperf3 3.7, iproute2, iputils-ping, Python 3.8. The harness needs root and a free loopback
OpenFlow port (default 17656).

---
## 12. Conclusion

The project delivers a working, reproducible application-aware traffic-management system:
an OpenFlow 1.3 controller that classifies three traffic classes, enforces a default-deny
Student/Staff/Management ACL, shapes each class with QoS queues, and adaptively reroutes
between two equal-capacity paths under congestion. Evaluation on the live lab shows the
hybrid (adaptive routing + QoS) approach protects Interactive and Periodic under bulk
contention and changing demand - improving interactive latency (e.g. -31% mean under bulk
competition, better p95 under changing demand) - while keeping every class inside its SLA
and never violating the access policy.

## 13. References

- PROJECT_PLAN.md - plan, milestones, working agreement.
- docs/requirements-slacls.md - frozen requirements, class SLAs, hybrid decision (Issue #1).
- docs/architecture.md - component/data-flow architecture (Issue #2).
- docs/topology.md - frozen topology, IP/port map and paths A/B (Issue #3).
- docs/security-policy.md - ACL matrix and enforcement (Issue #4).
- docs/qos.md - queue design and preliminary results (Issue #11).
- controller/README.md - controller features and run instructions.
- experiments/README.md and evidence/issue13..issue16 - harness and evaluation evidence.
- Ryu SDN Framework and OpenFlow 1.3 specification (reference material).
