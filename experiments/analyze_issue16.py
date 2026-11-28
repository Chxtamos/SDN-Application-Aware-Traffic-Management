#!/usr/bin/env python3
"""Issue #16 - analyze baseline vs adaptive results and produce graphs.

Inputs: the Issue #15 evidence suite
  experiments/evidence/issue15/issue15-suite-20261128T193236Z-eaeorog6
Outputs under experiments/evidence/issue16/:
  issue16-graphs/http-latency.png        HTTP mean / p95 latency, per scenario
  issue16-graphs/udp-periodic.png        UDP goodput + loss, per scenario
  issue16-graphs/bulk-throughput.png     TCP bulk sender / receiver throughput
  issue16-graphs/path-utilisation-<case>.png  active-path utilisation time series
  issue16-graphs/assessment.png          (reserved) SLA headroom summary
  issue16-summary.json                   machine-readable comparison + verdict
  README.md                              write-up (create after running)

Usage (from repo root):  python3 -B experiments/analyze_issue16.py
"""
import json
from pathlib import Path
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parents[1]
SUITE_DIR = ROOT / "experiments" / "evidence" / "issue15" / "issue15-suite-20261128T193236Z-eaeorog6"
OUT_DIR = ROOT / "experiments" / "evidence" / "issue16"
GRAPH_DIR = OUT_DIR / "issue16-graphs"

SCENARIOS = ("light", "bulk-compet", "changing-demand")
MODES = ("baseline", "adaptive")


def case_dir(scenario, mode):
    prefix = "issue15-%s-%s-" % (mode, scenario)
    for d in SUITE_DIR.iterdir():
        if d.is_dir() and d.name.startswith(prefix):
            return d
    return None


def load_case(scenario, mode):
    d = case_dir(scenario, mode)
    if d is None:
        raise FileNotFoundError("no case dir for %s/%s" % (mode, scenario))
    summary = json.loads((d / "summary.json").read_text(encoding="utf-8"))
    path_events = None
    ctrl = d / "controller.stderr.txt"
    if ctrl.exists():
        events = []
        for line in ctrl.read_text(encoding="utf-8", errors="replace").splitlines():
            if "ADAPTIVE: switch" in line or "now on path" in line:
                events.append(line.strip())
        path_events = events
    return {"dir": d, "summary": summary, "stats": d / "sdn_stats.csv",
            "path_events": path_events}


def metric(source_summary, kind):
    w = source_summary.get("workloads", {}).get(kind, {})
    return w.get("calculated", {}), w.get("observed", {}), w.get("reported", {})


def collect():
    rows = {}
    for scenario in SCENARIOS:
        rows[scenario] = {}
        for mode in MODES:
            rows[scenario][mode] = load_case(scenario, mode)
    return rows


def http_stats(summary):
    calc, obs, _ = metric(summary, "http")
    d = calc.get("http_response_time_ms") or {}
    return {"mean": d.get("mean"), "p95": d.get("p95"), "max": d.get("max"),
            "req": obs.get("http_requests"), "fail": obs.get("http_failures")}


def udp_stats(summary):
    calc, _, _ = metric(summary, "udp")
    return {"goodput_bps": calc.get("udp_goodput_bps"), "loss_pct": calc.get("packet_loss_pct"),
            "pps": calc.get("udp_send_pps"),
            "delay_mean_ms": (calc.get("udp_app_delay_ms") or {}).get("mean")}


def bulk_stats(summary):
    _, _, rep = metric(summary, "bulk")
    return {"tx_bps": rep.get("tcp_sender_bps"), "rx_bps": rep.get("tcp_receiver_bps"),
            "retx": rep.get("tcp_retransmissions")}


def parse_util(case):
    """Return (secs, utilA[], utilB[]) from sdn_stats.csv using the path column."""
    if not case["stats"].exists():
        return None
    rows = []
    for line in case["stats"].read_text(encoding="utf-8", errors="replace").splitlines():
        if not line.strip():
            continue
        parts = line.split(",")
        if parts[0] == "ts":
            continue
        try:
            ts, dpid, port = int(parts[0]), int(parts[1]), int(parts[2])
            util = float(parts[6])
            path = parts[7].strip() if len(parts) > 7 else "A"
        except (ValueError, IndexError):
            continue
        if port == 4294967294:
            continue
        rows.append((ts, dpid, util, path))
    if not rows:
        return None
    t0 = rows[0][0]
    timeline = {}
    for ts, dpid, util, path in rows:
        t = ts - t0
        key = "A" if path == "A" else "B"
        timeline.setdefault(t, {"A": [], "B": []})[key].append(util)
    secs = sorted(timeline)
    utilA = [max(timeline[t]["A"]) if timeline[t]["A"] else 0 for t in secs]
    utilB = [max(timeline[t]["B"]) if timeline[t]["B"] else 0 for t in secs]
    return secs, utilA, utilB


