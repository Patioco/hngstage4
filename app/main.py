import os
import random
import time
from typing import Optional

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

app = FastAPI()

START = time.time()
MODE = os.getenv("MODE", "stable")
VERSION = os.getenv("APP_VERSION", "1.0.0")

chaos_state = {
    "mode": None,        # "slow" | "error" | None
    "duration": 0,       # for slow
    "until": 0.0,        # timestamp until slow is active
    "error_rate": 0.0,   # for error
}


@app.middleware("http")
async def chaos_middleware(request: Request, call_next):
    # apply chaos only in canary mode
    if MODE == "canary":
        # slow mode
        if chaos_state["mode"] == "slow" and time.time() < chaos_state["until"]:
            time.sleep(chaos_state["duration"])

        # error mode
        if chaos_state["mode"] == "error":
            if random.random() < chaos_state["error_rate"]:
                return JSONResponse(
                    {"error": "chaos induced failure", "mode": "canary"},
                    status_code=500,
                )

    response = await call_next(request)

    if MODE == "canary":
        response.headers["X-Mode"] = "canary"

    return response


@app.get("/")
def root():
    return {
        "message": "Welcome to SwiftDeploy service",
        "mode": MODE,
        "version": VERSION,
        "timestamp": time.time(),
    }


@app.get("/healthz")
def healthz():
    return {
        "status": "ok",
        "uptime_seconds": int(time.time() - START),
        "mode": MODE,
        "version": VERSION,
    }


@app.post("/chaos")
async def chaos(body: dict):
    if MODE != "canary":
        return JSONResponse({"error": "chaos only available in canary mode"}, status_code=400)

    mode = body.get("mode")
    if mode == "slow":
        duration = float(body.get("duration", 1))
        chaos_state["mode"] = "slow"
        chaos_state["duration"] = duration
        chaos_state["until"] = time.time() + duration
    elif mode == "error":
        rate = float(body.get("rate", 0.5))
        chaos_state["mode"] = "error"
        chaos_state["error_rate"] = rate
    elif mode == "recover":
        chaos_state["mode"] = None
        chaos_state["duration"] = 0
        chaos_state["until"] = 0
        chaos_state["error_rate"] = 0.0
    else:
        return JSONResponse({"error": "invalid chaos mode"}, status_code=400)

    return {"status": "ok", "chaos": chaos_state}
