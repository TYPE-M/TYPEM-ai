#!/usr/bin/env bash
# VM에서 AI 서버만 새 이미지로 바꾼다. publish.yml이 VM으로 보내 실행한다.
#
#   deploy.sh <GHCR 사용자>   (GHCR 토큰은 표준 입력으로 받는다)
#
# compose 파일과 .env는 TYPEM-server가 배포한 것을 쓴다. 새 이미지가 켜지지 않으면 이전 이미지로 되돌린다.
set -Eeuo pipefail
umask 077
cd ~/typem

IMAGE=ghcr.io/type-m/typem-ai:latest
user=${1:?GHCR 사용자를 입력해 주세요}
token=$(cat)

log() { echo "[deploy] $*"; }

# TYPEM-server의 배포와 겹치지 않게 같은 잠금을 쓴다.
exec 9>.lock
flock -w 600 9 || { log "다른 배포가 끝나지 않았습니다."; exit 1; }

if [[ ! -f current/image ]]; then
    log "TYPEM-server가 아직 배포되지 않았습니다."
    exit 1
fi
SERVER_IMAGE=$(<current/image)
export SERVER_IMAGE AI_IMAGE=$IMAGE

start() {
    docker compose --project-directory . --env-file .env -f current/docker-compose.prod.yml \
        up -d --wait --wait-timeout 90 ai >/dev/null 2>&1
}

previous=$(docker inspect -f '{{.Image}}' typem-ai-1 2>/dev/null || true)

# 로그인 정보가 VM에 남지 않도록 임시 폴더를 쓰고 지운다.
config=$(mktemp -d)
trap 'rm -rf "$config"' EXIT
printf '%s' "$token" | DOCKER_CONFIG=$config docker login ghcr.io -u "$user" --password-stdin >/dev/null 2>&1
DOCKER_CONFIG=$config docker pull --quiet "$IMAGE"

if start; then
    docker image prune -f --filter label=org.opencontainers.image.source=https://github.com/TYPE-M/TYPEM-ai >/dev/null || true
    log "AI 서버를 새 이미지로 바꿨습니다."
    exit 0
fi

log "새 이미지가 켜지지 않습니다. VM에서 docker logs typem-ai-1을 확인해 주세요."
if [[ -n $previous ]]; then
    docker tag "$previous" "$IMAGE"
    if start; then log "이전 이미지로 되돌렸습니다."; else log "되돌리기도 실패했습니다."; fi
fi
exit 1
