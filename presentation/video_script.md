# Presentation video script (12-15 minutes)

Accompanying slides: presentation/CPE494_SDN_Slides.pdf. Record screen + narration,
then compile to a single MP4 (12-15 min). Suggested segment timings total ~13:30.

| # | Slide | Time | Talking points (read in your own words) |
|---|-------|------|------------------------------------------|
| 1 | Title | 0:00-0:30 | Introduce the topic: application-aware traffic management on an OpenFlow 1.3 SDN; team of three; what will be shown today. |
| 2 | Agenda | 0:30-1:00 | Walk through the structure: problem, design decision, architecture, experiment, results, demo, conclusion. |
| 3 | Problem | 1:00-2:00 | Three classes compete for shared links: interactive (latency critical), periodic (needs 5 Mbps, low loss), bulk (elastic). Each must meet its SLA under congestion, while a Student/Staff/Management access policy is respected. |
| 4 | Design decision | 2:00-2:45 | We considered QoS-only and rejected it: QoS can only re-share a single link. We chose Hybrid = adaptive routing + QoS: adaptive adds a second equal-capacity path so a congested pipe can be abandoned for a fresh one; per-class QoS queues (Interactive > Periodic > Bulk) then protect latency within the active path. |
| 5 | Topology | 2:45-3:30 | Show the diamond: s1 ingress, s4 egress, Path A (s1-s2-s4) and Path B (s1-s3-s4), all 100 Mbps, OVS OpenFlow 1.3. Default Path A; adaptive moves to B. |
| 6 | IP plan | 3:30-4:10 | Four /24 subnets with gateway .254; hosts student1/staff1/mgmt1 on s1, services web1/file1/iot1 on s4. Controller acts as the gateway (ARP proxy). |
| 7 | Architecture | 4:10-5:00 | Single Ryu controller: classify, enforce ACL, route, apply QoS, monitor; adaptive reroute on congestion. Mention ARP proxy + edge MAC rewrite for cross-subnet reachability. |
| 8 | Classification | 5:00-5:40 | Interactive = TCP 80/443 to web1; Periodic = UDP 5000-5100/SNMP to iot1; Bulk = TCP 20/21/22, 5201 to file1. |
| 9 | Adaptive | 5:40-6:30 | Sample utilisation each second; enter congestion at 80%, clear at 45%; 3 consecutive samples then a 10 s cooldown. On a switch we re-install ALL active flows (Interactive, Periodic and Bulk move together via the single global path) on the new path, avoiding oscillation. |
| 10 | ACL | 6:30-7:10 | Default-deny matrix: Student limited, Staff and Management broad. High-priority rules sit above steering so rerouting can never bypass the policy; verified on both paths. |
| 11 | QoS | 7:10-7:50 | linux-htb queues on both paths: Interactive 30 Mbps / priority 0, Periodic 5 Mbps / 1, Bulk 30 Mbps / 2. Total 66 Mbps reserved, unused bandwidth borrowable. |
| 12 | Experiment | 7:50-8:50 | Three scenarios in baseline and adaptive: light, bulk-compet, changing-demand. A reproducible harness starts a fresh Mininet + Ryu per run and snapshots OVS state; QoS on in both so only path steering differs. |
| 13 | Results HTTP | 8:50-9:50 | Show the table. Under bulk contention adaptive drops HTTP mean from 37.13 to 25.44 ms and p95 from 51.22 to 31.50 ms - the key win - by moving all flows to the fresh Path B where QoS queues protect interactive latency. Under changing demand p95 improves to 29.46 ms; 0 failures everywhere. |
| 14 | Results Periodic/Bulk | 9:50-10:40 | Periodic stays >= 7.6 Mbps and <= 0.16% loss in every run (inside SLA). Bulk keeps utilising remaining capacity (~87-96 Mbps). No ACL violation on either path. |
| 15 | Trade-offs | 10:40-11:20 | Adaptive gives better p95 and lower contended latency; cost is a small hand-over transient and a burst of bulk TCP retransmits; the ~1 s changing-demand HTTP outlier is a cold-start request at t=0, not the path switch. Fair: Interactive/Periodic protected at bulk expense - the intended priority. |
| 16 | Limitations | 11:20-11:55 | Mininet emulation means absolute latencies are environment-specific but relative behaviour is the finding; one run per configuration; HTTP response time is not pure one-way delay. |
| 17 | Demo | 11:55-13:10 | Live walkthrough: start controller + mininet; run light, bulk-compet and changing-demand; show the controller log switching A to B and back; show iperf3 throughput and UDP loss staying inside SLA; show ACL allow/deny. |
| 18 | Conclusion | 13:10-13:40 | Summarise: a working, reproducible application-aware traffic-management system; hybrid adaptive + QoS protects Interactive/Periodic and meets all SLAs; policy preserved. Thank-you and questions. |


## Speaker assignment (all members participate, ~13:30 total)

| Slides | Speaker | Time |
|---|---|---|
| 1-6 (Title, Agenda, Problem, Design, Topology, IP) | Member 1 (network / topology) | ~4 min |
| 7-11 (Architecture, Classification, Adaptive, ACL, QoS) | Member 2 (controller) | ~4 min |
| 12-16 (Experiment, Results, Trade-offs, Limitations) | Member 3 (traffic / experiments) | ~3 min |
| 17-18 (Demo, Conclusion) | All three (Member 1 runs demo, Member 2 explains, Member 3 narrates) | ~2.5 min |

Keep each speaker within their allocated window so the full video stays 12-15 minutes.

## Recording checklist
- Use the remote lab (mininet@100.68.254.36) or a local Mininet VM.
- 1080p screen recording; capture both the terminal and the controller log.
- Speak the narration above while clicking through the slides.
- Keep total length between 12:00 and 15:00 (trim filler if over).
- Export to MP4 and add to the final ZIP under presentation/video.

Note: the live demo commands mirror experiments/README.md and experiments/eval_issue15.py;
evidence is under experiments/evidence/issue15..issue16.