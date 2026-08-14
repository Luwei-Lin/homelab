# Phase 1 · Lab 1.1 — The L2/L3 Boundary & ARP Micro-behaviors

`ARP` `Linux Kernel` `tcpdump`

**Objective:** deep dive into how a \*nix machine connects to a wired network — ARP broadcast, caching, and the kernel's neighbor-table state transitions (`INCOMPLETE` → `REACHABLE` → `STALE`) — plus how gratuitous ARP is used to make HA failover fast.

![topology](topology.drawio.png)

## Topology

Pure Linux network namespaces (`ip netns`), no containers, no Containerlab — this one's about the kernel's own ARP/neighbor subsystem, so the lightest possible setup is the right one. `arp-gw` does IP forwarding between two subnets, so `arp-client → arp-server` traffic is genuinely cross-subnet: the client resolves **the gateway's** MAC via ARP, never the server's, which is the actual boundary this lab is named for.

## How to start

```bash
orb -m clab
cd "/mnt/mac/Users/luis/Documents/Network /homelab/Phase1_Lab1.1_ARP_L2L3_Boundary"
sudo ./setup_netns.sh up
```

## Execution

**1. Confirm connectivity works before you start observing state:**
```bash
sudo ip netns exec arp-client ping -c2 10.10.2.10
```

**2. Clear ARP state and start a capture on the gateway-facing link:**
```bash
sudo ip netns exec arp-client ip neigh flush all
sudo ip netns exec arp-gw tcpdump -i veth-cg -w captures/resolution.pcap arp or icmp &
```

**3. Trigger resolution and watch the state machine in real time:**
```bash
sudo ip netns exec arp-client ping -c1 10.10.2.10 &
watch -n 0.2 'ip netns exec arp-client ip neigh show'
```
You should catch, in order:
- **`INCOMPLETE`** — ARP request sent, no reply yet (this state is only visible for a few milliseconds on a healthy LAN; if you see it linger, that's a real problem, not a race you're too slow to see)
- **`REACHABLE`** — reply received, entry confirmed usable
- **`STALE`** — after `base_reachable_time_ms` expires (shortened to 5s by `setup_netns.sh` so you're not sitting around for the kernel's ~30s default) — the kernel still uses the cached MAC but will re-verify (`DELAY` → `PROBE`) on next use rather than re-ARPing blindly

**4. Gratuitous ARP — the HA failover mechanism:**
```bash
sudo ip netns exec arp-server python3 gratuitous_arp.py veth-s 10.10.2.10
```
Capture this on the gateway side too and confirm it's **unsolicited** — no matching ARP request precedes it in the pcap, unlike every other ARP reply you've captured so far.

**5. Stop the capture:**
```bash
sudo pkill tcpdump
```

## How to verify

- `resolution.pcap` shows the request/reply pair plus the standalone gratuitous announcement
- `sudo ip netns exec arp-client ip -s neigh show` confirms the state transitions happened (kernel keeps a small counter of used/confirmed events per entry)

## Deliverables

- `.pcap` of the ARP resolution sequence *and* the gratuitous ARP, in `captures/`
- `analysis.md` — write up **why gratuitous ARP matters for HA failover**: when a VIP moves from an active node to a standby (VRRP/keepalived-style), every other host on the segment still has the *old* node's MAC cached against that IP until their entry goes stale (up to ~30s at kernel defaults). A gratuitous ARP broadcast from the new active node forces immediate cache updates network-wide, collapsing the failover blackout window from "up to 30 seconds" to "one broadcast frame's worth of propagation."

## How to shut down gracefully

```bash
sudo pkill tcpdump 2>/dev/null
sudo ./setup_netns.sh down
```
Confirm cleanup: `ip netns list` should no longer show `arp-client` / `arp-gw` / `arp-server` (namespace deletion also removes their veth interfaces automatically).
