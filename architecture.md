# Architecture Diagram — Microservice with Service Discovery

```
┌─────────────────────────────────────────────────────────────────────┐
│                        Docker Bridge Network (workshop-net)          │
│                                                                      │
│   ┌──────────────────┐          ┌──────────────────┐                │
│   │  product-svc-1   │          │  product-svc-2   │                │
│   │  port: 8001      │          │  port: 8002      │                │
│   │                  │          │                  │                │
│   │  GET /product/id │          │  GET /product/id │                │
│   │  GET /health     │          │  GET /health     │                │
│   └────────┬─────────┘          └────────┬─────────┘                │
│            │                             │                          │
│            │  POST /register             │  POST /register          │
│            │  POST /heartbeat (10s)      │  POST /heartbeat (10s)   │
│            │                             │                          │
│            └──────────────┬──────────────┘                          │
│                           │                                         │
│                           ▼                                         │
│                  ┌─────────────────┐                                │
│                  │  registry-svc   │                                │
│                  │  port: 8000     │                                │
│                  │                 │                                │
│                  │  POST /register │ ◄── instances self-register    │
│                  │  POST /heartbeat│ ◄── keep-alive every 10s       │
│                  │  GET  /services │ ◄── client queries this        │
│                  │  DEL  /deregist │ ◄── graceful shutdown          │
│                  │                 │                                │
│                  │  [in-memory]    │                                │
│                  │  TTL: 30s       │                                │
│                  └────────▲────────┘                                │
│                           │                                         │
│              GET /services/product                                  │
│              (returns list of healthy instances)                    │
│                           │                                         │
│                  ┌────────┴────────┐                                │
│                  │     client      │                                │
│                  │                 │                                │
│                  │ 1. Discover     │                                │
│                  │ 2. random.choice│                                │
│                  │ 3. Call 10x     │                                │
│                  └─────────────────┘                                │
└─────────────────────────────────────────────────────────────────────┘

Flow:
  ① registry-svc starts
  ② product-svc-1 and product-svc-2 POST /register → registry-svc
  ③ Both services send heartbeat every 10s to stay alive
  ④ client asks GET /services/product → gets list of 2 instances
  ⑤ client picks a RANDOM instance and calls GET /product/42
  ⑥ product-svc responds with {"served_by": "product-svc-1"} (visible!)
  ⑦ client repeats 10 times, prints load distribution summary
```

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
