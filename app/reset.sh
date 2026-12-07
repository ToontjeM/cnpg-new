#!/usr/bin/env bash
# Return the demo to the state right after 00-provision.sh, without rebuilding kind (about 2 minutes):
#   removes every cluster, backup, pooler, writer and Klio server, uninstalls the operators and plugins, and empties the S3 buckets.
# Kept: kind, the pre-loaded images, cert-manager, RustFS, the Age key, and this UI.
DEMO_DIR="$(cd "$(dirname "$0")/.." && pwd)"
. "$DEMO_DIR/config.env"
export KUBECONFIG="$DEMO_DIR/state/kubeconfig"   # never an inherited KUBECONFIG: it may point at another project
c_b=$'\033[1;34m'; c_g=$'\033[1;32m'; c_y=$'\033[1;33m'; c_0=$'\033[0m'
step() { echo; echo "${c_b}==>${c_0} $*"; }
ok()   { echo "${c_g} ✔${c_0} $*"; }
FAILED=0
bad()  { echo "${c_y} !${c_0} $* (timed out or failed: check it with kubectl before the next step)"; FAILED=1; }
kubectl get nodes >/dev/null 2>&1 || { echo "no cluster found: run ./00-provision.sh first"; exit 1; }
have() { kubectl get crd 2>/dev/null | grep -q "^$1"; }

step "Deleting workloads in namespace $NS_DEMO"
kubectl -n $NS_DEMO delete deployment --all --ignore-not-found --timeout=120s >/dev/null 2>&1
if have scheduledbackups.postgresql; then
  kubectl -n $NS_DEMO delete scheduledbackup,backup --all --ignore-not-found --timeout=120s >/dev/null 2>&1
  have databases.postgresql && kubectl -n $NS_DEMO delete database --all --ignore-not-found --timeout=60s >/dev/null 2>&1
  have subscriptions.postgresql && kubectl -n $NS_DEMO delete subscription,publication --all --ignore-not-found --timeout=60s >/dev/null 2>&1   # before the clusters: their finalizers drop the objects inside Postgres
  kubectl -n $NS_DEMO delete pooler --all --ignore-not-found --timeout=120s >/dev/null 2>&1
  echo "  clusters: $(kubectl -n $NS_DEMO get cluster -o name 2>/dev/null | tr '\n' ' ')"
  kubectl -n $NS_DEMO delete cluster --all --ignore-not-found --wait=true --timeout=300s >/dev/null 2>&1 || bad "cluster delete"
fi
have objectstores.barmancloud && kubectl -n $NS_DEMO delete objectstores.barmancloud.cnpg.io --all --ignore-not-found --timeout=60s >/dev/null 2>&1
have pluginconfigurations.klio && kubectl -n $NS_DEMO delete pluginconfigurations.klio.cnpg.io --all --ignore-not-found --timeout=60s >/dev/null 2>&1
kubectl -n $NS_DEMO delete pvc --all --ignore-not-found --wait=false >/dev/null 2>&1
kubectl -n $NS_DEMO delete certificate --all --ignore-not-found >/dev/null 2>&1
kubectl -n $NS_DEMO delete secret klio-server-tls klio-dr-tls pg-klio-klio-user pg-main-app pg-main-superuser --ignore-not-found >/dev/null 2>&1   # the last two are step 2.1's own Secrets: nothing owns them
ok "$NS_DEMO is clean"

step "Deleting the Klio servers and their volumes in $NS_KLIO"
have servers.klio && { kubectl -n $NS_KLIO delete server --all --ignore-not-found --wait=true --timeout=300s >/dev/null 2>&1 || bad "Klio server delete"; }
kubectl -n $NS_KLIO delete certificate --all --ignore-not-found >/dev/null 2>&1
kubectl -n $NS_KLIO delete secret klio-server-tls klio-dr-tls klio-server-ca --ignore-not-found >/dev/null 2>&1
kubectl -n $NS_KLIO delete pvc --all --ignore-not-found --wait=true --timeout=120s >/dev/null 2>&1
kubectl -n cert-manager delete certificate klio-server-ca --ignore-not-found >/dev/null 2>&1
kubectl -n cert-manager delete secret klio-server-ca --ignore-not-found >/dev/null 2>&1
kubectl delete clusterissuer klio-ca klio-selfsigned --ignore-not-found >/dev/null 2>&1
ok "Klio gone"

