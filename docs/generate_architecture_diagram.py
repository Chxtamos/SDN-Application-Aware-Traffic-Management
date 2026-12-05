#!/usr/bin/env python3
"""Generate docs/architecture-diagram.png - 3-layer system architecture.
Issue #19 / #31 (20% rubric deliverable). Matplotlib only."""
import argparse
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch
from pathlib import Path

FIG = Path(__file__).resolve().parents[1] / "docs" / "architecture-diagram.png"
W, H = 18.0, 12.2
NAVY = "#1a1a5e"
GREEN = "#2e7d4f"
BLUE = "#3f63b8"
ORANGE = "#c97b2e"
PILL = dict(boxstyle="round,pad=0.16", facecolor="white", edgecolor="none", alpha=0.92)


def box(ax, x, y, w, h, fc, ec, title, text, fontsize=7.0):
    p = FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.04,rounding_size=0.08",
                       linewidth=1.3, edgecolor=ec, facecolor=fc, zorder=2)
    ax.add_patch(p)
    ax.text(x + w / 2, y + h - 0.24, title, ha="center", va="center",
            fontsize=fontsize + 1.0, fontweight="bold", color=NAVY, zorder=3)
    ax.text(x + w / 2, y + (h - 0.30) / 2, text, ha="center", va="center",
            fontsize=fontsize, color="#222222", linespacing=1.32, zorder=3)


def arrow(ax, x1, y1, x2, y2, color=NAVY, lw=1.7, ls="-", label=None,
          lx=None, ly=None, style="-|>", fontsize=6.8):
    a = FancyArrowPatch((x1, y1), (x2, y2), arrowstyle=style, mutation_scale=13,
                        linewidth=lw, color=color, linestyle=ls, zorder=4)
    ax.add_patch(a)
    if label:
        tx = (x1 + x2) / 2 if lx is None else lx
        ty = (y1 + y2) / 2 if ly is None else ly
        ax.text(tx, ty, label, ha="center", va="center", fontsize=fontsize,
                color=color, fontweight="bold", bbox=PILL, zorder=5)


def line_seg(ax, x1, y1, x2, y2, color=NAVY, lw=1.7, ls="-"):
    ax.plot([x1, x2], [y1, y2], color=color, linewidth=lw, linestyle=ls,
            solid_capstyle="round", zorder=4)


