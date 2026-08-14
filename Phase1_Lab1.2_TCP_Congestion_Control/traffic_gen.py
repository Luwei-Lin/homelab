#!/usr/bin/env python3
"""
Bulk TCP transfer between the two namespaces set up by setup_netns.sh.

Deliberately uses the plain `socket` module, not scapy — this needs to go through
the real kernel TCP stack so slow start / congestion avoidance / fast recovery are
the kernel's actual state machine, not something hand-simulated. scapy sends raw
frames and never establishes a real kernel-tracked connection, so cwnd never moves.

Usage (each side runs inside its own namespace):
  ip netns exec tcp-ns2 python3 traffic_gen.py server
  ip netns exec tcp-ns1 python3 traffic_gen.py client 10.10.0.2

Capture from the sending side's namespace while the client runs:
  ip netns exec tcp-ns1 tcpdump -i veth-ns1 -w captures/run.pcap
"""

import socket
import sys
import time

PORT = 5201
CHUNK = 64 * 1024
TOTAL_BYTES = 50 * 1024 * 1024  # 50MB bulk transfer, enough to see multiple RTTs


def server():
    srv = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    srv.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    srv.bind(("0.0.0.0", PORT))
    srv.listen(1)
    print(f"listening on :{PORT}")
    conn, addr = srv.accept()
    print(f"connection from {addr}")
    received = 0
    start = time.time()
    while True:
        data = conn.recv(CHUNK)
        if not data:
            break
        received += len(data)
    elapsed = time.time() - start
    print(
        f"received {received} bytes in {elapsed:.2f}s ({received / elapsed / 1e6:.2f} MB/s)"
    )
    conn.close()


def client(dest_ip):
    sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    sock.connect((dest_ip, PORT))
    payload = b"x" * CHUNK
    sent = 0
    start = time.time()
    while sent < TOTAL_BYTES:
        sock.sendall(payload)
        sent += len(payload)
    elapsed = time.time() - start
    print(f"sent {sent} bytes in {elapsed:.2f}s ({sent / elapsed / 1e6:.2f} MB/s)")
    sock.close()


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print(__doc__)
        sys.exit(1)
    mode = sys.argv[1]
    if mode == "server":
        server()
    elif mode == "client":
        if len(sys.argv) < 3:
            print("usage: traffic_gen.py client <dest_ip>")
            sys.exit(1)
        client(sys.argv[2])
    else:
        print(__doc__)
        sys.exit(1)
