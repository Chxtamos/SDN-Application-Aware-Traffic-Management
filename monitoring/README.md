# Monitoring and QoS

Shared by Members 1 and 2. Collect OVS port/flow counters; distinguish raw counters from computed link utilization. Implement stable thresholds, hysteresis and rate/queue enforcement; document OVS configuration and verification.

## Implementation Locations
- **Monitoring & Adaptive Hysteresis (`1 s` `OFPMP_PORT_STATS` / `OFPMP_FLOW_STATS` polling, `util_pct` calculation, `>=80%` / `<=45%` switching):** implemented in `controller/ryu_controller.py`.
- **OVS `linux-htb` QoS Queues (`s1` & `s4`):** implemented in `network/qos_plan.py` and `network/qos_runtime.py`.
