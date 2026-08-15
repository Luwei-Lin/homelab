# Phase 1 · Lab 1.2 — TCP Congestion Control in Lossy Environments

`TCP/IP` `Traffic Control (tc)` `Socket Stats (ss)`

**Objective:** understand OS fundamentals by observing how TCP actually handles congestion and packet loss — slow start, fast retransmit, and the fast-recovery cwnd math (`ssthresh = cwnd/2`, `cwnd = ssthresh + 3×MSS`) — from a real kernel TCP stack, not a description of it.

![topology](topology.drawio.png)

## Topology

Two Linux network namespaces joined by a veth pair, with `tc netem` able to inject controllable loss on the link. `traffic_gen.py` deliberately uses the plain `socket` module, not scapy — scapy crafts raw frames and bypasses the kernel's TCP state machine entirely, so it never actually runs slow start or congestion avoidance. A real `socket` connection lets the kernel's own cwnd/ssthresh logic do the work being observed.

## How to start

```bash
orb -m clab
cd "/mnt/mac/Users/luis/Documents/Network /homelab/Phase1_Lab1.2_TCP_Congestion_Control"
sudo ./setup_netns.sh up          # 0% loss baseline
```

## Execution

**1. Baseline run, no loss:**
```bash
sudo ip netns exec tcp-ns1 tcpdump -i veth-ns1 -w captures/baseline.pcap tcp &
sudo ip netns exec tcp-ns2 python3 traffic_gen.py server
# in another terminal:
sudo ip netns exec tcp-ns1 python3 traffic_gen.py client 10.10.0.2
sudo pkill tcpdump
```
Confirm slow start in the capture — cwnd (inferred from how many unacked segments are in flight before an ACK) should roughly double every RTT until it plateaus.

**2. Re-run with induced loss:**
```bash
sudo ./setup_netns.sh down
sudo ./setup_netns.sh up 5        # 5% loss on ns1's egress
sudo ip netns exec tcp-ns1 tcpdump -i veth-ns1 -w captures/loss-5pct.pcap tcp &
sudo ip netns exec tcp-ns2 python3 traffic_gen.py server
sudo ip netns exec tcp-ns1 python3 traffic_gen.py client 10.10.0.2
sudo pkill tcpdump
```

**3. Watch cwnd directly from the kernel while the lossy transfer runs** (more reliable than inferring it from the pcap alone):
```bash
sudo ip netns exec tcp-ns1 ss -nti
```
Look for `cwnd:<N>` in the output — re-run this a few times during the transfer to catch it changing.

**4. Find the triple-dup-ACK event** in `captures/loss-5pct.pcap` — use the analyzer in `utils/`:
```bash
python3 "../utils/pcap_analyzer.py" captures/loss-5pct.pcap
```
It flags triple-duplicate-ACK events directly. Note the packet numbers and the window-size field before/after.

## How to verify

- `captures/baseline.pcap` shows clean slow-start doubling, no retransmissions
- `captures/loss-5pct.pcap` shows at least one triple-dup-ACK → fast retransmit event, with `ss -nti` output confirming the cwnd number matches (or is close to) the fast-recovery formula's prediction

## Deliverables

- `captures/baseline.pcap`, `captures/loss-5pct.pcap`
- `analysis.md` — annotated packet numbers, the cwnd numbers actually observed vs. predicted by `ssthresh = cwnd/2, cwnd = ssthresh + 3×MSS`

## How to shut down gracefully

```bash
sudo pkill tcpdump 2>/dev/null
sudo ./setup_netns.sh down
```
Confirm cleanup: `ip netns list` should no longer show `tcp-ns1` / `tcp-ns2`.
