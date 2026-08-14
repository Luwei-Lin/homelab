# Phase 3 · Lab 3.2 — Provisioning Multicast Market Data Feeds

`IGMP/PIM` `Multicast` `UDP`

**Objective:** simulate provisioning a new market-data feed — a real, recurring task on HFT-style networks — using multicast routing: a Python publisher simulating an exchange feed, PIM Sparse-Mode on cEOS routing the multicast traffic, and a Python subscriber joining via IGMP.

⚠️ **Verify before investing time here:** cEOS-lab's multicast support is less certain than its unicast routing (OSPF/BGP) — the container/software-forwarding model it uses doesn't guarantee full PIM/mroute hardware-parity behavior the way it does for unicast. Deploy this lab and check `show ip mroute` / `show ip pim neighbor` come up cleanly **before** writing `analysis.md` — if PIM adjacencies or mroute state don't form, that's a finding worth documenting on its own (which parts of multicast a software cEOS node can and can't demonstrate), not a lab to force through.

## Topology

```
publisher (10.1.1.10) --- r1 (PIM-SM, RP=10.255.255.1) --- subscriber (10.2.1.10)
```

One cEOS router with PIM sparse-mode + a self-hosted RP (Loopback0), plus two Linux hosts as publisher/subscriber — same "real Linux hosts, not switch-sourced traffic" pattern as the BGP ECMP lab.

## How to start

```bash
orb -m clab
cd "/mnt/mac/Users/luis/Documents/Network /homelab/Phase3_Lab3.2_Multicast_Market_Data"
sudo clab deploy -t deploy_ceos.yml
```

## Execution

**1. Confirm PIM came up before doing anything else:**
```bash
docker exec clab-multicast-feed-r1 Cli -c "show ip pim neighbor"
docker exec clab-multicast-feed-r1 Cli -c "show ip pim rp mappings"
```
If these are empty/broken, stop and document that finding rather than debugging blind — see the caveat above.

**2. Start the subscriber first** (IGMP join needs to happen before the publisher sends anything, or the router has no reason to forward the group onto that interface yet):
```bash
docker exec -it clab-multicast-feed-subscriber python3 subscriber.py --group 239.1.1.1 --port 5000
```

**3. Confirm the IGMP join registered on r1:**
```bash
docker exec clab-multicast-feed-r1 Cli -c "show ip igmp groups"
```

**4. Start the publisher, in another terminal:**
```bash
docker exec -it clab-multicast-feed-publisher python3 publisher.py --group 239.1.1.1 --port 5000 --rate 10
```

**5. Confirm the multicast route is installed and forwarding:**
```bash
docker exec clab-multicast-feed-r1 Cli -c "show ip mroute"
```
Look for `(*, 239.1.1.1)` and `(S, G)` entries with an outgoing interface list pointing at the subscriber's link.

**6. Watch the subscriber terminal** — it should be printing `seq=... latency=...ms` lines. Kill the publisher briefly and confirm the subscriber's gap detector logs the missed sequence numbers.

## Deliverables

- `show ip mroute` output (paste into `analysis.md`) showing the `(S,G)` state
- `publisher.py` / `subscriber.py` (already written, in this folder)
- A short note on latency: multicast fan-out adds essentially zero extra latency per additional subscriber (that's the entire point of multicast over N unicast streams) — if you add a second subscriber, confirm this by comparing single-subscriber vs. two-subscriber latency in the printed output

## How to shut down gracefully

```bash
sudo clab destroy -t deploy_ceos.yml
rm -rf clab-multicast-feed
```