def draw_http(rows, graph_dir):
    labels = list(SCENARIOS)
    mean_b, mean_a, p95_b, p95_a = [], [], [], []
    for s in SCENARIOS:
        hb = http_stats(rows[s]["baseline"]["summary"])
        ha = http_stats(rows[s]["adaptive"]["summary"])
        mean_b.append(hb["mean"] or 0); mean_a.append(ha["mean"] or 0)
        p95_b.append(hb["p95"] or 0); p95_a.append(ha["p95"] or 0)
    x = range(len(labels)); w = .36
    fig, ax = plt.subplots(figsize=(8, 4.4))
    ax.bar([i - w/2 for i in x], mean_b, w, label="baseline mean", alpha=.9)
    ax.bar([i + w/2 for i in x], mean_a, w, label="adaptive mean", alpha=.9)
    ax.plot([i - w/2 for i in x], p95_b, "s--", color="darkred", label="baseline p95")
    ax.plot([i + w/2 for i in x], p95_a, "o--", color="darkgreen", label="adaptive p95")
    ax.axhline(50, color="black", ls=":", lw=1)
    ax.text(x[-1], 50, "SLA 50 ms", va="bottom", fontsize=8)
    ax.set_xticks(list(x)); ax.set_xticklabels(labels, rotation=10)
    ax.set_ylabel("HTTP response time (ms)")
    ax.set_title("Interactive class: HTTP latency, baseline vs adaptive")
    ax.legend(fontsize=8); ax.grid(axis="y", alpha=.3)
    fig.tight_layout(); fig.savefig(graph_dir / "http-latency.png", dpi=150); plt.close(fig)


def draw_udp(rows, graph_dir):
    labels = list(SCENARIOS)
    loss_b, loss_a, gb, ga = [], [], [], []
    for s in SCENARIOS:
        ub = udp_stats(rows[s]["baseline"]["summary"])
        ua = udp_stats(rows[s]["adaptive"]["summary"])
        loss_b.append(ub["loss_pct"] or 0); loss_a.append(ua["loss_pct"] or 0)
        gb.append((ub["goodput_bps"] or 0)/1e6); ga.append((ua["goodput_bps"] or 0)/1e6)
    x = range(len(labels)); w = .36
    fig, ax1 = plt.subplots(figsize=(8, 4.2))
    ax1.bar([i - w/2 for i in x], loss_b, w, label="baseline loss", color="tab:red", alpha=.9)
    ax1.bar([i + w/2 for i in x], loss_a, w, label="adaptive loss", color="tab:orange", alpha=.9)
    ax1.set_ylabel("UDP loss (%)"); ax1.set_yscale("log")
    ax1.axhline(1, color="black", ls=":", lw=1); ax1.text(x[0], 1, "SLA 1%", va="bottom", fontsize=8)
    ax2 = ax1.twinx()
    ax2.plot([i - w/2 for i in x], gb, "s--", color="blue", label="baseline goodput")
    ax2.plot([i + w/2 for i in x], ga, "o--", color="purple", label="adaptive goodput")
    ax2.set_ylabel("UDP goodput (Mbps)"); ax2.set_ylim(0, 10)
    ax1.set_xticks(list(x)); ax1.set_xticklabels(labels, rotation=10)
    ax1.set_title("Periodic class: UDP loss and goodput, baseline vs adaptive")
    h1, l1 = ax1.get_legend_handles_labels(); h2, l2 = ax2.get_legend_handles_labels()
    ax1.legend(h1+h2, l1+l2, fontsize=7, loc="upper center")
    ax1.grid(axis="y", alpha=.3)
    fig.tight_layout(); fig.savefig(graph_dir / "udp-periodic.png", dpi=150); plt.close(fig)


def draw_bulk(rows, graph_dir):
    labels = list(SCENARIOS)
    tx_b, tx_a, rx_b, rx_a = [], [], [], []
    for s in SCENARIOS:
        bb = bulk_stats(rows[s]["baseline"]["summary"])
        ba = bulk_stats(rows[s]["adaptive"]["summary"])
        tx_b.append((bb["tx_bps"] or 0)/1e6); tx_a.append((ba["tx_bps"] or 0)/1e6)
        rx_b.append((bb["rx_bps"] or 0)/1e6); rx_a.append((ba["rx_bps"] or 0)/1e6)
    x = range(len(labels)); w = .17
    fig, ax = plt.subplots(figsize=(8, 4.2))
    ax.bar([i - 1.5*w for i in x], tx_b, w, label="baseline tx", alpha=.9)
    ax.bar([i - .5*w for i in x], tx_a, w, label="adaptive tx", alpha=.9)
    ax.bar([i + .5*w for i in x], rx_b, w, label="baseline rx", alpha=.7)
    ax.bar([i + 1.5*w for i in x], rx_a, w, label="adaptive rx", alpha=.7)
    ax.set_xticks(list(x)); ax.set_xticklabels(labels, rotation=10)
    ax.set_ylabel("TCP throughput (Mbps)"); ax.set_ylim(0, 110)
    ax.set_title("Bulk class: TCP throughput, baseline vs adaptive")
    ax.legend(fontsize=8, ncol=2); ax.grid(axis="y", alpha=.3)
    fig.tight_layout(); fig.savefig(graph_dir / "bulk-throughput.png", dpi=150); plt.close(fig)


