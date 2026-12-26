import os
from fastapi import FastAPI, HTTPException

app = FastAPI()

VERSION = os.getenv("APP_VERSION", "v1")
BAD_RELEASE = os.getenv("BAD_RELEASE", "false") == "true"

@app.get("/")
def home():
    if BAD_RELEASE:
        raise HTTPException(status_code=500, detail="bad release")
    return {"app": "break-my-app", "version": VERSION}

@app.get("/health")
def health():
    return {"status": "ok"}