"""Issue #15 evaluation: baseline vs adaptive for three demand scenarios.

Scenario matrix (each run in fixed/baseline mode and once in adaptive mode):
  1. light            - interactive HTTP only; no congestion expected.
  2. bulk-compet      - concurrent HTTP + UDP + uncapped TCP bulk; heavy congestion.
  3. changing-demand  - HTTP+UDP run the whole window; an uncapped TCP bulk burst
                        is started mid-run and ends before the window closes,
                        so the offered demand rises then falls.

Each run lands in a fresh scenario directory under the output root with the
standard harness artifacts (configuration.json, plan.json, summary.json,
controller telemetry, workload JSON) plus path-change events for adaptive runs.

Usage (repo root, as root):
  sudo /usr/bin/python3 -B -m experiments.eval_issue15 \
      --ryu-manager ~/ryu-env/bin/ryu-manager --revision $(git rev-parse HEAD) \
      --output-root experiments/evidence/issue15
"""
import argparse
import json
import os
from pathlib import Path
import platform
import signal
import subprocess
import sys
import time

from experiments import harness

SCENARIOS = ("light", "bulk-compet", "changing-demand")
MODES = ("baseline", "adaptive")
BULK_BURST_OFFSET_S = 8.0   # when the bulk burst starts in changing-demand
BULK_BURST_LEN_S = 10.0     # how long the bulk burst lasts


def scenario_config(scenario, adaptive, controller_port):
    base = {"qos": True, "adaptive": adaptive, "controller_port": controller_port}
    if scenario == "light":
        base.update({"workloads": ["http"], "duration_s": 10})
    elif scenario == "bulk-compet":
        base.update({"workloads": ["http", "udp", "bulk"], "duration_s": 12,
                     "bulk_target_bps": 0})
    elif scenario == "changing-demand":
        base.update({"workloads": ["http", "udp", "bulk"], "duration_s": 32,
                     "bulk_target_bps": 0})
    else:
        raise ValueError("unknown scenario: " + scenario)
    return harness.configuration(base)


def start_listeners(processes, plan, kinds):
    servers = [{"http": "http-server", "udp": "udp-receiver", "bulk": "bulk-server"}[k] for k in kinds]
    for label in servers:
        processes.start(label, plan[label])
    deadline = time.monotonic() + harness.READINESS_S
    for label in servers:
        ready = (harness.bulk_listener(processes) if label == "bulk-server"
                 else lambda: harness.ready_event(processes, label))
        processes.wait_ready(label, ready, max(0, deadline - time.monotonic()))
    return servers


def start_clients(processes, plan, kinds):
    clients = ["udp-send" if k == "udp" else k for k in kinds]
    for label in clients:
        processes.start(label, plan[label])
    return clients


def changing_demand_exercise(processes, infrastructure, config, workload_plan):
    """HTTP+UDP for the whole window, plus a bulk burst that starts late and
    ends before the window closes. This shapes the offered demand to rise and
    fall while interactive/periodic traffic keep flowing."""
    # Servers for every selected class so all services are ready.
    servers = start_listeners(processes, workload_plan, config["workloads"])
    clients = start_clients(processes, workload_plan, ["http", "udp"])
    # Offset bulk sender: copy its argv but shorten --duration to the burst.
    bulk_server_started = time.monotonic()
    bulk_argv = list(workload_plan["bulk"]["argv"])
    try:
        pos = bulk_argv.index("--duration")
        bulk_argv[pos + 1] = str(int(BULK_BURST_LEN_S))
    except (ValueError, IndexError):
        raise RuntimeError("unexpected bulk argv")
    burst_job = {"host": workload_plan["bulk"]["host"], "argv": bulk_argv,
                 "timeout_s": BULK_BURST_LEN_S + harness.READINESS_S + 5, "json": True}
    # Wait to the offset, then start the bulk burst.
    while time.monotonic() - bulk_server_started < BULK_BURST_OFFSET_S:
        infrastructure.tick()
        if "controller" in infrastructure.outcomes:
            raise RuntimeError("controller exited during changing-demand run")
        time.sleep(.05)
    processes.start("bulk", burst_job)
    # Let everything finish on its own schedule (http/udp run the full window,
    # the bulk burst ends early and is reaped by the harness tick loop).
    harness.finish_workloads(processes, workload_plan, clients, servers)


def run_case(parent, scenario, mode, ryu_manager, controller_port):
    config = scenario_config(scenario, mode == "adaptive", controller_port)
    directory = harness.run_directory(parent, "issue15-{}-{}".format(mode, scenario))
    result = {"scenario": scenario, "mode": mode, "directory": directory.name,
              "configuration": config, "issues": []}
    print(str(directory), flush=True)
    try:
        exercise = changing_demand_exercise if scenario == "changing-demand" else None
        summary = harness.execute(config, directory, ryu_manager, exercise=exercise)
        result["harness_status"] = summary["status"]
        result["summary"] = summary
    except (OSError, KeyError, ValueError, RuntimeError, subprocess.SubprocessError, KeyboardInterrupt) as error:
        result["issues"].append(str(error) or type(error).__name__)
    finally:
        try:
            with harness.Processes(directory) as processes:
                harness.check_idle(processes, config["controller_port"], phase="postflight")
            result["cleanup"] = "verified"
        except (OSError, RuntimeError, subprocess.SubprocessError, KeyboardInterrupt) as error:
            result["cleanup"] = "unverified"
            result["issues"].append(str(error) or type(error).__name__)
    result["status"] = "pass" if not result["issues"] else "fail"
    harness.write_json(directory / "case.json", result)
    return result


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-root", type=Path, default=Path("experiments/evidence/issue15"))
    parser.add_argument("--controller-port", type=int, default=17656)
    parser.add_argument("--ryu-manager")
    parser.add_argument("--revision", help="Git base revision of the transferred source")
    parser.add_argument("--cases", nargs="*", choices=[s + ":" + m for s in SCENARIOS for m in MODES],
                        help="limit to specific scenario:mode cases")
    options = parser.parse_args(argv)
    if not (sys.platform.startswith("linux") and os.geteuid() == 0):
        raise ValueError("issue15 evaluation requires Linux Mininet and root")
    if not (options.ryu_manager and options.revision):
        raise ValueError("--ryu-manager and --revision are required for a live run")
    selected = options.cases or [s + ":" + m for s in SCENARIOS for m in MODES]
    versions = {
        "mininet": subprocess.run(["mn", "--version"], check=True, capture_output=True, text=True).stdout.strip(),
        "ovs": subprocess.run(["ovs-vsctl", "--version"], check=True, capture_output=True, text=True).stdout.splitlines()[0],
        "iperf3": subprocess.run(["iperf3", "--version"], check=True, capture_output=True, text=True).stdout.splitlines()[0],
        "python": platform.python_version(), "kernel": platform.release(), "openflow": "1.3",
    }
    root = harness.run_directory(options.output_root, "issue15-suite")
    harness.write_json(root / "suite-config.json", {
        "revision": options.revision, "environment": versions, "cases": selected})
    results = []
    for case in selected:
        scenario, mode = case.split(":")
        results.append(run_case(root, scenario, mode, options.ryu_manager, options.controller_port))
    passed = all(row["status"] == "pass" for row in results)
    harness.write_json(root / "suite-result.json", {"status": "pass" if passed else "fail", "cases": results})
    return 0 if passed else 1


if __name__ == "__main__":
    signal.signal(signal.SIGTERM, harness.interrupt)
    sys.exit(main())
