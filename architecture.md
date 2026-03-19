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
