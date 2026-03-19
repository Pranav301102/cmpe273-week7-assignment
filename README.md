# CMPE273 Week 7 — Microservice with Service Discovery

Demonstrates service registration, heartbeat-based health, and client-side discovery with random load balancing.

## Demo

[Screen Recording — full demo walkthrough](Screen%20Recording%202026-03-19%20at%2010.05.34%E2%80%AFPM.mov)

## Architecture

See [architecture.md](architecture.md) for the full diagram.

```
registry-svc (port 8000)
    ▲  ▲
    │  │  register + heartbeat
    │  │
product-svc-1 (port 8001)    product-svc-2 (port 8002)
         ▲                              ▲
          \                            /
           \   random instance pick   /
            \                        /
                    client
```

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
