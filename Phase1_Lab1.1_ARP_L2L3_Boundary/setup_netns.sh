#!/usr/bin/env bash
# client --- gw --- server, three network namespaces, two subnets.
# gw does IP forwarding, so client -> server traffic is genuinely cross-subnet:
# client ARPs its default gateway (gw), never the server directly — that's the
# L2/L3 boundary this lab is about. Run inside the OrbStack Linux VM.
#
# Usage:
#   sudo ./setup_netns.sh up
#   sudo ./setup_netns.sh down
set -euo pipefail

CLIENT=arp-client
GW=arp-gw
SERVER=arp-server

up() {
  ip netns add "$CLIENT"
  ip netns add "$GW"
  ip netns add "$SERVER"

  ip link add veth-c type veth peer name veth-cg
  ip link add veth-s type veth peer name veth-sg

  ip link set veth-c netns "$CLIENT"
  ip link set veth-cg netns "$GW"
  ip link set veth-sg netns "$GW"
  ip link set veth-s netns "$SERVER"

  ip netns exec "$CLIENT" ip addr add 10.10.1.10/24 dev veth-c
  ip netns exec "$GW"     ip addr add 10.10.1.1/24  dev veth-cg
  ip netns exec "$GW"     ip addr add 10.10.2.1/24  dev veth-sg
  ip netns exec "$SERVER" ip addr add 10.10.2.10/24 dev veth-s

  for ns in "$CLIENT" "$GW" "$SERVER"; do
    ip netns exec "$ns" ip link set lo up
  done
  ip netns exec "$CLIENT" ip link set veth-c up
  ip netns exec "$GW"     ip link set veth-cg up
  ip netns exec "$GW"     ip link set veth-sg up
  ip netns exec "$SERVER" ip link set veth-s up

  ip netns exec "$CLIENT" ip route add default via 10.10.1.1
  ip netns exec "$SERVER" ip route add default via 10.10.2.1
  ip netns exec "$GW" sysctl -qw net.ipv4.ip_forward=1

  # Shorten the ARP reachable timer so REACHABLE -> STALE happens in seconds,
  # not the ~30s kernel default — otherwise this lab is mostly waiting around.
  for ns in "$CLIENT" "$SERVER"; do
    ip netns exec "$ns" sysctl -qw net.ipv4.neigh.default.base_reachable_time_ms=5000
  done

  echo "Up:"
  echo "  $CLIENT  10.10.1.10/24  (default via 10.10.1.1)"
  echo "  $GW      10.10.1.1/24 + 10.10.2.1/24  (ip_forward=1)"
  echo "  $SERVER  10.10.2.10/24  (default via 10.10.2.1)"
  echo "Verify:  ip netns exec $CLIENT ping -c2 10.10.2.10"
}

down() {
  for ns in "$CLIENT" "$GW" "$SERVER"; do
    ip netns del "$ns" 2>/dev/null || true
  done
  echo "Removed $CLIENT / $GW / $SERVER"
}

case "${1:-}" in
  up) up ;;
  down) down ;;
  *) echo "usage: $0 {up|down}"; exit 1 ;;
esac
