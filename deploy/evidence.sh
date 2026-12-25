#!/usr/bin/env bash
# Screenshot helper. Hostname must be visible in the prompt.
#   bash evidence.sh web     # on VM1  (bscs25046-web)
#   bash evidence.sh api     # on VM2  (bscs25094-api)
#   bash evidence.sh net     # addressing only (either VM)
set -euo pipefail
MODE="${1:-net}"

section() { echo; echo "======== $* ========"; }

section "identity"
hostname
whoami
date

section "ip addr"
ip addr

section "ip route"
ip route

section "ip link (MAC)"
ip link

section "ip neigh"
ip neigh

section "ss -tulnp"
sudo ss -tulnp

case "$MODE" in
  web)
    section "/etc/hosts"
    cat /etc/hosts
    section "ping api.lab.local"
    ping -c 2 api.lab.local || true
    section "ping VM2"
    ping -c 2 192.168.46.20 || true
    section "ping laptop"
    ping -c 2 192.168.46.1 || true
    section "curl health via Nginx"
    curl -sS http://192.168.46.10/api/v1/health || true
    echo
    section "curl whoami via Nginx"
    curl -sS http://192.168.46.10/api/v1/whoami || true
    echo
    ;;
  api)
    section "ping VM1"
    ping -c 2 192.168.46.10 || true
    section "ping laptop"
    ping -c 2 192.168.46.1 || true
    section "curl health on gunicorn bind"
    curl -sS http://192.168.46.20:8000/api/v1/health || true
    echo
    section "journalctl backend (client IP + X-Real-IP)"
    echo "Hit http://192.168.46.10/api/v1/whoami from the laptop first, then:"
    sudo journalctl -u backend -n 80 --no-pager
    ;;
  net) ;;
  *)
    echo "usage: bash evidence.sh [web|api|net]" >&2
    exit 1
    ;;
esac
