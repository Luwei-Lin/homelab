# Analysis — OSPF convergence

_Fill in after running the lab. Pull every timestamp from the actual pcap, not a stopwatch or memory._

## Timeline

| Event | Timestamp | Source |
|---|---|---|
| Last Hello on killed link (eth2) | | `captures/eth2.pcap` |
| Dead-interval expiry (computed: last hello + RouterDeadInterval) | | computed |
| LSA flood observed on surviving link (eth1) | | `captures/eth1.pcap` |
| `show ip route 3.3.3.3` shows new path | | polling loop |

## Convergence time

```
total_ms = (FIB update timestamp) - (last hello timestamp)
```

- [ ] Measured total: `___ ms`
- [ ] Dead-interval wait: `___ ms` (this is usually the dominant term)
- [ ] SPF + LSA flood + FIB update: `___ ms` (the actual "computation" portion)

## I/O Graph

- [ ] Exported to `captures/io-graph.png` — traffic drop/recovery visible across the failure window

## DFS/BFS tie-in — write-up

_Where does SPF's graph traversal actually sit in this timeline? Is it the bottleneck, or is the protocol timer (dead-interval) the bigger lever? What would you say if asked "how did you speed up convergence" in an interview — timer tuning (sub-second hellos, BFD) vs. algorithmic speed?_

## Notes / surprises
