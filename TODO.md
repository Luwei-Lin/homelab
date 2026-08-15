# TODO

## Phase 1 — *nix OS Fundamentals & The Network Stack

### 1.1 ARP L2/L3 Boundary (scaffolded, not yet run)

Goal: capture the full ARP state machine (`INCOMPLETE` → `REACHABLE` → `STALE`) plus a gratuitous ARP, and explain the HA-failover mechanism it enables.

- [x] `setup_netns.sh` — client/gw/server netns, cross-subnet via `ip_forward`, shortened reachable-timer for demo purposes
- [x] `gratuitous_arp.py` — scapy-based unsolicited ARP announcement
- [x] `topology.drawio.png`
- [x] `README.md`, `analysis.md` template
- [ ] Actually run it: flush ARP, trigger ping, capture the `INCOMPLETE`/`REACHABLE`/`STALE` transitions on camera (screen capture of `watch ip neigh show`, or just the timestamps)
- [ ] Capture + verify the gratuitous ARP is unsolicited in the pcap
- [ ] Fill in `analysis.md` — the HA failover write-up

### 1.2 TCP Congestion Control (in progress)

Goal: capture and annotate a real cwnd collapse/recovery cycle, matching the fast-recovery math (`ssthresh = cwnd/2`, `cwnd = ssthresh + 3×MSS`) — not just describe it.

- [x] `setup_netns.sh` — two network namespaces + veth pair + `tc netem` for controllable loss
- [x] Traffic generation via `iperf3` (not a custom script — real kernel TCP stack, industry-standard tool; scapy was avoided entirely here since it bypasses congestion control)
- [x] `topology.drawio.png`
- [x] `README.md`, `analysis.md` template
- [ ] Run a bulk transfer with 0% loss, capture baseline — confirm slow start doubling per RTT in the pcap
- [ ] Introduce loss via `tc netem loss X%`, re-run, capture
- [ ] Identify the triple-dup-ACK event in the capture, note the packet numbers
- [ ] Cross-check the window-size field before/after against the fast-recovery formula by hand
- [ ] Also try `ss -nti` mid-transfer to read cwnd directly from the kernel instead of only inferring it from the pcap
- [ ] Write `analysis.md`: baseline vs. lossy run, annotated packet numbers, the actual cwnd numbers observed vs. predicted
- [ ] Move finished `.pcap` files into `captures/` with descriptive names (`baseline.pcap`, `loss-5pct.pcap`)

## Phase 2 — Routing Protocol Debugging & Datacenter Fabric

### 2.1 BGP ECMP (scaffolded, not yet run)

Goal: real spine-leaf eBGP fabric, verify 5-tuple hash distribution across multipath from actual interface counters/captures — not just "the BGP table has two paths."

- [x] Topology: 3x cEOS (spine + 2 leaves, dual-homed) + 2 Linux traffic-generator hosts
- [x] `ceos_configs/{spine,leaf1,leaf2}.cfg` — `maximum-paths 2 ecmp 2` on all three
- [x] `deploy_ceos.yml`, `topology.drawio.png`, `README.md`, `analysis.md` template
- [ ] Deploy, confirm all 4 eBGP sessions `Estab`
- [ ] Confirm dual next-hops in `show ip route` on leaf1/leaf2/spine
- [ ] Install iperf3 on host1/host2, generate multiple distinct-5-tuple flows
- [ ] Confirm the split via `show interfaces ethernet 1,2 counters` before/after
- [ ] Capture on both leaf1 uplinks during the burst, confirm per-flow stickiness (no mid-flow path flapping)
- [ ] Fill in `analysis.md`

### 2.2 OSPF Convergence (scaffolded, ported from `Network/Labs/ospf-convergence`)

Goal: millisecond-precision convergence measurement from pcap timestamps, broken down into dead-timer wait vs. actual SPF/FIB computation — ties directly to the Arista DFS/BFS graph-traversal work.

- [x] Topology + configs ported from the standalone `Labs/` version
- [x] `topology.drawio.png`, `README.md` (hard-kill methodology via `ip link set down`, not EOS `shutdown`), `analysis.md` template
- [ ] Deploy, confirm full mesh neighbors `FULL`
- [ ] Capture on both of ceos1's links before the failure
- [ ] Hard-kill the link, pull the route-change timestamp from a polling loop
- [ ] Break down the timeline: last Hello → dead-interval expiry → LSA flood → FIB update
- [ ] Export a Wireshark I/O Graph across the failure window
- [ ] Fill in `analysis.md`, including the "timer vs. algorithm" write-up

## Phase 3 — Automation, Monitoring & Market Data

### 3.1 Switch Automation (scaffolded and tested)

Goal: YAML data model → Jinja2 template → rendered EOS config → optional eAPI push, so config drift becomes a diff in a YAML file.

- [x] `data/leaf1.yml`, `templates/config.j2`, `generate_config.py`
- [x] Verified: `python3 generate_config.py data/leaf1.yml` renders correctly (fixed a Jinja2 `-%}` whitespace-trim bug that was eating indentation)
- [x] `topology.md` — Mermaid pipeline diagram (data flow, not a network topology, so `.md` not `.png`)
- [x] Swapped hand-rolled eAPI JSON-RPC for Arista's own `pyeapi` library — matches how real automation teams actually talk to eAPI
- [ ] Enable eAPI on a live cEOS node (`management api http-commands` / `no shutdown`) and test an actual `--push` (with `pyeapi`, untested against a live node yet)
- [ ] Add a second `data/*.yml` (e.g. `spine.yml`) to prove the template generalizes, not just fits one device
- [ ] `README.md` already written — no further docs work unless the eAPI push step surfaces something worth recording

### 3.2 Multicast Market Data (scaffolded — verify cEOS PIM support first)

Goal: PIM-SM + IGMP feed provisioning, simulated exchange publisher/subscriber in Python.

- [x] `ceos_configs/r1.cfg` — PIM sparse-mode, self-hosted RP on Loopback0
- [x] `deploy_ceos.yml`, `publisher.py`, `subscriber.py`, `README.md`, `topology.drawio.png`
- [ ] **Deploy and check `show ip pim neighbor` / `show ip mroute` before doing anything else** — cEOS-lab's multicast forwarding fidelity vs. real hardware is unverified; if it doesn't come up cleanly, that's a documented finding, not a bug to chase
- [ ] If PIM works: run publisher + subscriber, confirm `(S,G)` mroute state and latency numbers
- [ ] If PIM doesn't work: document what specifically fails (PIM neighbor formation? IGMP join? mroute installation?) and decide whether this lab needs a different platform (e.g. FRR, or real hardware notes only)

## utils/

- [x] `pcap_analyzer.py` — flag sequence + window size extraction, triple-dup-ACK detector
- [ ] Extend to auto-detect BGP UPDATE/WITHDRAW and OSPF LSA timestamps, so 2.1/2.2's `analysis.md` can call this instead of hand-parsing captures

## Repo hygiene

- [ ] Add a `.gitignore` — exclude captured `.pcap` files over some size threshold if the repo starts ballooning, or use Git LFS instead of excluding them outright (they're the actual deliverable, don't just throw them away)
- [ ] First commit once Lab 1.1 or 1.2 has at least one real capture + filled-in `analysis.md` — an empty scaffold isn't worth committing on its own
- [ ] Once Phase 2.2 is confirmed working from this repo, consider removing the now-superseded standalone copy at `Network/Labs/ospf-convergence/` (kept for now — not deleting someone's working directory without confirming first)
