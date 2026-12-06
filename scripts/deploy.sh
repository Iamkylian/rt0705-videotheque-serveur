#!/usr/bin/env bash
# Deploy web image from GHCR (pull only — authentication is out of scope here).
# Usage:
#   ./scripts/deploy.sh <tag>          # full or short SHA, or "latest"
#   ./scripts/deploy.sh --rollback     # redeploy .previous_tag
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "${ROOT}"

IMAGE="ghcr.io/iamkylian/rt0705-videotheque-serveur"
COMPOSE=(docker compose -f docker-compose.yml)
DEPLOYED_FILE="${ROOT}/.deployed_tag"
PREVIOUS_FILE="${ROOT}/.previous_tag"
HEALTH_URL="https://127.0.0.1/health"
CA_FILE="${ROOT}/certs/lab-ca.crt"
HEALTH_TIMEOUT_SEC="${HEALTH_TIMEOUT_SEC:-120}"

usage() {
  echo "Usage: $0 <tag>|--rollback" >&2
  exit 2
}

short_sha() {
  local value="${1:-}"
  value="${value#sha-}"
  printf '%s' "${value:0:7}"
}

validate_tag() {
  local tag="${1:-}"
  if [[ -z "${tag}" ]]; then
    echo "Tag vide." >&2
    exit 1
  fi
  if [[ "${tag}" == *"/"* || "${tag}" == *".."* ]]; then
    echo "Tag invalide: ${tag}" >&2
    exit 1
  fi
  # latest, full SHA (40 hex), short SHA (7+ hex), or other GHCR tags [A-Za-z0-9._-]
  if [[ "${tag}" =~ ^(latest|[0-9a-fA-F]{7,40}|[A-Za-z0-9._-]{1,128})$ ]]; then
    return 0
  fi
  echo "Tag invalide: ${tag}" >&2
  exit 1
}

wait_healthy() {
  local deadline=$((SECONDS + HEALTH_TIMEOUT_SEC))
  echo "Attente healthy (web)…"
  while (( SECONDS < deadline )); do
    local status
    status="$(docker inspect -f '{{if .State.Health}}{{.State.Health.Status}}{{else}}{{.State.Status}}{{end}}' rt0705-web 2>/dev/null || true)"
    if [[ "${status}" == "healthy" ]]; then
      echo "web healthy."
      return 0
    fi
    sleep 2
  done
  echo "Timeout: web pas healthy (${HEALTH_TIMEOUT_SEC}s)." >&2
  docker inspect rt0705-web --format '{{json .State}}' >&2 || true
  exit 1
}

fetch_health_version() {
  # Prefer CA verification; lab frontend.crt may lack serverAuth EKU → curl (60).
  local body=""
  if [[ -f "${CA_FILE}" ]]; then
    if body="$(curl -fsS --cacert "${CA_FILE}" "${HEALTH_URL}" 2>/dev/null)"; then
      printf '%s' "${body}"
      return 0
    fi
    echo "Avertissement: vérif CA échouée (souvent EKU client-only) — repli -k." >&2
  else
    echo "Avertissement: CA absente (${CA_FILE}) — repli -k." >&2
  fi
  curl -fsSk "${HEALTH_URL}"
}

assert_version_matches() {
  local tag="$1"
  local expected body actual
  expected="$(short_sha "${tag}")"
  if [[ "${tag}" == "latest" ]]; then
    echo "Tag latest: contrôle /health version non-vide uniquement."
    body="$(fetch_health_version)"
    actual="$(python3 -c 'import json,sys; print(json.load(sys.stdin).get("version") or "")' <<<"${body}")"
    if [[ -z "${actual}" ]]; then
      echo "/health.version vide." >&2
      echo "${body}" >&2
      exit 1
    fi
    echo "OK /health version=${actual}"
    return 0
  fi
  body="$(fetch_health_version)"
  actual="$(python3 -c 'import json,sys; print(json.load(sys.stdin).get("version") or "")' <<<"${body}")"
  if [[ "${actual}" != "${expected}" ]]; then
    echo "Version mismatch: attendu ${expected}, reçu ${actual:-<vide>}" >&2
    echo "${body}" >&2
    exit 1
  fi
  echo "OK /health version=${actual} (tag ${tag})"
}

remember_tags() {
  local new_tag="$1"
  if [[ -f "${DEPLOYED_FILE}" ]]; then
    cp -f "${DEPLOYED_FILE}" "${PREVIOUS_FILE}"
  fi
  printf '%s\n' "${new_tag}" > "${DEPLOYED_FILE}"
}

deploy_tag() {
  local tag="$1"
  validate_tag "${tag}"
  export IMAGE_TAG="${tag}"
  echo "Pull ${IMAGE}:${IMAGE_TAG}"
  "${COMPOSE[@]}" pull web
  echo "Up web (+ dépendances compose)"
  "${COMPOSE[@]}" up -d web
  # nginx depends_on healthy web; recreate/ensure proxy is up
  "${COMPOSE[@]}" up -d nginx
  wait_healthy
  assert_version_matches "${tag}"
  remember_tags "${tag}"
  echo "Déployé: ${tag} (previous=$(cat "${PREVIOUS_FILE}" 2>/dev/null || echo none))"
}

rollback() {
  if [[ ! -f "${PREVIOUS_FILE}" ]]; then
    echo "Aucun .previous_tag — rollback impossible." >&2
    exit 1
  fi
  local prev
  prev="$(tr -d '[:space:]' < "${PREVIOUS_FILE}")"
  if [[ -z "${prev}" ]]; then
    echo ".previous_tag vide." >&2
    exit 1
  fi
  echo "Rollback → ${prev}"
  deploy_tag "${prev}"
}

if [[ "${1:-}" == "--rollback" ]]; then
  rollback
elif [[ -n "${1:-}" ]]; then
  deploy_tag "$1"
else
  usage
fi
