#!/usr/bin/env python3
"""Generate docs/architecture-diagram.png - 3-layer system architecture.
Issue #19 (20% rubric deliverable). Plain matplotlib."""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch
from pathlib import Path

FIG = Path(__file__).resolve().parents[1] / "docs" / "architecture-diagram.png"
W, H = 18.0, 11.0
NAVY = "#1a3a6b"; GREEN = "#2e7d4f"

def box(ax, x, y, w, h, fc, ec, title, text, fs=7.5, tc="#1a1a5e"):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.04,rounding_size=0.08",
                               linewidth=1.2, edgecolor=ec, facecolor=fc, zorder=2))
    ax.text(x + w/2, y + h - 0.18, title, ha="center", va="center", fontsize=fs+0.5,
           fontweight="bold", color=tc, zorder=3)
    ax.text(x + w/2, y + h/2 - 0.18, text, ha="center", va="center", fontsize=fs, color="#222", zorder=3)

def arrow(ax, x1, y1, x2, y2, color=NAVY, lw=1.7, ls="-", label=None, lx=0.08, ly=0.1, fs=7):
    ax.add_patch(FancyArrowPatch((x1, y1), (x2, y2), arrowstyle="-|>", mutation_scale=14,
                               linewidth=lw, color=color, linestyle=ls, zorder=1))
    if label:
        ax.text((x1+x2)/2 + lx, (y1+y2)/2 + ly, label, fontsize=fs, color=color, zorder=4, ha="center",
                bbox=dict(boxstyle="round,pad=0.15", fc="white", ec="none", alpha=0.85))

fig, ax = plt.subplots(figsize=(W, H), dpi=170)
ax.set_xlim(-0.3, W + 0.3); ax.set_ylim(-0.4, H + 0.1); ax.axis("off")

# main title
ax.text(W/2, H - 0.25, "Application-Aware Traffic Management - System Architecture",
        ha="center", fontsize=15, fontweight="bold", color="#1a1a5e")
ax.text(W/2, H - 0.62, "CPE494 SDN Topic 1  |  OpenFlow 1.3", ha="center", fontsize=9, color="#555")

# ---- layers ----
layers = [
   ("Application & Evaluation", 7.5, 9.7, "#fdf3e7", "#e0a65b", "traffic/workloads.py  |  experiments/harness.py + metrics.py  |  analyze_issue16.py"),
   ("Control Plane - Ryu 4.34 / OpenFlow 1.3", 4.2, 6.6, "#e8eefc", "#7b93d1", "ARP Proxy | L4 Classifier + ACL (s1 pri 300) | 1 s Stats Collector | Hysteresis (80/45%, 3 samples, 10 s) | L3 Flow Install"),
   ("Data Plane - Mininet 2.3.1b4 / OVS 2.13.8", 0.5, 3.7, "#e6f7e9", "#6fbd8b", "s1-s4 diamond | Path A (s1-s2-s4) & Path B (s1-s3-s4) | 100 Mbps / 1 ms | 10.0.10/20/30/40.0/24 | linux-htb QoS Q0-Q3 on s1 & s4"),
]
for label, y0, y1, fc, ec, sub in layers:
    ax.add_patch(FancyBboxPatch((0.0, y0), W, y1 - y0, boxstyle="round,pad=0.02,rounding_size=0.04",
                              linewidth=1.3, edgecolor=ec, facecolor=fc, alpha=0.5, zorder=0))
    ax.text(0.25, y1 - 0.25, label, fontsize=10.5, fontweight="bold", color="#333", zorder=1)
    ax.text(0.25, y1 - 0.55, sub, fontsize=7, color="#444", fontstyle="italic", zorder=1)

# ---- Data Plane: parallel diamond ----
# hosts on s1
box(ax, 0.4, 1.05, 1.6, 1.1, "#ffffff", GREEN, "Sources", "student1/staff1/mgmt1\n10.0.10/20/30.0/24", 6.5)
box(ax, 2.6, 1.05, 1.9, 1.25, "#cfe8d8", GREEN, "s1 (ingress)", "edge ACL pri 300\nARP proxy + QoS Q0-Q3", 7)
box(ax, 7.1, 2.5, 1.7, 0.8, "#e4efe9", GREEN, "s2 (transit)", "Path A hop", 7)
box(ax, 7.1, 0.5, 1.7, 0.8, "#e4efe9", GREEN, "s3 (transit)", "Path B hop", 7)
box(ax, 13.3, 1.05, 1.9, 1.25, "#cfe8d8", GREEN, "s4 (egress)", "QoS Q0-Q3", 7)
box(ax, 15.8, 1.05, 1.5, 1.1, "#ffffff", GREEN, "Services", "web1/file1/iot1\n10.0.40.0/24", 6.5)
# hosts -> s1; s1 -> Path A/B; s4 -> services
arrow(ax, 2.0, 1.6, 2.6, 1.6, color=GREEN)
arrow(ax, 4.5, 1.8, 7.1, 2.6, color=GREEN, label="Path A (100 Mbps)")
arrow(ax, 8.8, 2.6, 13.3, 1.7, color=GREEN, label="Path A")
arrow(ax, 4.5, 1.4, 7.1, 0.9, color=GREEN, label="Path B (100 Mbps)")
arrow(ax, 8.8, 0.9, 13.3, 1.5, color=GREEN, label="Path B")
arrow(ax, 15.2, 1.6, 15.8, 1.6, color=GREEN)

