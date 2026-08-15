# Analysis — TCP congestion control

_Fill in after running the lab. Pull numbers from the actual pcap / `ss -nti` output, not memory._

## Baseline (0% loss)

- [ ] Slow-start doubling confirmed for the first N RTTs (list the cwnd-equivalent progression inferred from in-flight segment counts)
- [ ] No retransmissions in `captures/baseline.pcap`

## Lossy run (5% loss)

- [ ] Triple-dup-ACK event located — packet numbers: `___`
- [ ] `ss -nti` cwnd reading closest to the event: `___`
- [ ] Predicted vs. observed:
  ```
  Before loss:  cwnd = ___ MSS
  Predicted:    ssthresh = cwnd/2 = ___,  cwnd = ssthresh + 3 = ___
  Observed:     ssthresh ≈ ___,  cwnd ≈ ___
  ```

## Notes / surprises

_How close was the real kernel's behavior to the textbook formula? Linux's default congestion control (likely CUBIC, not the textbook Reno/NewReno) may not match the simple additive/multiplicative formulas exactly — worth checking `sysctl net.ipv4.tcp_congestion_control` and noting which algorithm was actually in play._
