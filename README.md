<div align="center">

# 💥 Break My App

### Go on, break it. It fixes itself.

[![CI](https://github.com/sahilgouda-dev/break-my-app/actions/workflows/ci.yml/badge.svg)](https://github.com/sahilgouda-dev/break-my-app/actions)
![Kubernetes](https://img.shields.io/badge/Kubernetes-326CE5?logo=kubernetes&logoColor=white)
![Argo Rollouts](https://img.shields.io/badge/Argo_Rollouts-EF7B4D?logo=argo&logoColor=white)
![Prometheus](https://img.shields.io/badge/Prometheus-E6522C?logo=prometheus&logoColor=white)
![Terraform](https://img.shields.io/badge/Terraform-844FBA?logo=terraform&logoColor=white)
![AWS](https://img.shields.io/badge/AWS_EKS-232F3E)
![Trivy](https://img.shields.io/badge/Trivy-1904DA)

**A broken release ships. Nobody touches anything. It gets rolled back.**

<img src="screenshots/demo.gif" alt="A bad release being detected and rolled back, at 4x speed" width="100%">

<sub>Real recording at 4x speed: canary, error spike, automatic rollback</sub>

| 🛡️ Rollback | 🔁 Pod recovery | 🌪️ Full wipeout | ✅ Replay suite |
|:---:|:---:|:---:|:---:|
| **42.7 to 45.4 s** | **7.8 s** avg | **4.3 s** | **3 / 3** passed |

<sub>From one recorded demo run</sub>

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

## 🏗️ Architecture

```mermaid
flowchart TB
  subgraph CI["GitHub Actions"]
    B[Build image] --> T[Trivy scan]
  end
  subgraph K8s["Kubernetes"]
    A[Argo Rollouts] --> S[Stable pods]
    A --> C[Canary pod]
    P[Prometheus]
  end
  D[Chaos dashboard] -->|kubectl| A
  P -->|scrapes| S
  P -->|scrapes| C
  A -->|canary error rate| P
  TF[Terraform] -->|provisions| AWS[AWS VPC, EKS, ECR]
```

## 🕹️ What you can break

| Action | What happens |
|---|---|
| 🔪 Kill a pod | A replacement is created and timed |
| 🌪️ Wipe out all pods | Full outage, then recovery |
| ☠️ Ship a bad release | Canary fails analysis and is rolled back |
| 🔁 Replay suite | Three past failures run again as regression tests |

## 🎬 Gallery

| Pod recovery | Wipeout recovery |
|---|---|
| ![](screenshots/02-pod-recovery.png) | ![](screenshots/03-wipeout-recovery.png) |
| **Canary with a bad release** | **Automatic rollback** |
| ![](screenshots/04-bad-release-canary.png) | ![](screenshots/05-auto-rollback.png) |
| **Replay suite running** | **All tests passed** |
| ![](screenshots/06-replay-running.png) | ![](screenshots/07-replay-passed.png) |

## 🧠 Engineering decisions
- **Canary over rolling update:** fewer users see a broken version.
- **Argo decides, not the dashboard:** rollback works with the browser closed.
- **No data means fail:** a release is not promoted without evidence.

## 🔧 War stories

| Problem | Fix |
|---|---|
| Argo CRDs exceeded the annotation size limit | `kubectl apply --server-side` |
| Trivy flagged `setuptools 70.3.0`, and upgrading did not clear it | Inspected the image and removed `pip` from it |
| GitHub Action tags can be hijacked, as `trivy-action` was in 2026 | Pinned the action to a commit SHA |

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
kubectl apply -f deploy/
python3 -m venv venv && source venv/bin/activate
pip install -r requirements.txt
uvicorn app:app --app-dir dashboard --port 5050
```
</details>

> The dashboard controls a real cluster and has no login. Run it locally only.


## Deployed on AWS EKS

- VPC, EKS and ECR provisioned with Terraform (ap-south-1)
- App image pushed to ECR and run as an Argo Rollout with 3 replicas
- Exposed through an ALB (AWS Load Balancer Controller, EKS Pod Identity), restricted to one IP
- A bad release failed the Prometheus analysis and was aborted; the stable version kept serving
- Infrastructure destroyed after the demo to avoid cost

![ALB health check](screenshots/eks_health.png)
![Canary rollback on EKS](screenshots/eks_rollback.png)
