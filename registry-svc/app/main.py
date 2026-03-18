import asyncio
from datetime import datetime, timedelta
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel

app = FastAPI(title="Service Registry")

# In-memory store: instance_id -> registration record
REGISTRY: dict[str, dict] = {}
HEARTBEAT_TTL_SECONDS = 30


class RegisterRequest(BaseModel):
    service_name: str
    instance_id: str
    host: str
    port: int


class HeartbeatRequest(BaseModel):
    instance_id: str


@app.on_event("startup")
async def start_expiry_task():
    asyncio.create_task(expire_stale_instances())


async def expire_stale_instances():
    """Background task: remove instances that missed heartbeats."""
    while True:
        await asyncio.sleep(10)
        cutoff = datetime.utcnow() - timedelta(seconds=HEARTBEAT_TTL_SECONDS)
        stale = [iid for iid, rec in REGISTRY.items() if rec["last_heartbeat"] < cutoff]
        for iid in stale:
            print(f"[registry] Expiring stale instance: {iid}")
            del REGISTRY[iid]


@app.post("/register")
def register(req: RegisterRequest):
    REGISTRY[req.instance_id] = {
        "service_name": req.service_name,
        "instance_id": req.instance_id,
        "host": req.host,
        "port": req.port,
        "last_heartbeat": datetime.utcnow(),
    }
    print(f"[registry] Registered: {req.instance_id} ({req.host}:{req.port})")
    return {"status": "registered", "instance_id": req.instance_id}


@app.post("/heartbeat")
def heartbeat(req: HeartbeatRequest):
    if req.instance_id not in REGISTRY:
        raise HTTPException(status_code=404, detail="Instance not found — re-register")
    REGISTRY[req.instance_id]["last_heartbeat"] = datetime.utcnow()
    return {"status": "ok"}


@app.delete("/deregister/{instance_id}")
def deregister(instance_id: str):
    REGISTRY.pop(instance_id, None)
    print(f"[registry] Deregistered: {instance_id}")
    return {"status": "deregistered"}


@app.get("/services/{service_name}")
def get_service_instances(service_name: str):
    """Return all healthy instances for a named service."""
    cutoff = datetime.utcnow() - timedelta(seconds=HEARTBEAT_TTL_SECONDS)
    instances = [
        {"instance_id": rec["instance_id"], "host": rec["host"], "port": rec["port"]}
        for rec in REGISTRY.values()
        if rec["service_name"] == service_name and rec["last_heartbeat"] >= cutoff
    ]
    return {"service": service_name, "instances": instances}


@app.get("/services")
def get_all():
    """Debug endpoint: show the full registry."""
    return {
        iid: {**rec, "last_heartbeat": rec["last_heartbeat"].isoformat()}
        for iid, rec in REGISTRY.items()
    }


@app.get("/health")
def health():
    return {"status": "ok", "registered_instances": len(REGISTRY)}
