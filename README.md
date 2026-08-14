# network-systems-homelab

A homelab for building network/systems knowledge back up from first principles — not "click through a GUI wizard," but generate real traffic, capture it, and explain what's on the wire. Coming from a CCIE R&S background now working as a full-stack SWE (Java/React/TypeScript), this repo is the bridge back to the protocol-level depth that plain application work doesn't exercise, aimed at backend/platform interviews (routing, TCP internals, systems design under network constraints).

## Environment

Everything here runs on macOS (Apple Silicon, M4 Pro). Because Darwin's kernel can't host network namespaces or Containerlab directly, the stack is:

```
macOS (Darwin)
  └─ OrbStack — Linux VM manager, native ARM64
       └─ Ubuntu VM ("clab")
            ├─ Docker — container runtime
            ├─ Containerlab — wires container/netns topologies together
            └─ Arista cEOSarm-lab — real EOS, native ARM64 (no Rosetta/QEMU tax)
```

| Tool | Role |
|---|---|
| **Containerlab + cEOSarm-lab** | Real routing-protocol behavior (OSPF, BGP) on real EOS CLI — not a simulator's approximation |
| **Linux network namespaces** (`ip netns`) | Lightweight L2/L4 isolation for experiments that don't need a full routing OS — e.g. TCP congestion control |
| **Scapy** | Hand-crafting/sniffing raw L2–L4 frames |
| **Wireshark / tshark** | Packet capture and protocol analysis |
| **Python** | Traffic generators, pcap analysis tooling (`utils/`) |

Setup details for the OrbStack/Docker/Containerlab/cEOS chain live in the sibling `Network` folder — this repo assumes that environment already works and focuses purely on experiments.

## Goal

Each lab folder is one self-contained experiment, scoped to a single knowledge point, structured so it's reproducible months later without re-reading old notes:

```
PhaseN_LabN.N_Name/
  topology.drawio.png   # what's connected to what
  setup_*.sh / deploy_*.yml   # one command to stand the environment up
  *.py / *.cfg           # traffic generation, PIM/eAPI scripts, or device configs
  captures/              # the actual .pcap evidence — this is the point of the repo
  analysis.md            # what happened, with numbers, not just "it worked"
```

The captures are the deliverable. A README claiming "I understand TCP congestion control" is worth nothing; a `.pcap` showing cwnd collapse after triple-dup-ACK, with the exact packet numbers annotated, is a portfolio piece.

## Phases & Labs

**Phase 1 — \*nix OS Fundamentals & The Network Stack**

| Lab | Objective | Tags | Status |
|---|---|---|---|
| [1.1 ARP L2/L3 Boundary](Phase1_Lab1.1_ARP_L2L3_Boundary/) | ARP broadcast/caching, kernel neighbor states (`INCOMPLETE`/`REACHABLE`/`STALE`), gratuitous ARP for HA failover | ARP, Linux Kernel, tcpdump | scaffolded |
| [1.2 TCP Congestion Control](Phase1_Lab1.2_TCP_Congestion_Control/) | cwnd/ssthresh behavior under loss, fast retransmit/recovery | TCP/IP, `tc`, `ss` | in progress |

**Phase 2 — Routing Protocol Debugging & Datacenter Fabric**

| Lab | Objective | Tags | Status |
|---|---|---|---|
| [2.1 BGP ECMP](Phase2_Lab2.1_BGP_ECMP/) | eBGP spine-leaf, real 5-tuple hash distribution across multipath | BGP, Arista cEOS, ECMP | scaffolded |
| [2.2 OSPF Convergence](Phase2_Lab2.2_OSPF_Convergence/) | Millisecond-precision convergence measurement, dead-timer vs. SPF breakdown | OSPF, C++/Algorithms, Network Resilience | scaffolded |

**Phase 3 — Automation, Monitoring & Market Data**

| Lab | Objective | Tags | Status |
|---|---|---|---|
| [3.1 Switch Automation](Phase3_Lab3.1_Switch_Automation/) | YAML data model → Jinja2 → EOS config → eAPI push | Python, IaC, YAML | scaffolded, tested |
| [3.2 Multicast Market Data](Phase3_Lab3.2_Multicast_Market_Data/) | PIM-SM + IGMP feed provisioning, Python publisher/subscriber | IGMP/PIM, Multicast, UDP | scaffolded — verify cEOS PIM support first |

Companion **visual/conceptual primers** (Cisco Packet Tracer, not real protocol depth — live in `Network/Experiments/Cisco/`, outside this repo since they're `.pkt` files, not git-friendly text): ARP/MAC learning, L3 routing & TTL, ECMP per-packet vs. per-flow. Do the relevant primer before the matching cEOS lab if the concept is new — cheaper to build wrong intuition once in a GUI than mid-way through real BGP config.

See `TODO.md` for the detailed task-level backlog per lab.

## utils/

Shared tooling that isn't specific to one experiment — currently a pcap analyzer (`utils/pcap_analyzer.py`) that pulls TCP flag sequences and window-size progression out of a capture without opening Wireshark, for quickly sanity-checking a capture before writing it up in `analysis.md`.
