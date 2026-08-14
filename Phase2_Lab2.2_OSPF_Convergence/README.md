# Phase 2 · Lab 2.2 — OSPF Convergence & Failure Recovery

`OSPF` `C++ / Algorithms` `Network Resilience`

**Objective:** measure protocol convergence time during an unexpected link failure, in milliseconds, from evidence — not "it reconverged, I saw the route change." This one also has a direct personal tie-in: SPF is Dijkstra over a graph, and the actual speed of convergence is bounded by how fast that graph traversal runs — the same territory as the Arista Networks routing-team internship work (redesigning DFS/BFS graph traversal in C++ to cut BGP/OSPF convergence time on EOS datacenter switches). This lab is the chance to reproduce that story with your own numbers instead of reciting it from a resume bullet.

![topology](topology.drawio.png)

## Topology

Three cEOS nodes, full mesh, single OSPF area — same lab that originally lived at `Network/Labs/ospf-convergence`, ported into this repo so it sits alongside the other numbered experiments with the same start/verify/shutdown structure. `configs/*.cfg` are unchanged from that version (interfaces + `router ospf 1` already configured, no manual CLI needed on boot).

## How to start

```bash
orb -m clab
cd "/mnt/mac/Users/luis/Documents/Network /homelab/Phase2_Lab2.2_OSPF_Convergence"
sudo clab deploy -t topo.clab.yml
```

## Execution

**1. Confirm full mesh is up:**
```bash
docker exec clab-ospf-convergence-ceos1 Cli -c "show ip ospf neighbor"
```
Expect 2 neighbors, `FULL`.

**2. Start captures on ceos1's two links before you touch anything** — this is what makes the measurement real instead of eyeballed:
```bash
docker exec clab-ospf-convergence-ceos1 tcpdump -i eth1 -w /tmp/eth1.pcap &   # link to ceos2
docker exec clab-ospf-convergence-ceos1 tcpdump -i eth2 -w /tmp/eth2.pcap &   # link to ceos3
```

**3. Hard-kill the ceos1↔ceos3 link** (not a graceful `shutdown` — the brief specifically calls for an unexpected failure, and `shutdown` sends a clean signal that triggers faster teardown than a real fiber cut would):
```bash
docker exec clab-ospf-convergence-ceos1 ip link set eth2 down
```
Using the Linux-level `ip link` command against the container interface (rather than EOS's own `interface / shutdown` CLI) is what makes this an actual unexpected failure from OSPF's perspective — the routing process finds out the same way it would from a real physical link death, via loss of carrier / missed hellos, not a polite internal notification.

**4. Immediately check for the route change:**
```bash
docker exec clab-ospf-convergence-ceos1 Cli -c "show ip route 3.3.3.3"
```
Traffic to `3.3.3.3` should now route via ceos2 instead of the direct link.

**5. Stop captures, pull them out:**
```bash
docker exec clab-ospf-convergence-ceos1 pkill tcpdump
docker cp clab-ospf-convergence-ceos1:/tmp/eth1.pcap captures/
docker cp clab-ospf-convergence-ceos1:/tmp/eth2.pcap captures/
```

**6. Restore:**
```bash
docker exec clab-ospf-convergence-ceos1 ip link set eth2 up
```
Confirm the neighbor re-forms and (if the direct link is preferred by cost) the route flips back.

## How to measure convergence — the actual deliverable

Open `captures/eth2.pcap` (the killed link) and `captures/eth1.pcap` (the surviving link) together and identify, in order:

1. **Link-down instant** — last OSPF Hello on `eth2` before it goes silent (Hellos are periodic, so this bounds when the kernel-level failure happened, not exactly)
2. **Dead-interval expiry** — OSPF won't declare the neighbor dead until `RouterDeadInterval` (default 4x hello interval) elapses without a Hello — this, not the physical failure, usually dominates total convergence time on a simple point-to-point failure
3. **LSA flood** — the new/updated LSA advertising the topology change, visible on `eth1` (the surviving link toward ceos2)
4. **SPF recalculation** — not directly visible in a packet capture (it's internal CPU work), but bounded from below by the LSA arrival time and from above by the FIB update
5. **FIB update** — re-poll `show ip route 3.3.3.3` in a tight loop from just before the failure to see the earliest timestamp the new route appears

```
convergence_ms = (FIB update timestamp) - (link-down instant)
```

Report both the **total** number and the **breakdown** — how much was waiting on the dead-interval timer vs. actual SPF+FIB computation. That breakdown is the interesting part: it's usually dominated by protocol timers, not algorithm speed, which is itself worth being able to say explicitly (and sets up *why* faster failure detection — BFD, sub-second hellos — matters more than a faster SPF implementation in most real designs).

## Deliverables

- Wireshark **I/O Graph** of the capture spanning the failure window (Wireshark → Statistics → I/O Graph), showing the traffic drop/recovery visually — export it into `captures/`
- `analysis.md`: the measured convergence number, the timer-vs-computation breakdown above, and a short explanation connecting it to graph traversal optimization — why a faster DFS/BFS SPF implementation helps, and just as importantly, why it's not the dominant factor here (the dead-interval timer usually is)

## How to shut down gracefully

```bash
docker exec clab-ospf-convergence-ceos1 pkill tcpdump 2>/dev/null
sudo clab destroy -t topo.clab.yml
rm -rf clab-ospf-convergence
```
