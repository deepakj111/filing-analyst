#!/bin/sh
# Builds the replay demo from the committed files and deploys it to Cloud Run (D-053).
#   PROJECT=<gcloud project> [REGION=asia-south1] deploy/cloud_run.sh
set -eu
: "${PROJECT:?set PROJECT to a gcloud project id}"
region="${REGION:-asia-south1}"
service=filing-analyst
account="$service-run@$PROJECT.iam.gserviceaccount.com"
commit="$(git rev-parse --short HEAD)"
image="$region-docker.pkg.dev/$PROJECT/$service/demo:$commit"
gcloud="gcloud --project=$PROJECT --quiet"

$gcloud artifacts repositories describe "$service" --location="$region" >/dev/null 2>&1 ||
  $gcloud artifacts repositories create "$service" --location="$region" --repository-format=docker
$gcloud artifacts repositories set-cleanup-policies "$service" --location="$region" \
  --policy=deploy/keep_two.json --no-dry-run >/dev/null
# The service runs as an account with no roles: the demo calls no Google API.
$gcloud iam service-accounts describe "$account" >/dev/null 2>&1 ||
  $gcloud iam service-accounts create "$service-run" --display-name="$service demo, no roles"

# Only committed files are uploaded.
context="$(mktemp -d)"
trap 'rm -rf "$context"' EXIT
git archive HEAD Dockerfile .dockerignore LICENSE README.md pyproject.toml uv.lock src deploy \
  evals/datasets evals/replay_bundle.json | tar -x -C "$context"
$gcloud builds submit "$context" --config=deploy/cloudbuild.yaml --region="$region" \
  --substitutions="_IMAGE=$image"

$gcloud run deploy "$service" --image="$image" --region="$region" --service-account="$account" \
  --allow-unauthenticated --port=8080 --cpu=1 --memory=3Gi --concurrency=40 \
  --min-instances=0 --max-instances=1 --cpu-throttling --cpu-boost --session-affinity \
  --timeout=3600 --labels="app=$service" \
  --startup-probe=httpGet.path=/_stcore/health,httpGet.port=8080,periodSeconds=5,timeoutSeconds=3,failureThreshold=48
