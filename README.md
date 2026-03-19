# CMPE273 Week 7 — Microservice with Service Discovery

Demonstrates service registration, heartbeat-based health, and client-side discovery with random load balancing.

## Demo

[Screen Recording — full demo walkthrough](https://drive.google.com/file/d/1ZLSWMv_8Galdd5gg8yUKR4c85HgYufBv/view?usp=sharing)

## Architecture

See [architecture.md](architecture.md) for the full diagram.

```mermaid
graph TD
    C[client] -- "① discover" --> R[registry-svc\nport 8000]
    P1[product-svc-1\nport 8001] -- "register + heartbeat" --> R
    P2[product-svc-2\nport 8002] -- "register + heartbeat" --> R
    C -- "② random pick" --> P1
    C -- "② random pick" --> P2
```

# Architecture Diagram — Microservice with Service Discovery

```mermaid
graph TD
    subgraph net["Docker Bridge Network (workshop-net)"]
        subgraph products["Product Services"]
            P1["product-svc-1\nport 8001\nGET /product/:id\nGET /health"]
            P2["product-svc-2\nport 8002\nGET /product/:id\nGET /health"]
        end

        R["registry-svc\nport 8000\n\nPOST /register\nPOST /heartbeat\nGET  /services\nDEL  /deregister\n\n[in-memory · TTL 30s]"]

        C["client\n\n① GET /services/product\n② random.choice(instances)\n③ call 10×"]

        P1 -- "POST /register\nPOST /heartbeat every 10s" --> R
        P2 -- "POST /register\nPOST /heartbeat every 10s" --> R
        C -- "GET /services/product\n(healthy instance list)" --> R
        C -- "GET /product/42\n(random pick)" --> P1
        C -- "GET /product/42\n(random pick)" --> P2
    end
```

**Flow:**
1. `registry-svc` starts and waits for registrations
2. `product-svc-1` and `product-svc-2` POST `/register` on startup
3. Both services send `/heartbeat` every 10s to stay alive (TTL = 30s)
4. `client` calls `GET /services/product` → receives list of healthy instances
5. `client` picks a random instance (`random.choice`) and calls `GET /product/42`
6. Response includes `{"served_by": "product-svc-1"}` so load distribution is visible
7. Repeats 10× and prints a summary

## Component Responsibilities

| Component      | Role                                                     |
|----------------|----------------------------------------------------------|
| registry-svc   | In-memory service registry with TTL-based health checks  |
| product-svc-1  | Business service instance 1 (auto-registers on startup)  |
| product-svc-2  | Business service instance 2 (same image, different env)  |
| client         | Discovers instances + calls random one 10 times          |

## Key Design Decisions

- **Self-registration**: Each service registers itself on startup (vs. sidecar registration)
- **Heartbeat TTL**: Instances must ping every 10s or expire in 30s — no zombie entries
- **Client-side load balancing**: `random.choice()` in the client — simplest form
- **Same image, different identity**: `INSTANCE_ID` env var distinguishes the two instances
- **Docker service name = hostname**: `product-svc-1` resolves inside the Docker network


## Quick Start

```bash
./demo.sh
```

Or manually:

```bash
docker compose up --build -d
sleep 15
docker compose logs client
```

## Services

| Service | Host Port | Description |
|---------|-----------|-------------|
| registry-svc | 8000 | Service registry |
| product-svc-1 | 8001 | Product service instance 1 |
| product-svc-2 | 8002 | Product service instance 2 |

## Registry API

```bash
# View all registered instances
curl http://localhost:8000/services

# Get healthy instances of "product" service
curl http://localhost:8000/services/product
```

## Product Service API

```bash
# Direct call to instance 1
curl http://localhost:8001/product/42
curl http://localhost:8001/product/1
curl http://localhost:8001/products

# Direct call to instance 2
curl http://localhost:8002/product/42
```

## Experiment: Kill One Instance

```bash
# Stop instance 2
docker compose stop product-svc-2

# Wait for TTL to expire (30 seconds)
sleep 35

# Check registry — only 1 instance should remain
curl http://localhost:8000/services/product

# Run client again — all calls go to instance 1
docker compose run --rm client
```

## How It Works

1. **Registration**: Each product service POSTs to `/register` on startup with its identity and address.
2. **Heartbeat**: Every 10 seconds, each service POSTs to `/heartbeat`. If missed for 30s, the registry expires the instance.
3. **Discovery**: The client GETs `/services/product` to get the live instance list.
4. **Random load balancing**: `random.choice(instances)` picks one per call — simple client-side balancing.
5. **Graceful deregistration**: On shutdown, services DELETE `/deregister/{instance_id}`.

## Stop Everything

```bash
docker compose down
```
