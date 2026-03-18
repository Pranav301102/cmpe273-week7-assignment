import asyncio
import os
import time
from contextlib import asynccontextmanager

import requests
from fastapi import FastAPI, HTTPException

INSTANCE_ID = os.getenv("INSTANCE_ID", "product-svc-unknown")
INSTANCE_HOST = os.getenv("INSTANCE_HOST", "localhost")
INSTANCE_PORT = int(os.getenv("INSTANCE_PORT", "8000"))
REGISTRY_URL = os.getenv("REGISTRY_URL", "http://localhost:8000")

PRODUCTS = {
    "1": {"name": "Laptop", "price": 999.99},
    "2": {"name": "Headphones", "price": 149.99},
    "3": {"name": "Mechanical Keyboard", "price": 89.99},
    "42": {"name": "Everything", "price": 42.00},
}


def register_with_retry():
    payload = {
        "service_name": "product",
        "instance_id": INSTANCE_ID,
        "host": INSTANCE_HOST,
        "port": INSTANCE_PORT,
    }
    for attempt in range(10):
        try:
            r = requests.post(f"{REGISTRY_URL}/register", json=payload, timeout=3)
            if r.status_code == 200:
                print(f"[{INSTANCE_ID}] Registered with registry")
                return
        except requests.RequestException as e:
            print(f"[{INSTANCE_ID}] Registration attempt {attempt + 1} failed: {e}")
        time.sleep(2)
    print(f"[{INSTANCE_ID}] WARNING: Could not register after 10 attempts")


async def heartbeat_loop():
    while True:
        await asyncio.sleep(10)
        try:
            requests.post(
                f"{REGISTRY_URL}/heartbeat",
                json={"instance_id": INSTANCE_ID},
                timeout=3,
            )
        except requests.RequestException:
            # Registry temporarily unavailable — will re-register if needed
            pass


@asynccontextmanager
async def lifespan(app: FastAPI):
    register_with_retry()
    task = asyncio.create_task(heartbeat_loop())
    yield
    task.cancel()
    try:
        requests.delete(f"{REGISTRY_URL}/deregister/{INSTANCE_ID}", timeout=3)
        print(f"[{INSTANCE_ID}] Deregistered from registry")
    except requests.RequestException:
        pass


app = FastAPI(title=f"Product Service ({INSTANCE_ID})", lifespan=lifespan)


@app.get("/health")
def health():
    return {"status": "ok", "instance": INSTANCE_ID}


@app.get("/product/{product_id}")
def get_product(product_id: str):
    product = PRODUCTS.get(product_id)
    if not product:
        raise HTTPException(status_code=404, detail="Product not found")
    return {
        "product_id": product_id,
        "name": product["name"],
        "price": product["price"],
        "served_by": INSTANCE_ID,
    }


@app.get("/products")
def list_products():
    return {
        "products": [{"id": k, **v} for k, v in PRODUCTS.items()],
        "served_by": INSTANCE_ID,
    }
