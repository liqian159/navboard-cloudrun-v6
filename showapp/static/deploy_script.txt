#!/bin/bash
set -e
cd ~
rm -rf nv3
mkdir nv3
cd nv3
curl -sSL -o p.tar "https://navboard-strategy-dashboard.app.workbuddy.host/static/navboard_gcp_v2.tar.gz?sharecode=CUV45HQRXD"
tar -xf p.tar
cd cvm_deploy
P=project-33bf0c47-c64a-45a1-8f8
R=asia-east1-docker.pkg.dev/$P/navboard/navboard:v2
docker build -q -t $R .
docker push $R
gcloud run deploy navboard --image=$R --region=asia-east1 --platform=managed --allow-unauthenticated --port=3000 --quiet
echo CLOUD_DEPLOY_DONE
