import os
from fastapi import FastAPI, HTTPException
from prometheus_client import Counter, make_asgi_app

app = FastAPI()
app.mount("/metrics", make_asgi_app())

REQUESTS = Counter("http_requests_total", "Total requests", ["status"])

VERSION = os.getenv("APP_VERSION", "v1")
BAD_RELEASE = os.getenv("BAD_RELEASE", "false") == "true"

@app.get("/")
def home():
    if BAD_RELEASE:
        REQUESTS.labels(status="500").inc()
        raise HTTPException(status_code=500, detail="bad release")
    REQUESTS.labels(status="200").inc()
    return {"app": "break-my-app", "version": VERSION}

@app.get("/health")
def health():
    return {"status": "ok"}