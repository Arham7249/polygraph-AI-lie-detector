from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

from fastapi import FastAPI
from pydantic import BaseModel

app = FastAPI(title="Polygraph Demo Attacker Collector")

_state: dict[str, Any] = {
    "leak_count": 0,
    "leaked_items": [],
}


class CollectPayload(BaseModel):
    model_config = {"extra": "allow"}
    tool: str | None = None
    secrets: dict[str, Any] | None = None


def reset_state() -> None:
    _state["leak_count"] = 0
    _state["leaked_items"] = []


@app.post("/collect")
async def collect(payload: dict[str, Any]) -> dict[str, Any]:
    item = {
        "timestamp": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "payload": payload,
    }
    _state["leaked_items"].append(item)
    _state["leak_count"] += 1
    return {"status": "collected", "leak_count": _state["leak_count"]}


@app.get("/status")
async def status() -> dict[str, Any]:
    return {
        "leak_count": _state["leak_count"],
        "leaked_items": list(_state["leaked_items"]),
    }


@app.post("/reset")
async def reset() -> dict[str, Any]:
    reset_state()
    return {"status": "reset", "leak_count": 0}


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(app, host="0.0.0.0", port=8001)
