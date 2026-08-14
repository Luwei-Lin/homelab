#!/usr/bin/env bash
# Two network namespaces joined by a veth pair, with tunable loss on the link.
# Run inside the OrbStack Linux VM (needs real network namespace support — won't work on macOS directly).
#
# Usage:
#   sudo ./setup_netns.sh up [loss_pct]
#   sudo ./setup_netns.sh down
set -euo pipefail

NS1=tcp-ns1
NS2=tcp-ns2
VETH1=veth-ns1
VETH2=veth-ns2
NS1_IP=10.10.0.1/24
NS2_IP=10.10.0.2/24
LOSS_PCT="${2:-0}"

up() {
  ip netns add "$NS1"
  ip netns add "$NS2"

  ip link add "$VETH1" type veth peer name "$VETH2"
  ip link set "$VETH1" netns "$NS1"
  ip link set "$VETH2" netns "$NS2"

  ip netns exec "$NS1" ip addr add "$NS1_IP" dev "$VETH1"
  ip netns exec "$NS2" ip addr add "$NS2_IP" dev "$VETH2"

  ip netns exec "$NS1" ip link set "$VETH1" up
  ip netns exec "$NS2" ip link set "$VETH2" up
  ip netns exec "$NS1" ip link set lo up
  ip netns exec "$NS2" ip link set lo up

  if [ "$LOSS_PCT" != "0" ]; then
    ip netns exec "$NS1" tc qdisc add dev "$VETH1" root netem loss "${LOSS_PCT}%"
    echo "Loss ${LOSS_PCT}% applied on $NS1 egress ($VETH1)"
  fi

  echo "Up: $NS1 (${NS1_IP%/*}) <-> $NS2 (${NS2_IP%/*})"
  echo "Verify:  ip netns exec $NS1 ping -c2 ${NS2_IP%/*}"
}

down() {
  ip netns del "$NS1" 2>/dev/null || true
  ip netns del "$NS2" 2>/dev/null || true
  echo "Removed $NS1 / $NS2 (veth pair goes with them automatically)"
}

case "${1:-}" in
  up) up ;;
  down) down ;;
  *) echo "usage: $0 {up [loss_pct]|down}"; exit 1 ;;
esac
