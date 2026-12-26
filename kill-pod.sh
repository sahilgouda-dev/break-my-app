#!/bin/bash
POD=$(kubectl get pods -l app=bma -o name | head -1)
START=$(date +%s)
echo "Killing $POD"
kubectl delete $POD --wait=false
sleep 1
until [ "$(kubectl get rollout bma -o jsonpath='{.status.readyReplicas}')" = "3" ]; do
  sleep 1
done
echo "Recovered in $(( $(date +%s) - START )) seconds"