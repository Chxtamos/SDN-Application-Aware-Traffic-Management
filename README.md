# SDN-Application-Aware-Traffic-Management

**CPE 494 Software-Defined Networking — Final Project (Topic #1: Application-Aware Traffic Management on OpenFlow 1.3)**

- **Group Name:** `Application-Aware Traffic Management`
- **Video Presentation (YouTube):** [Watch on YouTube](https://youtu.be/xyIfdLyGMZw) (`https://youtu.be/xyIfdLyGMZw`)
- **Final Report (PDF):** [`report/CPE494_SDN_Final_Report.pdf`](report/CPE494_SDN_Final_Report.pdf)
- **Presentation Slides (PDF):** [`presentation/CPE494_SDN_Slides.pdf`](presentation/CPE494_SDN_Slides.pdf)
- **Architecture Diagram:** [`docs/architecture-diagram.png`](docs/architecture-diagram.png)
- **Topology Diagram:** [`docs/topology-diagram.png`](docs/topology-diagram.png)

## Team Roster

| Role | Name | GitHub |
|---|---|---|
| Member 1 (topology / OVS / QoS) | Chartanat Upthaipiboon | https://github.com/Chxtamos |
| Member 2 (Ryu controller / adaptive) | Sirikorn Khunnimit | https://github.com/chaproi |
| Member 3 (traffic / experiments / results) | Tanboon Teawsawat | https://github.com/Tanaboonnnnn |

## Key Highlights
- **Hybrid Control (Adaptive Routing + OVS `linux-htb` QoS):** Single OpenFlow 1.3 Ryu controller steers active flows between two equal-capacity 100 Mbps diamond paths (`s1-s2-s4` and `s1-s3-s4`) using hysteresis (`>= 80%` / `<= 45%`, 3 samples, `10 s` cooldown) while protecting Interactive (`Q1`, Prio 0) and Periodic (`Q2`, Prio 1) over Bulk (`Q3`, Prio 2).
- **Policy Preservation:** Default-deny L4 ACL at ingress `s1` (`priority=300`) stays isolated from L3 steering (`cookie=0x200`) and return traffic (`is_return`).
- **Results (`eval_issue15.py`):** Interactive HTTP mean drops **31%** (`37.13 -> 25.44 ms`) and p95 drops **39%** (`51.22 -> 31.50 ms`) under bulk contention; Periodic UDP holds `7.62–7.64 Mbps` with `<= 0.16%` loss; Bulk utilizes `~87–88 Mbps` spare capacity with zero ping-pong and zero ACL violations.

See [`experiments/README.md`](experiments/README.md) for live reproduction steps and [`tests/`](tests/) (`89/89` unit tests).
