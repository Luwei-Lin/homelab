#!/usr/bin/env python3
"""
Subscribes to a multicast market-data group (IGMP join) and prints latency
per tick, plus a running count of dropped sequence numbers.

Usage:
  python3 subscriber.py --group 239.1.1.1 --port 5000
"""

import argparse
import socket
import struct


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--group", default="239.1.1.1")
    ap.add_argument("--port", type=int, default=5000)
    args = ap.parse_args()

    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM, socket.IPPROTO_UDP)
    sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    sock.bind(("", args.port))

    # This setsockopt is the actual IGMP join — the kernel sends the
    # IGMP membership report, not this Python process directly.
    mreq = struct.pack("4sl", socket.inet_aton(args.group), socket.INADDR_ANY)
    sock.setsockopt(socket.IPPROTO_IP, socket.IP_ADD_MEMBERSHIP, mreq)

    print(f"joined {args.group}:{args.port}, waiting for ticks (Ctrl+C to stop)")

    import time

    last_seq = None
    dropped = 0
    received = 0
    try:
        while True:
            data, addr = sock.recvfrom(1500)
            recv_time = time.time()
            seq_str, sent_str = data.decode().split(",")
            seq, sent_time = int(seq_str), float(sent_str)
            latency_ms = (recv_time - sent_time) * 1000
            received += 1

            if last_seq is not None and seq != last_seq + 1:
                gap = seq - last_seq - 1
                dropped += gap
                print(
                    f"  ! gap detected: missed {gap} tick(s) between seq {last_seq} and {seq}"
                )

            last_seq = seq
            print(f"seq={seq:>6} latency={latency_ms:7.3f}ms from {addr[0]}")
    except KeyboardInterrupt:
        print(f"\nreceived={received} dropped={dropped}")


if __name__ == "__main__":
    main()
