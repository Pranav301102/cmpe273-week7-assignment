import os
import random
import time
from collections import defaultdict

import requests

REGISTRY_URL = os.getenv("REGISTRY_URL", "http://localhost:8000")
PRODUCT_ID = "42"
NUM_CALLS = 10


def discover_instances(service_name: str) -> list[dict]:
    """Ask the registry for all healthy instances of a service."""
    url = f"{REGISTRY_URL}/services/{service_name}"
    response = requests.get(url, timeout=5)
    response.raise_for_status()
    return response.json()["instances"]


def call_product(instance: dict, product_id: str) -> dict:
    url = f"http://{instance['host']}:{instance['port']}/product/{product_id}"
    response = requests.get(url, timeout=5)
    response.raise_for_status()
    return response.json()


def main():
    # Give services a moment to fully register
    print("[client] Waiting for services to register...")
    time.sleep(5)

    # Step 1: Discover
    print(f"\n[client] Discovering 'product' service instances from {REGISTRY_URL}")
    instances = discover_instances("product")

    if not instances:
        print("[client] ERROR: No instances found. Is the registry running?")
        return

    print(f"[client] Found {len(instances)} instance(s):")
    for inst in instances:
        print(f"         - {inst['instance_id']} @ {inst['host']}:{inst['port']}")

    # Step 2: Call random instances
    print(f"\n[client] Making {NUM_CALLS} calls to product/{PRODUCT_ID} (random instance each time)\n")
    tally = defaultdict(int)

    for i in range(1, NUM_CALLS + 1):
        chosen = random.choice(instances)
        try:
            result = call_product(chosen, PRODUCT_ID)
            served_by = result["served_by"]
            tally[served_by] += 1
            print(f"  Call #{i:2d} --> {served_by:20s} | {result['name']} @ ${result['price']:.2f}")
        except requests.RequestException as e:
            print(f"  Call #{i:2d} --> ERROR calling {chosen['instance_id']}: {e}")

    # Step 3: Summary
    print("\n[client] --- Load Distribution Summary ---")
    for instance_id, count in sorted(tally.items()):
        bar = "#" * count
        print(f"  {instance_id:20s}: {bar} ({count}/{NUM_CALLS})")
    print()


if __name__ == "__main__":
    main()
