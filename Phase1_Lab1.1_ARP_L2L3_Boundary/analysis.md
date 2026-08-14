# Analysis — ARP L2/L3 boundary

_Fill in after running the lab. Pull state/timestamps from the actual capture and `ip neigh` output, don't reconstruct from memory._

## State transitions observed

| Timestamp | State | Source |
|---|---|---|
| | `INCOMPLETE` | |
| | `REACHABLE` | |
| | `STALE` | |

## Resolution capture

- [ ] Confirmed: client only ever ARPs `10.10.1.1` (the gateway), never `10.10.2.10` directly
- [ ] Request/reply packet numbers in `captures/resolution.pcap`: `___`

## Gratuitous ARP

- [ ] Confirmed unsolicited: no preceding ARP request in the capture
- [ ] Packet number: `___`

## Gratuitous ARP & HA failover — write-up

_Why does a gratuitous ARP broadcast matter when a VIP fails over from an active to a standby node? What's the failure mode without it, and what's the actual time bound with it?_

## Notes / surprises
