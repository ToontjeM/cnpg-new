#!/usr/bin/env bash
# Tear down everything 00-provision.sh created: the kind cluster, the web UI, and local state.
. "$(dirname "$0")/lib.sh"
"$DEMO_DIR/app/stop.sh" || true
step "Deleting kind cluster '$KIND_CLUSTER'"
kind delete cluster --name "$KIND_CLUSTER"
rm -rf "$STATE_DIR"/*
ok "gone. The Age key pair in $KEYS_DIR is kept (delete it for a fully fresh start). The pre-pulled images stay in Docker's cache."
