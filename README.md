<div align="center">

# 💥 Break My App

![CI](https://github.com/sahilgouda-dev/break-my-app/actions/workflows/ci.yml/badge.svg)

### Go on, break it. It fixes itself.

A chaos dashboard for a self-healing Kubernetes app: kill pods, wipe out the deployment or ship a broken release, and watch the platform recover.

![Kubernetes](https://img.shields.io/badge/Kubernetes-kind-326CE5?style=for-the-badge&logo=kubernetes&logoColor=white)
![Argo](https://img.shields.io/badge/Argo_Rollouts-canary-EF7B4D?style=for-the-badge&logo=argo&logoColor=white)
![Prometheus](https://img.shields.io/badge/Prometheus-metrics-E6522C?style=for-the-badge&logo=prometheus&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-Python-009688?style=for-the-badge&logo=fastapi&logoColor=white)
![Docker](https://img.shields.io/badge/Docker-container-2496ED?style=for-the-badge&logo=docker&logoColor=white)

<img src="screenshots/01-healthy.png" alt="Healthy dashboard" width="100%">

</div>

## 🎯 The problem
A broken release can pass health checks: pods say `Running` while users get `500`. Here the new version reaches **one pod first**, and its real error rate decides whether it goes further.

## ⚡ How a bad release gets stopped

```mermaid
sequenceDiagram
  actor You
  participant A as Argo Rollouts
  participant C as Canary pod
  participant P as Prometheus
  You->>A: Ship a bad release
  A->>C: Start one new pod
  C-->>P: 500 errors show up in /metrics
  A->>P: What is the canary error rate?
  P-->>A: Above 5%
  A->>C: Abort and remove
  Note over A: All traffic back on stable pods
```

## 🕹️ What you can break

| Action | What happens |
|---|---|
| 🔪 Kill a pod | A replacement is created and timed |
| 🌪️ Wipe out all pods | Full outage, then recovery |
| ☠️ Ship a bad release | Canary fails analysis and is rolled back |
| 🔁 Replay suite | Three past failures run again as regression tests |

## 📊 One recorded demo run

| Test | Result |
|---|---|
| Bad release aborted | 45.4 s and 42.7 s |
| Replay: pod kill recovery | average 7.8 s over 3 kills |
| Replay: full wipeout recovery | 4.3 s |

## 🎬 Gallery

| Pod recovery | Wipeout recovery |
|---|---|
| ![](screenshots/02-pod-recovery.png) | ![](screenshots/03-wipeout-recovery.png) |
| **Canary with a bad release** | **Automatic rollback** |
| ![](screenshots/04-bad-release-canary.png) | ![](screenshots/05-auto-rollback.png) |
| **Replay suite running** | **All tests passed** |
| ![](screenshots/06-replay-running.png) | ![](screenshots/07-replay-passed.png) |

## 🧠 Engineering decisions
- **Canary over rolling update:** limits who sees a broken version.
- **Argo decides, not the dashboard:** rollback works even with the browser closed.
- **No data means fail:** a release is not promoted without evidence.
- **Debugging win:** Argo CRDs exceeded the annotation size limit; `kubectl apply --server-side` solved it.

## 🚀 Run it
<details>
<summary>Setup commands (Docker, kind, kubectl, Helm, Argo Rollouts plugin needed)</summary>

```bash
kind create cluster --name bma
kubectl create namespace argo-rollouts
kubectl apply --server-side -n argo-rollouts -f https://github.com/argoproj/argo-rollouts/releases/latest/download/install.yaml
helm repo add prometheus-community https://prometheus-community.github.io/helm-charts
helm install prometheus prometheus-community/prometheus -n monitoring --create-namespace --set alertmanager.enabled=false --set prometheus-pushgateway.enabled=false --set server.global.scrape_interval=10s
docker build -t break-my-app:v4 .
kind load docker-image break-my-app:v4 --name bma
kubectl apply -f analysis.yaml -f k8s.yaml
python3 -m venv venv && source venv/bin/activate
pip install -r requirements.txt
uvicorn app:app --app-dir dashboard --port 5050
```
</details>

> The dashboard controls a real cluster and has no login. Run it locally only.

## 🗺️ Next
Argo CD GitOps, ALB ingress and Loki logs. Terraform for VPC, EKS and ECR is in `infra/`; CI builds and scans the image with Trivy.
