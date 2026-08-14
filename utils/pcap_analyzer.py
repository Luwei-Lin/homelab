#!/usr/bin/env python3
"""
Quick pcap sanity-check without opening Wireshark: prints the TCP flag sequence
and advertised window size per packet for one stream, so you can eyeball slow
start / triple-dup-ACK / fast recovery before writing analysis.md.

Usage:
  python3 pcap_analyzer.py captures/run.pcap [--port 5201]
"""

import argparse
import sys

try:
    from scapy.utils import rdpcap
    from scapy.layers.inet import TCP, IP
except ImportError:
    sys.exit("scapy not found — pip3 install --user --break-system-packages scapy")

FLAG_NAMES = {
    "S": "SYN",
    "A": "ACK",
    "F": "FIN",
    "R": "RST",
    "P": "PSH",
    "U": "URG",
}


def flag_str(pkt):
    flags = pkt[TCP].sprintf("%TCP.flags%")
    return "+".join(str(FLAG_NAMES.get(f, f)) for f in flags) or "-"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("pcap")
    ap.add_argument(
        "--port", type=int, default=None, help="filter to this TCP port (either side)"
    )
    args = ap.parse_args()

    packets = rdpcap(args.pcap)
    dup_ack_run = 0
    last_ack = None

    print(
        f"{'#':>5} {'time':>10}  {'src':<21} {'dst':<21} {'flags':<12} {'seq':>10} {'ack':>10} {'win':>7}"
    )
    for i, pkt in enumerate(packets):
        if TCP not in pkt or IP not in pkt:
            continue
        tcp = pkt[TCP]
        if args.port and args.port not in (tcp.sport, tcp.dport):
            continue

        src = f"{pkt[IP].src}:{tcp.sport}"
        dst = f"{pkt[IP].dst}:{tcp.dport}"
        flags = flag_str(pkt)
        win = tcp.window

        print(
            f"{i:>5} {float(pkt.time):>10.3f}  {src:<21} {dst:<21} {flags:<12} {tcp.seq:>10} {tcp.ack:>10} {win:>7}"
        )

        if flags == "ACK":
            if tcp.ack == last_ack:
                dup_ack_run += 1
                if dup_ack_run == 3:
                    print(
                        f"      ^ triple duplicate ACK at ack={tcp.ack} — fast retransmit should trigger here"
                    )
            else:
                dup_ack_run = 0
            last_ack = tcp.ack


if __name__ == "__main__":
    main()