# ---- Control Plane ----
box(ax, 0.6, 4.6, 3.4, 1.3, "#dbe6ff", "#3f63b8", "PacketIn / ARP Proxy / L3 Flow Install", "ARP proxy .254\nedge MAC rewrite\ninstalls FlowMod on s1-s4", 6.8)
box(ax, 4.9, 4.6, 3.3, 1.3, "#dbe6ff", "#3f63b8", "L4 Classifier + ACL", "Interactive/Periodic/Bulk\nACL allow/deny (s1 pri 300)", 6.8)
box(ax, 9.1, 4.6, 3.3, 1.3, "#dbe6ff", "#3f63b8", "Stats Collector (1 s)", "PORT/FLOW_STATS\n-> sdn_stats.csv / sdn_flows.csv", 6.8)
box(ax, 13.3, 4.6, 3.4, 1.3, "#dbe6ff", "#3f63b8", "Hysteresis Decision", "util>=80% / <=45%\n3 samples, 10 s cooldown", 6.8)

# ---- Application Layer ----
box(ax, 0.6, 8.0, 4.2, 1.2, "#fbe2c2", "#c97b2e", "Workloads", "traffic/workloads.py\nHTTP(80/443), UDP(5000), iperf3(5201)", 6.8)
box(ax, 6.9, 8.0, 4.2, 1.2, "#fbe2c2", "#c97b2e", "Harness + Metrics", "experiments/harness.py + metrics.py\n-> summary.json", 6.8)
box(ax, 13.2, 8.0, 3.4, 1.2, "#fbe2c2", "#c97b2e", "Analysis & Docs", "analyze_issue16.py -> graphs\nreport/ + presentation/", 6.8)

# ---- Flow arrows with protocol/artifact labels ----
# Policy: hosts -> s1 -> PacketIn (up) -> Classify -> L3 Install -> FlowMod (down to s1-s4)
arrow(ax, 3.1, 2.3, 3.1, 4.6, color="crimson", lw=2.0, label="PacketIn (OpenFlow 1.3)", ly=0.0)
arrow(ax, 4.0, 5.2, 4.9, 5.2, color="crimson")
arrow(ax, 3.9, 4.6, 3.9, 2.6, color="navy", lw=2.0, label="FlowMod")
# Monitoring: OVS up -> Stats -> Hysteresis -> L3 Install
arrow(ax, 12.0, 3.7, 12.0, 4.6, color="seagreen", lw=1.9, label="PORT/FLOW_STATS (OpenFlow)", ly=0.0)
arrow(ax, 12.4, 5.2, 13.3, 5.2, color="seagreen")
# Hysteresis -> L3 Flow Install feedback (route above control plane)
arrow(ax, 14.2, 6.6, 2.4, 6.6, color="navy", lw=1.6, label="switch A<->B / re-install FlowMod")
arrow(ax, 2.4, 6.6, 2.4, 5.9, color="navy", lw=1.6)
# Evaluation: harness <-> workloads; stats -> harness -> analysis
arrow(ax, 1.1, 7.0, 1.1, 2.4, color="#888", lw=1.4, ls="--", label="drives traffic (socket)")
arrow(ax, 4.8, 8.5, 6.9, 8.5, color="#c97b2e", label="summaries"); arrow(ax, 11.1, 8.5, 13.2, 8.5, color="#c97b2e", label="plots")
arrow(ax, 9.1, 5.9, 9.1, 7.9, color="#888", lw=1.3, ls="--", label="CSV/JSON")

# ---- tools footer (clean, below data plane) ----
ax.text(W/2, 0.08, "Tools:  Ryu 4.34 + eventlet 0.30.2  |  Mininet 2.3.1b4 + OVS 2.13.8  |  iperf3 3.7  |  Python 3.8  |  OpenFlow 1.3  |  links 100 Mbps / 1 ms",
        ha="center", fontsize=7.6, color="#333")

fig.savefig(FIG, dpi=170, bbox_inches="tight", facecolor="white")
plt.close(fig)
print("wrote", FIG)