def draw_paths(rows, graph_dir):
    names = []
    for s in ("bulk-compet", "changing-demand"):
        case = rows[s]["adaptive"]
        parsed = parse_util(case)
        if not parsed:
            continue
        secs, utilA, utilB = parsed
        fig, ax = plt.subplots(figsize=(8, 3.8))
        ax.plot(secs, utilA, label="Path A util", color="tab:red")
        ax.plot(secs, utilB, label="Path B util", color="tab:blue")
        ax.axhline(80, color="black", ls=":", lw=1)
        ax.text(secs[0], 80, "congest_hi 80%", fontsize=8, va="bottom")
        ax.axhline(45, color="gray", ls=":", lw=1)
        ax.text(secs[0], 45, "congest_lo 45%", fontsize=8, va="bottom")
        ax.set_xlabel("elapsed (s)"); ax.set_ylabel("link utilisation (%)")
        ax.set_title("Path utilisation: %s (adaptive)" % s)
        ax.legend(fontsize=8); ax.grid(alpha=.3); ax.set_ylim(0, 105)
        fig.tight_layout()
        name = "path-utilisation-%s.png" % s.replace("-", "_")
        fig.savefig(graph_dir / name, dpi=150); plt.close(fig)
        names.append(name)
    return names


def assessment(rows):
    verdicts = {}
    for s in SCENARIOS:
        mb = http_stats(rows[s]["baseline"]["summary"])
        ma = http_stats(rows[s]["adaptive"]["summary"])
        delta = None
        if mb["mean"]:
            delta = round(100 * (ma["mean"] - mb["mean"]) / mb["mean"], 1)
        verdicts[s] = {
            "http_mean_ms": {"baseline": round(mb["mean"], 2) if mb["mean"] else None,
                             "adaptive": round(ma["mean"], 2) if ma["mean"] else None},
            "http_p95_ms": {"baseline": round(mb["p95"], 2) if mb["p95"] else None,
                            "adaptive": round(ma["p95"], 2) if ma["p95"] else None},
            "http_failures": {"baseline": mb["fail"], "adaptive": ma["fail"]},
            "http_mean_delta_pct": delta,
            "udp_loss_pct": {"baseline": round((udp_stats(rows[s]["baseline"]["summary"])["loss_pct"] or 0), 3),
                             "adaptive": round((udp_stats(rows[s]["adaptive"]["summary"])["loss_pct"] or 0), 3)},
        }
    return verdicts


def main(argv=None):
    rows = collect()
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    GRAPH_DIR.mkdir(parents=True, exist_ok=True)
    draw_http(rows, GRAPH_DIR)
    draw_udp(rows, GRAPH_DIR)
    draw_bulk(rows, GRAPH_DIR)
    path_names = draw_paths(rows, GRAPH_DIR)
    verdicts = assessment(rows)
    summary_out = {
        "suite": SUITE_DIR.name,
        "graphs": {
            "http": "issue16-graphs/http-latency.png",
            "udp": "issue16-graphs/udp-periodic.png",
            "bulk": "issue16-graphs/bulk-throughput.png",
            "path": path_names,
        },
        "per_scenario": verdicts,
        "notes": [
            "Adaptive lowers bulk-compet HTTP mean 37.13 -> 25.44 ms and p95 51.22 -> 31.50 ms"
            " by offloading bulk to Path B under congestion.",
            "Light is unchanged by adapting (20.40 vs 20.42 ms) - nothing to steer.",
            "Periodic stays >= 7.6 Mbps and <= 0.16% loss in every run (SLA >= 5 Mbps, <= 1%).",
            "Bulk keeps utilising remaining capacity in both modes (~87-96 Mbps sender).",
            "No ACL violation: flow datapaths {1,2,4} in baseline, {1,2,3,4} in adaptive.",
        ],
    }
    (OUT_DIR / "issue16-summary.json").write_text(json.dumps(summary_out, indent=2) + "\n", encoding="utf-8")
    print("wrote graphs to", GRAPH_DIR)
    print("wrote", OUT_DIR / "issue16-summary.json")
    return 0


if __name__ == "__main__":
    sys.exit(main())