step "Uninstalling the operators and plugins"
if helm status klio-operator -n cnpg-system >/dev/null 2>&1; then
  helm uninstall klio-operator -n cnpg-system >/dev/null 2>&1 && ok "Klio operator removed" || bad "Klio operator uninstall"
fi
kubectl delete crd servers.klio.cnpg.io pluginconfigurations.klio.cnpg.io --ignore-not-found >/dev/null 2>&1
kubectl delete -f "https://github.com/cloudnative-pg/plugin-barman-cloud/releases/download/${BARMAN_PLUGIN_VERSION}/manifest.yaml" --ignore-not-found --timeout=120s >/dev/null 2>&1 && ok "Barman Cloud plugin removed" || bad "Barman Cloud plugin delete"
kubectl delete -f "https://github.com/cloudnative-pg/cloudnative-pg/releases/download/v${CNPG_VERSION}/cnpg-${CNPG_VERSION}.yaml" --ignore-not-found --timeout=180s >/dev/null 2>&1 && ok "CloudNativePG operator removed" || bad "CloudNativePG operator delete"
kubectl delete clusterimagecatalog --all --ignore-not-found >/dev/null 2>&1

step "Emptying the S3 buckets"
kubectl -n $NS_INFRA delete job empty-buckets --ignore-not-found >/dev/null 2>&1
kubectl -n $NS_INFRA apply -f - >/dev/null <<YAML
apiVersion: batch/v1
kind: Job
metadata: { name: empty-buckets }
spec:
  ttlSecondsAfterFinished: 120
  backoffLimit: 4
  template:
    spec:
      restartPolicy: OnFailure
      automountServiceAccountToken: false
      containers:
        - name: aws
          image: amazon/aws-cli:2.37.12
          command: ["/bin/sh", "-c"]
          args:
            - for b in klio-bucket barman-bucket; do aws s3 rm s3://\$b --recursive --endpoint-url https://rustfs.default.svc:9000 | tail -1 || true; done
          env:
            - { name: AWS_ACCESS_KEY_ID,     valueFrom: { secretKeyRef: { name: rustfs-secret, key: RUSTFS_ACCESS_KEY } } }
            - { name: AWS_SECRET_ACCESS_KEY, valueFrom: { secretKeyRef: { name: rustfs-secret, key: RUSTFS_SECRET_KEY } } }
            - { name: AWS_CA_BUNDLE, value: /certs/ca.crt }
          volumeMounts: [{ name: certs, mountPath: /certs/ca.crt, subPath: ca.crt, readOnly: true }]
      volumes:
        - name: certs
          secret: { secretName: rustfs-tls, items: [{ key: tls.crt, path: ca.crt }] }
YAML
kubectl -n $NS_INFRA wait --for=condition=complete job/empty-buckets --timeout=300s >/dev/null 2>&1 || bad "bucket job did not complete"
# RustFS keeps zero-byte "directory marker" objects that the S3 API refuses to delete; sweep them from its data directory.
kubectl -n $NS_INFRA exec deploy/rustfs -c rustfs -- sh -c 'rm -rf /data/klio-bucket/* /data/barman-bucket/*' >/dev/null 2>&1
ok "buckets empty"

echo
[ "$FAILED" = 0 ] || { echo "${c_y}Reset finished with problems (see the lines marked !). Fix them, then run Reset again.${c_0}"; exit 1; }
echo "Demo reset. Start again in the Platform tab."
