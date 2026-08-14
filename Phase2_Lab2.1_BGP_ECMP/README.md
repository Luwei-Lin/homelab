# Phase 2 · Lab 2.1 — BGP Peering & ECMP Hash Collisions

`BGP` `Arista cEOS` `ECMP`

**Objective:** debug routing protocols in a simulated colocation environment and verify Equal-Cost Multi-Path (ECMP) load-balancing behavior — not just "both paths are in the BGP table," but "traffic actually splits across both physical links, and here's the 5-tuple hash proof."

![topology](topology.drawio.png)

Pairs with the conceptual primer at `Network/Experiments/Cisco/ecmp-visual/` (Packet Tracer) — that one shows PT's *unrealistic* per-packet round-robin; this lab is the real per-flow hash behavior it was building intuition for.

## Topology

Spine-leaf, 3 Arista cEOS switches + 2 Linux traffic-generator hosts:

- **spine** (AS 65000) — dual-homed to both leaves, transit AS
- **leaf1** (AS 65001, loopback `1.1.1.1`) — dual-homed to spine, hosts `host1`
- **leaf2** (AS 65002, loopback `2.2.2.2`) — dual-homed to spine, hosts `host2`

Every leaf↔spine pair has **two parallel links**, both carrying independent eBGP sessions for the same prefixes with identical AS-path length — so `maximum-paths 2 ecmp 2` (set on all three switches) installs both as active multipath, at both the leaf and the spine.

`host1`/`host2` are plain Linux containers, not EOS — real traffic generators, per the brief, not switch-sourced test packets.

## How to start

```bash
orb -m clab
cd "/mnt/mac/Users/luis/Documents/Network /homelab/Phase2_Lab2.1_BGP_ECMP"
sudo clab deploy -t deploy_ceos.yml
```

Install iperf3 on the two host containers (kept out of the base image to avoid baking in an unverified image tag):
```bash
docker exec clab-bgp-ecmp-host1 apk add --no-cache iperf3
docker exec clab-bgp-ecmp-host2 apk add --no-cache iperf3
```

## How to verify

**1. All four eBGP sessions established:**
```bash
docker exec clab-bgp-ecmp-spine Cli -c "show ip bgp summary"
docker exec clab-bgp-ecmp-leaf1 Cli -c "show ip bgp summary"
```

**2. ECMP actually installed, not just known:**
```bash
docker exec clab-bgp-ecmp-leaf1 Cli -c "show ip route 2.2.2.2"
```
Expect two next-hops via `Ethernet1` and `Ethernet2`. Repeat on `spine` for both leaf loopbacks.

**3. Generate multi-tuple traffic and watch the hash distribute it:**
```bash
docker exec clab-bgp-ecmp-host2 iperf3 -s -D
docker exec clab-bgp-ecmp-host1 sh -c \
  'for p in 5201 5202 5203 5204 5205 5206 5207 5208; do
     iperf3 -c 10.2.10.10 -p 5201 -t 3 -P 1 &
   done; wait'
```
Varying source port per stream is what actually changes the 5-tuple — `-P` parallel streams from one `iperf3` invocation may share a control connection behavior that doesn't hash the way independent flows do, so looping distinct client invocations is the more honest test.

**4. Confirm the split on the interface counters, not a guess:**
```bash
docker exec clab-bgp-ecmp-leaf1 Cli -c "show interfaces ethernet 1,2 counters"
```
Compare packet counts on `Ethernet1` vs `Ethernet2` before and after the traffic burst — an even-ish split (never perfectly 50/50 with only 8 flows and a handful of hash buckets) confirms the hash is actually distributing across both uplinks, not just failing over.

**5. Capture on both spine-facing leaf1 links during the burst** for the deliverable:
```bash
docker exec clab-bgp-ecmp-leaf1 tcpdump -i eth1 -w /tmp/eth1.pcap &
docker exec clab-bgp-ecmp-leaf1 tcpdump -i eth2 -w /tmp/eth2.pcap &
# re-run step 3, then:
docker cp clab-bgp-ecmp-leaf1:/tmp/eth1.pcap captures/
docker cp clab-bgp-ecmp-leaf1:/tmp/eth2.pcap captures/
```

## Deliverables

- Arista EOS configs (`ceos_configs/*.cfg`)
- `show ip bgp summary` / `show ip route` state logs (paste into `analysis.md`)
- Packet captures from both leaf1 uplinks in `captures/`, showing which flows landed on which link — confirm it's consistent per-flow (same 5-tuple always takes the same link) rather than randomly alternating mid-flow

## How to shut down gracefully

```bash
docker exec clab-bgp-ecmp-host2 pkill iperf3 2>/dev/null
sudo clab destroy -t deploy_ceos.yml
rm -rf clab-bgp-ecmp
```
