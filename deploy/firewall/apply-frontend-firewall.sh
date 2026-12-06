#!/usr/bin/env bash
# P3-5 — Pare-feu VM frontend (UFW + chaîne DOCKER-USER).
# À exécuter manuellement avec sudo après revue. Ne pas lancer depuis un agent.
#
# Usage:
#   sudo VPN_CIDR=10.8.0.0/24 ./deploy/firewall/apply-frontend-firewall.sh
#
# Vérification (depuis une machine hors VPN / depuis le VPN) :
#   nmap -Pn -p 22,80,443 10.11.14.77
#
set -euo pipefail

if [[ "${EUID}" -ne 0 ]]; then
  echo "Exécuter en root (sudo)." >&2
  exit 1
fi

VPN_CIDR="${VPN_CIDR:-10.8.0.0/24}"
SSH_PORT="${SSH_PORT:-22}"
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
RULES_SNIPPET="${SCRIPT_DIR}/docker-user.rules"

echo "==> UFW : deny incoming, allow SSH + HTTP/HTTPS depuis ${VPN_CIDR}"
ufw --force reset
ufw default deny incoming
ufw default allow outgoing
ufw allow "${SSH_PORT}/tcp" comment 'SSH admin'
ufw allow from "${VPN_CIDR}" to any port 80 proto tcp comment 'HTTP redirect VPN'
ufw allow from "${VPN_CIDR}" to any port 443 proto tcp comment 'HTTPS VPN'
ufw --force enable
ufw status verbose

echo "==> DOCKER-USER (Docker contourne UFW sans ces règles)"
# Chaîne créée par le démon Docker ; on la remplit de façon idempotente.
iptables -N DOCKER-USER 2>/dev/null || true
iptables -F DOCKER-USER
iptables -A DOCKER-USER -m conntrack --ctstate RELATED,ESTABLISHED -j RETURN
iptables -A DOCKER-USER -s "${VPN_CIDR}" -p tcp -m multiport --dports 80,443 -j RETURN
iptables -A DOCKER-USER -p tcp -m multiport --dports 80,443 -j DROP
iptables -A DOCKER-USER -j RETURN
iptables -L DOCKER-USER -n -v

echo "==> Persistance DOCKER-USER via /etc/ufw/after.rules"
AFTER_RULES="/etc/ufw/after.rules"
MARKER_BEGIN="# BEGIN RT0705-FRONTEND DOCKER-USER"
MARKER_END="# END RT0705-FRONTEND DOCKER-USER"
if [[ -f "${AFTER_RULES}" ]]; then
  tmp="$(mktemp)"
  # Remove previous block if present.
  awk -v b="${MARKER_BEGIN}" -v e="${MARKER_END}" '
    $0 == b {skip=1; next}
    $0 == e {skip=0; next}
    !skip {print}
  ' "${AFTER_RULES}" > "${tmp}"
  {
    echo ""
    echo "${MARKER_BEGIN}"
    # Substitute VPN CIDR into the snippet.
    sed "s|__VPN_CIDR__|${VPN_CIDR}|g" "${RULES_SNIPPET}"
    echo "${MARKER_END}"
  } >> "${tmp}"
  install -m 0640 "${tmp}" "${AFTER_RULES}"
  rm -f "${tmp}"
  echo "Bloc RT0705 écrit dans ${AFTER_RULES}"
else
  echo "Attention : ${AFTER_RULES} absent — règles DOCKER-USER actives jusqu’au reboot Docker/UFW." >&2
fi

echo "==> Terminé. Refaire un nmap avant/après depuis hors VPN et depuis 10.8.0.x."
