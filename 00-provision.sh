#!/usr/bin/env bash
# Provision the platform the demo runs on, on a local kind cluster:
#   kind (1 control plane, 3 PostgreSQL nodes, 1 node reserved for Klio), pre-loaded PostgreSQL and extension images,
#   cert-manager, RustFS (S3 object storage with TLS, buckets for Barman Cloud and Klio), the Klio encryption key,
#   and the web UI.
# NOT installed here, on purpose: the CloudNativePG operator, the Barman Cloud plugin and Klio. You install them
# from the UI, because that is part of the story. Undo everything with ./99-deprovision.sh.
. "$(dirname "$0")/lib.sh"
for t in docker kind kubectl helm python3 openssl; do command -v $t >/dev/null || die "$t is required"; done
HAVE_AGE=0; command -v age-keygen >/dev/null && command -v age >/dev/null && HAVE_AGE=1   # only the Klio tab needs age
docker info >/dev/null 2>&1 || die "the Docker daemon is not running"

# --- age check: asked before the long steps, so nobody finds out five minutes in
step "Checking for age (the encryption tool the Klio tab needs)"
if [ "$HAVE_AGE" = 1 ]; then
  ok "age is installed ($(age --version 2>/dev/null | head -1))"
else
  cat <<'EOF_AGE'
 age is not installed.

 Why it matters: Klio encrypts every backup it stores, and age (https://github.com/FiloSottile/age) is the small tool that makes the
 key for that: this script runs age-keygen once to create a key pair in the keys/ folder, wraps a random data key with it, and stores
 both as Secrets for the Klio server. Without age there is no key, so the Klio tab (tab 8) cannot run. Tabs 1 to 7 do not need it.

 Install it, then run this script again:
     brew install age          (macOS, or Linux with Homebrew; other systems: see the age page above)
EOF_AGE
  echo
  if [ -t 0 ]; then
    read -r -p " Continue without the Klio tab for now? [y/N] " ANSWER || ANSWER=""
    case "$ANSWER" in [yY]*) warn "continuing without age: the Klio tab stays blocked" ;; *) die "install age, then run this script again" ;; esac
  else
    warn "not an interactive session: continuing without age. The Klio tab stays blocked until age is installed and this script has run again"
  fi
fi
# --- end age check

step "kind cluster '$KIND_CLUSTER'"
if kind get clusters 2>/dev/null | grep -qx "$KIND_CLUSTER"; then ok "already exists"; kind export kubeconfig --name "$KIND_CLUSTER" --kubeconfig "$KUBECONFIG"
else kind create cluster --name "$KIND_CLUSTER" --config "$DEMO_DIR/kind-config.yaml" --kubeconfig "$KUBECONFIG" --wait 180s; fi
kubectl create namespace "$NS_DEMO" --dry-run=client -o yaml | kubectl apply -f - >/dev/null
kubectl create namespace "$NS_KLIO" --dry-run=client -o yaml | kubectl apply -f - >/dev/null
kubectl config set-context --current --namespace="$NS_DEMO" >/dev/null
kubectl get nodes -L workload

step "PostgreSQL and extension images, pulled once on the host and loaded into the three PostgreSQL nodes"
PGNODES=$(kubectl get nodes -l workload=postgres -o name | sed 's|node/||' | paste -sd, -)
for img in $PG_IMAGES; do
  docker image inspect "$img" >/dev/null 2>&1 || docker pull "$img"
  if kind load docker-image "$img" --name "$KIND_CLUSTER" --nodes "$PGNODES" >/dev/null 2>&1; then ok "$img loaded"
  else warn "$img could not be loaded; the nodes will pull it when it is first used"; fi
done

step "cert-manager $CERT_MANAGER_VERSION (needed by RustFS and Klio)"
kubectl apply -f "https://github.com/cert-manager/cert-manager/releases/download/${CERT_MANAGER_VERSION}/cert-manager.yaml" >/dev/null
for d in cert-manager cert-manager-webhook cert-manager-cainjector; do kubectl -n cert-manager rollout status deploy/$d --timeout=300s >/dev/null; done
ok "cert-manager ready"

step "RustFS in namespace $NS_INFRA: S3 object storage with TLS (Barman Cloud and Klio Tier 2 both write here)"
kubectl apply -n "$NS_INFRA" -k "https://github.com/cloudnative-pg/klio//operator/config/samples/rustfs?ref=v${KLIO_VERSION}" >/dev/null
kubectl -n "$NS_INFRA" patch secret rustfs-secret --type merge -p "{\"stringData\":{\"RUSTFS_ACCESS_KEY\":\"$S3_USER\",\"RUSTFS_SECRET_KEY\":\"$S3_PASSWORD\"}}" >/dev/null
kubectl -n "$NS_INFRA" rollout restart deploy/rustfs >/dev/null 2>&1 || true
kubectl -n "$NS_INFRA" wait --for=condition=Ready certificate/rustfs-server --timeout=120s
kubectl -n "$NS_INFRA" rollout status deploy/rustfs --timeout=300s
kubectl -n "$NS_INFRA" delete job create-buckets --ignore-not-found >/dev/null
kubectl -n "$NS_INFRA" apply -f "$DEMO_DIR/manifests/rustfs-create-buckets.yaml" >/dev/null
kubectl -n "$NS_INFRA" wait --for=condition=complete job/create-buckets --timeout=300s
for n in "$NS_DEMO" "$NS_KLIO"; do copy_secret "$NS_INFRA" rustfs-secret "$n"; copy_secret "$NS_INFRA" rustfs-tls "$n"; done
ok "buckets barman-bucket and klio-bucket exist; S3 credentials and CA copied to $NS_DEMO and $NS_KLIO"

step "Klio encryption key (Age), kept in $KEYS_DIR. Back it up in real life"
if [ "$HAVE_AGE" = 1 ]; then
  if [ ! -f "$KEYS_DIR/identity.txt" ]; then
    age-keygen -o "$KEYS_DIR/identity.txt" 2>/dev/null
    openssl rand -hex 32 | age -e -i "$KEYS_DIR/identity.txt" -o "$KEYS_DIR/encryption-key.age"
  fi
  kubectl -n "$NS_KLIO" create secret generic klio-encryption-key-age --from-file="$KEYS_DIR/encryption-key.age" --dry-run=client -o yaml | kubectl apply -f - >/dev/null
  kubectl -n "$NS_KLIO" create secret generic klio-age-identity --from-file="$KEYS_DIR/identity.txt" --dry-run=client -o yaml | kubectl apply -f - >/dev/null
  ok "secrets created in $NS_KLIO"
else
  warn "age is not installed: the Klio key was skipped (see the age check at the start). Tabs 1 to 7 work; tab 8 (Klio) stays blocked"
fi

step "Web UI"
"$DEMO_DIR/app/start.sh"
echo
ok "platform ready. The demo starts at http://localhost:$UI_PORT"
echo "  Use the demo's kubectl in your own terminal with:  export KUBECONFIG=$KUBECONFIG"
