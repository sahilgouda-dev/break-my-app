import json, random, re, subprocess, time
from pathlib import Path
from fastapi import FastAPI, Header, HTTPException
from fastapi.responses import FileResponse
from starlette.middleware.trustedhost import TrustedHostMiddleware

app = FastAPI()
app.add_middleware(TrustedHostMiddleware, allowed_hosts=["localhost", "127.0.0.1"])
release = {"start": None, "caught": None}
ENV = "/spec/template/spec/containers/0/env"

def kubectl(*args):
    r = subprocess.run(["kubectl", "-n", "default", *args], capture_output=True, text=True, timeout=20)
    if r.returncode:
        raise HTTPException(503, r.stderr.strip())
    return r.stdout

def get_rollout():
    return json.loads(kubectl("get", "rollout", "bma", "-o", "json"))

def is_bad(ro):
    env = ro["spec"]["template"]["spec"]["containers"][0].get("env", [])
    return any(e["name"] == "BAD_RELEASE" and e.get("value") == "true" for e in env)

def get_pods(ro):
    st = ro.get("status", {})
    out = []
    for p in json.loads(kubectl("get", "pods", "-l", "app=bma", "-o", "json"))["items"]:
        cs = p["status"].get("containerStatuses", [])
        h = p["metadata"]["labels"].get("rollouts-pod-template-hash")
        state = ("dying" if p["metadata"].get("deletionTimestamp")
                 else "ready" if cs and all(c["ready"] for c in cs) else "starting")
        out.append({"name": p["metadata"]["name"], "state": state,
                    "canary": h == st.get("currentPodHash") and h != st.get("stableRS")})
    return out

def counts(name):
    try:
        text = kubectl("get", "--raw", f"/api/v1/namespaces/default/pods/{name}:8000/proxy/metrics/")
    except HTTPException:
        return {}
    return {s: float(v) for s, v in re.findall(r'^http_requests_total\{status="(\d+)"\} (\S+)', text, re.M)}

def guard(key):
    if key != "1":
        raise HTTPException(403, "Not allowed")

def load_running():
    try:
        return kubectl("get", "pod", "load", "-o", "jsonpath={.status.phase}") == "Running"
    except HTTPException:
        return False

def start_load():
    if load_running():
        return
    kubectl("delete", "pod", "load", "--ignore-not-found")
    kubectl("run", "load", "--restart=Never", "--image=curlimages/curl", "--", "sh", "-c",
            "while true; do curl -s -m 2 http://bma/ >/dev/null; sleep 0.1; done")

@app.post("/api/traffic")
def traffic(on: bool, x_bma: str = Header(None)):
    guard(x_bma)
    if on:
        start_load()
    elif is_bad(get_rollout()):
        raise HTTPException(409, "Argo needs traffic while a bad release is active")
    else:
        kubectl("delete", "pod", "load", "--ignore-not-found", "--wait=false")
    return {"ok": True}

@app.get("/api/health")
def health():
    def check(fn):
        try:
            return bool(fn())
        except Exception:
            return False
    q = "/api/v1/namespaces/monitoring/services/prometheus-server:80/proxy/api/v1/query?query=up%7Bapp%3D%22bma%22%7D"
    return {
        "cluster": check(lambda: kubectl("get", "--raw", "/readyz")),
        "prometheus": check(lambda: any(r["value"][1] == "1" for r in json.loads(kubectl("get", "--raw", q))["data"]["result"])),
        "argo": check(lambda: json.loads(kubectl("get", "deploy", "argo-rollouts", "-n", "argo-rollouts", "-o", "json"))["status"].get("readyReplicas")),
    }

@app.get("/")
def page():
    return FileResponse(Path(__file__).parent / "index.html")

@app.get("/api/state")
def state():
    ro = get_rollout()
    st = ro.get("status", {})
    if release["start"] and release["caught"] is None and st.get("abort"):
        release["caught"] = round(time.time() - release["start"], 1)
    pods = get_pods(ro)
    for p in pods:
        p["counts"] = counts(p["name"]) if p["state"] == "ready" else {}
    return {"pods": pods, "desired": ro["spec"]["replicas"], "phase": st.get("phase", "Unknown"),
            "aborted": bool(st.get("abort")), "bad": is_bad(ro), "traffic": load_running(), "caught": release["caught"]}

@app.post("/api/kill")
def kill(pod: str = None, everything: bool = False, x_bma: str = Header(None)):
    guard(x_bma)
    ro = get_rollout()
    ready = [p["name"] for p in get_pods(ro) if p["state"] == "ready"]
    if not ready or (pod and pod not in ready):
        raise HTTPException(409, "That pod is not ready")
    victims = ready if everything else [pod or random.choice(ready)]
    start = time.time()
    kubectl("delete", "pod", *victims, "--wait=false")
    while time.time() - start < 90:
        time.sleep(0.5)
        ok = [p for p in get_pods(ro) if p["state"] == "ready" and p["name"] not in victims]
        if len(ok) >= ro["spec"]["replicas"]:
            return {"victims": len(victims), "seconds": round(time.time() - start, 1)}
    raise HTTPException(504, "Not recovered in 90 seconds")

@app.post("/api/release")
def toggle_release(x_bma: str = Header(None)):
    guard(x_bma)
    if is_bad(get_rollout()):
        patch = [{"op": "remove", "path": ENV}]
        release.update(start=None, caught=None)
    else:
        start_load()
        patch = [{"op": "add", "path": ENV, "value": [{"name": "BAD_RELEASE", "value": "true"}]}]
        release.update(start=time.time(), caught=None)
    kubectl("patch", "rollout", "bma", "--type=json", "-p", json.dumps(patch))
    return {"ok": True}
