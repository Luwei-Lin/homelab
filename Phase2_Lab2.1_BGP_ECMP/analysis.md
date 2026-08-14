# Analysis — BGP spine-leaf ECMP

_Fill in after running the lab (see README.md). Pull numbers from actual `show` output and captures, not memory._

## BGP session state

- [ ] `show ip bgp summary` on spine — all 4 neighbors `Estab`
- [ ] `show ip bgp summary` on leaf1 / leaf2 — both neighbors `Estab`

## ECMP installation

- [ ] `show ip route 2.2.2.2` on leaf1 — two next-hops confirmed (paste output)
- [ ] `show ip route 1.1.1.1` on leaf2 — two next-hops confirmed
- [ ] `show ip route` on spine for both loopbacks — two next-hops each

## 5-tuple hash distribution

- [ ] `show interfaces ethernet 1,2 counters` on leaf1, before burst
- [ ] Same, after running the multi-flow iperf3 burst
- [ ] Delta per interface: `Ethernet1: ___ pkts`, `Ethernet2: ___ pkts`
- [ ] Confirm from the pcaps that each individual flow (fixed 5-tuple) stayed on one link for its entire duration — no mid-flow path flapping

## Notes / surprises

_E.g. how uneven was the split with only 8 flows? What would you expect with 800 flows instead — does the imbalance shrink, and why (law of large numbers over a fixed hash bucket count)?_
