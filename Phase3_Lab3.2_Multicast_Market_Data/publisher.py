#!/usr/bin/env python3
"""
Simulates a market-data publisher: sends timestamped UDP packets to a
multicast group, one "tick" per interval, like a stock exchange feed.

Usage:
  python3 publisher.py --group 239.1.1.1 --port 5000 --rate 10
"""

import argparse
import socket
import time


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--group", default="239.1.1.1")
    ap.add_argument("--port", type=int, default=5000)
    ap.add_argument("--rate", type=float, default=10, help="ticks per second")
    ap.add_argument(
        "--ttl",
        type=int,
        default=8,
        help="multicast TTL — how many router hops it can cross",
    )
    args = ap.parse_args()

    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    sock.setsockopt(socket.IPPROTO_IP, socket.IP_MULTICAST_TTL, args.ttl)

    seq = 0
    interval = 1.0 / args.rate
    print(f"publishing to {args.group}:{args.port} at {args.rate}/s, ttl={args.ttl}")
    try:
        while True:
            payload = f"{seq},{time.time():.6f}".encode()
            sock.sendto(payload, (args.group, args.port))
            seq += 1
            time.sleep(interval)
    except KeyboardInterrupt:
        print(f"\nstopped after {seq} ticks")


if __name__ == "__main__":
    main()