def build_diagram(out_path):
    fig, ax = plt.subplots(figsize=(W, H), dpi=170)
    ax.set_xlim(-1.35, W + 0.35)
    ax.set_ylim(-0.15, H + 0.15)
    ax.axis("off")

    # Main title
    ax.text(W / 2, H - 0.25, "Application-Aware Traffic Management - System Architecture",
            ha="center", va="center", fontsize=15.5, fontweight="bold", color=NAVY)
    ax.text(W / 2, H - 0.62, "CPE494 SDN Topic 1  |  Hybrid Architecture (Adaptive Path Switching + OVS HTB QoS)  |  OpenFlow 1.3",
            ha="center", va="center", fontsize=9.0, color="#444444")

    # ---- Layer backgrounds ----
    layers = [
        (8.95, 11.15, "#fdf3e7", "#e0a65b"),
        (4.95, 7.95, "#e8eefc", "#7b93d1"),
        (0.55, 4.00, "#e6f7e9", "#6fbd8b"),
    ]
    for y0, y1, fc, ec in layers:
        ax.add_patch(FancyBboxPatch((0.0, y0), W, y1 - y0,
                                    boxstyle="round,pad=0.02,rounding_size=0.08",
                                    linewidth=1.4, edgecolor=ec, facecolor=fc, alpha=0.5, zorder=0))

    # Layer 1 header
    ax.text(0.28, 10.88, "Application & Evaluation", fontsize=11, fontweight="bold", color="#333333")
    ax.text(0.28, 10.56, "traffic/workloads.py  |  experiments/harness.py + metrics.py  |  experiments/analyze_issue16.py",
            fontsize=7.3, color="#444444", fontstyle="italic")

    # Layer 2 header (compact so x=12.4 stays clear for CSV/JSON arrow)
    ax.text(0.28, 7.68, "Control Plane - Ryu 4.34 / OpenFlow 1.3", fontsize=11, fontweight="bold", color="#333333")
    ax.text(0.28, 7.36, "ARP Proxy | L4 Classifier + ACL (s1 pri 300) | 1 s Stats | Hysteresis (80/45%, 3 samples, 10 s)",
            fontsize=7.3, color="#444444", fontstyle="italic")

    # Layer 3 header (placed cleanly in left & middle gaps so vertical arrows at x=3.45, 4.25, 11.95 never cross text)
    ax.text(0.28, 3.74, "Data Plane", fontsize=11, fontweight="bold", color="#333333")
    ax.text(0.28, 3.44, "Mininet 2.3.1b4 / OVS 2.13.8", fontsize=7.3, color="#444444", fontstyle="italic")
    ax.text(8.25, 3.60, "s1-s4 diamond  |  Path A (s1-s2-s4) & Path B (s1-s3-s4)\n100 Mbps / 1 ms  |  linux-htb QoS Q0-Q3 on s1 & s4",
            ha="center", va="center", fontsize=7.1, color="#444444", fontstyle="italic", linespacing=1.35)

    # ---- Layer 1: Application & Evaluation ----
    box(ax, 1.10, 9.15, 3.90, 1.15, "#fbe2c2", ORANGE, "Workloads",
        "traffic/workloads.py\nHTTP (TCP 80/443), UDP (5000), iperf3 (TCP 5201)", 7.0)
    box(ax, 7.05, 9.15, 5.35, 1.15, "#fbe2c2", ORANGE, "Harness + Metrics + OVSDB QoS",
        "experiments/harness.py + metrics.py + qos_runtime.py\nobserved vs calculated -> summary.json", 7.0)
    box(ax, 13.90, 9.15, 3.55, 1.15, "#fbe2c2", ORANGE, "Analysis, Graphs & Report",
        "analyze_issue16.py -> PNG graphs\nreport/ + presentation/", 7.0)

    arrow(ax, 5.00, 9.72, 7.05, 9.72, color=ORANGE, style="<|-|>",
          label="orchestrate /\nworkload JSON", lx=6.02, ly=9.72, fontsize=6.4)
    arrow(ax, 12.40, 9.72, 13.90, 9.72, color=ORANGE,
          label="summary.json\n+ CSV", lx=13.15, ly=9.72, fontsize=6.4)

    # ---- Layer 2: Control Plane ----
    box(ax, 0.70, 5.20, 3.70, 1.30, "#dbe6ff", BLUE, "PacketIn / ARP Proxy / L3 Install",
        "ARP proxy .254 + edge MAC rewrite\nInstalls FlowMod (cookie 0x200) on s1-s4", 6.8)
    box(ax, 5.65, 5.20, 3.20, 1.30, "#dbe6ff", BLUE, "L4 Classifier + ACL",
        "Interactive / Periodic / Bulk\nDefault-deny ACL (s1 pri 300)", 6.8)
    box(ax, 9.60, 5.20, 3.20, 1.30, "#dbe6ff", BLUE, "Stats Collector (1 s)",
        "Polls PORT_STATS & FLOW_STATS\n-> sdn_stats.csv / sdn_flows.csv", 6.8)
    box(ax, 14.00, 5.20, 3.45, 1.30, "#dbe6ff", BLUE, "Hysteresis Decision",
        "util >= 80% / <= 45%\n3 samples, 10 s cooldown", 6.8)

    arrow(ax, 4.40, 6.12, 5.65, 6.12, color="crimson", lw=1.6, label="classify", lx=5.02, ly=6.16, fontsize=6.4)
    arrow(ax, 5.65, 5.58, 4.40, 5.58, color=NAVY, lw=1.6, label="allow / queue", lx=5.02, ly=5.54, fontsize=6.4)
    arrow(ax, 12.80, 5.85, 14.00, 5.85, color=GREEN, lw=1.6, label="util_pct", lx=13.40, ly=5.85, fontsize=6.4)

    # Closed-loop Hysteresis -> L3 Install feedback inside Control Plane corridor (y=6.92)
    line_seg(ax, 15.72, 6.50, 15.72, 6.92, color=NAVY, lw=1.8)
    line_seg(ax, 15.72, 6.92, 2.55, 6.92, color=NAVY, lw=1.8)
    arrow(ax, 2.55, 6.92, 2.55, 6.50, color=NAVY, lw=1.8)
    ax.text(6.60, 6.92, "switch A <-> B / re-install FlowMod (all active flows)",
            ha="center", va="center", fontsize=6.7, color=NAVY, fontweight="bold", bbox=PILL, zorder=5)

    # ---- Layer 3: Data Plane (Parallel Diamond) ----
    box(ax, 0.35, 1.35, 2.00, 1.10, "#ffffff", GREEN, "Sources",
        "student1 / staff1 / mgmt1\n10.0.10 / 20 / 30.0/24", 6.5)
    box(ax, 3.05, 1.25, 2.55, 1.30, "#cfe8d8", GREEN, "s1 (ingress)",
        "Edge ACL pri 300\nARP proxy + QoS Q0-Q3", 6.9)
    box(ax, 8.15, 2.25, 2.15, 0.82, "#e4efe9", GREEN, "s2 (transit)",
        "Path A hop (100 Mbps)", 6.8)
    box(ax, 8.15, 0.72, 2.15, 0.82, "#e4efe9", GREEN, "s3 (transit)",
        "Path B hop (100 Mbps)", 6.8)
    box(ax, 12.80, 1.25, 2.30, 1.30, "#cfe8d8", GREEN, "s4 (egress)",
        "Return rewrite\nQoS Q0-Q3 (ports 4,5)", 6.9)
    box(ax, 15.80, 1.35, 1.85, 1.10, "#ffffff", GREEN, "Services",
        "web1 / file1 / iot1\n10.0.40.0/24", 6.5)

    arrow(ax, 2.35, 1.90, 3.05, 1.90, color=GREEN)
    arrow(ax, 5.60, 2.15, 8.15, 2.66, color=GREEN, label="Path A (100 Mbps)", lx=6.88, ly=2.44, fontsize=6.5)
    arrow(ax, 10.30, 2.66, 12.80, 2.15, color=GREEN, label="Path A", lx=11.55, ly=2.44, fontsize=6.5)
    arrow(ax, 5.60, 1.65, 8.15, 1.13, color=GREEN, label="Path B (100 Mbps)", lx=6.88, ly=1.35, fontsize=6.5)
    arrow(ax, 10.30, 1.13, 12.80, 1.65, color=GREEN, label="Path B", lx=11.55, ly=1.35, fontsize=6.5)
    arrow(ax, 15.10, 1.90, 15.80, 1.90, color=GREEN)

    # ---- Inter-layer arrows ----
    # Workloads -> Sources cleanly around the left edge
    line_seg(ax, 1.10, 9.72, -0.58, 9.72, color="#666666", lw=1.5, ls="--")
    line_seg(ax, -0.58, 9.72, -0.58, 1.90, color="#666666", lw=1.5, ls="--")
    arrow(ax, -0.58, 1.90, 0.35, 1.90, color="#666666", lw=1.5, ls="--")
    ax.text(-0.58, 5.80, "drives traffic\n(HTTP / UDP /\niperf3)", ha="center", va="center",
            fontsize=6.6, color="#555555", fontweight="bold", bbox=PILL, zorder=5)

    # PacketIn (UP) & FlowMod (DOWN) between s1 and Control Plane
    arrow(ax, 3.45, 2.55, 3.45, 5.20, color="crimson", lw=1.9,
          label="PacketIn\n(OpenFlow 1.3)", lx=3.38, ly=4.52, fontsize=6.5)
    arrow(ax, 4.25, 5.20, 4.25, 2.55, color=NAVY, lw=1.9,
          label="FlowMod\n(s1-s4)", lx=4.42, ly=4.44, fontsize=6.5)

    # OVS Stats Bus (s1, s2, s4 -> y=3.18 -> Stats Collector at x=11.95)
    line_seg(ax, 5.30, 2.55, 5.30, 3.18, color=GREEN, lw=1.4)
    line_seg(ax, 9.22, 3.07, 9.22, 3.18, color=GREEN, lw=1.4)
    line_seg(ax, 13.95, 2.55, 13.95, 3.18, color=GREEN, lw=1.4)
    line_seg(ax, 5.30, 3.18, 13.95, 3.18, color=GREEN, lw=1.4)
    arrow(ax, 11.95, 3.18, 11.95, 5.20, color=GREEN, lw=1.9,
          label="PORT / FLOW_STATS\n(OpenFlow 1.3, 1 s)", lx=11.95, ly=4.48, fontsize=6.5)

    # Stats Collector -> Harness + Metrics (x=11.45, clear of Control Plane header/subtitle)
    arrow(ax, 11.45, 6.50, 11.45, 9.15, color="#666666", lw=1.5, ls="--",
          label="sdn_stats.csv /\nsdn_flows.csv", lx=11.45, ly=8.45, fontsize=6.5)

    # Tools footer
    ax.text(W / 2, 0.16,
            "Tools:  Ryu 4.34 + eventlet 0.30.2  |  Mininet 2.3.1b4 + OVS 2.13.8  |  iperf3 3.7  |  Python 3.8  |  OpenFlow 1.3  |  Links: 100 Mbps / 1 ms",
            ha="center", va="center", fontsize=8.0, color="#333333")

    out_path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_path, dpi=170, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    print("wrote", out_path)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", type=Path, default=FIG)
    build_diagram(ap.parse_args().out)
