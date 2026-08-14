#!/usr/bin/env python3
"""
Send a gratuitous ARP: an unsolicited "here's who I am" broadcast, used to
force every listener on the segment to update their ARP cache immediately
instead of waiting for entries to go STALE — the mechanism behind fast
HA failover (VRRP/keepalived moving a VIP to a new active node).

Run inside the namespace that should announce itself, e.g. after moving
10.10.2.10 to a standby interface:
  ip netns exec arp-server python3 gratuitous_arp.py veth-s 10.10.2.10

Capture on the other side while this runs to see it land unsolicited:
  ip netns exec arp-gw tcpdump -i veth-sg -w captures/gratuitous.pcap arp
"""

import sys

try:
    from scapy.layers.l2 import Ether, ARP
    from scapy.sendrecv import sendp
    from scapy.arch import get_if_hwaddr
except ImportError:
    sys.exit("scapy not found — pip3 install --user --break-system-packages scapy")


def main():
    if len(sys.argv) != 3:
        sys.exit(f"usage: {sys.argv[0]} <interface> <ip>")
    iface, ip = sys.argv[1], sys.argv[2]
    mac = get_if_hwaddr(iface)

    # op=2 (is-at) with src==dst IP is what makes it "gratuitous" — nobody asked,
    # this is a broadcast announcement, not a reply to a pending request.
    pkt = Ether(src=mac, dst="ff:ff:ff:ff:ff:ff") / ARP(
        op=2, hwsrc=mac, psrc=ip, hwdst="ff:ff:ff:ff:ff:ff", pdst=ip
    )
    sendp(pkt, iface=iface, verbose=False)
    print(f"sent gratuitous ARP: {ip} is-at {mac} via {iface}")


if __name__ == "__main__":
    main()
