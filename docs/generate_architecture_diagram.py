#!/usr/bin/env python3
"""Generate docs/architecture-diagram.png - 3-layer system architecture.
Issue #19 (20% rubric deliverable). Matplotlib only."""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch
from pathlib import Path

FIG = Path(__file__).resolve().parents[1] / "docs" / "architecture-diagram.png"
W, H = 15.0, 9.5

def box(ax, x, y, w, h, fc, ec, title, text, fontsize=7):
    p = FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.04,rounding_size=0.08",
                       linewidth=1.2, edgecolor=ec, facecolor=fc, zorder=2)
    ax.add_patch(p)
    ax.text(x + w/2, y + h - 0.24, title, ha="center", va="center", fontsize=fontsize+1,
           fontweight="bold", color="#1a1a5e", zorder=3)
    ax.text(x + w/2, y + h/2 - 0.18, text, ha="center", va="center", fontsize=fontsize,
           color="#222222", zorder=3)

def arrow(ax, x1, y1, x2, y2, color="navy", lw=1.6, ls="-", label=None):
    a = FancyArrowPatch((x1, y1), (x2, y2), arrowstyle="-|>", mutation_scale=13,
                       linewidth=lw, color=color, linestyle=ls, zorder=1)
    ax.add_patch(a)
    if label:
        ax.text((x1+x2)/2 + 0.05, (y1+y2)/2 + 0.1, label, fontsize=6.6, color=color, zorder=4)

fig, ax = plt.subplots(figsize=(W, H), dpi=170)
ax.set_xlim(-0.5, W); ax.set_ylim(-0.5, H); ax.axis("off")

layers = [
    ("Application & Evaluation", 6.3, 9.1, "#fdf3e7", "#e0a65b", "traffic/workloads.py | experiments/harness.py | experiments/metrics.py | analyze_issue16.py"),
    ("Control Plane - Ryu 4.34 / OpenFlow 1.3", 2.3, 5.9, "#e8eefc", "#7b93d1", "ARP proxy | L4 Classifier | ACL (s1 pri 300) | 1 s Stats Collector | Hysteresis (80/45%, 3 samples, 10 s) | L3 Flow Install"),
    ("Data Plane - Mininet 2.3.1b4 / OVS 2.13.8", -0.3, 2.2, "#e6f7e9", "#6fbd8b", "s1-s4 diamond | Path A s1-s2-s4 / Path B s1-s3-s4 | 100 Mbps / 1 ms | subnets 10.0.10/20/30/40.0/24 | linux-htb QoS Q0-Q3"),
]
for label, y0, y1, fc, ec, sub in layers:
    ax.add_patch(FancyBboxPatch((-0.3, y0), W + 0.6, y1 - y0, boxstyle="round,pad=0.02",
                              linewidth=1.4, edgecolor=ec, facecolor=fc, alpha=0.5, zorder=0))
    ax.text(0.15, y1 - 0.22, label, fontsize=11, fontweight="bold", color="#333333", zorder=1)
    ax.text(0.15, y1 - 0.5, sub, fontsize=7.2, color="#444444", fontstyle="italic", zorder=1)

box(ax, 2.2, -0.1, 2.2, 1.9, "#cfe8d8", "#3f8f5f", "s1 (ingress)", "student1/staff1/mgmt1\n10.0.10/20/30.0/24\nACL deny/allow (pri 300)")
box(ax, 5.9, -0.1, 1.6, 1.9, "#e4efe9", "#3f8f5f", "s2 transit", "Path A\n100 Mbps / 1 ms")
box(ax, 8.1, -0.1, 1.6, 1.9, "#e4efe9", "#3f8f5f", "s3 transit", "Path B\n100 Mbps / 1 ms")
box(ax, 10.9, -0.1, 2.2, 1.9, "#cfe8d8", "#3f8f5f", "s4 (egress)", "web1 / file1 / iot1\n10.0.40.0/24\nlinux-htb QoS Q0-Q3")
arrow(ax, 4.4, 0.8, 5.9, 0.8, color="#2e7d4f"); arrow(ax, 7.5, 0.8, 8.1, 0.8, color="#2e7d4f"); arrow(ax, 9.7, 0.8, 10.9, 0.8, color="#2e7d4f")

box(ax, 2.2, 2.7, 2.5, 1.15, "#dbe6ff", "#3f63b8", "PacketIn / L3 Install", "ARP proxy\nedge MAC rewrite\nFlowMod install")
box(ax, 5.3, 2.7, 2.5, 1.15, "#dbe6ff", "#3f63b8", "Classify + ACL", "Interactive/Periodic/Bulk\nACL allow/deny (s1 pri 300)")
box(ax, 8.4, 2.7, 2.5, 1.15, "#dbe6ff", "#3f63b8", "Stats Collector (1 s)", "PORT/FLOW_STATS\n-> sdn_stats.csv / sdn_flows.csv")
box(ax, 11.5, 2.7, 2.4, 1.15, "#dbe6ff", "#3f63b8", "Hysteresis Decision", "util>=80% / <=45%\n3 samples, 10 s cooldown")

box(ax, 1.6, 6.6, 3.0, 1.5, "#fbe2c2", "#c97b2e", "Workloads", "traffic/workloads.py\nHTTP(TCP80/443), UDP, iperf3(TCP5201)")
box(ax, 5.4, 6.6, 3.1, 1.5, "#fbe2c2", "#c97b2e", "Harness + Metrics", "experiments/harness.py\nmetrics.py -> summary.json")
box(ax, 9.3, 6.6, 3.5, 1.5, "#fbe2c2", "#c97b2e", "Analysis & Docs", "analyze_issue16.py (graphs)\nreport/ + presentation/")

arrow(ax, 3.4, 6.6, 3.4, 3.9, color="crimson", lw=1.8); arrow(ax, 3.4, 3.9, 4.7, 3.9, color="crimson"); arrow(ax, 4.7, 3.9, 5.3, 3.9, color="crimson")
arrow(ax, 3.4, 2.7, 3.4, 1.8, color="navy", lw=1.9)
arrow(ax, 9.6, 1.8, 9.6, 2.7, color="seagreen", lw=1.8)
arrow(ax, 12.7, 3.9, 12.7, 2.7, color="navy", lw=1.6)

ax.annotate("Policy: PacketIn -> Classify -> ACL -> Route/Queue -> FlowMod", xy=(4.0, 6.35),
            fontsize=7.4, color="crimson", ha="left")
ax.annotate("Monitoring: PORT_STATS/FLOW_STATS -> raw counters -> util_pct -> Hysteresis -> FlowMod",
            xy=(8.6, 5.95), fontsize=7.4, color="seagreen", ha="left")

ax.text(0.6, 2.0, "Tools:  Ryu 4.34 (OpenFlow 1.3) + eventlet 0.30.2  |  Mininet 2.3.1b4 + OVS 2.13.8  |  iperf3 3.7  |  Python 3.8",
        fontsize=7.4, color="#333333", va="top")

fig.tight_layout()
FIG.parent.mkdir(parents=True, exist_ok=True)
fig.savefig(FIG, dpi=170, bbox_inches="tight", facecolor="white")
plt.close(fig)
print("wrote", FIG)