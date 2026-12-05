#!/usr/bin/env bash
# 在 Cloud Shell 执行：把 v6（真实数据）部署到 Cloud Run 的 navboard 服务。
# 保留 eoncrest.cn 域名映射，只更新 revision。
set -euo pipefail

PROJECT="project-33bf0c47-c64a-45a1-8f8"
REGION="asia-east1"
REPO="navboard"
SERVICE="navboard"
IMAGE="${REGION}-docker.pkg.dev/${PROJECT}/${REPO}/navboard:v6-realdata2"

echo "==> 0/5 设置项目"
gcloud config set project "$PROJECT"

echo "==> 1/5 进入源码目录"
cd "$(dirname "$0")"

echo "==> 2/5 构建镜像（真实数据已随包）"
docker build -t "$IMAGE" .

echo "==> 3/5 认证并推送 Artifact Registry"
gcloud auth configure-docker "${REGION}-docker.pkg.dev" --quiet
docker push "$IMAGE"

echo "==> 4/5 部署到 Cloud Run（复用 navboard 服务，保留域名映射）"
gcloud run deploy "$SERVICE" \
  --image "$IMAGE" \
  --region "$REGION" \
  --platform managed \
  --allow-unauthenticated \
  --port 8080 \
  --memory 512Mi \
  --quiet

echo "==> 5/5 取真实 URL 并验证"
URL=$(gcloud run services describe "$SERVICE" --region "$REGION" --format='value(status.url)')
echo "SERVICE_URL=$URL"
for p in "/" "/health" "/admin/login" "/updater/health"; do
  code=$(curl -sS -o /dev/null -w "%{http_code}" "${URL}${p}")
  echo "  ${p} -> ${code}"
done
echo "==> 完成。若全 200，去 Cloudflare 把 A 记录源站切到该服务（保持 proxied）。"
