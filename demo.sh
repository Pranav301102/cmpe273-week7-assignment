#!/usr/bin/env bash
set -e

echo "========================================"
echo "  CMPE273 Week 7 — Service Discovery Demo"
echo "========================================"

# ── Phase 1: Start everything ─────────────────────────────────────────
echo ""
echo "▶ Building and starting all services..."
docker compose up --build -d

echo ""
echo "▶ Waiting for services to register and client to finish (18s)..."
sleep 18

echo ""
echo "========================================"
echo "  Phase 1: Both instances healthy"
echo "========================================"
echo ""
echo "Registry (2 instances expected):"
curl -s http://localhost:8000/services/product | python3 -m json.tool

echo ""
echo "Client output — calls spread across BOTH instances:"
docker compose logs client

# ── Phase 2: Kill one instance ────────────────────────────────────────
echo ""
echo "========================================"
echo "  Phase 2: Killing product-svc-2..."
echo "========================================"
docker compose stop product-svc-2
echo "product-svc-2 stopped."

echo ""
echo "▶ Waiting for heartbeat TTL to expire (35s)..."
for i in $(seq 35 -1 1); do
  printf "\r  %2ds remaining..." "$i"
  sleep 1
done
echo ""

echo ""
echo "Registry after TTL expiry (1 instance expected):"
curl -s http://localhost:8000/services/product | python3 -m json.tool

# ── Phase 3: Re-run client ────────────────────────────────────────────
echo ""
echo "========================================"
echo "  Phase 3: Client re-discovers — all calls go to product-svc-1"
echo "========================================"
docker compose run --rm client

# ── Phase 4: Restore ─────────────────────────────────────────────────
echo ""
echo "========================================"
echo "  Phase 4: Bringing product-svc-2 back up"
echo "========================================"
docker compose start product-svc-2
echo "▶ Waiting for product-svc-2 to re-register (15s)..."
sleep 15

echo ""
echo "Registry after recovery (2 instances expected):"
curl -s http://localhost:8000/services/product | python3 -m json.tool

echo ""
echo "Client output — load balanced across both instances again:"
docker compose run --rm client

echo ""
echo "========================================"
echo "  Demo complete. To stop: docker compose down"
echo "========================================"
