# Application-Aware Traffic Management on OpenFlow 1.3
### CPE494 SDN - Topic 1 Final Presentation - Group [number] (3 members)

---

## Agenda

1. Problem and objectives
2. Design decision: Hybrid (adaptive routing + QoS)
3. Architecture and topology
4. Controller: classification, ACL, adaptive routing
5. Access policy and QoS
6. Experiment design
7. Results: baseline vs adaptive
8. Trade-offs and limitations
9. Live demo
10. Conclusion

---

## Problem

- Three application classes compete for shared links:
  - Interactive (web) - latency critical
  - Periodic (telemetry) - needs >=5 Mbps, low loss
  - Bulk (file transfers) - elastic, best effort
- Each must meet its SLA even under congestion.
- Access policy: Student/Staff/Management, default-deny.

---

## Design decision - Hybrid

| Option | Verdict |
|---|---|
| QoS only | Rejected (single link, no second path) |
| Hybrid = Adaptive routing + QoS | Chosen |

Adaptive steering between two equal paths adds a path as a degree of freedom that
QoS alone cannot provide. Per-class QoS queues differentiate on the active path.

---

## Architecture

- Single OpenFlow 1.3 Ryu controller.
- Classify -> ACL -> route -> QoS -> adaptive reroute.
- ARP proxy + edge MAC rewrite for cross-subnet L3.
- Monitoring polls port/flow stats every 1 s.

![System Architecture](docs/architecture-diagram.png)

---

## Topology - diamond, two equal paths

```
PATH A: s1 - s2 - s4
PATH B: s1 - s3 - s4
All links 100 Mbps, OVS OpenFlow 1.3
```

![Topology Diagram](docs/topology-diagram.png)

- s1 ingress (sources), s4 egress (services)
- Default Path A; adaptive moves load to B under congestion

---

## IP plan and endpoints

| Subnet | Role | Gateway |
|---|---|---|
| 10.0.10.0/24 | Student | 10.0.10.254 |
| 10.0.20.0/24 | Staff | 10.0.20.254 |
| 10.0.30.0/24 | Mgmt | 10.0.30.254 |
| 10.0.40.0/24 | Services | 10.0.40.254 |

| Host | IP | Service |
|---|---|---|
| student1 | 10.0.10.1 | - |
| staff1 | 10.0.20.1 | - |
| mgmt1 | 10.0.30.1 | - |
| web1 | 10.0.40.10 | HTTP/HTTPS 80/443 |
| file1 | 10.0.40.20 | FTP/SFTP 20/21/22 |
| iot1 | 10.0.40.30 | UDP 5000-5100 |

---

## Controller - classification and routing

- Interactive: TCP 80/443 to web1.
- Periodic: UDP 5000-5100/SNMP to iot1.
- Bulk: TCP 20/21/22, 5201 to file1.
- Baseline: fixed L3 rules on Path A, loop-free, edge MAC rewrite.

---

## Adaptive routing (hysteresis)

- Sample utilisation every 1 s.
- Enter congestion >= 80%, clear <= 45%.
- 3 consecutive samples, then 10 s cooldown.
- On a switch, ALL active flows move together to the new path (single global path).

---

## Access policy (ACL, default-deny)

| Source Target | web1 | file1 | iot1 |
|---|---|---|---|
| Student | ALLOW | DENY | DENY |
| Staff | ALLOW | ALLOW | ALLOW ro |
| Mgmt | ALLOW | ALLOW | ALLOW rw |

High-priority rules above steering, so rerouting cannot bypass policy.

---

## QoS design

Linux-htb queues on both paths (s1 and s4):

| Queue | Class | Min | Priority |
|---|---|---|---|
| 1 | Interactive | 30 Mbps | 0 |
| 2 | Periodic | 5 Mbps | 1 |
| 3 | Bulk | 30 Mbps | 2 |

Total reserved 66 Mbps; unused is borrowable.

---

## Experiment design

3 scenarios x baseline/adaptive, QoS enabled in both:

| Scenario | Duration | Load |
|---|---|---|
| light | 10 s | HTTP only |
| bulk-compet | 12 s | HTTP+UDP+bulk |
| changing-demand | 32 s | HTTP+UDP+bulk burst |

Reproducible harness; fresh Mininet + Ryu per run.

---

## Results - HTTP latency (SLA <= 50 ms p95)

| Scenario | mode | mean (ms) | p95 (ms) |
|---|---|---|---|
| light | baseline | 20.40 | 20.50 |
| light | adaptive | 20.42 | 20.72 |
| bulk-compet | baseline | 37.13 | 51.22 |
| bulk-compet | adaptive | 25.44 | 31.50 |
| changing-demand | baseline | 25.68 | 47.90 |
| changing-demand | adaptive | 30.24 | 29.46 |

Adaptive lowers interactive latency under bulk contention (~31% mean) by moving ALL
flows to the fresh Path B where per-class QoS protects latency.

![HTTP latency baseline vs adaptive](experiments/evidence/issue16/issue16-graphs/http-latency.png)

---

## Results - Periodic and Bulk

- Periodic: >= 7.6 Mbps, <= 0.16% loss in every run (SLA 5 Mbps / 1%).
- Bulk: utilises remaining capacity (~87-96 Mbps) in both modes.
- Adaptive A->B under load, B->A on release, no ping-pong.
- No ACL violation on either path.

![UDP periodic loss/goodput](experiments/evidence/issue16/issue16-graphs/udp-periodic.png)

![Bulk throughput](experiments/evidence/issue16/issue16-graphs/bulk-throughput.png)

---

## Path utilisation (adaptive)

![Path utilisation changing-demand](experiments/evidence/issue16/issue16-graphs/path-utilisation-changing_demand.png)

![Path utilisation bulk-compet](experiments/evidence/issue16/issue16-graphs/path-utilisation-bulk_compet.png)

---

## Trade-offs

- Adaptive benefits: better p95, lower contended latency.
- Cost: small hand-over transient + bulk TCP retransmits; cold-start outlier at t=0.
- Fair: QoS prioritizes Interactive/Periodic over Bulk (intended order).
- Stable: hysteresis + cooldown prevent oscillation.

---

## Limitations

- Mininet emulation (100 Mbps emulated); absolute numbers env-specific.
- One run per scenario:mode in the pass suite.
- HTTP response time bundles service handling with network delay.
- Per-class path splitting (steer only Bulk to a separate path) is Future Work.

---

## Demo

Live steps (recorded):
- Start controller + Mininet diamond.
- Run light / bulk-compet / changing-demand.
- Show adaptive A->B->A path switch (controller log).
- Show iperf3 throughput and UDP loss staying in SLA.

---

## Conclusion

- Working, reproducible application-aware traffic management on OpenFlow 1.3.
- Hybrid (adaptive + QoS) protects Interactive/Periodic and meets all SLAs.
- Access policy preserved on both paths.
- Full evidence and reproducibility commands in the repository.

Thank you - questions?